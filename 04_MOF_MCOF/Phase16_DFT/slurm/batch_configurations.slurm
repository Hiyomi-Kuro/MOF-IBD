#!/bin/bash
#SBATCH --job-name=upa_t1_batch
#SBATCH --nodes=1
#SBATCH --ntasks=64
#SBATCH --cpus-per-task=2
#SBATCH --mem=256G
#SBATCH --time=72:00:00
#SBATCH --array=0-11
#SBATCH --output=%x-%A_%a.out
#SBATCH --error=%x-%A_%a.err
# Phase 16 batch template for 12 representative UPA-T1 complexes.
# Edit INPUTS to point at the selected, reviewed complex inputs.
set -euo pipefail
module purge
module load cp2k/2026.2-openmpi  # <-- replace
cd "${SLURM_SUBMIT_DIR}"
INPUTS=(complex_neutral_single_point.inp)
# Example once 12 inputs exist:
# INPUTS=(complex_neutral_00.inp complex_neutral_01.inp ... complex_n9plus_11.inp)
inp="${INPUTS[$SLURM_ARRAY_TASK_ID]}"
sha256sum "$inp" > "$inp.sha256"
srun cp2k.psmp -i "$inp" -o "${inp%.inp}.out"
rc=$?
echo "exit_code=$rc" > "${inp%.inp}.exit_code"
exit $rc
