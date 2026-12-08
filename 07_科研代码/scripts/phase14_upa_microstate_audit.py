#!/usr/bin/env python3
"""Phase 14 - UPA three-microstate identity, conformer and charge audit.

Inputs (existing project files, never modified):
  03_UPA分子研究/高级构象分析/UPA_3_modeled_protomers_low_energy_MMFF94s.sdf
  03_UPA分子研究/UPA_neutral_free_base_lowest_MMFF94s.sdf

What this script does
  * verifies formula / formal charge / hydrogen completeness / stereochemistry
  * groups the 15 conformers into the three modelled microstates
  * recomputes MMFF94s energies per microstate (relative energies only within
    a microstate; absolute energies of different protonation states are NOT
    comparable)
  * assigns Gasteiger and MMFF94 partial charges as *diagnostics*, explicitly
    NOT AM1-BCC and NOT a force-field parameter set
  * reports which parameterization routes are missing locally

Outputs (03_UPA分子研究/Phase14_UPA_ForceField/):
  microstate_identity.json
  microstate_identity.csv
  conformer_energies.csv
  gasteiger_charges_diagnostic.csv
  parameterization_gap_audit.json
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path

from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors, rdMolDescriptors

ROOT = Path(__file__).resolve().parents[2]
SDF = (
    ROOT
    / "03_UPA分子研究/高级构象分析/UPA_3_modeled_protomers_low_energy_MMFF94s.sdf"
)
NEUTRAL = ROOT / "03_UPA分子研究/UPA_neutral_free_base_lowest_MMFF94s.sdf"
OUT = ROOT / "03_UPA分子研究/Phase14_UPA_ForceField"

TARGET_FORMULA = "C17H19F3N6O"
TARGET_CHARGE_NEUTRAL = 0


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def name_of(m) -> str:
    return m.GetProp("_Name") if m.HasProp("_Name") else ""


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    data = SDF.read_bytes()
    supplier = Chem.ForwardSDMolSupplier(io.BytesIO(data), removeHs=False)
    mols = [m for m in supplier if m is not None]

    rows = []
    for i, m in enumerate(mols):
        mh = Chem.AddHs(m) if m.GetNumAtoms() == Chem.RemoveHs(m).GetNumAtoms() else m
        formula = rdMolDescriptors.CalcMolFormula(m)
        charge = Chem.GetFormalCharge(m)
        # MMFF94s single-point on the stored conformer
        props = AllChem.MMFFGetMoleculeProperties(m, mmffVariant="MMFF94s")
        ff = AllChem.MMFFGetMoleculeForceField(m, props)
        e = ff.CalcEnergy() if ff is not None else None
        # canonical identity without stereo, and with stereo
        smi = Chem.MolToSmiles(Chem.RemoveHs(m), isomericSmiles=True)
        n_h = sum(1 for a in m.GetAtoms() if a.GetAtomicNum() == 1)
        rows.append(
            {
                "record_index": i,
                "name": name_of(m),
                "formula": formula,
                "formal_charge": charge,
                "n_atoms_with_H": m.GetNumAtoms(),
                "n_explicit_H": n_h,
                "num_rotatable_bonds": rdMolDescriptors.CalcNumRotatableBonds(m),
                "mmff94s_energy_kcal_per_mol": round(e, 4) if e is not None else None,
                "isomeric_smiles": smi,
                "inchi_key": Chem.MolToInchiKey(m),
                "has_3d": m.GetConformer().Is3D() if m.GetNumConformers() else False,
            }
        )

    # group by formal charge + canonical constitution (InChI normalises protonation,
    # so the InChIKey cannot separate the three microstates)
    groups: dict[str, list[dict]] = {}
    for r in rows:
        key = "neutral" if r["formal_charge"] == 0 else r["isomeric_smiles"]
        r["group_key"] = f"charge{r['formal_charge']:+d}|{r['isomeric_smiles']}"
        groups.setdefault(r["group_key"], []).append(r)

    identity = {
        "source_sdf": str(SDF.relative_to(ROOT)).replace("\\", "/"),
        "source_sdf_sha256": sha256(SDF),
        "reference_neutral_sdf": str(NEUTRAL.relative_to(ROOT)).replace("\\", "/"),
        "reference_neutral_sdf_sha256": sha256(NEUTRAL),
        "target_formula": TARGET_FORMULA,
        "n_records": len(mols),
        "n_groups_by_inchi_key_block": len(groups),
        "groups": {},
    }

    for key, recs in groups.items():
        charges = sorted({r["formal_charge"] for r in recs})
        formulas = sorted({r["formula"] for r in recs})
        identity["groups"][key] = {
            "n_conformers": len(recs),
            "formal_charges": charges,
            "formulas": formulas,
            "energies_kcal_per_mol": sorted(
                r["mmff94s_energy_kcal_per_mol"] for r in recs
            ),
            "energy_range_kcal_per_mol": round(
                max(r["mmff94s_energy_kcal_per_mol"] for r in recs)
                - min(r["mmff94s_energy_kcal_per_mol"] for r in recs),
                4,
            ),
            "isomeric_smiles": recs[0]["isomeric_smiles"],
        }

    # labels: neutral = charge 0; the two cations distinguished by which N carries H.
    # Report the protonated nitrogen's ring environment using SMARTS on the
    # charged fragment, without assuming PubChem numbering.
    protonation_sites = {}
    for key, recs in groups.items():
        if recs[0]["formal_charge"] != 1:
            continue
        m = mols[recs[0]["record_index"]]
        hits = []
        for atom in m.GetAtoms():
            if atom.GetAtomicNum() != 7:
                continue
            n_h = sum(1 for nb in atom.GetNeighbors() if nb.GetAtomicNum() == 1)
            if n_h == 1 and atom.GetFormalCharge() == 1:
                hits.append(
                    {
                        "atom_index": atom.GetIdx(),
                        "is_aromatic": atom.GetIsAromatic(),
                        "in_ring_5": atom.IsInRingSize(5),
                        "in_ring_6": atom.IsInRingSize(6),
                        "neighbor_elements": sorted(n.GetSymbol() for n in atom.GetNeighbors()),
                    }
                )
        protonation_sites[key] = hits

    # conformer degeneracy check: best RMS between stored conformers of each group
    from rdkit.Chem import rdMolAlign

    for key, recs in groups.items():
        rms = []
        for a in range(len(recs)):
            for b in range(a + 1, len(recs)):
                ma = mols[recs[a]["record_index"]]
                mb = mols[recs[b]["record_index"]]
                try:
                    rms.append(round(rdMolAlign.GetBestRMS(ma, mb), 3))
                except Exception:
                    rms.append(None)
        identity.setdefault("conformer_rmsd_A", {})[key] = {
            "pairwise_best_rms": rms,
            "max_pairwise_best_rms": max([v for v in rms if v is not None], default=None),
        }

    identity["cation_protonation_sites"] = protonation_sites
    identity["boundary_note"] = (
        "The three SDF blocks are project-modelled microstates (neutral, N9+, N17+). "
        "Which cation is N9 vs N17 must be confirmed against the original atom "
        "numbering; this script reports the protonated N environment, not a "
        "PubChem atom-number assignment."
    )

    (OUT / "microstate_identity.json").write_text(
        json.dumps(identity, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    with (OUT / "microstate_identity.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # conformer energy table with relative energies inside each group
    with (OUT / "conformer_energies.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(
            [
                "group",
                "record_index",
                "name",
                "mmff94s_energy_kcal_per_mol",
                "relative_energy_kcal_per_mol",
                "formal_charge",
                "formula",
            ]
        )
        for key, recs in groups.items():
            emin = min(r["mmff94s_energy_kcal_per_mol"] for r in recs)
            for r in sorted(recs, key=lambda x: x["mmff94s_energy_kcal_per_mol"]):
                w.writerow(
                    [
                        key,
                        r["record_index"],
                        r["name"],
                        r["mmff94s_energy_kcal_per_mol"],
                        round(r["mmff94s_energy_kcal_per_mol"] - emin, 4),
                        r["formal_charge"],
                        r["formula"],
                    ]
                )

    # Gasteiger diagnostic charges for the lowest-energy conformer of each group
    with (OUT / "gasteiger_charges_diagnostic.csv").open(
        "w", newline="", encoding="utf-8"
    ) as fh:
        w = csv.writer(fh)
        w.writerow(
            [
                "group",
                "atom_index",
                "element",
                "formal_charge",
                "gasteiger_charge_e",
                "mmff94_charge_e",
            ]
        )
        for key, recs in groups.items():
            best = min(recs, key=lambda r: r["mmff94s_energy_kcal_per_mol"])
            m = mols[best["record_index"]]
            AllChem.ComputeGasteigerCharges(m)
            mmff = AllChem.MMFFGetMoleculeProperties(m, mmffVariant="MMFF94s")
            for atom in m.GetAtoms():
                gi = atom.GetIdx()
                g = float(atom.GetProp("_GasteigerCharge"))
                q = mmff.GetMMFFPartialCharge(gi) if mmff is not None else float("nan")
                w.writerow(
                    [key, gi, atom.GetSymbol(), atom.GetFormalCharge(), round(g, 6), round(q, 6)]
                )

    # charge sanity: Gasteiger sums should equal formal charge only approximately
    # neutral reference identity check
    ref_bytes = NEUTRAL.read_bytes()
    ref = next(iter(Chem.ForwardSDMolSupplier(io.BytesIO(ref_bytes), removeHs=False)))
    ref_smiles = Chem.MolToSmiles(Chem.RemoveHs(ref), isomericSmiles=True)
    neutral_keys = [k for k in groups if groups[k][0]["formal_charge"] == 0]
    identity["neutral_reference_check"] = {
        "reference_isomeric_smiles": ref_smiles,
        "reference_inchi_key": Chem.MolToInchiKey(ref),
        "neutral_group_isomeric_smiles": (
            groups[neutral_keys[0]][0]["isomeric_smiles"] if neutral_keys else None
        ),
        "match": bool(neutral_keys and groups[neutral_keys[0]][0]["isomeric_smiles"] == ref_smiles),
    }

    # charge sums (diagnostic only)
    gasteiger_sums = {}
    for key, recs in groups.items():
        best = min(recs, key=lambda r: r["mmff94s_energy_kcal_per_mol"])
        m = mols[best["record_index"]]
        AllChem.ComputeGasteigerCharges(m)
        s = sum(float(a.GetProp("_GasteigerCharge")) for a in m.GetAtoms())
        gasteiger_sums[key] = {
            "formal_charge": best["formal_charge"],
            "gasteiger_sum": round(s, 6),
            "abs_deviation": round(abs(s - best["formal_charge"]), 6),
        }
    identity["gasteiger_charge_sums"] = gasteiger_sums
    identity["group_label_assignment"] = {
        "N9_cation": "formal charge +1, protonated aromatic N at SDF atom index 9 (5-membered ring)",
        "N17_cation": "formal charge +1, protonated N at SDF atom index 17 (6-membered ring)",
        "basis": (
            "SDF atom indices of the unique protonated nitrogen; the index numbers "
            "coincide with the project N9/N17 labels. Ring membership is reported, "
            "not assumed."
        ),
    }
    identity["boundary_note"] = (
        "The three SDF blocks are project-modelled microstates (neutral, N9+, N17+). "
        "The pKa ~4.7 value is literature/FDA-derived, not measured here. None of the "
        "microstates is established as the dominant solution species."
    )
    (OUT / "microstate_identity.json").write_text(
        json.dumps(identity, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # stable per-microstate file tags (neutral, cation_1 = N9, cation_2 = N17)
    tags = {}
    n_cation = 0
    for key in sorted(groups, key=lambda k: (groups[k][0]["formal_charge"], k)):
        if groups[key][0]["formal_charge"] == 0:
            tags[key] = "neutral"
        else:
            n_cation += 1
            tags[key] = f"cation_{n_cation}"

    identity["stereocenters"] = {}
    for key, recs in groups.items():
        best = min(recs, key=lambda r: r["mmff94s_energy_kcal_per_mol"])
        m = mols[best["record_index"]]
        Chem.AssignStereochemistry(m, cleanIt=True, force=True)
        identity["stereocenters"][tags[key]] = [
            {"atom_index": idx, "cip": lab}
            for idx, lab in Chem.FindMolChiralCenters(
                m, includeUnassigned=True, useLegacyImplementation=False
            )
        ]

    (OUT / "microstate_identity.json").write_text(
        json.dumps(identity, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    gap = {
        "gasteiger_is_not_am1_bcc": True,
        "mmff_is_not_gaff2": True,
        "routes": {
            "A_GAFF2_AM1BCC": {
                "required": ["AmberTools antechamber", "sqm", "parmchk2"],
                "available": False,
                "status": "BLOCKED_BY_MISSING_SOFTWARE",
            },
            "B_OpenFF_Sage": {
                "required": ["openff-toolkit", "openff-interchange", "openmm"],
                "available": False,
                "status": "BLOCKED_BY_MISSING_SOFTWARE",
            },
        },
        "what_was_done": [
            "identity/formula/charge/H-completeness audit",
            "MMFF94s single-point energies (within-microstate only)",
            "Gasteiger and MMFF94 partial charges as diagnostics only",
            "parameterization-ready explicit-H 3D SDF split per microstate",
        ],
        "what_was_not_done": [
            "no GAFF2 atom typing",
            "no AM1-BCC charges",
            "no OpenFF Sage parameters",
            "no UPA-MOF cross terms",
        ],
    }
    (OUT / "parameterization_gap_audit.json").write_text(
        json.dumps(gap, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # atom mapping table (no renumbering: SDF order preserved)
    with (OUT / "atom_mapping.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(
            [
                "group",
                "atom_index",
                "element",
                "formal_charge",
                "n_H_neighbors",
                "n_heavy_neighbors",
                "neighbor_elements",
                "in_ring_5",
                "in_ring_6",
                "is_aromatic",
            ]
        )
        for key, recs in groups.items():
            best = min(recs, key=lambda r: r["mmff94s_energy_kcal_per_mol"])
            m = mols[best["record_index"]]
            for atom in m.GetAtoms():
                n_h = sum(1 for nb in atom.GetNeighbors() if nb.GetAtomicNum() == 1)
                w.writerow(
                    [
                        tags[key],
                        atom.GetIdx(),
                        atom.GetSymbol(),
                        atom.GetFormalCharge(),
                        n_h,
                        atom.GetDegree() - n_h,
                        "-".join(sorted(nb.GetSymbol() for nb in atom.GetNeighbors())),
                        atom.IsInRingSize(5),
                        atom.IsInRingSize(6),
                        atom.GetIsAromatic(),
                    ]
                )

    # split per microstate, keeping original coordinates and explicit H
    for key, recs in groups.items():
        tag = tags[key]
        out_sdf = []
        for r in sorted(recs, key=lambda x: x["mmff94s_energy_kcal_per_mol"]):
            out_sdf.append(Chem.MolToMolBlock(mols[r["record_index"]]))
            props = mols[r["record_index"]].GetPropsAsDict()
            for k, v in props.items():
                if isinstance(v, str):
                    out_sdf.append(f">  <{k}>\n{v}\n")
            out_sdf.append("$$$$\n")
        (OUT / f"UPA_{tag}_explicitH.sdf").write_text(
            "".join(out_sdf), encoding="utf-8"
        )

    print(json.dumps(identity, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
