#!/usr/bin/env python3
"""Phase 13 - generate CP2K periodic DFT inputs for MOF-808 Model I.

Model I is the P1 primitive cell from Yang et al. 2021 SI:
312 atoms (Zr24 O128 C96 H64), a=b=c~25.00 A, alpha~59.7 deg, V~10,980 A3.
The composition corresponds to Zr6O4(OH)4(BTC)2(HCOO)6 x4.

Outputs (04_MOF_MCOF/Phase13_DFT/00_inputs/):
  mof808_modelI_pbesol_d3_prod.inp   200 Ry, full SCF (production target)
  mof808_modelI_pbesol_d3_smoke.inp  100 Ry, MAX_SCF 2 (machinery/cost test)

The script does NOT run CP2K.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import gemmi

ROOT = Path(__file__).resolve().parents[2]
CIF = ROOT / "04_MOF_MCOF/结构文件/V9_来源派生结构/Yang2021_SI原始CIF/SI-structures/01 periodic MOF-808 models/I.cif"
OUT = ROOT / "04_MOF_MCOF/Phase13_DFT/00_inputs"

HEADER = """# Phase 13 - MOF-808 Model I periodic DFT (MODEL_ONLY)
# Source CIF: Yang et al. 2021 SI, I.cif (P1 primitive cell).
# Protocol: PBEsol + D3, GTH pseudopotentials, MOLOPT basis, 1x1x1 k-point.
# Reference: Yang et al., Mater. Adv. 2, 4246 (2021), DOI 10.1039/D1MA00330E.
&GLOBAL
  PROJECT mof808_modelI_{tag}
  RUN_TYPE ENERGY
  PRINT_LEVEL MEDIUM
&END GLOBAL
&FORCE_EVAL
  METHOD Quickstep
  &DFT
    BASIS_SET_FILE_NAME BASIS_MOLOPT
    POTENTIAL_FILE_NAME GTH_POTENTIALS
    CHARGE 0
    MULTIPLICITY 1
    &MGRID
      CUTOFF {cutoff}
      NGRIDS 5
    &END MGRID
    &QS
      EPS_DEFAULT 1.0E-10
    &END QS
    &SCF
      SCF_GUESS ATOMIC
      EPS_SCF {eps_scf}
      MAX_SCF {max_scf}
      &OT
        MINIMIZER DIIS
      &END OT
    &END SCF
    &XC
      &XC_FUNCTIONAL PBE
        &PBE
          PARAMETRIZATION PBEsol
        &END PBE
      &END XC_FUNCTIONAL
      &VDW_POTENTIAL
        POTENTIAL_TYPE PAIR_POTENTIAL
        &PAIR_POTENTIAL
          TYPE DFTD3
          PARAMETER_FILE_NAME dftd3.dat
          REFERENCE_FUNCTIONAL PBEsol
        &END PAIR_POTENTIAL
      &END VDW_POTENTIAL
    &END XC
    &POISSON
      PERIODIC XYZ
    &END POISSON
  &END DFT
  &SUBSYS
    &CELL
      ABC {a:.6f} {b:.6f} {c:.6f}
      ALPHA_BETA_GAMMA {alpha:.6f} {beta:.6f} {gamma:.6f}
      PERIODIC XYZ
    &END CELL
    &COORD
      SCALED .TRUE.
{coords}
    &END COORD
    &KIND Zr
      BASIS_SET DZVP-MOLOPT-SR-GTH
      POTENTIAL GTH-PBE-q12
    &END KIND
    &KIND O
      BASIS_SET TZVP-MOLOPT-GTH
      POTENTIAL GTH-PBE-q6
    &END KIND
    &KIND C
      BASIS_SET TZVP-MOLOPT-GTH
      POTENTIAL GTH-PBE-q4
    &END KIND
    &KIND H
      BASIS_SET TZVP-MOLOPT-GTH
      POTENTIAL GTH-PBE-q1
    &END KIND
  &END SUBSYS
&END FORCE_EVAL
"""


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    doc = gemmi.cif.read(str(CIF))
    block = doc.sole_block()
    tab = block.find("_atom_site_", ["label", "type_symbol", "fract_x", "fract_y", "fract_z"])
    coords = "\n".join(
        f"      {r[0]:<6s} {float(r[2]):.10f} {float(r[3]):.10f} {float(r[4]):.10f}" for r in tab)
    cell = {k: float(block.find_value(k)) for k in
            ("_cell_length_a", "_cell_length_b", "_cell_length_c",
             "_cell_angle_alpha", "_cell_angle_beta", "_cell_angle_gamma")}
    common = dict(a=cell["_cell_length_a"], b=cell["_cell_length_b"], c=cell["_cell_length_c"],
                  alpha=cell["_cell_angle_alpha"], beta=cell["_cell_angle_beta"],
                  gamma=cell["_cell_angle_gamma"], coords=coords)
    prod = HEADER.format(tag="prod", cutoff=200, eps_scf="1.0E-6", max_scf=50, **common)
    smoke = HEADER.format(tag="smoke", cutoff=100, eps_scf="1.0E-4", max_scf=2, **common)
    files = {}
    for name, text in (("mof808_modelI_pbesol_d3_prod.inp", prod),
                       ("mof808_modelI_pbesol_d3_smoke.inp", smoke)):
        p = OUT / name
        p.write_text(text, encoding="ascii")
        files[name] = {"bytes": p.stat().st_size, "sha256": sha256(p)}
    info = {"cif": str(CIF.relative_to(ROOT)).replace("\\", "/"), "atoms": len(tab),
            "elements": {el: sum(1 for r in tab if r[1] == el) for el in ("Zr", "O", "C", "H")},
            "cell": cell, "files": files}
    (OUT / "phase13_cp2k_input_manifest.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
