# Phase 35｜V9–V10 几何路径一致性审计

**执行日期：** 2026-12-14
**执行基线：** `c9562b6ff2abd81c8fa5dbce276f5b0fe3e11786`
**证据等级：** `MODEL_ONLY`；有限分辨率刚性硬球几何。**不是**扩散、吸附、载药、释放或外表面进入证据。
**脚本：** `07_科研代码/scripts/phase35_geometry_path_criterion.py`
**原始输出：** `05_载药计算/Phase35_V9V10几何路径审计/phase35_geometry_path_audit.json`、`phase35_criterion_summary.csv`

---

## 1. 问题

V9 报告 Model I 三种 UPA 微观态均 `GEOMETRIC_PATH_IN_MODEL`；V10 对同一 Model I 三种态均 `NOT_FOUND_UNDER_MODEL_AND_SAMPLING`。Phase 12B 已把 V9 判据勘误为 `ACCESSIBLE_COMPONENT_SPAN_GT_2A`，并做同输入 2×2 回归。Phase 35 做三件 Phase 12B 未做的事：

1. **独立重算**同一 Model I CIF 与同一 UPA SDF 上的两套判据；
2. 增加**正对照模型**（Model V、VIII），检验“找到路径”的判据在已知阳性体系上是否成立；
3. 对每条找到的路径做**更细插值收敛检验**（0.50 Å/15° → 0.25 Å/5°），并测量路径最小硬球间隙。

---

## 2. 输入（完全相同）

| 输入 | 值 |
|---|---|
| 宿主 | Yang 2021 MOF-808 Model I 周期理论模型 |
| 宿主 CIF | `04_MOF_MCOF/结构文件/V9_来源派生结构/Yang2021_SI原始CIF/SI-structures/01 periodic MOF-808 models/I.cif` |
| 宿主 SHA-256 | `8b3974a03d975d1b5d6a4f6cd5ac0781e293f3b4e570084e67063bf724c8d933` |
| 宿主位点 | 312 |
| 客体 | `UPA_3_modeled_protomers_low_energy_MMFF94s.sdf` |
| 客体 SHA-256 | `875653de774dd4197a71ce0bec7a83b3daade53775285814ead097b60637eb6d` |
| 微观态 | neutral_free_base / protonated_N9 / protonated_N17 |
| 静态采样 | 每态 200 次；种子 2026102501（V9 与 V10 在 Model I 上相同） |
| 半径 (Å) | 宿主 H 1.09 / C 1.70 / O 1.52 / Zr 2.00；客体 H 1.09 / C 1.70 / N 1.55 / O 1.52 / F 1.47 |
| 周期处理 | 27 邻胞镜像；最小像距离 |
| 软件 | Python 3.12.10、Gemmi 0.7.5、NumPy 2.5.4、SciPy 1.18.1 |

---

## 3. 判据分层（本报告的核心）

| 级别 | 名称 | 几何含义 | 本阶段是否计算 |
|---|---|---|---|
| C0 | 静态无碰撞姿态 | 一个随机平移+旋转姿态与宿主无硬球重叠 | 是（200 次/态） |
| C1 | 局部可及空间 / 连通分量 | 固定一个取向下，平移可及的网格点及其连通分量 | 是 |
| C1′ | `ACCESSIBLE_COMPONENT_SPAN_GT_2A`（V9 旧判据） | 最大连通分量内两点最大最小像距离 >2 Å | 是；**证明无判别力** |
| C2 | 连通孔道 / 半胞可达（V10 判据） | 12 个四面体取向 + 邻接；存在插值无碰撞图路径到达 `start + 0.5a` 附近体素 | 是 |
| C3 | 连续刚体路径见证 | C2 在 0.25 Å / 5° 更细插值下仍成立，且路径节点间隙非负 | 是（新增） |
| C4 | 动力学扩散 | 需要温度、时间、柔性、溶剂与自由能 | **未计算，禁止外推** |

---

## 4. 结果 A：静态姿态复现

