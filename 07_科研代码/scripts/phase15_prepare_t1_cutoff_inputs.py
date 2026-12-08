#!/usr/bin/env python
"""Generate CP2K cutoff-sensitivity inputs for the corrected T1 v2 candidate.

All runs use identical basis sets, pseudopotentials, functional (PBEsol-D3),
Poisson solver and SCF settings; only CUTOFF (and optionally the box) changes.
Different cutoffs are NOT comparable as adsorption energies.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
XYZ = ROOT / "04_MOF_MCOF" / "T1_chemistry_review_packet" / "T1_v2_candidate.xyz"
OUT = ROOT / "04_MOF_MCOF" / "Phase15_T1_DFT"
OUT.mkdir(parents=True, exist_ok=True)

TEMPLATE = """# Phase 15 T1 v2 CP2K cutoff sensitivity (METHOD_DIAGNOSTIC_ONLY)
# Geometry: T1_v2_candidate.xyz (heavy atoms from Phase 14 T1, methyl H corrected).
# NOT a production energy; cluster is STRUCTURE_CHEMISTRY_REVIEW_PENDING.
&GLOBAL
  PROJECT T1v2_cut{cut}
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
      CUTOFF {cut}
      NGRIDS 4
    &END MGRID
    &SCF
      SCF_GUESS ATOMIC
      EPS_SCF 1.0E-4
      MAX_SCF 30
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
      PSOLVER ANALYTIC
    &END POISSON
  &END DFT
  &SUBSYS
    &CELL
      ABC {box} {box} {box}
      PERIODIC NONE
    &END CELL
    &COORD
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


def read_xyz(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    rows = []
    for line in lines[2:2 + n]:
        p = line.split()
        rows.append(f"      {p[0]:<2} {float(p[1]):14.6f} {float(p[2]):14.6f} {float(p[3]):14.6f}")
    return rows


def main():
    coords = "\n".join(read_xyz(XYZ))
    runs = [
        {"name": "cut50_box32", "cut": 50, "box": 32.0},
        {"name": "cut60_box32", "cut": 60, "box": 32.0},
        {"name": "cut70_box32", "cut": 70, "box": 32.0},
        {"name": "cut80_box32", "cut": 80, "box": 32.0},
        {"name": "cut50_box40", "cut": 50, "box": 40.0},
        {"name": "cut100_box32", "cut": 100, "box": 32.0},
    ]
    manifest = []
    for r in runs:
        d = OUT / "cutoff_series" / r["name"]
        d.mkdir(parents=True, exist_ok=True)
        text = TEMPLATE.format(cut=r["cut"], box=r["box"], coords=coords)
        inp = d / f"T1v2_{r['name']}.inp"
        inp.write_text(text, encoding="utf-8")
        manifest.append({**r, "input": str(inp.relative_to(ROOT)).replace("\\", "/")})
    (OUT / "cutoff_series" / "cutoff_manifest.json").write_text(
        json.dumps({"geometry": "04_MOF_MCOF/T1_chemistry_review_packet/T1_v2_candidate.xyz",
                    "runs": manifest,
                    "note": "Only CUTOFF/box vary; total energies at different cutoffs are not directly comparable."},
                   indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()

