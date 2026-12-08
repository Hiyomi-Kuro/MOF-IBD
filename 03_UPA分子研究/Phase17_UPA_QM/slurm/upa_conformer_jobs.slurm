#!/bin/bash
#SBATCH --job-name=upa_qm17
#SBATCH --array=0-9
#SBATCH --ntasks=8
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=08:00:00
# PHASE 17 JOB PACKAGE - NOT SUBMITTED
# Replace the module line with the target cluster's CP2K 2026.2 module.
module purge
module load cp2k/2026.2-openmpi
set -euo pipefail
mapfile -t INPUTS < <(ls inputs/*_sp.inp | sort)
INP="${INPUTS[$SLURM_ARRAY_TASK_ID]}"
sha256sum "$INP" > "$INP.sha256"
srun cp2k.psmp -i "$INP" -o "${INP%.inp}.out"
echo "exit_code=$?" > "${INP%.inp}.exit_code"
