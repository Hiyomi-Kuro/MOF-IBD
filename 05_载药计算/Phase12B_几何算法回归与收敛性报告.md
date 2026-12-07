# Phase 12B｜V9/V10 几何算法回归与采样收敛性报告

**执行日期：** 2026-12-07（Asia/Shanghai）
**证据等级：** `MODEL_ONLY` / `MODEL_ONLY_GEOMETRY`；**不是**扩散、吸附、载药或外表面进入证据。
**输入：** Yang 2021 MOF-808 周期模型 I、V、VIII、XVI；`UPA_3_modeled_protomers_low_energy_MMFF94s.sdf`（SHA-256 `875653de…eb6d`）；同一半径表（宿主 H 1.09 / C 1.70 / O 1.52 / Zr 2.00 Å；客体 H 1.09 / C 1.70 / N 1.55 / O 1.52 / F 1.47 Å）。
**原始输出：** `05_载药计算/Phase12B_几何算法勘误与收敛性/`
**脚本：** `07_科研代码/scripts/phase12b_upa_path_regression.py`

---

## 1. 一句话结论

V9 与 V10 的状态差异**不是新的物理发现**，而是三个可分离的算法差异叠加：

1. **成功判据不同**：V9 是“可及分量跨度 >2 Å”，V10 是“到达对侧半胞的目标体素”。
2. **起始姿态不同**：V9 与 V10 用不同随机种子各选一个“最佳静态姿态”，落在不同孔腔。
3. **取向自由度不同**：V9 路径中固定取向；V10 允许 12 个四面体取向并做 15° 插值。

同输入 2×2 回归显示：在 V9 判据下 24/24 组都“成功”；在 V10 判据下，仅当使用 V10 自己的起始姿态时有 2/12 组成功（Model V 中性、Model VIII N9+）。**因此 V9 的 3/3 不能作为 V10 4/49 的反证，也不能互相替代。**

---

## 2. 同输入 2×2 设计

对每个模型 × 微观态，构造两个因素：

- **起始姿态来源**：`V9_seed`（seed 2026102501）或 `V10_seed`（seed 2026102501 + 10000×模型序号，复现 V10 的逐模型种子）。
- **成功判据**：`V9_COMPONENT_SPAN`（固定取向，span >2 Å）或 `V10_TARGET_HALF_CELL`（12 取向，target = start + 0.5a）。

### 2.1 结果（24 组）

| 判据 | 起始姿态 | 成功组数 | 说明 |
|---|---|---:|---|
| V9 span >2 Å | V9_seed | **12/12** | 全部 >2 Å |
| V9 span >2 Å | V10_seed | **12/12** | 全部 >2 Å |
| V10 到对侧半胞 | V9_seed | **0/12** | 均 `NOT_FOUND_UNDER_MODEL_AND_SAMPLING` |
| V10 到对侧半胞 | V10_seed | **2/12** | Model V neutral、Model VIII N9+ |

**关键读法：**

- 换成 V10 的起始姿态后，V9 判据仍然“全部成功”，说明 V9 判据本身几乎没有筛选力。
- 换成 V9 的起始姿态后，V10 判据全部失败，说明“起始孔腔位置”对 V10 结果有决定性影响。
- V10 的 2 个成功组与 V10 原始 JSON 的 Model V / Model VIII 记录一致，证明回归复现了 V10。

### 2.2 V9 跨度的分布

72 条 V9 跨度记录（24 组 × grid 6/8/10）：最小 **4.17 Å**、中位数 **17.29 Å**、最大 **24.74 Å**，**72/72 均 >2 Å**。

**结论：** 对这批 MOF-808 模型，`span > 2 Å` 是“永远为真”的门槛，不能用于区分模型、微观态或算法优劣。V9 的 2.0 Å 阈值应停止使用。

### 2.3 V10 的 84 条路径记录

| 模型/微观态 | PATH_FOUND / 7 种配置 |
|---|---:|
| V / neutral_free_base | 4 |
| V / protonated_N9 | 1 |
| VIII / protonated_N9 | 6 |
| 其余 9 组 | 0 |

7 种配置 = 2 个起始姿态（仅 baseline）+ grid 6/8/10 + 24 取向 + 半径 0.95/1.05。

---

## 3. 采样敏感性

### 3.1 网格密度（12 取向，半径 1.00，V10 起始姿态）

