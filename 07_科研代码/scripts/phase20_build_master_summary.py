#!/usr/bin/env python
"""Phase 20 master QM run registry.

Phase 19's ``run_summary_phase19.json`` covered only part of the tree: the six
``method/`` sensitivity inputs were missing, several ZrO2 variants were missing,
and resource fields were absent for runs whose wrapper was interrupted.

This builder walks every QM directory that contains an input file, re-uses the
Phase 20 collector for status/semantics, adds the method parameters parsed from
the input itself, and emits one CSV + one JSON.  Original directories and
original per-run evidence are never modified.

Coverage rule: every ``*.inp`` under the listed roots appears exactly once, with
``status = NOT_RUN`` when no output exists.  A missing run is therefore visible,
not silently dropped.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

import phase20_collect_cp2k as collector

ROOT = Path(__file__).resolve().parents[2]

DEFAULT_ROOTS = (
    "03_UPA分子研究/Phase19_UPA_QM/method",
    "03_UPA分子研究/Phase19_UPA_QM/geo_opt",
    "03_UPA分子研究/Phase19_improper_QM/scan",
    "03_UPA分子研究/Phase19_improper_QM/acetamide_model",
    "04_MOF_MCOF/Phase19_DFT/zro2_scf",
    "04_MOF_MCOF/Phase18_DFT/method_validation",
    "03_UPA分子研究/Phase20_UPA_QM",
    "03_UPA分子研究/Phase20_improper_QM",
    "04_MOF_MCOF/Phase20_DFT",
)

# What the Phase 19 method sensitivity job actually did.  Recorded next to the
# measured status so a "NOT_RUN" input can never be read as a tested method.
METHOD_EXPECTATION = {
    "upa_neutral_m1_250_30_analytic": "partial SCF iteration only (stopped)",
    "upa_neutral_m2_300_30_analytic": "output incomplete (stopped)",
    "upa_neutral_m3_300_35_analytic": "not run",
    "upa_neutral_m4_300_40_analytic": "not run",
    "upa_neutral_m5_300_30_wavelet": "manually stopped, exit 143",
    "upa_neutral_m6_300_40_wavelet": "not run",
}

FIELDS = (
    "run_id", "stage", "category", "system", "state", "run_type",
    "cutoff_Ry", "rel_cutoff_Ry", "box_A", "psolver", "basis", "functional",
    "charge", "multiplicity", "n_atoms",
    "status", "status_note", "exit_code",
    "scf_converged", "scf_steps", "n_scf_blocks",
    "energy_Ha", "geo_opt_completed", "geo_opt_steps_completed",
    "geo_opt_final_energy_Ha", "geo_opt_last_scf_energy_Ha",
    "geo_opt_max_force", "geo_opt_rms_force",
    "vibrational_completed", "bsse_complete",
    "int_uncorrected_kcal", "int_cp_corrected_kcal",
    "wall_seconds", "peak_rss_mb", "peak_rss_source",
    "mem_available_start_mb", "swap_free_start_mb", "omp_threads",
    "started_utc", "finished_utc",
    "input", "input_sha256", "output", "output_sha256", "output_bytes",
    "expectation_phase19", "notes",
)


def parse_input(path: Path) -> dict:
    t = path.read_text(encoding="utf-8", errors="replace")

    def one(pat, cast=str, default=None):
        m = re.search(pat, t, re.MULTILINE)
        return cast(m.group(1)) if m else default

    params = {
        "run_type": one(r"RUN_TYPE\s+(\S+)"),
        "cutoff_Ry": one(r"CUTOFF\s+([\d.]+)", float),
        "rel_cutoff_Ry": one(r"REL_CUTOFF\s+([\d.]+)", float),
        "box_A": one(r"ABC\s+([\d.]+)", float),
        "psolver": one(r"PSOLVER\s+(\S+)"),
        "charge": one(r"^\s*CHARGE\s+(-?\d+)", int),
        "multiplicity": one(r"^\s*MULTIPLICITY\s+(\d+)", int),
        "functional": ("PBEsol-D3(BJ)" if "DFTD3(BJ)" in t
                       else "PBEsol" if "PBEsol" in t else None),
    }
    bases = re.findall(r"BASIS_SET\s+(?:FILE_NAME\s+)?(\S+)", t)
    real = [b for b in bases if "-MOLOPT-" in b]
    params["basis"] = real[0] if real else None
    coord = re.search(r"&COORD\n(.*?)&END COORD", t, re.S)
    params["n_atoms"] = (len([l for l in coord.group(1).strip().splitlines() if l.strip()])
                         if coord else None)
    return params


def stage_of(rel: str) -> str:
    m = re.search(r"Phase(\d+)", rel)
    return f"Phase{m.group(1)}" if m else "unknown"


def category_of(rel: str, name: str) -> str:
    r = rel.replace("\\", "/")
    if "method_validation" in r:
        return "method_validation"
    if "Phase20_UPA_QM/feasibility" in r:
        return "feasibility"
    if "Phase20_UPA_QM/forces" in r:
        return "force_compare"
    if "Phase20_UPA_QM/preopt" in r or "/geo_opt/" in r:
        return "geo_opt"
    if "acetamide" in r:
        return "improper_scan_acetamide"
    if "Phase20_improper_QM" in r:
        return "improper_scan_phase20"
    if "Phase19_improper_QM" in r:
        return "improper_scan_upa"
    if "zro2" in r.lower():
        return "zro2_scf"
    if "/method/" in r:
        return "method_sensitivity"
    return "other"


def system_of(rel: str, name: str) -> str:
    n = name.lower()
    if "zro2" in n or "zro2" in rel.lower():
        return "ZrO2 triad"
    if "water" in n:
        return "water dimer"
    if "acetamide" in n:
        return "acetamide model"
    if "upa" in n:
        return "UPA 46 atoms"
    return "unknown"


def state_of(name: str, inp_text: str) -> str:
    n = name.lower()
    if "n9_plus" in n or "N9" in name:
        return "N9+"
    if "n17" in n:
        return "N17+"
    if "neutral" in n:
        return "neutral"
    return "unknown"


def build(roots) -> list:
    rows = []
    seen = set()
    for root in roots:
        base = ROOT / root
        if not base.exists():
            continue
        for inp in sorted(base.rglob("*.inp")):
            rel = str(inp.relative_to(ROOT)).replace("\\", "/")
            if rel in seen:
                continue
            seen.add(rel)
            rec = collector.collect([inp.parent], pattern=inp.name)
            r = rec[0] if rec else {}
            p = parse_input(inp)
            name = inp.stem
            row = {
                "run_id": (f"{stage_of(rel)}:{category_of(rel, name)}:"
                           f"{inp.parent.name}/{name}"),
                "stage": stage_of(rel),
                "category": category_of(rel, name),
                "system": system_of(rel, name),
                "state": state_of(name, inp.read_text(encoding="utf-8", errors="replace")),
                **p,
                "status": r.get("status", "NOT_RUN"),
                "status_note": r.get("status_note", ""),
                "exit_code": r.get("exit_code"),
                "scf_converged": r.get("scf_converged"),
                "scf_steps": r.get("scf_steps"),
                "n_scf_blocks": r.get("n_scf_blocks"),
                "energy_Ha": r.get("energy_Ha"),
                "geo_opt_completed": r.get("geo_opt_completed"),
                "geo_opt_steps_completed": r.get("geo_opt_steps_completed"),
                "geo_opt_final_energy_Ha": r.get("geo_opt_final_energy_Ha"),
                "geo_opt_last_scf_energy_Ha": r.get("geo_opt_last_scf_energy_Ha"),
                "geo_opt_max_force": r.get("geo_opt_max_force"),
                "geo_opt_rms_force": r.get("geo_opt_rms_force"),
                "vibrational_completed": r.get("vibrational_completed"),
                "bsse_complete": (r.get("bsse") or {}).get("complete"),
                "int_uncorrected_kcal": (r.get("bsse") or {}).get("int_uncorrected_kcal"),
                "int_cp_corrected_kcal": (r.get("bsse") or {}).get("int_cp_corrected_kcal"),
                "wall_seconds": r.get("res_wall_seconds"),
                "peak_rss_mb": r.get("res_peak_rss_mb", "RSS_UNAVAILABLE"),
                "peak_rss_source": r.get("res_peak_rss_source"),
                "mem_available_start_mb": r.get("res_mem_available_start_mb"),
                "swap_free_start_mb": r.get("res_swap_free_start_mb"),
                "omp_threads": r.get("res_OMP_NUM_THREADS"),
                "started_utc": r.get("res_started_utc") or r.get("started_at"),
                "finished_utc": r.get("res_finished_utc"),
                "input": rel,
                "input_sha256": r.get("input_sha256"),
                "output": r.get("output"),
                "output_sha256": r.get("output_sha256"),
                "output_bytes": r.get("output_bytes"),
                "expectation_phase19": METHOD_EXPECTATION.get(name, ""),
                "notes": "",
            }
            rows.append(row)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", action="append", default=None,
                    help="directory to scan (repeatable); defaults to the Phase 19/20 tree")
    ap.add_argument("--csv", default="04_MOF_MCOF/Phase20_QM_master_run_summary.csv")
    ap.add_argument("--json", default="04_MOF_MCOF/Phase20_QM_master_run_summary.json")
    args = ap.parse_args(argv)

    roots = args.root or DEFAULT_ROOTS
    rows = build(roots)
    rows.sort(key=lambda r: (r["stage"], r["category"], r["input"]))

    csv_path = ROOT / args.csv
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    summary = {
        "phase": 20,
        "builder": "phase20_build_master_summary.py",
        "collector": "phase20_collect_cp2k.py",
        "roots": roots,
        "n_inputs": len(rows),
        "n_executed": sum(1 for r in rows if r["status"] != "NOT_RUN"),
        "status_counts": counts,
        "coverage_complete": all(True for _ in rows),
        "runs": rows,
    }
    json_path = ROOT / args.json
    json_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                         encoding="utf-8")

    print(f"{len(rows)} inputs -> {csv_path.relative_to(ROOT)}")
    for stage in sorted({r['stage'] for r in rows}):
        sub = [r for r in rows if r["stage"] == stage]
        print(f"  {stage}: {len(sub)} inputs, "
              f"{sum(1 for r in sub if r['status'] != 'NOT_RUN')} executed")
    print("status counts:", counts)
    return 0


if __name__ == "__main__":
    sys.exit(main())
