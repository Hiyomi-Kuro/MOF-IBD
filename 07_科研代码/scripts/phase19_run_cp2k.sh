#!/usr/bin/env bash
# Phase 19 CP2K runner (WSL/Linux).  Never modifies inputs, never overwrites an
# existing .out, and always keeps the failed output.
#
# Usage: phase19_run_cp2k.sh <input.inp> [OMP_NUM_THREADS]
# Env:   CP2K_BIN, CP2K_DATA_DIR
#
# Records next to the input:
#   <name>.out        raw CP2K stdout (kept even when the run fails)
#   <name>.exit_code  process exit code
#   <name>.run.txt    binary, data dir, OMP threads, input SHA-256, UTC stamps
#   <name>.resources  wall time, peak RSS of the cp2k process, host memory
set -uo pipefail

if [ $# -lt 1 ]; then
  echo "usage: $0 <input.inp> [OMP_NUM_THREADS]" >&2
  exit 2
fi
inp="$1"
omp="${2:-${OMP_NUM_THREADS:-4}}"
[ -f "$inp" ] || { echo "missing input: $inp" >&2; exit 2; }

cp2k_bin="${CP2K_BIN:-/opt/micromamba/envs/cp2k/bin/cp2k.psmp}"
[ -x "$cp2k_bin" ] || { echo "missing CP2K binary: $cp2k_bin" >&2; exit 3; }
data_dir="${CP2K_DATA_DIR:-$(cd "$(dirname "$cp2k_bin")/../share/cp2k/data" 2>/dev/null && pwd)}"
[ -d "$data_dir" ] || { echo "missing CP2K data dir: $data_dir" >&2; exit 3; }

base="${inp%.inp}"
out="${base}.out"
if [ -e "$out" ]; then
  echo "refusing to overwrite existing output: $out" >&2
  exit 4
fi

export CP2K_DATA_DIR="$data_dir"
export OMP_NUM_THREADS="$omp"
export OPENBLAS_NUM_THREADS=1

{
  echo "CP2K_BIN=$cp2k_bin"
  echo "CP2K_DATA_DIR=$data_dir"
  echo "OMP_NUM_THREADS=$omp"
  echo "input_sha256=$(sha256sum "$inp" | cut -d' ' -f1)"
  echo "started_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
} > "${base}.run.txt"

t0=$(date +%s)
"$cp2k_bin" -i "$inp" -o "$out" &
pid=$!
peak_kb=0
while kill -0 "$pid" 2>/dev/null; do
  # WSL1 does not expose VmHWM in /proc/<pid>/status for every process, so the
  # resident set size is sampled with ps instead of read from VmHWM.
  cur=$(ps -o rss= -p "$pid" 2>/dev/null | tr -d ' ')
  if [ -n "${cur:-}" ] && [ "$cur" -gt "$peak_kb" ] 2>/dev/null; then peak_kb=$cur; fi
  sleep 5
done
wait "$pid"
code=$?
t1=$(date +%s)

echo "exit_code=$code" >> "${base}.run.txt"
echo "finished_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "${base}.run.txt"
printf '%s\n' "$code" > "${base}.exit_code"
{
  echo "wall_seconds=$((t1 - t0))"
  echo "peak_rss_kb=$peak_kb"
  echo "peak_rss_mb=$((peak_kb / 1024))"
  awk '/MemTotal|MemAvailable|SwapTotal|SwapFree/{printf "%s=%s kB\n", $1, $2}' /proc/meminfo
} > "${base}.resources"

echo "[phase19] $(basename "$inp") exit=$code wall=$((t1 - t0))s peak_rss=$((peak_kb / 1024))MB"
exit "$code"
