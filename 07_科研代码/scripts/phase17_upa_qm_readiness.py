#!/usr/bin/env python
"""Phase 17 UPA QM readiness: identity/mapping check + job package + charge audit.

Phase 16 established *why* the cationic AM1-BCC charge sums are 0.996/0.997
(sqm.out writes Mulliken charges with 3 decimals).  Phase 17 therefore does not
re-derive that finding.  It does three things that are actually possible in this
environment:

  1. verifies molecular identity, protonation-site atom mapping (N9 = mol2 N3,
     index 18; N17 = mol2 N4, index 21) and ring/amide descriptors;
  2. probes which QM programs actually exist (and records the result honestly);
  3. builds a conformer-resolved CP2K job package (3-5 low-energy conformers per
     main microstate), plus the improper-scan protocol.

If no QM runtime is available the job package stays NOT_SUBMITTED / NOT_EXECUTED.
No energy is reported from it.

Outputs: 03_UPA分子研究/Phase17_UPA_QM/
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors

from phase17_io import write_csv_retry, write_text_retry

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "03_UPA分子研究" / "Phase17_UPA_QM"
CONF = ROOT / "03_UPA分子研究" / "Phase15_UPA_Conformers"
FF = ROOT / "03_UPA分子研究" / "Phase15_UPA_ForceField"
P16FF = ROOT / "03_UPA分子研究" / "Phase16_UPA_ForceField"
DFT16 = ROOT / "04_MOF_MCOF" / "Phase16_DFT"

STATES = {
    "neutral": {"dir": "neutral", "charge": 0, "mult": 1, "mol2": "UPA_neutral_gaff2.mol2",
                "sdf": "UPA_neutral_representative_conformers.sdf",
                "lowest": "UPA_neutral_lowest_MMFF94s.sdf", "prefix": "UPA_neutral"},
    "N9_plus": {"dir": "N9_plus", "charge": 1, "mult": 1, "mol2": "UPA_N9_plus_gaff2.mol2",
                "sdf": "UPA_N9_plus_representative_conformers.sdf",
                "lowest": "UPA_N9_plus_lowest_MMFF94s.sdf", "prefix": "UPA_N9_plus"},
}
N_CONFORMERS = 5


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def parse_mol2(path: Path):
    atoms = []
    sec = None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("@<TRIPOS>"):
            sec = line.strip().split(">")[1]
            continue
        if sec == "ATOM" and line.strip():
            p = line.split()
            atoms.append({"index": int(p[0]), "name": p[1],
                          "xyz": np.array([float(p[2]), float(p[3]), float(p[4])]),
                          "type": p[5], "charge": float(p[8])})
    return atoms


def probe_software():
    names = ["cp2k", "cp2k.popt", "cp2k.psmp", "xtb", "orca", "psi4", "sqm",
             "antechamber", "tleap", "parmchk2", "sander"]
    found = {n: shutil.which(n) for n in names}
    wsl = {"command": "wsl -d Ubuntu-24.04 -- echo ok", "ok": False, "detail": ""}
    try:
        p = subprocess.run(["wsl", "-d", "Ubuntu-24.04", "--", "echo", "ok"],
                           capture_output=True, timeout=40)
        out = (p.stdout or b"").decode("utf-8", errors="replace")
        err = (p.stderr or b"").decode("utf-8", errors="replace")
        wsl["ok"] = p.returncode == 0 and "ok" in out
        wsl["returncode"] = p.returncode
        wsl["detail"] = (out + err)[:800]
    except Exception as exc:  # noqa: BLE001
        wsl["detail"] = f"{type(exc).__name__}: {exc}"[:800]
    return {"which": found, "any_qm_on_path": any(found[n] for n in
                                                  ["cp2k", "cp2k.popt", "cp2k.psmp", "xtb",
                                                   "orca", "psi4"]),
            "wsl": wsl}


def molecule_check(state: str, spec: dict):
    mol2 = parse_mol2(FF / spec["dir"] / spec["mol2"])
    sdf_text = (CONF / spec["sdf"]).read_text(encoding="utf-8")
    mols = []
    for block in sdf_text.split("$$$$"):
        block = block.lstrip("\r\n")
        if block.strip():
            m = Chem.MolFromMolBlock(block, removeHs=False, sanitize=True)
            if m is not None:
                mols.append(m)
    lowest = Chem.MolFromMolBlock((CONF / spec["lowest"]).read_text(encoding="utf-8"),
                                  removeHs=False, sanitize=True)
    if lowest is None:
        raise RuntimeError(f"cannot read {spec['lowest']}")
    # atom order SDF vs mol2
    # proper element-by-element mapping
    element_match = all(lowest.GetAtomWithIdx(i).GetSymbol() ==
                        "".join(ch for ch in mol2[i]["name"] if ch.isalpha())[0]
                        for i in range(len(mol2)))
    rings = []
    for ring in lowest.GetRingInfo().AtomRings():
        rings.append({"size": len(ring), "atoms": list(ring),
                      "aromatic": all(lowest.GetAtomWithIdx(i).GetIsAromatic() for i in ring)})
    ring_membership = {}
    for r in rings:
        for i in r["atoms"]:
            ring_membership.setdefault(i, []).append(r["size"])
    fused = sorted(i + 1 for i, sizes in ring_membership.items() if len(sizes) >= 2)
    # mapping of key nitrogens
    def atom(idx):
        a = lowest.GetAtomWithIdx(idx - 1)
        return {"mol2_index": idx, "mol2_name": mol2[idx - 1]["name"],
                "mol2_type": mol2[idx - 1]["type"], "element": a.GetSymbol(),
                "aromatic": a.GetIsAromatic(), "degree": a.GetDegree(),
                "n_H": sum(1 for n in a.GetNeighbors() if n.GetSymbol() == "H"),
                "ring_sizes": [len(r["atoms"]) for r in rings if idx - 1 in r["atoms"]]}
    # amide plane: C5-N2-C6-H9 torsion proxy via improper distance from plane
    def planarity(indices):
        pts = np.array([list(lowest.GetConformer().GetAtomPosition(i - 1)) for i in indices])
        centroid = pts.mean(axis=0)
        u, s, vt = np.linalg.svd(pts - centroid)
        normal = vt[2]
        return round(float(max(abs(np.dot(p - centroid, normal)) for p in pts)), 4), \
            [round(float(v), 4) for v in s]

    identity = {
        "formula": rdMolDescriptors.CalcMolFormula(lowest),
        "n_atoms_sdf": lowest.GetNumAtoms(),
        "n_atoms_mol2": len(mol2),
        "net_charge_sdf": Chem.GetFormalCharge(lowest),
        "target_charge": spec["charge"],
        "element_order_match": bool(element_match),
        "rings": rings,
        "N9_site": atom(18),
        "N17_site": atom(21),
        "amide_C5_O1_N1_N2_plane_dev_A": planarity([6, 7, 5, 8])[0],
        "fused_ring_atoms": fused,
    }
    conformers = []
    for k, mol in enumerate(mols[:N_CONFORMERS]):
        title = mol.GetProp("_Name") if mol.HasProp("_Name") else f"conf{k}"
        energy = None
        if "_E" in title:
            try:
                energy = float(title.split("_E")[-1])
            except ValueError:
                pass
        conf = mol.GetConformer()
        coords = np.array([list(conf.GetAtomPosition(i))
                           for i in range(mol.GetNumAtoms())])
        # centre for reproducibility of the QM box
        coords = coords - coords.mean(axis=0)
        lines = [f"{mol.GetAtomWithIdx(i).GetSymbol():<2} "
                 f"{coords[i, 0]:14.6f} {coords[i, 1]:14.6f} {coords[i, 2]:14.6f}"
                 for i in range(mol.GetNumAtoms())]
        xyz = "\n".join(lines) + "\n"
        conformers.append({"index": k + 1, "title": title, "mmff94s_energy": energy,
                           "n_atoms": mol.GetNumAtoms(), "coord_sha256": sha_bytes(xyz.encode()),
                           "coords": coords, "elements": [mol.GetAtomWithIdx(i).GetSymbol()
                                                          for i in range(mol.GetNumAtoms())]})
    return identity, conformers, mol2


def cp2k_input(template: Path, project: str, charge: int, mult: int,
               elements, coords, header: str, geo_opt: bool) -> str:
    text = template.read_text(encoding="utf-8")
    text = text.replace("PROJECT upa_neutral_energy", f"PROJECT {project}")
    text = text.replace("PROJECT upa_neutral_geo_opt", f"PROJECT {project}")
    text = text.replace("CHARGE 0", f"CHARGE {charge}")
    text = text.replace("MULTIPLICITY 1", f"MULTIPLICITY {mult}")
    coord_block = "    &COORD\n" + "\n".join(
        f"      {el:<2} {p[0]:14.6f} {p[1]:14.6f} {p[2]:14.6f}"
        for el, p in zip(elements, coords)) + "\n    &END COORD"
    start = text.index("    &COORD")
    end = text.index("    &END COORD") + len("    &END COORD")
    text = text[:start] + coord_block + text[end:]
    # replace the leading comment block
    first = text.index("&GLOBAL")
    text = header + "\n" + text[first:]
    if not geo_opt:
        # ENERGY template is fine as-is; GEO_OPT template keeps &MOTION
        pass
    return text


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "coordinates").mkdir(exist_ok=True)
    (OUT / "inputs").mkdir(exist_ok=True)
    (OUT / "slurm").mkdir(exist_ok=True)

    software = probe_software()

    state_reports = {}
    manifest_rows = []
    for state, spec in STATES.items():
        identity, conformers, mol2 = molecule_check(state, spec)
        charge_sum = round(sum(a["charge"] for a in mol2), 6)
        # point-charge dipole from mol2 (classical; not a QM dipole)
        com = np.average([a["xyz"] for a in mol2], axis=0)
        dip = sum(a["charge"] * (a["xyz"] - com) for a in mol2)
        dipole_D = round(float(np.linalg.norm(dip)) * 4.803204, 3)
        norm = json.loads((FF / spec["dir"] / "charge_normalization.json").read_text(encoding="utf-8"))
        normalized = [a["charge"] + norm["residual_per_atom"] for a in mol2]
        state_reports[state] = {
            "identity": identity,
            "mol2_charge_sum": charge_sum,
            "target_charge": spec["charge"],
            "charge_deviation": round(charge_sum - spec["charge"], 6),
            "normalized_charge_sum": round(sum(normalized), 6),
            "residual_per_atom": norm["residual_per_atom"],
            "point_charge_dipole_D": dipole_D,
            "dipole_boundary": "classical point-charge dipole from mol2 charges, not a QM dipole moment",
            "n_conformers_selected": len(conformers),
        }
        for c in conformers:
            xyz_path = OUT / "coordinates" / f"{spec['prefix']}_c{c['index']}.xyz"
            xyz_lines = [str(c["n_atoms"]), f"{c['title']} | MMFF94s {c['mmff94s_energy']} kcal/mol"]
            xyz_lines += [f"{el:<2} {p[0]:14.6f} {p[1]:14.6f} {p[2]:14.6f}"
                          for el, p in zip(c["elements"], c["coords"])]
            write_text_retry(xyz_path, "\n".join(xyz_lines) + "\n")
            header = (
                "# Phase 17 CP2K JOB PACKAGE - NOT EXECUTED\n"
                f"# Object : UPA {state} conformer c{c['index']} ({c['n_atoms']} atoms)\n"
                f"# Charge / multiplicity: {spec['charge']} / {spec['mult']}\n"
                f"# Coord  : {c['coord_sha256']}\n"
                f"# Source : {spec['sdf']} ({c['title']})\n"
                "# Geometry is an MMFF94s conformer; DFT optimisation is required before production energies.\n")
            for tag, tmpl, geo in (("sp", DFT16 / ("upa_neutral_energy.inp"), False),
                                   ("opt", DFT16 / ("upa_neutral_geo_opt.inp"), True)):
                project = f"upa_{state.lower()}_c{c['index']}_{tag}"
                inp = cp2k_input(tmpl, project, spec["charge"], spec["mult"],
                                 c["elements"], c["coords"], header, geo)
                write_text_retry(OUT / "inputs" / f"{project}.inp", inp)
            manifest_rows.append({
                "state": state, "conformer": c["index"], "title": c["title"],
                "mmff94s_energy_kcal_per_mol": c["mmff94s_energy"],
                "n_atoms": c["n_atoms"], "charge": spec["charge"], "multiplicity": spec["mult"],
                "coord_sha256": c["coord_sha256"],
                "sp_input": f"inputs/upa_{state.lower()}_c{c['index']}_sp.inp",
                "opt_input": f"inputs/upa_{state.lower()}_c{c['index']}_opt.inp",
            })

    write_csv_retry(OUT / "conformer_manifest.csv", manifest_rows)

    # improper priority inventory
    audit = json.loads((P16FF / "UPA_parameter_audit_phase16.json").read_text(encoding="utf-8"))
    priority = []
    for state, sd in audit["states"].items():
        for imp in sd["impropers"]:
            if imp["source_class"] == "SPECIFIC_ANALOG":
                continue
            names = imp["matches_atom_names"]
            center = imp["center_type"]
            if center in ("c", "cc", "cd") and float(imp["K"]) >= 10.0:
                priority.append({"state": state, "index": imp["index"], "types": imp["types"],
                                 "K": imp["K"], "matches": names,
                                 "chemical_meaning": "amide carbonyl plane" if center == "c"
                                 else "fused-ring out-of-plane"})
    write_csv_retry(OUT / "improper_qm_priority.csv", priority)

    # charge comparison CSV
    charge_rows = []
    for state, spec in STATES.items():
        mol2 = parse_mol2(FF / spec["dir"] / spec["mol2"])
        norm = json.loads((FF / spec["dir"] / "charge_normalization.json").read_text(encoding="utf-8"))
        for a in mol2:
            charge_rows.append({
                "state": state, "atom_index": a["index"], "atom_name": a["name"],
                "element": a["name"][0] if a["name"][0].isalpha() else "",
                "mol2_type": a["type"], "original_am1bcc_charge": a["charge"],
                "normalized_charge": round(a["charge"] + norm["residual_per_atom"], 8),
                "residual_added": norm["residual_per_atom"],
            })
    write_csv_retry(OUT / "charge_original_vs_normalized.csv", charge_rows)

    # slurm array template (not submitted)
    slurm = """#!/bin/bash
