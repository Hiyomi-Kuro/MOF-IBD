#!/usr/bin/env python
"""Build the Phase 28 HPC submission bundle (never touches Phase 22-27).

The bundle is self-contained: manifest, groups, three inputs, setup, on-node
preflight, runner, final-frame extractor, naming/resource modules, scheduler
renderer, submitter, PBS wrapper and the independent verifier.

The three shipped jobs are the **frozen Phase 26 inputs, copied byte for byte**
(``input_sha256`` is therefore identical to the Phase 26 manifest):

* ``smoke_water_dimer`` - 6-atom preflight, PROJECT != input basename;
* ``force250_reference`` - 46-atom 250 Ry reference;
* ``force300`` - 46-atom 300 Ry candidate, only MGRID CUTOFF differs.

Phase 28 changes are engineering-only (F27-01 dry-run purity, F27-02
BOM-tolerant evidence JSON, strict publication-state verification).  No input,
cutoff, criterion or resource request is altered.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase26_job_manifest as manifest
import phase26_project_artifacts as artifacts
import phase26_verify_bundle as verify26
import phase28_verify_bundle as verify

ROOT = Path(__file__).resolve().parents[2]
PHASE = 28
DEST = ROOT / "00_项目管理/Phase28_HPC_submission_bundle"
PHASE26_BUNDLE = ROOT / "00_项目管理/Phase26_HPC_submission_bundle"
FORCE_CRITERIA = ROOT / "00_项目管理/Phase22_force_criteria.json"
SCRIPTS = ROOT / "07_科研代码/scripts"
FINGERPRINT_OUT = DEST / "target_build_fingerprint.json"
FINGERPRINT_POINTER = ROOT / "00_项目管理/Phase28_target_build_fingerprint.json"

COPY_MAP = {
    "phase28_hpc_submit.py": "submit_phase28.py",
    "phase28_verify_bundle.py": "phase28_verify_bundle.py",
    "phase28_scheduler.py": "phase28_scheduler.py",
    "phase28_build_preflight.py": "phase28_build_preflight.py",
    "phase28_run_one.sh": "run_phase28_one.sh",
    "phase28_setup_env.sh": "setup_env.sh",
    "phase28_preflight.sh": "preflight_phase28.sh",
    "phase26_project_artifacts.py": "phase26_project_artifacts.py",
    "phase26_resources.py": "phase26_resources.py",
    "phase26_final_frame.py": "phase26_final_frame.py",
    "phase26_job_manifest.py": "phase26_job_manifest.py",
    "phase28_evidence.py": "phase28_evidence.py",
}

INPUT_MAP = {
    "smoke": "inputs/smoke_test/smoke_water_dimer_energy_force.inp",
    "reference": "inputs/force_reference/upa_neutral_c1_force250.inp",
    "candidate": "inputs/force_convergence/upa_neutral_c1_force300.inp",
}

PBS_WRAPPER = """#!/usr/bin/env bash
#PBS -j oe
set -uo pipefail
cd "$PHASE28_RUN_DIR"
exec bash "$PHASE28_RUNNER" "$PHASE28_JOB_ID" "$PHASE28_INPUT" \\
  "$PHASE28_INPUT_SHA" "$PHASE28_OMP_THREADS"
