# Phase 39｜两条主线比较与 GO/NO-GO 决策

**日期：** 2027-01-01
**基线：** `55489a4daa53bbf6e1b745f2659b666d82f9b812`
**边界：** 非湿实验证据审计；本项目湿实验数据 0 条。所有数字来自公开文献、监管标签、已发表结构/公式或显式 `MODEL_ASSUMPTION` / `FEED_STOICHIOMETRY`。

**配套：** [Phase 39 执行报告](../99_执行报告/Phase39_执行报告.md)、[研究问题与执行路线](../00_项目管理/Phase39_研究问题与执行路线.md)、[SU-102 审计](../04_MOF_MCOF/Phase39_SU-102口服可行性与机制归因审计.md)、[MOF 口服大分子递送审计](../05_载药计算/Phase39_MOF口服大分子递送架构与归因审计.md)、[SU-102 门控矩阵](Phase39_SU-102关键门控矩阵.csv)、[大分子归因矩阵](Phase39_大分子递送归因矩阵.csv)、[剂量与金属暴露边界](Phase39_剂量与金属暴露边界.csv)、[文献增量登记表](../01_科研文献/Phase39_核心文献增量证据登记表.csv)。

---

## 1. 最终结论（先给答案）

### 1.1 三条最终决策

```text
A Zr-ellagate MOF (SU-102) = HOLD_UNVERIFIED
  - NOT an oral IBD candidate on current evidence
  - retain only narrow structural/ion-exchange reserve (cationic guests)
  - sub-proposition "intact uncoated SU-102 reaches colon and acts as oral IBD candidate" = NO_GO_AS_CURRENT_CLAIM
  - sub-proposition "SU-102 delivers EA better than free EA/SU-101" = HOLD_UNVERIFIED (missing release/activity)

E Oral macromolecule MOF delivery = CONDITIONAL_GO
  - ONLY as attribution / mass-balance / metal-safety research program
  - MOF necessity currently NOT_PROVEN in all four studies
  - sub-proposition "current four papers prove MOF necessity" = NO_GO
  - sub-proposition "MOF pore-loaded siRNA/antibody" = NO_GO
  - Mn-ZIF/mAb current form = NO_GO_UNTIL_Mn_SAFE_REDESIGN

CONVERGENCE = CONVERGE TO ONE LINE (E attribution program); A HOLD, NOT PARALLEL MATERIAL MAIN LINE
UNIFIED_TOP1 = NOT_OUTPUT
WETLAB_DATA_COUNT = 0
```

### 1.2 对任务书七个最终问题的直接回答

