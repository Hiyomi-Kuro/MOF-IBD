#!/usr/bin/env python
"""Build the Phase 15 input/output SHA-256 manifest."""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "00_项目管理" / "Phase15_输入与输出SHA256.csv"

FILES = [
    ("report", "00_项目管理/Phase14_状态勘误与一致性审计.md"),
    ("report", "00_项目管理/Phase15_证据冻结与状态勘误.md"),
    ("baseline", "00_项目管理/Phase15_软件环境基线.csv"),
    ("lock", "00_项目管理/Phase15_软件版本与环境锁定.csv"),
    ("ledger", "00_项目管理/Phase15_临时文件与撤下文件账本.csv"),
    ("gate", "00_项目管理/Phase15_计算推进与门控矩阵.md"),
    ("freeze", "00_项目管理/Phase15_RASPA遗留输出冻结SHA256.csv"),
    ("report", "03_UPA分子研究/Phase15_UPA微观态与构象采样报告.md"),
    ("report", "03_UPA分子研究/Phase15_UPA力场参数化报告.md"),
    ("report", "04_MOF_MCOF/Phase15_T1_Zr6节点化学审查报告.md"),
    ("report", "04_MOF_MCOF/Phase15_T1_DFT收敛性与资源报告.md"),
    ("report", "05_载药计算/Phase15_UPA_Zr6局部相互作用预研究报告.md"),
    ("report", "05_载药计算/Phase15_其他计算分支阻断审计.md"),
    ("report", "99_执行报告/Phase15_UPA分子参数化与宿主客体相互作用执行报告.md"),
    ("input", "03_UPA分子研究/高级构象分析/UPA_3_modeled_protomers_low_energy_MMFF94s.sdf"),
    ("input", "03_UPA分子研究/UPA_neutral_free_base_lowest_MMFF94s.sdf"),
    ("input", "04_MOF_MCOF/结构文件/V9_来源派生结构/Yang2021_SI原始CIF/SI-structures/01 periodic MOF-808 models/I.cif"),
    ("input", "01_科研文献/Phase12_补充资料/PBPK_UPA/web_pages/FDA_2019_211675_ClinPharmR.pdf"),
    ("input", "01_科研文献/Phase12_补充资料/MonteCarlo/papers/pdf/Ohshima_2026_Liquid_phase_MC_drug_MOF_10.1021-acsomega.5c12120.pdf"),
    ("input", "01_科研文献/Phase13_公开资料/Ohshima2026/Ohshima2026_SI_ao5c12120_si_001.pdf"),
    ("input", "01_科研文献/Phase12_补充资料/MD/papers/pdf/Pan_2025_MOF808_ion_uptake_force_field_10.1039-d5sc01596k.pdf"),
    ("input", "01_科研文献/Phase12_补充资料/MD/supporting_information/Pan_2025_MOF808_ion_uptake_SI_10.1039-d5sc01596k.pdf"),
    ("input", "04_MOF_MCOF/结构文件/新获原始文献结构/ZIF-8_COD-7111973_original.cif"),
    ("input", "04_MOF_MCOF/结构文件/新获原始文献结构/ZIF-8_COD-7111973_audit.json"),
]

DIRS = [
    ("conformer", "03_UPA分子研究/Phase15_UPA_Conformers"),
    ("forcefield", "03_UPA分子研究/Phase15_UPA_ForceField"),
    ("t1_review", "04_MOF_MCOF/T1_chemistry_review_packet"),
    ("cp2k", "04_MOF_MCOF/Phase15_T1_DFT"),
    ("initial_geometry", "05_载药计算/Phase15_UPA_Zr6_initial_geometry"),
]

SCRIPT_DIR = "07_科研代码/scripts"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    rows = []
    seen = set()
    for role, rel in FILES:
        p = ROOT / rel
        if not p.is_file():
            rows.append({"category": role, "relative_path": rel, "bytes": "", "sha256": "MISSING", "role": role})
            continue
        rows.append({"category": role, "relative_path": rel, "bytes": p.stat().st_size,
                     "sha256": sha256(p), "role": role})
        seen.add(rel)
    for role, rel_dir in DIRS:
        d = ROOT / rel_dir
        for p in sorted(d.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(ROOT).as_posix()
            if rel in seen:
                continue
            rows.append({"category": role, "relative_path": rel, "bytes": p.stat().st_size,
                         "sha256": sha256(p), "role": role})
            seen.add(rel)
    for p in sorted((ROOT / SCRIPT_DIR).glob("phase15_*")):
        if p.is_file():
            rel = p.relative_to(ROOT).as_posix()
            if rel not in seen:
                rows.append({"category": "code", "relative_path": rel, "bytes": p.stat().st_size,
                             "sha256": sha256(p), "role": "code"})
                seen.add(rel)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["category", "relative_path", "bytes", "sha256", "role"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
