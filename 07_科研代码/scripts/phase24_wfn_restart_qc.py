#!/usr/bin/env python
"""Phase 24 WFN-restart verifier, calibrated on real CP2K 2026.2 output.

"WFN file exists" is not evidence that CP2K read it.  Phase 23 could not tell the
difference, so ``WFN_UPA_VERIFIED`` stayed false with no way to become true.

This module establishes the discriminator empirically.  Five 6-atom water-dimer
runs were executed locally with CP2K 2026.2 (binary SHA ``a0be1089...``) in
``03_UPA分子研究/Phase24_UPA_QM/wfn_restart_probe/``:

============================  ======  =====  ===================================
run                           exit    SCF    log signature
============================  ======  =====  ===================================
write (ATOMIC guess)          0       11     ``Atomic guess:`` present
ok (matching WFN)             0        1     ``Density guess: RESTART``, no warning
missing (no WFN file)         0       11     ``... This file does not exist.``
wrong name (unmatched file)   0       11     same warning, ATOMIC fallback
corrupt (truncated WFN)       2       -     ``Unformatted file structure ... corrupted``
============================  ======  =====  ===================================

So a confirmed read requires **all** of: ``SCF_GUESS RESTART`` in the input, the
``Density guess: RESTART`` banner, **no** ``User requested to restart the``
warning, **no** ``Calculation continues using ATOMIC GUESS`` fallback, a
converged SCF and a clean exit.  The SCF step count is recorded as corroboration
(1 vs 11 steps in the probe) but is not used as the criterion, because it is
system dependent.

``WFN_UPA_VERIFIED`` additionally requires a 46-atom UPA stage, the WFN SHA
chain from a validated screen analysis, and the copied file matching the new
PROJECT name.  The 6-atom probe can only produce ``WFN_PARSER_VERIFIED_LOCAL``.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import phase24_upa_geometry as geo

ROOT = Path(__file__).resolve().parents[2]
PHASE = 24
PROBE_DIR = ROOT / "03_UPA分子研究/Phase24_UPA_QM/wfn_restart_probe"
UPA_ATOMS = 46

# Calibrated signatures (see module docstring).
SIG_DENSITY_RESTART = "Density guess:"
SIG_WFN_WARNING = "User requested to restart the"
SIG_ATOMIC_FALLBACK = "Calculation continues using"
SIG_CORRUPT = "Unformatted file structure has been corrupted"
SIG_SCF_CONVERGED = "SCF run converged"
SIG_PROGRAM_ENDED = "PROGRAM ENDED"

LABELS = ("RESTART_READ_CONFIRMED", "RESTART_FELL_BACK_TO_ATOMIC",
          "RESTART_FILE_CORRUPTED", "RESTART_NOT_REQUESTED", "UNKNOWN")


def sha(path: Path) -> str:
    return geo.sha(path)


def rel(path: Path) -> str:
    return geo.rel(path)


def _scf_steps(text: str) -> int | None:
    hits = re.findall(r"SCF run converged in\s+(\d+)\s+steps?", text)
    return int(hits[-1]) if hits else None


def classify(output_text: str, *, input_text: str = "", exit_code: int | None = 0,
             stderr_text: str = "") -> dict:
    """Classify a run against the calibrated signatures."""
    guess = ""
    m = re.search(r"SCF_GUESS\s+(\S+)", input_text, re.I)
    if m:
        guess = m.group(1).upper()
    banner = ""
    m = re.search(r"SCF PARAMETERS\s+Density guess:\s*(\S+)", output_text)
    if m:
        banner = m.group(1).upper()
    has_warning = SIG_WFN_WARNING in output_text and "does not exist" in output_text
    has_fallback = SIG_ATOMIC_FALLBACK in output_text and "ATOMIC GUESS" in output_text
    corrupt = SIG_CORRUPT in output_text or SIG_CORRUPT in stderr_text
    converged = SIG_SCF_CONVERGED in output_text
    ended = SIG_PROGRAM_ENDED in output_text

    reasons = []
    if corrupt:
        label = "RESTART_FILE_CORRUPTED"
        reasons.append("UNFORMATTED_FILE_CORRUPTED")
    elif guess and guess != "RESTART":
        label = "RESTART_NOT_REQUESTED"
        reasons.append(f"SCF_GUESS={guess}")
    elif has_warning or has_fallback:
        label = "RESTART_FELL_BACK_TO_ATOMIC"
        reasons.append("WAVEFUNCTION_FILE_NOT_USED")
    elif banner == "RESTART" and converged and ended and exit_code == 0:
        label = "RESTART_READ_CONFIRMED"
    else:
        incomplete = bool(banner == "RESTART" and not converged and exit_code != 0)
        label = "RESTART_READ_FAILED_INCOMPLETE" if incomplete else "UNKNOWN"
        if banner != "RESTART":
            reasons.append(f"DENSITY_GUESS_BANNER={banner or 'MISSING'}")
        if not converged:
            reasons.append("SCF_NOT_CONVERGED")
        if not ended:
            reasons.append("PROGRAM_DID_NOT_END")
        if exit_code != 0:
            reasons.append(f"EXIT_CODE={exit_code}")
    return {
        "label": label,
        "read_confirmed": label == "RESTART_READ_CONFIRMED",
        "scf_guess_declared": guess,
        "density_guess_banner": banner,
        "wfn_warning_present": has_warning,
        "atomic_fallback_present": has_fallback,
        "corrupt_file_detected": corrupt,
        "scf_converged": converged,
        "scf_steps": _scf_steps(output_text),
        "program_ended": ended,
        "exit_code": exit_code,
        "reasons": reasons,
    }


def verify(source_wfn: Path, *, expected_wfn_sha: str, stage_input: Path,
           stage_output: Path, exit_path: Path | None = None,
           stage_resources: Path | None = None,
           copied_wfn: Path | None = None, next_project: str | None = None,
           atom_count: int | None = None) -> dict:
    """Full WFN-restart verification for one stage."""
    reasons = []
    source_wfn = Path(source_wfn)
    if not source_wfn.exists():
        reasons.append("SOURCE_WFN_MISSING")
    elif source_wfn.stat().st_size <= 0:
        reasons.append("SOURCE_WFN_EMPTY")
    actual_sha = sha(source_wfn) if source_wfn.exists() else ""
    if expected_wfn_sha and actual_sha and actual_sha != expected_wfn_sha:
        reasons.append("SOURCE_WFN_SHA_MISMATCH")

    resources = geo.read_resources(stage_resources) if stage_resources else {}
    if stage_resources is not None:
        recorded = resources.get("wfn_sha256", "")
        if not recorded or recorded in ("NONE", "RSS_UNAVAILABLE"):
            reasons.append("STAGE_WFN_SHA_NOT_RECORDED")
        elif expected_wfn_sha and recorded != expected_wfn_sha:
            reasons.append("STAGE_READ_DIFFERENT_WFN")

    input_text = Path(stage_input).read_text(encoding="utf-8", errors="replace") \
        if Path(stage_input).exists() else ""
    output_text = Path(stage_output).read_text(encoding="utf-8", errors="replace") \
        if Path(stage_output).exists() else ""
    if not input_text:
        reasons.append("STAGE_INPUT_MISSING")
    if not output_text:
        reasons.append("STAGE_OUTPUT_MISSING")
    exit_code = None
    if exit_path is not None and Path(exit_path).exists():
        try:
            exit_code = int(Path(exit_path).read_text(encoding="utf-8").strip())
        except ValueError:
            exit_code = None
    elif exit_path is not None:
        reasons.append("STAGE_EXIT_CODE_MISSING")

    verdict = classify(output_text, input_text=input_text, exit_code=exit_code)
    if not verdict["read_confirmed"]:
        reasons.append(f"RESTART_NOT_CONFIRMED:{verdict['label']}")
    if verdict["exit_code"] != 0:
        reasons.append(f"STAGE_EXIT_CODE={verdict['exit_code']}")

    copy_info = None
    if copied_wfn is not None or next_project:
        copied_wfn = Path(copied_wfn) if copied_wfn else None
        if copied_wfn is None:
            reasons.append("COPIED_WFN_PATH_MISSING")
        elif not copied_wfn.exists():
            reasons.append("COPIED_WFN_MISSING")
        else:
            copy_sha = sha(copied_wfn)
            if copy_sha != actual_sha:
                reasons.append("COPIED_WFN_SHA_MISMATCH")
            if next_project and copied_wfn.name != f"{next_project}-RESTART.wfn":
                reasons.append(f"COPIED_WFN_NAME={copied_wfn.name}")
            copy_info = {"path": rel(copied_wfn), "sha256": copy_sha,
                         "matches_source": copy_sha == actual_sha}

    upa_verified = bool(
        not reasons and atom_count == UPA_ATOMS and verdict["read_confirmed"]
        and copy_info is not None)
    return {
        "kind": "wfn_restart_qc",
        "phase": PHASE,
        "source_wfn": rel(source_wfn) if source_wfn else None,
        "source_wfn_sha256": actual_sha,
        "expected_wfn_sha256": expected_wfn_sha,
        "stage_input": rel(stage_input) if stage_input else None,
        "stage_output": rel(stage_output) if stage_output else None,
        "atom_count": atom_count,
        "classification": verdict,
        "copy": copy_info,
        "status": "WFN_RESTART_READ_CONFIRMED" if not reasons else "WFN_RESTART_NOT_CONFIRMED",
        "reasons": list(dict.fromkeys(reasons)),
        "wfn_parser_verified": verdict["read_confirmed"],
        "wfn_upa_verified": upa_verified,
        "note": ("The 6-atom probe verifies the parser only. WFN_UPA_VERIFIED "
                 "requires a 46-atom UPA stage with the copied WFN under the new "
                 "PROJECT name."),
    }


def self_test(probe_dir: Path = PROBE_DIR) -> dict:
    """Re-run the calibrated classifier over the five real probe outputs."""
    probe_dir = Path(probe_dir)
    expected = {"write": "RESTART_NOT_REQUESTED",
                "ok": "RESTART_READ_CONFIRMED",
                "missing": "RESTART_FELL_BACK_TO_ATOMIC",
                # same truncated WFN, but only this run had stderr captured:
                "corrupt": "RESTART_READ_FAILED_INCOMPLETE",
                "corruptb": "RESTART_FILE_CORRUPTED",
                "wrongname": "RESTART_FELL_BACK_TO_ATOMIC"}
    results, problems = {}, []
    for name, want in expected.items():
        inp = probe_dir / f"probe_{name}.inp"
        out = probe_dir / f"probe_{name}.out"
        exit_path = probe_dir / f"probe_{name}.exit_code"
        stderr_path = probe_dir / f"probe_{name}.stderr"
        if not (inp.exists() and out.exists()):
            problems.append(f"PROBE_MISSING:{name}")
            continue
        exit_code = None
        if exit_path.exists():
            try:
                exit_code = int(exit_path.read_text(encoding="utf-8").strip())
            except ValueError:
                exit_code = None
        verdict = classify(out.read_text(encoding="utf-8", errors="replace"),
                           input_text=inp.read_text(encoding="utf-8",
                                                   errors="replace"),
                           exit_code=exit_code,
                           stderr_text=(stderr_path.read_text(encoding="utf-8",
                                                              errors="replace")
                                        if stderr_path.exists() else ""))
        results[name] = {"expected": want, "actual": verdict["label"],
                         "scf_steps": verdict["scf_steps"],
                         "exit_code": exit_code,
                         "pass": verdict["label"] == want}
        if verdict["label"] != want:
            problems.append(f"PROBE_MISCLASSIFIED:{name}:{verdict['label']}!={want}")
    return {"kind": "wfn_parser_selftest", "phase": PHASE,
            "probe_dir": rel(probe_dir),
            "results": results, "problems": problems,
            "status": "PASS" if not problems else "FAIL",
            "note": ("LOCAL_REFERENCE_BUILD only; this validates the parser, never "
                     "a UPA wavefunction.")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("self-test", help="classify the real 6-atom probe runs")
    p.add_argument("--probe-dir", default=str(PROBE_DIR.relative_to(ROOT)))
    p.add_argument("--out", default=None)

    p = sub.add_parser("verify", help="verify one stage's WFN restart")
    p.add_argument("--wfn", required=True)
    p.add_argument("--expected-wfn-sha", required=True)
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--exit-code", default=None)
    p.add_argument("--resources", default=None)
    p.add_argument("--copied-wfn", default=None)
    p.add_argument("--next-project", default=None)
    p.add_argument("--atoms", type=int, default=None)
    p.add_argument("--out", default=None)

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
    result = verify(ROOT / args.wfn, expected_wfn_sha=args.expected_wfn_sha,
                    stage_input=ROOT / args.input, stage_output=ROOT / args.output,
                    exit_path=(ROOT / args.exit_code if args.exit_code else None),
                    stage_resources=(ROOT / args.resources if args.resources else None),
                    copied_wfn=(ROOT / args.copied_wfn if args.copied_wfn else None),
                    next_project=args.next_project, atom_count=args.atoms)
    if args.out:
        dest = ROOT / args.out
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    print(json.dumps({"status": result["status"], "reasons": result["reasons"],
                      "wfn_upa_verified": result["wfn_upa_verified"]}, indent=2))
    return 0 if result["status"] == "WFN_RESTART_READ_CONFIRMED" else 1


if __name__ == "__main__":
    sys.exit(main())
