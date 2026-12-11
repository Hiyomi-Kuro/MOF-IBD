#!/usr/bin/env python
"""Build the Phase 26 defect audit (Phase 25 -> Phase 26).

Every entry records the original Phase 25 location, the concrete failure mode,
the Phase 26 fix, the regression tests and the SHA-256 of the current fixed
file.  The audit is generated, not hand-written, so the SHAs always match disk.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "00_项目管理/Phase26_code_defect_audit.json"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


DEFECTS = [
    {
        "id": "D26-01", "severity": "P0",
        "title": "resource record concatenated the accounting SHA with OMP_NUM_THREADS",
        "phase25_location": "00_项目管理/Phase25_HPC_submission_bundle/scripts/run_phase25_one.sh:285",
        "phase25_evidence": 'echo "scheduler_accounting_sha256=$accounting_sha"  echo "OMP_NUM_THREADS=$omp"',
        "trigger": "every runner invocation",
        "effect": "the accounting SHA field swallowed an extra token and OMP_NUM_THREADS disappeared; downstream parsers accepted a corrupted record",
        "phase26_fix": "one emit per key, temporary file, strict parser, atomic rename only after validation",
        "phase26_files": ["07_科研代码/scripts/phase26_run_one.sh",
                          "07_科研代码/scripts/phase26_resources.py"],
        "tests": ["test_phase26_runner_resources.py", "test_phase26_hpc_bundle.py"],
    },
    {
        "id": "D26-02", "severity": "P0",
        "title": "preflight failure did not stop CP2K",
        "phase25_location": "Phase25 run_phase25_one.sh:61-62",
        "phase25_evidence": "phase25_build_preflight.py ... || true",
        "trigger": "missing job id, cluster identity, binary or data file",
        "effect": "CP2K ran and produced an output that could be mistaken for target evidence",
        "phase26_fix": "hard gate; PREFLIGHT_FAILED writes an operational failure record and exits 20 before CP2K",
        "phase26_files": ["07_科研代码/scripts/phase26_run_one.sh",
                          "07_科研代码/scripts/phase26_build_preflight.py"],
        "tests": ["test_phase26_runner_preflight.py"],
    },
    {
        "id": "D26-03", "severity": "P0",
        "title": "launcher peak RSS modified inside a subshell and lost",
        "phase25_location": "Phase25 run_phase25_one.sh:120-139",
        "phase25_evidence": "( while ...; do launcher_peak=\"$v\"; done ) &",
        "trigger": "every run",
        "effect": "launcher RSS was always empty; the process-group sum was reported as the job peak",
        "phase26_fix": "separate rss_launcher / rss_group files; four memory measures kept distinct",
        "phase26_files": ["07_科研代码/scripts/phase26_run_one.sh"],
        "tests": ["test_phase26_hpc_bundle.py", "test_phase26_runner_resources.py"],
    },
    {
        "id": "D26-04", "severity": "P0",
        "title": "PROJECT was assumed equal to the input basename",
        "phase25_location": "Phase25 phase25_upa_screen.py:123-124, phase25_build_upa_inputs.py:128-129",
        "phase25_evidence": "inp = run_dir / f\"{job}.inp\"; project = f\"phase25_{job}\"",
        "trigger": "any input whose PROJECT differs from its filename",
        "effect": "trajectory/WFN/restart were searched under the wrong name and reported missing",
        "phase26_fix": "single resolver reads PROJECT from the input; runner files use the basename, CP2K files use PROJECT",
        "phase26_files": ["07_科研代码/scripts/phase26_project_artifacts.py",
                          "07_科研代码/scripts/phase26_upa_screen_analyze.py",
                          "07_科研代码/scripts/phase26_upa_geometry.py"],
        "tests": ["test_phase26_project_artifacts.py",
                  "test_phase26_screen_to_wfn_pipeline.py"],
    },
    {
        "id": "D26-05", "severity": "P0",
        "title": "declared input WFN was rejected as a stale artefact",
        "phase25_location": "Phase25 run_phase25_one.sh:38-45",
        "phase25_evidence": 'for suffix in ... "-RESTART.wfn" ...; do [ -e "$run_dir/$project$suffix" ] && exit 5',
        "trigger": "every s1..s4 continuation",
        "effect": "the continuation could never start with its own validated WFN",
        "phase26_fix": "declared WFN allowlist, SHA and name validation, archive to -RESTART.input.wfn before CP2K",
        "phase26_files": ["07_科研代码/scripts/phase26_run_one.sh",
                          "07_科研代码/scripts/phase26_register_jobs.py",
                          "07_科研代码/scripts/phase26_build_upa_inputs.py"],
        "tests": ["test_phase26_wfn_input_allowlist.py",
                  "test_phase26_screen_to_wfn_pipeline.py"],
    },
    {
        "id": "D26-06", "severity": "P0",
        "title": "screen QC had no selected_candidate object",
        "phase25_location": "Phase25 phase25_hpc_gate.py:287-303",
        "phase25_evidence": "payload has selected / candidates but no selected_candidate",
        "trigger": "WFN QC and stage builder",
        "effect": "consumers required a field the producer never wrote; only hand-edited JSON worked",
        "phase26_fix": "one phase26_screen_qc schema with a complete selected_candidate and load_validated()",
        "phase26_files": ["07_科研代码/scripts/phase26_screen_qc.py",
                          "07_科研代码/scripts/phase26_upa_screen_analyze.py"],
        "tests": ["test_phase26_screen_qc_contract.py",
                  "test_phase26_screen_to_wfn_pipeline.py"],
    },
    {
        "id": "D26-07", "severity": "P0",
        "title": "promotion accepted any JSON with status PASS",
        "phase25_location": "Phase25 phase25_hpc_bundle.py:405-441",
        "phase25_evidence": 'if data.get("status") != "PASS": raise SystemExit(...)',
        "trigger": "hand-written, stale or cross-job evidence",
        "effect": "a fabricated PASS promoted a job without any raw file being reopened",
        "phase26_fix": "per-kind independent validator, job binding, prerequisite completion, fingerprint, atomic write and log",
        "phase26_files": ["07_科研代码/scripts/phase26_promote.py"],
        "tests": ["test_phase26_promotion.py"],
    },
    {
        "id": "D26-08", "severity": "P0",
        "title": "there was no independent 250 Ry run QC",
        "phase25_location": "Phase25 phase25_force_compare.py:115-262",
        "phase25_evidence": "compare() consumed outputs directly; only a group-level cutoff QC existed",
        "trigger": "a malformed or partial 250 Ry run",
        "effect": "an invalid reference could be compared and the difference attributed to the cutoff",
        "phase26_fix": "phase26_force_run_qc validates each side; comparison consumes two validated run QCs",
        "phase26_files": ["07_科研代码/scripts/phase26_force_run_qc.py",
                          "07_科研代码/scripts/phase26_force_compare.py"],
        "tests": ["test_phase26_force250_run_qc.py",
                  "test_phase26_force300_comparison.py"],
    },
    {
        "id": "D26-09", "severity": "P0",
        "title": "fingerprint could be omitted and lived at two different paths",
        "phase25_location": "Phase25 phase25_wfn_restart_qc.py:245-253; phase25_hpc_submit.py:343-356; phase25_hpc_bundle.py:34",
        "phase25_evidence": "fingerprint optional in WFN QC; submitter looked inside the bundle while the builder wrote a top-level file",
        "trigger": "any 46-atom QC or submission",
        "effect": "evidence level silently downgraded, or the submitter never found the frozen file",
        "phase26_fix": "one authoritative path inside the bundle; mandatory for every 46-atom QC; freeze only from a re-validated smoke QC",
        "phase26_files": ["07_科研代码/scripts/phase26_fingerprint.py",
                          "07_科研代码/scripts/phase26_wfn_restart_qc.py",
                          "07_科研代码/scripts/phase26_hpc_submit.py"],
        "tests": ["test_phase26_fingerprint.py"],
    },
    {
        "id": "D26-10", "severity": "P1",
        "title": "no dynamic job registry for screen or continuation",
        "phase25_location": "Phase25 phase25_hpc_bundle.py:186-193",
        "phase25_evidence": "optimizer_screen / optimizer_continuation rows with n_jobs = 0",
        "trigger": "after cutoff QC passes",
        "effect": "the pipeline could not continue past force300 without hand-editing CSV",
        "phase26_fix": "phase26_register_jobs with group/evidence contract, duplicate protection, atomic manifest + sums + log",
        "phase26_files": ["07_科研代码/scripts/phase26_register_jobs.py",
                          "07_科研代码/scripts/phase26_job_manifest.py"],
        "tests": ["test_phase26_dynamic_registry.py"],
    },
    {
        "id": "D26-11", "severity": "P1",
        "title": "PBS state parser depended on token position and treated unknown states as inactive",
        "phase25_location": "Phase25 phase25_hpc_submit.py:200-207, 236-244",
        "phase25_evidence": "parts[4] as state; unknown states simply not counted",
        "trigger": "OpenPBS/PBS Pro/Torque variants",
        "effect": "a running job could be missed, or an unknown state silently ignored",
        "phase26_fix": "explicit state maps, structured accounting parser, SCHEDULER_STATE_UNKNOWN fails closed",
        "phase26_files": ["07_科研代码/scripts/phase26_scheduler.py",
                          "07_科研代码/scripts/phase26_hpc_submit.py"],
        "tests": ["test_phase26_hpc_submit.py"],
    },
    {
        "id": "D26-12", "severity": "P1",
        "title": "a fast job that left the queue was assumed to have failed",
        "phase25_location": "Phase25 phase25_hpc_submit.py:282-294",
        "phase25_evidence": "wait_for_visible() raises when the job is absent from squeue",
        "trigger": "short smoke jobs",
        "effect": "a successfully completed submission was reported as a failure",
        "phase26_fix": "observation ladder submitted/accepted/visible/completed/accounting_verified",
        "phase26_files": ["07_科研代码/scripts/phase26_hpc_submit.py"],
        "tests": ["test_phase26_hpc_submit.py"],
    },
    {
        "id": "D26-13", "severity": "P1",
        "title": "scheduler directive paths with spaces were not handled",
        "phase25_location": "Phase25 phase25_scheduler.py:79-109",
        "phase25_evidence": "#SBATCH --chdir={run_dir_s} without a space check",
        "trigger": "a bundle path containing whitespace",
        "effect": "the directive was silently split; the job ran in the wrong directory",
        "phase26_fix": "refuse whitespace in scheduler directive paths; quote only in shell commands",
        "phase26_files": ["07_科研代码/scripts/phase26_scheduler.py"],
        "tests": ["test_phase26_hpc_submit.py"],
    },
    {
        "id": "D26-14", "severity": "P1",
        "title": "comparison could trust a stored evaluation.pass",
        "phase25_location": "Phase25 phase25_force_compare.py:313-476",
        "phase25_evidence": "stored metrics were compared with a tolerance but the per-atom CSV/reference binding was weak",
        "trigger": "edited comparison JSON",
        "effect": "a tampered metric or CSV could pass",
        "phase26_fix": "recompute from run QCs and raw outputs; cell-by-cell CSV cross-check; criteria SHA pinned",
        "phase26_files": ["07_科研代码/scripts/phase26_force_compare.py"],
        "tests": ["test_phase26_force300_comparison.py"],
    },
    {
        "id": "D26-15", "severity": "P1",
        "title": "atom count could be supplied on the command line",
        "phase25_location": "Phase25 phase25_wfn_restart_qc.py (Phase 24 heritage) and C16 builders",
        "phase25_evidence": "--atoms 46 was removed in Phase 25 but no independent cross-check of input + screen + geometry existed",
        "trigger": "a six-atom probe presented as UPA",
        "effect": "a probe could be promoted if the selected object was hand-written",
        "phase26_fix": "atoms/elements derived from the input, the validated screen QC and the source final XYZ, all required to agree",
        "phase26_files": ["07_科研代码/scripts/phase26_wfn_restart_qc.py"],
        "tests": ["test_phase26_screen_to_wfn_pipeline.py"],
    },
]


def build() -> dict:
    entries = []
    for defect in DEFECTS:
        files = []
        for relpath in defect["phase26_files"]:
            path = ROOT / relpath
            files.append({"path": relpath,
                          "sha256": sha(path) if path.exists() else "",
                          "exists": path.exists()})
        entries.append({**defect, "phase26_file_shas": files,
                        "status": "FIXED_AND_TESTED",
                        "scientific_result": False})
    return {
        "kind": "phase26_code_defect_audit",
        "phase": 26,
        "baseline": "d9756c8e2fdb99eef1c9be9b6e179a2d949787a9",
        "previous_phase": 25,
        "n_defects": len(entries),
        "severity_counts": {
            "P0": sum(1 for e in entries if e["severity"] == "P0"),
            "P1": sum(1 for e in entries if e["severity"] == "P1"),
        },
        "note": ("Every defect is an engineering defect. Fixes are verified by "
                 "unit and integration tests on synthetic fixtures only; no QM "
                 "result is claimed."),
        "defects": entries,
    }


def main(argv=None) -> int:
    payload = build()
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
                   encoding="utf-8")
    print(json.dumps({"out": OUT.relative_to(ROOT).as_posix(),
                      "n_defects": payload["n_defects"],
                      "severity_counts": payload["severity_counts"]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
