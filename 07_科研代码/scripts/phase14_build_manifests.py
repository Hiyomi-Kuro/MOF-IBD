#!/usr/bin/env python3
"""Phase 14 - build the input/source SHA-256 manifest.

Hashes every Phase 14 evidence input/output that lives inside the project.
External binaries (WSL /opt) are recorded in Phase14_软件与资源状态.csv.
"""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "00_项目管理/Phase14_输入来源与SHA256.csv"

FILES = [
    # --- literature / source ---
    ("literature", "Pan 2025 main text", "01_科研文献/Phase12_补充资料/MD/papers/pdf/Pan_2025_MOF808_ion_uptake_force_field_10.1039-d5sc01596k.pdf"),
    ("literature", "Pan 2025 SI", "01_科研文献/Phase12_补充资料/MD/supporting_information/Pan_2025_MOF808_ion_uptake_SI_10.1039-d5sc01596k.pdf"),
    ("literature", "Ohshima 2026 SI", "01_科研文献/Phase13_公开资料/Ohshima2026/Ohshima2026_SI_ao5c12120_si_001.pdf"),
    # --- author repository files ---
    ("author_repo", "in.mof_water", "01_科研文献/Phase13_公开资料/Paesani_MOF808_DataRepository/MOF-808/updated_parameters_2025/inputs/in.mof_water"),
    ("author_repo", "mbx.json", "01_科研文献/Phase13_公开资料/Paesani_MOF808_DataRepository/MOF-808/updated_parameters_2025/inputs/mbx.json"),
    ("author_repo", "mof808_1040wat.data", "01_科研文献/Phase13_公开资料/Paesani_MOF808_DataRepository/MOF-808/updated_parameters_2025/structure/mof808_1040wat.data"),
    ("author_repo", "PAIR_COEFFICIENTS", "01_科研文献/Phase13_公开资料/Paesani_MOF808_DataRepository/MOF-808/updated_parameters_2025/force_field/PAIR_COEFFICIENTS"),
    ("author_repo", "coefficients", "01_科研文献/Phase13_公开资料/Paesani_MOF808_DataRepository/MOF-808/updated_parameters_2025/force_field/coefficients"),
    ("author_repo", "Yang 2021 Model I CIF", "04_MOF_MCOF/结构文件/V9_来源派生结构/Yang2021_SI原始CIF/SI-structures/01 periodic MOF-808 models/I.cif"),
    # --- frozen MD inputs ---
    ("frozen_input", "Phase13 fixed hydrated data", "05_载药计算/Phase13_Pan2025_MD基准复现/00_inputs/mof808_1040wat_fixed.data"),
    ("frozen_input", "Phase13 hydrated pair coeff", "05_载药计算/Phase13_Pan2025_MD基准复现/00_inputs/pair_coeff_hydrated_tip4pew.dat"),
    ("frozen_input", "Phase13 20 ps equilibrated frame", "05_载药计算/Phase14_TIP4PEw_MD/00_inputs/equilibrated_20ps.data"),
    ("frozen_input", "production template", "05_载药计算/Phase14_TIP4PEw_MD/00_inputs/in.production_template"),
    ("production", "seed 2026120801 input", "05_载药计算/Phase14_TIP4PEw_MD/seed2026120801/in.production"),
    ("production", "seed 2026120802 input", "05_载药计算/Phase14_TIP4PEw_MD/seed2026120802/in.production"),
    ("production", "seed 2026120803 input", "05_载药计算/Phase14_TIP4PEw_MD/seed2026120803/in.production"),
    ("production", "seed 1 log", "05_载药计算/Phase14_TIP4PEw_MD/seed2026120801/log.lammps"),
    # --- UPA ---
    ("upa_input", "3 protomer conformers SDF", "03_UPA分子研究/高级构象分析/UPA_3_modeled_protomers_low_energy_MMFF94s.sdf"),
    ("upa_input", "neutral reference SDF", "03_UPA分子研究/UPA_neutral_free_base_lowest_MMFF94s.sdf"),
    ("upa_output", "microstate identity", "03_UPA分子研究/Phase14_UPA_ForceField/microstate_identity.json"),
    ("upa_output", "conformer energies", "03_UPA分子研究/Phase14_UPA_ForceField/conformer_energies.csv"),
    ("upa_output", "atom mapping", "03_UPA分子研究/Phase14_UPA_ForceField/atom_mapping.csv"),
    ("upa_output", "parameterization gap audit", "03_UPA分子研究/Phase14_UPA_ForceField/parameterization_gap_audit.json"),
    # --- Zr6 / CP2K ---
    ("zr6_output", "Model I structure audit", "04_MOF_MCOF/Phase14_Zr6_DFT/modelI_structure_audit.json"),
    ("zr6_output", "T1 cluster xyz", "04_MOF_MCOF/Phase14_Zr6_DFT/T1_cluster.xyz"),
    ("zr6_output", "T1 build record", "04_MOF_MCOF/Phase14_Zr6_DFT/T1_cluster_build.json"),
    ("zr6_output", "T1 validation", "04_MOF_MCOF/Phase14_Zr6_DFT/T1_cluster_validation.json"),
    ("zr6_output", "T1 CP2K input", "04_MOF_MCOF/Phase14_Zr6_DFT/T1_diag_pbesol_d3.inp"),
    ("zr6_output", "T1 100 Ry diagnostic output", "04_MOF_MCOF/Phase14_Zr6_DFT/run01_T1_diag/T1_diag_analytic.out"),
    ("zr6_output", "T1 50 Ry converged diagnostic", "04_MOF_MCOF/Phase14_Zr6_DFT/run01_T1_diag/T1_diag_50Ry.out"),
    # --- MBX ---
    ("mbx_output", "3-water NVE log", "05_载药计算/Phase14_Mbpol_MBX/run01_water3_nve/log.lammps"),
    ("mbx_output", "3-water NVE drift", "05_载药计算/Phase14_Mbpol_MBX/run01_water3_nve/nve_energy_drift.json"),
    ("mbx_output", "MOF-808 1040-water smoke log", "05_载药计算/Phase14_Mbpol_MBX/run02_mof_water_smoke/log20.lammps"),
    # --- Ohshima ---
    ("ohshima_output", "SI parameter transcription", "05_载药计算/Phase14_Ohshima_CMC_GCMC/ohshima_SI_parameter_transcription.csv"),
    ("ohshima_output", "input gap audit", "05_载药计算/Phase14_Ohshima_CMC_GCMC/ohshima_input_gap_audit.json"),
    ("ohshima_output", "RASPA methane box output", "05_载药计算/Phase14_Ohshima_CMC_GCMC/run00_raspa_official_tests/ex1_completed/Output/System_0/output_Box_1.1.1_300.000000_0.data"),
    ("ohshima_output", "RASPA methane/MFI output", "05_载药计算/Phase14_Ohshima_CMC_GCMC/run00_raspa_official_tests/ex7_completed/Output/System_0/output_MFI_SI_2.2.2_300.000000_100000.data"),
]


