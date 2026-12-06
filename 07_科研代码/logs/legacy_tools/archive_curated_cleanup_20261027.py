#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One-time, reversible archive of reviewed non-runtime caches in MOF_IBD.

Run without flags to inspect; --apply performs same-volume moves into .tmp.
No scientific data, current code, primary literature, or historical SHA indexes
are deleted or overwritten. Individual files are SHA-256 verified before/after.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / ".tmp" / "清理归档_2026-10-27"
LEDGER = ROOT / "00_项目管理" / "清理归档操作账本_2026-10-27.csv"
FILE_LEDGER = ROOT / "00_项目管理" / "清理归档逐文件SHA256_2026-10-27.csv"

# Explicitly reviewed as legacy downloads/install caches or regenerated previews.
# Formal Python and Zeo++ runtime remains under 07_科研代码/environments.
# Do not include 90_临时文件/raw_extract, cygwin64, zeopp-lsmo-src, V10,
# stage5_artifact_build, or any scientific primary output.
CANDIDATES = [
    "90_临时文件/cygwin_packages",
    "90_临时文件/eigen_327_source",
    "90_临时文件/micromamba_root",
    "90_临时文件/python_packages",
    "90_临时文件/V9_pdf_text",
    "90_临时文件/待清理归档_2026-10-26",
    "90_临时文件/eigen-3.2.7.tar.bz2",
    "90_临时文件/micromamba-2.9.0-0.exe",
    "90_临时文件/setup-2.940.x86_64.exe",
    "90_临时文件/setup-2.940.x86_64.exe.sig",
    "90_临时文件ccdc_search_preview.html",
]

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

def checked_manifest(path: Path) -> dict[str, tuple[int, str]]:
    if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
        raise ValueError("symlink/junction candidate is protected: " + str(path))
    if path.is_file():
        return {".": (path.stat().st_size, sha256_file(path))}
    if not path.is_dir():
        raise FileNotFoundError(path)
    entries = {}
    for item in path.rglob("*"):
        if item.is_symlink() or (hasattr(item, "is_junction") and item.is_junction()):
            raise ValueError("symlink/junction within directory: " + str(item))
        if item.is_file():
            entries[item.relative_to(path).as_posix()] = (item.stat().st_size, sha256_file(item))
    return entries

def append_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        if fh.tell() == 0:
            writer.writeheader()
        writer.writerows(rows)
        fh.flush()

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.parse_args()
    print("This one-time migration helper is retired. No files were moved.")
    print("Use govern_90_legacy_files.py with a reviewed plan for any new migration.")
    return 2

if __name__ == "__main__":
    sys.exit(main())
