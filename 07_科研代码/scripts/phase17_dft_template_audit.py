#!/usr/bin/env python
"""Phase 17 audit of the CP2K production templates.

Reads every `*.inp` in Phase16_DFT and Phase17_DFT and extracts the settings that
must be identical across a host/guest/complex interaction-energy set.  It cannot
verify basis/potential/D3 parameter files without a CP2K data directory, so those
checks are reported as NOT_VERIFIABLE_WITHOUT_CP2K_DATA rather than PASS.

Nothing is executed: this is a static audit plus a convergence plan.

Outputs: 04_MOF_MCOF/Phase17_DFT/
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

from phase17_io import write_csv_retry, write_text_retry

ROOT = Path(__file__).resolve().parents[2]
P16 = ROOT / "04_MOF_MCOF" / "Phase16_DFT"
OUT = ROOT / "04_MOF_MCOF" / "Phase17_DFT"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_inp(path: Path):
    text = path.read_text(encoding="utf-8", errors="replace")
    flat = re.sub(r"#.*", "", text)
    def one(pattern, default=None):
        m = re.search(pattern, flat, flags=re.IGNORECASE)
        return m.group(1).strip() if m else default
    kinds = {}
    for m in re.finditer(r"&KIND\s+(\S+)(.*?)&END\s+KIND", flat, flags=re.IGNORECASE | re.DOTALL):
        el, body = m.group(1), m.group(2)
        kinds[el] = {
            "basis": (re.search(r"BASIS_SET\s+(\S+)", body, re.I) or [None, None])[1]
            if re.search(r"BASIS_SET\s+(\S+)", body, re.I) else None,
            "potential": (re.search(r"POTENTIAL\s+(\S+)", body, re.I) or [None, None])[1]
            if re.search(r"POTENTIAL\s+(\S+)", body, re.I) else None,
        }
    n_atoms = len(re.findall(r"^\s*(?:H|C|N|O|F|Zr)\s+[-0-9.]+\s+[-0-9.]+\s+[-0-9.]+\s*$",
                             flat, flags=re.MULTILINE))
    return {
        "file": str(path.relative_to(ROOT)).replace("\\", "/"),
        "sha256": sha(path),
        "project": one(r"PROJECT\s+(\S+)"),
        "run_type": one(r"RUN_TYPE\s+(\S+)"),
        "charge": int(one(r"\bCHARGE\s+(-?\d+)", "0")),
        "multiplicity": int(one(r"MULTIPLICITY\s+(\d+)", "1")),
        "cutoff_Ry": float(one(r"CUTOFF\s+([0-9.]+)", "nan")),
        "rel_cutoff_Ry": float(one(r"REL_CUTOFF\s+([0-9.]+)", "nan")),
        "ngrids": int(one(r"NGRIDS\s+(\d+)", "4")),
        "eps_scf": one(r"EPS_SCF\s+(\S+)"),
        "max_scf": int(one(r"MAX_SCF\s+(\d+)", "0")),
        "added_mos": int(one(r"ADDED_MOS\s+(\d+)", "0")),
        "smear": bool(re.search(r"&SMEAR\s+ON", flat, re.I)),
        "smear_method": one(r"METHOD\s+(FERMI_DIRAC|FERMI)"),
        "electronic_temperature_K": one(r"ELECTRONIC_TEMPERATURE\s+(\S+)"),
        "xc_block": ("PBEsol" if re.search(r"PARAMETRIZATION\s+PBEsol", flat, re.I)
                     else ("PBE" if re.search(r"&XC_FUNCTIONAL\s+PBE", flat, re.I) else "OTHER")),
        "vdw_type": one(r"TYPE\s+(DFTD3\(BJ\)|DFTD3)"),
        "reference_functional": one(r"REFERENCE_FUNCTIONAL\s+(\S+)"),
        "box_A": re.findall(r"ABC\s+([0-9.]+)\s+([0-9.]+)\s+([0-9.]+)", flat),
        "periodic": one(r"PERIODIC\s+(\S+)"),
        "psolver": one(r"PSOLVER\s+(\S+)"),
        "basis_files": re.findall(r"BASIS_SET_FILE_NAME\s+(\S+)", flat),
        "kinds": kinds,
        "n_coord_atoms": n_atoms,
    }


def consistent(records, key):
    def norm(v):
        if isinstance(v, list):
            return tuple(map(str, v))
        return v
    vals = {norm(r[key]) for r in records}
    return (len(vals) == 1), sorted(map(str, vals))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted(list(P16.glob("*.inp")) + list(OUT.glob("*.inp")))
    records = [parse_inp(p) for p in files]
    write_csv_retry(OUT / "template_settings_phase16.csv", records,
                    fieldnames=[k for k in records[0] if k not in ("kinds", "box_A")])

    groups = {
        "t1": [r for r in records if r["file"].startswith("04_MOF_MCOF/Phase16_DFT/t1_")],
        "upa": [r for r in records if r["file"].startswith("04_MOF_MCOF/Phase16_DFT/upa_")],
        "complex": [r for r in records if r["file"].startswith("04_MOF_MCOF/Phase16_DFT/complex_")],
    }
    checks = []
    for key in ("xc_block", "vdw_type", "reference_functional", "cutoff_Ry", "rel_cutoff_Ry",
                "eps_scf", "max_scf", "smear", "smear_method",
                "electronic_temperature_K", "periodic", "psolver", "ngrids"):
        for gname, recs in groups.items():
            if not recs:
                continue
            ok, vals = consistent(recs, key)
            checks.append({"scope": gname, "setting": key, "consistent": ok,
                           "values": ";".join(vals)})
    # host/guest/complex interaction set
    inter = [r for r in records if re.search(r"(t1_single_point|upa_neutral_energy|"
                                             r"upa_n9plus_energy|complex_neutral_single_point|"
                                             r"complex_n9plus_single_point)", r["file"])]
    for key in ("xc_block", "vdw_type", "reference_functional", "cutoff_Ry", "rel_cutoff_Ry",
                "eps_scf", "max_scf", "smear", "smear_method", "electronic_temperature_K",
                "periodic", "psolver", "box_A", "basis_files"):
        ok, vals = consistent(inter, key)
        checks.append({"scope": "interaction_set", "setting": key, "consistent": ok,
                       "values": " | ".join(vals)})
    # charge bookkeeping
    charge_book = []
    by_name = {r["file"].split("/")[-1]: r for r in records}
    pairs = [("complex_neutral_single_point.inp", "t1_single_point.inp", "upa_neutral_energy.inp", 0),
             ("complex_n9plus_single_point.inp", "t1_single_point.inp", "upa_n9plus_energy.inp", 1)]
    for c, h, g, expected in pairs:
        if c in by_name and h in by_name and g in by_name:
            rc, rh, rg = by_name[c], by_name[h], by_name[g]
            charge_book.append({
                "complex": c, "host": h, "guest": g,
                "complex_charge": rc["charge"], "host_charge": rh["charge"],
                "guest_charge": rg["charge"], "expected_complex_charge": expected,
                "sum_ok": rc["charge"] == rh["charge"] + rg["charge"] == expected,
                "multiplicities": f"{rc['multiplicity']}/{rh['multiplicity']}/{rg['multiplicity']}",
            })
    write_csv_retry(OUT / "template_consistency_checks.csv", checks)
    write_csv_retry(OUT / "interaction_charge_bookkeeping.csv", charge_book)

    unverified = []
    for r in records:
        unverified.append({
            "file": r["file"],
            "basis_file_contents": "NOT_VERIFIABLE_WITHOUT_CP2K_DATA",
            "potential_file_contents": "NOT_VERIFIABLE_WITHOUT_CP2K_DATA",
            "dftd3_dat_pbesol_parameters": "NOT_VERIFIABLE_WITHOUT_CP2K_DATA",
            "runtime_execution": "NOT_EXECUTED",
        })

    summary = {
        "status": "METHOD_DIAGNOSTIC_ONLY",
        "execution": "NOT_EXECUTED",
        "reason": ("No CP2K runtime is reachable: CP2K existed only in WSL and WSL fails "
                   "to start (CreateVm/ConfigureGpu/HCS/VM_E_INVALID_STATE); no Windows "
                   "CP2K binary."),
        "n_templates": len(records),
        "templates": records,
        "consistency_checks": checks,
        "charge_bookkeeping": charge_book,
        "unverified": unverified,
        "findings": [
            {"item": "XC", "status": "PBEsol_EXPLICIT",
             "note": "PBE + PARAMETRIZATION PBEsol in all production templates; Phase 16 "
                     "reproduced PBEsol bit-for-bit on water."},
            {"item": "D3", "status": "DFTD3(BJ)_REQUESTED",
             "note": "Templates request DFTD3(BJ). Phase 15 actually ran DFTD3 (zero "
                     "damping); the dftd3.dat entry for PBEsol cannot be inspected here."},
            {"item": "smearing", "status": "REVIEW_REQUIRED",
             "note": "Templates use SMEAR ON + FERMI_DIRAC 300 K + ADDED_MOS 20. For a "
                     "closed-shell d0 Zr(IV) cluster and a closed-shell UPA this may give "
                     "fractional occupations. Run OFF first; if ON, report occupations and "
                     "electronic entropy, and keep host/guest/complex identical."},
            {"item": "cutoff", "status": "NOT_CONVERGED",
             "note": "250 Ry is a template start, not a converged value. E_int convergence "
                     "must be tested, not just total energy."},
            {"item": "BSSE", "status": "NOT_IMPLEMENTED",
             "note": "CP2K 2026.2 counterpoise feasibility untested; TZVP/TZV2P sensitivity "
                     "required if ghost-basis counterpoise is unavailable."},
            {"item": "charge", "status": "BOOKKEEPING_CONSISTENT",
             "note": "Neutral complex 0 = 0 + 0; N9+ complex +1 = 0 + (+1). No counter-ion "
                     "is added to the finite cluster."},
        ],
        "boundary": ("Static audit only. No SCF, no optimisation, no frequency, no BSSE, "
                     "no E_int."),
    }
    write_text_retry(OUT / "template_audit.json", json.dumps(summary, indent=2, ensure_ascii=False))

    # convergence plan
    plan = []
    for cutoff in (200, 250, 300, 350):
        for rel in (60, 80, 100):
            for box in (35, 40, 45):
                plan.append({
                    "cutoff_Ry": cutoff, "rel_cutoff_Ry": rel, "box_A": box,
                    "basis": "TZV2P-MOLOPT-GTH / Zr TZV2P-MOLOPT-SR-GTH",
                    "xc": "PBEsol", "d3": "D3(BJ)", "eps_scf": "1e-6",
                    "target": "host / guest / complex at the same frozen geometry",
                    "priority": "core" if (cutoff in (200, 250, 300) and rel == 80 and box == 40)
                    else "sensitivity",
                })
    write_csv_retry(OUT / "convergence_plan.csv", plan)

    protocol = """# Phase 17｜UPA–Zr6 局部相互作用能协议（未执行）

