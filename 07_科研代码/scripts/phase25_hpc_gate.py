#!/usr/bin/env python
"""Phase 25 evidence gates: preflight, fingerprint, smoke, force, screen, geometry.

Key changes from Phase 24
-------------------------
* ``resolve_scope()`` binds the preflight to the **same scheduler job** as the run
  record and compares the **build fingerprint**, never the hostname.  A login
  node record is ``UNBOUND`` and can never become ``TARGET_CLUSTER``.
* A target build that differs from the local build is valid as long as the
  fingerprint is frozen and identical on both sides of a comparison.
* The 250 Ry side must be a real Phase 25 re-run (``force250_reference``), not
  the historical Phase 20 file.
* Smoke QC freezes ``target_build_fingerprint.json``; 46-atom jobs require it.

No gate trusts a stored ``evaluation.pass``; each calls the re-validating module.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase23_force_compare as base
import phase24_upa_geometry as geo
import phase25_fingerprint as fp

ROOT = Path(__file__).resolve().parents[2]
PHASE = 25
PREFLIGHT_REQUIRED = ("scheduler", "scheduler_job_id", "cluster_identity",
                      "cp2k_version", "source_revision", "binary_sha256",
                      "data_files")
SMOKE_REQUIRED_RESOURCE = ("job_id", "hostname", "cluster_identity", "scheduler",
                           "cp2k_version", "cp2k_source_revision",
                           "binary_sha256", "CP2K_DATA_DIR", "input_sha256",
                           "output_sha256", "preflight_sha256")


class GateError(Exception):
    pass


def sha(path: Path) -> str:
    return geo.sha(path)


def rel(path: Path) -> str:
    return geo.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------
# preflight
# --------------------------------------------------------------------------
def load_preflight(path: Path) -> dict:
    path = Path(path)
    if not path.exists():
        raise GateError(f"preflight missing: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    problems = []
    if data.get("kind") != "phase25_preflight":
        problems.append(f"PREFLIGHT_KIND={data.get('kind')!r}")
    if data.get("status") != "PASS":
        problems.append(f"PREFLIGHT_STATUS={data.get('status')!r}")
    if not data.get("job_bound"):
        problems.append("PREFLIGHT_NOT_JOB_BOUND")
    for key in PREFLIGHT_REQUIRED:
        if data.get(key) in (None, "", {}):
            problems.append(f"PREFLIGHT_FIELD_MISSING:{key}")
    if data.get("scheduler") not in ("slurm", "pbs"):
        problems.append(f"PREFLIGHT_SCHEDULER={data.get('scheduler')!r}")
    for name in fp.DATA_FILES:
        if not (data.get("data_files") or {}).get(name):
            problems.append(f"PREFLIGHT_DATA_SHA_MISSING:{name}")
    return {"data": data, "sha256": sha(path), "path": rel(path),
            "problems": problems, "ok": not problems}


def resolve_scope(preflight: dict, resources: dict,
                  fingerprint: dict | None = None) -> dict:
    scheduler = (resources.get("scheduler") or "none").lower()
    job_id = str(resources.get("job_id") or "")
    reasons = []
    if not preflight.get("ok"):
        reasons.extend(preflight.get("problems") or ["PREFLIGHT_INVALID"])
        return {"scope": "UNVERIFIED", "reasons": reasons,
                "evidence_basis": "PREFLIGHT_REJECTED",
                "scheduler": scheduler, "scheduler_job_id": job_id}
    data = preflight["data"]
    if data.get("scheduler_job_id") != job_id:
        reasons.append("PREFLIGHT_JOB_ID_MISMATCH")
    if not resources.get("preflight_sha256"):
        reasons.append("RUN_PREFLIGHT_SHA_NOT_RECORDED")
    elif resources["preflight_sha256"] in ("NONE", "RSS_UNAVAILABLE"):
        reasons.append("RUN_PREFLIGHT_SHA_NOT_RECORDED")
    elif resources["preflight_sha256"] != preflight["sha256"]:
        reasons.append("RUN_PREFLIGHT_SHA_MISMATCH")
    if data.get("binary_sha256") != resources.get("binary_sha256"):
        reasons.append("PREFLIGHT_BINARY_SHA_MISMATCH")
    if data.get("cp2k_version") != resources.get("cp2k_version"):
        reasons.append("PREFLIGHT_VERSION_MISMATCH")
    if data.get("source_revision") != resources.get("cp2k_source_revision"):
        reasons.append("PREFLIGHT_REVISION_MISMATCH")
    if data.get("cluster_identity") != resources.get("cluster_identity"):
        reasons.append("PREFLIGHT_CLUSTER_IDENTITY_MISMATCH")
    preflight_fp = data.get("data_files") or {}
    run_fp = {name: resources.get(fp.DATA_KEY[name], "") for name in fp.DATA_FILES}
    for name in fp.DATA_FILES:
        if preflight_fp.get(name) and run_fp.get(name) and \
                preflight_fp[name] != run_fp[name]:
            reasons.append(f"PREFLIGHT_DATA_SHA_MISMATCH:{name}")
    hostnames = {"preflight": data.get("hostname", ""),
                 "run": resources.get("hostname", "")}
    hostname_note = ("SAME_NODE" if hostnames["preflight"] == hostnames["run"]
                     else "DIFFERENT_NODES_ALLOWED")
    if scheduler in ("slurm", "pbs") and job_id:
        basis = "PREFLIGHT_BOUND_TO_RUN_JOB"
    else:
        basis = "RUN_RECORD_SCHEDULER_INCOMPLETE"
        reasons.append("RUN_RECORD_JOB_ID_MISSING")
    if fingerprint is not None:
        verdict = fp.matches(fingerprint, resources)
        if not verdict["matches"]:
            reasons.extend(f"FINGERPRINT:{p}" for p in verdict["problems"])
    scope = "TARGET_CLUSTER" if (basis == "PREFLIGHT_BOUND_TO_RUN_JOB"
                                 and not reasons) else "LOCAL_REFERENCE_BUILD"
    return {"scope": scope, "reasons": list(dict.fromkeys(reasons)),
            "evidence_basis": basis, "scheduler": scheduler,
            "scheduler_job_id": job_id, "hostnames": hostnames,
            "hostname_note": hostname_note,
            "cluster_identity": data.get("cluster_identity", "")}


# --------------------------------------------------------------------------
# smoke
# --------------------------------------------------------------------------
def build_smoke_qc(inp: Path, *, job_id: str, preflight_path: Path,
                   fingerprint: dict | None = None) -> dict:
    inp = Path(inp)
    out = inp.with_suffix(".out")
    resources_path = inp.with_suffix(".resources")
    exit_path = inp.with_suffix(".exit_code")
    if not preflight_path.exists():
        raise GateError(f"preflight missing: {preflight_path}")
    preflight = load_preflight(preflight_path)
    resources = geo.read_resources(resources_path)
    case = base.check_case(inp, out, role="candidate")
    failures = list(case["failures"])
    failures += [f"RESOURCE_FIELD_MISSING:{k}" for k in SMOKE_REQUIRED_RESOURCE
                 if not resources.get(k)]
    n_atoms = (case.get("force") or {}).get("n_atoms")
    if n_atoms != 6:
        failures.append(f"SMOKE_ATOM_COUNT={n_atoms}")
    if not (case.get("force") or {}).get("complete"):
        failures.append("SMOKE_FORCE_TABLE_INCOMPLETE")
    text = out.read_text(encoding="utf-8", errors="replace") if out.exists() else ""
    scf = geo.scf_state(text)
    if not scf["scf_positive_evidence"]:
        failures.append("SMOKE_SCF_NO_POSITIVE_EVIDENCE")
    scope = resolve_scope(preflight, resources, fingerprint)
    failures.extend(scope["reasons"])
    accounting_path = resources.get("scheduler_accounting_path", "")
    accounting_sha = resources.get("scheduler_accounting_sha256", "")
    accounting_ok = False
    accounting_note = "SCHEDULER_ACCOUNTING_NOT_RECORDED"
    if accounting_path and accounting_path not in ("NONE", "RSS_UNAVAILABLE"):
        candidate = Path(accounting_path)
        if not candidate.is_absolute():
            candidate = ROOT / candidate
        if candidate.exists() and accounting_sha and sha(candidate) == accounting_sha:
            accounting_ok = True
            accounting_note = "SCHEDULER_ACCOUNTING_VERIFIED"
        elif candidate.exists():
            failures.append("SCHEDULER_ACCOUNTING_SHA_MISMATCH")
        else:
            accounting_note = "SCHEDULER_ACCOUNTING_FILE_MISSING"
    status = "PASS" if not failures and scope["scope"] == "TARGET_CLUSTER" else "FAIL"
    return {
        "kind": "phase25_smoke_qc",
        "phase": PHASE,
        "generated_utc": utc_now(),
        "job_id": job_id,
        "status": status,
        "failures": list(dict.fromkeys(failures)),
        "scope": scope["scope"],
        "scope_evidence_basis": scope["evidence_basis"],
        "scope_reasons": scope["reasons"],
        "scheduler": scope["scheduler"],
        "scheduler_job_id": scope["scheduler_job_id"],
        "hostname_note": scope.get("hostname_note", ""),
        "scheduler_accounting": {
            "path": accounting_path, "sha256": accounting_sha,
            "verified": accounting_ok, "note": accounting_note},
        "evidence_level": ("SCHEDULER_JOB_BOUND_WITH_ACCOUNTING" if accounting_ok
                           else "SCHEDULER_JOB_BOUND_WITHOUT_ACCOUNTING"),
        "cluster_identity": scope.get("cluster_identity", ""),
        "n_atoms": n_atoms,
        "force_table_complete": bool((case.get("force") or {}).get("complete")),
        "program_ended": bool((case.get("run") or {}).get("program_ended")),
        "aborted": bool((case.get("run") or {}).get("aborted")),
        "scf": scf,
        "input": rel(inp), "input_sha256": sha(inp),
        "output": rel(out), "output_sha256": sha(out) if out.exists() else "",
        "resources": rel(resources_path),
        "resources_sha256": sha(resources_path) if resources_path.exists() else "",
        "exit_code": base.read_exit(exit_path),
        "cp2k_version": resources.get("cp2k_version", ""),
        "source_revision": resources.get("cp2k_source_revision", ""),
        "binary_sha256": resources.get("binary_sha256", ""),
        "data_fingerprint": {name: resources.get(fp.DATA_KEY[name], "")
                             for name in fp.DATA_FILES},
        "preflight": preflight["path"],
        "preflight_sha256": preflight["sha256"],
        "wall_seconds": resources.get("wall_seconds", ""),
        "peak_rss_mb": resources.get("peak_rss_mb", ""),
        "peak_rss_source": resources.get("peak_rss_source", ""),
        "allocated_cpus": resources.get("allocated_cpus", ""),
        "allocated_memory": resources.get("allocated_memory", ""),
        "local_reference": {"note": ("The local CP2K build is recorded separately; "
                                     "the target build is not required to match it.")},
    }


def freeze_fingerprint(smoke_qc_path: Path, preflight_path: Path,
                       resources_path: Path, out: Path) -> dict:
    smoke = json.loads(Path(smoke_qc_path).read_text(encoding="utf-8"))
    if smoke.get("kind") != "phase25_smoke_qc" or smoke.get("status") != "PASS":
        raise GateError("smoke QC is not a PASS; fingerprint cannot be frozen")
    if smoke.get("scope") != "TARGET_CLUSTER":
        raise GateError("smoke QC scope is not TARGET_CLUSTER")
    preflight = load_preflight(preflight_path)
    for problem in preflight["problems"]:
        raise GateError(f"preflight cannot freeze the fingerprint: {problem}")
    preflight["data"]["_sha256"] = preflight["sha256"]
    resources = geo.read_resources(resources_path)
    if str(resources.get("job_id") or "") != str(preflight["data"].get(
            "scheduler_job_id") or ""):
        raise GateError("preflight and resources belong to different jobs")
    fingerprint = fp.build(preflight["data"], resources,
                           smoke_qc_sha256=sha(smoke_qc_path),
                           status="FROZEN")
    if fingerprint["problems"]:
        raise GateError(f"fingerprint incomplete: {fingerprint['problems']}")
    target = fingerprint["target"]
    target["smoke_hostname"] = resources.get("hostname", "")
    fp.write(fingerprint, out)
    return fingerprint


# --------------------------------------------------------------------------
# force / screen / geometry
# --------------------------------------------------------------------------
def build_force_qc(comparison_path: Path, *, fingerprint_path: Path | None = None,
                   manifest_cutoff: float | None = None,
                   manifest_input_sha: str | None = None,
                   manifest_reference_sha: str | None = None,
                   detail_path: Path | None = None) -> dict:
    import phase25_force_compare as fc
    verdict = fc.validate_qc(comparison_path,
                             fingerprint_path=fingerprint_path,
                             manifest_cutoff=manifest_cutoff,
                             manifest_input_sha=manifest_input_sha,
                             manifest_reference_sha=manifest_reference_sha,
                             detail_path=detail_path)
    data = json.loads(Path(comparison_path).read_text(encoding="utf-8"))
    return {
        "kind": "phase25_cutoff_force_qc",
        "phase": PHASE,
        "generated_utc": utc_now(),
        "comparison": rel(comparison_path),
        "comparison_sha256": sha(comparison_path),
        "status": "PASS" if verdict["ok"] else "FAIL",
        "reasons": verdict["reasons"],
        "candidate_cutoff_Ry": data.get("candidate_cutoff_Ry"),
        "reference_cutoff_Ry": data.get("reference_cutoff_Ry"),
        "reference_rerun": (data.get("reference_rerun") or {}).get("input", {}).get("path"),
        "metrics": (data.get("comparison") or {}),
        "evaluation": data.get("evaluation"),
        "fingerprint": verdict.get("fingerprint", {}),
    }


def build_screen_qc(analysis_path: Path, *, fingerprint_path: Path | None = None) -> dict:
    import phase25_upa_screen as screen
    verdict = screen.validate_analysis(Path(analysis_path),
                                       fingerprint_path=fingerprint_path)
    return {
        "kind": "phase25_screen_qc",
        "phase": PHASE,
        "generated_utc": utc_now(),
        "analysis": rel(analysis_path),
        "analysis_sha256": sha(analysis_path),
        "status": "PASS" if verdict["ok"] else "FAIL",
        "reasons": verdict["reasons"],
        "selected": verdict.get("selected"),
        "selected_job_id": verdict.get("selected_job_id"),
        "selection_rule_sha256": verdict.get("selection_rule_sha256"),
        "candidates": verdict.get("candidates", []),
    }


def build_geometry_qc(evidence_path: Path, *, fingerprint_path: Path | None = None) -> dict:
    import phase25_upa_geometry as g25
    verdict = g25.validate_evidence(Path(evidence_path),
                                    fingerprint_path=fingerprint_path)
    return {
        "kind": "phase25_geometry_qc",
        "phase": PHASE,
        "generated_utc": utc_now(),
        "evidence": rel(evidence_path),
        "evidence_sha256": sha(evidence_path),
        "status": "PASS" if verdict["ok"] else "FAIL",
        "reasons": verdict["reasons"],
        "converged": verdict.get("converged"),
        "frequency_verified": verdict.get("frequency_verified"),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("smoke-qc")
    p.add_argument("--input", required=True)
    p.add_argument("--job-id", required=True)
    p.add_argument("--preflight", required=True)
    p.add_argument("--fingerprint", default=None)
    p.add_argument("--out", required=True)

    p = sub.add_parser("freeze-fingerprint")
    p.add_argument("--smoke-qc", required=True)
    p.add_argument("--preflight", required=True)
    p.add_argument("--resources", required=True)
    p.add_argument("--out", required=True)

    p = sub.add_parser("force-qc")
    p.add_argument("--comparison", required=True)
    p.add_argument("--fingerprint", default=None)
    p.add_argument("--manifest-cutoff", type=float, default=None)
    p.add_argument("--manifest-input-sha", default=None)
    p.add_argument("--manifest-reference-sha", default=None)
    p.add_argument("--detail", default=None)
    p.add_argument("--out", required=True)

    p = sub.add_parser("screen-qc")
    p.add_argument("--analysis", required=True)
    p.add_argument("--fingerprint", default=None)
    p.add_argument("--out", required=True)

    p = sub.add_parser("geometry-qc")
    p.add_argument("--evidence", required=True)
    p.add_argument("--fingerprint", default=None)
    p.add_argument("--out", required=True)

    args = ap.parse_args(argv)
    try:
        if args.cmd == "smoke-qc":
            fingerprint = (json.loads(Path(args.fingerprint).read_text(encoding="utf-8"))
                           if args.fingerprint else None)
            result = build_smoke_qc(ROOT / args.input, job_id=args.job_id,
                                    preflight_path=ROOT / args.preflight,
                                    fingerprint=fingerprint)
        elif args.cmd == "freeze-fingerprint":
            result = freeze_fingerprint(ROOT / args.smoke_qc,
                                        ROOT / args.preflight,
                                        ROOT / args.resources,
                                        ROOT / args.out)
        elif args.cmd == "force-qc":
            result = build_force_qc(
                ROOT / args.comparison,
                fingerprint_path=ROOT / args.fingerprint if args.fingerprint else None,
                manifest_cutoff=args.manifest_cutoff,
                manifest_input_sha=args.manifest_input_sha,
                manifest_reference_sha=args.manifest_reference_sha,
                detail_path=ROOT / args.detail if args.detail else None)
        elif args.cmd == "screen-qc":
            result = build_screen_qc(
                ROOT / args.analysis,
                fingerprint_path=ROOT / args.fingerprint if args.fingerprint else None)
        else:
            result = build_geometry_qc(
                ROOT / args.evidence,
                fingerprint_path=ROOT / args.fingerprint if args.fingerprint else None)
    except (GateError, FileNotFoundError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc))
    dest = ROOT / args.out
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    print(json.dumps({"status": result.get("status"),
                      "reasons": result.get("failures") or result.get("reasons", []),
                      "out": rel(dest)}, indent=2))
    return 0 if result.get("status") in ("PASS", "FROZEN") else 1


if __name__ == "__main__":
    sys.exit(main())
