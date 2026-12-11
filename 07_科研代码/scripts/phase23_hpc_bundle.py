#!/usr/bin/env python
"""Build the Phase 23 HPC submission bundle (explicit allowlist, evidence gate).

Differences from Phase 22:

* initial states encode the real prerequisite chain
  (``smoke -> force -> screen -> continuation -> C16``; C17 needs a method);
* promotion needs an evidence file, not a ``--reason`` string;
* the scheduler parameters come from the manifest columns;
* the submitter is a Python CSV reader that defaults to dry-run;
* only the jobs whose prerequisites are actually satisfied are present at all:
  the smoke input and the first force candidate.  Screen inputs are generated
  *after* the cutoff force QC passes, and C16 inputs only after a converged
  geometry exists.

The Phase 22 bundle is never modified.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from pathlib import Path

import phase19_cp2k_inputs as core
import phase23_force_compare as fc
import phase23_hpc_gate as gate

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "00_项目管理/Phase23_HPC_submission_bundle"
PHASE22_BUNDLE = ROOT / "00_项目管理/Phase22_HPC_submission_bundle"
DEFAULT_STAGING = ROOT / ".tmp/runs/2026-12-10/phase23/bundle_staging"
DEFAULT_FORCE_CUTOFF = 300.0

FIELDS = ["job_id", "job_group", "job_name", "input", "source", "source_sha256",
          "input_sha256", "bytes", "run_type", "n_atoms", "cutoff_Ry",
          "rel_cutoff_Ry", "box_A", "psolver", "charge", "multiplicity",
          "omp_threads", "mem_request", "max_walltime", "prerequisite",
          "status", "notes"]

PHASE22_DISPOSITIONS = {
    "smoke_water_dimer_energy_force.inp": (
        "SUPERSEDED_BY_PHASE23", "Phase 23 regenerates the smoke input for its runner"),
    "upa_neutral_c1_force300.inp": (
        "COPIED_TO_PHASE23_FORCE_CONVERGENCE", "same geometry, status now WAIT_SMOKE_QC"),
}
for _label in "ABCD":
    PHASE22_DISPOSITIONS[f"upa_neutral_c1_screen_{_label}.inp"] = (
        "HELD_PENDING_VALIDATED_CUTOFF",
        "screen inputs must be rebuilt at the cutoff that passed the force QC")


def sha(path: Path) -> str:
    return gate.sha(path)


def smoke_input(path: Path) -> None:
    atoms = [("O", 10.0, 10.0, 10.0), ("H", 10.757, 10.586, 10.0),
             ("H", 9.243, 10.586, 10.0), ("O", 10.0, 10.0, 12.9),
             ("H", 10.757, 10.586, 12.9), ("H", 9.243, 10.586, 12.9)]
    header = (
        "# Phase 23 HPC smoke test - 6-atom water dimer ENERGY_FORCE.\n"
        "# Purpose: prove the target CP2K build, BASIS_MOLOPT, GTH_POTENTIALS,\n"
        "# dftd3.dat, the candidate cutoff grid, the FORCES table and the runner.\n"
        "# This is a systems check, not a scientific result.\n")
    text = core.render(project="phase23_smoke_water_dimer", atoms=atoms, charge=0,
                       multiplicity=1, box=20.0, cutoff=DEFAULT_FORCE_CUTOFF,
                       rel_cutoff=80.0, basis_family="TZV2P",
                       run_type="ENERGY_FORCE", psolver="ANALYTIC", header=header)
    text = fc.ensure_forces_print(text)
    core.write_input(path, text)


def write_scripts(dest: Path) -> None:
    scripts = dest / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    (scripts / "setup_env.sh").write_text(SETUP, encoding="utf-8", newline="\n")
    (scripts / "preflight_phase23.sh").write_text(PREFLIGHT, encoding="utf-8", newline="\n")
    (scripts / "run_phase23_one.sh").write_text(RUN_ONE, encoding="utf-8", newline="\n")
    (scripts / "submit_one_pbs.pbs").write_text(PBS_JOB, encoding="utf-8", newline="\n")
    shutil.copy2(ROOT / "07_科研代码/scripts/phase23_submit.py",
                 scripts / "submit_phase23.py")


def write_manifest(dest: Path, force_cutoff: float) -> None:
    sources = [
        {"job_id": "smoke_water_dimer", "job_group": "smoke_test",
         "source": "generated: phase19_cp2k_inputs.render", "run_type": "ENERGY_FORCE",
         "n_atoms": 6, "cutoff": force_cutoff, "box": 20,
         "notes": "6-atom preflight smoke at the candidate cutoff"},
        {"job_id": f"force{int(force_cutoff)}", "job_group": "force_convergence",
         "source": "generated: phase23_force_compare.build_candidate_input",
         "run_type": "ENERGY_FORCE", "n_atoms": 46, "cutoff": force_cutoff, "box": 30,
         "notes": "Phase 20 force250 geometry; only the MGRID cutoff differs"},
    ]
    groups = {g["job_group"]: g for g in gate.GROUPS}
    rows, seen = [], set()
    smoke_path = dest / "inputs/smoke_test/smoke_water_dimer_energy_force.inp"
    smoke_input(smoke_path)
    candidate_path = (dest / "inputs/force_convergence" /
                      f"upa_neutral_c1_force{int(force_cutoff)}.inp")
    fc.build_candidate_input(force_cutoff, candidate_path)
    paths = {"smoke_test": smoke_path, "force_convergence": candidate_path}
    for s in sources:
        target = paths[s["job_group"]]
        digest = sha(target)
        if digest in seen:
            raise SystemExit(f"duplicate input content: {target}")
        seen.add(digest)
        spec = groups[s["job_group"]]
        rows.append({
            "job_id": s["job_id"], "job_group": s["job_group"],
            "job_name": target.stem, "input": target.relative_to(dest).as_posix(),
            "source": s["source"], "source_sha256": digest,
            "input_sha256": digest, "bytes": target.stat().st_size,
            "run_type": s["run_type"], "n_atoms": s["n_atoms"],
            "cutoff_Ry": int(s["cutoff"]), "rel_cutoff_Ry": 80, "box_A": s["box"],
            "psolver": "ANALYTIC", "charge": 0, "multiplicity": 1,
            "omp_threads": 8, "mem_request": "64G", "max_walltime": "48:00:00",
            "prerequisite": spec["prerequisite"], "status": spec["initial_status"],
            "notes": s["notes"],
        })
    with (dest / "job_manifest.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    with (dest / "groups.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["job_group", "initial_status", "prerequisite",
                                           "evidence_kind", "description", "n_jobs"])
        w.writeheader()
        for g in gate.GROUPS:
            w.writerow({**g, "n_jobs": sum(1 for r in rows if r["job_group"] == g["job_group"])})


def phase22_disposition() -> list:
    rows = []
    manifest = PHASE22_BUNDLE / "job_manifest.csv"
    listed = set()
    if manifest.exists():
        with manifest.open(encoding="utf-8-sig", newline="") as fh:
            listed = {Path(r["input"]).name for r in csv.DictReader(fh)}
    for p in sorted((PHASE22_BUNDLE / "inputs").rglob("*.inp")):
        name = p.name
        if name in PHASE22_DISPOSITIONS:
            disposition, reason = PHASE22_DISPOSITIONS[name]
        elif name.startswith("c16_"):
            disposition = "HELD_UNTIL_CONVERGED_GEOMETRY"
            reason = ("corrected 24-26-25-46 topology but built on the Phase 20 "
                      "8-step pre-optimisation geometry")
        else:
            disposition = "UNCLASSIFIED_REVIEW"
            reason = "no Phase 23 disposition recorded"
        rows.append({"file": name, "relative_path": p.relative_to(ROOT).as_posix(),
                     "sha256": sha(p), "listed_in_phase22_job_manifest": name in listed,
                     "disposition": disposition, "reason": reason})
    return rows


def write_sha_sums(dest: Path) -> None:
    rows = []
    for p in sorted(dest.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS.csv":
            rows.append({"relative_path": p.relative_to(dest).as_posix(),
                         "sha256": sha(p), "bytes": p.stat().st_size})
    with (dest / "SHA256SUMS.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["relative_path", "sha256", "bytes"])
        w.writeheader()
        w.writerows(rows)


def build(dest: Path = DEST, staging: Path | None = None,
          force_cutoff: float = DEFAULT_FORCE_CUTOFF) -> int:
    staging = staging or DEFAULT_STAGING
    if staging.exists():
        raise SystemExit(f"staging exists; choose another or clear it manually: {staging}")
    if dest.exists():
        raise SystemExit(f"destination exists; refusing to overwrite: {dest}")
    staging.mkdir(parents=True)
    write_manifest(staging, force_cutoff)
    write_scripts(staging)
    (staging / "README.md").write_text(README, encoding="utf-8", newline="\n")
    (staging / "preflight_notes.md").write_text(PREFLIGHT_NOTES, encoding="utf-8", newline="\n")
    with (staging / "excluded_registry.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["file", "relative_path", "sha256",
                                           "listed_in_phase22_job_manifest",
                                           "disposition", "reason"])
        w.writeheader()
        w.writerows(phase22_disposition())
    (staging / "force_criteria_pointer.json").write_text(json.dumps({
        "phase": 23,
        "criteria": fc.rel(fc.CRITERIA),
        "sha256": sha(fc.CRITERIA),
        "expected_sha256": fc.EXPECTED_CRITERIA_SHA,
        "note": ("frozen in Phase 22; Phase 23 verifies the SHA and never edits it"),
        "reference_cutoff_Ry": fc.REFERENCE_CUTOFF,
        "allowed_candidates_Ry": list(fc.ALLOWED_CANDIDATES),
    }, indent=2) + "\n", encoding="utf-8")
    write_sha_sums(staging)
    import phase23_verify_bundle as verify
    result = verify.verify(staging)
    if not result["ok"]:
        raise SystemExit(f"staging bundle failed verification: {result['problems']}")
    shutil.move(str(staging), str(dest))
    print(json.dumps({"bundle": gate.rel(dest),
                      "n_inputs": result["n_inputs"], "n_files": result["n_files"],
                      "verify": "PASS"}, indent=2))
    return 0


def _rows(dest: Path) -> list:
    with (dest / "job_manifest.csv").open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _write_rows(dest: Path, rows: list) -> None:
    with (dest / "job_manifest.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def promote(group_name: str, evidence: Path, dest: Path = DEST) -> int:
    rows = _rows(dest)
    group_rows = [r for r in rows if r["job_group"] == group_name]
    if not group_rows:
        raise SystemExit(f"no manifest rows in group {group_name}")
    try:
        result = gate.promote_rows(rows, group_name, evidence)
    except gate.GateError as exc:
        raise SystemExit(f"promotion refused: {exc}")
    _write_rows(dest, result["rows"])
    with (dest / "promotion_log.jsonl").open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(result["log"], ensure_ascii=False) + "\n")
    write_sha_sums(dest)
    import phase23_verify_bundle as verify
    check = verify.verify(dest)
    if not check["ok"]:
        raise SystemExit(f"post-promotion verification failed: {check['problems']}")
    print(json.dumps({"promoted": group_name, "jobs": result["promoted"],
                      "evidence_sha256": result["log"]["evidence_sha256"],
                      "verify": "PASS"}, indent=2))
    return 0


def add_force_candidate(cutoff: float, prior_comparison: Path, dest: Path = DEST) -> int:
    """Add the next cutoff candidate only after the previous one demonstrably failed."""
    if cutoff not in fc.ALLOWED_CANDIDATES:
        raise SystemExit(f"cutoff {cutoff} not in {fc.ALLOWED_CANDIDATES}")
    prior = json.loads(Path(prior_comparison).read_text(encoding="utf-8"))
    if prior.get("status") != "FAIL":
        raise SystemExit(f"prior comparison status is {prior.get('status')}; "
                         "a higher cutoff is only added after a FAIL")
    if prior.get("candidate_cutoff_Ry") and cutoff <= prior["candidate_cutoff_Ry"]:
        raise SystemExit("new cutoff must be higher than the failed one")
    rows = _rows(dest)
    if any(int(r["cutoff_Ry"]) == int(cutoff) for r in rows
           if r["job_group"] == "force_convergence"):
        raise SystemExit(f"cutoff {cutoff} already present")
    target = (dest / "inputs/force_convergence" /
              f"upa_neutral_c1_force{int(cutoff)}.inp")
    info = fc.build_candidate_input(cutoff, target)
    spec = gate.group("force_convergence")
    rows.append({
        "job_id": f"force{int(cutoff)}", "job_group": "force_convergence",
        "job_name": target.stem, "input": target.relative_to(dest).as_posix(),
        "source": "generated: phase23_force_compare.build_candidate_input",
        "source_sha256": info["sha256"], "input_sha256": info["sha256"],
        "bytes": target.stat().st_size, "run_type": "ENERGY_FORCE", "n_atoms": 46,
        "cutoff_Ry": int(cutoff), "rel_cutoff_Ry": 80, "box_A": 30,
        "psolver": "ANALYTIC", "charge": 0, "multiplicity": 1,
        "omp_threads": 8, "mem_request": "64G", "max_walltime": "48:00:00",
        "prerequisite": spec["prerequisite"], "status": spec["initial_status"],
        "notes": f"added after {prior.get('candidate_cutoff_Ry')} Ry FAIL",
    })
    _write_rows(dest, rows)
    write_sha_sums(dest)
    import phase23_verify_bundle as verify
    check = verify.verify(dest)
    if not check["ok"]:
        raise SystemExit(f"post-add verification failed: {check['problems']}")
    print(json.dumps({"added": gate.rel(target),
                      "sha256": info["sha256"], "verify": "PASS"}, indent=2))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dest", default=str(DEST.relative_to(ROOT)))
    ap.add_argument("--staging", default=str(DEFAULT_STAGING.relative_to(ROOT)))
    ap.add_argument("--force-cutoff", type=float, default=DEFAULT_FORCE_CUTOFF)
    ap.add_argument("--promote", choices=[g["job_group"] for g in gate.GROUPS])
    ap.add_argument("--evidence", default=None)
    ap.add_argument("--add-force-candidate", type=float, default=None)
    ap.add_argument("--prior-comparison", default=None)
    args = ap.parse_args(argv)
    dest = ROOT / args.dest
    if args.promote:
        if not args.evidence:
            raise SystemExit("--promote requires --evidence (a reason string is not evidence)")
        return promote(args.promote, ROOT / args.evidence, dest)
    if args.add_force_candidate is not None:
        if not args.prior_comparison:
            raise SystemExit("--add-force-candidate requires --prior-comparison")
        return add_force_candidate(args.add_force_candidate,
                                   ROOT / args.prior_comparison, dest)
    staging = ROOT / args.staging
    return build(dest, staging, args.force_cutoff)


SETUP = r"""#!/usr/bin/env bash
# Edit for the target cluster.  Nothing here is submitted automatically.
export CP2K_BIN="${CP2K_BIN:-cp2k.psmp}"
export CP2K_LAUNCH="${CP2K_LAUNCH:-}"          # e.g. "mpirun -np 4"
export CP2K_DATA_DIR="${CP2K_DATA_DIR:-/path/to/cp2k/data}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-8}"
export OPENBLAS_NUM_THREADS=1
export PHASE23_EXPECTED_CP2K="${PHASE23_EXPECTED_CP2K:-2026.2}"
"""


PREFLIGHT = r"""#!/usr/bin/env bash
# Record the real target build.  Never fails silently: writes preflight.json.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
source "$here/setup_env.sh"
out="$here/../preflight.json"
PY="${PYTHON:-python3}"
"$PY" - "$out" <<'PY'
import hashlib, json, os, platform, shutil, subprocess, sys
from pathlib import Path

