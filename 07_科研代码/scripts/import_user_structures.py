#!/usr/bin/env python3
"""Safely intake user CIF/SI files and gate any optional Zeo++ run."""
from __future__ import annotations

import argparse
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "07_科研代码" / "src"
PACKAGES = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path.insert(0, str(PACKAGES))
sys.path.insert(0, str(SRC))

from mof_ibd.structure_import import StructureImportError, import_structures, write_hash_index  # noqa: E402
from mof_ibd.zeopp_runtime import default_binary, default_cygwin_bin  # noqa: E402


def parser() -> argparse.ArgumentParser:
    incoming = ROOT / "04_MOF_MCOF" / "结构文件" / "用户补充原始结构"
    run_root = ROOT / "04_MOF_MCOF" / "结构文件" / "V8_导入运行"
    scripts = ROOT / "07_科研代码" / "scripts"
    result = argparse.ArgumentParser(description="安全核验CIF/SI、记录来源身份，并在全部科学门控通过时调用已保留的Zeo++。")
    result.add_argument("--input-dir", type=Path, default=incoming, help="固定用户补件入口，默认04_MOF_MCOF/结构文件/用户补充原始结构")
    result.add_argument("--outdir", type=Path, help="新建运行目录；不得覆盖已存在目录")
    result.add_argument("--metadata", type=Path, help="来源/模型身份/化学复核JSON；默认读取输入目录内structure_import_metadata.json")
    result.add_argument("--event-ledger", type=Path, help="显式选择独立来源事件账本；省略时继续使用V8账本")
    result.add_argument("--run-zeopp", action="store_true", help="仅对通过CIF、身份和人工化学复核门控的模型运行")
    result.add_argument("--zeopp-runner", type=Path, default=scripts / "run_zeopp_open_framework.py")
    result.add_argument("--zeopp-binary", type=Path, default=default_binary(ROOT),
                        help="Zeo++ executable (default: platform runtime or MOF_IBD_ZEOOP_BINARY)")
    result.add_argument("--cygwin-bin", type=Path, default=default_cygwin_bin(ROOT),
                        help="Windows Cygwin runtime directory; omitted on Linux")
    result.add_argument("--version", action="version", version="import_user_structures 1.1 (event gate; Gemmi 0.7.5 runtime)")
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    started = datetime.now(timezone.utc)
    outdir = args.outdir
    if outdir is None:
        stamp = started.strftime("%Y%m%dT%H%M%SZ")
        outdir = ROOT / "04_MOF_MCOF" / "结构文件" / "V8_导入运行" / stamp
    exit_code = 0
    error = ""
    run = None
    try:
        run = import_structures(
            args.input_dir, outdir, metadata_path=args.metadata,
            run_zeopp=args.run_zeopp, zeopp_runner=args.zeopp_runner,
            zeopp_binary=args.zeopp_binary, cygwin_bin=args.cygwin_bin,
            event_ledger_path=args.event_ledger or (ROOT / "04_MOF_MCOF" / "结构文件" / "V8_导入运行" / "source_event_ledger.json"),
        )
        print(json.dumps(run, ensure_ascii=False, indent=2))
    except (StructureImportError, OSError, ValueError) as exc:
        exit_code = 2
        error = f"{type(exc).__name__}: {exc}"
        print(f"拒绝导入：{error}", file=sys.stderr)
    finished = datetime.now(timezone.utc)
    record = {
        "command": [sys.executable, str(Path(__file__).resolve()), *(sys.argv[1:] if argv is None else argv)],
        "python": platform.python_version(), "started_utc": started.isoformat(),
        "finished_utc": finished.isoformat(), "exit_code": exit_code, "error": error,
        "event_ledger": str((args.event_ledger or (ROOT / "04_MOF_MCOF" / "结构文件" / "V8_导入运行" / "source_event_ledger.json")).resolve()),
        "run_report": str((outdir / "structure_import_report.json").resolve()) if run else "NOT_CREATED",
    }
    if outdir.exists() and outdir.is_dir():
        execution_path = outdir / "execution.json"
        if not execution_path.exists():
            execution_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            write_hash_index(outdir)
    if exit_code:
        return exit_code
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
