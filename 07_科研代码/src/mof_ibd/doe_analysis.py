"""Validate and fit the project's three-factor Box–Behnken DOE.

The importer accepts the existing randomized 15-run matrix plus measured
responses. It never creates responses or fits a model when values are absent.
The regression uses coded factors and a full quadratic model with modified
Gram–Schmidt QR least squares; no third-party package is required.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any


SEED = 20261023
EXPECTED_ROWS = 15
FACTOR_CODES = ("A_coded", "B_coded", "C_coded")
FACTOR_VALUES = {
    "A_coded": {-1: 0.10, 0: 0.30, 1: 0.50},
    "B_coded": {-1: 10.0, 0: 30.0, 1: 50.0},
    "C_coded": {-1: 1.0, 0: 3.0, 1: 5.0},
}
RESPONSE_COLUMNS = (
    "complete_upa_loading_mg_g",
    "ee_percent",
    "complete_upa_mass_recovery_percent",
    "loading_intact_upa_percent",
)
RESPONSE_NAMES = {
    "complete_upa_loading_mg_g": "完整UPA载药量 (mg/g)",
    "ee_percent": "包封率 EE (%)",
    "complete_upa_mass_recovery_percent": "完整UPA质量回收 (%)",
    "loading_intact_upa_percent": "载药中完整UPA比例 (%)",
}
REQUIRED_COLUMNS = (
    "run_order", "standard_order", "block", *FACTOR_CODES,
    "upa_mof_ratio_g_g", "ethanol_vol_pct", "contact_time_h",
)
QUADRATIC_TERMS = (
    "intercept", "A", "B", "C", "AB", "AC", "BC", "A2", "B2", "C2",
)
BASE_BBD = (
    (-1, -1, 0), (-1, 1, 0), (1, -1, 0), (1, 1, 0),
    (-1, 0, -1), (-1, 0, 1), (1, 0, -1), (1, 0, 1),
    (0, -1, -1), (0, -1, 1), (0, 1, -1), (0, 1, 1),
    (0, 0, 0), (0, 0, 0), (0, 0, 0),
)


class DoeInputError(ValueError):
    """Raised when an imported design or response cannot be analyzed."""


def _int32(value: int) -> int:
    value &= 0xFFFFFFFF
    return value if value < 0x80000000 else value - 0x100000000


def _seeded_random(seed: int):
    state = seed & 0xFFFFFFFF

    def random() -> float:
        nonlocal state
        state = (state + 0x6D2B79F5) & 0xFFFFFFFF
        t = state
        t = _int32((t ^ ((t & 0xFFFFFFFF) >> 15)) * (t | 1))
        mix = _int32(((t & 0xFFFFFFFF) ^ ((t & 0xFFFFFFFF) >> 7)) * (t | 61))
        t = _int32(t ^ _int32(t + mix))
        return (((t & 0xFFFFFFFF) ^ ((t & 0xFFFFFFFF) >> 14)) & 0xFFFFFFFF) / 4294967296.0

    return random


def expected_randomized_matrix(seed: int = SEED) -> list[tuple[int, tuple[int, int, int]]]:
    """Return (standard order, coded factors) in the source builder's run order."""
    items = [(i + 1, point) for i, point in enumerate(BASE_BBD)]
    random = _seeded_random(seed)
    for i in range(len(items) - 1, 0, -1):
        j = math.floor(random() * (i + 1))
        items[i], items[j] = items[j], items[i]
    return items


def _number(row: dict[str, str], key: str, line: int, *, required: bool = True) -> float | None:
    raw = (row.get(key) or "").strip()
    if raw == "":
        if required:
            raise DoeInputError(f"CSV row {line}: {key} is required")
        return None
    try:
        result = float(raw)
    except ValueError as exc:
        raise DoeInputError(f"CSV row {line}: {key} must be numeric, got {raw!r}") from exc
    if not math.isfinite(result):
        raise DoeInputError(f"CSV row {line}: {key} must be finite")
    return result


def read_doe_csv(path: str | Path) -> list[dict[str, str]]:
    source = Path(path)
    if not source.is_file():
        raise DoeInputError(f"input CSV does not exist: {source}")
    with source.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = reader.fieldnames or []
        missing = sorted(set(REQUIRED_COLUMNS) - set(headers))
        if missing:
            raise DoeInputError(f"missing required DOE columns: {', '.join(missing)}")
        rows = [
            {str(key): (value or "").strip() for key, value in row.items() if key is not None}
            for row in reader
            if any((value or "").strip() for value in row.values())
        ]
    return rows


