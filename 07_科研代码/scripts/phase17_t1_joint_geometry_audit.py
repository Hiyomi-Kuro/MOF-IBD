#!/usr/bin/env python
"""Phase 17 joint audit of the T1 Zr6 cluster methyl-H geometry.

Why this script exists
----------------------
`phase16_t1_geometry_audit.py` scanned the 6 acetate methyls independently but
always evaluated every candidate against the *v1* coordinate array:

    metrics = assess_candidate(atoms_v1, cand, m, exclusion)

So when methyl #2 was scanned, the H atoms corrected for methyl #1 were still at
their v1 positions.  The six methyls were therefore never scored in one complete,
jointly updated candidate structure.

This script fixes that and does a joint search:

  * input candidate = Phase 16 `T1_v3_candidate.xyz` (heavy atoms fixed);
  * each methyl has 24 torsion values (0-115 deg, 5 deg step), 6*24 = 144;
  * coordinate-descent sweeps: when one methyl is scanned, the other five use
    their *current, already updated* hydrogen coordinates;
  * several deterministic starts (v3, all-0, all-60, all-115, Phase 16 v2);
  * each sweep and each accepted move is recorded;
  * stops when a full sweep changes nothing or after MAX_SWEEPS;
  * final full-cluster non-bonded contact audit with a chemistry-restricted
    bond graph (Zr-Zr / Zr-C / Zr-H are NOT bonds).

The objective is a GEOMETRIC CLEARANCE OPTIMUM, not an energy minimum.  There is
no energy model here; do not call the result the lowest-energy conformation.

Status stays STRUCTURE_CHEMISTRY_REVIEW_PENDING.  Nothing is approved.

Outputs: 04_MOF_MCOF/Phase17_T1_review_packet/
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
V1 = ROOT / "04_MOF_MCOF" / "Phase14_Zr6_DFT" / "T1_cluster.xyz"
V2 = ROOT / "04_MOF_MCOF" / "T1_chemistry_review_packet" / "T1_v2_candidate.xyz"
V3 = ROOT / "04_MOF_MCOF" / "Phase16_T1_review_packet" / "T1_v3_candidate.xyz"
V2_JSON = ROOT / "04_MOF_MCOF" / "T1_chemistry_review_packet" / "T1_v2_cap_correction.json"
OUT = ROOT / "04_MOF_MCOF" / "Phase17_T1_review_packet"

# Bond graph used for 1-2/1-3 exclusion.  Deliberately EXCLUDES Zr-Zr, Zr-C and
# Zr-H: those are spatial proximities, not covalent bonds (see the Phase 17
# connectivity audit).  Zr-O is a coordination bond and is kept so that Zr-O
# 1-2 pairs are not counted as non-bonded contacts.
BOND_CUT = {tuple(sorted(k)): v for k, v in {
    ("Zr", "O"): 2.45,
    ("C", "O"): 1.65, ("C", "C"): 1.75, ("C", "H"): 1.15, ("O", "H"): 1.05,
    ("C", "N"): 1.70, ("N", "H"): 1.15,
}.items()}

VDW = {"H": 1.20, "C": 1.70, "N": 1.55, "O": 1.52, "F": 1.47, "Zr": 1.75}
SEVERE = 0.75
MODERATE = 0.85
HBOND_MAX_HA = 2.60
HBOND_MIN_ANGLE = 120.0
MAX_SWEEPS = 12
TETRA = 109.4712206
CH = 1.09


def read_xyz(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append({"index": len(atoms), "element": p[0],
                      "xyz": np.array([float(p[1]), float(p[2]), float(p[3])], dtype=float)})
    return atoms


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bond_graph(atoms):
    nbr = [set() for _ in atoms]
    for i in range(len(atoms)):
        for j in range(i + 1, len(atoms)):
            c = BOND_CUT.get(tuple(sorted((atoms[i]["element"], atoms[j]["element"]))))
            if c is None:
                continue
            if np.linalg.norm(atoms[i]["xyz"] - atoms[j]["xyz"]) <= c:
                nbr[i].add(j)
                nbr[j].add(i)
    return nbr


def find_methyls(atoms, nbr):
    methyls = []
    for i, a in enumerate(atoms):
        if a["element"] != "C":
            continue
        hs = sorted(k for k in nbr[i] if atoms[k]["element"] == "H")
        cs = sorted(k for k in nbr[i] if atoms[k]["element"] == "C")
        if len(hs) == 3 and len(cs) == 1:
            methyls.append({"methyl_C": i, "carboxyl_C": cs[0], "H": hs})
    return methyls


def tetrahedral_h(center, axis_ref, phi_deg, bond=CH, theta_deg=TETRA):
    u = axis_ref - center
    u = u / np.linalg.norm(u)
    trial = np.array([1.0, 0.0, 0.0])
    if abs(np.dot(trial, u)) > 0.9:
        trial = np.array([0.0, 1.0, 0.0])
    e1 = trial - np.dot(trial, u) * u
    e1 = e1 / np.linalg.norm(e1)
    e2 = np.cross(u, e1)
    th = math.radians(theta_deg)
    out = []
    for k in range(3):
        ph = math.radians(phi_deg + k * 120.0)
        d = math.cos(th) * u + math.sin(th) * (math.cos(ph) * e1 + math.sin(ph) * e2)
        out.append(center + bond * d)
    return np.array(out)


def angle(a, b, c):
    v1, v2 = a - b, c - b
    co = float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))
    return math.degrees(math.acos(max(-1.0, min(1.0, co))))


def hbond_like(atom_donor_xyz, h_xyz, acceptor_xyz):
    v1 = atom_donor_xyz - h_xyz
    v2 = acceptor_xyz - h_xyz
    cosang = float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))
    ang = math.degrees(math.acos(max(-1.0, min(1.0, cosang))))
    return ang >= HBOND_MIN_ANGLE and float(np.linalg.norm(h_xyz - acceptor_xyz)) <= HBOND_MAX_HA


def methyl_metrics(coords, atoms, methyl, exclusion):
    """Contacts of one methyl's 3 H against the *current* full geometry."""
    m = methyl["methyl_C"]
    out = {"n_severe": 0, "n_moderate": 0, "min_ratio": 99.0, "worst": None,
           "min_raw": defaultdict(lambda: 99.0), "severe_pairs": []}
    for hidx in methyl["H"]:
        h = coords[hidx]
        for k in range(len(atoms)):
            if k in exclusion:
                continue
            other = coords[k]
            d = float(np.linalg.norm(h - other))
            el = atoms[k]["element"]
            ratio = d / (VDW["H"] + VDW.get(el, 1.70))
            is_hb = False
            if el in ("O", "N"):
                # donor heavy atom = the methyl carbon here (C-H, not an H-bond);
                # keep the flag anyway for completeness.
                is_hb = False
            if ratio < SEVERE and not is_hb:
                out["n_severe"] += 1
                out["severe_pairs"].append([hidx, k, el, round(d, 3), round(ratio, 3)])
            if ratio < MODERATE and not is_hb:
                out["n_moderate"] += 1
            if ratio < out["min_ratio"]:
                out["min_ratio"] = ratio
            if out["worst"] is None or ratio < out["worst"][0]:
                out["worst"] = (ratio, d, hidx, k, el)
            if d < out["min_raw"][el]:
                out["min_raw"][el] = d
    return out


