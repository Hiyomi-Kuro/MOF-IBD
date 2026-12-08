# Phase 16｜UPA GAFF2 / AM1-BCC 参数质量复核报告

**日期：** 2026-12-08  
**对象：** Upadacitinib（UPA，PubChem CID 58557659）中性、N9⁺、N17⁺ 三微观态  
**路线：** GAFF2 + AM1-BCC（AmberTools 26.0）  
**状态：** **`PARTIAL`**（电荷和偏差已找到根因；C16/C17 原子类型标记 `ATOMTYPE_UNVERIFIED`；improper 仍为通用回退）  
**证据标签：** `MODEL_ONLY`；无湿实验

---

## 1. 一句话结论

Phase 15 阳离子 AM1-BCC 电荷和 0.996000 / 0.997002 的偏差**不是** BCC 电荷不守恒，也**不是**原子映射错误；根因是 `sqm.out` 的 Mulliken 电荷只按 **3 位小数**输出，antechamber 把这组四舍五入后的逐原子电荷带入 BCC 校正。BCC 增量总和约为 0（−0.0 / 0.0），mol2/prmtop 与 PRE.AC 的差异完全来自 3 位小数舍入。因此：

- 严格 ≤1×10⁻⁴ e 的验收阈值在这条 `sqm` 输出精度下**不可能普遍满足**；
- Phase 15 的均匀归一化是**后处理**，不是原始 AM1-BCC，必须双重标注；
- C16/C17 的 `cc/cd` 警告是**稠合 5/6 氮杂芳环的通用启发式歧义**（在 imidazo[1,2-a]pyridine 上同样出现），不是 UPA 特有的键级错误；但在独立 QM/参考验证前仍标记 `ATOMTYPE_UNVERIFIED`；
- 每态 13 个 improper 中 **12 个是通用回退、1 个是 specific analog**；真正优先需要 QM 验证的是**酰胺 C5 的 X–X–c–o** 和**稠合芳环的 X–X–cc–X / X–X–cd–X**，不是全部 13 项。

**总体仍为 `PARTIAL`。** 可用于探索性/局部计算（带明确电荷标注与平面性监测），不能称为生产级验证。

---

## 2. 输入、身份与原子映射

| 项 | 中性 | N9⁺ | N17⁺ |
|---|---|---|---|
| 分子式 | C17H19F3N6O | C17H20F3N6O⁺ | C17H20F3N6O⁺ |
| 原子数 | 46 | 47 | 47 |
| 净电荷 | 0 | +1 | +1 |
| 多重度 | 1 | 1 | 1 |
| 输入 SDF | `UPA_neutral_input_lowest_MMFF94s.sdf` | 同左 | 同左 |
| 参数目录 | `03_UPA分子研究/Phase15_UPA_ForceField/neutral/` | `N9_plus/` | `N17_plus/` |

**位点命名修正（重要）：** 任务中的 N9/N17 是 PubChem 编号；在 Phase 15 的 mol2 顺序中：

- **N9（五元咪唑环吡啶型 N）= mol2 `N3`，索引 18**；N9⁺ 在此加 H43。
- **N17（六元吡嗪环 N）= mol2 `N4`，索引 21**；N17⁺ 在此加 H44。

中性态：N3 `nd`、N4 `nd`、N5 `na`(H)、N6 `na`(bridgehead)。N9⁺：N3→`na`(H43)，N4 仍 `nd`。N17⁺：N4→`na`(H44)，N3 仍 `nd`。这与“N9 是咪唑 N、N17 是吡嗪 N”一致；后续引用请同时写化学位点和 mol2 索引，避免 Phase 14 的 0-based “原子 9/17” 与 mol2 1-based 顺序混淆。

---

## 3. 电荷生成过程逐阶段追踪

Phase 15 的 antechamber 命令（实际日志）：

