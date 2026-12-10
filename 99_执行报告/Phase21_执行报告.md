# Phase 21｜执行报告

**日期：** 2026-12-09
**唯一执行基线：** `9fc8b1735ffa40b037d40c1722d83d64764bfcfc`
**总体门控：** **`CONDITIONAL_GO`**（仅方法学与独立分子 QM；无局部主客体 QM、无生产 MD、无载药结论）
**证据标签：** `MODEL_ONLY`；**无湿实验**

---

## 1. 一句话结论

Phase 21 **修复了 Phase 20 遗留的程序性缺陷**（登记表假 PASS、GEO_OPT 只解析两个力指标、improper 模式/符号、失败能量进入 qmin），**建立了四项收敛标准、可复核的符号定义、真实资源闸门、可复用 WFN 机制和 HPC 作业包**；但**没有**获得收敛的 UPA DFT 几何，**没有**完成 300 Ry 力/锚点，**没有** T1 签字，**没有**任何 UPA–Zr₆ E_int。

---

## 2. 基线

| 项 | 值 |
|---|---|
| 本地 HEAD | `9fc8b1735ffa40b037d40c1722d83d64764bfcfc` |
| `origin/main` | 同 HEAD |
| Phase 20 执行基线 | `812ed5a`；`9fc8b17` 是其后的交付物提交，不是冲突 |
| 工作区 | 除既有未跟踪 `02_GitHub工具/third_party/zeopp-lsmo/source/` 外干净 |
| Phase 14–20 SHA | missing 0；Phase 19 changed 1（测试路径修复）；Phase 20 changed 0 |
| 进入测试基线 | 265 项（264 通过、1 跳过） |
| Phase 21 后全量测试 | **342 项，OK（skipped=1）** |

详见 `00_项目管理/Phase21_基线与Phase20审计.md`。

---

## 3. P0–P8 结果

### P0 基线与 Phase 20 审计

- 确认 `9fc8b17` 为唯一基线。
- 只读校验 Phase 14–20 历史 SHA；未重写任何历史清单。
- 记录 Phase 20 三处不一致：
  1. 登记表 **51** vs 门控矩阵 **47**（47=5+27+15，漏 4 个 Phase 20 UPA 输入）；
  2. Phase 19 SHA **changed 1** vs 部分门控矩阵写 **changed 0**；
  3. improper 曲率 **50.84/43.29**（分析 JSON）vs **49.99/42.61**（门控矩阵）vs Phase 21 重拟合 **50.374/42.769**，定义不同。
- 原始 Phase 20 CSV/JSON/报告未修改。

### P1 GEO_OPT 四项收敛解析

- 新采集器 `phase21_collect_cp2k.py` 解析：
  - `Maximum step size` / `RMS step size` / `Maximum gradient` / `RMS gradient`；
  - 各自 limit 与 `is converged YES/NO`。
- 新状态：`GEO_OPT_COMPLETION_UNVERIFIED`、`GEO_OPT_OUTPUT_INCONSISTENT`。
- 真实 Phase 20 250 Ry 输出回归：`GEO_OPT_NOT_CONVERGED`，step 8 四项全部超限。
- 77 项 Phase 21 测试通过。

详见 `04_MOF_MCOF/Phase21_CP2K完整几何优化收敛审计.md`。

### P2 improper 定义与拟合

- Phase 20 `cmd_build` 硬编码 `method="ENERGY"` 的模式误标已修复：Phase 21 只允许 `RIGID_SCAN_NO_RELAXATION`，其他模式直接报错。
- 符号统一为 `signed_deviation = wrap(achieved_torsion − planar)`。
- Phase 20 原始 CSV 不改；新 signed CSV：
  - 最低点 **signed +5°**（不是 requested −5°）；
  - `E(+30)−E(−30) = −3.9889 kcal/mol`（绝对值未变）。
- 拟合 `E=c+bθ+aθ²`：
  - QM `a=50.374`，MM `a=42.769`，比值 **0.8490**；
  - `k=2a`：QM 100.748、MM 85.539；
  - QM R²=0.9943、RMSE=0.0587；MM R²=0.999999、RMSE=0.00067。
- 失败 QM/MM 能量被排除在 qmin 之外。
- C16/C17：类型已分配（`cd`/`cc`）且环归属已检查，但**没有独立 QM 验证**；C 仍 `PARTIAL`。

详见 `03_UPA分子研究/Phase21_UPA_improper数据定义与拟合审计.md`。

### P3 UPA 优化器稳定性

