#!/usr/bin/env python
"""Build the Phase 24 HPC submission bundle (per-job manifest, evidence gate).

Differences from Phase 23
-------------------------
* the manifest carries a per-job ``run_dir`` and ``project`` so no two runs can
  share an output directory;
* promotion is per job (``--promote-group X --job-id Y``), so a failed 300 Ry job
  cannot block a new 350 Ry job;
* the runner refuses to start when any of seven runtime artefacts already exists,
  records launcher / per-rank / scheduler memory scopes separately and captures
  stderr (needed by the WFN-restart classifier);
* the submitter is argv-only with a real queue poll (copied verbatim from
  ``phase24_hpc_submit.py``).

The Phase 23 bundle is never touched.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import sys
from pathlib import Path

import phase19_cp2k_inputs as core
import phase23_force_compare as base
import phase24_force_compare as fc24
import phase24_hpc_gate as gate

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "00_项目管理/Phase24_HPC_submission_bundle"
PHASE23_BUNDLE = ROOT / "00_项目管理/Phase23_HPC_submission_bundle"
DEFAULT_STAGING = ROOT / ".tmp/runs/2026-12-11/phase24/bundle_staging"
DEFAULT_FORCE_CUTOFF = 300.0

FIELDS = ["job_id", "job_group", "job_name", "project", "run_dir", "input",
          "source", "source_sha256", "input_sha256", "bytes", "run_type",
          "n_atoms", "cutoff_Ry", "rel_cutoff_Ry", "box_A", "psolver",
          "charge", "multiplicity", "omp_threads", "mem_request", "max_walltime",
          "prerequisite", "status", "notes"]

PHASE23_DISPOSITIONS = {
    "smoke_water_dimer_energy_force.inp": (
        "SUPERSEDED_BY_PHASE24", "Phase 24 regenerates the smoke input and runner"),
    "upa_neutral_c1_force300.inp": (
        "COPIED_TO_PHASE24_FORCE_CONVERGENCE", "same geometry, new run directory"),
}


def sha(path: Path) -> str:
    return gate.sha(path)


def rel(path: Path) -> str:
    return gate.rel(path)


def smoke_input(path: Path) -> None:
    atoms = [("O", 10.0, 10.0, 10.0), ("H", 10.757, 10.586, 10.0),
             ("H", 9.243, 10.586, 10.0), ("O", 10.0, 10.0, 12.9),
             ("H", 10.757, 10.586, 12.9), ("H", 9.243, 10.586, 12.9)]
    header = (
        "# Phase 24 HPC smoke test - 6-atom water dimer ENERGY_FORCE.\n"
        "# Purpose: prove the target CP2K build, BASIS_MOLOPT, GTH_POTENTIALS,\n"
        "# dftd3.dat, the candidate cutoff grid, the FORCES table and the runner.\n"
        "# This is a systems check, not a scientific result.\n")
    text = core.render(project="phase24_smoke_water_dimer", atoms=atoms, charge=0,
                       multiplicity=1, box=20.0, cutoff=DEFAULT_FORCE_CUTOFF,
                       rel_cutoff=80.0, basis_family="TZV2P",
                       run_type="ENERGY_FORCE", psolver="ANALYTIC", header=header)
    text = base.ensure_forces_print(text)
    core.write_input(path, text)


def write_scripts(dest: Path) -> None:
    scripts = dest / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    (scripts / "setup_env.sh").write_text(SETUP, encoding="utf-8", newline="\n")
    (scripts / "preflight_phase24.sh").write_text(PREFLIGHT, encoding="utf-8",
                                                  newline="\n")
    (scripts / "run_phase24_one.sh").write_text(RUN_ONE, encoding="utf-8", newline="\n")
    (scripts / "submit_one_pbs.pbs").write_text(PBS_JOB, encoding="utf-8", newline="\n")
    shutil.copy2(ROOT / "07_科研代码/scripts/phase24_hpc_submit.py",
                 scripts / "submit_phase24.py")


def write_manifest(dest: Path, force_cutoff: float) -> None:
    sources = [
        {"job_id": "smoke_water_dimer", "job_group": "smoke_test",
         "source": "generated: phase19_cp2k_inputs.render + FORCES print block",
         "run_type": "ENERGY_FORCE", "n_atoms": 6, "cutoff": force_cutoff, "box": 20,
         "notes": "6-atom preflight smoke at the candidate cutoff"},
        {"job_id": f"force{int(force_cutoff)}", "job_group": "force_convergence",
         "source": "generated: phase23_force_compare.build_candidate_input",
         "run_type": "ENERGY_FORCE", "n_atoms": 46, "cutoff": force_cutoff, "box": 30,
         "notes": "Phase 20 force250 geometry; only the MGRID cutoff differs"},
    ]
    groups = {g["job_group"]: g for g in gate.GROUPS}
    rows, seen = [], set()
    smoke_path = dest / "inputs/smoke_test/smoke_water_dimer_energy_force.inp"
    smoke_input(smoke_path)
    candidate_path = (dest / "inputs/force_convergence" /
                      f"upa_neutral_c1_force{int(force_cutoff)}.inp")
    fc24.base.build_candidate_input(force_cutoff, candidate_path)
    paths = {"smoke_test": smoke_path, "force_convergence": candidate_path}
    for s in sources:
        target = paths[s["job_group"]]
        digest = sha(target)
        if digest in seen:
            raise SystemExit(f"duplicate input content: {target}")
        seen.add(digest)
        spec = groups[s["job_group"]]
        project = (f"phase24_{s['job_id']}" if s["n_atoms"] == 6
                   else f"phase24_upa_neutral_c1_force{int(force_cutoff)}")
        rows.append({
            "job_id": s["job_id"], "job_group": s["job_group"],
            "job_name": target.stem, "project": project,
            "run_dir": f"runs/{s['job_id']}",
            "input": target.relative_to(dest).as_posix(),
            "source": s["source"], "source_sha256": digest,
            "input_sha256": digest, "bytes": target.stat().st_size,
            "run_type": s["run_type"], "n_atoms": s["n_atoms"],
            "cutoff_Ry": int(s["cutoff"]), "rel_cutoff_Ry": 80, "box_A": s["box"],
            "psolver": "ANALYTIC", "charge": 0, "multiplicity": 1,
            "omp_threads": 8, "mem_request": "64G", "max_walltime": "48:00:00",
            "prerequisite": spec["prerequisite"], "status": spec["initial_status"],
            "notes": s["notes"],
        })
    with (dest / "job_manifest.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    with (dest / "groups.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["job_group", "initial_status", "prerequisite",
                                           "evidence_kind", "description", "n_jobs"])
        w.writeheader()
        for g in gate.GROUPS:
            w.writerow({**g, "n_jobs": sum(1 for r in rows
                                           if r["job_group"] == g["job_group"])})


def phase23_disposition() -> list:
    rows = []
    manifest = PHASE23_BUNDLE / "job_manifest.csv"
    listed = set()
    if manifest.exists():
        with manifest.open(encoding="utf-8-sig", newline="") as fh:
            listed = {Path(r["input"]).name for r in csv.DictReader(fh)}
    for p in sorted((PHASE23_BUNDLE / "inputs").rglob("*.inp")):
        name = p.name
        if name in PHASE23_DISPOSITIONS:
            disposition, reason = PHASE23_DISPOSITIONS[name]
        elif name.startswith("c16_"):
            disposition = "SUPERSEDED_BY_PHASE24_C16_BUILDER"
            reason = ("Phase 23 C16 inputs were built from a trajectory path used as "
                      "the final XYZ; Phase 24 rebuilds from a single-frame file")
        else:
            disposition = "UNCLASSIFIED_REVIEW"
            reason = "no Phase 24 disposition recorded"
        rows.append({"file": name, "relative_path": p.relative_to(ROOT).as_posix(),
                     "sha256": sha(p), "listed_in_phase23_job_manifest": name in listed,
                     "disposition": disposition, "reason": reason})
    return rows


def write_sha_sums(dest: Path) -> None:
    rows = []
    for p in sorted(dest.rglob("*")):
        if not p.is_file():
            continue
        if p.name == "SHA256SUMS.csv":
            continue
        first = p.relative_to(dest).parts[0]
        if first in ("runs", "qc", "jobs"):
            continue
        if p.name in ("preflight.json", "promotion_log.jsonl"):
            continue
        rows.append({"relative_path": p.relative_to(dest).as_posix(),
                     "sha256": sha(p), "bytes": p.stat().st_size})
    with (dest / "SHA256SUMS.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["relative_path", "sha256", "bytes"])
        w.writeheader()
        w.writerows(rows)


def build(dest: Path = DEST, staging: Path | None = None,
          force_cutoff: float = DEFAULT_FORCE_CUTOFF) -> int:
    staging = staging or DEFAULT_STAGING
    if staging.exists():
        raise SystemExit(f"staging exists; choose another or clear it manually: {staging}")
    if dest.exists():
        raise SystemExit(f"destination exists; refusing to overwrite: {dest}")
    staging.mkdir(parents=True)
    write_manifest(staging, force_cutoff)
    write_scripts(staging)
    (staging / "README.md").write_text(README, encoding="utf-8", newline="\n")
    (staging / "preflight_notes.md").write_text(PREFLIGHT_NOTES, encoding="utf-8",
                                               newline="\n")
    with (staging / "excluded_registry.csv").open("w", encoding="utf-8",
                                                  newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["file", "relative_path", "sha256",
                                          "listed_in_phase23_job_manifest",
                                          "disposition", "reason"])
        w.writeheader()
        w.writerows(phase23_disposition())
    (staging / "force_criteria_pointer.json").write_text(json.dumps({
        "phase": 24,
        "criteria": rel(fc24.CRITERIA),
        "sha256": sha(fc24.CRITERIA),
        "expected_sha256": fc24.EXPECTED_CRITERIA_SHA,
        "frozen_in": "Phase 22 (never edited)",
        "reference_cutoff_Ry": fc24.REFERENCE_CUTOFF,
        "allowed_candidates_Ry": list(fc24.ALLOWED_CANDIDATES),
        "environment_requirement": (
            "The Phase 20 250 Ry record has no binary/data SHAs.  A Phase 24 "
            "comparison must add --reference-rerun with a 250 Ry run on the same "
            "build, or the verdict stays INVALID_REFERENCE_ENVIRONMENT_UNVERIFIED."),
    }, indent=2) + "\n", encoding="utf-8")
    write_sha_sums(staging)
    import phase24_verify_bundle as verify
    result = verify.verify(staging)
    if not result["ok"]:
        raise SystemExit(f"staging bundle failed verification: {result['problems']}")
    shutil.move(str(staging), str(dest))
    print(json.dumps({"bundle": rel(dest), "n_inputs": result["n_inputs"],
                      "n_files": result["n_files"], "verify": "PASS"}, indent=2))
    return 0


def _rows(dest: Path) -> list:
    with (dest / "job_manifest.csv").open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _write_rows(dest: Path, rows: list) -> None:
    """Atomic manifest replacement: temp file in the same directory + os.replace."""
    target = dest / "job_manifest.csv"
    tmp = dest / f".job_manifest.csv.tmp.{os.getpid()}"
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, target)


def promote(group_name: str, job_id: str, evidence: Path, dest: Path = DEST,
            rebuild_protocol: Path | None = None) -> int:
    rows = _rows(dest)
    try:
        result = gate.promote_job(rows, group_name, job_id, Path(evidence),
                                 rebuild_protocol=rebuild_protocol)
    except gate.GateError as exc:
        raise SystemExit(f"promotion refused: {exc}")
    _write_rows(dest, result["rows"])
    with (dest / "promotion_log.jsonl").open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(result["log"], ensure_ascii=False) + "\n")
    write_sha_sums(dest)
    import phase24_verify_bundle as verify
    check = verify.verify(dest)
    if not check["ok"]:
        raise SystemExit(f"post-promotion verification failed: {check['problems']}")
    print(json.dumps({"promoted": job_id, "group": group_name,
                      "evidence_sha256": result["log"]["evidence_sha256"],
                      "verify": "PASS"}, indent=2))
    return 0


def add_force_candidate(cutoff: float, prior_comparison: Path,
                        dest: Path = DEST) -> int:
    if cutoff not in fc24.ALLOWED_CANDIDATES:
        raise SystemExit(f"cutoff {cutoff} not in {fc24.ALLOWED_CANDIDATES}")
    prior = json.loads(Path(prior_comparison).read_text(encoding="utf-8"))
    if prior.get("status") != "FAIL":
        raise SystemExit(f"prior comparison status is {prior.get('status')}; "
                         "a higher cutoff is only added after a FAIL")
    if prior.get("candidate_cutoff_Ry") and cutoff <= prior["candidate_cutoff_Ry"]:
        raise SystemExit("new cutoff must be higher than the failed one")
    rows = _rows(dest)
    if any(int(r["cutoff_Ry"]) == int(cutoff) for r in rows
           if r["job_group"] == "force_convergence"):
        raise SystemExit(f"cutoff {cutoff} already present")
    target = (dest / "inputs/force_convergence" /
              f"upa_neutral_c1_force{int(cutoff)}.inp")
    info = fc24.base.build_candidate_input(cutoff, target)
    spec = gate.group("force_convergence")
    job_id = f"force{int(cutoff)}"
    rows.append({
        "job_id": job_id, "job_group": "force_convergence",
        "job_name": target.stem, "project": f"phase24_upa_neutral_c1_force{int(cutoff)}",
        "run_dir": f"runs/{job_id}",
        "input": target.relative_to(dest).as_posix(),
        "source": "generated: phase23_force_compare.build_candidate_input",
        "source_sha256": info["sha256"], "input_sha256": info["sha256"],
        "bytes": target.stat().st_size, "run_type": "ENERGY_FORCE", "n_atoms": 46,
        "cutoff_Ry": int(cutoff), "rel_cutoff_Ry": 80, "box_A": 30,
        "psolver": "ANALYTIC", "charge": 0, "multiplicity": 1,
        "omp_threads": 8, "mem_request": "64G", "max_walltime": "48:00:00",
        "prerequisite": spec["prerequisite"], "status": spec["initial_status"],
        "notes": f"added after {prior.get('candidate_cutoff_Ry')} Ry FAIL",
    })
    _write_rows(dest, rows)
    write_sha_sums(dest)
    import phase24_verify_bundle as verify
    check = verify.verify(dest)
    if not check["ok"]:
        raise SystemExit(f"post-add verification failed: {check['problems']}")
    print(json.dumps({"added": rel(target), "sha256": info["sha256"],
                      "verify": "PASS",
                      "note": "the earlier READY job stays READY"}, indent=2))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dest", default=str(DEST.relative_to(ROOT)))
    ap.add_argument("--staging", default=str(DEFAULT_STAGING.relative_to(ROOT)))
    ap.add_argument("--force-cutoff", type=float, default=DEFAULT_FORCE_CUTOFF)
    ap.add_argument("--promote-group", choices=[g["job_group"] for g in gate.GROUPS])
    ap.add_argument("--job-id", default=None)
    ap.add_argument("--evidence", default=None)
    ap.add_argument("--rebuild-protocol", default=None)
    ap.add_argument("--add-force-candidate", type=float, default=None)
    ap.add_argument("--prior-comparison", default=None)
    args = ap.parse_args(argv)
    dest = ROOT / args.dest
    if args.promote_group:
        if not args.evidence:
            raise SystemExit("--promote-group requires --evidence")
        if not args.job_id:
            raise SystemExit("--promote-group requires --job-id (promotion is per job)")
        return promote(args.promote_group, args.job_id, ROOT / args.evidence, dest,
                       ROOT / args.rebuild_protocol if args.rebuild_protocol else None)
    if args.add_force_candidate is not None:
        if not args.prior_comparison:
            raise SystemExit("--add-force-candidate requires --prior-comparison")
        return add_force_candidate(args.add_force_candidate,
                                   ROOT / args.prior_comparison, dest)
    staging = ROOT / args.staging
    return build(dest, staging, args.force_cutoff)


SETUP = r"""#!/usr/bin/env bash
# Edit for the target cluster.  Nothing here is submitted automatically.
export CP2K_BIN="${CP2K_BIN:-cp2k.psmp}"
export CP2K_MODE="${CP2K_MODE:-single}"        # single | mpi
export CP2K_MPI_NP="${CP2K_MPI_NP:-1}"         # ranks when CP2K_MODE=mpi
export CP2K_LAUNCH="${CP2K_LAUNCH:-}"          # optional explicit launcher argv
export CP2K_DATA_DIR="${CP2K_DATA_DIR:-/path/to/cp2k/data}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-8}"
export OPENBLAS_NUM_THREADS=1
export PHASE24_EXPECTED_CP2K="${PHASE24_EXPECTED_CP2K:-2026.2}"
"""


PREFLIGHT = r"""#!/usr/bin/env bash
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
"""


RUN_ONE = r"""#!/usr/bin/env bash
# Phase 24 runner: unique run directory, no stale reuse, real memory scopes.
# usage: run_phase24_one.sh <job_id> <relative-input.inp> <expected_sha256> <omp_threads>
set -uo pipefail
job_id="$1"; relinp="$2"; expect="$3"; omp="${4:-1}"
here="$(cd "$(dirname "$0")" && pwd)"
bundle="$(cd "$here/.." && pwd)"
inp="$bundle/$relinp"
dir="$(cd "$(dirname "$inp")" && pwd)"
base="$(basename "${inp%.inp}")"
# Each job has its own run directory; the input is copied in, never run in place.
case "$relinp" in *".."*) echo "path traversal refused" >&2; exit 2;; esac
case "$relinp" in /*) echo "absolute input refused" >&2; exit 2;; esac
source "$here/setup_env.sh"
run_dir="${PHASE24_RUN_DIR:-}"
if [ -z "$run_dir" ]; then
  case "$relinp" in
    inputs/*) run_dir="$bundle/runs/$job_id";;
    *) run_dir="$dir";;
  esac
fi
mkdir -p "$run_dir" || exit 3
[ -s "$inp" ] || { echo "missing $inp" >&2; exit 4; }
for suffix in .out .exit_code .resources .jobmeta.json -pos-1.xyz -1.restart \
              -RESTART.wfn .rss_samples .stderr; do
  [ -e "$run_dir/$base$suffix" ] && {
    echo "refusing to reuse existing $base$suffix" >&2; exit 5; }
done
cp "$inp" "$run_dir/$base.inp" || exit 6
cd "$run_dir" || exit 7
actual="$(sha256sum "$base.inp" | cut -d' ' -f1)"
[ "$actual" = "$expect" ] || { echo "input SHA mismatch: $actual != $expect" >&2; exit 8; }
cp2k="${CP2K_BIN:-cp2k.psmp}"
[ -x "$cp2k" ] || cp2k="$(command -v "$cp2k" || true)"
[ -n "$cp2k" ] || { echo "CP2K binary not found" >&2; exit 9; }
data_dir="${CP2K_DATA_DIR:-}"
for f in BASIS_MOLOPT BASIS_MOLOPT_UCL GTH_POTENTIALS dftd3.dat; do
  [ -n "$data_dir" ] && [ -e "$data_dir/$f" ] || {
    echo "missing data file $data_dir/$f" >&2; exit 10; }
done
data_sha() { sha256sum "$data_dir/$1" | cut -d' ' -f1; }
project="$(awk '/^[[:space:]]*PROJECT[[:space:]]/ {print $2; exit}' "$base.inp")"
[ -n "$project" ] || { echo "cannot read PROJECT from $base.inp" >&2; exit 11; }

export OMP_NUM_THREADS="$omp"
started="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; t0="$(date +%s)"
case "${CP2K_MODE:-single}" in
  mpi)
    np="${CP2K_MPI_NP:-1}"
    mpiexec -np "$np" "$cp2k" -i "$base.inp" -o "$base.out" 2> "$base.stderr" &
    ;;
  *)
    if [ -n "${CP2K_LAUNCH:-}" ]; then
      $CP2K_LAUNCH "$cp2k" -i "$base.inp" -o "$base.out" 2> "$base.stderr" &
    else
      "$cp2k" -i "$base.inp" -o "$base.out" 2> "$base.stderr" &
    fi
    ;;
esac
child=$!
: > "$base.rss_samples"
launcher_peak=""
( while kill -0 "$child" 2>/dev/null; do
    v="$(awk '/VmHWM/ {print $2}' "/proc/$child/status" 2>/dev/null || true)"
    [ -n "$v" ] && launcher_peak="$v"
    # sum VmHWM of every process in this job's process group (all MPI ranks)
    sum=0
    for st in /proc/[0-9]*/status; do
      pid="${st#/proc/}"; pid="${pid%/status}"
      pgid="$(awk '/^Tgid|^NSpgid/ {print $2; exit}' "$st" 2>/dev/null || true)"
      [ "$pgid" = "$$" ] || continue
      hwm="$(awk '/VmHWM/ {print $2}' "$st" 2>/dev/null || true)"
      [ -n "$hwm" ] && sum=$((sum + hwm))
    done
    [ "$sum" -gt 0 ] && echo "$sum" >> "$base.rss_samples"
    sleep 2
  done ) &
