#!/usr/bin/env python
"""Phase 21 250 vs 300 Ry force comparison and 300 Ry input audit.

The comparison is per atom and per Cartesian component, not two scalar
gradients.  It requires the two inputs to describe the same geometry (element
sequence and coordinates) and both outputs to contain a complete
``FORCES| Atomic forces`` table.

If the 300 Ry output is absent (the local resource gate refuses it), the module
reports ``NOT_RUN`` and writes no comparison numbers.  It never substitutes a
different geometry or an energy-only run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_FLOAT = r"[-+]?\d+\.\d+(?:[eE][-+]?\d+)?"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_coord_block(path: Path) -> list:
    t = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"&COORD\n(.*?)&END COORD", t, re.S)
    if not m:
        return []
    return [l.split() for l in m.group(1).strip().splitlines() if l.strip()]


def parse_forces(path: Path) -> dict:
    t = path.read_text(encoding="utf-8", errors="replace")
    start = t.find("FORCES| Atomic forces")
    if start < 0:
        return {"complete": False, "atoms": [], "reason": "no FORCES| Atomic forces table"}
    chunk = t[start:start + 200000]
    atoms = []
    for line in chunk.splitlines():
        m = re.match(rf"FORCES\|\s+(\d+)\s+({_FLOAT})\s+({_FLOAT})\s+({_FLOAT})\s+({_FLOAT})", line)
        if m:
            atoms.append({"index": int(m.group(1)),
                          "fx": float(m.group(2)), "fy": float(m.group(3)),
                          "fz": float(m.group(4)), "fnorm": float(m.group(5))})
    energy = re.search(rf"ENERGY\| Total FORCE_EVAL \( QS \) energy \[hartree\]\s+({_FLOAT})", t)
    total = re.search(rf"FORCES\|\s*Total atomic force\s+({_FLOAT})", t)
    return {"complete": bool(atoms), "n_atoms": len(atoms), "atoms": atoms,
            "energy_Ha": float(energy.group(1)) if energy else None,
            "total_atomic_force": float(total.group(1)) if total else None,
            "sha256": sha(path), "path": str(path.relative_to(ROOT)).replace("\\", "/")}


def _corr(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    vx = sum((x - mx) ** 2 for x in xs)
    vy = sum((y - my) ** 2 for y in ys)
    return cov / math.sqrt(vx * vy) if vx > 0 and vy > 0 else None


def compare_forces(a: dict, b: dict) -> dict:
    if not a.get("complete") or not b.get("complete"):
        return {"complete": False, "reason": "one or both force tables are incomplete"}
    if a["n_atoms"] != b["n_atoms"]:
        return {"complete": False, "reason": "atom count mismatch"}
    comps_a, comps_b, per_atom = [], [], []
    max_comp = 0.0
    for ia, ib in zip(a["atoms"], b["atoms"]):
        if ia["index"] != ib["index"]:
            return {"complete": False, "reason": f"atom index mismatch {ia['index']} vs {ib['index']}"}
        d = [ib["fx"] - ia["fx"], ib["fy"] - ia["fy"], ib["fz"] - ia["fz"]]
        max_comp = max(max_comp, *(abs(x) for x in d))
        comps_a += [ia["fx"], ia["fy"], ia["fz"]]
        comps_b += [ib["fx"], ib["fy"], ib["fz"]]
        per_atom.append({"index": ia["index"],
                         "f250": [ia["fx"], ia["fy"], ia["fz"]],
                         "f300": [ib["fx"], ib["fy"], ib["fz"]],
                         "delta": d,
                         "delta_norm": math.sqrt(sum(x * x for x in d)),
                         "fnorm_delta": ib["fnorm"] - ia["fnorm"]})
    n = len(comps_a)
    rms_comp = math.sqrt(sum((x - y) ** 2 for x, y in zip(comps_a, comps_b)) / n)
    vec_delta = [p["delta_norm"] for p in per_atom]
    return {
        "complete": True,
        "n_atoms": len(per_atom),
        "max_component_error_Ha_bohr": max_comp,
        "rms_component_error_Ha_bohr": rms_comp,
        "max_vector_norm_delta_Ha_bohr": max(vec_delta),
        "rms_vector_norm_delta_Ha_bohr": math.sqrt(sum(v * v for v in vec_delta) / len(vec_delta)),
        "force_component_correlation": _corr(comps_a, comps_b),
        "max_total_force_250": a.get("total_atomic_force"),
        "max_total_force_300": b.get("total_atomic_force"),
        "energy_250_Ha": a.get("energy_Ha"),
        "energy_300_Ha": b.get("energy_Ha"),
        "energy_delta_kcal": ((b["energy_Ha"] - a["energy_Ha"]) * 627.5094740631
                              if a.get("energy_Ha") is not None
                              and b.get("energy_Ha") is not None else None),
        "per_atom": per_atom,
    }


def audit_inputs(force250: Path, force300: Path) -> dict:
    c250, c300 = read_coord_block(force250), read_coord_block(force300)
    same_elements = [x[0] for x in c250] == [x[0] for x in c300]
    max_diff = (max(abs(float(a[k]) - float(b[k]))
                    for a, b in zip(c250, c300) for k in (1, 2, 3))
                if c250 and len(c250) == len(c300) else None)
    return {
        "force250_input": force250.relative_to(ROOT).as_posix(),
        "force250_input_sha256": sha(force250),
        "force300_input": force300.relative_to(ROOT).as_posix(),
        "force300_input_sha256": sha(force300),
        "n_atoms_250": len(c250), "n_atoms_300": len(c300),
        "element_sequence_identical": same_elements,
        "max_coordinate_diff_A": max_diff,
        "same_geometry": bool(same_elements and max_diff is not None and max_diff < 1e-6),
        "force250_output_exists": force250.with_suffix(".out").exists(),
        "force300_output_exists": force300.with_suffix(".out").exists(),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force250", default="03_UPA分子研究/Phase20_UPA_QM/forces/upa_neutral_c1_force250.inp")
    ap.add_argument("--force300", default="03_UPA分子研究/Phase21_UPA_QM/forces/upa_neutral_c1_force300.inp")
    ap.add_argument("--json", default="03_UPA分子研究/Phase21_UPA_QM/forces/force250_300_status.json")
    args = ap.parse_args(argv)

    f250, f300 = ROOT / args.force250, ROOT / args.force300
    audit = audit_inputs(f250, f300)
    out250, out300 = f250.with_suffix(".out"), f300.with_suffix(".out")
    meta = {"input_audit": audit,
            "status": "NOT_RUN" if not out300.exists() else "AVAILABLE",
            "comparison": None}
    if out300.exists() and out250.exists():
        meta["comparison"] = compare_forces(parse_forces(out250), parse_forces(out300))
    else:
        meta["reason"] = ("300 Ry output absent; local resource gate refuses the job. "
                          "The input is kept for the HPC bundle and is NOT a completed "
                          "precision check.")
    dest = ROOT / args.json
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": meta["status"], **audit}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