| # | 问题 | Phase 39 回答 |
|---:|---|---|
| 1 | SU-102 是否值得作为真正的口服 IBD 候选材料继续研究？ | **否，当前不值得作为口服 IBD 候选继续推进。** 结构身份真实且可追溯，但 pH 1.2–1.5 胃酸稳定性、SGF/SIF/胆汁/酶/黏液、Zr 浸出、DMA/NDMA、EA 释放与活性归因全部未过或缺失；无 SU-102 的细胞/动物/人体 IBD 数据。状态由 Phase 38 的 `CONDITIONAL_GO` 降为 **`HOLD_UNVERIFIED`**；仅保留“阴离子框架阳离子交换/共递送”窄口径结构假设。 |
| 2 | SU-102 的核心优势究竟来自框架、鞣花酸释放，还是离子交换？ | **目前都不能归因于疗效：没有任何 SU-102 疗效数据。** 已证实的只有**离子交换/阳离子吸附**这一材料学功能（Na/K 近完全交换、atenolol 吸附 ~20 wt%、NaCl 再生）；M1 完整框架抗氧化无数据且可见光下可能产 ROS；M2 EA 释放无胃肠/结肠数据（PBS >14 d 稳定、水处理 HPLC 未检出 EA）；M3 只适用于阳离子共载药物，不适用于作为阴离子框架配体的 EA。若未来出现活性，最可能先检验 M2（释放 EA）或阳离子共载 M3，而不是默认 M1。 |
| 3 | 胃酸稳定性、Zr 浸出及 DMA 残留是否构成不可接受的前置风险？ | **三者都是未解决的关键前置风险，其中至少两项可构成不可接受风险。** (a) 胃酸：pH 0 完全转化 EA 水合物，pH 2 PXRD 峰位保留，**pH 1.2–1.5 完全 NR**；不得插值；肠溶包衣可绕过但会把贡献转给包衣。(b) Zr：所有 Zr 浸出 NR；无权威口服 Zr 限值（EPA PPRTV 无 RfD/RfC）；吸收的 Zr 骨沉积/长期滞留；总 Zr 5 mg/kg 情景约 2.73–3.31 mg/day 成人，浸出/吸收未知。(c) DMA：Na/K 近完全交换可把残余降至 0.02–0.035 DMA/Zr，但绝对 DMA-free 未证；100% 亚硝化上界 Na 型约 82,000 ng NDMA/day（AI 96 ng/day），即使按示例低产率约 23 ng/day；无 NDMA 实测。**不能宣称安全，也不能当作已可接受。** |
| 4 | MOF 对 siRNA 和抗体的递送究竟贡献了什么？ | 四篇中 MOF 实际贡献是：**表面吸附/浓缩 siRNA（Cui）**、**原位包埋/occlusion（Wu/Gao/Chen）**、**酸敏骨架在酸性环境释放载荷（Cui pH 3 >90%；ZIF-8 酸不稳）**，以及 Chen 体系中 Mn 的抗氧化作用；**没有孔内装载**。胃酸保护/靶向/抗炎主要由 EV（Cui）、CaCO₃+GSH（Wu）、HA-PEG+ES100+Mn（Chen）、alginate（Gao）贡献；MOF 的独立贡献没有被分离或量化。 |
| 5 | 现有大分子递送论文是否真正证明了 MOF 的必要性？ | **没有，一篇都没有。** 四篇全部缺“物理混合”对照；Cui 缺 siNC/EV@siRNA；Wu 缺空载 MOF/CaCO₃-only/物理混合与 LC；Chen 缺 polymer-only/物理混合/Mn-free 核心与 Mn 分布；Gao 缺 free siRNA/空载 MOF/SA-only。全部缺 LC 与完整质量平衡，全部缺金属浸出/组织分布。靶点 M3（Wu/Chen）不等于载体必要性。Cui 甚至无误导记录的 siNC（Phase 38 错标已更正）。 |
| 6 | 哪一种大分子递送架构具有最强的研究价值？ | **按结构可追溯性 + 可拆分性 + 非湿实验可推进性，UiO-66-NH₂@siRNA/EV（Cui 2025）最强。** 它是四者中唯一有 XRD/BET 结晶多孔 MOF 证据、siRNA 表面吸附/酸敏释放机制和相对完整组间比较的体系；但必须先修正 200 nmol/LC/投料矛盾、补 siNC 与 EV@siRNA/物理混合、测 Zr 浸出。次选 ZIF-8/siTNF/GSH@CaCO₃（对照最丰富但身份/Zn/数据一致性未过）；Mn-ZIF/mAb 临床需求最高但 Mn 安全当前不合格；Alginate@ZIF-8 最低（壳主导）。 |
| 7 | 两条主线是否应该继续并行，还是应当进一步收敛为一条？ | **应收敛为一条：E（口服大分子载体必要性/质量平衡/金属安全归因程序）；A 降为 `HOLD_UNVERIFIED` 的结构化学储备，不再作为并行材料主线。** 理由：A 的剩余关键门控（pH 1.2、Zr 浸出、DMA/NDMA、EA 释放、体内归因）只能靠新实验/新数据解决，非湿实验已进入证据瓶颈；E 虽也未证明 MOF 必要性，但已有四篇真实口服 IBD 研究、明确靶点与可共享的归因/质量平衡/剂量-金属方法学缺口，可在不新增湿实验的前提下继续做证据审计、对照设计与安全边界收敛。 |

---

## 2. 两条主线横向比较

