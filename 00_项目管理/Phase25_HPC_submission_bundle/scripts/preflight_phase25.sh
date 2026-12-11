#!/usr/bin/env bash
# Phase 25 on-node preflight wrapper.  Run this INSIDE a scheduler job (the
# runner calls it automatically).  A login-node invocation is recorded as
# UNBOUND and can never establish TARGET_CLUSTER scope.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
source "$here/setup_env.sh"
PY="${PHASE25_PYTHON:-python3}"
out="${1:-$here/../preflight.json}"
"$PY" "$here/phase25_build_preflight.py" --out "$out"
