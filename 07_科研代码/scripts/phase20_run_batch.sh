#!/usr/bin/env bash
# Phase 20 serial batch driver for the improper scan.
#
# Runs every <prefix>*.inp in a directory, strictly one at a time, through
# phase20_run_cp2k.sh.  Existing outputs are skipped (never overwritten), a
# failure stops the batch unless CONTINUE_ON_ERROR=1, and a batch log records
# the per-point exit code, wall time and peak RSS.
#
# Usage: phase20_run_batch.sh <dir> <prefix> [OMP_NUM_THREADS]
set -uo pipefail

if [ $# -lt 2 ]; then
  echo "usage: $0 <dir> <prefix> [OMP_NUM_THREADS]" >&2
  exit 2
fi
dir="$1"; prefix="$2"; omp="${3:-4}"
runner="$(cd "$(dirname "$0")" && pwd)/phase20_run_cp2k.sh"
log="$dir/batch_${prefix}.log"

mapfile -t inputs < <(ls -1 "$dir"/${prefix}*.inp 2>/dev/null | sort)
if [ "${#inputs[@]}" -eq 0 ]; then
  echo "no inputs matching $dir/${prefix}*.inp" >&2
  exit 2
fi

echo "batch start $(date -u +%Y-%m-%dT%H:%M:%SZ) n=${#inputs[@]}" > "$log"
for inp in "${inputs[@]}"; do
  base="${inp%.inp}"
  if [ -e "${base}.out" ]; then
    echo "skip (exists) $(basename "$inp")" | tee -a "$log"
    continue
  fi
  # Hard serialisation: refuse if any CP2K is already running.
  if pgrep -af 'cp2k\.psmp' >/dev/null 2>&1; then
    echo "abort: another CP2K process is running" | tee -a "$log"
    exit 5
  fi
  echo "run $(basename "$inp") $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a "$log"
  bash "$runner" "$inp" "$omp" >> "$log" 2>&1
  rc=$?
  echo "done $(basename "$inp") exit=$rc $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a "$log"
  if [ "$rc" -ne 0 ] && [ "${CONTINUE_ON_ERROR:-0}" != "1" ]; then
    echo "batch stopped on non-zero exit ($rc)" | tee -a "$log"
    exit "$rc"
  fi
done
echo "batch end $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a "$log"
