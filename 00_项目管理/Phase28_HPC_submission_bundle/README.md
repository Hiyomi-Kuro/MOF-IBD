# Phase 28 HPC submission bundle

**Status: prepared, not submitted.** Nothing here is a scientific result. No
remote job has been run. Later jobs are `WAIT_*` and become `READY` only after
the preceding evidence passes an independent validator.

## What changed from Phase 26 (engineering only)

| Phase 27 finding | Phase 28 |
|---|---|
| F27-01 dry-run created `jobs/`, `runs/`, `.script.sha256` in the published bundle | dry-run is side-effect free; scripts stay in memory unless `--emit-plan OUTSIDE_DIR` is given |
| F27-02 evidence JSON rejected UTF-8 BOM with a traceback | `phase28_evidence` reads UTF-8 and UTF-8 BOM, hashes the original bytes, fails closed with a printable reason |
| verifier tolerated runtime artefacts by design | strict publication state: any `runs/`, `jobs/`, `qc/`, `__pycache__/` is a verification failure (`--allow-runtime` only for post-run audits) |
| generated script SHA only recorded | both schedulers are rendered twice and must be byte-identical |

**No input, cutoff, criterion, resource request or evidence schema changed.**
The three `.inp` files are byte-identical to the frozen Phase 26 inputs, so
`input_sha256` matches the Phase 26 manifest. The evidence kinds and resource
keys remain `phase26_*` on purpose: the Phase 26 independent validators stay in
force and Phase 28 runs remain comparable with Phase 26/27 records.

## Files

| file | meaning |
|---|---|
| `job_manifest.csv` | registry: job, group, PROJECT, run dir, input SHA, method, resources, prerequisite, evidence kind, status |
| `groups.csv` | group prerequisite / evidence-kind contract |
| `SHA256SUMS.csv` | every static file |
| `force_criteria_pointer.json` | frozen Phase 22 criteria path + SHA |
| `target_build_fingerprint.json` | PENDING until a real smoke QC freezes it |
| `scripts/setup_env.sh` | CP2K binary/data/threads/scheduler identity |
| `scripts/preflight_phase28.sh` | on-node preflight wrapper |
| `scripts/phase28_build_preflight.py` | job-bound build record (fail closed) |
| `scripts/run_phase28_one.sh` | runner; allowlisted WFN, validated resources |
| `scripts/phase26_project_artifacts.py` | PROJECT/basename resolver (inherited) |
| `scripts/phase26_resources.py` | strict resource parser (inherited) |
| `scripts/phase26_final_frame.py` | strict single-frame extractor (inherited) |
| `scripts/phase28_scheduler.py` | Slurm/PBS renderer, state classifier |
| `scripts/phase28_job_manifest.py` | inherited atomic manifest / sums / log |
| `scripts/phase28_evidence.py` | BOM-tolerant evidence JSON reader |
| `scripts/submit_phase28.py` | argv-only submitter, pure dry-run by default |
| `scripts/phase28_verify_bundle.py` | independent strict verifier (shipped) |

## Mandatory order

1. `python3 scripts/phase28_verify_bundle.py --bundle .` -> `ok: true`
   (and `runtime_artifacts_tolerated: []`).
2. Dry-run: `python3 scripts/submit_phase28.py --group smoke_test`
   (no file is created; optionally `--emit-plan /tmp/phase28_dryrun`).
3. Submit smoke, retrieve the run directory, then locally:
   `phase26_hpc_gate.py smoke-qc ...` -> `phase26_fingerprint.py freeze ...`
   (writes `target_build_fingerprint.json` **in this bundle**).
4. `phase26_promote.py --bundle . --job-id force250_reference --evidence qc/smoke_qc.json`.
5. Submit `force250_reference`; run `phase26_force_run_qc.py qc ...`.
6. Promote `force300` with the 250 run QC; submit; run the 300 run QC; then
   `phase26_force_compare.py compare ...` and `qc ...`.
7. Register the four screen jobs with `phase26_register_jobs.py`, submit,
   analyse with `phase26_upa_screen_analyze.py`, build `phase26_screen_qc`.
   **Phase 28 stops after a real screen QC; s1-s4 belong to Phase 29.**
8. After any real run, audit with `--allow-runtime`; never publish that copy.

## Hard rules

* Never run two 46-atom jobs concurrently; `max_concurrent` defaults to 1.
* Never reuse a run directory or register a duplicate PROJECT.
* Never treat a login-node preflight as target evidence.
* Never compare two different target builds and attribute the difference to cutoff.
* `RSS_UNAVAILABLE` and `PROCESS_GROUP_VMHWM_SUM_UPPER_BOUND` are recorded as such.
* `PROCESS_COMPLETED` is not a scientific PASS.
* Bundle paths must not contain spaces (scheduler directive paths cannot be quoted).
* A dry-run must never change the bundle; a published bundle must contain no
  `runs/`, `jobs/`, `qc/` or `__pycache__/`.

## Required user input (not stored here)

HPC login host, scheduler type (Slurm/PBS), account, partition/queue,
allocation, available CPUs/memory, CP2K binary path and data directory, and an
explicit remote-compute authorisation (per job class). Do not put passwords or
private keys in this bundle.
