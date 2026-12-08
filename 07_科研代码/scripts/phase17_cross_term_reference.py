#!/usr/bin/env python
"""Phase 17 cross-term sensitivity on the preliminary pose set.

There is no QM reference interaction energy in this phase, so this script cannot
validate cross terms.  It computes a clearly bounded proxy:

  * for every accepted preliminary pose, sum guest-host *pair* LJ and Coulomb
    energies over pairs within 6 A (no cut-off switching, no periodicity, no
    intramolecular terms);
  * compare Lorentz-Berthelot mixing with the arithmetic-epsilon / geometric-sigma
    alternative;
  * compare original AM1-BCC guest charges with the uniformly normalised charges;
  * compare raw per-type MOF charges with a uniformly neutralised variant;
  * separate electrostatic and LJ contributions and report key contact groups.

The MOF charges here are *per-type* values transcribed from Pan 2025 Table S1,
not a per-atom CM5 set.  The result is a sensitivity/risk table, NOT a validated
cross force field and NOT an adsorption energy.

Outputs: 05_载药计算/Phase17_cross_term_reference/
"""
from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

from phase17_io import write_csv_retry, write_text_retry

ROOT = Path(__file__).resolve().parents[2]
POSES = ROOT / "05_载药计算" / "Phase17_UPA_Zr6_chemical_pose_set"
MANIFEST = POSES / "pose_manifest.csv"
T1_GROUPS = ROOT / "04_MOF_MCOF" / "Phase17_T1_review_packet" / "T1_functional_groups.csv"
UPA_LJ = ROOT / "03_UPA分子研究" / "Phase16_UPA_ForceField" / "UPA_LJ_by_atom.csv"
FF = ROOT / "03_UPA分子研究" / "Phase15_UPA_ForceField"
OUT = ROOT / "05_载药计算" / "Phase17_cross_term_reference"

# Pan 2025 Table S1 per-type values (transcribed in Phase 12B/16). sigma = 2*sigma_half.
MOF_TYPES = {
    "Zr": {"sigma": 2 * 1.3915, "eps": 0.069, "q": 1.565694},
    "o": {"sigma": 2 * 1.48, "eps": 0.21, "q": -0.813039},
    "oh": {"sigma": 2 * 1.48, "eps": 0.21, "q": -0.703638},
    "o1": {"sigma": 2 * 1.48, "eps": 0.21, "q": -0.389495},
    "o2": {"sigma": 2 * 1.48, "eps": 0.21, "q": -0.260281},
    "c": {"sigma": 2 * 1.70, "eps": 0.086, "q": 0.143236},
    "c2": {"sigma": 2 * 1.70, "eps": 0.086, "q": 0.26251},
    "ca": {"sigma": 2 * 1.70, "eps": 0.086, "q": -0.066223},
    "ha": {"sigma": 2 * 1.30, "eps": 0.015, "q": 0.061341},
    "h": {"sigma": 2 * 1.2107, "eps": 0.015, "q": 0.247635},
    "ho": {"sigma": 0.0, "eps": 0.0, "q": 0.335613},
}
KCAL = 332.063713


