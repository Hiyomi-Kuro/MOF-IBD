#!/usr/bin/env python
"""Phase 17 chemically targeted UPA / T1-v3 pose set.

Phase 16 placed UPA by aligning its long axis to +/-x/y/z, which produced
collision-free boxes but not chemically meaningful contacts (the closest atom was
usually a CF3 fluorine).  This script builds poses around explicit donor/acceptor
pairs instead:

  A. UPA carbonyl O ... mu3-OH donor
  B. UPA amide N-H ... carboxylate O acceptor
  C. neutral N9 acceptor ... mu3-OH donor;
     N9+ N9-H donor ... carboxylate O acceptor
  D. UPA aromatic ring ... BTC-edge ring (BTC-edge model only)

Placement is rigid: the anchor atom is put on the H-bond axis at a target
distance, then the guest is rotated about that axis in 15 deg steps.  Every
attempt is recorded, including rejected ones.  No docking score, no energy, no
minimisation.

Status: PRELIMINARY_GEOMETRY_ONLY.  T1 is still STRUCTURE_CHEMISTRY_REVIEW_PENDING.

Outputs: 05_载药计算/Phase17_UPA_Zr6_chemical_pose_set/
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np
from rdkit import Chem

from phase17_io import write_csv_retry, write_text_retry

ROOT = Path(__file__).resolve().parents[2]
T1 = ROOT / "04_MOF_MCOF" / "Phase17_T1_review_packet" / "T1_phase17_joint_candidate.xyz"
BTC = ROOT / "04_MOF_MCOF" / "Phase16_T1_review_packet" / "BTC_edge" / "T1_BTC_edge_candidate.xyz"
CONF = ROOT / "03_UPA分子研究" / "Phase15_UPA_Conformers"
FF = ROOT / "03_UPA分子研究" / "Phase15_UPA_ForceField"
OUT = ROOT / "05_载药计算" / "Phase17_UPA_Zr6_chemical_pose_set"
POSES = OUT / "poses"

N_CONFORMERS = 3
ROT_STEP = 15
HBOND_TARGET = 2.0
HBOND_MIN = 1.55
HBOND_MAX = 2.35
ANGLE_MIN = 150.0
CLASH_SEVERE = 2.10
CLASH_WARN = 2.45
VDW = {"H": 1.20, "C": 1.70, "N": 1.55, "O": 1.52, "F": 1.47, "Zr": 1.75}

STATES = {
    "neutral": {"dir": "neutral", "start_charge": 0,
                "sdf": "UPA_neutral_representative_conformers.sdf",
                "mol2": "UPA_neutral_gaff2.mol2", "prefix": "UPA_neutral",
                "lowest": "UPA_neutral_lowest_MMFF94s.sdf"},
    "N9_plus": {"dir": "N9_plus", "start_charge": 1,
                "sdf": "UPA_N9_plus_representative_conformers.sdf",
                "mol2": "UPA_N9_plus_gaff2.mol2", "prefix": "UPA_N9_plus",
                "lowest": "UPA_N9_plus_lowest_MMFF94s.sdf"},
}


def read_xyz(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append({"index": len(atoms), "element": p[0],
                      "xyz": np.array([float(p[1]), float(p[2]), float(p[3])])})
    return atoms


def write_xyz(path: Path, atoms, comment: str):
    lines = [str(len(atoms)), comment]
    for a in atoms:
        p = a["xyz"]
        lines.append(f"{a['element']:<2} {p[0]:14.6f} {p[1]:14.6f} {p[2]:14.6f}")
    write_text_retry(path, "\n".join(lines) + "\n")


def sha_text(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def parse_mol2_names(path: Path):
    names, sec = [], None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("@<TRIPOS>"):
            sec = line.strip().split(">")[1]
            continue
        if sec == "ATOM" and line.strip():
            names.append(line.split()[1])
    return names


def read_sdf_mols(path: Path):
    mols = []
    for block in path.read_text(encoding="utf-8").split("$$$$"):
        block = block.lstrip("\r\n")
        if block.strip():
            m = Chem.MolFromMolBlock(block, removeHs=False, sanitize=True)
            if m is not None:
                mols.append(m)
    return mols


def guest_sites(mol, names):
    """0-based indices for the chemically defined UPA sites."""
    idx_by_name = {n: i for i, n in enumerate(names)}
    conf = mol.GetConformer()

    def pos(i):
        p = conf.GetAtomPosition(i)
        return np.array([p.x, p.y, p.z])

    carbonyl_o = None
    amide_n = amide_h = None
    for atom in mol.GetAtoms():
        if atom.GetSymbol() == "O":
            for nb in atom.GetNeighbors():
                if nb.GetSymbol() == "C":
                    cs = [n for n in nb.GetNeighbors() if n.GetSymbol() == "N"]
                    if cs and any(b.GetBondTypeAsDouble() > 1.5 for b in atom.GetBonds()):
                        carbonyl_o = atom.GetIdx()
                        amide_n = cs[0].GetIdx()
        if atom.GetSymbol() == "N" and atom.GetDegree() == 3:
            hs = [n for n in atom.GetNeighbors() if n.GetSymbol() == "H"]
            cs = [n for n in atom.GetNeighbors() if n.GetSymbol() == "C"]
            if len(hs) == 1 and any(
                    any(b.GetBondTypeAsDouble() > 1.5 for b in c.GetBonds())
                    for c in cs):
                pass
    # amide N is the N bonded to the carbonyl C and carrying one H
    if carbonyl_o is not None:
        c = [n for n in mol.GetAtomWithIdx(carbonyl_o).GetNeighbors() if n.GetSymbol() == "C"][0]
        for n in c.GetNeighbors():
            if n.GetSymbol() == "N":
                hs = [x for x in n.GetNeighbors() if x.GetSymbol() == "H"]
                if hs:
                    amide_n, amide_h = n.GetIdx(), hs[0].GetIdx()
    # aromatic 6-ring
    ring6 = None
    for ring in mol.GetRingInfo().AtomRings():
        if len(ring) == 6 and all(mol.GetAtomWithIdx(i).GetIsAromatic() for i in ring):
            ring6 = list(ring)
            break
    ring_xyz = np.array([pos(i) for i in ring6]) if ring6 else None
    ring_centroid = ring_xyz.mean(axis=0) if ring6 is not None else None
    if ring6 is not None:
        u, s, vt = np.linalg.svd(ring_xyz - ring_centroid)
        ring_normal = vt[2]
    else:
        ring_normal = None
    n9 = idx_by_name.get("N3")
    n17 = idx_by_name.get("N4")
    n5 = idx_by_name.get("N5")
    n9_h = None
    if n9 is not None:
        hs = [n.GetIdx() for n in mol.GetAtomWithIdx(n9).GetNeighbors() if n.GetSymbol() == "H"]
        n9_h = hs[0] if hs else None
    n17_h = None
    if n17 is not None:
        hs = [n.GetIdx() for n in mol.GetAtomWithIdx(n17).GetNeighbors() if n.GetSymbol() == "H"]
        n17_h = hs[0] if hs else None
    n5_h = None
    if n5 is not None:
        hs = [n.GetIdx() for n in mol.GetAtomWithIdx(n5).GetNeighbors() if n.GetSymbol() == "H"]
        n5_h = hs[0] if hs else None
    return {
        "carbonyl_O": carbonyl_o, "amide_N": amide_n, "amide_H": amide_h,
        "N9": n9, "N9_H": n9_h, "N17": n17, "N17_H": n17_h,
        "pyrrole_N": n5, "pyrrole_H": n5_h,
        "aromatic_6ring": ring6, "ring_centroid": ring_centroid, "ring_normal": ring_normal,
    }


def host_sites(atoms):
    n = len(atoms)
    nbr = [set() for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            d = float(np.linalg.norm(atoms[i]["xyz"] - atoms[j]["xyz"]))
            ei, ej = atoms[i]["element"], atoms[j]["element"]
            cut = {("O", "Zr"): 2.45, ("C", "O"): 1.45, ("C", "C"): 1.65,
                   ("C", "H"): 1.15, ("H", "O"): 1.05}.get(tuple(sorted((ei, ej))))
            if cut and d <= cut:
                nbr[i].add(j); nbr[j].add(i)
    mu3_oh, mu3_o, carbox = [], [], []
    for i, a in enumerate(atoms):
        if a["element"] != "O":
            continue
        zr = [k for k in nbr[i] if atoms[k]["element"] == "Zr"]
        h = [k for k in nbr[i] if atoms[k]["element"] == "H"]
        c = [k for k in nbr[i] if atoms[k]["element"] == "C"]
        if len(zr) == 3 and h:
            mu3_oh.append({"O": i, "H": h[0], "role": "mu3_OH_donor"})
        elif len(zr) == 3:
            mu3_o.append({"O": i, "role": "mu3_O_acceptor"})
        elif len(zr) >= 1 and c:
            carbox.append({"O": i, "C": c[0], "role": "carboxylate_O_acceptor",
                           "zr_distance": min(float(np.linalg.norm(a["xyz"] - atoms[k]["xyz"]))
                                              for k in zr)})
    # one carboxylate O per carboxylate C: use the longer Zr-O (more exposed)
    by_c = {}
    for c in carbox:
        by_c.setdefault(c["C"], []).append(c)
    carbox_one = [max(v, key=lambda x: x["zr_distance"]) for v in by_c.values()]
    zr_idx = [i for i, a in enumerate(atoms) if a["element"] == "Zr"]
    return {"mu3_OH": mu3_oh, "mu3_O": mu3_o, "carboxylate_O": carbox_one,
            "Zr": [{"Zr": i, "coordination": len([k for k in nbr[i] if atoms[k]["element"] == "O"]),
                    "role": "saturated_8_coordinate_no_open_site"} for i in zr_idx]}


def rotation_matrix(axis, angle):
    axis = axis / np.linalg.norm(axis)
    c, s = math.cos(angle), math.sin(angle)
    x, y, z = axis
    return np.array([
        [c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
        [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
        [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)],
    ])


def angle(a, b, c):
    v1, v2 = a - b, c - b
    co = float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))
    return math.degrees(math.acos(max(-1.0, min(1.0, co))))


def score_pose(host, guest):
    host_heavy = [a for a in host if a["element"] != "H"]
    guest_heavy = [a for a in guest if a["element"] != "H"]
    min_d = 99.0
    n24 = n20 = n_overlap = 0
    for ga in guest_heavy:
        for ha in host_heavy:
            d = float(np.linalg.norm(ga["xyz"] - ha["xyz"]))
            min_d = min(min_d, d)
            ratio = d / (VDW[ga["element"]] + VDW.get(ha["element"], 1.70))
            if ratio < 0.80:
                n_overlap += 1
            if d < CLASH_SEVERE:
                n20 += 1
            if d < CLASH_WARN:
                n24 += 1
    # secondary contacts: guest heavy atoms within 4 A of a host heavy atom
    secondary = 0
    for ga in guest_heavy:
        if min(float(np.linalg.norm(ga["xyz"] - ha["xyz"])) for ha in host_heavy) <= 4.0:
            secondary += 1
    return {"min_heavy_heavy_A": round(min_d, 3), "n_clashes_lt2p10": n20,
            "n_clashes_lt2p45": n24, "n_heavy_overlap_lt0p80": n_overlap,
            "n_secondary_heavy_contacts_lt4A": secondary}


def combined_xyz(host, guest):
    out = []
    for a in host:
        out.append({"element": a["element"], "xyz": a["xyz"]})
    for a in guest:
        out.append({"element": a["element"], "xyz": a["xyz"]})
    return out


def make_acceptor_pose(host, guest, h_donor, h_h, g_acceptor, rot_deg):
    """Place guest acceptor on the D-H axis and rotate about it."""
    D = host[h_donor]["xyz"]; H = host[h_h]["xyz"]
    u = H - D; u /= np.linalg.norm(u)
    target = H + HBOND_TARGET * u
    g0 = guest[g_acceptor]["xyz"]
    R = rotation_matrix(u, math.radians(rot_deg))
    placed = []
    for a in guest:
        placed.append({"element": a["element"], "xyz": R @ (a["xyz"] - g0) + target})
    hbond = {
        "H_A_A": round(float(np.linalg.norm(H - target)), 3),
        "D_A_A": round(float(np.linalg.norm(D - target)), 3),
        "D_H_A_deg": round(angle(D, H, target), 2),
    }
    return placed, hbond


def make_donor_pose(host, guest, g_donor, g_h, h_acceptor, rot_deg):
    """Place guest donor H on the acceptor axis and rotate about it."""
    A = host[h_acceptor]["xyz"]
    Dg = guest[g_donor]["xyz"]; Hg = guest[g_h]["xyz"]
    u = Hg - Dg; u /= np.linalg.norm(u)
    target_H = A - HBOND_TARGET * u
    R = rotation_matrix(u, math.radians(rot_deg))
    placed = []
    for a in guest:
        placed.append({"element": a["element"], "xyz": R @ (a["xyz"] - Hg) + target_H})
    hbond = {
        "H_A_A": round(float(np.linalg.norm(target_H - A)), 3),
        "D_A_A": round(float(np.linalg.norm(placed[g_donor]["xyz"] - A)), 3),
        "D_H_A_deg": round(angle(placed[g_donor]["xyz"], target_H, A), 2),
    }
    return placed, hbond


def ring_pose(host, guest, host_ring_indices, guest_ring_centroid, guest_ring_normal,
              rot_deg, distance=3.5):
    ring_xyz = np.array([host[i]["xyz"] for i in host_ring_indices])
    hc = ring_xyz.mean(axis=0)
    u, s, vt = np.linalg.svd(ring_xyz - hc)
    hn = vt[2]
    # keep the guest normal on the same side as the host normal
    gn = guest_ring_normal / np.linalg.norm(guest_ring_normal)
    if np.dot(gn, hn) < 0:
        gn = -gn
    cross = np.cross(gn, hn)
    if np.linalg.norm(cross) < 1e-6:
        Ralign = np.eye(3)
    else:
        Ralign = rotation_matrix(cross, math.acos(max(-1.0, min(1.0, float(np.dot(gn, hn))))))
    Rspin = rotation_matrix(hn, math.radians(rot_deg))
    R = Rspin @ Ralign
    target = hc + distance * hn
    placed = []
    for a in guest:
        placed.append({"element": a["element"],
                       "xyz": R @ (a["xyz"] - guest_ring_centroid) + target})
    return placed, {"ring_centroid_distance_A": distance}


def rmsd(a, b):
    return float(np.sqrt(np.mean(np.sum((a - b) ** 2, axis=1))))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    POSES.mkdir(parents=True, exist_ok=True)
    host_atoms = read_xyz(T1)
    hs = host_sites(host_atoms)
    btc_atoms = read_xyz(BTC) if BTC.exists() else None

    attempts, accepted = [], []
    guest_map_rows = []
    for state, spec in STATES.items():
        names = parse_mol2_names(FF / spec["dir"] / spec["mol2"])
        mols = read_sdf_mols(CONF / spec["sdf"])[:N_CONFORMERS]
        lowest = Chem.MolFromMolBlock((CONF / spec["lowest"]).read_text(encoding="utf-8"),
                                      removeHs=False, sanitize=True)
        sites = guest_sites(lowest, names)
        guest_map_rows.append({
            "state": state,
            "carbonyl_O": names[sites["carbonyl_O"]] if sites["carbonyl_O"] is not None else "",
            "amide_N": names[sites["amide_N"]] if sites["amide_N"] is not None else "",
            "amide_H": names[sites["amide_H"]] if sites["amide_H"] is not None else "",
            "N9": names[sites["N9"]] if sites["N9"] is not None else "",
            "N9_H": names[sites["N9_H"]] if sites["N9_H"] is not None else "",
            "N17": names[sites["N17"]] if sites["N17"] is not None else "",
            "N17_H": names[sites["N17_H"]] if sites["N17_H"] is not None else "",
            "pyrrole_N": names[sites["pyrrole_N"]] if sites["pyrrole_N"] is not None else "",
            "aromatic_6ring": ";".join(names[i] for i in sites["aromatic_6ring"] or []),
            "protonation_state": state,
        })
        for ci, mol in enumerate(mols, 1):
            conf = mol.GetConformer()
            guest = [{"element": mol.GetAtomWithIdx(i).GetSymbol(),
                      "xyz": np.array(list(conf.GetAtomPosition(i)))} for i in range(mol.GetNumAtoms())]
            modes = []
            if sites["carbonyl_O"] is not None:
                for hsite in hs["mu3_OH"]:
                    modes.append(("A_carbonyl_to_mu3OH", "acceptor",
                                  hsite["O"], hsite["H"], sites["carbonyl_O"], hsite["role"]))
            if sites["amide_N"] is not None and sites["amide_H"] is not None:
                for csite in hs["carboxylate_O"]:
                    modes.append(("B_amideNH_to_carboxylateO", "donor",
                                  sites["amide_N"], sites["amide_H"], csite["O"], csite["role"]))
            if state == "neutral" and sites["N9"] is not None:
                for hsite in hs["mu3_OH"]:
                    modes.append(("C_N9_to_mu3OH", "acceptor",
                                  hsite["O"], hsite["H"], sites["N9"], hsite["role"]))
            if state == "N9_plus" and sites["N9_H"] is not None:
                for csite in hs["carboxylate_O"]:
                    modes.append(("C_N9H_to_carboxylateO", "donor",
                                  sites["N9"], sites["N9_H"], csite["O"], csite["role"]))
            for mode, kind, a1, a2, a3, hrole in modes:
                cand = []
                for rot in range(0, 360, ROT_STEP):
                    if kind == "acceptor":
                        placed, hb = make_acceptor_pose(host_atoms, guest, a1, a2, a3, rot)
                        gname = names[a3]
                        hanchor = a1
                    else:
                        placed, hb = make_donor_pose(host_atoms, guest, a1, a2, a3, rot)
                        gname = names[a1]
                        hanchor = a3
                    sc = score_pose(host_atoms, placed)
                    ok = (hb["H_A_A"] <= HBOND_MAX and hb["D_H_A_deg"] >= ANGLE_MIN
                          and sc["n_heavy_overlap_lt0p80"] == 0
                          and sc["min_heavy_heavy_A"] >= 2.30)
                    reason = ""
                    if hb["H_A_A"] > HBOND_MAX:
                        reason += "H_A_too_long;"
                    if hb["D_H_A_deg"] < ANGLE_MIN:
                        reason += "angle_too_bent;"
                    if sc["n_heavy_overlap_lt0p80"] > 0 or sc["min_heavy_heavy_A"] < 2.30:
                        reason += "heavy_overlap;"
                    row = {
                        "state": state, "conformer": ci, "mode": mode,
                        "guest_anchor": gname, "host_anchor": hanchor,
                        "host_role": hrole, "rot_deg": rot,
                        **hb, **sc, "accepted": ok, "reject_reason": reason,
                    }
                    attempts.append(row)
                    if ok:
                        cand.append((sc["n_clashes_lt2p45"], -sc["n_secondary_heavy_contacts_lt4A"],
                                     abs(hb["H_A_A"] - HBOND_TARGET), rot, placed, hb, sc))
                cand.sort(key=lambda t: t[:4])
                kept = []
                for c in cand:
                    if any(rmsd(np.array([p["xyz"] for p in c[4]]),
                                np.array([p["xyz"] for p in k[4]])) < 1.0 for k in kept):
                        continue
                    kept.append(c)
                    if len(kept) >= 3:
                        break
                for k, c in enumerate(kept, 1):
                    sc = c[6]
                    pose_id = f"{state}_{mode}_c{ci}_h{hanchor}_r{c[3]}"
                    atoms = combined_xyz(host_atoms, c[4])
                    xyz_text = "\n".join(
                        [str(len(atoms)),
                         f"PRELIMINARY_GEOMETRY_ONLY {pose_id}; T1 not approved; no energy"]
                        + [f"{a['element']:<2} {a['xyz'][0]:14.6f} {a['xyz'][1]:14.6f} "
                           f"{a['xyz'][2]:14.6f}" for a in atoms]) + "\n"
                    path = POSES / f"{pose_id}.xyz"
                    write_text_retry(path, xyz_text)
                    accepted.append({
                        "pose_id": pose_id, "state": state, "conformer": ci, "mode": mode,
                        "guest_anchor": row["guest_anchor"], "host_anchor": hanchor,
                        "host_role": hrole, "rot_deg": c[3],
                        "H_A_A": c[5]["H_A_A"], "D_A_A": c[5]["D_A_A"],
                        "D_H_A_deg": c[5]["D_H_A_deg"],
                        "min_heavy_heavy_A": sc["min_heavy_heavy_A"],
                        "n_clashes_lt2p45": sc["n_clashes_lt2p45"],
                        "n_clashes_lt2p10": sc["n_clashes_lt2p10"],
                        "n_heavy_overlap_lt0p80": sc["n_heavy_overlap_lt0p80"],
                        "n_secondary_heavy_contacts_lt4A": sc["n_secondary_heavy_contacts_lt4A"],
                        "geometry_reasonable": True,
                        "status": "PRELIMINARY_GEOMETRY_ONLY",
                        "xyz_path": f"poses/{pose_id}.xyz",
                        "complex_sha256": sha_text(xyz_text),
                    })

    # mode D: BTC-edge ring stacking (only if BTC-edge exists)
    if btc_atoms is not None:
        # find a 6-carbon ring: simple DFS over C-C bonds
        cidx = [i for i, a in enumerate(btc_atoms) if a["element"] == "C"]
        adj = {i: set() for i in cidx}
        for x, i in enumerate(cidx):
            for j in cidx[x + 1:]:
                if np.linalg.norm(btc_atoms[i]["xyz"] - btc_atoms[j]["xyz"]) <= 1.55:
                    adj[i].add(j); adj[j].add(i)
        rings = set()
        def dfs(start, cur, path):
            if len(path) > 6:
                return
            for nb in adj[cur]:
                if nb == start and len(path) == 6:
                    rings.add(tuple(sorted(path)))
                elif nb not in path and nb > start:
                    dfs(start, nb, path + [nb])
        for i in cidx:
            dfs(i, i, [i])
        if rings:
            ring = sorted(rings)[0]
            for state, spec in STATES.items():
                names = parse_mol2_names(FF / spec["dir"] / spec["mol2"])
                mols = read_sdf_mols(CONF / spec["sdf"])[:N_CONFORMERS]
                lowest = mols[0]
                sites = guest_sites(lowest, names)
                if sites["ring_centroid"] is None:
                    continue
                for ci, mol in enumerate(mols, 1):
                    conf = mol.GetConformer()
                    guest = [{"element": mol.GetAtomWithIdx(i).GetSymbol(),
                              "xyz": np.array(list(conf.GetAtomPosition(i)))} for i in range(mol.GetNumAtoms())]
                    cand = []
                    for rot in range(0, 360, ROT_STEP):
                        placed, hb = ring_pose(btc_atoms, guest, ring,
                                               sites["ring_centroid"], sites["ring_normal"], rot)
                        sc = score_pose(btc_atoms, placed)
                        ok = (sc["n_heavy_overlap_lt0p80"] == 0
                              and sc["min_heavy_heavy_A"] >= 2.70)
                        attempts.append({
                            "state": state, "conformer": ci, "mode": "D_aromatic_to_BTC",
                            "guest_anchor": "aromatic_6ring", "host_anchor": "BTC_ring",
                            "host_role": "BTC_aromatic_ring", "rot_deg": rot,
                            "H_A_A": None, "D_A_A": None, "D_H_A_deg": None,
                            **hb, **sc, "accepted": ok,
                            "reject_reason": "" if ok else "heavy_overlap;",
                        })
                        if ok:
                            cand.append((sc["n_clashes_lt2p45"],
                                         -sc["n_secondary_heavy_contacts_lt4A"], 0.0, rot, placed, hb, sc))
                    cand.sort(key=lambda t: t[:4])
                    kept = []
                    for c in cand:
                        if any(rmsd(np.array([p["xyz"] for p in c[4]]),
                                    np.array([p["xyz"] for p in k[4]])) < 1.0 for k in kept):
                            continue
                        kept.append(c)
                        if len(kept) >= 2:
                            break
                    for k, c in enumerate(kept, 1):
                        sc = c[6]
                        pose_id = f"{state}_D_aromatic_to_BTC_c{ci}_r{c[3]}"
                        atoms = combined_xyz(btc_atoms, c[4])
                        xyz_text = "\n".join(
                            [str(len(atoms)),
                             f"PRELIMINARY_GEOMETRY_ONLY {pose_id}; BTC-edge cap assumption; no energy"]
                            + [f"{a['element']:<2} {a['xyz'][0]:14.6f} {a['xyz'][1]:14.6f} "
                               f"{a['xyz'][2]:14.6f}" for a in atoms]) + "\n"
                        write_text_retry(POSES / f"{pose_id}.xyz", xyz_text)
                        accepted.append({
                            "pose_id": pose_id, "state": state, "conformer": ci,
                            "mode": "D_aromatic_to_BTC", "guest_anchor": "aromatic_6ring",
                            "host_anchor": "BTC_ring", "host_role": "BTC_aromatic_ring",
                            "rot_deg": c[3], "H_A_A": None, "D_A_A": None, "D_H_A_deg": None,
                            "min_heavy_heavy_A": sc["min_heavy_heavy_A"],
                            "n_clashes_lt2p45": sc["n_clashes_lt2p45"],
                            "n_clashes_lt2p10": sc["n_clashes_lt2p10"],
                            "n_heavy_overlap_lt0p80": sc["n_heavy_overlap_lt0p80"],
                            "n_secondary_heavy_contacts_lt4A": sc["n_secondary_heavy_contacts_lt4A"],
                            "geometry_reasonable": True,
                            "status": "PRELIMINARY_GEOMETRY_ONLY",
                            "xyz_path": f"poses/{pose_id}.xyz",
                            "complex_sha256": sha_text(xyz_text),
                        })

    write_csv_retry(OUT / "guest_functional_group_map.csv", guest_map_rows)
    write_csv_retry(OUT / "pose_attempts.csv", attempts)
    write_csv_retry(OUT / "pose_manifest.csv", accepted)
    host_rows = []
    for g, vals in hs.items():
        if g in ("mu3_OH", "mu3_O", "carboxylate_O"):
            for v in vals:
                host_rows.append({"group": g, **{k: v[k] for k in v}})
        else:
            for v in vals:
                host_rows.append({"group": g, **{k: v[k] for k in v}})
    host_fields = ["group"]
    for r in host_rows:
        for k in r:
            if k not in host_fields:
                host_fields.append(k)
    write_csv_retry(OUT / "host_site_map.csv", host_rows, fieldnames=host_fields)

    summary = {
        "status": "PRELIMINARY_GEOMETRY_ONLY",
        "gate": "BLOCKED_BY_T1_CHEMISTRY_REVIEW",
        "n_attempts": len(attempts),
        "n_accepted": len(accepted),
        "n_rejected": len(attempts) - len(accepted),
        "by_state_mode": {},
        "h_bond_criteria": {"H_A_A": [HBOND_MIN, HBOND_MAX], "D_H_A_deg_min": ANGLE_MIN,
                            "clash_severe_A": CLASH_SEVERE, "clash_warn_A": CLASH_WARN},
        "host_sites": {"mu3_OH": len(hs["mu3_OH"]), "mu3_O": len(hs["mu3_O"]),
                       "carboxylate_O_one_per_C": len(hs["carboxylate_O"]),
                       "Zr_coordination": [z["coordination"] for z in hs["Zr"]],
                       "open_metal_site": "NONE (all Zr are 8-coordinate)"},
        "modes": {
            "A": "UPA carbonyl O ... mu3-OH donor",
            "B": "UPA amide N-H ... carboxylate O acceptor",
            "C_neutral": "UPA N9 acceptor ... mu3-OH donor",
            "C_N9plus": "UPA N9-H donor ... carboxylate O acceptor",
            "D": "UPA aromatic ring ... BTC-edge ring (BTC-edge only)",
        },
        "not_attempted": {
            "Zr_direct_coordination": "All T1 Zr are 8-coordinate; no open metal site.",
            "N17": "Exploratory microstate only; not part of the Neutral/N9+ main line.",
        },
        "boundary": ("Rigid geometric placement only. No docking score, no MM/QM energy, no "
                     "minimisation, no adsorption claim. Accepted poses are starting structures "
                     "for a future gated QM calculation."),
    }
    for r in accepted:
        key = f"{r['state']}:{r['mode']}"
        summary["by_state_mode"][key] = summary["by_state_mode"].get(key, 0) + 1
    write_text_retry(OUT / "pose_set_summary.json", json.dumps(summary, indent=2, ensure_ascii=False))
    print(json.dumps({k: summary[k] for k in ("n_attempts", "n_accepted", "n_rejected",
                                              "by_state_mode", "host_sites")},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