"""


def sha(path: Path) -> str:
    return artifacts.sha(path)


def rel(path: Path) -> str:
    return artifacts.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_inputs(dest: Path) -> dict:
    if not (PHASE26_BUNDLE / "job_manifest.csv").exists():
        raise SystemExit("the frozen Phase 26 bundle is missing")
    frozen = verify26.verify(PHASE26_BUNDLE)
    if not frozen["ok"]:
        raise SystemExit("the frozen Phase 26 bundle no longer verifies: "
                         + json.dumps(frozen["problems"], indent=2))
    with (PHASE26_BUNDLE / "job_manifest.csv").open(
            encoding="utf-8-sig", newline="") as fh:
        frozen_rows = {row["job_id"]: row for row in csv.DictReader(fh)}
    mapping = {
        "smoke": frozen_rows["smoke_water_dimer"],
        "reference": frozen_rows["force250_reference"],
        "candidate": frozen_rows["force300"],
    }
    result = {}
    for key, relpath in INPUT_MAP.items():
        source = PHASE26_BUNDLE / relpath
        target = dest / relpath
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
        row = mapping[key]
        if sha(target) != row["input_sha256"]:
            raise SystemExit(f"copied input SHA differs from Phase 26: {relpath}")
        result[key] = target
    return result


def _row(*, job_id: str, group: str, project: str, run_dir: str, inp: Path,
         dest: Path, run_type: str, n_atoms: int, cutoff: float, omp: int,
         mem: str, wall: str, prereq: str, evidence_kind: str, status: str,
         notes: str, source: str, source_sha: str) -> dict:
    return {
        "job_id": job_id, "job_group": group, "job_name": inp.stem,
        "project": project, "run_dir": run_dir,
        "input": inp.relative_to(dest).as_posix(), "source": source,
        "source_sha256": source_sha, "input_sha256": sha(inp),
        "bytes": inp.stat().st_size, "run_type": run_type, "n_atoms": n_atoms,
        "cutoff_Ry": f"{cutoff:g}", "rel_cutoff_Ry": 80,
        "box_A": 30 if n_atoms == 46 else 20, "psolver": "ANALYTIC",
        "charge": 0, "multiplicity": 1, "omp_threads": omp,
        "mem_request": mem, "max_walltime": wall, "prerequisite": prereq,
        "evidence_kind": evidence_kind, "status": status, "notes": notes,
        "source_job": "", "source_evidence_sha256": "",
        "source_geometry_sha256": "", "source_wfn_sha256": "",
        "input_wfn": "", "input_wfn_sha256": "",
    }


def manifest_rows(inputs: dict, dest: Path) -> list:
    return [
        _row(job_id="smoke_water_dimer", group="smoke_test",
             project="phase26_smoke_water_dimer",
             run_dir="runs/smoke_water_dimer", inp=inputs["smoke"], dest=dest,
             run_type="ENERGY_FORCE", n_atoms=6, cutoff=300, omp=8, mem="4G",
             wall="01:00:00", prereq="NONE", evidence_kind="", status="READY",
             notes=("6-atom preflight smoke; freezes the target build "
                    "fingerprint. Frozen Phase 26 input, byte-identical."),
             source=("byte-identical copy of the Phase 26 bundle input "
                     "(inputs/smoke_test/smoke_water_dimer_energy_force.inp)"),
             source_sha=sha(inputs["smoke"])),
        _row(job_id="force250_reference", group="force_reference",
             project="phase26_upa_neutral_c1_force250",
             run_dir="runs/force250_reference", inp=inputs["reference"],
             dest=dest, run_type="ENERGY_FORCE", n_atoms=46, cutoff=250, omp=8,
             mem="24G", wall="48:00:00", prereq="smoke_water_dimer",
             evidence_kind="smoke_qc", status="WAIT_SMOKE_QC",
             notes=("Real 250 Ry reference re-run on the frozen target build. "
                    "Frozen Phase 26 input, byte-identical."),
             source=("byte-identical copy of the Phase 26 bundle input "
                     "(inputs/force_reference/upa_neutral_c1_force250.inp)"),
             source_sha=sha(inputs["reference"])),
        _row(job_id="force300", group="force_convergence",
             project="phase26_upa_neutral_c1_force300",
             run_dir="runs/force300", inp=inputs["candidate"], dest=dest,
             run_type="ENERGY_FORCE", n_atoms=46, cutoff=300, omp=8, mem="24G",
             wall="48:00:00", prereq="force250_reference",
             evidence_kind="force_run_qc", status="WAIT_FORCE_QC",
             notes=("300 Ry candidate; only MGRID CUTOFF differs from the "
                    "re-run. Frozen Phase 26 input, byte-identical."),
             source=("byte-identical copy of the Phase 26 bundle input "
                     "(inputs/force_convergence/upa_neutral_c1_force300.inp)"),
             source_sha=sha(inputs["candidate"])),
    ]


def write_manifest(dest: Path, rows: list) -> None:
    with (dest / "job_manifest.csv").open("w", encoding="utf-8-sig",
                                          newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(manifest.COLUMNS))
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in manifest.COLUMNS})


def write_groups(dest: Path) -> None:
    rows = [
        {"job_group": "smoke_test", "initial_status": "READY",
         "prerequisite": "NONE", "evidence_kind": "",
         "description": "6-atom water-dimer ENERGY_FORCE on the target build.",
         "n_jobs": 1},
        {"job_group": "force_reference", "initial_status": "WAIT_SMOKE_QC",
         "prerequisite": "smoke_test", "evidence_kind": "smoke_qc",
         "description": "46-atom 250 Ry reference re-run on the same build.",
         "n_jobs": 1},
        {"job_group": "force_convergence", "initial_status": "WAIT_FORCE_QC",
         "prerequisite": "force_reference", "evidence_kind": "force_run_qc",
         "description": "46-atom 300/350/400 Ry candidate; only the cutoff changes.",
         "n_jobs": 1},
        {"job_group": "optimizer_screen", "initial_status": "WAIT_FORCE_QC",
         "prerequisite": "force_convergence", "evidence_kind": "cutoff_force_qc",
         "description": ("Four 20-step Neutral UPA optimizer candidates, registered "
                         "dynamically only after the cutoff QC passes."),
         "n_jobs": 0},
        {"job_group": "optimizer_continuation",
         "initial_status": "WAIT_SCREEN_QC", "prerequisite": "optimizer_screen",
         "evidence_kind": "",
         "description": ("Phase 29 entry only: s1..s4 continuation after the "
                         "screen QC and 46-atom WFN verification."),
         "n_jobs": 0},
        {"job_group": "improper_C16", "initial_status": "WAIT_GEOMETRY",
         "prerequisite": "optimizer_continuation",
         "evidence_kind": "geometry_evidence",
         "description": "C16 seven-point scan on a converged single frame.",
         "n_jobs": 0},
    ]
    with (dest / "groups.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_scripts(dest: Path) -> None:
    scripts = dest / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    for source, target in COPY_MAP.items():
        src = SCRIPTS / source
        if not src.exists():
            raise SystemExit(f"canonical module missing: {src}")
        target_path = scripts / target
        target_path.write_bytes(src.read_bytes())
        try:
            os.chmod(target_path, 0o755)
        except OSError:
            pass
    (scripts / "submit_one_pbs.pbs").write_text(PBS_WRAPPER, encoding="utf-8",
                                                newline="\n")


def write_pointer(dest: Path) -> None:
    payload = {
        "kind": "phase28_force_criteria_pointer",
        "phase": PHASE,
        "relative_path": rel(FORCE_CRITERIA),
        "sha256": sha(FORCE_CRITERIA),
        "read_only": True,
        "note": ("Frozen in Phase 22; never edited. Thresholds: RMS relative "
                 "<=5%, max component <=1e-4 Ha/bohr, correlation >=0.999."),
    }
    (dest / "force_criteria_pointer.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_readme(dest: Path) -> None:
    text = """# Phase 28 HPC submission bundle

