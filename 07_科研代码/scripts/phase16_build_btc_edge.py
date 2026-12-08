#!/usr/bin/env python
"""Phase 16 optional T1_BTC-edge candidate builder (CANDIDATE only).

Replaces ONE acetate methyl cap of T1_v3 with the real benzoate/trimesate
fragment extracted from the Yang 2021 Model I CIF.  The central node-facing
carboxylate (C152) is unchanged.  The two remote carboxylates of the same BTC
were both Zr-bound in the periodic CIF; in the isolated edge model they are
capped as COOH by protonating one O each and shortening the other C-O to a
carbonyl.  This capping is an explicit geometry assumption and is NOT approved.

Outputs: 04_MOF_MCOF/Phase16_T1_review_packet/BTC_edge/
"""
from __future__ import annotations

import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import gemmi

ROOT = Path(__file__).resolve().parents[2]
CIF = (ROOT / "04_MOF_MCOF/结构文件/V9_来源派生结构/Yang2021_SI原始CIF"
       / "SI-structures/01 periodic MOF-808 models/I.cif")
T1V3 = ROOT / "04_MOF_MCOF/Phase16_T1_review_packet/T1_v3_candidate.xyz"
BUILD = json.loads((ROOT / "04_MOF_MCOF/Phase14_Zr6_DFT/T1_cluster_build.json").read_text(encoding="utf-8"))
OUT = ROOT / "04_MOF_MCOF/Phase16_T1_review_packet/BTC_edge"
OUT.mkdir(parents=True, exist_ok=True)


def read_xyz(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append((p[0], np.array([float(p[1]), float(p[2]), float(p[3])])))
    return atoms


def load_cif():
    block = gemmi.cif.read(str(CIF)).sole_block()
    labels = list(block.find_values("_atom_site_label"))
    symbols = list(block.find_values("_atom_site_type_symbol"))
    fx = [float(v) for v in block.find_values("_atom_site_fract_x")]
    fy = [float(v) for v in block.find_values("_atom_site_fract_y")]
    fz = [float(v) for v in block.find_values("_atom_site_fract_z")]
    cell = gemmi.UnitCell(
        float(block.find_value("_cell_length_a")), float(block.find_value("_cell_length_b")),
        float(block.find_value("_cell_length_c")), float(block.find_value("_cell_angle_alpha")),
        float(block.find_value("_cell_angle_beta")), float(block.find_value("_cell_angle_gamma")))
    cart = np.array([list(cell.orthogonalize(gemmi.Fractional(x, y, z))) for x, y, z in zip(fx, fy, fz)])
    a = np.array(list(cell.orthogonalize(gemmi.Fractional(1, 0, 0))))
    b = np.array(list(cell.orthogonalize(gemmi.Fractional(0, 1, 0))))
    c = np.array(list(cell.orthogonalize(gemmi.Fractional(0, 0, 1))))
    basis = np.array([a, b, c])
    shifts = [np.array([x, y, z]) @ basis for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)]
    return block, cell, labels, symbols, cart, shifts


def nbrs(cart, i, jlist, cut, shifts):
    out = []
    for j in jlist:
        if j == i:
            continue
        best = None
        for s in shifts:
            d = float(np.linalg.norm(cart[j] + s - cart[i]))
            if d <= cut and (best is None or d < best[0]):
                best = (d, s)
        if best:
            out.append((j, best[0], best[1]))
    return out