#SBATCH --job-name=upa_qm17
#SBATCH --array=0-9
#SBATCH --ntasks=8
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=08:00:00
# PHASE 17 JOB PACKAGE - NOT SUBMITTED
# Replace the module line with the target cluster's CP2K 2026.2 module.
module purge
module load cp2k/2026.2-openmpi
set -euo pipefail
mapfile -t INPUTS < <(ls inputs/*_sp.inp | sort)
INP="${INPUTS[$SLURM_ARRAY_TASK_ID]}"
sha256sum "$INP" > "$INP.sha256"
srun cp2k.psmp -i "$INP" -o "${INP%.inp}.out"
echo "exit_code=$?" > "${INP%.inp}.exit_code"
"""
    write_text_retry(OUT / "slurm" / "upa_conformer_jobs.slurm", slurm)

    protocol = """# Phase 17｜UPA improper / 平面性 QM 验证协议（未执行）

**状态：** `QM_REFERENCE_PENDING` / `NOT_EXECUTED`
**原因：** 本机当前没有可运行的 QM 程序（见 `software_probe.json`：CP2K 仅在 WSL 中，WSL 启动失败；无 xtb/ORCA/Psi4/sqm）。

## 1. 目标

用 QM 约束扫描给出以下自由度的参考势能曲线，再与 GAFF2 improper 的 MM 势能曲线比较：

1. 酰胺 C5 的 `X–X–c–o`（中心 C5，匹配 N1/O1/N2）；
2. 稠合芳环 `X–X–cc–X` / `X–X–cd–X`（中心 C10/C11/C12/C14/C17 等）；
3. N9⁺ 的咪唑 N–H 平面（中心 N3，K=1.1）；
4. N17⁺ 的吡嗪 N–H 平面（中心 N4，探索性）。

## 2. 方法

- 泛函：PBEsol-D3(BJ)，与主 DFT 方法一致；
- 基组：TZV2P-MOLOPT-GTH；GTH-PBE 赝势；
- CUTOFF 250 Ry（先用 200/250/300 Ry 做小分子收敛）；
- 盒子 30 Å，`PERIODIC NONE`，`PSOLVER ANALYTIC`；
- SCF 1e-6，MAX_SCF 100；先比较 smearing ON/OFF 与 HOMO-LUMO gap；
- 约束：固定被扫描的 out-of-plane 坐标（或二面角），其余原子优化；
- 扫描范围：0–30°，步长 5°；必要时 ±40°；
- 每个点记录：总能量、SCF 收敛、约束值、残余力、Mulliken 电荷。

## 3. 与 GAFF2 比较

- 从 `frcmod` 读取 K、phase、pn，按 GAFF2 improper 函数计算同一坐标下的 MM 能量；
- 比较曲线形状、曲率、零点位置；**不得**只比较一个点的能量；
- 若通用 improper 不能重现 QM 趋势，记录具体项，建立独立候选参数（新文件、新 SHA），不覆盖原 frcmod；
- 不得为了“更好看的平面结构”任意提高 K。

## 4. 输出（未来）

- `improper_QM_<state>_<term>.csv`：扫描坐标、QM 能量、MM 能量；
- 拟合报告与候选参数（若需要），标注 `CANDIDATE_PARAMETER`；
- 结论只能写“在该 QM 方法/模型下”，不能写成生产级力场验证。

**本阶段没有运行任何 QM 扫描。**
"""
    write_text_retry(OUT / "improper_qm_scan_protocol.md", protocol)

    readme = """# Phase 17｜UPA QM 作业包（未执行）

**状态：** `QM_REFERENCE_PENDING` / `NOT_EXECUTED`

本目录包含 UPA Neutral / N9⁺ 各 5 个 MMFF94s 代表构象的 CP2K 输入与 Slurm 模板。
它**不是** QM 结果，也没有提交到任何集群。

- `conformer_manifest.csv`：构象、电荷、多重度、坐标 SHA、输入路径；
- `coordinates/`：中心化后的 XYZ；
- `inputs/`：单点 (`_sp`) 与几何优化 (`_opt`) 输入；
- `slurm/upa_conformer_jobs.slurm`：数组作业模板（未提交）；
- `improper_qm_priority.csv`：优先验证的 improper 项；
- `improper_qm_scan_protocol.md`：约束扫描协议；
- `software_probe.json`：本机软件探测结果；
- `charge_original_vs_normalized.csv`：原始与归一化电荷逐原子对照。

## 边界

- MMFF94s 构象不是 QM 构象；`_sp` 输入只用于方法学 smoke/单点；
- 生产相对能量必须来自 QM 优化 + 频率；
- 输入中的电荷/多重度已按微观态设置（Neutral 0/1，N9⁺ +1/1）；
- 没有 QM 运行时，不得填写任何“QM 能量”或“QM 验证通过”。
"""
    write_text_retry(OUT / "README.md", readme)

    summary = {
        "status": "QM_REFERENCE_PENDING",
        "execution": "NOT_EXECUTED",
        "reason": ("No QM runtime available in this environment: CP2K was only inside "
                   "WSL and WSL fails to start; xtb/ORCA/Psi4/sqm are not installed on "
                   "Windows PATH."),
        "software_probe": software,
        "states": state_reports,
        "improper_priority_terms": len(priority),
        "n_conformer_inputs": len(manifest_rows),
        "job_package": "03_UPA分子研究/Phase17_UPA_QM/",
        "not_claimed": ["QM optimised UPA geometry", "QM relative conformer energies",
                        "QM-validated impropers", "production force field"],
        "boundary": ("This is a reproducible job package, not a calculation. The Phase 16 "
                     "charge root cause is not re-derived; only the precision consequence is "
                     "quantified per atom."),
    }
    write_text_retry(OUT / "software_probe.json", json.dumps(software, indent=2, ensure_ascii=False))
    write_text_retry(OUT / "qm_readiness_summary.json", json.dumps(summary, indent=2, ensure_ascii=False))
    print(json.dumps({
        "status": summary["status"],
        "any_qm_on_path": software["any_qm_on_path"],
        "wsl_ok": software["wsl"]["ok"],
        "n_conformer_inputs": len(manifest_rows),
        "improper_priority_terms": len(priority),
        "states": {k: {"formula": v["identity"]["formula"],
                       "N9": v["identity"]["N9_site"]["mol2_name"],
                       "N17": v["identity"]["N17_site"]["mol2_name"],
                       "charge_sum": v["mol2_charge_sum"],
                       "dipole_D": v["point_charge_dipole_D"]}
                   for k, v in state_reports.items()},
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
