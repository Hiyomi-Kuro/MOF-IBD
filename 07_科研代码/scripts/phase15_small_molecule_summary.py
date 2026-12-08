import json
import sys
from pathlib import Path
import parmed as pmd

d = Path(sys.argv[1])
net = int(sys.argv[2])
mol2 = d / "mol.mol2"
lines = mol2.read_text().splitlines()
in_atom = False
atoms = []
for line in lines:
    if line.startswith("@<TRIPOS>ATOM"):
        in_atom = True
        continue
    if line.startswith("@<TRIPOS>"):
        in_atom = False
    if in_atom and line.strip():
        p = line.split()
        atoms.append((p[1], p[5], float(p[8])))
qsum = sum(a[2] for a in atoms)
parm = pmd.load_file(str(d / "mol.prmtop"), str(d / "mol.inpcrd"))
out = {
    "name": d.name,
    "expected_net_charge": net,
    "n_atoms": len(atoms),
    "mol2_charge_sum": round(qsum, 6),
    "deviation": round(qsum - net, 6),
    "atom_types": sorted({a[1] for a in atoms}),
    "undefined_types": [a for a in atoms if a[1] in ("?", "Du", "UN")],
    "prmtop_charge_sum": round(sum(a.charge for a in parm.atoms), 6),
    "prmtop_bonds": len(parm.bonds),
    "prmtop_angles": len(parm.angles),
}
(d / "summary.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out))
