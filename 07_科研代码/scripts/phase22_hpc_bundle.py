#!/usr/bin/env python
"""Build the Phase 22 HPC submission bundle from an explicit allowlist.

The Phase 21 bundle copied ``*.inp`` from four directories into a destination
that was never cleaned, so two stale inputs (``upa_fire.inp``,
``upa_fire2.inp``) survived after they had been rejected by CP2K 2026.2.  Its
``job_manifest.csv`` had 24 inputs while ``SHA256SUMS.csv`` covered 26, and its
``submit_all_*.sh`` globbed every ``.inp`` instead of reading the manifest.

Phase 22 therefore:

* names every job explicitly (no directory globs);
* builds into a staging directory, verifies it, and only then replaces the
  destination;
* records every Phase 21 bundle input in a disposition table, including the
  two orphans and the 13 invalid fused-ring scans;
* never touches ``00_项目管理/Phase21_HPC_submission_bundle``.

Job groups and initial states
-----------------------------
smoke_test              READY
force_convergence       READY
optimizer_screen        WAIT_FORCE_QC
optimizer_continuation  WAIT_SCREEN          (no input yet)
improper_C16            WAIT_GEOMETRY
improper_C17            WAIT_METHOD_VALIDATION (no input yet)

Only ``READY`` rows may be submitted, and only through the Phase 22 submit
scripts.  ``FIRE``/``FIRE2``, the Phase 21 fused-ring scans and the 200-step
production candidate are explicitly excluded/held.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

import phase19_cp2k_inputs as core

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "00_项目管理/Phase22_HPC_submission_bundle"
PHASE21_BUNDLE = ROOT / "00_项目管理/Phase21_HPC_submission_bundle"
PHASE22_UPA = ROOT / "03_UPA分子研究/Phase22_UPA_QM"
PHASE22_IMPROPER = ROOT / "03_UPA分子研究/Phase22_improper_QM"

GROUPS = [
    {"job_group": "smoke_test", "initial_status": "READY", "prerequisite": "NONE",
     "description": "CP2K 2026.2/data-directory/force-table smoke test (water dimer)."},
    {"job_group": "force_convergence", "initial_status": "READY", "prerequisite": "NONE",
     "description": "300 Ry ENERGY_FORCE on the Phase 20 force250 geometry."},
    {"job_group": "optimizer_screen", "initial_status": "WAIT_FORCE_QC",
     "prerequisite": "force_convergence",
     "description": "Four 20-step Neutral UPA optimizer candidates A-D."},
    {"job_group": "optimizer_continuation", "initial_status": "WAIT_SCREEN",
     "prerequisite": "optimizer_screen",
     "description": "Production continuation from the chosen screen job (generated after screening)."},
    {"job_group": "improper_C16", "initial_status": "WAIT_GEOMETRY",
     "prerequisite": "optimizer_continuation",
     "description": "Corrected C16 improper scan (24-26-25-46), rebuilt on the converged geometry."},
    {"job_group": "improper_C17", "initial_status": "WAIT_METHOD_VALIDATION",
     "prerequisite": "restraint_validation",
     "description": "C17 ring-coupled method; no inputs are generated until a method is validated."},
]

PHASE21_DISPOSITIONS = {
    "upa_fire.inp": ("EXCLUDED_INPUT_ERROR", "CP2K 2026.2 rejects the FIRE optimizer input"),
    "upa_fire2.inp": ("EXCLUDED_INPUT_ERROR", "CP2K 2026.2 rejects the FIRE2 optimizer input"),
    "upa_bfgs_tr010_production.inp": ("HELD_UNTIL_SCREEN",
                                      "200-step production candidate; not part of the first screen"),
}
PHASE21_SCREEN = ("upa_bfgs_default.inp", "upa_bfgs_tr005.inp", "upa_bfgs_tr010.inp",
                  "upa_lbfgs.inp", "upa_cg.inp")
PHASE21_ANCHORS = ("anchor_devm05.inp", "anchor_devm30.inp",
                   "anchor_devp00.inp", "anchor_devp30.inp")
C16_TAGS = ("devm30", "devm25", "devm20", "devm15", "devm10", "devm05", "devp00",
            "devp05", "devp10", "devp15", "devp20", "devp25", "devp30")


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def generated_smoke_input(path: Path) -> None:
    if path.exists():
        return
    atoms = [("O", 10.0, 10.0, 10.0), ("H", 10.757, 10.586, 10.0),
             ("H", 9.243, 10.586, 10.0), ("O", 10.0, 10.0, 12.9),
             ("H", 10.757, 10.586, 12.9), ("H", 9.243, 10.586, 12.9)]
    header = ("# Phase 22 HPC smoke test - water dimer ENERGY_FORCE.\n"
              "# Purpose: verify the target CP2K build, BASIS_MOLOPT, GTH_POTENTIALS, "
              "dftd3.dat, the 300 Ry grid, the FORCES table and the resource recorder.\n"
              "# This is a 6-atom systems check, not a scientific result.\n")
    text = core.render(project="phase22_smoke_water_dimer", atoms=atoms, charge=0,
                       multiplicity=1, box=20.0, cutoff=300.0, rel_cutoff=80.0,
                       basis_family="TZV2P", run_type="ENERGY_FORCE", psolver="ANALYTIC",
                       header=header)
    core.write_input(path, text)


def build_sources() -> list:
    """Return the explicit source list with job metadata (no globs)."""
    from phase22_build_upa_inputs import SCREEN  # local import keeps CLI light

    sources = []
    smoke = PHASE22_UPA / "smoke/smoke_water_dimer_energy_force.inp"
    generated_smoke_input(smoke)
    sources.append(dict(job_id="smoke_water_dimer", job_group="smoke_test",
                        source=smoke, run_type="ENERGY_FORCE", n_atoms=6,
                        cutoff=300, notes="preflight smoke; 6 atoms"))
    sources.append(dict(
        job_id="force300",
        job_group="force_convergence",
        source=ROOT / "03_UPA分子研究/Phase21_UPA_QM/forces/upa_neutral_c1_force300.inp",
        run_type="ENERGY_FORCE", n_atoms=46, cutoff=300,
        notes="same geometry as Phase 20 force250; read-only Phase 21 source"))
    for label, optimizer, tr in SCREEN:
        sources.append(dict(
            job_id=f"optimizer_screen_{label}",
            job_group="optimizer_screen",
            source=PHASE22_UPA / f"optimizers/upa_neutral_c1_screen_{label}.inp",
            run_type="GEO_OPT", n_atoms=46, cutoff=300,
            notes=f"optimizer {optimizer}" + (f" TRUST_RADIUS {tr:g}" if tr is not None else "")))
    for tag in C16_TAGS:
        p = PHASE22_IMPROPER / f"C16_scan/c16_{tag}.inp"
        if not p.exists():
            raise SystemExit(f"missing expected C16 input: {p}")
        sources.append(dict(
            job_id=f"improper_C16_{tag}",
            job_group="improper_C16", source=p, run_type="ENERGY", n_atoms=46,
            cutoff=300, notes="corrected Amber order 24-26-25-46; needs converged geometry"))
    actual = {p.stem for p in (PHASE22_IMPROPER / "C16_scan").glob("c16_*.inp")}
    extra = actual - {f"c16_{tag}" for tag in C16_TAGS}
    if extra:
        raise SystemExit(f"unexpected C16 inputs (not in allowlist): {sorted(extra)}")
    return sources


def phase21_disposition() -> list:
    rows = []
    manifest = PHASE21_BUNDLE / "job_manifest.csv"
    listed = set()
    if manifest.exists():
        with manifest.open(encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                listed.add(Path(row["input"]).name)
    for p in sorted((PHASE21_BUNDLE / "inputs").rglob("*.inp")):
        name = p.name
        if name in PHASE21_DISPOSITIONS:
            disposition, reason = PHASE21_DISPOSITIONS[name]
        elif name.startswith("fused_"):
            disposition = "INVALID_GEOMETRY_PENDING_REBUILD"
            reason = ("centre-first quartet 19-18-20-27 + 0 deg planar reference + ring atom "
                      "N6 moved about N3-C13; bonds broken by up to 0.46 A")
        elif name == "upa_neutral_c1_force300.inp":
            disposition = "COPIED_TO_PHASE22_FORCE_CONVERGENCE"
            reason = "read-only copy into the Phase 22 force_convergence group"
        elif name in PHASE21_ANCHORS:
            disposition = "HELD_DUPLICATE_OF_PHASE20_AMIDE_SCAN"
            reason = "amide improper already scanned in Phase 20; not a Phase 22 priority"
        elif name in PHASE21_SCREEN:
            disposition = "SUPERSEDED_BY_PHASE22_SCREEN"
            reason = "Phase 22 rebuilds A-D with an explicit optimizer-only diff audit"
        else:
            disposition = "UNCLASSIFIED_REVIEW"
            reason = "no Phase 22 disposition recorded"
        rows.append({"file": name, "relative_path": p.relative_to(ROOT).as_posix(),
                     "sha256": sha(p), "listed_in_phase21_job_manifest": name in listed,
                     "disposition": disposition, "reason": reason})
    return rows


def write_scripts(dest: Path) -> None:
    scripts = dest / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    (scripts / "setup_env.sh").write_text(SETUP, encoding="utf-8", newline="\n")
    (scripts / "run_phase22_one.sh").write_text(RUN_ONE, encoding="utf-8", newline="\n")
    (scripts / "preflight_phase22.sh").write_text(PREFLIGHT, encoding="utf-8", newline="\n")
    (scripts / "submit_phase22_slurm.sh").write_text(SUBMIT_SLURM, encoding="utf-8", newline="\n")
    (scripts / "submit_phase22_pbs.sh").write_text(SUBMIT_PBS, encoding="utf-8", newline="\n")
    (scripts / "submit_one_pbs.pbs").write_text(PBS_JOB, encoding="utf-8", newline="\n")


SETUP = r"""#!/usr/bin/env bash
# Edit for the target cluster.  Nothing here is submitted automatically.
export CP2K_BIN="${CP2K_BIN:-cp2k.psmp}"
export CP2K_DATA_DIR="${CP2K_DATA_DIR:-/path/to/cp2k/data}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-8}"
export OPENBLAS_NUM_THREADS=1
export PHASE22_EXPECTED_CP2K="${PHASE22_EXPECTED_CP2K:-2026.2}"
"""


PREFLIGHT = r"""#!/usr/bin/env bash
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
"""


RUN_ONE = r"""#!/usr/bin/env bash
# Run one Phase 22 job: verify SHA, refuse overwrite, record real resources.
# usage: run_phase22_one.sh <job_id> <input.inp> <expected_input_sha256>
set -uo pipefail
job_id="$1"; inp="$2"; expect="$3"
[ -f "$inp" ] || { echo "missing $inp" >&2; exit 2; }
dir="$(cd "$(dirname "$inp")" && pwd)"
base="$(basename "${inp%.inp}")"
cd "$dir" || exit 3
[ -e "$base.out" ] && { echo "refusing to overwrite $base.out" >&2; exit 4; }
actual="$(sha256sum "$base.inp" | cut -d' ' -f1)"
[ "$actual" = "$expect" ] || { echo "input SHA mismatch: $actual != $expect" >&2; exit 5; }
cp2k="${CP2K_BIN:-cp2k.psmp}"
[ -x "$cp2k" ] || cp2k="$(command -v "$cp2k" || true)"
[ -n "$cp2k" ] || { echo "CP2K binary not found" >&2; exit 6; }
data_dir="${CP2K_DATA_DIR:-}"
for f in BASIS_MOLOPT BASIS_MOLOPT_UCL GTH_POTENTIALS dftd3.dat; do
  [ -e "$data_dir/$f" ] || { echo "missing data file $data_dir/$f" >&2; exit 7; }
