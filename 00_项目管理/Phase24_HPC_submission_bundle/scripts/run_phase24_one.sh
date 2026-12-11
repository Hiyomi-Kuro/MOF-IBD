#!/usr/bin/env bash
# Phase 24 runner: unique run directory, no stale reuse, real memory scopes.
# usage: run_phase24_one.sh <job_id> <relative-input.inp> <expected_sha256> <omp_threads>
set -uo pipefail
job_id="$1"; relinp="$2"; expect="$3"; omp="${4:-1}"
here="$(cd "$(dirname "$0")" && pwd)"
bundle="$(cd "$here/.." && pwd)"
inp="$bundle/$relinp"
dir="$(cd "$(dirname "$inp")" && pwd)"
base="$(basename "${inp%.inp}")"
# Each job has its own run directory; the input is copied in, never run in place.
case "$relinp" in *".."*) echo "path traversal refused" >&2; exit 2;; esac
case "$relinp" in /*) echo "absolute input refused" >&2; exit 2;; esac
source "$here/setup_env.sh"
run_dir="${PHASE24_RUN_DIR:-}"
if [ -z "$run_dir" ]; then
  case "$relinp" in
    inputs/*) run_dir="$bundle/runs/$job_id";;
    *) run_dir="$dir";;
  esac
fi
mkdir -p "$run_dir" || exit 3
[ -s "$inp" ] || { echo "missing $inp" >&2; exit 4; }
for suffix in .out .exit_code .resources .jobmeta.json -pos-1.xyz -1.restart \
              -RESTART.wfn .rss_samples .stderr; do
  [ -e "$run_dir/$base$suffix" ] && {
    echo "refusing to reuse existing $base$suffix" >&2; exit 5; }
done
cp "$inp" "$run_dir/$base.inp" || exit 6
cd "$run_dir" || exit 7
actual="$(sha256sum "$base.inp" | cut -d' ' -f1)"
[ "$actual" = "$expect" ] || { echo "input SHA mismatch: $actual != $expect" >&2; exit 8; }
cp2k="${CP2K_BIN:-cp2k.psmp}"
[ -x "$cp2k" ] || cp2k="$(command -v "$cp2k" || true)"
[ -n "$cp2k" ] || { echo "CP2K binary not found" >&2; exit 9; }
data_dir="${CP2K_DATA_DIR:-}"
for f in BASIS_MOLOPT BASIS_MOLOPT_UCL GTH_POTENTIALS dftd3.dat; do
  [ -n "$data_dir" ] && [ -e "$data_dir/$f" ] || {
    echo "missing data file $data_dir/$f" >&2; exit 10; }
done
data_sha() { sha256sum "$data_dir/$1" | cut -d' ' -f1; }
project="$(awk '/^[[:space:]]*PROJECT[[:space:]]/ {print $2; exit}' "$base.inp")"
[ -n "$project" ] || { echo "cannot read PROJECT from $base.inp" >&2; exit 11; }

export OMP_NUM_THREADS="$omp"
started="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; t0="$(date +%s)"
case "${CP2K_MODE:-single}" in
  mpi)
    np="${CP2K_MPI_NP:-1}"
    mpiexec -np "$np" "$cp2k" -i "$base.inp" -o "$base.out" 2> "$base.stderr" &
    ;;
  *)
    if [ -n "${CP2K_LAUNCH:-}" ]; then
      $CP2K_LAUNCH "$cp2k" -i "$base.inp" -o "$base.out" 2> "$base.stderr" &
    else
      "$cp2k" -i "$base.inp" -o "$base.out" 2> "$base.stderr" &
    fi
    ;;
esac
child=$!
: > "$base.rss_samples"
launcher_peak=""
( while kill -0 "$child" 2>/dev/null; do
    v="$(awk '/VmHWM/ {print $2}' "/proc/$child/status" 2>/dev/null || true)"
    [ -n "$v" ] && launcher_peak="$v"
    # sum VmHWM of every process in this job's process group (all MPI ranks)
    sum=0
    for st in /proc/[0-9]*/status; do
      pid="${st#/proc/}"; pid="${pid%/status}"
      pgid="$(awk '/^Tgid|^NSpgid/ {print $2; exit}' "$st" 2>/dev/null || true)"
      [ "$pgid" = "$$" ] || continue
      hwm="$(awk '/VmHWM/ {print $2}' "$st" 2>/dev/null || true)"
      [ -n "$hwm" ] && sum=$((sum + hwm))
    done
    [ "$sum" -gt 0 ] && echo "$sum" >> "$base.rss_samples"
    sleep 2
  done ) &
sampler=$!
wait "$child"; code=$?
kill "$sampler" 2>/dev/null; wait "$sampler" 2>/dev/null
finished="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; wall="$(( $(date +%s) - t0 ))"

