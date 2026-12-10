#!/usr/bin/env bash
# Phase 21 CP2K runner (WSL/Linux).
#
# Differences from Phase 20
# -------------------------
#   * EST_RSS_MB is REQUIRED; there is no 6000 MB global default;
#   * the estimate must be >= HISTORICAL_PEAK_MB when that is supplied;
#   * MIN_FREE_MB defaults to 1800 MB (1.5-2 GB safety band);
#   * on WSL1 (no MemAvailable) the gate uses MemFree, not the optimistic
#     MemFree+Buffers+Cached derivation;
#   * only one CP2K process is allowed;
#   * CHECK_ONLY=1 evaluates the gate and exits without starting CP2K;
#   * after a run the WFN / restart / Hessian artefacts and their SHA-256 are
#     recorded, so a "restart" can never be claimed without the files.
#
# Usage:
#   EST_RSS_MB=8701 HISTORICAL_PEAK_MB=8701 phase21_run_cp2k.sh input.inp [OMP]
set -uo pipefail

if [ $# -lt 1 ]; then
  echo "usage: EST_RSS_MB=<mb> $0 <input.inp> [OMP_NUM_THREADS]" >&2
  exit 2
fi

inp="$1"
omp="${2:-${OMP_NUM_THREADS:-4}}"
est_rss="${EST_RSS_MB:-}"
if [ -z "$est_rss" ]; then
  echo "refusing to start: EST_RSS_MB is required (no global default in Phase 21)" >&2
  exit 2
fi
min_free="${MIN_FREE_MB:-1800}"
hist_peak="${HISTORICAL_PEAK_MB:-}"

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

out="$inp_dir/$base.out"
if [ -e "$out" ]; then
  echo "refusing to overwrite existing output: $out" >&2
  exit 4
fi
project="$(awk 'tolower($1)=="project"{print $2; exit}' "$inp_abs")"
project="${project%\"}"; project="${project#\"}"
if [ -n "$project" ]; then
  for art in "-1.restart" "-pos-1.xyz" "-BFGS.Hessian" "-1.wfn" "-1.0.wfn" "-RESTART.wfn"; do
    if [ "${ALLOW_WFN_RESTART:-0}" = "1" ]; then
      case "$art" in
        *".wfn") continue ;;
      esac
    fi
    if [ -e "$inp_dir/${project}${art}" ]; then
      echo "refusing to overwrite existing artefact: $inp_dir/${project}${art}" >&2
      exit 4
    fi
  done
fi

others="$(pgrep -af 'cp2k\.psmp' | grep -v "$$" || true)"
if [ -n "$others" ]; then
  echo "refusing to start: another CP2K process is running:" >&2
  echo "$others" >&2
  exit 5
fi

mem_free_mb="$(awk '/^MemFree:/{print int($2/1024)}' /proc/meminfo)"
mem_avail_mb="$(awk '/^MemAvailable:/{print int($2/1024)}' /proc/meminfo)"
swap_free_mb="$(awk '/^SwapFree:/{print int($2/1024)}' /proc/meminfo)"
if [ -n "${mem_avail_mb:-}" ]; then
  gate_free="$mem_avail_mb"; gate_basis="MemAvailable"
else
  gate_free="$mem_free_mb"; gate_basis="MemFree_CONSERVATIVE"
fi
need_mb=$((est_rss + min_free))
gate_ok=1
gate_reason=""
if [ -z "${gate_free:-}" ] || [ "$gate_free" -lt "$need_mb" ]; then
  gate_ok=0
  gate_reason="free ${gate_free:-UNKNOWN} MB < required ${need_mb} MB (basis ${gate_basis})"
fi
if [ -n "$hist_peak" ] && [ "$est_rss" -lt "$hist_peak" ]; then
  gate_ok=0
  gate_reason="$gate_reason; estimate ${est_rss} MB < historical peak ${hist_peak} MB"
fi
if [ "$gate_ok" -ne 1 ]; then
  echo "refusing to start: $gate_reason" >&2
  exit 5
fi

if [ "${CHECK_ONLY:-0}" = "1" ]; then
  echo "[phase21-check] allowed=true est_rss=${est_rss}MB free=${gate_free}MB basis=${gate_basis} need=${need_mb}MB"
  exit 0
fi

disk_avail_mb="$(df -Pm "$inp_dir" | awk 'NR==2{print $4}')"
min_disk="${MIN_DISK_MB:-2048}"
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
  echo "runner=phase21_run_cp2k.sh"
  echo "CP2K_BIN=$cp2k_bin"
  echo "CP2K_DATA_DIR=$data_dir"
  echo "cp2k_version=${version_str:-UNKNOWN}"
  echo "binary_sha256=$bin_sha"
  echo "OMP_NUM_THREADS=$omp"
  echo "PROJECT=$project"
  echo "workdir=$inp_dir"
  echo "input_file=$inp_name"
  echo "input_sha256=$inp_sha"
  echo "est_rss_mb=$est_rss"
  echo "historical_peak_mb=${hist_peak:-UNKNOWN}"
  echo "min_free_mb=$min_free"
  echo "mem_basis=$gate_basis"
  echo "mem_available_start_mb=${mem_avail_mb:-UNKNOWN}"
  echo "mem_free_start_mb=${mem_free_mb:-UNKNOWN}"
  echo "swap_free_start_mb=${swap_free_mb:-UNKNOWN}"
  echo "started_utc=$started"
  echo "disk_available_start_mb=${disk_avail_mb:-UNKNOWN}"
} > "$inp_dir/$base.run.txt"

# Record the exact provenance of any restart/WFN inputs before the run.
{
  for f in "${PROJECT_WFN:-}" "${PROJECT_RESTART:-}"; do
    [ -n "$f" ] && [ -e "$f" ] && echo "input_artefact_sha256 $(basename "$f") $(sha256sum "$f" | cut -d' ' -f1)"
  done
} >> "$inp_dir/$base.run.txt"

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
mem_free_end_mb="$(awk '/^MemFree:/{print int($2/1024)}' /proc/meminfo)"
swap_free_end_mb="$(awk '/^SwapFree:/{print int($2/1024)}' /proc/meminfo)"

echo "$code" > "$inp_dir/$base.exit_code"
{
  echo "exit_code=$code"
  echo "finished_utc=$finished"
  echo "wall_seconds=$((t1 - t0))"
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
  echo "mem_free_end_mb=${mem_free_end_mb:-UNKNOWN}"
  echo "swap_free_end_mb=${swap_free_end_mb:-UNKNOWN}"
  if [ -n "$project" ]; then
    for art in "-1.restart" "-pos-1.xyz" "-BFGS.Hessian" "-1.wfn" "-1.0.wfn" "-RESTART.wfn"; do
      f="$inp_dir/${project}${art}"
      if [ -e "$f" ]; then
        echo "artefact $(basename "$f") bytes=$(stat -c%s "$f") sha256=$(sha256sum "$f" | cut -d' ' -f1)"
      fi
    done
  fi
} >> "$inp_dir/$base.run.txt"

cp "$inp_dir/$base.run.txt" "$inp_dir/$base.resources"
echo "[phase21] $inp_name exit=$code wall=$((t1 - t0))s peak_rss=$(
  if [ "$peak_kb" -ge 1024 ] 2>/dev/null; then echo "$((peak_kb / 1024))MB"; else echo RSS_UNAVAILABLE; fi
) workdir=$inp_dir"
exit "$code"
