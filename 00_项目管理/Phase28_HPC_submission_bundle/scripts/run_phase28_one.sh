#!/usr/bin/env bash
# Phase 28 runner (inherits the Phase 26 safety contract): PROJECT-aware
# artefacts, fail-closed preflight, allowlisted input WFN, file-based RSS
# sampling, validated atomic resource record.  PHASE28_* variables are
# primary; PHASE26_* are accepted as legacy aliases.
#
# usage: run_phase28_one.sh <job_id> <absolute-input.inp> <expected_sha256> <omp_threads>
#
# Optional environment (set by the scheduler script / manifest):
#   PHASE28_JOB_ID, PHASE28_JOB_GROUP, PHASE28_SCHEDULER
#   PHASE28_RUN_DIR, PHASE28_INPUT, PHASE28_INPUT_SHA, PHASE28_OMP_THREADS
#   PHASE28_INPUT_WFN, PHASE28_INPUT_WFN_SHA   (declared, validated input WFN)
#   PHASE28_ALLOWED_WFN_SHA256                 (alias for the declared SHA)
#   PHASE26_* equivalents are accepted as legacy aliases.
set -uo pipefail

if [ "$#" -lt 3 ]; then
  echo "usage: $0 <job_id> <input.inp> <sha256> [omp_threads]" >&2
  exit 2
fi
job_id="${PHASE28_JOB_ID:-${PHASE26_JOB_ID:-$1}}"
input="${PHASE28_INPUT:-${PHASE26_INPUT:-$2}}"
expect="${PHASE28_INPUT_SHA:-${PHASE26_INPUT_SHA:-$3}}"
omp="${PHASE28_OMP_THREADS:-${PHASE26_OMP_THREADS:-${4:-1}}}"
here="$(cd "$(dirname "$0")" && pwd)"
bundle="$(cd "$here/.." && pwd)"
source "$here/setup_env.sh"
PY="${PHASE28_PYTHON:-${PHASE26_PYTHON:-python3}}"

case "$here" in
  *" "*) echo "bundle path contains a space; scheduler directives cannot be quoted" >&2
         exit 2 ;;
