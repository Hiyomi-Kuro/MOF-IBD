#!/usr/bin/env bash
# Phase 20 CP2K runner (WSL/Linux).
#
# Fixes the Phase 19 defect where CP2K was launched from the repository root, so
# the trajectory / restart / Hessian files (-pos-1.xyz, -1.restart,
# -BFGS.Hessian) were written next to the *caller*, not next to the input.
#
# Guarantees
# ----------
#   * the input path is resolved to an absolute path and CP2K is started with
#     CWD = the directory that contains the input file;
#   * every artefact (.out, .exit_code, .run.txt, .resources, -pos-1.xyz,
#     -1.restart, -BFGS.Hessian, -1.wfn) ends up in that same directory;
#   * an existing output is never overwritten (exit 4);
#   * only one CP2K process may run at a time (exit 5), because two concurrent
#     jobs drive this 16 GB machine into swap (Phase 19 measurement);
#   * peak RSS is sampled from /proc/<pid>/status VmHWM and from `ps`; if neither
#     yields a number the record says RSS_UNAVAILABLE, never 0;
#   * exit code, wall time, MemAvailable/SwapFree before and after, CP2K version,
#     binary SHA-256, input SHA-256 and OMP_NUM_THREADS are all recorded.
#
# Usage:
#   phase20_run_cp2k.sh <input.inp> [OMP_NUM_THREADS]
# Env:
#   CP2K_BIN, CP2K_DATA_DIR, EST_RSS_MB (default 6000), MIN_FREE_MB (500),
#   MIN_DISK_MB (2048), ALLOW_CONCURRENT=1 (do not use for production)
set -uo pipefail

