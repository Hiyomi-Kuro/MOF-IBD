#!/usr/bin/env python
"""Phase 19 geometry helpers: dihedral/improper measurement and energy hygiene.

Three jobs:

1. ``dihedral`` - the same four-atom torsion CP2K reports for a DIHEDRAL
   collective variable, and the same quantity Amber evaluates for an improper
   (where the third atom is the central one).  Used to check that a scan really
   reached its target angle and that the MM evaluation used the same atoms.
2. ``improper_quartet_from_mol2`` - read the GAFF2 mobile/atom types from a
   mol2 and resolve a generic improper pattern (for example ``n-ns-c-o``) to
   explicit 1-based atom indices, with the central atom in position 3.
3. ``relative_energies`` - conformer energy differences **within one
   protonation state only**.  It raises on a mixed-state input, because the
   absolute total energies of Neutral and N9+ are not comparable.
"""
from __future__ import annotations

import math
from pathlib import Path


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(u, v):
    return (u[1] * v[2] - u[2] * v[1],
            u[2] * v[0] - u[0] * v[2],
            u[0] * v[1] - u[1] * v[0])


def _dot(u, v):
    return u[0] * v[0] + u[1] * v[1] + u[2] * v[2]


def _norm(u):
    return math.sqrt(_dot(u, u))


def dihedral(p1, p2, p3, p4) -> float:
    """Signed dihedral p1-p2-p3-p4 in degrees, range (-180, 180].

    Uses the IUPAC/Amber convention: the angle from the plane (p1,p2,p3) to the
    plane (p2,p3,p4).  Coordinates are 3-tuples of floats in Angstrom.
    """
    b1 = _sub(p2, p1)
    b2 = _sub(p3, p2)
    b3 = _sub(p4, p3)
    b2_norm = _norm(b2)
    if b2_norm < 1e-12:
        raise ValueError("degenerate dihedral: p2 and p3 coincide")
    n1 = _cross(b1, b2)
    n2 = _cross(b2, b3)
    # m must be built from the *unit* j->k vector: otherwise dot(m, n2) carries
    # an extra |b2| factor relative to dot(n1, n2) and atan2 returns a distorted
    # angle (this bug compressed a 10 deg rotation into ~13.6 deg).
    b2_hat = (b2[0] / b2_norm, b2[1] / b2_norm, b2[2] / b2_norm)
    m = _cross(n1, b2_hat)
    m_norm = _norm(m)
    if m_norm < 1e-12:
        raise ValueError("degenerate dihedral: p1, p2, p3 are collinear")
    x = _dot(n1, n2)
    y = _dot(m, n2)
    ang = math.degrees(math.atan2(y, x))
    if ang <= -180.0:
        ang += 360.0
    return ang


def improper_deviation(angle_deg: float, planar_deg: float = 180.0) -> float:
    """Absolute deviation from the planar value, folded into [0, 180]."""
    d = abs(angle_deg - planar_deg)
    if d > 180.0:
        d = 360.0 - d
    return d


def _rotate_about_axis(point, origin, axis_unit, angle_rad):
    """Rodrigues rotation of ``point`` about the line (origin, axis_unit)."""
    v = _sub(point, origin)
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    k = axis_unit
    kv = _cross(k, v)
    kd = _dot(k, v)
    r = (v[0] * c + kv[0] * s + k[0] * kd * (1 - c),
         v[1] * c + kv[1] * s + k[1] * kd * (1 - c),
         v[2] * c + kv[2] * s + k[2] * kd * (1 - c))
    return (origin[0] + r[0], origin[1] + r[1], origin[2] + r[2])


def set_dihedral(points, i, j, k, l, target_deg: float):
    """Return a copy of ``points`` with the i-j-k-l torsion set to ``target_deg``.

    Only atom ``l`` is moved.  It is rotated about the j->k axis, which is the
    axis the torsion is measured about, so |k-l|, the j-k-l angle and the
    distance of l from that axis are all preserved; only the torsion changes.
    0-based indices into the ``points`` list.
    """
    pts = list(points)
    axis = _sub(pts[k], pts[j])
    n = _norm(axis)
    if n < 1e-9:
        raise ValueError("degenerate torsion axis j-k")
    axis = (axis[0] / n, axis[1] / n, axis[2] / n)
    current = dihedral(pts[i], pts[j], pts[k], pts[l])
    # Normalise the target into (-180, 180] so that a target of 181 deg is
    # treated as -179 deg instead of as a full extra turn.
    tgt = ((target_deg + 180.0) % 360.0) - 180.0
    delta = tgt - current
    # The rotation is right-handed about j->k while the dihedral is measured with
    # the opposite sense, so the applied angle is -(target - current).
    new_l = _rotate_about_axis(pts[l], pts[k], axis, -math.radians(delta))
    out = [tuple(p) for p in pts]
    out[l] = new_l
    achieved = dihedral(out[i], out[j], out[k], out[l])
    if abs(((achieved - tgt + 180.0) % 360.0) - 180.0) > 1.0e-6:
        raise AssertionError(f"failed to reach target torsion: {achieved} vs {tgt}")
    return out


def _element_from_label(label: str) -> str:
    letters = ""
    for ch in label:
        if ch.isalpha():
            letters += ch
        else:
            break
    if len(letters) >= 2 and letters[0].isupper() and letters[1].islower():
        return letters[:2]
    return letters[:1]


