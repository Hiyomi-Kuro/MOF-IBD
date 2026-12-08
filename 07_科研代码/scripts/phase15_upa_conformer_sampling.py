#!/usr/bin/env python
"""Phase 15 UPA microstate conformer resampling.

Generates ETKDGv3 conformers (>=100 per seed, 3 fixed seeds) for the neutral,
N9-protonated and N17-protonated upadacitinib model microstates, optimises them
with MMFF94s, removes duplicate geometries, clusters the remainder and writes
SDF/CSV/JSON evidence.

This script does NOT create force-field parameters and does NOT modify the
archived Phase 14 SDF files.  Every number is a MODEL_ONLY geometry result.
"""
from __future__ import annotations

import csv
import glob
import json
import math
import sys
from pathlib import Path

from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem, rdMolAlign, rdMolDescriptors
from rdkit.ML.Cluster import Butina

RDLogger.DisableLog("rdApp.*")

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "03_UPA分子研究" / "Phase15_UPA_Conformers"
OUT.mkdir(parents=True, exist_ok=True)

SEEDS = (2026120801, 2026120802, 2026120803)
N_CONFS_PER_SEED = 100
DUPLICATE_RMS = 0.05      # A, exact-duplicate cutoff
CLUSTER_RMS = 0.50        # A, Butina cluster cutoff

MICROSTATES = {
    "neutral": {
        "smiles": "CC[C@@H]1CN(C(=O)NCC(F)(F)F)C[C@@H]1c1cnc2cnc3[nH]ccc3n12",
        "net_charge": 0,
        "formula": "C17H19F3N6O",
        "protonated_atom_sdf": None,
    },
    "N9_plus": {
        "smiles": "CC[C@@H]1CN(C(=O)NCC(F)(F)F)C[C@@H]1c1c[nH+]c2cnc3[nH]ccc3n12",
        "net_charge": 1,
        "formula": "C17H20F3N6O+",
        "protonated_atom_sdf": 9,
    },
    "N17_plus": {
        "smiles": "CC[C@@H]1CN(C(=O)NCC(F)(F)F)C[C@@H]1c1cnc2c[nH+]c3[nH]ccc3n12",
        "net_charge": 1,
        "formula": "C17H20F3N6O+",
        "protonated_atom_sdf": 17,
    },
}

PYRROLIDINE = [2, 3, 4, 5, 6]


def plane_deviation(conf, idxs):
    """Max absolute out-of-plane displacement (A) of a ring from its best plane."""
    pts = [conf.GetAtomPosition(i) for i in idxs]
    n = len(pts)
    cx = sum(p.x for p in pts) / n
    cy = sum(p.y for p in pts) / n
    cz = sum(p.z for p in pts) / n
    # covariance matrix
    xx = xy = xz = yy = yz = zz = 0.0
    for p in pts:
        dx, dy, dz = p.x - cx, p.y - cy, p.z - cz
        xx += dx * dx; xy += dx * dy; xz += dx * dz
        yy += dy * dy; yz += dy * dz; zz += dz * dz
    # smallest eigenvector via Jacobi on symmetric 3x3
    a = [[xx, xy, xz], [xy, yy, yz], [xz, yz, zz]]
    v = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    for _ in range(60):
        p, q = max(((0, 1), (0, 2), (1, 2)), key=lambda t: abs(a[t[0]][t[1]]))
        if abs(a[p][q]) < 1e-12:
            break
        phi = 0.5 * math.atan2(2 * a[p][q], a[q][q] - a[p][p])
        c, s = math.cos(phi), math.sin(phi)
        for k in range(3):
            akp, akq = a[k][p], a[k][q]
            a[k][p] = c * akp - s * akq
            a[k][q] = s * akp + c * akq
        for k in range(3):
            apk, aqk = a[p][k], a[q][k]
            a[p][k] = c * apk - s * aqk
            a[q][k] = s * apk + c * aqk
        for k in range(3):
            vkp, vkq = v[k][p], v[k][q]
            v[k][p] = c * vkp - s * vkq
            v[k][q] = s * vkp + c * vkq
    normal = min(range(3), key=lambda i: a[i][i])
    nx, ny, nz = v[0][normal], v[1][normal], v[2][normal]
    return max(abs((p.x - cx) * nx + (p.y - cy) * ny + (p.z - cz) * nz) for p in pts)