| 维度 | A. SU-102 | E. MOF 口服大分子 | 比较判断 |
|---|---|---|---|
| 结构依据 | 已发表 3D ED `R-3c`/`pts`/孤立 ZrO8/12 Å；CCDC 2167934 元数据；无本地 CIF | 仅 Cui 有 XRD/BET（UiO-66 型）；Wu/Chen/Gao 无 PXRD/BET；大分子不能入孔 | A 的结构身份更强；E 的“MOF 身份”在 3/4 篇不完整 |
| 口服/IBD 直接证据 | **0 篇 SU-102 IBD**；游离 EA/SU-101 仅为外部对照 | **4 篇口服 IBD 小鼠研究**；Wu/Chen 有 M3 靶点；Cui/Gao M2 | E 直接证据更强；A 无直接药效 |
| 机制可解释性 | M1 无数据/可能促 ROS；M2 无释放；M3 只对阳离子客体 | 载荷位置/保护/靶向多来自壳/共载；靶点 M3 不等于载体必要性 | 两者均未闭合；E 可拆性更好 |
| 稳定/完整性 | pH 3–12 PXRD；pH 0 解体；pH 1.2 NR；水热 BET 下降证明 PXRD 不足 | ZIF-8/Mn-ZIF 酸敏；保护靠 EV/CaCO₃/alginate/ES100；质量平衡全缺 | 均不满足 GI 完整性硬门 |
| 安全/金属 | Zr 浸出 NR、无阈限；DMA/NDMA 风险未测 | Zr/Zn/Ca NR；Mn 投料上界远超 UL；无组织分布 | E 的 Mn 风险更具体且更严重；A 的 DMA/Zr 风险更不确定 |
| 质量/剂量 | EA 是配体不是客体；无载药/释放；5 mg/kg 仅为情景 | 4 篇 LC 全 NR；EE≠回收；Cui 200 nmol 与投料严重不闭合 | 均不合格；E 的质量平衡缺口更系统 |
| 差异化 | 对比 SU-101/游离 EA 无已证优势；仅阳离子交换潜在差异 | 对比非 MOF 口服 siRNA/抗体平台无头对头增量；当前只是复合 | 均未证明独立价值 |
| 非湿实验可推进性 | 已基本到证据瓶颈（关键数据均为 NR，只能等待新实验/新 CIF） | 仍可建立统一归因/质量平衡/剂量-金属边界框架，指导下一轮判别 | **E 作为方法学归因程序更适合继续** |
| **状态** | **HOLD_UNVERIFIED**（不作口服候选） | **CONDITIONAL_GO**（仅归因程序；非材料推荐） | 收敛到 E，A 保留窄储备 |

---

## 3. 关键定量结论（文献/公式/情景层，不是本项目实验）

1. **SU-102 化学计量：** 水合物 `DMA2[Zr(C14H3O8)2]·6H2O` MW 889.84，Zr 10.25 wt%、ellagate 67.24 wt%、DMA 10.36 wt%、H₂O 12.15 wt%；2023 活化 0 H₂O 模型 Zr 11.67 wt%；2025 交换态（10 H₂O）Zr 9.62–10.32 wt%。水合/交换态基准不同，Zr wt% 不能单一化。
2. **DMA 交换：** 2023 短时 2×30 min → Na:Zr 1.7±0.3、K:Zr 1.6±0.3（部分）；2025 2×1 天 1 M MCl → Li 99.75%、Na 98.25%、K 98.95%、Mg 95.7%、TMA ~100%；残余 DMA 0.005–0.086/Zr；Na 型 0.035/Zr（0.18 wt%），K 0.021（0.10 wt%），Mg 0.086（0.44 wt%）。**近完全 ≠ 绝对 DMA-free。**
3. **NDMA 情景：** 5 mg/kg 小鼠情景成人 HED 材料 28.38 mg/day；Na 型残余 DMA 0.051 mg/day；100% 亚硝化 → 约 82,000 ng NDMA/day（FDA AI 96 ng/day）；Mirvish 示例产率 0.0275% → 约 23 ng/day；原始 DMA 型 2.94 mg/day → 100% 上界 4.73 mg/day、示例产率 1,300 ng/day。**未测 NDMA，实际产率未知；结论是必须规格化，不是实际暴露预测。**
4. **Zr 情景：** 5 mg/kg 小鼠情景成人总 Zr 2.73–3.31 mg/day；若 100% 浸出 + 0.1–0.7% 吸收 → 0.003–0.020 mg/day 系统暴露；若 100% 吸收 → 2.73–3.31 mg/day；无口服 Zr 限值（NR）；SZC 5–15 g/day 含 Zr 1.14–3.43 g/day 但为不吸收硅酸锆。**总/浸出/吸收/蓄积四层未闭合。**
5. **SU-101/EA 对照：** 无水 SU-101 核心 Bi 54.41 wt%、ellagate 38.95 wt%；SU-102 水合物 Zr 10.25 wt%、ellagate 67.24 wt%（EA 质量分数约 1.73×）；但 SU-101 已有 5 mg/kg 口服 DSS 摘要级 M2 且 pH 2–14 更稳；SU-102 无 IBD 数据。**SU-102 的独立价值未证。**
6. **大分子剂量：** Cui 200 nmol/鼠 ≈2.7–3.5 mg siRNA/鼠（135–175 mg/kg；成人 HED 约 766–993 mg/day），按 2 nmol/mg 投料需 100 mg MOF/鼠（5 g/kg；Zr 1.56–1.64 g/kg；成人 HED 8.85–9.33 g Zr/day 情景），与常规灌胃不闭合；6 nmol 安全剂量仅 1/33。Wu 0.5 mg siRNA/kg（成人 2.84 mg/day）但 LC NR；Chen 10 mg/kg mAb（成人 56.76 mg/day），Mn 投料上界 62.2 mg/day（IOM UL 11 mg/day 的 566%；EFSA 安全摄入 8 mg/day 的 778%）；Gao 5 nmol/鼠 ≈3.38–4.38 mg/kg（成人 19.2–24.8 mg siRNA/day）但 LC/Zn NR。
7. **质量平衡：** 四篇均未报告 LC；EE 仅 Wu 68.84%（ZTGC）/GSH LE 37.45%、Gao 84.2/79.3%、Chen 94.64%，Cui 仅图无数值；全部缺总质量回收、完整载荷回收、降解产物、未回收分数。**EE 不是回收率；缺失流股全部 NR。**

