# Phase 24 UPA C16 improper QM 参考报告

**日期：** 2026-12-11
**状态：** `WAIT_GEOMETRY`（**没有 C16 输入，没有 QM 能量，没有拟合**）
**一句话：** C16 构建器已改为「只接受单帧收敛几何 + 一致 cutoff」，但收敛几何不存在，因此一个扫描点也没有生成。

---

## 1. 依赖关系

C16 必须建立在第八部分（`Phase24_UPA_Neutral_DFT优化报告.md`）的真实四项收敛几何上。当前：

* Neutral UPA 四项收敛几何：**不存在**；
* 因此 C16：`WAIT_GEOMETRY`；
* `03_UPA分子研究/Phase24_improper_QM/C16_scan/`：**不存在**。

---

## 2. 拓扑与参数（Phase 22 审计值，未修改）

| 项目 | 值 |
|---|---|
| 参数顺序 | `24-26-25-46`（C15-C17-C16-H19，中心 C16 = 位置 3） |
| GAFF2 K | 10.5 kcal/mol |
| phase | 180° |
| periodicity | 2 |
| 扫描可行性 | `RIGID_FRAGMENT_ROTATION`（只移动终端 H19） |
| 拓扑审计 | `03_UPA分子研究/Phase22_UPA_improper分析.json` / `…数据.csv`（只读） |
| mol2 SHA-256 | `d7a8a8b1b07b789e9ebe8c4ffa499040dbf53eca86d35e260f3093ad240584dd` |
| frcmod SHA-256 | `f16622af0e449f4647fa65e5a5dda05ab8e88ca8f59c1d563422f2aadd77a71e` |
| prmtop SHA-256 | `750c220852649bcc91d013d88d0d4ebe104d49d1d73955460d20a1d5d73fffa7` |

Phase 15 原始 frcmod **未被修改**。

---

## 3. Phase 24 修复的两个科学缺陷

### 3.1 不再可能读第一帧（D08）

Phase 23 的 `read_xyz_full()` 读 `lines[2:2+n]`，即第 0 帧。Phase 24：

* `read_single_frame()` 要求恰好 1 帧，多帧直接拒绝（`FINAL_XYZ_HAS_N_FRAMES`）；
* 文件 SHA 必须等于证据中的 `final_xyz.sha256`；
* 坐标摘要必须等于证据中的 `coord_sha256`；
* 坐标必须与 trajectory 最后一帧 ≤ 1×10⁻⁸ Å 一致；
* 任一不满足即 `SystemExit`，不生成输入。

### 3.2 cutoff 不再可以为空（D09）

Phase 23 的条件 `cutoff not in (None, cutoff)` 允许 `None`。Phase 24：

* 证据必须含 `method.cutoff_Ry`；
* 必须等于 force QC 的 `candidate_cutoff_Ry`；
* 必须等于命令行 `--cutoff`；
* 缺失 → `GEOMETRY_CUTOFF_MISSING`，拒绝。

---

## 4. 几何审计（生成前强制执行）

| 检查 | 阈值/要求 |
|---|---|
| 单帧 | 必须 1 帧 |
| 原子数 | 46 |
| 元素顺序 | 与参考一致 |
| 坐标有限 | 全部 `isfinite` |
| 几何证据 | `phase24_upa_geometry.validate_evidence` 全通过 |
| 键长合理性 | 与 mol2 参考最大偏差 ≤ 0.35 Å |
| cutoff | 存在且一致 |
| 移动原子 | **只有 H19（原子 46）** |
| 键长变化 | 全部 < 5×10⁻⁶ Å（实测 ~8.9×10⁻¹⁶ Å） |
| 环内重原子 | 坐标逐位不变（除 H19 外 changed_atoms 必须为 `[46]`） |
| 原子顺序 | 不变 |
| XYZ vs CP2K 坐标 | ≤ 1×10⁻⁹ Å |
| 局部键角 | 记录 C17-C16-H19、C15-C16-H19、C17-C16-C15 的变化 |
| 非键接触 | 最小非键距离与 <2 Å 对数；比参考更差即 `HOLD_NONBONDED_CLASH` |

回归测试 `test_phase24_c16_inputs.py`（12 项）覆盖上述全部拒绝路径，并用合成 46 原子几何验证「只动 H19、键长保持、坐标一致」。

---

## 5. 扫描设计（就绪但未生成）

| 项目 | 值 |
|---|---|
| 核心 7 点 | −15、−10、−5、0、+5、+10、+15° |
| 扩展 13 点 | 另加 ±20、±25、±30° |
| 目标二面角 | 180° + 请求偏差 |
| 模式 | `RIGID_FRAGMENT_ROTATION` |
| 单位 | ENERGY（单点） |
| 输出 | `c16_<tag>.xyz` 与 `c16_<tag>.inp` 成对，逐点 SHA |

只有在核心 7 点几何审计全部通过后，才允许扩展到 13 点。

---

## 6. QM 与 MM 对照（未执行）

计划（真实输出出现后才写）：

每个 QM 点记录 input/output SHA、SCF、能量、资源；同一 XYZ 用 Amber `sander` 零步单点得到 MM 能量，并分解 improper / bond / angle / 其它 torsion。

拟合 `E(θ) = c + bθ + aθ²`，报告顶点、曲率、`k = 2a`、R²、RMSE、残差、不对称性、相邻点耦合。

约束：

* 不把全部 QM−MM 差异归因于 improper K；
* 不修改 Phase 15 frcmod；
* 没有 HPC 就只完成几何生成器与静态审计，**不声称获得 QM 能量**。

---

## 7. 当前状态

| 项目 | 状态 |
|---|---|
| 收敛几何 | 不存在 |
| C16 输入 | 未生成 |
| C16 QM 能量 | 无 |
| C16 MM 能量 | 无 |
| 拟合 | 无 |
| 门控 C | `PARTIAL` |

---

## 8. 不能得出的结论

* 没有 `k = 2a`、没有 R²、没有残差；
* 不能把 Phase 22 的刚性扫描（Phase 20 未收敛几何）当作本阶段参考；
* 不能把 C16 结果当作 C17；
* 不能把「输入已就绪的代码」写成「扫描已完成」。
