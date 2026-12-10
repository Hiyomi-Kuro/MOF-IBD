#!/usr/bin/env bash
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
