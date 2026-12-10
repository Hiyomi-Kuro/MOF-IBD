#!/usr/bin/env python
"""Phase 22 improper topology audit: prmtop order, not center-first order.

Phase 16 recorded every improper as ``center + three neighbours`` in mol2
adjacency order and called that list a "quartet".  Amber does not evaluate an
improper that way: the third atom is the central atom and the sign/order of the
other three atoms is fixed by LEaP.  Phase 21 then passed the centre-first list
to a helper that rotated only the fourth atom, which tore the fused ring.

This script reads the real Amber topology (documented sign semantics, see
``phase22_prmtop``), the GAFF2 mol2 and the frcmod, and emits the parameter
order that Amber actually uses.  It never modifies Phase 15/16/21 files.

Outputs (project root relative):
  * 03_UPA分子研究/Phase22_UPA_improper数据.csv
  * 03_UPA分子研究/Phase22_UPA_improper分析.json
  * 03_UPA分子研究/Phase22_UPA_improper拓扑与扫描坐标审计/prmtop_improper_detail.csv
  * 03_UPA分子研究/Phase22_UPA_improper拓扑与扫描坐标审计/phase21_fused_scan_errata.csv
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import phase19_geometry as geom
import phase22_prmtop as prmtop
import phase22_topology as topo

ROOT = Path(__file__).resolve().parents[2]
FF = ROOT / "03_UPA分子研究/Phase15_UPA_ForceField"
OUTDIR = ROOT / "03_UPA分子研究/Phase22_UPA_improper拓扑与扫描坐标审计"
CSV_OUT = ROOT / "03_UPA分子研究/Phase22_UPA_improper数据.csv"
JSON_OUT = ROOT / "03_UPA分子研究/Phase22_UPA_improper分析.json"
PHASE16_MAP = ROOT / "03_UPA分子研究/Phase16_UPA_ForceField/UPA_improper_map_phase16.csv"

STATES = {
    "neutral": {"dir": "neutral", "prefix": "UPA_neutral", "charge": 0},
    "N9_plus": {"dir": "N9_plus", "prefix": "UPA_N9_plus", "charge": 1},
    "N17_plus": {"dir": "N17_plus", "prefix": "UPA_N17_plus", "charge": 1},
}

# Geometries that share the neutral neutral-state atom order.
GEOMETRIES = {
    "phase19_scan_dev00": ROOT / "03_UPA分子研究/Phase19_improper_QM/scan/scan_neutral_dev00.xyz",
    "phase19_geo_opt_last": ROOT / "03_UPA分子研究/Phase19_UPA_QM/geo_opt/phase19_upa_neutral_c1_geo_opt-pos-1.xyz",
    "phase20_preopt_final": ROOT / "03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz",
}
PHASE21_FUSED_DIR = ROOT / "03_UPA分子研究/Phase21_improper_QM/fused_ring_scan"
PHASE21_FUSED_MANIFEST = PHASE21_FUSED_DIR / "fused_manifest.csv"

ROLES = {
    "neutral": {6: "AMIDE", 19: "FUSED_C12", 25: "C16", 26: "C17"},
    "N9_plus": {6: "AMIDE", 19: "FUSED_C12", 25: "C16", 26: "C17"},
    "N17_plus": {6: "AMIDE", 19: "FUSED_C12", 25: "C16", 26: "C17"},
}


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse_frcmod_impropers(path: Path) -> list:
    rows = []
    section = None
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if s in ("MASS", "BOND", "ANGLE", "DIHEDRAL", "IMPROPER", "CMAP", "NONBON"):
            section = s
            continue
        if section != "IMPROPER" or not s or s.startswith(("Remark", "#")):
            continue
        m = re.match(r"^(\S+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*(.*)$", s)
        if not m:
            continue
        types = m.group(1).split("-")
        if len(types) != 4:
            continue
        rows.append({"types": types, "pattern": "-".join(types),
                     "K": float(m.group(2)), "phase_deg": float(m.group(3)),
                     "pn": float(m.group(4)), "source": m.group(5).strip()})
    return rows


def match_frcmod(entry: dict, frc: list) -> list:
    """All frcmod IMPROPER lines compatible with a prmtop improper.

    Amber (and parmchk2) write the non-central atoms in type order, so the
    exact sequence normally matches.  We accept a permutation only when the
    multiset and the central type agree, and report how many were compatible so
    an ambiguous pattern is visible instead of silently chosen.
    """
    atoms = entry["atoms"]
    at = entry["atom_info"]
    center_type = at[2]["type"]
    neighbor_types = sorted(at[q]["type"] for q in (0, 1, 3))
    hits = []
    for row in frc:
        if abs(row["K"] - entry["parameter"]["K"]) > 1e-6:
            continue
        if abs(row["pn"] - entry["parameter"]["pn"]) > 1e-6:
            continue
        if row["types"][2] != center_type:
            continue
        if sorted(row["types"][q] for q in (0, 1, 3)) != neighbor_types:
            continue
        hits.append(row)
    return hits


def phase16_rows(state: str) -> dict:
    if not PHASE16_MAP.exists():
        return {}
    out = {}
    with PHASE16_MAP.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            if row["state"] != state:
                continue
            quartet = tuple(int(x) for x in row["quartet_indices"].split("/"))
            out[tuple(sorted(quartet))] = row
    return out


def element_sequence(path: Path) -> list:
    _, atoms = topo.read_xyz(path)
    return [a[0] for a in atoms]


def geometry_dihedral(path: Path, quartet) -> dict:
    if not path.exists():
        return {"available": False}
    _, atoms = topo.read_xyz(path)
    if len(atoms) < max(quartet):
        return {"available": False, "reason": "atom count too small"}
    pts = [a[1:] for a in atoms]
    i, j, k, l = (q - 1 for q in quartet)
    ang = geom.dihedral(pts[i], pts[j], pts[k], pts[l])
    return {"available": True, "n_atoms": len(atoms),
            "elements": [a[0] for a in atoms],
            "dihedral_deg": round(ang, 6),
            "deviation_from_180_deg": round(((ang - 180.0 + 180.0) % 360.0) - 180.0, 6),
            "sha256": sha(path)}


def audit_state(state: str, cfg: dict) -> tuple:
    d = FF / cfg["dir"]
    top = prmtop.load(d / f"{cfg['prefix']}.prmtop")
    atoms, bonds = topo.parse_mol2_graph(d / f"{cfg['prefix']}_gaff2.mol2")
    frc = parse_frcmod_impropers(d / f"{cfg['prefix']}_gaff2.frcmod")
    adj = topo.adjacency(len(atoms), bonds)
    rings = topo.ring_sizes(adj)
    p16 = phase16_rows(state)

    # Cross-check mol2 vs prmtop atom identity (name may be truncated at 4 chars).
    mol2_identity_ok = (len(atoms) == top.n_atoms and
                        all(atoms[i]["name"][:4] == top.atom_names[i] and
                            atoms[i]["type"] == top.atom_types[i]
                            for i in range(len(atoms))))

    detail = []
    for n, entry in enumerate(top.impropers(), 1):
        idx = entry["atoms"]
        info = [top.atom(q) for q in idx]
        entry = dict(entry, atom_info=info)
        hits = match_frcmod(entry, frc)
        if len(hits) > 1:
            # exact written order wins when present
            exact = [h for h in hits if h["types"] == [x["type"] for x in info]]
            hits = exact or hits
        pattern = hits[0]["pattern"] if len(hits) == 1 else ";".join(h["pattern"] for h in hits)
        feas = topo.improper_feasibility(tuple(idx), adj, rings)
        role = ROLES.get(state, {}).get(idx[2], "OTHER")
        p16row = p16.get(tuple(sorted(idx)))
        detail.append({
            "state": state,
            "improper_index": n,
            "center_atom_index": idx[2],
            "center_atom_name": info[2]["name"],
            "center_atom_type": info[2]["type"],
            "neighbor_atom_indices": ";".join(str(q) for q in (idx[0], idx[1], idx[3])),
            "neighbor_atom_names": ";".join(info[q]["name"] for q in (0, 1, 3)),
            "neighbor_atom_types": ";".join(info[q]["type"] for q in (0, 1, 3)),
            "frcmod_pattern": pattern,
            "parameter_ordered_atom_indices": "/".join(str(q) for q in idx),
            "parameter_ordered_names": "/".join(x["name"] for x in info),
            "parameter_ordered_types": "/".join(x["type"] for x in info),
            "dihedral_order": "i-j-k-l (central atom is position 3)",
            "dihedral_planar_reference_deg": entry["parameter"]["phase_deg"],
            "axis_bond": f"{info[1]['name']}-{info[2]['name']} (j-k)",
            "axis_bond_in_ring": topo.bond_in_ring(adj, idx[1], idx[2]),
            "k_l_bond_in_ring": topo.bond_in_ring(adj, idx[2], idx[3]),
            "ring_membership": ("center=" + ";".join(map(str, rings[idx[2]])) +
                                "|neighbors=" + ";".join(
                                    f"{info[q]['name']}:{';'.join(map(str, rings[idx[q]])) or '-'}"
                                    for q in (0, 1, 3))),
            "scan_feasibility": feas["mode"],
            "scan_feasible": feas["feasible"],
            "moving_atoms": ";".join(str(a) for a in feas.get("moving_atoms", [])),
            "scan_reasons": ";".join(feas["reasons"]),
            "K_kcal": entry["parameter"]["K"],
            "phase_deg": round(entry["parameter"]["phase_deg"], 6),
            "pn": entry["parameter"]["pn"],
            "ignore_end": entry["ignore_end"],
            "prmtop_parameter_index": entry["parameter_index"],
            "phase16_center_first_quartet": ("/".join(str(q) for q in
                                                      [p16row["center_atom"]] +
                                                      [int(x) for x in p16row["quartet_indices"].split("/")[1:]])
                                               if p16row else ""),
            "matches_phase16_atom_set": bool(p16row),
            "role": role,
            "status": status_for(state, role, feas),
        })
    return detail, {"state": state, "topology": (d / f"{cfg['prefix']}.prmtop").relative_to(ROOT).as_posix(),
                    "topology_sha256": sha(d / f"{cfg['prefix']}.prmtop"),
                    "mol2": (d / f"{cfg['prefix']}_gaff2.mol2").relative_to(ROOT).as_posix(),
                    "mol2_sha256": sha(d / f"{cfg['prefix']}_gaff2.mol2"),
                    "frcmod": (d / f"{cfg['prefix']}_gaff2.frcmod").relative_to(ROOT).as_posix(),
                    "frcmod_sha256": sha(d / f"{cfg['prefix']}_gaff2.frcmod"),
                    "n_atoms": top.n_atoms, "n_impropers": len(detail),
                    "mol2_prmtop_identity_ok": mol2_identity_ok,
                    "frcmod_unique_patterns": len(frc),
                    "unmatched_prmtop_impropers": sum(1 for r in detail if not r["frcmod_pattern"]),
                    "all_prmtop_impropers_matched": all(r["frcmod_pattern"] for r in detail)}


def status_for(state: str, role: str, feas: dict) -> str:
    if state != "neutral":
        return "TOPOLOGY_ONLY_NOT_SCANNED"
    if role == "AMIDE":
        return "QM_REFERENCE_PHASE20_RIGID"
    if role == "C16":
        return "QM_REFERENCE_PENDING_CONVERGED_GEOMETRY"
    if role == "C17":
        return "QM_REFERENCE_PENDING_METHOD"
    if role == "FUSED_C12":
        return "INVALID_GEOMETRY_PENDING_REBUILD"
    return "RING_COUPLED_NOT_REQUIRED" if not feas["feasible"] else "ELIGIBLE_NOT_SCHEDULED"


def phase21_errata() -> list:
    if not PHASE21_FUSED_MANIFEST.exists():
        return []
    with PHASE21_FUSED_MANIFEST.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    mol2_atoms, mol2_bonds = topo.parse_mol2_graph(FF / "neutral/UPA_neutral_gaff2.mol2")
    names = {a["index"]: a["name"] for a in mol2_atoms}
    planar = None
    for r in rows:
        if int(float(r["requested"])) == 0:
            _, atoms = topo.read_xyz(ROOT / r["xyz"])
            planar = [a[1:] for a in atoms]
            break
    out = []
    for r in rows:
        _, atoms = topo.read_xyz(ROOT / r["xyz"])
        pts = [a[1:] for a in atoms]
        worst = 0.0
        deltas = []
        if planar is not None:
            for a, b in mol2_bonds:
                d = abs(math.dist(pts[a - 1], pts[b - 1]) - math.dist(planar[a - 1], planar[b - 1]))
                worst = max(worst, d)
                deltas.append((d, f"{names[a]}-{names[b]}"))
        deltas.sort(reverse=True)
        top = {label: round(d, 6) for d, label in deltas[:6]}
        out.append({
            "tag": r["tag"], "requested_deg": r["requested"],
            "achieved_torsion_deg": r["achieved"], "signed_deg": r["signed"],
            "input": r["input"], "input_sha256": r["input_sha256"],
            "xyz": r["xyz"], "xyz_sha256": r["xyz_sha256"],
            "max_bond_length_delta_A": round(worst, 6),
            "bond_topology_preserved": worst < 1e-6,
            "largest_bond_deltas_A": json.dumps(top, ensure_ascii=False),
            "status": "INVALID_GEOMETRY_PENDING_REBUILD",
            "reason": ("quartet 19-18-20-27 is centre-first, planar reference 0 deg is "
                       "wrong (Amber phase 180), and atom N6 (27) is a ring atom moved "
                       "about N3-C13; the k-l bond is a ring bond."),
        })
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", default=JSON_OUT.relative_to(ROOT).as_posix())
    ap.add_argument("--csv", default=CSV_OUT.relative_to(ROOT).as_posix())
    args = ap.parse_args(argv)
    OUTDIR.mkdir(parents=True, exist_ok=True)

    rows, states = [], {}
    for state, cfg in STATES.items():
        state_rows, meta = audit_state(state, cfg)
        rows.extend(state_rows)
        states[state] = meta

    # Geometry checks on the neutral state only.
    key_roles = {"AMIDE": 6, "FUSED_C12": 19, "C16": 25, "C17": 26}
    geom_checks = {}
    for geom_name, path in GEOMETRIES.items():
        if not path.exists():
            geom_checks[geom_name] = {"available": False}
            continue
        els = element_sequence(path)
        entry = {"path": path.relative_to(ROOT).as_posix(), "sha256": sha(path),
                 "n_atoms": len(els),
                 "element_sequence_matches_mol2": els == [a["name"][0] for a in
                                                          topo.parse_mol2_graph(
                                                              FF / "neutral/UPA_neutral_gaff2.mol2")[0]],
                 "impropers": {}}
        for role, atom in key_roles.items():
            target = next((r for r in rows if r["state"] == "neutral" and r["role"] == role), None)
            if not target:
                continue
            quartet = [int(x) for x in target["parameter_ordered_atom_indices"].split("/")]
            entry["impropers"][role] = geometry_dihedral(path, quartet)
        geom_checks[geom_name] = entry

    # Phase 21 errata with real bond deltas (only bonded pairs).
    errata = phase21_errata()

    summary = {
        "phase": 22,
        "definition": ("signed_deviation = wrap(achieved_torsion - planar); the Amber "
                       "improper order is i-j-k-l with the central atom at position 3"),
        "sources": {
            "phase16_map": PHASE16_MAP.relative_to(ROOT).as_posix() if PHASE16_MAP.exists() else None,
            "prmtop_parser": "07_科研代码/scripts/phase22_prmtop.py",
            "spec": "https://ambermd.org/FileFormats.php (L<0 improper, K<0 ignore 1-4)",
        },
        "states": states,
        "geometry_checks": geom_checks,
        "phase21_fused_scan_errata": {
            "manifest": PHASE21_FUSED_MANIFEST.relative_to(ROOT).as_posix(),
            "n_points": len(errata),
            "n_bond_topology_broken": sum(1 for r in errata if not r["bond_topology_preserved"]),
            "all_nonzero_points_invalid": all(
                not r["bond_topology_preserved"] for r in errata
                if abs(float(r["requested_deg"])) > 1e-9) if errata else None,
            "points": errata,
        },
        "key_answers": {
            "phase16_center_first_bug": True,
            "c16_parameter_order": next((r["parameter_ordered_atom_indices"] for r in rows
                                         if r["state"] == "neutral" and r["role"] == "C16"), None),
            "c16_scan_feasible": next((r["scan_feasible"] for r in rows
                                       if r["state"] == "neutral" and r["role"] == "C16"), None),
            "c17_parameter_order": next((r["parameter_ordered_atom_indices"] for r in rows
                                         if r["state"] == "neutral" and r["role"] == "C17"), None),
            "c17_scan_feasibility": next((r["scan_feasibility"] for r in rows
                                          if r["state"] == "neutral" and r["role"] == "C17"), None),
            "c12_parameter_order": next((r["parameter_ordered_atom_indices"] for r in rows
                                         if r["state"] == "neutral" and r["role"] == "FUSED_C12"), None),
            "c12_scan_feasibility": next((r["scan_feasibility"] for r in rows
                                          if r["state"] == "neutral" and r["role"] == "FUSED_C12"), None),
            "amide_parameter_order": next((r["parameter_ordered_atom_indices"] for r in rows
                                           if r["state"] == "neutral" and r["role"] == "AMIDE"), None),
        },
        "status": "PARTIAL",
    }

    fieldnames = [
        "state", "improper_index", "center_atom_index", "center_atom_name",
        "center_atom_type", "neighbor_atom_indices", "neighbor_atom_names",
        "neighbor_atom_types", "frcmod_pattern", "parameter_ordered_atom_indices",
        "parameter_ordered_names", "parameter_ordered_types", "dihedral_order",
        "dihedral_planar_reference_deg", "axis_bond", "axis_bond_in_ring",
        "k_l_bond_in_ring", "ring_membership", "scan_feasibility", "scan_feasible",
        "moving_atoms", "scan_reasons", "K_kcal", "phase_deg", "pn", "ignore_end",
        "prmtop_parameter_index", "phase16_center_first_quartet",
        "matches_phase16_atom_set", "role", "status",
    ]
    dest = ROOT / args.csv
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})

    with (OUTDIR / "prmtop_improper_detail.csv").open("w", encoding="utf-8-sig",
                                                      newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})

    if errata:
        with (OUTDIR / "phase21_fused_scan_errata.csv").open("w", encoding="utf-8-sig",
                                                             newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(errata[0]))
            w.writeheader()
            w.writerows(errata)

    (ROOT / args.json).write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary["key_answers"], indent=2, ensure_ascii=False))
    print(f"wrote {len(rows)} improper rows -> {dest.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
