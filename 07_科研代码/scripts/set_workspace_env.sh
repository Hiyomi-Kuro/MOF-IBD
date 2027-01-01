#!/usr/bin/env bash
# Configure the portable MOF_IBD environment for the current Linux/Ubuntu shell.
# Source from the project root:
#   . 07_科研代码/scripts/set_workspace_env.sh
# It only changes the current shell environment (PATH / PYTHONPATH / MOF_IBD_ROOT).
if [ "${BASH_SOURCE[0]}" = "$0" ]; then
    echo "Source this script instead: . 07_科研代码/scripts/set_workspace_env.sh" >&2
    exit 1
fi

_mof_script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
_mof_root="$(cd "$_mof_script_dir/../.." && pwd)"
_mof_workspace="$_mof_root/07_科研代码"

if [ -x "$_mof_root/.venv/bin/python" ]; then
    case ":$PATH:" in
        *":$_mof_root/.venv/bin:"*) ;;
        *) PATH="$_mof_root/.venv/bin:$PATH" ;;
    esac
    export PATH
fi

export MOF_IBD_ROOT="$_mof_root"
_mof_pythonpath="$_mof_workspace/src:$_mof_workspace/scripts:$_mof_workspace/tests/fixtures/zeopp_edi"
case ":${PYTHONPATH:-}:" in
    *":$_mof_workspace/src:"*) ;;
    *) PYTHONPATH="$_mof_pythonpath${PYTHONPATH:+:$PYTHONPATH}" ;;
esac
export PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1
export PYTHONUTF8=1

echo "MOF_IBD root : $MOF_IBD_ROOT"
echo "Python       : $(command -v python || true)"
echo "PYTHONPATH   : $PYTHONPATH"
echo "Environment configured. Run: python 07_科研代码/scripts/check_portability.py"

unset _mof_script_dir _mof_root _mof_workspace _mof_pythonpath
