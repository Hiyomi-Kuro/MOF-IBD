"""Input-driven sample-size sensitivity for the UPA Stage 1 design.

Nothing in this module supplies a laboratory variance. Every CV, effect size and
precision target must be entered by the design owner from a real pilot or a
pre-registered assumption. The module only performs the arithmetic and labels
the assumptions it used; it never certifies a sample size as scientifically
adequate and never treats technical injections as independent units.

Two variance models are provided and they are **not interchangeable**:

``INDEPENDENT_GROUPS`` (Phase 31 legacy model)
    ``Var(group mean) = CV_between^2 / n_batches + CV_within^2 / (n_batches * n_units)``

    Used when the groups being compared are *not* measured in the same
    process batches/blocks. ``n_batches`` is then the number of independent
    batches/blocks per group and ``CV_between`` is the batch-to-batch SD. The
    two-group difference variance is ``2 * Var(group mean)``.

``RANDOMIZED_BLOCK`` (Phase 32 model)
    Each block contains every compared group, so the block effect is shared and
    cancels from a within-block difference:

    ``Var(group mean) = CV_block^2 / n_blocks
                        + CV_interaction^2 / n_blocks
                        + CV_unit^2 / (n_blocks * n_units)``
    ``Var(difference) = 2 * CV_unit^2 / (n_blocks * n_units)
                        + 2 * CV_interaction^2 / n_blocks``

    The block-variance term does **not** enter the difference. A single mean
    retains the interaction term; the difference retains it twice (two
    group-specific interaction terms). The Phase 31 ``units_for_effect``
    arithmetic therefore over-states the variance of a randomized-block
    contrast whenever ``CV_block`` is non-zero.

Neither model supplies a material-batch variance component. With only one
material batch per material, inference is conditional on that batch and the
functions refuse to pretend otherwise (``n_material_batches`` must be 1).
Technical replicates are averaged within an independent unit before either
model is applied; they never increase the independent n.

Phase 33 adds an exact noncentral-t power check. The randomized-block search
still uses the conventional ``(t_alpha + t_power) * SE`` bracket, but each
result reports ``exact_power_at_target`` and ``power_target_certified`` from a
numerical integration, plus ``status_exact``. A design must not be frozen on
the approximate ``POWER_TARGET_MET`` when ``power_target_certified`` is False.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

DESIGN_INDEPENDENT_GROUPS = "INDEPENDENT_GROUPS"
DESIGN_RANDOMIZED_BLOCK = "RANDOMIZED_BLOCK"

ERROR_PAIRED = "PAIRED_BLOCK_DIFFERENCES"
ERROR_POOLED = "POOLED_WITHIN_CELL"
ERROR_INTERACTION = "INTERACTION_ADDITIVE"
ERROR_TERMS = (ERROR_PAIRED, ERROR_POOLED, ERROR_INTERACTION)

DISTRIBUTION_T = "t"
DISTRIBUTION_NORMAL = "normal"


class SampleSizeError(ValueError):
    """Raised when a design input is absent, impossible, or mis-specified."""


Z_TABLE = {0.90: 1.6448536269514722, 0.95: 1.959963984540054, 0.99: 2.5758293035489004}


def _positive(value: Any, field: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise SampleSizeError(f"{field} must be numeric") from exc
    if not math.isfinite(number) or number <= 0:
        raise SampleSizeError(f"{field} must be a finite positive number")
    return number


def _cv(value: Any, field: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise SampleSizeError(f"{field} must be numeric") from exc
    if not math.isfinite(number) or number < 0:
        raise SampleSizeError(f"{field} must be a finite non-negative number")
    if number >= 1.0:
        raise SampleSizeError(f"{field} is a CV as a fraction [0, 1); got {number!r}")
    return number


def _int_at_least_one(value: Any, field: str) -> int:
    try:
        number_float = float(value)
    except (TypeError, ValueError) as exc:
        raise SampleSizeError(f"{field} must be an integer") from exc
    if not math.isfinite(number_float) or not number_float.is_integer():
        raise SampleSizeError(f"{field} must be an integer; got {value!r}")
    number = int(number_float)
    if number < 1:
        raise SampleSizeError(f"{field} must be at least 1")
    return number


def _z(confidence: float) -> float:
    if not 0.5 < confidence < 1:
        raise SampleSizeError("confidence must be between 0.5 and 1")
    return statistics.NormalDist().inv_cdf(1.0 - (1.0 - confidence) / 2.0)


# ---------------------------------------------------------------------------
# Student t quantiles (stdlib only, exact incomplete-beta inversion)
# ---------------------------------------------------------------------------

def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the regularized incomplete beta function."""
    max_iter = 300
    eps = 3.0e-14
    fpmin = 1.0e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def _betainc(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    log_beta = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    front = math.exp(a * math.log(x) + b * math.log1p(-x) - log_beta) / a
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x)
    tail = math.exp(b * math.log1p(-x) + a * math.log(x) - log_beta) / b
    return 1.0 - tail * _betacf(b, a, 1.0 - x)