EXTRA = [
    ("production", "seed chain status", "05_载药计算/Phase14_TIP4PEw_MD/run_all_seeds.status"),
    ("production", "seed 2 log", "05_载药计算/Phase14_TIP4PEw_MD/seed2026120802/log.lammps"),
    ("production", "seed 3 log", "05_载药计算/Phase14_TIP4PEw_MD/seed2026120803/log.lammps"),
    ("production", "cross-seed statistics", "05_载药计算/Phase14_TIP4PEw_MD/analysis/phase14_md_statistics.json"),
    ("document", "Phase 14 execution report", "99_执行报告/Phase14_计算推进与UPA参数化执行报告.md"),
    ("document", "Phase 14 gate matrix", "00_项目管理/Phase14_计算推进与门控矩阵.md"),
    ("document", "Phase 14 hardware audit", "00_项目管理/Phase14_硬件资源与软件环境审计.md"),
    ("document", "Phase 14 software/resource status", "00_项目管理/Phase14_软件与资源状态.csv"),
    ("document", "Phase 14 software lock", "00_项目管理/Phase14_软件版本与环境锁定.csv"),
    ("document", "UPA report", "03_UPA分子研究/Phase14_UPA三种微观态力场参数化报告.md"),
    ("document", "Zr6 report", "04_MOF_MCOF/Phase14_Zr6节点簇模型审计与DFT解阻报告.md"),
    ("document", "TIP4P-Ew report", "05_载药计算/Phase14_TIP4PEw多种子基准复现.md"),
    ("document", "MBX report", "05_载药计算/Phase14_Mbpol_MBX复现报告.md"),
    ("document", "Ohshima report", "05_载药计算/Phase14_Ohshima_CMC_GCMC输入解阻报告.md"),
    ("document", "root README", "README.md"),
    ("document", "research navigation", "00_项目管理/研究资料导航_2026-10-27.md"),
    ("script", "Zr6 model audit", "07_科研代码/scripts/phase14_zr6_model_audit.py"),
    ("script", "T1 builder", "07_科研代码/scripts/phase14_build_T1_cluster.py"),
    ("script", "T1 validator", "07_科研代码/scripts/phase14_validate_T1_cluster.py"),
    ("script", "T1 CP2K input", "07_科研代码/scripts/phase14_make_T1_cp2k_input.py"),
    ("script", "UPA audit", "07_科研代码/scripts/phase14_upa_microstate_audit.py"),
    ("script", "MD analysis", "07_科研代码/scripts/phase14_md_analysis.py"),
    ("script", "MBX NVE analysis", "07_科研代码/scripts/phase14_mbx_nve_analysis.py"),
    ("script", "water3 data", "07_科研代码/scripts/phase14_make_water3_data.py"),
    ("script", "Ohshima audit", "07_科研代码/scripts/phase14_ohshima_parameter_audit.py"),
    ("script", "manifest builder", "07_科研代码/scripts/phase14_build_manifests.py"),
    ("script", "UPA neutral SDF", "03_UPA分子研究/Phase14_UPA_ForceField/UPA_neutral_explicitH.sdf"),
    ("script", "UPA N9 SDF", "03_UPA分子研究/Phase14_UPA_ForceField/UPA_cation_1_explicitH.sdf"),
    ("script", "UPA N17 SDF", "03_UPA分子研究/Phase14_UPA_ForceField/UPA_cation_2_explicitH.sdf"),
]
FILES += EXTRA


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    rows = []
    for category, label, rel in FILES:
        p = ROOT / rel
        if p.exists():
            rows.append(
                {
                    "category": category,
                    "label": label,
                    "relative_path": rel,
                    "bytes": p.stat().st_size,
                    "sha256": sha256(p),
                    "status": "PRESENT",
                }
            )
        else:
            rows.append(
                {
                    "category": category,
                    "label": label,
                    "relative_path": rel,
                    "bytes": "",
                    "sha256": "",
                    "status": "MISSING_OR_NOT_YET_PRODUCED",
                }
            )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {OUT} ({len(rows)} rows, {sum(1 for r in rows if r['status']=='PRESENT')} present)")


if __name__ == "__main__":
    main()
