#!/usr/bin/env bash
# Phase 26 environment for the HPC bundle.
#
# Everything is overridable from the submitting shell.  Nothing secret is stored
# here.  A missing value is not guessed: the on-node preflight fails closed.
set -uo pipefail

: "${PHASE26_CP2K_BIN:=${CP2K_BIN:-cp2k.psmp}}"
: "${PHASE26_CP2K_DATA_DIR:=${CP2K_DATA_DIR:-}}"
: "${PHASE26_OMP_THREADS:=1}"
: "${PHASE26_PYTHON:=python3}"
: "${CP2K_MODE:=single}"
: "${PHASE26_CLUSTER_ID:=}"
: "${PHASE26_ACCOUNT:=}"
: "${PHASE26_PARTITION:=}"
: "${PHASE26_ALLOCATED_MEMORY:=}"
: "${PHASE26_WALLTIME:=}"
: "${CP2K_BIN:=$PHASE26_CP2K_BIN}"
: "${CP2K_DATA_DIR:=$PHASE26_CP2K_DATA_DIR}"

export CP2K_BIN CP2K_DATA_DIR PHASE26_CP2K_BIN PHASE26_CP2K_DATA_DIR
export PHASE26_OMP_THREADS PHASE26_PYTHON CP2K_MODE PHASE26_CLUSTER_ID
export PHASE26_ACCOUNT PHASE26_PARTITION PHASE26_ALLOCATED_MEMORY PHASE26_WALLTIME
