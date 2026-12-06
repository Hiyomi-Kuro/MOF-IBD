"""Mass correction for well-mixed serial release sampling with replenishment."""
from __future__ import annotations

from math import isfinite
from typing import Mapping, Sequence


class SerialSamplingError(ValueError):
    """Raised when serial sampling records are incomplete or inconsistent."""


def _value(row: Mapping[str, object], key: str, row_number: int, *, blank_ok: bool = False) -> float | None:
    raw = row.get(key)
    if raw is None or str(raw).strip() == "":
        if blank_ok:
            return None
        raise SerialSamplingError(f"row {row_number}: {key} is required; blank is not zero")
    try:
        number = float(str(raw).strip())
    except (TypeError, ValueError) as exc:
        raise SerialSamplingError(f"row {row_number}: {key} must be numeric, got {raw!r}") from exc
    if not isfinite(number):
        raise SerialSamplingError(f"row {row_number}: {key} must be finite")
    return number


def _normalized_unit(row: Mapping[str, object], key: str, default: str) -> str:
    raw = row.get(key)
    return default if raw is None or str(raw).strip() == "" else str(raw).strip()


def _concentration_factor_to_mg_ml(unit: str, row_number: int) -> float:
    normalized = unit.strip().replace("μ", "µ").replace(" ", "").lower()
    factors = {
        "mg/ml": 1.0, "mg/l": 0.001,
        "ug/ml": 0.001, "µg/ml": 0.001, "mcg/ml": 0.001,
        "ug/l": 0.000001, "µg/l": 0.000001, "mcg/l": 0.000001,
        "ng/ml": 0.000001, "ng/l": 0.000000001,
    }
    try:
        return factors[normalized]
    except KeyError as exc:
        raise SerialSamplingError(f"row {row_number}: unsupported concentration unit {unit!r}") from exc


def _volume_factor_to_ml(unit: str, row_number: int) -> float:
    normalized = unit.strip().replace("μ", "µ").replace(" ", "").lower()
    factors = {"ml": 1.0, "l": 1000.0, "ul": 0.001, "µl": 0.001}
    try:
        return factors[normalized]
    except KeyError as exc:
        raise SerialSamplingError(f"row {row_number}: unsupported volume unit {unit!r}") from exc


def _mass_factor_to_mg(unit: str, row_number: int) -> float:
    normalized = unit.strip().replace("μ", "µ").replace(" ", "").lower()
    factors = {"mg": 1.0, "ug": 0.001, "µg": 0.001, "mcg": 0.001, "g": 1000.0, "ng": 0.000001}
    try:
        return factors[normalized]
    except KeyError as exc:
        raise SerialSamplingError(f"row {row_number}: unsupported mass unit {unit!r}") from exc


def _concentration_interval(
    row: Mapping[str, object], point_field: str, status_field: str, loq_field: str, row_number: int,
    *, point_unit_field: str, loq_unit_field: str, lod_field: str, lod_unit_field: str,
) -> tuple[float, float]:
    status = str(row.get(status_field, "")).strip().lower()
    point_factor = _concentration_factor_to_mg_ml(_normalized_unit(row, point_unit_field, "mg/mL"), row_number)
    loq_factor = _concentration_factor_to_mg_ml(_normalized_unit(row, loq_unit_field, "mg/mL"), row_number)
    if status == "quantified":
        point = _value(row, point_field, row_number)
        assert point is not None
        point *= point_factor
        if point <= 0:
            raise SerialSamplingError(f"row {row_number}: {point_field} must be positive; use zero_reported for an exact zero")
        loq = _value(row, loq_field, row_number, blank_ok=True)
        if loq is not None:
            loq *= loq_factor
        if loq is not None and (loq <= 0 or point < loq):
            raise SerialSamplingError(f"row {row_number}: {point_field} is below its stated LOQ; set status to below_loq")
        return point, point
    if status == "below_loq":
        point = _value(row, point_field, row_number, blank_ok=True)
        loq = _value(row, loq_field, row_number)
        assert loq is not None
        if point is not None:
            raise SerialSamplingError(f"row {row_number}: leave {point_field} blank when status is below_loq")
        if loq <= 0:
            raise SerialSamplingError(f"row {row_number}: {loq_field} must be positive for below_loq")
        return 0.0, loq * loq_factor
    if status == "below_lod":
        point = _value(row, point_field, row_number, blank_ok=True)
        if point is not None:
            raise SerialSamplingError(f"row {row_number}: leave {point_field} blank when status is below_lod")
        lod = _value(row, lod_field, row_number)
        loq = _value(row, loq_field, row_number)
        assert lod is not None and loq is not None
        lod *= _concentration_factor_to_mg_ml(_normalized_unit(row, lod_unit_field, "mg/mL"), row_number)
        loq *= loq_factor
        if lod <= 0 or loq <= 0 or lod > loq:
            raise SerialSamplingError(f"row {row_number}: below_lod requires 0 < LOD <= LOQ")
        return 0.0, lod
    if status == "zero_reported":
        point = _value(row, point_field, row_number)
        loq = _value(row, loq_field, row_number)
        assert point is not None and loq is not None
        if point != 0 or loq <= 0:
            raise SerialSamplingError(f"row {row_number}: zero_reported requires point value 0 and positive LOQ")
        return 0.0, loq * loq_factor
    raise SerialSamplingError(
        f"row {row_number}: {status_field} must be quantified, below_lod, below_loq, or zero_reported; missing is refused"
    )