done
started="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; t0="$(date +%s)"
peak="RSS_UNAVAILABLE"; source="RSS_UNAVAILABLE"
if [ -x /usr/bin/time ]; then
  /usr/bin/time -v -o "$base.time" "$cp2k" -i "$base.inp" -o "$base.out"
  code=$?
  if grep -q "Maximum resident set size" "$base.time"; then
    kb="$(awk -F: '/Maximum resident set size/ {gsub(/ /,"",$2); print $2}' "$base.time")"
    peak="$((kb/1024))"; source="/usr/bin/time -v"
  fi
else
  "$cp2k" -i "$base.inp" -o "$base.out"
  code=$?
fi
finished="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; wall="$(( $(date +%s) - t0 ))"
echo "$code" > "$base.exit_code"
out_sha="$(sha256sum "$base.out" 2>/dev/null | cut -d' ' -f1)"
version="$("$cp2k" --version 2>/dev/null | awk '/CP2K version/ {print $3; exit}')"
bin_path="$(command -v "$cp2k" || echo "$cp2k")"
bin_sha="$(sha256sum "$bin_path" 2>/dev/null | cut -d' ' -f1)"
scf="$(grep -c 'SCF run converged' "$base.out" 2>/dev/null || true)"
state="COMPLETED"
[ "$code" -ne 0 ] && state="FAILED"
{
  echo "runner=phase22_run_one.sh"
  echo "job_id=${SLURM_JOB_ID:-${PBS_JOBID:-${PHASE22_JOB_ID:-$job_id}}}"
  echo "hostname=$(hostname)"
  echo "cp2k_version=$version"
  echo "binary_path=$bin_path"
  echo "binary_sha256=$bin_sha"
  echo "CP2K_DATA_DIR=$data_dir"
  echo "input_file=$base.inp"
  echo "input_sha256=$actual"
  echo "output_file=$base.out"
  echo "output_sha256=$out_sha"
  echo "started_utc=$started"
  echo "finished_utc=$finished"
  echo "wall_seconds=$wall"
  echo "peak_rss_mb=$peak"
  echo "peak_rss_source=$source"
  echo "OMP_NUM_THREADS=${OMP_NUM_THREADS:-UNSET}"
  echo "allocated_cpus=${SLURM_CPUS_PER_TASK:-${NCPUS:-UNKNOWN}}"
  echo "allocated_memory=${SLURM_MEM_PER_NODE:-${PHASE22_ALLOCATED_MEMORY:-UNKNOWN}}"
  echo "scf_converged_blocks=$scf"
  echo "exit_code=$code"
  echo "scheduler_state=$state"
} > "$base.resources"
# machine-readable smoke marker
cat > "$base.jobmeta.json" <<EOF
{"job_id": "${SLURM_JOB_ID:-${PBS_JOBID:-${PHASE22_JOB_ID:-$job_id}}}", "input_sha256": "$actual",
 "output_sha256": "$out_sha", "exit_code": $code,
 "scf_converged": $([ "$scf" -gt 0 ] && echo true || echo false)}
