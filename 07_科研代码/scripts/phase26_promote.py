#!/usr/bin/env python
"""Phase 26 evidence promotion: a real validator, not a ``status`` string.

Phase 25 promoted a job when the evidence JSON said ``PASS``.  A hand-written
file, another job's evidence, a stale fingerprint or a missing prerequisite all
passed.

Phase 26 promotion:

1. loads the manifest and refuses an unknown job/group;
2. requires a waiting status (``READY`` is idempotent, nothing is rewritten);
3. requires every prerequisite row to exist;
4. requires the evidence kind declared by the row;
5. calls the **independent validator** for that kind, which reopens the raw
   input/output/resources/exit code and recomputes every SHA and criterion;
6. binds the evidence to the prerequisite job id (and to the next PROJECT for a
   WFN QC);
7. requires a FROZEN build fingerprint for every kind except ``smoke_qc``;
8. performs one atomic manifest write, regenerates ``SHA256SUMS.csv`` and
   appends one log record per changed row with the previous status, the evidence
   kind/SHA, the validator version and the UTC time.

A failure writes nothing.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import phase26_force_compare as force_compare
import phase26_force_run_qc as force_run
import phase26_fingerprint as fp
import phase26_hpc_gate as gate
import phase26_job_manifest as manifest
import phase26_screen_qc as screen_qc
import phase26_upa_geometry as geometry
import phase26_wfn_restart_qc as wfn_qc
import phase28_evidence as evidence_json

ROOT = Path(__file__).resolve().parents[2]
PHASE = 26
VALIDATOR_VERSION = "phase26-promote-v1"
FINGERPRINT_REQUIRED_KINDS = ("force_run_qc", "cutoff_force_qc", "screen_qc",
                              "wfn_restart_qc", "geometry_evidence")
KIND_VALIDATORS = {
    "smoke_qc": "phase26_hpc_gate.validate",
    "force_run_qc": "phase26_force_run_qc.validate",
    "cutoff_force_qc": "phase26_force_compare.validate_qc",
    "screen_qc": "phase26_screen_qc.validate",
    "wfn_restart_qc": "phase26_wfn_restart_qc.validate",
    "geometry_evidence": "phase26_upa_geometry.validate",
}
KIND_ALIASES = {
    "phase26_smoke_qc": "smoke_qc",
    "phase26_force_run_qc": "force_run_qc",
    "phase26_force_comparison": "cutoff_force_qc",
    "phase26_screen_qc": "screen_qc",
    "phase26_wfn_restart_qc": "wfn_restart_qc",
    "phase26_geometry_evidence": "geometry_evidence",
    "smoke_qc": "smoke_qc",
    "force_run_qc": "force_run_qc",
    "cutoff_force_qc": "cutoff_force_qc",
    "screen_qc": "screen_qc",
    "wfn_restart_qc": "wfn_restart_qc",
    "geometry_evidence": "geometry_evidence",
}


class PromotionError(Exception):
    pass


def sha(path: Path) -> str:
    return manifest.sha256_file(path)


def _prereqs(row: dict) -> list:
    return [token.strip() for token in (row.get("prerequisite") or "").split(",")
            if token.strip() and token.strip() != "NONE"]


def _evidence_kind(evidence: dict) -> str:
    raw = evidence.get("kind", "")
    return KIND_ALIASES.get(raw, raw)


def _require_fingerprint(kind: str, fingerprint_path: Path | None):
    if kind in FINGERPRINT_REQUIRED_KINDS:
        if fingerprint_path is None:
            raise PromotionError("a FROZEN target build fingerprint is required")
        return fp.load(Path(fingerprint_path))
    return None


def _validate_evidence(kind: str, path: Path, *, row: dict,
                       prereq_rows: list, fingerprint_path: Path | None,
                       rows: list) -> dict:
    if kind == "smoke_qc":
        verdict = gate.validate(path)
        payload = verdict.get("payload") or evidence_json.load(
            path, label="smoke_qc")
        job = payload.get("job_id", "")
        expected = {r["job_id"] for r in prereq_rows}
        if not expected or job not in expected:
            raise PromotionError(f"smoke evidence belongs to {job!r}, not {expected}")
        return {"ok": verdict["ok"], "reasons": verdict["reasons"],
                "job_ids": [job], "payload": payload}
    if kind == "force_run_qc":
        if len(prereq_rows) != 1:
            raise PromotionError("force_run_qc needs exactly one prerequisite")
        prereq = prereq_rows[0]
        cutoff = float(prereq.get("cutoff_Ry") or 0)
        verdict = force_run.validate(path, fingerprint_path=Path(fingerprint_path),
                                     expected_cutoff=cutoff,
                                     manifest_input_sha=prereq["input_sha256"])
        payload = verdict.get("payload") or {}
        if payload.get("job_id") != prereq["job_id"]:
            raise PromotionError("force run QC belongs to another job")
        return {"ok": verdict["ok"], "reasons": verdict["reasons"],
                "job_ids": [prereq["job_id"]], "payload": payload}
    if kind == "cutoff_force_qc":
        if len(prereq_rows) != 1:
            raise PromotionError("cutoff_force_qc needs exactly one prerequisite")
        prereq = prereq_rows[0]
        reference = next((r for r in rows
                          if r.get("job_group") == "force_reference"), None)
        if reference is None:
            raise PromotionError("force_reference job is not registered")
        cutoff = float(prereq.get("cutoff_Ry") or 0)
        verdict = force_compare.validate_qc(
            path, fingerprint_path=Path(fingerprint_path),
            expected_cutoff=cutoff, manifest_input_sha=prereq["input_sha256"],
            manifest_reference_sha=reference["input_sha256"])
        data = evidence_json.load(path, label="cutoff_force_qc")
        recorded_ref = (data.get("force_reference") or {}).get("input", {}).get("path")
        if recorded_ref and Path(recorded_ref).as_posix() != \
                Path(reference["input"]).as_posix():
            raise PromotionError("cutoff evidence does not name the registered "
                                 "reference input")
        return {"ok": verdict["ok"], "reasons": verdict["reasons"],
                "job_ids": [reference["job_id"], prereq["job_id"]],
                "payload": data,
                "evaluation": data.get("evaluation") or {}}
    if kind == "screen_qc":
        verdict = screen_qc.validate(path, fingerprint_path=Path(fingerprint_path))
        data = verdict.get("payload") or {}
        selected = data.get("selected_candidate") or {}
        if not verdict["ok"]:
            return {"ok": False, "reasons": verdict["reasons"],
                    "job_ids": [], "payload": data}
        if data.get("status") != "PASS":
            raise PromotionError("screen QC is not a PASS")
        job = selected.get("job_id", "")
        candidates = {r["job_id"] for r in rows
                      if r.get("job_group") == "optimizer_screen"}
        if job not in candidates:
            raise PromotionError("screen QC selected a job that is not registered")
        return {"ok": True, "reasons": [], "job_ids": sorted(candidates),
                "payload": data, "selected_job_id": job}
    if kind == "wfn_restart_qc":
        if len(prereq_rows) != 1:
            raise PromotionError("wfn_restart_qc needs exactly one prerequisite")
        verdict = wfn_qc.validate(path, fingerprint_path=Path(fingerprint_path))
        payload = verdict.get("payload") or {}
        if payload.get("stage_job_id") != prereq_rows[0]["job_id"]:
            raise PromotionError("WFN QC belongs to another stage")
        if payload.get("next_project") != row.get("project"):
            raise PromotionError("WFN QC was copied for a different PROJECT")
        return {"ok": verdict["ok"], "reasons": verdict["reasons"],
                "job_ids": [prereq_rows[0]["job_id"]], "payload": payload}
    if kind == "geometry_evidence":
        if len(prereq_rows) != 1:
            raise PromotionError("geometry_evidence needs exactly one prerequisite")
        prereq = prereq_rows[0]
        cutoff = float(prereq.get("cutoff_Ry") or 0) or None
        verdict = geometry.validate(path, fingerprint_path=Path(fingerprint_path),
                                    expected_cutoff=cutoff)
        payload = evidence_json.load(path, label="geometry_evidence")
        if payload.get("job_id") != prereq["job_id"]:
            raise PromotionError("geometry evidence belongs to another job")
        return {"ok": verdict["ok"], "reasons": verdict["reasons"],
                "job_ids": [prereq["job_id"]], "payload": payload,
                "converged": verdict.get("converged")}
    raise PromotionError(f"no independent validator for evidence kind {kind!r}")


def promote(bundle: Path, *, job_id: str | None = None, group: str | None = None,
            evidence: Path, expected_kind: str | None = None,
            fingerprint_path: Path | None = None) -> dict:
    bundle = Path(bundle).resolve()
    evidence = Path(evidence)
    if not evidence.exists():
        raise PromotionError(f"evidence missing: {evidence}")
    if bool(job_id) == bool(group):
        raise PromotionError("pass exactly one of job_id or group")
    rows = manifest.load(bundle)
    if group:
        targets = [r for r in rows if r.get("job_group") == group]
        if not targets:
            raise PromotionError(f"no jobs in group {group!r}")
    else:
        target = manifest.find(rows, job_id)
        if target is None:
            raise PromotionError(f"unknown job {job_id!r}")
        targets = [target]
    data = evidence_json.load(evidence, label="promotion_evidence")
    kind = _evidence_kind(data)
    if expected_kind and kind != expected_kind:
        raise PromotionError(f"evidence kind {kind!r} != expected {expected_kind!r}")
    if kind not in KIND_VALIDATORS:
        raise PromotionError(f"unknown evidence kind {kind!r}")
    for row in targets:
        if row.get("evidence_kind") and row["evidence_kind"] != kind:
            raise PromotionError(f"{row['job_id']} expects "
                                 f"{row['evidence_kind']!r}, got {kind!r}")

    changed = [row for row in targets if row.get("status") != "READY"]
    for row in changed:
        if row.get("status") not in manifest.WAIT_STATUSES + ("HELD",):
            raise PromotionError(f"{row['job_id']} status "
                                 f"{row.get('status')!r} cannot be promoted")
        if row.get("status") == "HELD":
            raise PromotionError(f"{row['job_id']} is HELD")
    if not changed:
        return {"changed": [], "status": "READY", "kind": kind,
                "evidence_sha256": sha(evidence), "idempotent": True}

    fingerprint = _require_fingerprint(kind, fingerprint_path)
    prereq_cache, to_complete = {}, {}
    for row in changed:
        prereqs = _prereqs(row)
        if not prereqs:
            raise PromotionError(f"{row['job_id']} has no prerequisite")
        prereq_rows = []
        for prereq_id in prereqs:
            prereq = manifest.find(rows, prereq_id)
            if prereq is None:
                raise PromotionError(f"prerequisite {prereq_id} is not registered")
            if prereq.get("status") not in ("READY", "COMPLETED"):
                raise PromotionError(f"prerequisite {prereq_id} has not run "
                                     f"(status {prereq.get('status')!r})")
            prereq_rows.append(prereq)
            if prereq_id not in prereq_cache:
                prereq_cache[prereq_id] = _validate_evidence(
                    kind, evidence, row=row, prereq_rows=prereq_rows,
                    fingerprint_path=fingerprint_path, rows=rows)
            verdict = prereq_cache[prereq_id]
            if not verdict["ok"]:
                raise PromotionError(f"{row['job_id']}: evidence rejected: "
                                     + "; ".join(verdict["reasons"]))
            if kind in ("screen_qc",):
                selected = verdict.get("selected_job_id")
                if selected not in {r["job_id"] for r in rows
                                    if r.get("job_group") == "optimizer_screen"}:
                    raise PromotionError("screen QC winner is not a registered "
                                         "screen job")
                if prereq_rows and selected != prereq_rows[0]["job_id"]:
                    raise PromotionError("screen QC winner is not the registered "
                                         "prerequisite")
            if kind == "geometry_evidence":
                if row.get("job_group") in ("optimizer_continuation",) and \
                        row.get("job_id", "").split("_")[-1] in ("s2", "s3", "s4"):
                    if verdict.get("converged"):
                        raise PromotionError(
                            f"{row['job_id']}: previous stage already converged; "
                            "the chain must stop")
            if kind == "cutoff_force_qc":
                evaluation = verdict.get("evaluation") or {}
                if not evaluation.get("pass"):
                    raise PromotionError("cutoff criteria did not pass")
        for prereq in prereq_rows:
            if prereq.get("status") != "COMPLETED":
                to_complete[prereq["job_id"]] = prereq

    # ---- one atomic transaction ----------------------------------------
    updates = []
    for row in changed:
        previous = row.get("status")
        row["status"] = "READY"
        updates.append({"job_id": row["job_id"], "previous_status": previous,
                        "status": "READY", "role": "promoted"})
    for prereq_id, prereq in to_complete.items():
        if prereq.get("status") != "COMPLETED":
            previous = prereq.get("status")
            prereq["status"] = "COMPLETED"
            updates.append({"job_id": prereq_id, "previous_status": previous,
                            "status": "COMPLETED", "role": "prerequisite"})
    problems = manifest.validate_rows(bundle, rows)
    if problems:
        raise PromotionError("promotion would invalidate the manifest: "
                             + "; ".join(problems))
    manifest.save(bundle, rows)
    manifest.update_sums(bundle)
    evidence_sha = sha(evidence)
    for update in updates:
        try:
            evidence_rel = manifest.safe_relative(bundle, str(evidence)).as_posix()
        except ValueError:
            evidence_rel = str(evidence)
        manifest.append_log(bundle, {
            "utc": manifest.utc_now(), "phase": PHASE, "event": "promote",
            "job_id": update["job_id"], "job_group": group or targets[0].get("job_group"),
            "previous_status": update["previous_status"],
            "status": update["status"], "role": update["role"],
            "evidence": evidence_rel,
            "evidence_kind": kind, "evidence_sha256": evidence_sha,
            "validator": KIND_VALIDATORS[kind],
            "validator_version": VALIDATOR_VERSION,
            "fingerprint_sha256": sha(Path(fingerprint_path))
            if fingerprint_path else "",
        })
    return {"changed": updates, "status": "READY", "kind": kind,
            "evidence_sha256": evidence_sha, "idempotent": False,
            "validator": KIND_VALIDATORS[kind]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bundle", required=True)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--job-id")
    group.add_argument("--group")
    ap.add_argument("--evidence", required=True)
    ap.add_argument("--expected-kind", default=None)
    ap.add_argument("--fingerprint", default=None)
    args = ap.parse_args(argv)
    try:
        result = promote(
            Path(args.bundle), job_id=args.job_id, group=args.group,
            evidence=Path(args.evidence), expected_kind=args.expected_kind,
            fingerprint_path=Path(args.fingerprint) if args.fingerprint else None)
    except (PromotionError, gate.GateError, force_run.ForceQcError,
            force_compare.CompareError, screen_qc.ScreenQcError,
            wfn_qc.WfnError, geometry.GeometryError, fp.FingerprintError,
            ValueError, KeyError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=True))
        return 1
    print(json.dumps({"ok": True, **result}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
