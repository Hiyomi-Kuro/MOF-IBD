# Preflight notes

`preflight_phase23.sh` records: CP2K version, source revision, `cp2kflags`,
binary path + SHA-256, MPI/OpenMP features, `CP2K_DATA_DIR`, SHA-256 of
`BASIS_MOLOPT`, `BASIS_MOLOPT_UCL`, `GTH_POTENTIALS`, `dftd3.dat`, node CPU
count, memory, scheduler, and the current allocation.

The local reference build is CP2K 2026.2, binary SHA-256
`a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4`.

A different version is recorded as `TARGET_BUILD_UNVERIFIED`: it may run the
6-atom smoke test, and it may not run any 46-atom job until the difference is
resolved. The smoke QC binds the binary SHA and the four data-file SHAs; the
46-atom group is promoted only against the same fingerprint.
