#!/usr/bin/env python
"""Phase 21 master QM registry with a real coverage verdict.

Phase 20's builder set ``coverage_complete`` to a generator that is always true,
which is unconditionally true, and silently skipped a missing ``04_MOF_MCOF/Phase20_DFT``
root.  This builder replaces both behaviours:

* required roots must exist, otherwise coverage FAILS;
* optional roots that do not exist are recorded as ``SKIPPED`` (not silently
  dropped);
* every input path and every run_id must be unique;
* every input listed in the frozen Phase 20 registry must still be registered;
* a declared list of Phase 21 key inputs must be present;
* every ``*.inp`` under the watched QM trees must fall inside a registered root;
* per-root minimum input counts are enforced.

``coverage_complete`` is true only when no error was recorded.  The Phase 20
CSV/JSON are never modified.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

import phase21_collect_cp2k as collector

ROOT = Path(__file__).resolve().parents[2]

REQUIRED_ROOTS = (
    "03_UPA分子研究/Phase19_UPA_QM/method",
    "03_UPA分子研究/Phase19_UPA_QM/geo_opt",
    "03_UPA分子研究/Phase19_improper_QM/scan",
    "03_UPA分子研究/Phase19_improper_QM/acetamide_model",
    "04_MOF_MCOF/Phase19_DFT/zro2_scf",
    "04_MOF_MCOF/Phase18_DFT/method_validation",
    "03_UPA分子研究/Phase20_UPA_QM",
    "03_UPA分子研究/Phase20_improper_QM",
    "03_UPA分子研究/Phase21_UPA_QM",
    "03_UPA分子研究/Phase21_improper_QM",
    "04_MOF_MCOF/Phase21_restraint",
)

OPTIONAL_ROOTS = (
    "04_MOF_MCOF/Phase20_DFT",
    "04_MOF_MCOF/Phase21_DFT",
)

# Only current-phase QM trees are watched for unregistered inputs.  Earlier
# Phase 17/18 input trees are historical and are intentionally out of scope.
WATCH_ROOTS = (
    "03_UPA分子研究/Phase19_UPA_QM",
    "03_UPA分子研究/Phase19_improper_QM",
    "03_UPA分子研究/Phase20_UPA_QM",
    "03_UPA分子研究/Phase20_improper_QM",
    "03_UPA分子研究/Phase21_UPA_QM",
    "03_UPA分子研究/Phase21_improper_QM",
    "04_MOF_MCOF/Phase18_DFT/method_validation",
    "04_MOF_MCOF/Phase19_DFT",
    "04_MOF_MCOF/Phase20_DFT",
    "04_MOF_MCOF/Phase21_DFT",
    "04_MOF_MCOF/Phase21_restraint",
)

EXPECTED_MIN_INPUTS = {
    "03_UPA分子研究/Phase19_UPA_QM/method": 6,
    "03_UPA分子研究/Phase19_UPA_QM/geo_opt": 2,
    "03_UPA分子研究/Phase19_improper_QM/scan": 5,
    "03_UPA分子研究/Phase19_improper_QM/acetamide_model": 7,
    "04_MOF_MCOF/Phase19_DFT/zro2_scf": 7,
    "04_MOF_MCOF/Phase18_DFT/method_validation": 5,
    "03_UPA分子研究/Phase20_UPA_QM": 4,
    "03_UPA分子研究/Phase20_improper_QM": 15,
    "03_UPA分子研究/Phase21_UPA_QM": 19,
    "03_UPA分子研究/Phase21_improper_QM": 13,
    "04_MOF_MCOF/Phase21_restraint": 2,
}

REQUIRED_INPUTS = (
    # Phase 20 anchors that must never disappear from the registry.
    "03_UPA分子研究/Phase20_UPA_QM/preopt/upa_neutral_c1_preopt250.inp",
    "03_UPA分子研究/Phase20_UPA_QM/forces/upa_neutral_c1_force250.inp",
    "03_UPA分子研究/Phase20_UPA_QM/forces/upa_neutral_c1_force300.inp",
    "03_UPA分子研究/Phase20_improper_QM/scan250/scan_neutral_devm05.inp",
    "03_UPA分子研究/Phase20_improper_QM/scan250/scan_neutral_devp05.inp",
    # Phase 21 key inputs.
    "03_UPA分子研究/Phase21_UPA_QM/optimizers/upa_bfgs_default.inp",
    "03_UPA分子研究/Phase21_UPA_QM/optimizers/upa_bfgs_tr010.inp",
    "03_UPA分子研究/Phase21_UPA_QM/optimizers/upa_bfgs_tr005.inp",
    "03_UPA分子研究/Phase21_UPA_QM/optimizers/upa_lbfgs.inp",
    "03_UPA分子研究/Phase21_UPA_QM/optimizers/upa_cg.inp",
    "03_UPA分子研究/Phase21_UPA_QM/optimizers/upa_bfgs_tr010_production.inp",
    "03_UPA分子研究/Phase21_UPA_QM/forces/upa_neutral_c1_force300.inp",
    "03_UPA分子研究/Phase21_UPA_QM/improper_anchors/anchor_devm30.inp",
    "03_UPA分子研究/Phase21_UPA_QM/improper_anchors/anchor_devm05.inp",
    "03_UPA分子研究/Phase21_UPA_QM/improper_anchors/anchor_devp00.inp",
    "03_UPA分子研究/Phase21_UPA_QM/improper_anchors/anchor_devp30.inp",
    "04_MOF_MCOF/Phase21_restraint/restraint_acetamide_k050.inp",
    "04_MOF_MCOF/Phase21_restraint/restraint_acetamide_k200.inp",
)

BASE_REGISTRY = "04_MOF_MCOF/Phase20_QM_master_run_summary.csv"

FIELDS = (
    "run_id", "stage", "category", "system", "state", "run_type",
    "cutoff_Ry", "rel_cutoff_Ry", "box_A", "psolver", "basis", "functional",
    "charge", "multiplicity", "n_atoms",
    "status", "status_note", "exit_code",
    "scf_converged", "scf_steps", "n_scf_blocks",
    "energy_Ha", "geo_opt_completed", "geo_opt_converged",
    "geo_opt_steps_completed", "geo_opt_final_energy_Ha",
    "geo_opt_last_scf_energy_Ha",
    "geo_opt_max_dr", "geo_opt_rms_dr",
    "geo_opt_max_force", "geo_opt_rms_force",
    "geo_opt_dr_limits", "geo_opt_force_limits",
    "geo_opt_criteria_pass", "geo_opt_last_step_complete",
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
    if "optimizer_validation" in r:
        return "optimizer_small_validation"
    if "restart_validation" in r:
        return "wfn_restart_validation"
    if "Phase21_UPA_QM/optimizers" in r:
        return "geo_opt_optimizer_candidate"
    if "improper_anchors" in r:
        return "improper_300Ry_anchor"
    if "fused_ring_scan" in r:
        return "improper_fused_ring"
    if "Phase21_restraint" in r:
        return "torsion_restraint"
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
    if "upa" in n or "anchor" in n or "upa_bfgs" in n:
        return "UPA 46 atoms"
    return "unknown"


def state_of(name: str) -> str:
    n = name.lower()
    if "n9_plus" in n or "n9" in n:
        return "N9+"
    if "n17" in n:
        return "N17+"
    if "neutral" in n or "anchor" in n or "upa_" in n:
        return "neutral"
    return "unknown"


def _row_for(inp: Path, rel: str) -> dict:
    recs = collector.collect([inp.parent], pattern=inp.name)
    r = recs[0] if recs else {}
    p = parse_input(inp)
    name = inp.stem
    return {
        "run_id": f"{stage_of(rel)}:{category_of(rel, name)}:{inp.parent.name}/{name}",
        "stage": stage_of(rel),
        "category": category_of(rel, name),
        "system": system_of(rel, name),
        "state": state_of(name),
        **p,
        "status": r.get("status", "NOT_RUN"),
        "status_note": r.get("status_note", ""),
        "exit_code": r.get("exit_code"),
        "scf_converged": r.get("scf_converged"),
        "scf_steps": r.get("scf_steps"),
        "n_scf_blocks": r.get("n_scf_blocks"),
        "energy_Ha": r.get("energy_Ha"),
        "geo_opt_completed": r.get("geo_opt_completed"),
        "geo_opt_converged": r.get("geo_opt_converged"),
        "geo_opt_steps_completed": r.get("geo_opt_steps_completed"),
        "geo_opt_final_energy_Ha": r.get("geo_opt_final_energy_Ha"),
        "geo_opt_last_scf_energy_Ha": r.get("geo_opt_last_scf_energy_Ha"),
        "geo_opt_max_dr": r.get("geo_opt_max_dr"),
        "geo_opt_rms_dr": r.get("geo_opt_rms_dr"),
        "geo_opt_max_force": r.get("geo_opt_max_force"),
        "geo_opt_rms_force": r.get("geo_opt_rms_force"),
        "geo_opt_dr_limits": json.dumps(r.get("geo_opt_dr_limits") or []),
        "geo_opt_force_limits": json.dumps(r.get("geo_opt_force_limits") or []),
        "geo_opt_criteria_pass": r.get("geo_opt_criteria_pass"),
        "geo_opt_last_step_complete": r.get("geo_opt_last_step_complete"),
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
        "expectation_phase19": "",
        "notes": "",
    }


def build(roots, base=ROOT, optional_roots=(), watch_roots=(),
          expected_min=None, required_inputs=(), baseline_inputs=()) -> dict:
    """Scan ``roots`` under ``base`` and return rows plus a coverage verdict."""
    base = Path(base)
    rows, seen_path, seen_id = [], {}, {}
    errors, warnings, root_status = [], [], []

    if not roots:
        errors.append("no required roots were requested")

    for root in roots:
        path = base / root
        n = len(list(path.rglob("*.inp"))) if path.exists() else 0
        root_status.append({"root": root, "kind": "required",
                            "status": "PRESENT" if path.exists() else "MISSING",
                            "n_inputs": n})
        if not path.exists():
            errors.append(f"required root missing: {root}")
            continue
        for inp in sorted(path.rglob("*.inp")):
            rel = inp.relative_to(base).as_posix()
            if rel in seen_path:
                errors.append(f"duplicate input registered twice: {rel}")
                continue
            seen_path[rel] = True
            row = _row_for(inp, rel)
            if row["run_id"] in seen_id:
                errors.append(f"duplicate run_id: {row['run_id']}")
                continue
            seen_id[row["run_id"]] = True
            rows.append(row)

    for root in optional_roots:
        path = base / root
        root_status.append({"root": root, "kind": "optional",
                            "status": "PRESENT" if path.exists() else "SKIPPED",
                            "n_inputs": len(list(path.rglob("*.inp"))) if path.exists() else 0})
        if not path.exists():
            warnings.append(f"optional root absent, recorded as SKIPPED: {root}")
            continue
        for inp in sorted(path.rglob("*.inp")):
            rel = inp.relative_to(base).as_posix()
            if rel in seen_path:
                errors.append(f"duplicate input registered twice: {rel}")
                continue
            seen_path[rel] = True
            row = _row_for(inp, rel)
            if row["run_id"] in seen_id:
                errors.append(f"duplicate run_id: {row['run_id']}")
                continue
            seen_id[row["run_id"]] = True
            rows.append(row)

    if not rows:
        errors.append("no inputs found under the requested roots")

    if expected_min:
        for root, want in expected_min.items():
            got = sum(1 for r in rows if r["input"] == root or
                      r["input"].startswith(root.rstrip("/") + "/"))
            if got < want:
                errors.append(f"missing expected inputs under {root}: got {got}, need {want}")

    for rel in required_inputs:
        if rel not in seen_path:
            errors.append(f"required key input missing: {rel}")

    for rel in baseline_inputs:
        if rel not in seen_path:
            errors.append(f"Phase 20 baseline input no longer registered: {rel}")

    if watch_roots:
        for root in watch_roots:
            path = base / root
            if not path.exists():
                continue
            for inp in sorted(path.rglob("*.inp")):
                rel = inp.relative_to(base).as_posix()
                if rel not in seen_path:
                    errors.append(f"input outside registered roots: {rel}")

    return {
        "rows": rows,
        "coverage_complete": not errors,
        "errors": errors,
        "warnings": warnings,
        "root_status": root_status,
        "n_inputs": len(rows),
        "n_executed": sum(1 for r in rows if r["status"] != "NOT_RUN"),
    }


def baseline_paths() -> list:
    path = ROOT / BASE_REGISTRY
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return [r["input"] for r in csv.DictReader(fh) if r.get("input")]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", default="04_MOF_MCOF/Phase21_QM_master_run_summary.csv")
    ap.add_argument("--json", default="04_MOF_MCOF/Phase21_QM_master_run_summary.json")
    ap.add_argument("--no-baseline", action="store_true")
    args = ap.parse_args(argv)

    result = build(
        REQUIRED_ROOTS, base=ROOT, optional_roots=OPTIONAL_ROOTS,
        watch_roots=WATCH_ROOTS, expected_min=EXPECTED_MIN_INPUTS,
        required_inputs=REQUIRED_INPUTS,
        baseline_inputs=[] if args.no_baseline else baseline_paths(),
    )
    rows = sorted(result["rows"], key=lambda r: (r["stage"], r["category"], r["input"]))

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
        "phase": 21,
        "builder": "phase21_build_master_summary.py",
        "collector": "phase21_collect_cp2k.py",
        "required_roots": list(REQUIRED_ROOTS),
        "optional_roots": list(OPTIONAL_ROOTS),
        "root_status": result["root_status"],
        "n_inputs": len(rows),
        "n_executed": result["n_executed"],
        "status_counts": counts,
        "coverage_complete": result["coverage_complete"],
        "coverage_errors": result["errors"],
        "coverage_warnings": result["warnings"],
        "runs": rows,
    }
    json_path = ROOT / args.json
    json_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                         encoding="utf-8")

    print(f"{len(rows)} inputs -> {csv_path.relative_to(ROOT)}")
    print(f"coverage_complete={result['coverage_complete']} "
          f"errors={len(result['errors'])} warnings={len(result['warnings'])}")
    for e in result["errors"]:
        print("  ERROR", e)
    for w in result["warnings"]:
        print("  WARN", w)
    print("status counts:", counts)
    return 0 if result["coverage_complete"] else 1


if __name__ == "__main__":
    sys.exit(main())
