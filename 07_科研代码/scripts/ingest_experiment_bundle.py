#!/usr/bin/env python3
"""Validate a real UPA instrument-data JSON bundle and run the existing audit core."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGES = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path.insert(0, str(PACKAGES))
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))

from mof_ibd.experiment_bundle import ExperimentBundleError, ingest_experiment_bundle  # noqa: E402
from mof_ibd.experiment_bundle import write_bundle_hash_index  # noqa: E402
from mof_ibd.quality_balance import QualityBalanceError  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="拒绝缺失/串样/QC失败数据；仅对有来源链接的真实UPA记录计算质量平衡。")
    ap.add_argument("--bundle", required=True, type=Path, help="version 1.0 JSON bundle")
    ap.add_argument("--outdir", required=True, type=Path, help="全新输出目录；不得覆盖")
    args = ap.parse_args(argv)
    command = [sys.executable, str(Path(__file__).resolve()), *(sys.argv[1:] if argv is None else argv)]
    started = datetime.now(timezone.utc)
    input_sha = hashlib.sha256(args.bundle.read_bytes()).hexdigest() if args.bundle.is_file() else "MISSING"
    exit_code = 0
    error = ""
    report: dict | None = None
    try:
        report = ingest_experiment_bundle(args.bundle, args.outdir)
        print(json.dumps(report, ensure_ascii=False, indent=2))
    except (ExperimentBundleError, QualityBalanceError, OSError, ValueError) as exc:
        exit_code = 2
        error = f"{type(exc).__name__}: {exc}"
        print(f"拒绝导入：{error}", file=sys.stderr)
    record = {
        "command": command, "started_utc": started.isoformat(),
        "finished_utc": datetime.now(timezone.utc).isoformat(), "exit_code": exit_code,
        "bundle_path": str(args.bundle.resolve()), "bundle_sha256": input_sha,
        "outdir": str(args.outdir.resolve()), "error": error,
    }
    try:
        schema_version = json.loads(args.bundle.read_text(encoding="utf-8-sig")).get("schema_version") if args.bundle.is_file() else None
    except (OSError, json.JSONDecodeError):
        schema_version = None
    log_name = "v8_experiment_ingest.jsonl" if str(schema_version) == "1.1" else "v7_experiment_ingest.jsonl"
    log = ROOT / "07_科研代码" / "logs" / log_name
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    if report and args.outdir.is_dir():
        (args.outdir / "execution.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        write_bundle_hash_index(args.outdir)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
