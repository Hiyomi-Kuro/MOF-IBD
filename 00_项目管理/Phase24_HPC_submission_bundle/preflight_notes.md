# Preflight notes

`preflight_phase24.sh` records: CP2K version, source revision, `cp2kflags`,
binary path + SHA-256, `CP2K_DATA_DIR`, SHA-256 of `BASIS_MOLOPT`,
`BASIS_MOLOPT_UCL`, `GTH_POTENTIALS`, `dftd3.dat`, node CPU count, memory,
scheduler, current allocation and working directory.

The local reference build is CP2K 2026.2, revision `7bdc449`, binary SHA-256
`a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4`.

If the target build differs, `preflight.json` is `TARGET_BUILD_UNVERIFIED`, the
6-atom smoke may still run for diagnosis, and **no** 46-atom job is promotable
until a `phase24_reference_build_equivalence` protocol exists.  A different build
also means the Phase 20 250 Ry reference (which records no binary/data SHAs)
cannot support a cutoff-only attribution: run 250 Ry again on the target build and
pass it as `--reference-rerun`.