@lru_cache(maxsize=4096)
def student_t_cdf(t: float, df: float) -> float:
    """CDF of Student's t distribution."""
    if df <= 0:
        raise SampleSizeError("df must be positive")
    if not math.isfinite(t):
        raise SampleSizeError("t must be finite")
    x = df / (df + t * t)
    tail = 0.5 * _betainc(df / 2.0, 0.5, x)
    return 1.0 - tail if t > 0 else tail


@lru_cache(maxsize=4096)
def student_t_ppf(p: float, df: float) -> float:
    """Inverse CDF of Student's t distribution (bisection on the exact CDF)."""
    if not 0.0 < p < 1.0:
        raise SampleSizeError("p must be between 0 and 1")
    if df <= 0:
        raise SampleSizeError("df must be positive")
    if p == 0.5:
        return 0.0
    if p < 0.5:
        return -student_t_ppf(1.0 - p, df)
    low, high = 0.0, 1.0
    while student_t_cdf(high, df) < p:
        high *= 2.0
        if high > 1.0e6:
            raise SampleSizeError("t quantile did not bracket; df may be invalid")
    for _ in range(200):
        mid = 0.5 * (low + high)
        if student_t_cdf(mid, df) < p:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


# ---------------------------------------------------------------------------
# Legacy independent-groups model (Phase 31 API preserved)
# ---------------------------------------------------------------------------

def variance_of_mean(cv_within: float, cv_between: float, n_batches: int, n_units: int) -> float:
    """Relative variance of a group mean under the independent-batch model.

    ``cv_between`` is the batch-to-batch SD and ``n_batches`` is the number of
    *independent* batches per group (not shared blocks). For a randomized block
    design use :func:`variance_of_blocked_mean` or
    :func:`blocked_difference_se` instead.
    """
    if n_batches < 1 or n_units < 1:
        raise SampleSizeError("n_batches and n_units must be at least 1")
    return (cv_between ** 2) / n_batches + (cv_within ** 2) / (n_batches * n_units)


def units_for_precision(
    cv_within: float, cv_between: float, target_half_width_fraction: float,
    *, n_batches: int = 1, confidence: float = 0.95,
) -> dict[str, Any]:
    """Smallest independent-unit count per batch for a target CI half-width.

    The quantity is a **single group mean**, not a difference between two
    groups. In a randomized block design the block term remains in a single
    mean's variance (the block effect shifts every group in the block), so this
    function is still valid when ``n_batches`` means blocks. It is **not** the
    half-width of a between-group contrast.

    This legacy function has no block-by-group interaction argument. In a
    shared-block design with a non-zero interaction, a single mean also carries
    ``CV_interaction^2 / B``; use :func:`variance_of_blocked_mean` with
    ``cv_interaction`` for that quantity. The between-group contrast path
    (:func:`units_for_blocked_precision`) does include the interaction.
    """
    within = _cv(cv_within, "cv_within")
    between = _cv(cv_between, "cv_between")
    target = _positive(target_half_width_fraction, "target_half_width_fraction")
    if n_batches < 1:
        raise SampleSizeError("n_batches must be at least 1")
    z = _z(confidence)
    if between >= target / z:
        return {
            "n_units_per_batch": None, "n_batches": n_batches,
            "status": "UNREACHABLE_BETWEEN_BATCH_VARIANCE_EXCEEDS_TARGET",
            "variance_of_mean": None, "half_width_fraction": None,
            "total_independent_units": None,
            "design_type": DESIGN_INDEPENDENT_GROUPS,
            "quantity": "SINGLE_GROUP_MEAN",
            "block_effect": "INCLUDED_IN_MEAN_VARIANCE",
            "model": "Var(mean)=CV_between^2/n_batches+CV_within^2/(n_batches*n_units)",
        }
    for n_units in range(1, 10001):
        variance = variance_of_mean(within, between, n_batches, n_units)
        if z * math.sqrt(variance) <= target:
            return {
                "n_units_per_batch": n_units, "n_batches": n_batches,
                "status": "CALCULATED_FROM_SUPPLIED_ASSUMPTIONS",
                "variance_of_mean": variance,
                "half_width_fraction": z * math.sqrt(variance),
                "total_independent_units": n_units * n_batches,
                "design_type": DESIGN_INDEPENDENT_GROUPS,
                "quantity": "SINGLE_GROUP_MEAN",
                "block_effect": "INCLUDED_IN_MEAN_VARIANCE",
                "model": "Var(mean)=CV_between^2/n_batches+CV_within^2/(n_batches*n_units)",
                "technical_replicates": "AVERAGED_WITHIN_UNIT; NOT_COUNTED_AS_N",
            }
    raise SampleSizeError("required units exceed 10000; the design assumptions are not realistic")