def dihedral(conf, a, b, c, d):
    from rdkit.Chem import rdMolTransforms
    # GetDihedralDeg already returns degrees; do not convert again.
    return rdMolTransforms.GetDihedralDeg(conf, a, b, c, d)


def shape_descriptors(mol, conf):
    """Principal-axis extents (A) and radius of gyration over heavy atoms."""
    idxs = [a.GetIdx() for a in mol.GetAtoms() if a.GetAtomicNum() > 1]
    pts = [conf.GetAtomPosition(i) for i in idxs]
    n = len(pts)
    cx = sum(p.x for p in pts) / n
    cy = sum(p.y for p in pts) / n
    cz = sum(p.z for p in pts) / n
    # Jacobi eigen-decomposition of the covariance matrix
    xx = xy = xz = yy = yz = zz = 0.0
    for p in pts:
        dx, dy, dz = p.x - cx, p.y - cy, p.z - cz
        xx += dx * dx; xy += dx * dy; xz += dx * dz
        yy += dy * dy; yz += dy * dz; zz += dz * dz
    a = [[xx / n, xy / n, xz / n], [xy / n, yy / n, yz / n], [xz / n, yz / n, zz / n]]
    v = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    for _ in range(80):
        p, q = max(((0, 1), (0, 2), (1, 2)), key=lambda t: abs(a[t[0]][t[1]]))
        if abs(a[p][q]) < 1e-14:
            break
        phi = 0.5 * math.atan2(2 * a[p][q], a[q][q] - a[p][p])
        c, s = math.cos(phi), math.sin(phi)
        for k in range(3):
            akp, akq = a[k][p], a[k][q]
            a[k][p] = c * akp - s * akq
            a[k][q] = s * akp + c * akq
        for k in range(3):
            apk, aqk = a[p][k], a[q][k]
            a[p][k] = c * apk - s * aqk
            a[q][k] = s * apk + c * aqk
        for k in range(3):
            vkp, vkq = v[k][p], v[k][q]
            v[k][p] = c * vkp - s * vkq
            v[k][q] = s * vkp + c * vkq
    eig = [max(a[i][i], 0.0) for i in range(3)]
    order = sorted(range(3), key=lambda i: eig[i], reverse=True)
    ext = []
    for k in order:
        axis = [v[0][k], v[1][k], v[2][k]]
        proj = [(p.x - cx) * axis[0] + (p.y - cy) * axis[1] + (p.z - cz) * axis[2] for p in pts]
        ext.append(max(proj) - min(proj))
    rg = math.sqrt(sum(eig))
    return ext[0], ext[1], ext[2], rg


def rmsd_matrix(mol_heavy, ids):
    n = len(ids)
    mat = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            r = rdMolAlign.GetBestRMS(mol_heavy, mol_heavy, prbId=ids[i], refId=ids[j])
            mat[i][j] = mat[j][i] = r
    return mat


