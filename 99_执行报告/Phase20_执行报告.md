# Phase 20｜执行报告

**日期：** 2026-12-09
**上游：** Phase 19 `CONDITIONAL_GO`
**本阶段总体：** **`CONDITIONAL_GO`**（方法学与独立分子 QM；**不是**局部 QM 放行，**不是**生产 MD 放行）
**证据标签：** `MODEL_ONLY`；**无湿实验**

---

## 1. 执行摘要

Phase 20 的目标不是强行拿到 E_int，而是**修复计算证据链**，并争取至少一个经过合理电子结构验证的 UPA 结构或局部参考。

**实际结果：**

- **P0 完成**：HEAD `812ed5a` = `origin/main`；Phase 14–18 历史清单 missing 0 / changed 0；Phase 19 清单 193 行，任务要求修复的测试路径使其中 **1 条** changed（文件本身，清单未改写）；测试基线 **265 项（264 通过、1 跳过）**。
- **P1 完成**：Phase 19 把**中断的 Neutral c1 `GEO_OPT`** 标成 `OK_ENERGY`；新采集器判为 **`INCOMPLETE`**，新增 `GEO_OPT_NOT_CONVERGED`/`VIBRATIONAL_INCOMPLETE`，用真实 CP2K 2026.2 输出验证 `OPT| Step number` 解析；**31 项测试**。
- **P2 完成**：运行器在输入目录启动 CP2K，restart/xyz/Hessian 全部落盘正确；真实 46 原子 `GEO_OPT` 验证；RSS 不再写 0；串行闸门与覆盖保护实测。
- **P3 完成**：**51 个** QM 输入的主登记表（含 Phase 18 对照、Phase 19 全部 27 个、Phase 20 全部）。
- **P4 部分完成**：250 Ry 成本测试（555 s / 8 674 MB）；8 步有界优化后 **`GEO_OPT_NOT_CONVERGED`**（最大力 8.40×10⁻³，阈值 18.7 倍）；同几何 250 vs 300 Ry **能量差 1.718 kcal/mol、受力差 6.3%/11.6%**；**无频率、N9⁺ 未执行**。
- **P5 部分完成**：UPA 本体酰胺 `n-ns-c-o` **13/13 点**双向刚性 QM 曲线 + 同几何 GAFF2；QM k 49.99 vs MM 42.61（MM 偏软约 15%）；±30° 不对称 3.99 kcal/mol；**约束扫描语法两次被 CP2K 拒绝**，未做弛豫扫描。
- **P6 只读复核**：T1 仍 11 行 `PENDING`、无姓名/日期/签字；12 个 fragment 输入 **0 个 `.out`**；**无 E_int、无 BSSE**。
- **P7 完成**：测试、可移植性、导航、SHA 清单、README/AGENTS 更新。

**一句话：** 这一阶段把“计算记录不可信”的两个根因（状态误判、工作目录错位）修好，并用真实 46 原子作业验证；UPA 仍然没有收敛的 QM 结构，但第一次有了 **UPA 本体的双向 improper QM 曲线**，也第一次量化出 **250 Ry 的能量与受力都不够**。

---

## 2. 基线（P0）

详见 `00_项目管理/Phase20_基线与历史证据审计.md`。

| 项 | 值 |
|---|---|
| Git HEAD | `812ed5a1a2b0de164072cb97c346789b43dcc5eb`（= `origin/main`） |
| Phase 19 报告的 HEAD | `8fd7b66`（执行时）；`812ed5a` 是其后的交付物提交，**不是冲突** |
| 工作区（进入时） | 仅 `02_GitHub工具/third_party/zeopp-lsmo/source/` 未跟踪 |
| Phase 14 / 15 / 16 / 17 / 18 / 19 清单 | 66 / 214 / 157 / 167 / 145 / 193 行；进入时全部 missing 0 / changed 0（doc 快照除外） |
| 测试基线 | **206 项：205 通过、1 跳过** |
| 湿实验 | **无** |

进入时的 Phase 19 复核结论：27 个 UPA/ZrO₂ 输入中只有 18 个产生输出；`method/` 的 m3/m4/m6 从未运行；Neutral c1 的 geo_opt 无完成标记、无 exit code。

---

## 3. P1：CP2K 采集器状态分类

详见 `04_MOF_MCOF/Phase20_CP2K采集器与状态分类审计.md`。

