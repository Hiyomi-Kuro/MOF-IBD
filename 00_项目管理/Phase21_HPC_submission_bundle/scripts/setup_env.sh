#!/usr/bin/env bash
# Edit for the target cluster.
export CP2K_BIN="${CP2K_BIN:-cp2k.psmp}"
export CP2K_DATA_DIR="${CP2K_DATA_DIR:-/path/to/cp2k/data}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-8}"
export OPENBLAS_NUM_THREADS=1