| 微观态 | 无碰撞数/200（半径 0.90 / 1.00 / 1.10） | 与 V9 原始记录 |
|---|---|---|
| neutral_free_base | 12 / 6 / 4 | 一致 |
| protonated_N9 | 11 / 9 / 7 | 一致 |
| protonated_N17 | 11 / 10 / 5 | 一致 |

静态命中率是**采样器命中数**，不是装载概率。

---

## 5. 结果 B：V9 判据（C1′）

同输入、同姿态、grid 6/8/10：

| 微观态 | grid 6 span (Å) | grid 8 span (Å) | grid 10 span (Å) | grid 8 可及中心/最大分量 |
|---|---:|---:|---:|---|
| neutral_free_base | 17.7056 | **16.2594** | 19.0699 | 33 / 30 |
| protonated_N9 | 8.3337 | **9.3572** | 21.1004 | 37 / 20 |
| protonated_N17 | 4.1668 | **20.7663** | 20.5036 | 28 / 25 |

- grid 8 的 16.2594 / 9.3572 / 20.7663 Å 与 V9/Phase 12B 记录**逐位一致**。
- **C1′ 在 3 态 × 2 姿态来源 = 6/6 组全部通过**（grid 8）。
- 最小 span 仍为 4.17 Å（grid 6，N17），远大于 2 Å 阈值。
- 结论：`span > 2 Å` 对这批模型是“几乎恒真”的门槛，**不能区分孔道、局部口袋或不同微观态**，不能作为穿孔/连通路径证据。

---

## 6. 结果 C：V10 判据（C2）与正对照

### 6.1 Model I

| 配置 | neutral | N9⁺ | N17⁺ |
|---|---|---|---|
| grid 6 / T12 | NOT_FOUND | NOT_FOUND | NOT_FOUND |
| grid 8 / T12 / V9_seed | NOT_FOUND | NOT_FOUND | NOT_FOUND |
| grid 8 / T12 / V10_seed | NOT_FOUND | NOT_FOUND | NOT_FOUND |
| grid 8 / T24 | NOT_FOUND | NOT_FOUND | NOT_FOUND |
| grid 10 / T12 | NOT_FOUND | NOT_FOUND | NOT_FOUND |

**Model I 的 15 次 V10 判据运行全部 `NOT_FOUND_UNDER_MODEL_AND_SAMPLING`**（3 微观态 × 5 配置：grid 6/8/10、V9/V10 姿态、grid 8 T24），与 V10 原始结论一致。

### 6.2 正对照（Phase 12B 已知阳性）

| 模型 | 微观态 | grid | 状态 | 路径节点 | 最小间隙 (Å) | 取向变化次数 |
|---|---|---|---:|---:|---:|---:|
| V | neutral_free_base | 8 | PATH_FOUND | 4 | 0.59663 | 0 |
| V | protonated_N9 | 10 | PATH_FOUND | 5 | 0.080096 | 0 |
| VIII | protonated_N9 | 8 | PATH_FOUND | 4 | 0.644808 | 0 |
| VIII | protonated_N9 | 10 | PATH_FOUND | 6 | 0.052880 | 0 |

- 与 Phase 12B / V10 的 2 个 baseline 阳性**完全一致**，并复现了 Model V/N9⁺ 在 grid 10 才出现路径的翻转。
- **所有找到的路径取向变化次数为 0**：它们是**单一固定取向下的平移路径**。因此对这几个见证而言，“12 取向自由度”不是使路径成立的关键因素；判据目标（半胞体素）与起始姿态才是。
- 最小间隙 0.053–0.645 Å 很小，说明路径对半径缩放与网格分辨率敏感；不能把“找到”读成“宽畅通道”。

### 6.3 网格非单调性（新发现）

- Model V / neutral：grid 8 `FOUND`，**grid 10 `NOT_FOUND`**（grid 6 未运行）。
- Model V / N9⁺：grid 10 `FOUND`，grid 8 `NOT_FOUND`。
- 原因：不同 grid 下落点体素、起始候选体素与目标体素都改变；细网格不一定“更容易”，粗网格也不一定“更难”。

