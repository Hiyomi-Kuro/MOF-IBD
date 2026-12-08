#!/usr/bin/env bash
# Phase 14 P1: run the three independent 200 ps NPT replicas sequentially.
# Each replica starts from the same Phase 13 20 ps equilibrated frame but uses
# its own velocity seed.  Records exit code, wall time and log for each run.
set -u
ROOT="/mnt/d/BaiduSyncdisk/MOF_IBD/05_载药计算/Phase14_TIP4PEw_MD"
MASTER="$ROOT/run_all_seeds.status"
echo "started_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$MASTER"
for SEED in 2026120801 2026120802 2026120803; do
  DIR="$ROOT/seed$SEED"
  cd "$DIR" || { echo "seed=$SEED cd_failed" >> "$MASTER"; continue; }
  START=$(date +%s)
  ( while true; do
      RSS=$(ps -eo rss,comm | awk '$2=="lmp"{s+=$1} END{print s+0}')
      echo "$(date +%s) $RSS" >> /tmp/phase14_mem_$SEED.log
      sleep 5
    done ) &
  WATCH=$!
  mpirun --allow-run-as-root --oversubscribe -np 8 lmp -in in.production -log log.lammps > screen.production 2>&1
  RC=$?
  kill $WATCH 2>/dev/null
  END=$(date +%s)
  echo "seed=$SEED exit_code=$RC wall_seconds=$((END-START)) peak_rss_kb=$(awk '{if($2>m)m=$2} END{print m+0}' /tmp/phase14_mem_$SEED.log) finished_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a "$MASTER"
done
echo "all_done_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$MASTER"
