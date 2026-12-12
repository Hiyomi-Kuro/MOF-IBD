#!/usr/bin/env python
"""Build the Phase 26 HPC submission bundle (never touches Phase 22-25).

The bundle is self-contained: manifest, groups, three inputs, setup, on-node
preflight, runner, final-frame extractor, naming/resource modules, scheduler
renderer, submitter, batch wrapper and the independent verifier.

The three shipped jobs deliberately exercise the Phase 26 fixes:

* ``smoke_water_dimer`` PROJECT differs from the input basename;
* ``force250_reference`` is a real 250 Ry re-run derived from the read-only
  Phase 20 input (only ``PROJECT`` changed);
* ``force300`` differs from it only in ``MGRID CUTOFF``.

Dynamic groups (screen, continuation, C16) are declared with zero jobs and are
populated only through ``phase26_register_jobs.py`` after evidence passes.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase23_force_compare as base
import phase26_job_manifest as manifest
import phase26_project_artifacts as artifacts
import phase26_verify_bundle as verify
import phase28_evidence as evidence_json

ROOT = Path(__file__).resolve().parents[2]
PHASE = 26
DEST = ROOT / "00_项目管理/Phase26_HPC_submission_bundle"
FORCE_CRITERIA = ROOT / "00_项目管理/Phase22_force_criteria.json"
PHASE20_FORCE250 = (ROOT / "03_UPA分子研究/Phase20_UPA_QM/forces/"
                    "upa_neutral_c1_force250.inp")
PHASE24_SMOKE = (ROOT / "00_项目管理/Phase24_HPC_submission_bundle/inputs/"
                 "smoke_test/smoke_water_dimer_energy_force.inp")
SCRIPTS = ROOT / "07_科研代码/scripts"
FINGERPRINT_OUT = DEST / "target_build_fingerprint.json"
FINGERPRINT_POINTER = ROOT / "00_项目管理/Phase26_target_build_fingerprint.json"

COPY_MAP = {
    "phase26_hpc_submit.py": "submit_phase26.py",
    "phase26_verify_bundle.py": "phase26_verify_bundle.py",
    "phase26_scheduler.py": "phase26_scheduler.py",
    "phase26_build_preflight.py": "phase26_build_preflight.py",
    "phase26_final_frame.py": "phase26_final_frame.py",
    "phase26_project_artifacts.py": "phase26_project_artifacts.py",
    "phase26_resources.py": "phase26_resources.py",
    "phase26_job_manifest.py": "phase26_job_manifest.py",
    "phase26_run_one.sh": "run_phase26_one.sh",
    "phase26_setup_env.sh": "setup_env.sh",
    "phase26_preflight.sh": "preflight_phase26.sh",
}

PBS_WRAPPER = """#!/usr/bin/env bash
#PBS -j oe
set -uo pipefail
cd "$PHASE26_RUN_DIR"
exec bash "$PHASE26_RUNNER" "$PHASE26_JOB_ID" "$PHASE26_INPUT" \\
  "$PHASE26_INPUT_SHA" "$PHASE26_OMP_THREADS"