**Status: prepared, not submitted.** Nothing here is a scientific result. No
remote job has been run. Later jobs are `WAIT_*` and become `READY` only after
the preceding evidence passes an independent validator.

## What changed from Phase 26 (engineering only)

| Phase 27 finding | Phase 28 |
|---|---|
| F27-01 dry-run created `jobs/`, `runs/`, `.script.sha256` in the published bundle | dry-run is side-effect free; scripts stay in memory unless `--emit-plan OUTSIDE_DIR` is given |
| F27-02 evidence JSON rejected UTF-8 BOM with a traceback | `phase28_evidence` reads UTF-8 and UTF-8 BOM, hashes the original bytes, fails closed with a printable reason |
| verifier tolerated runtime artefacts by design | strict publication state: any `runs/`, `jobs/`, `qc/`, `__pycache__/` is a verification failure (`--allow-runtime` only for post-run audits) |
| generated script SHA only recorded | both schedulers are rendered twice and must be byte-identical |

**No input, cutoff, criterion, resource request or evidence schema changed.**
The three `.inp` files are byte-identical to the frozen Phase 26 inputs, so
`input_sha256` matches the Phase 26 manifest. The evidence kinds and resource
keys remain `phase26_*` on purpose: the Phase 26 independent validators stay in
force and Phase 28 runs remain comparable with Phase 26/27 records.

