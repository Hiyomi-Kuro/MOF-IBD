#!/usr/bin/env bash
# Phase 25 runner: absolute run directory, project-prefixed stale checks,
# on-node preflight, separate input/output WFN SHAs, extracted final frame.
#
# usage: run_phase25_one.sh <job_id> <absolute-input.inp> <expected_sha256> <omp_threads>
set -uo pipefail

if [ "$#" -lt 3 ]; then
  echo "usage: $0 <job_id> <input.inp> <sha256> [omp_threads]" >&2
  exit 2
fi
job_id="${PHASE25_JOB_ID:-$1}"
input="${PHASE25_INPUT:-$2}"
expect="${PHASE25_INPUT_SHA:-$3}"
omp="${PHASE25_OMP_THREADS:-${4:-1}}"
here="$(cd "$(dirname "$0")" && pwd)"
bundle="$(cd "$here/.." && pwd)"
source "$here/setup_env.sh"
PY="${PHASE25_PYTHON:-python3}"

case "$input" in
  /*) : ;;
  *) echo "input must be an absolute path: $input" >&2; exit 2 ;;
esac
[ -s "$input" ] || { echo "missing input $input" >&2; exit 4; }
case "$input" in
  *".."*) echo "path traversal refused" >&2; exit 2 ;;
esac

run_dir="${PHASE25_RUN_DIR:-$bundle/runs/$job_id}"
mkdir -p "$run_dir" || exit 3
run_dir="$(cd "$run_dir" && pwd)"
base="$(basename "${input%.inp}")"
project="$(awk '/^[[:space:]]*PROJECT[[:space:]]/ {print $2; exit}' "$input")"
[ -n "$project" ] || { echo "cannot read PROJECT from $input" >&2; exit 11; }

# Every artefact is checked with the real PROJECT prefix, not a generic suffix.
for suffix in .out .exit_code .resources .jobmeta.json -pos-1.xyz -1.restart \
              -RESTART.wfn -RESTART.input.wfn .rss_samples .stderr .time .log \
              .sacct.txt .qstat.txt; do
  if [ -e "$run_dir/$project$suffix" ]; then
    echo "refusing to reuse existing $project$suffix" >&2
    exit 5
  fi
done
for extra in "$run_dir/$project"-*.restart* "$run_dir/$project"-*.wfn* \
             "$run_dir/$project"-*.bak*; do
  [ -e "$extra" ] || continue
  echo "refusing to reuse existing $(basename "$extra")" >&2
  exit 5
done

cp "$input" "$run_dir/$base.inp" || exit 6
cd "$run_dir" || exit 7
actual="$(sha256sum "$base.inp" | cut -d' ' -f1)"
[ "$actual" = "$expect" ] || {
  echo "input SHA mismatch: $actual != $expect" >&2; exit 8; }

# On-node preflight, bound to this scheduler job.
preflight_sha="NONE"
"$PY" "$here/phase25_build_preflight.py" --out "$run_dir/preflight.json" \
  > "$run_dir/preflight.log" 2>&1 || true
if [ -s "$run_dir/preflight.json" ]; then
  preflight_sha="$(sha256sum "$run_dir/preflight.json" | cut -d' ' -f1)"
fi
cluster_identity="$("$PY" - "$run_dir/preflight.json" <<'PY'
import json, sys
from pathlib import Path
p = Path(sys.argv[1])
try:
    data = json.loads(p.read_text(encoding="utf-8"))
except Exception:
    print(""); raise SystemExit(0)
print(data.get("cluster_identity", ""))
PY
)"

# Archive the input WFN before CP2K can overwrite it.
input_wfn_path="NONE"
input_wfn_sha="NONE"
if [ -s "$project-RESTART.wfn" ]; then
  cp "$project-RESTART.wfn" "$project-RESTART.input.wfn" || exit 12
  input_wfn_path="$run_dir/$project-RESTART.input.wfn"
  input_wfn_sha="$(sha256sum "$project-RESTART.input.wfn" | cut -d' ' -f1)"
fi

cp2k="${CP2K_BIN:-cp2k.psmp}"
if [ ! -x "$cp2k" ]; then
  cp2k="$(command -v "$cp2k" || true)"
fi
[ -n "$cp2k" ] || { echo "CP2K binary not found" >&2; exit 9; }
data_dir="${CP2K_DATA_DIR:-}"
for f in BASIS_MOLOPT BASIS_MOLOPT_UCL GTH_POTENTIALS dftd3.dat; do
  if [ -z "$data_dir" ] || [ ! -e "$data_dir/$f" ]; then
    echo "missing data file ${data_dir:-<unset>}/$f" >&2
    exit 10
  fi
done
data_sha() { sha256sum "$data_dir/$1" | cut -d' ' -f1; }

export OMP_NUM_THREADS="$omp"
started="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; t0="$(date +%s)"
case "${CP2K_MODE:-single}" in
  mpi)
    np="${CP2K_MPI_NP:-1}"
    mpiexec -np "$np" "$cp2k" -i "$base.inp" -o "$base.out" 2> "$base.stderr" &
    ;;
  *)
    if [ -n "${CP2K_LAUNCH:-}" ]; then
      # shellcheck disable=SC2086
      $CP2K_LAUNCH "$cp2k" -i "$base.inp" -o "$base.out" 2> "$base.stderr" &
    else
      "$cp2k" -i "$base.inp" -o "$base.out" 2> "$base.stderr" &
    fi
    ;;
esac
child=$!

: > "$base.rss_samples"
launcher_peak=""
proc_pgid="$(ps -o pgid= -p "$child" 2>/dev/null | tr -d ' ')"
( while kill -0 "$child" 2>/dev/null; do
    v="$(awk '/VmHWM/ {print $2}' "/proc/$child/status" 2>/dev/null || true)"
    [ -n "$v" ] && launcher_peak="$v"
    sum=0
    if [ -n "$proc_pgid" ]; then
      for st in /proc/[0-9]*/stat; do
        [ -r "$st" ] || continue
        pgid="$(awk '{print $5}' "$st" 2>/dev/null || true)"
        [ "$pgid" = "$proc_pgid" ] || continue
        pid="${st#/proc/}"; pid="${pid%/stat}"
        hwm="$(awk '/VmHWM/ {print $2}' "/proc/$pid/status" 2>/dev/null || true)"
        [ -n "$hwm" ] && sum=$((sum + hwm))
      done
    fi
    [ "$sum" -gt 0 ] && echo "$sum" >> "$base.rss_samples"
    sleep 2
  done ) &
