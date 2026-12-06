# Zeo++-LSMO upstream source

This directory keeps the upstream checkout used for the project's pinned Zeo++-LSMO build. It is source and software-provenance material; the supported runtime binary remains in `07_科研代码/environments/zeopp-lsmo-cygwin/runtime/`.

## Provenance and license

- Upstream: [lsmo-epfl/zeopp-lsmo](https://github.com/lsmo-epfl/zeopp-lsmo)
- Commit: `e4bb4db054bd3a8b11f1075e4bc48ae73bc22ba9`
- Clone record: [`provenance/zeopp_clone.log`](provenance/zeopp_clone.log)
- Zeo++ license: [`source/LICENSE`](source/LICENSE); retain the upstream notice and conditions with any redistribution.
- Eigen 3.2.7 include tree: `source/zeo++/eigen3/Eigen`. Its downloaded archive and original SHA-256 are retained in `.tmp/清理归档_2026-10-27/90_临时文件/eigen-3.2.7.tar.bz2`; exact Eigen license notices are copied under [`licenses/Eigen/`](licenses/Eigen/).

## Build and regression roles

The pinned compiler environment is preserved separately at `07_科研代码/environments/legacy-cygwin-runtime/cygwin64/`. Build instructions, package versions, and the historical build snapshot are in [`07_科研代码/environments/zeopp-cygwin-dependencies.txt`](../../../07_科研代码/environments/zeopp-cygwin-dependencies.txt).

The upstream `source/tests/` files remain with the checkout. The project regression fixtures and parser tests are maintained separately in `07_科研代码/tests/fixtures/zeopp_edi/`. EDI validates Zeo++ software behavior only; it is not a result for a MOF candidate or an experiment.

Generated `.exe`, `.o`, and `.a` files from the historical checkout are archived recoverably under `.tmp/清理归档_2026-10-27/90_临时文件/zeopp-lsmo-src/`. The duplicate `network.exe` has the same SHA-256 as the supported executable recorded in `zeopp-lsmo-cygwin/runtime_sha256.csv`.