"""


def sha(path: Path) -> str:
    return artifacts.sha(path)


def rel(path: Path) -> str:
    return artifacts.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rewrite_project(text: str, project: str) -> str:
    lines, replaced = [], 0
    for line in text.splitlines():
        tokens = line.split()
        if tokens and tokens[0].upper() == "PROJECT":
            indent = line[: len(line) - len(line.lstrip())]
            lines.append(f"{indent}PROJECT {project}")
            replaced += 1
        else:
            lines.append(line)
    if replaced != 1:
        raise SystemExit(f"expected exactly one PROJECT line, found {replaced}")
    return "\n".join(lines) + "\n"


def build_inputs(dest: Path) -> dict:
    inputs = dest / "inputs"
    smoke_dir = inputs / "smoke_test"
    ref_dir = inputs / "force_reference"
    cand_dir = inputs / "force_convergence"
    for directory in (smoke_dir, ref_dir, cand_dir):
        directory.mkdir(parents=True, exist_ok=True)

    smoke_text = _rewrite_project(
        PHASE24_SMOKE.read_text(encoding="utf-8"), "phase26_smoke_water_dimer")
    smoke_text = smoke_text.replace("Phase 24", "Phase 26")
    smoke_path = smoke_dir / "smoke_water_dimer_energy_force.inp"
    smoke_path.write_text(smoke_text, encoding="utf-8", newline="\n")
    if base.read_input(smoke_path)["n_atoms"] != 6:
        raise SystemExit("smoke input is not 6 atoms")

    ref_text = PHASE20_FORCE250.read_text(encoding="utf-8")
    ref_text = _rewrite_project(ref_text, "phase26_upa_neutral_c1_force250")
    ref_header = (
        "# Phase 26 force250_reference: a real 250 Ry re-run on the target build.\n"
        f"# Source (read-only): {rel(PHASE20_FORCE250)} (SHA-256 "
        f"{sha(PHASE20_FORCE250)})\n"
        "# Only PROJECT changed; geometry, basis, potential, PBEsol, D3(BJ), SCF,\n"
        "# box, Poisson and the FORCES print block are byte-identical.\n")
    ref_path = ref_dir / "upa_neutral_c1_force250.inp"
    ref_path.write_text(ref_header + ref_text, encoding="utf-8", newline="\n")
    ref_summary = base.read_input(ref_path)
    if ref_summary["n_atoms"] != 46 or ref_summary["cutoff_Ry"] != 250.0:
        raise SystemExit("reference input is not 46 atoms at 250 Ry")

    cand_path = cand_dir / "upa_neutral_c1_force300.inp"
    base.build_candidate_input(300.0, cand_path, reference=ref_path)
    # build_candidate_input preserves the reference PROJECT; give the candidate
    # its own unique PROJECT (only PROJECT and MGRID CUTOFF may differ).
    cand_path.write_text(_rewrite_project(cand_path.read_text(encoding="utf-8"),
                                          "phase26_upa_neutral_c1_force300"),
                         encoding="utf-8", newline="\n")
    cand_summary = base.read_input(cand_path)
    if cand_summary["n_atoms"] != 46 or cand_summary["cutoff_Ry"] != 300.0:
        raise SystemExit("candidate input is not 46 atoms at 300 Ry")
    if cand_summary["normalised"] != ref_summary["normalised"]:
        raise SystemExit("candidate differs from the reference beyond the cutoff")
    for label, summary in (("reference", ref_summary), ("candidate", cand_summary)):
        if not summary["forces_print"]:
            raise SystemExit(f"{label} has no FORCES print block")
    for path in (smoke_path, ref_path, cand_path):
        project = artifacts.parse_project(path)
        if project == path.stem:
            raise SystemExit(f"PROJECT equals the input basename for {path.name}; "
                             "the Phase 26 split would not be exercised")
    return {"smoke": smoke_path, "reference": ref_path, "candidate": cand_path,
            "reference_summary": ref_summary, "candidate_summary": cand_summary}


def _row(dest: Path, *, job_id: str, group: str, project: str, run_dir: str,
         inp: Path, run_type: str, n_atoms: int, cutoff: float, omp: int,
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
    dest = Path(dest)
    return [
        _row(dest, job_id="smoke_water_dimer", group="smoke_test",
             project="phase26_smoke_water_dimer", run_dir="runs/smoke_water_dimer",
             inp=inputs["smoke"], run_type="ENERGY_FORCE", n_atoms=6, cutoff=300,
             omp=8, mem="4G", wall="01:00:00", prereq="NONE", evidence_kind="",
             status="READY",
             notes="6-atom preflight smoke; freezes the target build fingerprint. "
                   "PROJECT differs from the input basename.",
             source="copied from the Phase 24 smoke input; PROJECT changed",
             source_sha=sha(PHASE24_SMOKE)),
        _row(dest, job_id="force250_reference", group="force_reference",
             project="phase26_upa_neutral_c1_force250",
             run_dir="runs/force250_reference", inp=inputs["reference"],
             run_type="ENERGY_FORCE", n_atoms=46, cutoff=250, omp=8, mem="24G",
             wall="48:00:00", prereq="smoke_water_dimer",
             evidence_kind="smoke_qc", status="WAIT_SMOKE_QC",
             notes="Real 250 Ry reference re-run on the frozen target build.",
             source=f"copied from {rel(PHASE20_FORCE250)}; only PROJECT changed",
             source_sha=sha(PHASE20_FORCE250)),
        _row(dest, job_id="force300", group="force_convergence",
             project="phase26_upa_neutral_c1_force300", run_dir="runs/force300",
             inp=inputs["candidate"], run_type="ENERGY_FORCE", n_atoms=46,
             cutoff=300, omp=8, mem="24G", wall="48:00:00",
             prereq="force250_reference", evidence_kind="force_run_qc",
             status="WAIT_FORCE_QC",
             notes="300 Ry candidate; only MGRID CUTOFF differs from the re-run.",
             source="generated from the Phase 26 reference; only CUTOFF differs",
             source_sha=sha(inputs["reference"])),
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
         "description": "Four 20-step Neutral UPA optimizer candidates, registered "
                        "dynamically after the cutoff QC passes.",
         "n_jobs": 0},
        {"job_group": "optimizer_continuation", "initial_status": "WAIT_SCREEN_QC",
         "prerequisite": "optimizer_screen", "evidence_kind": "",
         "description": "Staged s1..s4 continuation: s1 needs screen_qc, s2..s4 "
                        "need the previous stage geometry_evidence (not converged).",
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
        "kind": "phase26_force_criteria_pointer",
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
    text = """# Phase 26 HPC submission bundle

