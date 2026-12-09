# Phase 18｜执行报告

**日期：** 2026-12-08  
**上游：** Phase 17 `CONDITIONAL_GO`  
**本阶段总体：** **`CONDITIONAL_GO`**（方法学与输入完整性推进；**不是**局部 QM 放行，**不是**生产 MD 放行）  
**证据标签：** `MODEL_ONLY`；**无湿实验**

---

## 1. 执行摘要

Phase 18 的核心目标是修复 Phase 17 的 CP2K 输入缺陷、建立可测试的输入完整性检查、恢复 QM 运行时，并在条件允许时推进 UPA 独立 QM 与首次 UPA–Zr6 局部相互作用能。

**实际结果：**

- **P0 完成**：Git/SHA/测试基线核对；**实际复现** Phase 17 的 `P0_CRITICAL_CP2K_MISSING_ZR_KIND`——complex/host 含 6 个 Zr 却没有 `&KIND Zr`，真实 CP2K 运行报 `No &KIND section was possible to associate to the atomic kind <ZR>`。
- **P1 完成**：新生成器按坐标自动建立全部元素 KIND；2 套片段（130/131 原子）、20 个 UPA 输入、7 组收敛变体与 2 个 HOMO/LUMO 补充输入通过 **11/11 套**静态完整性验证（元素、基组、赝势、坐标映射、电荷、盒子、XC/D3/SCF、SHA、数据文件条目）。
- **P2 部分完成**：WSL1 CP2K 2026.2 恢复运行；PBEsol-D3(BJ) 参数与色散能由实际输出确认；SMEAR OFF 收敛；UPA 总能量敏感性扫描完成（见 §6）；ZrO₂ 极小体系 SCF 未收敛；生产 E_int 收敛与 BSSE 未做。
- **P3 部分完成**：UPA Neutral/N9⁺ c1 单点已执行；**没有**几何优化、频率、HOMO/LUMO 或 improper QM 曲线。
- **P4 未通过**：T1 审核仍 10/10 `PENDING`，无签字。
- **P5 未执行**：**仍无 E_int**。
- **P6 未推进**：交叉项仍 `NO_GO`。
- **P7/P8 完成**：测试、门控、报告、SHA、导航。

**一句话：** 本阶段修好了“输入根本不能跑”的缺陷，并把运行时从“没有”恢复到“可跑小体系”，第一次得到 UPA 的真实 CP2K 单点与收敛数据；但没有 T1 签字，**仍然没有任何 UPA–Zr6 相互作用能**。

---

## 2. 基线

| 项 | 值 |
|---|---|
| Git HEAD | `7200682f260619fed361c01ce87a51c0bee4c365` = `origin/main` |
| 工作区（已跟踪） | 开始时无修改；交付时 README/AGENTS/导航更新（未提交） |
| Phase 15 SHA | **214/214** |
| Phase 16 SHA | 154/157（3 条 doc 为历史快照，预期） |
| Phase 17 SHA | **167/167** |
| 测试基线 | 131（130 通过、1 跳过） |
| portability | PASS 10 / FAIL 1（`__pycache__`，已知） |
| navigation | 333 链接 / 0 issues / 6 warnings |
| 湿实验 | **无** |

---

## 3. P0 / P1：输入缺陷与修复

### 3.1 缺陷复现

| 输入 | 真实运行结果 |
|---|---|
| Phase 17 neutral host（84 原子，6 Zr） | `No &KIND ... <ZR>`，exit 1 |
| Phase 17 neutral complex（130 原子，6 Zr） | 同上，exit 1 |

失败在输入解析阶段，与内存/cutoff 无关。Phase 17 的 `NOT_EXECUTED` 掩盖了“文件本身不可运行”。

### 3.2 修复

`07_科研代码/scripts/phase18_build_fragment_inputs.py`：

- 从坐标自动收集元素，生成完整 KIND；
- Zr 使用 `TZV2P-MOLOPT-SR-GTH` + `GTH-PBE-q12`（数据文件已核实）；
- host/guest 是 complex 的精确切片；单一平移向量；
- 三件套统一 45 Å、PBEsol-D3(BJ)、250/80 Ry、SMEAR OFF、PERIODIC NONE；
- 电荷 0/0/0 与 0/+1/+1。

### 3.3 验证

`phase18_validate_cp2k_inputs.py` 独立重解析输入并与原始 XYZ 对比：

