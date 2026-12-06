#!/usr/bin/env python3
"""Write the Phase 11 SHA-256 manifest for formal outputs."""
from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGETS = [
    "README.md",
    "00_项目管理/研究资料导航_2026-10-27.md",
    "01_科研文献/候选载荷证据库",
    "03_UPA分子研究/候选活性小分子库",
    "05_载药计算/多候选载荷筛选",
    "09_候选材料筛选/V11_载荷候选与载体适配证据分层.md",
    "07_科研代码/scripts/fetch_phase11_external_sources.py",
    "07_科研代码/scripts/parse_phase11_labels.py",
    "07_科研代码/scripts/resolve_phase11_trials.py",
    "07_科研代码/scripts/build_phase11_payload_dataset.py",
    "07_科研代码/scripts/sample_payloads_v11_multimodel_geometry.py",
    "07_科研代码/scripts/build_phase11_tables.py",
    "07_科研代码/scripts/build_phase11_manifest.py",
    "99_执行报告/Phase11_候选IBD小分子筛选执行报告.md",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "99_执行报告" / "Phase11_成果SHA256_2026-11-24.csv")
    args = parser.parse_args()
    rows = []
    for target in TARGETS:
        path = ROOT / target
        if path.is_file():
            files = [path]
        elif path.is_dir():
            files = sorted(p for p in path.rglob("*") if p.is_file())
        else:
            continue
        for file_path in files:
            if file_path.name == args.out.name:
                continue
            rows.append({
                "relative_path": file_path.relative_to(ROOT).as_posix(),
                "bytes": file_path.stat().st_size,
                "sha256": sha256(file_path),
                "modified_utc": file_path.stat().st_mtime_ns,
            })
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["relative_path", "bytes", "sha256", "modified_utc"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
