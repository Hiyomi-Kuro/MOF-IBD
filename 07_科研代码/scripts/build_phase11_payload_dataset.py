#!/usr/bin/env python3
"""Build the Phase 11 candidate-payload molecular library.

For each candidate this script writes:
  * a 2D SDF record (neutral parent as retrieved),
  * MMFF94s-optimised ETKDGv3 conformers for each modelled microstate,
  * a conformer/dimension CSV and a descriptor CSV.

All geometry is isolated-molecule geometry. Directional extents are van der
Waals envelope widths, not kinetic diameters and not pore-entry predictions.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from collections import defaultdict
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path[:0] = [str(LOCAL), str(ROOT / "07_科研代码" / "src")]

import numpy as np
from rdkit import Chem, rdBase
from rdkit.Chem import AllChem, Descriptors, Lipinski, QED, rdMolDescriptors

# id -> curated identity and modelled microstates.
# SMILES for charged states are explicit so that the charge site is auditable.
PAYLOADS = {
    "mesalamine": {
        "name_en": "Mesalamine (5-aminosalicylic acid)",
        "name_zh": "美沙拉秦（5-氨基水杨酸）",
        "category": "approved_small_molecule",
        "pubchem_name": "mesalamine",
        "smiles_neutral": "Nc1ccc(O)c(C(=O)O)c1",
        "states": {
            "neutral_acid": "Nc1ccc(O)c(C(=O)O)c1",
            "carboxylate_anion": "Nc1ccc(O)c(C(=O)[O-])c1",
        },
    },
    "budesonide": {
        "name_en": "Budesonide",
        "name_zh": "布地奈德",
        "category": "approved_small_molecule",
        "pubchem_name": "budesonide",
        "smiles_neutral": None,  # taken from PubChem
        "states": {"neutral": None},
    },
    "upadacitinib": {
        "name_en": "Upadacitinib",
        "name_zh": "乌帕替尼",
        "category": "project_baseline_approved_small_molecule",
        "pubchem_name": "upadacitinib",
        "smiles_neutral": "CC[C@@H]1CN(C(=O)NCC(F)(F)F)C[C@@H]1c1cnc2cnc3[nH]ccc3n12",
        "states": {},
        "skip_conformer_generation": "UPA reuses the retained V8/V10 ETKDGv3/MMFF94s SDF and JSON; regenerating it here would create an incompatible duplicate.",
    },
    "tofacitinib": {
        "name_en": "Tofacitinib",
        "name_zh": "托法替布",
        "category": "approved_small_molecule",
        "pubchem_name": "tofacitinib",
        "smiles_neutral": None,
        "states": {"neutral": None},
    },
    "ozanimod": {
        "name_en": "Ozanimod",
        "name_zh": "奥扎尼莫德",
        "category": "approved_small_molecule",
        "pubchem_name": "ozanimod",
        "smiles_neutral": None,
        "states": {"neutral": None},
    },
    "etrasimod": {
        "name_en": "Etrasimod",
        "name_zh": "依曲莫德",
        "category": "approved_small_molecule",
        "pubchem_name": "etrasimod",
        "smiles_neutral": None,
        "states": {"neutral": None},
    },
    "curcumin": {
        "name_en": "Curcumin",
        "name_zh": "姜黄素",
        "category": "natural_pure_molecule",
        "pubchem_name": "curcumin",
        "smiles_neutral": None,
        "states": {"neutral": None},
    },
    "berberine": {
        "name_en": "Berberine",
        "name_zh": "小檗碱",
        "category": "natural_pure_molecule",
        "pubchem_name": "berberine",
        "smiles_neutral": None,
        "states": {"quaternary_cation": None},
    },
    "quercetin": {
        "name_en": "Quercetin",
        "name_zh": "槲皮素",
        "category": "natural_pure_molecule",
        "pubchem_name": "quercetin",
        "smiles_neutral": None,
        "states": {
            "neutral": None,
            "7_phenolate_anion": "O=c1c(O)c(-c2ccc(O)c(O)c2)oc2cc([O-])cc(O)c12",
        },
    },
    "resveratrol": {
        "name_en": "Resveratrol",
        "name_zh": "白藜芦醇",
        "category": "natural_pure_molecule",
        "pubchem_name": "resveratrol",
        "smiles_neutral": None,
        "states": {"neutral": None},
    },
    "egcg": {
        "name_en": "Epigallocatechin-3-gallate (EGCG)",
        "name_zh": "表没食子儿茶素没食子酸酯",
        "category": "natural_pure_molecule",
        "pubchem_name": "epigallocatechin gallate",
        "smiles_neutral": None,
        "states": {"neutral": None},
    },
    "sulforaphane": {
        "name_en": "Sulforaphane",
        "name_zh": "萝卜硫素",
        "category": "natural_pure_molecule",
        "pubchem_name": "sulforaphane",
        "smiles_neutral": None,
        "states": {"neutral": None},
    },
    "urolithin_a": {
        "name_en": "Urolithin A",
        "name_zh": "尿石素A",
        "category": "natural_pure_molecule",
        "pubchem_name": "urolithin A",
        "smiles_neutral": None,
        "states": {"neutral": None},
    },
}

# States used for the MOF-808 geometry screen (others are descriptor-only).
GEOMETRY_STATES = {
    "mesalamine": ("neutral_acid", "carboxylate_anion"),
    "budesonide": ("neutral",),
    "curcumin": ("neutral",),
    "berberine": ("quaternary_cation",),
    "quercetin": ("neutral", "7_phenolate_anion"),
    "resveratrol": ("neutral",),
}

VDW_RADII = {"H": 1.20, "C": 1.70, "N": 1.55, "O": 1.52, "F": 1.47, "S": 1.80, "Cl": 1.75}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fibonacci_sphere(n: int) -> np.ndarray:
    points = []
    golden = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(n):
        z = 1.0 - 2.0 * (i + 0.5) / n
        r = math.sqrt(max(0.0, 1.0 - z * z))
        theta = golden * i
        points.append((r * math.cos(theta), r * math.sin(theta), z))
    return np.asarray(points, dtype=float)


DIRECTIONS = fibonacci_sphere(2000)


def directional_extents(xyz: np.ndarray, radii: np.ndarray) -> dict:
    """vdW envelope widths along many directions.

    max_extent = largest directional width; min_extent = smallest directional
    width; cross_section_min = smallest width perpendicular to the max axis.
    """
    projections = xyz @ DIRECTIONS.T  # (atoms, directions)
    upper = projections + radii[:, None]
    lower = projections - radii[:, None]
    widths = upper.max(axis=0) - lower.min(axis=0)
    max_index = int(np.argmax(widths))
    axis = DIRECTIONS[max_index]
    perpendicular = np.abs(DIRECTIONS @ axis) < 0.10
    return {
        "max_directional_extent_A": float(widths[max_index]),
        "min_directional_extent_A": float(widths.min()),
        "cross_section_min_perpendicular_to_max_A": float(widths[perpendicular].min()),
        "n_directions": int(len(DIRECTIONS)),
        "radius_gyration_A": float(np.sqrt(np.mean(np.sum(xyz ** 2, axis=1)))),
    }


def load_pubchem(rawdir: Path, name: str) -> dict:
    path = rawdir / f"pubchem_properties_{name.replace(' ', '_')}.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload["PropertyTable"]["Properties"][0]


def load_cas(rawdir: Path, cid: int) -> list[str]:
    path = rawdir / f"pubchem_synonyms_{cid}.json"
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    synonyms = payload.get("InformationList", {}).get("Information", [{}])[0].get("Synonym", [])
    import re
    pattern = re.compile(r"^\d{2,7}-\d{2}-\d$")
    return [item for item in synonyms if pattern.match(item)]


def make_state_smiles(payload: dict, state: str, pubchem: dict) -> str:
    smiles = payload["states"][state]
    if smiles:
        return smiles
    if state == "neutral" or state == "quaternary_cation":
        return pubchem["SMILES"] if "SMILES" in pubchem else pubchem["ConnectivitySMILES"]
    raise ValueError(f"no explicit SMILES for {payload['name_en']} / {state}")


def generate_conformers(smiles: str, n_conformers: int, seed: int, energy_window: float):
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"RDKit could not parse SMILES: {smiles}")
    mol = Chem.AddHs(mol)
    params = AllChem.ETKDGv3()
    params.randomSeed = seed
    params.numThreads = 1
    params.pruneRmsThresh = -1.0
    conformer_ids = list(AllChem.EmbedMultipleConfs(mol, numConfs=n_conformers, params=params))
    if not conformer_ids:
        raise ValueError("no conformers embedded")
    results = AllChem.MMFFOptimizeMoleculeConfs(mol, mmffVariant="MMFF94s", maxIters=1000, numThreads=1)
    energies = [energy for _, energy in results]
    flags = [flag for flag, _ in results]
    minimum = min(energies)
    keep = [i for i, energy in enumerate(energies) if (energy - minimum) <= energy_window]
    keep.sort(key=lambda i: energies[i])
    return mol, conformer_ids, energies, flags, minimum, keep


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", type=Path, default=ROOT / "03_UPA分子研究" / "候选活性小分子库")
    parser.add_argument("--rawdir", type=Path, required=True)
    parser.add_argument("--n-conformers", type=int, default=60)
    parser.add_argument("--energy-window", type=float, default=10.0)
    parser.add_argument("--seed", type=int, default=20261124)
    parser.add_argument("--keep-per-state", type=int, default=5)
    args = parser.parse_args()
    outdir = args.outdir.resolve()
    (outdir / "SDF").mkdir(parents=True, exist_ok=True)
    (outdir / "构象与微观态").mkdir(parents=True, exist_ok=True)

    identity_rows: list[dict] = []
    descriptor_rows: list[dict] = []
    conformer_rows: list[dict] = []
    dimension_rows: list[dict] = []

    for index, (payload_id, payload) in enumerate(PAYLOADS.items()):
        pubchem = load_pubchem(args.rawdir, payload["pubchem_name"])
        cid = int(pubchem["CID"])
        cas = load_cas(args.rawdir, cid)
        parent_smiles = payload["smiles_neutral"] or pubchem["SMILES"]
        parent = Chem.MolFromSmiles(parent_smiles)
        if parent is None:
            raise ValueError(f"bad parent SMILES for {payload_id}: {parent_smiles}")
        formula = rdMolDescriptors.CalcMolFormula(parent)
        identity_rows.append({
            "payload_id": payload_id,
            "name_en": payload["name_en"],
            "name_zh": payload["name_zh"],
            "category": payload["category"],
            "pubchem_cid": cid,
            "cas_from_pubchem_synonyms": ";".join(cas) if cas else "NOT_FOUND_IN_SYNONYM_LIST",
            "molecular_formula": formula,
            "isomeric_smiles": Chem.MolToSmiles(parent, isomericSmiles=True),
            "canonical_smiles": Chem.MolToSmiles(parent, isomericSmiles=False),
            "inchi_key": pubchem.get("InChIKey"),
            "iupac_name": pubchem.get("IUPACName"),
            "formal_charge_parent": sum(atom.GetFormalCharge() for atom in parent.GetAtoms()),
            "pubchem_source_url": f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}",
            "identity_note": "Parent structure only; salt/hydrate form must be taken from the product label or CoA, not inferred from this SMILES.",
        })

        descriptor_rows.append({
            "payload_id": payload_id,
            "pubchem_molecular_weight": pubchem.get("MolecularWeight"),
            "pubchem_exact_mass": pubchem.get("ExactMass"),
            "pubchem_xlogp3": pubchem.get("XLogP"),
            "pubchem_tpsa": pubchem.get("TPSA"),
            "pubchem_hbd": pubchem.get("HBondDonorCount"),
            "pubchem_hba": pubchem.get("HBondAcceptorCount"),
            "pubchem_rotatable_bonds": pubchem.get("RotatableBondCount"),
            "pubchem_heavy_atoms": pubchem.get("HeavyAtomCount"),
            "rdkit_molwt": round(Descriptors.MolWt(parent), 4),
            "rdkit_exact_molwt": round(Descriptors.ExactMolWt(parent), 6),
            "rdkit_clogp": round(Descriptors.MolLogP(parent), 4),
            "rdkit_tpsa": round(Descriptors.TPSA(parent), 4),
            "rdkit_hbd_lipinski": Lipinski.NumHDonors(parent),
            "rdkit_hba_lipinski": Lipinski.NumHAcceptors(parent),
            "rdkit_rotatable_bonds": Lipinski.NumRotatableBonds(parent),
            "rdkit_ring_count": rdMolDescriptors.CalcNumRings(parent),
            "rdkit_aromatic_rings": rdMolDescriptors.CalcNumAromaticRings(parent),
            "rdkit_fraction_csp3": round(rdMolDescriptors.CalcFractionCSP3(parent), 4),
            "rdkit_qed": round(QED.qed(parent), 4),
            "rdkit_formal_charge": sum(atom.GetFormalCharge() for atom in parent.GetAtoms()),
            "descriptor_note": "PubChem XLogP3/TPSA/HBD/HBA and RDKit Lipinski counts use different definitions; both are retained.",
        })

        # 2D parent record.
        two_d = Chem.Mol(parent)
        AllChem.Compute2DCoords(two_d)
        two_d.SetProp("_Name", f"{payload_id}_parent_2D")
        two_d.SetProp("payload_id", payload_id)
        two_d.SetProp("identity_source", f"PubChem CID {cid}")
        (outdir / "SDF" / f"{payload_id}_parent_2D.sdf").write_text(
            Chem.MolToMolBlock(two_d) + "$$$$\n", encoding="utf-8"
        )

        if not payload["states"]:
            identity_rows[-1]["retained_conformer_source"] = (
                "03_UPA分子研究/高级构象分析/UPA_3_modeled_protomers_low_energy_MMFF94s.sdf"
            )
            continue

        for state_index, (state, _) in enumerate(payload["states"].items()):
            smiles = make_state_smiles(payload, state, pubchem)
            seed = args.seed + 1000 * index + state_index
            mol, conf_ids, energies, flags, minimum, keep = generate_conformers(
                smiles, args.n_conformers, seed, args.energy_window
            )
            keep = keep[: args.keep_per_state]
            if not keep:
                raise ValueError(f"no conformer within window for {payload_id}/{state}")
            state_charge = sum(atom.GetFormalCharge() for atom in mol.GetAtoms())
            state_formula = rdMolDescriptors.CalcMolFormula(mol)
            sdf_path = outdir / "SDF" / f"{payload_id}_{state}_conformers.sdf"
            with sdf_path.open("w", encoding="utf-8") as stream:
                for rank, conf_index in enumerate(keep):
                    record = Chem.Mol(mol)
                    record.RemoveAllConformers()
                    record.AddConformer(mol.GetConformer(conf_ids[conf_index]), assignId=True)
                    record.SetProp("_Name", f"{payload_id}_{state}_rank{rank}")
                    record.SetProp("payload_id", payload_id)
                    record.SetProp("microstate", state)
                    record.SetProp("formal_charge", str(state_charge))
                    record.SetProp("formula", state_formula)
                    record.SetProp("seed", str(seed))
                    record.SetProp("mmff94s_energy_kcal_mol", f"{energies[conf_index]:.6f}")
                    record.SetProp("delta_energy_kcal_mol_within_state", f"{energies[conf_index] - minimum:.6f}")
                    record.SetProp("minimization_converged", str(flags[conf_index] == 0))
                    record.SetProp("geometry_status", "ISOLATED_MOLECULE_MMFF94S_MINIMUM")
                    block = Chem.MolToMolBlock(record)
                    for key in (
                        "payload_id", "microstate", "formal_charge", "formula", "seed",
                        "mmff94s_energy_kcal_mol", "delta_energy_kcal_mol_within_state",
                        "minimization_converged", "geometry_status",
                    ):
                        block += f">  <{key}>\n{record.GetProp(key)}\n\n"
                    stream.write(block + "$$$$\n")

            for rank, conf_index in enumerate(keep):
                xyz = np.asarray(mol.GetConformer(conf_ids[conf_index]).GetPositions(), dtype=float)
                xyz -= xyz.mean(axis=0)
                symbols = [atom.GetSymbol() for atom in mol.GetAtoms()]
                unknown = sorted(set(symbols) - VDW_RADII.keys())
                if unknown:
                    raise ValueError(f"missing vdW radii: {unknown}")
                radii = np.asarray([VDW_RADII[s] for s in symbols], dtype=float)
                dims = directional_extents(xyz, radii)
                row = {
                    "payload_id": payload_id, "microstate": state, "conformer_rank": rank,
                    "formal_charge": state_charge, "formula": state_formula, "atom_count": mol.GetNumAtoms(),
                    "mmff94s_energy_kcal_mol": round(energies[conf_index], 6),
                    "delta_energy_kcal_mol_within_state": round(energies[conf_index] - minimum, 6),
                    "minimization_converged": flags[conf_index] == 0,
                    **{key: round(value, 4) for key, value in dims.items()},
                }
                conformer_rows.append(row)
                for key in ("max_directional_extent_A", "min_directional_extent_A",
                            "cross_section_min_perpendicular_to_max_A", "radius_gyration_A"):
                    dimension_rows.append({
                        "payload_id": payload_id, "microstate": state, "conformer_rank": rank,
                        "descriptor": key, "value_A": round(dims[key], 4),
                        "definition": {
                            "max_directional_extent_A": "largest vdW-envelope width over 2000 sphere directions",
                            "min_directional_extent_A": "smallest vdW-envelope width over 2000 sphere directions",
                            "cross_section_min_perpendicular_to_max_A": "smallest width among directions within 84 deg of the max-extent axis",
                            "radius_gyration_A": "unweighted atom-position radius of gyration",
                        }[key],
                    })

    def write_csv(path: Path, rows: list[dict]) -> None:
        fieldnames: list[str] = []
        for row in rows:
            for key in row:
                if key not in fieldnames:
                    fieldnames.append(key)
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    write_csv(outdir / "化学身份.csv", identity_rows)
    write_csv(outdir / "分子描述符.csv", descriptor_rows)
    write_csv(outdir / "构象与微观态" / "候选分子构象与方向尺寸.csv", conformer_rows)
    write_csv(outdir / "构象与微观态" / "候选分子方向尺寸长表.csv", dimension_rows)

    summary = {
        "schema_version": "1.0",
        "rdkit_version": rdBase.rdkitVersion,
        "embedding": "ETKDGv3, one thread, fixed per-state seed",
        "optimization": "MMFF94s, gas phase, max 1000 iterations",
        "requested_conformers_per_state": args.n_conformers,
        "energy_window_kcal_mol": args.energy_window,
        "retained_per_state": args.keep_per_state,
        "seed_base": args.seed,
        "vdw_radii_A": VDW_RADII,
        "direction_count": int(len(DIRECTIONS)),
        "geometry_states_for_mof_screen": GEOMETRY_STATES,
        "note": "Isolated-molecule geometry only; directional extents are not kinetic diameters, pore-entry predictions, or loading estimates.",
    }
    (outdir / "构象与微观态" / "候选分子库生成参数.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"status": "PAYLOAD_LIBRARY_COMPLETE", "payloads": len(identity_rows),
                      "states": len(conformer_rows), "outdir": str(outdir)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
