#!/usr/bin/env python3
"""Deterministic multi-microstate UPA conformer screen using RDKit.

MMFF94s gas-phase conformer energies are compared only within each protomer.
The pH fractions are simple Henderson-Hasselbalch scenarios using an explicit
assumed macroscopic pKa and are not a measured speciation model.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
if LOCAL.exists():
    sys.path.insert(0, str(LOCAL))

import numpy as np
from rdkit import Chem, rdBase
from rdkit.Chem import AllChem, Crippen, Descriptors, Lipinski, rdMolDescriptors

SMILES = "CC[C@@H]1CN(C[C@@H]1C2=CN=C3N2C4=C(NC=C4)N=C3)C(=O)NCC(F)(F)F"
OUT = ROOT / "03_UPA分子研究" / "高级构象分析"
STATES = [("neutral_free_base", None), ("protonated_N9", 9), ("protonated_N17", 17)]


def protonate_at(mol: Chem.Mol, atom_index: int | None) -> Chem.Mol:
    if atom_index is None:
        return Chem.Mol(mol)
    atom = mol.GetAtomWithIdx(atom_index)
    if (atom.GetSymbol() != "N" or atom.GetFormalCharge() != 0 or atom.GetTotalNumHs() != 0
            or atom.GetDegree() != 2):
        raise ValueError(f"Atom {atom_index} is not a neutral, non-H-bearing two-coordinate nitrogen site")
    rw = Chem.RWMol(mol)
    target = rw.GetAtomWithIdx(atom_index)
    target.SetFormalCharge(1)
    target.SetNumExplicitHs(1)
    target.SetNoImplicit(True)
    protonated = rw.GetMol()
    Chem.SanitizeMol(protonated)
    return protonated


def _dimensions(mol: Chem.Mol, conf_id: int) -> tuple[list[float], float, float]:
    conf = mol.GetConformer(conf_id)
    heavy = [a.GetIdx() for a in mol.GetAtoms() if a.GetAtomicNum() > 1]
    xyz = np.asarray([list(conf.GetAtomPosition(i)) for i in heavy], dtype=float)
    centered = xyz - xyz.mean(axis=0)
    covariance = centered.T @ centered / max(1, len(heavy))
    _, vectors = np.linalg.eigh(covariance)
    projected = centered @ vectors[:, ::-1]
    periodic = Chem.GetPeriodicTable()
    radii = np.asarray([periodic.GetRvdw(mol.GetAtomWithIdx(i).GetAtomicNum()) for i in heavy])
    extents = np.max(projected + radii[:, None], axis=0) - np.min(projected - radii[:, None], axis=0)
    rg = math.sqrt(float(np.mean(np.sum(centered**2, axis=1))))
    return [round(float(x), 4) for x in extents], round(float(rg), 4), round(float(max(extents)), 4)


def _speciation(pka: float, ph_values: list[float]) -> list[dict]:
    return [{
        "pH_scenario": ph,
        "assumed_pKa": pka,
        "protonated_fraction_ideal": 1.0 / (1.0 + 10.0 ** (ph - pka)),
        "neutral_fraction_ideal": 1.0 / (1.0 + 10.0 ** (pka - ph)),
    } for ph in ph_values]


def run(n_confs: int = 100, energy_window: float = 10.0, seed: int = 20261023, pka: float = 4.7) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    base = Chem.MolFromSmiles(SMILES)
    if base is None:
        raise ValueError("Input UPA SMILES failed to parse")
    base_centers = Chem.FindMolChiralCenters(base, includeUnassigned=True)
    if len(base_centers) != 2 or any(label not in ("R", "S") for _, label in base_centers):
        raise ValueError(f"Unexpected UPA stereochemistry: {base_centers}")

    rows: list[dict] = []
    state_summaries = []
    sdf_path = OUT / "UPA_3_modeled_protomers_low_energy_MMFF94s.sdf"
    sdf_temp_dir = tempfile.TemporaryDirectory(prefix="UPAIBD_")
    sdf_temp_path = Path(sdf_temp_dir.name) / "UPA_3_modeled_protomers_low_energy_MMFF94s.sdf"
    sdf = Chem.SDWriter(str(sdf_temp_path))
    try:
        for state_number, (state_name, n_index) in enumerate(STATES):
            micro = protonate_at(base, n_index)
            micro_h = Chem.AddHs(micro)
            params = AllChem.ETKDGv3()
            params.randomSeed = int(seed + state_number * 997)
            params.numThreads = 1
            params.pruneRmsThresh = 0.35
            conformer_ids = list(AllChem.EmbedMultipleConfs(micro_h, numConfs=n_confs, params=params))
            if not conformer_ids:
                raise RuntimeError(f"ETKDG failed for {state_name}")
            minimization = AllChem.MMFFOptimizeMoleculeConfs(
                micro_h, numThreads=1, mmffVariant="MMFF94s", maxIters=1000
            )
            energies = [(float(energy), int(cid), int(status)) for cid, (status, energy)
                        in zip(conformer_ids, minimization)]
            energies.sort()
            e_min = energies[0][0]
            selected = [(e, cid, status) for e, cid, status in energies if e - e_min <= energy_window]
            if not selected:
                raise RuntimeError(f"No conformer retained for {state_name}")
            props = {
                "canonical_isomeric_smiles": Chem.MolToSmiles(micro, isomericSmiles=True),
                "formal_charge": Chem.GetFormalCharge(micro),
                "formula": rdMolDescriptors.CalcMolFormula(micro),
                "molecular_weight_g_mol": round(Descriptors.MolWt(micro), 5),
                "tpsa_A2": round(rdMolDescriptors.CalcTPSA(micro), 4),
                "hbd": int(Lipinski.NumHDonors(micro)),
                "hba": int(Lipinski.NumHAcceptors(micro)),
                "rdkit_clogp": round(Crippen.MolLogP(micro), 4),
                "stereocenters": [
                    (idx, label) for idx, label in Chem.FindMolChiralCenters(micro, includeUnassigned=True)
                    if idx in {i for i, _ in base_centers}
                ],
            }
            state_dims = []
            for energy, cid, status in energies:
                axes, radius_gyration, longest = _dimensions(micro_h, cid)
                delta_e = energy - e_min
                row = {
                    "microstate": state_name,
                    "protonated_n_atom_index_zero_based": "" if n_index is None else n_index,
                    "conformer_id_within_state": cid,
                    "mmff94s_energy_kcal_mol_within_state": round(energy, 6),
                    "delta_energy_kcal_mol_within_state": round(delta_e, 6),
                    "minimization_converged": status == 0,
                    "vdw_bbox_axes_A": ";".join(f"{x:.4f}" for x in axes),
                    "vdw_bbox_longest_axis_A": longest,
                    "radius_of_gyration_A": radius_gyration,
                }
                rows.append(row)
                if delta_e <= energy_window:
                    state_dims.append(row)
            # Save up to five low-energy conformers per state for downstream
            # molecular inspection; each gets the state and relative energy.
            for energy, cid, status in selected[:5]:
                copy = Chem.Mol(micro_h)
                copy.SetProp("microstate", state_name)
                copy.SetProp("microstate_N_index_zero_based", "" if n_index is None else str(n_index))
                copy.SetProp("MMFF94s_energy_kcal_mol_within_state", f"{energy:.6f}")
                copy.SetProp("delta_energy_kcal_mol_within_state", f"{energy - e_min:.6f}")
                copy.SetProp("minimization_converged", str(status == 0))
                sdf.write(copy, confId=cid)
            longest_values = [float(x["vdw_bbox_longest_axis_A"]) for x in state_dims]
            state_summaries.append({
                "microstate": state_name,
                "protonated_n_atom_index_zero_based": n_index,
                "canonical_isomeric_smiles": props["canonical_isomeric_smiles"],
                "formal_charge": props["formal_charge"],
                "formula": props["formula"],
                "molecular_weight_g_mol": props["molecular_weight_g_mol"],
                "tpsa_A2": props["tpsa_A2"],
                "hbd": props["hbd"], "hba": props["hba"], "rdkit_clogp": props["rdkit_clogp"],
                "stereocenters": props["stereocenters"],
                "requested_conformers": n_confs,
                "embedded_conformers": len(conformer_ids),
                "minimization_converged_count": sum(status == 0 for _, _, status in energies),
                "retained_within_energy_window_count": len(selected),
                "energy_window_kcal_mol_within_state": energy_window,
                "lowest_gas_phase_MMFF94s_energy_kcal_mol": round(e_min, 6),
                "vdw_bbox_longest_axis_A_min_median_max_within_window": [
                    round(min(longest_values), 4), round(float(np.median(longest_values)), 4), round(max(longest_values), 4)
                ],
                "energy_comparison_scope": "within this protomer only; absolute energies are not compared across protonation states",
            })
    finally:
        sdf.close()
    shutil.copy2(sdf_temp_path, sdf_path)
    sdf_temp_dir.cleanup()

    csv_path = OUT / "UPA_3_modeled_protomers_conformer_results.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    result = {
        "input_smiles": SMILES,
        "input_structure_source": "Retained project input from PubChem CID 58557659 record; the exact SMILES is copied from the existing descriptor script.",
        "software": {"rdkit": rdBase.rdkitVersion, "numpy": np.__version__},
        "method": {
            "embedding": "ETKDGv3, one thread per state, deterministic state-specific seeds",
            "optimization": "MMFF94s, gas phase, up to 1000 iterations",
            "requested_conformers_per_state": n_confs,
            "within_state_energy_window_kcal_mol": energy_window,
            "random_seed_base": seed,
            "protonation_microstates": [
                {"name": name, "atom_index_zero_based": idx,
                 "site_assignment": "candidate two-coordinate aromatic basic N site; atom index identifies the modeled site, not a measured dominant protomer"}
                for name, idx in STATES
            ],
        },
        "state_results": state_summaries,
        "idealized_macroscopic_speciation_scenarios": {
            "assumed_pKa": pka,
            "pH_values": _speciation(pka, [1.2, 5.5, 6.8, 7.4]),
            "limitations": "Illustrative one-pKa Henderson-Hasselbalch fractions only; do not resolve which N atom is protonated, activity corrections, solid-state effects, or intestinal microenvironment.",
        },
        "outputs": {
            "csv": str(csv_path.resolve()),
            "sdf": str(sdf_path.resolve()),
            "json": str((OUT / "UPA_advanced_conformer_results.json").resolve()),
        },
        "limitations": [
            "Conformers are isolated-molecule minima and omit solvent, counterions, MOF flexibility, and host-guest interactions.",
            "MMFF94s energy differences are meaningful only within the same modeled protonation state.",
            "Principal-axis van der Waals bounding boxes are geometric descriptors, not kinetic diameters or proof of pore entry.",
            "Only single-proton additions at three candidate heteroaromatic N atoms are enumerated; tautomers and conformationally coupled protonation states are not exhaustive.",
        ],
    }
    json_path = OUT / "UPA_advanced_conformer_results.json"
    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-confs", type=int, default=100)
    parser.add_argument("--energy-window", type=float, default=10.0)
    parser.add_argument("--seed", type=int, default=20261023)
    parser.add_argument("--pka", type=float, default=4.7)
    args = parser.parse_args()
    if args.n_confs < 1 or args.energy_window < 0:
        parser.error("--n-confs must be positive and --energy-window nonnegative")
    run(args.n_confs, args.energy_window, args.seed, args.pka)


if __name__ == "__main__":
    main()