def units_for_effect(
    cv_within: float, cv_between: float, effect_fraction: float,
    *, n_batches: int = 1, alpha: float = 0.05, power: float = 0.8,
) -> dict[str, Any]:
    """Independent units per group for a two-sided two-group mean difference.

    **Independent groups only.** This function treats the two group means as
    independent, each with ``Var = CV_between^2/n_batches +
    CV_within^2/(n_batches*n_units)``. It must not be used for a randomized
    block design in which both groups occur in the same blocks; the shared block
    effect cancels there and this function over-states the variance. Use
    :func:`units_for_blocked_effect` for that design.
    """
    within = _cv(cv_within, "cv_within")
    between = _cv(cv_between, "cv_between")
    effect = _positive(effect_fraction, "effect_fraction")
    if n_batches < 1:
        raise SampleSizeError("n_batches must be at least 1")
    if not 0 < alpha < 1:
        raise SampleSizeError("alpha must be between 0 and 1")
    if not 0.5 <= power < 1:
        raise SampleSizeError("power must be between 0.5 and 1")
    z_alpha = _z(1 - alpha)
    z_power = statistics.NormalDist().inv_cdf(power)
    floor = (z_alpha + z_power) * math.sqrt(2 * (between ** 2) / n_batches)
    if floor > effect:
        raise SampleSizeError(
            "unreachable: between-batch variance alone makes the smallest detectable "
            f"difference {floor:.6g} exceed the target effect {effect:.6g}; adding units "
            "inside a batch cannot remove between-batch variance"
        )
    for n_units in range(1, 10001):
        variance = variance_of_mean(within, between, n_batches, n_units)
        # Two independent group means, each with this variance.
        detectable = (z_alpha + z_power) * math.sqrt(2 * variance)
        if detectable <= effect:
            return {
                "n_units_per_group_per_batch": n_units, "n_batches": n_batches,
                "status": "CALCULATED_FROM_SUPPLIED_ASSUMPTIONS",
                "detectable_difference_fraction": detectable,
                "total_independent_units_per_group": n_units * n_batches,
                "alpha": alpha, "power": power,
                "design_type": DESIGN_INDEPENDENT_GROUPS,
                "block_effect": "NOT_APPLICABLE_TO_INDEPENDENT_GROUPS",
                "batch_scope_warning": (
                    "SINGLE_BATCH_NO_BETWEEN_BATCH_INFERENCE" if n_batches == 1 else None
                ),
                "model": "normal approximation; two independent group means; two-sided alpha",
                "technical_replicates": "AVERAGED_WITHIN_UNIT; NOT_COUNTED_AS_N",
            }
    raise SampleSizeError("required units exceed 10000; the design assumptions are not realistic")


@dataclass(frozen=True)
class SensitivityRow:
    cv_within: float
    cv_between: float
    effect_fraction: float
    n_units_per_group_per_batch: int | None
    status: str


def sensitivity_table(
    cv_within: float, cv_between: float, effect_fractions: list[float],
    *, n_batches: int = 1, alpha: float = 0.05, power: float = 0.8,
) -> list[dict[str, Any]]:
    """Independent-group effect-size sensitivity at one variance assumption pair."""
    rows: list[dict[str, Any]] = []
    for effect in effect_fractions:
        try:
            result = units_for_effect(
                cv_within, cv_between, effect,
                n_batches=n_batches, alpha=alpha, power=power,
            )
            rows.append({
                "cv_within_fraction": cv_within, "cv_between_fraction": cv_between,
                "effect_fraction": effect,
                "n_units_per_group_per_batch": result["n_units_per_group_per_batch"],
                "total_independent_units_per_group": result["total_independent_units_per_group"],
                "status": result["status"],
            })
        except SampleSizeError as exc:
            rows.append({
                "cv_within_fraction": cv_within, "cv_between_fraction": cv_between,
                "effect_fraction": effect, "n_units_per_group_per_batch": None,
                "total_independent_units_per_group": None, "status": f"REFUSED: {exc}",
            })
    return rows


# ---------------------------------------------------------------------------
# Randomized-block model (Phase 32)
# ---------------------------------------------------------------------------

