# Phase 24 HPC submission bundle

**Status: prepared, not submitted.** Nothing here is a result. No remote job has
been run; `force_convergence` is `WAIT_SMOKE_QC` by design.

## What changed from Phase 23

| Phase 23 | Phase 24 |
|---|---|
| `--scope TARGET_CLUSTER` | scope derived from `preflight.json` + run record |
| group-level promotion | per-job promotion (`--job-id`) |
| `subprocess.run(..., shell=True)` | argv list, `shell=False` |
| fake `--max-concurrent` | real `squeue`/`qstat` poll, fail closed |
| `.out` reuse check | seven runtime artefacts block a restart |
| launcher RSS | scheduler/cgroup/tree scopes, launcher separated |
| trajectory path as "final XYZ" | single-frame `final_last_frame.xyz` |

## Files

| file | meaning |
|---|---|
| `job_manifest.csv` | the only registry: job, group, project, run dir, input SHA, method, resources, status |
| `groups.csv` | group, initial status, prerequisite, required evidence |
| `excluded_registry.csv` | every Phase 23 input and its Phase 24 disposition |
| `force_criteria_pointer.json` | frozen Phase 22 criteria path + SHA (never edited) |
| `SHA256SUMS.csv` | every static file |
| `scripts/preflight_phase24.sh` | writes `preflight.json` on the target cluster |
| `scripts/run_phase24_one.sh` | runs one job in its own directory, records SHAs/resources |
| `scripts/submit_phase24.py` | argv-only submitter, dry-run by default |
| `scripts/setup_env.sh` | binary/data/threads/mode environment |
| `scripts/submit_one_pbs.pbs` | PBS wrapper |

## Mandatory order

1. `cd scripts && ./preflight_phase24.sh` -> `preflight.json` (`status=PASS`).
2. `python3 submit_phase24.py --group smoke_test` (dry run; inspect the argv).
3. `python3 submit_phase24.py --group smoke_test --submit`.
4. Copy `*.out *.exit_code *.resources *.jobmeta.json *.stderr` back, then
   `phase24_hpc_gate.py smoke-qc --input ... --job-id ... --preflight ...`.
5. `phase24_hpc_bundle.py --promote-group force_convergence --job-id force300 --evidence qc/smoke_qc.json`.
6. Submit `force_convergence`, run `phase24_force_compare.py compare`, then
   `phase24_hpc_gate.py force-qc`.
7. Screen inputs are built only after the cutoff QC passes:
   `phase24_build_upa_inputs.py screen --cutoff <validated>`.

A free-text reason cannot promote anything: promotion needs an evidence file
whose SHA-256 is written into `promotion_log.jsonl`.

## Hard rules

* Never run two 46-atom jobs concurrently (the submitter forces 1 unless an
  explicit node-memory proof is supplied).
* Never reuse a run directory.
* Never edit `job_manifest.csv` by hand; use `phase24_hpc_bundle.py`.
* `RSS_UNAVAILABLE` / `LAUNCHER_ONLY_NOT_JOB_LEVEL` are kept as recorded.
* Never treat `PROCESS_COMPLETED` as a scientific PASS.
