#!/usr/bin/env bash
#SBATCH --job-name=phase21_cp2k
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=48:00:00
#SBATCH --output=%x_%j.log
set -euo pipefail
source "$(dirname "$0")/setup_env.sh"
inp="$1"
bash "$(dirname "$0")/run_one.sh" "$inp"