def variance_of_blocked_mean(
    cv_block: float, cv_unit: float, n_blocks: int, n_units_per_block: int,
    *, cv_interaction: float = 0.0,
) -> float:
    """Relative variance of one group mean in a randomized block design.

    ``cv_block`` is the block-to-block SD shared by all groups, ``cv_unit`` is
    the independent-preparation-unit SD within a block, and ``cv_interaction``
    is the block-by-group interaction SD. A single group mean retains both the
    block main effect and the group-specific interaction:

    ``Var(mean) = CV_block^2/B + CV_interaction^2/B + CV_unit^2/(B*U)``

    The interaction term is absent from :func:`variance_of_mean` because that
    legacy function is for independent groups, where no shared block exists.
    It cancels from a within-block difference (see
    :func:`blocked_difference_se`), but not from a single mean's variance.
    """
    block = _cv(cv_block, "cv_block")
    unit = _cv(cv_unit, "cv_unit")
    interaction = _cv(cv_interaction, "cv_interaction")
    if n_blocks < 1 or n_units_per_block < 1:
        raise SampleSizeError("n_blocks and n_units_per_block must be at least 1")
    return (
        (block ** 2) / n_blocks
        + (interaction ** 2) / n_blocks
        + (unit ** 2) / (n_blocks * n_units_per_block)
    )


def blocked_difference_se(
    cv_unit: float, cv_interaction: float, n_blocks: int, units_per_block: int,
) -> float:
    """SE of a within-block difference of two group means.

    ``Var(difference) = 2*CV_unit^2/(B*U) + 2*CV_interaction^2/B``. The
    interaction enters twice because the difference subtracts two independent
    group-specific interaction terms. The shared block main effect cancels
    exactly, so no block-variance term appears.

    With ``units_per_block == 1`` the unit and block-by-group interaction terms
    are **not separately identifiable**: a single cell value carries their sum,
    and the ANOVA residual estimates ``CV_unit^2 + CV_interaction^2`` jointly.
    The sum of the two arguments is therefore the identifiable residual
    variance, and it is correct to add them when both are independent external
    estimates. Do **not** claim the split is estimated by the one-unit design,
    and do not pass the same joint estimate twice (once as each term): that is
    the only double-counting failure.
    """
    if n_blocks < 1 or units_per_block < 1:
        raise SampleSizeError("n_blocks and units_per_block must be at least 1")
    return math.sqrt(
        2.0 * (cv_unit ** 2) / (n_blocks * units_per_block)
        + 2.0 * (cv_interaction ** 2) / n_blocks
    )


def blocked_degrees_of_freedom(
    n_blocks: int, n_groups: int, units_per_block: int, error_term: str,
) -> int:
    """Error df for a within-block contrast under an explicit error term."""
    if n_blocks < 2:
        raise SampleSizeError("a randomized block design needs at least 2 blocks")
    if n_groups < 2:
        raise SampleSizeError("a randomized block design needs at least 2 groups")
    if units_per_block < 1:
        raise SampleSizeError("units_per_block must be at least 1")
    if error_term == ERROR_PAIRED:
        # Paired t on the n_blocks within-block differences.
        return n_blocks - 1
    if error_term == ERROR_POOLED:
        if units_per_block < 2:
            raise SampleSizeError(
                "POOLED_WITHIN_CELL error requires at least 2 units per block per group; "
                "with one unit per cell the pooled within-cell variance is not estimable"
            )
        return n_groups * n_blocks * (units_per_block - 1)
    if error_term == ERROR_INTERACTION:
        if units_per_block != 1:
            raise SampleSizeError(
                "INTERACTION_ADDITIVE error is defined for exactly one unit per block per group; "
                "with replicated cells use POOLED_WITHIN_CELL or PAIRED_BLOCK_DIFFERENCES"
            )
        df = (n_blocks - 1) * (n_groups - 1)
        if df < 1:
            raise SampleSizeError("interaction error has no residual degrees of freedom")
        return df
    raise SampleSizeError(f"unknown error_term {error_term!r}; choose one of {ERROR_TERMS}")


def _critical_sum(alpha: float, power: float, df: int, distribution: str) -> float:
    if distribution == DISTRIBUTION_T:
        return student_t_ppf(1.0 - alpha / 2.0, df) + student_t_ppf(power, df)
    if distribution == DISTRIBUTION_NORMAL:
        return _z(1.0 - alpha) + statistics.NormalDist().inv_cdf(power)
    raise SampleSizeError(f"unknown distribution {distribution!r}")


# ---------------------------------------------------------------------------
# Exact power (Phase 33 audit): numerical noncentral-t integration
#
# ``(t_alpha + t_power) * SE`` is a bracketing approximation, not the exact
# power of the t test. It is mildly anti-conservative when df is very small
# (B=3 paired, df=2) and can label a design "met" while exact power is below
# target. The functions below integrate the exact normal/chi mixture with the
# standard library only. They are used to *verify and label* the approximation;
# they do not silently replace the historical ``detectable_difference`` value.
# ---------------------------------------------------------------------------