完整数据见 [Phase39_剂量与金属暴露边界.csv](Phase39_剂量与金属暴露边界.csv)、[Phase39_大分子质量平衡审计.csv](Phase39_大分子质量平衡审计.csv)、[Phase39_大分子递送归因矩阵.csv](Phase39_大分子递送归因矩阵.csv)。计算输入/公式见 [phase39_deep_audit.py](../07_科研代码/scripts/phase39_deep_audit.py) 与 `.tmp/runs/2027-01-01/phase39/outputs_final/phase39_calculations.json`。

---

## 4. 逐主线理由与边界

### 4.1 为什么 A 从 `CONDITIONAL_GO` 降为 `HOLD_UNVERIFIED`？

- **支持点：** 真实 3D MOF；已发表结构可追溯；CCDC 记录存在（但无本地 CIF）；化学计量/电荷成立；pH 3–12/PBS 稳定；2025 证实 Na/K 近完全交换；12 Å 阴离子通道可吸附阳离子 EOC；ellagate 质量分数高、Zr 质量分数相对低；SU-101 口服先例提供类概念验证。
- **反证/缺口：** pH 1.2–1.5 NR；pH 0 明确解体；水热 BET 下降证明 PXRD 不足；Zr 浸出零数据且无口服限值；DMA residual/NDMA 未测；EA 释放/活性零数据；M1 可能促 ROS；M3 不适用于 EA；SU-101 已占“ellagate MOF 口服结肠炎”先例；SU-102 无任何 IBD 细胞/动物数据。
- **为什么不是 `NO_GO`：** 结构真实、阳离子交换功能真实、pH 2 PXRD 有一定支持；存在一个窄而可检验的独立假设（阴离子框架阳离子药物共递送），不应在未测前宣称绝对不可能。
- **为什么不是 `CONDITIONAL_GO`：** 其核心“EA 口服递送/框架生物活性增益”几乎每个必要前提都未过或零数据；继续作为并行材料主线会重复 Phase 38 的推测，且非湿实验无法补齐关键湿实验门。**HOLD** 更诚实：不推进为口服候选，仅保留结构/离子交换储备，列明 reopen 条件。

### 4.2 为什么 E 仅为 `CONDITIONAL_GO` 归因程序？

- **支持点：** 四篇真实口服 IBD 研究；siRNA/抗体是临床未满足需求最高的载荷；Wu/Chen 有 M3 靶点证据；Cui 有唯一 XRD/BET 结构验证；四篇共享同一方法学缺口（LC/质量平衡/对照/金属浸出），可建立统一审计框架并复用项目 `quality_balance` 契约；非湿实验可推进。
- **反证/缺口：** MOF 必要性全部未证；保护/靶向主要来自壳/EV/Mn；质量平衡全部不闭合；Zr/Zn/Ca NR；Mn 投料上界超 UL；Cui 剂量/投料矛盾；临床已有非 MOF 口服 siRNA/抗体平台（LNP+微球、外泌体、肠溶片、SOR102）竞争。
- **为什么不是材料 `GO`：** 没有任何一篇达到“MOF 独立增益 + 完整质量平衡 + 金属安全 + 靶点因果”四合一；不能推荐某个 MOF 载体进入转化。
- **为什么不是 `HOLD_UNVERIFIED` 整体：** 其核心问题（载体必要性）是可证伪且可用统一归因/质量平衡/金属边界方法学继续推进的；保留为一条收窄的方法学主线比保留两条材料线更有产出。**但必须写明：它不是“MOF 载体推荐”，只是归因研究程序。**

