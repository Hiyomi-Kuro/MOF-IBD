# Phase 23 UPA C16 improper QM 参考报告

**目标：** 在**已收敛**的 Neutral UPA 几何上，给出 C16 improper 的 QM/MM 同几何参考。
**本阶段结果：** **没有生成 C16 扫描输入，也没有任何 QM 能量。** 原因不是代码未完成，而是收敛几何不存在：`geometry_evidence` 无法通过。状态保持 `WAIT_GEOMETRY`。

---

## 1. 拓扑（Phase 22 已修正，本阶段复核）

| 项目 | 值 |
|---|---|
| Amber 顺序 | **24-26-25-46** = C15–C17–C16–H19（中心原子在第 3 位） |
| 参数模式 | `cc-cc-cd-ha` |
| K | 10.5 kcal/mol |
| phase | 180° |
| periodicity | 2 |
| 可扫描性 | `RIGID_FRAGMENT_ROTATION` |
| 移动原子 | 仅 H19（末端氢） |

Phase 22 的结论是：C16 的 `k-l` 键（C16–H19）不在环内，切掉后 H19 是孤立片段，因此绕 C17–C16 轴的刚性旋转只改变 improper，保持全部键长。

`phase23_build_c16_inputs.py` 启动时重新读取：

* `03_UPA分子研究/Phase22_UPA_improper分析.json`（mol2/frcmod/prmtop SHA）；
* `03_UPA分子研究/Phase22_UPA_improper数据.csv`（C16 行 quartet 与 `scan_feasibility`）；
* Phase 15 的 `UPA_neutral_gaff2.mol2`、`.frcmod`、`UPA_neutral.prmtop` 实物 SHA。

任一 SHA 与 Phase 22 审计值不同，立即拒绝并要求重新审计拓扑。quartet 不是 `24/26/25/46` 或 feasibility 不是 `RIGID_FRAGMENT_ROTATION` 也拒绝。

---

## 2. 几何门控：不允许人工声明“CONVERGED”

Phase 22 的接口是：

```
--geometry <xyz> --geometry-status CONVERGED
```

只要输入这个词，任何 XYZ 都会被当作收敛结构。Phase 23 **删除该参数**（测试断言传入会报错），改为：

```
--geometry <final.xyz> --geometry-evidence <geo_opt_validation.json>
```

证据由 `phase23_upa_screen_analyze.py --geo-opt` 从真实输出生成。生成器再次独立校验：

| 检查 | 失败即拒绝 |
|---|---|
| evidence `kind = geometry_evidence` | `WRONG_EVIDENCE_KIND` |
| `status = GEO_OPT_CONVERGED` | `GEOMETRY_STATUS=…` |
| exit code 0（含 `.exit_code` 文件） | `EXIT_CODE_NOT_ZERO` |
| `PROGRAM ENDED` | `PROGRAM_ENDED_FALSE` |
| SCF 收敛 | `SCF_CONVERGED_FALSE` / 重解析 |
| 四项判据 + 四个 CP2K flag | `CRITERIA_PASS_FALSE` / `FLAGS_FALSE` |
| `GEOMETRY OPTIMIZATION COMPLETED` | `GEO_OPT_COMPLETED_FALSE` |
| 46 原子、元素顺序 = mol2 | `ATOM_COUNT` / `ELEMENT_ORDER` |
| input/output 实物 SHA | `*_SHA_MISMATCH` |
| final XYZ SHA = evidence = 最后一帧 | `GEOMETRY_SHA_DIFFERS_*` |
| 坐标有限 | `NON_FINITE_COORDINATE` |
| evidence cutoff = `--cutoff` | `EVIDENCE_CUTOFF` |
| cutoff force QC PASS 且同 cutoff | 直接拒绝 |

重解析 `.out` 还要求 `geo_opt_converged = true`，防止 evidence JSON 与输出不一致。

---

## 3. 当前状态：为什么没有输入

`03_UPA分子研究/Phase23_UPA_QM/` 中没有收敛几何输出；`Phase23_UPA_QM/smoke_local/` 只是 6 原子水二聚体。没有 `.out`、没有 `-pos-1.xyz`、没有 `geometry_evidence`。

因此：

```
status = WAIT_GEOMETRY
n_inputs = 0
```

Phase 22 的 13 个 C16 输入仍建立在 Phase 20 的 8 步 pre-optimisation 几何上，Phase 23 的 `excluded_registry.csv` 将其标记为 `HELD_UNTIL_CONVERGED_GEOMETRY`；它们不会被提交。

---