sampler=$!
wait "$child"; code=$?
kill "$sampler" 2>/dev/null; wait "$sampler" 2>/dev/null
finished="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; wall="$(( $(date +%s) - t0 ))"

# Memory scope ladder: scheduler job record > cgroup > process-tree sum >
# launcher RSS (recorded separately, never called the job peak).
peak="RSS_UNAVAILABLE"; source="RSS_UNAVAILABLE"; launcher_mb="RSS_UNAVAILABLE"
[ -n "$launcher_peak" ] && launcher_mb="$((launcher_peak/1024))"
jobrss=""
if [ -n "${SLURM_JOB_ID:-}" ] && command -v sacct >/dev/null 2>&1; then
  jobrss="$(sacct -j "$SLURM_JOB_ID" --format=MaxRSS --noheader -P 2>/dev/null \
            | awk 'NF {print $1}' | sort -h | tail -1)"
  case "$jobrss" in
    *G) peak="$(awk -v v="${jobrss%G}" 'BEGIN{printf "%d", v*1024}')"; source="SLURM_SACCT_MAXRSS";;
    *M) peak="${jobrss%M}"; source="SLURM_SACCT_MAXRSS";;
  esac
fi
if [ "$source" = "RSS_UNAVAILABLE" ] && [ -r /sys/fs/cgroup/memory.peak ]; then
  b="$(cat /sys/fs/cgroup/memory.peak 2>/dev/null || true)"
  case "$b" in ''|*[!0-9]*) :;; *) peak="$((b/1024/1024))"; source="CGROUP_MEMORY_PEAK";; esac