- Phase 20 8 步 BFGS 历史：奇偶能量振荡，4 次上升；step 6 最低，step 8 高 0.484 kcal/mol；trust radius 0.472 Å；四项全部超限。
- 轨迹 8 帧，FINAL 与最后一帧差 0.0 Å；restart 坐标一致；Hessian 153 456 B 非空；**无 WFN**。
- 生成 5 个 300 Ry 优化器候选 + 1 个生产候选：BFGS default、BFGS TR 0.10/0.05、LBFGS、CG、BFGS TR0.10 production。
- 9 原子乙酰胺小体系验证：BFGS、BFGS TR0.10、LBFGS、CG；CG 线搜索过慢（1245 s 仅 2 步）被人工停止；FIRE/FIRE2 被本机二进制拒绝（`invalid value for enumeration`）。**这些不是 UPA 结果，也不是收敛结构**。
- WFN 写/读小体系验证：run1 ATOMIC SCF 11 步 → 生成 5 636 B WFN；run2 `SCF_GUESS RESTART` 首 SCF **1 步**收敛。**UPA 尚无 WFN**。
- **UPA 3 步试运行未执行**：250 Ry 历史峰值 8 701 MB + 1 800 MB 安全余量 = 10 501 MB > 当前 MemFree ≈8 590 MB。
- HPC 包已生成；B 仍 `PARTIAL`。

详见 `03_UPA分子研究/Phase21_UPA_QM优化器稳定性与几何优化报告.md`。

### P4 300 Ry 精度

- `force300.inp` 与 `force250.inp` 几何逐坐标差 **0.0 Å**，元素顺序一致；300 Ry 输出**不存在**。
- 300 Ry 4 个 improper 锚点（signed −30/−5/0/+30）输入已生成，全部 `NOT_RUN`；与 Phase 20 同几何点逐坐标 <1×10⁻⁶ Å。
- 250/300 Ry 逐原子力对照**未完成**；没有用总梯度或能量差替代。
- 资源闸门：300 Ry 需 11 909 MB，当前 MemFree ≈8 590 MB → **拒绝**。
- HPC 包：`00_项目管理/Phase21_HPC_submission_bundle/`，24 个输入，SLURM/PBS 脚本，`status=NOT_RUN`。

详见 `00_项目管理/Phase21_300Ry精度与HPC资源可行性报告.md`。

### P5 torsion restraint

- Phase 20 两个输入失败原因已确认：
  - `COLLECTIVE_VARIABLES` 不在 `CONSTRAINT` 下；
  - `ATOMS` 不能直接放在 `COLLECTIVE` 下。
- 正确结构：`SUBSYS/COLVAR/TORSION` + `MOTION/CONSTRAINT/COLLECTIVE` + `RESTRAINT`。
- 9 原子乙酰胺 K=50：
  - COLVAR/TORSION 识别；`RESTRAINT` 激活 K=0.079680 a.u. = 50 kcal·mol⁻¹·rad⁻²；
  - 30 步，`GEO_OPT_NOT_CONVERGED`（MAX_ITER），exit 0，峰值 RSS 2 680 MB；
  - CP2K CV 从 −180° 移到 −171.77°，目标 −168°，偏差 **−3.77°**；
  - derived restraint 能量 **0.217 kcal/mol**。
- K=200：第 1 步 SCF 不收敛，`SCF_NOT_CONVERGED`；未使用 `IGNORE_CONVERGENCE_FAILURE`。
- CP2K 不单独打印 restraint 能量；报告用 `K*(Δθ)²` 派生并标注；不把总能量当无约束 QM 势能。
- UPA 弛豫扫描仍 `PENDING`；生产只允许 `RIGID_SCAN_NO_RELAXATION`。

详见 `04_MOF_MCOF/Phase21_CP2K_torsion_restraint验证报告.md`。

### P6 T1

- 11 行仍全部 `PENDING`，reviewer/date/signature 全空。
- 新增 `04_MOF_MCOF/Phase21_T1专家审核决策摘要.md`，整理两模型差异、假设、11 项决定与授权范围。
- **未代签**；A/F 仍 `BLOCKED`；未运行任何 host/guest/complex QM。

### P7 力场边界

- 保留 Phase 15 原始 AM1-BCC 电荷、归一化拓扑、原始 frcmod。
- 不把归一化电荷称为原始 AM1-BCC；不因 0.003–0.004 e 偏差宣布失败；不改 GAFF2 K；不生成交叉项。
- 状态：`CANDIDATE_PARAMETER_PENDING`。