| 套 | 结果 |
|---|---|
| Neutral 片段 | PASS |
| N9⁺ 片段 | PASS |
| UPA 主输入（20） | PASS |
| UPA 收敛变体（7 组） | PASS |
| UPA HOMO/LUMO 补充（2 个） | PASS |
| 总体 | **PASS（11/11）** |

边界：84/130 原子片段**未经 CP2K 实际解析**（T1 未签字），只验证 KIND 表在 ZrO₂ 中可用。不得把静态验证写成“CP2K 已解析通过”。

---

## 4. P2：运行时

| 项 | 结果 |
|---|---|
| Windows CP2K | 无 |
| WSL2 Ubuntu-24.04 | `ERROR_COMMITMENT_LIMIT` |
| WSL1 phase13-ubuntu | 可用 |
| CP2K | 2026.2（`a0be1089…d8e4`） |
| 初次失败 | `libtorch_cpu.so` 映射失败，根因提交内存耗尽（`igfxextN` 33 GB） |
| 处理 | 经用户授权终止该进程；恢复约 20 GB 提交内存 |
| 安装/重置 | **未做** |

---

## 5. P3：UPA 独立 QM

### 5.1 单点

| 体系 | 原子 | 电荷 | SCF | E_total / Ha | E_disp / Ha | 状态 |
|---|---:|---:|---:|---:|---:|---|
| Neutral c1 | 46 | 0 | 21 步 | −255.634644633647 | −0.027352412175 | **OK** |
| N9⁺ c1 | 47 | +1 | 20 步 | −255.996107627161 | −0.029606599078 | **OK** |

- 两者均为 144 价电子、闭壳层单重态；
- Mulliken：N9（原子 18）从 Neutral 的 −0.2749 变为 N9⁺ 的 +0.0146，符合质子化；N17（原子 21）仍为负（−0.1957）；
- **没有**几何优化、频率验证或 improper 曲线；
- HOMO/LUMO：见 §5.4。

### 5.2 总能量收敛性

| 变体 | Δ vs 250/80/30/TZV2P / kcal·mol⁻¹ |
|---|---:|
| CUTOFF 200 | −6.13 |
| CUTOFF 300 | +1.09 |
| REL_CUTOFF 60 | −0.000015 |
| REL_CUTOFF 100 | +0.000000013 |
| 盒子 35 Å | +2.68 |
| 盒子 40 Å | +1.66 |
| TZVP | +8.89 |

**判定：** REL_CUTOFF 收敛；CUTOFF 与盒子**未达到 1 kcal/mol 总能量收敛**，且盒子非单调；TZVP/TZV2P 差 8.89 kcal/mol。**250 Ry / 30 Å / TZV2P 不是 1 kcal/mol 级设置。**

### 5.3 Improper / 电荷 / 原子类型

- improper QM 扫描：**未执行**；GAFF2 仍 12 通用 + 1 specific；
- C16/C17：仍 `ATOMTYPE_UNVERIFIED`；
- AM1-BCC 原始/归一化两套保留；RESP 未建立。

### 5.4 HOMO/LUMO

补充输入（`&MO ON`，65–80 号轨道）已完成 Neutral 与 N9⁺：

| 项 | Neutral c1 | N9⁺ c1 |
|---|---:|---:|
| HOMO（72，occ 2） | −0.196163 Ha / −5.3379 eV | −0.304196 Ha / −8.2776 eV |
| LUMO（73，occ 0） | −0.083979 Ha / −2.2852 eV | −0.245361 Ha / −6.6766 eV |
| Gap | **0.112184 Ha / 3.0527 eV** | **0.058835 Ha / 1.6010 eV** |

两个 MO 单点的总能量与主单点一致到 10⁻¹³ Ha。Kohn–Sham gap 不是光学测量，也未做构象平均。

---

## 6. P2/P5：DFT 方法学与 E_int

### 6.1 PBEsol-D3(BJ)

水二聚体实测（同一几何、250 Ry、20 Å、SMEAR OFF）：

| 变体 | E_total / Ha | E_disp / Ha | SCF |
|---|---:|---:|---:|
| D3(BJ) | −34.30175783575952 | −0.00047285050476 | 11 |
| D3(0) | −34.30185609060636 | −0.00057110535159 | 11 |
| 无 D3 | −34.30128498525478 | — | 11 |

BJ 参数：s6=1.0000、a1=0.4466、s8=2.9491、a2=6.1742。三种设置的电子能一致到 10⁻¹⁴ Ha。**Phase 17 的“D3(BJ) 仅请求未核实”应修正为：方法层已实跑验证，生产体系仍未验证。**

