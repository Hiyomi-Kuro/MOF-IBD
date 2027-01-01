#!/usr/bin/env python3
"""Phase 12B B0 verification: P0 source integrity and computational software status.

This script only reads files and probes executables. It does not download, install,
upgrade or modify any source document. Missing software is recorded as MISSING and is
never treated as available. A runnable binary is not evidence that it has a validated
MOF-808 force field or a validated liquid-phase MC method.

Usage (from the project root):

    python 07_科研代码/scripts/phase12b_verify_inputs_and_software.py \
        --out 00_项目管理/Phase12B_资料与软件状态.csv

The output CSV is a status ledger; the JSON sidecar (same stem + .json) keeps the
per-item command probes and parsed version strings for audit.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "07_科研代码" / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mof_ibd.zeopp_runtime import default_binary, is_windows  # noqa: E402

SCHEMA_VERSION = "1.0"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def probe_executable(name: str, explicit: Path | None = None) -> dict:
    """Locate an executable and try a bounded version probe."""
    if explicit is not None:
        candidate = explicit if explicit.is_absolute() else (ROOT / explicit)
    else:
        found = shutil.which(name)
        candidate = Path(found) if found else None
    probe = {"name": name, "found": False, "path": "", "version_stdout": "", "probe_exit_code": "", "probe_error": ""}
    if candidate is None or not candidate.is_file():
        return probe
    probe["found"] = True
    probe["path"] = str(candidate)
    # Executables in this project use either --version, -version or -h; try in order.
    for flag in ("--version", "-version", "-h"):
        try:
            done = subprocess.run(
                [str(candidate), flag], capture_output=True, text=True, errors="replace",
                timeout=20, check=False,
            )
        except Exception as exc:  # noqa: BLE001 - probe must never abort the ledger
            probe["probe_error"] = f"{flag}: {type(exc).__name__}: {exc}"
            continue
        text = (done.stdout or "") + (("\n" + done.stderr) if done.stderr else "")
        probe["version_stdout"] = text.strip()[:800]
        probe["probe_exit_code"] = str(done.returncode)
        if text.strip():
            break
    return probe


SOFTWARE = [
    # (name, explicit relative path or None, domain, license note)
    ("orca", None, "DFT", "Academic licence required; not installed in this workspace"),
    ("cp2k.psmp", None, "DFT", "GPL-2.0; optional MPI build; not installed"),
    ("cp2k", None, "DFT", "GPL-2.0; not installed"),
    ("xtb", None, "DFT-pre-screen", "LGPL-3.0; not installed"),
    ("crest", None, "DFT-pre-screen", "LGPL-3.0; not installed"),
    ("multiwfn", None, "DFT-wavefunction-analysis", "Freeware; no CLI version probe guaranteed; not installed"),
    ("gmx", None, "MD", "LGPL-2.1; not installed"),
    ("gmx_mpi", None, "MD", "LGPL-2.1; not installed"),
    ("lmp", None, "MD", "GPL-2.0; not installed"),
    ("lmp_mpi", None, "MD", "GPL-2.0; not installed"),
    ("openmm", None, "MD", "MIT; not installed"),
    ("plumed", None, "MD-enhanced-sampling", "LGPL-3.0; not installed"),
    ("raspa2", None, "Monte-Carlo", "RASPA2 licence (academic); not installed"),
    ("raspa3", None, "Monte-Carlo", "RASPA3 licence; not installed"),
    ("simulate", None, "Monte-Carlo", "RASPA executable name; not installed"),
    ("zeo++", None, "pore-geometry", "Zeo++-LSMO 3-clause BSD; platform binary below"),
]


def zeopp_software_entry():
    binary = default_binary(ROOT)
    if is_windows():
        note = "Bundled Zeo++-LSMO Cygwin runtime, commit e4bb4db054bd3a8b11f1075e4bc48ae73bc22ba9"
    else:
        note = ("Linux native Zeo++-LSMO build from pinned source checkout, "
                "commit e4bb4db054bd3a8b11f1075e4bc48ae73bc22ba9 (build product not in Git)")
    return (binary.name, binary, "pore-geometry", note)


SOFTWARE.append(zeopp_software_entry())

PYTHON_MODULES = [
    ("rdkit", "RDKit 2026.09.1 pinned for Python 3.12", "BSD-3-Clause"),
    ("numpy", "numeric core", "BSD-3-Clause"),
    ("scipy", "scientific core", "BSD-3-Clause"),
    ("gemmi", "CIF/periodic geometry", "MPL-2.0"),
    ("openpyxl", "workbook I/O", "MIT"),
    ("matplotlib", "figures", "PSF-based"),
    ("pymupdf", "PDF text extraction", "AGPL-3.0 (documented; do not redistribute)"),
]

P0_FILES = [
    ("FDA_NDA_211675_ClinPharm", "01_科研文献/Phase12_补充资料/PBPK_UPA/web_pages/FDA_2019_211675_ClinPharmR.pdf"),
    ("Ohshima_2026_PDF", "01_科研文献/Phase12_补充资料/MonteCarlo/papers/pdf/Ohshima_2026_Liquid_phase_MC_drug_MOF_10.1021-acsomega.5c12120.pdf"),
    ("Ohshima_2026_MD", "01_科研文献/Phase12_补充资料/MonteCarlo/papers/md/Ohshima_2026_Liquid_phase_MC_drug_MOF_10.1021-acsomega.5c12120.md"),
    ("Pan_2025_PDF", "01_科研文献/Phase12_补充资料/MD/papers/pdf/Pan_2025_MOF808_ion_uptake_force_field_10.1039-d5sc01596k.pdf"),
    ("Pan_2025_SI", "01_科研文献/Phase12_补充资料/MD/supporting_information/Pan_2025_MOF808_ion_uptake_SI_10.1039-d5sc01596k.pdf"),
    ("Pan_2025_MD", "01_科研文献/Phase12_补充资料/MD/papers/md/Pan_2025_MOF808_ion_uptake_force_field_10.1039-d5sc01596k.md"),
    ("Yang_2021_main", "01_科研文献/新增候选材料证据/SI/Yang*2021*Computational determination*.pdf"),
    ("Yang_2021_SI", "01_科研文献/新增候选材料证据/SI/d1ma00330e1_suppl.pdf"),
    ("Hsieh_2026_main", "01_科研文献/新增候选材料证据/SI/Hsieh*2026*Stability*.pdf"),
    ("Hsieh_2026_SI", "01_科研文献/新增候选材料证据/SI/ijch70030-sup-0001-suppdata-s1.pdf"),
]

YANG_CIF_DIR = ROOT / Path(
    "04_MOF_MCOF/结构文件/V9_来源派生结构/Yang2021_SI原始CIF/SI-structures"
)


def verify_migration_ledger() -> tuple[list[dict], dict]:
    ledger_path = ROOT / "00_项目管理" / "Phase12A_新增资料迁移账本_2026-12-07.csv"
    rows = read_csv(ledger_path)
    results = []
    for row in rows:
        destination = ROOT / row["destination_relative_path"]
        exists = destination.is_file()
        actual = sha256_file(destination) if exists else ""
        expected = row["sha256"].strip().lower()
        match = exists and actual == expected
        results.append({
            "item": row["original_filename"],
            "status": "SHA256_MATCH" if match else ("HASH_MISMATCH" if exists else "MISSING"),
            "path": row["destination_relative_path"],
            "expected_sha256": expected,
            "actual_sha256": actual,
            "expected_bytes": row["bytes"],
            "actual_bytes": destination.stat().st_size if exists else "",
        })
    summary = {
        "ledger_rows": len(results),
        "matched": sum(r["status"] == "SHA256_MATCH" for r in results),
        "mismatched": sum(r["status"] == "HASH_MISMATCH" for r in results),
        "missing": sum(r["status"] == "MISSING" for r in results),
    }
    return results, summary


def verify_upa_corpus() -> tuple[list[dict], dict]:
    index_path = ROOT / "00_项目管理" / "Phase12A_UPA文献索引核对.csv"
    rows = read_csv(index_path)
    results = []
    for row in rows:
        if str(row.get("exists", "")).strip().lower() != "true":
            results.append({"item": row["ledger_basename"], "status": row.get("status", "MISSING"), "path": row.get("new_relative_path", ""), "sha_match": "false"})
            continue
        path = ROOT / row["new_relative_path"]
        exists = path.is_file()
        actual = sha256_file(path) if exists else ""
        match = exists and actual == row["ledger_sha256"].strip().lower()
        results.append({
            "item": row["ledger_basename"],
            "status": "RELOCATED_SHA_MATCH" if match else ("HASH_MISMATCH" if exists else "MISSING"),
            "path": row["new_relative_path"],
            "sha_match": "true" if match else "false",
        })
    summary = {
        "ledger_rows": len(results),
        "sha_match": sum(r["status"] == "RELOCATED_SHA_MATCH" for r in results),
        "missing": sum(r["status"] == "STILL_MISSING" for r in results),
        "hash_mismatch": sum(r["status"] == "HASH_MISMATCH" for r in results),
    }
    return results, summary


def verify_p0_files() -> tuple[list[dict], dict]:
    results = []
    for label, relative in P0_FILES:
        path = ROOT / relative
        if "*" in relative:
            matches = sorted(path.parent.glob(path.name))
            path = matches[0] if matches else path
        exists = path.is_file()
        results.append({
            "item": label,
            "status": "PRESENT" if exists else "MISSING",
            "path": path.relative_to(ROOT).as_posix() if exists else relative,
            "bytes": path.stat().st_size if exists else "",
            "sha256": sha256_file(path) if exists else "",
        })
    pristine = YANG_CIF_DIR / "01 periodic MOF-808 models"
    sulfated = YANG_CIF_DIR / "02 periodic S-MOF-808 models"
    pristine_count = len(list(pristine.glob("*.cif"))) if pristine.is_dir() else 0
    sulfated_count = len(list(sulfated.glob("*.cif"))) if sulfated.is_dir() else 0
    results.append({
        "item": "Yang_2021_pristine_CIF_count",
        "status": "PRESENT" if pristine_count == 18 else "COUNT_MISMATCH",
        "path": pristine.relative_to(ROOT).as_posix(),
        "bytes": "",
        "sha256": "",
        "note": f"count={pristine_count}; expected 18",
    })
    results.append({
        "item": "Yang_2021_sulfated_CIF_count",
        "status": "PRESENT" if sulfated_count == 9 else "COUNT_MISMATCH",
        "path": sulfated.relative_to(ROOT).as_posix(),
        "bytes": "",
        "sha256": "",
        "note": f"count={sulfated_count}; expected 9 (not merged with pristine)",
    })
    summary = {
        "present": sum(r["status"] == "PRESENT" for r in results),
        "missing": sum(r["status"] == "MISSING" for r in results),
        "mismatch": sum(r["status"] == "COUNT_MISMATCH" for r in results),
    }
    return results, summary


def probe_python_modules() -> tuple[list[dict], dict]:
    local = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
    if str(local) not in sys.path:
        sys.path.insert(0, str(local))
    results = []
    for name, note, license_note in PYTHON_MODULES:
        try:
            module = __import__(name)
            version = getattr(module, "__version__", "UNKNOWN")
            status = "AVAILABLE"
            module_path = str(Path(module.__file__).resolve().parent) if getattr(module, "__file__", None) else ""
        except Exception as exc:  # noqa: BLE001
            version = ""
            status = f"MISSING ({type(exc).__name__})"
            module_path = ""
        results.append({"item": f"python:{name}", "status": status, "version": version,
                        "path": module_path or sys.prefix, "note": note, "license": license_note})
    summary = {
        "available": sum(r["status"] == "AVAILABLE" for r in results),
        "missing": sum(r["status"] != "AVAILABLE" for r in results),
    }
    return results, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "00_项目管理" / "Phase12B_资料与软件状态.csv")
    args = parser.parse_args()
    out = args.out if args.out.is_absolute() else (ROOT / args.out)

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    migration, migration_summary = verify_migration_ledger()
    upa, upa_summary = verify_upa_corpus()
    p0, p0_summary = verify_p0_files()
    software = []
    for name, explicit, domain, license_note in SOFTWARE:
        probe = probe_executable(name, explicit)
        software.append({
            "item": f"software:{name}",
            "domain": domain,
            "status": "AVAILABLE" if probe["found"] else "MISSING",
            "path": probe["path"],
            "version": probe["version_stdout"].splitlines()[0] if probe["version_stdout"] else "",
            "probe_exit_code": probe["probe_exit_code"],
            "note": license_note,
        })
    modules, module_summary = probe_python_modules()

    software_summary = {
        "available": sum(r["status"] == "AVAILABLE" for r in software),
        "missing": sum(r["status"] == "MISSING" for r in software),
    }

    fieldnames = ["category", "item", "status", "detail", "path", "expected_sha256", "actual_sha256", "note"]
    rows: list[dict] = []
    for item in migration:
        rows.append({
            "category": "migration_ledger", "item": item["item"], "status": item["status"],
            "detail": f"bytes={item['actual_bytes']}", "path": item["path"],
            "expected_sha256": item["expected_sha256"], "actual_sha256": item["actual_sha256"],
            "note": "Phase12A_新增资料迁移账本_2026-12-07.csv re-verification",
        })
    for item in upa:
        rows.append({
            "category": "upa_corpus", "item": item["item"], "status": item["status"],
            "detail": f"sha_match={item['sha_match']}", "path": item["path"],
            "expected_sha256": "", "actual_sha256": "",
            "note": "Phase12A_UPA文献索引核对.csv re-verification",
        })
    for item in p0:
        rows.append({
            "category": "p0_source", "item": item["item"], "status": item["status"],
            "detail": f"bytes={item['bytes']}", "path": item["path"],
            "expected_sha256": "", "actual_sha256": item["sha256"],
            "note": item.get("note", ""),
        })
    for item in software:
        rows.append({
            "category": "software", "item": item["item"], "status": item["status"],
            "detail": f"domain={item['domain']}; exit={item['probe_exit_code']}",
            "path": item["path"], "expected_sha256": "", "actual_sha256": "",
            "note": f"version={item['version']!r}; {item['note']}",
        })
    for item in modules:
        rows.append({
            "category": "python_module", "item": item["item"], "status": item["status"],
            "detail": f"version={item['version']}", "path": item.get("path", ""),
            "expected_sha256": "", "actual_sha256": "",
            "note": f"{item['note']}; license={item['license']}",
        })

    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    sidecar = {
        "schema_version": SCHEMA_VERSION,
        "generated_utc": now,
        "root": "project root resolved from __file__",
        "summaries": {
            "migration_ledger": migration_summary,
            "upa_corpus": upa_summary,
            "p0_source": p0_summary,
            "software": software_summary,
            "python_modules": module_summary,
        },
        "interpretation": [
            "A present file with a matching SHA-256 is verified as the recorded byte object; it is not a scientific result.",
            "A runnable binary does not imply a validated MOF-808 force field, validated charges, or a validated liquid-phase MC method.",
            "MISSING software is recorded only; Phase 12B did not install or upgrade any dependency.",
        ],
    }
    sidecar_path = out.with_suffix(".json")
    sidecar_path.write_text(json.dumps(sidecar, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(sidecar["summaries"], ensure_ascii=False, indent=2))
    print(f"wrote {out}")
    print(f"wrote {sidecar_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
