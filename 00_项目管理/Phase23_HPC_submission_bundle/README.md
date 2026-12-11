# Phase 23 HPC submission bundle

**Status: prepared, not submitted.** Nothing in this directory is a result.
No remote job has been run; `force_convergence` is `WAIT_SMOKE_QC` by design.

## Files

| file | meaning |
|---|---|
| `job_manifest.csv` | the only registry: job id, group, input, input SHA, method, resources, prerequisite, status |
| `groups.csv` | group, initial status, prerequisite, required evidence |
| `excluded_registry.csv` | every Phase 22 input and its Phase 23 disposition |
| `force_criteria_pointer.json` | frozen Phase 22 criteria path + SHA (never edited) |
| `SHA256SUMS.csv` | every static file |
| `scripts/preflight_phase23.sh` | writes `preflight.json` on the target cluster |
| `scripts/run_phase23_one.sh` | runs one job, records SHAs/resources, refuses overwrite |
| `scripts/submit_phase23.py` | CSV manifest reader; dry-run by default; READY only |
| `scripts/setup_env.sh` | binary/data/threads environment |
| `scripts/submit_one_pbs.pbs` | PBS wrapper |

## Mandatory order

1. `cd scripts && ./preflight_phase23.sh` -> `preflight.json`
   (`status=PASS` requires the same 2026.2 version; anything else is
   `TARGET_BUILD_UNVERIFIED` and blocks 46-atom jobs).
2. `python3 submit_phase23.py --group smoke_test` (dry run).
3. `python3 submit_phase23.py --group smoke_test --submit`.
4. Copy `*.out`, `*.exit_code`, `*.resources`, `*.jobmeta.json` back and run
   `phase23_hpc_gate.py smoke-qc --scope TARGET_CLUSTER`, then promote:
   `phase23_hpc_bundle.py --promote force_convergence --evidence qc/smoke_qc.json`.
5. Only then submit `force_convergence`, run `phase23_force_compare.py`, build
   `cutoff_force_qc.json` and promote `optimizer_screen`.
6. Screen inputs are generated **after** the cutoff QC passes:
   `phase23_build_upa_inputs.py --cutoff <validated>`; then rebuild/extend the
   bundle through `phase23_hpc_bundle.py --promote ... --evidence ...`.

A free-text reason cannot promote anything: promotion requires an evidence file
whose SHA-256 is written into `promotion_log.jsonl`.

## Hard rules

* Never run two 46-atom jobs concurrently on a 32 GB node.
* Never overwrite an existing `.out`.
* Never edit `job_manifest.csv` by hand; use `phase23_hpc_bundle.py`.
* Never treat `PROCESS_COMPLETED` as a scientific PASS; the resources file
  records `scientific_state` separately.
* `RSS_UNAVAILABLE` is kept as recorded; it is never replaced by a guess.
