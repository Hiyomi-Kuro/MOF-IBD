#!/usr/bin/env python
"""Build the Phase 28 QM master run summary.

Only jobs registered in the Phase 28 bundle are listed.  None has been
executed: every row is ``PREPARED_NOT_RUN`` and carries no energy, force,
trajectory or geometry.  Dynamic jobs (optimizer screen / continuation / C16)
are not registered and are therefore not invented here.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "00_项目管理/Phase28_HPC_submission_bundle"
CSV_OUT = ROOT / "04_MOF_MCOF/Phase28_QM_master_run_summary.csv"
JSON_OUT = ROOT / "04_MOF_MCOF/Phase28_QM_master_run_summary.json"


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
            "scheduler_job_id": "NOT_RUN",
            "output_sha256": "NOT_RUN",
            "exit_code": "NOT_RUN",
            "scf_converged": "NOT_RUN",
            "energy_Ha": "NOT_RUN",
            "max_force_Ha_bohr": "NOT_RUN",
            "geometry_evidence": "NOT_RUN",
            "target_build_fingerprint": "PENDING_TARGET_BUILD",
            "scientific_result": "NO",
            "note": ("Prepared input only; no remote job has been submitted and "
                     "no QM value exists in Phase 28."),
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
        "kind": "phase28_qm_master_run_summary",
        "phase": 28,
        "bundle": BUNDLE.relative_to(ROOT).as_posix(),
        "bundle_manifest_sha256": sha(BUNDLE / "job_manifest.csv"),
        "bundle_sha256sums_sha256": sha(BUNDLE / "SHA256SUMS.csv"),
        "n_jobs": len(entries),
        "n_executed": 0,
        "n_with_qm_energy": 0,
        "n_with_geometry_evidence": 0,
        "n_with_scheduler_job_id": 0,
        "target_build_fingerprint_status": "PENDING_TARGET_BUILD",
        "status": "BLOCKED_EXTERNAL_PREREQUISITE",
        "note": ("No job was executed. No energy, force, trajectory, WFN or "
                 "geometry evidence exists for Phase 28. Path B of the Phase 28 "
                 "task book: the target HPC is unavailable and no remote "
                 "compute authorisation was given."),
        "jobs": entries,
    }
    JSON_OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
                        encoding="utf-8")
    print(json.dumps({"csv": CSV_OUT.relative_to(ROOT).as_posix(),
                      "json": JSON_OUT.relative_to(ROOT).as_posix(),
                      "n_jobs": len(entries), "n_executed": 0}, indent=2))
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
