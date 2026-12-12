#!/usr/bin/env bash
# Phase 28 standalone preflight wrapper (must run inside a scheduler job).
# The record keeps the inherited `phase26_preflight` schema; PHASE28_* variables
# are primary and PHASE26_* remain accepted as legacy aliases.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
source "$here/setup_env.sh"
out="${1:-$PWD/preflight.json}"
exec "${PHASE28_PYTHON:-python3}" "$here/phase28_build_preflight.py" \
  --out "$out" --workdir "$PWD"
