"""Versioned raw-data bundle validation around the audited UPA mass-balance core.

The gateway refuses incomplete, synthetic-as-real, unlinked, or QC-failing data.
It never treats ICP leaching as UPA mass and never fills missing measurements.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import shutil
import statistics
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

from .quality_balance import (
    QualityBalanceError,
    TEMPLATE_HEADERS,
    UPA_ANHYDROUS_MW_G_MOL,
    UPA_HEMIHYDRATE_MW_G_MOL,
    _unit_to_mg_ml,
    _mass_to_mg,
    analyze_quality_balance,
    validate_independent_units,
    write_analysis,
)
from .serial_sampling import SerialSamplingError, correct_serial_sampling


REQUIRED_FRACTION_CLASSES = {
    "bound_solid", "supernatant", "wash", "precipitate", "filter_rinse", "vessel_rinse",
}
ROW_FIELDS = {
    "samples": set(TEMPLATE_HEADERS["samples"]) | {
        "coa_id", "material_batch_id", "source_record_id", "group_id", "timepoint_id",
        "independent_unit_id", "carrier_mass",
    },
    "measurements": set(TEMPLATE_HEADERS["measurements"]) | {
        "batch_id", "instrument_run_id", "injection_id", "source_record_id",
        "recovery_correction", "raw_measured_value", "recovery_correction_id",
    },
    "calibration": set(TEMPLATE_HEADERS["calibration"]) | {"source_record_id", "instrument_run_id"},
}
RECOVERY_EQUATION = "corrected_amount = raw_amount / recovery_fraction"
ID_TOKEN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class ExperimentBundleError(ValueError):
    """Raised when an experimental-data bundle cannot be analyzed safely."""


def _require(value: Any, context: str, field: str) -> str:
    text = "" if value is None else str(value).strip()
    if not text:
        raise ExperimentBundleError(f"{context}: {field} is missing; no value is imputed")
    return text


def _finite_number(value: Any, context: str, field: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ExperimentBundleError(f"{context}: {field} must be numeric") from exc
    if not math.isfinite(result):
        raise ExperimentBundleError(f"{context}: {field} must be finite")
    return result


def build_sample_id(
    study_id: str, material: str, upa_lot: str, material_batch_id: str,
    batch_id: str, process_replicate: str, group_id: str, timepoint_id: str,
) -> str:
    """Create the canonical V8/V1.1 physical-sample ID from its lineage fields."""
    parts = [study_id, material, upa_lot, material_batch_id, batch_id, process_replicate, group_id, timepoint_id]
    for token in parts:
        normalized = str(token).strip()
        if not ID_TOKEN_RE.fullmatch(normalized) or "__" in normalized:
            raise ExperimentBundleError(f"sample identity token is unsafe or contains the reserved '__' separator: {token!r}")
    return "MOFIBD__" + "__".join(str(token).strip() for token in parts)


def build_sample_id_v12(
    study_id: str, material: str, upa_lot: str, material_batch_id: str,
    batch_id: str, independent_unit_id: str, group_id: str, timepoint_id: str,
) -> str:
    """Canonical schema-1.2 sample ID keyed on the independent preparation unit.

    Schema 1.2 replaces the free-text ``process_replicate`` tag in the identity
    string with the audited ``independent_unit_id``. The legacy builder above is
    unchanged so that schema 1.0/1.1 identifiers keep their exact meaning.
    """
    parts = [study_id, material, upa_lot, material_batch_id, batch_id, independent_unit_id, group_id, timepoint_id]
    for token in parts:
        normalized = str(token).strip()
        if not ID_TOKEN_RE.fullmatch(normalized) or "__" in normalized:
            raise ExperimentBundleError(f"sample identity token is unsafe or contains the reserved '__' separator: {token!r}")
    return "MOFIBD__" + "__".join(str(token).strip() for token in parts)


def _safe_relative_artifact(bundle_dir: Path, uri: str) -> Path | None:
    if uri.startswith(("https://", "http://")):
        return None
    normalized = uri.replace("\\", "/")
    relative = PurePosixPath(normalized)
    if normalized.startswith("//") or re.match(r"^[A-Za-z]:", normalized) or relative.is_absolute() or any(part in {"..", ".", ""} for part in normalized.split("/")):
        raise ExperimentBundleError(f"raw artifact path must be a safe relative path or URL: {uri!r}")
    path = (bundle_dir / Path(*relative.parts)).resolve()
    try:
        path.relative_to(bundle_dir.resolve())
    except ValueError as exc:
        raise ExperimentBundleError(f"raw artifact path escapes bundle directory: {uri!r}") from exc
    return path


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _contains_synthetic_marker(path: Path) -> bool:
    marker = b"SYNTHETIC_TEST_ONLY"
    overlap = b""
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            candidate = overlap + chunk
            if marker in candidate:
                return True
            overlap = candidate[-(len(marker) - 1):]
    return False


def _validate_artifacts(
    bundle: dict[str, Any], bundle_dir: Path, *, allow_synthetic_test_only: bool,
) -> dict[str, dict[str, Any]]:
    rows = bundle.get("raw_artifacts")
    if not isinstance(rows, list) or not rows:
        raise ExperimentBundleError("raw_artifacts must list instrument files, CoA, and retained source records")
    index: dict[str, dict[str, Any]] = {}
    for i, row in enumerate(rows, start=1):
        context = f"raw_artifacts[{i}]"
        if not isinstance(row, dict):
            raise ExperimentBundleError(f"{context}: expected an object")
        record_id = _require(row.get("record_id"), context, "record_id")
        uri = _require(row.get("uri"), context, "uri")
        digest = _require(row.get("sha256"), context, "sha256").lower()
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ExperimentBundleError(f"{context}: sha256 must contain 64 hexadecimal characters")
        if record_id in index:
            raise ExperimentBundleError(f"{context}: duplicate record_id {record_id!r}")
        path = _safe_relative_artifact(bundle_dir, uri)
        verification = "EXTERNAL_REFERENCE_HASH_DECLARED_NOT_FETCHED"
        if path is not None:
            if path.is_symlink() or not path.is_file():
                raise ExperimentBundleError(f"{context}: raw file does not exist: {uri}")
            actual = _sha256_file(path)
            if actual != digest:
                raise ExperimentBundleError(f"{context}: SHA-256 mismatch for {uri}")
            if not allow_synthetic_test_only and _contains_synthetic_marker(path):
                raise ExperimentBundleError(f"{context}: SYNTHETIC_TEST_ONLY marker found in a real-data artifact")
            verification = "LOCAL_FILE_SHA256_VERIFIED"
        index[record_id] = {**row, "record_id": record_id, "uri": uri, "sha256": digest, "verification": verification, "_local_path": str(path) if path is not None else ""}
    return index


def _validate_coa(bundle: dict[str, Any], artifacts: dict[str, dict[str, Any]], schema_version: str) -> dict[str, Any]:
    coa = bundle.get("upa_coa")
    if not isinstance(coa, dict):
        raise ExperimentBundleError("upa_coa is required; UPA form and CoA assay basis cannot be inferred")
    for field in ("coa_id", "upa_lot", "drug_form", "assay_basis", "coa_record_id"):
        _require(coa.get(field), "upa_coa", field)
    if coa["drug_form"] not in {"free_base", "hemihydrate"}:
        raise ExperimentBundleError("upa_coa.drug_form must be free_base or hemihydrate")
    if coa["assay_basis"] not in {"drug_form", "free_base_equivalent"}:
        raise ExperimentBundleError("unknown CoA assay_basis; expected drug_form or free_base_equivalent")
    assay = _finite_number(coa.get("assay_fraction"), "upa_coa", "assay_fraction")
    if assay <= 0 or assay > 1:
        raise ExperimentBundleError("upa_coa.assay_fraction must be in (0, 1]")
    if coa["coa_record_id"] not in artifacts:
        raise ExperimentBundleError("upa_coa.coa_record_id does not link to a hashed raw CoA artifact")
    if schema_version == "1.2":
        free_base = _finite_number(coa.get("free_base_equivalent_fraction"), "upa_coa", "free_base_equivalent_fraction")
        if not 0 < free_base <= 1:
            raise ExperimentBundleError("upa_coa.free_base_equivalent_fraction must be in (0, 1]")
        ratio = UPA_ANHYDROUS_MW_G_MOL / UPA_HEMIHYDRATE_MW_G_MOL
        if coa["assay_basis"] == "free_base_equivalent":
            expected = assay
        elif coa["drug_form"] == "hemihydrate":
            expected = assay * ratio
        else:
            expected = assay
        if not math.isclose(free_base, expected, rel_tol=0, abs_tol=1e-9):
            raise ExperimentBundleError(
                "upa_coa.free_base_equivalent_fraction is inconsistent with assay_fraction, drug_form, "
                f"and assay_basis (expected {expected:.12g})"
            )
    return coa


def _row_list(bundle: dict[str, Any], field: str) -> list[dict[str, Any]]:
    rows = bundle.get(field)
    if not isinstance(rows, list) or not rows:
        raise ExperimentBundleError(f"{field} must contain rows; empty data are not treated as zero")
    if any(not isinstance(row, dict) for row in rows):
        raise ExperimentBundleError(f"{field} contains a non-object row")
    return rows


def _validate_qc(
    bundle: dict[str, Any], artifacts: dict[str, dict[str, Any]], collection_start_utc: datetime,
) -> list[dict[str, Any]]:
    rows = _row_list(bundle, "qc_records")
    for i, row in enumerate(rows, start=1):
        context = f"qc_records[{i}]"
        status = _require(row.get("status"), context, "status").upper()
        if status == "FAIL":
            raise ExperimentBundleError(f"QC_FAILED: {context} {row.get('qc_id', '')}; analysis stopped")
        if status != "PASS":
            raise ExperimentBundleError(f"QC_NOT_ASSESSED: {context} must pass its pre-frozen method-specific criterion")
        for field in ("qc_id", "sample_id", "analyte", "source_record_id", "criterion_frozen_utc", "criterion_reference", "unit"):
            _require(row.get(field), context, field)
        if row["source_record_id"] not in artifacts:
            raise ExperimentBundleError(f"{context}: source_record_id is not linked to a QC/instrument artifact")
        try:
            frozen_at = datetime.fromisoformat(str(row["criterion_frozen_utc"]).replace("Z", "+00:00"))
        except ValueError as exc:
            raise ExperimentBundleError(f"{context}: criterion_frozen_utc must be ISO-8601 with a timezone") from exc
        if frozen_at.tzinfo is None or frozen_at >= collection_start_utc:
            raise ExperimentBundleError(f"{context}: acceptance criterion was not frozen before sample collection")
        lower = _finite_number(row.get("lower_limit"), context, "lower_limit")
        upper = _finite_number(row.get("upper_limit"), context, "upper_limit")
        observed = _finite_number(row.get("observed_value"), context, "observed_value")
        if lower > upper:
            raise ExperimentBundleError(f"{context}: lower_limit exceeds upper_limit")
        if not lower <= observed <= upper:
            raise ExperimentBundleError(f"QC_FAILED: {context} observed value is outside the pre-frozen interval")
    return rows


def _validate_feed_measurements(
    bundle: dict[str, Any], samples: dict[str, dict[str, Any]],
    artifacts: dict[str, dict[str, Any]], schema_version: str,
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    rows = bundle.get("feed_measurements", [])
    if schema_version == "1.0":
        if rows not in ([], None):
            raise ExperimentBundleError("feed_measurements requires schema_version '1.1'")
        return {}, []
    rows = _row_list(bundle, "feed_measurements")
    if schema_version == "1.2":
        aggregation = _require((bundle.get("method") or {}).get("feed_aggregation"), "method", "feed_aggregation")
        if aggregation != "ARITHMETIC_MEAN_OF_TECHNICAL_INJECTIONS":
            raise ExperimentBundleError(
                "method.feed_aggregation must be pre-frozen as ARITHMETIC_MEAN_OF_TECHNICAL_INJECTIONS for schema 1.2"
            )
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seen: set[tuple[str, str, str]] = set()
    normalized_rows: list[dict[str, Any]] = []
    for i, row in enumerate(rows, start=1):
        context = f"feed_measurements[{i}]"
        sample_id = _require(row.get("sample_id"), context, "sample_id")
        sample = samples.get(sample_id)
        if sample is None:
            raise ExperimentBundleError(f"{context}: unknown sample_id")
        if _require(row.get("batch_id"), context, "batch_id") != sample["batch_id"]:
            raise ExperimentBundleError(f"{context}: batch_id does not match sample_id")
        feed_id = _require(row.get("feed_id"), context, "feed_id")
        if _require(row.get("analyte"), context, "analyte").upper() != "UPA":
            raise ExperimentBundleError(f"{context}: the input feed must quantify parent UPA")
        if str(row.get("analyte_role", "parent")).lower() != "parent":
            raise ExperimentBundleError(f"{context}: input denominator must be parent UPA, not a degradant")
        status = _require(row.get("measurement_status"), context, "measurement_status").lower()
        if status != "measured":
            raise ExperimentBundleError(f"{context}: feed UPA must be quantified above LOQ before analysis")
        technical_id = _require(row.get("technical_replicate_id"), context, "technical_replicate_id")
        key = (sample_id, "UPA", technical_id)
        if key in seen:
            raise ExperimentBundleError(f"{context}: duplicate feed sample/analyte/technical replicate key {key!r}")
        seen.add(key)
        for field in ("instrument_run_id", "injection_id", "source_record_id"):
            _require(row.get(field), context, field)
        if row["source_record_id"] not in artifacts:
            raise ExperimentBundleError(f"{context}: source_record_id is not linked to a hashed raw instrument artifact")
        concentration_raw = _finite_number(row.get("concentration_value"), context, "concentration_value")
        concentration_factor = _unit_to_mg_ml(_require(row.get("concentration_unit"), context, "concentration_unit"), context)
        concentration_mg_ml = concentration_raw * concentration_factor
        if concentration_mg_ml <= 0:
            raise ExperimentBundleError(f"{context}: quantified feed concentration must be positive")
        dilution = _finite_number(row.get("dilution_factor"), context, "dilution_factor")
        volume = _finite_number(row.get("feed_volume_ml"), context, "feed_volume_ml")
        equivalent = _finite_number(row.get("upa_equivalent_factor"), context, "upa_equivalent_factor")
        if min(dilution, volume, equivalent) <= 0:
            raise ExperimentBundleError(f"{context}: dilution_factor, feed_volume_ml, and upa_equivalent_factor must be positive")
        loq_raw = _finite_number(row.get("loq_value"), context, "loq_value")
        loq_factor = _unit_to_mg_ml(_require(row.get("loq_unit"), context, "loq_unit"), context)
        if concentration_mg_ml < loq_raw * loq_factor:
            raise ExperimentBundleError(f"{context}: feed concentration is below LOQ; input denominator is not quantifiable")
        amount = concentration_mg_ml * dilution * volume * equivalent
        normalized = {
            **row, "sample_id": sample_id, "feed_id": feed_id,
            "technical_replicate_id": technical_id,
            "computed_concentration_mg_ml": concentration_mg_ml,
            "upa_equivalent_mg": amount,
        }
        normalized_rows.append(normalized)
        grouped[sample_id].append(normalized)

    overrides: dict[str, dict[str, Any]] = {}
    missing = sorted(set(samples) - set(grouped))
    if missing:
        raise ExperimentBundleError(f"feed_measurements missing for sample(s): {missing[:5]}")
    for sample_id, group in grouped.items():
        if len(group) < 2:
            raise ExperimentBundleError(f"sample {sample_id}: input feed assay requires at least two technical injections")
        if len({row["feed_id"] for row in group}) != 1:
            raise ExperimentBundleError(f"sample {sample_id}: feed_id differs across technical injections")
        volumes = {float(row["feed_volume_ml"]) for row in group}
        if len(volumes) != 1:
            raise ExperimentBundleError(f"sample {sample_id}: feed volume differs across injections")
        amounts = [float(row["upa_equivalent_mg"]) for row in group]
        overrides[sample_id] = {
            "upa_equivalent_mg": sum(amounts) / len(amounts),
            "upa_equivalent_sd_mg": statistics.stdev(amounts),
            "technical_replicate_n": len(amounts),
        }
    return overrides, normalized_rows


def _validate_real_method_gate(
    bundle: dict[str, Any], artifacts: dict[str, dict[str, Any]], data_class: str,
) -> None:
    if data_class != "REAL_EXPERIMENTAL_DATA":
        return
    method = bundle["method"]
    if str(method.get("method_status", "")).upper() != "LAB_VALIDATED":
        raise ExperimentBundleError("real experimental analysis requires method_status 'LAB_VALIDATED'")
    validation_id = _require(method.get("validation_record_id"), "method", "validation_record_id")
    if validation_id not in artifacts:
        raise ExperimentBundleError("method.validation_record_id does not link to a hashed method-validation artifact")


def _validate_carrier_mass(
    row: dict[str, Any], context: str, artifacts: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Validate a schema-1.2 structured carrier mass and return dry-basis fields."""
    record = row.get("carrier_mass")
    if not isinstance(record, dict):
        raise ExperimentBundleError(
            f"{context}: carrier_mass must be an object in schema 1.2; a bare carrier_mass_mg cannot prove dry basis"
        )
    for field in (
        "as_weighed_value", "as_weighed_unit", "basis", "water_content_fraction",
        "water_content_method", "water_content_record_id", "dry_mass_mg",
        "weighing_record_id", "conversion_record_id", "conversion_equation",
    ):
        _require(record.get(field), context + ".carrier_mass", field)
    basis = str(record["basis"]).strip().lower()
    if basis not in {"wet", "dry"}:
        raise ExperimentBundleError(f"{context}: carrier_mass.basis must be wet or dry")
    water = _finite_number(record.get("water_content_fraction"), context + ".carrier_mass", "water_content_fraction")
    if not 0 <= water < 1:
        raise ExperimentBundleError(f"{context}: carrier_mass.water_content_fraction must be in [0, 1)")
    weighed_factor = _mass_to_mg(str(record["as_weighed_unit"]), context + ".carrier_mass")
    weighed_mg = _finite_number(record.get("as_weighed_value"), context + ".carrier_mass", "as_weighed_value") * weighed_factor
    if weighed_mg <= 0:
        raise ExperimentBundleError(f"{context}: carrier_mass.as_weighed_value must be positive")
    computed_dry = weighed_mg * (1.0 - water)
    supplied_dry = _finite_number(record.get("dry_mass_mg"), context + ".carrier_mass", "dry_mass_mg")
    if not math.isclose(computed_dry, supplied_dry, rel_tol=1e-9, abs_tol=1e-9):
        raise ExperimentBundleError(
            f"{context}: carrier_mass.dry_mass_mg does not equal as-weighed mass x (1 - water_content_fraction); "
            "the conversion record is not reproducible"
        )
    equation = str(record["conversion_equation"]).strip()
    allowed = {
        "dry_mass_mg = as_weighed_mg * (1 - water_content_fraction)",
        "dry_mass_mg = as_weighed_value_in_mg * (1 - water_content_fraction)",
    }
    if equation not in allowed:
        raise ExperimentBundleError(f"{context}: carrier_mass.conversion_equation is not a supported dry-basis equation")
    for field in ("water_content_record_id", "weighing_record_id", "conversion_record_id"):
        if str(record[field]) not in artifacts:
            raise ExperimentBundleError(f"{context}: carrier_mass.{field} is not linked to a hashed raw record")
    return {
        "carrier_mass_mg": computed_dry,
        "carrier_mass_unit": "mg",
        "carrier_mass_basis": "dry",
        "carrier_mass_as_weighed_mg": weighed_mg,
        "carrier_mass_as_weighed_basis": basis,
        "carrier_water_content_fraction": water,
        "carrier_mass_conversion_record_id": str(record["conversion_record_id"]),
    }


