#!/usr/bin/env python
"""Build the Phase 26 QM master run summary.

Only jobs that exist in the Phase 26 bundle are listed.  None of them has been
executed: every row is ``PREPARED_NOT_RUN`` and carries no energy, force or
geometry.  Dynamic jobs (screen, continuation, C16) are not registered yet and
are therefore not invented here.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "00_项目管理/Phase26_HPC_submission_bundle"
CSV_OUT = ROOT / "04_MOF_MCOF/Phase26_QM_master_run_summary.csv"
JSON_OUT = ROOT / "04_MOF_MCOF/Phase26_QM_master_run_summary.json"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv=None) -> int:
    with (BUNDLE / "job_manifest.csv").open(encoding="utf-8-sig",
                                            newline="") as fh:
        rows = list(csv.DictReader(fh))
    entries = []
    for row in rows:
        input_path = BUNDLE / row["input"]
        entries.append({
            "job_id": row["job_id"],
            "job_group": row["job_group"],
            "project": row["project"],
            "run_dir": row["run_dir"],
            "input": row["input"],
            "input_sha256": row["input_sha256"],
            "input_bytes": row["bytes"],
            "run_type": row["run_type"],
            "n_atoms": row["n_atoms"],
            "cutoff_Ry": row["cutoff_Ry"],
            "rel_cutoff_Ry": row["rel_cutoff_Ry"],
            "charge": row["charge"],
            "multiplicity": row["multiplicity"],
            "prerequisite": row["prerequisite"],
            "evidence_kind": row["evidence_kind"],
            "manifest_status": row["status"],
            "execution_status": "PREPARED_NOT_RUN",
            "scheduler_job_id": "",
            "output_sha256": "",
            "exit_code": "",
            "scf_converged": "",
            "energy_Ha": "",
            "max_force_Ha_bohr": "",
            "geometry_evidence": "",
            "scientific_result": "NO",
            "note": ("Prepared input only; no remote job has been submitted and "
                     "no QM value exists."),
            "input_verified_on_disk": input_path.exists() and
            sha(input_path) == row["input_sha256"],
        })
    fields = list(entries[0]) if entries else ["job_id"]
    CSV_OUT.parent.mkdir(parents=True, exist_ok=True)
    with CSV_OUT.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(entries)
    payload = {
        "kind": "phase26_qm_master_run_summary",
        "phase": 26,
        "bundle": BUNDLE.relative_to(ROOT).as_posix(),
        "bundle_manifest_sha256": sha(BUNDLE / "job_manifest.csv"),
        "n_jobs": len(entries),
        "n_executed": 0,
        "n_with_qm_energy": 0,
        "n_with_geometry_evidence": 0,
        "status": "READY_FOR_USER_HPC",
        "note": ("No job was executed. No energy, force, trajectory, WFN or "
                 "geometry evidence exists for Phase 26."),
        "jobs": entries,
    }
    JSON_OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
                        encoding="utf-8")
    print(json.dumps({"csv": CSV_OUT.relative_to(ROOT).as_posix(),
                      "json": JSON_OUT.relative_to(ROOT).as_posix(),
                      "n_jobs": len(entries), "n_executed": 0}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