EOF
exit "$code"
"""


SUBMIT_SLURM = r"""#!/usr/bin/env bash
# Phase 22 SLURM submitter.  DRY-RUN by default; --submit is required.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; bundle="$(cd "$here/.." && pwd)"
source "$here/setup_env.sh"
groups=""; submit=0; maxc=1
while [ $# -gt 0 ]; do
  case "$1" in
    --group) groups="${groups}${2},"; shift 2;;
    --submit) submit=1; shift;;
    --max-concurrent) maxc="$2"; shift 2;;
    *) echo "unknown argument $1" >&2; exit 2;;
  esac
done
[ -n "$groups" ] || { echo "usage: $0 --group GROUP [--group GROUP] [--submit]" >&2; exit 2; }
manifest="$bundle/job_manifest.csv"
[ -f "$manifest" ] || { echo "missing manifest" >&2; exit 3; }
# preflight is mandatory before --submit
if [ "$submit" -eq 1 ]; then
  [ -f "$bundle/preflight.json" ] || { echo "run preflight_phase22.sh first" >&2; exit 4; }
  bash "$here/preflight_phase22.sh" || { echo "preflight failed" >&2; exit 5; }
fi
# only READY rows of the requested groups; never a glob
rows="$(awk -F, -v G="$groups" 'BEGIN{n=split(G,a,",");for(i=1;i<=n;i++)g[a[i]]=1}
  NR>1 && ($2 in g) && $21=="READY" {print $1"|"$4"|"$7}' "$manifest")"
