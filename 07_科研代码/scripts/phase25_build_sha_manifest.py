#!/usr/bin/env python
"""Write the Phase 25 new-file SHA-256 manifest.

Only files created or updated by Phase 25 are listed.  Historical Phase 14-24
files are read-only and are not rewritten here.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "00_项目管理/Phase25_新增文件SHA256.csv"
PREFIXES = (
    "00_项目管理/Phase25_",
    "03_UPA分子研究/Phase25_",
    "03_UPA分子研究/Phase25_improper_QM/",
    "04_MOF_MCOF/Phase25_",
    "07_科研代码/scripts/phase25_",
    "07_科研代码/tests/test_phase25_",
    "07_科研代码/tests/phase25_",
    "99_执行报告/Phase25_",
)
EXPLICIT = {
    "README.md", "AGENTS.md",
    "00_项目管理/研究资料导航_2026-10-27.md",
}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect() -> list:
    rows = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        relpath = path.relative_to(ROOT).as_posix()
        if relpath.startswith(".tmp/") or relpath.startswith(".git/"):
            continue
        if relpath == "00_项目管理/Phase25_新增文件SHA256.csv":
            continue
        if not (relpath in EXPLICIT or any(relpath.startswith(p) for p in PREFIXES)):
            continue
        rows.append({"relative_path": relpath, "sha256": sha(path),
                     "bytes": path.stat().st_size})
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)
    rows = collect()
    dest = Path(args.out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["relative_path", "sha256", "bytes"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {dest} ({len(rows)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
