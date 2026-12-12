#!/usr/bin/env python
"""Phase 26 screen QC: one schema shared by WFN QC and the stage builder.

Phase 25 had two incompatible shapes:

* ``phase25_hpc_gate.build_screen_qc`` wrote ``selected`` and ``candidates`` but
  no ``selected_candidate``;
* ``phase25_wfn_restart_qc`` and ``phase25_build_upa_inputs`` both required
  ``selected_candidate``.

The only way that ever worked was hand-editing JSON.  Phase 26 defines one
contract, ``phase26_screen_qc``:

* ``status`` is ``PASS`` only for a fully re-validated winner;
* ``selection_status`` is ``SELECTED`` or ``NO_WINNER``;
* ``selected_candidate`` is the complete object (job, files, SHAs), never a
  label;
* every consumer calls :func:`load_validated`, which re-runs the analyser from
  the raw CP2K files and the frozen fingerprint.

Candidate status strings are exactly ``VALID`` / ``INVALID``.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase26_fingerprint as fp
import phase26_upa_screen_analyze as analyzer
import phase28_evidence as evidence_json

ROOT = Path(__file__).resolve().parents[2]
PHASE = 26
KIND = "phase26_screen_qc"
SCHEMA = "phase26-screen-qc-v1"
REQUIRED_SELECTED = ("job_id", "label", "status", "optimizer",
                     "n_atoms", "input", "output", "resources", "trajectory",
                     "final_xyz", "restart", "wfn", "input_sha256",
                     "output_sha256", "resources_sha256", "trajectory_sha256",
                     "final_xyz_sha256", "restart_sha256", "wfn_sha256")
CANDIDATE_STATUS = ("VALID", "INVALID")


class ScreenQcError(Exception):
    pass


def sha(path: Path) -> str:
    return analyzer.sha(path)


def rel(path: Path) -> str:
    return analyzer.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build(analysis_path: Path, *, fingerprint_path: Path,
          out: Path | None = None) -> dict:
    analysis_path = Path(analysis_path)
    fingerprint_path = Path(fingerprint_path)
    fingerprint = fp.load(fingerprint_path)
    verdict = analyzer.validate_analysis(analysis_path,
                                         fingerprint_path=fingerprint_path)
    reasons = list(verdict.get("reasons") or [])
    candidates = verdict.get("candidates") or []
    for candidate in candidates:
        if candidate.get("status") not in CANDIDATE_STATUS:
            reasons.append(f"CANDIDATE_STATUS_INVALID:{candidate.get('label')}:"
                           f"{candidate.get('status')}")
    selected_candidate = verdict.get("selected_candidate")
    selected = verdict.get("selected")
    if selected and selected_candidate:
        for key in REQUIRED_SELECTED:
            if selected_candidate.get(key) in (None, ""):
                reasons.append(f"SELECTED_FIELD_MISSING:{key}")
        if selected_candidate.get("job_id") != verdict.get("selected_job_id"):
            reasons.append("SELECTED_JOB_ID_INCONSISTENT")
        if selected_candidate.get("status") != "VALID":
            reasons.append("SELECTED_CANDIDATE_NOT_VALID")
        if selected_candidate.get("n_atoms") != 46:
            reasons.append(f"SELECTED_ATOMS={selected_candidate.get('n_atoms')}")
        if (selected_candidate.get("wfn") or {}).get("bytes", 0) <= 0:
            reasons.append("SELECTED_WFN_EMPTY")
    selection_status = "SELECTED" if (selected and selected_candidate) else "NO_WINNER"
    if selection_status == "NO_WINNER":
        selected_candidate = None
        selected = None
        reasons.append("NO_WINNER")
    status = "PASS" if (not reasons and selection_status == "SELECTED") else "FAIL"
    payload = {
        "kind": KIND,
        "phase": PHASE,
        "schema_version": SCHEMA,
        "generated_utc": utc_now(),
        "status": status,
        "selection_status": selection_status,
        "selected": selected,
        "selected_job_id": (selected_candidate or {}).get("job_id"),
        "selected_candidate": selected_candidate,
        "candidates": candidates,
        "selection_rule_sha256": verdict.get("selection_rule_sha256"),
        "analysis": rel(analysis_path),
        "analysis_sha256": verdict.get("analysis_sha256") or sha(analysis_path),
        "fingerprint": {"path": rel(fingerprint_path),
                        "sha256": sha(fingerprint_path),
                        "status": fingerprint.get("status"),
                        "flat": fp.flat(fingerprint)},
        "reasons": list(dict.fromkeys(reasons)),
    }
    if out is not None:
        write(payload, Path(out))
    return payload


def validate(path: Path, *, fingerprint_path: Path) -> dict:
    """Re-validate a stored screen QC against the raw files."""
    path = Path(path)
    reasons = []
    if not path.exists():
        return {"ok": False, "reasons": ["SCREEN_QC_MISSING"], "payload": {}}
    try:
        data = evidence_json.load(path, label="screen_qc")
    except evidence_json.EvidenceError as exc:
        return {"ok": False, "reasons": [str(exc)], "payload": {}}
    if data.get("kind") != KIND:
        reasons.append(f"WRONG_EVIDENCE_KIND:{data.get('kind')}")
    if data.get("schema_version") != SCHEMA:
        reasons.append(f"WRONG_SCHEMA:{data.get('schema_version')}")
    if data.get("selection_status") not in ("SELECTED", "NO_WINNER"):
        reasons.append(f"SELECTION_STATUS={data.get('selection_status')}")
    fingerprint = fp.load(Path(fingerprint_path))
    recorded_fp = data.get("fingerprint") or {}
    if recorded_fp.get("sha256") != sha(Path(fingerprint_path)):
        reasons.append("FINGERPRINT_SHA_CHANGED")
    if recorded_fp.get("flat") != fp.flat(fingerprint):
        reasons.append("FINGERPRINT_CONTENT_CHANGED")
    analysis_rel = data.get("analysis")
    if not analysis_rel:
        reasons.append("ANALYSIS_PATH_MISSING")
    else:
        analysis_path = Path(analysis_rel)
        if not analysis_path.is_absolute():
            analysis_path = ROOT / analysis_path
        if not analysis_path.exists():
            reasons.append("ANALYSIS_FILE_MISSING")
        elif sha(analysis_path) != data.get("analysis_sha256"):
            reasons.append("ANALYSIS_SHA_CHANGED")
        else:
            fresh = build(analysis_path, fingerprint_path=Path(fingerprint_path))
            if fresh.get("status") != data.get("status"):
                reasons.append("STATUS_CHANGED")
            if fresh.get("selected_job_id") != data.get("selected_job_id"):
                reasons.append("SELECTED_CHANGED")
            if (fresh.get("selected_candidate") or {}).get("wfn_sha256") != \
                    (data.get("selected_candidate") or {}).get("wfn_sha256"):
                reasons.append("SELECTED_WFN_CHANGED")
            if (fresh.get("selected_candidate") or {}).get("final_xyz_sha256") != \
                    (data.get("selected_candidate") or {}).get("final_xyz_sha256"):
                reasons.append("SELECTED_GEOMETRY_CHANGED")
    selected_candidate = data.get("selected_candidate") or {}
    selected = data.get("selected")
    if selected:
        if not selected_candidate:
            reasons.append("SELECTED_CANDIDATE_MISSING")
        for key in REQUIRED_SELECTED:
            if selected_candidate.get(key) in (None, ""):
                reasons.append(f"SELECTED_FIELD_MISSING:{key}")
        if selected_candidate.get("job_id") != data.get("selected_job_id"):
            reasons.append("SELECTED_JOB_ID_INCONSISTENT")
        if selected_candidate.get("status") != "VALID":
            reasons.append("SELECTED_CANDIDATE_NOT_VALID")
    elif data.get("selection_status") == "SELECTED":
        reasons.append("SELECTED_STATUS_WITHOUT_CANDIDATE")
    return {"ok": not reasons, "reasons": list(dict.fromkeys(reasons)),
            "payload": data}


def load_validated(path: Path, *, fingerprint_path: Path) -> dict:
    verdict = validate(path, fingerprint_path=fingerprint_path)
    if not verdict["ok"]:
        raise ScreenQcError("screen QC rejected: " + "; ".join(verdict["reasons"]))
    payload = verdict["payload"]
    if payload.get("status") != "PASS" or payload.get("selection_status") != "SELECTED":
        raise ScreenQcError(f"screen QC is {payload.get('status')}/"
                            f"{payload.get('selection_status')}, not a winner")
    selected = payload.get("selected_candidate") or {}
    if not selected:
        raise ScreenQcError("screen QC has no selected candidate")
    return selected


def write(payload: dict, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
                   encoding="utf-8")
    tmp.replace(path)
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("build")
    p.add_argument("--analysis", required=True)
    p.add_argument("--fingerprint", required=True)
    p.add_argument("--out", required=True)
    p = sub.add_parser("validate")
    p.add_argument("--qc", required=True)
    p.add_argument("--fingerprint", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "build":
        payload = build(Path(args.analysis), fingerprint_path=Path(args.fingerprint),
                        out=Path(args.out))
        print(json.dumps({"status": payload["status"],
                          "selection_status": payload["selection_status"],
                          "selected_job_id": payload["selected_job_id"],
                          "reasons": payload["reasons"]}, indent=2))
        return 0 if payload["status"] == "PASS" else 1
    verdict = validate(Path(args.qc), fingerprint_path=Path(args.fingerprint))
    print(json.dumps({"ok": verdict["ok"], "reasons": verdict["reasons"]},
                     indent=2))
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
