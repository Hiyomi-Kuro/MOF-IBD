#!/usr/bin/env bash
# Phase 26 standalone preflight wrapper (must run inside a scheduler job).
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
source "$here/setup_env.sh"
out="${1:-$PWD/preflight.json}"
exec "${PHASE26_PYTHON:-python3}" "$here/phase26_build_preflight.py" \
  --out "$out" --workdir "$PWD"
