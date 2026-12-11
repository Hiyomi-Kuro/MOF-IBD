# Phase 25 HPC submission bundle

**Status: prepared, not submitted.** Nothing here is a scientific result. No
remote job has been run. `force250_reference` and `force300` are `WAIT_*` by
design and become `READY` only after the preceding QC passes.

## What changed from Phase 24

| Phase 24 defect | Phase 25 |
|---|---|
| submitter imported a verifier missing from the bundle | `scripts/phase25_verify_bundle.py` is shipped inside the bundle |
| relative `--chdir`, no run directory | absolute paths; run dir created before render |
| PBS script never `cd`-ed to the run dir | absolute `cd`, `-d`, scalar-only `-v` |
| login-node hostname compared with compute-node hostname | job-bound preflight + frozen build fingerprint |
| no 250 Ry reference job | `force250_reference` is a first-class manifest job |
| CSV used the historical reference | CSV uses the re-run reference and is cross-checked |
| one `wfn_sha256` for input and output | separate `input_wfn_*` / `output_wfn_*` |
| trajectory SHA written as `final_xyz_sha256` | independent last-frame extraction |
| PBS `C` counted as active | completed states are never active |

## Files

| file | meaning |
|---|---|
| `job_manifest.csv` | registry: job, group, project, run dir, input SHA, method, resources, status |
| `groups.csv` | group status/prerequisite/evidence |
| `SHA256SUMS.csv` | every static file |
| `force_criteria_pointer.json` | frozen Phase 22 criteria path + SHA |
| `scripts/setup_env.sh` | CP2K binary/data/threads/mode |
| `scripts/preflight_phase25.sh` | on-node preflight wrapper |
| `scripts/phase25_build_preflight.py` | job-bound build record |
| `scripts/run_phase25_one.sh` | runner; archives input WFN, extracts final frame |
| `scripts/phase25_final_frame.py` | strict single-frame extractor |
| `scripts/phase25_scheduler.py` | absolute-path Slurm/PBS renderer |
| `scripts/submit_phase25.py` | argv-only submitter, dry-run by default |
| `scripts/phase25_verify_bundle.py` | independent verifier (shipped here) |

## Mandatory order

1. `python3 scripts/phase25_verify_bundle.py --bundle .` -> `ok: true`.
2. Inspect: `python3 scripts/submit_phase25.py --group smoke_test`.
3. Submit: `python3 scripts/submit_phase25.py --group smoke_test --submit`.
4. Retrieve the run directory, then locally:
   `phase25_hpc_gate.py smoke-qc ...` and `freeze-fingerprint ...`.
5. Promote `force250_reference` with the smoke QC evidence; submit it; run
   `phase25_hpc_gate.py force-qc` using a 250/250 self-check or the reference
   validation, then promote `force300`.
6. Submit `force300`; compare with `phase25_force_compare.py compare
   --reference-rerun ... --candidate ... --fingerprint ... --detail ...`.
7. `phase25_force_compare.py qc` must PASS before any screen input is built.

## Hard rules

* Never run two 46-atom jobs concurrently; `max_concurrent` defaults to 1.
* Never reuse a run directory; project-prefixed artefacts block a restart.
* Never treat a login-node preflight as target evidence.
* Never compare two different target builds and attribute the difference to cutoff.
* `RSS_UNAVAILABLE` and `PROCESS_GROUP_VMHWM_SUM_UPPER_BOUND` are recorded as such.
* `PROCESS_COMPLETED` is not a scientific PASS.

## Required user input (not stored here)

HPC login host, scheduler type (Slurm/PBS), account, partition/queue,
allocation, available CPUs/memory, CP2K binary path and data directory, and an
explicit remote-compute authorisation. Do not put passwords or private keys in
this bundle.