## Files

| file | meaning |
|---|---|
| `job_manifest.csv` | registry: job, group, PROJECT, run dir, input SHA, method, resources, prerequisite, evidence kind, status |
| `groups.csv` | group prerequisite / evidence-kind contract |
| `SHA256SUMS.csv` | every static file |
| `force_criteria_pointer.json` | frozen Phase 22 criteria path + SHA |
| `target_build_fingerprint.json` | PENDING until a real smoke QC freezes it |
| `scripts/setup_env.sh` | CP2K binary/data/threads/scheduler identity |
| `scripts/preflight_phase28.sh` | on-node preflight wrapper |
| `scripts/phase28_build_preflight.py` | job-bound build record (fail closed) |
| `scripts/run_phase28_one.sh` | runner; allowlisted WFN, validated resources |
| `scripts/phase26_project_artifacts.py` | PROJECT/basename resolver (inherited) |
| `scripts/phase26_resources.py` | strict resource parser (inherited) |
| `scripts/phase26_final_frame.py` | strict single-frame extractor (inherited) |
| `scripts/phase28_scheduler.py` | Slurm/PBS renderer, state classifier |
| `scripts/phase28_job_manifest.py` | inherited atomic manifest / sums / log |
| `scripts/phase28_evidence.py` | BOM-tolerant evidence JSON reader |
| `scripts/submit_phase28.py` | argv-only submitter, pure dry-run by default |
| `scripts/phase28_verify_bundle.py` | independent strict verifier (shipped) |

## Mandatory order

1. `python3 scripts/phase28_verify_bundle.py --bundle .` -> `ok: true`
   (and `runtime_artifacts_tolerated: []`).
2. Dry-run: `python3 scripts/submit_phase28.py --group smoke_test`
   (no file is created; optionally `--emit-plan /tmp/phase28_dryrun`).
3. Submit smoke, retrieve the run directory, then locally:
   `phase26_hpc_gate.py smoke-qc ...` -> `phase26_fingerprint.py freeze ...`
   (writes `target_build_fingerprint.json` **in this bundle**).
4. `phase26_promote.py --bundle . --job-id force250_reference --evidence qc/smoke_qc.json`.
5. Submit `force250_reference`; run `phase26_force_run_qc.py qc ...`.
6. Promote `force300` with the 250 run QC; submit; run the 300 run QC; then
   `phase26_force_compare.py compare ...` and `qc ...`.
7. Register the four screen jobs with `phase26_register_jobs.py`, submit,
   analyse with `phase26_upa_screen_analyze.py`, build `phase26_screen_qc`.
   **Phase 28 stops after a real screen QC; s1-s4 belong to Phase 29.**
8. After any real run, audit with `--allow-runtime`; never publish that copy.

## Hard rules

