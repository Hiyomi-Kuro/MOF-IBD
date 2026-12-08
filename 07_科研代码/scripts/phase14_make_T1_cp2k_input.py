#!/usr/bin/env python3
"""Phase 14 - generate a CP2K diagnostic input for the T1 Zr6 cluster.

This is a METHOD_DIAGNOSTIC_ONLY single-point setup:
  * non-periodic 40 A box (Poisson wavelet)
  * PBEsol + D3 (same family as the periodic protocol)
  * GTH-PBE pseudopotentials, MOLOPT basis
  * MAX_SCF 3, EPS_SCF 1e-4  -> machinery and memory probe, NOT a converged energy

It must never be reported as a production Zr6 cluster energy.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "04_MOF_MCOF/Phase14_Zr6_DFT"
XYZ = OUT / "T1_cluster.xyz"
INP = OUT / "T1_diag_pbesol_d3.inp"


def main() -> None:
    lines = XYZ.read_text(encoding="utf-8").splitlines()
    n = int(lines[0])
    coords = []
    for line in lines[2 : 2 + n]:
        p = line.split()
        coords.append((p[0], float(p[1]), float(p[2]), float(p[3])))

    body = "\n".join(f"      {e:2s} {x:12.6f} {y:12.6f} {z:12.6f}" for e, x, y, z in coords)
    text = f"""# Phase 14 T1 Zr6 cluster diagnostic (METHOD_DIAGNOSTIC_ONLY)
# Source: {XYZ.name}, cut from Yang 2021 Model I (see T1_cluster_build.json).
# CHARGE 0, MULTIPLICITY 1. Not a production energy.
&GLOBAL
  PROJECT T1_diag
  RUN_TYPE ENERGY
  PRINT_LEVEL LOW
&END GLOBAL
&FORCE_EVAL
  METHOD Quickstep
  &DFT
    BASIS_SET_FILE_NAME BASIS_MOLOPT
    POTENTIAL_FILE_NAME GTH_POTENTIALS
    CHARGE 0
    MULTIPLICITY 1
    &MGRID
      CUTOFF 100
      NGRIDS 4
    &END MGRID
    &SCF
      SCF_GUESS ATOMIC
      EPS_SCF 1.0E-4
      MAX_SCF 3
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
      PERIODIC NONE
      PSOLVER WAVELET
    &END POISSON
  &END DFT
  &SUBSYS
    &CELL
      ABC 40.0 40.0 40.0
      PERIODIC NONE
    &END CELL
    &COORD
{body}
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
    INP.write_text(text, encoding="utf-8")
    print(INP)
    print("sha256", hashlib.sha256(text.encode()).hexdigest())


if __name__ == "__main__":
    main()