esac
case "$input" in
  /*) : ;;
  *) echo "input must be an absolute path: $input" >&2; exit 2 ;;
esac
case "$input" in
  *".."*) echo "path traversal refused" >&2; exit 2 ;;
esac
[ -s "$input" ] || { echo "missing input $input" >&2; exit 4; }

run_dir="${PHASE28_RUN_DIR:-${PHASE26_RUN_DIR:-$bundle/runs/$job_id}}"
mkdir -p "$run_dir" || exit 3
run_dir="$(cd "$run_dir" && pwd)"
base="$(basename "${input%.inp}")"
project="$("$PY" "$here/phase26_project_artifacts.py" project --input "$input")" || {
  echo "cannot resolve PROJECT from $input" >&2; exit 11; }
[ -n "$project" ] || { echo "empty PROJECT in $input" >&2; exit 11; }

declared_wfn="${PHASE28_INPUT_WFN:-${PHASE26_INPUT_WFN:-}}"
declared_wfn_sha="${PHASE28_INPUT_WFN_SHA:-${PHASE26_INPUT_WFN_SHA:-${PHASE28_ALLOWED_WFN_SHA256:-${PHASE26_ALLOWED_WFN_SHA256:-}}}}"

# Every runner/CP2K artefact is checked by its real name.  The only allowed
# pre-existing file is the declared input WFN, and only at the PROJECT path.
for suffix in .out .exit_code .resources .jobmeta.json .operational_failure.json \
              .rss_samples .rss_launcher .rss_group .stderr .time .log \
              .sacct.txt .qstat.txt .final_frame.json; do
  if [ -e "$run_dir/$base$suffix" ]; then
    echo "refusing to reuse existing $base$suffix" >&2
    exit 5
  fi
done
for suffix in -pos-1.xyz -1.restart -RESTART.input.wfn -final.xyz; do
  if [ -e "$run_dir/$project$suffix" ]; then
    echo "refusing to reuse existing $project$suffix" >&2
    exit 5
  fi
done
for extra in "$run_dir/$project"-*.restart* "$run_dir/$project"-*.wfn* \
             "$run_dir/$project"-*.bak*; do
  [ -e "$extra" ] || continue
  if [ -n "$declared_wfn" ] && [ "$(cd "$(dirname "$extra")" && pwd)/$(basename "$extra")" = \
       "$(cd "$(dirname "$declared_wfn")" && pwd)/$(basename "$declared_wfn")" ]; then
    continue
  fi
  echo "refusing to reuse existing $(basename "$extra")" >&2
  exit 5
done
if [ -e "$run_dir/preflight.json" ]; then
  echo "refusing to reuse existing preflight.json" >&2
  exit 5
fi

cp "$input" "$run_dir/$base.inp" || exit 6
cd "$run_dir" || exit 7
actual="$(sha256sum "$base.inp" | cut -d' ' -f1)"
[ "$actual" = "$expect" ] || {
  echo "input SHA mismatch: $actual != $expect" >&2; exit 8; }

# ---- fail-closed on-node preflight -------------------------------------
export OMP_NUM_THREADS="$omp"
export PHASE28_OMP_THREADS="$omp"
export PHASE26_OMP_THREADS="$omp"
preflight_status="PREFLIGHT_NOT_RUN"
if "$PY" "$here/phase28_build_preflight.py" --out "$run_dir/preflight.json" \
     --workdir "$run_dir" > "$run_dir/preflight.log" 2>&1; then
  preflight_status="PASS"
else
  preflight_status="FAIL"
fi
if [ "$preflight_status" != "PASS" ] || [ ! -s "$run_dir/preflight.json" ]; then
  {
    printf '{\n'
    printf '  "kind": "phase28_operational_failure",\n'
    printf '  "phase": 28,\n'
    printf '  "job_id": "%s",\n' "$job_id"
    printf '  "project": "%s",\n' "$project"
    printf '  "stage": "preflight",\n'
    printf '  "status": "PREFLIGHT_FAILED",\n'
    printf '  "scientific_status": "NOT_EVALUATED",\n'
    printf '  "note": "CP2K was not started; this is not a scientific result."\n'
    printf '}\n'
  } > "$run_dir/$base.operational_failure.json"
  echo "preflight failed; refusing to run CP2K (see preflight.log)" >&2
  exit 20
fi
preflight_sha="$(sha256sum "$run_dir/preflight.json" | cut -d' ' -f1)"
cluster_identity="$("$PY" - "$run_dir/preflight.json" <<'PY'
import json, sys
from pathlib import Path
try:
    print(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")).get("cluster_identity", ""))
except Exception:
    print("")
PY
)"
scheduler_job="${SLURM_JOB_ID:-${PBS_JOBID:-}}"
if [ -z "$scheduler_job" ]; then
  echo "no scheduler job id inside the job; refusing to run" >&2
  exit 21
fi

# ---- declared input WFN (allowlisted exception) ------------------------
input_wfn_path="NONE"
input_wfn_sha="NONE"
expected_wfn_path="$run_dir/$project-RESTART.wfn"
if [ -n "$declared_wfn" ]; then
  declared_abs="$(cd "$(dirname "$declared_wfn")" 2>/dev/null && pwd)/$(basename "$declared_wfn")"
  if [ "$declared_abs" != "$expected_wfn_path" ]; then
    echo "declared input WFN is not $project-RESTART.wfn: $declared_wfn" >&2
    exit 12
  fi
  [ -s "$declared_wfn" ] || { echo "declared input WFN missing" >&2; exit 12; }
  [ -n "$declared_wfn_sha" ] || { echo "declared input WFN SHA missing" >&2; exit 12; }
  actual_wfn_sha="$(sha256sum "$declared_wfn" | cut -d' ' -f1)"
  [ "$actual_wfn_sha" = "$declared_wfn_sha" ] || {
    echo "declared input WFN SHA mismatch" >&2; exit 12; }
  cp "$declared_wfn" "$project-RESTART.input.wfn" || exit 12
  input_wfn_path="$run_dir/$project-RESTART.input.wfn"
  input_wfn_sha="$(sha256sum "$project-RESTART.input.wfn" | cut -d' ' -f1)"
  grep -q 'SCF_GUESS[[:space:]]\+RESTART' "$base.inp" || {
    echo "declared input WFN but the input does not request SCF_GUESS RESTART" >&2
    exit 13; }
elif grep -q 'SCF_GUESS[[:space:]]\+RESTART' "$base.inp"; then
  echo "input requests SCF_GUESS RESTART without an allowlisted WFN" >&2
  exit 13
fi

# ---- CP2K ---------------------------------------------------------------
cp2k="${CP2K_BIN:-${PHASE28_CP2K_BIN:-${PHASE26_CP2K_BIN:-cp2k.psmp}}}"
if [ ! -x "$cp2k" ]; then
  cp2k="$(command -v "$cp2k" || true)"
fi
[ -n "$cp2k" ] || { echo "CP2K binary not found" >&2; exit 9; }
data_dir="${CP2K_DATA_DIR:-${PHASE28_CP2K_DATA_DIR:-${PHASE26_CP2K_DATA_DIR:-}}}"
for f in BASIS_MOLOPT BASIS_MOLOPT_UCL GTH_POTENTIALS dftd3.dat; do
  if [ -z "$data_dir" ] || [ ! -e "$data_dir/$f" ]; then
    echo "missing data file ${data_dir:-<unset>}/$f" >&2
    exit 10
  fi
done
data_sha() { sha256sum "$data_dir/$1" | cut -d' ' -f1; }

started="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; t0="$(date +%s)"
case "${CP2K_MODE:-single}" in
  mpi)
    np="${CP2K_MPI_NP:-1}"
    mpiexec -np "$np" "$cp2k" -i "$base.inp" -o "$base.out" 2> "$base.stderr" &
    ;;
  *)
    if [ -n "${CP2K_LAUNCH:-}" ]; then
      # shellcheck disable=SC2086
      $CP2K_LAUNCH "$cp2k" -i "$base.inp" -o "$base.out" 2> "$base.stderr" &
    else
      "$cp2k" -i "$base.inp" -o "$base.out" 2> "$base.stderr" &
    fi
    ;;
esac
child=$!

# File-based sampling: a subshell cannot update a parent variable, so the
# launcher peak and the process-group upper bound are written to their own files.
: > "$base.rss_samples"; : > "$base.rss_launcher"; : > "$base.rss_group"
proc_pgid="$(ps -o pgid= -p "$child" 2>/dev/null | tr -d ' ')"
( while kill -0 "$child" 2>/dev/null; do
    v="$(awk '/VmHWM/ {print $2}' "/proc/$child/status" 2>/dev/null || true)"
    [ -n "$v" ] && echo "$v" >> "$base.rss_launcher"
    sum=0
    if [ -n "$proc_pgid" ]; then
      for st in /proc/[0-9]*/stat; do
        [ -r "$st" ] || continue
        pgid="$(awk '{print $5}' "$st" 2>/dev/null || true)"
        [ "$pgid" = "$proc_pgid" ] || continue
        pid="${st#/proc/}"; pid="${pid%/stat}"
        hwm="$(awk '/VmHWM/ {print $2}' "/proc/$pid/status" 2>/dev/null || true)"
        [ -n "$hwm" ] && sum=$((sum + hwm))
      done
    fi
    [ "$sum" -gt 0 ] && echo "$sum" >> "$base.rss_group"
    sleep 2
  done ) &
