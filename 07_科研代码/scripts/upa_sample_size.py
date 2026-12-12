#!/usr/bin/env python3
"""Compute sample-size sensitivity from owner-supplied variance assumptions.

No default CV, effect size, or target precision is provided. Every number must
come from a real pilot or an explicitly approved design assumption; the output is
never a Stage 1 release.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "07_科研代码" / "src"
sys.path.insert(0, str(SRC))

from mof_ibd.sample_size import (  # noqa: E402
    SampleSizeError,
    sensitivity_table,
    units_for_effect,
    units_for_precision,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="按负责人输入的批内/批间CV、效应量与目标精度计算独立单位样本量；不提供默认值。"
    )
    parser.add_argument("--cv-within", type=float, required=True, help="批内独立单位CV（分数，不是百分数）")
    parser.add_argument("--cv-between", type=float, required=True, help="批间CV（分数，不是百分数）")
    parser.add_argument("--n-batches", type=int, default=1, help="批次数（默认1；批间变异只有在>=2时才有信息）")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--effect", type=float, help="欲检出的组间差异（相对均值的分数）")
    mode.add_argument("--target-half-width", type=float, help="均值95%CI目标半宽（相对均值的分数）")
    parser.add_argument("--alpha", type=float, default=0.05, help="双侧I类错误率（默认0.05）")
    parser.add_argument("--power", type=float, default=0.8, help="目标把握度（默认0.8）")
    parser.add_argument("--effect-grid", type=str, help="逗号分隔的效应量网格，用于敏感性表")
    parser.add_argument("--outdir", type=Path, help="可选输出目录；写入CSV")
    parser.add_argument("--overwrite", action="store_true", help="明确替换同名输出")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.target_half_width is not None:
            result = units_for_precision(
                args.cv_within, args.cv_between, args.target_half_width,
                n_batches=args.n_batches, confidence=1 - args.alpha,
            )
            print(f"独立单位样本量（每批）：{result['n_units_per_batch']}；状态 {result['status']}")
        else:
            result = units_for_effect(
                args.cv_within, args.cv_between, args.effect,
                n_batches=args.n_batches, alpha=args.alpha, power=args.power,
            )
            print(f"独立单位样本量（每批每组）：{result['n_units_per_group_per_batch']}；状态 {result['status']}")
        result["input_source"] = "OWNER_SUPPLIED_ASSUMPTIONS; NOT_A_PILOT_ESTIMATE_UNLESS_DOCUMENTED"
        result["design_release"] = "PENDING_DESIGN_APPROVAL"
        for key in ("model", "technical_replicates"):
            print(f"{key}: {result.get(key)}")

        table = []
        if args.effect_grid:
            effects = [float(item) for item in args.effect_grid.split(",") if item.strip()]
            table = sensitivity_table(
                args.cv_within, args.cv_between, effects,
                n_batches=args.n_batches, alpha=args.alpha, power=args.power,
            )
            for row in table:
                print(f"effect={row['effect_fraction']}: n={row['n_units_per_group_per_batch']} ({row['status']})")

        if args.outdir:
            args.outdir.mkdir(parents=True, exist_ok=True)
            for name, rows in (
                ("sample_size_result.csv", [{**result}]),
                ("sample_size_sensitivity.csv", table),
            ):
                path = args.outdir / name
                if path.exists() and not args.overwrite:
                    raise SampleSizeError(f"output exists; refusing to overwrite: {path}")
                if not rows:
                    continue
                with path.open("w", encoding="utf-8-sig", newline="") as handle:
                    writer = csv.DictWriter(handle, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
                    writer.writeheader()
                    writer.writerows(rows)
                print(path.resolve())
        return 0
    except SampleSizeError as exc:
        print(f"拒绝计算：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
