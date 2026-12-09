# Phase 18｜CP2K 输入完整性审计

**日期：** 2026-12-08  
**范围：** Phase 17 片段缺陷复现、Phase 18 生成器、元素/基组/赝势、坐标映射、电荷、设置一致性、静态验证器与运行时解析边界  
**结论：** **Phase 17 的 complex/host 输入经实际 CP2K 运行确认无法使用（`No &KIND section ... <ZR>`）；Phase 18 重新生成的 2 套片段输入、20 个 UPA 输入、7 组收敛变体与 2 个 HOMO/LUMO 补充输入通过静态完整性验证（11/11 套、`input_validation.json` PASS），Zr 基组/赝势已在真实数据文件与最小 Zr 体系中运行验证。**

---

## 1. 缺陷复现（真实运行，不是推断）

把 Phase 17 的 `neutral_A_carbonyl_c1_h6_r210/host.inp` 与 `complex.inp` 复制到
`.tmp/runs/2026-12-08/phase18/phase17_input_check/` 后直接运行 CP2K 2026.2：

| 输入 | 结果 | 关键输出 |
|---|---|---|
| Phase 17 host（84 原子，6 Zr） | **ABORT，exit 1** | `No &KIND section was possible to associate to the atomic kind <ZR>` |
| Phase 17 complex（130 原子，6 Zr） | **ABORT，exit 1** | 同上 |

输出 SHA-256：

| 文件 | SHA-256 |
|---|---|
| `p17_neutral_host.out` | `a3d69f6f…a3a23a6` |
| `p17_neutral_complex.out` | `7ee4e79b…30b35f` |

**判定：** Phase 17 的两套片段输入不是“只是没运行”，而是**在有 CP2K 的机器上也会立即失败**。Phase 17 的 `status = NOT_EXECUTED` 掩盖了这一层。

失败发生在输入解析阶段（`qs_kind_types.F:1767`），与内存、cutoff、盒子无关；因此不能用“资源不足”解释。

---

## 2. Phase 18 生成器

### 2.1 代码

| 文件 | 作用 |
|---|---|
| `07_科研代码/scripts/phase18_build_fragment_inputs.py` | 从 complex XYZ 生成 complex/host/guest 三件套；自动建立完整 KIND 表 |
| `07_科研代码/scripts/phase18_build_upa_inputs.py` | 重新生成 UPA 10 构象 ×（单点/优化）共 20 个输入，`SMEAR OFF` |
| `07_科研代码/scripts/phase18_validate_cp2k_inputs.py` | 独立静态验证器（重新解析输入并与原始 XYZ 对比） |
| `07_科研代码/scripts/phase18_run_cp2k.sh` | WSL/Linux 运行器；保存 `.out/.exit_code/.run.txt`，默认拒绝覆盖 |
| `07_科研代码/scripts/phase18_collect_cp2k.py` | 从真实输出提取能量/SCF/色散，不推断 E_int |

Phase 17 生成器与输入**未修改**。

### 2.2 元素表（与真实数据文件逐条核对）

| 元素 | Basis | Potential | 数据文件 |
|---|---|---|---|
| H | `TZV2P-MOLOPT-GTH` | `GTH-PBE-q1` | BASIS_MOLOPT |
| C | `TZV2P-MOLOPT-GTH` | `GTH-PBE-q4` | BASIS_MOLOPT |
| N | `TZV2P-MOLOPT-GTH` | `GTH-PBE-q5` | BASIS_MOLOPT |
| O | `TZV2P-MOLOPT-GTH` | `GTH-PBE-q6` | BASIS_MOLOPT |
| F | `TZV2P-MOLOPT-GTH` | `GTH-PBE-q7` | BASIS_MOLOPT |
| **Zr** | **`TZV2P-MOLOPT-SR-GTH`** | **`GTH-PBE-q12`** | **BASIS_MOLOPT_UCL** |

验证方式：`grep` 真实文件的条目（行号见 `Phase18_QM运行时与资源验证报告.md` §4.2），而不是只看模板文本。

### 2.3 坐标与映射

- complex 坐标：原始姿态 XYZ + **单一平移向量**（把 complex 包围盒中心平移到 45 Å 盒中心）；
- host = complex 的 **前 84 个原子**，guest = **其余原子**，都是原列表的切片，不重新居中、不旋转、不优化；
- 三件套使用同一平移向量；`atom_map.csv` 记录 `complex_index → fragment_index` 与平移后坐标；
- 生成时断言 `host + guest == complex`（逐元素、逐坐标）。

### 2.4 电荷记账

| 体系 | Host | Guest | Complex | 多重度 |
|---|---:|---:|---:|---:|
| Neutral | 0 | 0 | 0 | 1 |
| N9⁺ | 0 | +1 | +1 | 1 |

生成器强制 `complex = host + guest`；未添加任何反离子。

### 2.5 设置一致性

三件套与 UPA 输入统一为：