**状态：** `NOT_EXECUTED`；`BLOCKED_BY_T1_CHEMISTRY_REVIEW` + `BLOCKED_BY_DFT_CONVERGENCE`

## 1. 定义

对每个构型，使用**同一冻结几何**计算三个单点：

```
E_int = E_complex - E_host(R_complex) - E_guest(R_complex)
ΔE_def = [E_host(R_complex) - E_host(R0)] + [E_guest(R_complex) - E_guest(R0)]
E_int_corrected = E_int + BSSE
```

- Host 与 guest 的坐标必须从复合物中直接提取，不能各自重新优化；
- 三者的 XC、D3、基组、赝势、CUTOFF、REL_CUTOFF、EPS_SCF、smearing、盒子、Poisson 必须完全一致；
- 净电荷：Neutral complex 0 = host 0 + guest 0；N9⁺ complex +1 = host 0 + guest +1；
- 有限簇不为了“电中性”而随意加反离子。

## 2. 收敛判据

- 200/250/300 Ry 的 E_int 变化 ≤0.5–1.0 kcal/mol；
- REL_CUTOFF 60/80/100 与盒子 35/40/45 Å 的 E_int 变化同量级；
- 基组 TZVP/TZV2P 的 E_int 变化必须报告；
- SCF 1e-6，必要时 1e-7；三者的 SCF 收敛与电子占据必须一致；
- 不满足则标记 `NOT_CONVERGED`，不得输出正式 E_int。

