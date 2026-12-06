# Legacy Cygwin build environment

This complete Cygwin installation is retained for reproducing the pinned Zeo++-LSMO source build. It was moved from `90_临时文件/cygwin64` on 2026-10-27 after confirming that its GCC/G++ 14.4.0, GNU Make 4.4.1, and Bash 5.2.21 toolchain is distinct from the supported Zeo++ runtime bundle.

## Contents and provenance

- Installation root: `cygwin64/`
- Installer record and checksum: [`provenance/cygwin_install.log`](provenance/cygwin_install.log) and [`provenance/cygwin-setup-sha512.sum`](provenance/cygwin-setup-sha512.sum)
- Package and build snapshot: [`../zeopp-cygwin-dependencies.txt`](../zeopp-cygwin-dependencies.txt)
- Rebuildable source: [`../../../02_GitHub工具/third_party/zeopp-lsmo/source`](../../../02_GitHub工具/third_party/zeopp-lsmo/source)
- Supported Zeo++ executable and the five required Cygwin DLLs: [`../zeopp-lsmo-cygwin/README.md`](../zeopp-lsmo-cygwin/README.md)

The full installation, package files, DLLs, notices, and checksums were moved as one directory transaction with per-file SHA-256 verification. It is kept as a build environment; normal project runs use the separately documented executable bundle. No user or machine `PATH` was changed.

## Inspect the pinned tool versions

From the project root in PowerShell:

```powershell
& .\07_科研代码\environments\legacy-cygwin-runtime\cygwin64\bin\gcc.exe --version
& .\07_科研代码\environments\legacy-cygwin-runtime\cygwin64\bin\g++.exe --version
& .\07_科研代码\environments\legacy-cygwin-runtime\cygwin64\bin\make.exe --version
& .\07_科研代码\environments\legacy-cygwin-runtime\cygwin64\bin\bash.exe --version
```

To rebuild, use the instructions in `zeopp-cygwin-dependencies.txt` with the source checkout above. The historical `.exe`, `.o`, and `.a` build outputs are preserved under `.tmp/清理归档_2026-10-27/90_临时文件/zeopp-lsmo-src/`; rebuilding will create new outputs in the source tree, so move those generated files into `.tmp` again after verification.
