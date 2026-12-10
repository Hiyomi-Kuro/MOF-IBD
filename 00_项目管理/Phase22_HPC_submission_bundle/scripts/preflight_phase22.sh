#!/usr/bin/env bash
# Verify the target CP2K build and data directory before any 46-atom job.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
source "$here/setup_env.sh"
out="$here/../preflight.json"
PY="${PYTHON:-python3}"
"$PY" - "$out" <<'PY'
import hashlib, json, os, shutil, subprocess, sys
from pathlib import Path
dest = Path(sys.argv[1])
binary = os.environ.get("CP2K_BIN", "cp2k.psmp")
data = Path(os.environ.get("CP2K_DATA_DIR", ""))
required = ["BASIS_MOLOPT", "BASIS_MOLOPT_UCL", "GTH_POTENTIALS", "dftd3.dat"]
info = {"binary": binary, "data_dir": str(data), "required_data": {}, "ok": True,
        "reasons": []}
resolved = shutil.which(binary) or (binary if Path(binary).exists() else None)
if not resolved:
    info["ok"] = False
    info["reasons"].append("CP2K_BINARY_NOT_FOUND")
else:
    info["binary_resolved"] = resolved
    info["binary_sha256"] = hashlib.sha256(Path(resolved).read_bytes()).hexdigest()
    try:
        ver = subprocess.run([resolved, "--version"], capture_output=True, text=True,
                             timeout=120).stdout
        info["version_output"] = ver.strip().splitlines()[:3]
        for line in ver.splitlines():
            if "CP2K version" in line:
                info["cp2k_version"] = line.split()[-1]
    except Exception as exc:
        info["ok"] = False
        info["reasons"].append(f"CP2K_VERSION_FAILED: {exc}")
for name in required:
    p = data / name if str(data) else Path(name)
    info["required_data"][name] = p.exists()
    if not p.exists():
        info["ok"] = False
        info["reasons"].append(f"DATA_MISSING: {name}")
expected = os.environ.get("PHASE22_EXPECTED_CP2K", "2026.2")
if info.get("cp2k_version") and info["cp2k_version"] != expected:
    info["version_matches_local"] = False
    info["reasons"].append(
        f"CP2K_VERSION {info['cp2k_version']} != local {expected}; run the smoke test "
        "and record this difference before the 46-atom jobs")
else:
    info["version_matches_local"] = True
dest.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
print(json.dumps(info, indent=2))
sys.exit(0 if info["ok"] else 1)
PY
