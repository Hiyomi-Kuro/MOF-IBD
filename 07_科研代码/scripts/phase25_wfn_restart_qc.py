#!/usr/bin/env python
"""Phase 25 real UPA WFN-restart verification.

Phase 24 calibrated the *parser* on six 6-atom probe runs but could never prove a
46-atom UPA wavefunction was read: it treated the CLI ``--atoms 46`` as structural
evidence and compared the output WFN SHA with the input WFN SHA.

Phase 25 removes both shortcuts:

* ``--atoms`` no longer exists.  The atom count and element order come from the
  actual stage input and the validated screen QC;
* the run record must carry **separate** ``input_wfn_*`` and ``output_wfn_*``
  fields; the input copy is archived before CP2K starts;
* the WFN source path/SHA/trajectory/last frame must match the *selected* screen
  candidate, and the stage input must use that same last-frame geometry;
* ``WFN_UPA_VERIFIED`` becomes true only when the screen QC, the stage input,
  the CP2K log (``Density guess: RESTART``, no ATOMIC fallback, positive SCF,
  ``PROGRAM ENDED``, exit 0) and the copied WFN all agree.

The six-atom probe remains a parser self-test and never changes
``WFN_UPA_VERIFIED``.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import phase23_force_compare as base
import phase24_upa_geometry as p24geo
import phase24_wfn_restart_qc as classifier
import phase25_fingerprint as fp
import phase25_upa_geometry as geo

ROOT = Path(__file__).resolve().parents[2]
PHASE = 25
UPA_ATOMS = 46
PROBE_DIR = ROOT / "03_UPA分子研究/Phase24_UPA_QM/wfn_restart_probe"


class WfnError(Exception):
    pass


def sha(path: Path) -> str:
    return p24geo.sha(path)


def rel(path: Path) -> str:
    return p24geo.rel(path)


def _read_json(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _rooted(path) -> Path:
    path = Path(path)
    return path if path.is_absolute() else ROOT / path


def _selected_from_screen(screen_qc_path: Path) -> dict:
    qc = _read_json(Path(screen_qc_path))
    if qc.get("kind") != "phase25_screen_qc" or qc.get("status") != "PASS":
        raise WfnError("screen QC is not a PASS")
    selected = qc.get("selected_candidate") or {}
    if not selected:
        raise WfnError("screen QC has no selected candidate")
    if qc.get("selected_job_id") and selected.get("job_id") != qc["selected_job_id"]:
        raise WfnError("screen QC selected job id is inconsistent")
    return selected


def _previous_from_qc(previous_qc_path: Path) -> dict:
    qc = _read_json(Path(previous_qc_path))
    if qc.get("kind") != "phase25_wfn_restart_qc" or \
            not qc.get("wfn_upa_verified"):
        raise WfnError("previous stage QC did not verify the WFN restart")
    return {"wfn": qc.get("output_wfn", {}).get("path"),
            "wfn_sha256": qc.get("output_wfn", {}).get("sha256"),
            "final_xyz": qc.get("stage_final_xyz", {}).get("path"),
            "final_xyz_sha256": qc.get("stage_final_xyz", {}).get("sha256"),
            "job_id": qc.get("stage_job_id", "")}


def _atoms_of_input(path: Path) -> dict:
    summary = base.read_input(Path(path))
    return {"atoms": summary["atoms"], "elements": summary["elements"],
            "n_atoms": summary["n_atoms"], "cutoff_Ry": summary["cutoff_Ry"],
            "charge": summary["charge"], "multiplicity": summary["multiplicity"],
            "sha256": summary["sha256"]}


def verify_stage(*, stage_input: Path, stage_output: Path,
                 stage_exit_code: Path, stage_resources: Path,
                 source_wfn: Path, source_wfn_sha256: str,
                 copied_wfn: Path, next_project: str,
                 screen_qc_path: Path | None = None,
                 previous_qc_path: Path | None = None,
                 fingerprint_path: Path | None = None,
                 stage_trajectory: Path | None = None,
                 stage_final_xyz: Path | None = None,
                 stage_job_id: str | None = None,
                 optimizer: str | None = None,
                 trust_radius_A=None) -> dict:
    reasons = []
    if bool(screen_qc_path) == bool(previous_qc_path):
        raise WfnError("pass exactly one of screen-qc or previous-qc")

    if screen_qc_path is not None:
        selected = _selected_from_screen(screen_qc_path)
        provenance = {"kind": "screen_qc", "path": rel(Path(screen_qc_path)),
                      "sha256": sha(Path(screen_qc_path)),
                      "job_id": selected.get("job_id")}
        expected_wfn = selected.get("wfn", {}).get("path")
        expected_wfn_sha = selected.get("wfn", {}).get("sha256")
        expected_final = selected.get("final_xyz", {}).get("path")
        expected_final_sha = selected.get("final_xyz", {}).get("sha256")
        if selected.get("n_atoms") != UPA_ATOMS:
            reasons.append(f"SCREEN_SELECTED_ATOMS={selected.get('n_atoms')}")
        if selected.get("status") != "VALID":
            reasons.append("SCREEN_SELECTED_NOT_VALID")
        if expected_wfn and Path(source_wfn).resolve() != _rooted(expected_wfn).resolve():
            reasons.append("SOURCE_WFN_NOT_THE_SELECTED_SCREEN_WFN")
        if expected_wfn_sha and expected_wfn_sha != source_wfn_sha256:
            reasons.append("SOURCE_WFN_SHA_NOT_THE_SCREEN_SHA")
    else:
        previous = _previous_from_qc(previous_qc_path)
        provenance = {"kind": "previous_stage_qc", "path": rel(Path(previous_qc_path)),
                      "sha256": sha(Path(previous_qc_path)),
                      "job_id": previous.get("job_id")}
        expected_wfn = previous.get("wfn")
        expected_wfn_sha = previous.get("wfn_sha256")
        expected_final = previous.get("final_xyz")
        expected_final_sha = previous.get("final_xyz_sha256")
        if expected_wfn and Path(source_wfn).resolve() != _rooted(expected_wfn).resolve():
            reasons.append("SOURCE_WFN_NOT_THE_PREVIOUS_STAGE_WFN")
        if expected_wfn_sha and expected_wfn_sha != source_wfn_sha256:
            reasons.append("SOURCE_WFN_SHA_NOT_THE_PREVIOUS_STAGE_SHA")

    stage_input = Path(stage_input)
    stage_output = Path(stage_output)
    if not stage_input.exists():
        reasons.append("STAGE_INPUT_MISSING")
    if not stage_output.exists():
        reasons.append("STAGE_OUTPUT_MISSING")
    inp = _atoms_of_input(stage_input) if stage_input.exists() else {}
    if inp:
        if inp["n_atoms"] != UPA_ATOMS:
            reasons.append(f"STAGE_ATOMS={inp['n_atoms']}")
        if inp["elements"] != geo.reference_elements():
            reasons.append("STAGE_ELEMENT_ORDER_DIFFERS")
        if inp["charge"] != "0" or inp["multiplicity"] != "1":
            reasons.append("STAGE_NOT_NEUTRAL_UPA")

    # The stage geometry must be the geometry the WFN belongs to.
    if expected_final and _rooted(expected_final).exists() and inp:
        final_atoms = p24geo.read_single_frame(_rooted(expected_final))["atoms"]
        delta = p24geo.max_coord_delta(final_atoms, inp["atoms"])
        if delta is None or delta > 1e-6:
            reasons.append(f"STAGE_GEOMETRY_DIFFERS_FROM_WFN_GEOMETRY:{delta}")
        if expected_final_sha and sha(_rooted(expected_final)) != expected_final_sha:
            reasons.append("SOURCE_FINAL_XYZ_SHA_MISMATCH")

    # Source WFN: exists, non-empty, SHA matches the recorded provenance.
    source_wfn = Path(source_wfn)
    if not source_wfn.exists():
        reasons.append("SOURCE_WFN_MISSING")
    elif source_wfn.stat().st_size <= 0:
        reasons.append("SOURCE_WFN_EMPTY")
    actual_source_sha = sha(source_wfn) if source_wfn.exists() else ""
    if source_wfn_sha256 and actual_source_sha != source_wfn_sha256:
        reasons.append("SOURCE_WFN_SHA_MISMATCH")

    # Run record: separate input/output WFN fields.
    resources = p24geo.read_resources(stage_resources) if stage_resources else {}
    if stage_resources is not None and not Path(stage_resources).exists():
        reasons.append("STAGE_RESOURCES_MISSING")
    input_recorded = resources.get("input_wfn_sha256", "")
    output_recorded = resources.get("output_wfn_sha256", "")
    input_path = resources.get("input_wfn_path", "")
    output_path = resources.get("output_wfn_path", "")
    if not input_recorded:
        reasons.append("INPUT_WFN_SHA_NOT_RECORDED")
    elif input_recorded != source_wfn_sha256:
        reasons.append("STAGE_READ_DIFFERENT_WFN")
    if not output_recorded:
        reasons.append("OUTPUT_WFN_SHA_NOT_RECORDED")
    if not input_path:
        reasons.append("INPUT_WFN_PATH_NOT_RECORDED")
    if not output_path:
        reasons.append("OUTPUT_WFN_PATH_NOT_RECORDED")
    if input_path and output_path and Path(input_path).resolve() == Path(output_path).resolve():
        reasons.append("INPUT_AND_OUTPUT_WFN_NOT_SEPARATED")
    if output_path:
        output_wfn = Path(output_path)
        if not output_wfn.is_absolute():
            output_wfn = ROOT / output_wfn
        if not output_wfn.exists():
            reasons.append("OUTPUT_WFN_MISSING")
        elif output_recorded and sha(output_wfn) != output_recorded:
            reasons.append("OUTPUT_WFN_SHA_MISMATCH")
        elif output_wfn.stat().st_size <= 0:
            reasons.append("OUTPUT_WFN_EMPTY")

    # The copied WFN for the next PROJECT must match the source bytes.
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
        if copied.name != f"{next_project}-RESTART.wfn":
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
    stderr_path = Path(str(stage_output)[:-4] + ".stderr") if str(stage_output).endswith(".out") else None
    stderr_text = (stderr_path.read_text(encoding="utf-8", errors="replace")
                   if stderr_path and stderr_path.exists() else "")
    verdict = classifier.classify(output_text, input_text=input_text,
                                  exit_code=exit_code, stderr_text=stderr_text)
    if not verdict["read_confirmed"]:
        reasons.append(f"RESTART_NOT_CONFIRMED:{verdict['label']}")
    if verdict["exit_code"] != 0:
        reasons.append(f"STAGE_EXIT_CODE={verdict['exit_code']}")

    fingerprint_info = {}
    if fingerprint_path is not None and resources:
        fingerprint = fp.load(Path(fingerprint_path))
        match = fp.matches(fingerprint, resources)
        fingerprint_info = {"path": rel(Path(fingerprint_path)),
                            "sha256": sha(Path(fingerprint_path)),
                            "matches": match}
        if not match["matches"]:
            reasons.extend(f"FINGERPRINT:{p}" for p in match["problems"])

    verified = bool(not reasons and inp.get("n_atoms") == UPA_ATOMS and
                    verdict["read_confirmed"] and copy_info is not None)
    return {
        "kind": "phase25_wfn_restart_qc",
        "phase": PHASE,
        "provenance": provenance,
        "stage_job_id": stage_job_id or resources.get("job_id", ""),
        "optimizer": optimizer,
        "trust_radius_A": trust_radius_A,
        "stage_input": rel(stage_input), "stage_input_sha256": sha(stage_input)
        if stage_input.exists() else "",
        "stage_output": rel(stage_output),
        "stage_output_sha256": sha(stage_output) if stage_output.exists() else "",
        "stage_resources": rel(stage_resources) if stage_resources else None,
        "stage_resources_sha256": sha(stage_resources)
        if stage_resources and Path(stage_resources).exists() else "",
        "stage_final_xyz": ({"path": rel(stage_final_xyz),
                             "sha256": sha(stage_final_xyz)}
                            if stage_final_xyz and Path(stage_final_xyz).exists()
                            else {}),
        "source_wfn": rel(source_wfn) if source_wfn else None,
        "source_wfn_sha256": actual_source_sha,
        "expected_source_wfn_sha256": source_wfn_sha256,
        "input_wfn": {"path": input_path, "sha256": input_recorded},
        "output_wfn": {"path": output_path, "sha256": output_recorded},
        "copied_wfn": copy_info,
        "atom_count": inp.get("n_atoms"),
        "element_order_matches": inp.get("elements") == geo.reference_elements(),
        "classification": verdict,
        "fingerprint": fingerprint_info,
        "status": "WFN_UPA_VERIFIED" if verified else "WFN_UPA_NOT_VERIFIED",
        "reasons": list(dict.fromkeys(reasons)),
        "wfn_parser_verified": verdict["read_confirmed"],
        "wfn_upa_verified": verified,
        "note": ("WFN_UPA_VERIFIED requires a 46-atom UPA stage, a validated screen "
                 "or previous-stage QC, the same last-frame geometry, separate "
                 "input/output WFN SHAs and a confirmed RESTART read."),
    }


def self_test(probe_dir: Path = PROBE_DIR) -> dict:
    result = classifier.self_test(Path(probe_dir))
    result["phase"] = PHASE
    result["kind"] = "phase25_wfn_parser_selftest"
    result["note"] = ("LOCAL_REFERENCE_BUILD parser calibration only; never a UPA "
                      "verification and it cannot change WFN_UPA_VERIFIED.")
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("self-test")
    p.add_argument("--probe-dir", default=str(PROBE_DIR.relative_to(ROOT)))
    p.add_argument("--out", default=None)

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
    p.add_argument("--fingerprint", default=None)
    p.add_argument("--stage-job-id", default=None)
    p.add_argument("--stage-final-xyz", default=None)
    p.add_argument("--optimizer", default=None)
    p.add_argument("--trust-radius", default=None)
    p.add_argument("--out", required=True)

    args = ap.parse_args(argv)
    if args.cmd == "self-test":
        result = self_test(ROOT / args.probe_dir)
        if args.out:
            dest = ROOT / args.out
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                            encoding="utf-8")
        print(json.dumps(result, indent=2))
        return 0 if result["status"] == "PASS" else 1
    result = verify_stage(
        stage_input=ROOT / args.input, stage_output=ROOT / args.output,
        stage_exit_code=ROOT / args.exit_code, stage_resources=ROOT / args.resources,
        source_wfn=ROOT / args.wfn, source_wfn_sha256=args.wfn_sha256,
        copied_wfn=ROOT / args.copied_wfn, next_project=args.next_project,
        screen_qc_path=ROOT / args.screen_qc if args.screen_qc else None,
        previous_qc_path=ROOT / args.previous_qc if args.previous_qc else None,
        fingerprint_path=ROOT / args.fingerprint if args.fingerprint else None,
        stage_job_id=args.stage_job_id,
        stage_final_xyz=ROOT / args.stage_final_xyz if args.stage_final_xyz else None,
        optimizer=args.optimizer,
        trust_radius_A=args.trust_radius)
    dest = ROOT / args.out
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    print(json.dumps({"status": result["status"],
                      "wfn_upa_verified": result["wfn_upa_verified"],
                      "reasons": result["reasons"]}, indent=2))
    return 0 if result["wfn_upa_verified"] else 1


if __name__ == "__main__":
    sys.exit(main())
