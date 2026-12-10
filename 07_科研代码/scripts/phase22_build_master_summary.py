#!/usr/bin/env python
"""Assemble the Phase 22 master run registry (CSV + JSON).

Every registered Phase 22 input appears exactly once.  Status is copied from
the real artefacts (bundle manifest, restraint outputs, force comparison) and
never upgraded by hand: a prepared input is ``NOT_RUN``/``WAIT_*`` until an
output, exit code and resource record exist.  Output SHA is recorded only when
the output file exists.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "00_项目管理/Phase22_HPC_submission_bundle"
C16 = ROOT / "03_UPA分子研究/Phase22_improper_QM/C16_scan/c16_scan_manifest.csv"
UPA_PLAN = ROOT / "03_UPA分子研究/Phase22_UPA_QM/optimizers/screening_plan.csv"
FORCE = ROOT / "03_UPA分子研究/Phase22_UPA_QM/forces/force250_300_comparison.json"
RESTRAINT = ROOT / "04_MOF_MCOF/Phase22_restraint/restraint_validation.json"
CSV_OUT = ROOT / "04_MOF_MCOF/Phase22_QM_master_run_summary.csv"
JSON_OUT = ROOT / "04_MOF_MCOF/Phase22_QM_master_run_summary.json"

FIELDS = ["run_id", "stage", "category", "system", "state", "run_type", "n_atoms",
          "cutoff_Ry", "rel_cutoff_Ry", "box_A", "psolver", "basis", "functional",
          "charge", "multiplicity", "status", "status_note", "exit_code",
          "scf_converged", "geo_opt_criteria_pass", "wall_seconds", "peak_rss_mb",
          "peak_rss_source", "input", "input_sha256", "output", "output_sha256",
          "source", "notes", "failure_reason", "scientific_boundary"]


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_resources(path: Path) -> dict:
    out = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def row_from_bundle(r: dict) -> dict:
    inp = BUNDLE / r["input"]
    out = inp.with_suffix(".out")
    res = read_resources(inp.with_suffix(".resources"))
    return {
        "run_id": f"Phase22:{r['job_group']}:{r['job_id']}",
        "stage": "Phase22", "category": r["job_group"], "system": "UPA neutral"
        if r["n_atoms"] == "46" else "water dimer",
        "state": "neutral", "run_type": r["run_type"], "n_atoms": r["n_atoms"],
        "cutoff_Ry": r["cutoff_Ry"], "rel_cutoff_Ry": r["rel_cutoff_Ry"],
        "box_A": r["box_A"], "psolver": r["psolver"], "basis": "TZV2P-MOLOPT-GTH",
        "functional": "PBEsol-D3(BJ)", "charge": r["charge"],
        "multiplicity": r["multiplicity"],
        "status": r["status"] if not out.exists() else "OUTPUT_PRESENT_RUN_QC_PENDING",
        "status_note": "bundle status; no output yet" if not out.exists()
        else "output exists; run the Phase 22 QC before using it",
        "exit_code": res.get("exit_code", ""),
        "scf_converged": res.get("scf_converged_blocks", ""),
        "geo_opt_criteria_pass": "",
        "wall_seconds": res.get("wall_seconds", ""),
        "peak_rss_mb": res.get("peak_rss_mb", ""),
        "peak_rss_source": res.get("peak_rss_source", ""),
        "input": r["input"], "input_sha256": r["input_sha256"],
        "output": out.relative_to(BUNDLE).as_posix() if out.exists() else "",
        "output_sha256": sha(out) if out.exists() else "",
        "source": r["source"], "notes": r["notes"],
        "failure_reason": "" if r["status"] == "READY" else r["status"],
        "scientific_boundary": "prepared HPC input; no remote output exists",
    }


def row_from_c16(r: dict) -> dict:
    inp = ROOT / r["input"]
    out = inp.with_suffix(".out")
    res = read_resources(inp.with_suffix(".resources"))
    return {
        "run_id": f"Phase22:improper_C16:{r['tag']}", "stage": "Phase22",
        "category": "improper_C16_scan", "system": "UPA neutral", "state": "neutral",
        "run_type": r["run_type"], "n_atoms": 46, "cutoff_Ry": r["cutoff_Ry"],
        "rel_cutoff_Ry": 80, "box_A": 30, "psolver": "ANALYTIC",
        "basis": "TZV2P-MOLOPT-GTH", "functional": "PBEsol-D3(BJ)", "charge": r["charge"],
        "multiplicity": r["multiplicity"], "status": r["status"],
        "status_note": ("requested=%.1f achieved=%.4f signed=%.4f; geometry %s"
                        % (float(r["requested_deviation_deg"]),
                           float(r["achieved_torsion_deg"]),
                           float(r["signed_deviation_deg"]), r["geometry_status"])),
        "exit_code": res.get("exit_code", ""), "scf_converged": res.get("scf_converged_blocks", ""),
        "geo_opt_criteria_pass": "", "wall_seconds": res.get("wall_seconds", ""),
        "peak_rss_mb": res.get("peak_rss_mb", ""), "peak_rss_source": res.get("peak_rss_source", ""),
        "input": r["input"], "input_sha256": r["input_sha256"],
        "output": out.relative_to(ROOT).as_posix() if out.exists() else "",
        "output_sha256": sha(out) if out.exists() else "",
        "source": r["xyz"], "notes": "corrected Amber order 24-26-25-46; terminal H19",
        "failure_reason": "geometry not converged; WAIT_GEOMETRY" if out.exists() is False else "",
        "scientific_boundary": "rigid scan built on the Phase 20 pre-optimisation geometry; not a QM result",
    }


def row_from_upa(r: dict) -> dict:
    inp = ROOT / r["input"]
    out = inp.with_suffix(".out")
    res = read_resources(inp.with_suffix(".resources"))
    return {
        "run_id": f"Phase22:optimizer_screen:{r['label']}", "stage": "Phase22",
        "category": "upa_optimizer_screen", "system": "UPA neutral", "state": "neutral",
        "run_type": "GEO_OPT", "n_atoms": r["n_atoms"], "cutoff_Ry": r["cutoff_Ry"],
        "rel_cutoff_Ry": r["rel_cutoff_Ry"], "box_A": r["box_A"], "psolver": "ANALYTIC",
        "basis": "TZV2P-MOLOPT-GTH", "functional": "PBEsol-D3(BJ)", "charge": r["charge"],
        "multiplicity": r["multiplicity"], "status": r["status"],
        "status_note": f"optimizer {r['optimizer']}"
        + (f" TRUST_RADIUS {r['trust_radius_A']}" if r["trust_radius_A"] else ""),
        "exit_code": res.get("exit_code", ""), "scf_converged": res.get("scf_converged_blocks", ""),
        "geo_opt_criteria_pass": "", "wall_seconds": res.get("wall_seconds", ""),
        "peak_rss_mb": res.get("peak_rss_mb", ""), "peak_rss_source": res.get("peak_rss_source", ""),
        "input": r["input"], "input_sha256": r["input_sha256"],
        "output": out.relative_to(ROOT).as_posix() if out.exists() else "",
        "output_sha256": sha(out) if out.exists() else "",
        "source": r["geometry"], "notes": "20-step screen; 200-step production is held",
        "failure_reason": "resource gate / force QC not passed",
        "scientific_boundary": "optimizer screen input only; no UPA geometry has been produced",
    }


def row_force() -> dict:
    if not FORCE.exists():
        return {}
    d = json.loads(FORCE.read_text(encoding="utf-8"))
    return {
        "run_id": "Phase22:force_compare:250_vs_300", "stage": "Phase22",
        "category": "cutoff_force_compare", "system": "UPA neutral", "state": "neutral",
        "run_type": "ENERGY_FORCE", "n_atoms": 46, "cutoff_Ry": "250_vs_300",
        "rel_cutoff_Ry": 80, "box_A": 30, "psolver": "ANALYTIC",
        "basis": "TZV2P-MOLOPT-GTH", "functional": "PBEsol-D3(BJ)", "charge": 0,
        "multiplicity": 1, "status": d.get("status"), "status_note": d.get("reason", ""),
        "exit_code": "", "scf_converged": "", "geo_opt_criteria_pass": "",
        "wall_seconds": "", "peak_rss_mb": "", "peak_rss_source": "",
        "input": "03_UPA分子研究/Phase21_UPA_QM/forces/upa_neutral_c1_force300.inp",
        "input_sha256": sha(ROOT / "03_UPA分子研究/Phase21_UPA_QM/forces/upa_neutral_c1_force300.inp"),
        "output": "", "output_sha256": "",
        "source": "00_项目管理/Phase22_force_criteria.json",
        "notes": "criteria frozen before the 300 Ry result",
        "failure_reason": d.get("reason", ""),
        "scientific_boundary": "no 300 Ry output; no per-atom force comparison exists",
    }


def rows_restraint() -> list:
    if not RESTRAINT.exists():
        return []
    d = json.loads(RESTRAINT.read_text(encoding="utf-8"))
    out = []
    for r in d.get("runs", []):
        out.append({
            "run_id": f"Phase22:restraint:K{r['k_kcal_mol_rad2']}", "stage": "Phase22",
            "category": "restraint_validation", "system": "acetamide (NOT UPA)",
            "state": "neutral", "run_type": "GEO_OPT", "n_atoms": 9,
            "cutoff_Ry": 250, "rel_cutoff_Ry": 80, "box_A": 20, "psolver": "ANALYTIC",
            "basis": "TZV2P-MOLOPT-GTH", "functional": "PBEsol-D3(BJ)", "charge": 0,
            "multiplicity": 1, "status": r.get("status"),
            "status_note": (f"final deviation {r.get('final_deviation_deg')} deg; "
                            f"restraint {r.get('final_restraint_energy_kcal')} kcal/mol"),
            "exit_code": r.get("exit_code"), "scf_converged": "",
            "geo_opt_criteria_pass": (r.get("geo_opt_criteria") or {}).get(
                "geo_opt_criteria_pass", ""),
            "wall_seconds": r.get("wall_seconds"), "peak_rss_mb": r.get("peak_rss_mb"),
            "peak_rss_source": r.get("peak_rss_source"),
            "input": r.get("input"), "input_sha256": r.get("input_sha256"),
            "output": r.get("input", "").replace(".inp", ".out") if r.get("output_sha256") else "",
            "output_sha256": r.get("output_sha256") or "",
            "source": "04_MOF_MCOF/Phase21_restraint/restraint_acetamide_k050.inp"
            if r["k_kcal_mol_rad2"] == 50 else "generated by phase22_restraint_validate.py",
            "notes": "restrained total is not a free energy",
            "failure_reason": "" if r.get("status") == "OK_GEO_OPT" else r.get("status", ""),
            "scientific_boundary": "9-atom acetamide, not UPA; constrained point, not a free minimum",
        })
    return out


def main() -> int:
    rows = []
    manifest = BUNDLE / "job_manifest.csv"
    if manifest.exists():
        with manifest.open(encoding="utf-8-sig", newline="") as fh:
            rows.extend(row_from_bundle(r) for r in csv.DictReader(fh))
    # Prefer the richer specific rows over the bundle copies of the same input.
    specific = []
    if C16.exists():
        with C16.open(encoding="utf-8-sig", newline="") as fh:
            specific.extend(row_from_c16(r) for r in csv.DictReader(fh))
    if UPA_PLAN.exists():
        with UPA_PLAN.open(encoding="utf-8-sig", newline="") as fh:
            specific.extend(row_from_upa(r) for r in csv.DictReader(fh))

    by_key = {r["input_sha256"]: r for r in rows if r.get("input_sha256")}
    for r in specific:
        key = r["input_sha256"]
        current = by_key.get(key)
        if current is None:
            rows.append(r)
            by_key[key] = r
        elif current["category"] in ("improper_C16", "optimizer_screen"):
            index = rows.index(current)
            rows[index] = r
            by_key[key] = r
    f = row_force()
    if f:
        rows.append(f)
    rows.extend(rows_restraint())

    with CSV_OUT.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    summary = {
        "phase": 22,
        "n_registered": len(rows),
        "by_status": {},
        "by_category": {},
        "outputs_present": sum(1 for r in rows if r.get("output_sha256")),
        "rows": rows,
        "note": ("Registration is not execution. WAIT_*/NOT_RUN inputs have no output. "
                 "No Phase 22 job has run on an HPC cluster."),
    }
    for r in rows:
        summary["by_status"][r.get("status", "")] = summary["by_status"].get(r.get("status", ""), 0) + 1
        summary["by_category"][r.get("category", "")] = summary["by_category"].get(r.get("category", ""), 0) + 1
    JSON_OUT.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("n_registered", "by_status", "by_category",
                                              "outputs_present")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