```
antechamber -i lowest.sdf -fi sdf -o UPA_<state>_gaff2.mol2 -fo mol2 \
  -c bcc -nc <0|1> -m 1 -at gaff2 -s 2 -pf n
parmchk2 -i ... -f mol2 -o ..._gaff2.frcmod -s gaff2
tleap ...
```

关键中间文件已从 `/opt/phase15_upa/` 复制到：

`03_UPA分子研究/Phase16_UPA_ForceField/trace/<state>/`

包括 `ANTECHAMBER_AM1BCC_PRE.AC`、`ANTECHAMBER_AM1BCC.AC`、`ANTECHAMBER_AC.AC`、`ATOMTYPE.INF`、`sqm.in`、`sqm.out`、`antechamber.log`。

### 3.1 逐阶段电荷和

| 阶段 | 中性 | N9⁺ | N17⁺ |
|---|---:|---:|---:|
| 初始 AM1 Mulliken（sqm.out 报告的全精度总和） | −0.000 | **1.000** | **1.000** |
| sqm.out 逐原子 3 位小数之和 | 0.000 | **0.996** | **0.997** |
| BCC 校正前 PRE.AC 电荷和 | +0.000001 | **0.996000** | **0.997002** |
| BCC 增量总和（mol2 − PRE） | −0.000 | **−0.000** | **0.000** |
| BCC 校正后 mol2 电荷和 | +0.000001 | **0.996000** | **0.997002** |
| prmtop 电荷和（CHARGE/18.2223） | +0.000001 | **0.996000002** | **0.997002001** |
| 目标净电荷 | 0 | +1 | +1 |
| 偏差 | +1×10⁻⁶ | **−4×10⁻³** | **−2.998×10⁻³** |

- BCC 增量最大绝对值：0.526（中性/N9⁺）、0.3731（N17⁺），说明 BCC 校正本身在工作；
- BCC 增量总和为 0（数值精度内），所以 **BCC 不是偏差来源**；
- mol2 与 prmtop 一致；prmtop 的微小差异是 18.2223 单位换算的舍入。

### 3.2 原子编号映射

| 检查 | 结果 |
|---|---|
| mol2 ↔ sqm/PRE 顺序 | 1:1（47/47、46/46） |
| prmtop `ATOM_NAME` ↔ mol2 名称 | 1:1 |
| mol2 坐标 ↔ SDF 坐标 | 最大差 <1×10⁻³ Å |
| `-eq 1` 等化效应 | PRE.AC 的等价 F 原子被平均（如 F1/F2/F3 原始 −0.162/−0.178/−0.148 → −0.162667），逐原子差可达 0.02–0.03 e，但总和不因等化改变 |

**结论：** 电荷和偏差来自 **sqm.out 的 3 位小数输出精度**，不是 BCC、不是原子映射、不是软件版本差异。

### 3.3 为什么严格阈值不可达

47 个原子、每个电荷 3 位小数，单原子最大舍入 0.0005 e，理论最大总偏差约 0.0235 e；实测 0.004 / 0.003 完全在该范围内。Phase 15 的 5 个小分子同路线验证也显示：

| 小分子 | 净电荷 | mol2 电荷和 | 偏差 |
|---|---:|---:|---:|
| 吡啶 | 0 | +0.001 | +0.001 |
| 乙酰胺 | 0 | +0.000999 | +0.000999 |
| 1,1,1-三氟乙烷 | 0 | +0.001 | +0.001 |
| 吡咯烷 | 0 | −0.000000 | 0 |
| 咪唑鎓 | +1 | **+1.001** | **+0.001** |

连最简单的咪唑鎓也有 +0.001 e 偏差，说明这是**路线级输出精度限制**，不是 UPA 特有失败。

### 3.4 处理建议

