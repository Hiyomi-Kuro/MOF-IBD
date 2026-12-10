#!/usr/bin/env bash
# Run one input through CP2K, refusing to overwrite and recording exit status.
set -uo pipefail
inp="$1"
[ -f "$inp" ] || { echo "missing $inp" >&2; exit 2; }
dir="$(cd "$(dirname "$inp")" && pwd)"
base="$(basename "${inp%.inp}")"
cd "$dir" || exit 3
if [ -e "$base.out" ]; then echo "refusing to overwrite $base.out" >&2; exit 4; fi
"${CP2K_BIN:-cp2k.psmp}" -i "$base.inp" -o "$base.out"
code=$?
echo "$code" > "$base.exit_code"
{
  echo "runner=phase21_hpc_run_one.sh"
  echo "cp2k_version=$("${CP2K_BIN:-cp2k.psmp}" --version 2>/dev/null | awk '/CP2K version/{print $3; exit}')"
  echo "input_sha256=$(sha256sum "$base.inp" | cut -d' ' -f1)"
  echo "exit_code=$code"
  echo "finished_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
} > "$base.resources"
exit "$code"