| 项 | 结果 |
|---|---|
| 新增文件 | `07_科研代码/scripts/phase20_collect_cp2k.py`（25 252 B，SHA-256 `67df0d223abe2608ae8451452c44dbef7cf77db55758b1d68a8212fa512d4daa`） |
| 状态 | 保留 Phase 19 的 12 个 + 新增 `GEO_OPT_NOT_CONVERGED`、`VIBRATIONAL_INCOMPLETE` |
| 不变量 | `GEO_OPT` 无 `GEOMETRY OPTIMIZATION COMPLETED` → **不可能** `OK_ENERGY` |
| 步数解析 | `OPT| Step number`（完成步）/ `OPTIMIZATION STEP:`（已开始步）；实测 1 / 2 |
| 最后完成步能量 | −255.6394388496 Ha；最后 SCF 能量 −255.6422310901 Ha **分开保存** |
| 受力 | 0.0177484882 / 0.0045006452 Ha·bohr⁻¹（Phase 19 第 1 步） |
| BSSE 回归 | 3.643 / +0.107 / 3.750 kcal/mol 不变 |
| 测试 | `test_phase20_collector.py` **31 项通过** |

---

## 4. P2：CP2K 运行器与资源

详见 `00_项目管理/Phase20_CP2K运行器与资源基准报告.md`。

| 项 | 结果 |
|---|---|
| 新增文件 | `phase20_run_cp2k.sh`（7 656 B，`8f52540c…`）、`phase20_run_batch.sh`（1 701 B，`bbde6e94…`） |
| 工作目录 | 输入转绝对路径 → `cd` 输入目录 → 启动 CP2K |
| 实测落盘 | 水二聚体 smoke 与 46 原子 GEO_OPT 的 `-pos-1.xyz`/`-1.restart`/`-BFGS.Hessian` 全部在输入目录；项目根无散落 |
| 覆盖保护 | 实测 exit 4 |
| 串行 | 有 CP2K 进程时 exit 5；实测 |
| RSS | `VmHWM` + `ps` 2 s 采样；不可测 → `RSS_UNAVAILABLE`；<1 MiB → 也 `RSS_UNAVAILABLE` |
| 峰值实测 | 水二聚体 2 678 MB；UPA 250 Ry 8 674–8 701 MB |
| MemAvailable | WSL1 无该字段 → 派生值 + `mem_available_source` 标注 |

---

## 5. P3：完整 QM 运行登记

| 项 | 值 |
|---|---|
| CSV | `04_MOF_MCOF/Phase20_QM_master_run_summary.csv`（29 739 B，`d38a9c1c…`） |
| JSON | `04_MOF_MCOF/Phase20_QM_master_run_summary.json`（92 879 B，`54a617c5…`） |
| 输入总数 | **51**（Phase 18 对照 5、Phase 19 27、Phase 20 19） |
| 已执行 | 41（Phase 20：18/19，唯一未运行的是 `force300`） |
| 状态分布 | `OK_ENERGY` 28、`OK_BSSE` 1、`SCF_NOT_CONVERGED` 2、`INCOMPLETE` 6、`OPERATOR_STOP` 1、`GEO_OPT_NOT_CONVERGED` 1、`INPUT_ERROR` 2、`NOT_RUN` 10 |
| 覆盖 | Phase 19 `method/` 6 个输入全部在表内，m3/m4/m6 明确为 `NOT_RUN` |

**Phase 19 方法敏感性输入的真实状态（不得写成“已完成的方法收敛测试”）：**

| 输入 | 状态 |
|---|---|
| m1 250 Ry / 30 Å | `INCOMPLETE`（SCF 部分迭代） |
| m2 300 Ry / 30 Å | `INCOMPLETE`（输出未完成） |
| m3 300 Ry / 35 Å | `NOT_RUN` |
| m4 300 Ry / 40 Å | `NOT_RUN` |
| m5 WAVELET | `OPERATOR_STOP`（exit 143） |
| m6 WAVELET / 40 Å | `NOT_RUN` |

---

## 6. P4：Neutral c1 QM 几何优化

详见 `03_UPA分子研究/Phase20_UPA_QM几何优化与电子结构报告.md`。

