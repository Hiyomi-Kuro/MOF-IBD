#!/bin/bash
#SBATCH --job-name=upa_n9plus_energy
#SBATCH --nodes=1
#SBATCH --ntasks=8
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=%x-%j.out
#SBATCH --error=%x-%j.err
# Phase 16 template - replace the module/partition/account lines for the target cluster.
# Do not submit until the T1 chemistry review and the DFT convergence gate are cleared.
set -euo pipefail
module purge
module load cp2k/2026.2-openmpi  # <-- replace with the verified cluster module
cd "${SLURM_SUBMIT_DIR}"
sha256sum upa_n9plus_energy.inp > upa_n9plus_energy.inp.sha256
srun cp2k.psmp -i upa_n9plus_energy.inp -o upa_n9plus_energy.out
rc=$?
echo "exit_code=$rc" > upa_n9plus_energy.exit_code
exit $rc
