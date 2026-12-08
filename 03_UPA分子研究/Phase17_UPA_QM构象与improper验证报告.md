# Phase 17｜UPA QM 构象与 improper 验证报告

**日期：** 2026-12-08  
**对象：** Upadacitinib（UPA，PubChem CID 58557659）Neutral / N9⁺（N17⁺ 仅探索性）  
**状态：** **`QM_REFERENCE_PENDING` / `NOT_EXECUTED`**  
**证据标签：** `MODEL_ONLY`；无湿实验

---

## 1. 一句话结论

Phase 17 完成了 UPA 的**分子身份、原子映射、代表构象选择、CP2K 作业包和 improper 优先验证协议**，但**没有运行任何 QM**：本机 Windows 无 CP2K/xtb/ORCA/Psi4/sqm；Phase 16 使用的 CP2K 位于 WSL，而本阶段 WSL 无法启动（`VM_E_INVALID_STATE`）。因此：

- UPA Neutral / N9⁺ 的**独立 QM 构象尚未获得**；
- improper 的 **QM 参考势能曲线尚未获得**；
- 现有 GAFF2 improper 仍为 `PARTIAL`；
- 不能写“QM 验证通过”。

已完成的是可复现的**输入与方法学**，不是结果。

---

## 2. 软件探测

脚本：`07_科研代码/scripts/phase17_upa_qm_readiness.py`  
输出：`03_UPA分子研究/Phase17_UPA_QM/software_probe.json`

| 程序 | Windows PATH | 备注 |
|---|---|---|
| CP2K | **无** | Phase 16 仅在 WSL `/opt/micromamba/envs/cp2k/bin/cp2k.popt` |
| xtb / ORCA / Psi4 / sqm | **无** | 不能做半经验/DFT 替代 |
| AmberTools（antechamber/tleap/parmchk2/sander） | **无** | 仅在 WSL；当前不可达 |
| WSL `Ubuntu-24.04` | **启动失败** | `Wsl/Service/CreateInstance/CreateVm/ConfigureGpu/HCS/VM_E_INVALID_STATE` |

**结论：** 本阶段不能执行 QM，也不能重新生成 AM1-BCC 电荷。作业包状态为 `NOT_SUBMITTED` / `NOT_EXECUTED`。

---

## 3. 分子身份与原子映射

### 3.1 身份

| 项 | Neutral | N9⁺ |
|---|---|---|
| 分子式 | C17H19F3N6O | C17H20F3N6O⁺ |
| 原子数（SDF / mol2） | 46 / 46 | 47 / 47 |
| 净形式电荷 | 0 | +1 |
| 元素顺序（SDF ↔ mol2） | 1:1 | 1:1 |
| 芳环 | 5/5/6 稠合 + 1 个非芳香 5 元环 | 同左 |

### 3.2 关键位点

| 位点 | mol2 名称 | mol2 索引 | Neutral | N9⁺ |
|---|---|---:|---|---|
| N9（咪唑 N） | **N3** | **18** | `nd`，无 H，受体 | `na`，有 H43，供体 |
| N17（吡嗪 N） | **N4** | **21** | `nd`，无 H，受体 | `nd`，无 H，受体 |
| 酰胺 N | N2 | 8 | `ns`，有 H9 | 同左 |
| 羰基 O | O1 | 7 | `o` | 同左 |

- 没有把 PubChem 编号、SDF 0-based 索引和 mol2 1-based 索引混用；本报告同时给出化学位点与 mol2 名称/索引。
- N9⁺ 的 N3 已质子化，不能仍按中性吡啶型氮处理为受体。

### 3.3 平面性描述符（MMFF94s 几何，不是 QM）

| 项 | Neutral | N9⁺ |
|---|---:|---:|
| 酰胺 C5–O1–N1–N2 平面最大偏差 / Å | 0.0029 | 0.0127 |
| 稠合环原子（1-based） | 19, 22, 26, 27 | 同左 |
| 芳环 | 5/5/6 芳香 | 同左 |

这些是输入构象的几何描述，不是 QM 优化后的平面性结论。

---

## 4. 代表构象与 QM 作业包

### 4.1 构象来源

- Phase 15 ETKDGv3 3×100 采样：Neutral 49 个不同几何 / 26 个 0.5 Å 簇；N9⁺ 34 / 18；N17⁺ 39 / 23。
- Phase 17 每个主要微观态取 **5 个**代表构象（representative SDF 的前 5 个簇），不只取最低 MMFF94s。
- 这些是 **MMFF94s** 构象；相对能量是 MMFF94s，不是 QM。

### 4.2 作业包内容

目录：`03_UPA分子研究/Phase17_UPA_QM/`

