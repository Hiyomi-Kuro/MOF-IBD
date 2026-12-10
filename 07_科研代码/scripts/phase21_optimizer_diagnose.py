#!/usr/bin/env python
"""Phase 21 optimiser-history diagnostics.

The Phase 20 250 Ry history is the primary object: eight BFGS steps with a
clear odd/even energy oscillation, a trust radius that grew to 0.472 A, and a
final maximum gradient still 18.7x above the threshold.  This module turns that
history into machine-readable evidence and audits the restart artefacts, so no
report has to infer coordinates from the last SCF energy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
import sys
from pathlib import Path

import phase21_collect_cp2k as collector

ROOT = Path(__file__).resolve().parents[2]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def step_table(out_path: Path) -> list:
    rec = collector.parse_out(out_path)
    rows = []
    for b in rec.get("opt_blocks", []):
        rows.append({
            "step": b["step"], "energy_Ha": b["energy_Ha"],
            "max_dr": b["max_dr"], "rms_dr": b["rms_dr"],
            "max_force": b["max_force"], "rms_force": b["rms_force"],
            "trust_radius_A": b.get("trust_radius"),
            "step_size_A": b.get("step_size"),
            "decrease_in_energy": b.get("decrease_in_energy"),
            "effective_energy_change_Ha": b.get("effective_energy_change"),
            "predicted_energy_change_Ha": b.get("predicted_energy_change"),
            "time_s": b.get("time_s"),
            "peak_memory_MiB": b.get("peak_memory_MiB"),
        })
    return rows


def oscillation(rows: list) -> dict:
    usable = [r for r in rows if r["energy_Ha"] is not None]
    if len(usable) < 3:
        return {"available": False}
    energies = [r["energy_Ha"] for r in usable]
    steps = [r["step"] for r in usable]
    diffs = [energies[i] - energies[i - 1] for i in range(1, len(energies))]
    even = [e for s, e in zip(steps, energies) if s % 2 == 0]
    odd = [e for s, e in zip(steps, energies) if s % 2 == 1]
    best = min(usable, key=lambda r: r["energy_Ha"])
    last = usable[-1]
    return {
        "available": True,
        "n_steps": len(usable),
        "energies_Ha": energies,
        "consecutive_delta_Ha": [round(d, 12) for d in diffs],
        "n_energy_increases": sum(1 for d in diffs if d > 0),
        "even_step_energies_Ha": even,
        "odd_step_energies_Ha": odd,
        "even_minus_odd_mean_Ha": (statistics.mean(even) - statistics.mean(odd)
                                   if even and odd else None),
        "best_step": best["step"],
        "best_energy_Ha": best["energy_Ha"],
        "last_step": last["step"],
        "last_energy_Ha": last["energy_Ha"],
        "last_minus_best_Ha": last["energy_Ha"] - best["energy_Ha"],
        "last_minus_best_kcal": (last["energy_Ha"] - best["energy_Ha"]) * 627.5094740631,
        "max_consecutive_abs_delta_kcal": max(abs(d) for d in diffs) * 627.5094740631,
    }


def audit_restart(out_path: Path, final_xyz: Path, restart: Path,
                  hessian: Path | None = None) -> dict:
    rec = collector.parse_out(out_path)
    text = out_path.read_text(encoding="utf-8", errors="replace")
    frames = []
    if final_xyz.exists():
        lines = final_xyz.read_text(encoding="utf-8", errors="replace").splitlines()
        i = 0
        while i < len(lines):
            try:
                n = int(lines[i].split()[0])
            except Exception:
                break
            frames.append({"line": i, "n_atoms": n,
                           "comment": lines[i + 1] if i + 1 < len(lines) else ""})
            i += 2 + n
    # Last trajectory frame vs FINAL-1_N.xyz
    final_diff = None
    if final_xyz.exists():
        lines = final_xyz.read_text(encoding="utf-8", errors="replace").splitlines()
        i = 0
        last = None
        while i < len(lines):
            n = int(lines[i].split()[0])
            last = [l.split() for l in lines[i + 2:i + 2 + n]]
            i += 2 + n
        final_name = next(iter(sorted(out_path.parent.glob("*FINAL*.xyz"))), None)
        if final_name and final_name.exists():
            fl = final_name.read_text(encoding="utf-8", errors="replace").splitlines()
            n = int(fl[0].split()[0])
            fin = [l.split() for l in fl[2:2 + n]]
            if last and len(last) == len(fin):
                final_diff = max(abs(float(a[k]) - float(b[k]))
                                 for a, b in zip(last, fin) for k in (1, 2, 3))
    restart_info = {}
    if restart.exists():
        rt = restart.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"&COORD\n(.*?)&END COORD", rt, re.S)
        coords = [l.split() for l in m.group(1).strip().splitlines() if l.strip()] if m else []
        restart_info = {
            "path": restart.relative_to(ROOT).as_posix(),
            "bytes": restart.stat().st_size,
            "sha256": sha(restart),
            "n_atoms": len(coords),
            "step_start_val": (re.search(r"STEP_START_VAL\s+(\d+)", rt).group(1)
                               if re.search(r"STEP_START_VAL\s+(\d+)", rt) else None),
            "has_wavefunction": bool(re.search(r"&WF|WF_CUBE", rt)),
        }
    hess_info = {}
    if hessian and hessian.exists():
        b = hessian.read_bytes()
        hess_info = {"path": hessian.relative_to(ROOT).as_posix(),
                     "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(),
                     "all_zero": all(x == 0 for x in b),
                     "fortran_unformatted": True}
    wfn_files = sorted(p.name for p in out_path.parent.glob("*.wfn"))
    return {
        "output": out_path.relative_to(ROOT).as_posix(),
        "output_sha256": sha(out_path),
        "run_type": rec.get("run_type"),
        "completion_marker": rec.get("geo_opt_completed"),
        "max_iter_marker": rec.get("geo_opt_hit_max_iter"),
        "completed_steps": rec.get("geo_opt_steps_completed"),
        "started_step": rec.get("geo_opt_steps_started"),
        "scf_blocks": rec.get("n_scf_blocks"),
        "trajectory": {
            "path": final_xyz.relative_to(ROOT).as_posix(),
            "bytes": final_xyz.stat().st_size if final_xyz.exists() else None,
            "sha256": sha(final_xyz) if final_xyz.exists() else None,
            "n_frames": len(frames),
            "frames": frames,
            "last_frame_vs_final_max_coord_diff_A": final_diff,
        },
        "restart": restart_info,
        "hessian": hess_info,
        "wfn_files_present": wfn_files,
        "usable_for_electronic_restart": bool(restart_info.get("has_wavefunction")),
        "usable_for_geometry_restart": bool(
            restart_info and restart_info.get("n_atoms") == rec.get("n_atoms", 46)
            and final_diff is not None and final_diff < 1e-6
            and hess_info and not hess_info.get("all_zero")),
        "note": ("A geometry/Hessian restart is not an electronic restart. "
                 "No WFN means the next SCF must start from ATOMIC."),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="03_UPA分子研究/Phase20_UPA_QM/preopt/upa_neutral_c1_preopt250.out")
    ap.add_argument("--trajectory",
                    default="03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-pos-1.xyz")
    ap.add_argument("--restart",
                    default="03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-1.restart")
    ap.add_argument("--hessian",
                    default="03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-BFGS.Hessian")
    ap.add_argument("--json",
                    default="03_UPA分子研究/Phase21_UPA_QM/preopt_audit_phase21.json")
    args = ap.parse_args(argv)

    out = ROOT / args.out
    rows = step_table(out)
    rec = collector.parse_out(out)
    meta = {
        "phase": 21,
        "collector": "phase21_collect_cp2k.py",
        "status": collector.classify(rec, 0)[0],
        "status_note": collector.classify(rec, 0)[1],
        "four_criteria_last_step": rec.get("geo_opt_criteria"),
        "criteria_pass": rec.get("geo_opt_criteria_pass"),
        "steps": rows,
        "oscillation": oscillation(rows),
        "restart_audit": audit_restart(out, ROOT / args.trajectory,
                                       ROOT / args.restart, ROOT / args.hessian),
    }
    dest = ROOT / args.json
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": meta["status"],
                      "n_steps": meta["oscillation"].get("n_steps"),
                      "best_step": meta["oscillation"].get("best_step"),
                      "last_minus_best_kcal": meta["oscillation"].get("last_minus_best_kcal"),
                      "last_max_force": rows[-1]["max_force"] if rows else None,
                      "json": str(dest.relative_to(ROOT))}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