if [ -z "$rows" ]; then echo "no READY jobs in requested group(s): $groups"; exit 0; fi
count=0
while IFS='|' read -r job input sha; do
  [ -n "$job" ] || continue
  base="${input%.inp}"
  if [ -e "$bundle/$base.out" ]; then echo "refusing: $base.out already exists" >&2; exit 6; fi
  if [ "$submit" -eq 0 ]; then
    echo "[dry-run] sbatch --job-name=$job --wrap=\"bash $here/run_phase22_one.sh $job $bundle/$input $sha\""
    count=$((count+1))
    continue
  fi
  while :; do
    running="$(squeue -u "$USER" -h -o %j 2>/dev/null | grep -c '^phase22_' || true)"
    [ "$running" -lt "$maxc" ] && break
    echo "waiting: $running Phase 22 jobs running (max $maxc)"; sleep 60
  done
  sbatch --job-name="phase22_$job" --nodes=1 --ntasks=1 --cpus-per-task="${OMP_NUM_THREADS:-8}" \
    --mem=64G --time=48:00:00 --output="phase22_%x_%j.log" --export=ALL \
    --wrap="bash $here/run_phase22_one.sh $job $bundle/$input $sha"
  count=$((count+1))
done <<< "$rows"
[ "$submit" -eq 0 ] && echo "[dry-run] $count job(s) would be submitted (no sbatch called)"
exit 0
"""


SUBMIT_PBS = r"""#!/usr/bin/env bash
# Phase 22 PBS submitter.  DRY-RUN by default; --submit is required.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; bundle="$(cd "$here/.." && pwd)"
source "$here/setup_env.sh"
groups=""; submit=0; maxc=1
while [ $# -gt 0 ]; do
  case "$1" in
    --group) groups="${groups}${2},"; shift 2;;
    --submit) submit=1; shift;;
    --max-concurrent) maxc="$2"; shift 2;;
    *) echo "unknown argument $1" >&2; exit 2;;
  esac