# Memory scope ladder: scheduler job record > cgroup > process-tree sum >
# launcher RSS (recorded separately, never called the job peak).
peak="RSS_UNAVAILABLE"; source="RSS_UNAVAILABLE"; launcher_mb="RSS_UNAVAILABLE"
[ -n "$launcher_peak" ] && launcher_mb="$((launcher_peak/1024))"
jobrss=""
if [ -n "${SLURM_JOB_ID:-}" ] && command -v sacct >/dev/null 2>&1; then
  jobrss="$(sacct -j "$SLURM_JOB_ID" --format=MaxRSS --noheader -P 2>/dev/null \
            | awk 'NF {print $1}' | sort -h | tail -1)"
  case "$jobrss" in
    *G) peak="$(awk -v v="${jobrss%G}" 'BEGIN{printf "%d", v*1024}')"; source="SLURM_SACCT_MAXRSS";;
    *M) peak="${jobrss%M}"; source="SLURM_SACCT_MAXRSS";;
  esac
fi
if [ "$source" = "RSS_UNAVAILABLE" ] && [ -r /sys/fs/cgroup/memory.peak ]; then
  b="$(cat /sys/fs/cgroup/memory.peak 2>/dev/null || true)"
  case "$b" in ''|*[!0-9]*) :;; *) peak="$((b/1024/1024))"; source="CGROUP_MEMORY_PEAK";; esac
fi
if [ "$source" = "RSS_UNAVAILABLE" ] && [ -s "$base.rss_samples" ]; then
  kb="$(sort -n "$base.rss_samples" | tail -1)"
  case "$kb" in ''|*[!0-9]*) :;; *) peak="$((kb/1024))"; source="PROCESS_TREE_SUM_VMHWM";; esac
fi
[ "$source" = "RSS_UNAVAILABLE" ] && [ "$launcher_mb" != "RSS_UNAVAILABLE" ] && \
  source="LAUNCHER_ONLY_NOT_JOB_LEVEL"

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
restart_gap="NO"
grep -q 'Calculation continues using' "$base.out" 2>/dev/null && restart_gap="YES"
file_sha() { [ -s "$1" ] && sha256sum "$1" | cut -d' ' -f1 || echo "NONE"; }
scheduler_job="${SLURM_JOB_ID:-${PBS_JOBID:-${PHASE24_JOB_ID:-$job_id}}}"
{
  echo "runner=phase24_run_one.sh"
  echo "job_id=$scheduler_job"
  echo "phase24_job_id=$job_id"
  echo "job_group=${PHASE24_JOB_GROUP:-UNSET}"
  echo "project=$project"
  echo "run_dir=$run_dir"
  echo "hostname=$(hostname)"
  echo "scheduler=${PHASE24_SCHEDULER:-${SLURM_JOB_ID:+slurm}}"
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
  echo "stderr_file=$base.stderr"
  echo "stderr_sha256=$(file_sha "$base.stderr")"
  echo "started_utc=$started"
  echo "finished_utc=$finished"
  echo "wall_seconds=$wall"
  echo "peak_rss_mb=$peak"
  echo "peak_rss_source=$source"
  echo "launcher_rss_mb=$launcher_mb"
  echo "OMP_NUM_THREADS=$omp"
  echo "allocated_tasks=${SLURM_NTASKS:-${PBS_NP:-UNKNOWN}}"
  echo "cpus_per_task=${SLURM_CPUS_PER_TASK:-${NCPUS:-UNKNOWN}}"
  echo "allocated_cpus=${SLURM_CPUS_PER_TASK:-${NCPUS:-UNKNOWN}}"
  echo "total_allocated_cpus=${SLURM_CPUS_ON_NODE:-${NCPUS:-UNKNOWN}}"
  echo "allocated_memory=${SLURM_MEM_PER_NODE:-${PHASE24_ALLOCATED_MEMORY:-UNKNOWN}}"
  echo "walltime_limit=${SLURM_JOB_TIME_LIMIT:-${PHASE24_WALLTIME:-UNKNOWN}}"
  echo "scf_converged_blocks=$scf"
  echo "scf_not_converged_blocks=$scf_bad"
  echo "exit_code=$code"
  echo "scheduler_state=$state"
  echo "scientific_state=$opt"
  echo "wfn_restart_fell_back_to_atomic=$restart_gap"
  echo "wfn_sha256=$(file_sha "${project}-RESTART.wfn")"
  echo "restart_sha256=$(file_sha "${project}-1.restart")"
  echo "trajectory_sha256=$(file_sha "${project}-pos-1.xyz")"
  echo "final_xyz_sha256=$(file_sha "${project}-pos-1.xyz")"
} > "$base.resources"
cat > "$base.jobmeta.json" <<EOF
{"phase": 24, "job_id": "$scheduler_job", "phase24_job_id": "$job_id",
 "job_group": "${PHASE24_JOB_GROUP:-UNSET}", "project": "$project",
 "run_dir": "$run_dir", "input_sha256": "$actual", "output_sha256": "$out_sha",
 "exit_code": $code, "scf_converged": $([ "$scf" -gt 0 ] && echo true || echo false),
 "scheduler_state": "$state", "scientific_state": "$opt"}
EOF
exit "$code"