sampler=$!
wait "$child"; code=$?
kill "$sampler" 2>/dev/null; wait "$sampler" 2>/dev/null
finished="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; wall="$(( $(date +%s) - t0 ))"

# ---- memory ladder: job MaxRSS > cgroup > process-group upper bound -----
peak="RSS_UNAVAILABLE"; source="RSS_UNAVAILABLE"; upper="RSS_UNAVAILABLE"
launcher_mb="RSS_UNAVAILABLE"
if [ -s "$base.rss_launcher" ]; then
  kb="$(sort -n "$base.rss_launcher" | tail -1)"
  case "$kb" in ''|*[!0-9]*) : ;; *) launcher_mb="$((kb/1024))" ;; esac
fi
if command -v sacct >/dev/null 2>&1 && [ -n "${SLURM_JOB_ID:-}" ]; then
  sacct -j "$SLURM_JOB_ID" --format=MaxRSS,Elapsed,State -P \
    > "$base.sacct.txt" 2>/dev/null || true
  jobrss="$(awk -F'|' 'NR>1 && $1!="" {print $1}' "$base.sacct.txt" 2>/dev/null \
            | sort -h | tail -1)"
  case "$jobrss" in
    *G) peak="$(awk -v v="${jobrss%G}" 'BEGIN{printf "%d", v*1024}')"; source="SLURM_SACCT_MAXRSS";;
    *M) peak="${jobrss%M}"; source="SLURM_SACCT_MAXRSS";;
  esac
