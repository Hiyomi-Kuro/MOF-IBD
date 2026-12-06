#!/usr/bin/env python3
"""Create the V7 source/output SHA-256 index without modifying source inputs."""
from __future__ import annotations

import csv
import hashlib
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Optional external task prompt: pass it explicitly instead of relying on a machine-specific path.
PROMPT = Path(os.environ["MOF_IBD_TASK_PROMPT"]) if os.environ.get("MOF_IBD_TASK_PROMPT") else None
OUTPUT = ROOT / "99_执行报告" / "V7_成果与复现文件SHA256_2026-10-23.csv"

FIXED = [
    "99_执行报告/V6成果与保护源文件SHA256_2026-10-23.csv",
    "99_执行报告/第七阶段真实候选结构推进与实验交接报告.md",
    "07_科研代码/environments/zeopp-lsmo-cygwin/runtime/network.exe",
    "07_科研代码/environments/python-3.12.10-site-packages/runtime_sha256.csv",
    "04_MOF_MCOF/结构文件/V7_CoRE_index_search.csv",
    "04_MOF_MCOF/结构文件/V7_计算模型来源与候选关联.csv",
    "04_MOF_MCOF/孔道分析/V7_真实候选或相关备选孔隙结果.csv",
    "07_科研代码/scripts/audit_core_public_index.py",
    "07_科研代码/scripts/build_v7_structure_evidence_tables.py",
    "07_科研代码/scripts/import_user_structures.py",
    "07_科研代码/scripts/ingest_experiment_bundle.py",
    "07_科研代码/scripts/build_v7_hash_manifest.py",
    "07_科研代码/src/mof_ibd/structure_import.py",
    "07_科研代码/src/mof_ibd/configuration_space.py",
    "07_科研代码/src/mof_ibd/experiment_bundle.py",
    "07_科研代码/tests/test_v7_intake.py",
    "07_科研代码/tests/fixtures/v7_structure_import/open_cell_SYNTHETIC_TEST_ONLY.cif",
    "07_科研代码/tests/fixtures/v7_structure_import/README.md",
    "07_科研代码/tests/fixtures/v7_experiment_bundles/upa_bundle_SYNTHETIC_TEST_ONLY.json",
    "07_科研代码/tests/fixtures/v7_experiment_bundles/upa_coa_SYNTHETIC_TEST_ONLY.txt",
    "07_科研代码/tests/fixtures/v7_experiment_bundles/hplc_raw_SYNTHETIC_TEST_ONLY.csv",
    "07_科研代码/tests/fixtures/v7_experiment_bundles/README.md",
    "07_科研代码/logs/V7_full_tests_2026-10-23.log",
    "07_科研代码/logs/V7_MOF5_method_reference_run.log",
    "07_科研代码/logs/V7_CoRE_index_audit.log",
    "07_科研代码/logs/V7_structure_evidence_table_build.log",
    "07_科研代码/logs/V7_empty_data_refusal.log",
    "07_科研代码/logs/V7_safe_workbook_builder_attempt.log",
    "07_科研代码/logs/v7_experiment_ingest.jsonl",
    "07_科研代码/README.md",
    "07_科研代码/V7_结构导入与实验数据校验说明.md",
    "07_科研代码/templates/v7_experiment_bundle.template.json",
    "04_MOF_MCOF/结构文件/V7_结构自动导入与人工下载入口.md",
    "04_MOF_MCOF/结构文件/structure_import_metadata.template.json",
    "05_载药计算/V7_UPA可容纳与几何路径证据.md",
    "08_实验研究设计/V7_第一批最小UPA载药实验执行清单.md",
    "09_候选材料筛选/V7_证据分层与下一实验GO_NO_GO决策.md",
    "00_项目管理/V7_用户需提供的文件与实验测量清单.md",
]
OUTPUT_DIRS = [
    "04_MOF_MCOF/孔道分析/V7_MOF5_method_reference_run",
    "07_科研代码/logs/V7_EDI_regression_20261023",
    "04_MOF_MCOF/结构文件/V7_导入运行/20261023T150252Z",
    "04_MOF_MCOF/结构文件/V7_导入运行/20261023T152324Z",
]
INDEX_SOURCES = [
    "04_MOF_MCOF/结构文件/V7_外部索引_CoRE/2019-11-01-ASR-public_12020.csv",
    "04_MOF_MCOF/结构文件/V7_外部索引_CoRE/2019-11-01-FSR-public_7061.csv",
    "04_MOF_MCOF/结构文件/V7_外部索引_CoRE/ASR_20241119.csv",
    "04_MOF_MCOF/结构文件/V7_外部索引_CoRE/FSR_20241119.csv",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    records: dict[str, dict[str, str]] = {}
    old_manifest = ROOT / "99_执行报告" / "V6成果与保护源文件SHA256_2026-10-23.csv"
    with old_manifest.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            rel = row["path"].replace("\\", "/")
            path = ROOT / Path(*rel.split("/"))
            exists = path.is_file()
            actual = sha256(path) if exists else "MISSING"
            records[rel] = {
                "scope": "V6_PROTECTED_SOURCE_RECHECK",
                "expected_v6_sha256": row["sha256"],
                "verification": "MATCH_V6" if actual == row["sha256"].lower() else "MISSING_OR_CHANGED_SINCE_V6",
                "bytes": str(path.stat().st_size) if exists else "",
                "sha256": actual,
            }

    for rel in FIXED + INDEX_SOURCES:
        path = ROOT / Path(*rel.split("/"))
        if not path.is_file():
            raise FileNotFoundError(path)
        previous = records.get(rel, {})
        expected = previous.get("expected_v6_sha256", "")
        current = sha256(path)
        verification = (
            "MATCH_V6" if expected and current == expected.lower()
            else "CHANGED_SINCE_V6" if expected
            else "HASHED"
        )
        records[rel] = {
            "scope": "V7_INPUT_OR_GENERATED_DELIVERABLE",
            "expected_v6_sha256": expected,
            "verification": verification,
            "bytes": str(path.stat().st_size),
            "sha256": current,
        }

    for rel_dir in OUTPUT_DIRS:
        folder = ROOT / Path(*rel_dir.split("/"))
        if not folder.is_dir():
            raise FileNotFoundError(folder)
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                rel = path.relative_to(ROOT).as_posix()
                records[rel] = {
                    "scope": "V7_RAW_RUN_OUTPUT",
                    "expected_v6_sha256": "",
                    "verification": "HASHED",
                    "bytes": str(path.stat().st_size),
                    "sha256": sha256(path),
                }

    if PROMPT is not None and PROMPT.is_file():
        records[str(PROMPT)] = {
            "scope": "USER_TASK_PROMPT",
            "expected_v6_sha256": "",
            "verification": "HASHED",
            "bytes": str(PROMPT.stat().st_size),
            "sha256": sha256(PROMPT),
        }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fields = ("scope", "path", "bytes", "expected_v6_sha256", "sha256", "verification")
    with OUTPUT.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for rel, row in sorted(records.items()):
            writer.writerow({"path": rel, **row})
    counts: dict[str, int] = {}
    for row in records.values():
        counts[row["verification"]] = counts.get(row["verification"], 0) + 1
    print(f"wrote {len(records)} hash rows to {OUTPUT}; verification={counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
