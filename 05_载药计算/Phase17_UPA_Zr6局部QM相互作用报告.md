# Phase 17｜UPA–Zr6 局部 QM 相互作用报告

**日期：** 2026-12-08  
**对象：** UPA（Neutral / N9⁺）与 T1 Zr6 节点的局部相互作用  
**状态：** **`BLOCKED_BY_T1_CHEMISTRY_REVIEW` + `BLOCKED_BY_DFT_CONVERGENCE` + `BLOCKED_BY_MISSING_SOFTWARE`**  
**证据标签：** `PRELIMINARY_GEOMETRY_ONLY`；**无相互作用能**、无 MD/PMF/GCMC；无湿实验

---

## 1. 一句话结论

Phase 17 **没有**获得 UPA–Zr6 的局部 QM 相互作用能。三个门控仍未通过：

1. **T1 结构**：`STRUCTURE_CHEMISTRY_REVIEW_PENDING`；联合几何审计通过，但无人工签字；
2. **DFT 方法**：`METHOD_DIAGNOSTIC_ONLY`；无 CP2K 运行时，cutoff/基组/盒子/SCF 未收敛；
3. **运行时**：本机无 QM 程序，Phase 16 的 CP2K 在不可启动的 WSL 中。

本阶段完成的是**化学靶向的初始构型集**与**可执行的 E_int 协议**，不是能量结果。

---

## 2. 正式计算门控检查

| 条件 | 要求 | 当前 | 允许 E_int？ |
|---|---|---|---|
| T1 人工结构化学批准 | 有姓名/日期/范围/签字 | `PENDING`，10 项全空 | **否** |
| UPA 身份/微观态 | Neutral/N9⁺ 核对 | **PASS**（N9=N3 idx18；N17=N4 idx21） | 是 |
| UPA 核坐标/电子态 | 电荷/多重度明确 | **PASS**（0/1；+1/1） | 是 |
| DFT 数值收敛 | cutoff/基组/盒子/E_int | **未验证** | **否** |
| 复合物构型化学审查 | 供受体/角度/冲突 | **仅初步几何** | **否** |
| Host/guest/complex 同设置 | 同 XC/D3/基组/盒子 | 模板存在**盒子不一致** | **否**（需修复） |
| QM 运行时 | CP2K 或等效 | **无** | **否** |

**结论：只允许方法学诊断，不允许输出正式 E_int。**

---

## 3. 完成的输入

### 3.1 化学靶向初始构型

目录：`05_载药计算/Phase17_UPA_Zr6_chemical_pose_set/`

脚本：`07_科研代码/scripts/phase17_upa_zr6_chemical_poses.py`

| 项 | 结果 |
|---|---:|
| 总尝试（含拒绝） | **3600** |
| 接受 | **53** |
| 拒绝 | **3547** |
| Neutral A：羰基 O···μ3-OH | 3 |
| Neutral B：酰胺 NH···羧酸根 O | 6 |
| Neutral C：N9···μ3-OH | 1 |
| Neutral D：芳环···BTC-edge | 6 |
| N9⁺ A：羰基 O···μ3-OH | 3 |
| N9⁺ B：酰胺 NH···羧酸根 O | 14 |
| N9⁺ C：N9–H···羧酸根 O | 20 |
| N9⁺ D：芳环···BTC-edge | 0（全部被重原子重叠拒绝） |

- 所有接受姿态：`H···A = 2.00 Å`（目标）、`D–H···A = 180°`（刚性构造）、最短重原子距离 ≥ **2.57 Å**、无 `d/(r_i+r_j) < 0.80` 的重原子重叠；
- 拒绝原因全部记录：H···A 过长、角度过弯、重原子重叠；
- 每个接受构型有独立 XYZ、SHA-256、供受体标识、旋转角、几何指标。

### 3.2 宿主位点识别

| 位点 | 数量 | 角色 |
|---|---:|---|
| μ3-OH | 4 | 氢键供体 |
| μ3-O | 4 | 氢键受体 |
| 羧酸根 O | 12（每个羧酸根取较暴露的一个） | 氢键受体（同时配位 Zr） |
| Zr | 6，全部 8 配位 | **无开放金属位点** |

明确不把所有 O 当作同一受体；Zr 不作为“自由 Lewis 酸位点”。

### 3.3 客体官能团

| 官能团 | Neutral | N9⁺ |
|---|---|---|
| 羰基 O（O1） | 受体 | 受体 |
| 酰胺 N–H（N2–H9） | 供体 | 供体 |
| N9（N3） | 受体 | **已质子化，供体（N3–H43）** |
| N17（N4） | 受体 | 受体（探索性） |
| 吡咯 N–H（N5） | 供体 | 供体 |
| 稠合芳环 | π | π |

### 3.4 E_int 协议与片段输入

