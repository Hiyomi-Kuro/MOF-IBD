import json
import sys
from pathlib import Path

state = sys.argv[1]
net = int(sys.argv[2])
d = Path("/opt/phase15_upa") / state

mol2 = d / f"UPA_{state}_gaff2.mol2"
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
        atoms.append({"id": int(p[0]), "name": p[1], "type": p[5], "charge": float(p[8])})

charge_sum = sum(a["charge"] for a in atoms)
types = sorted({a["type"] for a in atoms})
undefined = [a for a in atoms if a["type"] in ("?", "Du", "UN") or a["type"].startswith("X")]

frc = d / f"UPA_{state}_gaff2.frcmod"
sections = {}
cur = None
for line in frc.read_text().splitlines():
    s = line.strip()
    if s in ("BONDS", "ANGLES", "DIHEDRALS", "IMPROPER", "NONBON"):
        cur = s
        sections[cur] = []
        continue
    if cur and s and not s.startswith("ATTN") and not s.startswith("Warning"):
        sections[cur].append(s)

import parmed as pmd
parm = pmd.load_file(str(d / f"UPA_{state}.prmtop"), str(d / f"UPA_{state}.inpcrd"))
pcharge = sum(a.charge for a in parm.atoms)
bl = [b.type.req for b in parm.bonds] if all(b.type is not None for b in parm.bonds) else []
al = [a.type.theteq for a in parm.angles] if all(a.type is not None for a in parm.angles) else []

out = {
    "state": state,
    "expected_net_charge": net,
    "n_atoms_mol2": len(atoms),
    "mol2_charge_sum": round(charge_sum, 6),
    "mol2_charge_deviation_from_net": round(charge_sum - net, 6),
    "atom_types": types,
    "n_atom_types": len(types),
    "undefined_types": undefined,
    "frcmod_section_counts": {k: len(v) for k, v in sections.items()},
    "frcmod_sections": sections,
    "prmtop_atoms": len(parm.atoms),
    "prmtop_charge_sum": round(pcharge, 6),
    "prmtop_charge_deviation_from_net": round(pcharge - net, 6),
    "prmtop_bonds": len(parm.bonds),
    "prmtop_angles": len(parm.angles),
    "prmtop_dihedrals": len(parm.dihedrals),
    "prmtop_improper_dihedrals": sum(1 for d in parm.dihedrals if d.improper),
    "bond_lengths_min_max_A": [round(min(bl), 4), round(max(bl), 4)] if bl else None,
    "angle_eq_min_max_deg": [round(min(al), 2), round(max(al), 2)] if al else None,
}
print(json.dumps(out, indent=2))