done
[ -n "$groups" ] || { echo "usage: $0 --group GROUP [--group GROUP] [--submit]" >&2; exit 2; }
manifest="$bundle/job_manifest.csv"
if [ "$submit" -eq 1 ]; then
  [ -f "$bundle/preflight.json" ] || { echo "run preflight_phase22.sh first" >&2; exit 4; }
  bash "$here/preflight_phase22.sh" || { echo "preflight failed" >&2; exit 5; }
fi
rows="$(awk -F, -v G="$groups" 'BEGIN{n=split(G,a,",");for(i=1;i<=n;i++)g[a[i]]=1}
  NR>1 && ($2 in g) && $21=="READY" {print $1"|"$4"|"$7}' "$manifest")"
if [ -z "$rows" ]; then echo "no READY jobs in requested group(s): $groups"; exit 0; fi
count=0
while IFS='|' read -r job input sha; do
  [ -n "$job" ] || continue
  base="${input%.inp}"
  if [ -e "$bundle/$base.out" ]; then echo "refusing: $base.out already exists" >&2; exit 6; fi
  if [ "$submit" -eq 0 ]; then
    echo "[dry-run] qsub -N phase22_$job -v PHASE22_INPUT=$bundle/$input,PHASE22_SHA=$sha $here/submit_one_pbs.pbs"
    count=$((count+1))
    continue
  fi
  while :; do
    running="$(qstat -u "$USER" 2>/dev/null | grep -c 'phase22_' || true)"
    [ "$running" -lt "$maxc" ] && break
    echo "waiting: $running Phase 22 jobs running (max $maxc)"; sleep 60
  done
  qsub -N "phase22_$job" -l nodes=1:ppn="${OMP_NUM_THREADS:-8}" -l mem=64gb \
    -l walltime=48:00:00 -v "PHASE22_INPUT=$bundle/$input,PHASE22_SHA=$sha,PHASE22_RUNNER=$here/run_phase22_one.sh" \
    "$here/submit_one_pbs.pbs"
  count=$((count+1))
