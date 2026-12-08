#!/usr/bin/env python
"""Phase 16: regenerate UPA / T1-v3 INITIAL_GEOMETRY_ONLY placements.

The T1 host is the Phase 16 v3 candidate (heavy atoms identical to v1/v2,
methyl-H torsion chosen by the corrected clearance-maximising rule).  No
energy, no adsorption claim: the T1 chemistry gate is still open.

Outputs: 05_载药计算/Phase16_UPA_Zr6_initial_geometry/
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np
from rdkit import Chem

ROOT = Path(__file__).resolve().parents[2]
T1 = ROOT / "04_MOF_MCOF" / "Phase16_T1_review_packet" / "T1_v3_candidate.xyz"
OUT = ROOT / "05_载药计算" / "Phase16_UPA_Zr6_initial_geometry"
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


def host_roles(atoms):
    """Minimal role assignment for contact annotation (Zr/O/C/H)."""
    xyz = np.array([p for _, p in atoms])
    roles = {}
    for i, (e, p) in enumerate(atoms):
        if e == "Zr":
            roles[i] = "Zr_node"
    for i, (e, p) in enumerate(atoms):
        if e != "O":
            continue
        zr = [j for j, (e2, p2) in enumerate(atoms) if e2 == "Zr" and np.linalg.norm(p - p2) < 2.55]
        h = [j for j, (e2, p2) in enumerate(atoms) if e2 == "H" and np.linalg.norm(p - p2) < 1.15]
        c = [j for j, (e2, p2) in enumerate(atoms) if e2 == "C" and np.linalg.norm(p - p2) < 1.65]
        if len(zr) == 3 and h:
            roles[i] = "mu3_OH"
        elif len(zr) == 3:
            roles[i] = "mu3_O"
        elif len(zr) >= 1 and c:
            roles[i] = "carboxylate_O"
        else:
            roles[i] = "other_O"
    for i, (e, p) in enumerate(atoms):
        if e == "C":
            o = [j for j, (e2, p2) in enumerate(atoms) if e2 == "O" and np.linalg.norm(p - p2) < 1.65]
            h = [j for j, (e2, p2) in enumerate(atoms) if e2 == "H" and np.linalg.norm(p - p2) < 1.25]
            c = [j for j, (e2, p2) in enumerate(atoms) if e2 == "C" and np.linalg.norm(p - p2) < 1.75]
            if len(o) == 2 and len(h) == 1:
                roles[i] = "formate_C"
            elif len(o) == 2 and len(c) == 1:
                roles[i] = "acetate_carboxyl_C"
            elif len(c) == 1 and len(h) == 3:
                roles[i] = "acetate_methyl_C"
            else:
                roles[i] = "other_C"
    return roles


def guest_names(state):
    """Return 1-based atom names in the Phase 15 mol2 order (same order as the SDF)."""
    p = ROOT / "03_UPA分子研究" / "Phase15_UPA_ForceField" / state / f"UPA_{state}_gaff2.mol2"
    names = []
    sec = None
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("@<TRIPOS>"):
            sec = line.strip().split(">")[1]
            continue
        if sec == "ATOM" and line.strip():
            names.append(line.split()[1])
    return names


def main():
    host = read_xyz(T1)
    host_xyz = np.array([p for _, p in host])
    host_center = host_xyz.mean(axis=0)
    host_radius = float(np.max(np.linalg.norm(host_xyz - host_center, axis=1)))
    hroles = host_roles(host)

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
        gnames = guest_names(state)
        guest = read_sdf_xyz(path)
        g_xyz = np.array([p for _, p in guest])
        g_center = g_xyz.mean(axis=0)
        cov = np.cov((g_xyz - g_center).T)
        eigvals, eigvecs = np.linalg.eigh(cov)
        long_axis = eigvecs[:, np.argmax(eigvals)]
        for dname, d in directions.items():
            for rot_deg in (0, 90):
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
                rel = (g_xyz - g_center) @ R.T
                proj = rel @ v
                shift = host_radius + 3.2 - float(proj.min())
                target = host_center + v * shift
                placed = rel + target

                g_heavy = [i for i, (e, _) in enumerate(guest) if e != "H"]
                h_heavy = [i for i, (e, _) in enumerate(host) if e != "H"]
                dmin = 99.0
                worst = None
                n_clash = 0
                for i in g_heavy:
                    for j in h_heavy:
                        dd = float(np.linalg.norm(placed[i] - host_xyz[j]))
                        if dd < dmin:
                            dmin = dd
                            worst = (i, j)
                        if dd < 2.5:
                            n_clash += 1
                gi, hj = worst
                # closest H-bond-like pair (guest H to host O/N) if any
                hb = None
                for i, (e, _) in enumerate(guest):
                    if e != "H":
                        continue
                    for j, (e2, _) in enumerate(host):
                        if e2 not in ("O", "N"):
                            continue
                        dd = float(np.linalg.norm(placed[i] - host_xyz[j]))
                        if dd < 2.6 and (hb is None or dd < hb[0]):
                            hb = (dd, i, j)
                name = f"{state}_{dname.replace('+','p').replace('-','m')}_rot{rot_deg}"
                xyz_path = OUT / f"{name}.xyz"
                lines = [str(len(host) + len(guest)),
                         f"INITIAL_GEOMETRY_ONLY {name}; T1 v3 candidate not approved; no energy"]
                for e, p in host:
                    lines.append(f"{e:<2} {p[0]:14.6f} {p[1]:14.6f} {p[2]:14.6f}")
                for i, (e, _) in enumerate(guest):
                    p = placed[i]
                    lines.append(f"{e:<2} {p[0]:14.6f} {p[1]:14.6f} {p[2]:14.6f}")
                xyz_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
                rows.append({
                    "name": name, "state": state, "direction": dname, "rotation_deg": rot_deg,
                    "n_atoms": len(host) + len(guest),
                    "net_charge": 0 if state == "neutral" else 1,
                    "guest_centroid_to_host_centroid_A": round(float(np.linalg.norm(target - host_center)), 3),
                    "host_radius_A": round(host_radius, 3),
                    "min_guest_host_heavy_atom_A": round(dmin, 3),
                    "closest_guest_atom": f"{gnames[gi]}({guest[gi][0]})" if gi < len(gnames) else guest[gi][0],
                    "closest_host_atom": f"{hj}:{host[hj][0]}:{hroles.get(hj,'?')}",
                    "n_guest_host_heavy_contacts_lt_2p5A": n_clash,
                    "closest_H_to_host_ON_A": round(hb[0], 3) if hb else None,
                    "closest_H_guest_atom": gnames[hb[1]] if hb and hb[1] < len(gnames) else None,
                    "closest_H_host_atom": hb[2] if hb else None,
                    "status": "INITIAL_GEOMETRY_ONLY",
                    "boundary": "No energy, no adsorption claim; T1 remains STRUCTURE_CHEMISTRY_REVIEW_PENDING.",
                })

    with (OUT / "initial_geometry_manifest.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # 12 representatives: per state and direction, keep the rotation with the larger min contact
    reps = []
    for state in states:
        for dname in directions:
            cand = [r for r in rows if r["state"] == state and r["direction"] == dname]
            reps.append(max(cand, key=lambda r: r["min_guest_host_heavy_atom_A"]))
    with (OUT / "representative_12_manifest.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(reps[0].keys()))
        w.writeheader()
        w.writerows(reps)

    summary = {
        "host": "04_MOF_MCOF/Phase16_T1_review_packet/T1_v3_candidate.xyz",
        "host_radius_A": round(host_radius, 3),
        "n_geometries": len(rows),
        "n_representatives": len(reps),
        "min_contact_A": min(r["min_guest_host_heavy_atom_A"] for r in rows),
        "max_clashes": max(r["n_guest_host_heavy_contacts_lt_2p5A"] for r in rows),
        "status": "INITIAL_GEOMETRY_ONLY",
        "boundary": ("No interaction energy is computed. P4 is blocked by T1 chemistry review and "
                     "by the absence of a converged production DFT method."),
        "rows": rows,
        "representatives": [r["name"] for r in reps],
    }
    (OUT / "initial_geometry_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("n_geometries", "n_representatives",
                                              "min_contact_A", "max_clashes", "representatives")},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