| 项 | 结果 |
|---|---|
| restart 审计 | 含 46 原子坐标/电荷/多重度，**无波函数/密度**；`usable_for_restart=false` |
| Hessian | **153 456 B**（任务书假设 0 字节有误） |
| 起点 | Phase 19 轨迹唯一一帧（第 1 步后，−255.6394388496 Ha），**不平移** |
| 成本测试 | 250 Ry `ENERGY_FORCE`：**555 s / 8 674 MB**，21 步 SCF，E = −255.642176178070 Ha |
| 同几何 cutoff | 250 vs 300 Ry：**−1.718 kcal/mol**（250 更低） |
| 受力对比 | max 分量 −6.3%（0.016627 vs 0.017748 Ha/bohr）；RMS **+11.6%**（0.005022 vs 0.004501） |
| 预优化 | 8 步，`MAX_ITER` 停止，`GEO_OPT_NOT_CONVERGED` |
| 最终能量 | −255.6460657889 Ha（最低 −255.6468374111 在第 6 步，非收敛结构） |
| 最终最大力 | **8.4017381×10⁻³ Ha/bohr**（阈值 18.7 倍） |
| 最终 RMS 力 | 1.5668328×10⁻³（阈值 5.2 倍） |
| 结构 | 最大位移 0.1218 Å；酰胺 improper −177.80°→−179.81°；R5/R6 平面性 0.0015/0.0019 Å；吡咯烷褶皱 0.155 Å；0 断键 |
| 频率 | **`FREQUENCY_PENDING`**（276 次单点，下界约 42.5 h） |
| N9⁺ | **未执行**（前置条件“Neutral 收敛”未满足） |

**能量呈锯齿振荡**（约 ±2 kcal/mol），说明 250 Ry BFGS 没有稳定下降；不能把最低点当优化结果。

---

## 7. P5：UPA 本体 improper QM/MM

详见 `03_UPA分子研究/Phase20_UPA局部improper_QM_MM验证报告.md`。

| 项 | 结果 |
|---|---|
| 对象 | UPA Neutral，酰胺 C5 `n-ns-c-o`（N1–N2–C5–O1） |
| 扫描 | −30…+30°，每 5°，**13/13 `OK_ENERGY`**，SCF 全收敛 |
| 模式 | **`RIGID_SCAN_NO_RELAXATION`** |
| 同几何 | 每点 QM/MM 用同一 XYZ，SHA 前后一致；原子顺序对照 prmtop；dev+5° 坐标与 Phase 19 逐坐标相同（0.0 Å） |
| MM 复现 | 0/5/10/20/30° 与 Phase 19 完全一致 |
| QM 极小 | **−5°**（0° 高 0.101 kcal/mol） |
| 曲率 | QM **49.99**、MM **42.61** kcal·mol⁻¹·rad⁻²（\|d\|≤30°）；MM/QM **0.852** |
| 双向不对称 | ±30° 差 **3.99 kcal/mol**（QM），真实化学不对称 |
| QM−MM | +2.03（−30°）、+2.28（+30°）kcal/mol |
| improper 单项占比 | +30° 时 5.250/13.535 = **38.8%**（只调 K 不够） |
| 300 Ry 锚点 | dev+5°：−255.6317370461 Ha；250 Ry 低 **1.226 kcal/mol** |
| 约束语法 | v1/v2 **均 `INPUT_ERROR`**，未做弛豫扫描 |
| 原始 frcmod | 未修改（SHA `f16622af…`） |

---

## 8. P6：T1 与 Zr₆ 门控

| 项 | 结果 |
|---|---|
| 复核文件 | `04_MOF_MCOF/Phase20_T1审核复核_只读.json`（808 B，`0d4f6660…`） |
| 审核表 | 11 行，decision 全部 `PENDING`，reviewer/date/signature 全空 |
| 几何审计 | `T1_geometry_audit_phase19.json` 未变（`f6aec2d9…`） |
| fragment | 12 个输入，**0 个 `.out`** |
| 相互作用能报告 | `05_载药计算/` 无任何 `Phase19`/`Phase20` 文件 |
| E_int / BSSE | **无** |
| 代签 | **无** |

---

## 9. P7：测试与交付

### 9.1 测试

| 项 | 结果 |
|---|---|
| 全量 unittest | **265 项：264 通过、1 跳过、0 失败** |
| 新增 | `test_phase20_collector.py`（31）、`test_phase20_inputs.py`（28） |
| portability | PASS 10 / FAIL 1（vendor `__pycache__`，Phase 14 起已知，未重写环境清单） |
| navigation | **372 链接 / 0 issues / 6 个 `.tmp` archive warnings**（与 Phase 19 相同） |
| Phase 15–19 历史 SHA | Phase 15 214/214；16/17/18 仅 doc 快照；**Phase 19 1 条 changed（任务要求的测试路径修复）** |
| Phase 20 SHA | `00_项目管理/Phase20_新增文件SHA256.csv`，`--verify` 0 missing / 0 changed / 0 unlisted |

### 9.2 新增代码

