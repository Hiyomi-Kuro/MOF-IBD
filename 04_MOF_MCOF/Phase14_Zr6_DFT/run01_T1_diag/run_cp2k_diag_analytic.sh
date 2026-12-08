#!/usr/bin/env bash
# Phase 14 P4: CP2K diagnostic v2 - T1 cluster, non-periodic ANALYTIC Poisson,
# 32 A box, 100 Ry, 2 SCF steps, 1 MPI rank. METHOD_DIAGNOSTIC_ONLY.
set -u
cd /mnt/d/BaiduSyncdisk/MOF_IBD/04_MOF_MCOF/Phase14_Zr6_DFT/run01_T1_diag || exit 1
export LD_LIBRARY_PATH=/opt/cp2k-libs:${LD_LIBRARY_PATH:-}
export CP2K_DATA_DIR=/opt/micromamba/envs/cp2k/share/cp2k/data
export OMP_NUM_THREADS=2
START=$(date +%s)
( while true; do
    RSS=$(ps -eo rss,comm | awk '$2 ~ /cp2k/{s+=$1} END{print s+0}')
    echo "$(date +%s) $RSS" >> /tmp/phase14_t1_mem2.log
    sleep 5
  done ) &
WATCH=$!
/opt/micromamba/envs/cp2k/bin/cp2k.popt -i T1_diag_analytic.inp -o T1_diag_analytic.out
RC=$?
kill $WATCH 2>/dev/null
END=$(date +%s)
{
  echo "exit_code=$RC"
  echo "wall_seconds=$((END-START))"
  echo "peak_rss_kb=$(awk '{if($2>m)m=$2} END{print m+0}' /tmp/phase14_t1_mem2.log)"
} > run_status_analytic.txt
cat run_status_analytic.txt
