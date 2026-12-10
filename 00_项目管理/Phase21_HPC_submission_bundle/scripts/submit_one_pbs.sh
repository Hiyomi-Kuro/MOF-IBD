#!/usr/bin/env bash
#PBS -N phase21_cp2k
#PBS -l nodes=1:ppn=8
#PBS -l mem=64gb
#PBS -l walltime=48:00:00
#PBS -j oe
set -euo pipefail
cd "$PBS_O_WORKDIR"
source ./setup_env.sh
inp="${inp:-$1}"
bash ./run_one.sh "$inp"
