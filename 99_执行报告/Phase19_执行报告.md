# Phase 19｜执行报告

**日期：** 2026-12-09
**上游：** Phase 18 `CONDITIONAL_GO`
**本阶段总体：** **`CONDITIONAL_GO`**（方法学与独立分子 QM 推进；**不是**局部 QM 放行，**不是**生产 MD 放行）
**证据标签：** `MODEL_ONLY`；**无湿实验**

---

## 1. 执行摘要

Phase 19 的目标是把 Phase 18 的"能跑小体系"推进到"真正的分子电子结构验证"，并在 T1 获批时首次拿到 UPA–Zr₆ 的局部 QM 相互作用能。

**实际结果：**

- **P0 完成**：HEAD `8fd7b66` = `origin/main`；Phase 15 **214/214**、Phase 16 **157 行**、Phase 17 **167 行**、Phase 18 **145 行** 全部 missing 0 / changed 0。发现并绕开了一个真实缺陷：Phase 15/16/17 的 SHA 脚本**没有 `--verify` 模式**，传 `--verify` 会**重写**历史清单（本阶段误触发一次，已用 `git checkout --` 恢复字节，`git diff` 为空），并新增只读校验器。
- **P1 完成**：Phase 18 采集器有两个硬缺陷——`[ABORT]` 一律当崩溃、**完全不支持 `RUN_TYPE BSSE`**。新 `phase19_collect_cp2k.py` 区分 12 种状态，并从 5 个 BSSE 子作业反算未修正/校正后相互作用能，与 CP2K 打印表交叉校验；**22 项测试通过**。
- **P2 完成（局限于三原子模型）**：ZrO₂ 默认 SCF **100 步不收敛**（能量两态等幅振荡 **71.5 kcal/mol**）；**`BROYDEN_MIXING ALPHA 0.2` 54 步收敛**（−78.891520 Ha），`ALPHA 0.1` 67 步收敛（同解，差 0.008 kcal/mol）。
- **P3 部分完成**：UPA Neutral c1 首次做 QM 几何优化，**只完成 2 个几何步**（−4.10 kcal/mol），**未收敛**；N9⁺ 未执行；无频率；无构象扩展。
- **P4 部分完成**：建立刚性 improper 扫描 + **同几何 Amber `sander`** 对照管线；在**乙酰胺模型**上取得完整 QM 曲线（7 点），量化出 GAFF2 酰胺通用 improper 把 out-of-plane 刚度**低估约 22%**；UPA 本体扫描因单点 **10.1 GB** 内存未完成。
- **P5 完成（资料包）**：独立重建 T1 审核包（SHA、分子式、配位、几何审计、适用范围、十项问题、授权模板），**十项仍全部 `PENDING`，未代签**。
- **P6 未执行**：T1 未签字 → **无 E_int、无 BSSE、无 host/guest/complex QM**。
- **P7/P8 完成**：门控、测试、SHA、导航、交付物。

**一句话：** 这一阶段第一次让含 Zr 体系真正收敛、第一次让 UPA 的几何在 QM 下动起来、第一次拿到可比较的 QM/GAFF2 improper 曲线，也第一次量化出"这台机器跑不动生产体系"——**但仍然没有 T1 签字，因此仍然没有任何 UPA–Zr₆ 相互作用能。**

---

## 2. 基线（P0）

| 项 | 值 |
|---|---|
| Git HEAD | `8fd7b66cdd823a5897504509f9a3922b0e441975`（= `origin/main`） |
| 工作区（开始时，已跟踪） | 无修改；仅 1 个未跟踪目录 `02_GitHub工具/third_party/zeopp-lsmo/source/` |
| Phase 15 SHA | **214/214** |
| Phase 16 SHA | 157 行：missing 0 / changed 0；**3 条 doc 为历史快照** |
| Phase 17 SHA | 167 行：missing 0 / changed 0；**3 条 doc 为历史快照** |
| Phase 18 SHA | **145 行**：missing 0 / changed 0；**3 条 doc 行在 Phase 19 收尾改文档后变为历史快照** |
| 测试基线（进入时） | **152 项：151 通过、1 跳过** |
| portability（进入时） | PASS 10 / FAIL 1（`__pycache__`，Phase 14 起已知） |
| navigation（进入时） | 351 链接 / 0 issues / 6 个 `.tmp` warnings |
| 湿实验 | **无** |

**Phase 18 证据复核结论：**

