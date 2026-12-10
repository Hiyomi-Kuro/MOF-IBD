# Phase 22 C16 / C17 QM 参考策略报告

**目标：** 为 GAFF2 稠合环 improper 建立真实、可复核的 QM 参考，而不是用错误的 C12 扫描代替。
**本阶段结果：**

* **C16**：坐标定义已修正，13 个刚性扫描输入已生成；但必须等收敛的 Neutral 几何，状态 `WAIT_GEOMETRY`，**未运行**；
* **C17**：`k-l` 键在稠合环内，不能刚性旋转，状态 `QM_REFERENCE_PENDING_METHOD`，**未生成任何数值**。

---

## 1. C16：可刚性扫描的末端氢 improper

| 项目 | 值 |
|---|---|
| Amber 顺序 | `24-26-25-46` = C15-C17-C16-H19 |
| 中心原子 | C16（25，type `cd`，第三位） |
| GAFF2 pattern | `cc-cc-cd-ha` |
| 参数 | K = 10.5 kcal/mol，phase = 180°，pn = 2 |
| 平面参考 | 180° |
| 被旋转的片段 | **仅 H19（46）** |
| 键长保持 | 所有键长变化 < 1.3×10⁻¹⁵ Å |
| 初始二面角（Phase 20 FINAL-1_8） | −179.556455°（偏离 +0.4435°） |

### 1.1 输入

目录：`03_UPA分子研究/Phase22_improper_QM/C16_scan/`

| 文件 | 内容 |
|---|---|
| `c16_devm30.inp` … `c16_devp30.inp` | 13 点，−30°…+30°，步长 5° |
| `c16_dev*.xyz` | 对应的 46 原子几何 |
| `c16_scan_manifest.csv` | 每点 requested / target / achieved / signed、四原子、moving atoms、最大键长变化、几何 SHA、输入 SHA、状态 |

方法：PBEsol-D3(BJ)、TZV2P-MOLOPT-GTH、300 Ry、REL_CUTOFF 80、30 Å box、ANALYTIC、SMEAR OFF、`RUN_TYPE ENERGY`。

**几何状态：** 当前建立在 Phase 20 8 步 pre-optimisation 结构上，manifest 中 `geometry_status = NOT_CONVERGED_PRECURSOR`、`status = WAIT_GEOMETRY`。这不是可提交的正式扫描。获得收敛 Neutral 几何后（Phase 23），必须：

```
py -3.12 07_科研代码/scripts/phase22_build_improper_inputs.py \
  --geometry <converged.xyz> --geometry-status CONVERGED
```

重建 13 个输入并更新 SHA。

### 1.2 扫描点的物理含义

* 0° 点应为平面（180°），但**不要**把 0° 点直接当作“无应变参考”，因为 Phase 20 起始结构的 C16 本身偏离 0.44°；
* 每点只移动 H19，所有 C–C、C–N、C–H 键长保持；C15–C16–H19 角会随 improper 变化（这是 improper 不是独立内坐标的必然结果）；
* −30°/+30° 是双向扫描，可检查对称性；若 QM 曲线不对称，不能强行对称化。

### 1.3 建议的首批点

资源有限时先跑 7 点：−15、−10、−5、0、+5、+10、+15°。确认曲线形状后再扩展到 ±30°。

### 1.4 QM / MM 比较要求

必须使用**完全相同的 XYZ 和原子顺序**：

1. 用同一 `c16_dev*.xyz` 生成 Amber `sander` 零步单点；
2. 记录总 MM 能量 `EPTOT`；
3. 单独记录 improper 项；
4. 记录键角与其它 torsion 项的能量变化；
5. 比较 QM/MM **相对能量**（各自减去本组最低点）；
6. 局部拟合 `E = c + bθ + aθ²`，`k = 2a`；
7. 报告 R²、RMSE、残差、拟合顶点、局部曲率；
8. 评估坐标耦合（C15–C16–H19 角、相邻 ring torsion）。

**禁止**把总 QM−MM 差异全部归因于 improper K。

---

## 2. C17：环耦合，不能单原子旋转

| 项目 | 值 |
|---|---|
| Amber 顺序 | `22-25-26-27` = C14-C16-C17-N6 |
| 中心原子 | C17（26，type `cc`，第三位） |
| GAFF2 pattern | `cd-cd-cc-na` |
| 参数 | K = 10.5，phase = 180°，pn = 2 |
| 三邻居 | C14、C16、N6，**全部在环内** |
| `k-l` 键（C17–N6） | **环键**，删除后 N6 仍通过 C10/C12 与 C17 相连 |
| 刚性扫描 | **拒绝**（`RING_CLOSURE_REQUIRES_COLLECTIVE`） |

### 2.1 候选方法（尚未验证）

1. 正确的 ring-fusion **集合坐标**（两个耦合 torsion 同时变化）；
2. 经过验证的 **CP2K restrained GEO_OPT**（K=10/20 小体系验证中，K=200 已失败，不得直接用 K=200）；
3. 收敛 UPA 的 **QM Hessian**，取 out-of-plane 本征矢并投影；
4. 保持原子类型和键连接的**局部 QM 模型**。

### 2.2 必须区分

* 冻结几何的**刚性扫描**；
* 允许其它坐标弛豫的**约束扫描**；
* 正常模态；
* 局部投影力常数。

不能把不同物理量混在一起比较。

### 2.3 如果不能建立可靠方法

C17 保持 `QM_REFERENCE_PENDING_METHOD`。**不允许**强行生成 13 个数值，也不允许用 C12 的 improper 冒充 C17。

---

## 3. 与 GAFF2 的比较框架（待 QM 数据）

对每个有效 QM 参考：

| 量 | 记录 |
|---|---|
| QM 总能量 | Ha，同几何 |
| MM 总能量 | kcal/mol，same XYZ/atom order |
| improper 项 | 单独 |
| 键角项 | 单独 |
| 其它 torsion 项 | 单独 |
| QM 相对能量 | 减去本组最低 |
| MM 相对能量 | 减去本组最低 |
| 拟合 | `E=c+bθ+aθ²`，`k=2a` |
| 拟合质量 | R²、RMSE、残差 |
| 曲率 | 顶点、`k` |
| 耦合 | 相关坐标变化 |

任何新参数必须放在**独立候选目录**并记录 SHA。**禁止**直接修改：

* `03_UPA分子研究/Phase15_UPA_ForceField/*/UPA_*_gaff2.frcmod`
* 任何 Phase 15 原始 prmtop / mol2

---

## 4. 数据文件

| 文件 | 状态 |
|---|---|
| `03_UPA分子研究/Phase22_improper_QM/C16_scan/c16_scan_manifest.csv` | 13 行，`WAIT_GEOMETRY` |
| `03_UPA分子研究/Phase22_improper_QM/C17_method_options.json` | 方法选项与禁止项 |
| `03_UPA分子研究/Phase22_UPA_improper数据.csv` | 角色、顺序、可行性 |
| `03_UPA分子研究/Phase22_UPA_improper分析.json` | 证据链 |

本阶段**没有** C16 或 C17 的 QM 能量、MM 能量、拟合参数或 R²。

---

## 5. 不可得出的结论

* 不能把 C16 的输入存在当成 C16 已有 QM 参考；
* 不能把 Phase 20 preopt 几何上的扫描当成平衡 QM 势能面；
* 不能把 C12 的结果用于 C16/C17；
* 不能用单原子旋转 N6 或 C14；
* 不能把刚性扫描与弛豫/约束扫描混为同一曲线；
* 不能为了拟合而修改 GAFF2 K。
