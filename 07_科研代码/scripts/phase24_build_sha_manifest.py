#!/usr/bin/env python
"""Phase 24 deliverable manifest with a read-only ``--verify`` mode.

Only Phase 24 files are listed: Phase 15-23 inputs, outputs, reports and SHA
manifests are never rewritten.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "00_项目管理/Phase24_新增文件SHA256.csv"

GLOBS = (
    "00_项目管理/Phase24_*",
    "03_UPA分子研究/Phase24_*",
    "04_MOF_MCOF/Phase24_*",
    "99_执行报告/Phase24_执行报告.md",
    "07_科研代码/scripts/phase24_*",
    "07_科研代码/tests/test_phase24_*.py",
    "07_科研代码/tests/phase24_fixtures.py",
)


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect() -> list:
    files = set()
    for pattern in GLOBS:
        for p in ROOT.glob(pattern):
            if p.is_file():
                files.add(p)
            elif p.is_dir():
                files.update(f for f in p.rglob("*") if f.is_file())
    files.discard(DEST)
    rows = []
    for p in sorted(files, key=lambda q: q.relative_to(ROOT).as_posix()):
        if p.name.endswith(".baiduyun.uploading.cfg"):
            continue
        if "__pycache__" in p.parts:
            continue
        rows.append({"relative_path": p.relative_to(ROOT).as_posix(),
                     "sha256": sha(p), "bytes": p.stat().st_size})
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args(argv)
    rows = collect()
    if args.verify:
        if not DEST.exists():
            print(f"missing manifest: {DEST}")
            return 2
        with DEST.open(encoding="utf-8-sig", newline="") as fh:
            old = {r["relative_path"]: r["sha256"] for r in csv.DictReader(fh)}
        new = {r["relative_path"]: r["sha256"] for r in rows}
        missing = sorted(set(old) - set(new))
        changed = sorted(k for k in set(old) & set(new) if old[k] != new[k])
        unlisted = sorted(set(new) - set(old))
        print(f"rows={len(old)} missing={len(missing)} changed={len(changed)} "
              f"unlisted={len(unlisted)}")
        for key in missing[:20]:
            print("  MISSING", key)
        for key in changed[:20]:
            print("  CHANGED", key)
        for key in unlisted[:20]:
            print("  UNLISTED", key)
        return 0 if not (missing or changed or unlisted) else 1
    DEST.parent.mkdir(parents=True, exist_ok=True)
    with DEST.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["relative_path", "sha256", "bytes"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {DEST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
