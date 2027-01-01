# Zeo++ LSMO runtime package

This package preserves the executable used by the project without depending on the copy under `90_临时文件`.

## Provenance

- Software: [lsmo-epfl/zeopp-lsmo](https://github.com/lsmo-epfl/zeopp-lsmo), commit `e4bb4db054bd3a8b11f1075e4bc48ae73bc22ba9`.
- Executable: `runtime/network.exe`, built from that checkout with Cygwin GCC/G++ 14.4.0 and GNU Make 4.4.1.
- Scientific dependency: Eigen 3.2.7; archive SHA-256 `f7634cd27be528eaee8d7c1f39ffd5d7ee099176e59fa05c763e95e3ac35d991`.
- Build snapshot and installer provenance: [zeopp-cygwin-dependencies.txt](../zeopp-cygwin-dependencies.txt).
- Zeo++ license: [LICENSE.Zeo++.txt](LICENSE.Zeo++.txt). Cygwin runtime notices from the local installation are retained under [LICENSES](LICENSES/). The runtime also contains the five Cygwin DLLs directly imported by `network.exe` or its dependent C++ libraries; they were copied unchanged from the local Cygwin installation listed in the build snapshot. Do not redistribute this bundle without preserving the applicable upstream notices and license terms.

The executable SHA-256 and each DLL hash are recorded in [runtime_sha256.csv](runtime_sha256.csv). `objdump -p` confirmed the dependency chain: `cygwin1.dll`, `cyggcc_s-seh-1.dll`, `cygstdc++-6.dll`, `cygiconv-2.dll`, and `cygintl-8.dll`; the remaining imports are Windows system libraries.

## Run the official software regression

From the project root in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\07_科研代码\scripts\run_zeopp_edi_regression.ps1
```

The entry point runs the official EDI source fixtures and writes a dated run log under `07_科研代码/logs/runs/`. The fixtures and reference outputs are copied into `07_科研代码/tests/fixtures/zeopp_edi`; they validate software behavior only and are not results for any project candidate.

The same verifier can be run directly with Python:

```powershell
python .\07_科研代码\scripts\verify_zeopp_reference.py `
  --binary .\07_科研代码\environments\zeopp-lsmo-cygwin\runtime\network.exe `
  --cygwin-bin .\07_科研代码\environments\zeopp-lsmo-cygwin\runtime `
  --tests-dir .\07_科研代码\tests\fixtures\zeopp_edi `
  --workdir (Join-Path ((Resolve-Path .).Path) (".tmp\runs\" + (Get-Date -Format yyyy-MM-dd) + "\zeopp_edi_manual_" + (Get-Date -Format HHmmssfff)) )
```

## Ubuntu/Linux build

Ubuntu/Linux does not write into this Windows/Cygwin runtime directory. Run `bash 07_科研代码/scripts/setup_linux_env.sh` from the project root to clone/checkout the same pinned source commit, download and verify Eigen 3.2.7, and build native `voro++`/`zeo++` under `02_GitHub工具/third_party/zeopp-lsmo/source/`. The resulting `source/zeo++/network` binary is in an ignored directory and is selected automatically by `07_科研代码/src/mof_ibd/zeopp_runtime.py`; `MOF_IBD_ZEOOP_BINARY` can override it. The Windows `runtime_sha256.csv` and runtime files remain untouched.

## Rebuild

Use a fresh checkout of the recorded commit, not the built files in the temporary checkout. Install the Cygwin packages and Eigen version listed in `../zeopp-cygwin-dependencies.txt`, place Eigen's extracted `Eigen` directory at `zeo++/eigen3/Eigen`, then build with the recorded toolchain:

```bash
cd voro++ && make
cd ../zeo++ && make
```

The upstream source checkout is preserved at `02_GitHub工具/third_party/zeopp-lsmo/source`; its separate Cygwin build toolchain is at `07_科研代码/environments/legacy-cygwin-runtime/cygwin64`. Regenerable object files and duplicate executables from the checkout are recoverable under `.tmp/清理归档_2026-10-27/90_临时文件/zeopp-lsmo-src/`. The formal executable and its runtime dependencies remain preserved here.
