#!/usr/bin/env python
"""Build INITIAL_GEOMETRY_ONLY UPA / T1-v2 rigid-body placements.

No energy, no adsorption claim.  The T1 cluster is still
STRUCTURE_CHEMISTRY_REVIEW_PENDING, so these are geometric starting points for
a future, gated study only.
"""
from __future__ import annotations

import csv
import glob
import json
import math
from pathlib import Path

import numpy as np
from rdkit import Chem

ROOT = Path(__file__).resolve().parents[2]
T1 = ROOT / "04_MOF_MCOF" / "T1_chemistry_review_packet" / "T1_v2_candidate.xyz"
OUT = ROOT / "05_载药计算" / "Phase15_UPA_Zr6_initial_geometry"
OUT.mkdir(parents=True, exist_ok=True)


def read_xyz(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append((p[0], np.array([float(p[1]), float(p[2]), float(p[3])])))
    return atoms


def read_sdf_xyz(path):
    text = path.read_text(encoding="utf-8")
    block = text.split("$$$$")[0]
    mol = Chem.MolFromMolBlock(block, removeHs=False, sanitize=True)
    conf = mol.GetConformer()
    atoms = []
    for a in mol.GetAtoms():
        p = conf.GetAtomPosition(a.GetIdx())
        atoms.append((a.GetSymbol(), np.array([p.x, p.y, p.z])))
    return atoms


def rotation_matrix(axis, angle):
    axis = axis / np.linalg.norm(axis)
    c, s = math.cos(angle), math.sin(angle)
    x, y, z = axis
    return np.array([
        [c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
        [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
        [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)],
    ])


def main():
    host = read_xyz(T1)
    host_xyz = np.array([p for _, p in host])
    host_center = host_xyz.mean(axis=0)
    host_radius = float(np.max(np.linalg.norm(host_xyz - host_center, axis=1)))

    states = {
        "neutral": ROOT / "03_UPA分子研究" / "Phase15_UPA_Conformers" / "UPA_neutral_lowest_MMFF94s.sdf",
        "N9_plus": ROOT / "03_UPA分子研究" / "Phase15_UPA_Conformers" / "UPA_N9_plus_lowest_MMFF94s.sdf",
    }
    directions = {
        "+x": np.array([1.0, 0, 0]), "-x": np.array([-1.0, 0, 0]),
        "+y": np.array([0, 1.0, 0]), "-y": np.array([0, -1.0, 0]),
        "+z": np.array([0, 0, 1.0]), "-z": np.array([0, 0, -1.0]),
    }
    rows = []
    for state, path in states.items():
        guest = read_sdf_xyz(path)
        g_xyz = np.array([p for _, p in guest])
        g_center = g_xyz.mean(axis=0)
        # principal axis of the guest (long axis)
        cov = np.cov((g_xyz - g_center).T)
        eigvals, eigvecs = np.linalg.eigh(cov)
        long_axis = eigvecs[:, np.argmax(eigvals)]
        for dname, d in directions.items():
            for rot_deg in (0, 90):
                # align guest long axis with the approach direction, then rotate about it
                v = d / np.linalg.norm(d)
                a = long_axis / np.linalg.norm(long_axis)
                if np.allclose(a, v):
                    R = np.eye(3)
                else:
                    axis = np.cross(a, v)
                    if np.linalg.norm(axis) < 1e-8:
                        axis = np.array([1.0, 0, 0])
                    angle = math.acos(max(-1.0, min(1.0, float(np.dot(a, v)))))
                    R = rotation_matrix(axis, angle)
                R2 = rotation_matrix(v, math.radians(rot_deg))
                R = R2 @ R
                # place guest so its closest atom along v is 3.2 A beyond the host radius
                rel = (g_xyz - g_center) @ R.T
                proj = rel @ v
                shift = host_radius + 3.2 - float(proj.min())
                target = host_center + v * shift
                placed = rel + target
                # minimum heavy-atom distance between guest and host
                g_heavy = [i for i, (e, _) in enumerate(guest) if e != "H"]
                h_heavy = [i for i, (e, _) in enumerate(host) if e != "H"]
                dmin = 99.0
                n_clash = 0
                for i in g_heavy:
                    for j in h_heavy:
                        dd = float(np.linalg.norm(placed[i] - host_xyz[j]))
                        dmin = min(dmin, dd)
                        if dd < 2.5:
                            n_clash += 1
                name = f"{state}_{dname.replace('+','p').replace('-','m')}_rot{rot_deg}"
                xyz_path = OUT / f"{name}.xyz"
                lines = [str(len(host) + len(guest)), f"INITIAL_GEOMETRY_ONLY {name}; T1 v2 candidate not approved"]
                for e, p in host:
                    lines.append(f"{e:<2} {p[0]:14.6f} {p[1]:14.6f} {p[2]:14.6f}")
                for i, (e, _) in enumerate(guest):
                    p = placed[i]
                    lines.append(f"{e:<2} {p[0]:14.6f} {p[1]:14.6f} {p[2]:14.6f}")
                xyz_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
                rows.append({"name": name, "state": state, "direction": dname, "rotation_deg": rot_deg,
                             "guest_centroid_to_host_centroid_A": round(float(np.linalg.norm(target - host_center)), 3),
                             "host_radius_A": round(host_radius, 3),
                             "min_guest_host_heavy_atom_A": round(dmin, 3),
                             "n_guest_host_heavy_contacts_lt_2p5A": n_clash,
                             "status": "INITIAL_GEOMETRY_ONLY",
                             "net_charge": 0 if state == "neutral" else 1,
                             "boundary": "No energy, no adsorption claim; T1 is STRUCTURE_CHEMISTRY_REVIEW_PENDING."})

    with (OUT / "initial_geometry_manifest.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (OUT / "initial_geometry_summary.json").write_text(json.dumps({
        "host": "04_MOF_MCOF/T1_chemistry_review_packet/T1_v2_candidate.xyz",
        "host_radius_A": round(host_radius, 3),
        "n_geometries": len(rows),
        "min_contact_A": min(r["min_guest_host_heavy_atom_A"] for r in rows),
        "max_clashes": max(r["n_guest_host_heavy_contacts_lt_2p5A"] for r in rows),
        "status": "INITIAL_GEOMETRY_ONLY",
        "boundary": "No interaction energy is computed. The gate for energies is BLOCKED_BY_T1_CHEMISTRY_REVIEW.",
        "rows": rows,
    }, indent=2), encoding="utf-8")
    print(json.dumps({"n_geometries": len(rows), "min_contact_A": min(r["min_guest_host_heavy_atom_A"] for r in rows),
                      "max_clashes": max(r["n_guest_host_heavy_contacts_lt_2p5A"] for r in rows)}, indent=2))


if __name__ == "__main__":
    main()
