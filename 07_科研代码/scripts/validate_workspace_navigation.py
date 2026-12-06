#!/usr/bin/env python3
"""Validate local links in the MOF_IBD navigation and active readme files."""
from pathlib import Path
from urllib.parse import unquote
import re

ROOT = Path(__file__).resolve().parents[2]
DOCS = [
    "README.md",
    "AGENT.md",
    "AGENTS.md",
    "00_项目管理/研究资料导航_2026-10-27.md",
    "00_项目管理/跨电脑复制与环境重建说明.md",
    "00_项目管理/环境与复现说明.md",
    "00_项目管理/目录整理验收_2026-10-27.md",
    "00_项目管理/90临时文件归位_盘点与决策_2026-10-27.md",
    "00_项目管理/90临时文件归位_最终验收报告_2026-10-27.md",
    "01_科研文献/审计与加工/README.md",
    "02_GitHub工具/third_party/zeopp-lsmo/README.md",
    "04_MOF_MCOF/README.md",
    "04_MOF_MCOF/结构文件/来源补充/README.md",
    "04_MOF_MCOF/结构文件/计算就绪结构/README.md",
    "05_载药计算/来源输入/README.md",
    "07_科研代码/README.md",
    "07_科研代码/environments/zeopp-lsmo-cygwin/README.md",
    "07_科研代码/environments/legacy-cygwin-runtime/README.md",
    "07_科研代码/environments/python-3.12.10-site-packages/README.md",
    "08_实验研究设计/README.md",
    "08_实验研究设计/UPA最小判别实验设计审计.md",
    "08_实验研究设计/UPA载药实验设计与预注册_阶段归并版.md",
    "90_临时文件/README.md",
    ".tmp/README.md",
    "99_执行报告/README.md",
]
RE_LINK = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
problems = []
warnings = []
count = 0
for rel in DOCS:
    doc = ROOT / rel
    if not doc.is_file():
        problems.append(f"{rel}: file missing")
        continue
    content = doc.read_text(encoding="utf-8-sig")
    for lineno, line in enumerate(content.splitlines(), 1):
        for match in RE_LINK.finditer(line):
            link = unquote(match.group(1).strip().strip("<>").split("#", 1)[0])
            if not link or "://" in link or link.startswith(("mailto:", "/", "#")):
                continue
            count += 1
            target = doc.parent / link
            if not target.exists():
                message = f"{rel}:{lineno}: missing {link}"
                # Historical .tmp archive targets may have been removed by the user after review;
                # report them as warnings instead of blocking navigation acceptance.
                if "/.tmp/" in link.replace("\\", "/"):
                    warnings.append(message)
                else:
                    problems.append(message)
print(f"Navigation links checked: {count}; issues: {len(problems)}; archive warnings: {len(warnings)}")
for issue in problems:
    print(issue)
for warning in warnings:
    print(f"WARN {warning}")
raise SystemExit(1 if problems else 0)
