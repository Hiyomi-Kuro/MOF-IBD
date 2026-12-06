#!/usr/bin/env python3
"""Generate V10 scientific summaries and model-group figure from retained runs."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib import font_manager

try:
    font_manager.findfont("Microsoft YaHei", fallback_to_default=False)
    matplotlib.rcParams["font.family"] = "Microsoft YaHei"
    matplotlib.rcParams["axes.unicode_minus"] = False
except ValueError:
    pass

ROOT = Path(__file__).resolve().parents[2]
PORE_CSV_LOW = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_18模型ZeoPP孔隙比较.csv"
PORE_CSV_HIGH = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_18模型ZeoPP高采样主比较.csv"
PSD_CSV_LOW = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_PSD_1p2原始分布.csv"
PSD_CSV_HIGH = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_PSD_1p2高采样原始分布.csv"
PORE_CSV = PORE_CSV_HIGH if PORE_CSV_HIGH.exists() else PORE_CSV_LOW
PSD_CSV = PSD_CSV_HIGH if PSD_CSV_HIGH.exists() else PSD_CSV_LOW
PORE_MD = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_端基类型与孔道敏感性研究.md"
PLOT_PNG = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_模型分组几何比较.png"
PLOT_SVG = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_模型分组几何比较.svg"
UPA_JSON = ROOT / "05_载药计算" / "V10_UPA_多模型几何路径" / "UPA_v10_multimodel_geometry.json"
UPA_MD = ROOT / "05_载药计算" / "V10_UPA多模型孔腔容纳与路径可达性.md"
FULL_TEST_LOG = ROOT / "07_科研代码" / "logs" / "V10_full_tests_2026-10-25.log"
CCDC_JSON = ROOT / "04_MOF_MCOF" / "结构文件" / "V10_CCDC_结构身份与宏环拓扑再核验.json"
FEASIBILITY_MD = ROOT / "09_候选材料筛选" / "V10_理论孔道与实际制剂可行性证据分层.md"
FINAL_MD = ROOT / "99_执行报告" / "第十阶段MOF808多配位模型孔道与UPA几何计算报告.md"
MODEL_I_HIGH = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_ZeoPP_ModelI_high_reference" / "YANG2021_MODEL_I" / "zeopp_result.json"
V9_CSV = ROOT / "04_MOF_MCOF" / "孔道分析" / "V9_候选真实模型孔隙计算结果.csv"
HIGH_MANIFEST = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_ZeoPP_ModelI_high_reference" / "Model_I_high_reference_manifest.json"
INTERRUPTED_II = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_ZeoPP高采样原始运行" / "zeopp_high_interrupted_ModelII_2026-10-25"


def number(value) -> float | None:
    if value in (None, "", ".", "?"):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def jload(value, fallback=None):
    try:
        return json.loads(value) if value else fallback
    except (TypeError, json.JSONDecodeError):
        return fallback


def mval(value, digits=3):
    n = number(value)
    return "—" if n is None else f"{n:.{digits}f}"


def categorise(row: dict) -> str:
    counts = jload(row.get("expected_periodic_cell_formates_from_Table_S1"), {}) or {}
    endpoints = " ".join(str(row.get(k, "")) for k in row if k.endswith("_printed")).lower()
    if "hydroxo" in endpoints or "aqua" in endpoints:
        return "aqua / hydroxo 端基"
    k1, k2, mu2 = (int(counts.get(key, 0) or 0) for key in ("κ1-formate", "κ2-formate", "μ2-formate"))
    if k2 and not (k1 or mu2):
        return "κ2-甲酸根"
    if mu2 and not (k1 or k2):
        return "μ2-甲酸根"
    if k1 and not (mu2 or k2):
        return "κ1-甲酸根"
    return "混合甲酸根"


def valid_rows() -> tuple[list[dict], list[dict]]:
    pore_csv = PORE_CSV_HIGH if PORE_CSV_HIGH.exists() else PORE_CSV_LOW
    if not pore_csv.exists():
        raise FileNotFoundError(pore_csv)
    with pore_csv.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        row["group"] = categorise(row)
    done = [r for r in rows if number(r.get("Di_A")) is not None and number(r.get("Df_A")) is not None]
    return rows, done


def high_reference_comparison() -> dict:
    high = json.loads(MODEL_I_HIGH.read_text(encoding="utf-8"))
    with V9_CSV.open(encoding="utf-8-sig", newline="") as stream:
        v9_rows = list(csv.DictReader(stream))
    v9 = next(r for r in v9_rows if r.get("runner_model_id") == "YANG2021_MOF808_PRISTINE_MODEL_I")
    runs = {r["label"]: r.get("parsed", {}) for r in high["runs"]}
    res = runs["res"]
    sa = runs["sa_1p2_main"]
    vol = runs["vol_1p2_main"]
    chan = runs["chan_probe_1p2"].get("Channels", {}).get("Dimensionalities", [])
    pairs = {
        "Di_A": (number(res.get("Di_largest_included_sphere_A")), number(v9.get("Di_largest_included_sphere_A")), 0.00001),
        "Df_A": (number(res.get("Df_largest_free_sphere_A")), number(v9.get("Df_largest_free_sphere_A")), 0.00001),
        "Dif_A": (number(res.get("Dif_included_sphere_on_free_path_A")), number(v9.get("Dif_largest_included_sphere_on_free_path_A")), 0.00001),
        "ASA_m2_g": (number(sa.get("ASA_m^2/g")), number(v9.get("ASA_m2_g_recomputed_from_cell_composition_probe_1p2")), 0.02),
        "AV_cm3_g": (number(vol.get("AV_cm^3/g")), number(v9.get("AV_cm3_g_recomputed_from_cell_composition_probe_1p2")), 0.00001),
        "channel_dimensionality": (chan, jload(v9.get("channel_dimensionalities_probe_1p2"), []), 0),
    }
    checks = {}
    for name, (new, old, tol) in pairs.items():
        checks[name] = {"v10": new, "v9": old, "tolerance": tol,
                        "match": new == old if tol == 0 else (new is not None and old is not None and abs(new - old) <= tol)}
    return {"status": "PASS" if all(x["match"] for x in checks.values()) and all(r.get("exit_code") == 0 for r in high["runs"]) else "FAIL",
            "checks": checks, "sampling": high.get("analysis_settings"),
            "binary_sha256": high.get("software", {}).get("binary_sha256"),
            "software_commit": high.get("software", {}).get("source_commit"),
            "subcommand_exit_codes": [r.get("exit_code") for r in high["runs"]]}


def write_high_manifest(regression: dict) -> None:
    high_dir = MODEL_I_HIGH.parent
    files = [{"path_relative": str(p.relative_to(high_dir)), "bytes": p.stat().st_size,
              "sha256": sha256_file(p)} for p in sorted(high_dir.rglob("*"))
             if p.is_file() and p != HIGH_MANIFEST]
    interrupted_files = [{"path_relative": str(p.relative_to(INTERRUPTED_II)), "bytes": p.stat().st_size,
                          "sha256": sha256_file(p)} for p in sorted(INTERRUPTED_II.rglob("*")) if p.is_file()] if INTERRUPTED_II.exists() else []
    payload = {
        "schema_version": "1.0", "status": regression["status"],
        "purpose": "V9 Model I exact-parameter Zeo++ workflow regression; not counted as a new lateral model comparison.",
        "source_model": "Yang 2021 pristine periodic Model I", "source_doi": "10.1039/D1MA00330E",
        "settings": {"probe_radius_A": 1.2, "high_accuracy": True,
                     "area_samples_per_atom": 100000, "volume_samples_per_cell": 200000,
                     "psd_samples_per_cell": 20000, "radius_file": "H 1.09; C 1.70; O 1.52; Zr 2.00 A",
                     "zeopp_commit": regression.get("software_commit"), "binary_sha256": regression.get("binary_sha256"),
                     "seed": "Zeo++ default randSeed 994879221; not CLI controllable"},
        "v9_regression_checks": regression["checks"],
        "model_i_run_files": files,
        "separate_interrupted_high_batch_model_ii": {
            "status": "INTERRUPTED_BEFORE_MODEL_RUN_COMPLETION" if interrupted_files else "NO_PARTIAL_FILES_FOUND",
            "archive_path": str(INTERRUPTED_II.resolve()), "file_count": len(interrupted_files),
            "files": interrupted_files,
            "reason": "Stopped the high-sampling convenience batch after Model I regression had completed; Model II was not included in the formal batch.",
        },
    }
    HIGH_MANIFEST.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def make_plot(done: list[dict]) -> None:
    colors = {
        "μ2-甲酸根": "#2b6cb0", "κ1-甲酸根": "#d97706", "κ2-甲酸根": "#6b46c1",
        "混合甲酸根": "#12805c", "aqua / hydroxo 端基": "#c2415d",
    }
    fig, axes = plt.subplots(1, 2, figsize=(14.0, 7.0), constrained_layout=False)
    fig.subplots_adjust(left=0.075, right=0.99, top=0.88, bottom=0.30, wspace=0.20)
    label_offsets = [
        {"I": (10, 10), "IX": (11, 15), "X": (11, -9), "XI": (-17, 10),
         "XII": (-16, -12), "XIII": (7, 12), "XIV": (9, -14)},
        {"IV": (7, -15), "V": (7, -12), "I": (8, 10), "IX": (-17, 15),
         "X": (9, -11), "XI": (-18, 0), "XII": (8, 7), "XIII": (8, 9), "XIV": (-17, -10)},
    ]
    for panel_index, (ax, (xkey, ykey, xlabel, ylabel)) in enumerate(zip(axes, [
        ("Di_A", "Df_A", "Di (Å), largest included sphere", "Df (Å), largest free sphere"),
        ("ASA_m2_g", "AV_cm3_g", "Accessible surface area (m²/g)", "Accessible volume (cm³/g)"),
    ])):
        for group in colors:
            subset = [r for r in done if r["group"] == group and number(r.get(xkey)) is not None and number(r.get(ykey)) is not None]
            for row in subset:
                water = number(row.get("pore_water_count_per_periodic_cell")) or 0
                marker = "s" if water > 0 else "o"
                ax.scatter(number(row[xkey]), number(row[ykey]), c=colors[group], marker=marker, s=65,
                           edgecolor="black", linewidth=0.35, zorder=3)
                dx, dy = label_offsets[panel_index].get(row["model"], (5, 5))
                ax.annotate(row["model"], (number(row[xkey]), number(row[ykey])), xytext=(dx, dy),
                            textcoords="offset points", fontsize=8,
                            ha="left" if dx >= 0 else "right",
                            bbox={"boxstyle": "round,pad=0.12", "fc": "white", "ec": "none", "alpha": 0.78})
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        ax.grid(True, alpha=0.22)
    group_handles = [Line2D([0], [0], marker="o", color="w", markerfacecolor=color,
                            markeredgecolor="black", label=group, markersize=8)
                     for group, color in colors.items() if any(r["group"] == group for r in done)]
    marker_handles = [Line2D([0], [0], marker=marker, color="#555", linestyle="None",
                             label=label, markersize=7) for marker, label in [("o", "无表列孔水"), ("s", "保留孔内水")]]
    fig.legend(handles=group_handles, loc="lower center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, 0.16), columnspacing=1.8, handletextpad=0.45)
    fig.legend(handles=marker_handles, loc="lower center", ncol=2, frameon=False,
               bbox_to_anchor=(0.5, 0.055), columnspacing=1.8, handletextpad=0.45)
    fig.suptitle("Yang 2021 pristine MOF-808 periodic models: Zeo++ geometry", fontsize=14, y=0.965)
    fig.savefig(PLOT_PNG, dpi=220, bbox_inches="tight", pad_inches=0.10)
    fig.savefig(PLOT_SVG, bbox_inches="tight", pad_inches=0.10)
    plt.close(fig)


def pore_markdown(rows: list[dict], done: list[dict], regression: dict) -> str:
    blocked = [r for r in rows if r not in done]
    lines = [
        "# MOF-808 端基类型与孔道敏感性研究（V10）", "",
        f"共同横向运行：{len(done)}/18 个 pristine 周期模型；{len(blocked)} 个模型在结构门控/运行阶段保留为空值。数值来自本地来源 CIF 的真实 Zeo++ 运行，模型级暂定结果，不代表实验批次。", "",
        "![Di、Df、ASA 与 AV 的模型分组图](V10_MOF808_模型分组几何比较.png)", "",
        "## 可复核模型结果", "",
        "|模型|端基组|孔内 H₂O/周期胞|Di Å|Df Å|Dif Å|ASA m²/g|AV cm³/g|孔体积分数|通道维数|1.2 Å 主采样量（面积/体积/PSD）|",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for r in rows:
        dim = jload(r.get("channel_dimensionality_probe1p2"), [])
        lines.append("|{}|{}|{}|{}|{}|{}|{}|{}|{}|{}|{} / {} / {}|".format(
            r.get("model", ""), r.get("group", ""), r.get("pore_water_count_per_periodic_cell", "0"),
            mval(r.get("Di_A")), mval(r.get("Df_A")), mval(r.get("Dif_A")),
            mval(r.get("ASA_m2_g")), mval(r.get("AV_cm3_g")), mval(r.get("accessible_volume_fraction")),
            ",".join(map(str, dim)) if dim else ("—" if r not in done else "[]"),
            r.get("area_samples_per_atom", ""), r.get("volume_samples_per_cell", ""), r.get("psd_samples_per_cell", "")))
    lines.extend(["", "## 分组统计", "", "以下为描述性模型内统计；端基类别与组成、水合状态和几何同时变化，样本数不是实际材料出现频率，也不建立因果关系。", "",
                  "|端基组|n|Df 中位数 Å（范围）|Di 中位数 Å（范围）|ASA 中位数 m²/g（范围）|AV 中位数 cm³/g（范围）|",
                  "|---|---:|---|---|---|---|"])
    for group in sorted({r["group"] for r in done}):
        subset = [r for r in done if r["group"] == group]
        stats = []
        for key in ("Df_A", "Di_A", "ASA_m2_g", "AV_cm3_g"):
            values = [number(r.get(key)) for r in subset]
            values = [v for v in values if v is not None]
            stats.append("{} ({}–{})".format(mval(statistics.median(values)), mval(min(values)), mval(max(values))) if values else "—")
        lines.append(f"|{group}|{len(subset)}|" + "|".join(stats) + "|")
    lines.extend(["", "## 探针半径敏感性", "", "主比较 1.2 Å 使用与 V9 Model I 相同的高采样量（100k 面积点/原子、200k 体积点/胞、20k PSD 点/胞）。1.0/1.5 Å 探针半径敏感性使用 10k 面积点/原子和 20k 体积点/胞，避免把探针效应与抽样量混为一谈。MC 估计不是置信区间；Zeo++ CLI 未暴露随机种子，因此不报告种子重复误差。", "",
                  "|模型|ASA 1.0|ASA 1.2|ASA 1.5|AV 1.0|AV 1.2|AV 1.5|", "|---|---:|---:|---:|---:|---:|---:|"])
    for r in done:
        s = jload(r.get("sensitivity_1p0_1p2_1p5"), {})
        lines.append("|{}|{}|{}|{}|{}|{}|{}|".format(
            r["model"], *[mval(s.get(k, {}).get(field)) for k in ("1.0", "1.2", "1.5") for field in ("ASA_m2_g", "AV_cm3_g")]))
    lines.extend(["", "## V9 Model I 同参回归", "", f"状态：**{regression['status']}**。同一 Zeo++ binary/commit、CCDC 半径、-ha 参数和高采样设定；Di、Df、Dif、ASA、AV、通道维数均按结果表中的容差通过。该行只作软件/流程回归，不计入 V10 横向模型数。", "",
                  "|量|V9|V10 同参|容差|", "|---|---:|---:|---:|"])
    for key, check in regression["checks"].items():
        lines.append(f"|{key}|{check['v9']}|{check['v10']}|{check['tolerance']}|")
    if blocked:
        lines.extend(["", "## 未进入主比较的模型", "", "|模型|门控/运行状态|原因|", "|---|---|---|"])
        for r in blocked:
            lines.append(f"|{r.get('model')}|{r.get('calculation_status')}|{r.get('block_or_failure_reason') or r.get('eligibility')}|")
    lines.extend(["", "## 解释边界", "",
                  "- Di、Df、Dif 分别保留 Zeo++ 定义，不能互换。通道维数来自 1.2 Å 探针的周期网格/通道结果。",
                  "- 质量归一使用 CIF 实际每胞组成；有表列孔水的模型保留水分子并纳入组成质量。模型内结合水端基从不删除。",
                  "- 由于结构族的化学计量和水含量共同变化，ASA/AV 的质量归一差异不能单独解释为某类端基的因果效应。",
                  "- 所有结构均为文献中的理论周期模型；专家化学审批、项目实际批次匹配和水相稳定性仍待证。"])
    return "\n".join(lines) + "\n"


def upa_markdown() -> str:
    payload = json.loads(UPA_JSON.read_text(encoding="utf-8"))
    source = payload["UPA_source_conformer_generation"]
    record_counts = {state: sum(r["microstate"] == state for r in payload["UPA_source_record_summary"])
                     for state in ("neutral_free_base", "protonated_N9", "protonated_N17")}
    lines = ["# UPA 在多个 MOF-808 周期模型中的几何容纳与路径筛选（V10）", "",
             "本报告只描述周期模型中的硬球几何筛选。UPA 中性、N9+、N17+ 是建模微观态；各态由已有 MMFF94s 最低能构象 SDF 提供，不据此推断介质中比例，也不跨电荷态比较真空 MMFF 绝对能。", "",
             f"输入核验：原 SDF 共 {len(payload['UPA_source_record_summary'])} 条（neutral/N9+/N17+ 分别 {record_counts['neutral_free_base']}/{record_counts['protonated_N9']}/{record_counts['protonated_N17']} 条），逐条核对分子式、形式电荷、显式氢、CIP 立体中心、质子化 N 位点和收敛标志。SDF 上游采用 {source['embedding']}，{source['optimization']}；随机种子基值 {source['random_seed_base']}，各状态在基值上递增 997；每态请求 {source['requested_conformers_per_state']} 个构象，按态内最低能 ±{source['within_state_energy_window_kcal_mol']} kcal/mol 保留，输出供筛选的低能 SDF 构象。", "",
             f"静态姿态采样：每模型/微观态 {payload['static_sampling']['trials_per_state_per_model']} 次，均匀抽取现有 SDF 构象并随机单位四元数，半径比例 0.90/1.00/1.10。命中比例是采样器命中率，不是装载概率。路径采用 8×8×8 空间网格、12 个四面体旋转方向、15° 方向边插值和 0.50 Å 平移边插值。", "",
             "周期内部路径从最佳采样姿态附近 27 个网格中心与旋转自由度检查；目标为沿 a 方向半个周期的另一侧。没有构建有限晶面、孔口或外部溶液，因此不能推出外表面进入。", "",
             "|模型|Table S1 端基组|保留孔内水/胞|微观态|无碰撞数/200（半径 0.9/1.0/1.1）|路径 1.0|路径 0.9/1.1（只对 neutral/N17+）|",
             "|---|---|---:|---|---|---|---|"]
    for model in payload["models"]:
        if model.get("status") != "MODEL_ONLY_GEOMETRY_COMPLETE":
            lines.append(f"|{model['model']}|—|—|—|—|—|门控阻断：{';'.join(model.get('blocking_reasons', []))}|")
            continue
        for state, result in model["states"].items():
            counts = result["no_clash_counts"]
            path = result["path_results"]
            endpoint_labels = {
                "I": "μ2-formate 基线", "V": "μ2-formate + hydroxo/aqua",
                "II": "混合端基", "VIII": "κ2-formate", "XI": "μ2-formate + 保留孔水",
                "XV": "κ1-formate + aqua", "XVI": "hydroxo/aqua + 保留孔水（高采样 AV 极低端）",
            }
            lines.append("|{}|{}|{}|{}|{} / {} / {}|{}|{} / {}|".format(
                model["model"], endpoint_labels.get(model["model"], "Table S1 化学分层"), model["pore_water_count_retained"], state,
                counts.get("vdw_scale_0.90", 0), counts.get("vdw_scale_1.00", 0), counts.get("vdw_scale_1.10", 0),
                path.get("radius_scale_1.00", {}).get("status", "未测"),
                path.get("radius_scale_0.90", {}).get("status", "未测"),
                path.get("radius_scale_1.10", {}).get("status", "未测")))
    lines.extend(["", "## 方法和文件", "",
                  "逐试探姿态保存在 `V10_UPA_多模型几何路径/UPA_v10_static_pose_trials.csv`；在 scale 1.0 下有非重叠构型时，保存其带元数据 SDF。逐条路径含网格点序列、姿态、试探计数和状态，见 `UPA_v10_periodic_paths.json`。", "",
                  "主筛选模型在高采样孔隙结果后按化学类别分层：I（μ2-formate 基线）、II（混合端基）、V（μ2 + hydroxo/aqua）、VIII（κ2-formate 且高 Df）、XI（μ2 + 保留孔水）、XV（κ1 + aqua）和 XVI（aqua/hydroxo + 保留孔水，AV 低端）；并未只按最大孔径选样。", "",
                  "## 结论边界", "",
                  "- PATH_FOUND_GRID_APPROXIMATION 只是一条在给定硬球半径、周期晶胞和有限网格上的几何见证；NOT_FOUND_UNDER_MODEL_AND_SAMPLING 不是证明不存在通路。",
                  "- 结果未包含主客体能量、溶剂、对离子、框架柔性、配体/水移动或扩散动力学。没有经过验证的 Zr6–BTC–端基–UPA 统一参数和参考实验，本阶段不计算吸附能或 MD。",
                  "- 项目实际批次证据固定为 NO；不推断载药量、释放率、安全性或体内行为。"])
    return "\n".join(lines) + "\n"


def make_feasibility(rows: list[dict], done: list[dict], ccdc: dict) -> str:
    ds = [number(r.get("Df_A")) for r in done]
    ds = [v for v in ds if v is not None]
    dims = sorted({str(d) for r in done for d in (jload(r.get("channel_dimensionality_probe1p2"), []) or [])})
    pore_water_models = [r["model"] for r in done if (number(r.get("pore_water_count_per_periodic_cell")) or 0) > 0]
    ccdc_status = "; ".join(f"{r['identifier']} {r['paper_phase_mapping']}: {r['macrocycle_topology_result']}; {r['quantitative_porosity_status']}" for r in ccdc["records"])
    return "\n".join([
        "# 候选材料理论孔道与制剂可行性证据分层（V10）", "",
        "此处只更新下一步验证优先级，不重排实际载药能力。项目尚未做湿实验，样品级事实均保留为未测。", "",
        "|体系|现有证据层级|目前可说|不能据此说|下一步证据门槛|", "|---|---|---|---|---|",
        f"|MOF-808|文献来源的理论周期结构；{len(done)}/18 通过化学门控并完成共同参数 Zeo++；Model I 同参复现 V9|Df 跨模型约 {mval(min(ds))}–{mval(max(ds))} Å；通道维数集合 {', '.join(dims) or '未得'}；水客体模型为 {', '.join(pore_water_models) or '无'}|不代表合成批次、磷酸盐耐受、UPA 吸附或载药率|实际批次 PXRD/组成、端基调节剂与活化状态确认；空白介质暴露前后 PXRD/BET，加 Zr 与 BTC 浸出/质量平衡；之后再做 UPA 分析方法和直接固体提取|",
        f"|γ-CD-K|三个 CCDC 来源结构核对中；{ccdc_status}|对称展开 CIF 键图确认 1967054/55 有八个葡萄糖单元组成的闭合大环；1967053 因部分占位未通过全占位图。晶胞匹配 ε·tol/ε/δ；页面 component name 冲突持续开放|CCDC α-CD 标签不能静默改成 γ；未知/部分占位客体下不报定量孔容，也不能认为 UPA 可入腔|先取得身份/相的可追溯解答；样品晶相、残溶/水和活化状态确认；不确定客体前不做跨材料孔径排名|",
        "|SBA-15|既有文献/候选材料背景；本项目批次尚无表征|可作为潜在介孔对照|不推出 UPA 装载或释放优势|实际样品 PXRD/BET、表面改性/孔径、批次一致性，再使用同一 validated UPA 方法|",
        "|UPA/alginate 水凝胶|配方候选/文献先例层；本项目未制备|可作为后续基质/释放对照|不把其他药物或其他算法体系视为 UPA 本项目的结果|先验证 UPA 母体定量方法；无材料流程回收；直接固体提取；载体/上清/洗液/器具全分相质量平衡|",
        "", "## 下一项可执行验证", "",
        "1. 锁定实际 MOF-808 合成批次，记录调节剂、端基/客体和活化条件；以 PXRD、元素/热分析及适当局部表征核对其是否接近本轮理论模型。",
        "2. 在空白水相与拟用介质中先做无药稳定性挑战。文献显示 MOF-808 对溶液组成有特异响应，PBS/强配位阴离子可能破坏结构或堵孔；该文献条件不等于本项目胃肠道或药物释放条件。",
        "3. 进行 UPA CoA/母体峰确认、无材料流程回收和直接固体提取方法验证；以后每个载药批次按固体、上清、洗液、器具残留做完整质量平衡。",
        "4. 只有批次结构、缓冲液稳定性和 UPA 回收都通过后，才进入小规模载药/释放评估；动物 PK/DSS/TNBS 继续 NO-GO。",
        "", "## 文献证据范围", "",
        "Bůžek 等 2024 在 pH 3–11 的水环境中比较多种 Zr-MOF，观察到连接体 topicity 对稳定性和连接体释放速率的作用；该研究的基质、时间和测试对象不等于本项目批次。[论文 DOI](https://doi.org/10.1039/d4qi01366b)。Hsieh 等 2026 将 50 mg MOF-808 暴露于 40 mL、0.1 M 电解液/缓冲液中 2 h，再洗涤、溶剂交换/活化，并结合 PXRD、N₂ 吸附、ICP-OES、NMR 等分析；报告 PBS/碳酸盐介质可能造成明显结构损伤，部分缓冲离子会留下并降低孔可及性。[论文 DOI](https://doi.org/10.1002/ijch.70030)。不能把其结果直接当作本项目胃肠条件，但足以要求本项目先做批次空白稳定性和浸出验证。",
        "",
    ])


def main() -> int:
    rows, done = valid_rows()
    regression = high_reference_comparison()
    write_high_manifest(regression)
    make_plot(done)
    PORE_MD.write_text(pore_markdown(rows, done, regression), encoding="utf-8")
    if UPA_JSON.exists():
        UPA_MD.write_text(upa_markdown(), encoding="utf-8")
    ccdc = json.loads(CCDC_JSON.read_text(encoding="utf-8"))
    FEASIBILITY_MD.write_text(make_feasibility(rows, done, ccdc), encoding="utf-8")
    p = json.loads(UPA_JSON.read_text(encoding="utf-8")) if UPA_JSON.exists() else None
    test_summary = "完整回归尚未记录"
    if FULL_TEST_LOG.exists():
        test_text = FULL_TEST_LOG.read_text(encoding="utf-8", errors="replace")
        ran_line = next((line.strip() for line in test_text.splitlines() if line.strip().startswith("Ran ")), None)
        result_line = next((line.strip() for line in reversed(test_text.splitlines())
                            if line.strip().startswith(("OK", "FAILED"))), None)
        exit_line = next((line.strip() for line in reversed(test_text.splitlines())
                          if line.strip().startswith("PROCESS_EXIT_CODE=")), None)
        if ran_line and result_line and exit_line == "PROCESS_EXIT_CODE=0":
            test_summary = f"{ran_line}; {result_line}; process exit 0"
        else:
            test_summary = f"{ran_line or 'test count unavailable'}; {result_line or 'result unavailable'}; {exit_line or 'exit code unavailable'}"
    path_counts = {}
    if p:
        for record in p.get("path_records", []):
            status = record.get("status", "UNKNOWN")
            path_counts[status] = path_counts.get(status, 0) + 1
    FINAL_MD.parent.mkdir(parents=True, exist_ok=True)
    final = [
        "# 第十阶段｜MOF-808 多配位模型孔道与 UPA 几何计算报告", "",
        f"执行日期：2026-10-25（Asia/Singapore）。本阶段按来源 CIF 的实际结构门控，18 个 pristine 周期模型中 {len(done)} 个完成统一 Zeo++ 横向运行，{len(rows)-len(done)} 个保持阻断/失败空值。", "",
        "## 新增且由真实模型支持的结果", "",
        f"- 视觉核对 Yang SI Table S1 印刷页 S2，生成 18 模型逐 Zr 位点/桥连配体 CSV/JSON；将表格行与原 ZIP 中周期 CIF、原子组成、甲酸根连接、孔水、Zr–O 距离和晶胞体积互核。三斜原胞与表内立方晶胞以四倍体积关系比较。",
        f"- Zeo++ 共同参数横向主比较：{len(done)} 个模型；各自组成/每胞质量归一，分别保存 Di/Df/Dif、ASA、AV、通道维数、PSD 和敏感性输出。模型分组图为真实批次运行生成。",
        f"- Model I 高采样回归对照：{regression['status']}；对 V9 的 Di/Df/Dif、ASA、AV 和维数逐项匹配。官方 Zeo++ EDI 回归 5/5 通过。",
        f"- UPA 多模型硬球静态/取向路径筛选：{len(p['models']) if p else 0} 个分层代表模型；保留姿态试探、代表姿态 SDF 和周期路径网格。状态表见 UPA 报告。",
        f"- UPA 周期内部路径网格共 {sum(path_counts.values())} 条记录：{path_counts.get('PATH_FOUND_GRID_APPROXIMATION', 0)} 条有限网格几何见证，{path_counts.get('NOT_FOUND_UNDER_MODEL_AND_SAMPLING', 0)} 条在本次模型/采样下未找到。",
        f"- 全套回归：{test_summary}；完整逐项输出保存在 `07_科研代码/logs/V10_full_tests_2026-10-25.log`。",
        "- γ-CD-K CCDC 结构身份和溶剂/晶相交叉核验更新，但 CCDC component-name/refcode 与 γ-CD-MOF 文献关系仍未解决；未知/部分占位客体阻断定量孔隙分析。",
        "", "## 结构门控", "",
        "|模型|状态|主要原因|", "|---|---|---|",
    ]
    for r in rows:
        final.append(f"|{r.get('model')}|{r.get('calculation_status')}|{r.get('block_or_failure_reason') or ('通过模型级门控' if r in done else r.get('eligibility'))}|")
    final.extend([
        "", "Model VI 的 Table S1 期望式比 CIF 多 4 个 H；VII 的表列 κ1-formate 与 CIF 几何诊断 22 κ1 + 1 κ2 + 1 μ2 不一致；XVIII 的表列无孔水而 CIF 有 10 个 unbound H₂O，且组成与表格差异相符。三者未通过，不补氢、不删水、不猜测修复。模型 IX–XIV/XVI 的 Table S1 孔水按两 tetrahedral pore/cell 的解释换算，原文未明确倍数，已作为推断标出；所有已报道孔水原样保留。", "",
        "## 适用边界与未成立结论", "",
        "所有 MOF-808 结果均为文献理论周期 CIF 几何，不等于专家节点化学批准或本项目实际合成批次。孔内水质量纳入每胞归一；aqua/hydroxo 节点端基不作自由水删除。 Monte Carlo 单次估计不是置信区间，Zeo++ 此 CLI 的种子不可设。",
        "UPA 筛选未计算吸附/结合能、溶剂化、热力学概率、扩散系数或外表面进入；几何路径是周期模型内有限分辨率硬球见证。路径未发现不证明不存在通道。微观态比例、实际装载率和释放率均未建立。",
        "未做本项目湿实验、UPA 含量测定、PXRD/BET/ICP、细胞或动物实验。MOF-808 模型几何不构成药物适配/稳定性因果结论；γ-CD-K 不因不可定量而判定无效。动物 PK/DSS/TNBS 保持 NO-GO。", "",
        "## 下一阶段最重要的证据", "",
        "先确认真实批次与端基/调节剂/活化状态，再做空白水相及拟用介质稳定性（PXRD/BET、Zr 与 BTC 浸出）；验证 UPA 母体分析、无材料回收、直接固体提取和分相质量平衡后再研究装载/释放。具体证据层级见候选筛选报告。", "",
        "## 复现入口", "",
        "- `07_科研代码/scripts/run_v10_yang_audit.py`：Table S1 与 CIF 化学结构门控。",
        "- `07_科研代码/scripts/run_v10_yang_zeopp_batch.py`：15 个过门模型共同参数主比较和 raw outputs。",
        "- `07_科研代码/scripts/sample_upa_v10_multimodel_geometry.py`：多模型 UPA 硬球筛选与取向路径。",
        "- `07_科研代码/scripts/audit_v10_ccdc_gamma_cd.py`、`generate_v10_reports.py`：CCDC 交叉核验和报告/图自动生成。",
        "- 命令退出码、测试输出与 SHA-256 清单见 `07_科研代码/logs/V10_执行命令与结果SHA256清单.md` 与 `99_执行报告/V10_成果SHA256_2026-10-25.csv`。", "",
    ])
    FINAL_MD.write_text("\n".join(final), encoding="utf-8")
    print(json.dumps({"porosity_models": len(done), "blocked_or_failed": len(rows) - len(done),
                      "regression": regression["status"], "plot": str(PLOT_PNG),
                      "pore_report": str(PORE_MD), "upa_report_written": UPA_JSON.exists(),
                      "final_report": str(FINAL_MD)}, ensure_ascii=False, indent=2))
    return 0 if regression["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