def resolve_improper(mol2_path: Path, pattern: str, central_position: int = 3):
    """Resolve an improper pattern **in the written order** (exact type match).

    GAFF2 frcmod impropers are written ``i-j-k-l`` with ``k`` central.  Only the
    match whose type sequence equals the pattern sequence is returned, because a
    permutation would silently reorder the four atoms and change the sign of the
    torsion.  Raises if the number of exact matches is not exactly one.
    """
    res = improper_quartet_from_mol2(mol2_path, pattern, central_position)
    want = [t.strip() for t in pattern.split("-")]
    exact = [m for m in res["matches"] if m["types"] == want]
    if len(exact) != 1:
        raise ValueError(
            f"{Path(mol2_path).name}: pattern {pattern!r} has {len(exact)} exact-order "
            f"matches (expected exactly 1); candidates: "
            f"{[m['atoms_1based'] for m in res['matches']]}")
    exact[0]["pattern"] = pattern
    exact[0]["n_permutation_matches"] = res["n_matches"]
    return exact[0]


def read_mol2_atoms_types(path: Path):
    """Return [(label, element, gaff2_type, (x, y, z)), ...] in mol2 order.

    Tripos mol2 atom lines are ``id name x y z type resid resname charge``; there
    is no element column, so the element is derived from the atom name.
    """
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    try:
        start = lines.index("@<TRIPOS>ATOM") + 1
    except ValueError:
        raise ValueError(f"{path}: no @<TRIPOS>ATOM section")
    atoms = []
    for line in lines[start:]:
        if line.startswith("@<TRIPOS>"):
            break
        p = line.split()
        if len(p) < 9:
            continue
        xyz = (float(p[2]), float(p[3]), float(p[4]))
        atoms.append((p[1], _element_from_label(p[1]), p[5], xyz))
    return atoms


def improper_quartet_from_mol2(mol2_path: Path, pattern: str, central_position: int = 3):
    """Resolve a GAFF2 improper pattern such as ``n-ns-c-o`` to atom indices.

    ``pattern`` is the four GAFF2 types as written in the frcmod; the central
    atom is at ``central_position`` (1-based, Amber convention: 3).
    Returns a dict with 1-based atom indices in the frcmod order, the labels,
    and every candidate that matches (a pattern can match more than once).
    """
    types = [t.strip() for t in pattern.split("-")]
    if len(types) != 4:
        raise ValueError(f"improper pattern must have 4 types, got {pattern!r}")
    atoms = read_mol2_atoms_types(mol2_path)
    central_type = types[central_position - 1]
    central_candidates = [i for i, a in enumerate(atoms) if a[2] == central_type]
    matches = []
    for c in central_candidates:
        # Neighbour types are filled in the pattern order around the central atom;
        # the mol2 gives no such ordering, so every permutation of the remaining
        # three types is tried and reported with its multiplicity.
        remaining = [types[i] for i in range(4) if i != central_position - 1]
        pool = [i for i, a in enumerate(atoms) if i != c]
        for t0 in remaining:
            for t1 in remaining:
                for t2 in remaining:
                    if sorted([t0, t1, t2]) != sorted(remaining):
                        continue
                    hits = [i for i in pool if atoms[i][2] == t0]
                    if not hits:
                        continue
                    for i0 in hits:
                        hits1 = [i for i in pool if i != i0 and atoms[i][2] == t1]
                        for i1 in hits1:
                            hits2 = [i for i in pool
                                     if i not in (i0, i1) and atoms[i][2] == t2]
                            for i2 in hits2:
                                order = [None] * 4
                                order[central_position - 1] = c
                                others = [i for i in range(4) if i != central_position - 1]
                                order[others[0]] = i0
                                order[others[1]] = i1
                                order[others[2]] = i2
                                matches.append({
                                    "atoms_1based": [i + 1 for i in order],
                                    "labels": [atoms[i][0] for i in order],
                                    "types": [atoms[i][2] for i in order],
                                })
    # Deduplicate identical index sets.
    seen, uniq = set(), []
    for m in matches:
        key = tuple(m["atoms_1based"])
        if key not in seen:
            seen.add(key)
            uniq.append(m)
    return {"pattern": pattern, "central_position": central_position,
            "matches": uniq, "n_matches": len(uniq)}


def relative_energies(records, state: str):
    """Energy differences (kcal/mol) relative to the lowest, for ONE state.

    ``records`` = iterable of dicts with ``state`` and ``energy_Ha``.
    Raises ValueError if a record belongs to another protonation state or if any
    energy is missing: Neutral and N9+ absolute total energies are not on a
    common energy scale and must never be subtracted from one another.
    """
    HARTREE_TO_KCAL = 627.5094740631
    rows = [r for r in records if r.get("state") is not None]
    wrong = [r for r in rows if r["state"] != state]
    if wrong:
        raise ValueError(
            f"refusing to compare different protonation states: got "
            f"{sorted({r['state'] for r in wrong})} in a {state!r} set")
    missing = [r for r in rows if r.get("energy_Ha") is None]
    if missing:
        raise ValueError(f"{len(missing)} record(s) have no energy_Ha")
    if not rows:
        return []
    emin = min(r["energy_Ha"] for r in rows)
    return [{"state": state, "label": r.get("label"),
             "energy_Ha": r["energy_Ha"],
             "relative_kcal": (r["energy_Ha"] - emin) * HARTREE_TO_KCAL}
            for r in rows]
