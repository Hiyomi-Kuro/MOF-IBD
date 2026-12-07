#!/usr/bin/env python3
"""Reproducible UPA descriptor and conformer screening with RDKit.
Input: PubChem CID 58557659 isomeric SMILES (neutral free base).
Output: descriptor JSON/CSV, lowest-energy ETKDGv3/MMFF94s SDF, 2D PNG.
The principal-axis dimensions are rough conformer bounding-box estimates, not a
kinetic diameter, adsorption prediction, or MOF pore-loading result.
"""
from __future__ import annotations
import csv, json, sys, shutil, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / '07_科研代码' / 'environments' / 'python-3.12.10-site-packages'
if LOCAL.exists(): sys.path.insert(0, str(LOCAL))
import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem, Crippen, Descriptors, Lipinski, rdMolDescriptors, Draw
# RDKit and NumPy use the pinned local Python runtime under 07_科研代码/environments.
SMILES = 'CC[C@@H]1CN(C[C@@H]1C2=CN=C3N2C4=C(NC=C4)N=C3)C(=O)NCC(F)(F)F'
OUT = ROOT / '03_UPA分子研究'
OUT.mkdir(parents=True, exist_ok=True)
mol = Chem.MolFromSmiles(SMILES)
if mol is None: raise ValueError('PubChem SMILES could not be parsed')

props = {
  'input_smiles': SMILES,
  'canonical_isomeric_smiles_rdkit': Chem.MolToSmiles(mol, isomericSmiles=True),
  'formula_rdkit': rdMolDescriptors.CalcMolFormula(mol),
  'molecular_weight_rdkit_g_mol': round(Descriptors.MolWt(mol), 4),
  'exact_mass_rdkit_da': round(Descriptors.ExactMolWt(mol), 6),
  'heavy_atom_count': mol.GetNumHeavyAtoms(),
  'hbd_rdkit': Lipinski.NumHDonors(mol),
  'hba_rdkit': Lipinski.NumHAcceptors(mol),
  'rotatable_bonds_rdkit': Lipinski.NumRotatableBonds(mol),
  'tpsa_angstrom2': round(rdMolDescriptors.CalcTPSA(mol), 3),
  'clogp_rdkit': round(Crippen.MolLogP(mol), 3),
  'fraction_csp3': round(rdMolDescriptors.CalcFractionCSP3(mol), 4),
  'aromatic_rings': rdMolDescriptors.CalcNumAromaticRings(mol),
  'formal_charge': Chem.GetFormalCharge(mol),
  'software': f'RDKit {Chem.rdBase.rdkitVersion}',
  'method_note': 'Neutral anhydrous free base; computed descriptors depend on software/model; PubChem XLogP3-AA and FDA measured partition coefficient are reported separately in the accompanying report.'
}
# Generate and minimize a set of conformers. For dimensions, rotate each heavy-atom
# conformer to its principal axes and add element-specific van der Waals radii.
mol3d = Chem.AddHs(mol)
params = AllChem.ETKDGv3(); params.randomSeed = 20261023; params.numThreads = 0
params.pruneRmsThresh = 0.25
ids = list(AllChem.EmbedMultipleConfs(mol3d, numConfs=100, params=params))
if not ids: raise RuntimeError('ETKDG failed to generate conformers')
res = AllChem.MMFFOptimizeMoleculeConfs(mol3d, numThreads=0, mmffVariant='MMFF94s', maxIters=1000)
valid = [(float(e), cid, int(status)) for cid, (status,e) in zip(ids,res) if status == 0]
if not valid: valid = [(float(e), cid, int(status)) for cid,(status,e) in zip(ids,res)]
valid.sort()
pt = Chem.GetPeriodicTable()
dims=[]
for energy,cid,status in valid:
    conf=mol3d.GetConformer(cid)
    atoms=[a.GetIdx() for a in mol.GetAtoms() if a.GetAtomicNum()>1]
    xyz=np.array([list(conf.GetAtomPosition(i)) for i in atoms],dtype=float)
    ctr=xyz.mean(axis=0); xyz=xyz-ctr
    cov=xyz.T@xyz/max(1,len(xyz))
    vals,vec=np.linalg.eigh(cov); order=np.argsort(vals)[::-1]; axes=vec[:,order]
    proj=xyz@axes
    radii=np.array([pt.GetRvdw(mol.GetAtomWithIdx(i).GetAtomicNum()) for i in atoms])
    extent=np.max(proj+radii[:,None],axis=0)-np.min(proj-radii[:,None],axis=0)
    dims.append({'energy_kcal_mol':energy,'conformer_id':cid,'converged':status==0,
                 'vdw_bbox_axes_A':[round(float(x),3) for x in extent],
                 'longest_vdw_bbox_A':round(float(max(extent)),3),
                 'shortest_vdw_bbox_A':round(float(min(extent)),3)})
best_energy,best_id,best_status=valid[0]
props['conformer_method']='ETKDGv3; MMFF94s minimization; 100 requested conformers; lowest-energy converged conformer selected'
props['conformer_count_embedded']=len(ids)
props['conformer_count_minimized']=len(valid)
props['lowest_mmff94s_energy_kcal_mol']=round(best_energy,4)
props['best_conformer_vdw_bbox_axes_angstrom']=dims[0]['vdw_bbox_axes_A']
props['best_conformer_longest_vdw_bbox_angstrom']=dims[0]['longest_vdw_bbox_A']
props['conformer_dimension_range_angstrom']={
  'longest_dimension_min':round(min(x['longest_vdw_bbox_A'] for x in dims),3),
  'longest_dimension_median':round(float(np.median([x['longest_vdw_bbox_A'] for x in dims])),3),
  'longest_dimension_max':round(max(x['longest_vdw_bbox_A'] for x in dims),3),
  'shortest_dimension_min':round(min(x['shortest_vdw_bbox_A'] for x in dims),3),
  'shortest_dimension_median':round(float(np.median([x['shortest_vdw_bbox_A'] for x in dims])),3),
  'shortest_dimension_max':round(max(x['shortest_vdw_bbox_A'] for x in dims),3)
}
props['limitations']='A vacuum conformer bounding box is an approximate geometric screen only. It excludes solvent, protonation mixtures, framework flexibility, orientation, host–guest energetics, crystal defects, and synthesis/loading effects.'

with tempfile.TemporaryDirectory(prefix='MOFIBD_') as td:
  tmp=Path(td)
  sdfmol=Chem.Mol(mol3d)
  writer=Chem.SDWriter(str(tmp/'UPA_neutral_free_base_lowest_MMFF94s.sdf'))
  writer.write(sdfmol,confId=best_id); writer.close()
  Draw.MolToFile(Chem.MolFromSmiles(SMILES),str(tmp/'UPA_2D.png'),size=(1400,900),kekulize=True,legend='Upadacitinib neutral free base | PubChem CID 58557659')
  shutil.copy2(tmp/'UPA_neutral_free_base_lowest_MMFF94s.sdf',OUT/'UPA_neutral_free_base_lowest_MMFF94s.sdf')
  shutil.copy2(tmp/'UPA_2D.png',OUT/'UPA_2D.png')
(OUT/'UPA_RDKit_descriptors.json').write_text(json.dumps(props,ensure_ascii=False,indent=2),encoding='utf-8')
with (OUT/'UPA_conformer_dimensions.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(dims[0].keys())); w.writeheader(); w.writerows(dims)
with (OUT/'UPA_RDKit_descriptors.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.writer(f); w.writerow(['descriptor','value']); w.writerows(props.items())
print(json.dumps(props,ensure_ascii=False,indent=2))