**Status: prepared, not submitted.** Nothing here is a scientific result. No
remote job has been run. Later jobs are `WAIT_*` and become `READY` only after
the preceding evidence passes an independent validator.

## What changed from Phase 25

| Phase 25 defect | Phase 26 |
|---|---|
| resource line concatenated `OMP_NUM_THREADS` into the accounting SHA | one key per line, validated, atomic install |
| preflight failure did not stop CP2K (`|| true`) | `PREFLIGHT_FAILED`, exit 20, no CP2K |
| launcher RSS lost in a subshell | file-based sampling; four separate memory measures |
| PROJECT assumed equal to the input basename | one resolver; PROJECT read from the input |
| declared input WFN rejected as a stale artefact | explicit allowlist + input archive |
| screen QC had no `selected_candidate` | one `phase26_screen_qc` schema |
| promotion trusted `status == PASS` | independent validators reopen raw files |
| no 250 Ry run QC | `phase26_force_run_qc` for each side |
| fingerprint could be omitted | mandatory for every 46-atom QC |
| no dynamic job registry | `phase26_register_jobs` with prerequisites |
| verifier/submitter fingerprint paths differed | one authoritative path |

## Files

| file | meaning |
|---|---|
| `job_manifest.csv` | registry: job, group, PROJECT, run dir, input SHA, method, resources, prerequisite, evidence kind, status |
| `groups.csv` | group prerequisite / evidence-kind contract |
| `SHA256SUMS.csv` | every static file |
| `force_criteria_pointer.json` | frozen Phase 22 criteria path + SHA |
| `scripts/setup_env.sh` | CP2K binary/data/threads/scheduler identity |
| `scripts/preflight_phase26.sh` | on-node preflight wrapper |
| `scripts/phase26_build_preflight.py` | job-bound build record (fail closed) |
| `scripts/run_phase26_one.sh` | runner; allowlisted WFN, validated resources |
| `scripts/phase26_project_artifacts.py` | PROJECT/basename resolver |
| `scripts/phase26_resources.py` | strict resource parser |
| `scripts/phase26_final_frame.py` | strict single-frame extractor |
| `scripts/phase26_scheduler.py` | Slurm/PBS renderer, state classifier |
| `scripts/phase26_job_manifest.py` | atomic manifest / sums / log |
| `scripts/submit_phase26.py` | argv-only submitter, dry-run by default |
| `scripts/phase26_verify_bundle.py` | independent verifier (shipped here) |

