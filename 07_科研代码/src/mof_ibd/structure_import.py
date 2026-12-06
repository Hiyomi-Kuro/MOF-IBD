"""Safe, provenance-aware CIF/SI intake for the MOF_IBD project.

This module parses and screens input files. It does not repair crystallographic
disorder or certify chemical connectivity; those remain explicit human gates.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import zipfile
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Iterable


MAX_SOURCE_FILE_BYTES = 100 * 1024 * 1024
MAX_ARCHIVE_TOTAL_BYTES = 250 * 1024 * 1024
MAX_INPUT_FILES = 500
MAX_INPUT_TOTAL_BYTES = 500 * 1024 * 1024
MAX_ARCHIVE_MEMBERS = 500
MAX_COMPRESSION_RATIO = 200.0
MAX_CONTACT_SCREEN_SITES = 2500
ALLOWED_ARCHIVE_SUFFIXES = {".cif", ".pdf", ".txt", ".csv", ".json", ".md"}
MODEL_TYPES = {
    "EXPERIMENTAL_DEPOSITED", "PERIODIC_DFT", "CORE_ASR", "CORE_FSR",
    "RESEARCHER_DERIVED", "ACTUAL_BATCH",
}


class StructureImportError(ValueError):
    """Input is unsafe, malformed, or cannot be audited."""


@dataclass(frozen=True)
class Payload:
    source_relative_path: str
    original_filename: str
    content: bytes
    content_type: str
    source_container_sha256: str


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _archive_member_path(name: str) -> PurePosixPath:
    if not name or "\x00" in name or "\\" in name:
        raise StructureImportError(f"unsafe archive member path: {name!r}")
    path = PurePosixPath(name)
    if path.is_absolute() or re.match(r"^[A-Za-z]:", name) or any(part in {"..", "", "."} for part in name.split("/")):
        raise StructureImportError(f"archive path traversal or absolute path rejected: {name!r}")
    return path


def _payload_kind(name: str) -> str:
    lower = name.lower()
    if lower.endswith(".cif"):
        return "CIF"
    suffix = Path(lower).suffix
    if suffix == ".pdf":
        return "SUPPORTING_INFORMATION_PDF"
    if suffix in {".txt", ".csv", ".json", ".md"}:
        return "SUPPORTING_INFORMATION_METADATA"
    raise StructureImportError(f"unsupported input or archive member extension: {name!r}")


def _check_document_header(name: str, content: bytes, kind: str) -> None:
    if not content:
        raise StructureImportError(f"zero-byte input rejected: {name!r}")
    if len(content) > MAX_SOURCE_FILE_BYTES:
        raise StructureImportError(f"single-file size limit exceeded: {name!r} ({len(content)} bytes)")
    if kind == "SUPPORTING_INFORMATION_PDF" and not content.startswith(b"%PDF-"):
        raise StructureImportError(f"PDF magic/header mismatch: {name!r}")
    if kind == "CIF":
        try:
            head = content[:65536].decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise StructureImportError(f"CIF is not UTF-8/ASCII text: {name!r}") from exc
        if not re.search(r"(?im)^\s*data_[^\s#]+", head):
            raise StructureImportError(f"CIF header is missing a data_ block: {name!r}")


def _read_zip(path: Path, relative: str, digest: str) -> list[Payload]:
    raw = path.read_bytes()
    if len(raw) > MAX_SOURCE_FILE_BYTES:
        raise StructureImportError(f"archive size limit exceeded: {relative}")
    if not (raw.startswith(b"PK\x03\x04") or raw.startswith(b"PK\x05\x06") or raw.startswith(b"PK\x07\x08")):
        raise StructureImportError(f"ZIP magic/header mismatch: {relative}")
    payloads: list[Payload] = []
    total = 0
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_ARCHIVE_MEMBERS:
            raise StructureImportError(f"archive member limit exceeded: {relative}")
        for info in infos:
            member_path = _archive_member_path(info.filename.rstrip("/"))
            if info.is_dir():
                continue
            mode = (info.external_attr >> 16) & 0o170000
            if mode == stat.S_IFLNK:
                raise StructureImportError(f"ZIP symbolic link rejected: {info.filename!r}")
            if info.flag_bits & 0x1:
                raise StructureImportError(f"encrypted ZIP member rejected: {info.filename!r}")
            kind = _payload_kind(info.filename)
            if info.file_size <= 0 or info.file_size > MAX_SOURCE_FILE_BYTES:
                raise StructureImportError(f"ZIP member size is invalid or exceeds limit: {info.filename!r}")
            if info.compress_size == 0 or info.file_size / info.compress_size > MAX_COMPRESSION_RATIO:
                raise StructureImportError(f"ZIP compression ratio limit exceeded: {info.filename!r}")
            total += info.file_size
            if total > MAX_ARCHIVE_TOTAL_BYTES:
                raise StructureImportError(f"archive uncompressed-size limit exceeded: {relative}")
            content = archive.read(info)
            if len(content) != info.file_size:
                raise StructureImportError(f"ZIP member length mismatch: {info.filename!r}")
            _check_document_header(info.filename, content, kind)
            payloads.append(Payload(f"{relative}!{member_path.as_posix()}", member_path.name, content, kind, digest))
    if total / max(len(raw), 1) > MAX_COMPRESSION_RATIO:
        raise StructureImportError(f"archive total compression ratio limit exceeded: {relative}")
    return payloads


def _read_tar_gz(path: Path, relative: str, digest: str) -> list[Payload]:
    raw_size = path.stat().st_size
    if raw_size > MAX_SOURCE_FILE_BYTES:
        raise StructureImportError(f"archive size limit exceeded: {relative}")
    with path.open("rb") as handle:
        if handle.read(2) != b"\x1f\x8b":
            raise StructureImportError(f"GZIP magic/header mismatch: {relative}")
    payloads: list[Payload] = []
    total = 0
    with tarfile.open(path, mode="r:gz") as archive:
        members = archive.getmembers()
        if len(members) > MAX_ARCHIVE_MEMBERS:
            raise StructureImportError(f"archive member limit exceeded: {relative}")
        for member in members:
            member_path = _archive_member_path(member.name.rstrip("/"))
            if member.isdir():
                continue
            if not member.isfile() or member.issym() or member.islnk() or getattr(member, "sparse", None):
                raise StructureImportError(f"non-regular or linked TAR member rejected: {member.name!r}")
            kind = _payload_kind(member.name)
            if member.size <= 0 or member.size > MAX_SOURCE_FILE_BYTES:
                raise StructureImportError(f"TAR member size is invalid or exceeds limit: {member.name!r}")
            total += member.size
            if total > MAX_ARCHIVE_TOTAL_BYTES:
                raise StructureImportError(f"archive uncompressed-size limit exceeded: {relative}")
            stream = archive.extractfile(member)
            if stream is None:
                raise StructureImportError(f"cannot read TAR member: {member.name!r}")
            content = stream.read(MAX_SOURCE_FILE_BYTES + 1)
            if len(content) != member.size:
                raise StructureImportError(f"TAR member length mismatch: {member.name!r}")
            _check_document_header(member.name, content, kind)
            payloads.append(Payload(f"{relative}!{member_path.as_posix()}", member_path.name, content, kind, digest))
    if total / max(raw_size, 1) > MAX_COMPRESSION_RATIO:
        raise StructureImportError(f"archive total compression ratio limit exceeded: {relative}")
    return payloads


def scan_payloads(input_dir: Path) -> tuple[list[Payload], list[dict[str, str]]]:
    """Scan an incoming directory without extracting archives to the filesystem."""
    if not input_dir.exists():
        input_dir.mkdir(parents=True, exist_ok=True)
    if not input_dir.is_dir():
        raise StructureImportError(f"input path is not a directory: {input_dir}")
    payloads: list[Payload] = []
    rejected: list[dict[str, str]] = []
    entries = sorted(input_dir.rglob("*"))
    files = [path for path in entries if path.is_symlink() or not path.is_dir()]
    if len(files) > MAX_INPUT_FILES:
        raise StructureImportError(f"input file-count limit exceeded ({len(files)} > {MAX_INPUT_FILES}); use a narrowly scoped supplement folder")
    total_size = sum(path.lstat().st_size for path in files if not path.is_symlink())
    if total_size > MAX_INPUT_TOTAL_BYTES:
        raise StructureImportError(f"input total-size limit exceeded ({total_size} > {MAX_INPUT_TOTAL_BYTES} bytes)")
    for path in files:
        relative = path.relative_to(input_dir).as_posix()
        digest = "UNKNOWN"
        try:
            if path.is_symlink():
                raise StructureImportError(f"symbolic-link source rejected: {relative}")
            if path.stat().st_size > MAX_SOURCE_FILE_BYTES:
                raise StructureImportError(f"source file size limit exceeded: {relative}")
            lower = path.name.lower()
            if lower == "structure_import_metadata.json":
                continue
            digest = sha256_file(path)
            if lower.endswith(".tar.gz"):
                payloads.extend(_read_tar_gz(path, relative, digest))
            elif lower.endswith(".zip"):
                payloads.extend(_read_zip(path, relative, digest))
            elif lower.endswith(".cif") or lower.endswith(".pdf") or path.suffix.lower() in {".txt", ".csv", ".json", ".md"}:
                content = path.read_bytes()
                if len(content) > MAX_SOURCE_FILE_BYTES:
                    raise StructureImportError(f"single-file size limit exceeded: {relative}")
                kind = _payload_kind(path.name)
                _check_document_header(relative, content, kind)
                payloads.append(Payload(relative, path.name, content, kind, digest))
            else:
                raise StructureImportError(f"unsupported source file extension: {relative}")
        except (StructureImportError, zipfile.BadZipFile, tarfile.TarError, OSError, RuntimeError) as exc:
            rejected.append({"source_relative_path": relative, "source_sha256": digest, "reason": str(exc)})
    return payloads, rejected


def _site_composition(sites: Iterable[Any]) -> dict[str, int]:
    counts: dict[str, float] = {}
    for site in sites:
        symbol = site.element.name
        counts[symbol] = counts.get(symbol, 0.0) + float(site.occ)
    return {key: int(round(value)) for key, value in sorted(counts.items())}


def select_coordinate_block(document: Any, data_block_name: str | None = None) -> Any:
    """Select the CIF data block that actually contains atom coordinates.

    Reflection and audit blocks are common in deposited CIF files. They must
    not hide a later coordinate block or be mistaken for the structure merely
    because they appear first. A CIF with multiple coordinate blocks requires
    an explicit block name so distinct structures cannot be silently merged.
    """
    coordinate_tags = (
        ("_atom_site_label", "_atom_site_fract_x", "_atom_site_fract_y", "_atom_site_fract_z"),
        ("_atom_site.label", "_atom_site.fract_x", "_atom_site.fract_y", "_atom_site.fract_z"),
        ("_atom_site_label", "_atom_site_Cartn_x", "_atom_site_Cartn_y", "_atom_site_Cartn_z"),
        ("_atom_site.label", "_atom_site.Cartn_x", "_atom_site.Cartn_y", "_atom_site.Cartn_z"),
    )
    coordinate_blocks = []
    for block in document:
        has_coordinates = any(
            all(list(block.find_values(tag)) for tag in tags)
            for tags in coordinate_tags
        )
        if has_coordinates:
            coordinate_blocks.append(block)
    if not coordinate_blocks:
        raise StructureImportError("CIF contains no data block with atom labels and complete coordinates")
    if data_block_name:
        matches = [block for block in coordinate_blocks if block.name == str(data_block_name)]
        if len(matches) != 1:
            names = [block.name for block in coordinate_blocks]
            raise StructureImportError(
                f"requested data block {data_block_name!r} is not a unique coordinate block; available={names}"
            )
        return matches[0]
    if len(coordinate_blocks) != 1:
        names = [block.name for block in coordinate_blocks]
        raise StructureImportError(
            f"CIF contains multiple coordinate blocks {names}; metadata data_block selection is required"
        )
    return coordinate_blocks[0]


def _parse_cif(payload: bytes, metadata: dict[str, Any]) -> dict[str, Any]:
    try:
        import gemmi
    except ImportError as exc:  # pragma: no cover - depends on local package setup
        raise StructureImportError("Gemmi 0.7.5 is required; see environments/python-science-runtime/README.md") from exc
    try:
        text = payload.decode("utf-8-sig")
        document = gemmi.cif.read_string(text)
        block = select_coordinate_block(document, metadata.get("data_block"))
        small = gemmi.make_small_structure_from_block(block)
    except StructureImportError:
        raise
    except Exception as exc:
        raise StructureImportError(f"Gemmi CIF parse failed: {type(exc).__name__}: {exc}") from exc
    cell = small.cell
    cell_values = [float(cell.a), float(cell.b), float(cell.c), float(cell.alpha), float(cell.beta), float(cell.gamma)]
    if not all(math.isfinite(x) for x in cell_values) or min(cell_values[:3]) <= 0 or min(cell_values[3:]) <= 0 or max(cell_values[3:]) >= 180 or cell.volume <= 0:
        raise StructureImportError("invalid or incomplete unit cell")
    if not small.sites:
        raise StructureImportError("CIF has no atom sites")
    partial = [site.label for site in small.sites if site.occ < 0.9999]
    invalid_occ = [site.label for site in small.sites if site.occ <= 0 or site.occ > 1.0001]
    disordered = [site.label for site in small.sites if int(site.disorder_group) != 0]
    unknown_elements = [site.label for site in small.sites if site.element.atomic_number == 0]
    if invalid_occ or unknown_elements:
        raise StructureImportError(f"invalid atom-site records: occupancy={invalid_occ[:10]}, element={unknown_elements[:10]}")

    expanded = small.get_all_unit_cell_sites()
    composition = _site_composition(expanded)
    formula = block.find_value("_chemical_formula_sum") or block.find_value("_chemical_formula_sum_structural") or "UNKNOWN"
    formula = str(formula).strip("'\"")
    space_group = small.spacegroup_hm.strip() or "UNKNOWN"
    contact_min = None
    very_short: list[dict[str, Any]] = []
    contact_screen_status = "PASS_NO_CONTACTS_BELOW_0.50_A"
    if len(expanded) <= MAX_CONTACT_SCREEN_SITES:
        minimum = float("inf")
        for i, first in enumerate(expanded):
            for second in expanded[i + 1:]:
                image = cell.find_nearest_pbc_image(first.fract, second.fract)
                distance = float(image.dist())
                minimum = min(minimum, distance)
                if distance < 0.50 and len(very_short) < 20:
                    very_short.append({"atom_1": first.label, "element_1": first.element.name, "atom_2": second.label, "element_2": second.element.name, "distance_A": round(distance, 6)})
        contact_min = None if not math.isfinite(minimum) else round(minimum, 6)
        if very_short:
            contact_screen_status = "REJECT_IMPLAUSIBLY_SHORT_CONTACT"
    else:
        contact_screen_status = "NOT_SCREENED_EXPANDED_SITE_LIMIT"

    expected = metadata.get("expected_unit_cell_composition")
    composition_check = "NOT_PROVIDED"
    composition_detail = ""
    if expected is not None:
        if not isinstance(expected, dict) or not expected:
            composition_check = "INVALID_EXPECTED_COMPOSITION"
        else:
            try:
                normalized_expected = {str(k): int(v) for k, v in expected.items()}
            except (TypeError, ValueError):
                normalized_expected = {}
                composition_check = "INVALID_EXPECTED_COMPOSITION"
            if normalized_expected:
                composition_check = "PASS" if composition == normalized_expected else "MISMATCH"
                missing_h = normalized_expected.get("H", 0) > composition.get("H", 0)
                composition_detail = (
                    f"expected={normalized_expected}; actual={composition}; "
                    f"H_expected={normalized_expected.get('H', 0)}; H_actual={composition.get('H', 0)}"
                )
                if missing_h:
                    composition_check = "MISSING_EXPECTED_HYDROGEN"

    status = "PASS_STRUCTURE_SCREEN"
    reasons: list[str] = []
    if partial or disordered:
        status = "REJECT_UNRESOLVED_DISORDER"
        reasons.append(f"partial_occupancy_sites={partial[:20]}; disorder_group_sites={disordered[:20]}")
    elif composition_check == "MISSING_EXPECTED_HYDROGEN":
        status = "BLOCKED_MISSING_NODE_HYDROGEN"
        reasons.append(composition_detail)
    elif composition_check in {"MISMATCH", "INVALID_EXPECTED_COMPOSITION"}:
        status = "REJECT_CHEMICAL_COMPOSITION_MISMATCH"
        reasons.append(composition_detail or composition_check)
    elif very_short:
        status = "REJECT_IMPLAUSIBLY_SHORT_CONTACT"
        reasons.append(json.dumps(very_short, ensure_ascii=False))
    if formula == "UNKNOWN" and not str(metadata.get("expected_formula", "")).strip():
        if status == "PASS_STRUCTURE_SCREEN":
            status = "BLOCKED_CHEMICAL_FORMULA_UNAVAILABLE"
        reasons.append("CIF has no standard sum-formula tag and metadata expected_formula is absent")
    if space_group == "UNKNOWN" and status == "PASS_STRUCTURE_SCREEN":
        status = "BLOCKED_SPACE_GROUP_UNAVAILABLE"
        reasons.append("CIF has no parseable space-group symbol")
    return {
        "parse_status": "PASS", "structure_gate_status": status, "data_block_name": block.name,
        "formula_sum": formula, "space_group": space_group,
        "cell_a_A": cell_values[0], "cell_b_A": cell_values[1], "cell_c_A": cell_values[2],
        "cell_alpha_deg": cell_values[3], "cell_beta_deg": cell_values[4], "cell_gamma_deg": cell_values[5],
        "cell_volume_A3": round(float(cell.volume), 6),
        "asu_site_rows": len(small.sites), "expanded_unit_cell_sites": len(expanded),
        "unit_cell_composition": composition, "partial_occupancy_sites": partial,
        "disorder_group_sites": disordered, "expected_composition_check": composition_check,
        "expected_composition_detail": composition_detail,
        "minimum_interatomic_distance_A": contact_min,
        "short_contact_screen_status": contact_screen_status,
        "implausibly_short_contacts": very_short, "blocker": "; ".join(reasons),
    }


def _identity_status(meta: dict[str, Any]) -> tuple[str, list[str]]:
    problems: list[str] = []
    model_type = str(meta.get("model_type", "UNKNOWN")).upper()
    if model_type not in MODEL_TYPES:
        problems.append(f"unknown model_type={model_type}")
    for key in ("material", "phase_id", "guest_state"):
        if not str(meta.get(key, "")).strip():
            problems.append(f"missing {key}")
    if not any(str(meta.get(key, "")).strip() for key in ("source_url", "source_doi", "source_accession", "batch_id")):
        problems.append("missing source URL/DOI/accession or batch ID")
    if model_type == "ACTUAL_BATCH":
        if not str(meta.get("batch_id", "")).strip() or not str(meta.get("batch_xrd_evidence", "")).strip():
            problems.append("ACTUAL_BATCH requires batch_id and batch_xrd_evidence")
    return ("PASS_MODEL_IDENTITY" if not problems else "BLOCKED_MODEL_IDENTITY", problems)


def _chemistry_review_status(meta: dict[str, Any]) -> tuple[str, list[str]]:
    review = meta.get("chemistry_connectivity_review") or {}
    problems: list[str] = []
    if not isinstance(review, dict) or str(review.get("status", "")).upper() != "PASS":
        problems.append("chemistry_connectivity_review.status is not PASS")
        return "BLOCKED_CHEMISTRY_REVIEW_REQUIRED", problems
    for key in ("reviewer", "evidence"):
        if not str(review.get(key, "")).strip():
            problems.append(f"chemistry review missing {key}")
    for key in ("ligand_identity", "node_terminal_groups", "charge_state", "guest_state"):
        if not str(meta.get(key, "")).strip():
            problems.append(f"missing chemical identity field {key}")
    if problems:
        return "BLOCKED_CHEMISTRY_REVIEW_REQUIRED", problems
    return "PASS_CHEMISTRY_CONNECTIVITY_REVIEW", []


def _phase_match_status(meta: dict[str, Any]) -> str:
    match = meta.get("candidate_phase_match") or {}
    if isinstance(match, dict) and str(match.get("status", "")).upper() == "PASS" and all(str(match.get(k, "")).strip() for k in ("reviewer", "evidence")):
        return "PASS_CANDIDATE_PHASE_MATCH"
    return "NOT_ESTABLISHED"


def _write_exclusive(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as handle:
            handle.write(data)
    except FileExistsError:
        if sha256_file(path) != sha256_bytes(data):
            raise StructureImportError(f"refusing to overwrite an existing different artifact: {path}")


def write_hash_index(outdir: Path) -> Path:
    """Hash every run artifact except the self-referential index itself."""
    import csv
    index_path = outdir / "sha256_index.csv"
    rows = []
    for path in sorted(outdir.rglob("*")):
        if path.is_file() and path != index_path:
            rows.append({"path": path.relative_to(outdir).as_posix(), "bytes": path.stat().st_size, "sha256": sha256_file(path)})
    with index_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=("path", "bytes", "sha256"))
        writer.writeheader()
        writer.writerows(rows)
    return index_path


def _source_snapshot(
    input_dir: Path, payloads: list[Payload], rejected: list[dict[str, str]], metadata_path: Path | None,
) -> dict[str, str]:
    """Return the file-name to SHA-256 state used by the one-shot event gate."""
    snapshot: dict[str, str] = {}
    for payload in payloads:
        source = payload.source_relative_path.split("!", 1)[0]
        snapshot[source] = payload.source_container_sha256
    for row in rejected:
        snapshot[str(row["source_relative_path"])] = str(row["source_sha256"])
    if metadata_path and metadata_path.is_file():
        try:
            name = metadata_path.resolve().relative_to(input_dir.resolve()).as_posix()
        except ValueError:
            name = f"external_metadata/{metadata_path.name}"
        snapshot[name] = sha256_file(metadata_path)
    return dict(sorted(snapshot.items()))


def _read_source_event_ledger(path: Path) -> dict[str, str] | None:
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload.get("schema_version") != "1.0" or not isinstance(payload.get("inputs"), dict):
            raise ValueError("unsupported ledger schema")
        return {str(key): str(value) for key, value in payload["inputs"].items()}
    except (OSError, json.JSONDecodeError, AttributeError, ValueError) as exc:
        raise StructureImportError(f"source event ledger is unreadable; refusing silent reset: {exc}") from exc


def _write_source_event_ledger(path: Path, snapshot: dict[str, str], report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.0",
        "updated_utc": datetime.now(timezone.utc).isoformat(),
        "inputs": snapshot,
        "last_event_status": report.get("source_event_status", "UNKNOWN"),
        "last_run_status": report.get("overall_status", "UNKNOWN"),
    }
    temp_path = path.with_suffix(path.suffix + ".tmp")
    temp_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp_path.replace(path)


def _write_no_new_source_event(
    outdir: Path, input_dir: Path, snapshot: dict[str, str], *, run_zeopp: bool,
) -> dict[str, Any]:
    """Write a deterministic stop receipt without parsing sources or starting Zeo++."""
    if outdir.exists():
        raise StructureImportError(f"output directory already exists; choose a new run path: {outdir}")
    outdir.mkdir(parents=True, exist_ok=False)
    fingerprint = sha256_bytes(json.dumps(snapshot, sort_keys=True, ensure_ascii=False).encode("utf-8"))
    report = {
        "schema_version": "1.0", "created_utc": datetime.now(timezone.utc).isoformat(),
        "input_dir": str(input_dir.resolve()), "source_event_status": "NO_NEW_SOURCE_EVENT",
        "overall_status": "WAITING_USER_SOURCE", "candidate_cif_count": 0,
        "supporting_document_count": 0, "rejected_source_count": 0,
        "zeopp_requested": run_zeopp, "zeopp_runs": [],
        "source_snapshot_sha256": fingerprint,
        "stop_reason": "INPUT_DIRECTORY_BYTES_UNCHANGED; import, CIF parsing, and Zeo++ were not run",
        "science_scope": "No structural, pore, drug-loading, batch-match, or experimental result is produced.",
    }
    (outdir / "structure_import_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (outdir / "rejected_sources.json").write_text("[]\n", encoding="utf-8")
    with (outdir / "structure_source_register.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        csv.DictWriter(handle, fieldnames=["source_relative_path", "source_sha256", "artifact_type", "pore_calculation_status"]).writeheader()
    write_hash_index(outdir)
    return report


def _model_record(payload: Payload, meta: dict[str, Any], structure: dict[str, Any], cif_sha: str) -> dict[str, Any]:
    return {
        "model_id": meta.get("model_id") or f"SHA256-{cif_sha}",
        "material": meta.get("material", "UNKNOWN"),
        "project_candidate_status": meta.get("candidate_association", "NOT_ESTABLISHED"),
        "candidate_phase_match_status": _phase_match_status(meta),
        "phase_id": meta.get("phase_id", "UNKNOWN"), "model_type": meta.get("model_type", "UNKNOWN"),
        "source_url": meta.get("source_url", "UNKNOWN"), "source_paper_doi": meta.get("source_doi", "UNKNOWN"),
        "source_deposition_id": meta.get("source_accession", "UNKNOWN"),
        "source_cif_sha256": cif_sha, "license": meta.get("license", "UNKNOWN"),
        "formula_sum": structure.get("formula_sum"),
        "expected_unit_cell_composition": meta.get("expected_unit_cell_composition", "NOT_PROVIDED"),
        "ligand_identity": meta.get("ligand_identity", "UNKNOWN"),
        "node_terminal_groups": meta.get("node_terminal_groups", "UNKNOWN"),
        "formal_charge_state": meta.get("charge_state", "UNKNOWN"),
        "guest_state": meta.get("guest_state", "UNKNOWN"),
        "activation_assumption": meta.get("activation_assumption", "UNKNOWN"),
        "chemistry_connectivity_review": meta.get("chemistry_connectivity_review", {"status": "BLOCKED"}),
        "source_relative_path": payload.source_relative_path,
        "model_identity_source_note": meta.get("source_note", "UNKNOWN"),
    }


def import_structures(
    input_dir: Path,
    outdir: Path,
    *,
    metadata_path: Path | None = None,
    run_zeopp: bool = False,
    zeopp_runner: Path | None = None,
    zeopp_binary: Path | None = None,
    cygwin_bin: Path | None = None,
    event_ledger_path: Path | None = None,
) -> dict[str, Any]:
    """Create a new immutable intake run; original user files are never changed."""
    if outdir.exists():
        raise StructureImportError(f"output directory already exists; choose a new run path: {outdir}")
    if metadata_path is None:
        candidate = input_dir / "structure_import_metadata.json"
        metadata_path = candidate if candidate.exists() else None
    metadata_doc: dict[str, Any] = {"models": {}}
    if metadata_path:
        try:
            metadata_doc = json.loads(metadata_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise StructureImportError(f"cannot read structure metadata JSON: {exc}") from exc
        if not isinstance(metadata_doc.get("models", {}), dict):
            raise StructureImportError("metadata JSON models field must be an object keyed by source-relative CIF path")
    payloads, rejected = scan_payloads(input_dir)
    snapshot = _source_snapshot(input_dir, payloads, rejected, metadata_path)
    prior_snapshot = _read_source_event_ledger(event_ledger_path) if event_ledger_path else None
    source_event_status = "NEW_OR_CHANGED_SOURCE_EVENT"
    if event_ledger_path and prior_snapshot is not None and prior_snapshot == snapshot:
        report = _write_no_new_source_event(outdir, input_dir, snapshot, run_zeopp=run_zeopp)
        _write_source_event_ledger(event_ledger_path, snapshot, report)
        return report
    if not snapshot:
        source_event_status = "WAITING_USER_SOURCE"
    outdir.mkdir(parents=True, exist_ok=False)
    rows: list[dict[str, Any]] = []
    seen_hashes: dict[str, str] = {}
    seen_model_ids: dict[str, str] = {}
    pending_zeopp: list[tuple[Path, Path, str]] = []
    artifact_dir = outdir / "source_artifacts"
    for payload in payloads:
        payload_sha = sha256_bytes(payload.content)
        artifact_id = f"SHA256-{payload_sha}"
        artifact_path = artifact_dir / f"{payload_sha}.{Path(payload.original_filename).suffix.lower().lstrip('.') or 'bin'}"
        _write_exclusive(artifact_path, payload.content)
        base = {
            "artifact_id": artifact_id, "source_relative_path": payload.source_relative_path,
            "original_filename": payload.original_filename, "source_sha256": payload_sha,
            "source_container_sha256": payload.source_container_sha256,
            "artifact_path": artifact_path.relative_to(outdir).as_posix(), "artifact_type": payload.content_type,
            "source_url": "UNKNOWN", "source_doi": "UNKNOWN", "source_accession": "UNKNOWN",
            "license": "UNKNOWN", "model_type": "UNKNOWN", "model_id": artifact_id,
            "material": "UNKNOWN", "phase_id": "UNKNOWN", "candidate_phase_match_status": "NOT_ESTABLISHED",
            "structure_gate_status": "NOT_APPLICABLE", "model_identity_status": "NOT_APPLICABLE",
            "chemistry_gate_status": "NOT_APPLICABLE", "pore_calculation_status": "NOT_RUN",
            "formula_sum": "", "space_group": "", "cell_a_A": "", "cell_b_A": "", "cell_c_A": "",
            "cell_volume_A3": "", "asu_site_rows": "", "expanded_unit_cell_sites": "",
            "unit_cell_composition": "", "node_terminal_groups": "UNKNOWN", "guest_state": "UNKNOWN",
            "blocker": "",
        }
        if payload.content_type != "CIF":
            base["blocker"] = "SUPPORTING_INFORMATION_RECORDED_NOT_A_CIF_MODEL"
            rows.append(base)
            continue
        if payload_sha in seen_hashes:
            base.update({"structure_gate_status": "DUPLICATE_IDENTICAL_CONTENT", "blocker": f"same CIF bytes already imported as {seen_hashes[payload_sha]}"})
            rows.append(base)
            continue
        seen_hashes[payload_sha] = payload.source_relative_path
        model_meta = metadata_doc.get("models", {}).get(payload.source_relative_path, {})
        if not isinstance(model_meta, dict):
            base["blocker"] = "model metadata entry must be a JSON object"
            base["structure_gate_status"] = "BLOCKED_INVALID_MODEL_METADATA"
            rows.append(base)
            continue
        base.update({key: model_meta.get(key, base.get(key, "UNKNOWN")) for key in (
            "source_url", "source_doi", "source_accession", "license", "model_type", "model_id", "material", "phase_id", "node_terminal_groups", "guest_state"
        )})
        base["source_url"] = base["source_url"] or "UNKNOWN"
        base["source_doi"] = base["source_doi"] or "UNKNOWN"
        base["source_accession"] = base["source_accession"] or "UNKNOWN"
        base["license"] = base["license"] or "UNKNOWN"
        try:
            structure = _parse_cif(payload.content, model_meta)
            identity_status, identity_problems = _identity_status(model_meta)
            chemistry_status, chemistry_problems = _chemistry_review_status(model_meta)
            base.update(structure)
            base["model_identity_status"] = identity_status
            base["chemistry_gate_status"] = chemistry_status
            base["candidate_phase_match_status"] = _phase_match_status(model_meta)
            base["model_id"] = model_meta.get("model_id") or artifact_id
            base["blocker"] = "; ".join(x for x in [structure.get("blocker", ""), *identity_problems, *chemistry_problems] if x)
            if identity_status == "PASS_MODEL_IDENTITY" and base["model_id"] in seen_model_ids and seen_model_ids[base["model_id"]] != payload_sha:
                base["model_identity_status"] = "BLOCKED_DUPLICATE_MODEL_ID_CONFLICT"
                base["blocker"] += f"; model_id {base['model_id']} points to multiple CIF hashes"
            else:
                seen_model_ids[base["model_id"]] = payload_sha
            if structure["structure_gate_status"] == "PASS_STRUCTURE_SCREEN" and identity_status == "PASS_MODEL_IDENTITY" and chemistry_status == "PASS_CHEMISTRY_CONNECTIVITY_REVIEW" and base["model_identity_status"] == "PASS_MODEL_IDENTITY":
                base["pore_calculation_status"] = "PASS_MODEL_POROSITY_READY"
                record_path = outdir / "model_records" / f"{payload_sha}.json"
                _write_exclusive(record_path, (json.dumps(_model_record(payload, model_meta, structure, payload_sha), ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
                pending_zeopp.append((artifact_path, record_path, base["model_id"]))
            else:
                if structure["structure_gate_status"] == "REJECT_UNRESOLVED_DISORDER":
                    base["pore_calculation_status"] = "REJECT_UNRESOLVED_DISORDER"
                elif structure["structure_gate_status"] == "BLOCKED_MISSING_NODE_HYDROGEN":
                    base["pore_calculation_status"] = "BLOCKED_MISSING_NODE_HYDROGEN"
                else:
                    base["pore_calculation_status"] = "BLOCKED_GATE_NOT_PASSED"
        except StructureImportError as exc:
            base["parse_status"] = "REJECT_PARSE_OR_HEADER"
            base["structure_gate_status"] = "REJECT_PARSE_OR_HEADER"
            base["pore_calculation_status"] = "BLOCKED_GATE_NOT_PASSED"
            base["blocker"] = str(exc)
        rows.append(base)

    # A conflicting declared model ID blocks every conflicting CIF from computation.
    model_hashes: dict[str, set[str]] = {}
    for row in rows:
        if row["artifact_type"] == "CIF":
            model_hashes.setdefault(str(row["model_id"]), set()).add(str(row["source_sha256"]))
    conflicts = {model_id for model_id, hashes in model_hashes.items() if len(hashes) > 1}
    if conflicts:
        for row in rows:
            if row["model_id"] in conflicts and row["artifact_type"] == "CIF":
                row["model_identity_status"] = "BLOCKED_DUPLICATE_MODEL_ID_CONFLICT"
                row["pore_calculation_status"] = "BLOCKED_GATE_NOT_PASSED"
                row["blocker"] = (str(row.get("blocker", "")) + f"; conflicting model_id={row['model_id']}").strip("; ")
        pending_zeopp = [item for item in pending_zeopp if item[2] not in conflicts]

    run_records: list[dict[str, Any]] = []
    if run_zeopp and pending_zeopp:
        if zeopp_runner is None or not zeopp_runner.is_file():
            raise StructureImportError("--run-zeopp requires the existing scripts/run_zeopp_open_framework.py")
        for cif_path, model_path, model_id in pending_zeopp:
            slug = re.sub(r"[^A-Za-z0-9_-]+", "_", model_id)[:48]
            calculation_dir = outdir / "zeopp_runs" / slug
            command = [sys.executable, str(zeopp_runner), "--cif", str(cif_path), "--model-record", str(model_path), "--outdir", str(calculation_dir), "--prefix", slug]
            if zeopp_binary:
                command.extend(["--binary", str(zeopp_binary)])
            if cygwin_bin:
                command.extend(["--cygwin-bin", str(cygwin_bin)])
            completed = subprocess.run(command, capture_output=True, text=True, errors="replace", check=False)
            calculation_dir.mkdir(parents=True, exist_ok=True)
            (calculation_dir / "structure_import_runner.stdout.txt").write_text(completed.stdout, encoding="utf-8")
            (calculation_dir / "structure_import_runner.stderr.txt").write_text(completed.stderr, encoding="utf-8")
            run_records.append({"model_id": model_id, "command": command, "exit_code": completed.returncode, "outdir": str(calculation_dir)})
            for row in rows:
                if row["model_id"] == model_id and row["artifact_type"] == "CIF":
                    row["pore_calculation_status"] = "PASS_MODEL_POROSITY" if completed.returncode == 0 else "FAIL_TOOL"

    cif_rows = [row for row in rows if row["artifact_type"] == "CIF"]
    run = {
        "schema_version": "1.0", "created_utc": datetime.now(timezone.utc).isoformat(),
        "input_dir": str(input_dir.resolve()), "metadata_path": str(metadata_path.resolve()) if metadata_path else "NOT_PROVIDED",
        "source_event_status": source_event_status,
        "zeopp_requested": run_zeopp, "candidate_cif_count": len(cif_rows),
        "supporting_document_count": len(rows) - len(cif_rows), "rejected_source_count": len(rejected),
        "overall_status": "WAITING_USER_SOURCE" if not cif_rows else "INTAKE_RECORDED_REVIEW_REQUIRED",
        "zeopp_runs": run_records,
        "source_snapshot_sha256": sha256_bytes(json.dumps(snapshot, sort_keys=True, ensure_ascii=False).encode("utf-8")),
        "stop_reason": "NO_CIF_PAYLOAD_AVAILABLE; Zeo++ was not run" if not cif_rows else "REVIEW_SOURCE_IDENTITY_AND_CHEMISTRY_GATES_BEFORE_CANDIDATE_POROSITY",
        "science_scope": "Model-level geometry only; no candidate phase/batch match, uptake, loading, release, or safety is inferred.",
    }
    (outdir / "structure_import_report.json").write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (outdir / "rejected_sources.json").write_text(json.dumps(rejected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    headers = sorted({key for row in rows for key in row})
    csv_path = outdir / "structure_source_register.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value for key, value in row.items()})
    write_hash_index(outdir)
    if event_ledger_path:
        _write_source_event_ledger(event_ledger_path, snapshot, run)
    return run