sampler=$!
wait "$child"; code=$?
kill "$sampler" 2>/dev/null; wait "$sampler" 2>/dev/null
finished="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; wall="$(( $(date +%s) - t0 ))"

# Memory ladder: scheduler accounting > cgroup > process-group upper bound.
peak="RSS_UNAVAILABLE"; source="RSS_UNAVAILABLE"; upper="RSS_UNAVAILABLE"
launcher_mb="RSS_UNAVAILABLE"
[ -n "$launcher_peak" ] && launcher_mb="$((launcher_peak/1024))"
if command -v sacct >/dev/null 2>&1 && [ -n "${SLURM_JOB_ID:-}" ]; then
  sacct -j "$SLURM_JOB_ID" --format=MaxRSS,Elapsed,State -P > "$base.sacct.txt" 2>/dev/null || true
  jobrss="$(awk -F'|' 'NR>1 && $1!="" {print $1}' "$base.sacct.txt" 2>/dev/null \
            | sort -h | tail -1)"
  case "$jobrss" in
    *G) peak="$(awk -v v="${jobrss%G}" 'BEGIN{printf "%d", v*1024}')"; source="SLURM_SACCT_MAXRSS";;
    *M) peak="${jobrss%M}"; source="SLURM_SACCT_MAXRSS";;
  esac
fi
if command -v qstat >/dev/null 2>&1 && [ -n "${PBS_JOBID:-}" ] && \
   [ "$source" = "RSS_UNAVAILABLE" ]; then
  qstat -f "$PBS_JOBID" > "$base.qstat.txt" 2>/dev/null || true
  mem="$(awk -F= '/resources_used.mem/ {gsub(/[ ktb]/,"",$2); print $2}' \
          "$base.qstat.txt" 2>/dev/null | head -1)"
  case "$mem" in
    ''|*[!0-9]*) : ;;
    *) peak="$((mem/1024))"; source="PBS_QSTAT_MEMORY";;
  esac
fi
if [ "$source" = "RSS_UNAVAILABLE" ] && [ -r /sys/fs/cgroup/memory.peak ]; then
  b="$(cat /sys/fs/cgroup/memory.peak 2>/dev/null || true)"
  case "$b" in ''|*[!0-9]*) :;; *) peak="$((b/1024/1024))"; source="CGROUP_MEMORY_PEAK";; esac
