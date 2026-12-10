# Phase 22 执行报告

**阶段：** Phase 22
**日期：** 2026-12-10（UTC）
**唯一基线：** `15de070430d2efb5c05b072cd036834d7910630f`
**主题：** HPC 计算落地、UPA Neutral 高精度 DFT 优化与 GAFF2 稠合环 improper 重建
**总体门控：** `CONDITIONAL_GO`

> **一句话：** Phase 22 把 Phase 21 的“准备”变成了可验证的作业包和正确的 improper 坐标定义，并冻结了 250/300 Ry 受力判据；但 **300 Ry 受力比较、Neutral UPA 收敛几何、C16/C17 QM 参考、UPA WFN 续算验证、T1 签字和 E_int/BSSE 仍未获得**。没有提交任何远程 HPC 作业。

---

## 0. 交付物

| # | 文件 | 说明 |
|---:|---|---|
| 1 | `00_项目管理/Phase22_基线与Phase21审计.md` | P0 |
| 2 | `00_项目管理/Phase22_HPC作业包一致性与提交安全报告.md` | P1 |
| 3 | `00_项目管理/Phase22_DFT_cutoff与逐原子受力收敛报告.md` | P2 |
| 4 | `00_项目管理/Phase22_计算推进与门控矩阵.md` | 门控 |
| 5 | `00_项目管理/Phase22_HPC_submission_bundle/` | 19 输入 / 30 静态文件 |
| 6 | `03_UPA分子研究/Phase22_UPA_Neutral_QM优化报告.md` | P3 |
| 7 | `03_UPA分子研究/Phase22_UPA_improper拓扑与扫描坐标审计.md` | P4 |
| 8 | `03_UPA分子研究/Phase22_C16_C17_QM参考策略报告.md` | P5 |
| 9 | `04_MOF_MCOF/Phase22_CP2K受约束几何优化方法验证.md` | P6 |
| 10 | `04_MOF_MCOF/Phase22_QM_master_run_summary.csv` | 主登记表 |
| 11 | `04_MOF_MCOF/Phase22_QM_master_run_summary.json` | 主登记表 |
| 12 | `99_执行报告/Phase22_执行报告.md` | 本文件 |
| 13 | `00_项目管理/Phase22_新增文件SHA256.csv` | 新增文件 SHA |

数据/代码：`Phase22_UPA_improper数据.csv`、`Phase22_UPA_improper分析.json`、`Phase22_force_criteria.json`、`07_科研代码/scripts/phase22_*`、`07_科研代码/tests/test_phase22_*.py`。

---

## 1. P0 基线与历史证据冻结

| 检查 | 结果 |
|---|---|
| 本地 HEAD vs GitHub main | `15de070` = `origin/main`，无后续提交 |
| 工作区 | 已跟踪文件干净；未跟踪仅历史 Zeo++ 源码树与乱码空目录 |
| Phase 14–20 SHA | missing 0；Phase 19 恰有 1 条已登记 changed；其余 0 |
| Phase 21 SHA | 268 行，missing 0 / changed 0 / unlisted 0 |
| 测试基线 | 342 项（341 PASS、1 SKIP） |
| CP2K 残留进程 | 0 |
| 内存 / WSL1 | MemFree ≈6.3 GB；SwapFree ≈34 GB；CP2K 2026.2 SHA `a0be1089…d8e4` |
| Phase 21 登记输入 | 96 行（Phase 21 自身 45 行，19 行有输出） |
| Phase 21 bundle | 26 个 `.inp` / manifest 24 行 / 2 orphan |
| Phase 21 fused scan | 13 个输入；12 个非零点破坏键长，最大 0.458 Å |

详见 `Phase22_基线与Phase21审计.md`。Phase 21 原始报告、bundle、UPA QM、improper QM 目录全部只读，未回写。

---

## 2. P1 HPC 作业包修复

**根因：** `phase21_hpc_bundle.py` 复制前不清空目标目录，`submit_all_*.sh` 用通配符；因此残留 `upa_fire.inp`、`upa_fire2.inp`，manifest 24 行而实际 26 个输入。

**修复：**

* 新 `phase22_hpc_bundle.py`：显式 allowlist，staging → 独立验证 → 移动到正式目录；
* 新 `phase22_verify_bundle.py`：manifest/SHA/文件三方一一对应，orphan、FIRE、fused、production、READY 未授权全部检查；
* 新 `submit_phase22_slurm.sh` / `submit_phase22_pbs.sh`：默认 dry-run，显式 `--submit`，只认 manifest 的 `READY`，无 glob，默认最多 1 个作业；
* 新 `run_phase22_one.sh`：SHA 校验、拒绝覆盖、17 项资源记录、输出 SHA；
* `excluded_registry.csv`：26 个 Phase 21 输入逐项处置。

