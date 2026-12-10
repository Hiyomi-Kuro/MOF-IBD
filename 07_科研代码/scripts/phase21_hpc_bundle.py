#!/usr/bin/env python
"""Assemble the Phase 21 HPC submission bundle.

The local 15.8 GB WSL1 machine cannot satisfy the Phase 21 resource gate for
the 46-atom 300 Ry jobs: the measured/estimated peak is 9.7-10.1 GB before the
1.5-2 GB safety band, and only about 8.5 GB is free.  This builder therefore
copies the already-generated inputs into a self-contained, checksummed bundle
with SLURM and PBS job scripts.  It does not submit anything and does not claim
that the jobs have run.
"""
from __future__ import annotations

import csv
import hashlib
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "00_项目管理/Phase21_HPC_submission_bundle"

INPUTS = (
    ("03_UPA分子研究/Phase21_UPA_QM/optimizers", "upa_optimizers"),
    ("03_UPA分子研究/Phase21_UPA_QM/forces", "force300"),
    ("03_UPA分子研究/Phase21_UPA_QM/improper_anchors", "improper_anchors"),
    ("03_UPA分子研究/Phase21_improper_QM/fused_ring_scan", "fused_ring_scan"),
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_inputs() -> list:
    rows = []
    for src_rel, dest_name in INPUTS:
        src = ROOT / src_rel
        dst = DEST / "inputs" / dest_name
        dst.mkdir(parents=True, exist_ok=True)
        for p in sorted(src.glob("*.inp")):
            target = dst / p.name
            shutil.copy2(p, target)
            rows.append({"group": dest_name, "input": target.relative_to(DEST).as_posix(),
                         "source": p.relative_to(ROOT).as_posix(),
                         "source_sha256": sha(p), "bytes": p.stat().st_size})
    return rows


README = """# Phase 21 HPC submission bundle

**Status:** prepared, not submitted. No remote allocation has been obtained and
no job in this bundle has produced a `.out` file.

## Why this bundle exists

The local WSL1 machine has 15.8 GB physical memory. Phase 20 measured 8.70 GB
peak RSS for the 46-atom UPA at 250 Ry and 10.11 GB at 300 Ry (both before the
1.5-2 GB safety band). The Phase 21 gate therefore refuses to launch the 300 Ry
UPA optimisation, 300 Ry force, 300 Ry improper anchors or fused-ring scan on
this machine. The inputs are preserved here for a machine with enough memory.

## Contents

- `inputs/upa_optimizers/` - five single-factor optimizer candidates plus one
  200-step production candidate, all at 300 Ry.
- `inputs/force300/` - 300 Ry ENERGY_FORCE on exactly the Phase 20 force250
  geometry.
- `inputs/improper_anchors/` - signed -30/-5/0/+30 deg, 300 Ry.
- `inputs/fused_ring_scan/` - 13-point rigid scan of the fused aromatic
  improper 19-18-20-27 (C12-N3-C13-N6), 300 Ry, input only.
- `scripts/` - serial SLURM and PBS runners and an environment template.
- `job_manifest.csv` - one row per input with a resource request.

## Required software

- CP2K 2026.2 (the local binary is `CP2K version 2026.2`, revision `7bdc449`;
  binary SHA-256 `a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4`).
- The CP2K data directory containing `BASIS_MOLOPT`, `BASIS_MOLOPT_UCL`,
  `GTH_POTENTIALS`, `dftd3.dat`.
- 8 MPI/OpenMP threads per job is the reference; memory request 32-64 GB.

**WFN note (verified on this binary):** requesting the WFN restart at every SCF
step (`&SCF &PRINT &RESTART ON &EACH &QS_SCF 1`) crashes CP2K 2026.2 in
`write_mo_set_to_restart`. The inputs here use `&RESTART ON` without `&EACH`,
which writes the WFN at the end and exits normally. Do not "optimise" this back
to per-SCF writes without a new validation.

## How to run

1. Edit `scripts/setup_env.sh` for the local CP2K module/binary.
2. `cd scripts && ./submit_all_slurm.sh` (or `submit_all_pbs.sh`).
3. Keep one job per node; never run two 300 Ry jobs concurrently on a 32 GB
   node.
4. Copy each `.out`, `.exit_code`, `.resources`, `-pos-1.xyz`, `-1.restart`,
   `-BFGS.Hessian` and any `-RESTART.wfn` back with the same names.

## Acceptance (must all hold)

- `GEOMETRY OPTIMIZATION COMPLETED` is present.
- `OPT| Maximum step size`, `RMS step size`, `Maximum gradient`, `RMS gradient`
  are all present and each is <= its printed convergence limit.
- `phase21_collect_cp2k.py` returns `OK_GEO_OPT`, not `OK_ENERGY`.
- For the force job, the 300 Ry output contains a complete
  `FORCES| Atomic forces` table for all 46 atoms.
- For the improper anchors, all four are `OK_ENERGY`, SCF converged, geometry
  unchanged, and the input geometry matches the Phase 20 point with the same
  signed deviation.
- Do not describe a submitted-but-not-finished job as a result.
"""


SETUP = """#!/usr/bin/env bash
# Edit for the target cluster.
export CP2K_BIN="${CP2K_BIN:-cp2k.psmp}"
export CP2K_DATA_DIR="${CP2K_DATA_DIR:-/path/to/cp2k/data}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-8}"
export OPENBLAS_NUM_THREADS=1
"""


RUN_ONE = """#!/usr/bin/env bash
# Run one input through CP2K, refusing to overwrite and recording exit status.
set -uo pipefail
inp="$1"
[ -f "$inp" ] || { echo "missing $inp" >&2; exit 2; }
dir="$(cd "$(dirname "$inp")" && pwd)"
base="$(basename "${inp%.inp}")"
cd "$dir" || exit 3
if [ -e "$base.out" ]; then echo "refusing to overwrite $base.out" >&2; exit 4; fi
"${CP2K_BIN:-cp2k.psmp}" -i "$base.inp" -o "$base.out"
code=$?
echo "$code" > "$base.exit_code"
{
  echo "runner=phase21_hpc_run_one.sh"
  echo "cp2k_version=$("${CP2K_BIN:-cp2k.psmp}" --version 2>/dev/null | awk '/CP2K version/{print $3; exit}')"
  echo "input_sha256=$(sha256sum "$base.inp" | cut -d' ' -f1)"
  echo "exit_code=$code"
  echo "finished_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
} > "$base.resources"
exit "$code"
"""


SLURM = """#!/usr/bin/env bash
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
"""


PBS = """#!/usr/bin/env bash
#PBS -N phase21_cp2k
#PBS -l nodes=1:ppn=8
#PBS -l mem=64gb
#PBS -l walltime=48:00:00
#PBS -j oe
set -euo pipefail
cd "$PBS_O_WORKDIR"
source ./setup_env.sh
inp="${inp:-$1}"
bash ./run_one.sh "$inp"
"""


SUBMIT_SLURM = """#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
for f in "$here"/../inputs/*/*.inp; do
  sbatch "$here/submit_one_slurm.sh" "$f"
done
"""


SUBMIT_PBS = """#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
for f in "$here"/../inputs/*/*.inp; do
  qsub -v inp="$f" "$here/submit_one_pbs.sh"
done
"""


def main() -> int:
    DEST.mkdir(parents=True, exist_ok=True)
    rows = copy_inputs()
    (DEST / "README.md").write_text(README, encoding="utf-8")
    scripts = DEST / "scripts"
    scripts.mkdir(exist_ok=True)
    for name, text in (("setup_env.sh", SETUP), ("run_one.sh", RUN_ONE),
                       ("submit_one_slurm.sh", SLURM), ("submit_one_pbs.sh", PBS),
                       ("submit_all_slurm.sh", SUBMIT_SLURM),
                       ("submit_all_pbs.sh", SUBMIT_PBS)):
        (scripts / name).write_text(text, encoding="utf-8", newline="\n")
        (scripts / name).chmod(0o755)
    with (DEST / "job_manifest.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["group", "input", "source", "source_sha256",
                                           "bytes", "mem_request", "cpus", "status"])
        w.writeheader()
        for r in rows:
            r = dict(r)
            r.update({"mem_request": "64G", "cpus": 8, "status": "NOT_RUN"})
            w.writerow(r)
    hashes = []
    for p in sorted(DEST.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS.csv":
            hashes.append({"relative_path": p.relative_to(DEST).as_posix(),
                           "sha256": sha(p), "bytes": p.stat().st_size})
    with (DEST / "SHA256SUMS.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["relative_path", "sha256", "bytes"])
        w.writeheader()
        w.writerows(hashes)
    print(f"bundle: {len(rows)} inputs, {len(hashes)} files -> {DEST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
