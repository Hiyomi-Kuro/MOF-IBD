#!/usr/bin/env python
"""Phase 21 torsion-restraint analysis (small acetamide model only).

The correct CP2K 2026.2 structure is:

    FORCE_EVAL/SUBSYS/COLVAR/TORSION  ATOMS i j k l
    MOTION/CONSTRAINT/COLLECTIVE      COLVAR 1, TARGET, RESTRAINT K

CP2K prints ``RESTRAINT| Active restraint ... K [a.u.]= ...`` but at
``PRINT_LEVEL MEDIUM`` it does not print a separate restraint energy column.
This module therefore computes the harmonic restraint term from the printed
force constant and the *actual* torsion measured from the saved trajectory:

    E_restraint = K * (theta - target)**2

It is labelled ``DERIVED_FROM_COLVAR``.  The total CP2K energy is the
restrained total; the unconstrained QM energy is **not** available from a
restrained run.  The restrained total is never reported as a free energy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import phase19_cp2k_inputs as core
import phase19_geometry as geom
import phase21_collect_cp2k as collector

ROOT = Path(__file__).resolve().parents[2]
HARTREE_TO_KCAL = 627.5094740631


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_frames(path: Path):
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    frames, i = [], 0
    while i < len(lines):
        try:
            n = int(lines[i].split()[0])
        except Exception:
            break
        atoms = [l.split() for l in lines[i + 2:i + 2 + n]]
        frames.append({"comment": lines[i + 1] if i + 1 < len(lines) else "",
                       "atoms": atoms})
        i += 2 + n
    return frames


def wrap_deg(angle: float) -> float:
    value = (float(angle) + 180.0) % 360.0 - 180.0
    return 180.0 if value == -180.0 else value


def analyze(inp: Path, out: Path, traj: Path, quartet=(1, 4, 2, 3),
            planar=180.0) -> dict:
    it = inp.read_text(encoding="utf-8", errors="replace")
    target_m = re.search(r"TARGET\s*\[deg\]\s+([-+]?\d+\.\d+)", it)
    target = float(target_m.group(1)) if target_m else None
    if not out.exists():
        return {"status": "NOT_RUN", "input": str(inp), "target_deg": target,
                "reason": "output absent"}
    text = out.read_text(encoding="utf-8", errors="replace")
    rec = collector.parse_out(out)
    status, note = collector.classify(rec, 0)
    k_m = re.search(r"RESTRAINT\|\s*Active restraint.*?K \[a\.u\.\]=\s*([-+]?\d+\.\d+)", text)
    k_au = float(k_m.group(1)) if k_m else None
    torsions = []
    if traj.exists():
        i, j, k, l = (q - 1 for q in quartet)
        for fr in read_frames(traj):
            pts = [(float(a[1]), float(a[2]), float(a[3])) for a in fr["atoms"]]
            iupac = geom.dihedral(pts[i], pts[j], pts[k], pts[l])
            # Empirically, CP2K 2026.2's TORSION colvar for this quartet has the
            # opposite sign to the IUPAC dihedral implemented in phase19_geometry.
            # The restrained run moves toward TARGET only under this mapping.
            torsions.append({"comment": fr["comment"],
                             "iupac_torsion_deg": iupac,
                             "cp2k_torsion_deg": -iupac})
    energies = [b["energy_Ha"] for b in rec.get("opt_blocks", [])
                if b.get("energy_Ha") is not None]
    restraint = []
    if k_au is not None and target is not None:
        for t in torsions:
            dev = math.radians(wrap_deg(t["cp2k_torsion_deg"] - target))
            e_au = k_au * dev * dev
            restraint.append({"cp2k_torsion_deg": t["cp2k_torsion_deg"],
                              "deviation_deg": wrap_deg(t["cp2k_torsion_deg"] - target),
                              "restraint_energy_Ha": e_au,
                              "restraint_energy_kcal": e_au * HARTREE_TO_KCAL})
    final_t = torsions[-1] if torsions else None
    return {
        "status": status,
        "status_note": note,
        "run_type": rec.get("run_type"),
        "input": str(inp.relative_to(ROOT)).replace("\\", "/"),
        "input_sha256": sha(inp),
        "output": str(out.relative_to(ROOT)).replace("\\", "/"),
        "output_sha256": sha(out),
        "trajectory": str(traj.relative_to(ROOT)).replace("\\", "/") if traj.exists() else None,
        "trajectory_sha256": sha(traj) if traj.exists() else None,
        "colvar_recognised": "COLVARS| TORSION" in text,
        "restraint_active": k_au is not None,
        "k_au": k_au,
        "k_kcal_mol_rad2": k_au * HARTREE_TO_KCAL if k_au is not None else None,
        "target_deg": target,
        "quartet_1based": list(quartet),
        "planar_deg": planar,
        "sign_convention": "CP2K_TORSION = -IUPAC_dihedral (empirical, acetamide 1-4-2-3)",
        "n_frames": len(torsions),
        "torsions": torsions,
        "energies_Ha": energies,
        "restraint_energy": restraint,
        "restraint_energy_source": "DERIVED_FROM_COLVAR (K and actual torsion)",
        "final_iupac_torsion_deg": (torsions[-1]["iupac_torsion_deg"]
                                    if torsions else None),
        "final_torsion_deg": (torsions[-1]["cp2k_torsion_deg"]
                              if torsions else None),
        "final_deviation_deg": (wrap_deg(torsions[-1]["cp2k_torsion_deg"] - target)
                                if torsions and target is not None else None),
        "final_restraint_energy_kcal": (restraint[-1]["restraint_energy_kcal"]
                                        if restraint else None),
        "final_total_energy_Ha": energies[-1] if energies else rec.get("energy_Ha"),
        "unconstrained_qm_energy_available": False,
        "note": ("The total energy includes the artificial restraint. The "
                 "unconstrained QM energy is not printed by this run and is not "
                 "reconstructed here."),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--trajectory", required=True)
    ap.add_argument("--json", required=True)
    ap.add_argument("--quartet", default="1,4,2,3")
    ap.add_argument("--planar", type=float, default=180.0)
    args = ap.parse_args(argv)
    meta = analyze(ROOT / args.input, ROOT / args.out, ROOT / args.trajectory,
                   tuple(int(v) for v in args.quartet.split(",")), args.planar)
    dest = ROOT / args.json
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: meta.get(k) for k in
                      ("status", "restraint_active", "k_au", "target_deg",
                       "n_frames", "final_torsion_deg", "final_deviation_deg",
                       "final_restraint_energy_kcal")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
