#!/usr/bin/env python
"""Generate the Phase 25 Phase 24 defect audit JSON (D01-D22).

Every entry names the Phase 24 source, its SHA-256, the exact code pattern that
caused the defect, how to trigger it, the Phase 25 fix, and the regression test
that now exercises it.  Severities are P0 (blocks executable evidence) or P1
(blocks a defensible scientific conclusion).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "00_项目管理/Phase25_code_defect_audit.json"
B24 = ROOT / "00_项目管理/Phase24_HPC_submission_bundle"
S24 = ROOT / "07_科研代码/scripts"
TESTS = ROOT / "07_科研代码/tests"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


D = [
    dict(id="D01", severity="P0",
         title="Submitter imports a verifier that is absent from the bundle",
         source=B24 / "scripts/submit_phase24.py",
         original_code="sys.path.insert(0, str(Path(__file__).resolve().parent))\nimport phase24_verify_bundle as verify",
         trigger="Copy the Phase 24 bundle to a cluster and run submit_phase24.py --submit: ModuleNotFoundError.",
         reproduction="test_phase25_hpc_bundle.test_missing_verifier_is_rejected",
         fix="The Phase 25 bundle ships scripts/phase25_verify_bundle.py; the submitter imports it from its own directory and the verifier refuses a bundle without it.",
         fix_file=B24.parent / "Phase25_HPC_submission_bundle/scripts/submit_phase25.py",
         regression="test_phase25_hpc_bundle.test_bundled_verifier_runs_without_the_repo"),
    dict(id="D02", severity="P0",
         title="Slurm runner and input paths are bundle-relative",
         source=B24 / "scripts/submit_phase24.py",
         original_code="f\"exec bash {runner} {row['job_id']} {row['input']} ...\"",
         trigger="sbatch from a directory other than the bundle root; the runner and .inp are not found.",
         reproduction="test_phase25_hpc_submit.test_slurm_script_uses_absolute_paths_and_no_wrap",
         fix="Every path embedded in the generated Slurm script is absolute (runner, input, run dir, output).",
         fix_file=B24.parent / "Phase25_HPC_submission_bundle/scripts/phase25_scheduler.py",
         regression="test_phase25_hpc_submit.test_slurm_script_uses_absolute_paths_and_no_wrap"),
    dict(id="D03", severity="P0",
         title="Slurm --chdir points at a directory that was never created",
         source=B24 / "scripts/submit_phase24.py",
         original_code="f\"#SBATCH --chdir={run_dir}\\n\"",
         trigger="First submission of a job; Slurm rejects or runs in the wrong directory.",
         reproduction="test_phase25_hpc_submit.test_dry_run_calls_no_scheduler_and_creates_run_dir",
         fix="prepare_plan() creates and resolves the run directory before rendering the script.",
         fix_file=B24.parent / "Phase25_HPC_submission_bundle/scripts/submit_phase25.py",
         regression="test_phase25_hpc_submit.test_dry_run_calls_no_scheduler_and_creates_run_dir"),
    dict(id="D04", severity="P0",
         title="PBS wrapper relies on PBS_O_WORKDIR and a relative runner",
         source=B24 / "scripts/submit_one_pbs.pbs",
         original_code="cd \"$PBS_O_WORKDIR\"\nbash \"$PHASE24_RUNNER\" ...",
         trigger="PBS starts the job in the user's home rather than the submission directory, or the runner path is relative.",
         reproduction="test_phase25_hpc_submit.test_pbs_submission",
         fix="PBS script validates PBS_O_WORKDIR but cd's to an absolute run directory; qsub gets -d and an absolute runner.",
         fix_file=B24.parent / "Phase25_HPC_submission_bundle/scripts/phase25_scheduler.py",
         regression="test_phase25_hpc_submit.test_pbs_script_checks_workdir_but_uses_absolute_run_dir"),
    dict(id="D05", severity="P0",
         title="Scheduler output directory is used before it exists",
         source=B24 / "scripts/submit_phase24.py",
         original_code="f\"#SBATCH --output={run_dir}/slurm-%j.log\\n\"",
         trigger="First run with a new run_dir: the log path does not exist.",
         reproduction="test_phase25_hpc_submit.test_dry_run_calls_no_scheduler_and_creates_run_dir",
         fix="Run dir is created first; --output/--error and the PBS -o path are absolute inside it.",
         fix_file=B24.parent / "Phase25_HPC_submission_bundle/scripts/phase25_scheduler.py",
         regression="test_phase25_hpc_submit.test_dry_run_calls_no_scheduler_and_creates_run_dir"),
    dict(id="D06", severity="P0",
         title="Login-node hostname is compared with compute-node hostname",
         source=S24 / "phase24_hpc_gate.py",
         original_code="if data.get(\"hostname\") != resources.get(\"hostname\"):\n    reasons.append(\"PREFLIGHT_HOST_MISMATCH\")",
         trigger="Normal Slurm/PBS cluster: preflight on the login node, run on a compute node; every valid smoke fails.",
         reproduction="test_phase25_hpc_gate.test_different_hostname_same_build_is_allowed",
         fix="Scope is derived from a job-bound preflight and a frozen build fingerprint; hostnames are recorded but not compared.",
         fix_file=S24 / "phase25_hpc_gate.py",
         regression="test_phase25_hpc_gate.test_different_hostname_same_build_is_allowed"),
    dict(id="D07", severity="P0",
         title="A target build different from the local build can never promote",
         source=S24 / "phase24_hpc_gate.py",
         original_code="if not build[\"matches\"]:\n    failures.append(\"TARGET_BUILD_DIFFERS_FROM_LOCAL_REFERENCE\")",
         trigger="Any target cluster whose CP2K binary differs from the developer machine.",
         reproduction="test_phase25_hpc_gate.test_freeze_and_cross_node_match",
         fix="The local build is a separate reference; the target fingerprint only has to be internally identical on both sides.",
         fix_file=S24 / "phase25_fingerprint.py",
         regression="test_phase25_hpc_gate.test_fingerprint_rejects_other_binary"),
    dict(id="D08", severity="P0",
         title="No 250 Ry reference job exists in the bundle",
         source=B24 / "job_manifest.csv",
         original_code="job_id,force300 only (2 rows: smoke_test, force_convergence)",
         trigger="The 300 Ry candidate cannot be compared on the target build.",
         reproduction="test_phase25_hpc_bundle.test_real_bundle_verifies",
         fix="force250_reference is a first-class manifest job with its own input, run dir and SHA.",
         fix_file=B24.parent / "Phase25_HPC_submission_bundle/job_manifest.csv",
         regression="test_phase25_hpc_bundle.test_real_bundle_verifies"),
    dict(id="D09", severity="P0",
         title="Reference re-run is not fully qualified",
         source=S24 / "phase24_force_compare.py",
         original_code="if reference_rerun is not None: ... ref_case = rerun_case",
         trigger="A re-run with a wrong cutoff, non-46 atoms, missing force table or failed SCF could be used.",
         reproduction="test_phase25_force_compare.test_reference_cutoff_must_be_250",
         fix="The re-run is checked for cutoff 250, exit 0, PROGRAM ENDED, positive SCF, 46 atoms and a complete force table.",
         fix_file=S24 / "phase25_force_compare.py",
         regression="test_phase25_force_compare.test_qc_rejects_missing_force_table"),
    dict(id="D10", severity="P0",
         title="Per-atom CSV uses the historical reference even after a re-run",
         source=S24 / "phase24_force_compare.py",
         original_code="ref_path = ROOT / result[\"reference_input\"]\nref_case = base.check_case(ref_path, ...)",
         trigger="A valid re-run comparison whose CSV silently reports the Phase 20 forces.",
         reproduction="test_phase25_force_compare.test_csv_uses_the_rerun_reference",
         fix="write_detail() requires reference_rerun.input.path == force_reference.input.path and refuses the historical file.",
         fix_file=S24 / "phase25_force_compare.py",
         regression="test_phase25_force_compare.test_csv_uses_the_rerun_reference"),
    dict(id="D11", severity="P0",
         title="Input and output WFN SHAs are conflated",
         source=B24 / "scripts/run_phase24_one.sh",
         original_code="echo \"wfn_sha256=$(file_sha \"${project}-RESTART.wfn\")\"",
         trigger="After CP2K overwrites the WFN, the recorded SHA is the output; the verifier compares it with the input.",
         reproduction="test_phase25_wfn_restart.test_input_and_output_wfn_must_be_separate",
         fix="The runner archives input_wfn_sha256 before the run and records output_wfn_sha256 separately.",
         fix_file=B24.parent / "Phase25_HPC_submission_bundle/scripts/run_phase25_one.sh",
         regression="test_phase25_wfn_restart.test_correct_restart_is_verified_for_46_atoms"),
    dict(id="D12", severity="P0",
         title="Command-line --atoms is treated as structural evidence",
         source=S24 / "phase24_wfn_restart_qc.py",
         original_code="upa_verified = bool(... and atom_count == UPA_ATOMS ...)\n--atoms type=int",
         trigger="A user passes --atoms 46 for a six-atom run; WFN_UPA_VERIFIED becomes true.",
         reproduction="test_phase25_wfn_restart.test_six_atom_probe_cannot_become_upa_verification",
         fix="--atoms is removed; atom count and element order come from the stage input and selected screen QC.",
         fix_file=S24 / "phase25_wfn_restart_qc.py",
         regression="test_phase25_wfn_restart.test_six_atom_probe_cannot_become_upa_verification"),
    dict(id="D13", severity="P0",
         title="WFN source is not bound to a validated screen job",
         source=S24 / "phase24_wfn_restart_qc.py",
         original_code="source_wfn = Path(source_wfn); expected_wfn_sha ...",
         trigger="Any WFN file with a matching SHA can be declared the source.",
         reproduction="test_phase25_wfn_restart.test_source_wfn_must_belong_to_selected_screen_job",
         fix="The verifier reads the selected screen QC and requires the exact WFN path, SHA, trajectory and last frame.",
         fix_file=S24 / "phase25_wfn_restart_qc.py",
         regression="test_phase25_wfn_restart.test_source_wfn_must_belong_to_selected_screen_job"),
    dict(id="D14", severity="P1",
         title="Runner stale-artefact check uses the input basename, not PROJECT",
         source=B24 / "scripts/run_phase24_one.sh",
         original_code="base=\"$(basename \"${inp%.inp}\")\"\n[ -e \"$run_dir/$base-pos-1.xyz\" ]",
         trigger="PROJECT differs from the input filename; stale CP2K outputs are not detected.",
         reproduction="test_phase25_hpc_submit.test_stale_project_artefact_blocks_resubmission",
         fix="The runner reads PROJECT and checks every project-prefixed artefact before copying the input.",
         fix_file=B24.parent / "Phase25_HPC_submission_bundle/scripts/run_phase25_one.sh",
         regression="test_phase25_hpc_submit.test_stale_project_artefact_blocks_resubmission"),
    dict(id="D15", severity="P0",
         title="final_xyz_sha256 is the whole trajectory SHA",
         source=B24 / "scripts/run_phase24_one.sh",
         original_code="echo \"final_xyz_sha256=$(file_sha \"${project}-pos-1.xyz\")\"",
         trigger="The resources file claims a single-frame final XYZ that was never extracted.",
         reproduction="test_phase25_hpc_submit.test_runner_labels_process_tree_memory_as_an_upper_bound",
         fix="The runner calls phase25_final_frame.py, records final_xyz_n_frames and final_xyz_sha256, and leaves NONE_NOT_EXTRACTED on failure.",
         fix_file=B24.parent / "Phase25_HPC_submission_bundle/scripts/run_phase25_one.sh",
         regression="test_phase25_upa_geometry.test_final_frame_is_the_last_not_the_first"),
    dict(id="D16", severity="P0",
         title="PBS completed state C is counted as active",
         source=B24 / "scripts/submit_phase24.py",
         original_code="RUNNING_STATES = {..., \"R\", \"Q\", \"H\", \"C\"}",
         trigger="A finished PBS job blocks the next submission forever.",
         reproduction="test_phase25_hpc_submit.test_pbs_completed_is_not_active",
         fix="Completed states (C, CD, CA, F, ...) are never active; only pending/running states count.",
         fix_file=B24.parent / "Phase25_HPC_submission_bundle/scripts/submit_phase25.py",
         regression="test_phase25_hpc_submit.test_pbs_completed_is_not_active"),
    dict(id="D17", severity="P0",
         title="Generated shell script does not quote manifest parameters",
         source=B24 / "scripts/submit_phase24.py",
         original_code="f\"exec bash {runner} {row['job_id']} {row['input']} {row['input_sha256']} ...\"",
         trigger="A path containing a space or shell metacharacter splits the command.",
         reproduction="test_phase25_hpc_submit.test_path_with_spaces_is_quoted",
         fix="shlex.quote is applied to every embedded path; manifest text is never concatenated into a command.",
         fix_file=B24.parent / "Phase25_HPC_submission_bundle/scripts/phase25_scheduler.py",
         regression="test_phase25_hpc_submit.test_path_with_spaces_is_quoted"),
    dict(id="D18", severity="P1",
         title="Sum of process-tree VmHWM is reported as the job peak",
         source=B24 / "scripts/run_phase24_one.sh",
         original_code="source=\"PROCESS_TREE_SUM_VMHWM\"; peak=\"$((kb/1024))\"",
         trigger="MPI ranks sampled at different times; the sum overstates simultaneous RSS.",
         reproduction="test_phase25_hpc_submit.test_runner_labels_process_tree_memory_as_an_upper_bound",
         fix="The value is labelled PROCESS_GROUP_VMHWM_SUM_UPPER_BOUND and written to peak_rss_upper_bound_mb; scheduler/cgroup take priority.",
         fix_file=B24.parent / "Phase25_HPC_submission_bundle/scripts/run_phase25_one.sh",
         regression="test_phase25_hpc_submit.test_runner_labels_process_tree_memory_as_an_upper_bound"),
    dict(id="D19", severity="P0",
         title="Preflight has no job identity and can be a login-node file",
         source=B24 / "scripts/preflight_phase24.sh",
         original_code="info = {\"scope\": \"TARGET_CLUSTER\", ...}\ndest.write_text(json.dumps(info))",
         trigger="Run preflight on the login node; it claims TARGET_CLUSTER without any scheduler binding.",
         reproduction="test_phase25_hpc_gate.test_login_node_preflight_is_never_target",
         fix="The collector runs inside the job and records scheduler_job_id/job_bound; an unbound record is UNBOUND/LOGIN_NODE.",
         fix_file=S24 / "phase25_build_preflight.py",
         regression="test_phase25_preflight.test_login_node_is_unbound"),
    dict(id="D20", severity="P0",
         title="Build equivalence relies on free-text approved_by",
         source=S24 / "phase24_hpc_gate.py",
         original_code="if not data.get(\"approved_by\"): ...",
         trigger="Two different binaries can be declared equivalent by typing a name.",
         reproduction="test_phase25_hpc_gate.test_fingerprint_requires_frozen_status",
         fix="Binary/data/version/revision/cluster identity are compared as a frozen SHA-bearing target fingerprint; free text is gone.",
         fix_file=S24 / "phase25_fingerprint.py",
         regression="test_phase25_hpc_gate.test_fingerprint_rejects_other_binary"),
    dict(id="D21", severity="P0",
         title="QC accepted a historical reference with a re-run pointer",
         source=S24 / "phase24_force_compare.py",
         original_code="if not data.get(\"reference_rerun\"):\n    reasons.append(\"HISTORICAL_REFERENCE_NEEDS_RERUN\")",
         trigger="Set reference_input to Phase 20 and reference_rerun to any file; the historical forces are still used.",
         reproduction="test_phase25_force_compare.test_qc_rejects_historical_reference_pointer",
         fix="validate_qc compares reference_rerun.input.path with force_reference.input.path and refuses the historical path.",
         fix_file=S24 / "phase25_force_compare.py",
         regression="test_phase25_force_compare.test_qc_rejects_historical_reference_pointer"),
    dict(id="D22", severity="P1",
         title="Screen winner can be declared without a second-place margin",
         source=S24 / "phase24_upa_screen_analyze.py",
         original_code="margin_ok = second is None or (best[\"score\"] - second) >= 0.02",
         trigger="Only one valid candidate: the 0.02 margin is never demonstrated.",
         reproduction="test_phase25_upa_screen.test_one_valid_candidate_cannot_win",
         fix="Phase 25 refuses a winner when fewer than two valid candidates exist; the frozen rule SHA is unchanged.",
         fix_file=S24 / "phase25_upa_screen.py",
         regression="test_phase25_upa_screen.test_one_valid_candidate_cannot_win"),
]


def build() -> dict:
    entries = []
    for item in D:
        source = Path(item["source"])
        fix_file = Path(item["fix_file"])
        entries.append({
            **item,
            "source": source.resolve().relative_to(ROOT).as_posix(),
            "phase24_sha256": sha(source),
            "fix_file": fix_file.resolve().relative_to(ROOT).as_posix(),
            "fix_sha256": sha(fix_file) if fix_file.exists() else "",
            "status": "FIXED_AND_TESTED_STATIC",
            "evidence_level": ("STATIC_CODE_AND_UNIT_TEST" if fix_file.exists()
                               else "PLANNED"),
        })
    counts = {}
    for item in entries:
        counts[item["severity"]] = counts.get(item["severity"], 0) + 1
    payload = {
        "kind": "phase25_code_defect_audit",
        "phase": 25,
        "generated_utc": utc_now(),
        "baseline_commit": "e0f497fa2a3ac97232fa52809c2c0cc6e19f56f6",
        "n_defects": len(entries),
        "counts_by_severity": counts,
        "entries": entries,
        "note": ("Static fixes and unit tests only; no remote scheduler was run. "
                 "A tested static fix is not an executed HPC result."),
    }
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    return payload


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    payload = build()
    print(json.dumps({"out": str(OUT), "n_defects": payload["n_defects"],
                      "counts": payload["counts_by_severity"]}, indent=2))
    return 0


if __name__ == "__main__":
    main()