## 3. BSSE

- 优先：ghost-basis counterpoise（同一坐标、同一基组）；
- 若 CP2K 2026.2 不能可靠实施：做 TZVP/TZV2P 敏感性，并明确写“未做 BSSE 修正”；
- 不把未修正结果称为 BSSE-free。

## 4. 多构型

- 至少比较多个化学靶向姿态；
- 单个构型的 E_int 不是热力学平均；
- Neutral 与 N9⁺ 的差值不能解释为生理 pH 下的相对稳定性。

## 5. 解释边界

真空局部 E_int ≠ 水相吸附自由能 ≠ 周期材料吸附能 ≠ 载药量 ≠ 释放速率。
"""
    write_text_retry(OUT / "interaction_energy_protocol.md", protocol)

    smearing = """# Phase 17｜有限簇 smearing 决策（未执行）

Phase 16 模板使用 `&SMEAR ON` + `FERMI_DIRAC` 300 K + `ADDED_MOS 20`。本阶段无法运行
SCF，因此不能声称该设置合适。

## 决策顺序

1. 先用 `SMEAR OFF` 跑 T1 / UPA / complex；记录 SCF 步数、是否收敛、HOMO-LUMO gap；
2. 若 OFF 收敛且占据为整数（0/1），这是首选；
3. 若 OFF 不收敛，再开 `SMEAR ON`，但必须报告：
   - 每个自旋通道的占据数；
   - 电子熵项（`-TS`）与总能量；
   - 是否出现 0.01–0.99 的分数占据；
   - host / guest / complex 是否使用完全相同的 smearing 设置；