| 复核项 | 结果 |
|---|---|
| Phase 18 UPA `.inp` | 38 个 |
| 有 `.out` 的 | **11**（全部 ENERGY / ENERGY+MO） |
| GEO_OPT 输入 | **19 个，0 个 `.out`** —— "没有几何优化"是**真实**的 |
| 片段（complex/host/guest） | 6 个 `.inp`，0 个 `.out` |
| HOMO/LUMO | **已执行**且数值正确（见 §3 勘误） |

---

## 3. Phase 18 勘误（不改写旧报告）

Phase 18 执行报告 §1 写"没有 HOMO/LUMO"，与 §5.4 及 `supplementary/*_mo.out` 矛盾。

**本阶段复核：**

| 文件 | 最终 SCF 块 | HOMO(72) | LUMO(73) | gap |
|---|---|---|---|---|
| `upa_neutral_c1_energy_mo.out` | STEP 20（21 步收敛） | −0.196163 Ha / −5.337874 eV | −0.083979 Ha / −2.285180 eV | 0.112184 Ha / 3.052694 eV |
| `upa_n9_plus_c1_energy_mo.out` | STEP 19（20 步收敛） | −0.304196 Ha / −8.277592 eV | −0.245361 Ha / −6.676605 eV | 0.058835 Ha / 1.600987 eV |

**结论：HOMO/LUMO 已执行且数值正确；错的是 §1 的摘要句。** 旧报告保持原字节，勘误只存在于 Phase 19 文档（`00_项目管理/Phase19_基线与历史证据审计.md` §9）。

边界仍然成立：Kohn–Sham gap **不是**光学带隙，**不是**激发能，**没有**构象平均，**不能**用于质子化稳定性。

---

## 4. P1：CP2K 解析器与 BSSE

详见 `04_MOF_MCOF/Phase19_CP2K结果解析与BSSE审计.md`。

| 项 | 结果 |
|---|---|
| 状态分类 | 12 种（`NOT_RUN`/`INCOMPLETE`/`INPUT_ERROR`/`SCF_NOT_CONVERGED`/`CP2K_ABORT`/`MPI_ABORT`/`SEGFAULT`/`OK_ENERGY`/`OK_GEO_OPT`/`OK_VIBRATIONAL`/`OK_BSSE`/`OPERATOR_STOP`） |
| BSSE 解析 | 5 个子作业（`CONF`/`SUBCONF` 掩码）→ 未修正 E_int、BSSE 校正、CP 校正 E_int；与打印表交叉校验 |
| 水二聚体验证 | 未修正 **3.643**、BSSE 校正 **+0.107**、CP 校正后 **3.750 kcal/mol**（与 Phase 18 的 3.75 一致） |
| 真实输入错误的分类 | `&PRINT &FORCES` → **`INPUT_ERROR`**（不是段错误），证据保留 |
| Phase 18 ZrO₂ | 旧逻辑 `FAILED` → 新逻辑 **`SCF_NOT_CONVERGED`** |
| 测试 | `test_phase19_collector.py` **22 项通过** |

---

## 5. P2：Zr 体系 SCF

详见 `04_MOF_MCOF/Phase19_Zr体系SCF收敛策略报告.md`。

| 变体 | 步数 | 结果 |
|---|---:|---|
| A 默认 Broyden(0.4) | 100 | **不收敛**，能量在 −78.5130989 / −78.6270851 Ha 间振荡（Δ = 71.5 kcal/mol），收敛判据固定 0.9767 |
| **B Broyden ALPHA 0.2** | **54** | **收敛**，E = **−78.891520435529 Ha**，Edisp = −0.00062772 Ha，Zr Mulliken +1.0599 |
| C Broyden ALPHA 0.1 | 67 | 收敛，E = −78.891533090871 Ha（与 B 差 0.008 kcal/mol，同解） |
| D ALPHA 0.05 | 17 | 被 OOM 杀死（同时跑 UPA 作业，可用内存 0.7 GB） |
| E Pulay / F OT / G smear | — | **未执行** |

**不能据此放行 T1 host/complex。** 三原子收敛 ≠ 84/130 原子收敛；而且 46 原子单点已实测 **10.1 GB**，84/130 原子预计 >12 GB，本机（16 GB 物理、可用 5–10 GB）**无法安全运行**。

---

## 6. P3：UPA 几何优化

详见 `03_UPA分子研究/Phase19_UPA_QM几何优化与构象能报告.md`。