## Mandatory order

1. `python3 scripts/phase26_verify_bundle.py --bundle .` -> `ok: true`.
2. Dry-run: `python3 scripts/submit_phase26.py --group smoke_test`.
3. Submit smoke, retrieve the run directory, then locally:
   `phase26_hpc_gate.py smoke-qc ...` -> `phase26_fingerprint.py freeze ...`
   (writes `target_build_fingerprint.json` **in this bundle**).
4. `phase26_promote.py --bundle . --job-id force250_reference --evidence qc/smoke_qc.json`.
5. Submit `force250_reference`; run `phase26_force_run_qc.py qc ...`.
6. Promote `force300` with the 250 run QC; submit; run the 300 run QC; then
   `phase26_force_compare.py compare ...` and `qc ...`.
7. Register the four screen jobs with `phase26_register_jobs.py`, submit,
   analyse, build `phase26_screen_qc`, promote `production_s1`.
8. Repeat WFN QC -> next stage. A converged stage stops the chain.

## Hard rules

* Never run two 46-atom jobs concurrently; `max_concurrent` defaults to 1.
* Never reuse a run directory or register a duplicate PROJECT.
* Never treat a login-node preflight as target evidence.
* Never compare two different target builds and attribute the difference to cutoff.
* `RSS_UNAVAILABLE` and `PROCESS_GROUP_VMHWM_SUM_UPPER_BOUND` are recorded as such.
* `PROCESS_COMPLETED` is not a scientific PASS.
* Bundle paths must not contain spaces (scheduler directive paths cannot be quoted).

## Required user input (not stored here)

HPC login host, scheduler type (Slurm/PBS), account, partition/queue,
allocation, available CPUs/memory, CP2K binary path and data directory, and an
explicit remote-compute authorisation. Do not put passwords or private keys in
this bundle.
"""
    (dest / "README.md").write_text(text, encoding="utf-8", newline="\n")


def write_sums(dest: Path) -> None:
    manifest.update_sums(Path(dest))


def write_fingerprint_template(dest: Path) -> None:
    from phase26_fingerprint import template
    payload = template()
    (Path(dest) / "target_build_fingerprint.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    pointer = {
        "kind": "phase26_fingerprint_pointer",
        "phase": PHASE,
        "authoritative_path": (Path(dest) / "target_build_fingerprint.json")
        .relative_to(ROOT).as_posix() if Path(dest).resolve().is_relative_to(ROOT)
        else str(Path(dest) / "target_build_fingerprint.json"),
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
        for forbidden in ("runs", "jobs", "preflight.json", "promotion_log.jsonl"):
            if (dest / forbidden).exists():
                raise SystemExit(f"refusing to rebuild: {dest / forbidden} exists")
        fingerprint = dest / "target_build_fingerprint.json"
        if fingerprint.exists():
            try:
                status = evidence_json.load(
                    fingerprint, label="fingerprint").get("status")
            except (ValueError, OSError):
                status = None
            if status != "PENDING_TARGET_BUILD":
                raise SystemExit("refusing to rebuild a bundle whose fingerprint "
                                 "is not PENDING_TARGET_BUILD")
        archive = (ROOT / ".tmp" / f"清理归档_{utc_now()[:10]}" / "00_项目管理"
                   / f"Phase26_HPC_submission_bundle_rebuild_"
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
    write_sums(dest)
    verification = verify.verify(dest)
    if not verification["ok"]:
        raise SystemExit("bundle verification failed: "
                         + json.dumps(verification["problems"], indent=2))
    write_fingerprint_template(dest)
    (ROOT / "00_项目管理/Phase26_bundle_verification.json").write_text(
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