fi
if [ "$source" = "RSS_UNAVAILABLE" ] && [ -s "$base.rss_samples" ]; then
  kb="$(sort -n "$base.rss_samples" | tail -1)"
  case "$kb" in ''|*[!0-9]*) :;; *) peak="$((kb/1024))"; source="PROCESS_TREE_SUM_VMHWM";; esac
fi
[ "$source" = "RSS_UNAVAILABLE" ] && [ "$launcher_mb" != "RSS_UNAVAILABLE" ] && \
  source="LAUNCHER_ONLY_NOT_JOB_LEVEL"

echo "$code" > "$base.exit_code"
out_sha="$(sha256sum "$base.out" 2>/dev/null | cut -d' ' -f1)"
version="$("$cp2k" --version 2>/dev/null | awk '/CP2K version/ {print $3; exit}')"
revision="$("$cp2k" --version 2>/dev/null | awk '/Source code revision/ {print $NF; exit}')"
bin_path="$(command -v "$cp2k" || echo "$cp2k")"
bin_sha="$(sha256sum "$bin_path" 2>/dev/null | cut -d' ' -f1)"
scf="$(grep -c 'SCF run converged' "$base.out" 2>/dev/null || true)"
scf_bad="$(grep -c 'SCF run NOT converged' "$base.out" 2>/dev/null || true)"
state="PROCESS_COMPLETED"; [ "$code" -ne 0 ] && state="PROCESS_FAILED"
opt="GEO_OPT_NOT_APPLICABLE"
if grep -q 'GEOMETRY OPTIMIZATION COMPLETED' "$base.out" 2>/dev/null; then opt="GEO_OPT_COMPLETED"; fi
if grep -q 'MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED' "$base.out" 2>/dev/null; then opt="GEO_OPT_MAX_ITER"; fi
restart_gap="NO"
grep -q 'Calculation continues using' "$base.out" 2>/dev/null && restart_gap="YES"
file_sha() { [ -s "$1" ] && sha256sum "$1" | cut -d' ' -f1 || echo "NONE"; }
scheduler_job="${SLURM_JOB_ID:-${PBS_JOBID:-${PHASE24_JOB_ID:-$job_id}}}"
{
  echo "runner=phase24_run_one.sh"
  echo "job_id=$scheduler_job"
  echo "phase24_job_id=$job_id"
  echo "job_group=${PHASE24_JOB_GROUP:-UNSET}"
  echo "project=$project"
  echo "run_dir=$run_dir"
  echo "hostname=$(hostname)"
  echo "scheduler=${PHASE24_SCHEDULER:-${SLURM_JOB_ID:+slurm}}"
  echo "cp2k_version=$version"
  echo "cp2k_source_revision=$revision"
  echo "binary_path=$bin_path"
  echo "binary_sha256=$bin_sha"
  echo "CP2K_DATA_DIR=$data_dir"
  echo "data_BASIS_MOLOPT_sha256=$(data_sha BASIS_MOLOPT)"
  echo "data_BASIS_MOLOPT_UCL_sha256=$(data_sha BASIS_MOLOPT_UCL)"
  echo "data_GTH_POTENTIALS_sha256=$(data_sha GTH_POTENTIALS)"
  echo "data_dftd3_dat_sha256=$(data_sha dftd3.dat)"
  echo "input_file=$base.inp"
  echo "input_sha256=$actual"
  echo "output_file=$base.out"
  echo "output_sha256=$out_sha"
  echo "stderr_file=$base.stderr"
  echo "stderr_sha256=$(file_sha "$base.stderr")"
  echo "started_utc=$started"
  echo "finished_utc=$finished"
  echo "wall_seconds=$wall"
  echo "peak_rss_mb=$peak"
  echo "peak_rss_source=$source"
  echo "launcher_rss_mb=$launcher_mb"
  echo "OMP_NUM_THREADS=$omp"
  echo "allocated_tasks=${SLURM_NTASKS:-${PBS_NP:-UNKNOWN}}"
  echo "cpus_per_task=${SLURM_CPUS_PER_TASK:-${NCPUS:-UNKNOWN}}"
  echo "allocated_cpus=${SLURM_CPUS_PER_TASK:-${NCPUS:-UNKNOWN}}"
  echo "total_allocated_cpus=${SLURM_CPUS_ON_NODE:-${NCPUS:-UNKNOWN}}"
  echo "allocated_memory=${SLURM_MEM_PER_NODE:-${PHASE24_ALLOCATED_MEMORY:-UNKNOWN}}"
  echo "walltime_limit=${SLURM_JOB_TIME_LIMIT:-${PHASE24_WALLTIME:-UNKNOWN}}"
  echo "scf_converged_blocks=$scf"
  echo "scf_not_converged_blocks=$scf_bad"
  echo "exit_code=$code"
  echo "scheduler_state=$state"
  echo "scientific_state=$opt"
  echo "wfn_restart_fell_back_to_atomic=$restart_gap"
  echo "wfn_sha256=$(file_sha "${project}-RESTART.wfn")"
  echo "restart_sha256=$(file_sha "${project}-1.restart")"
  echo "trajectory_sha256=$(file_sha "${project}-pos-1.xyz")"
  echo "final_xyz_sha256=$(file_sha "${project}-pos-1.xyz")"
} > "$base.resources"
cat > "$base.jobmeta.json" <<EOF
{"phase": 24, "job_id": "$scheduler_job", "phase24_job_id": "$job_id",
 "job_group": "${PHASE24_JOB_GROUP:-UNSET}", "project": "$project",
 "run_dir": "$run_dir", "input_sha256": "$actual", "output_sha256": "$out_sha",
 "exit_code": $code, "scf_converged": $([ "$scf" -gt 0 ] && echo true || echo false),
 "scheduler_state": "$state", "scientific_state": "$opt"}