dest = Path(sys.argv[1])
binary = os.environ.get("CP2K_BIN", "cp2k.psmp")
data = Path(os.environ.get("CP2K_DATA_DIR", ""))
required = ["BASIS_MOLOPT", "BASIS_MOLOPT_UCL", "GTH_POTENTIALS", "dftd3.dat"]
info = {"phase": 23, "scope": "TARGET_CLUSTER", "hostname": platform.node(),
        "ok": True, "reasons": [], "data_files": {}}
resolved = shutil.which(binary) or (binary if Path(binary).exists() else None)
if not resolved:
    info["ok"] = False
    info["reasons"].append("CP2K_BINARY_NOT_FOUND")
else:
    info["binary_path"] = resolved
    info["binary_sha256"] = hashlib.sha256(Path(resolved).read_bytes()).hexdigest()
    try:
        proc = subprocess.run([resolved, "--version"], capture_output=True, text=True,
                              timeout=120)
        text = proc.stdout + proc.stderr
        info["version_output"] = text.strip().splitlines()[:6]
        for line in text.splitlines():
            low = line.lower()
            if "cp2k version" in low:
                info["cp2k_version"] = line.split()[-1]
            if "source code revision" in low:
                info["source_revision"] = line.split()[-1]
            if low.strip().startswith("cp2kflags"):
                info["cp2kflags"] = line.split(":", 1)[-1].strip()
    except Exception as exc:  # noqa: BLE001
        info["ok"] = False
        info["reasons"].append(f"CP2K_VERSION_FAILED: {exc}")
