#!/usr/bin/env bash
# Phase 14 P1 performance test runner. Records wall time and sampled peak RSS.
set -u
cd "$(dirname "$0")"
START=$(date +%s)
( while true; do
    RSS=$(ps -eo rss,comm | awk '$2=="lmp"{s+=$1} END{print s+0}')
    echo "$(date +%s) $RSS" >> mem_samples.log
    sleep 2
  done ) &
WATCH=$!
mpirun --allow-run-as-root --oversubscribe -np 8 lmp -in in.perf_10ps -log log.perf > screen.perf 2>&1
RC=$?
kill $WATCH 2>/dev/null
END=$(date +%s)
echo "exit_code=$RC" > run_status.txt
echo "wall_seconds=$((END-START))" >> run_status.txt
echo "peak_rss_kb=$(awk '{if($2>m)m=$2} END{print m+0}' mem_samples.log)" >> run_status.txt
cat run_status.txt