### 6.2 SMEAR OFF

- 水二聚体 11 步、UPA Neutral 21 步、N9⁺ 20 步均收敛；
- 未使用 Fermi-Dirac、分数占据或电子熵；
- ZrO₂ 极小体系 100 步未收敛（电荷振荡），说明含 Zr 体系需要更稳健混合，不是 smearing 问题。

### 6.3 收敛与 BSSE

- UPA 总能量：REL_CUTOFF 收敛；CUTOFF/盒子未达 1 kcal/mol；TZVP 差 8.89；
- **E_int 收敛：`NOT_EVALUATED_FOR_E_INT`**（无获批片段）；
- `&BSSE` 必须配合 `RUN_TYPE BSSE`；水二聚体机制执行成功，得到 CP-corrected total energy −34.301587 Ha、BSSE-free interaction +0.005975 Ha（+3.75 kcal/mol，非氢键几何，仅机制测试）；
- **生产 UPA–Zr6 BSSE 未做**。

### 6.4 资源

UPA 单点 250 Ry / 30 Å 约 8 min（OMP=4）；盒子 40 Å 单点约 42 min；84/130 原子 45 Å 片段未运行（T1 + 内存）。

---

## 7. P4：T1 审核

- 10 项审核全部 `PENDING`；
- 无姓名、日期、签字、模型选择；
- 未执行任何 complex/host/guest QM；
- 状态：`BLOCKED_BY_T1_CHEMISTRY_REVIEW`。

模型选择规则（未使用）：仅 T1_acetate → 只做局部节点；仅 BTC-edge → 只在封端假设内；两者 → 独立计算组；均否 → 停止。

---

## 8. P6：交叉项

无新 QM 参考；仍 `NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD`。不得用 MM 对和拟合。

---

## 9. P7：测试与验收

| 项 | 结果 |
|---|---|
| 全量 unittest | **152 项：151 通过、1 跳过、0 失败**（Phase 17 为 131） |
| Phase 18 新增测试 | `test_phase18_inputs.py` 11 项 + `test_phase18_evidence.py` 10 项 = **21** |
| `check_portability.py` | **PASS 10 / WARN 0 / FAIL 1**（`vendor-hashes` 的 `__pycache__`，Phase 14 起已知，不重写旧哈希） |
| `validate_workspace_navigation.py` | **351 链接 / 0 issues / 6 个 `.tmp` archive warnings** |
| `phase18_validate_cp2k_inputs.py` | **PASS（11/11 套）** |
| Phase 15 SHA | **214/214** |
| Phase 16 SHA | 154/157（3 条 doc 历史快照，预期） |
| Phase 17 SHA | **167/167** |
| Phase 18 SHA | **146 行；verify 0 missing / 0 changed** |
| 失败运行保留 | 错误 `RUN_TYPE` 的 BSSE、wfn 中止、`MO` 语法失败、ZrO₂ 未收敛均在 `.tmp/runs/2026-12-08/phase18/` |

测试覆盖包括：Zr KIND 存在与基组/赝势正确、所有元素 KIND 完整、坐标与原始 XYZ 一致、host/guest 为精确子集、原子数/元素顺序/电荷、盒子与 XC/D3/SCF 一致、`NOT_EXECUTED` 不得写成已执行、无 E_int 时不得生成正式报告、T1 PENDING 时片段目录不得有 `.out`、失败输出必须保留。

---

## 10. P8：交付物

| # | 交付物 | 路径 |
|---:|---|---|
| 1 | 基线与遗留问题审计 | `00_项目管理/Phase18_基线与遗留问题审计.md` |
| 2 | QM 运行时与资源验证 | `00_项目管理/Phase18_QM运行时与资源验证报告.md` |
| 3 | 计算推进与门控矩阵 | `00_项目管理/Phase18_计算推进与门控矩阵.md` |
| 4 | CP2K 运行时探测 | `00_项目管理/Phase18_CP2K运行时探测.json` |
| 5 | CP2K 输入完整性审计 | `04_MOF_MCOF/Phase18_CP2K输入完整性审计.md` |
| 6 | DFT 方法学与收敛性 | `04_MOF_MCOF/Phase18_DFT方法学与收敛性报告.md` |
| 7 | UPA 独立 QM 与 improper | `03_UPA分子研究/Phase18_UPA独立QM与improper验证报告.md` |
| 8 | 本执行报告 | `99_执行报告/Phase18_执行报告.md` |
| 9 | 新增文件 SHA-256 | `00_项目管理/Phase18_新增文件SHA256.csv` |