| 模型/微观态 | grid 6 | grid 8 | grid 10 |
|---|---|---|---|
| V / neutral | **FOUND** | **FOUND** | **FOUND** |
| V / N9+ | NOT_FOUND | NOT_FOUND | **FOUND** |
| VIII / N9+ | **FOUND** | **FOUND** | **FOUND** |
| 其余 | NOT_FOUND | NOT_FOUND | NOT_FOUND |

**发现：** Model V / N9+ 在 grid 10 才出现路径，说明 `NOT_FOUND` 确实受网格密度限制；不能把 grid 8 的失败写成“不存在通路”。

### 3.2 取向采样（grid 8，半径 1.00）

- 12 个四面体取向 vs 24 个（T ∪ C2·T）：
  - Model V / neutral：两者均 FOUND；
  - Model VIII / N9+：两者均 FOUND；
  - 其余仍 NOT_FOUND。
- 24 取向没有把任何 NOT_FOUND 翻成 FOUND，说明在这几个体系上，取向翻倍不是主要限制；网格密度更关键。

### 3.3 硬球半径（grid 8，12 取向）

- 0.95 / 1.00 / 1.05 三档对 FOUND/NOT_FOUND 的集合没有改变。
- 但路径步数与可及体素会随半径变化；**半径缩小 5% 仍不产生新路径**，说明这些失败不是“只差一点点”的临界碰撞。

### 3.4 解释边界

- 这些是**有限分辨率刚性硬球**结果；没有热涨落、框架柔性、溶剂、对离子或自由能。
- `NOT_FOUND` ≠ 不存在通路；`FOUND` ≠ 可扩散。两者都只是当前采样下的几何见证/未见证。
- 没有任何一条记录可以支持“UPA 能从晶体外表面进入”“UPA 载药量”“UPA 扩散系数”。

---

## 4. 与 Phase 11 多载荷路径的关系（只做一致性说明）

Phase 11 的 56 条路径（8 载荷微观态 × 7 模型）使用与 V10 相同的 8×8×8 / 12 取向 / 15° / 0.50 Å 协议，得到 11 条 `PATH_FOUND_GRID_APPROXIMATION`。Phase 12B **没有重跑** Phase 11，也没有修改其计数；本节仅确认两者共享同一算法语义。

本轮新增的证据是：**同一算法在 grid 10 下会多出至少 1 条路径**（Model V / N9+）。因此 Phase 11 的 11/56 也应理解为“8×8×8 下的下限见证数”，不是上限，也不是概率。

---

## 5. 是否需要修正现有结论

| 现有表述 | Phase 12B 判定 | 处理 |
|---|---|---|
| “V9 在 Model I 三态均找到周期路径” | **过度解释**：应为“可及分量跨度 >2 Å” | 见 `V9路径判据勘误_Phase12B.md` |
| “V10 在 7 模型 49 条路径中找到 4 条” | 数值可复现（本轮 2×2 复现 Model V/VIII 两条 baseline） | 保留，但注明有限网格 |
| “V9 与 V10 结果不同，说明模型有问题” | **不成立**：可由判据+起始姿态+取向解释 | 不合并两套状态 |
| “未找到路径说明 UPA 不能进入” | **不成立**：grid 10 已翻转 1 例 | 统一写 `NOT_FOUND_UNDER_MODEL_AND_SAMPLING` |

**无需修改 V10 主比较 CSV / Zeo++ 数值；需要修改的只是路径标签的叙述层。**

---

## 6. 复现与文件清单

| 文件 | 内容 |
|---|---|
| `phase12b_path_regression.json` | 全部 72 条 span + 84 条 path 记录、模型元数据、限制 |
| `phase12b_v9_span_rows.csv` | V9 判据逐条跨度/可及中心/分量 |
| `phase12b_v10_path_sensitivity.csv` | V10 判据逐条状态/步数/pose checks |
| `07_科研代码/scripts/phase12b_upa_path_regression.py` | 可复现脚本 |

```powershell
. .\07_科研代码\scripts\set_workspace_env.ps1
python .\07_科研代码\scripts\phase12b_upa_path_regression.py --models I V VIII XVI `
  --outdir .\05_载药计算\Phase12B_几何算法勘误与收敛性
```

**边界：** `MODEL_ONLY`；`NOT_MEASURED`；`NO_WET_LAB`。不得据此写载药、释放、稳定性、靶向或疗效。
