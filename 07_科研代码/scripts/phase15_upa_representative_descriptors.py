#!/usr/bin/env python
"""Correct SMARTS-based descriptors for the Phase 15 UPA representative conformers.

Reads the representative SDF written by phase15_upa_conformer_sampling.py and
computes ring pucker, amide/rotatable-bond dihedrals and principal-axis shape
descriptors without relying on hard-coded SDF atom indices.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

from rdkit import Chem, RDLogger
from rdkit.Chem import rdMolTransforms

RDLogger.DisableLog("rdApp.*")

ROOT = Path(__file__).resolve().parents[2]
CONF = ROOT / "03_UPA分子研究" / "Phase15_UPA_Conformers"


def plane_deviation(conf, idxs):
    pts = [conf.GetAtomPosition(i) for i in idxs]
    n = len(pts)
    cx = sum(p.x for p in pts) / n
    cy = sum(p.y for p in pts) / n
    cz = sum(p.z for p in pts) / n
    xx = xy = xz = yy = yz = zz = 0.0
    for p in pts:
        dx, dy, dz = p.x - cx, p.y - cy, p.z - cz
        xx += dx * dx; xy += dx * dy; xz += dx * dz
        yy += dy * dy; yz += dy * dz; zz += dz * dz
    a = [[xx, xy, xz], [xy, yy, yz], [xz, yz, zz]]
    v = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    for _ in range(60):
        p, q = max(((0, 1), (0, 2), (1, 2)), key=lambda t: abs(a[t[0]][t[1]]))
        if abs(a[p][q]) < 1e-12:
            break
        phi = 0.5 * math.atan2(2 * a[p][q], a[q][q] - a[p][p])
        c, s = math.cos(phi), math.sin(phi)
        for k in range(3):
            akp, akq = a[k][p], a[k][q]
            a[k][p] = c * akp - s * akq
            a[k][q] = s * akp + c * akq
        for k in range(3):
            apk, aqk = a[p][k], a[q][k]
            a[p][k] = c * apk - s * aqk
            a[q][k] = s * apk + c * aqk
        for k in range(3):
            vkp, vkq = v[k][p], v[k][q]
            v[k][p] = c * vkp - s * vkq
            v[k][q] = s * vkp + c * vkq
    normal = min(range(3), key=lambda i: a[i][i])
    nx, ny, nz = v[0][normal], v[1][normal], v[2][normal]
    return max(abs((p.x - cx) * nx + (p.y - cy) * ny + (p.z - cz) * nz) for p in pts)


def shape(mol, conf):
    idxs = [a.GetIdx() for a in mol.GetAtoms() if a.GetAtomicNum() > 1]
    pts = [conf.GetAtomPosition(i) for i in idxs]
    n = len(pts)
    c = [sum(getattr(p, k) for p in pts) / n for k in "xyz"]
    xx = xy = xz = yy = yz = zz = 0.0
    for p in pts:
        dx, dy, dz = p.x - c[0], p.y - c[1], p.z - c[2]
        xx += dx * dx; xy += dx * dy; xz += dx * dz
        yy += dy * dy; yz += dy * dz; zz += dz * dz
    a = [[xx / n, xy / n, xz / n], [xy / n, yy / n, yz / n], [xz / n, yz / n, zz / n]]
    v = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    for _ in range(80):
        p, q = max(((0, 1), (0, 2), (1, 2)), key=lambda t: abs(a[t[0]][t[1]]))
        if abs(a[p][q]) < 1e-14:
            break
        phi = 0.5 * math.atan2(2 * a[p][q], a[q][q] - a[p][p])
        cc, ss = math.cos(phi), math.sin(phi)
        for k in range(3):
            akp, akq = a[k][p], a[k][q]
            a[k][p] = cc * akp - ss * akq
            a[k][q] = ss * akp + cc * akq
        for k in range(3):
            apk, aqk = a[p][k], a[q][k]
            a[p][k] = cc * apk - ss * aqk
            a[q][k] = ss * apk + cc * aqk
        for k in range(3):
            vkp, vkq = v[k][p], v[k][q]
            v[k][p] = cc * vkp - ss * vkq
            v[k][q] = ss * vkp + cc * vkq
    eig = [max(a[i][i], 0.0) for i in range(3)]
    order = sorted(range(3), key=lambda i: eig[i], reverse=True)
    ext = []
    for k in order:
        axis = [v[0][k], v[1][k], v[2][k]]
        proj = [(p.x - c[0]) * axis[0] + (p.y - c[1]) * axis[1] + (p.z - c[2]) * axis[2] for p in pts]
        ext.append(max(proj) - min(proj))
    return ext[0], ext[1], ext[2], math.sqrt(sum(eig))


def descriptors(mol):
    conf = mol.GetConformer()
    rings = [list(r) for r in Chem.GetSymmSSSR(mol)]
    pyr = None
    for r in rings:
        if len(r) == 5:
            els = [mol.GetAtomWithIdx(i).GetSymbol() for i in r]
            if els.count("N") == 1 and els.count("C") == 4 and not all(mol.GetAtomWithIdx(i).GetIsAromatic() for i in r):
                pyr = r
                break
    if pyr is None:
        raise RuntimeError("pyrrolidine ring not found")
    n_ring = [i for i in pyr if mol.GetAtomWithIdx(i).GetSymbol() == "N"][0]

    c_carb = None
    for nb in mol.GetAtomWithIdx(n_ring).GetNeighbors():
        if nb.GetSymbol() != "C":
            continue
        if any(b.GetBondType() == Chem.BondType.DOUBLE and b.GetOtherAtom(nb).GetSymbol() == "O" for b in nb.GetBonds()):
            c_carb = nb.GetIdx()
            break
    if c_carb is None:
        raise RuntimeError("carbonyl C not found")
    n_amide = [nb.GetIdx() for nb in mol.GetAtomWithIdx(c_carb).GetNeighbors()
               if nb.GetSymbol() == "N" and nb.GetIdx() != n_ring][0]
    c_alpha = [nb.GetIdx() for nb in mol.GetAtomWithIdx(n_amide).GetNeighbors()
               if nb.GetSymbol() == "C" and nb.GetIdx() != c_carb][0]
    c_cf3 = [nb.GetIdx() for nb in mol.GetAtomWithIdx(c_alpha).GetNeighbors()
             if nb.GetSymbol() == "C" and nb.GetIdx() != n_amide
             and any(b.GetOtherAtom(nb).GetSymbol() == "F" for b in nb.GetBonds())][0]
    f_idx = [nb.GetIdx() for nb in mol.GetAtomWithIdx(c_cf3).GetNeighbors() if nb.GetSymbol() == "F"][0]

    c_ring_n = [i for i in pyr if i != n_ring and mol.GetAtomWithIdx(i).GetSymbol() == "C"
                and mol.GetBondBetweenAtoms(n_ring, i)][0]

    c_aryl = c_ar = None
    for i in pyr:
        if i == n_ring:
            continue
        for nb in mol.GetAtomWithIdx(i).GetNeighbors():
            if nb.GetIsAromatic() and nb.GetSymbol() == "C":
                c_aryl, c_ar = i, nb.GetIdx()
                break
        if c_aryl is not None:
            break
    if c_aryl is None:
        raise RuntimeError("aryl link not found")
    c_ar_next = [nb.GetIdx() for nb in mol.GetAtomWithIdx(c_ar).GetNeighbors()
                 if nb.GetIdx() != c_aryl and nb.GetIsAromatic()][0]
    c_ring_aryl = [i for i in pyr if i != c_aryl and mol.GetBondBetweenAtoms(c_aryl, i)][0]

    c_ethyl_ring = c_ethyl_ch2 = c_ethyl_ch3 = None
    for i in pyr:
        if i in (n_ring, c_aryl):
            continue
        for nb in mol.GetAtomWithIdx(i).GetNeighbors():
            if nb.GetSymbol() == "C" and not nb.GetIsAromatic():
                ch3 = [n2.GetIdx() for n2 in nb.GetNeighbors()
                       if n2.GetSymbol() == "C" and n2.GetIdx() != i]
                if ch3:
                    c_ethyl_ring, c_ethyl_ch2, c_ethyl_ch3 = i, nb.GetIdx(), ch3[0]
                    break
        if c_ethyl_ring is not None:
            break
    c_ring_ethyl_next = [i for i in pyr if i != c_ethyl_ring and mol.GetBondBetweenAtoms(c_ethyl_ring, i)][0]

    def dih(a, b, c, d):
        return round(rdMolTransforms.GetDihedralDeg(conf, a, b, c, d), 2)

    L, W, T, rg = shape(mol, conf)
    return {
        "pyrrolidine_plane_dev_A": round(plane_deviation(conf, pyr), 4),
        "tertiary_amide_Nring_C_O_N_deg": dih(c_ring_n, n_ring, c_carb, n_amide),
        "secondary_amide_N_C_O_N_Calpha_deg": dih(n_ring, c_carb, n_amide, c_alpha),
        "ethyl_link_CH3_CH2_Cring_Cring_deg": dih(c_ethyl_ch3, c_ethyl_ch2, c_ethyl_ring, c_ring_ethyl_next) if c_ethyl_ring is not None else None,
        "aryl_link_Cring_Cring_Car_Car_deg": dih(c_ring_aryl, c_aryl, c_ar, c_ar_next),
        "CH2_CF3_N_C_C_F_deg": dih(n_amide, c_alpha, c_cf3, f_idx),
        "long_axis_A": round(L, 3), "mid_axis_A": round(W, 3),
        "short_axis_A": round(T, 3), "radius_gyration_A": round(rg, 3),
        "pyrrolidine_atoms": ";".join(str(i) for i in pyr),
    }


def main():
    rows = []
    for state in ("neutral", "N9_plus", "N17_plus"):
        path = CONF / f"UPA_{state}_representative_conformers.sdf"
        text = path.read_text(encoding="utf-8")
        blocks = [b for b in text.split("$$$$") if b.strip()]
        for k, block in enumerate(blocks):
            mol = Chem.MolFromMolBlock(block.lstrip("\n"), removeHs=False, sanitize=True)
            if mol is None:
                raise RuntimeError(f"failed to parse block {k} of {state}")
            d = descriptors(mol)
            d["state"] = state
            d["cluster_order"] = k
            rows.append(d)
    keys = ["state", "cluster_order", "pyrrolidine_atoms", "pyrrolidine_plane_dev_A",
            "tertiary_amide_Nring_C_O_N_deg", "secondary_amide_N_C_O_N_Calpha_deg",
            "ethyl_link_CH3_CH2_Cring_Cring_deg", "aryl_link_Cring_Cring_Car_Car_deg",
            "CH2_CF3_N_C_C_F_deg", "long_axis_A", "mid_axis_A", "short_axis_A", "radius_gyration_A"]
    with (CONF / "UPA_representative_descriptors.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in keys})
    print(f"wrote {len(rows)} representative descriptors")
    for r in rows[:3]:
        print(r)


if __name__ == "__main__":
    main()
