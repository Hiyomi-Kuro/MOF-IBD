#!/usr/bin/env bash
# Record the real target build.  Writes preflight.json; never invents a value.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
source "$here/setup_env.sh"
out="$here/../preflight.json"
PY="${PYTHON:-python3}"
"$PY" - "$out" <<'PY'
import hashlib, json, os, platform, shutil, subprocess, sys
from pathlib import Path

dest = Path(sys.argv[1])
binary = os.environ.get("CP2K_BIN", "cp2k.psmp")
data = Path(os.environ.get("CP2K_DATA_DIR", ""))
required = ["BASIS_MOLOPT", "BASIS_MOLOPT_UCL", "GTH_POTENTIALS", "dftd3.dat"]
info = {"phase": 24, "scope": "TARGET_CLUSTER", "hostname": platform.node(),
        "ok": True, "reasons": [], "data_files": {}}
resolved = shutil.which(binary) or (binary if Path(binary).exists() else None)
if not resolved:
    info["ok"] = False
    info["reasons"].append("CP2K_BINARY_NOT_FOUND")
else:
    info["binary_path"] = resolved
    info["binary_sha256"] = hashlib.sha256(Path(resolved).read_bytes()).hexdigest()
    try:
        proc = subprocess.run([resolved, "--version"], capture_output=True, text=True,
                              timeout=120)
        text = proc.stdout + proc.stderr
        info["version_output"] = text.strip().splitlines()[:6]
        for line in text.splitlines():
            low = line.lower()
            if "cp2k version" in low:
                info["cp2k_version"] = line.split()[-1]
            if "source code revision" in low:
                info["source_revision"] = line.split()[-1]
            if low.strip().startswith("cp2kflags"):
                info["cp2kflags"] = line.split(":", 1)[-1].strip()
    except Exception as exc:
        info["ok"] = False
        info["reasons"].append("CP2K_VERSION_FAILED: %s" % exc)
for name in required:
    p = data / name if str(data) else Path(name)
    exists = p.exists()
    info["data_files"][name] = (hashlib.sha256(p.read_bytes()).hexdigest()
                                if exists else "")
    if not exists:
        info["ok"] = False
        info["reasons"].append("DATA_MISSING: %s" % name)
info["data_dir"] = str(data)
info["cpu_count"] = os.cpu_count()
try:
    mem_kb = [l for l in Path("/proc/meminfo").read_text().splitlines()
              if l.startswith("MemTotal")]
    info["memory_mb"] = int(mem_kb[0].split()[1]) // 1024 if mem_kb else None
except Exception:
    info["memory_mb"] = None
info["scheduler"] = ("slurm" if shutil.which("sbatch") else
                     "pbs" if shutil.which("qsub") else "none")
for key, env in (("allocation_job_id", "SLURM_JOB_ID"),
                 ("allocation_account", "SLURM_JOB_ACCOUNT"),
                 ("allocation_partition", "SLURM_JOB_PARTITION"),
                 ("pbs_job_id", "PBS_JOBID")):
    info[key] = os.environ.get(env, "")
info["workdir"] = os.getcwd()
expected = os.environ.get("PHASE24_EXPECTED_CP2K", "2026.2")
info["expected_local_version"] = expected
info["version_matches_local"] = info.get("cp2k_version") == expected
if info.get("cp2k_version") and not info["version_matches_local"]:
    info["reasons"].append(
        "CP2K_VERSION %s != local %s: smoke only, 46-atom jobs blocked"
        % (info["cp2k_version"], expected))
info["status"] = ("PASS" if info["ok"] and info["version_matches_local"]
                  else "TARGET_BUILD_UNVERIFIED" if info["ok"] else "FAIL")
dest.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
print(json.dumps(info, indent=2))
sys.exit(0 if info["ok"] else 1)
PY