def _validate_recovery_registry(
    bundle: dict[str, Any], artifacts: dict[str, dict[str, Any]], schema_version: str,
) -> dict[str, dict[str, Any]]:
    """Validate structured extraction-recovery corrections before any row uses them."""
    rows = bundle.get("recovery_corrections", [])
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ExperimentBundleError("recovery_corrections must be an array of objects")
    if rows and schema_version != "1.2":
        raise ExperimentBundleError("recovery_corrections requires schema_version '1.2'")
    method = bundle.get("method") or {}
    registry: dict[str, dict[str, Any]] = {}
    for i, row in enumerate(rows, start=1):
        context = f"recovery_corrections[{i}]"
        correction_id = _require(row.get("correction_id"), context, "correction_id")
        if correction_id in registry:
            raise ExperimentBundleError(f"{context}: duplicate correction_id {correction_id!r}")
        if _require(row.get("correction_type"), context, "correction_type").upper() != "EXTRACTION_RECOVERY":
            raise ExperimentBundleError(f"{context}: correction_type must be EXTRACTION_RECOVERY")
        if _require(row.get("factor_definition"), context, "factor_definition").strip() != RECOVERY_EQUATION:
            raise ExperimentBundleError(f"{context}: factor_definition must be exactly {RECOVERY_EQUATION!r}")
        recovery = _finite_number(row.get("recovery_fraction"), context, "recovery_fraction")
        if not 0 < recovery <= 1.5:
            raise ExperimentBundleError(f"{context}: recovery_fraction must be > 0 and <= 1.5")
        status = _require(row.get("validation_status"), context, "validation_status").upper()
        if status not in {"VALIDATED", "NOT_VALIDATED"}:
            raise ExperimentBundleError(f"{context}: validation_status must be VALIDATED or NOT_VALIDATED")
        for field in ("analyte", "material", "matrix", "method_id", "method_version"):
            _require(row.get(field), context, field)
        if str(row["method_id"]) != str(method.get("method_id")) or str(row["method_version"]) != str(method.get("method_version")):
            raise ExperimentBundleError(f"{context}: recovery method_id/version must match the bundle method")
        validation_record = _require(row.get("validation_record_id"), context, "validation_record_id")
        approval_record = _require(row.get("approval_record_id"), context, "approval_record_id")
        for field, value in (("validation_record_id", validation_record), ("approval_record_id", approval_record)):
            if value not in artifacts:
                raise ExperimentBundleError(f"{context}: {field} is not linked to a hashed raw validation/approval record")
        approved_text = _require(row.get("approved_utc"), context, "approved_utc")
        try:
            approved = datetime.fromisoformat(approved_text.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ExperimentBundleError(f"{context}: approved_utc must be ISO-8601 with a timezone") from exc
        if approved.tzinfo is None:
            raise ExperimentBundleError(f"{context}: approved_utc must include a timezone")
        fraction_class = str(row.get("fraction_class") or "").strip() or None
        if fraction_class is not None and fraction_class not in {
            "bound_solid", "supernatant", "wash", "precipitate", "filter_rinse", "vessel_rinse", "other",
        }:
            raise ExperimentBundleError(f"{context}: fraction_class scope is not a recognised fraction class")
        registry[correction_id] = {
            **row, "correction_id": correction_id, "recovery_fraction": recovery,
            "validation_status": status, "fraction_class": fraction_class,
        }
    return registry


def _apply_recovery_correction(
    row: dict[str, Any], context: str, sample: dict[str, Any],
    registry: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    """Verify one row-level correction; return the register row to persist."""
    correction = row.get("recovery_correction")
    declared_id = str(row.get("recovery_correction_id") or "").strip()
    if not correction:
        # A bare row-level correction id cannot be verified: silently ignoring it
        # would emit a measurement that claims a correction which was never applied.
        if declared_id:
            raise ExperimentBundleError(
                f"{context}: recovery_correction_id {declared_id!r} was declared without a structured "
                "recovery_correction object; the correction cannot be verified"
            )
        return None
    if not isinstance(correction, dict):
        raise ExperimentBundleError(f"{context}: recovery_correction must be an object")
    correction_id = _require(correction.get("correction_id"), context, "recovery_correction.correction_id")
    if declared_id and declared_id != correction_id:
        raise ExperimentBundleError(
            f"{context}: recovery_correction_id {declared_id!r} does not match the structured "
            f"recovery_correction.correction_id {correction_id!r}"
        )
    entry = registry.get(correction_id)
    if entry is None:
        raise ExperimentBundleError(f"{context}: recovery_correction_id {correction_id!r} is not registered")
    if entry["validation_status"] != "VALIDATED":
        raise ExperimentBundleError(f"{context}: unvalidated recovery correction cannot be applied")
    if str(correction.get("input_already_corrected", "")).strip().lower() in {"true", "yes", "1"}:
        raise ExperimentBundleError(f"{context}: recovery correction was already applied; double correction refused")
    if entry["analyte"] != str(row.get("analyte")):
        raise ExperimentBundleError(f"{context}: recovery correction analyte scope does not match")
    if entry["material"] != str(sample.get("material")):
        raise ExperimentBundleError(f"{context}: recovery correction material scope does not match; cross-material correction refused")
    if entry.get("material_batch_id") and str(entry["material_batch_id"]) != str(sample.get("material_batch_id")):
        raise ExperimentBundleError(f"{context}: recovery correction material_batch_id scope does not match")
    if entry.get("fraction_class") and entry["fraction_class"] != str(row.get("fraction_class")):
        raise ExperimentBundleError(f"{context}: recovery correction fraction_class scope does not match")
    target = _require(correction.get("target_field"), context, "recovery_correction.target_field")
    expected_target = "concentration_value" if row.get("quantitation_basis") == "concentration" else "peak_area"
    if target != expected_target:
        raise ExperimentBundleError(f"{context}: recovery_correction.target_field must match quantitation_basis")
    raw = _finite_number(correction.get("raw_value"), context, "recovery_correction.raw_value")
    corrected = _finite_number(correction.get("corrected_value"), context, "recovery_correction.corrected_value")
    expected_corrected = raw / entry["recovery_fraction"]
    if not math.isclose(corrected, expected_corrected, rel_tol=1e-12, abs_tol=1e-15):
        raise ExperimentBundleError(f"{context}: corrected value does not equal raw value / validated recovery fraction")
    used = _finite_number(row.get(target), context, target)
    if not math.isclose(used, corrected, rel_tol=0, abs_tol=1e-12):
        raise ExperimentBundleError(f"{context}: corrected response differs from the value sent to the calculation core")
    blank = row.get("blank_correction")
    if blank:
        blank_corrected = _finite_number(blank.get("corrected_response"), context, "blank_correction.corrected_response")
        if not math.isclose(blank_corrected, raw, rel_tol=0, abs_tol=1e-12):
            raise ExperimentBundleError(
                f"{context}: blank subtraction and recovery correction order is inconsistent; "
                "raw_value must equal the blank-corrected response"
            )
    row["raw_measured_value"] = raw
    row["recovery_correction_id"] = correction_id
    return {
        "recovery_correction_id": correction_id, "sample_id": row.get("sample_id"),
        "fraction_id": row.get("fraction_id"), "analyte": row.get("analyte"),
        "target_field": target, "raw_value": raw, "corrected_value": corrected,
        "recovery_fraction": entry["recovery_fraction"],
        "recovery_fraction_sd": entry.get("recovery_fraction_sd"),
        "correction_type": entry["correction_type"], "material": entry["material"],
        "material_batch_id": entry.get("material_batch_id"), "matrix": entry["matrix"],
        "fraction_class_scope": entry.get("fraction_class"),
        "method_id": entry["method_id"], "method_version": entry["method_version"],
        "validation_record_id": entry["validation_record_id"],
        "approval_record_id": entry["approval_record_id"], "approved_utc": entry["approved_utc"],
        "blank_correction_applied_first": bool(blank),
        "original_value_retained": True,
    }


def _validate_rows(
    bundle: dict[str, Any], artifacts: dict[str, dict[str, Any]], coa: dict[str, Any], schema_version: str,
    recovery_registry: dict[str, dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    samples = _row_list(bundle, "samples")
    measurements = _row_list(bundle, "measurements")
    calibration = bundle.get("calibration", [])
    if not isinstance(calibration, list) or any(not isinstance(row, dict) for row in calibration):
        raise ExperimentBundleError("calibration must be an array of objects")
    sample_map: dict[str, dict[str, Any]] = {}
    for i, row in enumerate(samples, start=1):
        context = f"samples[{i}]"
        sample_id = _require(row.get("sample_id"), context, "sample_id")
        if sample_id in sample_map:
            raise ExperimentBundleError(f"{context}: duplicate sample_id {sample_id!r}")
        batch_id = _require(row.get("batch_id"), context, "batch_id")
        for field in ("material", "process_replicate", "material_batch_id", "source_record_id", "coa_id"):
            _require(row.get(field), context, field)
        if row["source_record_id"] not in artifacts:
            raise ExperimentBundleError(f"{context}: source_record_id is not linked to a verified raw artifact")
        if row["coa_id"] != coa["coa_id"]:
            raise ExperimentBundleError(f"{context}: sample uses a different CoA than the declared UPA lot")
        if row.get("drug_form") != coa["drug_form"] or row.get("assay_basis") != coa["assay_basis"]:
            raise ExperimentBundleError(f"{context}: sample CoA form/basis differs from upa_coa")
        try:
            assay_fraction = float(row.get("assay_fraction"))
        except (TypeError, ValueError) as exc:
            raise ExperimentBundleError(f"{context}: assay_fraction is required") from exc
        if not math.isclose(assay_fraction, float(coa["assay_fraction"]), rel_tol=0, abs_tol=1e-12):
            raise ExperimentBundleError(f"{context}: assay_fraction differs from linked CoA")
        if schema_version == "1.1":
            group_id = _require(row.get("group_id"), context, "group_id")
            timepoint_id = _require(row.get("timepoint_id"), context, "timepoint_id")
            expected_id = build_sample_id(
                str(bundle["study_id"]), str(row["material"]), str(coa["upa_lot"]),
                str(row["material_batch_id"]), batch_id, str(row["process_replicate"]), group_id, timepoint_id,
            )
            if sample_id != expected_id:
                raise ExperimentBundleError(f"{context}: sample_id does not match study/material/UPA lot/material batch/process batch/replicate/group/timepoint lineage; expected {expected_id!r}")
        if schema_version == "1.2":
            group_id = _require(row.get("group_id"), context, "group_id")
            timepoint_id = _require(row.get("timepoint_id"), context, "timepoint_id")
            unit_id = _require(row.get("independent_unit_id"), context, "independent_unit_id")
            expected_id = build_sample_id_v12(
                str(bundle["study_id"]), str(row["material"]), str(coa["upa_lot"]),
                str(row["material_batch_id"]), batch_id, unit_id, group_id, timepoint_id,
            )
            if sample_id != expected_id:
                raise ExperimentBundleError(
                    f"{context}: sample_id does not match study/material/UPA lot/material batch/process batch/"
                    f"independent unit/group/timepoint lineage; expected {expected_id!r}"
                )
            carrier = _validate_carrier_mass(row, context, artifacts)
            row.update(carrier)
            row["carrier_mass_object"] = row.get("carrier_mass")
        expected = row.get("expected_fraction_ids")
        if isinstance(expected, list):
            expected = ";".join(str(x) for x in expected)
            row["expected_fraction_ids"] = expected
        classes = row.get("expected_fraction_classes")
        if isinstance(classes, list):
            fraction_classes = set(str(x) for x in classes)
        else:
            fraction_classes = set(str(classes or "").replace("|", ";").split(";")) - {""}
        if not REQUIRED_FRACTION_CLASSES.issubset(fraction_classes):
            missing = sorted(REQUIRED_FRACTION_CLASSES - fraction_classes)
            raise ExperimentBundleError(f"{context}: required mass-balance fractions missing: {missing}")
        sample_map[sample_id] = {**row, "sample_id": sample_id, "batch_id": batch_id}

    if schema_version == "1.2":
        verified, note = validate_independent_units(list(sample_map.values()))
        if not verified:
            raise ExperimentBundleError(f"independent-unit declaration incomplete: {note}")

    measurement_keys: set[tuple[str, str, str, str]] = set()
    recovery_register: list[dict[str, Any]] = []
    for i, row in enumerate(measurements, start=1):
        context = f"measurements[{i}]"
        sample_id = _require(row.get("sample_id"), context, "sample_id")
        sample = sample_map.get(sample_id)
        if sample is None:
            raise ExperimentBundleError(f"{context}: unknown sample_id {sample_id!r} (cross-sample or missing sample)")
        batch_id = _require(row.get("batch_id"), context, "batch_id")
        if batch_id != sample["batch_id"]:
            raise ExperimentBundleError(f"{context}: batch_id does not match sample_id; possible sample mix-up")
        fraction_id = _require(row.get("fraction_id"), context, "fraction_id")
        analyte = _require(row.get("analyte"), context, "analyte")
        technical_replicate_id = _require(row.get("technical_replicate_id"), context, "technical_replicate_id")
        measurement_key = (sample_id, fraction_id, analyte, technical_replicate_id)
        if measurement_key in measurement_keys:
            raise ExperimentBundleError(f"{context}: duplicate sample/fraction/analyte/technical replicate key {measurement_key!r}")
        measurement_keys.add(measurement_key)
        for field in ("instrument_run_id", "injection_id", "source_record_id"):
            _require(row.get(field), context, field)
        if row["source_record_id"] not in artifacts:
            raise ExperimentBundleError(f"{context}: source_record_id is not linked to a hashed instrument artifact")
        if schema_version == "1.1":
            for field in ("lod_value", "lod_unit", "loq_value", "loq_unit"):
                _require(row.get(field), context, field)
        status = str(row.get("measurement_status", "")).strip().lower()
        if status in {"missing", "not_measured", "not measured", "not_applicable", "n/a", ""}:
            raise ExperimentBundleError(f"{context}: {status or 'blank'} means missing/not measured, not zero; calculation refused")
        if status not in {"measured", "below_lod", "below_loq", "zero_reported"}:
            raise ExperimentBundleError(f"{context}: unsupported measurement_status {status!r}")
        if row.get("quantitation_basis") == "concentration":
            if row.get("concentration_value") not in (None, "") and _finite_number(row["concentration_value"], context, "concentration_value") < 0:
                raise ExperimentBundleError(f"{context}: negative blank-corrected concentration is invalid")
        if row.get("quantitation_basis") == "peak_area":
            if row.get("peak_area") not in (None, "") and _finite_number(row["peak_area"], context, "peak_area") < 0:
                raise ExperimentBundleError(f"{context}: negative blank-corrected peak area is invalid")
        correction = row.get("blank_correction")
        if correction:
            if not isinstance(correction, dict):
                raise ExperimentBundleError(f"{context}: blank_correction must be an object")
            sample_response = _finite_number(correction.get("sample_response"), context, "blank_correction.sample_response")
            blank_response = _finite_number(correction.get("blank_response"), context, "blank_correction.blank_response")
            corrected_response = sample_response - blank_response
            if corrected_response < 0:
                raise ExperimentBundleError(f"{context}: negative blank-corrected response retained as an analysis failure; calculation refused")
            supplied = _finite_number(correction.get("corrected_response"), context, "blank_correction.corrected_response")
            if not math.isclose(corrected_response, supplied, rel_tol=0, abs_tol=1e-12):
                raise ExperimentBundleError(f"{context}: corrected_response does not equal raw sample response minus blank")
            target = _require(correction.get("target_field"), context, "blank_correction.target_field")
            expected_target = "concentration_value" if row.get("quantitation_basis") == "concentration" else "peak_area"
            if target != expected_target:
                raise ExperimentBundleError(f"{context}: blank_correction.target_field must match quantitation_basis")
            used_response = _finite_number(row.get(target), context, target)
            recovery = row.get("recovery_correction")
            if recovery:
                next_stage_value = _finite_number(recovery.get("raw_value"), context, "recovery_correction.raw_value")
                if not math.isclose(corrected_response, next_stage_value, rel_tol=0, abs_tol=1e-12):
                    raise ExperimentBundleError(
                        f"{context}: blank subtraction and recovery correction order is inconsistent; "
                        "corrected_response must equal the recovery raw_value"
                    )
            elif not math.isclose(corrected_response, used_response, rel_tol=0, abs_tol=1e-12):
                raise ExperimentBundleError(f"{context}: corrected response differs from the value sent to the calculation core")
            correction_unit = _require(correction.get("unit"), context, "blank_correction.unit")
            if target == "concentration_value" and correction_unit != row.get("concentration_unit"):
                raise ExperimentBundleError(f"{context}: blank-correction unit differs from concentration_unit")
        register_row = _apply_recovery_correction(
            row, context, sample, recovery_registry or {},
        )
        if register_row is not None:
            recovery_register.append(register_row)
    for i, row in enumerate(calibration, start=1):
        context = f"calibration[{i}]"
        source_record_id = _require(row.get("source_record_id"), context, "source_record_id")
        if source_record_id not in artifacts:
            raise ExperimentBundleError(f"{context}: source_record_id is not linked to raw standard data")
        _require(row.get("instrument_run_id"), context, "instrument_run_id")

    # The analyzer requires all declared sample × fraction × analyte cells.
    observed_classes: dict[str, set[str]] = defaultdict(set)
    for row in measurements:
        observed_classes[str(row["sample_id"])].add(str(row.get("fraction_class", "")).strip())
    for sample_id, sample in sample_map.items():
        expected_classes = set(sample.get("expected_fraction_classes", [])) if isinstance(sample.get("expected_fraction_classes"), list) else set(str(sample.get("expected_fraction_classes", "")).replace("|", ";").split(";"))
        if not expected_classes.issubset(observed_classes[sample_id]):
            missing = sorted(expected_classes - observed_classes[sample_id])
            raise ExperimentBundleError(f"sample {sample_id}: declared fraction class has no measurement row: {missing}")
    return samples, measurements, calibration, recovery_register


def _validate_events(bundle: dict[str, Any]) -> list[dict[str, Any]]:
    events = bundle.get("analysis_events", [])
    if not isinstance(events, list) or any(not isinstance(event, dict) for event in events):
        raise ExperimentBundleError("analysis_events must be an array of objects")
    unresolved = [event for event in events if str(event.get("status", "")).upper() not in {"RESOLVED", "DOCUMENTED_NONBLOCKING"}]
    if unresolved:
        raise ExperimentBundleError(f"unresolved instrument/analysis failure event(s) block attribution: {unresolved[:3]}")
    return events


def _validate_serial_sampling(bundle: dict[str, Any], samples: dict[str, dict[str, Any]], artifacts: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    rows = bundle.get("serial_sampling", [])
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ExperimentBundleError("serial_sampling must be an array of objects")
    if not rows:
        return []
    method = bundle.get("method")
    if not isinstance(method, dict):
        raise ExperimentBundleError("method metadata is required for serial sampling")
    tolerance = _finite_number(method.get("serial_volume_tolerance_ml"), "method", "serial_volume_tolerance_ml")
    if tolerance < 0:
        raise ExperimentBundleError("method.serial_volume_tolerance_ml must be nonnegative and pre-frozen")
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    identity: dict[str, tuple[str, str]] = {}
    for i, row in enumerate(rows, start=1):
        context = f"serial_sampling[{i}]"
        sample_id = _require(row.get("sample_id"), context, "sample_id")
        if sample_id not in samples:
            raise ExperimentBundleError(f"{context}: unknown sample_id")
        batch_id = _require(row.get("batch_id"), context, "batch_id")
        if batch_id != samples[sample_id]["batch_id"]:
            raise ExperimentBundleError(f"{context}: batch_id does not match sample_id")
        source_id = _require(row.get("source_record_id"), context, "source_record_id")
        if source_id not in artifacts:
            raise ExperimentBundleError(f"{context}: missing linked raw chromatogram record")
        series = _require(row.get("series_id"), context, "series_id")
        pair = (sample_id, batch_id)
        if series in identity and identity[series] != pair:
            raise ExperimentBundleError(f"{context}: series_id is reused across samples/batches")
        identity[series] = pair
        groups[series].append(row)
    corrected: list[dict[str, Any]] = []
    for series, group in groups.items():
        try:
            result = correct_serial_sampling(group)
        except SerialSamplingError as exc:
            raise ExperimentBundleError(f"serial sampling {series}: {exc}") from exc
        # A closed vessel series cannot receive more replacement medium than it withdrew.
        for index, row in enumerate(result, start=1):
            if float(row["replacement_volume_ml"]) > float(row["sample_volume_ml"]) + 1e-9:
                raise ExperimentBundleError(f"serial sampling {series} row {index}: EXCESS_REPLACEMENT_VOLUME")
            if index > 1 and abs(float(row["volume_balance_delta_ml"])) > tolerance:
                raise ExperimentBundleError(f"serial sampling {series} row {index}: vessel-volume balance differs by more than the pre-frozen {tolerance:g} mL tolerance")
            corrected.append(row)
    return corrected


def _validate_elemental_leaching(bundle: dict[str, Any], sample_map: dict[str, dict[str, Any]], artifacts: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    rows = bundle.get("elemental_leaching", [])
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ExperimentBundleError("elemental_leaching must be an array of objects")
    for i, row in enumerate(rows, start=1):
        context = f"elemental_leaching[{i}]"
        sample_id = _require(row.get("sample_id"), context, "sample_id")
        if sample_id not in sample_map:
            raise ExperimentBundleError(f"{context}: unknown sample_id")
        if _require(row.get("batch_id"), context, "batch_id") != sample_map[sample_id]["batch_id"]:
            raise ExperimentBundleError(f"{context}: batch_id does not match sample_id")
        _require(row.get("analyte"), context, "analyte")
        if str(row.get("analyte", "")).upper() == "UPA":
            raise ExperimentBundleError(f"{context}: UPA does not belong in elemental/ligand leaching table")
        _require(row.get("value"), context, "value")
        _require(row.get("unit"), context, "unit")
        source_id = _require(row.get("source_record_id"), context, "source_record_id")
        if source_id not in artifacts:
            raise ExperimentBundleError(f"{context}: source_record_id is not linked to ICP/ligand instrument file")
    return rows


def _write_rows(path: Path, rows: list[dict[str, Any]], headers: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = headers or list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value for key, value in row.items()})


def write_bundle_hash_index(outdir: Path) -> None:
    """Refresh the output manifest after execution metadata has been written."""
    indexed_files = []
    for path in sorted(outdir.rglob("*")):
        if path.is_file() and path.name != "sha256_index.csv":
            indexed_files.append({"path": path.relative_to(outdir).as_posix(), "bytes": path.stat().st_size, "sha256": _sha256_file(path)})
    _write_rows(outdir / "sha256_index.csv", indexed_files)


def ingest_experiment_bundle(
    bundle_path: Path,
    outdir: Path,
    *,
    allow_synthetic_test_only: bool = False,
) -> dict[str, Any]:
    """Validate and analyze one JSON bundle; CLI never enables the test-only escape hatch."""
    if outdir.exists():
        raise ExperimentBundleError(f"output directory already exists; refusing to overwrite: {outdir}")
    if not bundle_path.is_file():
        raise ExperimentBundleError(f"bundle JSON does not exist: {bundle_path}")
    if bundle_path.stat().st_size > 20 * 1024 * 1024:
        raise ExperimentBundleError("bundle JSON exceeds the 20 MiB input limit")
    raw = bundle_path.read_bytes()
    bundle_sha = hashlib.sha256(raw).hexdigest()
    try:
        bundle = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ExperimentBundleError(f"invalid UTF-8 JSON: {exc}") from exc
    if not isinstance(bundle, dict) or str(bundle.get("schema_version")) not in {"1.0", "1.1", "1.2"}:
        raise ExperimentBundleError("schema_version must be the string '1.0', '1.1', or '1.2'")
    schema_version = str(bundle["schema_version"])
    data_class = _require(bundle.get("data_class"), "bundle", "data_class")
    if data_class == "SYNTHETIC_TEST_ONLY" and not allow_synthetic_test_only:
        raise ExperimentBundleError("SYNTHETIC_TEST_ONLY bundle refused by the real-data CLI")
    if data_class not in {"REAL_EXPERIMENTAL_DATA", "SYNTHETIC_TEST_ONLY"}:
        raise ExperimentBundleError("data_class must be REAL_EXPERIMENTAL_DATA or SYNTHETIC_TEST_ONLY")
    if data_class == "REAL_EXPERIMENTAL_DATA" and b"SYNTHETIC_TEST_ONLY" in raw:
        raise ExperimentBundleError("SYNTHETIC_TEST_ONLY marker found in a bundle declared as real data")
    if data_class == "REAL_EXPERIMENTAL_DATA" and schema_version not in {"1.1", "1.2"}:
        raise ExperimentBundleError("real experimental bundles require schema_version '1.1' or '1.2' with sample-lineage fields")
    _require(bundle.get("study_id"), "bundle", "study_id")
    _require(bundle.get("bundle_id"), "bundle", "bundle_id")
    start_text = _require(bundle.get("sample_collection_started_utc"), "bundle", "sample_collection_started_utc")
    try:
        collection_start = datetime.fromisoformat(start_text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ExperimentBundleError("sample_collection_started_utc must be ISO-8601 with a timezone") from exc
    if collection_start.tzinfo is None:
        raise ExperimentBundleError("sample_collection_started_utc must include a timezone")
    method = bundle.get("method")
    if not isinstance(method, dict):
        raise ExperimentBundleError("method must be an object with method_id and method_version")
    for field in ("method_id", "method_version", "method_status"):
        _require(method.get(field), "method", field)
    if str(method["method_status"]).upper() not in {"IN_DEVELOPMENT", "LAB_VALIDATED", "NOT_ASSESSED"}:
        raise ExperimentBundleError("method.method_status must be IN_DEVELOPMENT, LAB_VALIDATED, or NOT_ASSESSED")
    artifacts = _validate_artifacts(bundle, bundle_path.parent, allow_synthetic_test_only=allow_synthetic_test_only)
    _validate_real_method_gate(bundle, artifacts, data_class)
    coa = _validate_coa(bundle, artifacts, schema_version)
    recovery_registry = _validate_recovery_registry(bundle, artifacts, schema_version)
    samples, measurements, calibration, recovery_register = _validate_rows(
        bundle, artifacts, coa, schema_version, recovery_registry,
    )
    event_rows = _validate_events(bundle)
    sample_map = {str(row["sample_id"]): row for row in samples}
    qc_rows = _validate_qc(bundle, artifacts, collection_start)
    input_amount_overrides, feed_rows = _validate_feed_measurements(bundle, sample_map, artifacts, schema_version)
    if data_class == "REAL_EXPERIMENTAL_DATA":
        missing_qc = sorted(
            sample_id for sample_id in sample_map
            if not any(str(row.get("sample_id")) == sample_id and str(row.get("analyte", "")).upper() == "UPA" for row in qc_rows)
        )
        if missing_qc:
            raise ExperimentBundleError(f"UPA method QC records missing for sample(s): {missing_qc[:5]}")
    serial_results = _validate_serial_sampling(bundle, sample_map, artifacts)
    leaching = _validate_elemental_leaching(bundle, sample_map, artifacts)

    with tempfile.TemporaryDirectory(prefix="mofibd_bundle_") as tmp:
        temp = Path(tmp)
        sample_path, measurement_path, calibration_path = temp / "samples.csv", temp / "measurements.csv", temp / "calibration.csv"
        _write_rows(sample_path, samples, list(TEMPLATE_HEADERS["samples"]))
        _write_rows(measurement_path, measurements, list(TEMPLATE_HEADERS["measurements"]))
        _write_rows(calibration_path, calibration, list(TEMPLATE_HEADERS["calibration"]))
        analysis = analyze_quality_balance(
            sample_path, measurement_path, calibration_path if calibration else None,
            input_amount_overrides=input_amount_overrides or None,
        )
    provenance: dict[tuple[str, str, str], dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for row in measurements:
        key = (str(row["sample_id"]), str(row["fraction_id"]), str(row["analyte"]))
        provenance[key]["source_record_ids"].add(str(row["source_record_id"]))
        provenance[key]["instrument_run_ids"].add(str(row["instrument_run_id"]))
        provenance[key]["injection_ids"].add(str(row["injection_id"]))
    for output_rows in (analysis.measurement_details, analysis.fraction_results):
        for row in output_rows:
            key = (str(row["sample_id"]), str(row["fraction_id"]), str(row["analyte"]))
            for field, values in provenance[key].items():
                row[field] = ";".join(sorted(values))

    if outdir.exists():
        raise ExperimentBundleError(f"output directory appeared during validation; refusing to overwrite: {outdir}")
    outdir.mkdir(parents=True, exist_ok=False)
    source_copy = outdir / f"source_bundle_{bundle_sha}.json"
    with source_copy.open("xb") as handle:
        handle.write(raw)
    artifact_register = []
    for artifact in artifacts.values():
        source_path = Path(artifact["_local_path"]) if artifact.get("_local_path") else None
        if source_path is not None:
            safe_id = re.sub(r"[^A-Za-z0-9_-]+", "_", str(artifact["record_id"]))[:64]
            suffix = source_path.suffix.lower() or ".bin"
            relative_copy = Path("raw_source_artifacts") / f"{safe_id}_{artifact['sha256']}{suffix}"
            destination = outdir / relative_copy
            destination.parent.mkdir(parents=True, exist_ok=True)
            with source_path.open("rb") as source, destination.open("xb") as target:
                shutil.copyfileobj(source, target)
            artifact["local_copy"] = relative_copy.as_posix()
        else:
            artifact["local_copy"] = "NOT_FETCHED_EXTERNAL_REFERENCE"
        artifact_register.append({key: value for key, value in artifact.items() if key != "_local_path"})
    analysis_dir = outdir / "quality_balance"
    write_analysis(analysis, analysis_dir, overwrite=False)
    _write_rows(outdir / "serial_sampling_corrected.csv", serial_results)
    _write_rows(outdir / "elemental_leaching_separate.csv", leaching)
    _write_rows(outdir / "raw_artifact_register.csv", artifact_register)
    _write_rows(outdir / "qc_register.csv", qc_rows)
    _write_rows(outdir / "feed_assay_register.csv", feed_rows)
    _write_rows(outdir / "recovery_correction_register.csv", recovery_register)
    _write_rows(outdir / "analysis_events.csv", event_rows)
    units_verified, units_note = validate_independent_units(analysis.sample_results)
    report = {
        "schema_version": schema_version, "created_utc": datetime.now(timezone.utc).isoformat(),
        "bundle_id": bundle["bundle_id"], "study_id": bundle["study_id"], "bundle_sha256": bundle_sha,
        "data_class": data_class, "status": "PASS_PIPELINE_ONLY",
        "sample_count": len(samples), "batch_count": len({str(x["batch_id"]) for x in samples}),
        "measurement_row_count": len(measurements), "feed_measurement_row_count": len(feed_rows),
        "qc_record_count": len(qc_rows),
        "mass_balance_status": "COMPUTED_WITH_EXISTING_QUALITY_BALANCE_CORE",
        "mass_balance_input_basis": "MEASURED_FEED_SOLUTION_PARENT_UPA_EQUIVALENT_FOR_SCHEMA_1_1_AND_1_2; WEIGHED_CHARGE_COA_ADJUSTED_FOR_SCHEMA_1_0_SYNTHETIC_FIXTURES",
        "feed_aggregation": "TECHNICAL_INJECTIONS_AVERAGED_FOR_THE_T0_DENOMINATOR; TECHNICAL_N_IS_NOT_INDEPENDENT_N",
        "statistics_unit": "INDEPENDENT_PREPARATION_UNIT" if units_verified else "NOT_COMPUTABLE",
        "statistics_status": units_note,
        "ee_dl_basis": (
            "direct solid extract; DL denominator is structured dry carrier mass"
            if schema_version == "1.2" else
            "direct solid extract; legacy schema does not carry a dry-basis carrier mass, so DL is reported as UNVERIFIED_CARRIER_MASS_BASIS"
        ),
        "carrier_mass_basis": "DRY_DECLARED_AND_RECONCILED" if schema_version == "1.2" else "NOT_DECLARED_LEGACY_SCHEMA",
        "recovery_correction_count": len(recovery_register),
        "recovery_validation_status": (
            "STRUCTURED_VALIDATED_ONLY" if recovery_register else "NOT_APPLIED"
        ),
        "blank_vs_recovery_correction": "SEPARATE_REGISTERS; RECOVERY_APPLIED_AFTER_BLANK_WHEN_BOTH_PRESENT",
        "real_data_contract_completeness": (
            "V1_2_FULL" if schema_version == "1.2" else f"V{schema_version.replace('.', '_')}_PARTIAL_NO_UNIT_OR_DRY_BASIS"
        ),
        "analytical_method_status": "NOT_VALIDATED_BY_THIS_PIPELINE",
        "declared_lab_method_status": method["method_status"],
        "method_id": method["method_id"], "method_version": method["method_version"],
        "candidate_loading_claim": "Measured complete-parent mass balance only; no pore occupancy or host-guest location is inferred.",
        "elemental_leaching": "REPORTED_SEPARATELY; NOT_ADDED_TO_UPA_MASS_BALANCE",
        "missing_status_policy": "missing/not_measured/not_applicable rejected; below_LOD, below_LOQ, zero_reported remain distinct",
        "input_record_path": str(bundle_path.resolve()), "source_bundle_copy": source_copy.name,
        "raw_artifact_verification": {key: row["verification"] for key, row in artifacts.items()},
    }
    (outdir / "ingestion_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_bundle_hash_index(outdir)
    return report