| 文件 | 作用 |
|---|---|
| `phase20_collect_cp2k.py` | 完成感知的状态分类 + 真实 OPT 解析 + BSSE |
| `phase20_run_cp2k.sh` | 工作目录/覆盖/串行/RSS/内存字段 |
| `phase20_run_batch.sh` | 逐点串行批处理 |
| `phase20_build_upa_inputs.py` | feasibility / preopt / force-compare / restart-audit |
| `phase20_improper_scan.py` | 双向刚性扫描 build/mm/collect |
| `phase20_improper_analysis.py` | 曲率、对称性、QM/MM 差、锚点 |
| `phase20_analyze_geometry.py` | 键长/键角/improper/环平面性/N9·N17 |
| `phase20_build_master_summary.py` | 51 输入主登记表 |
| `phase20_t1_readonly_review.py` | T1 只读复核 |
| `phase20_build_sha_manifest.py` | Phase 20 SHA（含只读 `--verify`） |

---

## 10. 二十三个必答问题

| # | 问题 | 结论 | 证据（SHA-256 前缀） | 状态 / 限制 |
|---:|---|---|---|---|
| 1 | 最新 Git HEAD？ | `812ed5a1a2b0de164072cb97c346789b43dcc5eb`，与 `origin/main` 一致 | `git rev-parse HEAD` | — |
| 2 | Phase 15–19 历史清单是否完整？ | Phase 15 214/214；16/17/18 仅 doc 快照；**Phase 19 1 条 changed**（任务要求的 `test_phase19_collector.py` 路径修复，清单未改写） | `00_项目管理/Phase19_历史清单校验.json` 复跑 | 其余 192 条不变 |
| 3 | GEO_OPT 错误分类是否修复？ | **是**。Phase 19 Neutral c1 由 `OK_ENERGY` → `INCOMPLETE` | `phase20_collect_cp2k.py` `67df0d22…`；`upa_neutral_c1_geo_opt.out` `e8bda6e6…` | 31 项测试 |
| 4 | 真实 GEO_OPT 步数能否正确解析？ | **能**。`OPT| Step number` 0/1；开始步 2；完成步能量 −255.6394388496 | 同上 | 用真实输出验证 |
| 5 | VIBRATIONAL 状态是否正确分类？ | 逻辑上**是**（`VIBRATIONAL_INCOMPLETE` 与 `SCF_NOT_CONVERGED` 分离） | 合成夹具测试 | **无真实频率输出可验证** |
| 6 | 运行器是否解决工作目录？ | **是**。46 原子 GEO_OPT 的 xyz/restart/Hessian 全在输入目录 | `phase20_run_cp2k.sh` `8f52540c…`；`preopt/` 目录 | 项目根无散落 |
| 7 | 资源记录是否可靠？ | **是（有明确限制）**。RSS 为 2 s `ps` 采样；WSL1 无 `MemAvailable`，用派生值并标注 | `*.resources` | 采样可能低估瞬时峰值 |
| 8 | 5.6 GB 与 10.1 GB 差异是否查清？ | **是**。10.1 GB 有 `.resources` 证据（300 Ry 单点）；5.6 GB 无文件证据；`0 MB` 是采样失败 | `scan_neutral_dev05.resources` `72d11ed9…` | 不同作业/不同测量口径 |
| 9 | 方法敏感性是否完整纳入？ | **是**。6 个输入全部在表内，m3/m4/m6 `NOT_RUN` | `Phase20_QM_master_run_summary.csv` `d38a9c1c…` | — |
| 10 | Neutral c1 是否真正完成几何优化？ | **否** | `preopt/upa_neutral_c1_preopt250.out` `a26a3a36…` | `GEO_OPT_NOT_CONVERGED` |
| 11 | 若未完成，最后达到哪一步？ | 第 8 步（`MAX_ITER`），E=−255.6460657889 Ha；最低点在第 6 步但非收敛 | 同上 | — |
| 12 | 使用什么基组/cutoff/box/SCF？ | TZV2P-MOLOPT-GTH / 250 Ry / REL 80 / 30 Å / ANALYTIC / EPS_SCF 1e-6 / SMEAR OFF | `preopt/*.inp` `c8f294bd…` | — |
| 13 | 是否比较真实原子受力？ | **是**。同几何 x₁：250 Ry max 0.016627 / RMS 0.005022；300 Ry max 0.017748 / RMS 0.004501 | `forces/upa_neutral_c1_force250.out` `ab932fc8…`；Phase 19 `.out` | 定义由水二聚体实测验证 |
| 14 | N9⁺ 是否执行？ | **否**。前置条件（Neutral 收敛）未满足 | `upa_N9_plus_c1_geo_opt.inp` | 输入保留 |
| 15 | 是否完成频率？ | **否**。`FREQUENCY_PENDING`；276 次单点，下界约 42.5 h | P4 报告 §8 | 本机不可行 |
| 16 | 是否获得 UPA 精确局部 improper QM 曲线？ | **是（酰胺 C5，13 点全收敛）** | `improper_scan_neutral_amide250.csv` `cdfabada…` | 仅一个 improper |
| 17 | 是否覆盖正负两个方向？ | **是**（−30…+30°，每 5°） | 同上 | — |
| 18 | 是否完成弛豫扫描？ | **否**。约束语法两次被拒 | `constraint_check_acetamide*.out` `3045ed04…`/`59f650c7…` | 只报刚性扫描 |
| 19 | GAFF2 是否需要进一步参数化？ | **方向上是**，但**不足以下结论**：MM 偏软约 15%；单项 improper 只占 +30° 总变化的 38.8% | `improper_analysis_neutral_amide250.json` `402507e8…` | `CANDIDATE_PARAMETER_PENDING` |
| 20 | C16/C17 是否有新证据？ | **否**，仍 `ATOMTYPE_UNVERIFIED` | 本次扫描不涉及 | — |
| 21 | T1 是否获得人工签字？ | **否**。11 行全 `PENDING` | `Phase20_T1审核复核_只读.json` `0d4f6660…` | 未代签 |
| 22 | 是否产生任何真实 UPA–Zr₆ E_int？ | **否**。0 个 fragment `.out`，无 E_int/BSSE | 同上 | 双重阻断 |
| 23 | 是否有条件进入下一阶段？ | **有条件**。仅方法学与独立分子 QM；A/F `BLOCKED`，G/H `NO_GO` | 门控矩阵 | `CONDITIONAL_GO` |