for name in required:
    p = data / name if str(data) else Path(name)
    exists = p.exists()
    info["data_files"][name] = (hashlib.sha256(p.read_bytes()).hexdigest()
                                if exists else "")
    if not exists:
        info["ok"] = False
        info["reasons"].append(f"DATA_MISSING: {name}")
info["data_dir"] = str(data)
info["cpu_count"] = os.cpu_count()
try:
    mem_kb = [l for l in Path("/proc/meminfo").read_text().splitlines()
              if l.startswith("MemTotal")]
    info["memory_mb"] = int(mem_kb[0].split()[1]) // 1024 if mem_kb else None
except Exception:  # noqa: BLE001
    info["memory_mb"] = None
info["scheduler"] = ("slurm" if shutil.which("sbatch") else
                     "pbs" if shutil.which("qsub") else "none")
for key, env in (("allocation_job_id", "SLURM_JOB_ID"), ("allocation_account", "SLURM_JOB_ACCOUNT"),
                 ("allocation_partition", "SLURM_JOB_PARTITION"), ("pbs_job_id", "PBS_JOBID")):
    info[key] = os.environ.get(env, "")
expected = os.environ.get("PHASE23_EXPECTED_CP2K", "2026.2")
info["expected_local_version"] = expected
info["version_matches_local"] = info.get("cp2k_version") == expected
if info.get("cp2k_version") and not info["version_matches_local"]:
    info["reasons"].append(
        f"CP2K_VERSION {info['cp2k_version']} != local {expected}: smoke only, "
        "46-atom jobs are blocked until this is resolved")