fi
if [ "$source" = "RSS_UNAVAILABLE" ] && command -v qstat >/dev/null 2>&1 && \
   [ -n "${PBS_JOBID:-}" ]; then
  { qstat -x -f "$PBS_JOBID" 2>/dev/null || qstat -f "$PBS_JOBID" 2>/dev/null; } \
    > "$base.qstat.txt" || true
  mem="$(awk -F= '/resources_used.mem/ {gsub(/[ ktb]/,"",$2); print $2}' \
          "$base.qstat.txt" 2>/dev/null | head -1)"
  case "$mem" in
    ''|*[!0-9]*) : ;;
    *) peak="$((mem/1024))"; source="PBS_QSTAT_MEMORY";;
  esac
fi
if [ "$source" = "RSS_UNAVAILABLE" ] && [ -r /sys/fs/cgroup/memory.peak ]; then
  b="$(cat /sys/fs/cgroup/memory.peak 2>/dev/null || true)"
  case "$b" in ''|*[!0-9]*) :;; *) peak="$((b/1024/1024))"; source="CGROUP_MEMORY_PEAK";; esac
fi
if [ "$source" = "RSS_UNAVAILABLE" ] && [ -s "$base.rss_group" ]; then
  kb="$(sort -n "$base.rss_group" | tail -1)"
  case "$kb" in
    ''|*[!0-9]*) : ;;
    *) upper="$((kb/1024))"; peak="$upper"; source="PROCESS_GROUP_VMHWM_SUM_UPPER_BOUND";;
  esac
fi

echo "$code" > "$base.exit_code"
accounting_path="NONE"; accounting_sha="NONE"
if [ -s "$base.sacct.txt" ]; then
  accounting_path="$run_dir/$base.sacct.txt"
  accounting_sha="$(sha256sum "$base.sacct.txt" | cut -d' ' -f1)"
elif [ -s "$base.qstat.txt" ]; then
  accounting_path="$run_dir/$base.qstat.txt"
  accounting_sha="$(sha256sum "$base.qstat.txt" | cut -d' ' -f1)"
fi
out_sha="NONE"
[ -s "$base.out" ] && out_sha="$(sha256sum "$base.out" | cut -d' ' -f1)"
version="$("$cp2k" --version 2>/dev/null | awk '/CP2K version/ {print $3; exit}')"
revision="$("$cp2k" --version 2>/dev/null | awk '/Source code revision/ {print $NF; exit}')"
cp2kflags="$("$cp2k" --version 2>/dev/null | awk '/CP2KFLAGS/ {print; exit}')"
bin_path="$(command -v "$cp2k" || echo "$cp2k")"
bin_sha="$(sha256sum "$bin_path" 2>/dev/null | cut -d' ' -f1)"
scf="$([ -s "$base.out" ] && grep -c 'SCF run converged' "$base.out" || true)"
scf_bad="$([ -s "$base.out" ] && grep -c 'SCF run NOT converged' "$base.out" || true)"
state="PROCESS_COMPLETED"; [ "$code" -ne 0 ] && state="PROCESS_FAILED"
opt="GEO_OPT_NOT_APPLICABLE"
if [ -s "$base.out" ] && grep -q 'GEOMETRY OPTIMIZATION COMPLETED' "$base.out"; then
  opt="GEO_OPT_COMPLETED"
fi
if [ -s "$base.out" ] && grep -q 'MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED' "$base.out"; then
  opt="GEO_OPT_MAX_ITER"
fi
restart_gap="NO"
if [ -s "$base.out" ]; then
  if grep -q 'Calculation continues using ATOMIC GUESS' "$base.out"; then
    restart_gap="YES"
  elif grep -q 'Density guess:[[:space:]]*ATOMIC' "$base.out" && \
       grep -q 'SCF_GUESS[[:space:]]\+RESTART' "$base.inp"; then
    restart_gap="YES"
  fi
