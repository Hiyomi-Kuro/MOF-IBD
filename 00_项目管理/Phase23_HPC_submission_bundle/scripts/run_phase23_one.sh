#!/usr/bin/env bash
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
