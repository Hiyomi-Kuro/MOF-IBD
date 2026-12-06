#!/usr/bin/env python3
"""Securely preserve and audit the V9 CCDC CIFs and Yang MOF-808 SI models.

The script never edits source files or the source ZIP. Three source CIF loops
whose data rows already contain a sixth, unit-occupancy field are normalized
only in a separate derived-model directory by declaring that CIF column.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import math
import os
import re
import stat
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path.insert(0, str(LOCAL))
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))

import gemmi
from deep_cif_audit import audit_cif
from mof_ibd.structure_import import select_coordinate_block

SOURCE = ROOT / "04_MOF_MCOF" / "结构文件" / "用户补充原始结构"
CCDC_NAMES = ("1967053.cif", "1967054.cif", "1967055.cif")
ZIP_NAME = "d1ma00330e2_suppl.zip"
YANG_DOI = "10.1039/D1MA00330E"
CCDK_DOI = "10.3390/cryst10010037"
MAX_UNCOMPRESSED = 250 * 1024 * 1024
MAX_MEMBERS = 500
MAX_RATIO = 200.0
NORMALIZE_NAMES = {
    "SI-structures/01 periodic MOF-808 models/IV.cif",
    "SI-structures/01 periodic MOF-808 models/VI.cif",
    "SI-structures/01 periodic MOF-808 models/XIII.cif",
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_member_name(name: str) -> PurePosixPath:
    if not name or "\x00" in name or "\\" in name:
        raise ValueError(f"unsafe ZIP path: {name!r}")
    parts = name.rstrip("/").split("/")
    path = PurePosixPath(name.rstrip("/"))
    if path.is_absolute() or any(part in {"", ".", ".."} for part in parts):
        raise ValueError(f"absolute or traversing ZIP path: {name!r}")
    if re.match(r"^[A-Za-z]:", name):
        raise ValueError(f"drive-qualified ZIP path: {name!r}")
    return path


def write_immutable(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as stream:
            stream.write(data)
    except FileExistsError:
        if sha256_file(path) != sha256(data):
            raise ValueError(f"refusing to overwrite a different existing artifact: {path}")


def normalize_missing_occupancy_tag(text: str, member_name: str) -> tuple[str, dict]:
    """Declare the already-present sixth value, without changing any atom row."""
    if member_name not in NORMALIZE_NAMES:
        return text, {"status": "NOT_REQUIRED", "changed_lines": []}
    lines = text.splitlines(keepends=True)
    headers: list[str] = []
    header_line_indexes: list[int] = []
    loop_start = None
    for i, line in enumerate(lines):
        if line.strip().lower() == "loop_":
            headers, header_line_indexes, loop_start = [], [], i
            j = i + 1
            while j < len(lines) and lines[j].lstrip().startswith("_"):
                tag = lines[j].strip().split()[0]
                headers.append(tag.lower())
                header_line_indexes.append(j)
                j += 1
            if "_atom_site_label" in headers:
                break
            headers, header_line_indexes, loop_start = [], [], None
    expected_headers = [
        "_atom_site_label", "_atom_site_type_symbol", "_atom_site_fract_x",
        "_atom_site_fract_y", "_atom_site_fract_z",
    ]
    if loop_start is None or headers != expected_headers:
        raise ValueError(f"unexpected _atom_site loop layout; refuse normalization: {member_name}")
    data_start = header_line_indexes[-1] + 1
    atom_rows = []
    for line in lines[data_start:]:
        stripped = line.strip()
        if not stripped:
            if atom_rows:
                break
            continue
        if stripped.startswith(("#", "_", "loop_", "data_", "save_")):
            break
        atom_rows.append((line, len(stripped.split())))
    if not atom_rows or any(count != 6 for _, count in atom_rows):
        raise ValueError(f"normalization requires every atom row to have six values: {member_name}")
    if any(row.strip().split()[-1] not in {"1.0000", "1.000", "1"} for row, _ in atom_rows):
        raise ValueError(f"normalization refuses non-unit/unknown occupancy data: {member_name}")
    insert_at = header_line_indexes[-1] + 1
    lines.insert(insert_at, "_atom_site_occupancy\n")
    return "".join(lines), {
        "status": "NORMALIZED_DECLARE_EXISTING_UNIT_OCCUPANCY",
        "changed_lines": [insert_at + 1],
        "original_header_count": len(headers),
        "normalized_header_count": len(headers) + 1,
        "atom_rows_verified": len(atom_rows),
        "occupancy_values_verified": ["1.0000", "1.000", "1"],
        "change_description": "inserted _atom_site_occupancy after _atom_site_fract_z; no source row/value was changed",
    }


def cif_values(block, tags: tuple[str, ...]) -> dict[str, str]:
    result = {}
    for tag in tags:
        value = block.find_value(tag)
        if value is not None:
            result[tag] = str(value).strip().strip("'\"")
    return result


def k_o_shells(small) -> dict:
    expanded = list(small.get_all_unit_cell_sites())
    cell = small.cell
    oxygens = [site for site in expanded if site.element.name == "O"]
    potassiums = [site for site in expanded if site.element.name == "K"]
    shells = []
    for potassium in potassiums:
        distances = []
        for oxygen in oxygens:
            image = cell.find_nearest_pbc_image(potassium.fract, oxygen.fract)
            distance = float(image.dist())
            if distance < 3.0:
                distances.append({"oxygen_label": oxygen.label, "distance_A": round(distance, 5)})
        shells.append({"potassium_label": potassium.label, "oxygen_neighbors_lt_3A": len(distances), "distances": distances})
    histogram = dict(sorted(collections.Counter(row["oxygen_neighbors_lt_3A"] for row in shells).items()))
    return {"cutoff_A": 3.0, "coordination_histogram": histogram, "expanded_K_sites": shells}


def zr_o_shells(small) -> dict:
    expanded = list(small.get_all_unit_cell_sites())
    cell = small.cell
    oxygens = [site for site in expanded if site.element.name == "O"]
    zircons = [site for site in expanded if site.element.name == "Zr"]
    shells = []
    for zirconium in zircons:
        distances = []
        for oxygen in oxygens:
            image = cell.find_nearest_pbc_image(zirconium.fract, oxygen.fract)
            distance = float(image.dist())
            if distance < 2.5:
                distances.append({"oxygen_label": oxygen.label, "distance_A": round(distance, 5)})
        shells.append({"zirconium_label": zirconium.label, "oxygen_neighbors_lt_2p5A": len(distances), "distances": distances})
    histogram = dict(sorted(collections.Counter(row["oxygen_neighbors_lt_2p5A"] for row in shells).items()))
    all_distances = [item["distance_A"] for row in shells for item in row["distances"]]
    return {
        "cutoff_A": 2.5,
        "coordination_histogram": histogram,
        "bond_distance_range_A": [min(all_distances), max(all_distances)] if all_distances else [],
        "expanded_Zr_sites": shells,
        "interpretation": "Geometric distance shell only; chemical bond/connectivity review remains provisional.",
    }


def audit_structure(path: Path, *, source_name: str, source_bytes: bytes, model_id: str, model_group: str, doi: str, ccdc: str = "", transform: dict | None = None) -> dict:
    raw = path.read_bytes()
    document = gemmi.cif.read_string(raw.decode("utf-8-sig", "replace"))
    block = select_coordinate_block(document)
    small = gemmi.make_small_structure_from_block(block)
    deep = audit_cif(path, block.name)
    special_tags = (
        "_audit_block_doi", "_database_code_depnum_ccdc_archive", "_chemical_name_common",
        "_chemical_name_systematic", "_chemical_formula_sum", "_chemical_formula_moiety",
        "_chemical_formula_weight", "_space_group_name_H-M_alt", "_symmetry_space_group_name_H-M",
        "_diffrn_ambient_temperature", "_diffrn_radiation_probe", "_diffrn_reflns_number",
        "_refine_ls_number_reflns", "_refine_ls_number_parameters", "_refine_ls_number_restraints",
        "_refine_ls_R_factor_gt", "_refine_ls_wR_factor_ref", "_refine_ls_goodness_of_fit_ref",
        "_cell_measurement_temperature", "_atom_sites_solution_primary", "_chemical_conn_atom_site_label",
    )
    site_rows = []
    for site in small.sites:
        site_rows.append({
            "label": site.label, "element": site.element.name,
            "occupancy": float(site.occ), "disorder_group": int(site.disorder_group),
            "fractional_xyz": [float(site.fract.x), float(site.fract.y), float(site.fract.z)],
        })
    source_block_metadata = []
    for each in document:
        source_block_metadata.append({"data_block": each.name, "tag_count": sum(1 for _ in each), "has_atom_site_label": bool(each.find_values("_atom_site_label"))})
    text_upper = raw.decode("utf-8-sig", "replace").upper()
    squeeze_lines = [line.strip() for line in text_upper.splitlines() if "SQUEEZE" in line or "_PLATON_SQUEEZE" in line]
    charge_values = list(block.find_values("_atom_site_charge"))
    charge_sum = None
    if charge_values:
        charge_sum = sum(float(value) * float(site.occ) for value, site in zip(charge_values, small.sites))
    cell_volume = float(small.cell.volume)
    cubic_equivalent_a = (4.0 * cell_volume) ** (1.0 / 3.0) if model_group.startswith("Yang2021 pristine") else None
    return {
        "schema_version": "1.0",
        "source_name": source_name,
        "source_sha256": sha256(source_bytes),
        "parsed_model_sha256": sha256(raw),
        "model_id": model_id,
        "model_group": model_group,
        "source_doi": doi,
        "ccdc_accession": ccdc or "NOT_APPLICABLE",
        "data_blocks": source_block_metadata,
        "selected_data_block": block.name,
        "cif_tags": cif_values(block, special_tags),
        "derived_transform": transform or {"status": "NONE_SOURCE_BYTES_PARSED_DIRECTLY"},
        "deep_cif_audit": deep,
        "asu_atom_sites": site_rows,
        "expanded_unit_cell_composition_occupancy_weighted": deep["symmetry_expansion"]["occupancy_weighted_atoms_per_conventional_cell"],
        "site_row_counts": {
            "asu_rows": len(small.sites),
            "expanded_rows": len(small.get_all_unit_cell_sites()),
            "partial_occupancy_rows": sum(1 for site in small.sites if float(site.occ) < 0.999999),
            "disorder_group_rows": sum(1 for site in small.sites if int(site.disorder_group) != 0),
        },
        "reported_atom_site_charge_sum_per_asymmetric_unit_e": charge_sum,
        "k_o_geometry_screen": k_o_shells(small) if ccdc else None,
        "zr_o_geometry_screen": zr_o_shells(small) if not ccdc else None,
        "platon_squeeze_lines": squeeze_lines,
        "cell_volume_A3": cell_volume,
        "primitive_to_cubic_4fold_volume_estimate_a_A": cubic_equivalent_a,
        "chemistry_review_state": "AUTO_TECHNICAL_PASS; HUMAN_CHEMISTRY_REVIEW_PENDING",
        "batch_match_state": "PENDING_BATCH_MATCH",
        "candidate_association": "NOT_ESTABLISHED",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-root", type=Path, default=ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源审计")
    parser.add_argument("--derived-root", type=Path, default=ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源派生结构")
    args = parser.parse_args()
    audit_root = args.audit_root.resolve()
    derived_root = args.derived_root.resolve()
    source_records = []
    yang_rows = []
    zip_records = []

    # Preserve and audit the three source-deposited CCDC CIFs as-is.
    for filename in CCDC_NAMES:
        path = SOURCE / filename
        raw = path.read_bytes()
        if not raw.startswith(b"data_") and b"data_" not in raw[:65536]:
            raise ValueError(f"CIF magic/header missing: {path}")
        stat_info = path.stat()
        accession = filename.removesuffix(".cif")
        phase = {"1967053": "epsilon_tol_candidate_metadata_conflict", "1967054": "epsilon_SQUEEZE", "1967055": "delta_SQUEEZE"}[accession]
        record = audit_structure(
            path, source_name=filename, source_bytes=raw,
            model_id=f"CCDC-{accession}-{phase}", model_group=f"CCDC {accession}; {phase}",
            doi=CCDK_DOI, ccdc=accession,
        )
        record.update({"source_path": str(path.resolve()), "source_bytes": len(raw), "source_mtime_local": datetime.fromtimestamp(stat_info.st_mtime).astimezone().isoformat()})
        (audit_root / "CCDC").mkdir(parents=True, exist_ok=True)
        (audit_root / "CCDC" / f"{accession}_audit.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        source_records.append({
            "source_container": filename, "member_path": "", "source_path": str(path.resolve()),
            "artifact_type": "CCDC_CIF", "bytes": len(raw), "sha256": sha256(raw),
            "modified_local": datetime.fromtimestamp(stat_info.st_mtime).astimezone().isoformat(),
            "doi": CCDK_DOI, "ccdc_accession": accession,
            "ccdc_refcode": "NOT_REPORTED_IN_LOCAL_CIF",
            "reported_common_name": record["cif_tags"].get("_chemical_name_common", ""),
            "paper_phase_mapping": phase,
            "identity_conflict": "USER_REPORTED_CCDC_WEBPAGE_ZUGDAJ_ALPHA_CYCLODEXTRIN_CONFLICT_PENDING" if accession == "1967053" else "NO_EXTERNAL_REFCODE_MAPPING_VERIFIED",
            "data_block": record["selected_data_block"], "model_id": record["model_id"],
            "model_group": phase, "parse_status": "PASS_TECHNICAL_ORDERED" if record["deep_cif_audit"]["pore_calculation_readiness"]["eligible"] else "PASS_TECHNICAL_BUT_DISORDERED",
            "chemistry_status": "METADATA_CONFLICT_PENDING" if accession == "1967053" else "AUTO_TECHNICAL_PASS_CHEMISTRY_PENDING",
            "guest_status": "TOLUENE_PLUS_UNRESOLVED_SOLVENT" if accession == "1967053" else "UNKNOWN_SQUEEZE_SOLVENT",
            "zeopp_status": "BLOCKED_PARTIAL_OCCUPANCY_OR_SQUEEZE_GUEST",
            "reviewer": "AUTOMATED_TOOLING_ONLY; NO_HUMAN_SIGNOFF",
            "review_blocker": "Partial occupancy and unresolved solvent/identity conflict; not batch-matched" if accession == "1967053" else "PLATON SQUEEZE guest composition unresolved; not batch-matched",
            "batch_match": "PENDING_BATCH_MATCH", "derived_sha256": sha256(raw),
        })

    zip_path = SOURCE / ZIP_NAME
    zip_raw = zip_path.read_bytes()
    if not (zip_raw.startswith(b"PK\x03\x04") or zip_raw.startswith(b"PK\x05\x06") or zip_raw.startswith(b"PK\x07\x08")):
        raise ValueError("ZIP magic/header mismatch")
    container_stat = zip_path.stat()
    with zipfile.ZipFile(zip_path) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_MEMBERS:
            raise ValueError("ZIP member-count limit exceeded")
        names_seen: set[str] = set()
        total_uncompressed = 0
        if archive.testzip() is not None:
            raise ValueError(f"ZIP CRC failure at member {archive.testzip()}")
        for info in infos:
            safe_path = safe_member_name(info.filename)
            folded = safe_path.as_posix().casefold()
            if folded in names_seen:
                raise ValueError(f"duplicate ZIP path ignoring case: {info.filename}")
            names_seen.add(folded)
            if info.is_dir():
                zip_records.append({
                    "member_path": info.filename, "entry_type": "DIRECTORY", "bytes": 0,
                    "compressed_bytes": info.compress_size, "compression_ratio": "",
                    "crc32": f"{info.CRC:08x}", "zip_mtime": list(info.date_time),
                    "sha256": "", "safety_status": "PASS_DIRECTORY_NO_EXTRACTION",
                })
                continue
            mode = (info.external_attr >> 16) & 0o170000
            if mode == stat.S_IFLNK:
                raise ValueError(f"ZIP symbolic link rejected: {info.filename}")
            if info.flag_bits & 0x1:
                raise ValueError(f"encrypted ZIP member rejected: {info.filename}")
            ratio = info.file_size / max(info.compress_size, 1)
            if info.file_size <= 0 or ratio > MAX_RATIO:
                raise ValueError(f"invalid member size/compression ratio: {info.filename}")
            total_uncompressed += info.file_size
            if total_uncompressed > MAX_UNCOMPRESSED:
                raise ValueError("ZIP uncompressed-size limit exceeded")
            member_bytes = archive.read(info)
            if len(member_bytes) != info.file_size:
                raise ValueError(f"ZIP member size mismatch: {info.filename}")
            if not info.filename.lower().endswith(".cif"):
                raise ValueError(f"non-CIF scientific payload needs explicit review: {info.filename}")
            if b"data_" not in member_bytes[:65536]:
                raise ValueError(f"CIF data block marker missing: {info.filename}")
            member_path = safe_path
            extracted_path = derived_root / "Yang2021_SI原始CIF" / Path(*member_path.parts)
            write_immutable(extracted_path, member_bytes)
            extracted_sha = sha256_file(extracted_path)
            if extracted_sha != sha256(member_bytes):
                raise ValueError(f"copied ZIP member hash mismatch: {info.filename}")
            zip_records.append({
                "member_path": info.filename, "entry_type": "CIF", "bytes": info.file_size,
                "compressed_bytes": info.compress_size, "compression_ratio": round(ratio, 4),
                "crc32": f"{info.CRC:08x}", "zip_mtime": list(info.date_time),
                "sha256": sha256(member_bytes), "safety_status": "PASS_EXACT_BYTES_COPIED",
            })
            match = re.search(r"(?:models/)([^/]+)\.cif$", info.filename, re.IGNORECASE)
            if not match:
                raise ValueError(f"unmapped CIF member name: {info.filename}")
            label = match.group(1)
            is_pristine = "01 periodic MOF-808 models" in info.filename
            model_id = f"YANG2021_MOF808_{'PRISTINE' if is_pristine else 'SULFATED'}_{label.upper().replace(' ', '_')}"
            model_group = "Yang2021 pristine periodic model" if is_pristine else "Yang2021 sulfated periodic model"
            if info.filename in NORMALIZE_NAMES:
                normalized_text, transform = normalize_missing_occupancy_tag(member_bytes.decode("utf-8-sig"), info.filename)
                normalized_bytes = normalized_text.encode("utf-8")
                derived_path = derived_root / "Yang2021_SI规范化坐标模型" / Path(*member_path.parts)
                write_immutable(derived_path, normalized_bytes)
                parse_path = derived_path
            else:
                transform = {"status": "NOT_REQUIRED", "changed_lines": []}
                derived_path = extracted_path
                parse_path = extracted_path
            try:
                record = audit_structure(
                    parse_path, source_name=info.filename, source_bytes=member_bytes,
                    model_id=model_id, model_group=model_group, doi=YANG_DOI,
                    transform={**transform, "derived_relative_path": str(derived_path.relative_to(ROOT)), "derived_sha256": sha256_file(derived_path)},
                )
                error = ""
                composition = record["expanded_unit_cell_composition_occupancy_weighted"]
                atom_sites = record["deep_cif_audit"]["asymmetric_unit"]["site_rows"]
                readiness = "PASS" if record["deep_cif_audit"]["pore_calculation_readiness"]["eligible"] else "BLOCKED_DISORDER_OR_OCCUPANCY"
                charge_sum = record["reported_atom_site_charge_sum_per_asymmetric_unit_e"]
                cell = record["deep_cif_audit"]["unit_cell"]
                cubic_a = record["primitive_to_cubic_4fold_volume_estimate_a_A"]
                audit_dir = audit_root / "Yang2021"
                audit_dir.mkdir(parents=True, exist_ok=True)
                (audit_dir / f"{model_id}_audit.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                record = {}
                composition = {}
                atom_sites = ""
                readiness = "REJECT_PARSE_OR_AUDIT"
                charge_sum = None
                cell = {}
                cubic_a = None
            known_endpoint = {
                "I": "6 formates/node; all μ2-bridging; source text p.4",
                "II": "3 of 6 μ2-formates dissociate one Zr leg and H-bond to μ-OH; source text p.4",
                "III": "2 of the remaining 3 μ2-formates become κ1; source text p.4",
                "IV": "one formate replaced by hydroxo; source text p.4",
                "A": "sulfated model; detailed geometry requires absent Table S1",
                "B": "one sulfate/node, constructed from A; source text p.7",
                "C": "three sulfate/node, constructed from A; source text p.7",
                "J": "three sulfate/node; text reports lowest average PA among six neutral models; source text p.8",
            }.get(label.upper(), "MODEL-SPECIFIC TERMINAL CONFIGURATION PENDING; Table S1 absent from local ZIP")
            yang_rows.append({
                "model_id": model_id, "model_label": label,
                "model_class": "PRISTINE" if is_pristine else "SULFATED",
                "source_doi": YANG_DOI, "source_member_path": info.filename,
                "source_member_sha256": sha256(member_bytes), "source_member_bytes": info.file_size,
                "derived_path": str(derived_path.relative_to(ROOT)), "derived_sha256": sha256_file(derived_path),
                "data_block": record.get("selected_data_block", "") if record else "",
                "coordinate_model_type": "PERIODIC_DFT_CIF",
                "unit_cell_a_b_c_A": ";".join(str(round(float(x), 6)) for x in [cell.get("a_A"), cell.get("b_A"), cell.get("c_A")]) if cell else "",
                "unit_cell_angles_deg": ";".join(str(round(float(x), 6)) for x in [cell.get("alpha_deg"), cell.get("beta_deg"), cell.get("gamma_deg")]) if cell else "",
                "fourfold_volume_cubic_equivalent_a_A": round(cubic_a, 6) if cubic_a else "",
                "expanded_composition": json.dumps(composition, ensure_ascii=False, sort_keys=True),
                "asu_atom_site_count": atom_sites,
                "reported_partial_charge_sum_e": charge_sum if charge_sum is not None else "",
                "author_supported_terminal_geometry": known_endpoint,
                "ccdc_refcode": "NOT_APPLICABLE_PERIODIC_DFT_MODEL",
                "reported_common_name": "MOF-808 periodic DFT model",
                "paper_phase_mapping": f"Yang 2021 {'pristine' if is_pristine else 'sulfated'} model {label}",
                "identity_conflict": "THEORETICAL_PERIODIC_MODEL; NOT_EXPERIMENTAL_BATCH",
                "guest_state": "NO_CAGE_GUEST_REPORTED; TERMINAL_WATER_MODEL_DEPENDENT" if is_pristine else "SULFATE_TERMINALS; MODEL-SPECIFIC_WATER/PROTONATION_PENDING",
                "occupancy_disorder_gate": readiness,
                "technical_parse": "PASS" if record else "FAIL",
                "chemistry_review": "PROVISIONAL_MODEL_CHEMISTRY" if label.upper() == "I" and is_pristine else "PENDING_CHEMICAL_REVIEW",
                "expert_approval": "PENDING", "batch_match": "PENDING_BATCH_MATCH",
                "project_candidate_association": "NOT_ESTABLISHED",
                "zeopp_eligibility": "PASS_MODEL_ONLY_GATE_PENDING_EXPERT" if label.upper() == "I" and is_pristine and readiness == "PASS" else "NOT_RUN_MODEL_SPECIFIC_CHEMISTRY_PENDING",
                "reviewer": "AUTOMATED_TOOLING_ONLY; CHEMICAL_EXPERT_PENDING",
                "review_blocker": "Expert approval and batch match pending; exact model-specific endpoints unavailable in local Table S1" if not (label.upper() == "I" and is_pristine) else "Expert approval and batch match pending; periodic theory is not an experimental sample",
                "audit_error": error,
            })
            source_records.append({
                "source_container": ZIP_NAME, "member_path": info.filename,
                "source_path": str(zip_path.resolve()), "artifact_type": "ZIP_CIF_MEMBER",
                "bytes": info.file_size, "sha256": sha256(member_bytes),
                "modified_local": datetime.fromtimestamp(container_stat.st_mtime).astimezone().isoformat(),
                "doi": YANG_DOI, "ccdc_accession": "NOT_APPLICABLE", "data_block": record.get("selected_data_block", "") if record else "",
                "ccdc_refcode": "NOT_APPLICABLE_PERIODIC_DFT_MODEL",
                "reported_common_name": "MOF-808 periodic DFT model",
                "paper_phase_mapping": f"Yang 2021 {'pristine' if is_pristine else 'sulfated'} model {label}",
                "identity_conflict": "THEORETICAL_PERIODIC_MODEL; NOT_EXPERIMENTAL_BATCH",
                "model_id": model_id, "model_group": "PRISTINE" if is_pristine else "SULFATED",
                "parse_status": readiness, "chemistry_status": "PROVISIONAL_MODEL_CHEMISTRY" if label.upper() == "I" and is_pristine else "PENDING_CHEMICAL_REVIEW",
                "guest_status": "CAVITY_GUEST_NONE_REPORTED; BOUND_AQUA_TERMINI_MODEL_DEPENDENT" if is_pristine else "SULFATE_TERMINI; PROTON/WATER_STATE_PENDING",
                "zeopp_status": yang_rows[-1]["zeopp_eligibility"], "batch_match": "PENDING_BATCH_MATCH",
                "reviewer": "AUTOMATED_TOOLING_ONLY; CHEMICAL_EXPERT_PENDING",
                "review_blocker": yang_rows[-1]["review_blocker"],
                "derived_sha256": sha256_file(derived_path),
            })

    if len([row for row in yang_rows if row["model_class"] == "PRISTINE"]) != 18 or len([row for row in yang_rows if row["model_class"] == "SULFATED"]) != 9:
        raise ValueError("unexpected Yang CIF group counts; expected 18 pristine and 9 sulfated")
    timestamp = datetime.now(timezone.utc).isoformat()
    zip_manifest_path = audit_root / "zip_member_manifest.csv"
    audit_root.mkdir(parents=True, exist_ok=True)
    with zip_manifest_path.open("w", encoding="utf-8-sig", newline="") as stream:
        fields = list(zip_records[0])
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(zip_records)
    source_manifest_path = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_四个新原件来源与SHA256登记.csv"
    zip_container_row = {
        "source_container": ZIP_NAME, "member_path": "", "source_path": str(zip_path.resolve()),
        "artifact_type": "ZIP_CONTAINER", "bytes": len(zip_raw), "sha256": sha256(zip_raw),
        "modified_local": datetime.fromtimestamp(container_stat.st_mtime).astimezone().isoformat(),
        "doi": YANG_DOI, "ccdc_accession": "NOT_APPLICABLE", "ccdc_refcode": "NOT_APPLICABLE",
        "reported_common_name": "Yang 2021 MOF-808 supplementary archive", "paper_phase_mapping": "18 pristine + 9 sulfated periodic models",
        "identity_conflict": "NOT_A_SINGLE_STRUCTURE; REVIEW_MEMBER_ROWS",
        "data_block": "",
        "model_id": "YANG2021-SI-CONTAINER", "model_group": "18 pristine + 9 sulfated periodic CIFs",
        "parse_status": "PASS_ZIP_PREFLIGHT", "chemistry_status": "SOURCE_MODELS_REVIEWED_SEPARATELY",
        "guest_status": "MIXED_MODEL_ENDPOINTS; SEE MODEL REGISTER", "zeopp_status": "NOT_A_MODEL",
        "reviewer": "AUTOMATED_TOOLING_ONLY; NO_HUMAN_SIGNOFF",
        "review_blocker": "Container is not a single structural model; member rows carry scientific gates",
        "batch_match": "PENDING_BATCH_MATCH", "derived_sha256": "",
    }
    source_records.insert(3, zip_container_row)
    with source_manifest_path.open("w", encoding="utf-8-sig", newline="") as stream:
        fields = list(source_records[0])
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(source_records)
    yang_path = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_Yang2021_MOF808周期模型清单.csv"
    with yang_path.open("w", encoding="utf-8-sig", newline="") as stream:
        fields = list(yang_rows[0])
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(yang_rows)
    report = {
        "schema_version": "1.0", "created_utc": timestamp,
        "ccdc_source_files": len(CCDC_NAMES), "zip_container": ZIP_NAME,
        "zip_container_sha256": sha256(zip_raw), "zip_container_bytes": len(zip_raw),
        "zip_preflight": {
            "member_entries": len(zip_records), "file_members": sum(1 for row in zip_records if row["entry_type"] != "DIRECTORY"),
            "directory_entries": sum(1 for row in zip_records if row["entry_type"] == "DIRECTORY"),
            "cif_members": sum(1 for row in zip_records if row["entry_type"] == "CIF"),
            "total_uncompressed_bytes": sum(int(row["bytes"]) for row in zip_records),
            "safe_paths": "PASS", "symlink_scan": "PASS_NONE_FOUND", "encryption_scan": "PASS_NONE_FOUND",
            "crc_test": "PASS", "compression_ratio_limit": MAX_RATIO,
            "archive_total_expansion_limit_bytes": MAX_UNCOMPRESSED,
        },
        "group_counts": {"Yang_pristine_periodic_CIF": 18, "Yang_sulfated_periodic_CIF": 9},
        "normalizations": [row for row in yang_rows if row["derived_sha256"] != row["source_member_sha256"]],
        "ccdc_records": [row["model_id"] for row in source_records if row["artifact_type"] == "CCDC_CIF"],
        "outputs": {
            "source_manifest": str(source_manifest_path.resolve()),
            "yang_models_csv": str(yang_path.resolve()),
            "zip_manifest": str(zip_manifest_path.resolve()),
            "audit_root": str(audit_root), "derived_root": str(derived_root),
        },
        "original_source_mutation": "NONE_INTENDED",
    }
    (audit_root / "source_audit_summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