fi
file_sha() { if [ -s "$1" ]; then sha256sum "$1" | cut -d' ' -f1; else echo "NONE"; fi; }

final_xyz_path="$run_dir/$project-final.xyz"; final_xyz_sha="NONE_NOT_EXTRACTED"
final_xyz_frames="NONE"; final_xyz_delta="NONE"
if [ -s "$project-pos-1.xyz" ]; then
  if "$PY" "$here/phase26_final_frame.py" --trajectory "$project-pos-1.xyz" \
        --out "$project-final.xyz" --json "$base.final_frame.json" \
        > "$base.final_frame.log" 2>&1; then
    final_xyz_sha="$(file_sha "$project-final.xyz")"
    final_xyz_frames="$("$PY" - "$base.final_frame.json" <<'PY'
import json, sys
from pathlib import Path
try:
    print(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["trajectory"]["n_frames"])
except Exception:
    print("NONE")
PY
)"
    final_xyz_delta="$("$PY" - "$base.final_frame.json" <<'PY'
import json, sys
from pathlib import Path
try:
    print(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["max_delta_A"])
except Exception:
    print("NONE")
PY
)"
  else
    final_xyz_path="NONE"; final_xyz_sha="NONE_EXTRACTION_FAILED"
  fi
fi

# ---- atomic, validated resource record ---------------------------------
tmp_res="$base.resources.tmp"
: > "$tmp_res"
emit() { printf '%s=%s\n' "$1" "$2" >> "$tmp_res"; }
emit runner "phase28_run_one.sh"
emit phase "28"
emit bundle_phase "28"
emit job_id "$scheduler_job"
emit phase26_job_id "$job_id"
emit phase28_job_id "$job_id"
emit job_group "${PHASE28_JOB_GROUP:-${PHASE26_JOB_GROUP:-UNSET}}"
emit project "$project"
emit run_dir "$run_dir"
emit hostname "$(hostname)"
emit cluster_identity "$cluster_identity"
emit scheduler "${PHASE28_SCHEDULER:-${PHASE26_SCHEDULER:-${SLURM_JOB_ID:+slurm}}}"
emit preflight_path "$run_dir/preflight.json"
emit preflight_sha256 "$preflight_sha"
emit cp2k_version "$version"
emit cp2k_source_revision "$revision"
emit cp2kflags "$cp2kflags"
emit binary_path "$bin_path"
emit binary_sha256 "$bin_sha"
emit CP2K_DATA_DIR "$data_dir"
emit data_BASIS_MOLOPT_sha256 "$(data_sha BASIS_MOLOPT)"
emit data_BASIS_MOLOPT_UCL_sha256 "$(data_sha BASIS_MOLOPT_UCL)"
emit data_GTH_POTENTIALS_sha256 "$(data_sha GTH_POTENTIALS)"
emit data_dftd3_dat_sha256 "$(data_sha dftd3.dat)"
emit input_file "$base.inp"
emit input_sha256 "$actual"
emit output_file "$base.out"
emit output_sha256 "$out_sha"
emit stderr_file "$base.stderr"
emit stderr_sha256 "$(file_sha "$base.stderr")"
emit started_utc "$started"
emit finished_utc "$finished"
emit wall_seconds "$wall"
emit peak_rss_mb "$peak"
emit peak_rss_source "$source"
emit peak_rss_upper_bound_mb "$upper"
emit launcher_rss_mb "$launcher_mb"
emit scheduler_accounting_path "$accounting_path"
emit scheduler_accounting_sha256 "$accounting_sha"
emit OMP_NUM_THREADS "$omp"
emit allocated_tasks "${SLURM_NTASKS:-${PBS_NP:-UNKNOWN}}"
emit cpus_per_task "${SLURM_CPUS_PER_TASK:-${NCPUS:-UNKNOWN}}"
emit allocated_cpus "${SLURM_CPUS_PER_TASK:-${NCPUS:-${PHASE28_ALLOCATED_CPUS:-${PHASE26_ALLOCATED_CPUS:-UNKNOWN}}}}"
emit total_allocated_cpus "${SLURM_CPUS_ON_NODE:-${NCPUS:-UNKNOWN}}"
emit allocated_memory "${SLURM_MEM_PER_NODE:-${PHASE28_ALLOCATED_MEMORY:-${PHASE26_ALLOCATED_MEMORY:-UNKNOWN}}}"
emit walltime_limit "${SLURM_JOB_TIME_LIMIT:-${PHASE28_WALLTIME:-${PHASE26_WALLTIME:-UNKNOWN}}}"
emit scf_converged_blocks "${scf:-0}"
emit scf_not_converged_blocks "${scf_bad:-0}"
emit exit_code "$code"
emit scheduler_state "$state"
emit scientific_state "$opt"
emit wfn_restart_fell_back_to_atomic "$restart_gap"
emit input_wfn_path "$input_wfn_path"
emit input_wfn_sha256 "$input_wfn_sha"
emit output_wfn_path "$run_dir/$project-RESTART.wfn"
emit output_wfn_sha256 "$(file_sha "$project-RESTART.wfn")"
emit restart_sha256 "$(file_sha "$project-1.restart")"
emit trajectory_path "$run_dir/$project-pos-1.xyz"
emit trajectory_sha256 "$(file_sha "$project-pos-1.xyz")"
emit final_xyz_path "$final_xyz_path"
emit final_xyz_sha256 "$final_xyz_sha"
emit final_xyz_n_frames "$final_xyz_frames"
emit final_xyz_max_delta_A "$final_xyz_delta"

