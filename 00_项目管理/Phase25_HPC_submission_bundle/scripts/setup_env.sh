#!/usr/bin/env bash
# Phase 25 target-cluster environment.  Edit for the target cluster.
# Nothing here is submitted automatically and no credential is stored.
export CP2K_BIN="${CP2K_BIN:-cp2k.psmp}"
export CP2K_MODE="${CP2K_MODE:-single}"        # single | mpi
export CP2K_MPI_NP="${CP2K_MPI_NP:-1}"         # ranks when CP2K_MODE=mpi
export CP2K_LAUNCH="${CP2K_LAUNCH:-}"          # optional explicit launcher argv
export CP2K_DATA_DIR="${CP2K_DATA_DIR:-/path/to/cp2k/data}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-8}"
export OPENBLAS_NUM_THREADS=1
# Scheduler cluster identity (Slurm: SLURM_CLUSTER_NAME is used automatically;
# PBS: PBS_SERVER).  Set this only when the scheduler does not export one.
export PHASE25_CLUSTER_ID="${PHASE25_CLUSTER_ID:-}"
export PHASE25_PYTHON="${PHASE25_PYTHON:-python3}"
