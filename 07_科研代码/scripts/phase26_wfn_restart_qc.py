#!/usr/bin/env python
"""Phase 26 real 46-atom UPA WFN-restart verification.

Phase 25 could return ``WFN_UPA_VERIFIED`` without a fingerprint, read the
selected candidate from a hand-written JSON, and mixed input/output WFN SHAs.

Phase 26 requires all of the following, re-derived from raw files:

* a validated ``phase26_screen_qc`` (or a validated previous stage QC) whose
  selected candidate supplies the source WFN and the source final frame;
* the stage input is that same last-frame geometry, 46 atoms in the reference
  element order, neutral, and requests ``SCF_GUESS RESTART``;
* the run record carries **separate** input/output WFN paths and SHAs, the
  archived input copy equals the selected source WFN, and the output WFN is a
  different file with its own SHA;
* the copied WFN for the next PROJECT has exactly the source bytes;
* the CP2K log says ``Density guess: RESTART``, has no ATOMIC fallback, shows a
  converged SCF, ``PROGRAM ENDED`` and exit code 0;
* a FROZEN target build fingerprint matches the run record;
* the scheduler job id and the accounting SHA are valid.

No command-line atom count exists.  A six-atom probe can never be promoted.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase23_force_compare as base
import phase24_upa_geometry as p24geo
import phase24_wfn_restart_qc as classifier
import phase26_final_frame as frame
import phase26_fingerprint as fp
import phase26_project_artifacts as artifacts
import phase26_resources as res
import phase26_screen_qc as screen_qc

ROOT = Path(__file__).resolve().parents[2]
PHASE = 26
KIND = "phase26_wfn_restart_qc"
SCHEMA = "phase26-wfn-qc-v1"
UPA_ATOMS = 46


class WfnError(Exception):
    pass


def sha(path: Path) -> str:
    return artifacts.sha(path)


def rel(path: Path) -> str:
    return artifacts.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rooted(value) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def _read_json(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def reference_elements() -> list:
    _, atoms = p24geo.topo.read_xyz(p24geo.REFERENCE_UPA)
    return [a[0] for a in atoms]


def _previous_from_qc(previous_qc_path: Path) -> dict:
    data = _read_json(previous_qc_path)
    if data.get("kind") != KIND:
        raise WfnError(f"previous QC kind is {data.get('kind')!r}")
    if data.get("status") != "WFN_UPA_VERIFIED" or not data.get("wfn_upa_verified"):
        raise WfnError("previous stage QC did not verify the WFN restart")
    output_wfn = data.get("output_wfn") or {}
    final = data.get("stage_final_xyz") or {}
    if not output_wfn.get("path") or not final.get("path"):
        raise WfnError("previous QC lacks output WFN or final geometry")
    return {"wfn": output_wfn["path"], "wfn_sha256": output_wfn.get("sha256", ""),
            "final_xyz": final["path"], "final_xyz_sha256": final.get("sha256", ""),
            "job_id": data.get("stage_job_id", "")}


def _selected_untrusted(path: Path) -> dict:
    """Read the selected candidate without trust; used only to keep the
    reason list informative when the mandatory fingerprint is missing."""
    data = _read_json(path)
    selected = data.get("selected_candidate") or {}
    if data.get("kind") != screen_qc.KIND:
        raise WfnError(f"screen QC kind is {data.get('kind')!r}")
    return selected


def verify_stage(*, stage_input: Path, stage_output: Path,
                 stage_exit_code: Path, stage_resources: Path,
                 source_wfn: Path, source_wfn_sha256: str,
                 copied_wfn: Path, next_project: str,
                 fingerprint_path: Path | None,
                 screen_qc_path: Path | None = None,
                 previous_qc_path: Path | None = None,
                 stage_trajectory: Path | None = None,
                 stage_final_xyz: Path | None = None,
                 stage_job_id: str | None = None,
                 optimizer: str | None = None,
                 trust_radius_A=None) -> dict:
    reasons = []
    if bool(screen_qc_path) == bool(previous_qc_path):
        raise WfnError("pass exactly one of screen_qc or previous_qc")
    if fingerprint_path is None:
        reasons.append("FINGERPRINT_REQUIRED")
        fingerprint = None
    else:
        fingerprint = fp.load(Path(fingerprint_path))

    if screen_qc_path is not None:
        if fingerprint is None:
            selected = _selected_untrusted(Path(screen_qc_path))
        else:
            selected = screen_qc.load_validated(Path(screen_qc_path),
                                                fingerprint_path=Path(fingerprint_path))
        provenance = {"kind": "screen_qc", "path": rel(Path(screen_qc_path)),
                      "sha256": sha(Path(screen_qc_path)),
                      "job_id": selected.get("job_id")}
        expected_wfn = (selected.get("wfn") or {}).get("path")
        expected_wfn_sha = (selected.get("wfn") or {}).get("sha256")
        expected_final = (selected.get("final_xyz") or {}).get("path")
        expected_final_sha = (selected.get("final_xyz") or {}).get("sha256")
        screen_atoms = selected.get("n_atoms")
        if selected.get("status") != "VALID":
            reasons.append("SCREEN_SELECTED_NOT_VALID")
    else:
        previous = _previous_from_qc(Path(previous_qc_path))
        provenance = {"kind": "previous_stage_qc",
                      "path": rel(Path(previous_qc_path)),
                      "sha256": sha(Path(previous_qc_path)),
                      "job_id": previous.get("job_id")}
        expected_wfn = previous["wfn"]
        expected_wfn_sha = previous["wfn_sha256"]
        expected_final = previous["final_xyz"]
        expected_final_sha = previous["final_xyz_sha256"]
        screen_atoms = UPA_ATOMS

    if expected_wfn and Path(source_wfn).resolve() != _rooted(expected_wfn).resolve():
        reasons.append("SOURCE_WFN_NOT_THE_SELECTED_WFN")
    if expected_wfn_sha and expected_wfn_sha != source_wfn_sha256:
        reasons.append("SOURCE_WFN_SHA_NOT_THE_SELECTED_SHA")

    stage_input = Path(stage_input)
    stage_output = Path(stage_output)
    if not stage_input.exists():
        reasons.append("STAGE_INPUT_MISSING")
    if not stage_output.exists():
        reasons.append("STAGE_OUTPUT_MISSING")
    summary = base.read_input(stage_input) if stage_input.exists() else {}
    if summary:
        if summary["n_atoms"] != UPA_ATOMS:
            reasons.append(f"STAGE_ATOMS={summary['n_atoms']}")
        if screen_atoms != summary["n_atoms"]:
            reasons.append(f"STAGE_ATOMS_DIFFER_FROM_SCREEN:{screen_atoms}")
        if summary["elements"] != reference_elements():
            reasons.append("STAGE_ELEMENT_ORDER_DIFFERS")
        if summary["charge"] != "0" or summary["multiplicity"] != "1":
            reasons.append("STAGE_NOT_NEUTRAL_UPA")

    # Geometry provenance: the WFN belongs to the selected last frame.
    if expected_final and _rooted(expected_final).exists():
        try:
            source_frame = frame.read_single_frame(_rooted(expected_final))
        except frame.FrameError as exc:
            reasons.append(f"SOURCE_FINAL_XYZ_INVALID:{exc}")
            source_frame = None
        if source_frame:
            if len(source_frame["atoms"]) != UPA_ATOMS:
                reasons.append(f"SOURCE_FINAL_XYZ_ATOMS={len(source_frame['atoms'])}")
            if [a[0] for a in source_frame["atoms"]] != reference_elements():
                reasons.append("SOURCE_FINAL_XYZ_ELEMENT_ORDER")
            if expected_final_sha and sha(_rooted(expected_final)) != expected_final_sha:
                reasons.append("SOURCE_FINAL_XYZ_SHA_MISMATCH")
            if summary:
                delta = frame.max_delta(source_frame["atoms"], summary["atoms"])
                if delta is None or delta > 1e-5:
                    reasons.append(f"STAGE_GEOMETRY_DIFFERS_FROM_WFN_GEOMETRY:{delta}")
    else:
        reasons.append("SOURCE_FINAL_XYZ_MISSING")

    source_wfn = Path(source_wfn)
    if not source_wfn.exists():
        reasons.append("SOURCE_WFN_MISSING")
    elif source_wfn.stat().st_size <= 0:
        reasons.append("SOURCE_WFN_EMPTY")
    actual_source_sha = sha(source_wfn) if source_wfn.exists() else ""
    if source_wfn_sha256 and actual_source_sha != source_wfn_sha256:
        reasons.append("SOURCE_WFN_SHA_MISMATCH")

    resources = res.validate(Path(stage_resources), run_dir=Path(stage_resources).parent) \
        if stage_resources else {"ok": False, "problems": ["STAGE_RESOURCES_MISSING"],
                                 "fields": {}, "accounting": {}}
    if not resources["ok"]:
        reasons.extend(f"RESOURCES:{p}" for p in resources["problems"])
    fields = resources.get("fields") or {}
    input_recorded = fields.get("input_wfn_sha256", "")
    output_recorded = fields.get("output_wfn_sha256", "")
    input_path = fields.get("input_wfn_path", "")
    output_path = fields.get("output_wfn_path", "")
    if not input_recorded or input_recorded == "NONE":
        reasons.append("INPUT_WFN_SHA_NOT_RECORDED")
    elif input_recorded != source_wfn_sha256:
        reasons.append("STAGE_READ_DIFFERENT_WFN")
    if not output_recorded or output_recorded == "NONE":
        reasons.append("OUTPUT_WFN_SHA_NOT_RECORDED")
    if not input_path or input_path == "NONE":
        reasons.append("INPUT_WFN_PATH_NOT_RECORDED")
    elif not Path(input_path).exists():
        reasons.append("INPUT_WFN_ARCHIVE_MISSING")
    elif sha(Path(input_path)) != input_recorded:
        reasons.append("INPUT_WFN_ARCHIVE_SHA_MISMATCH")
    if not output_path or output_path == "NONE":
        reasons.append("OUTPUT_WFN_PATH_NOT_RECORDED")
    if input_path and output_path and input_path != "NONE" and output_path != "NONE" \
            and Path(input_path).resolve() == Path(output_path).resolve():
        reasons.append("INPUT_AND_OUTPUT_WFN_NOT_SEPARATED")
    output_wfn = Path(output_path) if output_path and output_path != "NONE" else None
    if output_wfn is not None:
        if not output_wfn.exists():
            reasons.append("OUTPUT_WFN_MISSING")
        elif sha(output_wfn) != output_recorded:
            reasons.append("OUTPUT_WFN_SHA_MISMATCH")
        elif output_wfn.stat().st_size <= 0:
            reasons.append("OUTPUT_WFN_EMPTY")

    copied = Path(copied_wfn) if copied_wfn else None
    copy_info = None
    if copied is None:
        reasons.append("COPIED_WFN_PATH_MISSING")
    elif not copied.exists():
        reasons.append("COPIED_WFN_MISSING")
    else:
        copy_sha = sha(copied)
        if copy_sha != actual_source_sha:
            reasons.append("COPIED_WFN_SHA_MISMATCH")
        # The runner archives the declared input WFN before CP2K starts; the
        # output WFN overwrites the declared name, so the archive is the only
        # file that can still prove which bytes were read.
        if copied.name != f"{next_project}-RESTART.input.wfn":
            reasons.append(f"COPIED_WFN_NAME={copied.name}")
        copy_info = {"path": rel(copied), "sha256": copy_sha,
                     "matches_source": copy_sha == actual_source_sha}

    input_text = stage_input.read_text(encoding="utf-8", errors="replace") \
        if stage_input.exists() else ""
    output_text = stage_output.read_text(encoding="utf-8", errors="replace") \
        if stage_output.exists() else ""
    exit_code = None
    if stage_exit_code and Path(stage_exit_code).exists():
        try:
            exit_code = int(Path(stage_exit_code).read_text(encoding="utf-8").strip())
        except ValueError:
            exit_code = None
    else:
        reasons.append("STAGE_EXIT_CODE_MISSING")
    stderr_path = Path(str(stage_output)[:-4] + ".stderr") \
        if str(stage_output).endswith(".out") else None
    stderr_text = (stderr_path.read_text(encoding="utf-8", errors="replace")
                   if stderr_path and stderr_path.exists() else "")
    verdict = classifier.classify(output_text, input_text=input_text,
                                  exit_code=exit_code, stderr_text=stderr_text)
    if not verdict["read_confirmed"]:
        reasons.append(f"RESTART_NOT_CONFIRMED:{verdict['label']}")
    if verdict["exit_code"] != 0:
        reasons.append(f"STAGE_EXIT_CODE={verdict['exit_code']}")
    if "PROGRAM ENDED" not in output_text:
        reasons.append("PROGRAM_DID_NOT_END")
    if not verdict.get("scf_converged"):
        reasons.append("SCF_NOT_CONVERGED")
    if not verdict.get("density_guess_banner") == "RESTART":
        reasons.append("DENSITY_GUESS_NOT_RESTART")

    if fields.get("wfn_restart_fell_back_to_atomic") not in (None, "", "NO"):
        reasons.append("WFN_FALLBACK_RECORDED")
    if fields.get("scheduler") not in ("slurm", "pbs"):
        reasons.append("SCHEDULER_JOB_NOT_BOUND")
    if stage_job_id and fields.get("job_id") and stage_job_id != fields["job_id"]:
        reasons.append("STAGE_JOB_ID_MISMATCH")
    accounting = resources.get("accounting") or {}
    if not accounting.get("verified"):
        reasons.append("SCHEDULER_ACCOUNTING_NOT_VERIFIED")

    fingerprint_info = {}
    if fingerprint is not None and fields:
        match = fp.matches(fingerprint, fields)
        fingerprint_info = {"path": rel(Path(fingerprint_path)),
                            "sha256": sha(Path(fingerprint_path)),
                            "matches": match}
        if not match["matches"]:
            reasons.extend(f"FINGERPRINT:{p}" for p in match["problems"])

    verified = bool(not reasons and summary.get("n_atoms") == UPA_ATOMS and
                    verdict["read_confirmed"] and copy_info is not None)
    payload = {
        "kind": KIND,
        "phase": PHASE,
        "schema_version": SCHEMA,
        "generated_utc": utc_now(),
        "provenance": provenance,
        "stage_job_id": (fields.get("job_id") or stage_job_id or ""),
        "optimizer": optimizer,
        "trust_radius_A": trust_radius_A,
        "next_project": next_project,
        "stage_input": rel(stage_input),
        "stage_input_sha256": sha(stage_input) if stage_input.exists() else "",
        "stage_output": rel(stage_output),
        "stage_output_sha256": sha(stage_output) if stage_output.exists() else "",
        "stage_resources": rel(stage_resources) if stage_resources else None,
        "stage_resources_sha256": sha(stage_resources)
        if stage_resources and Path(stage_resources).exists() else "",
        "stage_exit_code": rel(stage_exit_code) if stage_exit_code else None,
        "stage_trajectory": ({"path": rel(stage_trajectory),
                              "sha256": sha(stage_trajectory)}
                             if stage_trajectory and Path(stage_trajectory).exists()
                             else {}),
        "stage_final_xyz": ({"path": rel(stage_final_xyz),
                             "sha256": sha(stage_final_xyz)}
                            if stage_final_xyz and Path(stage_final_xyz).exists()
                            else {}),
        "source_wfn": rel(source_wfn),
        "source_wfn_sha256": actual_source_sha,
        "expected_source_wfn_sha256": source_wfn_sha256,
        "input_wfn": {"path": input_path, "sha256": input_recorded},
        "output_wfn": {"path": output_path, "sha256": output_recorded},
        "copied_wfn": copy_info,
        "atom_count": summary.get("n_atoms"),
        "element_order_matches": summary.get("elements") == reference_elements(),
        "classification": verdict,
        "scheduler_accounting": accounting,
        "fingerprint": fingerprint_info,
        "status": "WFN_UPA_VERIFIED" if verified else "WFN_UPA_NOT_VERIFIED",
        "reasons": list(dict.fromkeys(reasons)),
        "wfn_upa_verified": verified,
    }
    return payload


def validate(path: Path, *, fingerprint_path: Path) -> dict:
    path = Path(path)
    if not path.exists():
        return {"ok": False, "reasons": ["WFN_QC_MISSING"], "payload": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    reasons = []
    if data.get("kind") != KIND:
        reasons.append(f"WRONG_EVIDENCE_KIND:{data.get('kind')}")
    if data.get("schema_version") != SCHEMA:
        reasons.append(f"WRONG_SCHEMA:{data.get('schema_version')}")
    provenance = data.get("provenance") or {}
    if provenance.get("kind") == "screen_qc":
        screen_path = _rooted(provenance.get("path", ""))
        previous = None
        if not screen_path.exists():
            reasons.append("SCREEN_QC_MISSING")
        elif sha(screen_path) != provenance.get("sha256"):
            reasons.append("SCREEN_QC_SHA_CHANGED")
        else:
            try:
                screen_qc.load_validated(screen_path, fingerprint_path=Path(fingerprint_path))
            except (screen_qc.ScreenQcError, fp.FingerprintError) as exc:
                reasons.append(f"SCREEN_QC_REJECTED:{exc}")
    elif provenance.get("kind") == "previous_stage_qc":
        screen_path = None
        previous = _rooted(provenance.get("path", ""))
        if not previous.exists():
            reasons.append("PREVIOUS_QC_MISSING")
        elif sha(previous) != provenance.get("sha256"):
            reasons.append("PREVIOUS_QC_SHA_CHANGED")
    else:
        return {"ok": False, "reasons": ["PROVENANCE_KIND_INVALID"], "payload": data}

    copied = (data.get("copied_wfn") or {}).get("path")
    if not copied:
        reasons.append("COPIED_WFN_NOT_RECORDED")
    if reasons:
        return {"ok": False, "reasons": list(dict.fromkeys(reasons)), "payload": data}
    fresh = verify_stage(
        stage_input=_rooted(data["stage_input"]),
        stage_output=_rooted(data["stage_output"]),
        stage_exit_code=_rooted(data["stage_exit_code"])
        if data.get("stage_exit_code") else Path(""),
        stage_resources=_rooted(data["stage_resources"]),
        source_wfn=_rooted(data["source_wfn"]),
        source_wfn_sha256=data.get("expected_source_wfn_sha256") or
        data.get("source_wfn_sha256", ""),
        copied_wfn=_rooted(copied), next_project=data.get("next_project", ""),
        fingerprint_path=Path(fingerprint_path),
        screen_qc_path=screen_path, previous_qc_path=previous,
        stage_trajectory=_rooted(data["stage_trajectory"]["path"])
        if (data.get("stage_trajectory") or {}).get("path") else None,
        stage_final_xyz=_rooted(data["stage_final_xyz"]["path"])
        if (data.get("stage_final_xyz") or {}).get("path") else None,
        stage_job_id=data.get("stage_job_id"),
        optimizer=data.get("optimizer"),
        trust_radius_A=data.get("trust_radius_A"))
    for key in ("stage_input_sha256", "stage_output_sha256",
                "stage_resources_sha256"):
        if data.get(key) and data.get(key) != fresh.get(key):
            reasons.append(f"{key.upper()}_CHANGED")
    if data.get("output_wfn", {}).get("sha256") != fresh.get("output_wfn", {}).get("sha256"):
        reasons.append("OUTPUT_WFN_CHANGED")
    if not fresh.get("wfn_upa_verified"):
        reasons.extend(fresh.get("reasons") or ["WFN_NOT_VERIFIED"])
    return {"ok": not reasons, "reasons": list(dict.fromkeys(reasons)),
            "payload": fresh}


def load_validated(path: Path, *, fingerprint_path: Path) -> dict:
    verdict = validate(path, fingerprint_path=fingerprint_path)
    if not verdict["ok"]:
        raise WfnError("WFN QC rejected: " + "; ".join(verdict["reasons"]))
    payload = verdict["payload"]
    if not payload.get("wfn_upa_verified"):
        raise WfnError("WFN QC did not verify the restart")
    return payload


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("verify")
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--exit-code", required=True)
    p.add_argument("--resources", required=True)
    p.add_argument("--wfn", required=True)
    p.add_argument("--wfn-sha256", required=True)
    p.add_argument("--copied-wfn", required=True)
    p.add_argument("--next-project", required=True)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--screen-qc")
    group.add_argument("--previous-qc")
    p.add_argument("--fingerprint", required=True)
    p.add_argument("--stage-job-id", default=None)
    p.add_argument("--stage-final-xyz", default=None)
    p.add_argument("--stage-trajectory", default=None)
    p.add_argument("--optimizer", default=None)
    p.add_argument("--trust-radius", default=None)
    p.add_argument("--out", required=True)
    p = sub.add_parser("validate")
    p.add_argument("--qc", required=True)
    p.add_argument("--fingerprint", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "validate":
        verdict = validate(_rooted(args.qc), fingerprint_path=_rooted(args.fingerprint))
        print(json.dumps({"ok": verdict["ok"], "reasons": verdict["reasons"]},
                         indent=2))
        return 0 if verdict["ok"] else 1
    try:
        payload = verify_stage(
            stage_input=_rooted(args.input), stage_output=_rooted(args.output),
            stage_exit_code=_rooted(args.exit_code),
            stage_resources=_rooted(args.resources),
            source_wfn=_rooted(args.wfn), source_wfn_sha256=args.wfn_sha256,
            copied_wfn=_rooted(args.copied_wfn), next_project=args.next_project,
            fingerprint_path=_rooted(args.fingerprint),
            screen_qc_path=_rooted(args.screen_qc) if args.screen_qc else None,
            previous_qc_path=_rooted(args.previous_qc) if args.previous_qc else None,
            stage_trajectory=_rooted(args.stage_trajectory)
            if args.stage_trajectory else None,
            stage_final_xyz=_rooted(args.stage_final_xyz)
            if args.stage_final_xyz else None,
            stage_job_id=args.stage_job_id, optimizer=args.optimizer,
            trust_radius_A=args.trust_radius)
    except (WfnError, screen_qc.ScreenQcError, fp.FingerprintError) as exc:
        raise SystemExit(str(exc))
    dest = _rooted(args.out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
                    encoding="utf-8")
    print(json.dumps({"status": payload["status"],
                      "wfn_upa_verified": payload["wfn_upa_verified"],
                      "reasons": payload["reasons"]}, indent=2))
    return 0 if payload["wfn_upa_verified"] else 1


if __name__ == "__main__":
    sys.exit(main())