| 文件 | 内容 |
|---|---|
| `conformer_manifest.csv` | 10 个构象（Neutral 5 + N9⁺ 5），电荷/多重度/坐标 SHA/输入路径 |
| `coordinates/` | 中心化 XYZ |
| `inputs/` | 每个构象 `_sp`（单点）与 `_opt`（几何优化）CP2K 输入 |
| `slurm/upa_conformer_jobs.slurm` | 数组作业模板，**未提交** |
| `improper_qm_priority.csv` | 27 行（3 态 × 9 项）优先 improper |
| `improper_qm_scan_protocol.md` | 约束扫描协议 |
| `charge_original_vs_normalized.csv` | 原始与归一化电荷逐原子对照 |

CP2K 输入沿用 Phase 16 方法：PBEsol、`DFTD3(BJ)` 请求、TZV2P-MOLOPT-GTH、GTH-PBE 赝势、250 Ry、REL_CUTOFF 80、EPS_SCF 1e-6、30 Å 盒、`PERIODIC NONE`、`PSOLVER ANALYTIC`。**未运行**，因此不能声称这些设置对该分子已收敛。

### 4.3 为什么没有直接给“相对能量”

QM 相对构象能需要：

1. 每个构象 QM 几何优化；
2. 频率确认（无真虚频）；
3. 单点高水平能量或热校正；
4. SCF 收敛与电子态检查。

本阶段只有 MMFF94s 几何和输入，**没有 QM 能量**。

---

## 5. Improper 参数：真正需要优先验证的项

Phase 16 已定位：每态 13 个 improper 中 **12 个通用回退 + 1 个 specific analog**；本阶段不重复该计数，只整理优先验证对象。

| 优先级 | 中心/项 | 化学含义 | 当前 GAFF2 |
|---|---|---|---|
| 高 | 酰胺 C5 的 `X–X–c–o`（`n-ns-c-o`，K=10.5） | 酰胺羰基平面 | 通用回退，penalty 6 |
| 高 | 稠合芳环 `X–X–cc–X` / `X–X–cd–X`（C10/C11/C12/C14/C17 等，K=10.5） | 5/6 稠合环平面性 | 通用回退，penalty 9 |
| 中 | N9⁺ 咪唑 N–H 平面（N3，K=1.1） | 质子化 N–H out-of-plane | 通用回退，penalty 6 |
| 中 | N17⁺ 吡嗪 N–H 平面（N4，K=1.1，探索性） | 探索性 | 通用回退 |
| 中低 | 吡咯 N5 `cc-cd-na-hn`（K=1.1） | 吡咯 N–H | 通用 |
| 低 | N1、N6 default；N2 specific analog | — | 低优先级 |

**共 27 行（3 态 × 9 项）**，见 `improper_qm_priority.csv`。

### 5.1 QM 验证协议（未执行）

1. 对每个优先项做 QM 约束扫描：固定 out-of-plane 坐标/二面角，其余优化；0–30°，5° 步长；
2. 用同一 PBEsol-D3(BJ)/TZV2P 方法；
3. 从 `frcmod` 读取 K、phase、pn，计算同一坐标的 GAFF2 improper 能量；
4. 比较曲线形状、曲率、零点；
5. 若通用项不能重现 QM 趋势：记录具体项，建立独立候选参数（新文件、新 SHA），**不覆盖原始 frcmod**；
6. 不为了“更好看的平面结构”任意提高 K。

**本阶段没有运行任何扫描。**

---

## 6. C16/C17 原子类型

- 保留原始 `cd`（C16）/ `cc`（C17）类型；
- Phase 16 已证明这是稠合 5/6 氮杂芳环的通用启发式歧义（imidazo[1,2-a]pyridine 同样出现）；
- 本阶段**没有**建立替代类型拓扑，也**没有** QM 参考；
- 仍标 **`ATOMTYPE_UNVERIFIED`**；
- 不凭 antechamber warning 手工改类型。

---

## 7. 判定

| 问题 | 判定 |
|---|---|
| Neutral 的独立 QM 构象是否稳定？ | **未计算**（`QM_REFERENCE_PENDING`） |
| N9⁺ 的独立 QM 构象是否稳定？ | **未计算** |
| 分子身份与 N9/N17 映射是否核对？ | **是**（N9=N3 idx18；N17=N4 idx21） |
| 是否建立 3–5 个代表构象的 QM 输入？ | **是**（每态 5 个，共 10 个） |
| improper 是否 QM 验证？ | **否**；只有优先级与协议 |
| C16/C17 是否解决？ | **否**；`ATOMTYPE_UNVERIFIED` |
| 是否可用于纯 QM UPA–Zr6？ | 分子身份/核坐标/电子态已核对；**但当前无 QM 运行时** |
| 是否可用于生产级 GAFF2？ | **否**（`PARTIAL`） |

**可以声称：** “UPA Neutral/N9⁺ 的分子身份、质子化位点、原子映射与代表构象已核对；已建立 10 个构象的 CP2K 输入（每构象 sp+opt）与 improper 扫描协议。”

**不可以声称：** “UPA 已 QM 优化”、“UPA 构象相对能量已由 QM 确定”、“improper 已 QM 验证”、“C16/C17 已修正”。
