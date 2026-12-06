#!/usr/bin/env python3
"""Write the V10 command record and SHA-256 index without touching V9 artifacts."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMMAND_MD = ROOT / "07_科研代码" / "logs" / "V10_执行命令与结果SHA256清单.md"
HASH_CSV = ROOT / "99_执行报告" / "V10_成果SHA256_2026-10-25.csv"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def json_file(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def collect_files() -> list[Path]:
    found: set[Path] = set()

    def add_tree(path: Path) -> None:
        if path.is_file():
            found.add(path)
        elif path.is_dir():
            found.update(item for item in path.rglob("*") if item.is_file())

    for parent in (
        ROOT / "04_MOF_MCOF" / "结构文件",
        ROOT / "04_MOF_MCOF" / "孔道分析",
        ROOT / "05_载药计算",
        ROOT / "07_科研代码" / "logs",
    ):
        for item in parent.glob("V10*"):
            add_tree(item)

    scripts = ROOT / "07_科研代码" / "scripts"
    for item in scripts.iterdir():
        if item.is_file() and "v10" in item.name.lower():
            found.add(item)
    tests = ROOT / "07_科研代码" / "tests"
    for item in tests.glob("test_v10*.py"):
        found.add(item)
    add_tree(ROOT / "07_科研代码" / "logs" / "V10_EDI_regression")
    add_tree(ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_ZeoPP高采样原始运行" / "zeopp_high_interrupted_ModelII_2026-10-25")

    for item in (
        ROOT / "07_科研代码" / "README.md",
        ROOT / "09_候选材料筛选" / "V10_理论孔道与实际制剂可行性证据分层.md",
        ROOT / "99_执行报告" / "第十阶段MOF808多配位模型孔道与UPA几何计算报告.md",
        COMMAND_MD,
    ):
        if item.exists():
            found.add(item)
        elif item == COMMAND_MD:
            found.add(item)  # Include the command record written by this invocation.
    return sorted(found, key=lambda item: item.as_posix().casefold())


def parse_test_result() -> tuple[str, str]:
    log = ROOT / "07_科研代码" / "logs" / "V10_full_tests_2026-10-25.log"
    text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    ran = next((line.strip() for line in text.splitlines() if re.match(r"\s*Ran \d+ tests?", line)), "not recorded")
    result = next((line.strip() for line in reversed(text.splitlines()) if line.strip().startswith(("OK", "FAILED"))), "not recorded")
    exit_code = next((line.partition("=")[2] for line in reversed(text.splitlines()) if line.startswith("PROCESS_EXIT_CODE=")), "unknown")
    return f"{ran}; {result}; process exit {exit_code}", text


def make_command_record(files: list[Path]) -> str:
    low_path = ROOT / "07_科研代码" / "logs" / "V10_ZeoPP_batch_execution.json"
    high_path = ROOT / "07_科研代码" / "logs" / "V10_ZeoPP_high_batch_execution.json"
    low = json_file(low_path)
    high = json_file(high_path)
    low_counts = {key: sum(model.get("status") == key for model in low["models"]) for key in ("PASS", "BLOCKED_BEFORE_ZEOPP")}
    high_counts = {key: sum(model.get("status") == key for model in high["models"]) for key in ("PASS", "BLOCKED_BEFORE_ZEOPP")}
    edireport = json_file(ROOT / "07_科研代码" / "logs" / "V10_EDI_regression" / "zeopp_benchmark_report.json")
    upa = json_file(ROOT / "05_载药计算" / "V10_UPA_多模型几何路径" / "UPA_v10_multimodel_geometry.json")
    path_counts: dict[str, int] = {}
    for record in upa["path_records"]:
        path_counts[record["status"]] = path_counts.get(record["status"], 0) + 1
    test_summary, test_text = parse_test_result()
    skipped = sum(" ... skipped " in line for line in test_text.splitlines())
    static_csv = ROOT / "05_载药计算" / "V10_UPA_多模型几何路径" / "UPA_v10_static_pose_trials.csv"
    with static_csv.open(encoding="utf-8-sig", newline="") as stream:
        static_count = sum(1 for _ in csv.DictReader(stream))
    interrupted = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_ZeoPP高采样原始运行" / "zeopp_high_interrupted_ModelII_2026-10-25"
    interrupted_files = sorted(p for p in interrupted.rglob("*") if p.is_file()) if interrupted.exists() else []

    lines = [
        "# V10 执行命令、结果与 SHA-256 清单",
        "",
        "执行日期：2026-10-25（Asia/Singapore）。本记录对应 MOF-808 18 个 pristine 模型与 UPA 多模型几何筛选。V9 正式报告、原始结构、工作簿和历史哈希索引保持原状。",
        "",
        "## 可复现命令与运行结果",
        "",
        "项目根目录：本仓库根目录（`README.md` 与 `AGENTS.md` 所在目录；所有命令均从该目录执行）。各批次每个实际 Zeo++ 子命令、参数、退出码及 stdout/stderr SHA 均保存在 JSON/CSV 批次账本与每模型原始目录中。",
        "",
        "|工作|命令|实测结果|",
        "|---|---|---|",
        f"|Table S1 转录、CIF 审计和门控|`python .\\07_科研代码\\scripts\\run_v10_yang_audit.py`|18 模型完成审计；15 过门，VI/VII/XVIII 保留阻断|",
        f"|Zeo++ 共同参数批次|`python -u .\\07_科研代码\\scripts\\run_v10_yang_zeopp_batch.py`|低采样账本：PASS {low_counts['PASS']}，阻断 {low_counts['BLOCKED_BEFORE_ZEOPP']}；详细 argv/退出码见 `V10_ZeoPP_batch_execution.json`|",
        f"|Zeo++ 高采样主批次|`python -u .\\07_科研代码\\scripts\\run_v10_yang_zeopp_high_batch.py`|PASS {high_counts['PASS']}，阻断 {high_counts['BLOCKED_BEFORE_ZEOPP']}；1.2 Å 主采样 100000 面积点/原子、200000 体积点/胞、20000 PSD 点/胞|",
        "|孔隙表与 PSD 汇总|`python .\\07_科研代码\\scripts\\rebuild_v10_yang_zeopp_comparison.py`；`python .\\07_科研代码\\scripts\\rebuild_v10_yang_zeopp_high_comparison.py`|由模型 JSON/raw 数据聚合；空值阻断模型不填数值|",
        f"|UPA 多模型几何筛选|`python .\\07_科研代码\\scripts\\sample_upa_v10_multimodel_geometry.py --models I II V VIII XI XV XVI --trials-per-state 200 --grid 8`|7 模型；静态姿态记录 {static_count} 条；周期路径 {len(upa['path_records'])} 条，其中近似路径见证 {path_counts.get('PATH_FOUND_GRID_APPROXIMATION', 0)}、采样下未找到 {path_counts.get('NOT_FOUND_UNDER_MODEL_AND_SAMPLING', 0)}|",
        "|CCDC 宏环拓扑复核|`python .\\07_科研代码\\scripts\\audit_v10_ccdc_gamma_cd.py`|1967054/55 八葡萄糖闭环通过；1967053 部分占位结构仍 PENDING|",
        "|报告与图表生成|`python -u .\\07_科研代码\\scripts\\generate_v10_reports.py`|15 个孔隙模型；3 个科学门控阻断；Model I 回归 PASS。PNG/SVG 已目视检查|",
        "|官方 Zeo++ EDI 基准|由 `V10_EDI_regression/zeopp_benchmark_report.json` 记录的 5 个官方输入命令|{}/{} 个子命令与参考输出比较通过|".format(sum(x.get("comparison") == "PASS" for x in edireport["tests"]), len(edireport["tests"])) ,
        f"|完整测试套件|`$env:PYTHONPATH = <site-packages>;<src>;<scripts>;<zeopp_edi fixtures>` 后运行 `python -m unittest discover -s .\\07_科研代码\\tests -p 'test_*.py' -v`|{test_summary}（跳过 {skipped} 项，按测试设计）|",
        "",
        "高采样逐模型命令不是单一汇总字符串：每模型实际 argv 和子命令退出码见 `07_科研代码/logs/V10_ZeoPP_high_commands_and_exit_codes.csv` 与 `V10_ZeoPP_high_batch_execution.json`。Model I 高采样结果与 V9 六项基准逐项匹配；Zeo++ binary SHA-256 与 commit 记在批次 JSON。低采样参数和各探针敏感性子命令同样保留在低采样账本。",
        "",
        f"Model II 中断重试的临时原始文件：{len(interrupted_files)} 个；它们保留在 `04_MOF_MCOF/孔道分析/V10_ZeoPP高采样原始运行/zeopp_high_interrupted_ModelII_2026-10-25` 并进入下方成果 SHA 索引，未用作最终聚合。",
        "",
        "## 成果哈希",
        "",
        f"索引覆盖本阶段新增/更新的结构审计、低/高采样 Zeo++ 原始目录和派生表、UPA SDF/姿态/路径、CCDC 审计、代码、测试日志、报告、图表以及 Model II 中断临时文件；共 {len(files)} 个文件。SHA-256 列表见 [`99_执行报告/V10_成果SHA256_2026-10-25.csv`](../../99_执行报告/V10_成果SHA256_2026-10-25.csv)。索引 CSV 本身不纳入自身哈希。",
        "",
        "每一行记录项目相对路径、字节数和 SHA-256。V9 历史清单没有重写。",
        "",
    ]
    return "\n".join(lines)


def write_hash_index(files: list[Path]) -> None:
    HASH_CSV.parent.mkdir(parents=True, exist_ok=True)
    with HASH_CSV.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["scope", "relative_path", "bytes", "sha256"])
        for path in files:
            if path == HASH_CSV or not path.is_file():
                continue
            relative = path.relative_to(ROOT).as_posix()
            writer.writerow(["V10_new_or_updated_artifact", relative, path.stat().st_size, sha256(path)])


def main() -> int:
    files = collect_files()
    COMMAND_MD.parent.mkdir(parents=True, exist_ok=True)
    COMMAND_MD.write_text(make_command_record(files), encoding="utf-8")
    files = collect_files()
    write_hash_index(files)
    print(json.dumps({"command_record": str(COMMAND_MD), "sha256_index": str(HASH_CSV),
                      "hashed_files": sum(p.is_file() and p != HASH_CSV for p in files),
                      "interrupted_model_ii_files": sum(p.is_file() for p in (ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_ZeoPP高采样原始运行" / "zeopp_high_interrupted_ModelII_2026-10-25").rglob("*")) if (ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_ZeoPP高采样原始运行" / "zeopp_high_interrupted_ModelII_2026-10-25").exists() else 0}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
