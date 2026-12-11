# Phase 26 HPC submission bundle

**Status: prepared, not submitted.** Nothing here is a scientific result. No
remote job has been run. Later jobs are `WAIT_*` and become `READY` only after
the preceding evidence passes an independent validator.

## What changed from Phase 25

| Phase 25 defect | Phase 26 |
|---|---|
| resource line concatenated `OMP_NUM_THREADS` into the accounting SHA | one key per line, validated, atomic install |
| preflight failure did not stop CP2K (`|| true`) | `PREFLIGHT_FAILED`, exit 20, no CP2K |
| launcher RSS lost in a subshell | file-based sampling; four separate memory measures |
| PROJECT assumed equal to the input basename | one resolver; PROJECT read from the input |
| declared input WFN rejected as a stale artefact | explicit allowlist + input archive |
| screen QC had no `selected_candidate` | one `phase26_screen_qc` schema |
| promotion trusted `status == PASS` | independent validators reopen raw files |
| no 250 Ry run QC | `phase26_force_run_qc` for each side |
| fingerprint could be omitted | mandatory for every 46-atom QC |
| no dynamic job registry | `phase26_register_jobs` with prerequisites |
| verifier/submitter fingerprint paths differed | one authoritative path |

## Files

| file | meaning |
|---|---|
| `job_manifest.csv` | registry: job, group, PROJECT, run dir, input SHA, method, resources, prerequisite, evidence kind, status |
| `groups.csv` | group prerequisite / evidence-kind contract |
| `SHA256SUMS.csv` | every static file |
| `force_criteria_pointer.json` | frozen Phase 22 criteria path + SHA |
| `scripts/setup_env.sh` | CP2K binary/data/threads/scheduler identity |
| `scripts/preflight_phase26.sh` | on-node preflight wrapper |
| `scripts/phase26_build_preflight.py` | job-bound build record (fail closed) |
| `scripts/run_phase26_one.sh` | runner; allowlisted WFN, validated resources |
| `scripts/phase26_project_artifacts.py` | PROJECT/basename resolver |
| `scripts/phase26_resources.py` | strict resource parser |
| `scripts/phase26_final_frame.py` | strict single-frame extractor |
| `scripts/phase26_scheduler.py` | Slurm/PBS renderer, state classifier |
| `scripts/phase26_job_manifest.py` | atomic manifest / sums / log |
| `scripts/submit_phase26.py` | argv-only submitter, dry-run by default |
| `scripts/phase26_verify_bundle.py` | independent verifier (shipped here) |

## Mandatory order

1. `python3 scripts/phase26_verify_bundle.py --bundle .` -> `ok: true`.
2. Dry-run: `python3 scripts/submit_phase26.py --group smoke_test`.
3. Submit smoke, retrieve the run directory, then locally:
   `phase26_hpc_gate.py smoke-qc ...` -> `phase26_fingerprint.py freeze ...`
   (writes `target_build_fingerprint.json` **in this bundle**).
4. `phase26_promote.py --bundle . --job-id force250_reference --evidence qc/smoke_qc.json`.
5. Submit `force250_reference`; run `phase26_force_run_qc.py qc ...`.
6. Promote `force300` with the 250 run QC; submit; run the 300 run QC; then
   `phase26_force_compare.py compare ...` and `qc ...`.
7. Register the four screen jobs with `phase26_register_jobs.py`, submit,
   analyse, build `phase26_screen_qc`, promote `production_s1`.
8. Repeat WFN QC -> next stage. A converged stage stops the chain.

## Hard rules

* Never run two 46-atom jobs concurrently; `max_concurrent` defaults to 1.
* Never reuse a run directory or register a duplicate PROJECT.
* Never treat a login-node preflight as target evidence.
* Never compare two different target builds and attribute the difference to cutoff.
* `RSS_UNAVAILABLE` and `PROCESS_GROUP_VMHWM_SUM_UPPER_BOUND` are recorded as such.
* `PROCESS_COMPLETED` is not a scientific PASS.
* Bundle paths must not contain spaces (scheduler directive paths cannot be quoted).

## Required user input (not stored here)

HPC login host, scheduler type (Slurm/PBS), account, partition/queue,
allocation, available CPUs/memory, CP2K binary path and data directory, and an
explicit remote-compute authorisation. Do not put passwords or private keys in
this bundle.