info["status"] = ("PASS" if info["ok"] and info["version_matches_local"]
                  else "TARGET_BUILD_UNVERIFIED" if info["ok"] else "FAIL")
dest.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
print(json.dumps(info, indent=2))
sys.exit(0 if info["ok"] else 1)
PY
"""


RUN_ONE = r"""#!/usr/bin/env bash
# Run one Phase 23 job: verify SHA, refuse overwrite, record real resources.
# usage: run_phase23_one.sh <job_id> <input.inp> <expected_input_sha256> <omp_threads>
set -uo pipefail
job_id="$1"; inp="$2"; expect="$3"; omp="${4:-1}"
[ -f "$inp" ] || { echo "missing $inp" >&2; exit 2; }
dir="$(cd "$(dirname "$inp")" && pwd)"
base="$(basename "${inp%.inp}")"
cd "$dir" || exit 3
[ -e "$base.out" ] && { echo "refusing to overwrite $base.out" >&2; exit 4; }
actual="$(sha256sum "$base.inp" | cut -d' ' -f1)"
[ "$actual" = "$expect" ] || { echo "input SHA mismatch: $actual != $expect" >&2; exit 5; }
cp2k="${CP2K_BIN:-cp2k.psmp}"
[ -x "$cp2k" ] || cp2k="$(command -v "$cp2k" || true)"
[ -n "$cp2k" ] || { echo "CP2K binary not found" >&2; exit 6; }
data_dir="${CP2K_DATA_DIR:-}"
data_sha() {
  if [ -n "$data_dir" ] && [ -e "$data_dir/$1" ]; then sha256sum "$data_dir/$1" | cut -d' ' -f1; else echo ""; fi
}
md5name() { echo "$1" | tr '.' '_'; }
for f in BASIS_MOLOPT BASIS_MOLOPT_UCL GTH_POTENTIALS dftd3.dat; do
  [ -n "$data_dir" ] && [ -e "$data_dir/$f" ] || { echo "missing data file $data_dir/$f" >&2; exit 7; }
