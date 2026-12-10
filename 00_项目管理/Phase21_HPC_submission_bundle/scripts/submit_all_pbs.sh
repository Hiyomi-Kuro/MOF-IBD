#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
for f in "$here"/../inputs/*/*.inp; do
  qsub -v inp="$f" "$here/submit_one_pbs.sh"
done