def full_metrics(coords, atoms, methyls, exclusions):
    per = {}
    n_severe = 0
    ratios = []
    for mt in methyls:
        met = methyl_metrics(coords, atoms, mt, exclusions[mt["methyl_C"]])
        per[mt["methyl_C"]] = met
        n_severe += met["n_severe"]
        ratios.append(met["min_ratio"])
    min_ratio = min(ratios)
    mean_ratio = sum(ratios) / len(ratios)
    return {"n_severe": n_severe, "min_ratio": min_ratio, "mean_ratio": mean_ratio, "per": per}


def score(metrics):
    # maximise clearance: first avoid severe clashes, then maximise the worst
    # normalised clearance, then the mean clearance across methyls.
    return (metrics["n_severe"], -metrics["min_ratio"], -metrics["mean_ratio"])


def make_exclusions(atoms, nbr, methyls):
    ex = {}
    for mt in methyls:
        c = mt["carboxyl_C"]
        o_list = sorted(k for k in nbr[c] if atoms[k]["element"] == "O")
        ex[mt["methyl_C"]] = {mt["methyl_C"], c, *o_list, *mt["H"]}
    return ex


def apply_methyl(coords, methyl, phi):
    center = coords[methyl["methyl_C"]]
    axis = coords[methyl["carboxyl_C"]]
    hs = tetrahedral_h(center, axis, phi)
    new = coords.copy()
    for hidx, pos in zip(methyl["H"], hs):
        new[hidx] = pos
    return new