EOF
exit "$code"
"""


PBS_JOB = r"""#!/usr/bin/env bash
#PBS -j oe
set -euo pipefail
cd "$PBS_O_WORKDIR"
export PHASE24_JOB_GROUP="${PHASE24_JOB_GROUP:-}"
export PHASE24_SCHEDULER=pbs
bash "$PHASE24_RUNNER" "$PHASE24_JOB_ID" "$PHASE24_INPUT" "$PHASE24_SHA" "$PHASE24_OMP"
"""


README = """# Phase 24 HPC submission bundle

**Status: prepared, not submitted.** Nothing here is a result. No remote job has
been run; `force_convergence` is `WAIT_SMOKE_QC` by design.

## What changed from Phase 23

| Phase 23 | Phase 24 |
|---|---|
| `--scope TARGET_CLUSTER` | scope derived from `preflight.json` + run record |
| group-level promotion | per-job promotion (`--job-id`) |
| `subprocess.run(..., shell=True)` | argv list, `shell=False` |
| fake `--max-concurrent` | real `squeue`/`qstat` poll, fail closed |
| `.out` reuse check | seven runtime artefacts block a restart |
| launcher RSS | scheduler/cgroup/tree scopes, launcher separated |
| trajectory path as "final XYZ" | single-frame `final_last_frame.xyz` |

