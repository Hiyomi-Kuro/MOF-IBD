#!/usr/bin/env bash
# Rebuild the MOF_IBD Linux/Ubuntu Python 3.12 environment and native Zeo++.
# Run from anywhere:
#   bash 07_科研代码/scripts/setup_linux_env.sh
# Optional: --rebuild-zeopp forces recompiling Zeo++ from the pinned source.
# All logs and temporary downloads go under .tmp/runs/YYYY-MM-DD/linux_setup/.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
export PYTHONUTF8=1

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
WORKSPACE="$ROOT/07_科研代码"
RUN_DATE="$(date +%F)"
LOG_DIR="$ROOT/.tmp/runs/$RUN_DATE/linux_setup"
mkdir -p "$LOG_DIR"

REBUILD_ZEO=0
for arg in "$@"; do
    case "$arg" in
        --rebuild-zeopp) REBUILD_ZEO=1 ;;
        *) echo "Unknown argument: $arg" >&2; exit 2 ;;
    esac
done

for tool in git make g++ curl tar sha256sum; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        echo "Error: required build tool not found on PATH: $tool (on Ubuntu/Debian: sudo apt-get install git make g++ curl tar coreutils)" >&2
        exit 1
    fi
done

PYTHON_BIN="${PYTHON_BIN:-python3.12}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    echo "Error: $PYTHON_BIN not found on PATH. Install 64-bit Python 3.12 (for example via uv or your package manager), then rerun." >&2
    exit 1
fi
PY_VERSION="$("$PYTHON_BIN" -c 'import sys; print(".".join(map(str, sys.version_info[:3])))')"
PY_BITS="$("$PYTHON_BIN" -c 'import struct; print(struct.calcsize("P") * 8)')"
if [[ "$PY_VERSION" != 3.12.* ]] || [[ "$PY_BITS" != "64" ]]; then
    echo "Error: need 64-bit Python 3.12.x, got $PY_VERSION ($PY_BITS-bit)" >&2
    exit 1
fi
echo "Python: $PYTHON_BIN ($PY_VERSION, $PY_BITS-bit)"

if [[ ! -x "$ROOT/.venv/bin/python" ]]; then
    echo "Creating .venv ..."
    "$PYTHON_BIN" -m venv "$ROOT/.venv" > "$LOG_DIR/venv_create.log" 2>&1
fi
VENV_PY="$ROOT/.venv/bin/python"
"$VENV_PY" -m pip install --upgrade pip 2>&1 | tee "$LOG_DIR/pip_upgrade.log"
"$VENV_PY" -m pip install -r "$WORKSPACE/environments/python-science-requirements.txt" 2>&1 | tee "$LOG_DIR/pip_install.log"

ZEO_SRC="$ROOT/02_GitHub工具/third_party/zeopp-lsmo/source"
ZEO_COMMIT="e4bb4db054bd3a8b11f1075e4bc48ae73bc22ba9"
if [[ ! -d "$ZEO_SRC/.git" ]]; then
    mkdir -p "$(dirname "$ZEO_SRC")"
    git clone https://github.com/lsmo-epfl/zeopp-lsmo.git "$ZEO_SRC" 2>&1 | tee "$LOG_DIR/zeopp_clone.log"
fi
if ! git -C "$ZEO_SRC" cat-file -e "${ZEO_COMMIT}^{commit}" 2>/dev/null; then
    git -C "$ZEO_SRC" fetch origin "$ZEO_COMMIT" 2>&1 | tee -a "$LOG_DIR/zeopp_clone.log"
fi
git -C "$ZEO_SRC" checkout --detach "$ZEO_COMMIT" 2>&1 | tee -a "$LOG_DIR/zeopp_clone.log"
ACTUAL_COMMIT="$(git -C "$ZEO_SRC" rev-parse HEAD)"
if [[ "$ACTUAL_COMMIT" != "$ZEO_COMMIT" ]]; then
    echo "Error: Zeo++ source HEAD $ACTUAL_COMMIT != pinned $ZEO_COMMIT" >&2
    exit 1
fi

EIGEN_DENSE="$ZEO_SRC/zeo++/eigen3/Eigen/Dense"
if [[ ! -f "$EIGEN_DENSE" ]]; then
    echo "Downloading Eigen 3.2.7 ..."
    EIGEN_ARCHIVE="$LOG_DIR/eigen-3.2.7.tar.bz2"
    curl -fL --retry 3 -o "$EIGEN_ARCHIVE" \
        "https://gitlab.com/libeigen/eigen/-/archive/3.2.7/eigen-3.2.7.tar.bz2"
    echo "f7634cd27be528eaee8d7c1f39ffd5d7ee099176e59fa05c763e95e3ac35d991  $EIGEN_ARCHIVE" | sha256sum -c -
    mkdir -p "$ZEO_SRC/zeo++/eigen3"
    tar -xjf "$EIGEN_ARCHIVE" -C "$ZEO_SRC/zeo++/eigen3" --strip-components=1
fi

if [[ ! -x "$ZEO_SRC/zeo++/network" ]] || [[ "$REBUILD_ZEO" -eq 1 ]]; then
    JOBS="$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 2)"
    echo "Building voro++ and Zeo++ (jobs=$JOBS) ..."
    make -C "$ZEO_SRC/voro++" -j"$JOBS" > "$LOG_DIR/zeopp_build.log" 2>&1
    make -C "$ZEO_SRC/zeo++" -j"$JOBS" >> "$LOG_DIR/zeopp_build.log" 2>&1
fi
if [[ ! -x "$ZEO_SRC/zeo++/network" ]]; then
    echo "Error: Zeo++ build did not produce $ZEO_SRC/zeo++/network" >&2
    exit 1
fi

VERIFY_WORKDIR="$LOG_DIR/zeopp_edi_verify_$(date +%Y%m%dT%H%M%S)_$$"
echo "Verifying native Zeo++ against official EDI fixtures ..."
"$VENV_PY" "$WORKSPACE/scripts/verify_zeopp_reference.py" \
    --binary "$ZEO_SRC/zeo++/network" \
    --tests-dir "$WORKSPACE/tests/fixtures/zeopp_edi" \
    --workdir "$VERIFY_WORKDIR" > "$LOG_DIR/zeopp_edi_verify.log" 2>&1
echo "Zeo++ EDI regression PASS (log: $LOG_DIR/zeopp_edi_verify.log)"

echo "Running portability check ..."
"$VENV_PY" "$WORKSPACE/scripts/check_portability.py" --root "$ROOT"
echo "Linux/Ubuntu environment ready. Next: . 07_科研代码/scripts/set_workspace_env.sh"