---

## 11. 验收

| 项 | 结果 |
|---|---|
| 全量 unittest | **265 项：264 通过、1 跳过、0 失败** |
| `check_portability.py` | PASS 10 / FAIL 1（`__pycache__`，历史已知） |
| `validate_workspace_navigation.py` | 372 链接 / 0 issues / 6 warnings |
| `phase19_verify_manifests.py` | Phase 15 214/214；16/17/18 仅 doc 快照；Phase 19 1 条 changed（见 Q2） |
| Phase 20 SHA `--verify` | 0 missing / 0 changed / 0 unlisted |
| CP2K 残留进程 | 0 |
| 失败运行保留 | `constraint_check_acetamide`（v1/v2 INPUT_ERROR）、`force300`（未运行）、Phase 19 的 A/D/m5/dev00 等全部保留 |

---

## 12. 最终判定

| 门控 | 状态 | 依据 |
|---|---|---|
| A T1 结构 | **`BLOCKED`** | 11 行 PENDING，无签字 |
| B UPA QM | **`PARTIAL`** | 8 步未收敛；无频率；N9⁺ 未执行 |
| C UPA 力场 | **`PARTIAL`** | 酰胺双向曲线完成；稠合环/N9⁺ 未扫描；C16/C17 未定 |
| D DFT 方法 | **`PARTIAL`** | 250 vs 300 Ry 能量/受力差已量化；84/130 未验证 |
| E 计算基础设施 | **`PASS`** | 采集器/运行器/资源/登记表/测试 |
| F 局部 QM | **`BLOCKED`** | T1 未签字；无 E_int |
| G 交叉力场 | **`NO_GO`** | 无多姿态 QM 能量/力 |
| H 生产 MD | **`NO_GO`** | 依赖 A/C/D/F |
| **总体** | **`CONDITIONAL_GO`** | 仅方法学与独立分子 QM |

---

## 13. 不能声称的事

- Neutral c1 已完成几何优化、已达到 MAX_FORCE、已确定代表构象；
- 250 Ry 是生产精度，或“总能量接近”等于受力收敛；
- N9⁺ 已执行或已收敛；
- 已完成 UPA 频率分析；
- UPA 全部 improper 已验证（只做了酰胺一个）；
- 已完成弛豫扫描（约束语法被拒，只有刚性扫描）；
- GAFF2 应改成某个具体 K 值（只给出 `CANDIDATE_PARAMETER_PENDING`）；
- C16/C17 已确认或已修正；
- T1 已获结构化学批准；
- 存在任何 UPA–Zr₆ E_int、吸附能、结合自由能或 BSSE；
- 可以开展生产级 UPA@MOF-808 MD/PMF/GCMC；
- 任何载药、释放、稳定性、细胞或动物结论。
