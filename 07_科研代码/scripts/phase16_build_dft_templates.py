#!/usr/bin/env python
"""Phase 16 CP2K production input/template generator.

Generates explicit, runnable CP2K inputs under 04_MOF_MCOF/Phase16_DFT/.
They are HPC templates, not local runs: the T1 84-atom / 250 Ry job does not fit
the local 16 GB WSL1 environment.  No job is submitted by this script.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "04_MOF_MCOF" / "Phase16_DFT"
T1 = ROOT / "04_MOF_MCOF/Phase16_T1_review_packet/T1_v3_candidate.xyz"
UPA = {
    "neutral": ROOT / "03_UPA分子研究/Phase15_UPA_ForceField/neutral/UPA_neutral_gaff2.mol2",
    "N9_plus": ROOT / "03_UPA分子研究/Phase15_UPA_ForceField/N9_plus/UPA_N9_plus_gaff2.mol2",
}
COMPLEX = {
    "neutral": "../../05_载药计算/Phase16_UPA_Zr6_initial_geometry/neutral_px_rot0.xyz",
    "N9_plus": "../../05_载药计算/Phase16_UPA_Zr6_initial_geometry/N9_plus_px_rot0.xyz",
}


def read_xyz(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    out = []
    for line in lines[2:2 + n]:
        p = line.split()
        out.append((p[0], float(p[1]), float(p[2]), float(p[3])))
    return out


def read_mol2(path):
    out = []
    sec = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("@<TRIPOS>"):
            sec = line.strip().split(">")[1]
            continue
        if sec == "ATOM" and line.strip():
            p = line.split()
            name = p[1]
            el = "".join(c for c in name if c.isalpha())[0]
            out.append((el, float(p[2]), float(p[3]), float(p[4])))
    return out


def coord_block(atoms):
    return "\n".join(f"      {e:<2} {x:14.6f} {y:14.6f} {z:14.6f}" for e, x, y, z in atoms)


def kinds(elements):
    lines = []
    for el in sorted(set(elements)):
        if el == "Zr":
            lines.append("""    &KIND Zr
      BASIS_SET TZV2P-MOLOPT-SR-GTH
      POTENTIAL GTH-PBE-q12
    &END KIND""")
        elif el == "O":
            lines.append("""    &KIND O
      BASIS_SET TZV2P-MOLOPT-GTH
      POTENTIAL GTH-PBE-q6
    &END KIND""")
        elif el == "C":
            lines.append("""    &KIND C
      BASIS_SET TZV2P-MOLOPT-GTH
      POTENTIAL GTH-PBE-q4
    &END KIND""")
        elif el == "H":
            lines.append("""    &KIND H
      BASIS_SET TZV2P-MOLOPT-GTH
      POTENTIAL GTH-PBE-q1
    &END KIND""")
        elif el == "F":
            lines.append("""    &KIND F
      BASIS_SET TZV2P-MOLOPT-GTH
      POTENTIAL GTH-PBE-q7
    &END KIND""")
        elif el == "N":
            lines.append("""    &KIND N
      BASIS_SET TZV2P-MOLOPT-GTH
      POTENTIAL GTH-PBE-q5
    &END KIND""")
    return "\n".join(lines)


def header(project, run_type, charge, mult, box, objective, coord_sha, extra=""):
    return f"""# ============================================================================
# Phase 16 CP2K PRODUCTION TEMPLATE - NOT RUN LOCALLY
# Project: {project}
# Object : {objective}
# Charge / multiplicity: {charge} / {mult}
# Box    : {box} A, PERIODIC NONE, PSOLVER ANALYTIC
# Coord  : SHA-256 {coord_sha}
# HPC    : see 00_项目管理/Phase16_HPC资源规划与作业模板.md
# {extra}
# ============================================================================
&GLOBAL
  PROJECT {project}
  RUN_TYPE {run_type}
  PRINT_LEVEL MEDIUM
