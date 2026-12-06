#!/usr/bin/env python3
"""Write a SHA-256 manifest for Stage 5 validation runs and their evidence."""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "07_科研代码" / "logs" / "第五阶段运行与SHA256清单.csv"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def record(run_id: str, command: str, workdir: str, exit_code: str, result: str,
           inputs: list[Path], outputs: list[Path], log: Path) -> dict[str, str]:
    all_paths = inputs + outputs + [log]
    missing = [str(path) for path in all_paths if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing manifest evidence: " + ", ".join(missing))
    def hashed(paths: list[Path]) -> str:
        return " | ".join(f"{rel(path)} sha256={sha(path)}" for path in paths)
    return {
        "run_id": run_id,
        "command": command,
        "working_directory": workdir,
        "exit_code": exit_code,
        "result": result,
        "log_path": rel(log),
        "input_files_sha256": hashed(inputs),
        "output_files_sha256": hashed(outputs + [log]),
    }


src = sorted((ROOT / "07_科研代码" / "src" / "mof_ibd").glob("*.py"))
tests = sorted((ROOT / "07_科研代码" / "tests").glob("test_*.py"))
doe_csv = ROOT / "08_实验研究设计" / "DOE第二版分析输入模板.csv"
doe_script = ROOT / "07_科研代码" / "scripts" / "analyze_doe.py"
doe_module = ROOT / "07_科研代码" / "src" / "mof_ibd" / "doe_analysis.py"
doe_valid_log = ROOT / "07_科研代码" / "logs" / "doe_template_validation_2026-10-23.log"
doe_valid_json = ROOT / "07_科研代码" / "logs" / "doe_template_validation_2026-10-23.json"
doe_refuse_log = ROOT / "07_科研代码" / "logs" / "doe_missing_response_refusal_2026-10-23.log"
unit_log = ROOT / "07_科研代码" / "logs" / "all_unit_tests_final_2026-10-23.log"
serial_script = ROOT / "07_科研代码" / "scripts" / "correct_serial_sampling.py"
serial_module = ROOT / "07_科研代码" / "src" / "mof_ibd" / "serial_sampling.py"
serial_template = ROOT / "08_实验研究设计" / "胃肠释放取样补液修正模板.csv"
serial_log = ROOT / "07_科研代码" / "logs" / "serial_sampling_template_refusal_2026-10-23.log"

zeo_script = ROOT / "07_科研代码" / "scripts" / "verify_zeopp_reference.py"
zeo_binary = ROOT / "07_科研代码" / "environments" / "zeopp-lsmo-cygwin" / "runtime" / "network.exe"
zeo_dir = ROOT / "07_科研代码" / "logs" / "runs" / "2026-10-23" / "zeopp_benchmark_retry_2026-10-23"
zeo_names = ["EDI.cssr", "EDI_ref.res", "EDI_ref.chan", "EDI_ref.sa", "EDI_ref.vol", "EDI_ref.psd_histo"]
zeo_inputs = [zeo_dir / name for name in zeo_names]
zeo_outputs = [zeo_dir / name for name in ["EDI.res", "EDI.chan", "EDI.sa", "EDI.vol", "EDI.psd_histo", "zeopp_benchmark_report.json"]]
zeo_log = ROOT / "02_GitHub工具" / "工具评估" / "logs" / "zeopp_reference_benchmark_retry_2026-10-23.log"
zeo_command = (
    "python 07_科研代码/scripts/verify_zeopp_reference.py --binary "
    "07_科研代码/environments/zeopp-lsmo-cygwin/runtime/network.exe --cygwin-bin "
    "07_科研代码/environments/zeopp-lsmo-cygwin/runtime --tests-dir "
    "07_科研代码/tests/fixtures/zeopp_edi --workdir <new-run-directory>"
)

wb_quality = ROOT / "08_实验研究设计" / "UPA质量平衡空白工作簿.xlsx"
wb_gi = ROOT / "08_实验研究设计" / "胃肠释放与浸出矩阵.xlsx"
wb_dir = ROOT / "08_实验研究设计" / "logs"
wb_verify_script = ROOT / "07_科研代码" / "scripts" / "stage5_artifact_build" / "verify_stage5_workbooks.mjs"
wb_verify_json = wb_dir / "workbook_saved_file_verification.json"
wb_verify_log = wb_dir / "workbook_saved_file_verification_final.log"
wb_build_status = wb_dir / "workbook_build_process_status_2026-10-23.txt"
wb_build_script = ROOT / "07_科研代码" / "scripts" / "stage5_artifact_build" / "build_stage5_workbooks.mjs"
wb_build_log = wb_dir / "workbook_build_run_final_2026-10-23.log"

rows = [
    record(
        "unit_tests_final",
        "PYTHONPATH=src; python -m unittest discover -s tests -v",
        "07_科研代码",
        "0",
        "22 tests passed; synthetic fixtures only",
        src + tests,
        [],
        unit_log,
    ),
    record(
        "zeopp_official_EDI_regression",
        zeo_command,
        "project root",
        "0",
        "5 official reference checks passed; EDI is a software fixture, not a candidate material",
        [zeo_script, zeo_binary] + zeo_inputs,
        zeo_outputs,
        zeo_log,
    ),
    record(
        "doe_empty_template_validation",
        "PYTHONPATH=07_科研代码/src; python 07_科研代码/scripts/analyze_doe.py --input 08_实验研究设计/DOE第二版分析输入模板.csv --out 07_科研代码/logs/doe_template_validation_2026-10-23.json",
        "project root",
        "0",
        "15-run design valid; all four response columns 0 observed / 15 missing; no fit requested",
        [doe_script, doe_module, doe_csv],
        [doe_valid_json],
        doe_valid_log,
    ),
    record(
        "doe_missing_response_refusal",
        "PYTHONPATH=07_科研代码/src; python 07_科研代码/scripts/analyze_doe.py --input 08_实验研究设计/DOE第二版分析输入模板.csv --response complete_upa_loading_mg_g",
        "project root",
        "2",
        "fit correctly refused because all 15 observed responses are missing",
        [doe_script, doe_module, doe_csv],
        [],
        doe_refuse_log,
    ),
    record(
        "serial_sampling_blank_template_refusal",
        "PYTHONPATH=07_科研代码/src; python 07_科研代码/scripts/correct_serial_sampling.py --input 08_实验研究设计/胃肠释放取样补液修正模板.csv --out .tmp/runs/<date>/serial_sampling_should_not_exist.csv",
        "project root",
        "2",
        "empty template refused; no synthetic measurements or output file created",
        [serial_script, serial_module, serial_template],
        [],
        serial_log,
    ),
    record(
        "workbook_export_process",
        "node 07_科研代码/scripts/stage5_artifact_build/build_stage5_workbooks.mjs",
        "project root",
        "-1073740791 (0xC0000409)",
        "both files were written before Node teardown status; see separate re-import validation",
        [wb_build_script],
        [wb_quality, wb_gi, wb_build_status],
        wb_build_log,
    ),
    record(
        "workbook_saved_file_reimport",
        "MCP Node runtime: execute 07_科研代码/scripts/stage5_artifact_build/verify_stage5_workbooks.mjs",
        "project root",
        "0",
        "formulas retained; formula error scans empty; measurement/result cells blank; planned rows only",
        [wb_verify_script, wb_quality, wb_gi],
        [wb_verify_json],
        wb_verify_log,
    ),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
with OUT.open("w", encoding="utf-8-sig", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
print(f"WROTE {rel(OUT)} rows={len(rows)}")