| 方案 | 评价 |
|---|---|
| **A. 保留原始 AM1-BCC + 文档化 0.996/0.997** | 最诚实；用于探索性计算时可接受，但必须标注“非严格整数电荷” |
| **B. 电荷守恒后处理（均匀加残差）** | Phase 15 已做；必须写“归一化拓扑，不是原始 AM1-BCC” |
| **C. 从更高精度电荷源重做（RESP/DFT，或修补 sqm 输出精度）** | 唯一能满足 ≤1×10⁻⁴ 的路线；需要额外 QM 软件/运行 |
| **D. 手工改原子电荷** | **禁止**；不可追溯 |

**本阶段不把 B 冒充 A。** 建议下游同时保留 `UPA_<state>.prmtop`（原始）和 `UPA_<state>_charge_normalized.prmtop`（归一化），并在方法中写明。

---

## 4. GAFF2 原子类型复核：C16/C17

### 4.1 警告的实际出现情况

| 状态 | C16 | C17 | `atomtype` 警告 |
|---|---|---|---|
| 中性 | `cd` | `cc` | **有**：“C16 (cd) and C17 (cc) may be wrong” |
| N9⁺ | `cd` | `cc` | **有** |
| N17⁺ | `cd` | `cd` | **无** |

Phase 15 报告把警告写成“三态都有”，实际 **N17⁺ 没有**；N17⁺ 的 C17 被赋为 `cd`，与 C16 相同，因此启发式检查不触发。这说明 C17 的类型**随质子化状态变化**（`cc` ↔ `cd`），是一个真实的状态依赖歧义。

### 4.2 独立结构分析

用 RDKit 读取三态 SDF（重原子顺序一致）：

| 原子 | 元素 | 芳香 | 度 | 杂化 | 环 | 邻居 |
|---|---|---:|---:|---|---|---|
| C16 | C | 是 | 3 | SP2 | 5 | C15、C17、H20 |
| C17 | C | 是 | 3 | SP2 | 5;6（稠合） | C16、C14、N6 |

- C16 是五元环（Ring 4）的 CH；
- C17 是五元环与六元环（Ring 3）的稠合碳，连接桥头 N6；
- 两者都是芳香 sp2 碳，价态和键级没有异常。

### 4.3 参考分子对照（同一条 antechamber/GAFF2 路线）

| 参考分子 | 环系 | 警告 | 关键类型 |
|---|---|---|---|
| indole | 5/6 全碳稠合 | 无 | C7 `cc`、C8 `cd` |
| 7-azaindole | 5/6 氮杂稠合 | 无 | C6 `cc`、C7 `cd` |
| purine | 5/6 二氮杂稠合 | 无 | C4 `cc`、C5 `ca` |
| **imidazo[1,2-a]pyridine** | **5/6 氮杂稠合（与 UPA 核心最接近）** | **有**：“C6 (cc) and C7 (cd) may be wrong” | C6 `cc`、C7 `cd` |
| imidazole | 5 元 | 无 | C1 `cc`、C2/C3 `cd` |
| pyrazine | 6 元 | 无 | 全部 `ca`/`nb` |

**判定：** C16/C17 的警告是**稠合 5/6 氮杂芳环的通用启发式歧义**，在与 UPA 核心同类的 imidazo[1,2-a]pyridine 上同样出现；UPA 的 `cd/cc` 组合与 indole/7-azaindole/imidazole 的标准 GAFF2 模式一致。**没有证据表明这是 UPA 特有的键级错误**，但也没有独立 QM/参数验证。因此：

> **C16/C17 = `ATOMTYPE_UNVERIFIED`。不得为了消除 warning 手工改类型。**

下一步建议（不在本阶段强行做）：

1. 对中性/N9⁺ 做 C16/C17 `cd↔cc` 交换的**敏感性拓扑**（单独目录、单独 SHA），比较 parmchk2 参数完整性、最小化能量和芳环平面性；
2. 或用 QM（CP2K PBEsol 小模型）比较两种类型对应的 improper 刚度；
3. 在 MD 中监测 C16/C17 的 out-of-plane 角。