&END GLOBAL
&FORCE_EVAL
  METHOD Quickstep
  &DFT
    BASIS_SET_FILE_NAME BASIS_MOLOPT
    BASIS_SET_FILE_NAME BASIS_MOLOPT_UCL
    POTENTIAL_FILE_NAME GTH_POTENTIALS
    CHARGE {charge}
    MULTIPLICITY {mult}
    &MGRID
      CUTOFF 250
      REL_CUTOFF 80
      NGRIDS 4
    &END MGRID
    &SCF
      SCF_GUESS ATOMIC
      EPS_SCF 1.0E-6
      MAX_SCF 100
      ADDED_MOS 20
      &SMEAR ON
        METHOD FERMI_DIRAC
        ELECTRONIC_TEMPERATURE 300
      &END SMEAR
      &OUTER_SCF
        EPS_SCF 1.0E-6
        MAX_SCF 10
      &END OUTER_SCF
    &END SCF
    &XC
      &XC_FUNCTIONAL
        &PBE
          PARAMETRIZATION PBEsol
        &END PBE
      &END XC_FUNCTIONAL
      &VDW_POTENTIAL
        POTENTIAL_TYPE PAIR_POTENTIAL
        &PAIR_POTENTIAL
          TYPE DFTD3(BJ)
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
"""


def tail_motion(run_type):
    if run_type == "GEO_OPT":
        return """  &MOTION
    &GEO_OPT
      OPTIMIZER BFGS
      MAX_ITER 200
      MAX_FORCE 4.5E-4
    &END GEO_OPT
  &END MOTION
"""
    if run_type == "VIBRATIONAL_ANALYSIS":
        return """&VIBRATIONAL_ANALYSIS
&END VIBRATIONAL_ANALYSIS
"""
    return ""


def write_t1(name, run_type, extra_header="", constraints=None, box=40.0):
    atoms = read_xyz(T1)
    sha = hashlib.sha256(T1.read_bytes()).hexdigest()
    text = header(name, run_type, 0, 1, box, "T1_v3 Zr6 cluster (84 atoms)", sha, extra_header)
    text += "    &COORD\n" + coord_block(atoms) + "\n    &END COORD\n" + kinds([a[0] for a in atoms])
    text += "\n  &END SUBSYS\n&END FORCE_EVAL\n"
    if constraints:
        text += constraints
    else:
        text += tail_motion(run_type)
    (OUT / f"{name}.inp").write_text(text, encoding="utf-8")


def write_upa(state, name, run_type="ENERGY"):
    atoms = read_mol2(UPA[state])
    sha = hashlib.sha256(UPA[state].read_bytes()).hexdigest()
    charge = 0 if state == "neutral" else 1
    text = header(name, run_type, charge, 1, 30.0,
                  f"UPA {state} isolated molecule ({len(atoms)} atoms)", sha,
                  "Geometry is the Phase 15 lowest MMFF94s conformer; DFT geometry optimisation is required before production energies.")
    text += "    &COORD\n" + coord_block(atoms) + "\n    &END COORD\n" + kinds([a[0] for a in atoms])
    text += "\n  &END SUBSYS\n&END FORCE_EVAL\n"
    if run_type == "GEO_OPT":
        text += tail_motion(run_type)
    (OUT / f"{name}.inp").write_text(text, encoding="utf-8")


def write_complex(state, name):
    charge = 0 if state == "neutral" else 1
    text = header(name, "ENERGY", charge, 1, 45.0,
                  f"T1_v3 + UPA {state} initial geometry (INITIAL_GEOMETRY_ONLY)",
                  "see coordinate file", "Replace the coordinate path with the selected, reviewed complex geometry.")
    text += f"""    &TOPOLOGY
      CONNECTIVITY OFF
      COORDINATE XYZ
      COORD_FILE_NAME {COMPLEX[state]}
      &CENTER_COORDINATES
      &END CENTER_COORDINATES
    &END TOPOLOGY
"""
    text += kinds(["Zr", "O", "C", "H", "N", "F"])
    text += "\n  &END SUBSYS\n&END FORCE_EVAL\n"
    (OUT / f"{name}.inp").write_text(text, encoding="utf-8")


def write_h_only_constraint():
    atoms = read_xyz(T1)
    heavy = [i + 1 for i, a in enumerate(atoms) if a[0] != "H"]
    # CP2K atom indices are 1-based
    lines = []
    for k in range(0, len(heavy), 12):
        prefix = "        LIST " if k == 0 else "             "
        lines.append(prefix + " ".join(map(str, heavy[k:k + 12])))
    chunk = "\n".join(lines)
    cons = f"""  &MOTION
    &CONSTRAINT
      &FIXED_ATOMS
        COMPONENTS_TO_FIX XYZ
{chunk}
      &END FIXED_ATOMS
    &END CONSTRAINT
    &GEO_OPT
      OPTIMIZER BFGS
      MAX_ITER 200
      MAX_FORCE 4.5E-4
    &END GEO_OPT
  &END MOTION
