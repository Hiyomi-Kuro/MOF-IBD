# Phase 21 HPC submission bundle

**Status:** prepared, not submitted. No remote allocation has been obtained and
no job in this bundle has produced a `.out` file.

## Why this bundle exists

The local WSL1 machine has 15.8 GB physical memory. Phase 20 measured 8.70 GB
peak RSS for the 46-atom UPA at 250 Ry and 10.11 GB at 300 Ry (both before the
1.5-2 GB safety band). The Phase 21 gate therefore refuses to launch the 300 Ry
UPA optimisation, 300 Ry force, 300 Ry improper anchors or fused-ring scan on
this machine. The inputs are preserved here for a machine with enough memory.

## Contents

- `inputs/upa_optimizers/` - five single-factor optimizer candidates plus one
  200-step production candidate, all at 300 Ry.
- `inputs/force300/` - 300 Ry ENERGY_FORCE on exactly the Phase 20 force250
  geometry.
- `inputs/improper_anchors/` - signed -30/-5/0/+30 deg, 300 Ry.
- `inputs/fused_ring_scan/` - 13-point rigid scan of the fused aromatic
  improper 19-18-20-27 (C12-N3-C13-N6), 300 Ry, input only.
- `scripts/` - serial SLURM and PBS runners and an environment template.
- `job_manifest.csv` - one row per input with a resource request.

## Required software

- CP2K 2026.2 (the local binary is `CP2K version 2026.2`, revision `7bdc449`;
  binary SHA-256 `a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4`).
- The CP2K data directory containing `BASIS_MOLOPT`, `BASIS_MOLOPT_UCL`,
  `GTH_POTENTIALS`, `dftd3.dat`.
- 8 MPI/OpenMP threads per job is the reference; memory request 32-64 GB.

**WFN note (verified on this binary):** requesting the WFN restart at every SCF
step (`&SCF &PRINT &RESTART ON &EACH &QS_SCF 1`) crashes CP2K 2026.2 in
`write_mo_set_to_restart`. The inputs here use `&RESTART ON` without `&EACH`,
which writes the WFN at the end and exits normally. Do not "optimise" this back
to per-SCF writes without a new validation.

## How to run

1. Edit `scripts/setup_env.sh` for the local CP2K module/binary.
2. `cd scripts && ./submit_all_slurm.sh` (or `submit_all_pbs.sh`).
3. Keep one job per node; never run two 300 Ry jobs concurrently on a 32 GB
   node.
4. Copy each `.out`, `.exit_code`, `.resources`, `-pos-1.xyz`, `-1.restart`,
   `-BFGS.Hessian` and any `-RESTART.wfn` back with the same names.

## Acceptance (must all hold)

- `GEOMETRY OPTIMIZATION COMPLETED` is present.
- `OPT| Maximum step size`, `RMS step size`, `Maximum gradient`, `RMS gradient`
  are all present and each is <= its printed convergence limit.
- `phase21_collect_cp2k.py` returns `OK_GEO_OPT`, not `OK_ENERGY`.
- For the force job, the 300 Ry output contains a complete
  `FORCES| Atomic forces` table for all 46 atoms.
- For the improper anchors, all four are `OK_ENERGY`, SCF converged, geometry
  unchanged, and the input geometry matches the Phase 20 point with the same
  signed deviation.
- Do not describe a submitted-but-not-finished job as a result.