---

## 5. Improper 参数验证

每态 `frcmod` 的 `IMPROPER` 段有 13 项：**12 个通用回退 + 1 个 specific analog**（`c-c3-ns-hn`，penalty 0.0，Same as `c-c3-n-hn`）。逐项映射见 `03_UPA分子研究/Phase16_UPA_ForceField/UPA_improper_map_phase16.csv`。

### 5.1 中心原子与化学含义

| # | 类型 | K | 来源 | 中心（中性态） | 化学中心 | 优先级 |
|---:|---|---:|---|---|---|---|
| 1 | `c-c5-n-c5` | 1.1 | default | N1 | 吡咯烷酰胺 N | 低 |
| 2 | `n-ns-c-o` | 10.5 | generic X–X–c–o, penalty 6 | C5 | **酰胺羰基平面** | **高** |
| 3 | `c-c3-ns-hn` | 1.1 | specific analog, penalty 0 | N2 | 酰胺 N–H 平面 | 可接受 |
| 4 | `c5-cd-cc-na` | 10.5 | generic X–X–cc–X, penalty 9 | C10 | **咪唑环 C** | **高** |
| 5 | `cc-h4-cd-nd` | 10.5 | generic X–X–cd–X, penalty 9 | C11 | **咪唑环 CH** | **高** |
| 6 | `cc-na-cc-nd` | 10.5 | generic X–X–cc–X, penalty 9 | C12 | **5/6 稠合 C** | **高** |
| 7 | `cc-h4-cc-nd` | 10.5 | generic X–X–cc–X, penalty 9 | C13 | 吡嗪环 CH | 中 |
| 8 | `cc-na-cd-nd` | 10.5 | generic X–X–cd–X, penalty 9 | C14 | **5/6 稠合 C** | **高** |
| 9 | `cc-cd-na-hn` | 1.1 | generic X–X–na–hn, penalty 6 | N5 | 吡咯 N–H 平面 | 中 |
| 10 | `cd-h4-cc-na` | 10.5 | generic X–X–cc–X, penalty 9 | C15 | 吡咯环 CH | 中 |
| 11 | `cc-cc-cd-ha` | 10.5 | generic X–X–cd–X, penalty 9 | C16 | 稠合 5 元环 CH | 中 |
| 12 | `cd-cd-cc-na` | 10.5 | generic X–X–cc–X, penalty 9 | C17 | **5/6 稠合 C** | **高** |
| 13 | `cc-cc-na-cc` | 1.1 | default | N6 | 桥头 N | 低 |

质子化态额外/替换：

- N9⁺：N3（咪唑 N–H）中心出现 `cc-cd-na-hn`（K=1.1，generic penalty 6）；
- N17⁺：N4（吡嗪 N–H）中心出现 `cc-cc-na-hn`（K=1.1，generic penalty 6）。

### 5.2 哪些真正需要 QM 重新验证

不是全部 13 项。建议优先：

1. **酰胺 C5 的 `n-ns-c-o`（X–X–c–o，K=10.5）**：酰胺平面性直接影响 UPA 构象、NH 氢键方向和羰基取向。
2. **稠合芳环的 `X–X–cc–X` / `X–X–cd–X`，尤其是 C12、C14、C17（5/6 稠合）以及 C10、C11（咪唑）**：这些 K=10.5 的通用项共同维持整个稠合芳环的平面性；一个 QM out-of-plane 扫描可以判断当前刚度是否合理。
3. **N9⁺/N17⁺ 的 N–H improper（N3/N4，K=1.1）**：只在阳离子态出现，优先级中等。
4. **N5 的 `cc-cd-na-hn`（K=1.1）**：吡咯 N–H 已在环内，优先级中等偏低。
5. **N1、N6 的 K=1.1 default、N2 的 specific analog**：优先级低；N2 已有同类参数匹配。