"""
    write_t1("t1_geo_opt_stage1_h_only", "GEO_OPT",
             "Stage 1: all 56 heavy atoms fixed; only the 28 H relax.", constraints=cons)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    write_t1("t1_single_point", "ENERGY",
             "Production single point; 250 Ry / TZV2P / D3(BJ); 40 A box.")
    write_t1("t1_geo_opt", "GEO_OPT",
             "Stage 3: unconstrained geometry optimisation; inspect Zr coordination after the run.")
    write_t1("t1_frequency", "VIBRATIONAL_ANALYSIS",
             "Frequency after a converged geometry; full 84-atom Hessian is expensive.")
    write_h_only_constraint()
    write_upa("neutral", "upa_neutral_energy")
    write_upa("N9_plus", "upa_n9plus_energy")
    write_upa("neutral", "upa_neutral_geo_opt", "GEO_OPT")
    write_complex("neutral", "complex_neutral_single_point")
    write_complex("N9_plus", "complex_n9plus_single_point")

    # interaction-energy protocol
    protocol = """# Phase 16 Host-Guest interaction-energy protocol

The interaction energy must use the **same** DFT method, basis, pseudopotentials,
cutoff, SCF threshold, D3(BJ) setting and box for the complex and both fragments.

1. Optimise (or select and freeze) the complex geometry.
2. Extract the host coordinates and the guest coordinates **from the complex**
   (no re-optimisation of the fragments).
3. Run three single points with identical settings:
   - `complex_<state>_single_point.inp`
   - `host_at_complex.inp` (T1 fragment, charge 0, multiplicity 1)
   - `guest_at_complex.inp` (UPA fragment, charge 0 or +1, multiplicity 1)
4. Compute

   E_int = E(complex) - E(host) - E(guest)

5. Optional deformation energy:

   dE_def = [E(host at complex geometry) - E(host at host minimum)]
          + [E(guest at complex geometry) - E(guest at guest minimum)]

6. BSSE: run a counterpoise calculation if the HPC CP2K build supports it; otherwise
   report a basis-set sensitivity and state the limitation explicitly.

## Boundaries

- A negative E_int is not an adsorption free energy, a loading, or a release rate.
- Vacuum E_int is not a water-phase free energy.
- Neutral and N9+ E_int values are not directly comparable as "which protonation
  state is more stable in vivo"; the protonation free energy is not included.
- The T1 model is `STRUCTURE_CHEMISTRY_REVIEW_PENDING`; do not run production
  interaction energies before human sign-off.
"""
    (OUT / "interaction_energy_protocol.md").write_text(protocol, encoding="utf-8")

    readme = """# Phase 16 DFT inputs and templates

**Status:** templates only; no production calculation has been run.

| File | Purpose |
|---|---|
| `t1_single_point.inp` | T1_v3 single point, 250 Ry, TZV2P, PBEsol-D3(BJ), 40 A box |
| `t1_geo_opt.inp` | T1_v3 unconstrained geometry optimisation |
| `t1_geo_opt_stage1_h_only.inp` | staged optimisation: heavy atoms fixed, H only |
| `t1_frequency.inp` | T1_v3 frequency (after a converged geometry) |
| `upa_neutral_energy.inp` | UPA neutral single point |
| `upa_n9plus_energy.inp` | UPA N9+ single point |
| `upa_neutral_geo_opt.inp` | UPA neutral geometry optimisation |
| `complex_neutral_single_point.inp` | T1_v3 + neutral UPA (initial geometry only) |
| `complex_n9plus_single_point.inp` | T1_v3 + N9+ UPA (initial geometry only) |
| `interaction_energy_protocol.md` | E_int / deformation / BSSE protocol |
| `slurm/` | Slurm templates (not submitted) |
| `diagnostics/` | Phase 16 method-audit outputs (XC, REL_CUTOFF, D3 damping) |

## Verified method facts

- `TYPE DFTD3` in CP2K 2026.2 is **zero damping**, not BJ.  Phase 15 used
  `TYPE DFTD3`, so its label "D3(BJ)" is wrong.  The templates here use
  `TYPE DFTD3(BJ)` explicitly.
