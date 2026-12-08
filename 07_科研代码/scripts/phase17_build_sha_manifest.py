#!/usr/bin/env python
"""Build the Phase 17 SHA-256 manifest and append the main deliverables."""
from __future__ import annotations

import csv
import hashlib
import os
from pathlib import Path

from phase17_io import write_csv_retry

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "00_项目管理" / "Phase17_新增文件SHA256.csv"
DELIV = ROOT / "99_执行报告" / "交付物清单.csv"

PATTERNS = [
    ("00_项目管理/Phase17_*", "management"),
    ("03_UPA分子研究/Phase17_*", "UPA"),
    ("04_MOF_MCOF/Phase17_*", "MOF"),
    ("05_载药计算/Phase17_*", "loading"),
    ("99_执行报告/Phase17_*", "report"),
    ("07_科研代码/scripts/phase17_*", "code"),
    ("07_科研代码/tests/test_phase17_evidence.py", "test"),
]

EXTRA = [
    ("README.md", "doc"),
    ("AGENTS.md", "doc"),
    ("00_项目管理/研究资料导航_2026-10-27.md", "doc"),
]

MAIN = [
    ("Phase17 执行报告", "99_执行报告/Phase17_T1结构确证与UPA局部QM相互作用执行报告.md"),
    ("Phase17 基线与差异审计", "00_项目管理/Phase17_基线与差异审计.md"),
    ("Phase17 门控矩阵", "00_项目管理/Phase17_计算推进与门控矩阵.md"),
    ("Phase17 HPC 规划", "00_项目管理/Phase17_HPC执行与资源规划.md"),
    ("Phase17 T1 联合几何复核", "04_MOF_MCOF/Phase17_T1联合几何复核报告.md"),
    ("Phase17 T1 review packet", "04_MOF_MCOF/Phase17_T1_review_packet/README.md"),
    ("Phase17 DFT 报告", "04_MOF_MCOF/Phase17_DFT方法学与收敛性报告.md"),
    ("Phase17 DFT 审计", "04_MOF_MCOF/Phase17_DFT/README.md"),
    ("Phase17 UPA QM 报告", "03_UPA分子研究/Phase17_UPA_QM构象与improper验证报告.md"),
    ("Phase17 UPA 电荷报告", "03_UPA分子研究/Phase17_UPA电荷精度与替代电荷方案报告.md"),
    ("Phase17 UPA QM 作业包", "03_UPA分子研究/Phase17_UPA_QM/README.md"),
    ("Phase17 UPA-Zr6 局部 QM", "05_载药计算/Phase17_UPA_Zr6局部QM相互作用报告.md"),
    ("Phase17 姿态集说明", "05_载药计算/Phase17_UPA_Zr6_chemical_pose_set/pose_set_summary.json"),
    ("Phase17 UPA-MOF 交叉项", "05_载药计算/Phase17_UPA_MOF交叉项参考验证报告.md"),
    ("Phase17 新增文件 SHA", "00_项目管理/Phase17_新增文件SHA256.csv"),
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def collect():
    rows, seen = [], set()
    for pattern, cat in PATTERNS:
        for p in sorted(ROOT.glob(pattern)):
            candidates = [p] if p.is_file() else ([q for q in p.rglob("*") if q.is_file()]
                                                  if p.is_dir() else [])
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
    return sorted(rows, key=lambda r: (r["category"], r["relative_path"]))


def append_deliverables():
    rows = []
    if DELIV.exists():
        with DELIV.open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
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
    write_csv_retry(DELIV, rows,
                    fieldnames=["交付物", "相对路径", "字节数", "SHA256", "绝对路径"])


def main():
    rows = collect()
    write_csv_retry(OUT, rows, fieldnames=["category", "relative_path", "bytes", "sha256"])
    append_deliverables()
    print(f"wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