| 项 | 结果 |
|---|---|
| 设置 | 300 Ry / REL 80 / **30 Å** / TZV2P / ANALYTIC / SMEAR OFF / EPS_SCF 1e-6 / BFGS / MAX_FORCE 4.5e-4 |
| 步 0 | **−255.6329000513 Ha**（与 Phase 18 `cutoff_300` 单点差 3×10⁻¹¹ Ha） |
| 步 1 | −255.6394388496 Ha（**−4.10 kcal/mol**），596 s |
| 步 2 | SCF 收敛（−255.6422310901 Ha），几何步未完成即停止 |
| 一步后结构 | 最大原子位移 **0.0532 Å**（RMS 0.0242）；酰胺 improper −179.43° → **−177.80°**；C5–O1 1.2268→1.2338、C5–N2 1.3647→1.3777 Å |
| 收敛 | **否** |
| N9⁺ | 输入已建，**未执行** |
| 频率 | **`FREQUENCY_PENDING`** |
| 构象 c2–c5 | **未执行** |
| 官方轨迹 | `geo_opt/phase19_upa_neutral_c1_geo_opt-pos-1.xyz`（CP2K 原本写到了项目根，已移回） |

**方法学缺口（必须写明）：** 盒子 30 Å 的收敛性未解决（Phase 18：30→35 Å +2.68、30→40 Å +1.66 kcal/mol，非单调）；原子受力的 CUTOFF 收敛性未测；WAVELET 泊松求解比 ANALYTIC 慢 5–6 倍，已否决。

---

## 7. P4：improper QM 与 GAFF2

详见 `03_UPA分子研究/Phase19_UPA_improper_QM扫描与GAFF2比较报告.md`。

**乙酰胺模型（代表通用 `X–X–c–o`，与 UPA 酰胺用同一 PK=10.5/θ₀=180/n=2）：**

| 偏离 / ° | QM ΔE / kcal·mol⁻¹ | MM ΔE / kcal·mol⁻¹ |
|---:|---:|---:|
| 0 | 0.000 | 0.000 |
| 10 | 1.239 | 0.944 |
| 20 | 4.944 | 3.838 |
| 30 | **11.278** | **8.832** |

- 谐波刚度：**QM 40.83** vs **MM 31.99** kcal·mol⁻¹·rad⁻² → GAFF2 **低估约 22%**；
- 单 improper 项只有 19.48 → 只占 MM 总刚度的 61%，**只调 K 不能修正整体曲率**；
- 两条曲线都是近谐振、单极小（平面），**没有**结构破坏；
- **本阶段不生成新 frcmod**（单模型 + 单坐标 + 刚性扫描不足以支撑生产参数替换）；Phase 15 原始 frcmod 字节未变。

**UPA 本体扫描：`NOT_COMPLETED`**（dev00 人工停止 → `INCOMPLETE`；dev05 完成但缺参考点）。证据保留。

---

## 8. P5：T1 审核包

`04_MOF_MCOF/Phase19_T1结构化学审核资料包/`（README、模型清单、配位重算、几何审计、适用范围、十项审核表、授权范围模板、SHA 清单）。

**独立重算（不复制 Phase 16/17 表格）：**

| 项 | 值 |
|---|---|
| T1_v3 / Phase 17 联合 | 84 原子，Zr6C18H28O32，最大位移 **2.406×10⁻⁵ Å**（同一结构） |
| Zr 配位 | **8/8/8/8/8/8** |
| Zr–O | 2.054–2.2591 Å（均值 2.1863） |
| μ3 氧 | 8 个，其中 **4 个带 O–H**（μ3-OH）、4 个 O²⁻ |
| 端基 O | 24（12 个羧酸根 × 2） |
| 电荷 | +24 −8 −4 −6 −6 = **0** |
| BTC-edge | 97 原子，Zr6C25H30O36（+13） |

**状态：`STRUCTURE_CHEMISTRY_REVIEW_PENDING`，10/10 `PENDING`，无姓名/日期/意见/签字。**

---

## 9. P6：UPA–Zr₆ 局部 QM

**未执行。** 七个前置条件中至少三条未满足：

1. T1 无真实人工批准；
2. 模型选择未定；
3. 84/130 原子 SCF 未验证 + 内存不足。

**因此：** 无 `E_complex`、无 `E_host`、无 `E_guest`、无 `E_int`、无 BSSE。`05_载药计算/Phase19_UPA_Zr6局部QM相互作用报告.md` **不存在**（有测试守住）。

---

## 10. P7/P8：门控、测试与交付

### 10.1 测试

| 项 | 结果 |
|---|---|
| 全量 unittest | 见 §12 |
| 新增测试 | `test_phase19_collector.py`（22）、`test_phase19_inputs.py`（19）、`test_phase19_improper.py`（13） |
| portability | 见 §12 |
| navigation | 见 §12 |
| Phase 19 SHA | `00_项目管理/Phase19_新增文件SHA256.csv` |