done <<< "$rows"
[ "$submit" -eq 0 ] && echo "[dry-run] $count job(s) would be submitted (no qsub called)"
exit 0
"""


PBS_JOB = r"""#!/usr/bin/env bash
#PBS -j oe
set -euo pipefail
cd "$PBS_O_WORKDIR"
source ./setup_env.sh
bash "$PHASE22_RUNNER" "${PBS_JOBID:-pbs}" "$PHASE22_INPUT" "$PHASE22_SHA"
"""


README = """# Phase 22 HPC submission bundle

**Status: prepared, NOT submitted.**  No remote allocation exists and no job in
this bundle has produced an `.out` file.  Nothing here is a result.

## Provenance

Built by `07_科研代码/scripts/phase22_hpc_bundle.py` from an explicit allowlist,
staged and verified with `phase22_verify_bundle.py`, then moved into place.
The Phase 21 bundle is untouched.

## Job groups

| group | initial state | prerequisite | contents |
|---|---|---|---|
| `smoke_test` | READY | NONE | 6-atom water dimer ENERGY_FORCE at 300 Ry |
| `force_convergence` | READY | NONE | 46-atom 300 Ry ENERGY_FORCE on the force250 geometry |
| `optimizer_screen` | WAIT_FORCE_QC | force_convergence | 20-step A-D candidates |
| `optimizer_continuation` | WAIT_SCREEN | optimizer_screen | generated only from a finished screen job |
| `improper_C16` | WAIT_GEOMETRY | optimizer_continuation | corrected 24-26-25-46 scan |
| `improper_C17` | WAIT_METHOD_VALIDATION | restraint_validation | no inputs until a method is validated |

Only `job_manifest.csv` rows with `status == READY` are submitted, and the
submit scripts refuse wildcards.  `excluded_registry.csv` lists every Phase 21
bundle input with its disposition (two FIRE orphans, 13 invalid fused-ring
scans, the 200-step production candidate, ...).

## Mandatory order

1. `cd scripts && ./preflight_phase22.sh` - records CP2K version, binary SHA,
   data-directory files and whether the version matches the local 2026.2.
2. `./submit_phase22_slurm.sh --group smoke_test --submit` (after a dry run).
3. Copy the smoke `.out`, `.exit_code`, `.resources`, `.jobmeta.json` back and
   verify SCF, the FORCES table and the resource fields.
4. Only then `--group force_convergence`.
5. Freeze/report the 250 vs 300 Ry force comparison; only a PASS promotes
   `optimizer_screen`.

## Resource record

`run_phase22_one.sh` writes one `.resources` file per job with: job_id,
hostname, full CP2K version, binary path+SHA256, CP2K_DATA_DIR, input/output
SHA256, start/finish UTC, wall seconds, measured peak RSS (or
`RSS_UNAVAILABLE`), RSS source (`/usr/bin/time -v` or `RSS_UNAVAILABLE`),
OMP_NUM_THREADS, allocated CPUs/memory, SCF block count, exit code and
scheduler state.  CP2K's "Estimated peak process memory" is never used as RSS.

