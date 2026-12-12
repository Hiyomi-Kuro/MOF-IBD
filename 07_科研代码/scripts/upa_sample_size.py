#!/usr/bin/env python3
"""Compute sample-size sensitivity from owner-supplied variance assumptions.

No default CV, effect size, or target precision is provided. Every number must
come from a real pilot or an explicitly approved design assumption; the output is
never a Stage 1 release.

Two designs are exposed and are not interchangeable:

* ``independent-groups`` (Phase 31 legacy): the compared groups are not measured
  in the same process batches/blocks. ``--cv-between`` is required.
* ``randomized-block`` (Phase 32): every block contains every compared group, so
  the shared block effect cancels from the within-block difference. The block
  variance is not used; ``--cv-interaction`` describes any block-by-group
  interaction. More than one material batch is refused.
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
    ERROR_INTERACTION,
    ERROR_PAIRED,
    ERROR_POOLED,
    SampleSizeError,
    sensitivity_table,
    units_for_blocked_effect,
    units_for_blocked_precision,
    units_for_effect,
    units_for_precision,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "按负责人输入的批内/批间或区组内/交互CV、效应量与目标精度计算独立单位样本量；"
            "不提供默认CV或效应量。两种设计不可互换。"
        )
    )
    parser.add_argument(
        "--design", choices=("independent-groups", "randomized-block"),
        default="independent-groups",
        help="independent-groups=两组不在同一区组；randomized-block=每个区组含全部组",
    )
    parser.add_argument("--cv-within", type=float, required=True, help="批内/区组内独立单位CV（分数）")
    parser.add_argument(
        "--cv-between", type=float,
        help="独立组设计的批间CV（随机区组不使用；区组主效应在差值中抵消）",
    )
    parser.add_argument(
        "--cv-interaction", type=float, default=0.0,
        help="随机区组设计的区组×组交互CV（分数）；0 仅表示负责人明确假设无交互",
    )
    parser.add_argument("--n-batches", type=int, default=None, help="独立组设计的独立批次数（默认1）")
    parser.add_argument("--n-blocks", type=int, default=None, help="随机区组设计的区组数（至少2）")
    parser.add_argument("--n-groups", type=int, default=None, help="随机区组设计纳入该对比的组数（至少2）")
    parser.add_argument("--units-per-block", type=int, default=None, help="固定每区组每组独立单位数；省略则求最小")
    parser.add_argument("--n-comparisons", type=int, default=1, help="预先声明的主要对比数（Bonferroni）")
    parser.add_argument(
        "--n-material-batches", type=int, default=1,
        help="材料独立批次数；>1 时本工具拒绝（无材料批次方差分量）",
    )
    parser.add_argument(
        "--error-term", choices=("paired", "pooled", "interaction"), default="paired",
        help="随机区组误差项：paired=区组差值df=B-1；pooled=区组内合并；interaction=交互df",
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--effect", type=float, help="欲检出的组间差异（相对均值的分数）")
    mode.add_argument("--target-half-width", type=float, help="均值/差值的CI目标半宽（相对分数的分数）")
    parser.add_argument("--alpha", type=float, default=None, help="双侧I类错误率（未给则用软件惯例0.05）")
    parser.add_argument("--power", type=float, default=None, help="目标把握度（未给则用软件惯例0.8）")
    parser.add_argument("--effect-grid", type=str, help="逗号分隔的效应量网格，用于敏感性表")
    parser.add_argument("--outdir", type=Path, help="可选输出目录；写入CSV")
    parser.add_argument("--overwrite", action="store_true", help="明确替换同名输出")
    return parser


def _resolve_provenance(args: argparse.Namespace) -> tuple[float, float, str, str]:
    if args.alpha is None:
        alpha, alpha_source = 0.05, "SOFTWARE_DEFAULT_NOT_PROJECT_APPROVED"
    else:
        alpha, alpha_source = args.alpha, "OWNER_SUPPLIED"
    if args.power is None:
        power, power_source = 0.8, "SOFTWARE_DEFAULT_NOT_PROJECT_APPROVED"
    else:
        power, power_source = args.power, "OWNER_SUPPLIED"
    return alpha, power, alpha_source, power_source


def _blocked_error_term(name: str) -> str:
    return {"paired": ERROR_PAIRED, "pooled": ERROR_POOLED, "interaction": ERROR_INTERACTION}[name]


def _run_independent(args: argparse.Namespace, alpha: float, power: float) -> dict:
    if args.cv_between is None:
        raise SampleSizeError(
            "independent-groups 设计必须提供 --cv-between；若不希望估计批间变异，"
            "请确认是否应改用 --design randomized-block"
        )
    unsupported = []
    if args.n_comparisons != 1:
        unsupported.append("--n-comparisons")
    if args.cv_interaction:
        unsupported.append("--cv-interaction")
    if args.error_term != "paired":
        unsupported.append("--error-term")
    if args.units_per_block is not None:
        unsupported.append("--units-per-block")
    if args.n_blocks is not None or args.n_groups is not None:
        unsupported.append("--n-blocks/--n-groups")
    if args.n_material_batches != 1:
        unsupported.append("--n-material-batches")
    if unsupported:
        raise SampleSizeError(
            "independent-groups 模式不支持 " + "、".join(unsupported)
            + "；这些参数只用于 --design randomized-block，不能静默忽略"
        )
    n_batches = args.n_batches if args.n_batches is not None else 1
    if args.target_half_width is not None:
        result = units_for_precision(
            args.cv_within, args.cv_between, args.target_half_width,
            n_batches=n_batches, confidence=1 - alpha,
        )
    else:
        result = units_for_effect(
            args.cv_within, args.cv_between, args.effect,
            n_batches=n_batches, alpha=alpha, power=power,
        )
    result["design_note"] = (
        "INDEPENDENT_GROUPS: groups are not measured in the same blocks; "
        "for a shared randomized block design use --design randomized-block"
    )
    return result


def _run_blocked(args: argparse.Namespace, alpha: float, power: float) -> dict:
    if args.n_blocks is None or args.n_groups is None:
        raise SampleSizeError("randomized-block 设计必须提供 --n-blocks 和 --n-groups")
    if args.n_batches is not None:
        raise SampleSizeError(
            "randomized-block 设计不接受 --n-batches；区组数用 --n-blocks，"
            "材料独立批次数用 --n-material-batches"
        )
    if args.cv_between not in (None, 0.0):
        raise SampleSizeError(
            "randomized-block 设计不使用 --cv-between：区组主效应在组间差值中抵消。"
            "若存在区组×组交互，请用 --cv-interaction"
        )
    common = dict(
        units_per_block=args.units_per_block,
        cv_interaction=args.cv_interaction,
        n_comparisons=args.n_comparisons,
        error_term=_blocked_error_term(args.error_term),
        n_material_batches=args.n_material_batches,
    )
    if args.target_half_width is not None:
        result = units_for_blocked_precision(
            args.cv_within, args.target_half_width, args.n_blocks, args.n_groups,
            confidence=1 - alpha, **common,
        )
    else:
        result = units_for_blocked_effect(
            args.cv_within, args.effect, args.n_blocks, args.n_groups,
            alpha=alpha, power=power, **common,
        )
    result["design_note"] = (
        "RANDOMIZED_BLOCK: within-block contrast; block main effect cancels; "
        "material-batch variance is not modeled"
    )
    return result


def _blocked_sensitivity(args: argparse.Namespace, alpha: float, power: float) -> list[dict]:
    effects = [float(item) for item in args.effect_grid.split(",") if item.strip()]
    rows: list[dict] = []
    for effect in effects:
        try:
            result = units_for_blocked_effect(
                args.cv_within, effect, args.n_blocks, args.n_groups,
                units_per_block=None,
                cv_interaction=args.cv_interaction,
                alpha=alpha, power=power,
                n_comparisons=args.n_comparisons,
                error_term=_blocked_error_term(args.error_term),
                n_material_batches=args.n_material_batches,
            )
            rows.append({
                "effect_fraction": effect,
                "units_per_block_per_group": result["units_per_block_per_group"],
                "total_independent_units_per_group": result["total_independent_units_per_group"],
                "df": result["df"],
                "status": result["status"],
                "status_exact": result.get("status_exact"),
                "exact_power_at_target": result.get("exact_power_at_target"),
                "power_target_certified": result.get("power_target_certified"),
            })
        except SampleSizeError as exc:
            rows.append({
                "effect_fraction": effect, "units_per_block_per_group": None,
                "total_independent_units_per_group": None, "df": None,
                "status": f"REFUSED: {exc}",
            })
    return rows


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        alpha, power, alpha_source, power_source = _resolve_provenance(args)
        if args.design == "independent-groups":
            result = _run_independent(args, alpha, power)
        else:
            result = _run_blocked(args, alpha, power)

        n_key = (
            "n_units_per_batch" if args.design == "independent-groups"
            and args.target_half_width is not None
            else "n_units_per_group_per_batch" if args.design == "independent-groups"
            else "units_per_block_per_group"
        )
        print(f"独立单位样本量：{result.get(n_key)}；状态 {result['status']}")
        result["input_source"] = "OWNER_SUPPLIED_ASSUMPTIONS; NOT_A_PILOT_ESTIMATE_UNLESS_DOCUMENTED"
        result["design_release"] = "PENDING_DESIGN_APPROVAL"
        result["statistical_audit"] = "PHASE32_BLOCK_DESIGN_AND_SAMPLE_SIZE_AUDIT"
        result["alpha"] = alpha
        result["alpha_source"] = alpha_source
        if args.target_half_width is None:
            result["power"] = power
            result["power_source"] = power_source
        else:
            result["power"] = None
            result["power_source"] = "NOT_APPLICABLE_FOR_PRECISION"
            result["power_status"] = "NOT_APPLICABLE_FOR_PRECISION"
        for key in ("design_type", "model", "block_effect", "technical_replicates",
                    "material_batch_scope", "multiple_comparison", "design_note",
                    "power_method", "exact_power_at_target", "power_target_certified",
                    "status_exact", "assumption_violation"):
            if key in result:
                print(f"{key}: {result[key]}")
        if result.get("power_target_certified") is False:
            print(
                "警告：近似功效状态为 MET 时，精确非中心 t 检验仍未达到目标；"
                "不得据此冻结 n，须增加单位/区组或由统计负责人用精确方法确认。"
            )

        table = []
        if args.effect_grid:
            if args.design == "independent-groups":
                effects = [float(item) for item in args.effect_grid.split(",") if item.strip()]
                table = sensitivity_table(
                    args.cv_within, args.cv_between, effects,
                    n_batches=args.n_batches if args.n_batches is not None else 1,
                    alpha=alpha, power=power,
                )
            else:
                table = _blocked_sensitivity(args, alpha, power)
            for row in table:
                print(
                    f"effect={row['effect_fraction']}: "
                    f"n={row.get('units_per_block_per_group', row.get('n_units_per_group_per_batch'))} "
                    f"({row['status']})"
                )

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
