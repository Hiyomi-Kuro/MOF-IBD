#!/bin/bash
#SBATCH --job-name=MOF808_periodic_SP
#SBATCH --nodes=2
#SBATCH --ntasks=64
#SBATCH --cpus-per-task=1
#SBATCH --mem=256G
#SBATCH --time=72:00:00
#SBATCH --output=MOF808_periodic_SP.%j.out
#SBATCH --error=MOF808_periodic_SP.%j.err
# Phase 15 312-atom periodic MOF-808 PBEsol-D3 single-point template.
# NOT submitted by the project. 256 GB is a conservative starting point; revise
# after a CP2K memory benchmark and the actual cell/cutoff/k-point choice.

set -euo pipefail
module load cp2k/2026.2 2>/dev/null || true
export OMP_NUM_THREADS=1
export CP2K_DATA_DIR=${CP2K_DATA_DIR:-$EBROOTCP2K/share/cp2k/data}

srun cp2k.psmp -i MOF808_periodic_SP.inp -o MOF808_periodic_SP.out
