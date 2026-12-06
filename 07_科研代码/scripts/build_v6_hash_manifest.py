#!/usr/bin/env python3
"""Write V6 hashes for deliverables, runtime artifacts, and protected inputs."""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "99_执行报告" / "V6成果与保护源文件SHA256_2026-10-23.csv"

GENERATED = [
    "04_MOF_MCOF/结构文件/第六阶段结构获取与人工下载交接清单.md",
    "04_MOF_MCOF/结构文件/结构获取与计算就绪状态.csv",
    "04_MOF_MCOF/结构文件/V6_结构来源台账_2026-10-23.csv",
    "04_MOF_MCOF/结构文件/V6_结构验证报告_2026-10-23.md",
    "04_MOF_MCOF/结构文件/新获原始文献结构/MOF-5_COD-1516287_model_record.json",
    "04_MOF_MCOF/孔道分析/MOF5_CCDC_radii.rad",
    "04_MOF_MCOF/孔道分析/第六阶段真实晶体孔隙计算结果.csv",
    "04_MOF_MCOF/孔道分析/第六阶段结构与采样复现日志.md",
    "04_MOF_MCOF/孔道分析/V6_MOF5_COD1516287_run01",
    "04_MOF_MCOF/孔道分析/V6_MOF5_UPA_static_pose_geometry_run01",
    "05_载药计算/第六阶段UPA多构象进入性与模型限制.md",
    "07_科研代码/README.md",
    "07_科研代码/端到端UPA质量平衡数据验收说明.md",
    "07_科研代码/第六阶段工作簿导出异常定位与修复.md",
    "07_科研代码/scripts/build_stage5_workbooks_safe.mjs",
    "07_科研代码/scripts/build_v6_hash_manifest.py",
    "07_科研代码/scripts/finalize_v6_structure_registers.py",
    "07_科研代码/scripts/reexport_validated_workbooks.py",
    "07_科研代码/tests/reproduce_artifact_tool_xlsx_exit.mjs",
    "07_科研代码/scripts/run_zeopp_open_framework.py",
    "07_科研代码/scripts/sample_upa_static_poses.py",
    "07_科研代码/scripts/run_v6_synthetic_pipeline.py",
    "07_科研代码/src/mof_ibd/crystal_geometry.py",
    "07_科研代码/src/mof_ibd/quality_balance.py",
    "07_科研代码/src/mof_ibd/serial_sampling.py",
    "07_科研代码/src/mof_ibd/zeopp_normalization.py",
    "07_科研代码/tests/test_phase4_core.py",
    "07_科研代码/tests/test_v6_analysis_hardening.py",
    "07_科研代码/tests/test_zeopp_runtime_integration.py",
    "07_科研代码/tests/test_workbook_reexport.py",
    "07_科研代码/tests/fixtures/v6_synthetic_e2e",
    "07_科研代码/environments/zeopp-lsmo-cygwin",
    "07_科研代码/environments/workbook-export-requirements.txt",
    "07_科研代码/logs/v6_full_tests_2026-10-23.log",
    "07_科研代码/logs/v6_zeopp_edi_regression_2026-10-23.log",
    "07_科研代码/logs/v6_mof5_COD1516287_run01.log",
    "07_科研代码/logs/v6_mof5_COD1516287_run01.status.json",
    "07_科研代码/logs/workbook_export_c1_2026-10-23.log",
    "07_科研代码/logs/workbook_export_c1_tests_2026-10-23.log",
    "08_实验研究设计/最小可判别UPA载药小试执行包.md",
    "09_候选材料筛选/第六阶段证据升级与GO_NO_GO决策.md",
    "99_执行报告/第六阶段可信结构计算与科研工作流修复报告.md",
    "07_科研代码/logs/runs/2026-10-23/stage5_artifact_repro_2026-10-23/safe_build/output",
]

PROTECTED = [
    "04_MOF_MCOF/结构文件/CIF/MOF-808_COD-4121463.cif",
    "04_MOF_MCOF/结构文件/CIF/external_raw/MOF-808_CCDC-1871192_Nature-2019_original.cif",
    "04_MOF_MCOF/结构文件/新获原始文献结构/EHU-30_COD-7123330_original.cif",
    "04_MOF_MCOF/结构文件/新获原始文献结构/ZIF-8_COD-7111973_original.cif",
    "04_MOF_MCOF/结构文件/新获原始文献结构/MOF-5_COD-1516287_280K_original.cif",
    "03_UPA分子研究/高级构象分析/UPA_3_modeled_protomers_conformer_results.csv",
    "03_UPA分子研究/高级构象分析/UPA_3_modeled_protomers_low_energy_MMFF94s.sdf",
    "03_UPA分子研究/高级构象分析/UPA_advanced_conformer_results.json",
    "08_实验研究设计/UPA质量平衡空白工作簿.xlsx",
    "08_实验研究设计/胃肠释放与浸出矩阵.xlsx",
    "04_MOF_MCOF/孔道分析/第五阶段真实孔径结果.csv",
    "04_MOF_MCOF/孔道分析/真实孔道计算结果.csv",
    "05_载药计算/第五阶段UPA可达性分析.md",
    "09_候选材料筛选/TOP3第三轮证据与决策.md",
    "99_执行报告/第五阶段真实计算解阻与实验前验证报告.md",
    "07_科研代码/logs/第五阶段运行与SHA256清单.csv",
    "07_科研代码/logs/all_unit_tests_2026-10-23.log",
    "07_科研代码/logs/all_unit_tests_final_2026-10-23.log",
    "07_科研代码/logs/doe_analysis_tests_2026-10-23.log",
    "07_科研代码/logs/doe_missing_response_refusal_2026-10-23.log",
    "07_科研代码/logs/doe_template_validation_2026-10-23.json",
    "07_科研代码/logs/doe_template_validation_2026-10-23.log",
    "07_科研代码/logs/quality_balance_empty_template_refusal_2026-10-23.log",
    "07_科研代码/logs/quality_balance_tests_2026-10-23.log",
    "07_科研代码/logs/serial_sampling_template_refusal_2026-10-23.log",
    "07_科研代码/logs/structure_registry_build_2026-10-23.log",
    "02_GitHub工具/工具评估/logs",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def expand(items: list[str], classification: str) -> dict[str, tuple[str, Path]]:
    files: dict[str, tuple[str, Path]] = {}
    for raw in items:
        path = ROOT / Path(raw)
        if not path.exists():
            raise FileNotFoundError(f"manifest input does not exist: {raw}")
        candidates = sorted(p for p in path.rglob("*") if p.is_file()) if path.is_dir() else [path]
        for candidate in candidates:
            relative = candidate.resolve().relative_to(ROOT.resolve()).as_posix()
            files[relative] = (classification, candidate)
    return files


def main() -> int:
    items = expand(GENERATED, "V6_DELIVERABLE_OR_RUNTIME")
    items.update(expand(PROTECTED, "PROTECTED_SOURCE_OR_STAGE5_INPUT"))
    fields = ["path", "classification", "bytes", "sha256"]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for relative in sorted(items):
            classification, path = items[relative]
            writer.writerow({"path": relative, "classification": classification, "bytes": path.stat().st_size, "sha256": sha256(path)})
    print(f"wrote {len(items)} SHA-256 records: {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
