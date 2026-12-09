#!/usr/bin/env bash
# Phase 18 CP2K runner (WSL/Linux).  Does not modify inputs or overwrite outputs.
# Usage: phase18_run_cp2k.sh <input.inp> [--force]
# Env:   CP2K_BIN, CP2K_DATA_DIR, OMP_NUM_THREADS
set -euo pipefail
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$script_dir/../.." && pwd)"

if [ $# -lt 1 ]; then
  echo "usage: $0 <input.inp> [--force]" >&2
  exit 2
fi
inp="$1"
force="${2:-}"
[ -f "$inp" ] || { echo "missing input: $inp" >&2; exit 2; }

cp2k_bin="${CP2K_BIN:-/opt/micromamba/envs/cp2k/bin/cp2k.psmp}"
[ -x "$cp2k_bin" ] || { echo "missing CP2K binary: $cp2k_bin" >&2; exit 3; }
data_dir="${CP2K_DATA_DIR:-$(cd "$(dirname "$cp2k_bin")/../share/cp2k/data" 2>/dev/null && pwd)}"
[ -d "$data_dir" ] || { echo "missing CP2K data dir: $data_dir" >&2; exit 3; }

out="${inp%.inp}.out"
if [ -e "$out" ] && [ "$force" != "--force" ]; then
  echo "refusing to overwrite existing output: $out" >&2
  exit 4
fi

export CP2K_DATA_DIR="$data_dir"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-4}"
export OPENBLAS_NUM_THREADS=1

echo "CP2K_BIN=$cp2k_bin" > "${out%.out}.run.txt"
echo "CP2K_DATA_DIR=$data_dir" >> "${out%.out}.run.txt"
echo "OMP_NUM_THREADS=$OMP_NUM_THREADS" >> "${out%.out}.run.txt"
echo "input_sha256=$(sha256sum "$inp" | cut -d' ' -f1)" >> "${out%.out}.run.txt"
echo "started_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "${out%.out}.run.txt"

set +e
"$cp2k_bin" -i "$inp" -o "$out"
code=$?
set -e
echo "exit_code=$code" >> "${out%.out}.run.txt"
echo "finished_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "${out%.out}.run.txt"
printf '%s\n' "$code" > "${out%.out}.exit_code"
exit "$code"
