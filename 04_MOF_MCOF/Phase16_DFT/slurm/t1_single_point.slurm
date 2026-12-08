#!/bin/bash
#SBATCH --job-name=t1_single_point
#SBATCH --nodes=1
#SBATCH --ntasks=32
#SBATCH --cpus-per-task=2
#SBATCH --mem=128G
#SBATCH --time=24:00:00
#SBATCH --output=%x-%j.out
#SBATCH --error=%x-%j.err
# Phase 16 template - replace the module/partition/account lines for the target cluster.
# Do not submit until the T1 chemistry review and the DFT convergence gate are cleared.
set -euo pipefail
module purge
module load cp2k/2026.2-openmpi  # <-- replace with the verified cluster module
cd "${SLURM_SUBMIT_DIR}"
sha256sum t1_single_point.inp > t1_single_point.inp.sha256
srun cp2k.psmp -i t1_single_point.inp -o t1_single_point.out
rc=$?
echo "exit_code=$rc" > t1_single_point.exit_code
exit $rc
