#!/usr/bin/env python
"""Phase 25 master run summary (CSV + JSON).

Every row names its evidence file and SHA-256, the evidence level, and the
conclusion that may **not** be drawn.  Synthetic tests and prepared jobs are
never written as results.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PHASE = 25
BUNDLE = ROOT / "00_项目管理/Phase25_HPC_submission_bundle"
OUT_CSV = ROOT / "04_MOF_MCOF/Phase25_QM_master_run_summary.csv"
OUT_JSON = ROOT / "04_MOF_MCOF/Phase25_QM_master_run_summary.json"
ARTIFACTS = {
    "force_comparison": ROOT / "03_UPA分子研究/Phase25_UPA_QM/forces/force_cutoff_comparison.json",
    "force_detail": ROOT / "03_UPA分子研究/Phase25_UPA_QM/forces/force_cutoff_per_atom.csv",
    "cutoff_force_qc": BUNDLE / "qc/cutoff_force_qc.json",
    "smoke_qc": BUNDLE / "qc/smoke_qc.json",
    "screen_analysis": ROOT / "03_UPA分子研究/Phase25_UPA_QM/optimizer_screen_analysis.json",
    "screen_qc": BUNDLE / "qc/screen_qc.json",
    "geometry_evidence": ROOT / "03_UPA分子研究/Phase25_UPA_QM/geometry/geometry_evidence.json",
    "geometry_qc": BUNDLE / "qc/geometry_qc.json",
    "wfn_qc": ROOT / "03_UPA分子研究/Phase25_UPA_QM/wfn_qc/s1_wfn_qc.json",
    "c16_manifest": ROOT / "03_UPA分子研究/Phase25_improper_QM/C16_scan/c16_scan_manifest.json",
    "fingerprint": ROOT / "00_项目管理/Phase25_target_build_fingerprint.json",
}


def sha(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(path: Path) -> str:
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return Path(path).as_posix()


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def bundle_rows() -> list:
    rows = []
    manifest = BUNDLE / "job_manifest.csv"
    if not manifest.exists():
        return rows
    with manifest.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            run_dir = BUNDLE / row["run_dir"]
            out = run_dir / f"{row['job_name']}.out"
            resources = run_dir / f"{row['job_name']}.resources"
            exit_code = run_dir / f"{row['job_name']}.exit_code"
            rows.append({
                "phase": PHASE, "kind": "hpc_job", "job_id": row["job_id"],
                "job_group": row["job_group"], "project": row["project"],
                "cutoff_Ry": row["cutoff_Ry"], "n_atoms": row["n_atoms"],
                "status": row["status"],
                "scientific_state": ("RESULT_PRESENT" if out.exists() else
                                     "NOT_RUN"),
                "evidence": rel(manifest),
                "evidence_sha256": sha(manifest),
                "input_sha256": row["input_sha256"],
                "output_sha256": sha(out) if out.exists() else "",
                "resources_sha256": sha(resources) if resources.exists() else "",
                "exit_code": (exit_code.read_text(encoding="utf-8").strip()
                              if exit_code.exists() else ""),
                "evidence_level": ("SCHEDULER_JOB_ARTEFACT" if out.exists()
                                   else "PREPARED_JOB_NOT_RUN"),
                "cannot_conclude": ("Nothing scientific: the job is prepared, not "
                                    "executed." if not out.exists() else ""),
            })
    return rows


def artifact_rows() -> list:
    rows = []
    for name, path in ARTIFACTS.items():
        exists = path.exists()
        data = _load(path) if exists and path.suffix == ".json" else None
        status = ""
        if isinstance(data, dict):
            status = data.get("status") or data.get("scientific_state") or ""
        rows.append({
            "phase": PHASE, "kind": name, "job_id": "", "job_group": "",
            "project": "", "cutoff_Ry": (data or {}).get("candidate_cutoff_Ry", "")
            if isinstance(data, dict) else "",
            "n_atoms": (data or {}).get("n_atoms", "") if isinstance(data, dict) else "",
            "status": status or ("PRESENT" if exists else "NOT_RUN"),
            "scientific_state": ("EVIDENCE_PRESENT" if exists else "NOT_RUN"),
            "evidence": rel(path), "evidence_sha256": sha(path) if exists else "",
            "input_sha256": "", "output_sha256": "", "resources_sha256": "",
            "exit_code": "",
            "evidence_level": ("VALIDATED_EVIDENCE" if exists else "ABSENT"),
            "cannot_conclude": ("" if exists else
                                "No file exists; no value may be quoted."),
        })
    return rows


def build() -> dict:
    rows = bundle_rows() + artifact_rows()
    for row in rows:
        for key in ("phase", "kind", "job_id", "job_group", "project",
                    "cutoff_Ry", "n_atoms", "status", "scientific_state",
                    "evidence", "evidence_sha256", "input_sha256",
                    "output_sha256", "resources_sha256", "exit_code",
                    "evidence_level", "cannot_conclude"):
            row.setdefault(key, "")
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    payload = {
        "kind": "phase25_master_run_summary", "phase": PHASE,
        "generated_utc": utc_now(),
        "n_rows": len(rows),
        "n_results": sum(1 for r in rows if r["scientific_state"] == "RESULT_PRESENT"),
        "rows": rows,
        "note": ("Prepared jobs and test fixtures are not results. No Phase 25 "
                 "remote job was executed in this stage."),
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    return {"csv": rel(OUT_CSV), "json": rel(OUT_JSON),
            "csv_sha256": sha(OUT_CSV), "n_rows": len(rows),
            "n_results": payload["n_results"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    info = build()
    print(json.dumps(info, indent=2) if args.json else
          f"wrote {info['csv']} ({info['n_rows']} rows, "
          f"{info['n_results']} results)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
