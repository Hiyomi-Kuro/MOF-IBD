#!/usr/bin/env python
"""Build (or verify) the Phase 19 SHA-256 manifest.

Covers every Phase 19 artefact under the project tree, excluding ``.tmp``.
``--verify`` recomputes and compares without rewriting the manifest, and also
checks that no Phase 19 file is silently missing from the manifest.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "00_项目管理" / "Phase19_新增文件SHA256.csv"

PATTERNS = [
    ("00_项目管理/Phase19_*", "management"),
    ("03_UPA分子研究/Phase19_*", "UPA"),
    ("04_MOF_MCOF/Phase19_*", "MOF"),
    ("05_载药计算/Phase19_*", "loading"),
    ("99_执行报告/Phase19_*", "report"),
    ("07_科研代码/scripts/phase19_*", "code"),
    ("07_科研代码/tests/test_phase19_*.py", "test"),
]
EXTRA = [
    ("README.md", "doc"),
    ("AGENTS.md", "doc"),
    ("00_项目管理/研究资料导航_2026-10-27.md", "doc"),
]
SKIP_SUFFIX = (".pyc",)


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect():
    rows, seen = [], set()
    for pattern, cat in PATTERNS:
        for p in sorted(ROOT.glob(pattern)):
            files = [p] if p.is_file() else (
                [q for q in p.rglob("*") if q.is_file()] if p.is_dir() else [])
            for q in files:
                if not q.is_file() or q.resolve() == OUT.resolve():
                    continue
                if ".tmp" in q.parts or q.suffix in SKIP_SUFFIX:
                    continue
                rp = str(q.relative_to(ROOT)).replace("\\", "/")
                if rp in seen:
                    continue
                seen.add(rp)
                rows.append({"category": cat, "relative_path": rp,
                             "bytes": q.stat().st_size, "sha256": sha(q)})
    for rp, cat in EXTRA:
        p = ROOT / rp
        if p.exists() and rp not in seen:
            seen.add(rp)
            rows.append({"category": cat, "relative_path": rp,
                         "bytes": p.stat().st_size, "sha256": sha(p)})
    return sorted(rows, key=lambda r: (r["category"], r["relative_path"]))


def write(rows):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["category", "relative_path", "bytes", "sha256"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {OUT.relative_to(ROOT)}")


def verify():
    if not OUT.exists():
        print(f"manifest missing: {OUT}", file=sys.stderr)
        return 2
    with OUT.open(encoding="utf-8-sig", newline="") as fh:
        listed = [r for r in csv.DictReader(fh) if r.get("relative_path")]
    missing = [r["relative_path"] for r in listed
               if not (ROOT / r["relative_path"]).exists()]
    changed = [r["relative_path"] for r in listed
               if (ROOT / r["relative_path"]).exists()
               and sha(ROOT / r["relative_path"]) != r["sha256"]]
    current = {r["relative_path"] for r in collect()}
    unlisted = sorted(current - {r["relative_path"] for r in listed})
    print(f"rows={len(listed)} missing={len(missing)} changed={len(changed)} "
          f"unlisted={len(unlisted)}")
    for m in missing[:20]:
        print(f"  MISSING {m}")
    for m in changed[:20]:
        print(f"  CHANGED {m}")
    for m in unlisted[:20]:
        print(f"  UNLISTED {m}")
    return 0 if not missing and not changed and not unlisted else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args(argv)
    if args.verify:
        return verify()
    write(collect())
    return 0


if __name__ == "__main__":
    sys.exit(main())