## 4. 生成器已实现的内容（一旦几何合格）

### 4.1 点集

* 先 7 个核心点：−15、−10、−5、0、+5、+10、+15°；
* `--extended` 扩到 13 点：−30…+30°，步长 5°。

### 4.2 每一点的硬检查

| 检查 | 实现 |
|---|---|
| quartet | 固定 24-26-25-46 |
| planar reference | 180° |
| 只移动 H19 | `set_improper_rigid` 的片段分析 |
| 保持键长 | 旋转后逐键比较；旋转前误差 <1e-9 Å；打印精度后 <5e-6 Å |
| 局部键角 | 记录 C17–C16–H19、C15–C16–H19、C17–C16–C15 的变化 |
| 非键接触 | 图距离 ≥3 的原子对最小距离与 <2.0 Å 对数，并与参考几何比较 |
| 环几何 | 全部环内键长不变（旋转不涉及重原子） |
| 坐标一致 | 写出的 XYZ 与 CP2K `&COORD` 逐坐标比较，差 <1e-9 Å |
| SHA | geometry、evidence、xyz、input 全部记录 |

### 4.3 方法

PBEsol-D3(BJ)、TZV2P-MOLOPT-GTH、REL_CUTOFF 80 Ry、30 Å、ANALYTIC、SMEAR OFF、`RUN_TYPE ENERGY`、charge 0、multiplicity 1；cutoff = 通过 QC 的候选（与最终 Neutral UPA 一致）。

产物（届时）：

* `03_UPA分子研究/Phase23_improper_QM/C16_scan/c16_<tag>.xyz`
* `.../c16_<tag>.inp`
* `.../c16_scan_manifest.csv/json`，状态 `INPUTS_READY_WAITING_FOR_HPC`

**manifest 中不写任何能量。**

---

## 5. 运行后的 QM/MM 协议（尚未执行）

每个 QM 点用**完全相同 XYZ** 执行 Amber `sander` 零步单点，记录：

* QM 总能量；
* MM 总能量；
* improper 能量；
* bond/angle 能量；
* 其它 torsion 能量；
* QM/MM 相对能量；
* 坐标 SHA、输入 SHA、输出 SHA、SCF 状态。

拟合 `E(θ) = c + bθ + aθ²`，报告顶点、曲率、`k = 2a`、R²、RMSE、残差、不对称性与相邻点耦合。

约束：

* 不修改 Phase 15 原始 frcmod；
* 不把全部 QM−MM 差异归因于 improper K；
* 不把刚性扫描写成弛豫势能面；
* 不把 C16 结果用于 C17/C12；
* 若证据不足，只提出独立参数候选，不覆盖原始力场。

---

## 6. 测试

`07_科研代码/tests/test_phase23_c16_inputs.py`（11 项）：

* 证据必须 `GEO_OPT_CONVERGED`；
* 几何 SHA 不符拒绝；
* force QC FAIL 拒绝；
* 非允许 cutoff 拒绝；
* `--geometry-status` 参数不存在；
* 7/13 点数量；
* quartet 24/26/25/46；
* 只有 H19 移动；
* XYZ 与 CP2K 坐标一致（<1e-9 Å）；
* 键长保持（打印精度 <5e-6 Å）；
* 默认输出目录属于 `Phase23_improper_QM`，不写 Phase 22。

测试使用 `SYNTHETIC_TEST_ONLY` 的 CP2K 形状输出与真实 46 原子坐标副本，不产生真实 QM 结论。

---

## 7. 状态与下一步

| 项目 | 状态 |
|---|---|
| 收敛几何 | 不存在 |
| C16 输入 | 未生成 |
| C16 QM 能量 | 无 |
| QM/MM 比较 | 未执行 |
| 拟合 | 未执行 |
| 门控 C | `PARTIAL` |

下一步必须先完成 `Phase23_UPA_Neutral_DFT优化报告.md` 的四项收敛，然后：

```powershell
py -3.12 .\07_科研代码\scripts\phase23_upa_screen_analyze.py --geo-opt <收敛 input> --evidence <evidence.json>
py -3.12 .\07_科研代码\scripts\phase23_build_c16_inputs.py `
  --geometry <final.xyz> --geometry-evidence <evidence.json> `
  --cutoff <validated cutoff> --force-qc <cutoff_force_qc.json>
```

---

## 8. 不可得出的结论

* C16 已有 QM 参考；
* Phase 22 的 13 个输入可用于正式参考；
* C16 的 K 已被验证；
* 可以把 C12 的旧扫描当作 C16；
* 可以把 C16 结论外推到 C17。
