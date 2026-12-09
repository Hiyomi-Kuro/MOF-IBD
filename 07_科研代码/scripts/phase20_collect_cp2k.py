#!/usr/bin/env python
"""Phase 20 CP2K collector: completion-aware status classification.

Why Phase 20 exists
-------------------
Phase 19's ``collect_cp2k.py`` classified the *last* SCF result, not the run as a
whole.  The neutral UPA ``GEO_OPT`` that was interrupted after two completed
geometry steps was therefore recorded as ``OK_ENERGY``: its SCF had converged,
``geo_opt_completed`` was false, and nothing else was checked.  It also parsed
the step counter with ``Information: Optimization step``, a string that CP2K
2026.2 never prints - the real output uses ``OPTIMIZATION STEP:     1`` and
``OPT| Step number  0``.

Phase 20 keeps every Phase 19 status and adds two:

========================  ====================================================
status                    meaning
========================  ====================================================
OK_GEO_OPT                ``GEOMETRY OPTIMIZATION COMPLETED`` was printed
GEO_OPT_NOT_CONVERGED     ``MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED``
VIBRATIONAL_INCOMPLETE    vibrational run ended without a frequency table
INCOMPLETE                output present, process never wrote an exit code
OPERATOR_STOP             SIGTERM/SIGINT (exit 143/130) before completion
========================  ====================================================

The invariant that Phase 19 violated is enforced structurally: a ``GEO_OPT``
run can only be ``OK_GEO_OPT`` when the completion marker is present.  It can
never fall through to ``OK_ENERGY``.

Geometry-step parsing (verified against the real Phase 19 output)
----------------------------------------------------------------
::

    OPT| Step number                                                              0
    OPT| Total energy [hartree]                                     -255.6329000513
    OPT| Maximum gradient                                              0.0177484882
    OPT| RMS gradient                                                  0.0045006452
    --------------------------
    OPTIMIZATION STEP:      1
    --------------------------

``OPT| Step number N`` is the *completed* geometry step N.  ``OPTIMIZATION
STEP: N+1`` means step N+1 was started.  The last ``ENERGY| Total FORCE_EVAL``
line may belong to a step that never completed, so it is stored separately as
``geo_opt_last_scf_energy_Ha`` and is never reported as the optimised energy.

BSSE parsing is imported unchanged from ``phase19_collect_cp2k`` so the Phase 19
water-dimer regression (3.643 / +0.107 / 3.750 kcal/mol) keeps guarding the
same code path.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

import phase19_collect_cp2k as p19

ROOT = Path(__file__).resolve().parents[2]
HARTREE_TO_KCAL = p19.HARTREE_TO_KCAL
_FLOAT = r"[-+]?\d+\.\d+(?:[eEdD][-+]?\d+)?"

STATUSES = (
    "NOT_RUN", "INCOMPLETE", "INPUT_ERROR", "SCF_NOT_CONVERGED", "CP2K_ABORT",
    "MPI_ABORT", "SEGFAULT", "OK_ENERGY", "OK_GEO_OPT", "GEO_OPT_NOT_CONVERGED",
    "OK_VIBRATIONAL", "VIBRATIONAL_INCOMPLETE", "OK_BSSE", "OPERATOR_STOP",
)

sha256 = p19.sha256
_float = p19._float


# --------------------------------------------------------------------------- #
# geometry optimisation parsing
# --------------------------------------------------------------------------- #
def parse_opt_blocks(text: str) -> list:
    """Return the ``OPT| Step number`` report blocks, in file order.

    Each block is the text between one ``OPT| Step number`` header and the next
    header (or end of file), so the gradient lines that follow a step belong to
    that step.
    """
    marks = [(m.start(), int(m.group(1)))
             for m in re.finditer(r"OPT\|\s*Step number\s+(\d+)", text)]
    blocks = []
    for i, (pos, step) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        chunk = text[pos:end]
        rec = {"step": step, "energy_Ha": None, "max_gradient": None,
               "rms_gradient": None, "time_s": None, "peak_memory_MiB": None}
        m = re.search(rf"OPT\|\s*Total energy \[hartree\]\s+({_FLOAT})", chunk)
        if m:
            rec["energy_Ha"] = _float(m.group(1))
        m = re.search(rf"OPT\|\s*Maximum gradient\s+({_FLOAT})", chunk)
        if m:
            rec["max_gradient"] = _float(m.group(1))
        m = re.search(rf"OPT\|\s*RMS gradient\s+({_FLOAT})", chunk)
        if m:
            rec["rms_gradient"] = _float(m.group(1))
        m = re.search(rf"OPT\|\s*Used time \[s\]\s+({_FLOAT})", chunk)
        if m:
            rec["time_s"] = _float(m.group(1))
        # CP2K prints this as an integer number of MiB (no decimal point).
        m = re.search(r"OPT\|\s*Estimated peak process memory(?: after this step)? "
                      r"\[MiB\]\s+(\d+(?:\.\d+)?)", chunk)
        if m:
            rec["peak_memory_MiB"] = _float(m.group(1))
        blocks.append(rec)
    return blocks


def parse_scf_blocks(text: str) -> list:
    """Return ``[{"steps": n, "energy_Ha": e}, ...]`` for every converged SCF.

    The energy is taken from the ``Total energy:`` summary that follows each
    ``*** SCF run converged in N steps ***`` line.  This works even when the
    process died before CP2K printed the ``ENERGY| Total FORCE_EVAL`` line.
    """
    marks = [m.start() for m in re.finditer(r"SCF run converged in\s+(\d+) steps", text)]
    out = []
    for i, pos in enumerate(marks):
        end = marks[i + 1] if i + 1 < len(marks) else len(text)
        chunk = text[pos:end]
        m = re.search(rf"SCF run converged in\s+(\d+) steps", chunk)
        steps = int(m.group(1)) if m else None
        e = re.search(rf"^\s*Total energy:\s+({_FLOAT})", chunk, re.MULTILINE)
        out.append({"steps": steps, "energy_Ha": _float(e.group(1)) if e else None})
    return out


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
        rec["geo_opt_max_force"] = last["max_gradient"]
        rec["geo_opt_rms_force"] = last["rms_gradient"]
        rec["geo_opt_last_completed_step"] = last["step"]
        rec["geo_opt_cp2k_peak_memory_MiB"] = last["peak_memory_MiB"]

    # Legacy layout (pre-2026 CP2K): "Information: Optimization step N" plus
    # "Informations at step N".  Kept so old archives still parse.
    if not blocks:
        legacy = [int(v) for v in re.findall(r"Information: Optimization step\s+(\d+)", text)]
        if legacy:
            rec["geo_opt_steps"] = max(legacy)
        info = re.findall(rf"Informations at step\s+\d+:\s*\n.*?Total Energy\s+({_FLOAT})",
                          text, re.DOTALL)
        if info:
            rec["geo_opt_final_energy_Ha"] = _float(info[-1])

    # Older label used for the same quantity.
    if rec["geo_opt_max_force"] is None:
        m = re.findall(rf"MAXIMUM ATOMIC FORCE \[a\.u\.\]\s+({_FLOAT})", text)
        if m:
            rec["geo_opt_max_force"] = _float(m[-1])
    if rec["geo_opt_rms_force"] is None:
        m = re.findall(rf"RMS ATOMIC FORCE \[a\.u\.\]\s+({_FLOAT})", text)
        if m:
            rec["geo_opt_rms_force"] = _float(m[-1])

    # Force convergence limits printed by the final OPT block.
    lim = re.findall(rf"OPT\|\s*Convergence limit for (?:maximum|RMS) gradient\s+({_FLOAT})", text)
    rec["geo_opt_force_limits"] = [_float(v) for v in lim[-2:]] if lim else []

    # Energy of the last SCF block.  In the interrupted Phase 19 run the third
    # SCF converged (Total energy: -255.6422310901) but the following ENERGY|
    # line was never printed, so the SCF summary - not ENERGY| - is the reliable
    # source.  It is still *not* an optimised-step energy.
    scf = parse_scf_blocks(text)
    rec["scf_block_energies_Ha"] = [b["energy_Ha"] for b in scf]
    if scf and scf[-1]["energy_Ha"] is not None:
        rec["geo_opt_last_scf_energy_Ha"] = scf[-1]["energy_Ha"]

    rec["geo_opt_converged"] = bool(
        rec["geo_opt_completed"]
        and rec["geo_opt_max_force"] is not None
        and rec["geo_opt_force_limits"]
        and rec["geo_opt_max_force"] <= max(rec["geo_opt_force_limits"]))


# --------------------------------------------------------------------------- #
# vibrational parsing
# --------------------------------------------------------------------------- #
def parse_vibrational(text: str, rec: dict) -> None:
    """Conservative vibrational completion detection.

    No 46-atom Hessian has been run on this machine yet, so this parser is
    deliberately strict: a run counts as complete only when a frequency table
    with at least one real mode *and* the CP2K summary of the analysis are both
    present.  An inconclusive output is ``VIBRATIONAL_INCOMPLETE``, never
    ``SCF_NOT_CONVERGED`` and never ``OK_VIBRATIONAL``.
    """
    n_modes = 0
    header = re.search(r"Frequency\s*\(cm\^?-1\)", text, re.IGNORECASE)
    if header:
        tail = text[header.end():]
        stop = re.search(r"Sum of electronic and zero-point", tail)
        if stop:
            tail = tail[:stop.start()]
        # Mode rows look like "     1    3456.78    12.34" regardless of the
        # VIB| prefix, so count rows that begin with an integer index followed
        # by a decimal number.
        n_modes = sum(1 for line in tail.splitlines()
                      if re.match(r"\s*(?:VIB\|\s*)?\d+\s+[-+]?\d+\.\d+", line))
    rec["n_frequencies_parsed"] = n_modes

    summary = bool(re.search(r"Sum of electronic and zero-point energies", text)
                   or re.search(r"VIBRATIONAL ANALYSIS\|.*(?:completed|done)",
                                text, re.IGNORECASE))
    rec["vibrational_summary_found"] = summary
    rec["vibrational_completed"] = bool(n_modes > 0 and summary
                                        and rec.get("scf_converged"))
    m = re.search(r"Number of imaginary frequencies:\s*(\d+)", text)
    if m:
        rec["n_imaginary_frequencies"] = int(m.group(1))
    m = re.search(rf"Zero-point energy\s*\[?(?:a\.u\.|hartree)\]?\s*:?\s*({_FLOAT})",
                  text, re.IGNORECASE)
    if m:
        rec["zpe_Ha"] = _float(m.group(1))


# --------------------------------------------------------------------------- #
# run-level parse
# --------------------------------------------------------------------------- #
def parse_out(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    rec = {
        "output": p19._rel(path),
        "output_sha256": sha256(path),
        "output_bytes": path.stat().st_size,
        "run_type": None, "cp2k_version": None, "revision": None,
        "started_at": None, "host": None,
        "scf_converged": False, "scf_steps": None, "n_scf_blocks": 0,
        "scf_not_converged": False,
        "energy_Ha": None, "dispersion_Ha": None,
        "homo_Ha": None, "lumo_Ha": None, "homo_lumo_gap_Ha": None,
        "geo_opt_completed": False, "geo_opt_hit_max_iter": False,
        "geo_opt_converged": False, "geo_opt_steps": None,
        "geo_opt_steps_completed": None, "geo_opt_steps_started": 0,
        "geo_opt_max_force": None, "geo_opt_rms_force": None,
        "geo_opt_force_limits": [],
        "geo_opt_initial_energy_Ha": None, "geo_opt_final_energy_Ha": None,
        "geo_opt_last_scf_energy_Ha": None,
        "n_frequencies_parsed": 0, "vibrational_summary_found": False,
        "n_imaginary_frequencies": None, "zpe_Ha": None,
        "vibrational_completed": False,
        "bsse": None, "aborted": False, "failure_kind": None, "error": None,
        # Crash/input signatures are recorded here so classify() can enforce
        # "a crashed run is never OK_*" even without the collect() wrapper.
        "has_input_error": any(re.search(p, text, re.IGNORECASE)
                               for p in p19.INPUT_ERROR_PATTERNS),
        "has_segv": bool(re.search(r"\bSIGSEGV\b|segmentation fault|SIGBUS",
                                   text, re.IGNORECASE)),
        "has_mpi_abort": bool(re.search(r"application called MPI_Abort",
                                        text, re.IGNORECASE)),
    }
    for key, pat, cast in (
            ("cp2k_version", r"CP2K\| version string:\s+CP2K version\s+(\S+)", str),
            ("revision", r"Source code revision\s+(\S+)", str),
            ("run_type", r"GLOBAL\| Run type\s+(\S+)", str),
            ("started_at", r"PROGRAM STARTED AT\s+(\S+ \S+)", str),
            ("host", r"PROGRAM STARTED ON\s+(\S+)", str)):
        m = re.search(pat, text)
        if m:
            rec[key] = cast(m.group(1))

    scf_runs = re.findall(r"SCF run converged in\s+(\d+) steps", text)
    rec["n_scf_blocks"] = len(scf_runs)
    rec["scf_converged"] = bool(scf_runs)
    if scf_runs:
        rec["scf_steps"] = int(scf_runs[-1])
    rec["scf_not_converged"] = bool(re.search(r"SCF run NOT converged", text))
    if rec["scf_not_converged"]:
        rec["scf_converged"] = False

    energies = re.findall(
        rf"ENERGY\| Total FORCE_EVAL \( QS \) energy \[hartree\]\s+({_FLOAT})", text)
    if energies:
        rec["energy_Ha"] = _float(energies[-1])
    else:
        totals = re.findall(rf"^\s*Total energy:\s+({_FLOAT})", text, re.MULTILINE)
        if totals:
            rec["energy_Ha"] = _float(totals[-1])
    m = re.findall(rf"Dispersion energy:\s+({_FLOAT})", text)
    if m:
        rec["dispersion_Ha"] = _float(m[-1])
    for key, pat in (("homo_Ha", r"HOMO\s+energy:\s+"),
                     ("lumo_Ha", r"LUMO\s+energy:\s+"),
                     ("homo_lumo_gap_Ha", r"HOMO - LUMO gap:\s+")):
        m = re.search(rf"{pat}({_FLOAT})", text)
        if m:
            rec[key] = _float(m.group(1))

    parse_geo_opt(text, rec)
    parse_vibrational(text, rec)

    if rec["run_type"] == "BSSE":
        rec["bsse"] = p19.parse_bsse(text)
    return rec


# --------------------------------------------------------------------------- #
# classification
# --------------------------------------------------------------------------- #
def classify(rec: dict, exit_code) -> tuple:
    if rec.get("failure_kind"):
        return rec["failure_kind"], rec.get("error") or ""
    if rec.get("has_input_error"):
        return "INPUT_ERROR", "CP2K rejected the input (unknown keyword/section)"
    if rec.get("has_segv") or exit_code == 139:
        return "SEGFAULT", "SIGSEGV / segmentation fault / exit 139"
    if rec.get("has_mpi_abort") or exit_code == 134:
        return "MPI_ABORT", "application called MPI_Abort"

    run_type = rec.get("run_type")
    completed = rec.get("geo_opt_completed")

    # Operator interruption wins over every "not finished" bucket, but never
    # over a run that actually printed its completion marker.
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
        if rec["geo_opt_completed"]:
            return "OK_GEO_OPT", ""
        if rec["scf_not_converged"]:
            return "SCF_NOT_CONVERGED", "geometry optimisation stopped by a non-converged SCF"
        if rec["geo_opt_hit_max_iter"]:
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

    # ENERGY / ENERGY_FORCE and anything unlabelled.
    if rec["scf_converged"] and rec["energy_Ha"] is not None:
        return "OK_ENERGY", ""
    if rec["n_scf_blocks"] and not rec["scf_converged"]:
        return "SCF_NOT_CONVERGED", "SCF run NOT converged"
    if rec["scf_not_converged"]:
        return "SCF_NOT_CONVERGED", "SCF run NOT converged"
    if exit_code is None:
        return "INCOMPLETE", "output present but the process has not written an exit code"
    return "CP2K_ABORT", "run ended without a converged SCF"


# --------------------------------------------------------------------------- #
# resources
# --------------------------------------------------------------------------- #
RESOURCE_KEYS = ("cp2k_version", "binary_sha256", "input_sha256", "OMP_NUM_THREADS",
                 "started_utc", "finished_utc", "wall_seconds", "peak_rss_mb",
                 "peak_rss_source", "mem_available_start_mb", "mem_available_end_mb",
                 "mem_available_source", "swap_free_start_mb", "swap_free_end_mb",
                 "est_rss_mb", "exit_code")


def read_resources(base: Path) -> dict:
    out = {}
    for name in (base.with_suffix(".resources"), base.with_suffix(".run.txt")):
        if not name.exists():
            continue
        for line in name.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip()
            if k in RESOURCE_KEYS and k not in out:
                out[k] = v
    if "peak_rss_mb" not in out:
        out["peak_rss_mb"] = "RSS_UNAVAILABLE"
        out["peak_rss_source"] = "NO_RESOURCE_FILE"
    elif out["peak_rss_mb"] in ("0", ""):
        # 0 MB is physically impossible for a CP2K process; Phase 19 recorded it
        # when VmHWM could not be read.  Never reinterpret it as a measurement.
        out["peak_rss_mb"] = "RSS_UNAVAILABLE"
        out["peak_rss_source"] = out.get("peak_rss_source", "ZERO_IS_NOT_A_MEASUREMENT")
    return out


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
            rec.update({f"res_{k}": v for k, v in read_resources(inp.with_suffix("")).items()})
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


CSV_FIELDS = (
    "input", "status", "status_note", "run_type", "exit_code", "cp2k_version",
    "revision", "scf_converged", "scf_steps", "n_scf_blocks", "energy_Ha",
    "dispersion_Ha", "homo_Ha", "lumo_Ha", "homo_lumo_gap_Ha",
    "geo_opt_completed", "geo_opt_converged", "geo_opt_hit_max_iter",
    "geo_opt_steps", "geo_opt_steps_completed", "geo_opt_steps_started",
    "geo_opt_max_force", "geo_opt_rms_force", "geo_opt_initial_energy_Ha",
    "geo_opt_final_energy_Ha", "geo_opt_last_scf_energy_Ha",
    "n_frequencies_parsed", "vibrational_completed", "n_imaginary_frequencies",
    "zpe_Ha", "bsse_complete", "bsse_correction_kcal", "int_uncorrected_kcal",
    "int_cp_corrected_kcal", "failure_kind", "error", "started_at", "host",
    "input_sha256", "output", "output_sha256", "output_bytes",
    "res_cp2k_version", "res_binary_sha256", "res_OMP_NUM_THREADS",
    "res_started_utc", "res_finished_utc", "res_wall_seconds", "res_peak_rss_mb",
    "res_peak_rss_source", "res_mem_available_start_mb", "res_mem_available_end_mb",
    "res_swap_free_start_mb", "res_swap_free_end_mb", "res_exit_code",
)


def flatten(rows: list) -> list:
    flat = []
    for r in rows:
        row = dict(r)
        b = r.get("bsse") or {}
        row["bsse_complete"] = b.get("complete")
        row["bsse_correction_kcal"] = b.get("bsse_correction_kcal")
        row["int_uncorrected_kcal"] = b.get("int_uncorrected_kcal")
        row["int_cp_corrected_kcal"] = b.get("int_cp_corrected_kcal")
        flat.append(row)
    return flat


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dirs", nargs="+", required=True)
    ap.add_argument("--pattern", default="*.inp")
    ap.add_argument("--csv", default=None)
    ap.add_argument("--json", default=None)
    ap.add_argument("--phase", type=int, default=20)
    args = ap.parse_args(argv)

    rows = collect(args.dirs, args.pattern)
    flat = flatten(rows)

    if args.csv:
        dest = ROOT / args.csv
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
            w.writeheader()
            w.writerows(flat)
    if args.json:
        dest = ROOT / args.json
        dest.parent.mkdir(parents=True, exist_ok=True)
        summary = {
            "phase": args.phase,
            "collector": "phase20_collect_cp2k.py",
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
              f"scf={r.get('scf_steps')} steps={r.get('geo_opt_steps')} "
              f"note={r.get('status_note') or '-'}")
    print(f"runs={len(rows)} executed={sum(1 for r in rows if r['status'] != 'NOT_RUN')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
