"""Auditable UPA process mass-balance calculations from explicitly measured CSV data.

No values are imputed from empty cells. The input CSVs are experimental records;
synthetic values belong in unit tests only. Amounts are reported as UPA free-base
equivalents so that parent drug and identified degradants can share a mass-balance
denominator when their molar-equivalence factors are supported by the analytical
method.
"""
from __future__ import annotations

import csv
import math
import statistics
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


UPA_ANHYDROUS_MW_G_MOL = 380.38
UPA_HEMIHYDRATE_MW_G_MOL = 389.38

TEMPLATE_HEADERS: dict[str, tuple[str, ...]] = {
    "samples": (
        "sample_id", "batch_id", "material", "process_replicate",
        "initial_mass_mg", "initial_mass_unit", "drug_form", "assay_fraction", "assay_basis",
        "initial_mass_sd_mg", "initial_mass_sd_unit", "assay_fraction_sd", "carrier_mass_mg",
        "carrier_mass_unit", "carrier_mass_sd_mg", "carrier_mass_sd_unit", "curve_id",
        "expected_fraction_ids", "expected_analytes",
        # Phase 31 design-identity columns. They are optional on read so that
        # historical CSVs remain readable; aggregate statistics stay disabled
        # until every row declares a verifiable independent unit.
        "material_batch_id", "group_id", "timepoint_id", "independent_unit_id",
        "carrier_mass_basis",
    ),
    "calibration": (
        "curve_id", "analyte", "concentration_value", "concentration_unit",
        "peak_area", "standard_replicate_id",
    ),
    "measurements": (
        "sample_id", "fraction_id", "fraction_class", "analyte", "analyte_role",
        "analyte_kind", "quantitation_basis", "measurement_status", "technical_replicate_id",
        "concentration_value", "concentration_unit", "concentration_sd",
        "peak_area", "area_sd", "dilution_factor", "dilution_factor_sd",
        "fraction_volume_ml", "fraction_volume_unit", "fraction_volume_sd_ml",
        "fraction_volume_sd_unit", "lod_value", "lod_unit", "loq_value", "loq_unit",
        "upa_equivalent_factor", "quality_note",
        "raw_measured_value", "recovery_correction_id",
    ),
}

REQUIRED_TEMPLATE_HEADERS: dict[str, tuple[str, ...]] = {
    "samples": tuple(header for header in TEMPLATE_HEADERS["samples"] if header not in {
        "initial_mass_unit", "initial_mass_sd_unit", "carrier_mass_unit", "carrier_mass_sd_unit",
        "material_batch_id", "group_id", "timepoint_id", "independent_unit_id", "carrier_mass_basis",
    }),
    "calibration": TEMPLATE_HEADERS["calibration"],
    "measurements": tuple(header for header in TEMPLATE_HEADERS["measurements"] if header not in {
        "analyte_kind", "fraction_volume_unit", "fraction_volume_sd_unit", "lod_value", "lod_unit",
        "raw_measured_value", "recovery_correction_id",
    }),
}

DESIGN_IDENTITY_FIELDS = ("material_batch_id", "batch_id", "group_id", "timepoint_id", "independent_unit_id")
CARRIER_MASS_BASES = {"dry", "wet"}

FRACTION_CLASSES = {
    "bound_solid", "supernatant", "wash", "precipitate", "filter_rinse",
    "vessel_rinse", "other",
}


class QualityBalanceError(ValueError):
    """Raised when required experimental inputs are absent or inconsistent."""


@dataclass(frozen=True)
class CalibrationFit:
    curve_id: str
    analyte: str
    slope: float
    intercept: float
    r_squared: float
    n_points: int
    n_levels: int
    min_level_mg_ml: float
    max_level_mg_ml: float
    residual_variance: float
    variance_slope: float
    variance_intercept: float
    covariance_slope_intercept: float

    def concentration(self, peak_area: float, area_sd: float | None = None) -> tuple[float, float]:
        """Invert the unweighted least-squares curve; return concentration and SD."""
        if not math.isfinite(peak_area):
            raise QualityBalanceError("peak_area must be finite")
        concentration = (peak_area - self.intercept) / self.slope
        if concentration < 0 or not math.isfinite(concentration):
            raise QualityBalanceError("peak area maps to a negative or invalid concentration")
        # First-order inverse-prediction uncertainty from calibration residuals and,
        # when supplied, the measured response uncertainty.
        m = self.slope
        c = concentration
        variance = (
            self.variance_intercept / (m * m)
            + c * c * self.variance_slope / (m * m)
            + 2.0 * c * self.covariance_slope_intercept / (m * m)
        )
        if area_sd is not None:
            variance += (area_sd / m) ** 2
        return concentration, math.sqrt(max(variance, 0.0))


@dataclass
class AnalysisOutput:
    sample_results: list[dict[str, Any]]
    fraction_results: list[dict[str, Any]]
    measurement_details: list[dict[str, Any]]
    batch_statistics: list[dict[str, Any]]
    between_batch_statistics: list[dict[str, Any]]
    calibration_results: list[dict[str, Any]]


