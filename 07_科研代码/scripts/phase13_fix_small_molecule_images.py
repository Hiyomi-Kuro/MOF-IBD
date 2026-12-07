#!/usr/bin/env python3
"""Phase 13 - make small molecules in a LAMMPS data file image-consistent.

The author-distributed MOF-808 files store wrapped coordinates with zero image
flags.  LAMMPS bonded styles use the minimum image for framework bonds, but
rigid-water SHAKE needs each H to be in the same periodic image as its O.
Without that, SHAKE sees O-H distances of tens of Angstroms and injects huge
forces.

This tool walks the bond graph and unwraps only small connected components
(default: <= 4 atoms, i.e. water).  Large periodic framework components are
left untouched.  Coordinates, atom order, topology and charges are otherwise
unchanged.

Usage:
    python 07_科研代码/scripts/phase13_fix_small_molecule_images.py IN.data OUT.data
"""

from __future__ import annotations

import math
import sys
from collections import defaultdict
from pathlib import Path

MAX_COMPONENT = 4


def read_sections(lines):
    sec = {}
    for i, line in enumerate(lines):
        key = line.strip().split("#")[0].strip()
        if key in ("Masses", "Atoms", "Bonds", "Angles", "Dihedrals", "Impropers", "Velocities"):
            sec.setdefault(key, i)
    return sec


def bounds(lines, sec, name):
    start = sec[name]
    nxt = min([v for v in sec.values() if v > start], default=len(lines))
    return start, nxt


def fix_images(in_path: Path, out_path: Path):
    lines = in_path.read_text(errors="replace").splitlines()
    sec = read_sections(lines)
    astart, anext = bounds(lines, sec, "Atoms")
    atoms, order = {}, []
    for line in lines[astart + 1:anext]:
        p = line.split()
        if len(p) < 7 or line.strip().startswith("#"):
            continue
        aid = int(p[0])
        atoms[aid] = {"mol": int(p[1]), "type": int(p[2]), "q": float(p[3]),
                      "xyz": [float(p[4]), float(p[5]), float(p[6])],
                      "img": [int(p[7]), int(p[8]), int(p[9])] if len(p) >= 10 else [0, 0, 0]}
        order.append(aid)

    box = None
    for line in lines[:40]:
        if "xlo xhi" in line:
            p = line.split()
            lo = float(p[0])
            box = float(p[1]) - lo
            break
    if box is None:
        raise ValueError("box length not found")
    lo = locals().get("lo", 0.0)

    bstart, bnext = bounds(lines, sec, "Bonds")
    adj = defaultdict(list)
    bonds = []
    for line in lines[bstart + 1:bnext]:
        p = line.split()
        if len(p) < 4:
            continue
        i, j = int(p[2]), int(p[3])
        adj[i].append(j)
        adj[j].append(i)
        bonds.append((i, j))

    def min_image(d):
        return d - box * round(d / box)

    visited = set()
    small_components = []
    for seed in order:
        if seed in visited:
            continue
        comp = [seed]
        visited.add(seed)
        stack = [seed]
        while stack:
            i = stack.pop()
            for j in adj[i]:
                if j not in visited:
                    visited.add(j)
                    comp.append(j)
                    stack.append(j)
        if len(comp) <= MAX_COMPONENT:
            small_components.append(comp)

    # unwrap each small component relative to its first atom
    new_xyz = {}
    new_img = {}
    for comp in small_components:
        root = comp[0]
        pos = {root: list(atoms[root]["xyz"])}
        stack = [root]
        seen = {root}
        while stack:
            i = stack.pop()
            for j in adj[i]:
                if j in seen or j not in comp:
                    continue
                d = [min_image(atoms[j]["xyz"][k] - atoms[i]["xyz"][k]) for k in range(3)]
                pos[j] = [pos[i][k] + d[k] for k in range(3)]
                seen.add(j)
                stack.append(j)
        for aid in comp:
            wrapped, img = [], []
            for k in range(3):
                x = pos[aid][k]
                w = lo + (x - lo) % box
                shift = round((x - w) / box)
                wrapped.append(w)
                img.append(shift)
            new_xyz[aid] = wrapped
            new_img[aid] = img

    out_atoms = []
    for aid in order:
        a = atoms[aid]
        xyz = new_xyz.get(aid, a["xyz"])
        img = new_img.get(aid, a["img"])
        out_atoms.append(
            f"{aid} {a['mol']} {a['type']} {a['q']:.6f} "
            f"{xyz[0]:.10f} {xyz[1]:.10f} {xyz[2]:.10f} {img[0]} {img[1]} {img[2]}")

    out_path.write_text("\n".join(lines[:astart + 1] + [""] + out_atoms + [""] + lines[anext:]) + "\n", encoding="ascii")

    # verify
    max_oh = 0.0
    for (i, j) in bonds:
        if len(adj[i]) <= 2 and len(adj[j]) <= 2 and atoms[i]["type"] in (12, 13):
            pass
    def dist_img(i, j):
        a, b = atoms[i], atoms[j]
        ia = new_img.get(i, a["img"]); ib = new_img.get(j, b["img"])
        xa = [new_xyz.get(i, a["xyz"])[k] + ia[k] * box for k in range(3)]
        xb = [new_xyz.get(j, b["xyz"])[k] + ib[k] * box for k in range(3)]
        return math.sqrt(sum((xb[k] - xa[k]) ** 2 for k in range(3)))
    small_ids = set()
    for comp in small_components:
        small_ids.update(comp)
    water_bonds = [(i, j) for (i, j) in bonds if i in small_ids and j in small_ids]
    if water_bonds:
        max_oh = max(dist_img(i, j) for i, j in water_bonds)
    return {"atoms": len(order), "bonds": len(bonds),
            "small_components": len(small_components),
            "water_bonds": len(water_bonds), "max_OH_after_A": round(max_oh, 4)}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        raise SystemExit(2)
    print(fix_images(Path(sys.argv[1]), Path(sys.argv[2])))