### P8 测试、SHA、交付

- 全量测试 **342 项，OK（skipped=1）**。
- portability **PASS=11 WARN=0 FAIL=0**（恢复了 645 个缺失 + 修复 182 个哈希不符的环境 `__pycache__`；见 §6）。
- navigation **0 issues**（6 个历史 `.tmp` archive warning）。
- Phase 14–20 SHA 只读校验：missing 0；Phase 19 changed 1（测试路径修复）。
- Phase 21 新增文件 SHA 清单：`00_项目管理/Phase21_新增文件SHA256.csv`。

---

## 4. 最终回答（20 问）

| # | 问题 | 回答 | 证据 |
|---:|---|---|---|
| 1 | 最新 HEAD 是否为 `9fc8b17` 基线的后续版本？ | **是**，HEAD = `origin/main` = `9fc8b17` | §2 |
| 2 | Phase 14–20 历史 SHA 是否完整？ | **missing 0**；Phase 19 changed 1（任务要求修复的测试路径） | `Phase21_基线与Phase20审计.md` §4 |
| 3 | Phase 20 的 47/51 输入差异是否解释？ | **是**：47=5+27+15，漏 4 个 Phase 20 UPA 输入；实际 51/41 | 同上 §3.1 |
| 4 | Phase 20 `coverage_complete` 假 PASS 是否修复？ | **是**：新登记表 required/optional roots + 重复/遗漏/范围外检查；96 输入 coverage true errors 0 | `Phase21_QM_master_run_summary.json` |
| 5 | GEO_OPT 四项收敛指标是否全部正确解析？ | **是**：MAX_DR/RMS_DR/MAX_FORCE/RMS_FORCE + limit + flag | `Phase21_CP2K完整几何优化收敛审计.md` |
| 6 | 是否正确处理 MAX_ITER？ | **是**：`GEO_OPT_NOT_CONVERGED`；真实 8 步输出回归 | 同上 |
| 7 | 是否解决 BFGS 能量振荡？ | **诊断清楚，未解决**：trust radius/步长过大；UPA 未重跑 | `Phase21_UPA_QM优化器稳定性与几何优化报告.md` |
| 8 | 是否比较了 LBFGS、CG 或更保守 BFGS？ | **仅小体系验证**；UPA 未执行 | 同上 §3 |
| 9 | 是否有可复用 WFN 和 checkpoint？ | Phase 20 **无 WFN**；Phase 21 小体系 WFN 写/读已验证；UPA 尚无 | 同上 §4 |
| 10 | 是否达到 300 Ry 最终几何优化标准？ | **否**；300 Ry UPA 未运行 | `Phase21_300Ry精度与HPC资源可行性报告.md` |
| 11 | 如果未达到，最后执行到哪一步？ | Phase 20 250 Ry 8 步 MAX_ITER；Phase 21 诊断 + 小体系验证 + HPC 包 | 同上 |
| 12 | 是否获得同几何 250/300 Ry 逐原子力对照？ | **否**；300 Ry 输出不存在；输入几何相同（0.0 Å） | 同上 §1/§4 |
| 13 | 是否完成 300 Ry improper 关键锚点？ | **否**；4 个输入 `NOT_RUN`；Phase 19 仅有一个 300 Ry dev+5 历史点 | 同上 §3 |
| 14 | Phase 20 improper 正负偏转标签是否纠正？ | **是**：signed = wrap(achieved−180)；最低点 signed +5° | `Phase21_UPA_improper数据定义与拟合审计.md` |
| 15 | 曲率拟合是否采用明确的物理定义？ | **是**：`E=c+bθ+aθ²`；`k=2a`；顶点/R²/RMSE/残差 | 同上 §4 |
| 16 | 失败计算是否被排除在相对能量拟合之外？ | **是**：QM 需 OK_ENERGY/exit 0/SCF/SHA/geometry；MM 需完成/rc 0/能量/顺序 | 同上 §3 |
| 17 | CP2K restraint 是否在 GEO_OPT 中经过实际验证？ | **小体系是**：K=50 生效，K=200 SCF 失败；UPA 未验证 | `Phase21_CP2K_torsion_restraint验证报告.md` |
| 18 | 是否完成 UPA 稠合芳环新的 QM 参考？ | **否**：13 点输入 `NOT_RUN` | `Phase21_UPA_improper数据定义与拟合审计.md` §6 |
| 19 | T1 是否获得人工审核？ | **否**：11/11 PENDING，未代签 | `Phase21_T1专家审核决策摘要.md` |
| 20 | 是否存在任何真实 UPA–Zr₆ E_int？ | **否**；无三件套、无 BSSE、无 host/guest/complex QM | `Phase21_计算推进与门控矩阵.md` |

