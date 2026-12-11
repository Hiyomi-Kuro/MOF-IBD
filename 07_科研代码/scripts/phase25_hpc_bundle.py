#!/usr/bin/env python
"""Build the Phase 25 HPC submission bundle (never overwrites Phase 22-24).

The bundle is self-contained: manifest, groups, inputs, setup, on-node
preflight collector, runner, single-frame extractor, scheduler renderer,
submitter and independent verifier.  The verifier is copied **into** the bundle,
which is what makes ``--submit`` executable on the cluster.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase23_force_compare as base
import phase25_fingerprint as fp
import phase25_verify_bundle as verify
import phase24_upa_geometry as p24geo

ROOT = Path(__file__).resolve().parents[2]
PHASE = 25
DEST = ROOT / "00_项目管理/Phase25_HPC_submission_bundle"
FORCE_CRITERIA = ROOT / "00_项目管理/Phase22_force_criteria.json"
PHASE20_FORCE250 = (ROOT / "03_UPA分子研究/Phase20_UPA_QM/forces/"
                    "upa_neutral_c1_force250.inp")
PHASE24_SMOKE = (ROOT / "00_项目管理/Phase24_HPC_submission_bundle/inputs/"
                 "smoke_test/smoke_water_dimer_energy_force.inp")
SCRIPTS = ROOT / "07_科研代码/scripts"
FINGERPRINT_OUT = ROOT / "00_项目管理/Phase25_target_build_fingerprint.json"

COPY_MAP = {
    "phase25_hpc_submit.py": "submit_phase25.py",
    "phase25_verify_bundle.py": "phase25_verify_bundle.py",
    "phase25_scheduler.py": "phase25_scheduler.py",
    "phase25_build_preflight.py": "phase25_build_preflight.py",
    "phase25_final_frame.py": "phase25_final_frame.py",
    "phase25_run_one.sh": "run_phase25_one.sh",
    "phase25_setup_env.sh": "setup_env.sh",
    "phase25_preflight.sh": "preflight_phase25.sh",
}

PBS_WRAPPER = """#!/usr/bin/env bash
#PBS -j oe
set -uo pipefail
cd "$PHASE25_RUN_DIR"
exec bash "$PHASE25_RUNNER" "$PHASE25_JOB_ID" "$PHASE25_INPUT" \\
  "$PHASE25_INPUT_SHA" "$PHASE25_OMP_THREADS"