fi
if [ "$source" = "RSS_UNAVAILABLE" ] && [ -s "$base.rss_samples" ]; then
  kb="$(sort -n "$base.rss_samples" | tail -1)"
  case "$kb" in
    ''|*[!0-9]*) : ;;
    *)
      upper="$((kb/1024))"
      peak="$upper"
      source="PROCESS_GROUP_VMHWM_SUM_UPPER_BOUND"
      ;;
  esac
fi

echo "$code" > "$base.exit_code"
accounting_path="NONE"; accounting_sha="NONE"
if [ -s "$base.sacct.txt" ]; then
  accounting_path="$run_dir/$base.sacct.txt"
  accounting_sha="$(sha256sum "$base.sacct.txt" | cut -d' ' -f1)"
elif [ -s "$base.qstat.txt" ]; then
  accounting_path="$run_dir/$base.qstat.txt"
  accounting_sha="$(sha256sum "$base.qstat.txt" | cut -d' ' -f1)"
fi
out_sha="NONE"
[ -s "$base.out" ] && out_sha="$(sha256sum "$base.out" | cut -d' ' -f1)"
version="$("$cp2k" --version 2>/dev/null | awk '/CP2K version/ {print $3; exit}')"
revision="$("$cp2k" --version 2>/dev/null | awk '/Source code revision/ {print $NF; exit}')"
cp2kflags="$("$cp2k" --version 2>/dev/null | awk '/CP2KFLAGS/ {print; exit}')"
bin_path="$(command -v "$cp2k" || echo "$cp2k")"
bin_sha="$(sha256sum "$bin_path" 2>/dev/null | cut -d' ' -f1)"
scf="$([ -s "$base.out" ] && grep -c 'SCF run converged' "$base.out" || true)"
scf_bad="$([ -s "$base.out" ] && grep -c 'SCF run NOT converged' "$base.out" || true)"
state="PROCESS_COMPLETED"; [ "$code" -ne 0 ] && state="PROCESS_FAILED"
opt="GEO_OPT_NOT_APPLICABLE"
if [ -s "$base.out" ] && grep -q 'GEOMETRY OPTIMIZATION COMPLETED' "$base.out"; then
  opt="GEO_OPT_COMPLETED"
fi
if [ -s "$base.out" ] && grep -q 'MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED' "$base.out"; then
  opt="GEO_OPT_MAX_ITER"
fi
restart_gap="NO"
[ -s "$base.out" ] && grep -q 'Calculation continues using' "$base.out" && restart_gap="YES"
file_sha() { [ -s "$1" ] && sha256sum "$1" | cut -d' ' -f1 || echo "NONE"; }

# The final XYZ is extracted from the last trajectory frame, never copied from
# the trajectory SHA.  A missing trajectory is recorded as NOT_APPLICABLE.
final_xyz_path="NONE"; final_xyz_sha="NONE_NOT_EXTRACTED"
final_xyz_frames="NONE"; final_xyz_delta="NONE"
if [ -s "$project-pos-1.xyz" ]; then
  if "$PY" "$here/phase25_final_frame.py" \
        --trajectory "$project-pos-1.xyz" \
        --out "$project-final_converged.xyz" \
        --json "$base.final_frame.json" > "$base.final_frame.log" 2>&1; then
    final_xyz_path="$run_dir/$project-final_converged.xyz"
    final_xyz_sha="$(file_sha "$project-final_converged.xyz")"
    final_xyz_frames="$("$PY" - "$base.final_frame.json" <<'PY'
import json, sys
from pathlib import Path
try:
    print(json.loads(Path(sys.argv[1]).read_text()).get("final_xyz_n_frames"))
except Exception:
    print("NONE")
PY
)"
    final_xyz_delta="$("$PY" - "$base.final_frame.json" <<'PY'
import json, sys
from pathlib import Path
try:
    print(json.loads(Path(sys.argv[1]).read_text()).get("max_delta_A"))
except Exception:
    print("NONE")
PY
)"
  else
    final_xyz_sha="NONE_EXTRACTION_FAILED"
  fi
fi