def validate_doe_rows(rows: list[dict[str, str]], seed: int = SEED) -> dict[str, Any]:
    if len(rows) != EXPECTED_ROWS:
        raise DoeInputError(f"expected {EXPECTED_ROWS} DOE runs; received {len(rows)}")
    run_orders: list[int] = []
    standard_orders: list[int] = []
    coded_points: list[tuple[int, int, int]] = []
    centers = 0
    for index, row in enumerate(rows, start=2):
        run = _number(row, "run_order", index)
        standard = _number(row, "standard_order", index)
        assert run is not None and standard is not None
        if not run.is_integer() or not standard.is_integer():
            raise DoeInputError(f"CSV row {index}: run_order and standard_order must be integers")
        run_orders.append(int(run))
        standard_orders.append(int(standard))
        codes: list[int] = []
        for factor in FACTOR_CODES:
            value = _number(row, factor, index)
            assert value is not None
            if value not in (-1, 0, 1):
                raise DoeInputError(f"CSV row {index}: {factor} must be -1, 0 or 1")
            codes.append(int(value))
        point = tuple(codes)
        coded_points.append(point)  # type: ignore[arg-type]
        if point == (0, 0, 0):
            centers += 1
        elif sum(code != 0 for code in point) != 2:
            raise DoeInputError(f"CSV row {index}: not a 3-factor Box–Behnken edge point: {point}")
        actual_columns = {
            "A_coded": "upa_mof_ratio_g_g",
            "B_coded": "ethanol_vol_pct",
            "C_coded": "contact_time_h",
        }
        for factor, code in zip(FACTOR_CODES, point):
            actual = _number(row, actual_columns[factor], index)
            expected = FACTOR_VALUES[factor][code]
            assert actual is not None
            if not math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-9):
                raise DoeInputError(
                    f"CSV row {index}: actual value for {factor} is {actual:g}; coded level {code} requires {expected:g}"
                )
        if (row.get("block") or "").strip() != "主DOE":
            raise DoeInputError(f"CSV row {index}: unexpected block; expected 主DOE")

    if sorted(run_orders) != list(range(1, EXPECTED_ROWS + 1)):
        raise DoeInputError("run_order must be a unique permutation of 1..15")
    if sorted(standard_orders) != list(range(1, EXPECTED_ROWS + 1)):
        raise DoeInputError("standard_order must be a unique permutation of 1..15")
    if centers != 3:
        raise DoeInputError(f"expected 3 replicated center points; found {centers}")
    expected_run_order = expected_randomized_matrix(seed)
    actual_pairs = list(zip(standard_orders, coded_points))
    if actual_pairs != expected_run_order:
        raise DoeInputError(
            f"run matrix does not reproduce the registered seed {seed}; check run order or factor codes"
        )
    return {
        "status": "DESIGN_VALID",
        "runs": len(rows),
        "factor_codes": list(FACTOR_CODES),
        "center_points": centers,
        "seed": seed,
        "randomized_standard_order": [standard for standard, _ in expected_run_order],
        "responses": {
            response: {
                "observed": sum(bool((row.get(response) or "").strip()) for row in rows),
                "missing": sum(not bool((row.get(response) or "").strip()) for row in rows),
            }
            for response in RESPONSE_COLUMNS
        },
        "model_fit": "NOT_RUN_NO_RESPONSE_SELECTED",
    }


def _quadratic_row(row: dict[str, str], line: int) -> list[float]:
    a, b, c = (_number(row, key, line) for key in FACTOR_CODES)
    assert a is not None and b is not None and c is not None
    return [1.0, a, b, c, a * b, a * c, b * c, a * a, b * b, c * c]


def _dot(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right))


def _qr_least_squares(matrix: list[list[float]], response: list[float]) -> list[float]:
    n = len(matrix)
    p = len(matrix[0])
    columns = [[matrix[i][j] for i in range(n)] for j in range(p)]
    q_columns: list[list[float]] = []
    r = [[0.0 for _ in range(p)] for _ in range(p)]
    for j, source in enumerate(columns):
        v = source[:]
        for _ in range(2):
            for k, q in enumerate(q_columns):
                correction = _dot(q, v)
                r[k][j] += correction
                v = [value - correction * basis for value, basis in zip(v, q)]
        norm = math.sqrt(_dot(v, v))
        if norm <= 1e-12:
            raise DoeInputError("quadratic design matrix is rank deficient")
        r[j][j] = norm
        q_columns.append([value / norm for value in v])
    qty = [_dot(q, response) for q in q_columns]
    beta = [0.0] * p
    for i in range(p - 1, -1, -1):
        beta[i] = (qty[i] - sum(r[i][j] * beta[j] for j in range(i + 1, p))) / r[i][i]
    return beta


