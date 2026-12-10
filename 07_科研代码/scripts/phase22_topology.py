#!/usr/bin/env python
"""Topology-aware geometry helpers for the Phase 22 improper work.

Two things are deliberately different from the Phase 19/21 helper
``phase19_geometry.set_dihedral``:

1. ``set_dihedral`` moves only atom ``l`` and never checks that ``l`` is a
   terminal atom.  Moving a ring atom that way tears the ring.  Phase 21 did
   exactly that for C12-N3-C13-N6 and produced 1.38 -> 1.77 A "bonds".
2. An improper quartet ``i-j-k-l`` is not a chain: removing the ``k-l`` bond
   must separate ``l`` from ``k``.  If it does not, the bond is part of a ring
   and no single rotation about ``j-k`` can change the improper without
   breaking the ring.

``set_improper_rigid`` rotates the whole ``l``-side fragment about the ``j-k``
axis.  That preserves every bond length and every internal coordinate of the
fragment, and changes the requested improper torsion.  It refuses ring-closure
bonds instead of silently distorting them.

All atom indices in the public functions are 0-based for coordinates and
1-based for topology sets, matching the rest of the Phase 19-21 code.
"""
from __future__ import annotations

import math
from collections import deque
from pathlib import Path

import phase19_geometry as geom