def correct_serial_sampling(rows: Sequence[Mapping[str, object]]) -> list[dict[str, object]]:
    """Calculate cumulative net released mass for one continuous vessel series.

    Each concentration and vessel volume is measured immediately before the
    current aliquot is withdrawn. Drug in prior aliquots is added back to the
    liquid mass at the current timepoint. Drug introduced by prior replacement
    medium is subtracted. The current row's aliquot and replenishment affect
    the next timepoint, not the current snapshot.
    """
    if not rows:
        raise SerialSamplingError("no serial sampling rows supplied")

    series_id = str(rows[0].get("series_id", "")).strip()
    if not series_id:
        raise SerialSamplingError("row 1: series_id is required")
    stage_id = str(rows[0].get("stage_id", "")).strip()

    prior_sample_lower = 0.0
    prior_sample_upper = 0.0
    prior_replacement_lower = 0.0
    prior_replacement_upper = 0.0
    baseline_lower = 0.0
    baseline_upper = 0.0
    previous_time: float | None = None
    previous_volume: float | None = None
    previous_sample_volume = 0.0
    previous_replacement_volume = 0.0
    corrected: list[dict[str, object]] = []

    for index, row in enumerate(rows, start=1):
        row_series = str(row.get("series_id", "")).strip()
        if row_series != series_id:
            raise SerialSamplingError(f"row {index}: series_id {row_series!r} does not match {series_id!r}")
        if not str(row.get("timepoint_id", "")).strip():
            raise SerialSamplingError(f"row {index}: timepoint_id is required")
        if not str(row.get("stage_id", "")).strip():
            raise SerialSamplingError(f"row {index}: stage_id is required")

        row_stage = str(row.get("stage_id", "")).strip()
        if row_stage != stage_id:
            raise SerialSamplingError(
                f"row {index}: stage_id changed within one series; start a new series_id with a new baseline at each stage transition"
            )
        time = _value(row, "time_min", index)
        vessel_unit = _normalized_unit(row, "vessel_volume_unit", "mL")
        sample_unit = _normalized_unit(row, "sample_volume_unit", vessel_unit)
        replacement_unit = _normalized_unit(row, "replacement_volume_unit", vessel_unit)
        vessel_raw = _value(row, "vessel_volume_before_sample_ml", index)
        sample_raw = _value(row, "sample_volume_ml", index)
        replacement_raw = _value(row, "replacement_volume_ml", index)
        vessel_factor = _volume_factor_to_ml(vessel_unit, index)
        sample_factor = _volume_factor_to_ml(sample_unit, index)
        replacement_factor = _volume_factor_to_ml(replacement_unit, index)
        volume = vessel_raw * vessel_factor
        sample_volume = sample_raw * sample_factor
        replacement_volume = replacement_raw * replacement_factor
        concentration_lower, concentration_upper = _concentration_interval(
            row, "upa_concentration_mg_ml", "measurement_status", "loq_mg_ml", index,
            point_unit_field="upa_concentration_unit", loq_unit_field="loq_unit",
            lod_field="lod_value", lod_unit_field="lod_unit",
        )
        replacement_lower, replacement_upper = _concentration_interval(
            row, "replacement_upa_concentration_mg_ml", "replacement_measurement_status",
            "replacement_loq_mg_ml", index,
            point_unit_field="replacement_upa_concentration_unit", loq_unit_field="replacement_loq_unit",
            lod_field="replacement_lod_value", lod_unit_field="replacement_lod_unit",
        )
        base_lower = _value(row, "baseline_liquid_upa_lower_mg", index, blank_ok=True)
        base_upper = _value(row, "baseline_liquid_upa_upper_mg", index, blank_ok=True)
        baseline_unit = _normalized_unit(row, "baseline_liquid_upa_unit", "mg")
        baseline_factor = _mass_factor_to_mg(baseline_unit, index)
        base_lower = base_lower * baseline_factor if base_lower is not None else None
        base_upper = base_upper * baseline_factor if base_upper is not None else None

        assert time is not None
        if time < 0 or volume <= 0 or sample_volume < 0:
            raise SerialSamplingError(f"row {index}: time/sample volume must be nonnegative and vessel volume positive")
        if replacement_volume < 0:
            raise SerialSamplingError(f"row {index}: replacement volume must be nonnegative")
        if sample_volume > volume + 1e-9:
            raise SerialSamplingError(f"row {index}: sampled volume exceeds vessel volume")
        if previous_time is not None and time <= previous_time:
            raise SerialSamplingError(f"row {index}: time_min must increase strictly within a series")
        if index == 1:
            if base_lower is None or base_upper is None:
                raise SerialSamplingError("row 1: both baseline liquid UPA mass bounds are required")
            if base_lower < 0 or base_upper < base_lower:
                raise SerialSamplingError("row 1: baseline mass bounds must be nonnegative and ordered")
            baseline_lower, baseline_upper = base_lower, base_upper
        elif base_lower is not None or base_upper is not None:
            raise SerialSamplingError(f"row {index}: baseline mass bounds belong only on the first row")

        if index == 1:
            expected_volume = volume
            volume_delta = 0.0
        else:
            assert previous_volume is not None
            expected_volume = previous_volume - previous_sample_volume + previous_replacement_volume
            volume_delta = volume - expected_volume

        liquid_lower = concentration_lower * volume
        liquid_upper = concentration_upper * volume
        net_released_lower = liquid_lower + prior_sample_lower - baseline_upper - prior_replacement_upper
        net_released_upper = liquid_upper + prior_sample_upper - baseline_lower - prior_replacement_lower
        result = dict(row)
        result.update({
            "vessel_volume_input_value": vessel_raw,
            "vessel_volume_input_unit": vessel_unit,
            "sample_volume_input_value": sample_raw,
            "sample_volume_input_unit": sample_unit,
            "replacement_volume_input_value": replacement_raw,
            "replacement_volume_input_unit": replacement_unit,
            "vessel_volume_before_sample_ml": volume,
            "sample_volume_ml": sample_volume,
            "replacement_volume_ml": replacement_volume,
            "upa_concentration_lower_mg_ml": concentration_lower,
            "upa_concentration_upper_mg_ml": concentration_upper,
            "replacement_upa_concentration_lower_mg_ml": replacement_lower,
            "replacement_upa_concentration_upper_mg_ml": replacement_upper,
            "baseline_liquid_upa_lower_mg_normalized": baseline_lower,
            "baseline_liquid_upa_upper_mg_normalized": baseline_upper,
            "current_liquid_upa_lower_mg": liquid_lower,
            "current_liquid_upa_upper_mg": liquid_upper,
            "prior_sampled_upa_lower_mg": prior_sample_lower,
            "prior_sampled_upa_upper_mg": prior_sample_upper,
            "prior_replacement_upa_lower_mg": prior_replacement_lower,
            "prior_replacement_upa_upper_mg": prior_replacement_upper,
            "expected_vessel_volume_before_sample_ml": expected_volume,
            "volume_balance_delta_ml": volume_delta,
            "cumulative_net_released_upa_lower_mg": net_released_lower,
            "cumulative_net_released_upa_upper_mg": net_released_upper,
            "correction_assumption": "well_mixed; current concentration represents withdrawn aliquot; below-LOQ concentration uses [0, LOQ]",
        })
        corrected.append(result)

        prior_sample_lower += concentration_lower * sample_volume
        prior_sample_upper += concentration_upper * sample_volume
        prior_replacement_lower += replacement_lower * replacement_volume
        prior_replacement_upper += replacement_upper * replacement_volume
        previous_time = time
        previous_volume = volume
        previous_sample_volume = sample_volume
        previous_replacement_volume = replacement_volume

    return corrected