done
project="$(awk '/^[[:space:]]*PROJECT[[:space:]]/ {print $2; exit}' "$base.inp")"
[ -n "$project" ] || { echo "cannot read PROJECT from $base.inp" >&2; exit 8; }
launch="${CP2K_LAUNCH:-}"
started="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; t0="$(date +%s)"
export OMP_NUM_THREADS="$omp"
if [ -n "$launch" ]; then
  $launch "$cp2k" -i "$base.inp" -o "$base.out" &
else
  "$cp2k" -i "$base.inp" -o "$base.out" &
fi
child=$!
: > "$base.rss_samples"
( while kill -0 "$child" 2>/dev/null; do
    awk '/VmHWM/ {print $2}' "/proc/$child/status" 2>/dev/null >> "$base.rss_samples"
    sleep 2
  done ) &
sampler=$!
wait "$child"; code=$?
kill "$sampler" 2>/dev/null; wait "$sampler" 2>/dev/null
finished="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; wall="$(( $(date +%s) - t0 ))"
peak="RSS_UNAVAILABLE"; source="RSS_UNAVAILABLE"
if [ -s "$base.rss_samples" ]; then
  peak_kb="$(sort -n "$base.rss_samples" | tail -1)"
  if [ -n "$peak_kb" ] && [ "$peak_kb" -gt 0 ] 2>/dev/null; then
    peak="$((peak_kb/1024))"; source="proc_vmhwm_sampling"
  fi