## Files

| file | meaning |
|---|---|
| `job_manifest.csv` | the only registry: job, group, project, run dir, input SHA, method, resources, status |
| `groups.csv` | group, initial status, prerequisite, required evidence |
| `excluded_registry.csv` | every Phase 23 input and its Phase 24 disposition |
| `force_criteria_pointer.json` | frozen Phase 22 criteria path + SHA (never edited) |
| `SHA256SUMS.csv` | every static file |
| `scripts/preflight_phase24.sh` | writes `preflight.json` on the target cluster |
| `scripts/run_phase24_one.sh` | runs one job in its own directory, records SHAs/resources |
| `scripts/submit_phase24.py` | argv-only submitter, dry-run by default |
| `scripts/setup_env.sh` | binary/data/threads/mode environment |
| `scripts/submit_one_pbs.pbs` | PBS wrapper |

## Mandatory order

1. `cd scripts && ./preflight_phase24.sh` -> `preflight.json` (`status=PASS`).
2. `python3 submit_phase24.py --group smoke_test` (dry run; inspect the argv).
3. `python3 submit_phase24.py --group smoke_test --submit`.
4. Copy `*.out *.exit_code *.resources *.jobmeta.json *.stderr` back, then
   `phase24_hpc_gate.py smoke-qc --input ... --job-id ... --preflight ...`.