if [ $# -lt 1 ]; then
  echo "usage: $0 <input.inp> [OMP_NUM_THREADS]" >&2
  exit 2
fi

inp="$1"
omp="${2:-${OMP_NUM_THREADS:-4}}"

# --- 1. absolute input path, then change into its directory ------------------
if [ ! -f "$inp" ]; then
  echo "missing input: $inp" >&2
  exit 2
fi
inp_dir="$(cd "$(dirname "$inp")" && pwd)"
inp_name="$(basename "$inp")"
inp_abs="$inp_dir/$inp_name"
base="${inp_name%.inp}"

cp2k_bin="${CP2K_BIN:-/opt/micromamba/envs/cp2k/bin/cp2k.psmp}"
[ -x "$cp2k_bin" ] || { echo "missing CP2K binary: $cp2k_bin" >&2; exit 3; }
data_dir="${CP2K_DATA_DIR:-$(cd "$(dirname "$cp2k_bin")/../share/cp2k/data" 2>/dev/null && pwd)}"
[ -d "$data_dir" ] || { echo "missing CP2K data dir: $data_dir" >&2; exit 3; }

# --- 2. never overwrite ------------------------------------------------------
out="$inp_dir/$base.out"
if [ -e "$out" ]; then
  echo "refusing to overwrite existing output: $out" >&2
  exit 4
fi
project="$(awk 'tolower($1)=="project"{print $2; exit}' "$inp_abs")"
project="${project%\"}"; project="${project#\"}"
if [ -n "$project" ]; then
  for art in "-1.restart" "-pos-1.xyz" "-BFGS.Hessian" "-1.wfn" "-1.0.wfn" "-RESTART.wfn"; do
    if [ -e "$inp_dir/${project}${art}" ]; then
      echo "refusing to overwrite existing artefact: $inp_dir/${project}${art}" >&2
      exit 4
    fi
  done
fi

# --- 3. serialisation + resource gate ---------------------------------------
if [ "${ALLOW_CONCURRENT:-0}" != "1" ]; then
  others="$(pgrep -af 'cp2k\.psmp' | grep -v "$$" || true)"
  if [ -n "$others" ]; then
    echo "refusing to start: another CP2K process is running:" >&2
    echo "$others" >&2
    exit 5
  fi
fi

est_rss="${EST_RSS_MB:-6000}"
min_free="${MIN_FREE_MB:-500}"
min_disk="${MIN_DISK_MB:-2048}"
# WSL1 kernel 4.4.0-22621 has no MemAvailable line, so when it is absent the
# value is derived and labelled; it is never silently replaced by MemFree.
mem_avail_mb="$(awk '/^MemAvailable:/{print int($2/1024)}' /proc/meminfo)"
if [ -z "${mem_avail_mb:-}" ]; then
  mem_avail_mb="$(awk '/^MemFree:|^Buffers:|^Cached:/{s+=$2} END{print int(s/1024)}' /proc/meminfo)"
  mem_avail_source="DERIVED_MemFree+Buffers+Cached"
else
  mem_avail_source="proc_meminfo_MemAvailable"
fi
mem_free_mb="$(awk '/^MemFree:/{print int($2/1024)}' /proc/meminfo)"
swap_free_mb="$(awk '/^SwapFree:/{print int($2/1024)}' /proc/meminfo)"
need_mb=$((est_rss + min_free))
if [ -n "${mem_avail_mb:-}" ] && [ "$mem_avail_mb" -lt "$need_mb" ]; then
  echo "refusing to start: MemAvailable ${mem_avail_mb} MB < required ${need_mb} MB" >&2
  exit 5
fi
disk_avail_mb="$(df -Pm "$inp_dir" | awk 'NR==2{print $4}')"
if [ -n "${disk_avail_mb:-}" ] && [ "$disk_avail_mb" -lt "$min_disk" ]; then
  echo "refusing to start: only ${disk_avail_mb} MB free on $inp_dir" >&2
  exit 5
fi

export CP2K_DATA_DIR="$data_dir"
export OMP_NUM_THREADS="$omp"
export OPENBLAS_NUM_THREADS=1

version_str="$("$cp2k_bin" --version 2>/dev/null | awk '/CP2K version/{print $3; exit}')"
bin_sha="$(sha256sum "$cp2k_bin" | cut -d' ' -f1)"
inp_sha="$(sha256sum "$inp_abs" | cut -d' ' -f1)"
started="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
t0="$(date +%s)"

{
  echo "runner=phase20_run_cp2k.sh"
  echo "CP2K_BIN=$cp2k_bin"
  echo "CP2K_DATA_DIR=$data_dir"
  echo "cp2k_version=${version_str:-UNKNOWN}"
  echo "binary_sha256=$bin_sha"
  echo "OMP_NUM_THREADS=$omp"
  echo "PROJECT=$project"
  echo "workdir=$inp_dir"
  echo "input_file=$inp_name"
  echo "input_sha256=$inp_sha"
  echo "started_utc=$started"
  echo "mem_available_start_mb=${mem_avail_mb:-UNKNOWN}"
  echo "mem_available_source=${mem_avail_source:-UNKNOWN}"
  echo "mem_free_start_mb=${mem_free_mb:-UNKNOWN}"
  echo "swap_free_start_mb=${swap_free_mb:-UNKNOWN}"
  echo "est_rss_mb=$est_rss"
  echo "disk_available_start_mb=${disk_avail_mb:-UNKNOWN}"
} > "$inp_dir/$base.run.txt"

# --- 4. run with CWD = input directory --------------------------------------
cd "$inp_dir" || exit 3
"$cp2k_bin" -i "$inp_name" -o "$base.out" &
pid=$!

peak_kb=0
rss_source="NONE"
while kill -0 "$pid" 2>/dev/null; do
  vmhwm="$(awk '/^VmHWM:/{print $2}' "/proc/$pid/status" 2>/dev/null)"
  if [ -n "${vmhwm:-}" ] && [ "$vmhwm" -gt "$peak_kb" ] 2>/dev/null; then
    peak_kb="$vmhwm"; rss_source="proc_vmhwm"
  fi
  cur="$(ps -o rss= -p "$pid" 2>/dev/null | tr -d ' ')"
  if [ -n "${cur:-}" ] && [ "$cur" -gt "$peak_kb" ] 2>/dev/null; then
    peak_kb="$cur"; rss_source="ps_sampling"
  fi
  sleep 2
done
wait "$pid"
code=$?
t1="$(date +%s)"
finished="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
mem_avail_end_mb="$(awk '/^MemAvailable:/{print int($2/1024)}' /proc/meminfo)"
if [ -z "${mem_avail_end_mb:-}" ]; then
  mem_avail_end_mb="$(awk '/^MemFree:|^Buffers:|^Cached:/{s+=$2} END{print int(s/1024)}' /proc/meminfo)"
fi
swap_free_end_mb="$(awk '/^SwapFree:/{print int($2/1024)}' /proc/meminfo)"

echo "$code" > "$inp_dir/$base.exit_code"
{
  echo "exit_code=$code"
  echo "finished_utc=$finished"
  echo "wall_seconds=$((t1 - t0))"
  # A sub-MiB peak means the process was shorter than the 2 s sampling window,
  # so the number is an artefact, not a measurement.  Never emit 0 MB.
  if [ "$peak_kb" -ge 1024 ] 2>/dev/null; then
    echo "peak_rss_kb=$peak_kb"
    echo "peak_rss_mb=$((peak_kb / 1024))"
    echo "peak_rss_source=$rss_source"
  elif [ "$peak_kb" -gt 0 ] 2>/dev/null; then
    echo "peak_rss_kb=$peak_kb"
    echo "peak_rss_mb=RSS_UNAVAILABLE"
    echo "peak_rss_source=PEAK_BELOW_1MB_SAMPLING_TOO_SHORT"
  else
    echo "peak_rss_kb=RSS_UNAVAILABLE"
    echo "peak_rss_mb=RSS_UNAVAILABLE"
    echo "peak_rss_source=RSS_UNAVAILABLE"
  fi
  echo "mem_available_end_mb=${mem_avail_end_mb:-UNKNOWN}"
  echo "swap_free_end_mb=${swap_free_end_mb:-UNKNOWN}"
} >> "$inp_dir/$base.run.txt"

# The .resources file keeps every field in one place for the collector.
cp "$inp_dir/$base.run.txt" "$inp_dir/$base.resources"

# --- 5. verify artefacts stayed in the input directory ----------------------
stray=""
for art in "-1.restart" "-pos-1.xyz" "-BFGS.Hessian" "-1.wfn"; do
  [ -n "$project" ] && [ -e "$inp_dir/${project}${art}" ] && stray="$stray ${project}${art}"
done
echo "[phase20] $inp_name exit=$code wall=$((t1 - t0))s peak_rss=$(
  if [ "$peak_kb" -ge 1024 ] 2>/dev/null; then echo "$((peak_kb / 1024))MB"; else echo RSS_UNAVAILABLE; fi
) workdir=$inp_dir artefacts=${stray:-none}"
exit "$code"
