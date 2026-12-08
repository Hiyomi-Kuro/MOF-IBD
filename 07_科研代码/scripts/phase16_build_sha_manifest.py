#!/usr/bin/env python
"""Build the Phase 16 SHA-256 manifest and append the main deliverables.

The manifest is a new snapshot; it does not rewrite any historical V6-V10 or
Phase 15 SHA file.
"""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "00_项目管理" / "Phase16_新增文件SHA256.csv"
DELIV = ROOT / "99_执行报告" / "交付物清单.csv"

PATTERNS = [
    ("00_项目管理/Phase16_*", "management"),
    ("03_UPA分子研究/Phase16_*", "UPA"),
    ("04_MOF_MCOF/Phase16_*", "MOF"),
    ("05_载药计算/Phase16_*", "loading"),
    ("99_执行报告/Phase16_*", "report"),
    ("07_科研代码/scripts/phase16_*", "code"),
    ("07_科研代码/tests/test_phase16_evidence.py", "test"),
]

EXTRA = [
    ("README.md", "doc"),
    ("AGENTS.md", "doc"),
    ("00_项目管理/研究资料导航_2026-10-27.md", "doc"),
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def collect():
    rows = []
    seen = set()
    for pattern, cat in PATTERNS:
        for p in sorted(ROOT.glob(pattern)):
            candidates = [p] if p.is_file() else ([q for q in p.rglob("*") if q.is_file()] if p.is_dir() else [])
            for q in candidates:
                if q.is_file() and q.resolve() != OUT.resolve():
                    rp = str(q.relative_to(ROOT)).replace("\\", "/")
                    if rp not in seen:
                        seen.add(rp)
                        rows.append({"category": cat, "relative_path": rp,
                                     "bytes": q.stat().st_size, "sha256": sha(q)})
    for rp, cat in EXTRA:
        p = ROOT / rp
        if p.exists() and rp not in seen:
            seen.add(rp)
            rows.append({"category": cat, "relative_path": rp,
                         "bytes": p.stat().st_size, "sha256": sha(p)})
    rows.sort(key=lambda r: (r["category"], r["relative_path"]))
    return rows


def append_deliverables():
    main = [
        ("Phase16 执行报告", "99_执行报告/Phase16_Zr6节点确证与UPA宿主客体相互作用执行报告.md"),
        ("Phase16 基线与差异审计", "00_项目管理/Phase16_基线与差异审计.md"),
        ("Phase16 门控矩阵", "00_项目管理/Phase16_计算推进与门控矩阵.md"),
        ("Phase16 HPC 规划", "00_项目管理/Phase16_HPC资源规划与作业模板.md"),
        ("Phase16 UPA 参数复核", "03_UPA分子研究/Phase16_UPA_GAFF2参数质量复核报告.md"),
        ("Phase16 T1 审计", "04_MOF_MCOF/Phase16_T1节点结构与封端模型审计报告.md"),
        ("Phase16 T1 review packet", "04_MOF_MCOF/Phase16_T1_review_packet/README.md"),
        ("Phase16 DFT 报告", "04_MOF_MCOF/Phase16_DFT方法学与收敛性报告.md"),
        ("Phase16 DFT 模板", "04_MOF_MCOF/Phase16_DFT/README.md"),
        ("Phase16 UPA-Zr6 局部 QM", "05_载药计算/Phase16_UPA_Zr6局部QM相互作用报告.md"),
        ("Phase16 UPA-MOF 交叉参数", "05_载药计算/Phase16_UPA_MOF交叉参数验证报告.md"),
        ("Phase16 新增文件 SHA", "00_项目管理/Phase16_新增文件SHA256.csv"),
    ]
    rows = []
    if DELIV.exists():
        with DELIV.open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    index = {r.get("相对路径", ""): i for i, r in enumerate(rows)}
    for name, rp in main:
        p = ROOT / rp
        if not p.exists():
            continue
        rec = {"交付物": name, "相对路径": rp, "字节数": str(p.stat().st_size),
               "SHA256": sha(p), "绝对路径": "-"}
        if rp in index:
            rows[index[rp]].update(rec)
        else:
            rows.append(rec)
    tmp = DELIV.with_name(DELIV.name + ".new")
    with tmp.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["交付物", "相对路径", "字节数", "SHA256", "绝对路径"])
        w.writeheader()
        w.writerows(rows)
    import os
    os.replace(tmp, DELIV)


def main():
    rows = collect()
    with OUT.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["category", "relative_path", "bytes", "sha256"])
        w.writeheader()
        w.writerows(rows)
    append_deliverables()
    print(f"wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