---

## 5. 门控

| 门控 | 状态 |
|---|---|
| A：T1 | **`BLOCKED`** |
| B：UPA QM | **`PARTIAL`** |
| C：UPA 力场 | **`PARTIAL`** |
| D：DFT | **`PARTIAL`** |
| E：计算基础设施 | **`PASS`** |
| F：局部 QM | **`BLOCKED`** |
| G：交叉力场 | **`NO_GO`** |
| H：生产 MD | **`NO_GO`** |
| **总体** | **`CONDITIONAL_GO`** |

详见 `00_项目管理/Phase21_计算推进与门控矩阵.md`。

---

## 6. 环境与基础设施修复

### 6.1 环境 `__pycache__` 恢复

进入 Phase 21 时，portability 检查报 827 项环境 `__pycache__` 缺失/哈希不符。原因：Phase 13 曾把环境 pycache 移入
`.tmp/runs/2026-12-07/phase13/pycache/`，但 `runtime_sha256.csv` 仍按原路径与哈希校验。

Phase 21 从该 `.tmp` 归档按 SHA-256 精确恢复：

- 645 个缺失文件 → `Phase21_环境pycache恢复账本.csv`
- 182 个哈希不符文件 → `Phase21_环境pycache修复账本.csv`
- 恢复后 portability **PASS=11 WARN=0 FAIL=0**

未重写 `runtime_sha256.csv`，未删除 `.tmp` 归档。

### 6.2 WFN 打印的真实缺陷

CP2K 2026.2 在本机二进制上：

- `&SCF &PRINT &RESTART ON &EACH &QS_SCF 1` → 在 `write_mo_set_to_restart` 崩溃（SIGABRT）；
- `&RESTART ON`（无 `&EACH`）、`QS_SCF 0`、`QS_SCF 20` → 正常退出并生成 `-RESTART.wfn`。

Phase 21 的正式输入已改为无 `&EACH` 的稳定写法；崩溃输入保留在
`optimizer_validation/wfn_each1_crash_evidence/` 与 `restart_validation/*/wfn_each1_crash_evidence/`。

---

## 7. 交付清单

1. `00_项目管理/Phase21_基线与Phase20审计.md`
2. `00_项目管理/Phase21_计算推进与门控矩阵.md`
3. `00_项目管理/Phase21_300Ry精度与HPC资源可行性报告.md`
4. `04_MOF_MCOF/Phase21_CP2K完整几何优化收敛审计.md`
5. `04_MOF_MCOF/Phase21_CP2K_torsion_restraint验证报告.md`
6. `04_MOF_MCOF/Phase21_QM_master_run_summary.csv`
7. `04_MOF_MCOF/Phase21_QM_master_run_summary.json`
8. `03_UPA分子研究/Phase21_UPA_QM优化器稳定性与几何优化报告.md`
9. `03_UPA分子研究/Phase21_UPA_improper数据定义与拟合审计.md`
10. `04_MOF_MCOF/Phase21_T1专家审核决策摘要.md`
11. `99_执行报告/Phase21_执行报告.md`（本文件）
12. `00_项目管理/Phase21_新增文件SHA256.csv`
13. `00_项目管理/Phase21_HPC_submission_bundle/`（独立 HPC 包）

---

## 8. 边界与禁止

- 没有把 250 Ry 写成生产精度。
- 没有把 Phase 20 八步预优化写成收敛。
- 没有仅凭最低能量挑选结构。
- 没有忽略 RMS force / displacement 标准。
- 没有把错误 mode 写成弛豫扫描。
- 没有把请求角冒充实际有符号偏转。
- 没有把单一 improper 曲率差全部归因于 K。
- 没有修改 Phase 15 原始 frcmod。
- 没有把乙酰胺结果冒充 UPA 本体。
- 没有把未优化 MMFF 起始结构上的扫描写成平衡 QM 势能面。
- 没有伪造 T1 签字。
- 没有在 T1 未批准时执行 UPA–Zr₆ QM。
- 没有生成没有三件套和 BSSE 证据的 E_int。
- 没有启动生产级 MD、PMF 或 GCMC。
- 没有把 `NOT_RUN` / HPC 包写成已执行或已获得结果。