fi
echo "$code" > "$base.exit_code"
out_sha="$(sha256sum "$base.out" 2>/dev/null | cut -d' ' -f1)"
version="$("$cp2k" --version 2>/dev/null | awk '/CP2K version/ {print $3; exit}')"
revision="$("$cp2k" --version 2>/dev/null | awk '/Source code revision/ {print $NF; exit}')"
bin_path="$(command -v "$cp2k" || echo "$cp2k")"
bin_sha="$(sha256sum "$bin_path" 2>/dev/null | cut -d' ' -f1)"
scf="$(grep -c 'SCF run converged' "$base.out" 2>/dev/null || true)"
scf_bad="$(grep -c 'SCF run NOT converged' "$base.out" 2>/dev/null || true)"
state="PROCESS_COMPLETED"; [ "$code" -ne 0 ] && state="PROCESS_FAILED"
opt="GEO_OPT_NOT_APPLICABLE"
if grep -q 'GEOMETRY OPTIMIZATION COMPLETED' "$base.out" 2>/dev/null; then opt="GEO_OPT_COMPLETED"; fi
if grep -q 'MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED' "$base.out" 2>/dev/null; then opt="GEO_OPT_MAX_ITER"; fi
file_sha() { [ -s "$1" ] && sha256sum "$1" | cut -d' ' -f1 || echo "NONE"; }
{
  echo "runner=phase23_run_one.sh"
  echo "job_id=${SLURM_JOB_ID:-${PBS_JOBID:-${PHASE23_JOB_ID:-$job_id}}}"
  echo "phase23_job_id=$job_id"
  echo "job_group=${PHASE23_JOB_GROUP:-UNSET}"
  echo "hostname=$(hostname)"
  echo "scheduler=${PHASE23_SCHEDULER:-none}"
  echo "cp2k_version=$version"
  echo "cp2k_source_revision=$revision"
  echo "binary_path=$bin_path"
  echo "binary_sha256=$bin_sha"
  echo "CP2K_DATA_DIR=$data_dir"
  echo "data_BASIS_MOLOPT_sha256=$(data_sha BASIS_MOLOPT)"
  echo "data_BASIS_MOLOPT_UCL_sha256=$(data_sha BASIS_MOLOPT_UCL)"
  echo "data_GTH_POTENTIALS_sha256=$(data_sha GTH_POTENTIALS)"
  echo "data_dftd3_dat_sha256=$(data_sha dftd3.dat)"
  echo "input_file=$base.inp"
  echo "input_sha256=$actual"
  echo "output_file=$base.out"
  echo "output_sha256=$out_sha"
  echo "started_utc=$started"
  echo "finished_utc=$finished"
  echo "wall_seconds=$wall"
  echo "peak_rss_mb=$peak"
  echo "peak_rss_source=$source"
  echo "OMP_NUM_THREADS=$omp"
  echo "allocated_cpus=${SLURM_CPUS_PER_TASK:-${NCPUS:-UNKNOWN}}"
  echo "allocated_memory=${SLURM_MEM_PER_NODE:-${PHASE23_ALLOCATED_MEMORY:-UNKNOWN}}"
  echo "scf_converged_blocks=$scf"
  echo "scf_not_converged_blocks=$scf_bad"
  echo "exit_code=$code"
  echo "scheduler_state=$state"
  echo "scientific_state=$opt"
  echo "wfn_sha256=$(file_sha "${project}-RESTART.wfn")"
  echo "restart_sha256=$(file_sha "${project}-1.restart")"
  echo "trajectory_sha256=$(file_sha "${project}-pos-1.xyz")"
  echo "final_xyz_sha256=$(file_sha "${project}-pos-1.xyz")"
} > "$base.resources"
cat > "$base.jobmeta.json" <<EOF
{"phase": 23, "job_id": "${SLURM_JOB_ID:-${PBS_JOBID:-${PHASE23_JOB_ID:-$job_id}}}",
 "phase23_job_id": "$job_id", "job_group": "${PHASE23_JOB_GROUP:-UNSET}",
 "input_sha256": "$actual", "output_sha256": "$out_sha", "exit_code": $code,
 "scf_converged": $([ "$scf" -gt 0 ] && echo true || echo false),
 "scheduler_state": "$state", "scientific_state": "$opt"}