def read_xyz(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append((p[0], np.array([float(p[1]), float(p[2]), float(p[3])])))
    return atoms


def host_types():
    rows = {}
    for line in T1_GROUPS.read_text(encoding="utf-8-sig").splitlines()[1:]:
        p = line.split(",")
        if len(p) < 4:
            continue
        rows[int(p[0])] = (p[2], p[3])
    types = {}
    for i, (el, role) in rows.items():
        if el == "Zr":
            types[i] = "Zr"
        elif el == "O":
            if role == "mu3_OH":
                types[i] = "oh"
            elif role == "mu3_O":
                types[i] = "o"
            elif role == "carboxylate_O":
                types[i] = "o1"
            else:
                types[i] = "o"
        elif el == "C":
            if role == "acetate_methyl_C":
                types[i] = "c2"
            elif role in ("formate_C", "acetate_carboxyl_C"):
                types[i] = "c"
            else:
                types[i] = "ca"
        elif el == "H":
            # O-H vs C-H: use the nearest heavy atom
            types[i] = None  # resolved later
        else:
            types[i] = None
    return types


def guest_lj(state: str):
    rows = {}
    with UPA_LJ.open(encoding="utf-8-sig") as f:
        header = f.readline().strip().split(",")
        for line in f:
            p = line.strip().split(",")
            if p[0] != state:
                continue
            idx = int(p[1]) - 1
            rows[idx] = {"name": p[2], "type": p[3], "q": float(p[4]),
                         "sigma": float(p[5]), "eps": float(p[6])}
    return rows


def classify_guest(name: str, typ: str):
    if name == "O1":
        return "carbonyl_O"
    if name == "N2" or name == "H9":
        return "amide_NH"
    if name == "N3":
        return "N9_site"
    if name == "N4":
        return "N17_site"
    if name == "N5":
        return "pyrrole_NH"
    if typ in ("cc", "cd", "ca", "na", "nd"):
        return "aromatic"
    if typ == "f":
        return "CF3"
    return "other"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    host_xyz = read_xyz(ROOT / "04_MOF_MCOF/Phase17_T1_review_packet/T1_phase17_joint_candidate.xyz")
    btc_xyz = read_xyz(ROOT / "04_MOF_MCOF/Phase16_T1_review_packet/BTC_edge/T1_BTC_edge_candidate.xyz")
    ht = host_types()
    # resolve H types by nearest O/C and fill any atom the group table omitted
    for i, (el, xyz) in enumerate(host_xyz):
        if el == "Zr":
            ht[i] = "Zr"
            continue
        if el != "H":
            if ht.get(i) is None:
                ht[i] = "o" if el == "O" else "c"
            continue
        near = min(((j, float(np.linalg.norm(xyz - host_xyz[j][1])))
                    for j, (e, _) in enumerate(host_xyz) if e in ("O", "C")),
                   key=lambda t: t[1])
        ht[i] = "ho" if host_xyz[near[0]][0] == "O" else "ha"
    host_q_raw = np.array([MOF_TYPES[ht[i]]["q"] if ht.get(i) in MOF_TYPES else 0.0
                           for i in range(len(host_xyz))])
    host_net = float(host_q_raw.sum())
    host_q_neutral = host_q_raw - host_net / len(host_q_raw)
    # BTC-edge uses the same per-type mapping for its Zr/O/C/H; assign by proximity fallback
    btc_types = {}
    for i, (el, xyz) in enumerate(btc_xyz):
        if el == "Zr":
            btc_types[i] = "Zr"
        elif el == "O":
            btc_types[i] = "o1"
        elif el == "C":
            btc_types[i] = "c"
        else:
            btc_types[i] = "ha"
    btc_q_raw = np.array([MOF_TYPES[btc_types[i]]["q"] for i in range(len(btc_xyz))])
    btc_net = float(btc_q_raw.sum())
    btc_q_neutral = btc_q_raw - btc_net / len(btc_q_raw)

    manifest = []
    with MANIFEST.open(encoding="utf-8-sig") as f:
        for row in __import__("csv").DictReader(f):
            manifest.append(row)

    pose_rows = []
    pair_rows = []
    for row in manifest:
        state = row["state"]
        gj = guest_lj(state)
        mol2 = []
        sec = None
        for line in (FF / ("neutral" if state == "neutral" else "N9_plus") /
                     (f"UPA_{state}_gaff2.mol2" if state == "neutral"
                      else "UPA_N9_plus_gaff2.mol2")).read_text(encoding="utf-8").splitlines():
            if line.startswith("@<TRIPOS>"):
                sec = line.strip().split(">")[1]
                continue
            if sec == "ATOM" and line.strip():
                p = line.split()
                mol2.append({"name": p[1], "q": float(p[8])})
        residual = 0.0
        norm = json.loads((FF / ("neutral" if state == "neutral" else "N9_plus") /
                           "charge_normalization.json").read_text(encoding="utf-8"))
        residual = norm["residual_per_atom"]
        pose_atoms = read_xyz(POSES / row["xyz_path"])
        n_host = len(btc_xyz) if row["host_role"] == "BTC_aromatic_ring" else len(host_xyz)
        hxyz = btc_xyz if n_host == len(btc_xyz) else host_xyz
        hq_raw = btc_q_raw if n_host == len(btc_xyz) else host_q_raw
        hq_neu = btc_q_neutral if n_host == len(btc_xyz) else host_q_neutral
        htypes = btc_types if n_host == len(btc_xyz) else ht
        guest = pose_atoms[n_host:]
        if len(guest) != len(mol2):
            continue
        gxyz = np.array([p for _, p in guest])
        gq_orig = np.array([a["q"] for a in mol2])
        gq_norm = gq_orig + residual
        gsigma = np.array([gj[i]["sigma"] for i in range(len(mol2))])
        geps = np.array([gj[i]["eps"] for i in range(len(mol2))])
        hsigma = np.array([MOF_TYPES[htypes[i]]["sigma"] for i in range(n_host)])
        heps = np.array([MOF_TYPES[htypes[i]]["eps"] for i in range(n_host)])

        sums = defaultdict(float)
        key_sums = defaultdict(float)
        pairs = []
        for gi in range(len(mol2)):
            for hi in range(n_host):
                r = float(np.linalg.norm(gxyz[gi] - hxyz[hi][1]))
                if r > 6.0:
                    continue
                # LJ: LB sigma arithmetic, eps geometric; alt sigma geometric, eps arithmetic
                sig_lb = 0.5 * (gsigma[gi] + hsigma[hi])
                eps_lb = math.sqrt(max(geps[gi] * heps[hi], 0.0))
                sig_alt = math.sqrt(max(gsigma[gi] * hsigma[hi], 0.0))
                eps_alt = 0.5 * (geps[gi] + heps[hi])
                def lj(sig, eps):
                    if sig <= 0 or eps <= 0:
                        return 0.0
                    return 4 * eps * ((sig / r) ** 12 - (sig / r) ** 6)
                e_lb = lj(sig_lb, eps_lb)
                e_alt = lj(sig_alt, eps_alt)
                c_raw = KCAL * gq_orig[gi] * hq_raw[hi] / r
                c_norm = KCAL * gq_norm[gi] * hq_neu[hi] / r
                cat = classify_guest(mol2[gi]["name"], gj[gi]["type"])
                sums["E_LJ_LB"] += e_lb
                sums["E_LJ_alt"] += e_alt
                sums["E_Coul_raw"] += c_raw
                sums["E_Coul_norm"] += c_norm
                key_sums[(cat, "LJ_LB")] += e_lb
                key_sums[(cat, "Coul_raw")] += c_raw
                if r < 4.0:
                    pairs.append({"pose_id": row["pose_id"], "guest_atom": mol2[gi]["name"],
                                  "guest_category": cat, "host_atom": hi,
                                  "host_type": htypes[hi], "distance_A": round(r, 3),
                                  "E_LJ_LB": round(e_lb, 4), "E_LJ_alt": round(e_alt, 4),
                                  "E_Coul_raw": round(c_raw, 4), "E_Coul_norm": round(c_norm, 4)})
        total = {k: round(v, 4) for k, v in sums.items()}
        total["E_total_LB_raw"] = round(sums["E_LJ_LB"] + sums["E_Coul_raw"], 4)
        total["E_total_alt_norm"] = round(sums["E_LJ_alt"] + sums["E_Coul_norm"], 4)
        pose_rows.append({
            "pose_id": row["pose_id"], "state": state, "mode": row["mode"],
            "host_model": "BTC_edge" if n_host == len(btc_xyz) else "T1_acetate",
            **total,
            "key_carbonyl_O_LJ": round(key_sums[("carbonyl_O", "LJ_LB")], 4),
            "key_carbonyl_O_Coul": round(key_sums[("carbonyl_O", "Coul_raw")], 4),
            "key_amide_NH_LJ": round(key_sums[("amide_NH", "LJ_LB")], 4),
            "key_amide_NH_Coul": round(key_sums[("amide_NH", "Coul_raw")], 4),
            "key_N9_LJ": round(key_sums[("N9_site", "LJ_LB")], 4),
            "key_N9_Coul": round(key_sums[("N9_site", "Coul_raw")], 4),
            "key_aromatic_LJ": round(key_sums[("aromatic", "LJ_LB")], 4),
            "key_aromatic_Coul": round(key_sums[("aromatic", "Coul_raw")], 4),
            "boundary": "MM_PAIR_SUM_ON_PRELIMINARY_POSE_NOT_AN_ADSORPTION_ENERGY",
        })
        pair_rows.extend(pairs)

    write_csv_retry(OUT / "cross_term_pose_summary.csv", pose_rows)
    write_csv_retry(OUT / "cross_term_pair_detail.csv", pair_rows)

    # rankings and correlations
    def rank(key):
        vals = [r[key] for r in pose_rows]
        return vals
    corr = {}
    for a, b in (("E_total_LB_raw", "E_total_alt_norm"),
                 ("E_Coul_raw", "E_Coul_norm"),
                 ("E_LJ_LB", "E_LJ_alt")):
        rho, p = spearmanr(rank(a), rank(b))
        corr[f"{a}_vs_{b}"] = {"spearman_rho": round(float(rho), 4),
                               "p_value": round(float(p), 6)}

    # energy-decomposition summary by state
    by_state = {}
    for state in ("neutral", "N9_plus"):
        rows = [r for r in pose_rows if r["state"] == state]
        by_state[state] = {
            "n_poses": len(rows),
            "E_LJ_LB_mean": round(float(np.mean([r["E_LJ_LB"] for r in rows])), 4) if rows else None,
            "E_Coul_raw_mean": round(float(np.mean([r["E_Coul_raw"] for r in rows])), 4) if rows else None,
            "E_total_LB_raw_mean": round(float(np.mean([r["E_total_LB_raw"] for r in rows])), 4) if rows else None,
            "electrostatic_fraction_mean": round(float(np.mean([
                abs(r["E_Coul_raw"]) / (abs(r["E_Coul_raw"]) + abs(r["E_LJ_LB"]) + 1e-9)
                for r in rows])), 4) if rows else None,
        }

    summary = {
        "status": "QM_REFERENCE_PENDING",
        "cross_forcefield_gate": "NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD",
        "evidence_type": "MM_PAIR_SUM_ON_PRELIMINARY_POSE",
        "n_poses": len(pose_rows),
        "n_pairs_detail": len(pair_rows),
        "mof_charge_model": {
            "type": "per-type charges transcribed from Pan 2025 Table S1",
            "host_net_charge_raw_T1": round(host_net, 6),
            "host_net_charge_raw_BTC": round(btc_net, 6),
            "neutralised_variant": "uniform subtraction of net/n (sensitivity only)",
            "boundary": "NOT a per-atom CM5 set; net charge is not zero as-is.",
        },
        "guest_charge_models": {
            "original": "Phase 15 AM1-BCC (mol2)",
            "normalized": "original + residual_per_atom (post-processing, not raw AM1-BCC)",
        },
        "mixing_rules": {
            "LB": "sigma arithmetic mean, epsilon geometric mean",
            "alternative": "sigma geometric mean, epsilon arithmetic mean",
        },
        "rank_correlations": corr,
        "by_state": by_state,
        "key_contact_note": (
            "Carbonyl O and amide N-H contacts are dominated by electrostatics; the H-bond "
            "donor H cross epsilon is highly mixing-rule sensitive (Phase 16: 2.4x)."),
        "not_claimed": [
            "validated cross force field",
            "adsorption/binding free energy",
            "production Zr-N or Zr-O parameters",
            "water-phase behaviour",
        ],
        "boundary": ("Preliminary poses only; no QM reference; no geometry optimisation; no "
                     "periodicity, water, ions or entropy. The numbers are a sensitivity table, "
                     "not a physical binding energy."),
    }
    write_text_retry(OUT / "cross_term_summary.json", json.dumps(summary, indent=2, ensure_ascii=False))
    print(json.dumps({
        "n_poses": len(pose_rows), "n_pairs_detail": len(pair_rows),
        "host_net_charge_raw_T1": round(host_net, 6),
        "host_net_charge_raw_BTC": round(btc_net, 6),
        "rank_correlations": corr, "by_state": by_state,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