if ! "$PY" "$here/phase26_resources.py" check --file "$tmp_res" --run-dir "$run_dir" \
      > "$base.resources.check.json" 2>&1; then
  echo "resource record failed integrity validation; not installed" >&2
  {
    printf '{\n'
    printf '  "kind": "phase28_operational_failure",\n'
    printf '  "phase": 28,\n'
    printf '  "job_id": "%s",\n' "$job_id"
    printf '  "project": "%s",\n' "$project"
    printf '  "stage": "resources",\n'
    printf '  "status": "RESOURCE_EVIDENCE_INVALID",\n'
    printf '  "scientific_status": "NOT_EVALUATED"\n'
    printf '}\n'
  } > "$run_dir/$base.operational_failure.json"
  exit 22
fi
mv "$tmp_res" "$base.resources" || exit 23

PHASE28_EXIT_CODE="$code" PHASE28_SCF="$scf" PHASE28_OPT="$opt" \
PHASE28_STATE="$state" PHASE28_SCHEDULER_JOB="$scheduler_job" \
PHASE28_CLUSTER_IDENTITY="$cluster_identity" PHASE28_PREFLIGHT_SHA="$preflight_sha" \
"$PY" - "$base.jobmeta.json" "$job_id" "$project" "$base" "$run_dir" "$actual" "$out_sha" <<'PY'
import json, os, sys
from pathlib import Path
dest, phase_job, project, base, run_dir, inp_sha, out_sha = sys.argv[1:8]
payload = {
    "kind": "phase28_jobmeta",
    "phase": 28,
    "bundle_phase": 28,
    "job_id": os.environ.get("PHASE28_SCHEDULER_JOB", ""),
    "phase26_job_id": phase_job,
    "phase28_job_id": phase_job,
    "job_group": os.environ.get("PHASE28_JOB_GROUP", "UNSET"),
    "project": project,
    "input_basename": base,
    "run_dir": run_dir,
    "input_sha256": inp_sha,
    "output_sha256": out_sha,
    "preflight_sha256": os.environ.get("PHASE28_PREFLIGHT_SHA", ""),
    "exit_code": int(os.environ.get("PHASE28_EXIT_CODE", "1") or 1),
    "scf_converged": int(os.environ.get("PHASE28_SCF", "0") or 0) > 0,
    "scheduler_state": os.environ.get("PHASE28_STATE", "UNKNOWN"),
    "scientific_state": os.environ.get("PHASE28_OPT", "UNKNOWN"),
    "cluster_identity": os.environ.get("PHASE28_CLUSTER_IDENTITY", ""),
}
Path(dest).write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
                      encoding="utf-8")
PY

exit "$code"