def _simpson(f, a: float, b: float, intervals: int = 4000) -> float:
    if intervals % 2:
        intervals += 1
    h = (b - a) / intervals
    total = f(a) + f(b)
    for i in range(1, intervals):
        total += (4.0 if i % 2 else 2.0) * f(a + i * h)
    return total * h / 3.0


def _normal_cdf(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def _scaled_chi_pdf(s: float, df: float) -> float:
    """Density of ``sqrt(V/df)`` where ``V ~ chi-square(df)``."""
    if s <= 0.0:
        # df=1 is the half-normal limit: the density at zero is 2*phi(0).
        # For df>1 the density vanishes at zero.
        return 2.0 / math.sqrt(2.0 * math.pi) if df == 1.0 else 0.0
    v = df * s * s
    log_density = (
        (df / 2.0 - 1.0) * math.log(v)
        - v / 2.0
        - (df / 2.0) * math.log(2.0)
        - math.lgamma(df / 2.0)
    )
    return math.exp(log_density) * 2.0 * df * s


def exact_power_two_sided(
    delta_over_se: float, df: float, alpha: float, intervals: int = 4000,
) -> float:
    """Exact two-sided power of a t test, by noncentral-t integration.

    ``T = (Z + delta) / s`` where ``s = sqrt(V/df)`` and ``V ~ chi-square(df)``.
    ``delta_over_se`` is the true effect divided by the true standard error of
    the contrast. At ``delta_over_se == 0`` the result is ``alpha`` by
    construction, which is also the test's size.
    """
    if df <= 0:
        raise SampleSizeError("df must be positive")
    if not 0.0 < float(alpha) < 1.0:
        raise SampleSizeError("alpha must be between 0 and 1")
    if delta_over_se < 0:
        raise SampleSizeError("delta_over_se must be non-negative")
    critical = student_t_ppf(1.0 - float(alpha) / 2.0, df)
    upper = 1.0 + 10.0 / math.sqrt(df) + 30.0 / df

    def integrand(s: float) -> float:
        return _scaled_chi_pdf(s, df) * (
            _normal_cdf(-critical * s - delta_over_se)
            + 1.0 - _normal_cdf(critical * s - delta_over_se)
        )

    return min(1.0, max(0.0, _simpson(integrand, 0.0, upper, intervals)))



def _validate_blocked_inputs(
    cv_unit: Any, cv_interaction: Any, n_blocks: Any, n_groups: Any,
    alpha: Any, power: Any, n_comparisons: Any, n_material_batches: Any,
    distribution: Any, error_term: Any,
) -> tuple[float, float, int, int, float, float, int]:
    unit = _cv(cv_unit, "cv_unit")
    interaction = _cv(cv_interaction, "cv_interaction")
    blocks = _int_at_least_one(n_blocks, "n_blocks")
    groups = _int_at_least_one(n_groups, "n_groups")
    if blocks < 2:
        raise SampleSizeError("a randomized block design needs at least 2 blocks")
    if groups < 2:
        raise SampleSizeError("a randomized block design needs at least 2 groups")
    if not 0 < float(alpha) < 1:
        raise SampleSizeError("alpha must be between 0 and 1")
    if not 0.5 <= float(power) < 1:
        raise SampleSizeError("power must be between 0.5 and 1")
    comparisons = _int_at_least_one(n_comparisons, "n_comparisons")
    material_batches = _int_at_least_one(n_material_batches, "n_material_batches")
    if material_batches != 1:
        raise SampleSizeError(
            "MATERIAL_BATCH_VARIANCE_NOT_MODELED: this module has no material-batch variance "
            "component. With more than one material batch per material the comparison must be "
            "specified as a nested/split-plot model by the design owner; do not pass the number "
            "of material batches as n_blocks"
        )
    if distribution not in (DISTRIBUTION_T, DISTRIBUTION_NORMAL):
        raise SampleSizeError("distribution must be 't' or 'normal'")
    if error_term not in ERROR_TERMS:
        raise SampleSizeError(f"unknown error_term {error_term!r}; choose one of {ERROR_TERMS}")
    return unit, interaction, blocks, groups, float(alpha), float(power), comparisons


def _blocked_result(
    *, unit: float, interaction: float, blocks: int, groups: int, units: int,
    alpha: float, power: float | None, comparisons: int, distribution: str,
    error_term: str, target: float, target_kind: str, met: bool,
) -> dict[str, Any]:
    df = blocked_degrees_of_freedom(blocks, groups, units, error_term)
    se = blocked_difference_se(unit, interaction, blocks, units)
    if power is None:
        critical = (
            student_t_ppf(1.0 - alpha / comparisons / 2.0, df)
            if distribution == DISTRIBUTION_T
            else _z(1.0 - alpha / comparisons)
        )
    else:
        critical = _critical_sum(alpha / comparisons, power, df, distribution)
    detectable = critical * se
    assumption_violation = None
    if error_term == ERROR_POOLED and interaction > 0:
        assumption_violation = (
            "POOLED_WITHIN_CELL_ERROR_ASSUMES_NO_INTERACTION_BUT_CV_INTERACTION_IS_NONZERO; "
            "the pooled test's SE omits the interaction, Type I error is inflated; "
            "use PAIRED_BLOCK_DIFFERENCES or INTERACTION_ADDITIVE instead"
        )
    exact_power = None
    power_certified = None
    if power is None:
        power_method = "NOT_APPLICABLE_FOR_PRECISION"
        status_exact = "NOT_APPLICABLE_FOR_PRECISION"
        detectable_method = (
            "EXACT_T_QUANTILE" if distribution == DISTRIBUTION_T else "NORMAL_APPROXIMATION"
        )
    elif distribution == DISTRIBUTION_T and target_kind == "EFFECT":
        if se == 0.0:
            exact_power = 1.0
        else:
            exact_power = exact_power_two_sided(target / se, df, alpha / comparisons)
        power_certified = exact_power >= power - 1e-9
        power_method = "EXACT_NONCENTRAL_T_NUMERICAL_INTEGRATION"
        status_exact = (
            "POWER_TARGET_MET_EXACT" if power_certified else "POWER_TARGET_NOT_MET_EXACT"
        )
        detectable_method = "T_QUANTILE_SUM_APPROXIMATION"
    else:
        power_method = "NORMAL_APPROXIMATION_NOT_EXACT"
        status_exact = "NORMAL_APPROXIMATION_ONLY_NO_EXACT_CERTIFICATION"
        detectable_method = "NORMAL_APPROXIMATION"

    if assumption_violation is not None:
        power_certified = False
        status_exact = "ASSUMPTION_VIOLATION_POOLED_ERROR_WITH_INTERACTION"
    assumptions = {
        ERROR_PAIRED: (
            "PAIRED_T_ON_WITHIN_BLOCK_DIFFERENCES; shared blocks; no additivity assumption; "
            "block main effect cancels"
        ),
        ERROR_POOLED: (
            "POOLED_WITHIN_CELL_ERROR; shared blocks; requires >=2 units per block per group; "
            "assumes no block-by-group interaction; type I error can be inflated if interaction exists"
        ),
        ERROR_INTERACTION: (
            "BLOCK_BY_GROUP_INTERACTION_AS_ERROR; one unit per block per group; uses the full "
            "group-by-block table; interaction is treated as error, so the test is conservative "
            "when interaction is present rather than assuming it is zero"
        ),
    }[error_term]
    return {
        "design_type": DESIGN_RANDOMIZED_BLOCK,
        "comparison": "WITHIN_BLOCK_TWO_GROUP_CONTRAST",
        "n_blocks": blocks,
        "n_groups": groups,
        "units_per_block_per_group": units,
        "total_independent_units_per_group": blocks * units,
        "df": df,
        "error_term": error_term,
        "assumption": assumptions,
        "assumption_violation": assumption_violation,
        "alpha": round(alpha, 12),
        "alpha_adjusted": round(alpha / comparisons, 12),
        "n_comparisons": comparisons,
        "multiple_comparison": (
            "NONE" if comparisons == 1 else "BONFERRONI_CONSERVATIVE; HOLM_NOT_IMPLEMENTED"
        ),
        "power": power,
        "power_status": "NOT_APPLICABLE_FOR_PRECISION" if power is None else "TARGET_POWER",
        "power_method": power_method,
        "exact_power_at_target": exact_power,
        "power_target_certified": power_certified,
        "status_exact": status_exact,
        "detectable_difference_method": detectable_method,
        "approximation_warning": (
            "status uses the (t_alpha + t_power) quantile-sum approximation; "
            "status_exact reports the exact noncentral-t power. At small df the "
            "approximation can overstate power; do not freeze n on 'POWER_TARGET_MET' "
            "unless power_target_certified is True or an independent exact/simulation "
            "check confirms it."
            if power is not None else None
        ),
        "distribution": distribution,
        "critical_value_sum": critical,
        "sigma_difference_fraction": se,
        "detectable_difference_fraction": detectable,
        "target": target,
        "target_kind": target_kind,
        "status": (
            "POWER_TARGET_MET" if met and target_kind == "EFFECT"
            else "PRECISION_TARGET_MET" if met and target_kind == "HALF_WIDTH"
            else "POWER_TARGET_NOT_MET" if target_kind == "EFFECT"
            else "PRECISION_TARGET_NOT_MET"
        ),
        "model": (
            "Var(difference)=2*CV_unit^2/(B*U)+2*CV_interaction^2/B; "
            "block main effect cancels; technical replicates averaged within unit"
        ),
        "block_effect": "CANCELLED_IN_WITHIN_BLOCK_CONTRAST",
        "material_batch_scope": "SINGLE_MATERIAL_BATCH_ONLY",
        "variance_component_identifiability": (
            "CONFOUNDED_AT_U1; cv_unit and cv_interaction are not separately estimable "
            "from one unit per cell; use their joint total or independent external estimates"
            if units == 1
            else "SEPARABLE_WITH_REPLICATED_CELLS_AND_ANOVA"
        ),
        "technical_replicates": "AVERAGED_WITHIN_UNIT; NOT_COUNTED_AS_N",
    }


def units_for_blocked_effect(
    cv_unit: float, effect_fraction: float, n_blocks: int, n_groups: int,
    *, units_per_block: int | None = None, cv_interaction: float = 0.0,
    alpha: float = 0.05, power: float = 0.8, n_comparisons: int = 1,
    error_term: str = ERROR_PAIRED, n_material_batches: int = 1,
    distribution: str = DISTRIBUTION_T, max_units: int = 10000,
) -> dict[str, Any]:
    """Units per block per group for a randomized-block two-group contrast.

    The primary inferential quantity is the **within-block difference** of two
    group means. The block main effect cancels, so ``cv_block`` is intentionally
    absent. ``cv_unit`` is the independent-preparation-unit SD inside one block;
    ``cv_interaction`` is the SD of any block-by-group interaction (0 only if
    the owner explicitly assumes none). With ``units_per_block=None`` the
    function searches for the smallest unit count that meets the target; with a
    fixed ``units_per_block`` it evaluates that design and reports
    ``POWER_TARGET_MET`` or ``POWER_TARGET_NOT_MET`` without inventing a number.

    The search itself uses the standard ``(t_alpha + t_power) * SE`` bracketing
    approximation. Every result also carries ``exact_power_at_target`` from a
    numerical noncentral-t integration and ``power_target_certified``. At very
    small df (for example B=3 paired, df=2) the approximation is mildly
    anti-conservative: ``B=3, U=5`` is labelled met by the approximation while
    exact power is about 0.780. **Do not freeze n on the approximate status**;
    require ``power_target_certified`` or an independent exact/simulation check.

    ``error_term`` selects the error df:

    ``n_groups`` has a term-specific meaning. For ``INTERACTION_ADDITIVE`` it
    must be the number of groups in the complete group-by-block table (k). For
    ``POOLED_WITHIN_CELL`` it is the number of groups whose within-cell
    variances are pooled; passing 2 pools only the two compared groups
    (df = 2*B*(U-1)), while passing the full k pools all cells
    (df = k*B*(U-1)). The two choices are not interchangeable and must match
    the SAP's pre-specified model.

    * ``PAIRED_BLOCK_DIFFERENCES`` (default, conservative): df = B - 1;
      contrast-specific and does not use the other groups.
    * ``POOLED_WITHIN_CELL``: df = k*B*(U-1); requires U >= 2; efficient but
      assumes no block-by-group interaction, so type I error can be inflated
      when interaction is present.
    * ``INTERACTION_ADDITIVE`` (block-by-group interaction as error):
      df = (B-1)*(k-1); requires U = 1 and the full group-by-block table;
      treats interaction as error and is conservative when interaction exists.

    More than one material batch is refused because no material-batch variance
    component exists in this model.
    """
    unit, interaction, blocks, groups, alpha, power, comparisons = _validate_blocked_inputs(
        cv_unit, cv_interaction, n_blocks, n_groups, alpha, power,
        n_comparisons, n_material_batches, distribution, error_term,
    )
    effect = _positive(effect_fraction, "effect_fraction")
    if units_per_block is not None:
        units = _int_at_least_one(units_per_block, "units_per_block")
        df = blocked_degrees_of_freedom(blocks, groups, units, error_term)
        se = blocked_difference_se(unit, interaction, blocks, units)
        detectable = _critical_sum(alpha / comparisons, power, df, distribution) * se
        return _blocked_result(
            unit=unit, interaction=interaction, blocks=blocks, groups=groups, units=units,
            alpha=alpha, power=power, comparisons=comparisons, distribution=distribution,
            error_term=error_term, target=effect, target_kind="EFFECT",
            met=detectable <= effect,
        )

    if error_term == ERROR_INTERACTION:
        start = end = 1
    elif error_term == ERROR_POOLED:
        start, end = 2, max_units
    else:
        start, end = 1, max_units
    if end < start:
        raise SampleSizeError("max_units is too small for the selected error term")

    # Detectability is non-increasing in U, so one evaluation at the ceiling
    # proves unreachability without scanning every unit count.
    df_end = blocked_degrees_of_freedom(blocks, groups, end, error_term)
    se_end = blocked_difference_se(unit, interaction, blocks, end)
    detectable_end = _critical_sum(alpha / comparisons, power, df_end, distribution) * se_end
    if detectable_end > effect:
        result = _blocked_result(
            unit=unit, interaction=interaction, blocks=blocks, groups=groups, units=end,
            alpha=alpha, power=power, comparisons=comparisons, distribution=distribution,
            error_term=error_term, target=effect, target_kind="EFFECT", met=False,
        )
        result.update({
            "units_per_block_per_group": None,
            "total_independent_units_per_group": None,
            "status": "UNREACHABLE_EFFECT_BELOW_DESIGN_RESOLUTION",
            "detectable_at_max_units": detectable_end,
            "max_units_evaluated": end,
        })
        return result

    for units in range(start, end + 1):
        df = blocked_degrees_of_freedom(blocks, groups, units, error_term)
        se = blocked_difference_se(unit, interaction, blocks, units)
        detectable = _critical_sum(alpha / comparisons, power, df, distribution) * se
        if detectable <= effect:
            return _blocked_result(
                unit=unit, interaction=interaction, blocks=blocks, groups=groups, units=units,
                alpha=alpha, power=power, comparisons=comparisons, distribution=distribution,
                error_term=error_term, target=effect, target_kind="EFFECT", met=True,
            )

    raise SampleSizeError("no unit count met the target despite the ceiling check; internal error")


def units_for_blocked_precision(
    cv_unit: float, target_half_width_fraction: float, n_blocks: int, n_groups: int,
    *, units_per_block: int | None = None, cv_interaction: float = 0.0,
    confidence: float = 0.95, n_comparisons: int = 1,
    error_term: str = ERROR_PAIRED, n_material_batches: int = 1,
    distribution: str = DISTRIBUTION_T, max_units: int = 10000,
) -> dict[str, Any]:
    """Units per block per group for a target half-width of a group difference.

    This is the half-width of the **difference between two group means**, not
    of a single group mean. It uses the same randomized-block variance as
    :func:`units_for_blocked_effect`; the confidence level is ``confidence``
    (the CLI maps ``--alpha`` to ``1 - confidence``).
    """
    if not 0.5 < float(confidence) < 1:
        raise SampleSizeError("confidence must be between 0.5 and 1")
    alpha = 1.0 - float(confidence)
    unit, interaction, blocks, groups, alpha, power, comparisons = _validate_blocked_inputs(
        cv_unit, cv_interaction, n_blocks, n_groups, alpha, 0.8,
        n_comparisons, n_material_batches, distribution, error_term,
    )
    target = _positive(target_half_width_fraction, "target_half_width_fraction")

    def evaluate(units: int) -> tuple[int, float, float]:
        df = blocked_degrees_of_freedom(blocks, groups, units, error_term)
        se = blocked_difference_se(unit, interaction, blocks, units)
        critical = (
            student_t_ppf(1.0 - alpha / comparisons / 2.0, df)
            if distribution == DISTRIBUTION_T
            else _z(1.0 - alpha / comparisons)
        )
        return df, se, critical * se

    if units_per_block is not None:
        units = _int_at_least_one(units_per_block, "units_per_block")
        _, _, half_width = evaluate(units)
        result = _blocked_result(
            unit=unit, interaction=interaction, blocks=blocks, groups=groups, units=units,
            alpha=alpha, power=None, comparisons=comparisons, distribution=distribution,
            error_term=error_term, target=target, target_kind="HALF_WIDTH",
            met=half_width <= target,
        )
        result["half_width_fraction"] = half_width
        return result

    start = 2 if error_term == ERROR_POOLED else 1
    end = 1 if error_term == ERROR_INTERACTION else max_units
    _, _, half_width_end = evaluate(end)
    if half_width_end > target:
        result = _blocked_result(
            unit=unit, interaction=interaction, blocks=blocks, groups=groups, units=end,
            alpha=alpha, power=None, comparisons=comparisons, distribution=distribution,
            error_term=error_term, target=target, target_kind="HALF_WIDTH", met=False,
        )
        result.update({
            "units_per_block_per_group": None,
            "total_independent_units_per_group": None,
            "status": "UNREACHABLE_PRECISION_BELOW_DESIGN_RESOLUTION",
            "half_width_at_max_units": half_width_end,
            "max_units_evaluated": end,
        })
        return result

    for units in range(start, end + 1):
        df, _, half_width = evaluate(units)
        if half_width <= target:
            result = _blocked_result(
                unit=unit, interaction=interaction, blocks=blocks, groups=groups, units=units,
                alpha=alpha, power=None, comparisons=comparisons, distribution=distribution,
                error_term=error_term, target=target, target_kind="HALF_WIDTH", met=True,
            )
            result["half_width_fraction"] = half_width
            return result

    raise SampleSizeError("no unit count met the target despite the ceiling check; internal error")
