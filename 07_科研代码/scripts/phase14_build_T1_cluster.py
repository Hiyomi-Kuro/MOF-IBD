#!/usr/bin/env python3
"""Phase 14 - build a T1 Zr6 node cluster from the MOF-808 Model I periodic cell.

T1 target composition (Phase 12B):
    Zr6(mu3-O)4(mu3-OH)4(HCOO)6(CH3COO)6      (charge 0, singlet)

Construction rule (no random placement):
  * take one Zr6 node and its 4 mu3-O + 4 mu3-OH from the Model I CIF;
  * keep the 6 formate groups bound to that node;
  * for each of the 6 linker carboxylate arms bound to the node, keep the
    carboxylate C and its two O, cut the C-C bond to the aromatic ring and
    place the acetate methyl carbon at 1.52 A along the original C(carboxyl)-C(ring)
    vector; three methyl H are generated tetrahedrally;
  * discard everything else.

This is a geometric cut from a theoretical RASPA-generated structure, not an
experimental node.  It is NOT signed off by a structural chemist and must stay
`STRUCTURE_CHEMISTRY_REVIEW_PENDING` until reviewed.

Outputs (04_MOF_MCOF/Phase14_Zr6_DFT/):
  T1_cluster.xyz
  T1_cluster_build.json
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

import gemmi
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CIF = (
    ROOT
    / "04_MOF_MCOF/结构文件/V9_来源派生结构/Yang2021_SI原始CIF"
    / "SI-structures/01 periodic MOF-808 models/I.cif"
)
OUT = ROOT / "04_MOF_MCOF/Phase14_Zr6_DFT"

CUT_ZR_O = 2.55
CUT_C_O = 1.40
CUT_C_C = 1.65
CUT_O_H = 1.25
CUT_C_H = 1.25
CC_BOND = 1.52
CH_BOND = 1.09
TETRA = np.deg2rad(109.4712206)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def load(path: Path):
    block = gemmi.cif.read(str(path)).sole_block()
    labels = list(block.find_values("_atom_site_label"))
    symbols = list(block.find_values("_atom_site_type_symbol"))
    n = len(labels)
    fx = [float(v) for v in block.find_values("_atom_site_fract_x")]
    fy = [float(v) for v in block.find_values("_atom_site_fract_y")]
    fz = [float(v) for v in block.find_values("_atom_site_fract_z")]
    frac = np.array(list(zip(fx, fy, fz)))
    cell = gemmi.UnitCell(
        float(block.find_value("_cell_length_a")),
        float(block.find_value("_cell_length_b")),
        float(block.find_value("_cell_length_c")),
        float(block.find_value("_cell_angle_alpha")),
        float(block.find_value("_cell_angle_beta")),
        float(block.find_value("_cell_angle_gamma")),
    )
    cart = np.array([list(cell.orthogonalize(gemmi.Fractional(*p))) for p in frac])
    return block, cell, labels, symbols, frac, cart, n


def neighbors(cart, cell, cutoff, i, j_list, exclude_self=True):
    a = np.array(list(cell.orthogonalize(gemmi.Fractional(1, 0, 0))))
    b = np.array(list(cell.orthogonalize(gemmi.Fractional(0, 1, 0))))
    c = np.array(list(cell.orthogonalize(gemmi.Fractional(0, 0, 1))))
    basis = np.array([a, b, c])
    shifts = [
        np.array([x, y, z]) @ basis
        for x in (-1, 0, 1)
        for y in (-1, 0, 1)
        for z in (-1, 0, 1)
    ]
    res = []
    for j in j_list:
        if exclude_self and j == i:
            continue
        for s in shifts:
            d = float(np.linalg.norm(cart[j] + s - cart[i]))
            if d <= cutoff:
                res.append((j, d, s))
                break
    return res


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    block, cell, labels, symbols, frac, cart, n = load(CIF)
    idx = defaultdict(list)
    for i, s in enumerate(symbols):
        idx[s].append(i)
    zr, oxy, carbon, hyd = idx["Zr"], idx["O"], idx["C"], idx["H"]

    zr_o = defaultdict(list)
    o_zr = defaultdict(list)
    for z in zr:
        for o, d, s in neighbors(cart, cell, CUT_ZR_O, z, oxy):
            zr_o[z].append((o, d, s))
            o_zr[o].append((z, d, s))
    c_o = defaultdict(list)
    o_c = defaultdict(list)
    for cc in carbon:
        for o, d, s in neighbors(cart, cell, CUT_C_O, cc, oxy):
            c_o[cc].append((o, d, s))
            o_c[o].append((cc, d, s))
    c_c = defaultdict(list)
    for cc in carbon:
        for c2, d, s in neighbors(cart, cell, CUT_C_C, cc, carbon):
            c_c[cc].append((c2, d, s))
    c_h = defaultdict(list)
    for cc in carbon:
        for h, d, s in neighbors(cart, cell, CUT_C_H, cc, hyd):
            c_h[cc].append((h, d, s))
    o_h = defaultdict(list)
    for o in oxy:
        for h, d, s in neighbors(cart, cell, CUT_O_H, o, hyd):
            o_h[o].append((h, d, s))

    # Zr6 nodes via mu3-O connectivity
    parent = {z: z for z in zr}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for o, zs in o_zr.items():
        if len(zs) >= 2:
            roots = [find(z) for z, _, _ in zs]
            for r in roots[1:]:
                if r != roots[0]:
                    parent[r] = roots[0]

    nodes = defaultdict(list)
    for z in zr:
        nodes[find(z)].append(z)
    node_list = sorted(nodes.values(), key=lambda v: min(v))
    node = sorted(node_list[0])
    node_set = set(node)

    # bridging O/OH of this node (O bonded to >=2 Zr of the node)
    bridge_o = [o for o, zs in o_zr.items() if len({z for z, _, _ in zs} & node_set) >= 2
                and len({z for z, _, _ in zs} & node_set) == len(zs)]

    # carboxylate carbons attached to this node
    carboxylates = []
    for cc in carbon:
        attached = False
        for o, d, s in c_o[cc]:
            for z, _, _ in o_zr[o]:
                if z in node_set:
                    attached = True
        if attached and len(c_o[cc]) == 2:
            carboxylates.append(cc)
    carboxylates = sorted(set(carboxylates))

    formates = [c for c in carboxylates if len(c_h.get(c, [])) == 1 and len(c_c.get(c, [])) == 0]
    linker_arms = [c for c in carboxylates if len(c_c.get(c, [])) >= 1]

    atoms = []  # (element, xyz)
    offsets = {}  # atom index -> lattice image offset used for this cluster

    def place(i, off):
        """Add atom i at cart[i] + off, keeping one consistent periodic image."""
        off = np.asarray(off, dtype=float)
        if i in offsets:
            if np.linalg.norm(offsets[i] - off) > 0.5:
                raise RuntimeError(
                    f"atom {labels[i]} reached with inconsistent periodic images "
                    f"{offsets[i]} vs {off}"
                )
            return
        offsets[i] = off
        atoms.append((symbols[i], cart[i] + off))

    zero = np.zeros(3)
    for z in node:
        place(z, zero)
    for o in bridge_o:
        # find a node Zr bonded to this O and reuse that Zr's image
        parent = next(((z, s) for z, _, s in o_zr[o] if z in node_set), None)
        if parent is None:
            continue
        z, s = parent
        off_o = offsets[z] + s
        place(o, off_o)
        for h, _, sh in o_h.get(o, []):
            place(h, off_o + sh)
    def carboxylate_offset(cc):
        """Return the image offset of carboxylate carbon cc, placing its O."""
        for o, _, s_co in c_o[cc]:
            for z, _, s_zo in o_zr.get(o, []):
                if z in node_set:
                    off_o = offsets[z] + s_zo
                    place(o, off_o)
                    return off_o - s_co
        return None

    for f in formates:
        off_f = carboxylate_offset(f)
        if off_f is None:
            continue
        place(f, off_f)
        for o2, _, s2 in c_o[f]:
            place(o2, off_f + s2)
        for h, _, sh in c_h[f]:
            place(h, off_f + sh)

    cap_report = []
    for cc in linker_arms:
        off_cc = carboxylate_offset(cc)
        if off_cc is None:
            continue
        place(cc, off_cc)
        for o2, _, s2 in c_o[cc]:
            place(o2, off_cc + s2)
        # aromatic carbon neighbour defines the cut direction
        ring, _, s_ring = max(c_c[cc], key=lambda t: t[1])
        pos_cc = cart[cc] + off_cc
        pos_ring = cart[ring] + off_cc + s_ring
        u = pos_ring - pos_cc
        u /= np.linalg.norm(u)
        ccap = pos_cc + CC_BOND * u
        # methyl H: tetrahedral around the Ccap -> Ccarboxyl axis
        axis = -u
        # build two perpendicular vectors
        tmp = np.array([1.0, 0.0, 0.0])
        if abs(np.dot(tmp, axis)) > 0.9:
            tmp = np.array([0.0, 1.0, 0.0])
        e1 = np.cross(axis, tmp)
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(axis, e1)
        hpos = []
        for k in range(3):
            phi = 2 * np.pi * k / 3
            direction = np.cos(np.pi - TETRA / 2) * (-axis) + np.sin(
                np.pi - TETRA / 2
            ) * (np.cos(phi) * e1 + np.sin(phi) * e2)
            hpos.append(ccap + CH_BOND * direction)
        atoms.append(("C", ccap))
        for h in hpos:
            atoms.append(("H", h))
        cap_report.append(
            {
                "carboxylate_C": labels[cc],
                "cut_C_C_to": labels[ring],
                "methyl_C_xyz": [round(float(v), 4) for v in ccap],
            }
        )

    arr = np.array([a[1] for a in atoms])
    arr -= arr.mean(axis=0)

    with (OUT / "T1_cluster.xyz").open("w", encoding="utf-8") as fh:
        fh.write(f"{len(atoms)}\n")
        fh.write(
            "Phase14 T1 Zr6 cluster cut from Yang2021 Model I "
            "(STRUCTURE_CHEMISTRY_REVIEW_PENDING; MODEL_ONLY)\n"
        )
        for (el, _), p in zip(atoms, arr):
            fh.write(f"{el:2s} {p[0]:14.6f} {p[1]:14.6f} {p[2]:14.6f}\n")

    from collections import Counter

    comp = Counter(el for el, _ in atoms)
    report = {
        "source_cif": str(CIF.relative_to(ROOT)).replace("\\", "/"),
        "source_cif_sha256": sha256(CIF),
        "node_zr_labels": [labels[z] for z in node],
        "n_zr": len(node),
        "n_mu3_O": sum(1 for o in bridge_o if len(o_zr[o]) == 3 and not o_h.get(o)),
        "n_mu3_OH": sum(1 for o in bridge_o if len(o_zr[o]) == 3 and o_h.get(o)),
        "n_formate": len(formates),
        "n_linker_arms_capped_with_acetate": len(linker_arms),
        "composition": dict(sorted(comp.items())),
        "total_atoms": len(atoms),
        "target_formula": "Zr6(mu3-O)4(mu3-OH)4(HCOO)6(CH3COO)6",
        "target_atom_count": 84,
        "formal_charge": 0,
        "multiplicity": 1,
        "construction": "geometric cut + acetate methyl cap at 1.52 A along the original C-C vector",
        "caps": cap_report,
        "status": "STRUCTURE_CHEMISTRY_REVIEW_PENDING",
        "note": (
            "Coordinates are a direct geometric cut from the theoretical Model I "
            "cell. No optimisation, no random placement, no added water/hydroxide. "
            "Must be reviewed by a structural chemist before any production DFT."
        ),
    }
    (OUT / "T1_cluster_build.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