def _read_csv(path: Path, required_headers: Iterable[str], *, allow_empty: bool = False) -> list[dict[str, str]]:
    if not path.exists():
        raise QualityBalanceError(f"file does not exist: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = reader.fieldnames or []
        missing = sorted(set(required_headers) - set(headers))
        if missing:
            raise QualityBalanceError(f"{path.name}: missing CSV columns: {', '.join(missing)}")
        rows = [
            {str(k): (v or "").strip() for k, v in row.items() if k is not None}
            for row in reader
            if any((v or "").strip() for v in row.values())
        ]
    if not rows and not allow_empty:
        raise QualityBalanceError(f"未测: {path.name} contains no data rows; calculation refused")
    return rows


def _text(row: dict[str, str], key: str, context: str, *, required: bool = True) -> str | None:
    value = row.get(key, "").strip()
    if not value:
        if required:
            raise QualityBalanceError(f"{context}: {key} is blank (未测/required input missing)")
        return None
    return value


def _number(
    row: dict[str, str], key: str, context: str, *, required: bool = True,
    minimum: float | None = None, allow_zero: bool = True,
) -> float | None:
    value = _text(row, key, context, required=required)
    if value is None:
        return None
    try:
        number = float(value)
    except ValueError as exc:
        raise QualityBalanceError(f"{context}: {key} must be numeric, got {value!r}") from exc
    if not math.isfinite(number):
        raise QualityBalanceError(f"{context}: {key} must be finite")
    if minimum is not None and (number < minimum or (not allow_zero and number == minimum)):
        relation = ">=" if allow_zero else ">"
        raise QualityBalanceError(f"{context}: {key} must be {relation} {minimum}")
    return number


def _unit_to_mg_ml(unit: str, context: str) -> float:
    normalized = unit.strip().replace("μ", "µ").replace(" ", "").lower()
    factors = {
        "mg/ml": 1.0,
        "mg/l": 0.001,
        "ug/ml": 0.001, "µg/ml": 0.001, "mcg/ml": 0.001,
        "ug/l": 0.000001, "µg/l": 0.000001, "mcg/l": 0.000001,
        "ng/ml": 0.000001, "ng/l": 0.000000001,
    }
    try:
        return factors[normalized]
    except KeyError as exc:
        raise QualityBalanceError(
            f"{context}: unsupported concentration unit {unit!r}; use mg/mL, mg/L, µg/mL, µg/L, or ng/mL"
        ) from exc


def _mass_to_mg(unit: str, context: str) -> float:
    normalized = unit.strip().replace("μ", "µ").replace(" ", "").lower()
    factors = {"mg": 1.0, "ug": 0.001, "µg": 0.001, "mcg": 0.001, "g": 1000.0, "ng": 0.000001}
    try:
        return factors[normalized]
    except KeyError as exc:
        raise QualityBalanceError(f"{context}: unsupported mass unit {unit!r}; use mg, µg, ng, or g") from exc


def _volume_to_ml(unit: str, context: str) -> float:
    normalized = unit.strip().replace("μ", "µ").replace(" ", "").lower()
    factors = {"ml": 1.0, "l": 1000.0, "ul": 0.001, "µl": 0.001, "microliter": 0.001, "microlitre": 0.001}
    try:
        return factors[normalized]
    except KeyError as exc:
        raise QualityBalanceError(f"{context}: unsupported volume unit {unit!r}; use mL, L, or µL") from exc


def _split_ids(value: str | None, context: str, field: str) -> list[str]:
    if not value:
        raise QualityBalanceError(f"{context}: {field} is blank; the planned measurement scope is not specified")
    items = [part.strip() for part in value.replace("|", ";").split(";") if part.strip()]
    if not items:
        raise QualityBalanceError(f"{context}: {field} is blank; the planned measurement scope is not specified")
    if len(items) != len(set(items)):
        raise QualityBalanceError(f"{context}: duplicate IDs in {field}")
    return items


def _fit_calibrations(rows: list[dict[str, str]]) -> dict[tuple[str, str], CalibrationFit]:
    grouped: dict[tuple[str, str], list[tuple[float, float, str]]] = defaultdict(list)
    for index, row in enumerate(rows, start=2):
        context = f"calibration row {index}"
        curve_id = _text(row, "curve_id", context)
        analyte = _text(row, "analyte", context)
        unit = _text(row, "concentration_unit", context)
        factor = _unit_to_mg_ml(unit or "", context)
        concentration = _number(row, "concentration_value", context, minimum=0) * factor
        area = _number(row, "peak_area", context, minimum=0)
        rep = _text(row, "standard_replicate_id", context)
        grouped[(curve_id or "", analyte or "")].append((concentration or 0.0, area or 0.0, rep or ""))

    fits: dict[tuple[str, str], CalibrationFit] = {}
    for key, values in grouped.items():
        curve_id, analyte = key
        reps = [v[2] for v in values]
        if len(reps) != len(set(reps)):
            raise QualityBalanceError(f"calibration {curve_id}/{analyte}: duplicate standard_replicate_id")
        xs = [v[0] for v in values]
        ys = [v[1] for v in values]
        levels = sorted({x for x in xs if x > 0})
        if len(levels) < 5:
            raise QualityBalanceError(
                f"calibration {curve_id}/{analyte}: at least 5 distinct non-zero levels are required; got {len(levels)}"
            )
        xbar = statistics.fmean(xs)
        ybar = statistics.fmean(ys)
        sxx = sum((x - xbar) ** 2 for x in xs)
        if sxx <= 0:
            raise QualityBalanceError(f"calibration {curve_id}/{analyte}: concentration levels do not vary")
        slope = sum((x - xbar) * (y - ybar) for x, y in zip(xs, ys)) / sxx
        intercept = ybar - slope * xbar
        if not math.isfinite(slope) or slope <= 0:
            raise QualityBalanceError(f"calibration {curve_id}/{analyte}: slope must be positive")
        residuals = [y - (slope * x + intercept) for x, y in zip(xs, ys)]
        sse = sum(r * r for r in residuals)
        sst = sum((y - ybar) ** 2 for y in ys)
        r_squared = 1.0 if sst == 0 and sse == 0 else (1.0 - sse / sst if sst > 0 else 0.0)
        residual_variance = sse / (len(xs) - 2) if len(xs) > 2 else 0.0
        variance_slope = residual_variance / sxx
        variance_intercept = residual_variance * (1.0 / len(xs) + xbar * xbar / sxx)
        covariance = -xbar * residual_variance / sxx
        fits[key] = CalibrationFit(
            curve_id, analyte, slope, intercept, r_squared, len(xs), len(levels),
            min(levels), max(levels), residual_variance, variance_slope,
            variance_intercept, covariance,
        )
    return fits


def _read_samples(path: Path) -> list[dict[str, Any]]:
    rows = _read_csv(path, REQUIRED_TEMPLATE_HEADERS["samples"])
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, row in enumerate(rows, start=2):
        context = f"samples row {index}"
        sample_id = _text(row, "sample_id", context) or ""
        if sample_id in seen:
            raise QualityBalanceError(f"{context}: duplicate sample_id {sample_id!r}")
        seen.add(sample_id)
        mass_unit = row.get("initial_mass_unit", "").strip() or "mg"
        mass_factor = _mass_to_mg(mass_unit, context)
        initial_mass_raw = _number(row, "initial_mass_mg", context, minimum=0, allow_zero=False)
        initial_mass = initial_mass_raw * mass_factor
        drug_form = (_text(row, "drug_form", context) or "").lower()
        if drug_form not in {"free_base", "hemihydrate"}:
            raise QualityBalanceError(f"{context}: drug_form must be free_base or hemihydrate")
        assay_fraction = _number(row, "assay_fraction", context, minimum=0, allow_zero=False)
        if assay_fraction is None or assay_fraction > 1:
            raise QualityBalanceError(f"{context}: assay_fraction must be in (0, 1]")
        assay_basis = (_text(row, "assay_basis", context) or "").lower()
        if assay_basis not in {"drug_form", "free_base_equivalent"}:
            raise QualityBalanceError(f"{context}: assay_basis must be drug_form or free_base_equivalent")
        mass_sd_raw = _number(row, "initial_mass_sd_mg", context, required=False, minimum=0)
        mass_sd_unit = row.get("initial_mass_sd_unit", "").strip() or mass_unit
        mass_sd = mass_sd_raw * _mass_to_mg(mass_sd_unit, context) if mass_sd_raw is not None else None
        assay_sd = _number(row, "assay_fraction_sd", context, required=False, minimum=0)
        if assay_sd is not None and assay_sd > 1:
            raise QualityBalanceError(f"{context}: assay_fraction_sd cannot exceed 1")
        carrier_unit = row.get("carrier_mass_unit", "").strip() or "mg"
        carrier_factor = _mass_to_mg(carrier_unit, context)
        carrier_raw = _number(row, "carrier_mass_mg", context, required=False, minimum=0, allow_zero=False)
        carrier_mass = carrier_raw * carrier_factor if carrier_raw is not None else None
        carrier_sd_raw = _number(row, "carrier_mass_sd_mg", context, required=False, minimum=0)
        carrier_sd_unit = row.get("carrier_mass_sd_unit", "").strip() or carrier_unit
        carrier_sd = carrier_sd_raw * _mass_to_mg(carrier_sd_unit, context) if carrier_sd_raw is not None else None
        if carrier_sd is not None and carrier_mass is None:
            raise QualityBalanceError(f"{context}: carrier_mass_sd_mg requires carrier_mass_mg")
        carrier_basis = (row.get("carrier_mass_basis", "") or "").strip().lower() or None
        if carrier_basis is not None and carrier_basis not in CARRIER_MASS_BASES:
            raise QualityBalanceError(
                f"{context}: carrier_mass_basis must be dry or wet when supplied; "
                "other bases cannot be assumed to equal dry carrier mass"
            )
        fractions = _split_ids(row.get("expected_fraction_ids", ""), context, "expected_fraction_ids")
        analytes = _split_ids(row.get("expected_analytes", ""), context, "expected_analytes")
        result.append({
            "sample_id": sample_id,
            "batch_id": _text(row, "batch_id", context) or "",
            "material": _text(row, "material", context) or "",
            "process_replicate": _text(row, "process_replicate", context) or "",
            "material_batch_id": (row.get("material_batch_id", "") or "").strip() or None,
            "group_id": (row.get("group_id", "") or "").strip() or None,
            "timepoint_id": (row.get("timepoint_id", "") or "").strip() or None,
            "independent_unit_id": (row.get("independent_unit_id", "") or "").strip() or None,
            "initial_mass_mg": initial_mass,
            "initial_mass_input_value": initial_mass_raw,
            "initial_mass_input_unit": mass_unit,
            "drug_form": drug_form,
            "assay_fraction": assay_fraction,
            "assay_basis": assay_basis,
            "initial_mass_sd_mg": mass_sd,
            "assay_fraction_sd": assay_sd,
            "carrier_mass_mg": carrier_mass,
            "carrier_mass_input_unit": carrier_unit,
            "carrier_mass_sd_mg": carrier_sd,
            "carrier_mass_basis": carrier_basis,
            "curve_id": _text(row, "curve_id", context, required=False),
            "expected_fraction_ids": fractions,
            "expected_analytes": analytes,
        })
    return result


def _parse_measurement(row: dict[str, str], index: int, fits: dict[tuple[str, str], CalibrationFit], sample: dict[str, Any]) -> dict[str, Any]:
    context = f"measurements row {index}"
    sample_id = _text(row, "sample_id", context) or ""
    fraction_id = _text(row, "fraction_id", context) or ""
    fraction_class = (_text(row, "fraction_class", context) or "").lower()
    if fraction_class not in FRACTION_CLASSES:
        raise QualityBalanceError(f"{context}: unsupported fraction_class {fraction_class!r}")
    analyte = _text(row, "analyte", context) or ""
    role = (_text(row, "analyte_role", context) or "").lower()
    if role not in {"parent", "degradant"}:
        raise QualityBalanceError(f"{context}: analyte_role must be parent or degradant")
    analyte_kind = row.get("analyte_kind", "").strip().lower()
    if analyte_kind in {"element", "metal", "elemental_leachate", "icp"}:
        raise QualityBalanceError(
            f"{context}: elemental/ICP leachate {analyte!r} cannot enter the UPA mass balance; analyze it in a separate leachate dataset"
        )
    if analyte_kind and analyte_kind not in {"drug_parent", "drug_degradant"}:
        raise QualityBalanceError(f"{context}: analyte_kind must be drug_parent or drug_degradant")
    if analyte_kind == "drug_parent" and role != "parent":
        raise QualityBalanceError(f"{context}: drug_parent must use analyte_role=parent")
    if analyte_kind == "drug_degradant" and role != "degradant":
        raise QualityBalanceError(f"{context}: drug_degradant must use analyte_role=degradant")
    basis = (_text(row, "quantitation_basis", context) or "").lower()
    if basis not in {"peak_area", "concentration"}:
        raise QualityBalanceError(f"{context}: quantitation_basis must be peak_area or concentration")
    status = (_text(row, "measurement_status", context) or "").lower()
    allowed_statuses = {"measured", "below_lod", "below_loq", "zero_reported"}
    if status not in allowed_statuses:
        raise QualityBalanceError(
            f"{context}: measurement_status must be measured, below_lod, below_loq, or zero_reported; "
            "missing/not_measured is refused and must not be treated as zero"
        )
    replicate_id = _text(row, "technical_replicate_id", context) or ""
    dilution = _number(row, "dilution_factor", context, minimum=0, allow_zero=False)
    dilution_sd = _number(row, "dilution_factor_sd", context, required=False, minimum=0)
    volume_unit = row.get("fraction_volume_unit", "").strip() or "mL"
    volume_factor = _volume_to_ml(volume_unit, context)
    volume_raw = _number(row, "fraction_volume_ml", context, minimum=0, allow_zero=False)
    volume = volume_raw * volume_factor
    volume_sd_raw = _number(row, "fraction_volume_sd_ml", context, required=False, minimum=0)
    volume_sd_unit = row.get("fraction_volume_sd_unit", "").strip() or volume_unit
    volume_sd = volume_sd_raw * _volume_to_ml(volume_sd_unit, context) if volume_sd_raw is not None else None
    loq_unit = _text(row, "loq_unit", context)
    loq_factor = _unit_to_mg_ml(loq_unit or "", context)
    loq = _number(row, "loq_value", context, minimum=0, allow_zero=False) * loq_factor
    lod: float | None = None
    if status == "below_lod":
        lod_unit = _text(row, "lod_unit", context)
        lod_factor = _unit_to_mg_ml(lod_unit or "", context)
        lod = _number(row, "lod_value", context, minimum=0, allow_zero=False) * lod_factor
        if lod > loq:
            raise QualityBalanceError(f"{context}: LOD cannot exceed LOQ")
    equivalent = _number(row, "upa_equivalent_factor", context, minimum=0, allow_zero=False)
    if role == "parent" and not math.isclose(equivalent or 0, 1.0, rel_tol=0, abs_tol=1e-9):
        raise QualityBalanceError(f"{context}: parent UPA upa_equivalent_factor must equal 1")

    concentration_sd: float | None = None
    concentration: float | None = None
    area: float | None = None
    interval_limit = loq
    if status in {"below_lod", "below_loq", "zero_reported"}:
        if row.get("concentration_value", "").strip() or row.get("peak_area", "").strip():
            if status != "zero_reported":
                raise QualityBalanceError(f"{context}: {status} rows must leave concentration_value and peak_area blank")
        if status == "below_lod":
            interval_limit = lod or 0.0
        elif status == "zero_reported":
            if basis == "concentration":
                if row.get("peak_area", "").strip():
                    raise QualityBalanceError(f"{context}: zero_reported concentration rows must leave peak_area blank")
                unit = _text(row, "concentration_unit", context)
                factor = _unit_to_mg_ml(unit or "", context)
                zero_value = _number(row, "concentration_value", context, minimum=0)
                if zero_value != 0:
                    raise QualityBalanceError(f"{context}: zero_reported concentration must be exactly 0")
                concentration = 0.0
                interval_limit = loq
            else:
                if row.get("concentration_value", "").strip():
                    raise QualityBalanceError(f"{context}: zero_reported peak-area rows must leave concentration_value blank")
                area = _number(row, "peak_area", context, minimum=0)
                if area != 0:
                    raise QualityBalanceError(f"{context}: zero_reported peak_area must be exactly 0")
        amount_lower = 0.0
        amount_upper = interval_limit * (dilution or 0) * (volume or 0)
        upa_lower = amount_lower * (equivalent or 0)
        upa_upper = amount_upper * (equivalent or 0)
        amount = None
        upa_amount = None
        amount_sd = None
        upa_sd = None
    else:
        if basis == "concentration":
            unit = _text(row, "concentration_unit", context)
            factor = _unit_to_mg_ml(unit or "", context)
            concentration = _number(row, "concentration_value", context, minimum=0) * factor
            sd_value = _number(row, "concentration_sd", context, required=False, minimum=0)
            concentration_sd = sd_value * factor if sd_value is not None else None
        else:
            area = _number(row, "peak_area", context, minimum=0)
            area_sd = _number(row, "area_sd", context, required=False, minimum=0)
            curve_id = sample.get("curve_id")
            if not curve_id:
                raise QualityBalanceError(f"{context}: sample curve_id is required for peak_area quantitation")
            fit = fits.get((curve_id, analyte))
            if fit is None:
                raise QualityBalanceError(f"{context}: no calibration curve for curve_id={curve_id!r}, analyte={analyte!r}")
            concentration, curve_sd = fit.concentration(area or 0.0, area_sd)
            concentration_sd = curve_sd
            if concentration < fit.min_level_mg_ml - 1e-12 or concentration > fit.max_level_mg_ml + 1e-12:
                raise QualityBalanceError(
                    f"{context}: inferred concentration {concentration:g} mg/mL is outside positive calibration range "
                    f"[{fit.min_level_mg_ml:g}, {fit.max_level_mg_ml:g}]; extrapolation refused"
                )
        if concentration is None or concentration < 0:
            raise QualityBalanceError(f"{context}: concentration is negative or missing")
        if concentration == 0:
            raise QualityBalanceError(f"{context}: zero must be explicitly marked zero_reported; it is retained as a censored interval")
        if concentration + 1e-15 < loq:
            raise QualityBalanceError(f"{context}: result is below LOQ; use below_lod or below_loq and provide the applicable limit")
        amount = concentration * (dilution or 0) * (volume or 0)
        upa_amount = amount * (equivalent or 0)
        # Full first-order product uncertainty is reported only when all measured
        # uncertainty components are present. Missing SD fields are not zero-filled.
        if concentration_sd is not None and dilution_sd is not None and volume_sd is not None:
            amount_sd = amount * math.sqrt(
                (concentration_sd / concentration) ** 2
                + (dilution_sd / (dilution or 1)) ** 2
                + (volume_sd / (volume or 1)) ** 2
            )
            upa_sd = amount_sd * (equivalent or 0)
        else:
            amount_sd = None
            upa_sd = None
        amount_lower = amount_upper = amount
        upa_lower = upa_upper = upa_amount

    return {
        "sample_id": sample_id, "fraction_id": fraction_id, "fraction_class": fraction_class,
        "analyte": analyte, "analyte_role": role,
        "analyte_kind": analyte_kind or ("drug_parent" if role == "parent" else "drug_degradant"),
        "technical_replicate_id": replicate_id,
        "quantitation_basis": basis, "curve_id": sample.get("curve_id"),
        "entered_concentration_value": row.get("concentration_value", "").strip() or None,
        "entered_concentration_unit": row.get("concentration_unit", "").strip() or None,
        "computed_concentration_mg_ml": concentration,
        "computed_concentration_sd_mg_ml": concentration_sd,
        "entered_peak_area": area if area is not None else (row.get("peak_area", "").strip() or None),
        "dilution_factor": dilution, "fraction_volume_input_value": volume_raw,
        "fraction_volume_input_unit": volume_unit, "fraction_volume_ml": volume,
        "lod_mg_ml": lod, "loq_mg_ml": loq, "upa_equivalent_factor": equivalent,
        "measurement_status": status, "measured_analyte_mg": amount,
        "measured_analyte_sd_mg": amount_sd, "upa_equivalent_mg": upa_amount,
        "upa_equivalent_sd_mg": upa_sd, "upa_equivalent_lower_mg": upa_lower,
        "upa_equivalent_upper_mg": upa_upper,
        "raw_measured_value": (row.get("raw_measured_value", "") or "").strip() or None,
        "recovery_correction_id": (row.get("recovery_correction_id", "") or "").strip() or None,
        "recovery_correction_status": (
            "APPLIED_STRUCTURED_VALIDATED_CORRECTION"
            if (row.get("recovery_correction_id", "") or "").strip() else "NOT_APPLIED"
        ),
        "censored_upa_equivalent_upper_mg": upa_upper if status in {"below_lod", "below_loq", "zero_reported"} else None,
        "quality_note": row.get("quality_note", "").strip(),
    }


def _average_fraction(rows: list[dict[str, Any]]) -> dict[str, Any]:
    statuses = {row["measurement_status"] for row in rows}
    if len(statuses) != 1:
        raise QualityBalanceError(
            f"{rows[0]['sample_id']}/{rows[0]['fraction_id']}/{rows[0]['analyte']}: "
            "technical replicates mix quantified and censored statuses; resolve before calculation"
        )
    first = rows[0]
    for key in ("fraction_class", "analyte_role"):
        if any(row[key] != first[key] for row in rows):
            raise QualityBalanceError(f"{first['sample_id']}/{first['fraction_id']}/{first['analyte']}: inconsistent {key}")
    for key in ("upa_equivalent_mg", "upa_equivalent_lower_mg", "upa_equivalent_upper_mg"):
        values = [row[key] for row in rows]
        if values[0] is not None and any(v is None for v in values):
            raise QualityBalanceError("technical replicate values are inconsistently measured")

    status = first["measurement_status"]
    if status in {"below_lod", "below_loq", "zero_reported"}:
        lower = statistics.fmean(row["upa_equivalent_lower_mg"] for row in rows)
        upper = statistics.fmean(row["upa_equivalent_upper_mg"] for row in rows)
        mean_amount = None
        amount_sd = None
        mean_upa = None
        upa_sd = None
    else:
        analyte_values = [row["measured_analyte_mg"] for row in rows]
        upa_values = [row["upa_equivalent_mg"] for row in rows]
        mean_amount = statistics.fmean(analyte_values)
        mean_upa = statistics.fmean(upa_values)
        lower = upper = mean_upa
        amount_sds = [row["measured_analyte_sd_mg"] for row in rows]
        upa_sds = [row["upa_equivalent_sd_mg"] for row in rows]
        if len(rows) > 1:
            amount_sd = statistics.stdev(analyte_values)
            upa_sd = statistics.stdev(upa_values)
        elif amount_sds[0] is not None and upa_sds[0] is not None:
            amount_sd, upa_sd = amount_sds[0], upa_sds[0]
        else:
            amount_sd = upa_sd = None
    return {
        "sample_id": first["sample_id"], "fraction_id": first["fraction_id"],
        "fraction_class": first["fraction_class"], "analyte": first["analyte"],
        "analyte_role": first["analyte_role"], "technical_replicate_n": len(rows),
        "status": {
            "below_lod": "BELOW_LOD_INTERVAL",
            "below_loq": "BELOW_LOQ_INTERVAL",
            "zero_reported": "ZERO_REPORTED_INTERVAL",
        }.get(status, "MEASURED"),
        "measured_analyte_mg": mean_amount, "measured_analyte_sd_mg": amount_sd,
        "upa_equivalent_mg": mean_upa, "upa_equivalent_sd_mg": upa_sd,
        "upa_equivalent_lower_mg": lower, "upa_equivalent_upper_mg": upper,
    }


def _sum_measurements(rows: list[dict[str, Any]]) -> tuple[float | None, float, float, float | None]:
    lower = sum(row["upa_equivalent_lower_mg"] for row in rows)
    upper = sum(row["upa_equivalent_upper_mg"] for row in rows)
    if any(row["status"] != "MEASURED" for row in rows):
        return None, lower, upper, None
    total = sum(row["upa_equivalent_mg"] for row in rows)
    uncertainties = [row["upa_equivalent_sd_mg"] for row in rows]
    total_sd = math.sqrt(sum(value * value for value in uncertainties)) if all(value is not None for value in uncertainties) else None
    return total, total, total, total_sd


def _sample_result(
    sample: dict[str, Any], fractions: list[dict[str, Any]], *,
    closure_min: float | None, closure_max: float | None,
    input_amount_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    conversion = (
        UPA_ANHYDROUS_MW_G_MOL / UPA_HEMIHYDRATE_MW_G_MOL
        if sample["drug_form"] == "hemihydrate" and sample["assay_basis"] == "drug_form"
        else 1.0
    )
    if input_amount_override is not None:
        initial = float(input_amount_override["upa_equivalent_mg"])
        input_sd = input_amount_override.get("upa_equivalent_sd_mg")
        input_amount_basis = "MEASURED_FEED_SOLUTION_PARENT_UPA_EQUIVALENT"
    else:
        initial = sample["initial_mass_mg"] * sample["assay_fraction"] * conversion
        mass_sd = sample["initial_mass_sd_mg"]
        assay_sd = sample["assay_fraction_sd"]
        if mass_sd is not None and assay_sd is not None:
            input_sd = initial * math.sqrt(
                (mass_sd / sample["initial_mass_mg"]) ** 2
                + (assay_sd / sample["assay_fraction"]) ** 2
            )
        else:
            input_sd = None
        input_amount_basis = "WEIGHED_CHARGE_COA_ADJUSTED"

    total, total_low, total_high, total_sd = _sum_measurements(fractions)
    lower_pct = 100.0 * total_low / initial
    upper_pct = 100.0 * total_high / initial
    if total is None:
        mb_pct = None
        mb_sd = None
        mb_status = "CENSORED_INTERVAL"
    else:
        mb_pct = 100.0 * total / initial
        mb_sd = (
            mb_pct * math.sqrt((total_sd / total) ** 2 + (input_sd / initial) ** 2)
            if total > 0 and total_sd is not None and input_sd is not None else None
        )
        mb_status = "CALCULATED"
    if closure_min is None:
        closure_status = "NOT_ASSESSED"
    elif mb_pct is not None:
        closure_status = "WITHIN_WINDOW" if closure_min <= mb_pct <= closure_max else "OUTSIDE_WINDOW"
    elif lower_pct >= closure_min and upper_pct <= closure_max:
        closure_status = "WITHIN_WINDOW"
    elif upper_pct < closure_min or lower_pct > closure_max:
        closure_status = "OUTSIDE_WINDOW"
    else:
        closure_status = "INDETERMINATE_CENSORED_INTERVAL"

    parents = [r for r in fractions if r["analyte_role"] == "parent"]
    degradants = [r for r in fractions if r["analyte_role"] == "degradant"]
    parent_analytes = {r["analyte"] for r in parents}
    if len(parent_analytes) != 1:
        raise QualityBalanceError(f"sample {sample['sample_id']}: exactly one parent analyte must be declared")
    parent_total, parent_total_low, parent_total_high, parent_total_sd = _sum_measurements(parents)
    if degradants:
        degradant_total, degradant_low, degradant_high, degradant_sd = _sum_measurements(degradants)
        bound_degradants = [r for r in degradants if r["fraction_class"] == "bound_solid"]
        if bound_degradants:
            bound_degradant_total, bound_degradant_low, bound_degradant_high, bound_degradant_sd = _sum_measurements(bound_degradants)
            bound_degradant_status = "CENSORED_INTERVAL" if bound_degradant_total is None else "MEASURED"
        else:
            bound_degradant_total = bound_degradant_sd = None
            bound_degradant_low = bound_degradant_high = None
            bound_degradant_status = "UNMEASURED_NO_BOUND_SOLID_EXTRACT"
    else:
        degradant_total = degradant_sd = None
        degradant_low = degradant_high = None
        bound_degradant_total = bound_degradant_sd = None
        bound_degradant_low = bound_degradant_high = None
        bound_degradant_status = "UNMEASURED_NO_DEGRADANT_TARGET"
    bound = [r for r in parents if r["fraction_class"] == "bound_solid"]
    if not bound:
        ee_status = "UNMEASURED_NO_BOUND_SOLID_EXTRACT"
        ee = ee_sd = ee_low = ee_high = None
        dl_status = "UNMEASURED_NO_BOUND_SOLID_EXTRACT"
        dl = dl_sd = dl_low = dl_high = None
        bound_amount = bound_sd = None
    else:
        bound_amount, bound_low, bound_high, bound_sd = _sum_measurements(bound)
        ee_low, ee_high = 100 * bound_low / initial, 100 * bound_high / initial
        if bound_amount is None:
            ee = ee_sd = None
            ee_status = "CENSORED_INTERVAL"
        else:
            ee = 100 * bound_amount / initial
            ee_sd = (
                ee * math.sqrt((bound_sd / bound_amount) ** 2 + (input_sd / initial) ** 2)
                if bound_amount > 0 and bound_sd is not None and input_sd is not None else None
            )
            ee_status = "DIRECT_SOLID_EXTRACT"
        carrier = sample["carrier_mass_mg"]
        carrier_basis = sample.get("carrier_mass_basis")
        if carrier is None:
            dl_status = "UNMEASURED_CARRIER_MASS_MISSING"
            dl = dl_sd = dl_low = dl_high = None
        elif carrier_basis != "dry":
            # A wet/as-weighed mass is not a dry-carrier denominator. The value is
            # retained for audit but no loading percentage is emitted.
            dl_status = "UNVERIFIED_CARRIER_MASS_BASIS"
            dl = dl_sd = dl_low = dl_high = None
        elif bound_amount is None:
            dl = dl_sd = None
            dl_low = 100 * bound_low / (carrier + bound_low) if carrier + bound_low > 0 else None
            dl_high = 100 * bound_high / (carrier + bound_high) if carrier + bound_high > 0 else None
            dl_status = "CENSORED_INTERVAL"
        else:
            dl = 100 * bound_amount / (carrier + bound_amount)
            dl_low = dl_high = dl
            carrier_sd = sample["carrier_mass_sd_mg"]
            denominator = carrier + bound_amount
            if bound_sd is not None and carrier_sd is not None and denominator > 0:
                derivative_bound = 100 * carrier / (denominator * denominator)
                derivative_carrier = -100 * bound_amount / (denominator * denominator)
                dl_sd = math.sqrt((derivative_bound * bound_sd) ** 2 + (derivative_carrier * carrier_sd) ** 2)
            else:
                dl_sd = None
            dl_status = "DIRECT_SOLID_EXTRACT"

    return {
        "sample_id": sample["sample_id"], "batch_id": sample["batch_id"],
        "material": sample["material"], "process_replicate": sample["process_replicate"],
        "material_batch_id": sample.get("material_batch_id"),
        "group_id": sample.get("group_id"),
        "timepoint_id": sample.get("timepoint_id"),
        "independent_unit_id": sample.get("independent_unit_id"),
        "initial_mass_input_value": sample["initial_mass_input_value"],
        "initial_mass_input_unit": sample["initial_mass_input_unit"],
        "carrier_mass_input_unit": sample["carrier_mass_input_unit"],
        "input_drug_form": sample["drug_form"], "input_assay_basis": sample["assay_basis"],
        "hemihydrate_to_free_base_factor": conversion, "initial_upa_equivalent_mg": initial,
        "initial_upa_equivalent_sd_mg": input_sd,
        "input_amount_basis": input_amount_basis,
        "feed_measurement_n": input_amount_override.get("technical_replicate_n") if input_amount_override else None,
        "measured_output_upa_equivalent_mg": total,
        "measured_output_upa_equivalent_sd_mg": total_sd,
        "total_parent_upa_mg": parent_total,
        "total_parent_upa_lower_mg": parent_total_low,
        "total_parent_upa_upper_mg": parent_total_high,
        "total_parent_upa_sd_mg": parent_total_sd,
        "total_degradants_upa_equivalent_mg": degradant_total,
        "total_degradants_upa_equivalent_lower_mg": degradant_low,
        "total_degradants_upa_equivalent_upper_mg": degradant_high,
        "total_degradants_upa_equivalent_sd_mg": degradant_sd,
        "mass_balance_percent": mb_pct, "mass_balance_sd_percent": mb_sd,
        "mass_balance_lower_percent": lower_pct, "mass_balance_upper_percent": upper_pct,
        "mass_balance_status": mb_status,
        "mass_balance_scope": "USER_DECLARED_STREAMS_ONLY_COMPLETENESS_NOT_INDEPENDENTLY_VERIFIED",
        "closure_window_status": closure_status,
        "ee_parent_percent": ee, "ee_parent_sd_percent": ee_sd,
        "ee_parent_lower_percent": ee_low, "ee_parent_upper_percent": ee_high,
        "ee_status": ee_status, "bound_parent_upa_mg": bound_amount,
        "bound_parent_upa_sd_mg": bound_sd,
        "bound_degradants_upa_equivalent_mg": bound_degradant_total,
        "bound_degradants_upa_equivalent_lower_mg": bound_degradant_low,
        "bound_degradants_upa_equivalent_upper_mg": bound_degradant_high,
        "bound_degradants_status": bound_degradant_status,
        "dl_parent_percent": dl, "dl_parent_sd_percent": dl_sd,
        "dl_parent_lower_percent": dl_low, "dl_parent_upper_percent": dl_high,
        "dl_status": dl_status,
        "carrier_mass_basis": sample.get("carrier_mass_basis"),
        "carrier_mass_mg": sample.get("carrier_mass_mg"),
        "dl_denominator_basis": (
            "DRY_CARRIER_MASS" if sample.get("carrier_mass_basis") == "dry" and sample.get("carrier_mass_mg") is not None
            else ("NOT_ESTABLISHED_DRY_BASIS" if sample.get("carrier_mass_mg") is not None else "NOT_APPLICABLE")
        ),
        "calculation_scope": "UPA-equivalent totals over the user-declared complete fraction/analyte grid; all measured streams must be declared before analysis.",
    }


def validate_independent_units(rows: list[dict[str, Any]]) -> tuple[bool, str]:
    """Check that each row declares a verifiable independent experimental unit.

    Returns ``(True, "VERIFIED")`` only when every row carries all design-identity
    fields and no unit is reused across an incompatible material/batch/group or
    duplicated at one timepoint. Old schemas that lack these fields return
    ``(False, "MISSING_DESIGN_FIELDS")`` instead of silently pooling samples.
    Conflicting declarations raise, because they cannot be resolved by code.
    """
    missing_fields = [
        field for field in DESIGN_IDENTITY_FIELDS
        if any(not str(row.get(field) or "").strip() for row in rows)
    ]
    if missing_fields:
        return False, "MISSING_DESIGN_FIELDS:" + ",".join(missing_fields)
    identity: dict[str, tuple[str, str, str, str, str]] = {}
    seen_unit_timepoint: set[tuple[str, str]] = set()
    for row in rows:
        unit = str(row["independent_unit_id"]).strip()
        target = (
            str(row["material"]).strip(), str(row["material_batch_id"]).strip(),
            str(row["batch_id"]).strip(), str(row["group_id"]).strip(),
            str(row["process_replicate"]).strip(),
        )
        previous = identity.setdefault(unit, target)
        if previous != target:
            raise QualityBalanceError(
                f"independent_unit_id {unit!r} is declared under conflicting material/batch/group/replicate "
                f"identities {previous!r} vs {target!r}; independent-sample statistics refused"
            )
        key = (unit, str(row["timepoint_id"]).strip())
        if key in seen_unit_timepoint:
            raise QualityBalanceError(
                f"independent_unit_id {unit!r} has more than one sample at timepoint "
                f"{row['timepoint_id']!r}; split sample_ids cannot increase independent n"
            )
        seen_unit_timepoint.add(key)
    return True, "VERIFIED"


def _design_status(sample_results: list[dict[str, Any]]) -> tuple[bool, str]:
    if not sample_results:
        return False, "NO_SAMPLES"
    return validate_independent_units(sample_results)


def _statistics_rows(sample_results: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    metrics = ("mass_balance_percent", "ee_parent_percent", "dl_parent_percent")
    verified, design_status_note = _design_status(sample_results)
    grouped: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
    for row in sample_results:
        grouped[(
            str(row.get("material") or ""), str(row.get("material_batch_id") or ""),
            str(row.get("batch_id") or ""), str(row.get("group_id") or ""),
            str(row.get("timepoint_id") or ""),
        )].append(row)

    batches: list[dict[str, Any]] = []
    for (material, material_batch_id, batch_id, group_id, timepoint_id), rows in sorted(grouped.items()):
        for metric in metrics:
            values = [r[metric] for r in rows if r[metric] is not None]
            units: dict[str, list[float]] = defaultdict(list)
            for row, value in ((r, r[metric]) for r in rows if r[metric] is not None):
                units[str(row.get("independent_unit_id") or "")].append(value)
            unit_means = [statistics.fmean(v) for v in units.values()] if verified else []
            mean = statistics.fmean(unit_means) if unit_means else None
            sd = statistics.stdev(unit_means) if len(unit_means) > 1 else None
            if not verified:
                status = "NOT_COMPUTABLE_" + design_status_note
            elif not values:
                status = "UNMEASURED"
            elif len(unit_means) < 2:
                status = "DESCRIPTIVE_SINGLE_INDEPENDENT_UNIT"
            else:
                status = "CALCULATED"
            batches.append({
                "material": material or None,
                "material_batch_id": material_batch_id or None,
                "batch_id": batch_id or None,
                "group_id": group_id or None,
                "timepoint_id": timepoint_id or None,
                "metric": metric,
                "independent_unit_n": len(unit_means) if verified else None,
                "sample_n": len(values),
                "mean": mean, "sd_between_independent_units": sd,
                "cv_percent": 100 * sd / abs(mean) if sd is not None and mean not in (None, 0) else None,
                "status": status,
            })

    by_design_metric: dict[tuple[str, ...], list[float]] = defaultdict(list)
    for row in batches:
        if row["mean"] is not None:
            by_design_metric[(
                str(row["material"] or ""), str(row["material_batch_id"] or ""),
                str(row["group_id"] or ""), str(row["timepoint_id"] or ""), row["metric"],
            )].append(row["mean"])
    between: list[dict[str, Any]] = []
    for (material, material_batch_id, group_id, timepoint_id, metric), values in sorted(by_design_metric.items()):
        n = len(values)
        sd = statistics.stdev(values) if n > 1 else None
        mean = statistics.fmean(values)
        between.append({
            "material": material or None, "material_batch_id": material_batch_id or None,
            "group_id": group_id or None, "timepoint_id": timepoint_id or None,
            "metric": metric, "batch_n": n,
            "mean_of_batch_means": mean, "sd_between_batches": sd,
            "cv_percent": 100 * sd / abs(mean) if sd is not None and mean != 0 else None,
            "status": "CALCULATED" if n > 1 else ("INSUFFICIENT_BATCHES" if n == 1 else "UNMEASURED"),
        })
    if not verified:
        # Never emit pooled means/CVs when independence is unproven.
        for row in between:
            row["mean_of_batch_means"] = None
            row["sd_between_batches"] = None
            row["cv_percent"] = None
            row["status"] = "NOT_COMPUTABLE_" + design_status_note
    return batches, between


def analyze_quality_balance(
    samples_path: Path, measurements_path: Path, calibration_path: Path | None = None, *,
    closure_min: float | None = None, closure_max: float | None = None,
    min_r_squared: float | None = None,
    input_amount_overrides: dict[str, dict[str, Any]] | None = None,
) -> AnalysisOutput:
    """Validate inputs and calculate sample, fraction and replicate-level outputs."""
    if (closure_min is None) != (closure_max is None):
        raise QualityBalanceError("both closure_min and closure_max are required to assess a closure window")
    if closure_min is not None and (closure_min < 0 or closure_max < closure_min):
        raise QualityBalanceError("closure window must satisfy 0 <= closure_min <= closure_max")
    if min_r_squared is not None and not 0 <= min_r_squared <= 1:
        raise QualityBalanceError("min_r_squared must be between 0 and 1")

    samples = _read_samples(samples_path)
    calibration_rows = _read_csv(
        calibration_path, TEMPLATE_HEADERS["calibration"], allow_empty=True
    ) if calibration_path is not None else []
    fits = _fit_calibrations(calibration_rows)
    if min_r_squared is not None:
        failed = [fit for fit in fits.values() if fit.r_squared < min_r_squared]
        if failed:
            details = ", ".join(f"{f.curve_id}/{f.analyte} R²={f.r_squared:.6g}" for f in failed)
            raise QualityBalanceError(f"calibration acceptance threshold not met: {details}")

    measurements = _read_csv(measurements_path, REQUIRED_TEMPLATE_HEADERS["measurements"])
    by_sample = {sample["sample_id"]: sample for sample in samples}
    parsed: list[dict[str, Any]] = []
    pair_classes: dict[tuple[str, str], str] = {}
    for index, row in enumerate(measurements, start=2):
        sample_id = _text(row, "sample_id", f"measurements row {index}") or ""
        sample = by_sample.get(sample_id)
        if sample is None:
            raise QualityBalanceError(f"measurements row {index}: unknown sample_id {sample_id!r}")
        measurement = _parse_measurement(row, index, fits, sample)
        if measurement["fraction_id"] not in sample["expected_fraction_ids"]:
            raise QualityBalanceError(f"{sample_id}/{measurement['fraction_id']}: fraction was not declared in expected_fraction_ids")
        if measurement["analyte"] not in sample["expected_analytes"]:
            raise QualityBalanceError(f"{sample_id}/{measurement['analyte']}: analyte was not declared in expected_analytes")
        pair = (sample_id, measurement["fraction_id"])
        previous = pair_classes.setdefault(pair, measurement["fraction_class"])
        if previous != measurement["fraction_class"]:
            raise QualityBalanceError(f"{sample_id}/{measurement['fraction_id']}: inconsistent fraction_class")
        parsed.append(measurement)

    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in parsed:
        grouped[(row["sample_id"], row["fraction_id"], row["analyte"])].append(row)
    fraction_results: list[dict[str, Any]] = []
    sample_results: list[dict[str, Any]] = []
    for sample in samples:
        sample_id = sample["sample_id"]
        expected = {
            (sample_id, fraction_id, analyte)
            for fraction_id in sample["expected_fraction_ids"]
            for analyte in sample["expected_analytes"]
        }
        observed = {key for key in grouped if key[0] == sample_id}
        missing = sorted(expected - observed)
        extra = sorted(observed - expected)
        if missing:
            preview = ", ".join(f"{fraction}/{analyte}" for _, fraction, analyte in missing[:8])
            raise QualityBalanceError(f"sample {sample_id}: 未测 required fraction/analyte records: {preview}; calculation refused")
        if extra:
            raise QualityBalanceError(f"sample {sample_id}: unexpected records outside declared measurement grid: {extra[:5]}")
        sample_fractions: list[dict[str, Any]] = []
        for fraction_id in sample["expected_fraction_ids"]:
            for analyte in sample["expected_analytes"]:
                rows = grouped[(sample_id, fraction_id, analyte)]
                rep_ids = [row["technical_replicate_id"] for row in rows]
                if len(rep_ids) != len(set(rep_ids)):
                    raise QualityBalanceError(f"sample {sample_id}/{fraction_id}/{analyte}: duplicate technical_replicate_id")
                averaged = _average_fraction(rows)
                sample_fractions.append(averaged)
                fraction_results.append(averaged)
        roles = {row["analyte_role"] for row in sample_fractions}
        if "parent" not in roles:
            raise QualityBalanceError(f"sample {sample_id}: no parent analyte was measured")
        if len({row["analyte"] for row in sample_fractions if row["analyte_role"] == "parent"}) != 1:
            raise QualityBalanceError(f"sample {sample_id}: exactly one parent analyte must be declared")
        sample_result = _sample_result(
            sample, sample_fractions, closure_min=closure_min, closure_max=closure_max,
            input_amount_override=(input_amount_overrides or {}).get(sample_id),
        )
        # Declared streams alone cannot prove that a user omitted no process fraction.
        sample_result["declared_fraction_n"] = len(sample["expected_fraction_ids"])
        sample_result["declared_analyte_n"] = len(sample["expected_analytes"])
        sample_results.append(sample_result)

    batches, between = _statistics_rows(sample_results)
    calibration_results = [
        {
            "curve_id": fit.curve_id, "analyte": fit.analyte, "slope_area_per_mg_ml": fit.slope,
            "intercept_area": fit.intercept, "r_squared_descriptive_only": fit.r_squared,
            "n_standard_points": fit.n_points, "n_nonzero_levels": fit.n_levels,
            "min_positive_level_mg_ml": fit.min_level_mg_ml,
            "max_level_mg_ml": fit.max_level_mg_ml,
            "acceptance_threshold": min_r_squared,
            "acceptance_status": "NOT_ASSESSED" if min_r_squared is None else (
                "WITHIN_CONFIGURED_THRESHOLD" if fit.r_squared >= min_r_squared else "BELOW_CONFIGURED_THRESHOLD"
            ),
        }
        for fit in fits.values()
    ]
    return AnalysisOutput(sample_results, fraction_results, parsed, batches, between, calibration_results)


def write_analysis(output: AnalysisOutput, outdir: Path, *, overwrite: bool = False) -> list[Path]:
    """Write analysis results, refusing to replace existing output files by default."""
    outdir.mkdir(parents=True, exist_ok=True)
    records = {
        "quality_balance_sample_results.csv": output.sample_results,
        "quality_balance_fraction_results.csv": output.fraction_results,
        "quality_balance_measurement_details.csv": output.measurement_details,
        "quality_balance_batch_statistics.csv": output.batch_statistics,
        "quality_balance_between_batch_statistics.csv": output.between_batch_statistics,
        "quality_balance_calibration_fits.csv": output.calibration_results,
    }
    paths = [outdir / name for name in records]
    existing = [path.name for path in paths if path.exists()]
    if existing and not overwrite:
        raise QualityBalanceError(f"output exists; refusing to overwrite: {', '.join(existing)} (use --overwrite only for a deliberate replacement)")
    for path, rows in zip(paths, records.values()):
        if rows:
            headers = list(dict.fromkeys(key for row in rows for key in row.keys()))
        else:
            headers = ["status"]
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=headers, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow({key: _format_cell(row.get(key)) for key in headers})
    return paths


def write_run_scope(outdir: Path, *, data_class: str, purpose: str, extra: dict[str, Any] | None = None) -> Path:
    """Write an explicit boundary between arithmetic verification and real-data release."""
    import json

    scope = {
        "data_class": data_class,
        "purpose": purpose,
        "calculation_core_status": "PASS_ARITHMETIC_ONLY",
        "real_experiment_data_release": "NOT_RELEASED",
        "stage1_release": "STAGE1_NOT_RELEASED",
        "allowed_uses": (
            ["synthetic software verification", "legacy CSV re-analysis"]
            if data_class != "REAL_EXPERIMENT_DATA"
            else []
        ),
        "required_real_data_path": "07_科研代码/scripts/ingest_experiment_bundle.py with Bundle schema 1.2",
        "note": (
            "CSV CLI results cannot establish CoA, t0 feed, method validation, raw-file SHA-256, "
            "or independent experimental units; they are never a Stage 1 release."
        ),
    }
    if extra:
        scope.update(extra)
    path = outdir / "quality_balance_run_scope.json"
    path.write_text(json.dumps(scope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _format_cell(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.10g}"
    return value


def write_blank_templates(outdir: Path, *, overwrite: bool = False) -> list[Path]:
    """Create header-only import CSVs. No example or synthetic measurements are added."""
    outdir.mkdir(parents=True, exist_ok=True)
    names = {
        "samples": "UPA质量平衡_样本模板.csv",
        "calibration": "UPA质量平衡_标准曲线模板.csv",
        "measurements": "UPA质量平衡_测量模板.csv",
    }
    paths = [outdir / name for name in names.values()]
    existing = [path.name for path in paths if path.exists()]
    if existing and not overwrite:
        raise QualityBalanceError(f"template exists; refusing to overwrite: {', '.join(existing)}")
    for key, path in zip(names, paths):
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            csv.writer(handle).writerow(TEMPLATE_HEADERS[key])
    return paths