**结果：** 19 输入 / 30 静态文件，验证 PASS；FIRE/FIRE2 不在 manifest；13 个 fused 全部 `INVALID_GEOMETRY_PENDING_REBUILD`；200 步 production `HELD_UNTIL_SCREEN`；**未提交任何远程作业**。

---

## 3. P2 300 Ry 受力精度

* 250 Ry 参考合法：46 原子、SCF 21 步、exit 0、`PROGRAM ENDED`、峰值 RSS 8701 MB（`ps_sampling`）、输出 SHA `ab932fc8…1548`。
* 250 Ry 与 300 Ry 输入几何逐坐标差 **0.0 Å**；元素顺序、电荷、多重度、XC、D3、基组、Poisson、box、SCF 一致。
* 判据在 300 Ry 运行前冻结：相对 RMS ≤5%（仅 `|F250|≥1e-3`）、最大分量 ≤1×10⁻⁴ Ha/bohr、相关 ≥0.999。
* 真实 250 Ry 的 138 个分量中 41 个 `<1e-3`、129 个 `<1e-2`，故近零分量只用绝对误差。
* **300 Ry 未运行**：本机 6.3 GB 可用 < 11.9 GB 需求；`status=NOT_RUN`，无逐原子对照表。

---

## 4. P3 Neutral UPA 几何优化

* 4 个 20 步筛选输入：BFGS default / TR0.10 / TR0.05 / LBFGS；
* 去掉注释、`PROJECT`、`OPTIMIZER`、`TRUST_RADIUS` 后逐字节相同；
* 四项阈值、300 Ry、TZV2P、PBEsol-D3(BJ)、30 Å、ANALYTIC、SMEAR OFF 全部一致；
* 资源闸门拒绝（10100 + 1800 > 6334 MB），**未运行**；
* 生产续算生成器要求该方案自己的最后一帧 + `-pos-1.xyz` + `-RESTART.wfn` + `-1.restart`，缺失即拒绝；不同优化器的 Hessian 不复用；
* **无收敛 Neutral UPA 几何；UPA WFN 未验证。**

---

## 5. P4 GAFF2 improper 拓扑重建

按 Amber 规范（第 4 原子为负 = improper；中心 = 第 3 原子；第 3 原子为负 = ignore 1-4）：

| 角色 | Phase 16 中心优先 | Amber 实际顺序 | 可行性 |
|---|---|---|---|
| 酰胺 | 6/5/7/8 | **5/8/6/7** | 刚性可扫描 |
| C16 | 25/24/26/46 | **24/26/25/46** | 刚性可扫描（H19 末端） |
| C17 | 26/25/27/22 | **22/25/26/27** | 环闭合，需集合坐标 |
| C12 | 19/18/20/27 | **20/27/19/18** | 环闭合，需集合坐标 |

* 41 行逐 improper 明细写入 `Phase22_UPA_improper数据.csv`；
* neutral/N9+/N17+ 的 mol2 与 prmtop 原子名/类型逐一一致；
* Phase 21 的 13 点 fused scan：12 个非零点破坏键长，+30° 最大 0.458 Å（N6–C10 Δ=0.3868、N6–C12 Δ=0.1138，与任务书一致），全部标 `INVALID_GEOMETRY_PENDING_REBUILD`；
* 原始 Phase 15/21 文件未修改。

---

## 6. P5 C16/C17 QM 参考

* C16：13 个修正输入（−30…+30°），只移动 H19，所有键长变化 <1.3×10⁻¹⁵ Å；但建立在 Phase 20 8 步未收敛几何上，`WAIT_GEOMETRY`；
* C17：`QM_REFERENCE_PENDING_METHOD`，不生成假数值；
* 未运行任何 C16/C17 QM；无 QM 能量、MM 能量、拟合参数、R²/RMSE；
* 未修改任何 Phase 15 frcmod。

---

## 7. P6 受约束几何优化方法验证

