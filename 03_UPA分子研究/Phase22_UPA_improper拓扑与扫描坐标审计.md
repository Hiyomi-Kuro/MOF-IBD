# Phase 22 UPA improper 拓扑与扫描坐标审计

**核心结论：** Phase 16 的 `quartet_indices` 是“中心原子在前 + 邻接原子”，**不是** Amber 实际计算的二面角顺序；Phase 21 把它直接传给 `geom.set_dihedral()`，并用 0° 作为平面参考、旋转环原子 N6，导致稠合环键长被拉长最多 0.458 Å。Phase 22 用真实 prmtop 重新解析并给出正确顺序。

---

## 1. Amber 拓扑的真实编码（不是猜测）

依据 Amber 官方 prmtop 规范（`https://ambermd.org/FileFormats.php`）：

* 原子号存储为 `3 × atom_index`，真实原子号 `= abs(N)/3 + 1`；
* **第 4 个原子为负 → 该二面角是 improper**；
* **第 3 个原子为负 → 忽略该 torsion 的 1-4 非键作用**（`ignore_end`）；
* improper 的**中心原子是第 3 个原子**。

Phase 22 的 `phase22_prmtop.py` 严格按此实现：

* 遇到非 3 倍数、越界原子号、参数索引越界、数组长度不是 5 的倍数时**直接报错**；
* 不猜测、不跳过。

交叉验证结果：

| 状态 | 原子数 | prmtop impropers | mol2/prmtop 原子名+类型一致 |
|---|---:|---:|---|
| neutral | 46 | 13 | 是 |
| N9+ | 47 | 14 | 是 |
| N17+ | 47 | 14 | 是 |

N9+/N17+ 为 14 是因为部分 frcmod pattern 在同一状态匹配两个化学中心（例如 `cc-cd-na-hn` 同时作用于 N3 与 N5）。

---

## 2. Phase 16 的关键缺陷

`phase16_upa_parameter_audit.py`：

```python
center_type = types[2]
...
matches.append([cidx, *combo])
```

* `cidx` 是中心原子；
* `combo` 是 mol2 邻接顺序的三个邻居；
* 因此 `quartet_indices` 的第一位是中心，而不是 Amber 参数顺序的第一位。

Phase 21 的 fused-ring 代码：

```python
quartet = (19, 18, 20, 27)   # C12-N3-C13-N6
target = scan.target_torsion(dev, 0.0)
moved = geom.set_dihedral(points, i, j, k, l, target)
```

三个独立错误：

1. **顺序**：19(C12) 被放在第一位，但 C12 是中心，应在第三位；
2. **平面参考**：0° 错误，Amber 参数 phase = 180°；
3. **坐标**：`set_dihedral` 只移动第 4 个原子 N6（27），而 N6 是环原子；绕 N3–C13 旋转会拉断 N6–C10、N6–C12、N6–C17。

---

## 3. 真实参数顺序（neutral）

| 角色 | Phase 16 中心优先 | **Amber 实际顺序** | 类型序列 | K / phase / pn | 可刚性扫描 |
|---|---|---|---|---|---|
| 酰胺 | `6/5/7/8` | **`5/8/6/7`** = N1-N2-C5-O1 | n-ns-c-o | 10.5 / 180 / 2 | **是**（O1 末端） |
| C12 稠合环 | `19/18/20/27` | **`20/27/19/18`** = C13-N6-C12-N3 | cc-na-cc-nd | 10.5 / 180 / 2 | **否**（N3 在环内） |
| C16 | `25/24/26/46` | **`24/26/25/46`** = C15-C17-C16-H19 | cc-cc-cd-ha | 10.5 / 180 / 2 | **是**（H19 末端） |
| C17 | `26/25/27/22` | **`22/25/26/27`** = C14-C16-C17-N6 | cd-cd-cc-na | 10.5 / 180 / 2 | **否**（N6 在环内） |

C16 的顺序与任务给出的候选完全一致；C17 的真实顺序是 `C14-C16-C17-N6`（不是 `C16-C14-C17-N6`），由 prmtop 的原子名与类型共同确定。

N9+ / N17+ 的顺序也已解析，例如：

* N9+ C16：`24/26/25/47`（H20 为末端氢）；
* N9+ C12：`20/18/19/27`（类型序列 `cc-na-cc-na`）；
* N17+ C17：`22/25/26/27`（类型序列 `cc-cd-cd-na`）。

完整 41 行见 `Phase22_UPA_improper数据.csv`。

---

## 4. 扫描可行性分类

Phase 22 新增 `phase22_topology.improper_feasibility()`：