* Never run two 46-atom jobs concurrently; `max_concurrent` defaults to 1.
* Never reuse a run directory or register a duplicate PROJECT.
* Never treat a login-node preflight as target evidence.
* Never compare two different target builds and attribute the difference to cutoff.
* `RSS_UNAVAILABLE` and `PROCESS_GROUP_VMHWM_SUM_UPPER_BOUND` are recorded as such.
* `PROCESS_COMPLETED` is not a scientific PASS.
* Bundle paths must not contain spaces (scheduler directive paths cannot be quoted).
* A dry-run must never change the bundle; a published bundle must contain no
  `runs/`, `jobs/`, `qc/` or `__pycache__/`.

## Required user input (not stored here)

HPC login host, scheduler type (Slurm/PBS), account, partition/queue,
allocation, available CPUs/memory, CP2K binary path and data directory, and an
explicit remote-compute authorisation (per job class). Do not put passwords or
private keys in this bundle.
"""
    (dest / "README.md").write_text(text, encoding="utf-8", newline="\n")


def write_fingerprint_template(dest: Path) -> None:
    from phase26_fingerprint import template
    payload = template()
    payload["bundle_phase"] = PHASE
    payload["bundle_schema"] = verify.BUNDLE_SCHEMA
    (Path(dest) / "target_build_fingerprint.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    pointer = {
        "kind": "phase28_fingerprint_pointer",
        "phase": PHASE,
        "authoritative_path": (Path(dest) / "target_build_fingerprint.json")
        .relative_to(ROOT).as_posix(),
        "status": payload["status"],
        "note": ("The authoritative fingerprint lives inside the bundle. This "
                 "pointer exists so the deliverable list has a stable path; it "
                 "is never used for validation."),
    }
    FINGERPRINT_POINTER.write_text(json.dumps(pointer, indent=2,
                                              ensure_ascii=True) + "\n",
                                   encoding="utf-8")


def build(dest: Path = DEST) -> dict:
    dest = Path(dest).resolve()
    if dest.exists():
        for forbidden in ("runs", "jobs", "qc", "preflight.json",
                          "promotion_log.jsonl"):
            if (dest / forbidden).exists():
                raise SystemExit(f"refusing to rebuild: {dest / forbidden} exists")
        fingerprint = dest / "target_build_fingerprint.json"
        if fingerprint.exists():
            try:
                status = json.loads(fingerprint.read_text(
                    encoding="utf-8-sig")).get("status")
            except (ValueError, OSError):
                status = None
            if status != "PENDING_TARGET_BUILD":
                raise SystemExit("refusing to rebuild a bundle whose fingerprint "
                                 "is not PENDING_TARGET_BUILD")
        archive = (ROOT / ".tmp" / f"清理归档_{utc_now()[:10]}" / "00_项目管理"
                   / f"Phase28_HPC_submission_bundle_rebuild_"
                   f"{utc_now().replace(':', '')}")
        archive.parent.mkdir(parents=True, exist_ok=True)
        dest.rename(archive)
    dest.mkdir(parents=True, exist_ok=True)
    inputs = build_inputs(dest)
    rows = manifest_rows(inputs, dest)
    write_manifest(dest, rows)
    write_groups(dest)
    write_scripts(dest)
    write_pointer(dest)
    write_readme(dest)
    write_fingerprint_template(dest)
    manifest.update_sums(dest)
    verification = verify.verify(dest)
    if not verification["ok"]:
        raise SystemExit("bundle verification failed: "
                         + json.dumps(verification["problems"], indent=2))
    (ROOT / "00_项目管理/Phase28_bundle_verification.json").write_text(
        json.dumps(verification, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8")
    return {"bundle": str(dest), "verification": verification,
            "n_jobs": len(rows),
            "manifest_sha256": verification["manifest_sha256"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dest", default=str(DEST))
    args = ap.parse_args(argv)
    info = build(Path(args.dest))
    print(json.dumps({"bundle": info["bundle"], "n_jobs": info["n_jobs"],
                      "manifest_sha256": info["manifest_sha256"],
                      "verify": "PASS"}, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