**结论：** 单一网格的 `NOT_FOUND` 不能写成“材料不存在通路”；必须写 `NOT_FOUND_UNDER_MODEL_AND_SAMPLING`，并报告 grid/取向/半径敏感性。

---

## 7. 结果 D：插值收敛（C3，新增）

对 4 条找到的路径，用 0.25 Å / 5° 重跑（粗搜为 0.50 Å / 15°）：

| 模型/态 | grid | 粗状态 | 细状态 | 细节点 | 细最小间隙 (Å) | 分类 |
|---|---:|---|---|---:|---:|---|
| V / neutral | 8 | FOUND | FOUND | 4 | 0.59663 | `CONTINUOUS_WITNESS_CONFIRMED` |
| V / N9⁺ | 10 | FOUND | FOUND | 5 | 0.080096 | `CONTINUOUS_WITNESS_CONFIRMED` |
| VIII / N9⁺ | 8 | FOUND | FOUND | 4 | 0.644808 | `CONTINUOUS_WITNESS_CONFIRMED` |
| VIII / N9⁺ | 10 | FOUND | FOUND | 6 | 0.052880 | `CONTINUOUS_WITNESS_CONFIRMED` |

- 4/4 条在更细插值下仍成立，说明这些**不是粗插值造成的假阳性**。
- 但“连续几何见证”仍不是扩散：没有热涨落、框架柔性、溶剂、对离子、自由能。
- Model I 没有任何阳性路径，因此没有可做插值收敛的见证；它的结论只是“在当前模型与采样下未找到”。

---

## 8. V9/V10 差异的最终解释

| 可能原因 | 本阶段判定 | 证据 |
|---|---|---|
| 输入结构不同 | **否** | 同一 Model I CIF，SHA 一致 |
| UPA 构象/质子化态不同 | **否** | 同一 SDF，SHA 一致 |
| 原子半径不同 | **否** | 同一半径表 |
| 周期边界处理不同 | **否**（两者均 27 邻胞/最小像） | 同一实现路径 |
| **成功判据不同** | **是，主因** | C1′ 6/6 通过；C2 0/18 通过 |
| **起始姿态/采样不同** | **是，次因** | Phase 12B 2×2：V9_seed 在 C2 下 0/12；V10_seed 仅 2/12 |
| 取向自由度不同 | **在本批见证中不是主因** | 4 条阳性路径取向变化均为 0 |
| 网格分辨率 | **是，敏感性来源** | grid 8↔10 出现 FOUND/NOT_FOUND 翻转 |

**最终表述：**

> V9 与 V10 在 Model I 上的差异不是新的物理发现，而是“可及分量跨度”判据与“半胞目标可达”判据的语义差异，叠加起始姿态与网格采样差异。V9 的 3/3 不能作为 V10 4/49 的反证；V10 的 `NOT_FOUND` 也不能证明 Model I 不存在通路。

---

## 9. 边界与禁止引用

1. 本报告所有结果均为 `MODEL_ONLY`，刚性宿主 + 刚性客体 + 硬球半径。
2. 不得写成“UPA 可进入 MOF-808”“UPA 可从晶体外表面进入”“UPA 扩散系数”“载药量”“释放速率”。
3. `NOT_FOUND_UNDER_MODEL_AND_SAMPLING` 只表示当前模型与采样下未见证。
4. `PATH_FOUND` 只表示当前硬球模型下的几何见证，不是热力学稳定路径。
5. 取向变化为 0 的路径不能用来论证“需要旋转才能通过”。
6. 不得把本报告的 Model V/VIII 正对照结果外推到 Model I 或真实批次。

---

## 10. 下一步（可执行）

1. 若要判断“是否存在通路”，应在**同一判据 C3** 下做多网格、多姿态来源、多半径缩放的系统扫描，并报告“至少一个配置找到”的下限见证数，而不是单次结果。
2. 若要做“孔口/外表面进入”，必须建立有限晶面与孔口边界模型；当前没有。
3. 若要做“扩散”，必须先解决框架柔性、溶剂、温度与自由能；当前 `NO_GO`。
4. 几何判据的正式定义应写入方法学文档，禁止再用 `span > 2 Å`。