def main():
    block, cell, labels, symbols, cart, shifts = load_cif()
    lab2i = {l: i for i, l in enumerate(labels)}
    C = [i for i, s in enumerate(symbols) if s == "C"]
    O = [i for i, s in enumerate(symbols) if s == "O"]
    Zr = [i for i, s in enumerate(symbols) if s == "Zr"]
    H = [i for i, s in enumerate(symbols) if s == "H"]
    c_o = {i: nbrs(cart, i, O, 1.40, shifts) for i in C}
    c_c = {i: nbrs(cart, i, C, 1.65, shifts) for i in C}
    c_h = {i: nbrs(cart, i, H, 1.25, shifts) for i in C}
    o_zr = {i: nbrs(cart, i, Zr, 2.55, shifts) for i in O}

    t1 = read_xyz(T1V3)
    # global translation from the six node Zr
    offs = [t1[i][1] - cart[lab2i[l]] for i, l in enumerate(BUILD["node_zr_labels"])]
    offset = np.mean(offs, axis=0)
    spread = float(np.max(np.linalg.norm(np.array(offs) - offset, axis=1)))
    if spread > 1e-4:
        raise RuntimeError("inconsistent Zr offsets")

    cc = lab2i["C152"]
    # find the lattice shift for C152 in T1
    cc_shift = None
    for s in shifts:
        if np.linalg.norm(cart[cc] + offset + s - t1[43][1]) < 1e-3 and t1[43][0] == "C":
            cc_shift = s
            break
    if cc_shift is None:
        raise RuntimeError("cannot locate C152 image")
    off_cc = offset + cc_shift

    ring = [lab2i[x] for x in ["C153", "C165", "C171", "C200", "C212", "C218"]]
    remote = [lab2i[x] for x in ["C164", "C170"]]
    ring_h = []
    for cidx in ring:
        ring_h += [h for h, d, s in c_h[cidx]]

    # fragment atoms and consistent offsets via BFS
    frag = set(ring) | set(remote) | set(ring_h) | {cc}
    for cidx in [cc] + remote:
        frag |= {o for o, d, s in c_o[cidx]}
    adj = defaultdict(list)
    for i in frag:
        for j, d, s in c_c.get(i, []) + c_o.get(i, []) + c_h.get(i, []):
            if j in frag:
                adj[i].append((j, s))
    off = {cc: off_cc}
    stack = [cc]
    while stack:
        i = stack.pop()
        for j, s in adj[i]:
            oj = off[i] + s
            if j in off:
                if np.linalg.norm(off[j] - oj) > 0.5:
                    raise RuntimeError(f"inconsistent fragment image {labels[i]}-{labels[j]}")
            else:
                off[j] = oj
                stack.append(j)
    if len(off) != len(frag):
        raise RuntimeError("fragment not fully placed")

    # ring / remote C-O geometry
    ring_xyz = np.array([cart[i] + off[i] for i in ring])
    # plane
    cen = ring_xyz.mean(axis=0)
    _, _, vh = np.linalg.svd(ring_xyz - cen)
    normal = vh[2]
    plane_dev = np.abs((ring_xyz - cen) @ normal)

    t1_xyz = np.array([p for _, p in t1])
    # choose protonation O: the one farther from T1
    cap_records = []
    extra = []  # (label, element, xyz)
    for cidx in remote:
        os_ = [(o, d, s) for o, d, s in c_o[cidx]]
        if len(os_) != 2:
            raise RuntimeError("remote carboxylate does not have two O")
        scored = []
        for o, d, s in os_:
            p = cart[o] + off[o]
            dmin = float(np.min(np.linalg.norm(t1_xyz - p, axis=1)))
            scored.append((dmin, o, d, p))
        scored.sort(reverse=True)
        _, o1, d1, p1 = scored[0]
        o2, d2, p2 = [(o, d, cart[o] + off[o]) for o, dd, s in os_ if o != o1][0]
        Cpos = cart[cidx] + off[cidx]
        u1 = (p1 - Cpos) / np.linalg.norm(p1 - Cpos)
        u2 = (p2 - Cpos) / np.linalg.norm(p2 - Cpos)
        # idealised COOH geometry: C-OH 1.31, C=O 1.21
        new_o1 = Cpos + 1.31 * u1
        new_o2 = Cpos + 1.21 * u2
        # O-H in the carboxyl plane, C-O-H 109.5 deg
        w = (p1 - p2) - np.dot(p1 - p2, u1) * u1
        w = w / np.linalg.norm(w)
        th = math.radians(109.5)
        hpos = new_o1 + 0.98 * (math.cos(th) * u1 + math.sin(th) * w)
        hlabel = f"H_cap_{labels[o1]}"
        cap_records.append({
            "carboxylate_C": labels[cidx], "protonated_O": labels[o1], "carbonyl_O": labels[o2],
            "original_C_O_A": [round(d1, 4), round(d2, 4)],
            "A_original_O_Zr_contacts": sorted(labels[z] for z, dd, ss in o_zr[o1]),
            "B_original_O_Zr_contacts": sorted(labels[z] for z, dd, ss in o_zr[o2]),
            "new_C_OH_A": 1.31, "new_C_O_A": 1.21, "new_O_H_A": 0.98,
            "chosen_O_min_distance_to_T1_A": round(scored[0][0], 3),
            "other_O_min_distance_to_T1_A": round(scored[1][0], 3),
            "note": ("both O were Zr-bound in the periodic CIF; in the isolated edge model the "
                     "protonated O replaces one Zr-O contact. Choice is by exposure, not by a "
                     "chemical distinction between the two O."),
        })
        extra.append((labels[o1], "O", new_o1))
        extra.append((labels[o2], "O", new_o2))
        extra.append((hlabel, "H", hpos))

    # ring atoms + H
    for i in ring:
        extra.append((labels[i], "C", cart[i] + off[i]))
    for i in remote:
        extra.append((labels[i], "C", cart[i] + off[i]))
    for i in ring_h:
        extra.append((labels[i], "H", cart[i] + off[i]))

    # T1 atoms to keep: drop the methyl cap C/H of the chosen arm only.
    # The methyl cap C is the acetate_methyl_C bonded to C152; H are its 3 H.
    # Find it from T1 geometry.
    def find_methyl():
        for i, (e, p) in enumerate(t1):
            if e != "C":
                continue
            nb = [j for j, (e2, p2) in enumerate(t1) if j != i and np.linalg.norm(p - p2) < 1.75]
            hs = [j for j in nb if t1[j][0] == "H" and np.linalg.norm(p - t1[j][1]) < 1.25]
            cs = [j for j in nb if t1[j][0] == "C" and np.linalg.norm(p - t1[j][1]) < 1.75]
            if len(hs) == 3 and len(cs) == 1 and np.linalg.norm(p - t1[43][1]) < 1.53:
                return i, hs
        return None, []
    m, mh = find_methyl()
    if m is None:
        raise RuntimeError("cannot locate the C152 acetate methyl cap")
    drop = {m, *mh}

    kept = [(e, p) for i, (e, p) in enumerate(t1) if i not in drop]
    combined = kept + [(e, p) for _, e, p in extra]

    # write XYZ
    lines = [str(len(combined)),
             "Phase16 T1_BTC_edge CANDIDATE: T1_v3 node + one real BTC fragment from Yang2021 Model I; two remote COOH caps (CAP_GEOMETRY_ASSUMPTION); STRUCTURE_CHEMISTRY_REVIEW_PENDING"]
    for e, p in combined:
        lines.append(f"{e:<2} {p[0]:14.6f} {p[1]:14.6f} {p[2]:14.6f}")
    xyz_path = OUT / "T1_BTC_edge_candidate.xyz"
    xyz_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # validation
    comp = defaultdict(int)
    for e, p in combined:
        comp[e] += 1
    # nonbonded min distance between added atoms and kept T1 (exclude the C152-C153 bond)
    add_xyz = np.array([p for _, e, p in extra])
    kept_xyz = np.array([p for _, p in kept])
    min_d = 99.0
    worst = None
    nonbonded_min = 99.0
    nonbonded_worst = None
    for k, (lab, e, p) in enumerate(extra):
        for i, (e2, p2) in enumerate(kept):
            dd = float(np.linalg.norm(p - p2))
            if dd < min_d:
                min_d = dd
                worst = (lab, i, e2, dd)
            # skip obvious bonded / 1-2 contacts
            bonded_cut = 1.25 if (e == "H" or e2 == "H") else 1.85
            if dd > bonded_cut and dd < nonbonded_min:
                nonbonded_min = dd
                nonbonded_worst = (lab, i, e2, dd)
    # cap H to T1 (excluding the O it is bonded to)
    cap_h_contacts = []
    for lab, e, p in extra:
        if e != "H" or not lab.startswith("H_cap_"):
            continue
        best = None
        for i, (e2, p2) in enumerate(kept):
            dd = float(np.linalg.norm(p - p2))
            if best is None or dd < best[0]:
                best = (dd, i, e2)
        cap_h_contacts.append({"H": lab, "min_T1_distance_A": round(best[0], 3),
                               "T1_atom": best[1], "T1_element": best[2]})
    # ring bond lengths
    ring_bonds = []
    for i in ring:
        for j, d, s in c_c[i]:
            if j in ring and j > i:
                ring_bonds.append(round(float(np.linalg.norm((cart[i] + off[i]) - (cart[j] + off[j]))), 4))

    report = {
        "source_cif": str(CIF.relative_to(ROOT)).replace("\\", "/"),
        "source_cif_sha256": hashlib.sha256(CIF.read_bytes()).hexdigest(),
        "source_t1": "04_MOF_MCOF/Phase16_T1_review_packet/T1_v3_candidate.xyz",
        "source_t1_sha256": hashlib.sha256(T1V3.read_bytes()).hexdigest(),
        "candidate": str(xyz_path.relative_to(ROOT)).replace("\\", "/"),
        "candidate_sha256": hashlib.sha256(xyz_path.read_bytes()).hexdigest(),
        "n_atoms": len(combined),
        "composition": dict(sorted(comp.items())),
        "formula": "C25H30O36Zr6 (nominal, from C18H28O32Zr6 - CH3 + C8H5O4)",
        "formal_charge": 0,
        "construction": ("T1_v3 minus one acetate methyl cap + the full BTC ring bearing C152, "
                         "with the two remote carboxylates protonated as COOH"),
        "ring_atoms": [labels[i] for i in ring],
        "ring_bond_lengths_A": sorted(ring_bonds),
        "ring_plane_max_deviation_A": round(float(plane_dev.max()), 4),
        "C152_C153_A": 1.492,
        "remote_carboxylate_caps": cap_records,
        "min_added_to_T1_distance_A": round(min_d, 4),
        "min_added_to_T1_pair": worst,
        "min_nonbonded_added_to_T1_A": round(nonbonded_min, 4),
        "min_nonbonded_added_to_T1_pair": nonbonded_worst,
        "cap_H_min_T1_contacts": cap_h_contacts,
        "dropped_methyl_cap": {"C": m, "H": mh},
        "status": "STRUCTURE_CHEMISTRY_REVIEW_PENDING",
        "approval": "NOT_APPROVED_BY_HUMAN_STRUCTURAL_CHEMIST",
        "boundary": ("Optional edge model only. The two COOH caps required an explicit C-O "
                     "adjustment (1.31/1.21 A) and a protonation choice between two O that were "
                     "both Zr-bound in the periodic CIF. The model is not DFT-optimised and is "
                     "not approved for binding-energy production."),
    }
    (OUT / "T1_BTC_edge_build.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