**未做：** 本阶段没有运行高水平 QM 约束扫描。CP2K 可用，但 UPA 47 原子的高精度扫描需要资源；ORCA/Psi4/xtb 未安装。因此 improper 仍为 **`PARTIAL`**，不得写成“已 QM 验证”。

---

## 6. 逐状态验收

| 项目 | 中性 | N9⁺ | N17⁺ |
|---|---|---|---|
| 分子身份 | PASS | PASS | PASS |
| 净形式电荷 | PASS (0) | PASS (+1) | PASS (+1) |
| 部分电荷总和 | PASS (1×10⁻⁶) | **ROUNDING_ARTEFACT_0.004** | **ROUNDING_ARTEFACT_0.002998** |
| 原子类型 | **ATOMTYPE_UNVERIFIED C16/C17** | 同左 | 同左 |
| 键参数 | PASS（无 BOND 补充） | PASS | PASS |
| 角参数 | PASS（无 ANGLE 补充） | PASS | PASS |
| 二面角 | PASS（无 DIHEDRAL 补充） | PASS | PASS |
| Improper | **PARTIAL（12/13 通用回退）** | PARTIAL | PARTIAL |
| LJ | PASS（无 NONBON 补充） | PASS | PASS |
| 拓扑 | PASS（tleap 0 errors） | PASS（2 warnings：电荷和） | PASS（2 warnings） |
| 能量 | PASS（sander 无 NaN/Inf） | PASS（气相阳离子，绝对值无物理意义） | PASS |
| 几何 | PASS（无病态键长/键角） | PASS | PASS |
| QM 参考 | **NOT_DONE** | **NOT_DONE** | **NOT_DONE** |
| **总体** | **PARTIAL** | **PARTIAL** | **PARTIAL** |

**不能因为 `tleap 0 errors` 就给生产级 PASS。** 也不能把气相 sander 能量解释为结合能/吸附自由能。

---

## 7. 与 Phase 15 的差异与保留

- Phase 15 的原始 `mol2`、`frcmod`、`prmtop`、`inpcrd`、`sander` 输出**未覆盖**；
- Phase 16 只新增 `Phase16_UPA_ForceField/` 下的审计表、LJ 提取、trace 中间文件、fused-ring 对照；
- `ANTECHAMBER_*` 中间文件此前只在 `/opt/phase15_upa/`，现已复制到项目内 `trace/`，便于复现；
- 电荷归一化拓扑仍保留，但本报告明确它是后处理，不是原始 AM1-BCC。

---

## 8. 判定

| 问题 | 判定 |
|---|---|
| N9⁺/N17⁺ 电荷和偏差的根因是否找到？ | **是**：sqm.out 3 位小数输出精度；BCC 增量总和 ≈0；映射 1:1 |
| 是否是软件版本/原子映射/BCC 计算问题？ | **否**（三者均已排除） |
| C16/C17 警告是否解决？ | **否**；标记 `ATOMTYPE_UNVERIFIED`；有同类稠合芳环对照，但无 QM/参数验证 |
| 13 个 improper 是否都需要 QM？ | **否**；12 个通用 + 1 个 specific；优先酰胺 C5 与稠合芳环 5/6 项 |
| 是否有独立 QM 参考？ | **否**（`NOT_DONE`） |
| 是否可用于探索性/局部计算？ | **条件性可以**（保留原始电荷和、标注归一化、监测芳环平面性） |
| 是否可称“生产级 UPA 力场”？ | **否**（`PARTIAL`） |

**可以声称：** “UPA 三态的电荷和偏差已定位为 sqm 输出精度问题；BCC 与原子映射正常；C16/C17 是稠合 5/6 氮杂芳环的通用类型歧义；improper 为 12 通用 + 1 specific。”  
**不可以声称：** “UPA 力场已生产级验证”、“C16/C17 已修正”、“13 个 improper 已 QM 验证”、“归一化拓扑就是原始 AM1-BCC”。
