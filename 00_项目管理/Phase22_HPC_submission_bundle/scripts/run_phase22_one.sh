#!/usr/bin/env bash
# Run one Phase 22 job: verify SHA, refuse overwrite, record real resources.
# usage: run_phase22_one.sh <job_id> <input.inp> <expected_input_sha256>
set -uo pipefail
job_id="$1"; inp="$2"; expect="$3"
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
for f in BASIS_MOLOPT BASIS_MOLOPT_UCL GTH_POTENTIALS dftd3.dat; do
  [ -e "$data_dir/$f" ] || { echo "missing data file $data_dir/$f" >&2; exit 7; }
done
started="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; t0="$(date +%s)"
peak="RSS_UNAVAILABLE"; source="RSS_UNAVAILABLE"
if [ -x /usr/bin/time ]; then
  /usr/bin/time -v -o "$base.time" "$cp2k" -i "$base.inp" -o "$base.out"
  code=$?
  if grep -q "Maximum resident set size" "$base.time"; then
    kb="$(awk -F: '/Maximum resident set size/ {gsub(/ /,"",$2); print $2}' "$base.time")"
    peak="$((kb/1024))"; source="/usr/bin/time -v"
  fi
else
  "$cp2k" -i "$base.inp" -o "$base.out"
  code=$?
fi
finished="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; wall="$(( $(date +%s) - t0 ))"
echo "$code" > "$base.exit_code"
out_sha="$(sha256sum "$base.out" 2>/dev/null | cut -d' ' -f1)"
version="$("$cp2k" --version 2>/dev/null | awk '/CP2K version/ {print $3; exit}')"
bin_path="$(command -v "$cp2k" || echo "$cp2k")"
bin_sha="$(sha256sum "$bin_path" 2>/dev/null | cut -d' ' -f1)"
scf="$(grep -c 'SCF run converged' "$base.out" 2>/dev/null || true)"
state="COMPLETED"
[ "$code" -ne 0 ] && state="FAILED"
{
  echo "runner=phase22_run_one.sh"
  echo "job_id=${SLURM_JOB_ID:-${PBS_JOBID:-${PHASE22_JOB_ID:-$job_id}}}"
  echo "hostname=$(hostname)"
  echo "cp2k_version=$version"
  echo "binary_path=$bin_path"
  echo "binary_sha256=$bin_sha"
  echo "CP2K_DATA_DIR=$data_dir"
  echo "input_file=$base.inp"
  echo "input_sha256=$actual"
  echo "output_file=$base.out"
  echo "output_sha256=$out_sha"
  echo "started_utc=$started"
  echo "finished_utc=$finished"
  echo "wall_seconds=$wall"
  echo "peak_rss_mb=$peak"
  echo "peak_rss_source=$source"
  echo "OMP_NUM_THREADS=${OMP_NUM_THREADS:-UNSET}"
  echo "allocated_cpus=${SLURM_CPUS_PER_TASK:-${NCPUS:-UNKNOWN}}"
  echo "allocated_memory=${SLURM_MEM_PER_NODE:-${PHASE22_ALLOCATED_MEMORY:-UNKNOWN}}"
  echo "scf_converged_blocks=$scf"
  echo "exit_code=$code"
  echo "scheduler_state=$state"
} > "$base.resources"
# machine-readable smoke marker
cat > "$base.jobmeta.json" <<EOF
{"job_id": "${SLURM_JOB_ID:-${PBS_JOBID:-${PHASE22_JOB_ID:-$job_id}}}", "input_sha256": "$actual",
 "output_sha256": "$out_sha", "exit_code": $code,
 "scf_converged": $([ "$scf" -gt 0 ] && echo true || echo false)}
EOF
exit "$code"