**没有**生成 `05_载药计算/Phase18_UPA_Zr6首个局部QM相互作用报告.md`：因为 E_int 未执行，按任务要求“仅实际执行后生成”。

代码：`07_科研代码/scripts/phase18_*.py`、`phase18_run_cp2k.sh`；测试：`07_科研代码/tests/test_phase18_*.py`。

---

## 11. 20 个必答问题

| # | 问题 | 结论 | 证据（SHA-256） | 状态 / 限制 |
|---:|---|---|---|---|
| 1 | Phase 17 的 Zr KIND 缺失是否修复？ | **是**。新生成器为 complex/host 自动建立 `&KIND Zr`（TZV2P-MOLOPT-SR-GTH / GTH-PBE-q12） | `04_MOF_MCOF/Phase18_CP2K输入完整性审计.md`；`04_MOF_MCOF/Phase18_DFT/input_validation.json`（`db8f8118…606e4`） | 静态 PASS；84/130 原子片段未实际运行 |
| 2 | 原有两套片段输入是否确实无法直接运行？ | **是**。Phase 17 host/complex 真实 CP2K 运行均 `No &KIND section ... <ZR>`，exit 1 | `.tmp/runs/2026-12-08/phase18/phase17_input_check/p17_neutral_host.out`（`a3d69f6f…a3a23a6`）、`p17_neutral_complex.out`（`7ee4e79b…30b35f`） | 运行证据在 `.tmp`；正式报告已记录 |
| 3 | 新输入是否通过元素/基组/赝势/坐标完整性检查？ | **是**。2 套片段 + 20 个 UPA + 7 组变体 + 2 个补充，共 11/11 套 PASS | 同 #1；`phase18_validate_cp2k_inputs.py` | 静态解析不等于 CP2K 官方解析 |
| 4 | 当前是否有真实 CP2K 运行时？ | **是**。WSL1 `phase13-ubuntu` 中 CP2K 2026.2 可启动并完成多次 SCF | `00_项目管理/Phase18_CP2K运行时探测.json`（`62a05e38…c8b6e`） | 仅 WSL1；WSL2 仍无法启动 |
| 5 | CP2K 版本、MPI、数据文件是否齐全？ | **是**。2026.2（rev `7bdc449`），MPICH，BASIS_MOLOPT / UCL / GTH_POTENTIALS / dftd3.dat 齐全 | 探测 JSON §4；数据文件 SHA 见运行时报告 | 单 rank + OpenMP |
| 6 | PBEsol-D3(BJ) 是否经过实际运行验证？ | **是（方法层）**。水二聚体输出 a1=0.4466、s8=2.9491、a2=6.1742；Edisp=−0.0004728505 Ha | `method_validation/water_dimer_d3bj.out` | 生产 UPA–Zr6 未验证 |
| 7 | smearing OFF 是否能够收敛？ | **是**。水二聚体 11 步、UPA Neutral 21 步、N9⁺ 20 步 | 三个 `.out`；`cp2k_run_summary.csv` | ZrO₂ 100 步未收敛（混合问题） |
| 8 | 200/250/300 Ry 的 E_int 是否稳定？ | **无法回答：没有 E_int。** 总能量 250→300 差 1.09 kcal/mol、200→250 差 6.13，未达 1 kcal/mol | `upa_total_energy_convergence.csv`（`157492bb…5bcf2`） | 未执行 complex/host/guest |
| 9 | REL_CUTOFF 和盒子敏感性是否通过？ | REL_CUTOFF **通过**（<10⁻⁴ kcal/mol）；盒子 **未通过**（+2.68/+1.66，非单调） | 同上 | E_int 敏感性未评估 |
| 10 | BSSE 是否实际执行？ | **方法层已执行**（水二聚体，`RUN_TYPE BSSE`）：CP-corrected −34.301587 Ha，BSSE-free interaction +0.005975 Ha（非氢键几何，仅机制测试，不代表水的结合能） | `method_validation/water_dimer_bsse.out`（`64320c07…3b6c3a`） | 生产 UPA–Zr6 BSSE **未做** |
| 11 | UPA Neutral 是否完成独立 QM 优化？ | **单点是；优化否**。E=−255.634644633647 Ha，SCF 21 步 | `inputs/upa_neutral_c1_energy.out`（`9acd3203…aa6b2`） | 无优化的几何/频率 |
| 12 | UPA N9⁺ 是否完成独立 QM 优化？ | **单点是；优化否**。E=−255.996107627161 Ha，SCF 20 步 | `inputs/upa_n9_plus_c1_energy.out`（`0f0d67d1…48508`） | 无优化的几何/频率 |
| 13 | 是否获得 QM 参考 improper 势能曲线？ | **否**。只有协议与优先级 | `Phase17_UPA_QM/improper_qm_priority.csv` | 无约束扫描 |
| 14 | C16/C17 是否仍为 `ATOMTYPE_UNVERIFIED`？ | **是** | UPA 报告 §7 | 未用单点替代类型裁决 |
| 15 | T1 是否获得真实人工签字？ | **否**。10/10 PENDING，无姓名/日期/签字 | `T1_review_packet_summary.json`（`b2ebe55f…f029c`） | 未伪造 |
| 16 | 是否首次获得 Neutral UPA–Zr6 的 E_int？ | **否** | 无该报告文件 | `BLOCKED_BY_T1_CHEMISTRY_REVIEW` + 资源 |
| 17 | 是否获得 N9⁺ 的 E_int？ | **否** | 同上 | 同上 |
| 18 | 是否有资格推进交叉力场验证？ | **否**。无 QM 能量/力参考 | 门控 G = `NO_GO` | 53 姿态仍含未弛豫排斥 |
| 19 | 是否有资格开展生产 MD？ | **否** | 门控 H = `NO_GO` | 周期模型/水/离子/反离子/重复模拟均缺 |
| 20 | 下一阶段最主要的三个阻断？ | ① T1 人工签字；② 含 Zr SCF 策略 + 84/130 原子内存/E_int 收敛；③ UPA 几何优化/频率/improper 与力场验证 | 门控矩阵 §2 | 三者均未解决 |

