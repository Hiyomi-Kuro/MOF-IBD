#!/usr/bin/env python
"""Build (or verify) the Phase 18 SHA-256 manifest.

Collects every Phase 18 artefact under the project tree, excluding ``.tmp``.
``--verify`` recomputes the manifest and fails if a recorded file is missing or
changed, without rewriting the manifest.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "00_项目管理" / "Phase18_新增文件SHA256.csv"

PATTERNS = [
    ("00_项目管理/Phase18_*", "management"),
    ("03_UPA分子研究/Phase18_*", "UPA"),
    ("04_MOF_MCOF/Phase18_*", "MOF"),
    ("05_载药计算/Phase18_*", "loading"),
    ("99_执行报告/Phase18_*", "report"),
    ("07_科研代码/scripts/phase18_*", "code"),
    ("07_科研代码/tests/test_phase18_*.py", "test"),
]
EXTRA = [
    ("README.md", "doc"),
    ("AGENTS.md", "doc"),
    ("00_项目管理/研究资料导航_2026-10-27.md", "doc"),
]

DELIV = ROOT / "99_执行报告" / "交付物清单.csv"
MAIN = [
    ("Phase18 执行报告", "99_执行报告/Phase18_执行报告.md"),
    ("Phase18 基线与遗留问题审计", "00_项目管理/Phase18_基线与遗留问题审计.md"),
    ("Phase18 QM运行时与资源验证", "00_项目管理/Phase18_QM运行时与资源验证报告.md"),
    ("Phase18 门控矩阵", "00_项目管理/Phase18_计算推进与门控矩阵.md"),
    ("Phase18 CP2K运行时探测", "00_项目管理/Phase18_CP2K运行时探测.json"),
    ("Phase18 CP2K输入完整性审计", "04_MOF_MCOF/Phase18_CP2K输入完整性审计.md"),
    ("Phase18 DFT方法学与收敛性", "04_MOF_MCOF/Phase18_DFT方法学与收敛性报告.md"),
    ("Phase18 UPA独立QM", "03_UPA分子研究/Phase18_UPA独立QM与improper验证报告.md"),
    ("Phase18 UPA QM 输入", "03_UPA分子研究/Phase18_UPA_QM/inputs/upa_qm_input_summary.json"),
    ("Phase18 新增文件 SHA", "00_项目管理/Phase18_新增文件SHA256.csv"),
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect():
    rows, seen = [], set()
    for pattern, cat in PATTERNS:
        for p in sorted(ROOT.glob(pattern)):
            files = [p] if p.is_file() else (
                [q for q in p.rglob("*") if q.is_file()] if p.is_dir() else [])
            for q in files:
                if not q.is_file() or q.resolve() == OUT.resolve():
                    continue
                if ".tmp" in q.parts:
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
        rows = [r for r in csv.DictReader(fh) if r.get("relative_path")]
    missing = [r["relative_path"] for r in rows if not (ROOT / r["relative_path"]).exists()]
    changed = [r["relative_path"] for r in rows
               if (ROOT / r["relative_path"]).exists()
               and sha(ROOT / r["relative_path"]) != r["sha256"]]
    print(f"rows={len(rows)} missing={len(missing)} changed={len(changed)}")
    for m in missing[:20]:
        print(f"  MISSING {m}")
    for m in changed[:20]:
        print(f"  CHANGED {m}")
    return 0 if not missing and not changed else 1


def append_deliverables():
    rows = []
    if DELIV.exists():
        with DELIV.open(encoding="utf-8-sig", newline="") as fh:
            rows = [r for r in csv.DictReader(fh) if r.get("相对路径")]
    index = {r.get("相对路径", ""): i for i, r in enumerate(rows)}
    for name, rp in MAIN:
        p = ROOT / rp
        if not p.exists():
            continue
        rec = {"交付物": name, "相对路径": rp, "字节数": str(p.stat().st_size),
               "SHA256": sha(p), "绝对路径": "-"}
        if rp in index:
            rows[index[rp]].update(rec)
        else:
            rows.append(rec)
    DELIV.parent.mkdir(parents=True, exist_ok=True)
    with DELIV.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["交付物", "相对路径", "字节数", "SHA256", "绝对路径"])
        w.writeheader()
        w.writerows(rows)
    print(f"updated {len(MAIN)} deliverable entries in {DELIV.relative_to(ROOT)}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args(argv)
    if args.verify:
        return verify()
    write(collect())
    append_deliverables()
    return 0


if __name__ == "__main__":
    sys.exit(main())