- The Phase 15 XC block (`&XC_FUNCTIONAL PBE` + `&PBE PARAMETRIZATION PBEsol`)
  was verified to reproduce the explicit PBEsol energy exactly on a water test.
- Zr TZV2P is **not** in `BASIS_MOLOPT`; it is in `BASIS_MOLOPT_UCL`
  (`TZV2P-MOLOPT-SR-GTH`).  The templates load both basis files.
- The template sections (`&SMEAR METHOD FERMI_DIRAC`, `TYPE DFTD3(BJ)`,
  `&FIXED_ATOMS LIST`, top-level `&VIBRATIONAL_ANALYSIS`) were syntax-validated
  on a water molecule at 50 Ry (exit 0).  The 250 Ry / 84-atom T1 job was
  **not** run locally.
- The local 16 GB WSL1 environment could not run the additional 50 Ry T1
  variants (mmap errno 12); the Phase 15 50/60 Ry outputs remain the only
  diagnostic T1 points.
"""
    (OUT / "README.md").write_text(readme, encoding="utf-8")

    # Slurm templates
    sl = OUT / "slurm"
    sl.mkdir(exist_ok=True)
    jobs = {
        "t1_single_point.slurm": ("t1_single_point", 32, 128, "24:00:00"),
        "t1_geo_opt.slurm": ("t1_geo_opt", 32, 128, "72:00:00"),
        "t1_frequency.slurm": ("t1_frequency", 64, 256, "120:00:00"),
        "upa_qm.slurm": ("upa_n9plus_energy", 8, 32, "04:00:00"),
        "complex_single_point.slurm": ("complex_n9plus_single_point", 64, 256, "48:00:00"),
    }
    for fn, (inp, ntasks, mem, wall) in jobs.items():
        text = f"""#!/bin/bash
#SBATCH --job-name={inp}
#SBATCH --nodes=1
#SBATCH --ntasks={ntasks}
#SBATCH --cpus-per-task=2
#SBATCH --mem={mem}G
#SBATCH --time={wall}
#SBATCH --output=%x-%j.out
#SBATCH --error=%x-%j.err
# Phase 16 template - replace the module/partition/account lines for the target cluster.
# Do not submit until the T1 chemistry review and the DFT convergence gate are cleared.
set -euo pipefail
module purge
module load cp2k/2026.2-openmpi  # <-- replace with the verified cluster module
cd "${{SLURM_SUBMIT_DIR}}"
sha256sum {inp}.inp > {inp}.inp.sha256
srun cp2k.psmp -i {inp}.inp -o {inp}.out
rc=$?
echo "exit_code=$rc" > {inp}.exit_code
exit $rc
"""
        (sl / fn).write_text(text, encoding="utf-8")

    batch = """#!/bin/bash
#SBATCH --job-name=upa_t1_batch
#SBATCH --nodes=1
#SBATCH --ntasks=64
#SBATCH --cpus-per-task=2
#SBATCH --mem=256G
#SBATCH --time=72:00:00
#SBATCH --array=0-11
#SBATCH --output=%x-%A_%a.out
#SBATCH --error=%x-%A_%a.err
# Phase 16 batch template for 12 representative UPA-T1 complexes.
# Edit INPUTS to point at the selected, reviewed complex inputs.
set -euo pipefail
module purge
module load cp2k/2026.2-openmpi  # <-- replace
cd "${SLURM_SUBMIT_DIR}"
INPUTS=(complex_neutral_single_point.inp)
# Example once 12 inputs exist:
# INPUTS=(complex_neutral_00.inp complex_neutral_01.inp ... complex_n9plus_11.inp)
inp="${INPUTS[$SLURM_ARRAY_TASK_ID]}"
sha256sum "$inp" > "$inp.sha256"
srun cp2k.psmp -i "$inp" -o "${inp%.inp}.out"
rc=$?
echo "exit_code=$rc" > "${inp%.inp}.exit_code"
exit $rc
"""
    (sl / "batch_configurations.slurm").write_text(batch, encoding="utf-8")

    # index of generated files
    manifest = []
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and p.name not in ("template_manifest.json",):
            manifest.append({"path": str(p.relative_to(ROOT)).replace("\\", "/"),
                             "bytes": p.stat().st_size,
                             "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    (OUT / "template_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"n_files": len(manifest), "out": str(OUT)}, indent=2))


if __name__ == "__main__":
    main()
