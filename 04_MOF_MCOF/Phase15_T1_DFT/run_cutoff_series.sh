#!/bin/bash
# Phase 15 T1 v2 CP2K cutoff series (METHOD_DIAGNOSTIC_ONLY).
set -u
BASE=/mnt/d/BaiduSyncdisk/MOF_IBD/04_MOF_MCOF/Phase15_T1_DFT/cutoff_series
export CP2K_DATA_DIR=/opt/micromamba/envs/cp2k/share/cp2k/data
export OMP_NUM_THREADS=2
CP2K=/opt/micromamba/envs/cp2k/bin/cp2k.psmp
SUMMARY=$BASE/run_summary.csv
echo "run,exit_code,wall_s,max_total_rss_kb,energy_hartree,scf_steps" > "$SUMMARY"
for name in cut50_box32 cut60_box32 cut70_box32 cut80_box32 cut50_box40 cut100_box32; do
  cd "$BASE/$name" || exit 1
  inp=$(ls T1v2_*.inp | head -1)
  out="${inp%.inp}.out"
  start=$(date +%s)
  mpirun --allow-run-as-root -np 1 "$CP2K" -i "$inp" -o "$out" > stdout.log 2> stderr.log &
  pid=$!
  maxrss=0
  while kill -0 "$pid" 2>/dev/null; do
    rss=$(ps -eo rss,comm | awk '$2 ~ /cp2k/ {s+=$1} END{print s+0}')
    if [ "${rss:-0}" -gt "$maxrss" ]; then maxrss=$rss; fi
    sleep 2
  done
  wait "$pid"; rc=$?
  end=$(date +%s)
  wall=$((end-start))
  energy=$(grep -m1 'ENERGY| Total FORCE_EVAL' "$out" 2>/dev/null | awk '{print $NF}')
  steps=$(grep -m1 'SCF run converged in' "$out" 2>/dev/null | awk '{print $6}')
  echo "$name,$rc,$wall,$maxrss,${energy:-NA},${steps:-NA}" >> "$SUMMARY"
  echo "DONE $name rc=$rc wall=${wall}s rss=${maxrss}kB energy=${energy:-NA} steps=${steps:-NA}"
done