def best_start_phi(coords, methyl):
    """Phi whose tetrahedral H set best reproduces the present H coordinates."""
    target = coords[methyl["H"]]
    best = None
    for phi in range(0, 120, 5):
        hs = tetrahedral_h(coords[methyl["methyl_C"]], coords[methyl["carboxyl_C"]], phi)
        rms = float(np.sqrt(np.mean(np.sum((hs - target) ** 2, axis=1))))
        if best is None or rms < best[0]:
            best = (rms, phi)
    return best[1], best[0]


def cluster_nonbonded(coords, atoms, nbr, max_ratio=1.60):
    rows = []
    for i in range(len(atoms)):
        for j in range(i + 1, len(atoms)):
            if j in nbr[i]:
                continue
            if nbr[i] & nbr[j]:  # 1-3
                continue
            d = float(np.linalg.norm(coords[i] - coords[j]))
            rs = VDW.get(atoms[i]["element"], 1.70) + VDW.get(atoms[j]["element"], 1.70)
            ratio = d / rs
            if ratio >= max_ratio:
                continue
            is_hb = False
            if atoms[i]["element"] == "H" and atoms[j]["element"] in ("O", "N"):
                donors = [k for k in nbr[i]]
                if donors:
                    is_hb = hbond_like(coords[donors[0]], coords[i], coords[j])
            elif atoms[j]["element"] == "H" and atoms[i]["element"] in ("O", "N"):
                donors = [k for k in nbr[j]]
                if donors:
                    is_hb = hbond_like(coords[donors[0]], coords[j], coords[i])
            rows.append({
                "atom_i": i, "elem_i": atoms[i]["element"],
                "atom_j": j, "elem_j": atoms[j]["element"],
                "distance_A": round(d, 4), "vdw_sum_A": round(rs, 3),
                "ratio": round(ratio, 4), "hbond_like": is_hb,
                "severe": bool(ratio < SEVERE and not is_hb),
                "bond_separation": "1-4_or_more",
            })
    rows.sort(key=lambda r: r["ratio"])
    return rows


def methyl_geometry(coords, atoms, methyl):
    m, c, hs = methyl["methyl_C"], methyl["carboxyl_C"], methyl["H"]
    hcc = [round(angle(coords[h], coords[m], coords[c]), 2) for h in hs]
    hch = [round(angle(coords[hs[i]], coords[m], coords[hs[j]]), 2)
           for i in range(3) for j in range(i + 1, 3)]
    chd = [round(float(np.linalg.norm(coords[h] - coords[m])), 3) for h in hs]
    h_to_c = [round(float(np.linalg.norm(coords[h] - coords[c])), 3) for h in hs]
    return {"H_C_C_deg": hcc, "H_C_H_deg": hch, "C_H_A": chd, "H_carboxyl_C_A": h_to_c}


