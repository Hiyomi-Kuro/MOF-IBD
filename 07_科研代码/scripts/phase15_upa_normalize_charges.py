import json
import shutil
import sys
from pathlib import Path
import parmed as pmd

state = sys.argv[1]
net = int(sys.argv[2])
d = Path("/opt/phase15_upa") / state

parm = pmd.load_file(str(d / f"UPA_{state}.prmtop"), str(d / f"UPA_{state}.inpcrd"))
raw_sum = sum(a.charge for a in parm.atoms)
residual = net - raw_sum
for a in parm.atoms:
    a.charge += residual / len(parm.atoms)
new_sum = sum(a.charge for a in parm.atoms)
parm.save(str(d / f"UPA_{state}_charge_normalized.prmtop"), format="amber", overwrite=True)
shutil.copy(str(d / f"UPA_{state}.inpcrd"), str(d / f"UPA_{state}_charge_normalized.inpcrd"))

bonds = []
for b in parm.bonds:
    if b.type is None:
        continue
    bonds.append((b.measure(), b.type.req, b.atom1.idx, b.atom2.idx))
angles = []
for a in parm.angles:
    if a.type is None:
        continue
    angles.append((a.measure(), a.type.theteq, a.atom1.idx, a.atom2.idx, a.atom3.idx))

bond_dev = [abs(o - r) for o, r, _, _ in bonds]
angle_dev = [abs(o - r) for o, r, *_ in angles]

out = {
    "state": state,
    "raw_charge_sum": round(raw_sum, 6),
    "residual": round(residual, 6),
    "residual_per_atom": round(residual / len(parm.atoms), 8),
    "normalized_charge_sum": round(new_sum, 8),
    "n_atoms": len(parm.atoms),
    "bond_n": len(bonds),
    "bond_length_obs_min_max_A": [round(min(o for o, _, _, _ in bonds), 4), round(max(o for o, _, _, _ in bonds), 4)],
    "bond_dev_max_A": round(max(bond_dev), 4),
    "bond_outliers_gt_0p1A": sum(1 for x in bond_dev if x > 0.1),
    "angle_n": len(angles),
    "angle_obs_min_max_deg": [round(min(o for o, *_ in angles), 2), round(max(o for o, *_ in angles), 2)],
    "angle_dev_max_deg": round(max(angle_dev), 2),
    "angle_outliers_gt_5deg": sum(1 for x in angle_dev if x > 5.0),
    "normalized_prmtop": f"UPA_{state}_charge_normalized.prmtop",
}
(d / "normalization.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=2))