def fit_quadratic(rows: list[dict[str, str]], response_column: str) -> dict[str, Any]:
    if response_column not in RESPONSE_COLUMNS:
        raise DoeInputError(f"response must be one of: {', '.join(RESPONSE_COLUMNS)}")
    design = validate_doe_rows(rows)
    response: list[float] = []
    matrix: list[list[float]] = []
    missing: list[int] = []
    for i, row in enumerate(rows, start=2):
        raw = (row.get(response_column) or "").strip()
        if raw == "":
            missing.append(i - 1)
            continue
        value = _number(row, response_column, i)
        assert value is not None
        response.append(value)
        matrix.append(_quadratic_row(row, i))
    if missing:
        raise DoeInputError(
            f"refusing regression: response {response_column} is missing for run(s) {missing}; no imputation is performed"
        )
    if len(response) < len(QUADRATIC_TERMS):
        raise DoeInputError("refusing regression: fewer observations than quadratic model coefficients")
    coefficients = _qr_least_squares(matrix, response)
    fitted = [_dot(x, coefficients) for x in matrix]
    residuals = [observed - estimate for observed, estimate in zip(response, fitted)]
    mean = sum(response) / len(response)
    sse = sum(error * error for error in residuals)
    sst = sum((value - mean) ** 2 for value in response)
    r_squared = 1.0 if sst == 0.0 and sse <= 1e-24 else (1.0 - sse / sst if sst > 0.0 else None)
    residual_df = len(response) - len(QUADRATIC_TERMS)
    pure_error_sse = 0.0
    centers = [value for row, value in zip(rows, response) if tuple(int(float(row[key])) for key in FACTOR_CODES) == (0, 0, 0)]
    if centers:
        center_mean = sum(centers) / len(centers)
        pure_error_sse = sum((value - center_mean) ** 2 for value in centers)
    pure_error_df = max(0, len(centers) - 1)
    lof_df = max(0, residual_df - pure_error_df)
    lack_of_fit_sse = max(0.0, sse - pure_error_sse)
    lack_of_fit_f = None
    if pure_error_df > 0 and lof_df > 0 and pure_error_sse > 1e-24:
        lack_of_fit_f = (lack_of_fit_sse / lof_df) / (pure_error_sse / pure_error_df)
    return {
        "status": "QUADRATIC_MODEL_FIT_TO_USER_SUPPLIED_RESPONSE",
        "response_column": response_column,
        "response_name": RESPONSE_NAMES[response_column],
        "design_status": design["status"],
        "n": len(response),
        "model": "coded full quadratic: intercept, A, B, C, AB, AC, BC, A2, B2, C2",
        "coefficients": dict(zip(QUADRATIC_TERMS, coefficients)),
        "r_squared": r_squared,
        "sse": sse,
        "residual_df": residual_df,
        "rmse": math.sqrt(sse / residual_df) if residual_df > 0 else None,
        "lack_of_fit": {
            "sse": lack_of_fit_sse,
            "df": lof_df,
            "pure_error_sse_from_three_centers": pure_error_sse,
            "pure_error_df": pure_error_df,
            "f_ratio_without_p_value": lack_of_fit_f,
        },
        "run_diagnostics": [
            {"run_order": int(float(row["run_order"])), "observed": obs, "fitted": fit, "residual": err}
            for row, obs, fit, err in zip(rows, response, fitted, residuals)
        ],
        "interpretation_limit": "model fit only; validation, method qualification, randomization fidelity, and study replication remain required",
    }


def analyze_doe_csv(path: str | Path, response_column: str | None = None, seed: int = SEED) -> dict[str, Any]:
    rows = read_doe_csv(path)
    validation = validate_doe_rows(rows, seed)
    if response_column is None:
        return validation
    return fit_quadratic(rows, response_column)


__all__ = [
    "DoeInputError", "RESPONSE_COLUMNS", "SEED", "analyze_doe_csv",
    "expected_randomized_matrix", "fit_quadratic", "read_doe_csv", "validate_doe_rows",
]
