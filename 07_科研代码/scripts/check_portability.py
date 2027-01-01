#!/usr/bin/env python3
"""Verify that this project is relocatable on Windows 11 and Linux/Ubuntu.

Run on the original machine or on a fresh copy:

    python 07_科研代码/scripts/check_portability.py
    python 07_科研代码/scripts/check_portability.py --root <项目根>

The check is read-only apart from a tiny probe directory created and removed under ``.tmp``.
On Windows it verifies the preserved Cygwin Zeo++ runtime, the Windows Python site-packages
snapshot and their SHA-256 manifests. On Linux/Ubuntu it verifies the project ``.venv``
package versions against the pinned requirements and the native Zeo++ binary built from the
pinned upstream source checkout; Windows-only binaries are intentionally absent from Git.
Both platforms also verify directory layout, maintained code/active docs (no drive-letter
absolute paths), copy hazards (junctions) and writability of ``.tmp``. Exit code 0 means the
checkout is ready to use on this platform; 1 means a blocking problem was found; warnings do
not fail the check.

Only the Python standard library is needed to start the check.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Keep the check read-only: importing vendored packages must not create __pycache__ files.
sys.dont_write_bytecode = True

DEFAULT_ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = "07_科研代码"
SRC_REL = WORKSPACE + "/src"
if str(DEFAULT_ROOT / Path(*SRC_REL.split("/"))) not in sys.path:
    sys.path.insert(0, str(DEFAULT_ROOT / Path(*SRC_REL.split("/"))))
from mof_ibd.zeopp_runtime import (  # noqa: E402
    find_binary,
    is_windows,
    relative_display,
    runtime_environment,
)
VENDOR_REL = WORKSPACE + "/environments/python-3.12.10-site-packages"
ZEO_REL = WORKSPACE + "/environments/zeopp-lsmo-cygwin"
TMP_REL = ".tmp"

REQUIRED_PATHS = [
    "README.md",
    "AGENTS.md",
    "00_项目管理/研究资料导航_2026-10-27.md",
    "00_项目管理/跨电脑复制与环境重建说明.md",
    "90_临时文件/README.md",
    "07_科研代码/README.md",
    "07_科研代码/src/mof_ibd/__init__.py",
    "07_科研代码/src/mof_ibd/zeopp_runtime.py",
    "07_科研代码/scripts/set_workspace_env.ps1",
    "07_科研代码/scripts/set_workspace_env.sh",
    "07_科研代码/scripts/setup_linux_env.sh",
    "07_科研代码/scripts/validate_workspace_navigation.py",
    "07_科研代码/tests/test_phase4_core.py",
    "07_科研代码/tests/fixtures/zeopp_edi",
    "07_科研代码/environments/python-science-requirements.txt",
    "07_科研代码/environments/python-3.12.10-site-packages/runtime_sha256.csv",
    "07_科研代码/environments/zeopp-lsmo-cygwin/runtime_sha256.csv",
    "04_MOF_MCOF/结构文件",
    "08_实验研究设计/UPA质量平衡空白工作簿.xlsx",
]
WINDOWS_REQUIRED_PATHS = [
    "07_科研代码/environments/zeopp-lsmo-cygwin/runtime/network.exe",
]
LINUX_REQUIRED_PATHS = [
    ".venv/bin/python",
]

# Code and configuration that must stay portable. Vendored runtimes, historical logs,
# historical reports and .tmp are intentionally excluded: their old paths are provenance.
CODE_SCAN_DIRS = [
    WORKSPACE + "/scripts",
    WORKSPACE + "/src",
    WORKSPACE + "/tests",
    WORKSPACE + "/templates",
    WORKSPACE + "/configs",
]
CODE_SCAN_SUFFIXES = {".py", ".ps1", ".sh", ".mjs", ".js", ".json", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".cmd", ".bat"}

ACTIVE_DOCS = [
    "README.md",
    "AGENTS.md",
    "00_项目管理/研究资料导航_2026-10-27.md",
    "00_项目管理/环境与复现说明.md",
    "00_项目管理/跨电脑复制与环境重建说明.md",
    "90_临时文件/README.md",
    WORKSPACE + "/README.md",
    VENDOR_REL + "/README.md",
    ZEO_REL + "/README.md",
    WORKSPACE + "/environments/legacy-cygwin-runtime/README.md",
    ".tmp/README.md",
]

SKIP_DIR_NAMES = {"node_modules", "__pycache__", ".git", ".svn", ".tmp", "logs", "environments", "legacy-cygwin-runtime"}
# xe: absolute Windows path with a drive letter, e.g. a local root or a user profile path.
ABS_WIN = re.compile(r"(?<![A-Za-z0-9_])([A-Za-z]:[\\/][^\s\"'<>|*?]+)")
STRIP_CHARS = "`'\".,;:)]}>、，。；：）】"
EXPECTED_MODULES = [
    ("numpy", "numpy"),
    ("scipy", "scipy"),
    ("gemmi", "gemmi"),
    ("rdkit", "rdkit"),
    ("PIL", "Pillow"),
    ("openpyxl", "openpyxl"),
    ("matplotlib", "matplotlib"),
    ("pymupdf", "PyMuPDF"),
]


class Report:
    def __init__(self) -> None:
        self.rows: list[dict[str, str]] = []

    def add(self, level: str, check: str, message: str) -> None:
        self.rows.append({"level": level, "check": check, "message": message})

    def ok(self, check: str, message: str) -> None:
        self.add("PASS", check, message)

    def warn(self, check: str, message: str) -> None:
        self.add("WARN", check, message)

    def fail(self, check: str, message: str) -> None:
        self.add("FAIL", check, message)

    @property
    def failures(self) -> int:
        return sum(1 for row in self.rows if row["level"] == "FAIL")

    @property
    def warnings(self) -> int:
        return sum(1 for row in self.rows if row["level"] == "WARN")


def is_junction(path: Path) -> bool:
    checker = getattr(os.path, "isjunction", None)
    if checker is not None and checker(path):
        return True
    try:
        return path.is_symlink()
    except OSError:
        return False


def iter_files(base: Path, suffixes: set[str]) -> list[Path]:
    """Yield regular files under base, never descending into junctions or vendor caches."""
    found: list[Path] = []
    if not base.is_dir():
        return found
    for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
        current = Path(dirpath)
        kept = []
        for name in dirnames:
            child = current / name
            if name in SKIP_DIR_NAMES or is_junction(child):
                continue
            kept.append(name)
        dirnames[:] = kept
        for name in filenames:
            if Path(name).suffix.lower() in suffixes:
                found.append(current / name)
    return found


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def check_layout(root: Path, report: Report) -> None:
    required = list(REQUIRED_PATHS)
    required += WINDOWS_REQUIRED_PATHS if is_windows() else LINUX_REQUIRED_PATHS
    missing = [rel for rel in required if not (root / Path(*rel.split("/"))).exists()]
    if missing:
        for rel in missing:
            report.fail("layout", f"缺少必需路径: {rel}")
        return
    platform_label = "Windows" if is_windows() else "Linux"
    report.ok("layout", f"{len(required)} 个必需文件/目录均存在（{platform_label}）")


def check_python(root: Path, report: Report) -> None:
    if sys.version_info[:2] != (3, 12):
        report.fail("python", f"需要 64 位 Python 3.12.x，当前为 {sys.version.split()[0]}（{sys.executable}）")
    elif sys.maxsize <= 2 ** 32:
        report.fail("python", "当前 Python 为 32 位，无法加载锁定依赖")
    else:
        report.ok("python", f"Python {sys.version.split()[0]} x64（{sys.executable}）")


def check_vendor_imports(root: Path, report: Report) -> None:
    vendor = root / Path(*VENDOR_REL.split("/"))
    src = root / WORKSPACE / "src"
    paths = [src, vendor] if vendor.is_dir() else [src]
    for path in paths:
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
    versions: list[str] = []
    for module_name, label in EXPECTED_MODULES:
        try:
            module = __import__(module_name)
            versions.append(f"{label}={getattr(module, '__version__', '?')}")
        except Exception as exc:  # noqa: BLE001 - report the concrete import failure
            report.fail("vendor-import", f"{label} 导入失败: {type(exc).__name__}: {exc}")
    try:
        import mof_ibd  # noqa: F401
        versions.append("mof_ibd=OK")
    except Exception as exc:  # noqa: BLE001
        report.fail("vendor-import", f"src/mof_ibd 导入失败: {type(exc).__name__}: {exc}")
    if versions:
        report.ok("vendor-import", "; ".join(versions))


def _check_requirement_versions(root: Path, report: Report) -> None:
    """Verify the active Linux/Ubuntu environment matches pinned requirements."""
    import importlib.metadata

    requirements = (root / WORKSPACE / "environments" / "python-science-requirements.txt").resolve()
    if not requirements.is_file():
        report.fail("vendor-hashes", f"缺少依赖锁定文件: {requirements}")
        return
    checked = 0
    mismatches: list[str] = []
    for raw in requirements.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "==" not in line:
            continue
        name, expected = [part.strip() for part in line.split("==", 1)]
        checked += 1
        try:
            actual = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            mismatches.append(f"{name}: 未安装（需要 {expected}）")
            continue
        if actual != expected:
            mismatches.append(f"{name}: {actual} != {expected}")
    if mismatches:
        report.fail("vendor-hashes", "requirements 版本不匹配: " + "; ".join(mismatches[:5]))
    else:
        report.ok("vendor-hashes", f"Linux .venv 依赖版本按 requirements 核验 {checked} 项全部匹配")


def check_hashes(root: Path, report: Report, quick: bool) -> None:
    if not is_windows():
        # The Windows-only snapshots are intentionally absent from Git on Linux.
        report.ok("vendor-hashes", "Windows Python site-packages 快照按设计不在 Linux 检出中（由 .venv + requirements 重建）")
        _check_requirement_versions(root, report)
        report.ok("vendor-hashes", "Windows Zeo++ Cygwin runtime 哈希清单按设计不在 Linux 检出中（使用原生 Linux Zeo++）")
        return
    if quick:
        report.warn("vendor-hashes", "已按 --quick 跳过内置运行时哈希校验")
        return
    checks = [
        (root / Path(*VENDOR_REL.split("/")), "Python site-packages"),
        (root / Path(*ZEO_REL.split("/")), "Zeo++ runtime"),
    ]
    for base, label in checks:
        manifest = base / "runtime_sha256.csv"
        if not manifest.is_file():
            report.fail("vendor-hashes", f"{label} 缺少 runtime_sha256.csv")
            continue
        bad: list[str] = []
        total = 0
        with manifest.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                rel = (row.get("path") or "").strip()
                expected = (row.get("sha256") or "").strip().lower()
                if not rel or not expected:
                    continue
                total += 1
                target = base / Path(*rel.split("/"))
                if not target.is_file():
                    bad.append(f"缺失 {rel}")
                    continue
                if sha256(target) != expected:
                    bad.append(f"哈希不符 {rel}")
        if bad:
            report.fail("vendor-hashes", f"{label} 清单 {total} 项中有 {len(bad)} 项问题: " + "; ".join(bad[:5]))
        else:
            report.ok("vendor-hashes", f"{label} 清单 {total} 项全部匹配")


def check_zeopp(root: Path, report: Report) -> None:
    binary = find_binary(root)
    if binary is None or not binary.is_file():
        if is_windows():
            report.fail("zeopp-runtime", "缺少 Windows Zeo++ 可执行文件: 07_科研代码/environments/zeopp-lsmo-cygwin/runtime/network.exe")
        else:
            report.fail(
                "zeopp-runtime",
                "缺少原生 Linux Zeo++ 可执行文件；请运行 bash 07_科研代码/scripts/setup_linux_env.sh"
                "（或设置 MOF_IBD_ZEOOP_BINARY）",
            )
        return
    env = runtime_environment(binary, root)
    try:
        completed = subprocess.run(
            [str(binary), "-v"],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            env=env,
            check=False,
        )
    except OSError as exc:
        if is_windows():
            detail = f"常见原因：缺少 Cygwin DLL 或杀软拦截；{exc}"
        else:
            detail = str(exc)
        report.fail("zeopp-runtime", f"Zeo++ 无法加载（{binary}）: {detail}")
        return
    except subprocess.TimeoutExpired:
        report.fail("zeopp-runtime", "Zeo++ 启动超时")
        return
    output = (completed.stdout or "") + (completed.stderr or "")
    display = relative_display(binary, root)
    if "network" in output.lower() or "zeo" in output.lower() or completed.returncode == 0:
        report.ok("zeopp-runtime", f"{display} 可执行（探测参数 -v，退出码 {completed.returncode}）")
    else:
        report.fail("zeopp-runtime", f"{display} 未按预期输出: {output.strip()[:200]!r}")


def check_absolute_paths(root: Path, report: Report) -> None:
    targets: list[Path] = []
    for rel in CODE_SCAN_DIRS:
        targets.extend(iter_files(root / Path(*rel.split("/")), CODE_SCAN_SUFFIXES))
    for rel in ACTIVE_DOCS:
        doc = root / Path(*rel.split("/"))
        if doc.is_file():
            targets.append(doc)
    problems: list[str] = []
    scanned = 0
    for path in targets:
        try:
            if path.stat().st_size > 5 * 1024 * 1024:
                continue
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        scanned += 1
        for lineno, line in enumerate(text.splitlines(), 1):
            for match in ABS_WIN.finditer(line):
                value = match.group(1).strip().rstrip(STRIP_CHARS)
                if not value:
                    continue
                # Ignore escape sequences such as ``f:\n`` inside generated Python strings.
                if re.fullmatch(r"[A-Za-z]:\\[nrtbfvux0-7\"']", value):
                    continue
                problems.append(f"{path.relative_to(root).as_posix()}:{lineno}: {value}")
    if problems:
        for item in problems[:20]:
            report.fail("absolute-paths", item)
        if len(problems) > 20:
            report.fail("absolute-paths", f"另有 {len(problems) - 20} 处未列出")
    else:
        report.ok("absolute-paths", f"已扫描 {scanned} 个受维护代码/活动文档，未发现盘符绝对路径")


def check_junctions(root: Path, report: Report) -> None:
    found: list[str] = []
    for dirpath, dirnames, _filenames in os.walk(root, followlinks=False):
        current = Path(dirpath)
        if current.name in {".git", ".svn", ".venv"}:
            dirnames[:] = []
            continue
        kept = []
        for name in dirnames:
            if name == ".venv":
                continue
            child = current / name
            if is_junction(child):
                try:
                    target = os.readlink(child)
                except OSError:
                    target = "<unreadable>"
                found.append(f"{child.relative_to(root).as_posix()} -> {target}")
                continue
            kept.append(name)
        dirnames[:] = kept
    if found:
        report.warn(
            "junctions",
            "发现 junction/symlink（复制时必须用 robocopy /XJ 或 copy_project.ps1 排除）: " + "; ".join(found),
        )
    else:
        report.ok("junctions", "没有 junction/symlink，可安全整体复制")


def check_powershell_encoding(root: Path, report: Report) -> None:
    """Windows PowerShell 5.1 reads BOM-less UTF-8 as ANSI; Chinese paths then break."""
    script_dir = root / WORKSPACE / "scripts"
    bad: list[str] = []
    checked = 0
    for path in sorted(script_dir.glob("*.ps1")):
        raw = path.read_bytes()
        checked += 1
        if raw.startswith(b"\xef\xbb\xbf"):
            continue
        if any(byte >= 0x80 for byte in raw):
            bad.append(path.name)
    if bad:
        report.fail(
            "ps1-encoding",
            "以下 PowerShell 脚本含非 ASCII 字符但缺少 UTF-8 BOM，Windows PowerShell 5.1 会把中文路径读成乱码: "
            + ", ".join(bad),
        )
    else:
        report.ok("ps1-encoding", f"{checked} 个 PowerShell 脚本均为 UTF-8 BOM 或无中文内容")


def check_tmp(root: Path, report: Report) -> None:
    tmp = root / TMP_REL
    probe = None
    try:
        tmp.mkdir(exist_ok=True)
        probe = Path(tempfile.mkdtemp(prefix="portability_probe_", dir=tmp))
        (probe / "probe.txt").write_text("ok", encoding="utf-8")
        report.ok("tmp-writable", f"{TMP_REL} 可写，可用于任务中间产物归档")
    except OSError as exc:
        report.fail("tmp-writable", f"{TMP_REL} 不可写: {exc}")
    finally:
        if probe is not None:
            shutil.rmtree(probe, ignore_errors=True)


def check_node(root: Path, report: Report) -> None:
    node = shutil.which("node")
    if not node:
        report.warn("node", "未找到 Node.js；仅影响历史工作簿重建（.mjs + @oai/artifact-tool），不影响科研 Python 流水线")
        return
    try:
        completed = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=15, check=False)
        report.ok("node", f"Node.js {completed.stdout.strip() or '?'} 可用（工作簿重建可选依赖）")
    except OSError as exc:
        report.warn("node", f"Node.js 探测失败: {exc}")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Check that MOF_IBD works on Windows 11 and Linux/Ubuntu.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="project root (default: two levels above this script)")
    parser.add_argument("--quick", action="store_true", help="skip the vendor SHA-256 manifest verification")
    parser.add_argument("--json", type=Path, help="also write the report as JSON to this path")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    report = Report()
    if not (root / "AGENTS.md").is_file():
        print(f"FAIL root: {root} 看起来不是 MOF_IBD 项目根（缺少 AGENTS.md）")
        return 1

    print(f"MOF_IBD portability check: {root}")
    print("-" * 78)
    check_layout(root, report)
    check_python(root, report)
    check_vendor_imports(root, report)
    check_hashes(root, report, args.quick)
    check_zeopp(root, report)
    check_absolute_paths(root, report)
    check_junctions(root, report)
    check_powershell_encoding(root, report)
    check_tmp(root, report)
    check_node(root, report)

    for row in report.rows:
        print(f"[{row['level']}] {row['check']}: {row['message']}")
    print("-" * 78)
    print(f"PASS={sum(1 for r in report.rows if r['level'] == 'PASS')} WARN={report.warnings} FAIL={report.failures}")

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report.rows, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"JSON report: {args.json}")

    return 1 if report.failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