EOF
exit "$code"
"""


PBS_JOB = r"""#!/usr/bin/env bash
#PBS -j oe
set -euo pipefail
cd "$PBS_O_WORKDIR"
export PHASE23_JOB_GROUP="${PHASE23_JOB_GROUP:-}"
bash "$PHASE23_RUNNER" "$PHASE23_JOB_ID" "$PHASE23_INPUT" "$PHASE23_SHA" "$PHASE23_OMP"
"""


README = """# Phase 23 HPC submission bundle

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
"""


PREFLIGHT_NOTES = """# Preflight notes

`preflight_phase23.sh` records: CP2K version, source revision, `cp2kflags`,
binary path + SHA-256, MPI/OpenMP features, `CP2K_DATA_DIR`, SHA-256 of
`BASIS_MOLOPT`, `BASIS_MOLOPT_UCL`, `GTH_POTENTIALS`, `dftd3.dat`, node CPU
count, memory, scheduler, and the current allocation.

The local reference build is CP2K 2026.2, binary SHA-256
`a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4`.

A different version is recorded as `TARGET_BUILD_UNVERIFIED`: it may run the
6-atom smoke test, and it may not run any 46-atom job until the difference is
resolved. The smoke QC binds the binary SHA and the four data-file SHAs; the
46-atom group is promoted only against the same fingerprint.
"""


if __name__ == "__main__":
    sys.exit(main())