1. `j-k` 与 `k-l` 必须是真实键；
2. 若 `k-l` 的删除不能把 `l` 与 `k` 分开，则该键在环上 → `RING_CLOSURE_REQUIRES_COLLECTIVE`；
3. 否则旋转整个 `l` 侧片段（不是只转 `l`），并断言**所有键长变化 < 1e-9 Å**；
4. 旋转后必须精确达到目标二面角，否则报错。

这修复了 Phase 19 `set_dihedral` “只移动第 4 个原子、不检查末端/环”的问题。

neutral 13 个 improper 的分类：

| 模式 | 数量 | 说明 |
|---|---:|---|
| `RIGID_FRAGMENT_ROTATION` | 4 | 含酰胺与 C16，`l` 侧片段可独立旋转 |
| `RING_CLOSURE_REQUIRES_COLLECTIVE` | 9 | 含 C12、C17 及其它稠合环中心 |

---

## 5. Phase 21 fused-ring 勘误（13 个点）

逐点与 0° 参考比较，**12 个非零点全部破坏键长**（0° 点未旋转，键长不变，但坐标定义仍无效）：

| 点 | 最大键长变化 |
|---|---:|
| −30° | 0.4408 Å |
| −25° | 0.3188 Å |
| −20° | 0.2110 Å |
| −15° | 0.1215 Å |
| −10° | 0.0736 Å |
| −5° | 0.0255 Å |
| 0° | 0 |
| +5° | 0.0257 Å |
| +10° | 0.0743 Å |
| +15° | 0.1233 Å |
| +20° | 0.2143 Å |
| +25° | 0.3341 Å |
| +30° | 0.4577 Å |

+30° 的三个主要破坏键：

| 键 | 0° 长度 | +30° 长度 | Δ |
|---|---:|---:|---:|
| N6–C10 | 1.3783 Å | 1.7650 Å | +0.3868 |
| N6–C12 | 1.3800 Å | 1.4938 Å | +0.1138 |
| N6–C17 | — | — | +0.4577 |

与任务给出的数值一致。完整表：

* `03_UPA分子研究/Phase22_UPA_improper拓扑与扫描坐标审计/phase21_fused_scan_errata.csv`
* `03_UPA分子研究/Phase22_UPA_improper分析.json`

所有 13 个输入标 `INVALID_GEOMETRY_PENDING_REBUILD`，保留为失败方法学证据，不修改、不删除。

---

## 6. 初始几何的二面角（以 180° 为参考）

| 几何 | 酰胺 | C12 | C16 | C17 |
|---|---:|---:|---:|---:|
| Phase 19 `scan_dev00` | 179.999992 | −179.844361 | 179.695854 | −179.624423 |
| Phase 19 geo_opt 最后一帧 | −177.803512 | 179.923755 | 179.899686 | −179.215033 |
| Phase 20 preopt FINAL-1_8 | −179.814839 | 179.237126 | −179.556455 | −179.821192 |

C16 在 Phase 19 scan 起点偏离平面 −0.304°，C17 偏离 +0.376°，C12 偏离 +0.156°。这些是**起始几何**的数值，不是 QM 扫描结果。

---

## 7. 数据与证据

| 文件 | 内容 |
|---|---|
| `03_UPA分子研究/Phase22_UPA_improper数据.csv` | 41 行（3 状态）逐 improper：中心/邻居、类型、Amber 顺序、平面参考、轴向、环、可行性、角色、状态 |
| `03_UPA分子研究/Phase22_UPA_improper分析.json` | 状态元数据、几何检查、Phase 21 勘误、关键答案 |
| `.../Phase22_UPA_improper拓扑与扫描坐标审计/prmtop_improper_detail.csv` | 同上逐行明细 |
| `.../phase21_fused_scan_errata.csv` | 13 点键长误差 |
| `07_科研代码/scripts/phase22_prmtop.py` | 严格 prmtop 解析器 |
| `07_科研代码/scripts/phase22_topology.py` | 拓扑感知的 rigid improper 旋转 |
| `07_科研代码/scripts/phase22_improper_audit.py` | 审计驱动 |

原始 Phase 15 文件（mol2/frcmod/prmtop）**未修改**，SHA 记录在 `Phase22_UPA_improper分析.json` 的 `states` 中。

---

## 8. 不可得出的结论

* 不能把中心优先列表直接当 dihedral quartet；
* 不能把 C12 的 improper 当成 C16/C17；
* 不能用单原子旋转破坏稠合环键长；
* 不能把 0° 当 improper 平面参考；
* 不能把 Phase 21 的 fused-ring 数值解释成单一 improper 的 QM 势能；
* 本审计只解决“坐标定义正确性”，不提供任何 QM 能量。