"""


def sha(path: Path) -> str:
    return p24geo.sha(path)


def rel(path: Path) -> str:
    return p24geo.rel(path)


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

    smoke_src = PHASE24_SMOKE.read_text(encoding="utf-8")
    smoke_text = _rewrite_project(smoke_src, "phase25_smoke_water_dimer")
    smoke_text = smoke_text.replace("Phase 24", "Phase 25")
    smoke_path = smoke_dir / "smoke_water_dimer_energy_force.inp"
    smoke_path.write_text(smoke_text, encoding="utf-8", newline="\n")
    if base.read_input(smoke_path)["n_atoms"] != 6:
        raise SystemExit("smoke input is not 6 atoms")

    ref_text = PHASE20_FORCE250.read_text(encoding="utf-8")
    ref_text = _rewrite_project(ref_text, "phase25_upa_neutral_c1_force250")
    ref_header = (
        "# Phase 25 force250_reference: a real 250 Ry re-run on the target build.\n"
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
    cand_summary = base.read_input(cand_path)
    if cand_summary["n_atoms"] != 46 or cand_summary["cutoff_Ry"] != 300.0:
        raise SystemExit("candidate input is not 46 atoms at 300 Ry")
    if cand_summary["normalised"] != ref_summary["normalised"]:
        raise SystemExit("candidate differs from the reference beyond the cutoff")
    for label, summary in (("reference", ref_summary), ("candidate", cand_summary)):
        if not summary["forces_print"]:
            raise SystemExit(f"{label} has no FORCES print block")
    return {"smoke": smoke_path, "reference": ref_path, "candidate": cand_path,
            "reference_summary": ref_summary, "candidate_summary": cand_summary}


def manifest_rows(inputs: dict, dest: Path) -> list:
    dest = Path(dest)

    def row(job_id, group, project, run_dir, inp, run_type, n_atoms, cutoff,
            omp, mem, wall, prereq, status, notes, source):
        return {
            "job_id": job_id, "job_group": group, "job_name": inp.stem,
            "project": project, "run_dir": run_dir,
            "input": inp.relative_to(dest).as_posix(), "source": source,
            "source_sha256": sha(inp), "input_sha256": sha(inp),
            "bytes": inp.stat().st_size, "run_type": run_type,
            "n_atoms": n_atoms, "cutoff_Ry": f"{cutoff:g}",
            "rel_cutoff_Ry": 80, "box_A": 30 if n_atoms == 46 else 20,
            "psolver": "ANALYTIC", "charge": 0, "multiplicity": 1,
            "omp_threads": omp, "mem_request": mem, "max_walltime": wall,
            "prerequisite": prereq, "status": status, "notes": notes,
        }
    return [
        row("smoke_water_dimer", "smoke_test", "phase25_smoke_water_dimer",
            "runs/smoke_water_dimer", inputs["smoke"], "ENERGY_FORCE", 6, 300,
            8, "4G", "01:00:00", "NONE", "READY",
            "6-atom preflight smoke; freezes the target build fingerprint.",
            "copied from the Phase 24 smoke input; PROJECT changed"),
        row("force250_reference", "force_reference",
            "phase25_upa_neutral_c1_force250", "runs/force250_reference",
            inputs["reference"], "ENERGY_FORCE", 46, 250, 8, "24G",
            "48:00:00", "smoke_test", "WAIT_SMOKE_QC",
            "Real 250 Ry reference re-run on the frozen target build.",
            f"copied from {rel(PHASE20_FORCE250)}; only PROJECT changed"),
        row("force300", "force_convergence", "phase25_upa_neutral_c1_force300",
            "runs/force300", inputs["candidate"], "ENERGY_FORCE", 46, 300, 8,
            "24G", "48:00:00", "force250_reference", "WAIT_FORCE_QC",
            "300 Ry candidate; only the MGRID cutoff differs from the re-run.",
            "generated from the Phase 25 reference; only MGRID CUTOFF differs"),
    ]


def write_manifest(dest: Path, rows: list) -> None:
    with (dest / "job_manifest.csv").open("w", encoding="utf-8-sig",
                                          newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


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
         "prerequisite": "force_reference", "evidence_kind": "cutoff_force_qc",
         "description": "46-atom 300 Ry candidate; only the cutoff changes.",
         "n_jobs": 1},
        {"job_group": "optimizer_screen", "initial_status": "WAIT_FORCE_QC",
         "prerequisite": "force_reference", "evidence_kind": "cutoff_force_qc",
         "description": "Four 20-step Neutral UPA optimizer candidates.",
         "n_jobs": 0},
        {"job_group": "optimizer_continuation", "initial_status": "WAIT_SCREEN_QC",
         "prerequisite": "optimizer_screen", "evidence_kind": "screen_qc",
         "description": "Staged s1..s4 continuation from the selected job.",
         "n_jobs": 0},
        {"job_group": "improper_C16", "initial_status": "WAIT_GEOMETRY",
         "prerequisite": "converged_upa_geometry",
         "evidence_kind": "geometry_evidence",
         "description": "C16 scan on a converged single-frame geometry.",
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
        "kind": "phase25_force_criteria_pointer",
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
    text = """# Phase 25 HPC submission bundle

**Status: prepared, not submitted.** Nothing here is a scientific result. No
remote job has been run. `force250_reference` and `force300` are `WAIT_*` by
design and become `READY` only after the preceding QC passes.

## What changed from Phase 24

| Phase 24 defect | Phase 25 |
|---|---|
| submitter imported a verifier missing from the bundle | `scripts/phase25_verify_bundle.py` is shipped inside the bundle |
| relative `--chdir`, no run directory | absolute paths; run dir created before render |
| PBS script never `cd`-ed to the run dir | absolute `cd`, `-d`, scalar-only `-v` |
| login-node hostname compared with compute-node hostname | job-bound preflight + frozen build fingerprint |
| no 250 Ry reference job | `force250_reference` is a first-class manifest job |
| CSV used the historical reference | CSV uses the re-run reference and is cross-checked |
| one `wfn_sha256` for input and output | separate `input_wfn_*` / `output_wfn_*` |
| trajectory SHA written as `final_xyz_sha256` | independent last-frame extraction |
| PBS `C` counted as active | completed states are never active |