def main():
    summary = {
        "script": "07_科研代码/scripts/phase15_upa_conformer_sampling.py",
        "seeds": list(SEEDS),
        "n_confs_per_seed": N_CONFS_PER_SEED,
        "duplicate_rms_A": DUPLICATE_RMS,
        "cluster_rms_A": CLUSTER_RMS,
        "microstates": {},
        "evidence_tag": "MODEL_ONLY",
    }
    all_rows = []

    for state, meta in MICROSTATES.items():
        base = Chem.MolFromSmiles(meta["smiles"])
        if base is None:
            raise RuntimeError(f"SMILES parse failed for {state}")
        base = Chem.AddHs(base)
        formula = rdMolDescriptors.CalcMolFormula(base)
        charge = Chem.GetFormalCharge(base)
        if formula.replace("+", "") != meta["formula"].replace("+", "") or charge != meta["net_charge"]:
            raise RuntimeError(f"identity mismatch {state}: {formula} {charge}")

        work = Chem.Mol(base)
        work.RemoveAllConformers()
        records = []
        failures = []
        for seed in SEEDS:
            params = AllChem.ETKDGv3()
            params.randomSeed = seed
            params.pruneRmsThresh = -1.0
            params.numThreads = 0
            params.useSmallRingTorsions = True
            params.enforceChirality = True
            cids = list(AllChem.EmbedMultipleConfs(work, numConfs=N_CONFS_PER_SEED, params=params))
            if len(cids) != N_CONFS_PER_SEED:
                failures.append({"seed": seed, "stage": "embed", "requested": N_CONFS_PER_SEED, "got": len(cids)})
            for cid in cids:
                rec = {"seed": seed, "cid": cid, "opt_status": "ok", "converged": None, "energy": None}
                try:
                    props = AllChem.MMFFGetMoleculeProperties(work, mmffVariant="MMFF94s")
                    if props is None:
                        raise RuntimeError("no MMFF94s parameters")
                    ff = AllChem.MMFFGetMoleculeForceField(work, props, confId=cid)
                    status = ff.Minimize(maxIts=5000)
                    e = ff.CalcEnergy()
                    if not math.isfinite(e):
                        raise RuntimeError("non-finite MMFF94s energy")
                    rec["converged"] = int(status == 0)
                    rec["energy"] = round(e, 6)
                except Exception as exc:  # keep the failure record
                    rec["opt_status"] = f"failed: {exc}"
                    failures.append({"seed": seed, "cid": cid, "stage": "mmff94s", "error": str(exc)})
                records.append(rec)

        ok = [r for r in records if r["opt_status"] == "ok"]
        ok.sort(key=lambda r: r["energy"])
        ok_ids = [r["cid"] for r in ok]
        heavy = Chem.RemoveHs(work)

        # Greedy duplicate removal by best-RMS against kept representatives.
        kept = []          # list of (cid, energy)
        dup_of = {}
        for r in ok:
            cid = r["cid"]
            if not kept:
                kept.append((cid, r["energy"]))
                continue
            best = min(rdMolAlign.GetBestRMS(heavy, heavy, prbId=cid, refId=k[0]) for k in kept)
            if best < DUPLICATE_RMS:
                dup_of[cid] = {"duplicate_of": None, "rms": round(best, 4)}
            else:
                kept.append((cid, r["energy"]))

        # Butina clustering over unique geometries.
        kept_ids = [k[0] for k in kept]
        mat = rmsd_matrix(heavy, kept_ids)
        dists = []
        n = len(kept_ids)
        for i in range(1, n):
            for j in range(i):
                dists.append(mat[i][j])
        clusters = Butina.ClusterData(dists, n, CLUSTER_RMS, isDistData=True, reordering=True)
        cluster_of = {}
        for ci, members in enumerate(clusters):
            for m in members:
                cluster_of[kept_ids[m]] = ci

        # Per-seed independence: count unique geometries within each seed.
        per_seed = {}
        for seed in SEEDS:
            ids = [r["cid"] for r in ok if r["seed"] == seed]
            uniq = []
            for cid in ids:
                if not uniq or min(rdMolAlign.GetBestRMS(heavy, heavy, prbId=cid, refId=u) for u in uniq) >= DUPLICATE_RMS:
                    uniq.append(cid)
            per_seed[str(seed)] = {"optimised": len(ids), "unique_geometries": len(uniq)}

        # Representative = lowest-energy unique member of each cluster.
        reps = []
        for ci, members in enumerate(clusters):
            cand = sorted((kept_ids[m], kept[m][1]) for m in members)
            reps.append((ci, cand[0][0], cand[0][1]))
        reps.sort(key=lambda t: t[2])

        # Descriptor table for every kept unique geometry.
        desc_rows = []
        for cid in kept_ids:
            conf = work.GetConformer(cid)
            e = next(r["energy"] for r in ok if r["cid"] == cid)
            d1 = dihedral(conf, 5, 4, 19, 21)   # tertiary amide N4-C19
            d2 = dihedral(conf, 4, 19, 21, 22)  # secondary amide C19-N21
            d3 = dihedral(conf, 1, 2, 6, 7)     # ethyl/ring-aryl link
            d4 = dihedral(conf, 6, 7, 8, 9)     # aryl ring orientation
            d5 = dihedral(conf, 19, 21, 22, 23) # CH2-CF3
            pucker = plane_deviation(conf, PYRROLIDINE)
            L, W, T, rg = shape_descriptors(work, conf)
            desc_rows.append({
                "state": state, "cid": cid, "seed": next(r["seed"] for r in ok if r["cid"] == cid),
                "energy_kcal_per_mol": e, "cluster": cluster_of.get(cid, -1),
                "amide_N4_C19_deg": round(d1, 2), "amide_C19_N21_deg": round(d2, 2),
                "ethyl_link_deg": round(d3, 2), "aryl_orientation_deg": round(d4, 2),
                "CH2_CF3_deg": round(d5, 2), "pyrrolidine_plane_dev_A": round(pucker, 4),
                "long_axis_A": round(L, 3), "mid_axis_A": round(W, 3),
                "short_axis_A": round(T, 3), "radius_gyration_A": round(rg, 3),
            })

        # RMSD distribution among unique geometries
        vals = []
        for i in range(len(kept_ids)):
            for j in range(i + 1, len(kept_ids)):
                vals.append(mat[i][j])
        vals.sort()
        def pct(p):
            if not vals:
                return 0.0
            k = min(len(vals) - 1, max(0, int(round(p / 100.0 * (len(vals) - 1)))))
            return round(vals[k], 4)

        energies = [k[1] for k in kept]
        summary["microstates"][state] = {
            "smiles": meta["smiles"],
            "formula": formula,
            "net_charge": charge,
            "n_embedded": sum(1 for r in records if r["opt_status"] == "ok"),
            "n_optimised": len(ok),
            "n_failed": len(failures),
            "n_unique_geometries": len(kept),
            "n_clusters_0p5A": len(clusters),
            "n_per_seed": per_seed,
            "energy_min_kcal_per_mol": round(min(energies), 6),
            "energy_max_kcal_per_mol": round(max(energies), 6),
            "energy_span_kcal_per_mol": round(max(energies) - min(energies), 6),
            "rmsd_A": {"min": round(vals[0], 4) if vals else 0.0, "p50": pct(50), "p90": pct(90),
                        "max": round(vals[-1], 4) if vals else 0.0},
            "failures": failures,
            "cluster_sizes": [len(c) for c in clusters],
        }

        # Write representative SDF (RDKit SDWriter cannot open non-ASCII paths on Windows,
        # so build the mol blocks and write them as UTF-8 text).
        sdf_path = OUT / f"UPA_{state}_representative_conformers.sdf"
        rep_blocks = []
        for ci, cid, e in reps:
            mol_out = Chem.Mol(work)
            mol_out.SetProp("_Name", f"UPA_{state}_cluster{ci}_E{e:.4f}")
            mol_out.SetProp("microstate", state)
            mol_out.SetProp("cluster", str(ci))
            mol_out.SetProp("mmff94s_energy_kcal_per_mol", f"{e:.6f}")
            conf = Chem.Conformer(work.GetConformer(cid))
            mol_out.RemoveAllConformers()
            mol_out.AddConformer(conf, assignId=True)
            rep_blocks.append(Chem.MolToMolBlock(mol_out, confId=0))
        sdf_path.write_text("$$$$\n".join(rep_blocks) + "$$$$\n", encoding="utf-8")

        # Write one lowest-energy single structure per microstate (input for antechamber).
        lowest_path = OUT / f"UPA_{state}_lowest_MMFF94s.sdf"
        cid0 = reps[0][1]
        mol_low = Chem.Mol(work)
        mol_low.SetProp("_Name", f"UPA_{state}_lowest_MMFF94s")
        conf0 = Chem.Conformer(work.GetConformer(cid0))
        mol_low.RemoveAllConformers()
        mol_low.AddConformer(conf0, assignId=True)
        lowest_path.write_text(Chem.MolToMolBlock(mol_low, confId=0) + "$$$$\n", encoding="utf-8")

        for row in desc_rows:
            all_rows.append(row)

        # raw per-conformer record
        raw_path = OUT / f"UPA_{state}_all_conformers.csv"
        with raw_path.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["seed", "cid", "opt_status", "converged", "energy",
                                               "duplicate_of_kept", "rms_to_nearest_kept", "cluster"])
            w.writeheader()
            for r in sorted(records, key=lambda r: (r["seed"], r["cid"])):
                dup = dup_of.get(r["cid"])
                w.writerow({
                    "seed": r["seed"], "cid": r["cid"], "opt_status": r["opt_status"],
                    "converged": r["converged"], "energy": r["energy"],
                    "duplicate_of_kept": 1 if dup else 0,
                    "rms_to_nearest_kept": dup["rms"] if dup else "",
                    "cluster": cluster_of.get(r["cid"], ""),
                })

    # descriptor CSV
    with (OUT / "UPA_conformer_descriptors.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)

    with (OUT / "UPA_conformer_sampling_summary.json").open("w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)

    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