5. `phase24_hpc_bundle.py --promote-group force_convergence --job-id force300 --evidence qc/smoke_qc.json`.
6. Submit `force_convergence`, run `phase24_force_compare.py compare`, then
   `phase24_hpc_gate.py force-qc`.
7. Screen inputs are built only after the cutoff QC passes:
   `phase24_build_upa_inputs.py screen --cutoff <validated>`.

A free-text reason cannot promote anything: promotion needs an evidence file
whose SHA-256 is written into `promotion_log.jsonl`.

## Hard rules

* Never run two 46-atom jobs concurrently (the submitter forces 1 unless an
  explicit node-memory proof is supplied).
* Never reuse a run directory.
* Never edit `job_manifest.csv` by hand; use `phase24_hpc_bundle.py`.
* `RSS_UNAVAILABLE` / `LAUNCHER_ONLY_NOT_JOB_LEVEL` are kept as recorded.
* Never treat `PROCESS_COMPLETED` as a scientific PASS.
"""


PREFLIGHT_NOTES = """# Preflight notes

`preflight_phase24.sh` records: CP2K version, source revision, `cp2kflags`,
binary path + SHA-256, `CP2K_DATA_DIR`, SHA-256 of `BASIS_MOLOPT`,
`BASIS_MOLOPT_UCL`, `GTH_POTENTIALS`, `dftd3.dat`, node CPU count, memory,
scheduler, current allocation and working directory.

The local reference build is CP2K 2026.2, revision `7bdc449`, binary SHA-256
`a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4`.

If the target build differs, `preflight.json` is `TARGET_BUILD_UNVERIFIED`, the
6-atom smoke may still run for diagnosis, and **no** 46-atom job is promotable
until a `phase24_reference_build_equivalence` protocol exists.  A different build
also means the Phase 20 250 Ry reference (which records no binary/data SHAs)
cannot support a cutoff-only attribution: run 250 Ry again on the target build and
pass it as `--reference-rerun`.
"""


if __name__ == "__main__":
    sys.exit(main())