## Files

| file | meaning |
|---|---|
| `job_manifest.csv` | registry: job, group, project, run dir, input SHA, method, resources, status |
| `groups.csv` | group status/prerequisite/evidence |
| `SHA256SUMS.csv` | every static file |
| `force_criteria_pointer.json` | frozen Phase 22 criteria path + SHA |
| `scripts/setup_env.sh` | CP2K binary/data/threads/mode |
| `scripts/preflight_phase25.sh` | on-node preflight wrapper |
| `scripts/phase25_build_preflight.py` | job-bound build record |
| `scripts/run_phase25_one.sh` | runner; archives input WFN, extracts final frame |
| `scripts/phase25_final_frame.py` | strict single-frame extractor |
| `scripts/phase25_scheduler.py` | absolute-path Slurm/PBS renderer |
| `scripts/submit_phase25.py` | argv-only submitter, dry-run by default |
| `scripts/phase25_verify_bundle.py` | independent verifier (shipped here) |

## Mandatory order

1. `python3 scripts/phase25_verify_bundle.py --bundle .` -> `ok: true`.
2. Inspect: `python3 scripts/submit_phase25.py --group smoke_test`.
3. Submit: `python3 scripts/submit_phase25.py --group smoke_test --submit`.
4. Retrieve the run directory, then locally:
   `phase25_hpc_gate.py smoke-qc ...` and `freeze-fingerprint ...`.
5. Promote `force250_reference` with the smoke QC evidence; submit it; run
   `phase25_hpc_gate.py force-qc` using a 250/250 self-check or the reference
   validation, then promote `force300`.
6. Submit `force300`; compare with `phase25_force_compare.py compare
   --reference-rerun ... --candidate ... --fingerprint ... --detail ...`.
7. `phase25_force_compare.py qc` must PASS before any screen input is built.

## Hard rules

* Never run two 46-atom jobs concurrently; `max_concurrent` defaults to 1.
* Never reuse a run directory; project-prefixed artefacts block a restart.
* Never treat a login-node preflight as target evidence.
* Never compare two different target builds and attribute the difference to cutoff.
* `RSS_UNAVAILABLE` and `PROCESS_GROUP_VMHWM_SUM_UPPER_BOUND` are recorded as such.
* `PROCESS_COMPLETED` is not a scientific PASS.

## Required user input (not stored here)