### 4.3 为什么收敛为一条，而不是继续并行？

- A 的关键缺口都是**新实验数据**（pH 1.2 SGF、Zr ICP-MS、DMA/NDMA、EA 释放、细胞/动物归因）或未公开 CIF；本项目不提供湿实验数据，继续并行只会反复重述“NR”。
- E 至少已有四篇原始研究可做二次审计、对照矩阵、质量平衡模板、金属剂量边界和临床对照，可在非湿实验范围内推进并产出可执行的判别标准。
- 两者共用同一前置教训：**不要把材料存在/复合体系有效当成载体必要性，不要把文献表型当成本项目证据。** 收敛到 E 后，A 的“阳离子交换”只作为未来若重新开启时的窄储备，不占用并行主线资源。
- 不输出跨架构 TOP1；E 内部优先 UiO-66-NH₂@siRNA/EV 作为归因方法学试点，但这不是材料疗效排名，且其自身有剂量/对照/Zr 缺口。

---

## 5. 停止/降级/重开条件

| 主线 | 当前状态 | 立即停止/降级条件 | 重新开启条件（A） / 继续条件（E） |
|---|---|---|---|
| A SU-102 | `HOLD_UNVERIFIED` | 当前不推进为口服候选；不写“耐胃酸/安全/口服有效/抗氧化保留”；不把 SU-101/游离 EA 数据算作 SU-102；不把 M3 阳离子交换写成 EA 递送 | 官方 CIF 可核；pH 1.2–1.5 SGF 直接数据；Zr 浸出/吸收/组织分布；残余 DMA 低 LOD + 模拟胃液 NDMA；结肠 EA 释放/活性；与 SU-101/游离 EA/物理混合头对头；或证明阳离子 IBD 药物共递送独特增益 |
| E 大分子 | `CONDITIONAL_GO`（仅归因程序） | 若下一轮仍无任何体系能补齐七类对照 + 质量平衡 + 金属暴露，则降为 `HOLD_UNVERIFIED` 方法学档案；Mn-ZIF/mAb 当前形式 `NO_GO`；不再增加“高载药/释放”叙事 | 至少一个体系具备：明确表面/包埋定位 + 完整 LC/质量平衡 + 壳-only/物理混合/非靶向对照 + Zn/Mn/Zr 浸出/组织数据 + 与同载荷非 MOF 对照的局部暴露/疗效增益；优先 UiO-66-NH₂@siRNA/EV 先修剂量/对照/Zr |
| 其他方向 B/C/D/F | 继承 Phase 38 | 本阶段无直接新增证据，不改 Phase 38 对 B/C/D/F 结论 | 有新原始证据时另行审计 |

---

## 6. 结论

Phase 39 把 Phase 38 的两个 `CONDITIONAL_GO` 推进到了更严格的边界：

- **A（SU-102）不是“已证明口服可行”，甚至连 pH 1.2 胃酸稳定性、Zr 浸出、DMA-free、EA 释放/活性都还没有直接证据；其唯一被证实的强项是阴离子框架/阳离子交换材料功能，不足以支撑 EA 口服 IBD 候选。→ `HOLD_UNVERIFIED`，退出并行材料主线。**
- **E（MOF 口服大分子）有真实口服 IBD 研究，但四篇都没有证明 MOF 必要性；MOF 的孔内载药不成立，保护/靶向多由 EV/CaCO₃/alginate/HA-PEG/ES100/Mn 贡献，质量平衡与金属安全全面缺失。→ 仅保留为 `CONDITIONAL_GO` 的归因/质量平衡/金属安全研究程序，优先 UiO-66-NH₂@siRNA/EV，Mn-ZIF/mAb 当前 `NO_GO`。**
- **两条主线不再并行：收敛到 E 的载体必要性归因问题；A 作为 `HOLD_UNVERIFIED` 结构/离子交换储备，明确重开条件。**

**最终不是“选出一个更漂亮的 MOF”，而是承认当前证据只能支持一个方法学问题：如何证明 MOF 在口服大分子递送中不是可有可无的壳或金属添加剂。**