---

## 12. 最终判定

| 门控 | 状态 | 依据 |
|---|---|---|
| A T1 结构 | **`BLOCKED`** | 10/10 PENDING；无签字 |
| B UPA QM | **`PARTIAL`** | 单点 + HOMO/LUMO + 收敛扫描完成；无优化/频率/improper |
| C UPA 力场 | **`PARTIAL`** | 无 QM improper 曲线；C16/C17 未定；AM1-BCC PARTIAL |
| D DFT 方法 | **`PARTIAL`** | D3(BJ) 实跑；SMEAR OFF 收敛；CUTOFF/盒子未达 1 kcal/mol；E_int 未评估 |
| E CP2K 输入 | **`PASS`** | 11/11 套静态验证；Phase 17 缺陷已实跑复现 |
| F 局部 QM | **`BLOCKED`** | 无 E_int；T1 未签字 |
| G 交叉力场 | **`NO_GO`** | 无 QM 参考 |
| H 生产 MD | **`NO_GO`** | 依赖 A/C/D/F 全部通过 |
| **总体** | **`CONDITIONAL_GO`** | 仅方法学与输入完整性推进 |

**核心成功标准：**

| 标准 | 状态 |
|---|---|
| 修复 Phase 17 Zr KIND 缺陷 | **完成** |
| 建立自动化输入完整性检查 | **完成**（11/11 套） |
| 恢复并验证 CP2K 运行时 | **完成**（WSL1，2026.2） |
| PBEsol-D3(BJ)/SMEAR OFF 实际验证 | **完成（方法层）** |
| UPA 独立 QM | **部分**（单点；无优化/频率/improper） |
| 首次获得 UPA–Zr6 E_int | **未完成**（T1 未签字） |

**没有伪造签字，没有把模板当结果，没有把 UPA 单点当几何优化，没有把 MM 对和当 E_int，没有提交 HPC 作业，没有执行 Git commit/push。仍无湿实验。**

---

## 13. 不能声称的事

- T1 已获结构化学批准；
- Phase 17 输入只是“没运行”；
- 84/130 原子片段已被 CP2K 实际解析；
- PBEsol-D3(BJ) 已为 UPA–Zr6 生产验证；
- 250 Ry 已收敛；
- E_int 已收敛；
- 生产 UPA–Zr6 BSSE 已完成（水二聚体机制测试不等于生产校正）；
- UPA 已 QM 几何优化/频率验证；
- improper 已 QM 验证；
- C16/C17 已修正；
- 已获得 UPA–Zr6 的 E_int、吸附能、结合能或自由能；
- 可以开展生产级 UPA@MOF-808 MD/PMF/GCMC；
- 任何载药、释放、稳定性、细胞或动物结论。