`04_MOF_MCOF/Phase17_DFT/interaction_energy_protocol.md`：

\[
E_{\mathrm{int}} = E_{\mathrm{complex}} - E_{\mathrm{host}}(R_{\mathrm{complex}}) - E_{\mathrm{guest}}(R_{\mathrm{complex}})
\]

\[
\Delta E_{\mathrm{def}} = [E_{\mathrm{host}}(R_{\mathrm{complex}}) - E_{\mathrm{host}}(R_0)] + [E_{\mathrm{guest}}(R_{\mathrm{complex}}) - E_{\mathrm{guest}}(R_0)]
\]

- 片段必须从复合物几何直接提取；
- host/guest/complex 同 XC、D3、基组、赝势、CUTOFF、REL_CUTOFF、EPS_SCF、smearing、盒子、Poisson；
- Neutral：complex 0 = host 0 + guest 0；N9⁺：complex +1 = host 0 + guest +1；
- 有限簇不随意加反离子；
- BSSE：优先 ghost basis；否则做 TZVP/TZV2P 敏感性并明确写“未修正”。

片段输入生成器：`07_科研代码/scripts/phase17_build_fragment_inputs.py`。已为一个 Neutral（`neutral_A_carbonyl_c1_h6_r210`）和一个 N9⁺（`N9plus_B_amideNH_c1_h79_r285`）姿态生成 `04_MOF_MCOF/Phase17_DFT/fragments/` 下的 complex/host/guest 输入：同一 45 Å 盒、同 XC/D3/基组/SCF，host 0、guest 0/+1、complex 0/+1。**未执行**。

---

## 4. 没有执行的计算

| 计算 | 状态 |
|---|---|
| Complex 单点 | **未执行** |
| Host 冻结片段单点 | **未执行** |
| Guest 冻结片段单点 | **未执行** |
| E_int | **无** |
| ΔE_def | **无** |
| BSSE | **无** |
| 基组/cutoff/盒子敏感性 | **无** |
| 几何优化 | **无** |
| 频率 | **无** |
| 多构型 QM 比较 | **无** |

**没有挑选“最负”的构型，也没有把 MM 能量冒充 QM。**

---

## 5. 阻断条件与解除路径

### 5.1 当前阻断

| 阻断 | 具体证据 |
|---|---|
| `BLOCKED_BY_T1_CHEMISTRY_REVIEW` | 审核表 10/10 `PENDING`；无姓名/日期/签字 |
| `BLOCKED_BY_DFT_CONVERGENCE` | 250 Ry 仅模板；无 200/250/300 Ry、无 E_int 收敛；smearing 未验证；BSSE 未做 |
| `BLOCKED_BY_MISSING_SOFTWARE` | Windows 无 CP2K；WSL `VM_E_INVALID_STATE` |

### 5.2 解除顺序

1. **T1 人工签字**：审核 `Phase17_T1_review_packet/`，明确“仅局部节点”范围；
2. **DFT 运行时**：修复 WSL 或使用获批 HPC；先跑水分子 smoke，再 200 Ry T1；
3. **方法收敛**：200/250/300 Ry、REL_CUTOFF、盒子、TZVP/TZV2P；以 **E_int** 判据；
4. **smearing 决策**：先 OFF；ON 时报告占据与电子熵；
5. **片段设置修复**：host/guest/complex 统一 45 Å 盒子；
6. **选 1 个最可信 Neutral 构型**跑 complex/host/guest 单点；
7. 通过后再扩展其他 Neutral、N9⁺、BTC-edge；
8. 最后做 BSSE 与多构型比较。

---

## 6. 解释边界

即使未来得到负的 E_int，也只能支持：

- 特定模型（T1_acetate 或 BTC-edge）；
- 特定计算条件（真空、有限簇、特定泛函/基组）；
- 特定构型的**局部**相互作用。

不能直接推导：

- 水相吸附自由能；
- 周期材料吸附能；
- 载药量；
- 释放速率；
- 生理 pH 下 Neutral 与 N9⁺ 谁更稳定（未计算质子化自由能）。

---

## 7. 判定

| 问题 | 判定 |
|---|---|
| 是否首次获得 Neutral UPA–Zr6 可信 E_int？ | **否** |
| 是否获得 N9⁺ E_int？ | **否** |
| 是否建立化学靶向构型？ | **是**（53 个接受 / 3600 尝试） |
| 是否建立 E_int/BSSE 协议？ | **是** |
| 是否执行任何 E_int？ | **否** |
| 是否运行 MD/PMF/GCMC？ | **否** |
| 是否可称“UPA 与 Zr6 结合”？ | **否** |
| 总体 | **`BLOCKED_BY_T1_CHEMISTRY_REVIEW` + `BLOCKED_BY_DFT_CONVERGENCE` + `BLOCKED_BY_MISSING_SOFTWARE`** |