def read_xyz(path: Path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append((p[0], float(p[1]), float(p[2]), float(p[3])))
    return (lines[1] if len(lines) > 1 else ""), atoms


def write_xyz(path: Path, atoms, comment: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = (f"{len(atoms)}\n{comment}\n"
            + "\n".join(f"{el:<2} {x:14.6f} {y:14.6f} {z:14.6f}"
                        for el, x, y, z in atoms) + "\n")
    path.write_text(text, encoding="utf-8", newline="\n")


def parse_mol2_graph(path: Path):
    """Return ``(atoms, bonds)``: atoms as dicts in mol2 order, bonds as
    ``{(a, b): order}`` with 1-based atom indices."""
    atoms, bonds = [], {}
    section = None
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("@<TRIPOS>"):
            section = line.strip().split(">")[1]
            continue
        if not line.strip():
            continue
        p = line.split()
        if section == "ATOM" and len(p) >= 6:
            atoms.append({"index": int(p[0]), "name": p[1],
                          "x": float(p[2]), "y": float(p[3]), "z": float(p[4]),
                          "type": p[5]})
        elif section == "BOND" and len(p) >= 4:
            a, b, order = int(p[1]), int(p[2]), int(p[3])
            bonds[tuple(sorted((a, b)))] = order
    if not atoms:
        raise ValueError(f"{path}: no mol2 atoms")
    return atoms, bonds


def adjacency(n_atoms: int, bonds) -> dict:
    adj = {i: set() for i in range(1, n_atoms + 1)}
    for a, b in bonds:
        adj[a].add(b)
        adj[b].add(a)
    return adj


def ring_sizes(adj: dict) -> dict:
    """Smallest ring size through each atom, plus all rings up to size 9.

    A bond is in a ring when removing it still leaves its endpoints connected.
    This routine only needs connectivity, so it is exact for the small
    molecular graphs in this project.
    """
    out = {}
    for atom, nbrs in adj.items():
        sizes = set()
        nbr_list = sorted(nbrs)
        for ia in range(len(nbr_list)):
            for ib in range(ia + 1, len(nbr_list)):
                a, b = nbr_list[ia], nbr_list[ib]
                # shortest path a -> b avoiding atom
                dist = {a: 0}
                q = deque([a])
                while q:
                    cur = q.popleft()
                    if cur == b:
                        break
                    for nxt in adj[cur]:
                        if nxt == atom or nxt in dist:
                            continue
                        dist[nxt] = dist[cur] + 1
                        q.append(nxt)
                if b in dist:
                    sizes.add(dist[b] + 2)
        out[atom] = sorted(sizes)
    return out


def bond_in_ring(adj: dict, a: int, b: int) -> bool:
    """True when edge (a, b) lies on a cycle (removing it keeps a and b linked)."""
    if b not in adj.get(a, set()):
        raise ValueError(f"atoms {a} and {b} are not bonded")
    seen = {a}
    q = deque([a])
    while q:
        cur = q.popleft()
        for nxt in adj[cur]:
            if (cur == a and nxt == b) or (cur == b and nxt == a):
                continue
            if nxt in seen:
                continue
            if nxt == b:
                return True
            seen.add(nxt)
            q.append(nxt)
    return False


def fragment_after_cut(adj: dict, keep: int, cut: tuple) -> set:
    """Atoms reachable from ``keep`` after removing edge ``cut``."""
    a, b = cut
    seen = {keep}
    q = deque([keep])
    while q:
        cur = q.popleft()
        for nxt in adj[cur]:
            if {cur, nxt} == {a, b}:
                continue
            if nxt not in seen:
                seen.add(nxt)
                q.append(nxt)
    return seen


def bond_lengths(atoms) -> dict:
    """All bonded-pair distances keyed by (i, j), 0-based coordinates."""
    out = {}
    for i in range(len(atoms)):
        for j in range(i + 1, len(atoms)):
            out[(i, j)] = math.dist(atoms[i][1:], atoms[j][1:])
    return out


def improper_feasibility(quartet, adj: dict, ring_sizes_map: dict | None = None) -> dict:
    """Classify whether a rigid improper scan is topologically legitimate.

    ``quartet`` is the 1-based Amber order ``(i, j, k, l)`` with ``k`` central.
    """
    i, j, k, l = quartet
    reasons = []
    if j not in adj.get(k, set()):
        reasons.append("AXIS_J_K_NOT_BONDED")
    if l not in adj.get(k, set()):
        reasons.append("K_L_NOT_BONDED")
    if reasons:
        return {"feasible": False, "mode": "REJECT", "reasons": reasons}
    if bond_in_ring(adj, k, l):
        return {"feasible": False, "mode": "RING_CLOSURE_REQUIRES_COLLECTIVE",
                "reasons": ["K_L_BOND_IN_RING"]}
    fragment = fragment_after_cut(adj, l, (k, l))
    # A legitimate fragment must not contain the other three quartet atoms.
    overlap = fragment & {i, j, k}
    if overlap:
        return {"feasible": False, "mode": "REJECT",
                "reasons": [f"L_FRAGMENT_CONTAINS_{sorted(overlap)}"]}
    return {"feasible": True, "mode": "RIGID_FRAGMENT_ROTATION",
            "moving_atoms": sorted(fragment),
            "reasons": []}


def rotate_fragment(points, origin, axis_unit, angle_rad, moving):
    out = [tuple(p) for p in points]
    for idx in moving:
        out[idx] = geom._rotate_about_axis(out[idx], origin, axis_unit, angle_rad)
    return out


def set_improper_rigid(points, bonds, quartet, target_deg: float) -> tuple:
    """Set an improper torsion by rotating the whole ``l``-side fragment.

    ``bonds`` is a set of sorted 1-based pairs.  Returns
    ``(new_points, metadata)``; raises when the quartet is not bonded or the
    ``k-l`` bond closes a ring (a rigid scan would tear it).
    """
    i, j, k, l = (q - 1 for q in quartet)
    adj = adjacency(len(points), bonds)
    info = improper_feasibility(tuple(q + 1 for q in (i, j, k, l)), adj)
    if not info["feasible"]:
        raise ValueError(f"improper {quartet} cannot be scanned rigidly: "
                         f"{info['mode']} {info['reasons']}")
    moving = [m - 1 for m in info["moving_atoms"]]
    axis = geom._sub(points[k], points[j])
    length = geom._norm(axis)
    if length < 1e-9:
        raise ValueError("degenerate j-k axis")
    axis = tuple(v / length for v in axis)
    current = geom.dihedral(points[i], points[j], points[k], points[l])
    tgt = ((target_deg + 180.0) % 360.0) - 180.0
    delta = tgt - current
    new = rotate_fragment(points, points[k], axis, -math.radians(delta), moving)
    achieved = geom.dihedral(new[i], new[j], new[k], new[l])
    if abs(((achieved - tgt + 180.0) % 360.0) - 180.0) > 1e-6:
        raise AssertionError(f"failed to reach target torsion: {achieved} vs {tgt}")
    before = [math.dist(points[a - 1], points[b - 1]) for a, b in bonds]
    after = [math.dist(new[a - 1], new[b - 1]) for a, b in bonds]
    max_delta = max(abs(x - y) for x, y in zip(before, after))
    if max_delta > 1e-9:
        raise AssertionError(f"rigid rotation changed a bond length by {max_delta} A")
    return new, {"achieved_deg": achieved, "signed_target_deg": tgt,
                 "moving_atoms_1based": sorted(m + 1 for m in moving),
                 "max_bond_length_delta_A": max_delta}
