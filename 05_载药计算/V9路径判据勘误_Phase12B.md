# V9「GEOMETRIC_PATH_IN_MODEL」判据勘误（Phase 12B）

**勘误日期：** 2026-12-07（Asia/Shanghai）
**勘误对象：** V9 报告 `05_载药计算/V9_UPA在γCDK和MOF808的几何可达性报告.md` 及其 JSON `V9_ModelI_UPA_geometry_run01/upa_v9_geometry_summary.json` 中的路径状态标签。
**性质：** 标签语义勘误 + 同输入回归。**未改写 V9 历史 JSON、历史报告或历史 SHA-256 清单。**
**证据等级：** `MODEL_ONLY`；无 `NO_WET_LAB` 之外的实验含义。

---

## 1. 勘误结论

V9 的 `GEOMETRIC_PATH_IN_MODEL` **不是**“药物穿过孔窗”“到达晶胞另一侧”“进入 MOF”或“具备扩散能力”的证据。

该标签的实际判据是：

> 在**单一固定取向**、8×8×8 周期网格上，最大可及连通分量内，从首个访问网格中心到任一分量成员的**最小像距离最大值 > 2.0 Å**。

该量应统一改称：

```
ACCESSIBLE_COMPONENT_SPAN_GT_2A
```

并可附带方法标签 `FIXED_ORIENTATION_TRANSLATION_ONLY_SPAN`。

历史 JSON 中的 `GEOMETRIC_PATH_IN_MODEL` 字段保持原字节不动；**今后任何引用都必须写成“V9 可及分量跨度 >2 Å（旧标签）”，不得写成“V9 发现穿孔路径”。**

---

## 2. 代码级依据

`07_科研代码/scripts/sample_upa_v9_periodic_geometry.py` 的 `path_for_state()`：

```python
# 只做平移边；姿态取向固定为静态采样最佳取向
"fixed_orientation_only": True, "rotation_during_path_sampled": False,
...
"status": "GEOMETRIC_PATH_IN_MODEL" if best_distance > 2.0 else "NOT_FOUND_UNDER_MODEL_AND_SAMPLING",
```

其中 `best_distance` 由 BFS 过程中每个新访问节点的最小像位移长度累加最大值得到，起终点均为**同一可及连通分量内部**的网格中心。因此：

- 它不检验“起点孔窗 → 终点孔窗”的连通；
- 它不检验“到晶胞对侧”的目标；
- 它不允许路径中旋转分子；
- 它没有外部溶液/晶面边界。

---

## 3. 同输入回归（Phase 12B 实测）

脚本：`07_科研代码/scripts/phase12b_upa_path_regression.py`
原始输出：`05_载药计算/Phase12B_几何算法勘误与收敛性/`
输入：与 V9 相同的 Model I CIF、同一 `UPA_3_modeled_protomers_low_energy_MMFF94s.sdf`、同一 `seed=2026102501`、同一 200 次/态静态采样协议、同一半径表。

| UPA 微观态 | V9 原始 JSON 跨度 / Å | Phase 12B 复算跨度 / Å | 可及网格中心 | 最大分量 | 复算状态 |
|---|---:|---:|---:|---:|---|
| neutral_free_base | 16.2594 | **16.2594** | 33 | 30 | `ACCESSIBLE_COMPONENT_SPAN_GT_2A` |
| protonated_N9 | 9.3572 | **9.3572** | 37 | 20 | `ACCESSIBLE_COMPONENT_SPAN_GT_2A` |
| protonated_N17 | 20.7663 | **20.7663** | 28 | 25 | `ACCESSIBLE_COMPONENT_SPAN_GT_2A` |

三项数值与 V9 JSON **逐位一致**，说明复现的是同一算法、同一输入、同一随机协议；差异只在标签语义。

---

## 4. 该判据的判别力

在 Phase 12B 的 2×2 回归中（Model I、V、VIII、XVI × 3 微观态 × 2 个起始姿态来源 = 24 组），V9 判据在 **24/24** 组均返回 `ACCESSIBLE_COMPONENT_SPAN_GT_2A`；跨度范围 **6.98–24.74 Å**，远大于 2.0 Å 阈值。

因此：

- 对这些 MOF-808 周期模型，`span > 2 Å` 几乎不具判别力；
- V9 “3/3 找到路径”不能用于区分不同微观态、不同模型或不同算法；
- 2.0 Å 阈值应视为“曾经使用过的极低门槛”，**不建议在任何后续筛选中继续使用**。

---

## 5. 与 V10 的关系

V10 的 `PATH_FOUND_GRID_APPROXIMATION` 是另一套判据：

- 12 个四面体取向（可在路径中旋转）；
- 目标为 `start + 0.5 a`（周期内对侧半胞）；
- 8×8×8 网格、0.50 Å 平移插值、15° 角度插值；
- 必须到达目标体素才记为 found。

两套状态**不得合并、不得互相替代**：

| 标签 | 含义 | 允许的解释 | 禁止的解释 |
|---|---|---|---|
| `ACCESSIBLE_COMPONENT_SPAN_GT_2A`（V9 旧 `GEOMETRIC_PATH_IN_MODEL`） | 固定取向下最大可及分量跨度 >2 Å | 该分量在硬球模型下内部连通 | 穿孔、进入、扩散、载药 |
| `PATH_FOUND_GRID_APPROXIMATION`（V10） | 有限网格上存在到对侧半胞的刚性路径见证 | 特定模型/采样下存在几何路线 | 真实扩散系数、自由能、外表面进入 |
| `NOT_FOUND_UNDER_MODEL_AND_SAMPLING`（V10） | 当前网格/取向/半径下未找到 | 采样受限 | 证明不存在通路 |

Phase 12B 的同条件 2×2 回归见 `05_载药计算/Phase12B_几何算法回归与收敛性报告.md`。

---

## 6. 对既有报告的处理

| 文件 | 处置 |
|---|---|
| `05_载药计算/V9_UPA在γCDK和MOF808的几何可达性报告.md` | **保留原字节**，不修改；本勘误为其正式方法标签 |
| `05_载药计算/V9_ModelI_UPA_geometry_run01/upa_v9_geometry_summary.json` | **保留原字节**；不重写历史状态字段 |
| `05_载药计算/UPA载药计算与几何研究_阶段归并版.md` | 追加 Phase 12B 指针（不改历史原文） |
| 根 `README.md`、`00_项目管理/研究资料导航_2026-10-27.md` | 追加 Phase 12B 入口与勘误指针 |
| V6—V10 历史 SHA-256 清单 | **不重写** |

---

## 7. 复现命令

```powershell
. .\07_科研代码\scripts\set_workspace_env.ps1
python .\07_科研代码\scripts\phase12b_upa_path_regression.py `
  --models I V VIII XVI `
  --outdir .\05_载药计算\Phase12B_几何算法勘误与收敛性
```

输出：`phase12b_path_regression.json`、`phase12b_v9_span_rows.csv`、`phase12b_v10_path_sensitivity.csv`。

---

## 8. 边界声明

- 本勘误不改变“UPA 在 MOF-808 中的真实载药、扩散、释放未知”这一结论。
- 本勘误不产生任何新的载药/稳定性/疗效证据。
- 所有数值均为 `MODEL_ONLY` 硬球几何；`NOT_MEASURED`；项目仍为 `NO_WET_LAB`。