scheduler_job="${SLURM_JOB_ID:-${PBS_JOBID:-${PHASE25_JOB_ID:-$job_id}}}"
{
  echo "runner=phase25_run_one.sh"
  echo "phase=25"
  echo "job_id=$scheduler_job"
  echo "phase25_job_id=$job_id"
  echo "job_group=${PHASE25_JOB_GROUP:-UNSET}"
  echo "project=$project"
  echo "run_dir=$run_dir"
  echo "hostname=$(hostname)"
  echo "cluster_identity=$cluster_identity"
  echo "scheduler=${PHASE25_SCHEDULER:-${SLURM_JOB_ID:+slurm}}"
  echo "preflight_path=$run_dir/preflight.json"
  echo "preflight_sha256=$preflight_sha"
  echo "cp2k_version=$version"
  echo "cp2k_source_revision=$revision"
  echo "cp2kflags=$cp2kflags"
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
  echo "stderr_file=$base.stderr"
  echo "stderr_sha256=$(file_sha "$base.stderr")"
  echo "started_utc=$started"
  echo "finished_utc=$finished"
  echo "wall_seconds=$wall"
  echo "peak_rss_mb=$peak"
  echo "peak_rss_source=$source"
  echo "peak_rss_upper_bound_mb=$upper"
  echo "launcher_rss_mb=$launcher_mb"
  echo "scheduler_accounting_path=$accounting_path"
  echo "scheduler_accounting_sha256=$accounting_sha"  echo "OMP_NUM_THREADS=$omp"
  echo "allocated_tasks=${SLURM_NTASKS:-${PBS_NP:-UNKNOWN}}"
  echo "cpus_per_task=${SLURM_CPUS_PER_TASK:-${NCPUS:-UNKNOWN}}"
  echo "allocated_cpus=${SLURM_CPUS_PER_TASK:-${NCPUS:-UNKNOWN}}"
  echo "total_allocated_cpus=${SLURM_CPUS_ON_NODE:-${NCPUS:-UNKNOWN}}"
  echo "allocated_memory=${SLURM_MEM_PER_NODE:-${PHASE25_ALLOCATED_MEMORY:-UNKNOWN}}"
  echo "walltime_limit=${SLURM_JOB_TIME_LIMIT:-${PHASE25_WALLTIME:-UNKNOWN}}"
  echo "scf_converged_blocks=$scf"
  echo "scf_not_converged_blocks=$scf_bad"
  echo "exit_code=$code"
  echo "scheduler_state=$state"
  echo "scientific_state=$opt"
  echo "wfn_restart_fell_back_to_atomic=$restart_gap"
  echo "input_wfn_path=$input_wfn_path"
  echo "input_wfn_sha256=$input_wfn_sha"
  echo "output_wfn_path=$run_dir/$project-RESTART.wfn"
  echo "output_wfn_sha256=$(file_sha "$project-RESTART.wfn")"
  echo "wfn_sha256=$(file_sha "$project-RESTART.wfn")"
  echo "restart_sha256=$(file_sha "$project-1.restart")"
  echo "trajectory_path=$run_dir/$project-pos-1.xyz"
  echo "trajectory_sha256=$(file_sha "$project-pos-1.xyz")"
  echo "final_xyz_path=$final_xyz_path"
  echo "final_xyz_sha256=$final_xyz_sha"
  echo "final_xyz_n_frames=$final_xyz_frames"
  echo "final_xyz_max_delta_A=$final_xyz_delta"
} > "$base.resources"

PHASE25_EXIT_CODE="$code" PHASE25_SCF="$scf" PHASE25_OPT="$opt" \
PHASE25_STATE="$state" PHASE25_SCHEDULER_JOB="$scheduler_job" \
PHASE25_CLUSTER_IDENTITY="$cluster_identity" \
"$PY" - "$base.jobmeta.json" "$job_id" "$project" "$run_dir" "$actual" \
  "$out_sha" <<'PY'
import json, os, sys
from pathlib import Path
dest, phase_job, project, run_dir, inp_sha, out_sha = sys.argv[1:7]
payload = {
    "phase": 25,
    "job_id": os.environ.get("PHASE25_SCHEDULER_JOB", ""),
    "phase25_job_id": phase_job,
    "job_group": os.environ.get("PHASE25_JOB_GROUP", "UNSET"),
    "project": project,
    "run_dir": run_dir,
    "input_sha256": inp_sha,
    "output_sha256": out_sha,
    "exit_code": int(os.environ.get("PHASE25_EXIT_CODE", "1") or 1),
    "scf_converged": int(os.environ.get("PHASE25_SCF", "0") or 0) > 0,
    "scheduler_state": os.environ.get("PHASE25_STATE", "UNKNOWN"),
    "scientific_state": os.environ.get("PHASE25_OPT", "UNKNOWN"),
    "cluster_identity": os.environ.get("PHASE25_CLUSTER_IDENTITY", ""),
}
Path(dest).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
PY

exit "$code"
