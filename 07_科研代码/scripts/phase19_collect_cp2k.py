#!/usr/bin/env python
"""Phase 19 CP2K result collector: strict status classification + BSSE parsing.

Why this exists
---------------
Phase 18's ``phase18_collect_cp2k.py`` collapsed every non-converged or aborted
run into ``FAILED`` and treated any ``[ABORT]`` as if it could be a memory
fault.  It also had no BSSE support at all: a ``RUN_TYPE BSSE`` output contains
no ``ENERGY| Total FORCE_EVAL`` line, so the Phase 18 parser silently reported
``energy_Ha = None`` for a successful counterpoise run.

Phase 19 therefore separates:

===============  ==========================================================
status           meaning
===============  ==========================================================
NOT_RUN          no ``.out`` next to the input
INPUT_ERROR      CP2K rejected the input (unknown keyword/section, parsing)
SCF_NOT_CONVERGED  the run finished its SCF budget without meeting EPS_SCF
CP2K_ABORT       CP2K raised ``[ABORT]`` for a non-input, non-memory reason
MPI_ABORT        the process tree was torn down by ``MPI_Abort``
SEGFAULT         a real invalid-memory-access was reported (SIGSEGV / exit 139)
OK_ENERGY        single point completed
OK_GEO_OPT       geometry optimisation completed (converged, not step-limited)
OK_VIBRATIONAL   vibrational analysis completed
OK_BSSE          counterpoise completed, all sub-SCFs converged
===============  ==========================================================

BSSE parsing is verified against the real CP2K 2026.2 water-dimer output
(``04_MOF_MCOF/Phase18_DFT/method_validation/water_dimer_bsse.out``): the run
prints five SCF blocks labelled ``BSSE CALCULATION FRAGMENT CONF: ab FRAGMENT
SUBCONF: cd``, where ``SUBCONF`` masks the fragments that carry real charges and
``CONF`` masks the fragments whose basis functions are present.  The closing
``BSSE RESULTS`` table only carries six decimals, so every number is recomputed
from the per-block ``Total energy:`` lines and cross-checked against the table.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HARTREE_TO_KCAL = 627.5094740631

STATUSES = ("NOT_RUN", "INCOMPLETE", "INPUT_ERROR", "SCF_NOT_CONVERGED", "CP2K_ABORT",
            "MPI_ABORT", "SEGFAULT", "OK_ENERGY", "OK_GEO_OPT", "OK_VIBRATIONAL",
            "OK_BSSE", "OPERATOR_STOP")

_FLOAT = r"[-+]?\d+\.\d+(?:[eEdD][-+]?\d+)?"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _float(text: str) -> float:
    return float(text.replace("D", "E").replace("d", "e"))


# --------------------------------------------------------------------------- #
# failure taxonomy
# --------------------------------------------------------------------------- #
INPUT_ERROR_PATTERNS = (
    r"unknown subsection",
    r"unknown keyword",
    r"input_parsing\.F",
    r"invalid keyword",
    r"is not recognized",
    r"section .* was not found",
)


def classify_failure(text: str, exit_code) -> tuple[str, str]:
    """Return (status, evidence).  Never guesses a memory fault from ``[ABORT]``."""
    low = text
    for pat in INPUT_ERROR_PATTERNS:
        m = re.search(pat, low, re.IGNORECASE)
        if m:
            detail = ""
            mm = re.search(r"unknown subsection\s+(\S+)\s+of section\s+(\S+)", low)
            if mm:
                detail = f"{mm.group(1)} in {mm.group(2)}"
            else:
                mm = re.search(r"unknown keyword\s+(\S+)", low)
                if mm:
                    detail = mm.group(1)
            return "INPUT_ERROR", (detail or m.group(0))
    if re.search(r"\bSIGSEGV\b|segmentation fault|SIGBUS|invalid memory reference", low,
                 re.IGNORECASE) or exit_code == 139:
        return "SEGFAULT", "SIGSEGV / segmentation fault / exit 139"
    if re.search(r"application called MPI_Abort", low, re.IGNORECASE) or exit_code == 134:
        return "MPI_ABORT", "application called MPI_Abort"
    # CP2K raises [ABORT] for a non-converged SCF as well; that is a convergence
    # failure, never a crash and never a memory fault.
    if re.search(r"SCF run NOT converged", low):
        return "SCF_NOT_CONVERGED", "CP2K [ABORT]: SCF run NOT converged"
    if re.search(r"\[ABORT\]", low):
        return "CP2K_ABORT", "CP2K [ABORT] without input/memory signature"
    if exit_code in (130, 143):
        return ("OPERATOR_STOP",
                "terminated by SIGTERM/SIGINT (manually stopped run, not a CP2K failure)")
    return "FAILED", "non-zero exit without a recognised CP2K signature"


# --------------------------------------------------------------------------- #
# generic parsing
# --------------------------------------------------------------------------- #
def parse_out(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    rec = {
        "output": _rel(path),
        "output_sha256": sha256(path),
        "output_bytes": path.stat().st_size,
        "run_type": None,
        "cp2k_version": None,
        "revision": None,
        "started_at": None,
        "host": None,
        "scf_converged": False,
        "scf_steps": None,
        "energy_Ha": None,
        "dispersion_Ha": None,
        "homo_Ha": None,
        "lumo_Ha": None,
        "homo_lumo_gap_Ha": None,
        "geo_opt_completed": False,
        "geo_opt_steps": None,
        "geo_opt_max_force": None,
        "geo_opt_rms_force": None,
        "geo_opt_hit_max_iter": False,
        "geo_opt_initial_energy_Ha": None,
        "geo_opt_final_energy_Ha": None,
        "n_imaginary_frequencies": None,
        "zpe_Ha": None,
        "vibrational_completed": False,
        "n_scf_blocks": 0,
        "bsse": None,
        "aborted": False,
        "failure_kind": None,
        "error": None,
    }
    m = re.search(r"CP2K\| version string:\s+CP2K version\s+(\S+)", text)
    if m:
        rec["cp2k_version"] = m.group(1)
    m = re.search(r"Source code revision\s+(\S+)", text)
    if m:
        rec["revision"] = m.group(1)
    m = re.search(r"GLOBAL\| Run type\s+(\S+)", text)
    if m:
        rec["run_type"] = m.group(1)
    m = re.search(r"PROGRAM STARTED AT\s+(\S+ \S+)", text)
    if m:
        rec["started_at"] = m.group(1)
    m = re.search(r"PROGRAM STARTED ON\s+(\S+)", text)
    if m:
        rec["host"] = m.group(1)

    scf_runs = re.findall(r"SCF run converged in\s+(\d+) steps", text)
    rec["n_scf_blocks"] = len(scf_runs)
    if scf_runs:
        rec["scf_converged"] = True
        rec["scf_steps"] = int(scf_runs[-1])
    if re.search(r"SCF run NOT converged", text):
        rec["scf_converged"] = False

    energies = re.findall(
        rf"ENERGY\| Total FORCE_EVAL \( QS \) energy \[hartree\]\s+({_FLOAT})", text)
    if energies:
        rec["energy_Ha"] = _float(energies[-1])
    else:
        # Anchored at line start: the closing BSSE table also prints
        # "CP-corrected Total energy:", which must never be taken as the QS total.
        totals = re.findall(rf"^\s*Total energy:\s+({_FLOAT})", text, re.MULTILINE)
        if totals:
            rec["energy_Ha"] = _float(totals[-1])
    m = re.findall(rf"Dispersion energy:\s+({_FLOAT})", text)
    if m:
        rec["dispersion_Ha"] = _float(m[-1])
    m = re.search(rf"HOMO\s+energy:\s+({_FLOAT})", text)
    if m:
        rec["homo_Ha"] = _float(m.group(1))
    m = re.search(rf"LUMO\s+energy:\s+({_FLOAT})", text)
    if m:
        rec["lumo_Ha"] = _float(m.group(1))
    m = re.search(rf"HOMO - LUMO gap:\s+({_FLOAT})", text)
    if m:
        rec["homo_lumo_gap_Ha"] = _float(m.group(1))

    if "GEOMETRY OPTIMIZATION COMPLETED" in text:
        rec["geo_opt_completed"] = True
    if "MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED" in text:
        rec["geo_opt_hit_max_iter"] = True
        rec["geo_opt_completed"] = False
    steps = re.findall(r"Information: Optimization step\s+(\d+)", text)
    if steps:
        rec["geo_opt_steps"] = int(steps[-1])
    m = re.findall(rf"MAXIMUM ATOMIC FORCE \[a\.u\.\]\s+({_FLOAT})", text)
    if m:
        rec["geo_opt_max_force"] = _float(m[-1])
    m = re.findall(rf"RMS ATOMIC FORCE \[a\.u\.\]\s+({_FLOAT})", text)
    if m:
        rec["geo_opt_rms_force"] = _float(m[-1])
    info = re.findall(rf"Informations at step\s+\d+:\s*\n.*?Total Energy\s+({_FLOAT})",
                      text, re.DOTALL)
    if info:
        rec["geo_opt_final_energy_Ha"] = _float(info[-1])

    if "VIBRATIONAL ANALYSIS" in text or "Vibrational analysis" in text:
        if re.search(r"VIBRATIONAL ANALYSIS\|.*completed", text, re.IGNORECASE) or \
                re.search(r"Sum of electronic and zero-point energies", text):
            rec["vibrational_completed"] = True
    m = re.search(r"Number of imaginary frequencies:\s*(\d+)", text)
    if m:
        rec["n_imaginary_frequencies"] = int(m.group(1))
    m = re.search(rf"Zero-point energy\s*\[?(?:a\.u\.|hartree)\]?\s*:?\s*({_FLOAT})",
                  text, re.IGNORECASE)
    if m:
        rec["zpe_Ha"] = _float(m.group(1))

    if rec["run_type"] == "BSSE":
        rec["bsse"] = parse_bsse(text)
    return rec


def _parse_bsse_blocks(text: str):
    """Return [(conf_mask, subconf_mask, energy_Ha, scf_steps, converged), ...]."""
    header = re.compile(
        r"BSSE CALCULATION\s+FRAGMENT CONF:\s*(\d+)\s+FRAGMENT SUBCONF:\s*(\d+)")
    marks = [(m.start(), m.group(1), m.group(2)) for m in header.finditer(text)]
    blocks = []
    for i, (pos, conf, subconf) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        chunk = text[pos:end]
        totals = re.findall(rf"^\s*Total energy:\s+({_FLOAT})", chunk, re.MULTILINE)
        steps = re.findall(r"SCF run converged in\s+(\d+) steps", chunk)
        failed = bool(re.search(r"SCF run NOT converged", chunk))
        blocks.append({
            "conf": conf, "subconf": subconf,
            "energy_Ha": _float(totals[-1]) if totals else None,
            "scf_steps": int(steps[-1]) if steps else None,
            "converged": bool(steps) and not failed,
        })
    return blocks


def parse_bsse(text: str) -> dict:
    """Counterpoise bookkeeping for an arbitrary number of fragments."""
    blocks = _parse_bsse_blocks(text)
    out = {
        "blocks": blocks,
        "n_fragments": len(blocks[0]["conf"]) if blocks else None,
        "fragment_energies_Ha": [],
        "fragment_ghost_energies_Ha": [],
        "complex_energy_Ha": None,
        "one_body_contributions_Ha": [],
        "two_body_contribution_Ha": None,
        "bsse_correction_Ha": None,
        "bsse_correction_kcal": None,
        "int_uncorrected_Ha": None,
        "int_uncorrected_kcal": None,
        "int_cp_corrected_Ha": None,
        "int_cp_corrected_kcal": None,
        "cp_corrected_total_energy_Ha": None,
        "printed": {},
        "consistency": {},
        "complete": False,
        "notes": [],
    }
    if not blocks:
        out["notes"].append("no BSSE CALCULATION blocks found")
        return out
    n = len(blocks[0]["conf"])
    out["n_fragments"] = n
    full = "1" * n

    by_key = {}
    for b in blocks:
        by_key[(b["conf"], b["subconf"])] = b
    energies = {}
    for key, b in by_key.items():
        if b["energy_Ha"] is not None:
            energies[key] = b["energy_Ha"]

    frag_own = [energies.get(("0" * i + "1" + "0" * (n - 1 - i),) * 2) for i in range(n)]
    frag_ghost = [energies.get((full, "0" * i + "1" + "0" * (n - 1 - i))) for i in range(n)]
    complex_e = energies.get((full, full))

    out["fragment_energies_Ha"] = frag_own
    out["fragment_ghost_energies_Ha"] = frag_ghost
    out["complex_energy_Ha"] = complex_e

    all_converged = all(b["converged"] for b in blocks)
    have_all = all(v is not None for v in frag_own + frag_ghost) and complex_e is not None
    if not have_all:
        out["notes"].append("missing BSSE sub-run energy")
        return out

    # CP2K's closing table reports, for each fragment, the fragment energy in
    # its own basis as a "1-body contribution"; the "2-body contribution" is
    # (CP-corrected total energy) - sum(1-body), i.e. the counterpoise-corrected
    # interaction energy.  The uncorrected interaction energy is not printed and
    # is recomputed here explicitly so the two can never be confused.
    one_body = list(frag_own)
    bsse_terms = [g - f for g, f in zip(frag_ghost, frag_own)]
    bsse_correction = -sum(bsse_terms)          # positive: CP weakens attraction
    int_uncorr = complex_e - sum(frag_own)
    int_cp = complex_e - sum(frag_ghost)
    cp_total = complex_e - sum(bsse_terms)
    out.update({
        "one_body_contributions_Ha": one_body,
        "two_body_contribution_Ha": cp_total - sum(frag_own),
        "bsse_correction_Ha": bsse_correction,
        "bsse_correction_kcal": bsse_correction * HARTREE_TO_KCAL,
        "int_uncorrected_Ha": int_uncorr,
        "int_uncorrected_kcal": int_uncorr * HARTREE_TO_KCAL,
        "int_cp_corrected_Ha": int_cp,
        "int_cp_corrected_kcal": int_cp * HARTREE_TO_KCAL,
        "cp_corrected_total_energy_Ha": cp_total,
    })

    m = re.search(rf"CP-corrected Total energy:\s+({_FLOAT})", text)
    if m:
        out["printed"]["cp_corrected_total_energy_Ha"] = _float(m.group(1))
    ones = re.findall(rf"1-body contribution:\s+({_FLOAT})", text)
    if ones:
        out["printed"]["one_body_contributions_Ha"] = [_float(v) for v in ones]
    m = re.search(rf"2-body contribution:\s+({_FLOAT})", text)
    if m:
        out["printed"]["two_body_contribution_Ha"] = _float(m.group(1))
    m = re.search(rf"BSSE-free interaction energy:\s+({_FLOAT})", text)
    if m:
        out["printed"]["bsse_free_interaction_energy_Ha"] = _float(m.group(1))

    # Cross-check recomputed numbers against the six-decimal printed table.
    tol = 2.0e-6
    checks = {}
    if "cp_corrected_total_energy_Ha" in out["printed"]:
        checks["cp_corrected_total_matches_printed"] = (
            abs(out["cp_corrected_total_energy_Ha"]
                - out["printed"]["cp_corrected_total_energy_Ha"]) <= tol)
    if "bsse_free_interaction_energy_Ha" in out["printed"]:
        checks["bsse_free_matches_recomputed_cp"] = (
            abs(out["int_cp_corrected_Ha"]
                - out["printed"]["bsse_free_interaction_energy_Ha"]) <= tol)
    if "two_body_contribution_Ha" in out["printed"]:
        checks["two_body_matches_recomputed_cp"] = (
            abs(out["two_body_contribution_Ha"]
                - out["printed"]["two_body_contribution_Ha"]) <= tol)
    if out["printed"].get("one_body_contributions_Ha"):
        checks["one_body_matches_fragment_energies"] = all(
            abs(a - b) <= tol for a, b in zip(out["printed"]["one_body_contributions_Ha"],
                                              frag_own))
    checks["bie_is_not_fragment_energy"] = (
        abs(out["int_uncorrected_Ha"] - min(frag_own)) > 1.0e-2)
    out["consistency"] = checks
    out["complete"] = all_converged and all(checks.values()) if checks else all_converged
    if not all_converged:
        out["notes"].append("at least one BSSE sub-SCF did not converge")
    if checks and not all(checks.values()):
        out["notes"].append("printed BSSE table disagrees with recomputed energies")
    return out


# --------------------------------------------------------------------------- #
# classification
# --------------------------------------------------------------------------- #
def classify(rec: dict, exit_code) -> tuple[str, str]:
    text_note = ""
    if rec.get("failure_kind"):
        return rec["failure_kind"], rec.get("error") or ""
    run_type = rec.get("run_type")
    if run_type == "BSSE":
        b = rec.get("bsse") or {}
        if b.get("complete"):
            return "OK_BSSE", ""
        if not any(x.get("converged") for x in (b.get("blocks") or [])) or \
                not rec["scf_converged"]:
            return "SCF_NOT_CONVERGED", "BSSE sub-run SCF not converged"
        return "CP2K_ABORT", "; ".join(b.get("notes") or ["BSSE incomplete"])
    if run_type in ("VIBRATIONAL_ANALYSIS",):
        if rec["vibrational_completed"] and rec["scf_converged"]:
            return "OK_VIBRATIONAL", ""
        return "SCF_NOT_CONVERGED", "vibrational analysis did not complete"
    if rec["geo_opt_completed"]:
        return "OK_GEO_OPT", ""
    if run_type == "GEO_OPT" and rec["geo_opt_hit_max_iter"]:
        return "CP2K_ABORT", "geometry optimisation hit MAX_ITER without converging"
    if rec["scf_converged"] and rec["energy_Ha"] is not None:
        return "OK_ENERGY", ""
    if rec["n_scf_blocks"] and not rec["scf_converged"]:
        return "SCF_NOT_CONVERGED", "SCF run NOT converged"
    if exit_code is None:
        return "INCOMPLETE", "output present but the process has not written an exit code"
    return "CP2K_ABORT", "run ended without a converged SCF"


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(path).replace("\\", "/")


def collect(dirs, pattern="*.inp") -> list:
    rows = []
    for d in dirs:
        d = Path(d)
        if not d.is_absolute():
            d = ROOT / d
        if not d.exists():
            continue
        for inp in sorted(d.rglob(pattern)):
            rec = {"input": _rel(inp), "input_sha256": sha256(inp),
                   "status": "NOT_RUN", "exit_code": None, "status_note": ""}
            code_file = inp.with_suffix(".exit_code")
            if code_file.exists():
                try:
                    rec["exit_code"] = int(code_file.read_text().strip())
                except ValueError:
                    rec["exit_code"] = None
            res_file = inp.with_suffix(".resources")
            if res_file.exists():
                for line in res_file.read_text(encoding="utf-8").splitlines():
                    if "=" in line:
                        k, v = line.split("=", 1)
                        rec[f"res_{k.strip()}"] = v.strip()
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
                failure_kind, evidence = classify_failure(text, code)
                if failure_kind != "FAILED" or code not in (None, 0):
                    parsed["failure_kind"] = failure_kind
                    parsed["error"] = evidence
                    parsed["aborted"] = True
            status, note = classify(parsed, code)
            rec.update(parsed)
            rec["status"] = status
            rec["status_note"] = note
            rows.append(rec)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dirs", nargs="+", required=True)
    ap.add_argument("--pattern", default="*.inp")
    ap.add_argument("--csv", default=None)
    ap.add_argument("--json", default=None)
    ap.add_argument("--phase", type=int, default=19)
    args = ap.parse_args(argv)

    rows = collect(args.dirs, args.pattern)
    fields = ["input", "status", "status_note", "run_type", "exit_code",
              "cp2k_version", "revision", "scf_converged", "scf_steps",
              "n_scf_blocks", "energy_Ha", "dispersion_Ha", "homo_Ha", "lumo_Ha",
              "homo_lumo_gap_Ha", "geo_opt_completed", "geo_opt_hit_max_iter",
              "geo_opt_steps", "geo_opt_max_force", "geo_opt_rms_force",
              "geo_opt_final_energy_Ha", "vibrational_completed",
              "n_imaginary_frequencies", "zpe_Ha", "bsse_complete",
              "bsse_correction_kcal", "int_uncorrected_kcal",
              "int_cp_corrected_kcal", "failure_kind", "error", "started_at",
              "host", "input_sha256", "output", "output_sha256", "output_bytes",
              "res_wall_seconds", "res_peak_rss_mb"]
    flat = []
    for r in rows:
        row = dict(r)
        b = r.get("bsse") or {}
        row["bsse_complete"] = b.get("complete")
        row["bsse_correction_kcal"] = b.get("bsse_correction_kcal")
        row["int_uncorrected_kcal"] = b.get("int_uncorrected_kcal")
        row["int_cp_corrected_kcal"] = b.get("int_cp_corrected_kcal")
        flat.append(row)

    if args.csv:
        dest = ROOT / args.csv
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(flat)
    if args.json:
        dest = ROOT / args.json
        dest.parent.mkdir(parents=True, exist_ok=True)
        summary = {
            "phase": args.phase,
            "n_runs": len(rows),
            "n_executed": sum(1 for r in rows if r["status"] != "NOT_RUN"),
            "counts": {s: sum(1 for r in rows if r["status"] == s) for s in STATUSES},
            "runs": rows,
        }
        dest.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    for r in rows:
        print(f"[{r['status']}] {Path(r['input']).name} "
              f"E={r.get('energy_Ha')} scf={r.get('scf_steps')} "
              f"note={r.get('status_note') or '-'}")
    print(f"runs={len(rows)} executed={sum(1 for r in rows if r['status'] != 'NOT_RUN')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