HPC login host, scheduler type (Slurm/PBS), account, partition/queue,
allocation, available CPUs/memory, CP2K binary path and data directory, and an
explicit remote-compute authorisation. Do not put passwords or private keys in
this bundle.
"""
    (dest / "README.md").write_text(text, encoding="utf-8", newline="\n")


def write_sums(dest: Path) -> None:
    dest = Path(dest)
    rows = []
    for path in sorted(dest.rglob("*")):
        if not path.is_file() or path.name == "SHA256SUMS.csv":
            continue
        relpath = path.relative_to(dest).as_posix()
        if relpath.startswith(("runs/", "jobs/", "qc/")):
            continue
        if relpath in ("preflight.json", "target_build_fingerprint.json",
                       "promotion_log.jsonl", "submitted.jsonl"):
            continue
        rows.append({"relative_path": relpath, "sha256": sha(path),
                     "bytes": path.stat().st_size})
    with (dest / "SHA256SUMS.csv").open("w", encoding="utf-8-sig",
                                        newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["relative_path", "sha256", "bytes"])
        writer.writeheader()
        writer.writerows(rows)


def write_fingerprint_template(dest: Path) -> None:
    payload = {
        "kind": "phase25_target_build_fingerprint",
        "phase": PHASE,
        "schema_version": "phase25-fingerprint-v1",
        "generated_utc": utc_now(),
        "status": "PENDING_TARGET_BUILD",
        "problems": ["NO_TARGET_CLUSTER_HPC_AVAILABLE"],
        "target": {},
        "smoke_qc_sha256": "",
        "local_reference": {
            "note": ("The local machine has no CP2K binary on PATH and no target "
                     "allocation. The target fingerprint must be frozen from a real "
                     "on-node smoke job; the local build is never required to match."),
            "cp2k_binary_found": False,
        },
        "note": ("Hostnames are excluded. Freeze this file only from "
                 "phase25_hpc_gate.py freeze-fingerprint on a PASS smoke run."),
    }
    payload_path = FINGERPRINT_OUT
    payload_path.parent.mkdir(parents=True, exist_ok=True)
    payload_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                            encoding="utf-8")


def build(dest: Path = DEST) -> dict:
    dest = Path(dest)
    if dest.exists():
        # Static rebuild is allowed only when no runtime artefacts exist.
        for forbidden in ("runs", "jobs", "preflight.json",
                          "target_build_fingerprint.json", "promotion_log.jsonl"):
            if (dest / forbidden).exists():
                raise SystemExit(f"refusing to rebuild: {dest / forbidden} exists")
        archive = (ROOT / ".tmp" / f"清理归档_{utc_now()[:10]}"
                   / "00_项目管理" / f"Phase25_HPC_submission_bundle_rebuild_"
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
    return {"bundle": str(dest), "verification": verification,
            "n_jobs": len(rows),
            "manifest_sha256": verification["manifest_sha256"]}


# --------------------------------------------------------------------------
# promotion (atomic manifest rewrite, append-only log)
# --------------------------------------------------------------------------
def _read_rows(dest: Path) -> list:
    with (Path(dest) / "job_manifest.csv").open(encoding="utf-8-sig",
                                               newline="") as fh:
        return list(csv.DictReader(fh))


def _write_rows(dest: Path, rows: list) -> None:
    path = Path(dest) / "job_manifest.csv"
    tmp = path.with_suffix(".csv.tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    os.replace(tmp, path)


def promote(job_id: str, evidence: Path, *, dest: Path = DEST,
            expected_kind: str | None = None) -> dict:
    dest = Path(dest)
    evidence = Path(evidence)
    if not evidence.exists():
        raise SystemExit(f"evidence missing: {evidence}")
    data = json.loads(evidence.read_text(encoding="utf-8"))
    if data.get("status") != "PASS":
        raise SystemExit(f"evidence status {data.get('status')!r} is not PASS")
    if expected_kind and data.get("kind") != expected_kind:
        raise SystemExit(f"evidence kind {data.get('kind')!r} != {expected_kind}")
    rows = _read_rows(dest)
    target = None
    for row in rows:
        if row["job_id"] == job_id:
            target = row
            break
    if target is None:
        raise SystemExit(f"unknown job {job_id}")
    if target["status"] == "READY":
        return {"job_id": job_id, "status": "READY", "changed": False}
    if target["status"] == "HELD":
        raise SystemExit(f"{job_id} is HELD")
    target["status"] = "READY"
    _write_rows(dest, rows)
    record = {"utc": utc_now(), "phase": PHASE, "job_id": job_id,
              "job_group": target["job_group"], "previous_status": "WAIT",
              "status": "READY", "evidence": rel(evidence),
              "evidence_sha256": sha(evidence),
              "evidence_kind": data.get("kind")}
    with (dest / "promotion_log.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    # Keep the static sums consistent after a manifest edit.
    write_sums(dest)
    return {"job_id": job_id, "status": "READY", "changed": True,
            "evidence_sha256": record["evidence_sha256"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("build")
    p.add_argument("--dest", default=str(DEST))
    p = sub.add_parser("promote")
    p.add_argument("--job-id", required=True)
    p.add_argument("--evidence", required=True)
    p.add_argument("--expected-kind", default=None)
    p.add_argument("--dest", default=str(DEST))
    args = ap.parse_args(argv)
    if args.cmd == "build":
        info = build(Path(args.dest))
        print(json.dumps({"bundle": info["bundle"],
                          "n_jobs": info["n_jobs"],
                          "manifest_sha256": info["manifest_sha256"],
                          "verify": "PASS"}, indent=2))
        return 0
    info = promote(args.job_id, ROOT / args.evidence, dest=ROOT / args.dest,
                   expected_kind=args.expected_kind)
    print(json.dumps(info, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
