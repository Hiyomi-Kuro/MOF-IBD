#!/usr/bin/env bash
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