def write_xyz(path, atoms, coords, comment):
    lines = [str(len(atoms)), comment]
    for a, p in zip(atoms, coords):
        lines.append(f"{a['element']:<2} {p[0]:14.6f} {p[1]:14.6f} {p[2]:14.6f}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def projected_phi(coords, atoms, methyl, hidx):
    """Azimuth of an existing H about the C->carboxyl-C axis (not a real torsion
    when the H is off the tetrahedral cone, e.g. T1 v1)."""
    center = coords[methyl["methyl_C"]]
    axis = coords[methyl["carboxyl_C"]] - center
    u = axis / np.linalg.norm(axis)
    trial = np.array([1.0, 0.0, 0.0])
    if abs(np.dot(trial, u)) > 0.9:
        trial = np.array([0.0, 1.0, 0.0])
    e1 = trial - np.dot(trial, u) * u
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(u, e1)
    v = coords[hidx] - center
    v = v - np.dot(v, u) * u
    if np.linalg.norm(v) < 1e-8:
        return None
    v /= np.linalg.norm(v)
    return round(math.degrees(math.atan2(float(np.dot(v, e2)), float(np.dot(v, e1)))) % 360.0, 1)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    atoms = read_xyz(V3)
    v1 = read_xyz(V1)
    v2 = read_xyz(V2)
    if not (len(atoms) == len(v1) == len(v2) == 84):
        raise RuntimeError("T1 must be 84 atoms")

    nbr = bond_graph(atoms)
    methyls = find_methyls(atoms, nbr)
    if len(methyls) != 6:
        raise RuntimeError(f"expected 6 methyls, got {len(methyls)}")
    exclusions = make_exclusions(atoms, nbr, methyls)

    coords0 = np.array([a["xyz"] for a in atoms], dtype=float)

    # v3, v2 and v1 phases for reporting
    v3_phi = {}
    for mt in methyls:
        phi, rms = best_start_phi(coords0, mt)
        v3_phi[mt["methyl_C"]] = {"phi": phi, "fit_rms_A": round(rms, 5)}

    v2_json = json.loads(V2_JSON.read_text(encoding="utf-8"))
    v2_phi = {int(c["methyl_C"]): int(c["chosen_phi_deg"]) for c in v2_json["methyl_corrections"]}

    # deterministic starts
    starts = {
        "from_v3": {mt["methyl_C"]: v3_phi[mt["methyl_C"]]["phi"] for mt in methyls},
        "all_0": {mt["methyl_C"]: 0 for mt in methyls},
        "all_60": {mt["methyl_C"]: 60 for mt in methyls},
        "all_115": {mt["methyl_C"]: 115 for mt in methyls},
        "from_v2": {mt["methyl_C"]: v2_phi.get(mt["methyl_C"], 0) for mt in methyls},
    }

    scan_rows = []
    sweep_rows = []
    run_summaries = []
    best_overall = None

    for start_name, start_phi in starts.items():
        coords = coords0.copy()
        for mt in methyls:
            coords = apply_methyl(coords, mt, start_phi[mt["methyl_C"]])
        cur = full_metrics(coords, atoms, methyls, exclusions)
        cur_score = score(cur)
        history = []
        stop_reason = f"MAX_SWEEPS={MAX_SWEEPS}"
        for sweep in range(1, MAX_SWEEPS + 1):
            changed = False
            for mt in methyls:
                m = mt["methyl_C"]
                best = None
                for phi in range(0, 120, 5):
                    trial = apply_methyl(coords, mt, phi)
                    met = full_metrics(trial, atoms, methyls, exclusions)
                    sc = score(met)
                    one = met["per"][m]
                    scan_rows.append({
                        "start": start_name, "sweep": sweep, "methyl_C": m,
                        "phi_deg": phi, "n_severe_methyl": one["n_severe"],
                        "n_moderate_methyl": one["n_moderate"],
                        "min_ratio_methyl": round(one["min_ratio"], 5),
                        "min_H_O_A": round(one["min_raw"]["O"], 4) if one["min_raw"]["O"] < 90 else "",
                        "min_H_H_A": round(one["min_raw"]["H"], 4) if one["min_raw"]["H"] < 90 else "",
                        "min_H_C_A": round(one["min_raw"]["C"], 4) if one["min_raw"]["C"] < 90 else "",
                        "min_H_Zr_A": round(one["min_raw"]["Zr"], 4) if one["min_raw"]["Zr"] < 90 else "",
                        "global_n_severe": met["n_severe"],
                        "global_min_ratio": round(met["min_ratio"], 5),
                        "global_mean_ratio": round(met["mean_ratio"], 5),
                        "global_score": list(sc),
                    })
                    if best is None or sc < best[0]:
                        best = (sc, phi, trial, met)
                # apply only on a strict improvement; an equal score leaves the
                # current geometry untouched so the sweep can terminate cleanly.
                if best[0] < cur_score:
                    coords = best[2]
                    cur_score = best[0]
                    cur = best[3]
                    changed = True
                # track phi via best fit after the move
                phi_now = best_start_phi(coords, mt)[0]
                sweep_rows.append({
                    "start": start_name, "sweep": sweep, "methyl_C": m,
                    "chosen_phi_deg": best[1], "fit_phi_after_A_deg": phi_now,
                    "n_severe": cur["n_severe"],
                    "min_ratio": round(cur["min_ratio"], 5),
                    "mean_ratio": round(cur["mean_ratio"], 5),
                })
            if not changed:
                stop_reason = "NO_IMPROVEMENT_IN_SWEEP"
                break
        final_phi = {mt["methyl_C"]: best_start_phi(coords, mt)[0] for mt in methyls}
        final_metrics = full_metrics(coords, atoms, methyls, exclusions)
        run_summaries.append({
            "start": start_name, "start_phi": start_phi, "stop_reason": stop_reason,
            "sweeps_run": len({r["sweep"] for r in sweep_rows if r["start"] == start_name}),
            "final_phi": final_phi,
            "final_score": list(score(final_metrics)),
            "final_n_severe": final_metrics["n_severe"],
            "final_min_ratio": round(final_metrics["min_ratio"], 5),
            "final_mean_ratio": round(final_metrics["mean_ratio"], 5),
        })
        if best_overall is None or score(final_metrics) < best_overall[0]:
            best_overall = (score(final_metrics), final_phi, coords.copy(), final_metrics, start_name)

    # ---------------- final candidate ----------------
    _, final_phi, final_coords, final_metrics, winning_start = best_overall
    atoms_final = [{"index": a["index"], "element": a["element"], "xyz": final_coords[i]}
                   for i, a in enumerate(atoms)]
    write_xyz(OUT / "T1_phase17_joint_candidate.xyz", atoms, final_coords,
              "Phase17 T1 v4 joint-audit candidate: heavy atoms = v1/v2/v3; methyl H from joint "
              "coordinate-descent geometric clearance optimum. NOT an energy minimum; "
              "STRUCTURE_CHEMISTRY_REVIEW_PENDING")

    # per-methyl final metrics
    final_per = []
    for mt in methyls:
        met = final_metrics["per"][mt["methyl_C"]]
        geo = methyl_geometry(final_coords, atoms, mt)
        final_per.append({
            "methyl_C": mt["methyl_C"], "carboxyl_C": mt["carboxyl_C"], "H": mt["H"],
            "phase17_phi_deg": final_phi[mt["methyl_C"]],
            "v3_phi_deg": v3_phi[mt["methyl_C"]]["phi"],
            "v2_phi_deg": v2_phi.get(mt["methyl_C"]),
            "H_C_C_deg": geo["H_C_C_deg"], "H_C_H_deg": geo["H_C_H_deg"],
            "C_H_A": geo["C_H_A"],
            "n_severe": met["n_severe"], "n_moderate": met["n_moderate"],
            "min_ratio": round(met["min_ratio"], 5),
            "min_H_O_A": round(met["min_raw"]["O"], 4) if met["min_raw"]["O"] < 90 else None,
            "min_H_H_A": round(met["min_raw"]["H"], 4) if met["min_raw"]["H"] < 90 else None,
            "min_H_C_A": round(met["min_raw"]["C"], 4) if met["min_raw"]["C"] < 90 else None,
            "min_H_Zr_A": round(met["min_raw"]["Zr"], 4) if met["min_raw"]["Zr"] < 90 else None,
            "worst_pair": None if met["worst"] is None else {
                "h_atom": met["worst"][2], "partner_atom": met["worst"][3],
                "partner_element": met["worst"][4], "distance_A": round(met["worst"][1], 4),
                "ratio": round(met["worst"][0], 5)},
        })

    # comparison table v1/v2/v3/phase17
    comparison = []
    for mt in methyls:
        m = mt["methyl_C"]
        row = {"methyl_C": m, "carboxyl_C": mt["carboxyl_C"]}
        for tag, coords in (("v1", np.array([a["xyz"] for a in v1])),
                            ("v2", np.array([a["xyz"] for a in v2])),
                            ("v3", coords0),
                            ("phase17", final_coords)):
            geo = methyl_geometry(coords, atoms, mt)
            row[f"{tag}_H_C_C_deg"] = geo["H_C_C_deg"]
            row[f"{tag}_H_C_H_deg"] = geo["H_C_H_deg"]
            row[f"{tag}_C_H_A"] = geo["C_H_A"]
            if tag == "v1":
                row[f"{tag}_projected_phi_deg"] = [projected_phi(coords, atoms, mt, h) for h in mt["H"]]
            else:
                row[f"{tag}_phi_deg"] = best_start_phi(coords, mt)[0]
        # contacts under each model (own-methyl exclusions, full cluster)
        for tag, coords in (("v1", np.array([a["xyz"] for a in v1])),
                            ("v2", np.array([a["xyz"] for a in v2])),
                            ("v3", coords0),
                            ("phase17", final_coords)):
            met = methyl_metrics(coords, atoms, mt, exclusions[m])
            row[f"{tag}_min_H_O_A"] = round(met["min_raw"]["O"], 4) if met["min_raw"]["O"] < 90 else None
            row[f"{tag}_min_H_H_A"] = round(met["min_raw"]["H"], 4) if met["min_raw"]["H"] < 90 else None
            row[f"{tag}_min_H_C_A"] = round(met["min_raw"]["C"], 4) if met["min_raw"]["C"] < 90 else None
            row[f"{tag}_min_H_Zr_A"] = round(met["min_raw"]["Zr"], 4) if met["min_raw"]["Zr"] < 90 else None
            row[f"{tag}_min_ratio"] = round(met["min_ratio"], 5)
            row[f"{tag}_n_severe"] = met["n_severe"]
            row[f"{tag}_worst_pair"] = None if met["worst"] is None else (
                f"H{met['worst'][2]}-{met['worst'][4]}{met['worst'][3]}")
        comparison.append(row)

    # displacements
    def disp(a, b):
        return [{"atom": i, "element": atoms[i]["element"],
                 "displacement_A": round(float(np.linalg.norm(a[i] - b[i])), 6)}
                for i in range(len(atoms))]

    disp_v1v4 = disp(np.array([a["xyz"] for a in v1]), final_coords)
    disp_v2v4 = disp(np.array([a["xyz"] for a in v2]), final_coords)
    disp_v3v4 = disp(coords0, final_coords)

    # final whole-cluster non-bonded audit
    contacts = cluster_nonbonded(final_coords, atoms, nbr)
    severe = [c for c in contacts if c["severe"]]

    # write CSVs
    with (OUT / "T1_phase17_methyl_scan.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(scan_rows[0].keys()))
        w.writeheader(); w.writerows(scan_rows)
    with (OUT / "T1_phase17_joint_sweeps.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(sweep_rows[0].keys()))
        w.writeheader(); w.writerows(sweep_rows)
    with (OUT / "T1_phase17_methyl_comparison.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(comparison[0].keys()))
        w.writeheader(); w.writerows(comparison)
    with (OUT / "T1_phase17_nonbonded_contacts.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["atom_i", "elem_i", "atom_j", "elem_j", "distance_A",
                                          "vdw_sum_A", "ratio", "hbond_like", "severe",
                                          "bond_separation"])
        w.writeheader(); w.writerows(contacts)
    with (OUT / "T1_phase17_displacements.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["comparison", "atom", "element", "displacement_A"])
        w.writeheader()
        for tag, rows in (("v1_to_phase17", disp_v1v4), ("v2_to_phase17", disp_v2v4),
                          ("v3_to_phase17", disp_v3v4)):
            for r in rows:
                w.writerow({"comparison": tag, **r})

    def max_disp(rows, heavy=False):
        sel = [r for r in rows if (not heavy or r["element"] != "H")]
        return max(r["displacement_A"] for r in sel)

    summary = {
        "status": "STRUCTURE_CHEMISTRY_REVIEW_PENDING",
        "approval": "NOT_APPROVED_BY_HUMAN_STRUCTURAL_CHEMIST",
        "objective": "GEOMETRIC_CLEARANCE_OPTIMUM",
        "objective_boundary": (
            "Maximising non-bonded clearance is NOT energy minimisation. No energy model, "
            "no DFT, no force field was used. The result must not be called an energy minimum."),
        "phase16_bug": {
            "location": "07_绉戠爺浠ｇ爜/scripts/phase16_t1_geometry_audit.py line 277",
            "code": "metrics = assess_candidate(atoms_v1, cand, m, exclusion)",
            "effect": ("All six methyl scans were evaluated against the v1 coordinates, "
                       "so corrected H of previously optimised methyls were ignored."),
            "phase17_fix": ("assess against the current full candidate; other five methyls "
                            "use their updated coordinates."),
        },
        "inputs": {
            "v1": {"path": "04_MOF_MCOF/Phase14_Zr6_DFT/T1_cluster.xyz", "sha256": sha(V1)},
            "v2": {"path": "04_MOF_MCOF/T1_chemistry_review_packet/T1_v2_candidate.xyz", "sha256": sha(V2)},
            "v3": {"path": "04_MOF_MCOF/Phase16_T1_review_packet/T1_v3_candidate.xyz", "sha256": sha(V3)},
        },
        "candidate_phase17_joint": {
            "path": "04_MOF_MCOF/Phase17_T1_review_packet/T1_phase17_joint_candidate.xyz",
            "sha256": sha(OUT / "T1_phase17_joint_candidate.xyz"),
        },
        "n_atoms": 84,
        "methyls": [{"methyl_C": mt["methyl_C"], "carboxyl_C": mt["carboxyl_C"], "H": mt["H"]}
                    for mt in methyls],
        "torsion_grid_deg": list(range(0, 120, 5)),
        "n_candidates_per_methyl": 24,
        "n_candidates_total_per_sweep": 24 * 6,
        "scan_rows_written": len(scan_rows),
        "starts": run_summaries,
        "winning_start": winning_start,
        "final_phi": final_phi,
        "final_metrics": {
            "n_severe": final_metrics["n_severe"],
            "min_ratio": round(final_metrics["min_ratio"], 5),
            "mean_ratio": round(final_metrics["mean_ratio"], 5),
        },
        "per_methyl_final": final_per,
        "v3_to_phase17_max_displacement_A": max_disp(disp_v3v4),
        "v3_to_phase17_heavy_max_displacement_A": max_disp(disp_v3v4, heavy=True),
        "v1_to_phase17_max_displacement_A": max_disp(disp_v1v4),
        "v2_to_phase17_max_displacement_A": max_disp(disp_v2v4),
        "cluster_nonbonded": {
            "n_contacts_below_1p60": len(contacts),
            "n_severe": len(severe),
            "worst": contacts[0] if contacts else None,
        },
        "vdw_radii_A": VDW,
        "thresholds": {"severe": SEVERE, "moderate": MODERATE},
        "boundary": ("v4 changes only the 18 methyl H torsions. Heavy atoms, Zr coordination and "
                     "formal charge are unchanged. It has no DFT optimisation, no frequency, no "
                     "BSSE and no human sign-off; T1 remains STRUCTURE_CHEMISTRY_REVIEW_PENDING."),
    }
    (OUT / "T1_phase17_geometry_audit.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(json.dumps({
        "winning_start": winning_start,
        "final_phi": final_phi,
        "final_metrics": summary["final_metrics"],
        "v3_to_phase17_max_displacement_A": summary["v3_to_phase17_max_displacement_A"],
        "v3_to_phase17_heavy_max_displacement_A": summary["v3_to_phase17_heavy_max_displacement_A"],
        "cluster_nonbonded": summary["cluster_nonbonded"],
        "joint_candidate_sha256": summary["candidate_phase17_joint"]["sha256"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
