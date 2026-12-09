#!/usr/bin/env bash
# Phase 19 CP2K batch driver.  Runs every *.inp in a directory, one at a time,
# through phase19_run_cp2k.sh.  Sequential by design: 8 physical cores and
# ~6 GB of free RAM cannot host two 46-atom 40 A jobs at once.
#
# Usage: phase19_run_batch.sh <dir> [OMP_NUM_THREADS] [glob]
set -uo pipefail
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

dir="${1:?usage: $0 <dir> [OMP_NUM_THREADS] [glob]}"
omp="${2:-4}"
pattern="${3:-*.inp}"

shopt -s nullglob
files=("$dir"/$pattern)
if [ ${#files[@]} -eq 0 ]; then
  echo "no .inp files matched $dir/$pattern" >&2
  exit 2
fi
for f in "${files[@]}"; do
  [ -e "${f%.inp}.out" ] && { echo "[skip] $(basename "$f") (output exists)"; continue; }
  bash "$script_dir/phase19_run_cp2k.sh" "$f" "$omp"
done
echo "BATCH_DONE $(basename "$dir")"
