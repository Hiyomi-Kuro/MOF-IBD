"""Input-driven sample-size sensitivity for the UPA Stage 1 design.

Nothing in this module supplies a laboratory variance. Every CV, effect size and
precision target must be entered by the design owner from a real pilot or
pre-registered assumption. The module only performs the arithmetic and labels
the assumptions it used; it never certifies a sample size as scientifically
adequate and never treats technical injections as independent units.

Variance model (relative to the group mean):
    Var(mean) = CV_between^2 / n_batches + CV_within^2 / (n_batches * n_units)

where ``n_units`` is the number of independent preparation units per batch and
``CV_within`` is the unit-to-unit CV inside one batch. Technical replicates are
averaged before this model is applied; they do not enter the variance model.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from typing import Any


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


def _z(confidence: float) -> float:
    if not 0.5 < confidence < 1:
        raise SampleSizeError("confidence must be between 0.5 and 1")
    return statistics.NormalDist().inv_cdf(1.0 - (1.0 - confidence) / 2.0)


def variance_of_mean(cv_within: float, cv_between: float, n_batches: int, n_units: int) -> float:
    """Relative variance of a group mean under the two-level model."""
    if n_batches < 1 or n_units < 1:
        raise SampleSizeError("n_batches and n_units must be at least 1")
    return (cv_between ** 2) / n_batches + (cv_within ** 2) / (n_batches * n_units)


def units_for_precision(
    cv_within: float, cv_between: float, target_half_width_fraction: float,
    *, n_batches: int = 1, confidence: float = 0.95,
) -> dict[str, Any]:
    """Smallest independent-unit count per batch for a target CI half-width."""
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
                "model": "Var(mean)=CV_between^2/n_batches+CV_within^2/(n_batches*n_units)",
                "technical_replicates": "AVERAGED_WITHIN_UNIT; NOT_COUNTED_AS_N",
            }
    raise SampleSizeError("required units exceed 10000; the design assumptions are not realistic")


def units_for_effect(
    cv_within: float, cv_between: float, effect_fraction: float,
    *, n_batches: int = 1, alpha: float = 0.05, power: float = 0.8,
) -> dict[str, Any]:
    """Independent units per group for a two-sided two-group mean difference."""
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
    """Effect-size sensitivity at one variance assumption pair."""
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
