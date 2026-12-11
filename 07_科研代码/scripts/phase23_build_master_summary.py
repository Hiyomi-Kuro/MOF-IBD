#!/usr/bin/env python
"""Assemble the Phase 23 QM master run registry (CSV + JSON).

Status is copied from real artefacts only.  A prepared input is
``WAIT_*``/``NOT_RUN`` until an output, exit code and resource record exist.
The local 6-atom smoke is registered as a local systems check, never as a
scientific result and never as a target-cluster verification.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import phase23_hpc_gate as gate

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "00_项目管理/Phase23_HPC_submission_bundle"
FORCE = ROOT / "03_UPA分子研究/Phase23_UPA_QM/forces/force_cutoff_comparison.json"
SCREEN = ROOT / "03_UPA分子研究/Phase23_UPA_QM/optimizers/screening_plan.csv"
C16 = ROOT / "03_UPA分子研究/Phase23_improper_QM/C16_scan/c16_scan_manifest.json"
C17 = ROOT / "03_UPA分子研究/Phase23_improper_QM/C17_method_status.json"
LOCAL_SMOKE_QC = ROOT / "03_UPA分子研究/Phase23_UPA_QM/smoke_local/smoke_qc_local.json"
CSV_OUT = ROOT / "04_MOF_MCOF/Phase23_QM_master_run_summary.csv"
JSON_OUT = ROOT / "04_MOF_MCOF/Phase23_QM_master_run_summary.json"

FIELDS = ["run_id", "stage", "category", "system", "scope", "state", "run_type",
          "n_atoms", "cutoff_Ry", "rel_cutoff_Ry", "box_A", "psolver", "basis",
          "functional", "charge", "multiplicity", "status", "status_note",
          "exit_code", "scf_converged", "geo_opt_criteria_pass", "wall_seconds",
          "peak_rss_mb", "peak_rss_source", "input", "input_sha256", "output",
          "output_sha256", "source", "notes", "failure_reason",
          "scientific_boundary"]


def sha(path: Path) -> str:
    return gate.sha(path)


def resources(path: Path) -> dict:
    out = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def bundle_rows() -> list:
    out = []
    manifest = BUNDLE / "job_manifest.csv"
    if not manifest.exists():
        return out
    with manifest.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            inp = BUNDLE / row["input"]
            res = resources(inp.with_suffix(".resources"))
            out.append({
                "run_id": f"Phase23:{row['job_group']}:{row['job_id']}",
                "stage": "Phase23", "category": row["job_group"],
                "system": "UPA neutral" if row["n_atoms"] == "46" else "water dimer",
                "scope": "TARGET_HPC_PREPARED", "state": "neutral",
                "run_type": row["run_type"], "n_atoms": row["n_atoms"],
                "cutoff_Ry": row["cutoff_Ry"], "rel_cutoff_Ry": row["rel_cutoff_Ry"],
                "box_A": row["box_A"], "psolver": row["psolver"],
                "basis": "TZV2P-MOLOPT-GTH", "functional": "PBEsol-D3(BJ)",
                "charge": row["charge"], "multiplicity": row["multiplicity"],
                "status": row["status"],
                "status_note": ("prepared HPC input; no target output exists"
                                if not inp.with_suffix(".out").exists()
                                else "output present; run QC before use"),
                "exit_code": res.get("exit_code", ""),
                "scf_converged": res.get("scf_converged_blocks", ""),
                "geo_opt_criteria_pass": "",
                "wall_seconds": res.get("wall_seconds", ""),
                "peak_rss_mb": res.get("peak_rss_mb", ""),
                "peak_rss_source": res.get("peak_rss_source", ""),
                "input": row["input"], "input_sha256": row["input_sha256"],
                "output": "", "output_sha256": "",
                "source": row["source"], "notes": row["notes"],
                "failure_reason": "" if row["status"] == "READY" else row["status"],
                "scientific_boundary": "no remote job has run",
            })
    return out


def local_smoke_row() -> list:
    if not LOCAL_SMOKE_QC.exists():
        return []
    d = json.loads(LOCAL_SMOKE_QC.read_text(encoding="utf-8"))
    return [{
        "run_id": "Phase23:local_smoke:water_dimer", "stage": "Phase23",
        "category": "local_smoke", "system": "water dimer", "scope": d.get("scope"),
        "state": "neutral", "run_type": "ENERGY_FORCE", "n_atoms": 6,
        "cutoff_Ry": 300, "rel_cutoff_Ry": 80, "box_A": 20,
        "psolver": "ANALYTIC", "basis": "TZV2P-MOLOPT-GTH",
        "functional": "PBEsol-D3(BJ)", "charge": 0, "multiplicity": 1,
        "status": f"LOCAL_SMOKE_{d.get('status')}",
        "status_note": "validates input/runner/force table on this machine only",
        "exit_code": d.get("exit_code"),
        "scf_converged": d.get("scf_converged"),
        "geo_opt_criteria_pass": "", "wall_seconds": d.get("wall_seconds"),
        "peak_rss_mb": d.get("peak_rss_mb"),
        "peak_rss_source": d.get("peak_rss_source"),
        "input": d.get("input"), "input_sha256": d.get("input_sha256"),
        "output": d.get("output"), "output_sha256": d.get("output_sha256"),
        "source": "bundle smoke input copy", "notes": d.get("cp2k_version", ""),
        "failure_reason": "; ".join(d.get("failures") or []),
        "scientific_boundary": ("6 atoms; not a target-cluster verification and not "
                                "a UPA result"),
    }]


def force_row() -> list:
    if not FORCE.exists():
        return []
    d = json.loads(FORCE.read_text(encoding="utf-8"))
    cand = d.get("force_candidate") or {}
    return [{
        "run_id": f"Phase23:force_compare:{d.get('reference_cutoff_Ry')}_vs_"
                  f"{d.get('candidate_cutoff_Ry')}",
        "stage": "Phase23", "category": "cutoff_force_compare", "system": "UPA neutral",
        "scope": "TARGET_HPC_PREPARED", "state": "neutral", "run_type": "ENERGY_FORCE",
        "n_atoms": 46, "cutoff_Ry": f"{d.get('reference_cutoff_Ry')}_vs_"
                                    f"{d.get('candidate_cutoff_Ry')}",
        "rel_cutoff_Ry": 80, "box_A": 30, "psolver": "ANALYTIC",
        "basis": "TZV2P-MOLOPT-GTH", "functional": "PBEsol-D3(BJ)", "charge": 0,
        "multiplicity": 1, "status": d.get("status"),
        "status_note": d.get("reason", ""), "exit_code": cand.get("exit_code", ""),
        "scf_converged": cand.get("run", {}).get("scf_converged", ""),
        "geo_opt_criteria_pass": "", "wall_seconds": "", "peak_rss_mb": "",
        "peak_rss_source": "",
        "input": cand.get("input", {}).get("path", ""),
        "input_sha256": cand.get("input", {}).get("sha256", ""),
        "output": cand.get("input", {}).get("path", "").replace(".inp", ".out")
        if cand.get("output_exists") else "",
        "output_sha256": cand.get("output_sha256", ""),
        "source": d.get("criteria_audit", ""),
        "notes": "frozen criteria SHA verified before evaluation",
        "failure_reason": d.get("reason", ""),
        "scientific_boundary": ("cutoff force convergence only; not basis-set "
                                "convergence"),
    }]


def screen_rows() -> list:
    if not SCREEN.exists():
        return []
    out = []
    with SCREEN.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            out.append({
                "run_id": f"Phase23:optimizer_screen:{r['label']}", "stage": "Phase23",
                "category": "upa_optimizer_screen", "system": "UPA neutral",
                "scope": "TARGET_HPC_PREPARED", "state": "neutral", "run_type": "GEO_OPT",
                "n_atoms": r["n_atoms"], "cutoff_Ry": r["cutoff_Ry"],
                "rel_cutoff_Ry": r["rel_cutoff_Ry"], "box_A": r["box_A"],
                "psolver": "ANALYTIC", "basis": "TZV2P-MOLOPT-GTH",
                "functional": "PBEsol-D3(BJ)", "charge": r["charge"],
                "multiplicity": r["multiplicity"], "status": r["status"],
                "status_note": f"optimizer {r['optimizer']}"
                + (f" TRUST_RADIUS {r['trust_radius_A']}" if r["trust_radius_A"] else ""),
                "exit_code": "", "scf_converged": "", "geo_opt_criteria_pass": "",
                "wall_seconds": "", "peak_rss_mb": "", "peak_rss_source": "",
                "input": r["input"], "input_sha256": r["input_sha256"],
                "output": "", "output_sha256": "", "source": r["geometry"],
                "notes": "20-step screen at the validated cutoff",
                "failure_reason": "not run",
                "scientific_boundary": "screen input only; not a converged structure",
            })
    return out


def c16_rows() -> list:
    if not C16.exists():
        return []
    d = json.loads(C16.read_text(encoding="utf-8"))
    out = []
    for r in d.get("points", []):
        inp = ROOT / r["input"]
        res = resources(inp.with_suffix(".resources"))
        out.append({
            "run_id": f"Phase23:improper_C16:{r['tag']}", "stage": "Phase23",
            "category": "improper_C16_scan", "system": "UPA neutral",
            "scope": "TARGET_HPC_PREPARED", "state": "neutral",
            "run_type": r["run_type"], "n_atoms": 46, "cutoff_Ry": r["cutoff_Ry"],
            "rel_cutoff_Ry": 80, "box_A": 30, "psolver": "ANALYTIC",
            "basis": "TZV2P-MOLOPT-GTH", "functional": "PBEsol-D3(BJ)",
            "charge": r["charge"], "multiplicity": r["multiplicity"],
            "status": r["status"],
            "status_note": (f"requested={r['requested_deviation_deg']} "
                            f"achieved={r['achieved_torsion_deg']} "
                            f"signed={r['signed_deviation_deg']}"),
            "exit_code": res.get("exit_code", ""),
            "scf_converged": res.get("scf_converged_blocks", ""),
            "geo_opt_criteria_pass": "", "wall_seconds": res.get("wall_seconds", ""),
            "peak_rss_mb": res.get("peak_rss_mb", ""),
            "peak_rss_source": res.get("peak_rss_source", ""),
            "input": r["input"], "input_sha256": r["input_sha256"],
            "output": r["input"].replace(".inp", ".out")
            if inp.with_suffix(".out").exists() else "",
            "output_sha256": sha(inp.with_suffix(".out"))
            if inp.with_suffix(".out").exists() else "",
            "source": r["geometry_evidence"],
            "notes": "converged-geometry rigid scan; no QM energy yet",
            "failure_reason": "no QM output",
            "scientific_boundary": "input only; no energy, no fit",
        })
    return out


def c17_row() -> list:
    if not C17.exists():
        return []
    d = json.loads(C17.read_text(encoding="utf-8"))
    return [{
        "run_id": "Phase23:improper_C17:method", "stage": "Phase23",
        "category": "improper_C17_method", "system": "UPA neutral",
        "scope": "METHOD_ONLY", "state": "neutral", "run_type": "NONE",
        "n_atoms": 46, "cutoff_Ry": "", "rel_cutoff_Ry": "", "box_A": "",
        "psolver": "", "basis": "", "functional": "", "charge": 0, "multiplicity": 1,
        "status": d.get("status"), "status_note": d.get("ring_structure_note", ""),
        "exit_code": "", "scf_converged": "", "geo_opt_criteria_pass": "",
        "wall_seconds": "", "peak_rss_mb": "", "peak_rss_source": "",
        "input": "", "input_sha256": "", "output": "", "output_sha256": "",
        "source": d.get("source", {}).get("restraint_validation", ""),
        "notes": f"tolerance {d.get('tolerance_deg')} deg",
        "failure_reason": "method not validated",
        "scientific_boundary": "acetamide K=10/20 is not UPA coordinate control",
    }]


def main() -> int:
    rows = bundle_rows() + local_smoke_row() + force_row() + screen_rows() + \
        c16_rows() + c17_row()
    with CSV_OUT.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    summary = {
        "phase": 23,
        "n_registered": len(rows),
        "by_status": {},
        "by_category": {},
        "outputs_present": sum(1 for r in rows if r.get("output_sha256")),
        "rows": rows,
        "note": ("Registration is not execution. WAIT_*/NOT_RUN inputs have no output. "
                 "The only executed Phase 23 job is a local 6-atom smoke systems check."),
    }
    for r in rows:
        summary["by_status"][r.get("status", "")] = summary["by_status"].get(r.get("status", ""), 0) + 1
        summary["by_category"][r.get("category", "")] = summary["by_category"].get(r.get("category", ""), 0) + 1
    JSON_OUT.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("n_registered", "by_status",
                                              "by_category", "outputs_present")},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
