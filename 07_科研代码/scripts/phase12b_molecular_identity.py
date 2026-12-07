#!/usr/bin/env python3
"""Phase 12B B2: molecular identity and microstate verification with RDKit.

Scope
-----
1. Re-verify the 13 Phase 11 candidate parents and their retained modeled-microstate
   conformer SDFs (formula, formal charge, InChIKey). Conformers are NOT regenerated;
   the existing files are read and hashed.
2. Build a PubChem-anchored ellagic acid identity record and enumerate candidate
   neutral / monoanion / dianion protonation microstates. Lactone-ring-opened forms are
   degradation products, not protonation microstates, and are deliberately excluded.
3. Write 3D SDFs for the ellagic acid microstates. MMFF94s energies are recorded only
   as within-microstate minimization diagnostics; they are NOT compared across charge
   states.

Outputs go to `03_UPA分子研究/Phase12B_分子身份与微观态核验/`.

Run from the project root.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path.insert(0, str(LOCAL))

from rdkit import Chem, rdBase
from rdkit.Chem import AllChem, Descriptors, rdMolDescriptors

LIB = ROOT / "03_UPA分子研究" / "候选活性小分子库"
SDF_DIR = LIB / "SDF"
OUTDIR = ROOT / "03_UPA分子研究" / "Phase12B_分子身份与微观态核验"

ELLAGIC_NEUTRAL_SMILES = "C1=C2C3=C(C(=C1O)O)OC(=O)C4=CC(=C(C(=C43)OC2=O)O)O"
ELLAGIC_EXPECTED_INCHIKEY = "AFSDNFLWKVMVRB-UHFFFAOYSA-N"

# PubChem CID 5281855 recorded values (Cactvs / XLogP3-AA definitions).
ELLAGIC_PUBCHEM = {
    "cid": 5281855,
    "molecular_formula": "C14H6O8",
    "molecular_weight": 302.19,
    "xlogp3": 1.1,
    "tpsa": 134,
    "hbd": 4,
    "hba": 8,
    "rotatable_bonds": 0,
}

# Candidate-specific modeling notes carried forward from Phase 11 / Phase 12A.
MODEL_NOTES = {
    "budesonide": "Single acetal epimer modelled; FDA label states a 22R/22S epimer mixture. No ester group exists.",
    "mesalamine": "Neutral acid and carboxylate modeled; carboxylate is a microstate, not a degradation product.",
    "quercetin": "Neutral and 7-phenolate modeled; other phenolate sites are not claimed as experimentally dominant.",
    "berberine": "Permanent quaternary cation; formal charge is not a pH-dependent microstate.",
    "sulforaphane": "SDF assigns a single sulfoxide R configuration; parent SMILES is not stereospecified.",
    "upadacitinib": "Neutral free base, N9+ and N17+ are candidate microstates; no medium population is inferred.",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def mol_identity(mol: Chem.Mol) -> dict:
    return {
        "formula": rdMolDescriptors.CalcMolFormula(mol),
        "formal_charge": sum(atom.GetFormalCharge() for atom in mol.GetAtoms()),
        "inchi_key": Chem.MolToInchiKey(Chem.RemoveHs(mol)),
        "canonical_smiles": Chem.MolToSmiles(Chem.RemoveHs(mol), isomericSmiles=True),
    }


def read_sdf_records(path: Path) -> list[Chem.Mol]:
    from io import BytesIO
    supplier = Chem.ForwardSDMolSupplier(BytesIO(path.read_bytes()), removeHs=False, sanitize=True)
    return [mol for mol in supplier if mol is not None]


def deprotonate(mol: Chem.Mol, oxygen_index: int) -> Chem.Mol:
    editable = Chem.RWMol(mol)
    atom = editable.GetAtomWithIdx(oxygen_index)
    if atom.GetSymbol() != "O" or atom.GetTotalNumHs() < 1:
        raise ValueError(f"atom {oxygen_index} is not a protonated oxygen")
    atom.SetFormalCharge(-1)
    atom.SetNoImplicit(True)
    atom.SetNumExplicitHs(0)
    result = editable.GetMol()
    Chem.SanitizeMol(result)
    return result


def phenolic_oxygens(mol: Chem.Mol) -> list[int]:
    sites = []
    for atom in mol.GetAtoms():
        if atom.GetSymbol() != "O":
            continue
        if atom.GetTotalNumHs() != 1:
            continue
        neighbours = [n.GetSymbol() for n in atom.GetNeighbors()]
        if neighbours == ["C"]:
            carbon = atom.GetNeighbors()[0]
            if carbon.GetIsAromatic():
                sites.append(atom.GetIdx())
    return sites


def dedupe(mols: list[Chem.Mol]) -> list[Chem.Mol]:
    seen: dict[str, Chem.Mol] = {}
    for mol in mols:
        key = Chem.MolToSmiles(Chem.RemoveHs(mol), isomericSmiles=True)
        seen.setdefault(key, mol)
    return list(seen.values())


def generate_3d(mol: Chem.Mol, name: str, properties: dict) -> tuple[Chem.Mol, float | None]:
    work = Chem.AddHs(mol)
    params = AllChem.ETKDGv3()
    params.randomSeed = 20261207
    status = AllChem.EmbedMolecule(work, params)
    energy = None
    if status == 0:
        try:
            result = AllChem.MMFFOptimizeMolecule(work, mmffVariant="MMFF94s", maxIters=1000)
            props = AllChem.MMFFGetMoleculeProperties(work, mmffVariant="MMFF94s")
            forcefield = AllChem.MMFFGetMoleculeForceField(work, props)
            energy = float(forcefield.CalcEnergy())
            properties = {**properties, "mmff94s_minimization_converged": str(result == 0)}
        except Exception as exc:  # noqa: BLE001 - keep the record honest
            properties = {**properties, "mmff94s_error": f"{type(exc).__name__}: {exc}"}
    for key, value in properties.items():
        work.SetProp(key, str(value))
    work.SetProp("_Name", name)
    return work, energy


def main() -> int:
    identity_rows = list(csv.DictReader((LIB / "化学身份.csv").open("r", encoding="utf-8-sig")))
    descriptor_rows = {row["payload_id"]: row for row in
                       csv.DictReader((LIB / "分子描述符.csv").open("r", encoding="utf-8-sig"))}
    outdir = OUTDIR
    outdir.mkdir(parents=True, exist_ok=True)

    verification: list[dict] = []
    microstate_rows: list[dict] = []

    for row in identity_rows:
        payload_id = row["payload_id"]
        parent_path = SDF_DIR / f"{payload_id}_parent_2D.sdf"
        entry = {
            "payload_id": payload_id,
            "name_en": row["name_en"],
            "pubchem_cid": row["pubchem_cid"],
            "stored_inchi_key": row["inchi_key"],
            "stored_formula": row["molecular_formula"],
            "stored_charge": row["formal_charge_parent"],
            "parent_sdf": parent_path.relative_to(ROOT).as_posix() if parent_path.is_file() else "",
            "parent_sdf_sha256": sha256(parent_path) if parent_path.is_file() else "",
            "rdkit_inchi_key": "",
            "rdkit_formula": "",
            "rdkit_charge": "",
            "identity_status": "PARENT_SDF_MISSING",
            "modeling_note": MODEL_NOTES.get(payload_id, ""),
        }
        if parent_path.is_file():
            mols = read_sdf_records(parent_path)
            if mols:
                ident = mol_identity(mols[0])
                entry.update({
                    "rdkit_inchi_key": ident["inchi_key"],
                    "rdkit_formula": ident["formula"],
                    "rdkit_charge": ident["formal_charge"],
                })
                ok = (ident["inchi_key"] == row["inchi_key"]
                      and ident["formula"] == row["molecular_formula"]
                      and str(ident["formal_charge"]) == str(row["formal_charge_parent"]))
                entry["identity_status"] = "IDENTITY_MATCH" if ok else "IDENTITY_MISMATCH"
        verification.append(entry)

        conformer_files = sorted(SDF_DIR.glob(f"{payload_id}_*_conformers.sdf"))
        for path in conformer_files:
            mols = read_sdf_records(path)
            if not mols:
                microstate_rows.append({"payload_id": payload_id, "sdf": path.name, "records": 0,
                                        "status": "NO_READABLE_RECORD", "regenerated_this_phase": "NO"})
                continue
            ident = mol_identity(mols[0])
            microstate = path.stem.replace(f"{payload_id}_", "").replace("_conformers", "")
            microstate_rows.append({
                "payload_id": payload_id,
                "microstate": microstate,
                "sdf": path.relative_to(ROOT).as_posix(),
                "sdf_sha256": sha256(path),
                "records": len(mols),
                "formula": ident["formula"],
                "formal_charge": ident["formal_charge"],
                "inchi_key": ident["inchi_key"],
                "status": "RETAINED_NOT_REGENERATED",
                "regenerated_this_phase": "NO",
            })

    # UPA retained conformer SDF (3 states, 5 records each).
    upa_sdf = ROOT / "03_UPA分子研究" / "高级构象分析" / "UPA_3_modeled_protomers_low_energy_MMFF94s.sdf"
    upa_groups: dict[str, list[Chem.Mol]] = {}
    for mol in read_sdf_records(upa_sdf):
        state = mol.GetProp("microstate") if mol.HasProp("microstate") else "UNKNOWN"
        upa_groups.setdefault(state, []).append(mol)
    for state, mols in sorted(upa_groups.items()):
        ident = mol_identity(mols[0])
        microstate_rows.append({
            "payload_id": "upadacitinib",
            "microstate": state,
            "sdf": upa_sdf.relative_to(ROOT).as_posix(),
            "sdf_sha256": sha256(upa_sdf),
            "records": len(mols),
            "formula": ident["formula"],
            "formal_charge": ident["formal_charge"],
            "inchi_key": ident["inchi_key"],
            "status": "RETAINED_NOT_REGENERATED",
            "regenerated_this_phase": "NO",
        })

    # ---- Ellagic acid identity and microstates -------------------------------
    neutral = Chem.MolFromSmiles(ELLAGIC_NEUTRAL_SMILES)
    if neutral is None:
        raise SystemExit("ellagic acid SMILES failed to parse")
    neutral_ident = mol_identity(neutral)
    if neutral_ident["inchi_key"] != ELLAGIC_EXPECTED_INCHIKEY:
        raise SystemExit("ellagic acid InChIKey does not match PubChem CID 5281855")

    sites = phenolic_oxygens(neutral)
    mono = dedupe([deprotonate(neutral, index) for index in sites])
    di: list[Chem.Mol] = []
    for first in range(len(sites)):
        for second in range(first + 1, len(sites)):
            once = deprotonate(neutral, sites[first])
            di.append(deprotonate(once, sites[second]))
    di = dedupe(di)

    ea_rows = []
    ea_sdf_records = []
    spec = [("neutral", neutral, 0), *[(f"monoanion_{i+1}", mol, -1) for i, mol in enumerate(mono)],
            *[(f"dianion_{i+1}", mol, -2) for i, mol in enumerate(di)]]
    for label, mol, charge in spec:
        ident = mol_identity(mol)
        props = {
            "compound": "ellagic_acid",
            "pubchem_cid": "5281855",
            "microstate_label": label,
            "formal_charge": charge,
            "charge_state_energy_comparison": "NOT_PERFORMED",
            "protonation_site_assignment": "CANDIDATE_ONLY_NOT_EXPERIMENTALLY_ASSIGNED",
            "lactone_ring_opened_form": "EXCLUDED_DEGRADATION_NOT_MICROSTATE",
            "source": "PubChem CID 5281855",
        }
        mol3d, energy = generate_3d(mol, f"ellagic_acid_{label}", props)
        ea_sdf_records.append(mol3d)
        ea_rows.append({
            "microstate_label": label,
            "formal_charge": charge,
            "formula": ident["formula"],
            "inchi_key": ident["inchi_key"],
            "canonical_isomeric_smiles": ident["canonical_smiles"],
            "rdkit_molwt": round(Descriptors.MolWt(mol), 3),
            "rdkit_tpsa": round(rdMolDescriptors.CalcTPSA(mol), 2),
            "rdkit_mol_logp": round(Descriptors.MolLogP(mol), 2),
            "rdkit_hbd_lipinski": rdMolDescriptors.CalcNumHBD(mol),
            "rdkit_hba_lipinski": rdMolDescriptors.CalcNumHBA(mol),
            "rdkit_rotatable_bonds": rdMolDescriptors.CalcNumRotatableBonds(mol),
            "mmff94s_single_conformer_energy_kcal_mol": "" if energy is None else round(energy, 4),
            "energy_comparison_across_charge_states": "NOT_PERFORMED",
            "microstate_is_experimental_population": "NO",
        })

    with (outdir / "ellagic_acid_microstates.sdf").open("w", encoding="utf-8") as stream:
        writer = Chem.SDWriter(stream)
        for mol in ea_sdf_records:
            writer.write(mol)
        writer.close()

    # ---- write tables ---------------------------------------------------------
    with (outdir / "Phase12B_分子身份核验表.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(verification[0]))
        writer.writeheader()
        writer.writerows(verification)
    with (outdir / "Phase12B_建模微观态核验表.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(microstate_rows[0]))
        writer.writeheader()
        writer.writerows(microstate_rows)
    with (outdir / "ellagic_acid_microstates.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(ea_rows[0]))
        writer.writeheader()
        writer.writerows(ea_rows)

    summary = {
        "schema_version": "1.0",
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rdkit_version": rdBase.rdkitVersion,
        "candidates_checked": len(verification),
        "identity_match": sum(row["identity_status"] == "IDENTITY_MATCH" for row in verification),
        "identity_mismatch": sum(row["identity_status"] == "IDENTITY_MISMATCH" for row in verification),
        "retained_microstate_files": len(microstate_rows),
        "regenerated_phase11_conformers": "NO",
        "ellagic_acid": {
            "pubchem": ELLAGIC_PUBCHEM,
            "rdkit_neutral": {
                "formula": neutral_ident["formula"],
                "inchi_key": neutral_ident["inchi_key"],
                "canonical_isomeric_smiles": neutral_ident["canonical_smiles"],
                "molwt": round(Descriptors.MolWt(neutral), 3),
                "tpsa": round(rdMolDescriptors.CalcTPSA(neutral), 2),
                "mol_logp": round(Descriptors.MolLogP(neutral), 2),
                "hbd_lipinski": rdMolDescriptors.CalcNumHBD(neutral),
                "hba_lipinski": rdMolDescriptors.CalcNumHBA(neutral),
                "rotatable_bonds": rdMolDescriptors.CalcNumRotatableBonds(neutral),
            },
            "phenolic_oh_sites_enumerated": len(sites),
            "unique_monoanions": len(mono),
            "unique_dianions": len(di),
            "descriptor_source_warning": "PubChem Cactvs TPSA/HBA and RDKit Lipinski values use different definitions; both are kept and never averaged.",
            "lactone_opening": "Above pH ~9.6 the dilactone opens; that is a degradation/stability issue, not a protonation microstate, and is excluded from the SDF set.",
        },
        "limitations": [
            "Identity checks are chemical-graph checks; they do not prove a sample's salt/hydrate form, purity or CoA.",
            "Ellagic acid mono/dianion site assignment is a candidate enumeration, not an experimentally resolved speciation.",
            "MMFF94s single-conformer energies are minimization diagnostics only and are not comparable between charge states.",
            "No Phase 11 conformer was regenerated; the retained SDF bytes and SHA-256 are the reference objects.",
        ],
    }
    (outdir / "phase12b_molecular_identity.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({
        "identity_match": summary["identity_match"],
        "identity_mismatch": summary["identity_mismatch"],
        "retained_microstate_files": summary["retained_microstate_files"],
        "ellagic_mono": len(mono), "ellagic_di": len(di),
        "outdir": str(outdir),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
