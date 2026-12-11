#!/usr/bin/env python
"""Build the Phase 26 new-file SHA-256 manifest.

Covers Phase 26 scripts, tests, reports, the master summary, the defect audit
and every static file inside the Phase 26 bundle.  Runtime artefacts (``runs/``,
``jobs/``, ``qc/``, caches) are deliberately excluded: they do not exist yet and
must never be frozen into a "baseline" list.
"""
from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "00_项目管理/Phase26_新增文件SHA256.csv"
BUNDLE = "00_项目管理/Phase26_HPC_submission_bundle"
EXCLUDE_PREFIXES = ("runs/", "jobs/", "qc/", "__pycache__/", "scripts/__pycache__/")
EXCLUDE_NAMES = {"SHA256SUMS.csv", "target_build_fingerprint.json",
                 "promotion_log.jsonl", "submitted.jsonl",
                 "registered_jobs.jsonl", "preflight.json"}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect() -> list:
    files = []
    for path in sorted((ROOT / "07_科研代码/scripts").glob("phase26_*")):
        if path.is_file():
            files.append(path)
    for path in sorted((ROOT / "07_科研代码/tests").glob("test_phase26_*.py")):
        if path.is_file():
            files.append(path)
    fixtures = ROOT / "07_科研代码/tests/phase26_fixtures.py"
    if fixtures.exists():
        files.append(fixtures)
    for name in ("test_phase26_end_to_end.py",):
        path = ROOT / "07_科研代码/tests" / name
        if path.exists():
            files.append(path)
    docs = [
        "00_项目管理/Phase26_基线与Phase25缺陷审计.md",
        "00_项目管理/Phase26_code_defect_audit.json",
        "00_项目管理/Phase26_HPC端到端集成报告.md",
        "00_项目管理/Phase26_bundle_verification.json",
        "00_项目管理/Phase26_target_build_fingerprint.json",
        "00_项目管理/Phase26_force250_run_QC报告.md",
        "00_项目管理/Phase26_DFT_cutoff受力比较报告.md",
        "00_项目管理/Phase26_Neutral_UPA优化器筛选与续算报告.md",
        "00_项目管理/Phase26_计算推进与门控矩阵.md",
        "00_项目管理/Phase26_新增文件SHA256.csv",
        "00_项目管理/Phase26_bundle_rebuild账本_2026-12-11.csv",
        "03_UPA分子研究/Phase26_UPA_Neutral_DFT优化报告.md",
        "03_UPA分子研究/Phase26_UPA_C16_improper_QM参考报告.md",
        "03_UPA分子研究/Phase26_UPA_C17方法学状态报告.md",
        "04_MOF_MCOF/Phase26_QM_master_run_summary.csv",
        "04_MOF_MCOF/Phase26_QM_master_run_summary.json",
        "99_执行报告/Phase26_执行报告.md",
    ]
    for relpath in docs:
        path = ROOT / relpath
        if path.exists() and path != OUT:
            files.append(path)
    bundle = ROOT / BUNDLE
    if bundle.exists():
        for path in sorted(bundle.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(bundle).as_posix()
            if rel.startswith(EXCLUDE_PREFIXES) or rel in EXCLUDE_NAMES:
                continue
            files.append(path)
    unique = sorted({path.resolve() for path in files})
    return unique


def main(argv=None) -> int:
    rows = []
    for path in collect():
        try:
            rel = path.relative_to(ROOT).as_posix()
        except ValueError:
            rel = path.as_posix()
        rows.append({"relative_path": rel, "sha256": sha(path),
                     "bytes": path.stat().st_size})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["relative_path", "sha256", "bytes"])
        writer.writeheader()
        writer.writerows(rows)
    total = sum(row["bytes"] for row in rows)
    print(f"Phase26 new files: {len(rows)} files, {total} bytes -> "
          f"{OUT.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