### 10.2 新增代码

| 文件 | 作用 |
|---|---|
| `phase19_cp2k_inputs.py` | 输入渲染器（Poisson 求解器开关、ENERGY_FORCE、VIBRATIONAL、固定值约束） |
| `phase19_build_zro2_scf_inputs.py` | ZrO₂ 7 个 SCF 变体 |
| `phase19_build_upa_inputs.py` | UPA method/geo_opt/frequency/scan 输入 |
| `phase19_collect_cp2k.py` | 状态分类 + BSSE 解析 |
| `phase19_verify_manifests.py` | **只读**历史清单校验（替代会重写清单的旧脚本） |
| `phase19_t1_review_packet.py` | T1 审核包独立重算 |
| `phase19_geometry.py` | 二面角/improper 几何、扫描旋转、跨态比较守卫 |
| `phase19_mm_improper.py` | GAFF2 frcmod 解析、Amber 零步单点、improper 公式 |
| `phase19_improper_scan.py` | 扫描 build/mm/collect 驱动 |
| `phase19_run_cp2k.sh` / `phase19_run_batch.sh` | 串行运行、退出码、墙钟、峰值 RSS |
| `phase19_build_sha_manifest.py` | Phase 19 SHA（含 `--verify`） |

---

## 11. 二十个必答问题

| # | 问题 | 结论 | 证据（SHA-256 前缀） | 状态 / 限制 |
|---:|---|---|---|---|
| 1 | 最新 Git HEAD？ | `8fd7b66cdd823a5897504509f9a3922b0e441975`，与 `origin/main` 一致 | `git rev-parse HEAD` | 已记录 |
| 2 | Phase 18 历史 SHA 是否完整保留？ | **是**。145 行，missing 0 / changed 0（收尾改文档后 3 条 doc 快照变为不匹配，属预期）；Phase 15 214/214、16/17 同样只有 3 条 doc 快照 | `00_项目管理/Phase19_历史清单校验.json` | 旧清单未改写 |
| 3 | BSSE 解析器是否修复？ | **是**。12 种状态 + 5 子作业 BSSE 反算 + 打印表交叉校验 | `phase19_collect_cp2k.py` `9fdebeb7…`；水二聚体 `64320c07…` | 生产 BSSE 仍未做 |
| 4 | ZrO₂ SCF 是否成功收敛？ | **是（ALPHA 0.2，54 步；ALPHA 0.1，67 步）**；默认 0.4 **不收敛** | `zro2_B_…out` `4e027f29…`、`zro2_C_…out` `8534a444…`、`zro2_A_…out` `276bc716…` | 仅三原子模型 |
| 5 | 找到什么可靠的含 Zr SCF 参数？ | `BROYDEN_MIXING ALPHA 0.2`（E=−78.891520435529 Ha，可重复） | 同上 + `zro2_scf_run_summary.csv` `05ac51a1…` | **不能**外推到 84/130 原子 |
| 6 | WSL1 / WSL2 是否可用？ | WSL1 **可用**（CP2K 2026.2）；WSL2 **可启动但无 CP2K** | `00_项目管理/Phase19_QM运行时与资源报告.md` | 安装被禁止 |
| 7 | Neutral c1 是否完成 QM 几何优化？ | **否**。2 个几何步（−4.10 kcal/mol），未达 MAX_FORCE | `upa_neutral_c1_geo_opt.out` `e8bda6e6…` | 30 Å 盒子未收敛 |
| 8 | N9⁺ c1 是否完成？ | **否**。输入已建，未执行 | `input_manifest_geo_opt_N9_plus_c1.csv` | 资源 |
| 9 | 是否完成频率验证？ | **否**。`FREQUENCY_PENDING` | UPA 报告 §5 | 132 模 = 276 次位移 |
| 10 | 是否确定 Neutral 代表构象？ | **否** | 同上 | 只有 c1 |
| 11 | 是否确定 N9⁺ 代表构象？ | **否** | 同上 | 未执行 |
| 12 | 是否获得真正的 QM improper 曲线？ | **是（乙酰胺模型，7 点，全部收敛）**；UPA 本体 **否** | `improper_scan_neutral_acetamide.csv` `7658eb73…` | `RIGID_SCAN_NO_RELAXATION` |
| 13 | GAFF2 improper 是否需要修改？ | **刚度偏低约 22%**（40.83 vs 31.99 kcal·mol⁻¹·rad⁻²）；平面性未破坏；**本阶段不改参数** | 同上 | 需弛豫扫描 + 重拟合 |
| 14 | C16/C17 是否解决？ | **否**，仍 `ATOMTYPE_UNVERIFIED` | improper 报告 §10.1 | 无新化学证据 |
| 15 | AM1-BCC 精度问题是否解决？ | **否**，仍 `PARTIAL`（0.996/0.997，sqm 3 位小数） | improper 报告 §10.2 | 未做 |
| 16 | T1 是否获得真实人工签字？ | **否**。10/10 `PENDING` | `T1_review_form_phase19.csv` `2dc5ff53…`、`T1_geometry_audit_phase19.json` `f6aec2d9…` | 未代签 |
| 17 | 是否执行 host/guest/complex QM？ | **否** | 片段目录 0 个 `.out` | T1 未签字 |
| 18 | 是否获得真实 E_int？ | **否** | 无 `05_载药计算/Phase19_*.md` | 双重阻断 |
| 19 | 是否完成生产体系 BSSE？ | **否**，`BSSE_NOT_DONE` | 同上 | 无获批体系 |
| 20 | 是否具备交叉力场/生产 MD 资格？ | **否**。G=`NO_GO`、H=`NO_GO` | 门控矩阵 | 无多姿态 QM 能量/力 |

