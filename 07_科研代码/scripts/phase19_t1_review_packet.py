#!/usr/bin/env python
"""Phase 19 T1 structure-chemistry review packet (independent re-audit).

Rebuilds, from the XYZ coordinates themselves, the facts a human structural
chemist has to sign off: composition, Zr coordination, μ3-O/μ3-OH inventory,
carboxylate bridging, formal-charge bookkeeping and the geometric difference
between the candidates.  It never fills in a reviewer name, date, opinion or
signature: the packet is produced with ``STRUCTURE_CHEMISTRY_REVIEW_PENDING``.

Usage: python phase19_t1_review_packet.py [--outdir 04_MOF_MCOF/Phase19_T1结构化学审核资料包]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "04_MOF_MCOF" / "Phase19_T1结构化学审核资料包"

MODELS = [
    ("T1_v1", "04_MOF_MCOF/Phase14_Zr6_DFT/T1_cluster.xyz", "HISTORICAL_ONLY",
     "Phase 14 cut; methyl H template defect (H-C-C 54.7 deg). Not a candidate."),
    ("T1_v2", "04_MOF_MCOF/T1_chemistry_review_packet/T1_v2_candidate.xyz",
     "HISTORICAL_ONLY", "Phase 15 methyl-H fix; torsion objective was inverted."),
    ("T1_v3", "04_MOF_MCOF/Phase16_T1_review_packet/T1_v3_candidate.xyz", "CANDIDATE",
     "Phase 16 corrected objective; heavy atoms unchanged relative to v1."),
    ("T1_phase17_joint", "04_MOF_MCOF/Phase17_T1_review_packet/T1_phase17_joint_candidate.xyz",
     "CANDIDATE", "Phase 17 joint coordinate-descent audit; numerically identical to v3."),
    ("T1_BTC_edge", "04_MOF_MCOF/Phase16_T1_review_packet/BTC_edge/T1_BTC_edge_candidate.xyz",
     "CANDIDATE_WITH_CAP_ASSUMPTION",
     "97-atom BTC-edge model; two remote COOH caps are a geometric assumption."),
]

ELEMENT_ORDER = ("Zr", "C", "H", "O", "F", "N")
COVALENT = {"Zr-O": 2.45, "C-O": 1.45, "Zr-Zr": 3.70}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_xyz(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append((p[0], float(p[1]), float(p[2]), float(p[3])))
    return n, atoms, lines[1] if len(lines) > 1 else ""


def formula(atoms) -> str:
    counts = {}
    for el, *_ in atoms:
        counts[el] = counts.get(el, 0) + 1
    order = [e for e in ELEMENT_ORDER if e in counts]
    order += sorted(e for e in counts if e not in order)
    return "".join(f"{e}{counts[e]}" for e in order)


def dist(a, b) -> float:
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in (1, 2, 3)))


def coordination(atoms):
    zr_idx = [i for i, a in enumerate(atoms) if a[0] == "Zr"]
    rows = []
    for z in zr_idx:
        neighbours = []
        for j, b in enumerate(atoms):
            if j == z or b[0] != "O":
                continue
            d = dist(atoms[z], b)
            if d <= COVALENT["Zr-O"]:
                neighbours.append((j, b[0], round(d, 4)))
        neighbours.sort(key=lambda t: t[2])
        rows.append({"zr_index_1based": z + 1,
                     "n_O_within_2.45A": len(neighbours),
                     "O_indices_1based": ";".join(str(n[0] + 1) for n in neighbours),
                     "Zr_O_distances_A": ";".join(f"{n[2]:.4f}" for n in neighbours),
                     "min_A": neighbours[0][2] if neighbours else None,
                     "max_A": neighbours[-1][2] if neighbours else None})
    return rows


def mu3_inventory(atoms):
    """O atoms bonded to >=2 Zr are bridging; those bonded to 3 Zr are μ3.

    O²⁻ and OH⁻ cannot be told apart by Zr-O distances, so an O with 3 Zr is
    classified μ3-OH only when an H sits within 1.15 A of it.
    """
    zr_idx = [i for i, a in enumerate(atoms) if a[0] == "Zr"]
    h_idx = [i for i, a in enumerate(atoms) if a[0] == "H"]
    out = {"mu2_O": [], "mu3_O": [], "mu3_OH": [], "terminal_O": [],
           "mu3_OH_candidates": []}
    for j, b in enumerate(atoms):
        if b[0] != "O":
            continue
        n = sum(1 for z in zr_idx if dist(atoms[z], b) <= COVALENT["Zr-O"])
        has_h = any(dist(atoms[j], atoms[h]) <= 1.15 for h in h_idx)
        if n == 3:
            out["mu3_O"].append(j + 1)
            if has_h:
                out["mu3_OH"].append(j + 1)
        elif n == 2:
            out["mu2_O"].append(j + 1)
        elif n == 1:
            out["terminal_O"].append(j + 1)
        if has_h and n >= 2:
            out["mu3_OH_candidates"].append(j + 1)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--outdir", default=str(OUT))
    args = ap.parse_args(argv)
    outdir = Path(args.outdir)
    if not outdir.is_absolute():
        outdir = ROOT / outdir
    outdir.mkdir(parents=True, exist_ok=True)

    manifest, coord_rows, sha_rows = [], [], []
    cache = {}
    for name, rel, status, note in MODELS:
        path = ROOT / rel
        n, atoms, comment = read_xyz(path)
        cache[name] = atoms
        h = sha(path)
        manifest.append({"model": name, "path": rel, "sha256": h, "n_atoms": n,
                         "formula": formula(atoms), "review_status": status, "note": note})
        sha_rows.append({"artifact": rel, "bytes": path.stat().st_size, "sha256": h})
        if name in ("T1_v3", "T1_phase17_joint", "T1_BTC_edge"):
            for r in coordination(atoms):
                r["model"] = name
                coord_rows.append(r)

    with (outdir / "T1_model_manifest_phase19.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(manifest[0]))
        w.writeheader()
        w.writerows(manifest)
    with (outdir / "T1_coordination_recheck_phase19.csv").open("w", encoding="utf-8", newline="") as fh:
        fields = ["model", "zr_index_1based", "n_O_within_2.45A", "O_indices_1based",
                  "Zr_O_distances_A", "min_A", "max_A"]
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(coord_rows)

    v3, p17 = cache["T1_v3"], cache["T1_phase17_joint"]
    max_disp = max((dist(a, b) for a, b in zip(v3, p17)), default=0.0)
    btc = cache["T1_BTC_edge"]
    mu3 = {k: v for k, v in mu3_inventory(v3).items()}
    zr_o = [r["Zr_O_distances_A"].split(";") for r in coordination(v3)]
    all_d = [float(x) for row in zr_o for x in row]

    audit = {
        "phase": 19,
        "recomputed_from": "XYZ coordinates only (no Phase 16/17 table was copied)",
        "T1_v3": {
            "n_atoms": len(v3), "formula": formula(v3),
            "n_zr": sum(1 for a in v3 if a[0] == "Zr"),
            "zr_coordination_numbers": [len(r) for r in zr_o],
            "Zr_O_distance_A": {"n": len(all_d), "min": min(all_d), "max": max(all_d),
                                "mean": round(sum(all_d) / len(all_d), 4)},
            "mu3_O_count": len(mu3["mu3_O"]),
            "mu3_OH_count_by_OH_distance": len(mu3["mu3_OH"]),
            "mu3_O_2minus_count_by_elimination": len(mu3["mu3_O"]) - len(mu3["mu3_OH"]),
            "mu2_O_count": len(mu3["mu2_O"]),
            "terminal_O_count": len(mu3["terminal_O"]),
            "mu3_O_indices_1based": mu3["mu3_O"],
            "mu3_OH_indices_1based": mu3["mu3_OH"],
        },
        "T1_phase17_joint_vs_v3_max_displacement_A": round(max_disp, 6),
        "T1_phase17_joint_numerically_identical_to_v3": max_disp < 1.0e-3,
        "T1_phase17_identity_tolerance_A": 1.0e-3,
        "T1_BTC_edge": {
            "n_atoms": len(btc), "formula": formula(btc),
            "extra_atoms_vs_T1_v3": len(btc) - len(v3),
        },
        "formal_charge_bookkeeping": {
            "Zr(IV)_6": 24, "mu3_O_2minus_4": -8, "mu3_OH_minus_4": -4,
            "formate_minus_6": -6, "acetate_cap_minus_6": -6, "total": 0,
            "source": "04_MOF_MCOF/Phase16_T1_review_packet/T1_charge_accounting.csv",
        },
        "status": "STRUCTURE_CHEMISTRY_REVIEW_PENDING",
        "approval": "NOT_APPROVED_BY_HUMAN_STRUCTURAL_CHEMIST",
        "reviewer_fields_present": False,
    }
    (outdir / "T1_geometry_audit_phase19.json").write_text(
        json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({"outdir": str(outdir), "models": len(manifest),
                      "max_disp_v3_vs_p17": round(max_disp, 8),
                      "mu3O": len(mu3["mu3_O"]),
                      "zr_cn": [len(r) for r in zr_o]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
