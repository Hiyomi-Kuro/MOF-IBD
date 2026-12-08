#!/usr/bin/env python3
"""Phase 14 P2-C: build a 3-water LAMMPS data file for an MBX NVE test.

Coordinates are copied from the MBX v1.4.0 example
`examples/PEFs/001_mbpol/C++/input.nrg` (water trimer).  Embedding them keeps
this script portable and makes the test independent of a local MBX checkout.

This is a machinery / energy-conservation test, not a physical benchmark.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "05_载药计算/Phase14_Mbpol_MBX/run01_water3_nve"

# (element, x, y, z) for the three MBX example water monomers
MOLS = [
    [("O", -1.58972425, 1.04337922, -0.08780840),
     ("H", -0.63591971, 0.97898520, 0.00000000),
     ("H", -1.90066280, 1.74501050, -0.66454990)],
    [("O", 1.64924507, 1.08594656, 0.00000000),
     ("H", 2.60878026, 1.09587704, -0.02817115),
     ("H", 1.33830653, 1.78757784, 0.57674150)],
    [("O", -0.61315209, 2.46976336, 2.07005086),
     ("H", 0.34684791, 2.46976336, 2.07005086),
     ("H", -0.93360667, 3.37469919, 2.07005086)],
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    shift = (10.0, 10.0, 10.0)
    atoms, bonds, angles = [], [], []
    aid = 1
    for mi, mol in enumerate(MOLS):
        ids = list(range(aid, aid + 3))
        for el, x, y, z in mol:
            atoms.append((aid, mi + 1, 1 if el == "O" else 2, 0.0, x + shift[0], y + shift[1], z + shift[2]))
            aid += 1
        bonds.append((len(bonds) + 1, 1, ids[0], ids[1]))
        bonds.append((len(bonds) + 1, 1, ids[0], ids[2]))
        angles.append((len(angles) + 1, 1, ids[1], ids[0], ids[2]))

    with (OUT / "water3.data").open("w", encoding="utf-8") as fh:
        fh.write("Phase14 MBX water trimer (MBX v1.4.0 example coordinates)\n\n")
        fh.write(f"{len(atoms)} atoms\n{len(bonds)} bonds\n{len(angles)} angles\n\n")
        fh.write("2 atom types\n1 bond types\n1 angle types\n\n")
        fh.write("0.0 30.0 xlo xhi\n0.0 30.0 ylo yhi\n0.0 30.0 zlo zhi\n\n")
        fh.write("Masses\n\n1 15.9994\n2 1.008\n\n")
        fh.write("Atoms # full\n\n")
        for a in atoms:
            fh.write(f"{a[0]} {a[1]} {a[2]} {a[3]:.6f} {a[4]:.6f} {a[5]:.6f} {a[6]:.6f}\n")
        fh.write("\nBonds\n\n")
        for b in bonds:
            fh.write(f"{b[0]} {b[1]} {b[2]} {b[3]}\n")
        fh.write("\nAngles\n\n")
        for a in angles:
            fh.write(f"{a[0]} {a[1]} {a[2]} {a[3]} {a[4]}\n")
    print("wrote", OUT / "water3.data")


if __name__ == "__main__":
    main()
