#!/usr/bin/env python
"""Phase 26 dynamic job registration.

Phase 25 shipped exactly three jobs; the screen and continuation groups had
``n_jobs = 0`` and no way to add a job later without hand-editing CSV.

Phase 26 adds a single registration entry point.  A new input may only be
registered when:

* its group is declared in ``groups.csv`` and the evidence kind matches;
* the input lies inside the bundle, has a unique PROJECT and a unique run dir;
* the same input SHA is not re-used by an incompatible job;
* the declared prerequisite job exists (it does not have to be COMPLETED yet;
  the row is then ``WAIT_*``);
* every derived field (atoms, cutoff, charge, multiplicity, run type, PROJECT)
  is read from the real input, never from the caller.

Registration is atomic and append-only, and it re-runs the structural validator.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import phase23_force_compare as base
import phase26_job_manifest as manifest
import phase26_project_artifacts as artifacts
import phase26_scheduler as sched
import phase28_evidence as evidence_json

ROOT = Path(__file__).resolve().parents[2]
PHASE = 26
EVIDENCE_KINDS = ("smoke_qc", "force_run_qc", "cutoff_force_qc", "screen_qc",
                  "wfn_restart_qc", "geometry_evidence", "c16_scan_qc")
GROUPS = {
    "smoke_test": ("NONE", ("",)),
    "force_reference": ("smoke_test", ("smoke_qc",)),
    "force_convergence": ("force_reference", ("force_run_qc",)),
    "optimizer_screen": ("force_convergence", ("cutoff_force_qc",)),
    "optimizer_continuation": ("optimizer_screen",
                               ("screen_qc", "geometry_evidence")),
    "improper_C16": ("optimizer_continuation", ("geometry_evidence",)),
}


class RegisterError(Exception):
    pass


def _group_status(group: str) -> str:
    return {"smoke_test": "READY", "force_reference": "WAIT_SMOKE_QC",
            "force_convergence": "WAIT_FORCE_QC",
            "optimizer_screen": "WAIT_FORCE_QC",
            "optimizer_continuation": "WAIT_SCREEN_QC",
            "improper_C16": "WAIT_GEOMETRY"}.get(group, "WAIT_RUN")


def register_input(bundle: Path, spec: dict) -> dict:
    bundle = Path(bundle).resolve()
    rows = manifest.load(bundle)
    groups = {g.get("job_group"): g for g in manifest.describe_groups(bundle)}
    job_id = (spec.get("job_id") or "").strip()
    group = (spec.get("job_group") or "").strip()
    if not job_id:
        raise RegisterError("job_id is required")
    if not sched.JOB_ID_RE.match(job_id):
        raise RegisterError(f"job id is invalid: {job_id!r}")
    if not sched.GROUP_RE.match(group):
        raise RegisterError(f"job group is invalid: {group!r}")
    if group not in GROUPS and group not in groups:
        raise RegisterError(f"unknown job group {group!r}")
    expected_group = GROUPS.get(group, (None, (spec.get("evidence_kind", ""),)))
    allowed_kinds = set(expected_group[1])
    if group in groups and groups[group].get("evidence_kind"):
        allowed_kinds = {groups[group]["evidence_kind"]}
    evidence_kind = (spec.get("evidence_kind") or
                     (sorted(allowed_kinds)[0] if allowed_kinds else "")).strip()
    if evidence_kind not in EVIDENCE_KINDS:
        raise RegisterError(f"evidence kind {evidence_kind!r} is not allowed")
    if allowed_kinds and evidence_kind not in allowed_kinds:
        raise RegisterError(f"group {group} expects one of {sorted(allowed_kinds)}, "
                            f"got {evidence_kind}")
    if manifest.find(rows, job_id):
        raise RegisterError(f"job {job_id} is already registered")

    try:
        input_path = manifest.safe_relative(bundle, spec["input"])
        run_dir = manifest.safe_relative(bundle, spec["run_dir"])
    except (KeyError, ValueError) as exc:
        raise RegisterError(str(exc))
    if not input_path.exists():
        raise RegisterError(f"input missing: {input_path}")
    if input_path.suffix != ".inp":
        raise RegisterError("input must be a .inp file")
    summary = base.read_input(input_path)
    project = artifacts.parse_project(input_path)
    if spec.get("project") and spec["project"] != project:
        raise RegisterError(f"PROJECT mismatch: {spec['project']}!={project}")
    for row in rows:
        if row.get("project") == project:
            raise RegisterError(f"duplicate PROJECT:{project}")
        if Path(row.get("run_dir", "")).as_posix() == run_dir.relative_to(
                bundle).as_posix():
            raise RegisterError(f"run_dir already registered: {row['run_dir']}")
        if row.get("input_sha256") == summary["sha256"] and \
                row.get("project") != project:
            raise RegisterError("the same input SHA is registered under another "
                                f"PROJECT:{row['project']}")

    prerequisite = (spec.get("prerequisite") or "NONE").strip()
    if prerequisite in ("", "NONE"):
        prerequisite = expected_group[0] or "NONE"
    for token in [p.strip() for p in prerequisite.split(",") if p.strip()]:
        if token != "NONE" and manifest.find(rows, token) is None:
            raise RegisterError(f"prerequisite not registered: {token}")
    prereq_rows = [manifest.find(rows, token.strip())
                   for token in prerequisite.split(",") if token.strip() != "NONE"]
    satisfied = bool(prereq_rows) and all(
        row.get("status") == "COMPLETED" for row in prereq_rows)
    status = "READY" if (prerequisite == "NONE" or satisfied) \
        else _group_status(group)

    omp = int(spec.get("omp_threads") or 1)
    if omp <= 0:
        raise RegisterError("omp_threads must be positive")
    mem = (spec.get("mem_request") or "24G").strip()
    wall = (spec.get("max_walltime") or "48:00:00").strip()
    if not (mem.endswith("G") or mem.endswith("M")) or not mem[:-1].isdigit():
        raise RegisterError(f"invalid mem_request {mem!r}")
    import re
    if not re.match(r"^\d{1,3}:\d{2}:\d{2}$", wall):
        raise RegisterError(f"invalid max_walltime {wall!r}")

    source_job = (spec.get("source_job") or "").strip()
    if source_job and manifest.find(rows, source_job) is None:
        raise RegisterError(f"source job not registered: {source_job}")
    source_evidence = spec.get("source_evidence") or ""
    source_geometry = spec.get("source_geometry") or ""
    source_wfn = spec.get("source_wfn") or ""
    input_wfn = spec.get("input_wfn") or ""
    input_wfn_sha = ""
    if input_wfn:
        wfn_path = manifest.safe_relative(bundle, input_wfn)
        if not wfn_path.exists():
            raise RegisterError(f"declared input WFN missing: {wfn_path}")
        if wfn_path.name != f"{project}-RESTART.wfn":
            raise RegisterError(f"declared input WFN must be named "
                                f"{project}-RESTART.wfn, got {wfn_path.name}")
        input_wfn_sha = manifest.sha256_file(wfn_path)
        if spec.get("input_wfn_sha256") and \
                spec["input_wfn_sha256"] != input_wfn_sha:
            raise RegisterError("declared input WFN SHA mismatch")

    row = {
        "job_id": job_id, "job_group": group, "job_name": input_path.stem,
        "project": project, "run_dir": run_dir.relative_to(bundle).as_posix(),
        "input": input_path.relative_to(bundle).as_posix(),
        "input_sha256": summary["sha256"], "bytes": input_path.stat().st_size,
        "source": (spec.get("source") or "registered input").strip(),
        "source_sha256": summary["sha256"],
        "run_type": summary.get("run_type") or "",
        "n_atoms": summary["n_atoms"],
        "cutoff_Ry": f"{summary['cutoff_Ry']:g}" if summary["cutoff_Ry"] else "",
        "rel_cutoff_Ry": summary.get("rel_cutoff_Ry") or "",
        "box_A": spec.get("box_A") or (30 if summary["n_atoms"] == 46 else 20),
        "psolver": summary.get("psolver") or "",
        "charge": summary["charge"], "multiplicity": summary["multiplicity"],
        "omp_threads": omp, "mem_request": mem, "max_walltime": wall,
        "prerequisite": prerequisite, "evidence_kind": evidence_kind,
        "status": status, "notes": (spec.get("notes") or "").strip(),
        "source_job": source_job,
        "source_evidence_sha256": (manifest.sha256_file(manifest.safe_relative(
            bundle, source_evidence)) if source_evidence else ""),
        "source_geometry_sha256": (manifest.sha256_file(manifest.safe_relative(
            bundle, source_geometry)) if source_geometry else ""),
        "source_wfn_sha256": (manifest.sha256_file(manifest.safe_relative(
            bundle, source_wfn)) if source_wfn else ""),
        "input_wfn": input_wfn, "input_wfn_sha256": input_wfn_sha,
    }
    rows.append(row)
    problems = manifest.validate_rows(bundle, rows)
    if problems:
        raise RegisterError("registration would invalidate the manifest: "
                            + "; ".join(problems))
    manifest.save(bundle, rows)
    manifest.update_sums(bundle)
    manifest.append_log(bundle, {
        "utc": manifest.utc_now(), "phase": PHASE, "event": "register",
        "job_id": job_id, "job_group": group, "project": project,
        "status": status, "input_sha256": row["input_sha256"],
        "input_wfn_sha256": input_wfn_sha, "evidence_kind": evidence_kind,
    }, name="registered_jobs.jsonl")
    return {"job_id": job_id, "status": status, "project": project,
            "input_sha256": row["input_sha256"], "n_jobs": len(rows)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bundle", required=True)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--spec", help="JSON file with one job specification")
    group.add_argument("--spec-json", help="inline JSON job specification")
    args = ap.parse_args(argv)
    try:
        spec = (evidence_json.load(Path(args.spec), label="job_spec")
                if args.spec
                else evidence_json.loads_text(args.spec_json,
                                              label="job_spec"))
        info = register_input(Path(args.bundle), spec)
    except (RegisterError, ValueError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=True))
        return 1
    print(json.dumps({"ok": True, **info}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