见 `04_MOF_MCOF/Phase22_CP2K受约束几何优化方法验证.md`。本机 9 原子乙酰胺：K=10 **四项收敛**（18 步，最终偏离 −7.965°，derived restraint 0.193 kcal/mol）；K=20 **四项收敛**（19 步，−6.274°，0.240 kcal/mol）；K=50 为 Phase 21 冻结参考（30 步 MAX_ITER，−3.774°，位移未过）；K=200 仍拒绝用于 UPA。restraint 能量与 QM 能量分开记录，约束扫描不写成弛豫势能面。

---

## 8. P7 T1

11 项审核仍全部 `PENDING`，reviewer/date/signature 全空；**未代签**；A/F `BLOCKED`；未执行任何 host/guest/complex QM；无 E_int/BSSE。

---

## 9. P8 测试与质量

* 新增 4 个测试文件、64 项测试：
  * `test_phase22_hpc_bundle.py`：manifest/孤儿/FIRE/fused/production/READY 闸门；
  * `test_phase22_force_compare.py`：缺原子/重复/非连续/非有限/元素顺序/几何/SCF/exit/RUN_TYPE/SHA；
  * `test_phase22_improper_topology.py`：Amber 顺序、中心位、环闭合、刚体旋转键长；
  * `test_phase22_upa_inputs.py`：四项阈值、WFN 策略、续算拒绝、资源闸门。
* 全量：**406 项（405 PASS、1 SKIP）**；
* portability / navigation / SHA verify 见 §11。

---

## 10. 门控

| 门控 | 状态 |
|---|---|
| A T1 | `BLOCKED` |
| B UPA QM | `PARTIAL` |
| C UPA 力场 | `PARTIAL` |
| D DFT | `PARTIAL` |
| E 计算基础设施 | `PASS`（作业包层；目标集群 smoke 未执行） |
| F 局部 QM | `BLOCKED` |
| G 交叉力场 | `NO_GO` |
| H 生产 MD | `NO_GO` |
| **总体** | **`CONDITIONAL_GO`** |

---

## 11. 验收命令与结果

```
py -3.12 07_科研代码/scripts/check_portability.py
py -3.12 07_科研代码/scripts/validate_workspace_navigation.py
py -3.12 07_科研代码/scripts/phase22_verify_bundle.py
py -3.12 07_科研代码/scripts/phase22_build_sha_manifest.py --verify
py -3.12 -m unittest discover -s 07_科研代码/tests -p "test_*.py"
```

结果记录：

| 检查 | 结果 |
|---|---|
| `check_portability.py` | **PASS=11 WARN=0 FAIL=0** |
| `validate_workspace_navigation.py` | **issues=0**（6 条历史 `.tmp` 归档 warning，允许） |
| `phase22_verify_bundle.py` | **ok=true**；19 输入 / 30 静态文件；problems=[] |
| `phase22_build_sha_manifest.py --verify` | **124 行**，missing 0 / changed 0 / unlisted 0 |
| 全量 unittest | **406 项（405 PASS、1 SKIP）** |
| CP2K 进程 | 收工时 0 个 |
| 内存恢复 | 小体系运行后 MemFree 回到 ≈6.4 GB |

---

## 12. 最终 22 问

所有证据文件的 SHA-256 见 `00_项目管理/Phase22_新增文件SHA256.csv`（124 行，missing 0 / changed 0 / unlisted 0）。下表只引用关键证据路径与数值。

