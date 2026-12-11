# Phase 23 Neutral UPA DFT 优化报告

**研究对象：** Neutral UPA，46 原子，charge 0，multiplicity 1。
**本阶段结论：** **仍未获得收敛的 Neutral UPA 几何。** Phase 23 完成的是“可执行、可验收、不可造假”的计算链代码与本地 6 原子 smoke；46 原子 UPA 作业因 cutoff QC 未通过而未生成/未提交。

---

## 1. 计算链与当前停点

```
smoke_test (READY)
  → smoke_qc (需要目标集群真实输出)
  → force_convergence (WAIT_SMOKE_QC)
  → cutoff_force_qc (需要 300/350/400 Ry PASS)
  → optimizer_screen (WAIT_FORCE_QC，输入尚未生成)
  → screen_qc (需要真实筛选输出)
  → optimizer_continuation s1..s4 (WAIT_SCREEN_QC)
  → GEO_OPT 四项收敛
  → geometry_evidence
  → C16 (WAIT_GEOMETRY)
```

当前停在第一步：`smoke_qc` 只有 `LOCAL_REFERENCE_BUILD`，不能提升 `force_convergence`。

---

## 2. 本阶段真实执行的计算

| 计算 | 体系 | 状态 | 结果 |
|---|---|---|---|
| 水二聚体 `ENERGY_FORCE`，300 Ry | 6 原子 | 已运行（本机 WSL1） | exit 0，SCF 11 步，6 原子力表，wall 116 s，RSS `RSS_UNAVAILABLE` |
| 同输入、去掉 `&FORCES ON` | 6 原子 | 已运行（诊断） | exit 0，但**无力表** → 证明 Phase 22 输入缺陷 |
| UPA 46 原子 300 Ry | 46 原子 | **未运行** | 本机 6.6 GB < 11.9 GB；无 HPC 授权 |

`03_UPA分子研究/Phase23_UPA_QM/smoke_local/` 保存 smoke 的输入副本、输出、exit code、resources、jobmeta 与 `smoke_qc_local.json`。这是**系统检查**，不是 UPA 结果。

---

## 3. 输入与方法（QC 通过后使用的定义）

| 项目 | 值 |
|---|---|
| 起始几何 | `Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz` |
| SHA-256 | `8d2865671f7e042e5491964c1a25c2e2e72f681ec1910942906b51841fb1c492` |
| 状态 | 未收敛（Phase 20 8 步） |
| 泛函 | PBEsol + D3(BJ)，`REFERENCE_FUNCTIONAL PBEsol` |
| 基组/赝势 | TZV2P-MOLOPT-GTH / GTH-PBE-q* |
| cutoff | 由通过 QC 的候选决定（300/350/400 Ry），不预设为 300 |
| REL_CUTOFF | 80 Ry |
| box | 30 Å，`PERIODIC NONE`，`PSOLVER ANALYTIC` |
| SCF | EPS_SCF 1e-6，MAX_SCF 100，OUTER_SCF 10，SMEAR OFF |
| 收敛阈值 | MAX_DR 3e-3、RMS_DR 1.5e-3、MAX_FORCE 4.5e-4、RMS_FORCE 3e-4 |

---

## 4. 优化器筛选

四种方案 A–D 的设计、生成条件、分析器与排序规则见：

`00_项目管理/Phase23_Neutral_UPA优化器筛选与续算报告.md`

要点：

* 没有 cutoff QC → 不生成输入（当前状态）；
* 除优化器/trust radius 外逐字节相同；
* 20 步 `MAX_ITER` 是筛选，不是收敛；
* 选择依据是力/Four-criteria 趋势、trust radius、振荡、SCF、几何与资源，不是最低总能量。

---

## 5. 续算与 WFN

* `--stage s1..s4 --max-iter 50`，每阶段独立 PROJECT/输出/SHA；
* 使用前一阶段最后一帧 + 匹配 WFN；
* `SCF_GUESS RESTART`；
* 不复用 Hessian；
* 操作员复制 WFN 到 `wfn_copy_to`，生成器不复制二进制；
* 第二次真实读取成功前，`WFN_UPA_VERIFIED = false`。

---

## 6. 收敛判据与“频率未验证”

四项同时满足只是必要条件：

| 指标 | 阈值 |
|---|---:|
| MAX_DR | ≤ 3.0×10⁻³ bohr |
| RMS_DR | ≤ 1.5×10⁻³ bohr |
| MAX_FORCE | ≤ 4.5×10⁻⁴ Ha/bohr |
| RMS_FORCE | ≤ 3.0×10⁻⁴ Ha/bohr |

还要求 CP2K `GEOMETRY OPTIMIZATION COMPLETED`、四个 convergence flag 全 YES、exit 0、SCF 全收敛、最终 XYZ 与最后轨迹帧一致。

没有 Hessian/频率时，只能写：

`GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED`

`geometry_evidence` JSON 固定包含：

```json
{"frequency_verified": false,
 "note": "GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED: ... without a Hessian."}
```

46 原子完整 Hessian 约需 276 次单点（Phase 20 估算），本机不可行，目标集群也需单独资源评估。

---

## 7. 结构化学检查（尚未执行）

收敛几何出现后必须检查：

* 酰胺平面性与 C5=O1、C5–N1、C5–N2；
* 稠合五元/六元环键长与环闭合；
* C16/C17 局部几何（与 improper 参考直接相关）；
* N3/N6/N9 环境；
* C–C、C–N、C–O 键长；
* 关键键角；
* 非物理环扭曲。

当前没有收敛几何，以上全部**未执行**。代码中 `phase23_upa_screen_analyze` 已对筛选/续算结构做 mol2 键长偏差检查（>0.35 Å 即拒绝），但这不是完整的结构化学审查。

---

## 8. 状态

| 项目 | 状态 |
|---|---|
| Neutral UPA 收敛几何 | **不存在** |
| 筛选运行 | `NOT_RUN` |
| 续算 | 未生成 |
| WFN 验证 | **未验证** |
| 频率 | 未执行 |
| 门控 B | `PARTIAL` |
| 门控 D | `PARTIAL` |

---

## 9. 不可得出的结论

* 本阶段没有 UPA 能量、力、几何或频率结果；
* 本地 smoke 通过不代表 UPA 可跑；
* 250 Ry 不是生产精度；300 Ry 未验证；
* 四项收敛不等于局部极小值（缺频率）；
* 不得把 `NOT_RUN`/`WAIT_*` 写成完成。
