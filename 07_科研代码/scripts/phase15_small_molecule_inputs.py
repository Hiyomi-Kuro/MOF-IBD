#!/usr/bin/env python
"""Generate small-molecule inputs for the Phase 15 GAFF2/AM1-BCC route check."""
from __future__ import annotations

import json
from pathlib import Path

from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem, rdMolDescriptors

RDLogger.DisableLog("rdApp.*")

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "03_UPA分子研究" / "Phase15_UPA_ForceField" / "small_molecule_validation"
OUT.mkdir(parents=True, exist_ok=True)

MOLS = {
    "pyridine": ("c1ccncc1", 0, "aromatic N, no H"),
    "acetamide": ("CC(=O)N", 0, "secondary amide"),
    "trifluoroethane": ("CC(F)(F)F", 0, "CF3 group"),
    "pyrrolidine": ("C1CCNC1", 0, "saturated 5-membered N ring"),
    "imidazolium": ("c1c[nH+]c[nH]1", 1, "protonated aromatic N (UPA imidazole analogue)"),
}

rows = []
for name, (smi, net, note) in MOLS.items():
    m = Chem.AddHs(Chem.MolFromSmiles(smi))
    if m is None:
        raise RuntimeError(f"parse failed: {name}")
    params = AllChem.ETKDGv3()
    params.randomSeed = 20261208
    cid = AllChem.EmbedMolecule(m, params)
    if cid != 0:
        raise RuntimeError(f"embed failed: {name}")
    AllChem.MMFFOptimizeMolecule(m, mmffVariant="MMFF94s", maxIters=2000)
    d = OUT / name
    d.mkdir(exist_ok=True)
    block = Chem.MolToMolBlock(m, confId=0)
    (d / "input.sdf").write_text(block + "$$$$\n", encoding="utf-8")
    rows.append({"name": name, "smiles": smi, "net_charge": net,
                 "formula": rdMolDescriptors.CalcMolFormula(m),
                 "n_atoms": m.GetNumAtoms(), "note": note})

(OUT / "small_molecule_manifest.json").write_text(
    json.dumps({"seed": 20261208, "molecules": rows}, indent=2), encoding="utf-8")
print(json.dumps(rows, indent=2))