| # | 问题 | 答案 | 证据 / 数值 | 不能得出的结论 |
|---:|---|---|---|---|
| 1 | 最新 HEAD 是否为 `15de070` 的后续版本？ | **否**，HEAD = `15de070` = `origin/main` | `git rev-parse HEAD origin/main` | 不能据此声称远程仓库未来不会变 |
| 2 | Phase 14–21 历史 SHA 是否完整？ | **是**（Phase 19 恰 1 条已登记 changed） | `Phase22_基线与Phase21审计.md` §3 | 不能把 Phase 19 的 1 条 changed 说成 0 |
| 3 | Phase 21 bundle 的 24/26 不一致是否修复？ | **已定位并隔离**；Phase 22 新 bundle 19/19 一一对应 | `excluded_registry.csv`、`phase22_verify_bundle.py` | Phase 21 bundle 本身未被重写 |
| 4 | FIRE/FIRE2 是否已排除？ | **是**，`EXCLUDED_INPUT_ERROR`，不在 manifest | 同上 | 不能声称它们在集群上可用 |
| 5 | fused-ring 旧输入是否已阻止提交？ | **是**，13 个全部 `INVALID_GEOMETRY_PENDING_REBUILD` | `Phase22_UPA_improper分析.json` | 不能把旧输入的能量当 QM 参考 |
| 6 | 200 步生产候选是否等待筛选？ | **是**，`HELD_UNTIL_SCREEN`，不在 manifest | `excluded_registry.csv` | 不能提前跑 production |
| 7 | HPC `.resources` 是否记录真实 RSS 和墙钟？ | **脚本已实现**；本机小体系有真实记录；**无远程运行** | `run_phase22_one.sh`、`Phase21_restraint` 记录 | 不能把未运行的脚本说成已验证 |
| 8 | HPC binary 和 data directory 是否验证？ | **本机已验证**（2026.2、SHA、data 文件）；**目标集群未验证** | `Phase22_HPC作业包一致性与提交安全报告.md` §7 | 不能假设集群与本机相同 |
| 9 | 是否完成 250/300 Ry 同几何受力比较？ | **否**，`NOT_RUN` | `force250_300_comparison.json` | 不能编造逐原子差 |
| 10 | 300 Ry 是否通过冻结判据？ | **未运行，无法判定** | `Phase22_force_criteria.json` | 不能说通过或不通过 |
| 11 | 未通过时是否完成下一 cutoff？ | **不适用** | — | 不能提前生成 350 Ry 结果 |
| 12 | 是否完成 Neutral UPA 优化器筛选？ | **输入完成，运行未开始** | `screening_plan.csv` | 不能把输入当筛选结果 |
| 13 | 哪个优化器最好？ | **无法判定**；只有 Phase 21 9 原子数据 | `Phase22_UPA_Neutral_QM优化报告.md` §4 | 不能预设 TR0.05/LBFGS 更好 |
| 14 | 是否获得收敛 Neutral UPA 结构？ | **否** | Phase 20 四项全超限 | 不能把 8 步结构当结果 |
| 15 | 四项 GEO_OPT 指标是否全部通过？ | **否** | `preopt_audit_phase21.json` | 不能只看完成标记 |
| 16 | WFN 是否在真实 UPA 上保存/续算？ | **否**；仅水二聚体验证 | `Phase22_UPA_Neutral_QM优化报告.md` §6 | 不能把小体系验证等同 UPA |
| 17 | Phase 16 中心优先问题是否修复？ | **是**；C16=`24/26/25/46`，C17=`22/25/26/27`，C12=`20/27/19/18` | `Phase22_UPA_improper数据.csv` | 不能把中心优先当参数顺序 |
| 18 | Phase 21 fused 错误轴/键长畸变是否勘误？ | **是**；12/13 破坏，最大 0.458 Å | `phase21_fused_scan_errata.csv` | 不能把旧 13 点当有效曲线 |
| 19 | C16 是否获得正确 QM 参考？ | **否**；输入 `WAIT_GEOMETRY` | `c16_scan_manifest.csv` | 不能把输入当能量 |
| 20 | C17 是否建立可靠环耦合方法？ | **否**；`QM_REFERENCE_PENDING_METHOD` | `C17_method_options.json` | 不能强行生成 13 点 |
| 21 | T1 是否取得真实人工审核？ | **否**；11 项 `PENDING` | Phase 21 T1 表 | 不能代签 |
| 22 | 是否存在真实 UPA–Zr₆ E_int/BSSE？ | **否** | 无 host/guest/complex QM | 不能把模型值当实测 |

---

## 13. 科研原则执行情况

**结构化学正确性 > DFT 精度 > 几何收敛 > QM/MM 参数验证 > 计算数量。**

本阶段没有为了“跑出结果”而：

* 降低 300 Ry 或收敛标准；
* 用另一套几何替代 force250；
* 把中心优先列表当 dihedral；
* 用单原子旋转稠合环；
* 把乙酰胺当 UPA；
* 用 C12 冒充 C16/C17；
* 在筛选前跑 production；
* 伪造 T1 签字或 E_int。

---

## 14. Phase 23 建议

1. 在目标 HPC 上完成 preflight + smoke，记录真实资源；
2. 完成 250/300 Ry 受力比较；不通过则 350 Ry；
3. 完成 Neutral UPA 4 方案筛选，按梯度/trust radius/SCF/几何选续算；
4. 在收敛几何上重建 C16 13 点扫描；
5. 验证 K=10/20 后，用 restrained GEO_OPT 处理 C17 环耦合；
6. T1 取得真实签字后才考虑 UPA–Zr₆ 局部 QM；
7. 仍未获得上述结果前，不得启动生产 MD/PMF/GCMC。
