# Phase 24 Neutral UPA DFT 优化报告

**研究对象：** Neutral UPA，46 原子，charge 0，multiplicity 1。
**本阶段结论：** **仍未获得收敛的 Neutral UPA 几何。** Phase 24 完成的是「几何证据不可伪造」的代码链、WFN 读取判据的真实标定，以及本地可执行的提交包；46 原子作业因无 cutoff QC 而未生成、未提交。

---

## 1. 计算链与当前停点

```
smoke_test (READY)
  → smoke_qc（需目标集群真实输出，scope 由 preflight 推导）
  → force_convergence (WAIT_SMOKE_QC)
  → cutoff_force_qc（需 300/350/400 Ry PASS + 250 Ry 同 build 重跑）
  → optimizer_screen (WAIT_FORCE_QC，输入未生成)
  → screen_qc（需真实筛选输出）
  → optimizer_continuation s1..s4 (WAIT_SCREEN_QC)
  → GEO_OPT 四项收敛 + 单帧 final XYZ
  → geometry_evidence
  → C16 (WAIT_GEOMETRY)
```

当前停在第一步：只有本地 `LOCAL_REFERENCE_BUILD` 的 6 原子 WFN 实验，没有目标集群 smoke。

---

## 2. 起始几何（未改变）

| 项目 | 值 |
|---|---|
| 文件 | `03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz` |
| SHA-256 | `8d2865671f7e042e5491964c1a25c2e2e72f681ec1910942906b51841fb1c492` |
| 原子数 | 46 |
| 状态 | **未收敛**（Phase 20 8 步） |
| 是否可作为 C16 参考 | **不可以**（不是四项收敛结构） |

---

## 3. 方法与收敛判据

| 项目 | 值 |
|---|---|
| 泛函 | PBEsol + D3(BJ)，`REFERENCE_FUNCTIONAL PBEsol` |
| 基组/赝势 | TZV2P-MOLOPT-GTH / GTH-PBE-q* |
| cutoff | 由通过 QC 的候选决定（300/350/400 Ry），不预设 |
| REL_CUTOFF | 80 Ry |
| box | 30 Å，`PERIODIC NONE`，`PSOLVER ANALYTIC` |
| SCF | EPS_SCF 1e-6，MAX_SCF 100，OUTER_SCF 10，SMEAR OFF |
| 收敛阈值 | MAX_DR 3×10⁻³、RMS_DR 1.5×10⁻³、MAX_FORCE 4.5×10⁻⁴、RMS_FORCE 3×10⁻⁴ |

四项同时满足只是必要条件；还必须：

* exit 0、`PROGRAM ENDED`、无 abort、无输入错误；
* **至少一条** `SCF run converged` 且 0 条失败；
* `GEOMETRY OPTIMIZATION COMPLETED`（不是 MAX_ITER）；
* 四个 CP2K convergence flag 全 YES；
* 46 原子、元素顺序与参考一致、无非有限坐标、键长偏差 ≤ 0.35 Å；
* restart 坐标与最后一帧 ≤ 1×10⁻³ Å；
* trajectory 最后一帧与独立单帧文件 ≤ 1×10⁻⁸ Å。

---

## 4. 本阶段新增：几何证据的「单帧」契约

Phase 23 的缺陷是 `final_xyz` 指向完整 trajectory，下游读第 0 帧。Phase 24：

1. `read_trajectory()` 严格解析所有帧：原子数、元素顺序、有限坐标、截断；
2. `extract_final_xyz()` 把最后一帧写到独立文件，写入后再读回比较坐标（≤1e-8 Å）；
3. 证据 JSON 同时记录：
   * trajectory 路径/SHA/帧数/最后一帧索引/最后一帧坐标摘要；
   * final XYZ 路径/SHA/坐标摘要/帧数；
   * `trajectory_last_frame_coordinates_equal_final_xyz`；
   * `max_coord_delta_trajectory_vs_final_A`。
4. `validate_evidence()` 重新打开 input/output/resources/exit_code/trajectory/final XYZ/restart/WFN，重算 SHA、重解析四项判据、重读方法（cutoff/REL_CUTOFF/basis/XC/D3/box/PSOLVER/charge/multiplicity）；任何字段缺失都不得 PASS。

状态定义：

* 四项通过 + 无频率：`GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED`；
* 缺任一条件：`GEO_OPT_PENDING` 且带原因列表。

---

## 5. 频率

未执行任何 Hessian/频率计算。

* 46 原子完整 Hessian 约需 276 次单点（Phase 20 估算）；
* 本机不可行，目标集群需单独资源评估；
* 因此即使将来四项收敛，也只能写 `GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED`；
* `frequency_verified` 在任何情况下都不会被 `GEO_OPT` 完成标记置真。

---

## 6. 结构化学检查（尚未执行）

收敛几何出现后才做：

* 酰胺平面性与 C5=O1、C5–N1、C5–N2；
* 稠合五元/六元环键长与环闭合；
* C16/C17 局部几何（与 improper 参考直接相关）；
* N3/N6/N9 环境；
* C–C、C–N、C–O 键长与关键键角；
* 非物理环扭曲。

当前没有收敛几何，以上全部**未执行**。

---

## 7. 状态

| 项目 | 状态 |
|---|---|
| Neutral UPA 收敛几何 | **不存在** |
| 筛选运行 | `NOT_RUN` |
| 续算 | 未生成 |
| UPA WFN 读取验证 | **未验证**（解析器仅在水二聚体上标定） |
| 频率 | 未执行 |
| 门控 B | `PARTIAL` |
| 门控 D | `PARTIAL` |

---

## 8. 不能得出的结论

* 本阶段没有 UPA 能量、力、几何或频率结果；
* 本地 6 原子 WFN 实验不代表 UPA 可跑；
* 250 Ry 不是生产精度；300 Ry 未验证；
* 四项收敛不等于局部极小值（缺频率）；
* 不得把 `NOT_RUN` / `WAIT_*` 写成完成。
