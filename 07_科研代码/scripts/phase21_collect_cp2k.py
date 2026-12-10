#!/usr/bin/env python
"""Phase 21 CP2K collector: complete four-criterion geometry-optimisation parsing.

Phase 20 classified a ``GEO_OPT`` as ``OK_GEO_OPT`` as soon as CP2K printed
``GEOMETRY OPTIMIZATION COMPLETED`` and the *maximum gradient* was below its
limit.  CP2K actually reports four independent criteria:

    OPT| Maximum step size / Convergence limit for maximum step size
    OPT| RMS step size     / Convergence limit for RMS step size
    OPT| Maximum gradient  / Convergence limit for maximum gradient
    OPT| RMS gradient      / Convergence limit for RMS gradient

A geometry is only ``OK_GEO_OPT`` here when all four values are present in the
last completed step, each value is at or below its own printed limit, and CP2K
itself marked all four as converged.  Missing data is never treated as success.

Statuses added by Phase 21 (all older Phase 19/20 statuses are kept):

===============================  =============================================
GEO_OPT_COMPLETION_UNVERIFIED    completion marker present, but fewer than four
                                 criteria are available in the last step
GEO_OPT_OUTPUT_INCONSISTENT      completion marker present, criteria complete,
                                 but at least one criterion is not met
===============================  =============================================

The module never rewrites Phase 20 outputs; it only reads them.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

import phase20_collect_cp2k as p20
import phase19_collect_cp2k as p19

ROOT = Path(__file__).resolve().parents[2]
_FLOAT = p20._FLOAT

STATUSES = tuple(p20.STATUSES) + (
    "GEO_OPT_COMPLETION_UNVERIFIED",
    "GEO_OPT_OUTPUT_INCONSISTENT",
)

DEFAULT_LIMITS = {
    "max_dr": 3.0e-3,
    "rms_dr": 1.5e-3,
    "max_force": 4.5e-4,
    "rms_force": 3.0e-4,
}

# (value key, limit key, OPT label, limit label, converged label, flag key)
CRITERIA = (
    ("max_dr", "max_dr_limit", "Maximum step size",
     "Convergence limit for maximum step size", "Maximum step size is converged",
     "max_dr_converged"),
    ("rms_dr", "rms_dr_limit", "RMS step size",
     "Convergence limit for RMS step size", "RMS step size is converged",
     "rms_dr_converged"),
    ("max_force", "max_force_limit", "Maximum gradient",
     "Convergence limit for maximum gradient", "Maximum gradient is converged",
     "max_force_converged"),
    ("rms_force", "rms_force_limit", "RMS gradient",
     "Convergence limit for RMS gradient", "RMS gradient is converged",
     "rms_force_converged"),
)

sha256 = p20.sha256
_float = p20._float


def _yes(value: str) -> bool:
    return value.strip().upper() in ("YES", "T", "TRUE", ".TRUE.")


def parse_criteria(chunk: str) -> dict:
    """Parse the four criteria and their printed limits from one OPT block."""
    out = {
        "max_dr": None, "rms_dr": None, "max_force": None, "rms_force": None,
        "max_dr_limit": None, "rms_dr_limit": None,
        "max_force_limit": None, "rms_force_limit": None,
        "max_dr_converged": None, "rms_dr_converged": None,
        "max_force_converged": None, "rms_force_converged": None,
        "trust_radius": None, "step_size": None,
        "decrease_in_energy": None, "effective_energy_change": None,
        "predicted_energy_change": None,
    }
    for value_key, limit_key, label, limit_label, conv_label, flag_key in CRITERIA:
        m = re.search(rf"OPT\|\s*{re.escape(label)}\s+({_FLOAT})", chunk)
        if m:
            out[value_key] = _float(m.group(1))
        m = re.search(rf"OPT\|\s*{re.escape(limit_label)}\s+({_FLOAT})", chunk)
        if m:
            out[limit_key] = _float(m.group(1))
        m = re.search(rf"OPT\|\s*{re.escape(conv_label)}\s+(\S+)", chunk)
        if m:
            out[flag_key] = _yes(m.group(1))
    m = re.search(rf"OPT\|\s*Trust radius\s+({_FLOAT})", chunk)
    if m:
        out["trust_radius"] = _float(m.group(1))
    m = re.search(rf"OPT\|\s*Step size\s+({_FLOAT})", chunk)
    if m:
        out["step_size"] = _float(m.group(1))
    m = re.search(r"OPT\|\s*Decrease in energy\s+(\S+)", chunk)
    if m:
        out["decrease_in_energy"] = _yes(m.group(1))
    for key, label in (("effective_energy_change", "Effective energy change"),
                       ("predicted_energy_change", "Predicted energy change")):
        m = re.search(rf"OPT\|\s*{label} \[hartree\]\s+({_FLOAT})", chunk)
        if m:
            out[key] = _float(m.group(1))
    return out


def parse_opt_blocks(text: str) -> list:
    """Return OPT blocks with the four criteria, in file order."""
    marks = [(m.start(), int(m.group(1)))
             for m in re.finditer(r"OPT\|\s*Step number\s+(\d+)", text)]
    blocks = []
    for i, (pos, step) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        chunk = text[pos:end]
        rec = {"step": step, "energy_Ha": None, "time_s": None,
               "peak_memory_MiB": None}
        m = re.search(rf"OPT\|\s*Total energy \[hartree\]\s+({_FLOAT})", chunk)
        if m:
            rec["energy_Ha"] = _float(m.group(1))
        m = re.search(rf"OPT\|\s*Used time \[s\]\s+({_FLOAT})", chunk)
        if m:
            rec["time_s"] = _float(m.group(1))
        m = re.search(r"OPT\|\s*Estimated peak process memory(?: after this step)? "
                      r"\[MiB\]\s+(\d+(?:\.\d+)?)", chunk)
        if m:
            rec["peak_memory_MiB"] = _float(m.group(1))
        rec.update(parse_criteria(chunk))
        # Keep the Phase 20 aliases so old consumers keep working.
        rec["max_gradient"] = rec["max_force"]
        rec["rms_gradient"] = rec["rms_force"]
        rec["criteria_complete"] = all(
            rec[k] is not None for k in
            ("max_dr", "rms_dr", "max_force", "rms_force",
             "max_dr_limit", "rms_dr_limit", "max_force_limit", "rms_force_limit"))
        rec["criteria_pass"] = bool(
            rec["criteria_complete"]
            and all(rec[v] <= rec[l] for v, l, *_ in CRITERIA))
        rec["criteria_flags_pass"] = bool(
            rec["criteria_complete"]
            and all(rec[f"{v}_converged"] is True for v, *_ in CRITERIA))
        blocks.append(rec)
    return blocks


def parse_geo_opt(text: str, rec: dict) -> None:
    rec["geo_opt_completed"] = "GEOMETRY OPTIMIZATION COMPLETED" in text
    rec["geo_opt_hit_max_iter"] = "MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED" in text

    started = [int(v) for v in re.findall(r"OPTIMIZATION STEP:\s+(\d+)", text)]
    rec["geo_opt_steps_started"] = max(started) if started else 0

    blocks = parse_opt_blocks(text)
    rec["opt_blocks"] = blocks
    rec["geo_opt_steps_completed"] = max((b["step"] for b in blocks), default=None)
    rec["geo_opt_steps"] = rec["geo_opt_steps_completed"]
    if blocks:
        first = min(blocks, key=lambda b: b["step"])
        last = max(blocks, key=lambda b: b["step"])
        rec["geo_opt_initial_energy_Ha"] = first["energy_Ha"]
        rec["geo_opt_final_energy_Ha"] = last["energy_Ha"]
        rec["geo_opt_last_completed_step"] = last["step"]
        rec["geo_opt_cp2k_peak_memory_MiB"] = last["peak_memory_MiB"]
        rec["geo_opt_max_dr"] = last["max_dr"]
        rec["geo_opt_rms_dr"] = last["rms_dr"]
        rec["geo_opt_max_force"] = last["max_force"]
        rec["geo_opt_rms_force"] = last["rms_force"]
        rec["geo_opt_dr_limits"] = [last["max_dr_limit"], last["rms_dr_limit"]]
        rec["geo_opt_force_limits"] = [last["max_force_limit"], last["rms_force_limit"]]
        rec["geo_opt_last_step_complete"] = bool(
            last["energy_Ha"] is not None and last["criteria_complete"])
        rec["geo_opt_criteria"] = {
            key: {"value": last[key], "limit": last[f"{key}_limit"],
                  "converged_flag": last[f"{key}_converged"],
                  "pass": (last[key] is not None and last[f"{key}_limit"] is not None
                           and last[key] <= last[f"{key}_limit"])}
            for key, *_ in CRITERIA}
        rec["geo_opt_criteria_pass"] = last["criteria_pass"]
        rec["geo_opt_criteria_flags_pass"] = last["criteria_flags_pass"]
    else:
        rec["geo_opt_max_dr"] = None
        rec["geo_opt_rms_dr"] = None
        rec["geo_opt_max_force"] = None
        rec["geo_opt_rms_force"] = None
        rec["geo_opt_dr_limits"] = []
        rec["geo_opt_force_limits"] = []
        rec["geo_opt_last_step_complete"] = False
        rec["geo_opt_criteria"] = {}
        rec["geo_opt_criteria_pass"] = False
        rec["geo_opt_criteria_flags_pass"] = False

    # Legacy layout (pre-2026 CP2K) is still parsed by Phase 20 for archives.
    if not blocks:
        legacy = [int(v) for v in re.findall(r"Information: Optimization step\s+(\d+)", text)]
        if legacy:
            rec["geo_opt_steps"] = max(legacy)

    scf = p20.parse_scf_blocks(text)
    rec["scf_block_energies_Ha"] = [b["energy_Ha"] for b in scf]
    if scf and scf[-1]["energy_Ha"] is not None:
        rec["geo_opt_last_scf_energy_Ha"] = scf[-1]["energy_Ha"]

    rec["geo_opt_converged"] = bool(
        rec["geo_opt_completed"]
        and rec["geo_opt_last_step_complete"]
        and rec["geo_opt_criteria_pass"]
        and rec["geo_opt_criteria_flags_pass"])


def parse_out(path: Path) -> dict:
    rec = p20.parse_out(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    parse_geo_opt(text, rec)
    # Phase 20 only looked for a subset of CP2K input errors.  These three
    # signatures are real CP2K 2026.2 rejections seen in Phase 21.
    extra_input_errors = (
        "Constraint section error",
        "invalid value for enumeration",
        "found an unknown keyword",
        "unknown subsection",
    )
    rec["has_input_error"] = bool(rec.get("has_input_error")) or any(
        s.lower() in text.lower() for s in extra_input_errors)
    rec["collector"] = "phase21_collect_cp2k.py"
    return rec


def classify(rec: dict, exit_code) -> tuple:
    """Phase 21 classification; a GEO_OPT is never allowed to fall through OK."""
    if rec.get("has_input_error"):
        return "INPUT_ERROR", "CP2K rejected the input (unknown keyword/section)"
    if rec.get("failure_kind"):
        return rec["failure_kind"], rec.get("error") or ""
    if rec.get("has_segv") or exit_code == 139:
        return "SEGFAULT", "SIGSEGV / segmentation fault / exit 139"
    if rec.get("has_mpi_abort") or exit_code == 134:
        return "MPI_ABORT", "application called MPI_Abort"

    run_type = rec.get("run_type")
    completed = rec.get("geo_opt_completed")

    if exit_code in (130, 143) and not completed:
        return ("OPERATOR_STOP",
                "terminated by SIGTERM/SIGINT before completion (manually stopped)")

    if run_type == "BSSE":
        b = rec.get("bsse") or {}
        if b.get("complete"):
            return "OK_BSSE", ""
        if any(x.get("converged") is False for x in (b.get("blocks") or [])) or \
                rec["scf_not_converged"]:
            return "SCF_NOT_CONVERGED", "BSSE sub-run SCF not converged"
        return "INCOMPLETE", "; ".join(b.get("notes") or ["BSSE sub-runs incomplete"])

    if run_type == "GEO_OPT":
        # A later SCF failure or a crash invalidates the run even if an earlier
        # completion marker exists.
        if rec["scf_not_converged"]:
            return "SCF_NOT_CONVERGED", "geometry optimisation stopped by a non-converged SCF"
        if completed:
            if not rec.get("geo_opt_last_step_complete"):
                return ("GEO_OPT_COMPLETION_UNVERIFIED",
                        "GEOMETRY OPTIMIZATION COMPLETED printed, but the last geometry "
                        "step lacks the four convergence criteria")
            if rec.get("geo_opt_converged"):
                return "OK_GEO_OPT", ""
            failed = [k for k, v in (rec.get("geo_opt_criteria") or {}).items()
                      if not v.get("pass")]
            flags = [k for k, v in (rec.get("geo_opt_criteria") or {}).items()
                     if v.get("converged_flag") is not True]
            return ("GEO_OPT_OUTPUT_INCONSISTENT",
                    "completion marker conflicts with the criteria: "
                    f"not below limit={failed or 'none'}, CP2K flag not YES={flags or 'none'}")
        if rec.get("geo_opt_hit_max_iter"):
            steps = rec.get("geo_opt_steps")
            return ("GEO_OPT_NOT_CONVERGED",
                    f"MAX_ITER reached after {steps if steps is not None else '?'} "
                    "completed steps")
        if exit_code is None:
            return ("INCOMPLETE",
                    f"process has no exit code; "
                    f"{rec.get('geo_opt_steps_completed') or 0} completed geometry step(s), "
                    f"step {rec.get('geo_opt_steps_started')} started")
        if exit_code != 0:
            return "CP2K_ABORT", f"exit {exit_code} with no completion marker"
        return ("INCOMPLETE",
                "exit 0 but GEOMETRY OPTIMIZATION COMPLETED was never printed; "
                f"{rec.get('geo_opt_steps_completed') or 0} completed geometry step(s)")

    if run_type == "VIBRATIONAL_ANALYSIS":
        if rec["vibrational_completed"]:
            return "OK_VIBRATIONAL", ""
        if rec["scf_not_converged"]:
            return "SCF_NOT_CONVERGED", "vibrational analysis: SCF did not converge"
        return ("VIBRATIONAL_INCOMPLETE",
                f"no complete frequency table "
                f"({rec.get('n_frequencies_parsed', 0)} values parsed, "
                f"summary={rec.get('vibrational_summary_found')})")

    if rec["scf_converged"] and rec["energy_Ha"] is not None:
        return "OK_ENERGY", ""
    if rec["n_scf_blocks"] and not rec["scf_converged"]:
        return "SCF_NOT_CONVERGED", "SCF run NOT converged"
    if rec["scf_not_converged"]:
        return "SCF_NOT_CONVERGED", "SCF run NOT converged"
    if exit_code is None:
        return "INCOMPLETE", "output present but the process has not written an exit code"
    return "CP2K_ABORT", "run ended without a converged SCF"


def collect(dirs, pattern="*.inp") -> list:
    rows = []
    for d in dirs:
        d = Path(d)
        if not d.is_absolute():
            d = ROOT / d
        if not d.exists():
            continue
        for inp in sorted(d.rglob(pattern)):
            rec = {"input": p19._rel(inp), "input_sha256": sha256(inp),
                   "status": "NOT_RUN", "exit_code": None, "status_note": ""}
            code_file = inp.with_suffix(".exit_code")
            if code_file.exists():
                try:
                    rec["exit_code"] = int(code_file.read_text().strip())
                except ValueError:
                    rec["exit_code"] = None
            rec.update({f"res_{k}": v for k, v in p20.read_resources(inp.with_suffix("")).items()})
            out = inp.with_suffix(".out")
            if not out.exists():
                rows.append(rec)
                continue
            text = out.read_text(encoding="utf-8", errors="replace")
            parsed = parse_out(out)
            code = rec["exit_code"]
            signals_failure = (code not in (None, 0)
                               or "[ABORT]" in text
                               or "SCF run NOT converged" in text
                               or "MPI_Abort" in text
                               or re.search(r"SIGSEGV|segmentation fault", text, re.IGNORECASE))
            if signals_failure:
                kind, evidence = p19.classify_failure(text, code)
                if kind != "FAILED" or code not in (None, 0):
                    parsed["failure_kind"] = kind
                    parsed["error"] = evidence
                    parsed["aborted"] = True
            status, note = classify(parsed, code)
            rec.update(parsed)
            rec["status"] = status
            rec["status_note"] = note
            rows.append(rec)
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dirs", nargs="+", required=True)
    ap.add_argument("--pattern", default="*.inp")
    ap.add_argument("--json", default=None)
    ap.add_argument("--phase", type=int, default=21)
    args = ap.parse_args(argv)

    rows = collect(args.dirs, args.pattern)
    if args.json:
        dest = ROOT / args.json
        dest.parent.mkdir(parents=True, exist_ok=True)
        summary = {
            "phase": args.phase,
            "collector": "phase21_collect_cp2k.py",
            "n_runs": len(rows),
            "n_executed": sum(1 for r in rows if r["status"] != "NOT_RUN"),
            "counts": {s: sum(1 for r in rows if r["status"] == s) for s in STATUSES},
            "runs": rows,
        }
        dest.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    for r in rows:
        print(f"[{r['status']}] {Path(r['input']).name} "
              f"E={r.get('geo_opt_final_energy_Ha') or r.get('energy_Ha')} "
              f"steps={r.get('geo_opt_steps')} "
              f"max_dr={r.get('geo_opt_max_dr')} rms_dr={r.get('geo_opt_rms_dr')} "
              f"max_f={r.get('geo_opt_max_force')} rms_f={r.get('geo_opt_rms_force')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
