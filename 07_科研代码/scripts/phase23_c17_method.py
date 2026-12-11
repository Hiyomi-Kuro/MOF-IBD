#!/usr/bin/env python
"""Phase 23 C17 method-status builder (a gate, not a scan).

C17 (Amber order ``22-25-26-27``) rotates a ring bond (``k-l`` is in the fused
ring), so a single-atom rigid rotation tears the ring.  Phase 22 left C17 at
``QM_REFERENCE_PENDING_METHOD``.  Phase 23 does not invent a curve: it reads the
real 9-atom acetamide restraint results and asks whether any K achieved *both*
the four GEO_OPT criteria and the pre-declared torsion tolerance (default 1.0
deg).  It also refuses to call acetamide a UPA ring validation.

The output JSON is consumed by ``phase23_hpc_gate``: C17 can only be promoted
when ``status == METHOD_VALIDATED`` and ``ring_structure_ok == true``.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import phase23_hpc_gate as gate

ROOT = Path(__file__).resolve().parents[2]
RESTRAINT = ROOT / "04_MOF_MCOF/Phase22_restraint/restraint_validation.json"
OUT = ROOT / "03_UPA分子研究/Phase23_improper_QM/C17_method_status.json"
DEFAULT_TOLERANCE = 1.0


def evaluate(runs: list, tolerance: float) -> dict:
    evaluated = []
    for run in runs:
        criteria = (run.get("geo_opt_criteria") or {})
        deviation = run.get("final_deviation_deg")
        abs_dev = abs(deviation) if deviation is not None else None
        geo_pass = bool(criteria.get("geo_opt_criteria_pass"))
        scf_ok = run.get("status") == "OK_GEO_OPT" and run.get("exit_code") == 0
        within = abs_dev is not None and abs_dev <= tolerance
        evaluated.append({
            "k_kcal_mol_rad2": run.get("k_kcal_mol_rad2"),
            "status": run.get("status"),
            "exit_code": run.get("exit_code"),
            "restraint_active": run.get("restraint_active"),
            "colvar_recognised": run.get("colvar_recognised"),
            "geo_opt_criteria_pass": geo_pass,
            "final_deviation_deg": deviation,
            "abs_deviation_deg": abs_dev,
            "within_tolerance": within,
            "restraint_energy_kcal": run.get("final_restraint_energy_kcal"),
            "passes_all": bool(geo_pass and scf_ok and within
                               and run.get("restraint_active")
                               and run.get("colvar_recognised")),
        })
    return {"tolerance_deg": tolerance, "runs": evaluated,
            "n_pass": sum(1 for r in evaluated if r["passes_all"])}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--restraint", default=str(RESTRAINT.relative_to(ROOT)))
    ap.add_argument("--tolerance-deg", type=float, default=DEFAULT_TOLERANCE)
    ap.add_argument("--out", default=str(OUT.relative_to(ROOT)))
    args = ap.parse_args(argv)
    if args.tolerance_deg <= 0:
        raise SystemExit("tolerance must be positive")
    path = ROOT / args.restraint
    if not path.exists():
        raise SystemExit(f"missing Phase 22 restraint validation: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    evaluation = evaluate(data.get("runs", []), args.tolerance_deg)
    ring_ok = False  # a 9-atom acetamide cannot validate a fused-ring closure
    status = ("METHOD_VALIDATED" if evaluation["n_pass"] > 0 and ring_ok
              else "QM_REFERENCE_PENDING_METHOD")
    payload = {
        "kind": "c17_method_validation",
        "phase": 23,
        "status": status,
        "method_validated": status == "METHOD_VALIDATED",
        "c17_parameter_order": "22/25/26/27",
        "c17_scan_feasibility": "RING_CLOSURE_REQUIRES_COLLECTIVE",
        "ring_structure_ok": ring_ok,
        "ring_structure_note": ("the 9-atom acetamide has no fused ring; the UPA "
                                "ring-closure check has not been performed"),
        "tolerance_deg": args.tolerance_deg,
        "tolerance_policy": ("pre-declared <=1 deg for method screening; a wider "
                             "physics-based tolerance must be argued, not tuned"),
        "sign_convention": data.get("sign_convention"),
        "sign_calibration": "DECLARED_FROM_PHASE21_EMPIRICAL",
        "sign_note": ("CP2K TORSION is reported with the opposite sign to the IUPAC "
                      "dihedral; an independent IUPAC re-check on UPA is still required"),
        "source": {"restraint_validation": str(args.restraint),
                   "sha256": gate.sha(path)},
        "acetamide_is_not_upa": True,
        "evaluation": evaluation,
        "staged_plan": {
            "k_ladder_kcal_mol_rad2": [10, 20, 30, 50],
            "stop_on": ["SCF failure", "four-criteria failure", "ring distortion"],
            "target_deviation_deg": args.tolerance_deg,
            "check_ring_bonds": True,
            "report_restraint_and_qm_energy_separately": True,
        },
        "c17_can_submit": status == "METHOD_VALIDATED",
        "note": ("K=10/K=20 passed the four geometry criteria but missed the target by "
                 "7.965/6.274 deg. Four-criterion convergence is not coordinate control."),
    }
    dest = ROOT / args.out
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    print(json.dumps({"status": status, "n_pass": evaluation["n_pass"],
                      "tolerance_deg": args.tolerance_deg,
                      "deviations": [r["abs_deviation_deg"] for r in evaluation["runs"]]},
                     indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
