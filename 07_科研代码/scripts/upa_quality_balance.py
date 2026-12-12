#!/usr/bin/env python3
"""CLI for UPA calibration import and full-process quality mass balance."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "07_科研代码" / "src"
sys.path.insert(0, str(SRC))

from mof_ibd.quality_balance import (  # noqa: E402
    QualityBalanceError,
    analyze_quality_balance,
    write_analysis,
    write_blank_templates,
    write_run_scope,
)

DATA_CLASSES = ("SYNTHETIC_TEST_ONLY", "LEGACY_CSV_ANALYSIS", "REAL_EXPERIMENT_DATA")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="计算UPA全过程质量平衡、直接固相提取EE/DL与批内/批间统计。空白或未测数据不会被填零。"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    template = commands.add_parser("template", help="写出只有表头的三个CSV导入模板")
    template.add_argument(
        "--outdir", type=Path,
        default=ROOT / "08_实验研究设计",
        help="模板输出目录（默认 08_实验研究设计）",
    )
    template.add_argument("--overwrite", action="store_true", help="明确替换同名模板")

    analyze = commands.add_parser("analyze", help="校验真实CSV并计算分析结果")
    analyze.add_argument("--samples", required=True, type=Path, help="样本/批次清单CSV")
    analyze.add_argument("--measurements", required=True, type=Path, help="样本分相测量CSV")
    analyze.add_argument("--calibration", type=Path, help="标准曲线CSV；测量行用峰面积时必需")
    analyze.add_argument("--outdir", required=True, type=Path, help="结果输出目录")
    analyze.add_argument(
        "--closure-window", nargs=2, type=float, metavar=("MIN_PERCENT", "MAX_PERCENT"),
        help="可选的预先规定闭合区间；未设置时只报告回收率，不宣称通过",
    )
    analyze.add_argument(
        "--min-r-squared", type=float,
        help="可选的项目预设标准曲线R²门槛；R²本身只作描述，不自动证明方法合格",
    )
    analyze.add_argument("--overwrite", action="store_true", help="明确替换已有分析输出")
    analyze.add_argument(
        "--data-class", choices=DATA_CLASSES, default="LEGACY_CSV_ANALYSIS",
        help=(
            "声明本次CSV计算的边界。SYNTHETIC_TEST_ONLY=合成夹具；LEGACY_CSV_ANALYSIS=历史CSV再分析；"
            "REAL_EXPERIMENT_DATA=拒绝，真实Stage 1必须走Bundle 1.2导入器"
        ),
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "template":
            paths = write_blank_templates(args.outdir, overwrite=args.overwrite)
            for path in paths:
                print(path.resolve())
            print("空白模板已写出：没有添加样本数据或演示结果。")
            return 0

        closure_min, closure_max = args.closure_window if args.closure_window else (None, None)
        if args.data_class == "REAL_EXPERIMENT_DATA":
            print(
                "拒绝计算：真实 Stage 1 数据不能经 CSV CLI 进入。CSV 无法证明 CoA、t0 feed、"
                "方法验证、原始文件 SHA-256 与独立实验单位；请使用 Bundle 1.2 与 "
                "07_科研代码/scripts/ingest_experiment_bundle.py。",
                file=sys.stderr,
            )
            return 2
        result = analyze_quality_balance(
            args.samples,
            args.measurements,
            args.calibration,
            closure_min=closure_min,
            closure_max=closure_max,
            min_r_squared=args.min_r_squared,
        )
        paths = write_analysis(result, args.outdir, overwrite=args.overwrite)
        scope_path = write_run_scope(
            args.outdir, data_class=args.data_class,
            purpose="CSV arithmetic verification / legacy re-analysis only",
            extra={"row_level_statistics_status": "SEE quality_balance_batch_statistics.csv"},
        )
        print(f"已处理 {len(result.sample_results)} 个样本；所有样本均有清单声明的分相/分析物测量记录。")
        print("输出仅按用户声明的分相与分析物范围计算；未设置的质量平衡闭合窗口标记为 NOT_ASSESSED。")
        print(f"本次计算边界：{args.data_class}；计算核心通过不等于真实实验数据放行。")
        for path in paths + [scope_path]:
            print(path.resolve())
        return 0
    except QualityBalanceError as exc:
        print(f"拒绝计算：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