## Hard rules

* Never run two 46-atom 300 Ry jobs on a 32 GB node.
* Never submit a `WAIT_*` row by editing the status by hand; rebuild the bundle
  with the documented promotion flag and record why.
* Never overwrite an existing `.out`.
* Never treat a submitted-but-unfinished job as a result.
"""


def write_manifest(dest: Path, sources: list) -> None:
    groups = {g["job_group"]: g for g in GROUPS}
    rows = []
    seen = set()
    for s in sources:
        src = s["source"]
        if not src.exists():
            raise SystemExit(f"allowlisted source missing: {src}")
        rel = src.relative_to(ROOT).as_posix()
        digest = sha(src)
        if digest in seen:
            raise SystemExit(f"duplicate input content: {rel}")
        seen.add(digest)
        group = groups[s["job_group"]]
        target = dest / "inputs" / s["job_group"] / src.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)
        rows.append({
            "job_id": s["job_id"],
            "job_group": s["job_group"],
            "job_name": src.stem,
            "input": target.relative_to(dest).as_posix(),
            "source": rel,
            "source_sha256": digest,
            "input_sha256": sha(target),
            "bytes": target.stat().st_size,
            "run_type": s["run_type"],
            "n_atoms": s["n_atoms"],
            "cutoff_Ry": s["cutoff"],
            "rel_cutoff_Ry": 80,
            "box_A": 20 if s["job_group"] == "smoke_test" else 30,
            "psolver": "ANALYTIC",
            "charge": 0,
            "multiplicity": 1,
            "omp_threads": 8,
            "mem_request": "64G",
            "max_walltime": "48:00:00",
            "prerequisite": group["prerequisite"],
            "status": group["initial_status"],
            "notes": s["notes"],
        })
    fields = list(rows[0])
    with (dest / "job_manifest.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    with (dest / "groups.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["job_group", "initial_status", "prerequisite",
                                           "description", "n_jobs"])
        w.writeheader()
        for g in GROUPS:
            w.writerow({**g, "n_jobs": sum(1 for r in rows if r["job_group"] == g["job_group"])})


def write_sha_sums(dest: Path) -> None:
    rows = []
    for p in sorted(dest.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS.csv":
            rows.append({"relative_path": p.relative_to(dest).as_posix(),
                         "sha256": sha(p), "bytes": p.stat().st_size})
    with (dest / "SHA256SUMS.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["relative_path", "sha256", "bytes"])
        w.writeheader()
        w.writerows(rows)


def build(dest: Path = DEST, staging: Path | None = None) -> int:
    sources = build_sources()
    staging = staging or (ROOT / ".tmp/runs/2026-12-10/phase22/bundle_staging")
    if staging.exists():
        raise SystemExit(f"staging dir exists; remove it manually or choose another: {staging}")
    staging.mkdir(parents=True)
    write_manifest(staging, sources)
    write_scripts(staging)
    (staging / "README.md").write_text(README, encoding="utf-8", newline="\n")
    with (staging / "excluded_registry.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["file", "relative_path", "sha256",
                                           "listed_in_phase21_job_manifest",
                                           "disposition", "reason"])
        w.writeheader()
        w.writerows(phase21_disposition())
    (staging / "preflight_notes.md").write_text(
        "# Preflight\n\nRun `scripts/preflight_phase22.sh` on the target cluster; it writes "
        "`preflight.json`.  The local binary is CP2K 2026.2, SHA-256 "
        "`a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4`.  A different "
        "binary SHA on the cluster is allowed only after the smoke test passes and the "
        "difference is recorded.\n", encoding="utf-8")
    write_sha_sums(staging)

    # Verify the staging bundle before it becomes the official one.
    import phase22_verify_bundle as verify
    result = verify.verify(staging)
    if not result["ok"]:
        raise SystemExit(f"staging bundle failed verification: {result['problems']}")
    if dest.exists():
        raise SystemExit(f"destination exists; refusing to overwrite: {dest}")
    shutil.move(str(staging), str(dest))
    print(json.dumps({"bundle": dest.relative_to(ROOT).as_posix(),
                      "n_inputs": result["n_inputs"],
                      "n_files": result["n_files"],
                      "verify": "PASS"}, indent=2))
    return 0


def promote(group: str, reason: str) -> int:
    """Set every row of a group to READY and record why (no results are implied)."""
    manifest = DEST / "job_manifest.csv"
    if not manifest.exists():
        raise SystemExit("bundle not built")
    with manifest.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    fields = list(rows[0])
    changed = [r["job_id"] for r in rows if r["job_group"] == group]
    if not changed:
        raise SystemExit(f"no jobs in group {group}")
    for r in rows:
        if r["job_group"] == group:
            r["status"] = "READY"
    with manifest.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    log = DEST / "promotion_log.jsonl"
    with log.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps({"group": group, "jobs": changed, "reason": reason,
                             "status": "READY"}, ensure_ascii=False) + "\n")
    write_sha_sums(DEST)
    import phase22_verify_bundle as verify
    result = verify.verify(DEST)
    if not result["ok"]:
        raise SystemExit(f"post-promotion verification failed: {result['problems']}")
    print(json.dumps({"promoted": group, "jobs": changed, "verify": "PASS"}, indent=2))
    return 0


def refresh() -> int:
    """Recopy allowlisted sources into an existing bundle and rewrite its hashes.

    Statuses and promotion history are preserved; only static content and SHA
    records change.  Used when an upstream input is regenerated (for example a
    path-format-only change to the C16 scan headers).
    """
    manifest = DEST / "job_manifest.csv"
    if not manifest.exists():
        raise SystemExit("bundle not built; run without --refresh first")
    with manifest.open(encoding="utf-8-sig", newline="") as fh:
        old_rows = list(csv.DictReader(fh))
    fields = list(old_rows[0])
    by_id = {r["job_id"]: r for r in old_rows}
    sources = build_sources()
    if {s["job_id"] for s in sources} != set(by_id):
        raise SystemExit("source allowlist and existing manifest job_ids differ")
    for s in sources:
        row = by_id[s["job_id"]]
        target = DEST / row["input"]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(s["source"], target)
        row["source"] = s["source"].relative_to(ROOT).as_posix()
        row["source_sha256"] = sha(s["source"])
        row["input_sha256"] = sha(target)
        row["bytes"] = str(target.stat().st_size)
        row["notes"] = s["notes"]
    with manifest.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(old_rows)
    with (DEST / "excluded_registry.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["file", "relative_path", "sha256",
                                           "listed_in_phase21_job_manifest",
                                           "disposition", "reason"])
        w.writeheader()
        w.writerows(phase21_disposition())
    write_scripts(DEST)
    (DEST / "README.md").write_text(README, encoding="utf-8", newline="\n")
    write_sha_sums(DEST)
    import phase22_verify_bundle as verify
    result = verify.verify(DEST)
    if not result["ok"]:
        raise SystemExit(f"refresh verification failed: {result['problems']}")
    print(json.dumps({"bundle": DEST.relative_to(ROOT).as_posix(),
                      "n_inputs": result["n_inputs"], "verify": "PASS"}, indent=2))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--promote", choices=[g["job_group"] for g in GROUPS])
    ap.add_argument("--reason", default="")
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args(argv)
    if args.promote:
        if not args.reason:
            raise SystemExit("--promote requires --reason")
        return promote(args.promote, args.reason)
    if args.refresh:
        return refresh()
    return build()


if __name__ == "__main__":
    sys.exit(main())