| 项 | 值 |
|---|---|
| XC | PBEsol |
| vdW | DFTD3(BJ)，REFERENCE_FUNCTIONAL PBEsol |
| 基组族 | TZV2P（可切换 TZVP；条目已核实） |
| CUTOFF / REL_CUTOFF | 250 / 80 Ry（UPA 与片段） |
| SCF | ATOMIC guess，EPS_SCF 1e-6，MAX_SCF 100，OUTER_SCF 10 |
| Smearing | **OFF**（不写 `&SMEAR`，不写 `ADDED_MOS`） |
| 盒子 | 45 Å（片段）/ 30 Å（UPA 孤立分子） |
| 周期性 | `PERIODIC NONE` + `PSOLVER ANALYTIC` |
| RUN_TYPE | `ENERGY`（片段与 UPA 单点）/ `GEO_OPT`（UPA 优化输入） |

---

## 3. 生成的输入

### 3.1 片段（45 Å，单点）

| 体系 | complex | host | guest | 公式 |
|---|---:|---:|---:|---|
| Neutral | 130 | 84 | 46 | host C18H28O32Zr6 + guest C17H19F3N6O |
| N9⁺ | 131 | 84 | 47 | host C18H28O32Zr6 + guest C17H20F3N6O |

路径：`04_MOF_MCOF/Phase18_DFT/fragments/<name>/`，每组含：

- `complex.inp` / `host.inp` / `guest.inp`
- `fragment_manifest.json`（源 XYZ SHA、平移、原子数、公式、电荷、设置哈希、文件 SHA、`execution = NOT_EXECUTED`）
- `atom_map.csv`（逐原子映射）

### 3.2 UPA（30 Å）

- `neutral` c1–c5：46 原子，charge 0
- `N9_plus` c1–c5：47 原子，charge +1
- 每个构象 `_energy.inp` 与 `_geo_opt.inp`，共 **20** 个
- 路径：`03_UPA分子研究/Phase18_UPA_QM/inputs/`
- 清单：`conformer_manifest_phase18.csv`、`upa_qm_input_summary.json`

---

## 4. 验证器检查项与结果

`phase18_validate_cp2k_inputs.py` 不信任生成器清单，而是：

1. 重新解析 `.inp` 文本（COORD、KIND、CELL、DFT、SCF、XC、PAIR_POTENTIAL、POISSON）；
2. 用 manifest 的平移向量把**原始 XYZ** 变换后逐原子比较（容差 2×10⁻⁵ Å）；
3. 比较 host + guest 是否逐原子等于 complex；
4. 检查每个元素都有 KIND、每个 KIND 的基组/赝势与参考表完全一致；
5. 检查 Zr 必须是 `TZV2P-MOLOPT-SR-GTH / GTH-PBE-q12`；
6. 检查三件套的 CUTOFF/REL_CUTOFF/XC/D3/SCF/smear/box/perioidic/poisson/run_type 完全一致；
7. 检查电荷/多重度与清单一致；
8. 用清单 SHA-256 检测输入与 `atom_map.csv` 是否被手改；
9. 若提供运行时探测 JSON，则确认每个 `(元素, 基组)` 与 `(元素, 赝势)` 条目真实存在；
10. 检查输入文本不包含 `E_int`，避免把输入当结果。

### 4.1 结果

`04_MOF_MCOF/Phase18_DFT/input_validation.json`（SHA-256 `db8f8118…606e4`）：

| 套 | 结果 |
|---|---|
| `neutral_A_carbonyl_c1_h6_r210` | **PASS** |
| `N9_plus_B_amideNH_c1_h79_r285` | **PASS** |
| `03_UPA分子研究/Phase18_UPA_QM/inputs`（20 个） | **PASS** |
| UPA 收敛变体 7 组（cutoff 200/300、rel 60/100、box 35/40、TZVP） | **PASS** |
| UPA HOMO/LUMO 补充输入（2 个） | **PASS** |
| 总体 | **PASS（11/11 套）** |

静态验证使用真实的 `Phase18_CP2K运行时探测.json`，因此“数据文件存在”是实际 grep 结果，不是模板推断。

### 4.2 静态验证 ≠ CP2K 官方解析

验证器是**自编写的语法子集解析**，不能冒充 CP2K 的 `input_parser`。真实解析证据分两层：

| 对象 | 真实 CP2K 解析 | 说明 |
|---|---|---|
| Phase 17 host/complex | **失败**（`<ZR>` 无 KIND） | 真实运行，exit 1 |
| Phase 18 水二聚体 / ZrO₂ | **通过**（ZrO₂ SCF 未收敛，但输入解析成功） | 真实运行 |
| Phase 18 UPA 输入 | **通过**（见 UPA 报告） | 真实运行 |
| Phase 18 84/130 原子片段 | **未运行** | 受 T1 审核与内存约束；只做静态验证 + KIND 表在 ZrO₂ 中运行验证 |

因此，**不能声称 84/130 原子片段已被 CP2K 实际解析通过**。它们的 Zr KIND 表本身已在 ZrO₂ 中证明可用，其余差异只有坐标数量。

---

## 5. 边界声明

- 已验证：元素完整性、Zr 基组/赝势、坐标映射、电荷、盒子与设置一致性、SHA、数据文件条目。
- 未验证：84/130 原子片段的实际 SCF、内存、收敛与能量；这些在 T1 人工审核通过前本来也不允许执行。
- 未修改 Phase 17 的任何输入、脚本或哈希清单。
- 未把静态验证写成“CP2K 已解析通过”。
