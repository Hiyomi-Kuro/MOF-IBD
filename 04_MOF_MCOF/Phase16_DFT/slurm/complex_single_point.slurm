#!/bin/bash
#SBATCH --job-name=complex_n9plus_single_point
#SBATCH --nodes=1
#SBATCH --ntasks=64
#SBATCH --cpus-per-task=2
#SBATCH --mem=256G
#SBATCH --time=48:00:00
#SBATCH --output=%x-%j.out
#SBATCH --error=%x-%j.err
# Phase 16 template - replace the module/partition/account lines for the target cluster.
# Do not submit until the T1 chemistry review and the DFT convergence gate are cleared.
set -euo pipefail
module purge
module load cp2k/2026.2-openmpi  # <-- replace with the verified cluster module
cd "${SLURM_SUBMIT_DIR}"
sha256sum complex_n9plus_single_point.inp > complex_n9plus_single_point.inp.sha256
srun cp2k.psmp -i complex_n9plus_single_point.inp -o complex_n9plus_single_point.out
rc=$?
echo "exit_code=$rc" > complex_n9plus_single_point.exit_code
exit $rc
