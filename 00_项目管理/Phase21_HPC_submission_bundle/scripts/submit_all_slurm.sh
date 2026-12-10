#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
for f in "$here"/../inputs/*/*.inp; do
  sbatch "$here/submit_one_slurm.sh" "$f"
done