---

## 12. 验收

| 项 | 结果 |
|---|---|
| 全量 unittest | **206 项：205 通过、1 跳过、0 失败**（基线 152 + Phase 19 新增 54 = 22 + 19 + 13；唯一的跳过是既有的 `test_workbook_reexport`，与 Phase 18 相同） |
| `check_portability.py` | PASS 10 / FAIL 1（`__pycache__`，历史已知，不重写旧哈希） |
| `validate_workspace_navigation.py` | 见 §12.1 |
| `phase19_verify_manifests.py` | 4 个历史清单全部 OK（Phase 15 214/214、16 与 17 仅 3 条 doc 快照、18 145/145） |
| Phase 19 SHA | `00_项目管理/Phase19_新增文件SHA256.csv`，verify 0 missing / 0 changed / 0 unlisted |
| 失败运行保留 | `zro2_A`（不收敛）、`zro2_D`（OOM）、`scan_neutral_dev00`（人工停止）、`upa_neutral_m5`（WAVELET 慢）、`&FORCES` 输入错误，均保留 |

### 12.1 导航与体积

| 项 | 值 |
|---|---|
| navigation | **372 链接 / 0 issues / 6 个 `.tmp` archive warnings**（Phase 18 为 351 链接） |
| `.tmp` 新增中间产物 | `.tmp/runs/2026-12-09/phase19/`（输入错误夹具、sander 管线测试、OT 测试输入、单元测试夹具） |

---

## 13. 最终判定

| 门控 | 状态 | 依据 |
|---|---|---|
| A T1 结构 | **`BLOCKED`** | 10/10 PENDING，无签字 |
| B UPA QM | **`PARTIAL`** | 2 步部分优化；无频率；无构象扩展；N9⁺ 未执行 |
| C UPA 力场 | **`PARTIAL`** | 乙酰胺模型 QM 曲线完成；UPA 本体未完成；C16/C17 未定；AM1-BCC PARTIAL |
| D DFT 方法 | **`PARTIAL`** | 三原子 SCF 收敛；84/130 未验证；无 E_int；无生产 BSSE |
| E CP2K 输入 | **`PASS`** | 生成器 + 校验器 + 真实运行验证（含非法关键字被正确拒绝） |
| F 局部 QM | **`BLOCKED`** | T1 未签字；无 E_int |
| G 交叉力场 | **`NO_GO`** | 无多姿态 QM 能量/力参考 |
| H 生产 MD | **`NO_GO`** | 依赖 A/C/D/F |
| **总体** | **`CONDITIONAL_GO`** | 仅方法学与独立分子 QM 推进 |

---

## 14. 不能声称的事

- T1 已获结构化学批准；
- UPA 已完成几何优化 / 频率验证 / 已确定代表构象；
- UPA–Zr₆ 已有 E_int、吸附能、结合能或自由能；
- 生产体系 BSSE 已完成；
- ZrO₂ 的 ALPHA 0.2 设置已适用于 84/130 原子；
- WSL2 能启动就等于算力提升；
- improper 曲线已覆盖 UPA 稠合环或 N9⁺ 咪唑；
- GAFF2 需要把 K 改成某个具体值；
- C16/C17 已确认或已修正；
- AM1-BCC 精度问题已解决；
- Neutral 与 N9⁺ 的总能量差能说明质子化稳定性；
- 可以开展生产级 UPA@MOF-808 MD/PMF/GCMC；
- 任何载药、释放、稳定性、细胞或动物结论。
