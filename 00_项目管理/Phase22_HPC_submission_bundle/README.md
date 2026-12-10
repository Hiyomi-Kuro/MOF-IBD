# Phase 22 HPC submission bundle

**Status: prepared, NOT submitted.**  No remote allocation exists and no job in
this bundle has produced an `.out` file.  Nothing here is a result.

## Provenance

Built by `07_科研代码/scripts/phase22_hpc_bundle.py` from an explicit allowlist,
staged and verified with `phase22_verify_bundle.py`, then moved into place.
The Phase 21 bundle is untouched.

## Job groups

| group | initial state | prerequisite | contents |
|---|---|---|---|
| `smoke_test` | READY | NONE | 6-atom water dimer ENERGY_FORCE at 300 Ry |
| `force_convergence` | READY | NONE | 46-atom 300 Ry ENERGY_FORCE on the force250 geometry |
| `optimizer_screen` | WAIT_FORCE_QC | force_convergence | 20-step A-D candidates |
| `optimizer_continuation` | WAIT_SCREEN | optimizer_screen | generated only from a finished screen job |
| `improper_C16` | WAIT_GEOMETRY | optimizer_continuation | corrected 24-26-25-46 scan |
| `improper_C17` | WAIT_METHOD_VALIDATION | restraint_validation | no inputs until a method is validated |

Only `job_manifest.csv` rows with `status == READY` are submitted, and the
submit scripts refuse wildcards.  `excluded_registry.csv` lists every Phase 21
bundle input with its disposition (two FIRE orphans, 13 invalid fused-ring
scans, the 200-step production candidate, ...).

## Mandatory order

1. `cd scripts && ./preflight_phase22.sh` - records CP2K version, binary SHA,
   data-directory files and whether the version matches the local 2026.2.
2. `./submit_phase22_slurm.sh --group smoke_test --submit` (after a dry run).
3. Copy the smoke `.out`, `.exit_code`, `.resources`, `.jobmeta.json` back and
   verify SCF, the FORCES table and the resource fields.
4. Only then `--group force_convergence`.
5. Freeze/report the 250 vs 300 Ry force comparison; only a PASS promotes
   `optimizer_screen`.

## Resource record

`run_phase22_one.sh` writes one `.resources` file per job with: job_id,
hostname, full CP2K version, binary path+SHA256, CP2K_DATA_DIR, input/output
SHA256, start/finish UTC, wall seconds, measured peak RSS (or
`RSS_UNAVAILABLE`), RSS source (`/usr/bin/time -v` or `RSS_UNAVAILABLE`),
OMP_NUM_THREADS, allocated CPUs/memory, SCF block count, exit code and
scheduler state.  CP2K's "Estimated peak process memory" is never used as RSS.

## Hard rules

* Never run two 46-atom 300 Ry jobs on a 32 GB node.
* Never submit a `WAIT_*` row by editing the status by hand; rebuild the bundle
  with the documented promotion flag and record why.
* Never overwrite an existing `.out`.
* Never treat a submitted-but-unfinished job as a result.