4. 不得为了让 SCF 收敛而默认保留 smearing；
5. 若使用 smearing，E_int 必须用同一 smearing 的 E_complex/E_host/E_guest，不能混用。

**本阶段没有运行任何 SCF，因此 smearing 仍是 `UNVERIFIED`。**
"""
    write_text_retry(OUT / "smearing_decision.md", smearing)

    d3 = """# Phase 17｜D3(BJ) 参数核实计划（未执行）

Phase 16 已证明 Phase 15 实际执行的是 `DFTD3`（零阻尼），不是 `DFTD3(BJ)`。Phase 17
模板写的是 `TYPE DFTD3(BJ)` + `REFERENCE_FUNCTIONAL PBEsol`，但**没有**在 CP2K 运行时
核实 `dftd3.dat` 中 PBEsol 的参数。

## 必须在 HPC 上核实

1. 打印 CP2K 版本与二进制 SHA；
2. 找到 `dftd3.dat`，确认 `PBEsol` 条目存在且 s6/s8/a1/a2 被读取；
3. 用同一小分子（水二聚体或甲烷二聚体）比较 `DFTD3` 与 `DFTD3(BJ)` 的色散能；
4. 记录 CP2K 输出中的 D3 设置块；
5. 若 PBEsol 条目缺失或参数不明确，不得声称 PBEsol-D3(BJ) 是可靠组合；
6. 保留 PBEsol-D3(0) 作为历史诊断对照，但必须标 `HISTORICAL_DIAGNOSTIC`。

**本阶段没有 CP2K 运行时，未核实。**
"""
    write_text_retry(OUT / "d3_verification_plan.md", d3)

    readme = """# Phase 17｜DFT 方法学与收敛性交付

**状态：** `METHOD_DIAGNOSTIC_ONLY`；本机 `BLOCKED_BY_MISSING_SOFTWARE`
（Phase 16 的 CP2K 在 WSL 中；本阶段 WSL 启动失败，Windows 无 CP2K）

## 内容

| 文件 | 内容 |
|---|---|
| `template_audit.json` | 对 Phase 16 全部 `.inp` 的静态审计与一致性检查 |
| `template_settings_phase16.csv` | 逐模板设置表 |
| `template_consistency_checks.csv` | 同组模板的一致性 |
| `interaction_charge_bookkeeping.csv` | host/guest/complex 电荷记账 |
| `convergence_plan.csv` | 200/250/300/350 Ry × REL_CUTOFF × 盒子 |
| `interaction_energy_protocol.md` | E_int / 形变能 / BSSE / 收敛判据 |
| `smearing_decision.md` | 有限簇 smearing 决策顺序 |
| `d3_verification_plan.md` | D3(BJ) 参数核实步骤 |

## 本阶段没有做

- 没有运行任何 CP2K SCF；
- 没有 200/250/300 Ry 收敛数据；
- 没有几何优化/频率；
- 没有 BSSE；
- 没有 E_int；
- 没有核实 `dftd3.dat`、基组或赝势文件内容。

因此 250 Ry / TZV2P / D3(BJ) 仍然只是**模板起点**，不是已收敛的生产参数。
"""
    write_text_retry(OUT / "README.md", readme)

    print(json.dumps({
        "n_templates": len(records),
        "consistency": checks,
        "charge_bookkeeping": charge_book,
        "status": summary["status"],
        "execution": summary["execution"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
