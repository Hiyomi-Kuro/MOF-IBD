#!/bin/bash
#SBATCH --job-name=T1v2_opt
#SBATCH --nodes=1
#SBATCH --ntasks=32
#SBATCH --cpus-per-task=1
#SBATCH --mem=64G
#SBATCH --time=48:00:00
#SBATCH --output=T1v2_opt.%j.out
#SBATCH --error=T1v2_opt.%j.err
# Phase 15 T1 v2 candidate geometry optimisation template.
# NOT submitted by the project. Fill in module/env paths for the target HPC.
# The T1 cluster is STRUCTURE_CHEMISTRY_REVIEW_PENDING; do not run production
# adsorption calculations until a human structural chemist signs it off.

set -euo pipefail
module load cp2k/2026.2 2>/dev/null || true
export OMP_NUM_THREADS=1
export CP2K_DATA_DIR=${CP2K_DATA_DIR:-$EBROOTCP2K/share/cp2k/data}

srun cp2k.psmp -i T1v2_opt.inp -o T1v2_opt.out
