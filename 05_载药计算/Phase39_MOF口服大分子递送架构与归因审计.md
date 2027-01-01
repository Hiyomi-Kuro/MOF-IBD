# Phase 39｜MOF 口服大分子递送架构与归因审计

**主线：** E. MOF 口服大分子递送（siRNA / 抗 TNF-α 抗体）
**日期：** 2027-01-01
**结论状态：** **`CONDITIONAL_GO`（仅作为“载体必要性/质量平衡/金属安全”的归因研究程序，不是材料推荐）**；核心命题“MOF 具有不可替代优势”当前 **未证明**。
**边界：** 非湿实验证据审计；本项目湿实验数据 0 条。文献数值不是本项目实测；隐藏缺失值一律 NR。

**配套：** [Phase 39 研究问题与执行路线](../00_项目管理/Phase39_研究问题与执行路线.md)、[大分子递送归因矩阵](../09_候选材料筛选/Phase39_大分子递送归因矩阵.csv)、[大分子质量平衡审计](../09_候选材料筛选/Phase39_大分子质量平衡审计.csv)、[剂量与金属暴露边界](../09_候选材料筛选/Phase39_剂量与金属暴露边界.csv)、[核心文献增量证据登记表](../01_科研文献/Phase39_核心文献增量证据登记表.csv)、[两条主线决策](../09_候选材料筛选/Phase39_两条主线比较与GO_NO_GO决策.md)、[计算脚本](../07_科研代码/scripts/phase39_deep_audit.py)。

---

## 1. 结论摘要（先给答案）

1. **四篇代表体系都有真实的口服 IBD 药效/靶点或递送证据，但 MOF 的实际角色主要是“表面吸附/原位包埋/酸敏骨架”，不是孔道包载。** siRNA（~2 nm 宽）和抗体（~10–15 nm，150 kDa）远大于 UiO-66 窗口（~6 Å）、ZIF-8 窗口（3.4 Å）和 Mn-ZIF 未证孔道；因此任何“孔内载药”表述都不成立。实际结构分别是：UiO-66-NH₂ 表面静电吸附 + EV 包覆；ZIF-8 原位包埋/occlusion + CaCO₃ 矿化壳；Mn/2-MIM 原位 biomineralization 样包埋 + HA-PEG/ES100 双层；ZIF-8 原位包埋 + 毫米级 alginate/Ca 水凝胶珠。
2. **四篇中只有 Cui 2025 提供了 XRD 与 BET 佐证 UiO-66 型结晶多孔框架。** Wu 2023、Chen 2026、Gao 2022 均未提供 PXRD/BET/TGA 来证明其“ZIF-8/Mn-ZIF”结晶身份；G1/G2 只能标 `PARTIAL/UNVERIFIED`。这直接降低其“MOF 载体必要性”论证强度。
3. **MOF 必要性在四篇中均未被证明。** 保护/递送/疗效的主要贡献常来自外壳或共载组分：Cui 的 EV 单独即可降低 TNF-α >45%，且缺 siNC/EV@siRNA/物理混合；Wu 的 CaCO₃ 壳和 GSH 是主要保护/抗氧化组分，缺空载 MOF/CaCO₃-only/物理混合与 LC；Chen 的 ES100 外层把 FaSSGF 2 h mAb 释放从 39.95% 降到 3.87%，HA-PEG 提供黏附/穿透，Mn 提供抗氧化，缺 polymer-only/物理混合/Mn-free 核心；Gao 的 alginate 壳使 52.3% siRNA 在 SGF/SIF 后仍完整，而裸 MOF-siRNA 84.12% 已释放，缺 SA-only/游离 siRNA/空载 MOF。
4. **质量平衡全部不完整。** 四篇均未报告完整“投料—上清—洗液—固体—释放—降解—不可回收”闭环；四篇均未报告 LC（载药量），Wu 报告 siRNA EE 68.84%（ZTGC）与 GSH LE 37.45%，Gao 报告 EE 84.2%/79.3%，Chen 报告 mAb EE 94.64%，Cui 只有 EE 图无数值。**EE 不是质量回收率；缺失流股全部 NR，不能当 0。**
5. **金属安全是未解决的硬风险。** Cui 的 Zr 浸出 NR，且按论文合成投料 1 mg MOF/2 nmol siRNA 推算，200 nmol/mouse 剂量需要约 100 mg MOF/鼠（5 g/kg），对应 Zr 约 1.56–1.64 g/kg；这个剂量/投料关系无法用常规灌胃体积解释，提示剂量单位或体内配方未报告，必须先澄清。Wu/Gao 的 Zn、Ca 浸出 NR；Chen 的合成投料 Mn:mAb = 1.097 w/w，若 10 mg/kg mAb 时 Mn 全部保留，成人 HED 可达 62.2 mg Mn/day（IOM UL 11 mg/day 的 566%、EFSA 安全摄入 8 mg/day 的 778%）；Mn EE 数值在正文/SI 未报告，实际可能更低，但连 20% 保留都超过 UL，且无 Mn 组织分布/排泄。
6. **靶点 M3 ≠ 载体必要性。** Wu 有 siNC + TNF-α 敲低（M3，但存在数据表述不一致）；Chen 有竞争 ELISA + TNF-α 中和 + 口服 vs i.v.（M3）；Cui 全文/SI **没有 siNC**，Phase 38 的“siRNA vs siNC”记录错误，应降为 M2；Gao 有 siNC 但缺游离 siRNA/空载 MOF/SA-only，且靶点验证弱（M2）。即便 TNF-α 被敲低/中和，也不能证明 MOF 优于游离药+壳/其他载体。
7. **临床转化：MOF 当前没有解决现有递送技术无法解决的问题。** 口服 siRNA 已有 LNP+肠溶微球、乳源外泌体等非 MOF 前临床体系；口服抗 TNF 抗体已有 ColoPulse 肠溶片、糖玻璃片、纳米/微米载体，以及临床阶段的 gut-restricted 口服 SOR102；口服小分子 UPA 已是临床标准。MOF 的潜在价值（高比表面浓缩载荷、酸敏释放、金属/配体抗氧化或黏膜作用）尚未在头对头比较中超过这些体系，反而增加 Zr/Zn/Mn 暴露与规模化/监管复杂性。
8. **四类架构中最强研究价值：UiO-66-NH₂@siRNA/EV。** 理由：四者中唯一有 XRD/BET 验证的结晶多孔框架；siRNA 表面吸附与 pH 3 释放机制较清楚；EV 提供明确靶向/抗炎功能；组分拆分（空载 MOF、游离 siRNA、EV、EV@MOF、MOF@siRNA、全系统）相对最完整，最适合做非湿实验归因框架。但必须先修正 200 nmol 剂量/LC 不一致、补 siNC 与 EV@siRNA/物理混合对照、测 Zr 浸出。**次选 ZIF-8/siTNF/GSH@CaCO₃**（对照最丰富，但无 XRD/BET、Zn/Ca 未测、数据不一致）；**Mn-ZIF/mAb 临床需求最高但 Mn 安全边界当前不合格**；**Alginate@ZIF-8 最低**（壳主导，MOF 特异性最弱）。

**一句话：** 这四篇论文证明了“MOF 相关复合体系可以在小鼠口服后产生药效/靶点变化”，但**没有证明“MOF 本身不可替代”**；Phase 39 将 E 从“MOF 载药材料线”收窄为“口服大分子载体必要性/质量平衡/金属安全的归因研究程序”，当前唯一可继续的是 E 的方法学归因，不是再推荐一个 MOF 载体。

---

## 2. E1 四类代表体系逐篇复核

### 2.1 Cui 2025：UiO-66-NH₂@TNF-α siRNA + *L. acidophilus* EV

**文献：** Cui et al., *Journal of Nanobiotechnology* 2025, 23:301，DOI `10.1186/s12951-025-03376-0`，PMID 40247297，PMCID PMC12007195。更正 `10.1186/s12951-025-03413-y`（23:341）仅更正通讯作者署名，未改数据/方法/图。

| 项目 | 原文/SI 证据 | 审计判断 |
|---|---|---|
| 合成/组成 | UiO-66-NH₂：ZrCl₄ 120 mg + NH₂-BDC 110 mg + **terephthalic acid 1.9 g** 于 10 mL DMF，120 °C 24 h；**两种配体投料**：NH₂-BDC 约 5.04 mol%（0.607 mmol/(0.607+11.44 mmol)），总 linker/Zr 摩尔比约 23.4 | 产物称 UiO-66-NH₂，但 NH₂-BDC 仅占两种 linker 的 ~5 mol%；氨基含量/实际混合 linker 比例未独立定量（元素/³H?/NMR 未给），**组成身份部分未证** |
| 结构/孔隙 | XRD 有 UiO-66 型峰；BET 1036.15→916.36 m²/g，孔容 0.65→0.50 cm³/g（siRNA 加载后下降）；DLS 117.94→131.98 nm；zeta +27.15→+20.55 mV；EV 后 175.51 nm、−22.35 mV | 结晶多孔 UiO-66 型骨架有 XRD/BET 支持；BET 下降可由表面吸附/孔口堵塞引起，**不能证明 siRNA 进入孔内**（且孔径 ~6 Å 不可能容纳 ~20 Å siRNA） |
| siRNA 载荷与制备 | 1 mg UiO-66-NH₂ + 500 nM siRNA 于 4 mL DEPC 水（=2 nmol siRNA）室温搅拌 24 h，洗 3 次；若 siRNA MW 13.5–17.5 kDa，则投料 0.027–0.035 mg，即 **2.7–3.5 wt% 投料上限**；EE 仅图 1G（50–200 nM FAM-siRNA），无数值；LC NR | 表面静电/多价吸附；高比表面不等于高载药；**LC 缺失，体内配方浓度未给**；体外转染用 FAM-siRNA 0.5 nmol/孔（细胞），与体内 200 nmol/鼠剂量关系未说明 |
| EV 包覆 | 1 mg/mL UiO-66-NH₂@siRNA + 0.5 mg/mL *L. acidophilus* EV（BCA 蛋白）混合、超声 30 min、800/400/200/100 nm 膜挤出；SDS-PAGE 显示 EV 蛋白组成 | EV 为表面生物膜包覆，非 MOF 孔内；EV 异质性/批次/蛋白定量需控制 |
| 胃肠保护/释放 | pH 3.0 >90% siRNA 释放/24 h；pH 5 中等；pH 7.4 少量（无具体数值）；血清/RNase：EV@UiO-66 保护较强（凝胶），裸 UiO-66@siRNA 血清 1 天 zeta 下降、3 天粒径到 1 µm；体内 Cy5.5 荧光显示 EV 包覆在结肠富集，其他器官弱 | 酸敏释放（pH 3 更接近溶酶体/胃酸；论文把它当溶酶体解释，但胃内 pH 1.2–1.6 更酸）；**EV 是血清稳定与结肠靶向的主要来源**；无 SGF/SIF 完整质量平衡；无 Zr 浸出 |
| 体外归因 | 7 组：健康、free siRNA、空载 UiO-66、EV、EV@UiO-66、UiO-66@siRNA、EV@UiO-66@siRNA；LPS 巨噬细胞：free siRNA/空载 UiO-66 无抑制；EV 与 EV@UiO-66（无 siRNA）降 TNF-α >45%；UiO-66@siRNA 降 57%；全系统降 78%；HT-29 类似；EV 还降 IL-6/IL-1β、升 IL-10 | 清晰显示 **EV 本身是强抗炎组分**；全系统效果部分来自 EV；无 siNC（非靶向 siRNA）、无 EV@siRNA（无 MOF）、无物理混合 |
| 体内 | DSS 小鼠 7 天造模，随后 5 天口服 **200 nmol siRNA/鼠/天**；每组 5 只；全系统改善体重/DAI/结肠长度/TNF-α mRNA/蛋白；EV、EV@UiO-66、UiO-66@siRNA 均有部分效果；全系统最佳；16S/代谢物变化 | 剂量极大（见 §5）：200 nmol ≈2.7–3.5 mg siRNA/鼠，约 135–175 mg/kg；是制备投料（2 nmol/mg MOF）的 100 倍；**未见体内配方浓度/LC，无法重建载体剂量**；无 siNC 对照，序列特异性未证 |
| 安全 | 单次口服 6 nmol siRNA/鼠，24 h 后心/肝/脾/肺/肾 H&E/TUNEL、AST/ALT 无差异；体外 MTT 无影响；分布荧光其他器官弱 | 安全剂量是疗效剂量的 **1/33**；注射/口服后 Zr 浸出、Zr 组织蓄积、长期毒性均未测；荧光信号≠Zr 定量；EV 免疫原性/批次未评 |
| 结论上限 | M2（TNF-α 降低与 siRNA 相关，但无 siNC 序列特异性/救援）；MOF 必要性 NOT_PROVEN | 结构表征最好、但归因被 EV 主导；剂量/载药矛盾必须修正 |

### 2.2 Wu 2023：ZIF-8/siTNF-α/GSH@CaCO₃（ZTGC）

**文献：** Wu et al., *Chemical Engineering Journal* 2023, 468, 143655，DOI `10.1016/j.cej.2023.143655`；SI `mmc1.docx` Table S1/S2。

| 项目 | 原文/SI 证据 | 审计判断 |
|---|---|---|
| 合成/组成 | ZIF-8：2-MIM 3.15 mmol 0.9 mL 水 + zinc nitrate hexahydrate 0.045 mmol 0.1 mL 水，室温 10+10 min；siTNF-α/GSH 在 ZIF-8 生成时加入（“various proportions”，最终比例/投料 NR）；CaCO₃ 矿化：CaCl₂ 800 µL 30 mM + Na₂CO₃ 80 µL 2.92 M，环己烷/Triton X-100/1-hexanol 乳液过夜 | ZIF-8 + CaCO₃ 复合；**无 XRD/BET/TGA/SEM 晶相/孔道数据**；ZIF-8 结晶身份为合成推断；siRNA/GSH 最终投料量未给 |
| siRNA/GSH 载量 | siRNA EE：ZIF-8/siTNF-α 80.29±8.33%；ZIF-8/siTNF-α@CaCO₃ 74.59±3.29%；ZIF-8/siNC@CaCO₃ 74.84±1.35%；ZTGC **68.84±2.36%**。GSH LE（ZTGC）**37.45±5.48%**。LC NR | 只有 EE/LE 百分比，无 LC、无投料量、无固体提取/质量平衡；EE 下降说明 CaCO₃ 矿化/共载损失；不能换算剂量-载体质量 |
| 胃肠稳定性/释放 | pH 1.5 2 h（SGF）→ pH 6.8 4 h（SIF）DLS/SEM：CaCO₃ 壳约 255→190→175 nm，壳几乎完全脱落；PBS+10% FBS 24 h 尺寸略变；体外细胞显示 pH 处理后的 ZIF-8 活性显著下降，CaCO₃ 保护后恢复；文字称“pH 响应持续释放”，但**正文/SI 无数值释放曲线/释放百分比** | CaCO₃ 壳是胃酸保护的主要组分；ZIF-8 本身酸不稳定/解体；无 Zn/Ca 释放定量、无 siRNA 完整性质量平衡 |
| 体外靶点/组分 | 分组：PBS、ZIF-8/siTNF-α、ZIF-8/siTNF-α 酸处理、ZIF-8/siTNF-α@CaCO₃、酸处理 ZIF-8/siTNF-α@CaCO₃、free siTNF-α；siTNF-α 500 nM 24 h；TNF-α mRNA/ELISA；还有 ZIF-8/GSH@CaCO₃ 测 ROS | 有 siNC（体内）和 GSH 对照，是四篇中对照最丰富的；但无空载 ZIF-8、无 CaCO₃-only、无物理混合；正文对 mRNA“G4 抑制 ~21% 优于 G2 ~30%、free siRNA ~92%”表述自相矛盾（数值/方向不一致），需核对原始数据 |
| 体内 | DSS 3% 5 天 + CCl₄ 肝损伤；口服 **500 µg siRNA/kg + 618 µg GSH/kg**，7 天；分组：健康、PBS、ZIF-8/siTNF-α、ZIF-8/siTNF-α@CaCO₃、ZIF-8/siNC@CaCO₃、ZIF-8/GSH@CaCO₃、ZTGC；ZTGC 改善体重/DAI/结肠长度/脾重/MPO/TNF-α/IL-6/肝 AST/ALT；RhoB 荧光结肠/肝 | 有 siNC 与 GSH 组分对照，支持 TNF-α 序列相关（M3）与 GSH 抗氧化贡献；但**没有游离 siRNA 体内组、没有空载 ZIF-8/CaCO₃-only/物理混合**；肝损伤共模型混淆 IBD 疗效；Zn/Ca 组织分布/浸出 NR |
| 安全 | RAW264.7 细胞 ZIF-8 与 ZIF-8@CaCO₃ 1 mg/mL 48 h 存活 >90%；体内 H&E 主要器官（图 7）未见明显异常（摘要/图）；无 Zn/Ca 血/组织/尿/粪定量 | 只说明细胞/组织形态；Zn 释放/蓄积、Ca 负荷、长期口服安全未测；Zn 剂量无法计算（LC NR） |
| 结论上限 | M3（siNC + TNF-α 敲低）；MOF 必要性 NOT_PROVEN；CaCO₃ 壳与 GSH 为主要保护/抗氧化组分 | 最佳对照结构但结构身份/质量平衡/金属安全仍缺 |

### 2.3 Chen 2026：Mn-ZIF/anti-TNF-α mAb + HA-PEG + Eudragit S100

**文献：** Chen et al., *Journal of Controlled Release* 2026, 389, 114411，DOI `10.1016/j.jconrel.2025.114411`，PMID 41242667；SI `mmc1.docx`；2025 CRS 幻灯片仅补充 EE。

| 项目 | 原文/SI 证据 | 审计判断 |
|---|---|---|
| 合成/组成 | 500 µL mAb 1 mg/mL + 250 µL 2-MIM 13 mg/mL 孵育 10 min；加 250 µL MnCl₂·4H₂O 7.9 mg/mL + 50 µL H₂O₂ 3.7 mg/mL，搅拌；离心 7000 g；**无 PXRD/BET/TGA/FTIR**；XPS 显示 Mn⁴⁺ 为主，兼有 Mn²⁺/Mn³⁺/金属 Mn 拟合；TEM 均一 | “Mn-ZIF”MOF 身份**未证实**（无晶相/孔道表征）；更稳妥分类是 Mn-2-MIM 配位纳米复合物/无定形颗粒，**G1/G2 未过**；Mn 价态为 XPS 拟合，非体相定量 |
| mAb 载量/EE | mAb EE **94.64±1.38%**（Bradford 上清）；LC NR（产率未给）；mAb-MOF 171.5 nm，zeta +2.06 mV；HA-PEG 涂层后 194.12 nm、−15.15 mV，HA 10.71±1.32%、PEG 2.48±0.38%；ES100 外层 1:2 w/w（mAb-MHP:ES100），mAb-MHPE 243.4±13.8 nm、−22.79 mV；CRS 幻灯片称 mAb-MHPE EE 99.69±0.11%、mAb-MHP 96.97±2.38%（非同行评审） | EE 只说明 mAb 大部分从 0.5 mg 投料进入固体，未必全部在 MOF 内部；**LC/定位/产率缺失**；抗体 ~150 kDa 不可能进入 ZIF 孔，实际是原位共沉淀/包埋或表面结合；ES100/HA-PEG 是明确的外层功能组分 |
| 胃肠保护/释放 | FaSSGF（Table S1 pH 1.6；正文讨论一处写 pH 1.2）2 h：mAb-MHP 释放 39.95±6.07% → mAb-MHPE 3.87±2.29%；FaSSIF pH 6.5 4 h 较慢；FaSSCF pH 7.8 10 h 快速；Mn 释放曲线 Fig. S10/S17 有但无数值表；mAb-MHPE 在 FaSSGF 聚集到 3.56 µm，转 FaSSIF 后恢复 242 nm，FaSSCF 溶解 | **胃保护主要来自 ES100 外层**；HA-PEG 提供黏附/黏液穿透/CD44 靶向；MOF 核本身在 FaSSGF 释放较高；无胃蛋白酶/胆汁完整释放质量平衡；无 mAb 降解产物定量 |
| 体外靶点 | 竞争 ELISA：mAb-MOF 抑制曲线与游离 mAb 一致（TNF 结合保留）；J774A.1：mAb-MOF 降 LPS 诱导 TNF-α（1–500 µg/mL mAb）；Mn 0.8–400 µg/mL 降 H₂O₂ 诱导 ROS；mAb-MHP 在 100 µg/mL mAb + 80 µg/mL Mn 下降 TNF-α 57%、ROS 44%；降 IL-6/MCP-1/MIP-1α | 抗体活性保留、TNF 中和 + Mn 抗氧化双机制；但 Mn 与 mAb 贡献未完全拆开；无 Mn-free 核心对照 |
| 体内 | 急性 DSS：3% DSS 5 天，Day1–6 口服 10 mg/kg mAb；9 组（健康、DSS、i.v. mAb、口服 free mAb、空载 MOF、mAb-MOF、mAb-MHA、mAb-MPEG、mAb-MHP）；mAb-MHPE 另与 MHP 比；TNBS 2 天；慢性 DSS 3 周期、Day4–11 第二/三周期给药 10 mg/kg；mAb-MHPE 降结肠 ROS/MPO/多细胞因子，慢性模型降 TNF-α 58%，血浆 IL-1β/IFN-γ 下降 | 多模型、口服 vs i.v.、空载 MOF、涂层系列、竞争 ELISA，是四篇中体内药理最强的；**但无 polymer-only（HA-PEG/ES100 单独）、无物理混合、无 Mn-free 核心、无 mAb 组织分布/PK**；外层包衣与 HA-PEG 是主要递送决定因素 |
| 安全 | 细胞活力 >80% 至 2500 µg/mL mAb（6 h）；组织 H&E/血常规等（正文未系统给全部）；Mn 释放仅在 GI 液体曲线，无血/组织/尿/粪 Mn 定量；无长期给药毒性 | **Mn 暴露是最大风险**：合成投料 Mn:mAb=1.0966 w/w，10 mg/kg mAb 时 Mn 投料上限 10.97 mg/kg → 成人 62.2 mg/day；Mn EE 数值正文/SI 未报；即使 20% 保留 > IOM 11 mg/day；长期脑/肝蓄积未知 |
| 结论上限 | M3（TNF 中和/竞争 ELISA + 体内表型）；MOF 必要性 NOT_PROVEN；Mn 安全不合格（当前形式） | 临床需求最高，但材料身份/Mn 安全/质量平衡三重缺口 |

### 2.4 Gao 2022：SA@ZIF-8-siTNF-α（alginate/Ca 水凝胶珠）

**文献：** Gao et al., *Journal of Nanobiotechnology* 2022, **20:404**（Phase 38 登记误写 384），DOI `10.1186/s12951-022-01603-6`，PMID 36064365，PMCID PMC9446571。

| 项目 | 原文/SI 证据 | 审计判断 |
|---|---|---|
| 合成/组成 | ZIF-8：10 mg zinc nitrate hexahydrate + 200 mg 2-MIM（4 mL 水）45 °C 30 min；siRNA 在 ZIF-8 生成时加入，**加入量 NR**；100 mg MOF 分散于 5 mL 5% sodium alginate，滴入饱和 CaCl₂ 成毫米珠（直径 1.57 mm）；RhoB-BSA 模型标记 | “MOF-siRNA”为原位包埋/occlusion（siRNA 不能进 3.4 Å 窗口）；alginate/Ca 珠为毫米级外壳；无 XRD/BET/TGA/FTIR；ZIF-8 身份为合成推断 |
| 载量/EE | EE 84.2%（MOF-siRNA）、79.3%（SA@MOF-siRNA）；LC NR；siRNA 投料量 NR | 无法计算载体质量/Zn 剂量；EE 不是质量回收 |
| 胃肠稳定性/释放 | 珠质量：pH 1.5 2 h 100→54.71%；pH 6.8 4 h→30.2%；pH 7.4 18 h→11.3%；SGF/SIF 后 **52.3% siRNA 在 SA@MOF 中保持完整**；裸 MOF-siRNA **84.12% siRNA 释放**；pH 1.2–7.4 透析释放曲线有图无数值；无完整 vs 降解定量 | **alginate 壳提供主要保护**；裸 ZIF-8-siRNA 在酸中快速释放；壳本身大量降解；52.3% 是“剩余完整”而 84.12% 是“裸 MOF 释放”，指标不完全对称，需同方法对照 |
| 体外/体内 | 体外 RAW264.7 摄取、TNF-α 抑制；体内 DSS 5 天，5 组（正常、DSS、SA@MOF-siNC、MOF-siTNF-α、SA@MOF-siTNF-α），**5 nmol siRNA/鼠/天**；SA@MOF-siTNF-α 改善体重/DAI/结肠长度/MPO/TNF-α；血清 TNF-α 也降；RhoB 结肠荧光/穿透 SA@MOF>MOF；血清 RhoB SA@MOF>MOF | 无游离 siRNA、无空载 MOF、无 SA-only、无物理混合；siNC 只证明序列相关，靶点验证弱（M2）；毫米珠口服后在胃/小肠崩解，只有 11.3% 到 pH 7.4；血清 RhoB 更高提示系统暴露（染料非药物/金属） |
| 安全 | 细胞毒性/组织？文中未系统给；无 Zn 浸出、无血/组织 Zn、无长期毒性；无 XRD/BET | Zn 风险未评估；alginate/钙负担未评；RhoB 血清信号说明载体成分可能进入循环，需金属 PK |
| 结论上限 | M2（siNC 对照支持序列特异性弱）；MOF 必要性 NOT_PROVEN；外壳主导 | 四者中 MOF 特异性最弱 |

### 2.5 四篇横向对照

| 维度 | Cui 2025 | Wu 2023 | Chen 2026 | Gao 2022 |
|---|---|---|---|---|
| 载荷 | TNF-α siRNA | TNF-α siRNA + GSH | anti-TNF-α mAb | TNF-α siRNA |
| 壳/外层 | EV | CaCO₃ | HA-PEG + ES100 | alginate/Ca 水凝胶 |
| MOF 结构证据 | **XRD + BET**（UiO-66 型） | 无 XRD/BET | 无 XRD/BET | 无 XRD/BET |
| LC | NR（EE 图无数值） | NR | NR | NR |
| EE/LE | EE 图无数值 | EE 68.84%（ZTGC）；GSH LE 37.45% | mAb EE 94.64% | EE 84.2/79.3% |
| 靶点因果 | M2（无 siNC） | M3（siNC；数据文字不一致） | M3（竞争 ELISA/中和；无 Mn-free） | M2（siNC 弱） |
| 剂量 | 200 nmol/鼠/天 ×5 d（≈135–175 mg/kg） | 0.5 mg siRNA/kg + 0.618 mg GSH/kg ×7 d | 10 mg mAb/kg ×6 d /2 d /慢性 | 5 nmol/鼠/天（≈3.38–4.38 mg/kg） |
| 金属浸出/分布 | Zr NR | Zn/Ca NR | Mn 释放曲线，无组织/尿/粪 | Zn NR |
| 对照缺口 | siNC、EV@siRNA、物理混合 | 空载 MOF、CaCO₃-only、物理混合 | polymer-only、物理混合、Mn-free 核心 | free siRNA、空载 MOF、SA-only |
| 最强贡献 | EV 靶向/抗炎 + MOF 酸敏 siRNA 载体 | CaCO₃ 壳 + GSH + siRNA | ES100 胃保护 + HA-PEG 靶向 + mAb 中和 + Mn 抗氧化 | alginate 壳保护 |

---

## 3. E2 大分子与 MOF 孔径不匹配及实际位置分类

### 3.1 尺寸与孔窗

| 载荷/材料 | 尺寸或孔窗 | 能否孔内包载 | 依据 |
|---|---|---|---|
| siRNA（21–27 nt dsRNA） | 直径约 2 nm（~20 Å），长度数 nm | 否（对 UiO-66 ~6 Å、ZIF-8 3.4 Å、Mn-ZIF 未证） | 几何常识 + Phase 38 E2 表；本文按固定主轴/水合尺寸近似 |
| 抗 TNF-α 抗体（IgG，150 kDa） | ~10–15 nm（100–150 Å） | 否 | 同上 |
| UiO-66/UiO-66-NH₂ | 窗口约 6 Å；BET 1036 m²/g，孔容 0.65 cm³/g | 否 | Cui 2025 BET；UiO-66 结构常识/Phase 38 |
| ZIF-8 | 窗口 3.4 Å；BET 未在 Wu/Gao 测 | 否 | 标准 ZIF-8 窗口；Wu/Gao 无 PXRD/BET |
| Mn-ZIF | 无 PXRD/BET/孔窗 | 未知；即使有孔也不能容抗体 | Chen 2026 未表征 |
| SU-102（对照） | 12 Å 1D 通道 | 也不能容 siRNA/抗体 | Nature Water 2023 |
| γ-CD-MOF 等 | 4–8 Å 窗口/17 Å 腔 | 不能容 siRNA/抗体 | Phase 38 E2 |

### 3.2 实际位置分类表

| 研究 | 体系 | 实际递送结构/位置 | 证据 | 不能声称 |
|---|---|---|---|---|
| Cui 2025 | UiO-66-NH₂@siRNA/EV | **表面静电/多价吸附** siRNA 于外表面/缺陷，**EV 膜包覆**；非孔内 | siRNA 尺寸 > 窗口；BET 下降/孔容下降可解释为表面吸附/孔口堵塞；zeta 变化；EDS P 定位；无孔内定位（ssNMR/SCXRD/冷冻电镜断层） | 不能写“siRNA 装入 UiO-66 孔道”；BET 下降≠孔内载药 |
| Wu 2023 | ZIF-8/siTNF/GSH@CaCO₃ | **原位包埋/occlusion**：在 ZIF-8 生成时加入 siRNA/GSH，被生长中的框架/矿化物包裹；**CaCO₃ 矿化壳**在外 | 合成顺序；酸处理后活性/结构变化；SEM/DLS；无孔内定位 | 不能写“孔道包载”；无 XRD/BET 甚至不能确认 ZIF-8 结晶 |
| Chen 2026 | Mn-ZIF/mAb + HA-PEG + ES100 | **原位 biomineralization 样包埋/表面结合**：mAb 先与 2-MIM 混合，再加 Mn/H₂O₂ 共沉淀；**HA-PEG 内层、ES100 外层** | 合成顺序；EE；竞争 ELISA 活性保留；无 LC/空间定位 | 不能写“mAb 进入 MOF 孔”；“Mn-ZIF”结晶身份未证 |
| Gao 2022 | SA@ZIF-8-siRNA | **原位包埋/occlusion**于 ZIF-8，再包入**毫米级 alginate/Ca 水凝胶珠** | 合成顺序；珠径 1.57 mm；SGF/SIF 质量损失；裸 MOF 释放 84.12% | 不能写“孔内载药”或“MOF 控释”；保护主要来自 alginate 珠 |

**结论：** 四篇都**没有**证明大分子进入 MOF 孔道；任何“高比表面/孔容”都不能作为大分子孔内载药证据。正确表述是“表面吸附/原位包埋/聚合物或生物膜包覆”。

---

## 4. E3 MOF 是否真正必要：统一归因矩阵

完整逐行矩阵见 [Phase39_大分子递送归因矩阵.csv](../09_候选材料筛选/Phase39_大分子递送归因矩阵.csv)（32 行，四篇 × 7 类对照 + 总评）。核心摘要：

| 对照 | Cui 2025 | Wu 2023 | Chen 2026 | Gao 2022 |
|---|---|---|---|---|
| 游离大分子 | 有 free siRNA（体外/体内）；无 siNC | 体外 free siRNA/GSH；体内无 free siRNA | 有 free mAb 口服/静脉；竞争 ELISA | **无 free siRNA** |
| 空载 MOF | 有 UiO-66-NH₂（体外/体内） | **无** | 有 oral MOF（DSS/TNBS） | **无** |
| 物理混合 | **无** | **无** | **无** | **无** |
| 大分子负载 MOF | 有 UiO-66@siRNA；57% TNF 降 | 有 ZIF-8/siTNF、@CaCO₃；酸处理失活 | 有 mAb-MOF、MHA/MPEG/MHP/MHPE；口服≈/优于 i.v. | 有 MOF-siTNF、SA@MOF-siTNF |
| 聚合物/涂层单独 | EV 单独/EV@MOF（无 siRNA）有；EV 降 TNF >45%；无 EV@siRNA | 仅 CaCO₃ 包覆的 cargo 对照；无 CaCO₃-only | 无 HA-PEG-only/ES100-only；仅涂层 cargo 对照 | 无 SA-only；壳效应仅由 SA@MOF vs MOF 推断 |
| MOF+涂层 | 全系统 78% TNF 降；体内最佳 | ZTGC vs @CaCO₃ vs GSH | mAb-MHA/MPEG/MHP/MHPE；ES100 胃保护 39.95→3.87% | SA@MOF-siTNF 优于裸 MOF；52.3% 完整 vs 84.12% 释放 |
| 非靶向 siRNA | **无 siNC**（Phase 38 错标） | 有 ZIF-8/siNC@CaCO₃ | 不适用抗体；无 isotype | 有 SA@MOF-siNC（靶点验证弱） |
| **MOF 必要性结论** | **NOT_PROVEN**；EV 是主要抗炎/靶向组分 | **NOT_PROVEN**；CaCO₃ 壳 + GSH 是主要保护/抗氧化 | **NOT_PROVEN + Mn 安全风险**；ES100/HA-PEG/Mn 分别是保护/靶向/抗氧化组分 | **NOT_PROVEN**；alginate 壳主导 |

**说明：**
- **靶点因果与载体必要性是两件事：** 即使 siRNA 敲低 TNF-α（Wu）或抗体中和 TNF-α（Chen）达到 M3，也不能推出 MOF 是必要的；必须证明“缺 MOF 的对照”（如 EV@siRNA、SA-only+siRNA、polymer-only+mAb、物理混合）显著更差。
- **物理混合对照四篇全缺**：这是最便宜、最关键的一步；没有它无法区分“载药/包埋”与“简单叠加/表面吸附”。
- **Cui 的 EV 不是普通包衣：** EV 自身降 TNF-α >45%、调节 IL-6/IL-1β/IL-10、提高摄取和血清稳定性；EV@UiO-66 无 siRNA 仍强效，说明 EV 既是载体又是活性组分；没有 EV@siRNA 对照，MOF 的净贡献无法确定。
- **Chen 的多层包衣：** ES100 外层是胃保护主要来源，HA-PEG 是黏液/CD44 靶向，Mn 是 ROS 清除；MOF 核可能主要提供蛋白质负载/分散/局部滞留；没有 polymer-only 或 Mn-free 核心，无法证明 MOF 必要性。
- **Wu 的 GSH：** GSH 本身是抗氧化剂；ZIF-8/GSH@CaCO₃ 有 ROS 抑制；ZTGC 优于 ZIF-8/siTNF@CaCO₃ 不能全部归因于 MOF 或 siRNA。
- **Gao 的 alginate：** 52.3% 完整 siRNA 与 84.12% 裸 MOF 释放的对比直接说明外壳保护；没有 SA-only+siRNA/free siRNA，MOF 的核心价值未证。

---

## 5. E4 质量平衡与定量审计

### 5.1 统一公式与符号

设装载步骤初始载荷质量 `m_feed`（已测完整载荷当量），上清 `m_sup`，洗液 `m_wash`，最终固体中完整载荷 `m_solid`，释放介质中完整载荷 `m_rel`，可识别降解产物 `m_deg`，不可回收/未测 `U`。所有质量以同一“完整载荷当量”计，干基/湿基必须注明。

| 指标 | 公式 | 单位 | 说明 |
|---|---|---|---|
| 载药量 DLC（或 LC） | `DLC = m_solid / m_formulation_dry × 100%` | wt% | 分母必须说明是否含涂层/壳；干基；不得用湿重 |
| 包封率 EE | `EE = m_solid / m_feed × 100%` | % | “进入最终固体”的比例；若用上清差减 `EE_diff = (m_feed − m_sup)/m_feed`，洗液未计入会高估；必须以直接固体提取/质量平衡核对 |
| 总质量回收 | `R_mass = (m_formulation_recovered + m_sup_dry + m_wash_dry) / m_feed_nonvolatile × 100%` | % | 系统边界包括装载/洗涤；释放步骤另设边界 |
| 完整载荷回收 | `R_intact = (m_solid + m_sup + m_wash + m_rel + m_deg) / m_feed × 100%` | % | 必须区分完整 vs 降解；只测荧光/总 RNA 不等于完整 siRNA |
| 释放百分比 | `Release% = m_rel_intact / m_loaded_aliquot × 100%` | % | 分母是加入释放体系的已载载荷，不是初始投料；需测完整载荷 |
| 未回收分数 | `U = 100% − (m_solid + m_sup + m_wash + m_rel + m_deg)/m_feed × 100%` | % | 未检测不等于 0；若只测部分流股，只能给“≥”下界，不能给精确 U |

**常见错误：**
- 把 EE 当总质量回收率（EE 不含上清/洗液/降解/损失）；
- 用 `100 − EE` 当“未回收”（它主要反映上清/洗液/未进入固体的载荷，不能区分降解/质量损失）；
- 只测荧光标记（FAM/Cy5）而不验证标记脱落/淬灭/游离染料；
- 只测总 RNA/UV 吸收而不区分完整 siRNA 与降解片段；
- 用“释放 90%”推断“载荷完整 90%”或“框架完整”。

### 5.2 逐篇质量平衡审计

详见 [Phase39_大分子质量平衡审计.csv](../09_候选材料筛选/Phase39_大分子质量平衡审计.csv)。摘要：

| 研究 | 投料/上清/洗液 | 固体/EE | 释放/完整 | 总回收/未回收 | 审计结论 |
|---|---|---|---|---|---|
| Cui 2025 | 1 mg MOF + 2 nmol siRNA（~0.027–0.035 mg）投料；洗 3 次但未定量；上清/洗液 NR | EE 仅图 1G（数值 NR）；LC NR；固体直接提取未报 | pH 3 >90%/24 h；pH 7.4 少量无数值；完整 vs 降解未分 | 总回收 NR；完整回收 NR；U NR | **INCOMPLETE**；EE 不能当回收；200 nmol 与 2 nmol/mg 投料不闭合 |
| Wu 2023 | 最终 siRNA/GSH 投料量未给；上清/洗液 NR | EE siRNA 68.84%（ZTGC）；GSH LE 37.45%；LC NR；固体提取 NR | 称 pH 响应持续释放，正文/SI 无释放百分比表 | 总回收 NR；完整回收 NR；U NR | **INCOMPLETE**；100−EE=31.16% 不是未回收 |
| Chen 2026 | 0.5 mg mAb + 1.975 mg MnCl₂·4H₂O 等投料；上清 Bradford 测 EE；洗液未定量 | mAb EE 94.64%（mAb-MOF）；LC/产率 NR；CRS 幻灯片 MHPE EE 99.69%（非同行评审） | FaSSGF 3.87%/39.95%；FaSSIF/FaSSCF 有曲线无数值表；完整 vs 降解未分；Mn 释放曲线无数值表 | 总回收 NR；完整回收 NR；U NR | **INCOMPLETE**；包衣改变释放但不等于质量平衡 |
| Gao 2022 | 10 mg Zn nitrate + 200 mg 2-MIM；siRNA 投料 NR；上清/洗液 NR | EE 84.2%/79.3%；LC NR；固体提取 NR | 52.3% 完整在 SA@MOF vs 84.12% 从裸 MOF 释放；pH 1.2–7.4 曲线有图无数值表 | 总回收 NR；完整回收 NR；U NR | **INCOMPLETE**；指标不对称为“剩余完整 vs 释放”，仍需统一完整载荷回收 |

**结论：** 四篇均未达到 Phase 39 质量平衡最低标准：没有一篇同时报告 `m_feed、m_sup、m_wash、m_solid、m_rel_intact、m_deg、U`，也没有一篇给出干基 LC。因此当前不能比较“谁载药更多/更稳/更完整”；只能记录已报 EE/释放并标注缺失流股。

---

## 6. E5 剂量与金属负担

### 6.1 实际剂量与可重建性

| 研究 | 原论文剂量 | 假设与换算 | 载体质量/金属质量 | 状态 |
|---|---|---|---|---|
| Cui 2025 | 200 nmol siRNA/鼠/天 ×5 d（疗效）；6 nmol/鼠单次（安全） | siRNA 13.5–17.5 kDa；20 g 小鼠 → 2.7–3.5 mg/鼠（135–175 mg/kg；mid 15.5 kDa 约 155 mg/kg；成人 HED 约 766–993 mg/day）；6 nmol → 81–105 µg（4.05–5.25 mg/kg；成人 23–30 mg/day）；安全/疗效=1/33 | 投料 1 mg MOF/2 nmol siRNA；若 100% 保留，200 nmol 需 **100 mg MOF/鼠 = 5 g/kg**；UiO-66-NH₂ 理想 Zr 31.2–32.9 wt% → Zr 1.56–1.64 g/kg（成人 HED 8.85–9.33 g Zr/day）。**这不是实测体内暴露**，因为体内配方浓度/LC 未报告；常规 100–150 µL 灌胃无法容纳 100 mg 固体，提示剂量单位或配方报告存在重大不一致 | 载药量 NR；Zr 暴露 NR（实测）；剂量重建 `FEED_STOICHIOMETRY_ASSUMPTION` |
| Wu 2023 | 500 µg siRNA/kg + 618 µg GSH/kg ×7 d（DSS+CCl₄） | 0.5 mg/kg → 成人 HED 2.84 mg siRNA/day | EE 68.84%（ZTGC）；**LC NR → 载体质量 NR；Zn/Ca 暴露 NR**（不得补值）。ZIF-8 理想 Zn 28.73 wt% 只作式量参考，不能乘未知载体质量 | 金属暴露 NR |
| Chen 2026 | 10 mg mAb/kg 口服 ×6 d（DSS）/2 d（TNBS）/慢性 DSS 2 周期 | 成人 HED mAb 56.76 mg/day | LC NR；Mn EE 测量值正文/SI 未报；投料比 0.5 mg mAb : 0.548 mg Mn = **Mn:mAb 1.097 w/w**；10 mg/kg mAb → Mn 投料上界 10.97 mg/kg → 成人 HED **62.2 mg Mn/day**（IOM UL 11 mg/day 的 **566%**；EFSA 安全摄入 8 mg/day 的 **778%**）。即使 Mn 保留仅 20% → 12.4 mg/day，仍 >11 mg/day | 载药量 NR；Mn 实际暴露 NR；`FEED_STOICHIOMETRY_UPPER_BOUND`（明确不当作实测） |
| Gao 2022 | 5 nmol siRNA/鼠/天（DSS） | 5 nmol ×13.5–17.5 kDa = 0.0675–0.0875 mg/鼠 → **3.38–4.38 mg/kg**（20 g 小鼠）；成人 HED 19.2–24.8 mg siRNA/day | EE 84.2/79.3%；LC NR；siRNA 投料量 NR；**载体质量/Zn 暴露 NR**（不得补值） | 金属暴露 NR |

**重点审计：**
1. **Cui 的 200 nmol/鼠剂量：** 按论文自己的制备投料（1 mg MOF + 2 nmol siRNA）反算，需要 100 mg MOF/鼠；这相当于 5 g/kg 载体和 ~1.6 g/kg Zr。这个量级与 100–150 µL 灌胃、正常纳米粒剂量不一致；更可能是剂量单位（pmol vs nmol）、体内高浓度配方或 LC 报告缺失。**必须向作者/原文核对，否则不能用于任何临床前剂量推断。** 相较高，6 nmol 安全剂量只有疗效剂量的 1/33，不能覆盖 200 nmol。
2. **Chen 的 Mn 投料上界：** 0.500 mg mAb 对应 0.548 mg Mn（来自 1.975 mg MnCl₂·4H₂O）；在 10 mg/kg mAb 剂量下，Mn 投料上限约 11 mg/kg。IOM 成人 Mn UL 11 mg/day、EFSA 安全摄入 8 mg/day；62.2 mg/day 远超两者。Mn 的胃肠释放/吸收分数未知，但 Mn 是神经毒性关注元素；无血/组织/尿/粪 Mn、无长期给药、无 Mn-free 核心对照。**在当前形式下 Mn 安全不可接受；需改用无 Mn 或极低 Mn 载量核心并做金属质量平衡。**
3. **Zn/Ca/Zr 未测：** Wu/Gao 的 ZIF-8 在胃酸中释放 Zn²⁺（ZIF-8 酸敏是论文自己机制的一部分），但三篇均未报告 Zn 浸出/组织分布；Cui 的 UiO-66 Zr 浸出未测；因此无法计算可浸出/可吸收金属。**不能因“Zn/Mn 是必需元素”就忽略高剂量胃肠局部暴露与长期蓄积。**
4. **外层材料可能才是实际主要功能组分：** Cui 的 EV、Wu 的 CaCO₃、Chen 的 HA-PEG/ES100、Gao 的 alginate 均主导保护/靶向/部分活性；金属核心的净贡献与风险必须分别报告，不能把复合体系全部归因于 MOF。

---

## 7. E6 临床转化分析

### 7.1 siRNA vs 抗 TNF-α 抗体

| 维度 | siRNA（TNF-α 等） | 抗 TNF-α 抗体（mAb） |
|---|---|---|
| 口服优势 | 局部基因沉默、减少全身暴露、可设计多靶点；但 siRNA 本身极不稳定 | 直接中和已分泌 TNF-α，起效机制明确；患者长期注射负担大，口服依从性优势巨大 |
| 胃肠道降解 | RNase、胃酸、菌群/酶；裸 siRNA 半小时内降解（Cui）；需载体/壳保护 | 胃酸/胃蛋白酶/胰蛋白酶；裸 mAb 口服无效（Chen） |
| 黏液屏障 | 纳米粒需黏液穿透/黏附；EV/HA 等可改善 | 更大（150 kDa），扩散慢；HA-PEG 等可改善 |
| 上皮摄取/内体逃逸 | 需细胞内摄取 + 内体/溶酶体逃逸；MOF 酸敏溶解可助释放（Cui pH 3 释放 >90%） | 主要作用于腔面 TNF-α，不一定需跨上皮；但局部浓度/组织穿透是关键 |
| 局部暴露/靶点可及性 | 需到达巨噬细胞/上皮细胞胞内；siRNA 进入细胞是瓶颈 | 需在黏膜/腔面达到足够中和浓度；mAb 局部靶点可及性高 |
| 系统暴露/免疫原性 | 游离 siRNA 易被降解；载体材料（Zr/Zn/Mn/PEG/EV）可致免疫/异物反应 | 口服可减少系统暴露（Chen 血浆细胞因子也降，但需注意局部→系统吸收）；mAb 免疫原性/抗药抗体；Mn 神经毒性 |
| 长期给药安全 | 金属蓄积、载体重复给药、EV/聚合物免疫原性、siRNA 脱靶/TLR 激活 | 金属（Mn/Zn/Zr）长期暴露、mAb 免疫原性、肠道黏膜屏障、感染风险（TNF 抑制） |
| 现有非 MOF 平台 | LNP+肠溶 alginate 微球（≥90% EE，TNBS 药效）、乳源外泌体 siRNA、微凝胶/纳米粒等 | ColoPulse 肠溶片（5 mg infliximab 稳定性）、糖玻璃片、纳米/微米载体、**SOR102 口服 gut-restricted 双特异性 anti-TNF/anti-IL-23 结构域抗体**（临床 1b/2a 概念验证） |
| 临床标准 | 尚无获批口服 siRNA IBD 药物；注射 siRNA（如 givosiran）不同适应症 | 注射抗 TNF 生物制剂为标准；口服小分子（JAK 抑制剂 UPA 等）已获批但机制不同；口服生物制剂仍在临床探索 |

### 7.2 MOF 是否真正解决了现有技术无法解决的问题？

| 比较对象 | 现有技术能力 | MOF 增量（现有证据） | 判断 |
|---|---|---|---|
| 口服小分子（5-ASA、UPA、糖皮质激素） | 已临床；剂量/机制成熟 | MOF 不改变靶点；UPA 已有口服药和口服 LNP 对照；5-ASA 剂量大需 8–20 g 载体/day | MOF 无必要 |
| 注射生物制剂（抗 TNF mAb） | 疗效明确但注射/系统免疫抑制 | 口服 MOF 复合物小鼠有效，但吸收/免疫原性/金属安全未解；口服 SOR102/肠溶片等竞争 | 有临床需求，但 MOF 未证明优于非 MOF |
| 口服 siRNA LNP/外泌体/聚合物 | 已有 TNBS/DSS 前临床保护+靶向；部分 ≥90% 包封 | MOF 提供高比表面/酸敏释放，但 siRNA 只能表面/包埋；Zr/Zn/Mn 风险；无头对头 | 未证明增量 |
| 肠溶包衣/水凝胶/微球 | 保护胃酸/结肠释放；Eudragit/alginate 已用于 mAb/siRNA/5-ASA | 四篇的保护多来自这些外壳；MOF 核贡献未拆 | 外壳可能已足够 |
| 脂质纳米粒/EV | 细胞摄取/内体逃逸/生物相容性较成熟 | MOF 可增加载荷浓缩/金属抗氧化，但金属安全/规模化/监管复杂 | 需头对头且安全过关 |

**结论：** 当前 MOF 口服大分子体系没有解决“现有技术无法解决”的问题；它们只是把已有的保护/靶向策略（肠溶聚合物、alginate、CaCO₃、EV、HA-PEG）与 MOF 核组合，而 MOF 核的独立贡献和金属风险未闭环。**临床转化门槛应设为：同一载荷/外壳下，MOF 体系相对非 MOF 对照的局部暴露/疗效增益，且金属暴露在安全边界内。**

---

## 8. 可证伪假设与最强研究架构

### 8.1 可证伪假设

| 假设 | 可证伪预测 | 否定处理 |
|---|---|---|
| H-E1 结构/位置 | 用 XRD/BET/ssNMR/冷冻电镜/Cryo-ET 等证明大分子在 MOF 孔内/表面/包埋的真实位置与比例 | 若仅物理混合/表面吸附或无定形 → 改分类/停止“孔内载药” |
| H-E2 载荷完整 | 释放介质中完整 siRNA/mAb 可定量，且与总载荷/降解产物闭合 | 若完整载荷回收低或主要为降解片段 → 停止“保护”主张 |
| H-E3 MOF 独立贡献 | 在相同载荷/外壳/剂量下，MOF+壳 优于 壳-only+载荷、物理混合、游离载荷 | 若无差异 → 停止 MOF 载体线，降为制剂方法学 |
| H-E4 质量平衡 | 全流程回收/完整载荷回收/未回收分数可计算，EE 与总回收一致 | 若无法闭合 → 不比较载药/释放，不进入候选排序 |
| H-E5 金属安全 | Zn/Mn/Zr 浸出、吸收、组织分布/排泄在明确边界内；Mn-ZIF 尤其需 <UL | 若超界/不可测 → 停止该体系 |
| H-E6 靶点/疾病 | 非靶向 siRNA/同型抗体对照 + 靶点救援/阻断；局部暴露与疗效相关 | 若仅表型/脱靶 → 降级 M2，不能称靶点因果 |
| H-E7 临床增量 | 头对头优于非 MOF 口服平台（LNP/EV/肠溶片/SOR102 等）且安全 | 若无增量 → 不转化 |

### 8.2 四类架构研究价值排序（定性，非加权总分）

| 排名 | 架构 | 结构可追溯 | 归因/对照 | 载荷完整性/质量平衡 | 金属安全 | 临床需求 | 非湿实验可推进性 | 综合判断 |
|---:|---|---|---|---|---|---|---|---|
| **1** | **UiO-66-NH₂@siRNA/EV** | **高**（唯一 XRD+BET；但混合 linker/NH₂ 比例未证） | 中（有 EV-only/empty/loaded；缺 siNC、EV@siRNA、物理混合） | 低（LC/EE 数值/质量平衡 NR；剂量不一致） | 低（Zr 浸出 NR；剂量重建 Zr 极高） | 中（口服 siRNA 竞争多） | **高**（结构/机制可拆，最适合归因方法学） | **研究价值最高，但必须先修剂量/对照/Zr** |
| **2** | **ZIF-8/siTNF/GSH@CaCO₃** | 低（无 XRD/BET） | **较高**（siNC、GSH、CaCO₃ 对照最丰富；缺空载/壳-only/物理混合） | 低（LC/释放/质量平衡 NR） | 低（Zn/Ca NR） | 中（siRNA+GSH 组合） | 中 | 对照结构好，但身份/Zn/数据一致性需先解决 |
| **3** | **Mn-ZIF/mAb + HA-PEG + ES100** | 低（无 XRD/BET；Mn 价态 XPS） | 中（空载 MOF、free mAb、i.v.、涂层系列；缺 polymer-only/物理混合/Mn-free） | 低（LC/质量平衡 NR） | **极低（Mn 投料上界 62 mg/day >> UL）** | **高**（口服抗 TNF 抗体未满足需求） | 中（临床/机制重要但安全阻断） | 临床需求最高，当前 Mn 安全不合格；需改无 Mn/极低 Mn 核心 |
| **4** | **Alginate@ZIF-8-siRNA** | 低（无 XRD/BET；毫米珠） | 低（无 free siRNA/空载 MOF/SA-only；siNC 有） | 低（LC/质量平衡 NR） | 低（Zn NR；血清 RhoB 更高） | 低-中 | 低 | 壳主导，MOF 特异性最弱 |

**最强研究价值：** **UiO-66-NH₂@siRNA/EV**。它是最适合回答“MOF 是否必要”的架构：有真实结晶多孔 MOF 表征、siRNA 表面吸附/酸敏释放机制、EV 的独立活性与靶向，以及相对完整的体外分组。**前提是**先解决 200 nmol/LC 矛盾，补 siNC、EV@siRNA、物理混合与 Zr 浸出；否则它只是一个“EV 为主、MOF 为辅”的复合体系。若以临床需求优先，Mn-ZIF/mAb 价值最高，但当前 Mn 投料上界已远超 UL，必须先做无 Mn/低 Mn 重新设计，不能直接推进。

---

## 9. 非湿实验下一步（归因程序，不是新湿实验要求）

1. **建立统一质量平衡模板**（可直接复用项目 `quality_balance` 契约）：强制字段 `m_feed, m_sup, m_wash, m_solid, m_rel_intact, m_deg, U, dry_basis, assay, LOD/LOQ, labeling_validation`；缺失标 `NR`，EE 与总回收分开。
2. **七类对照模板**：free cargo / empty MOF / physical mixture / loaded MOF / polymer-or-coating-only / MOF+coating / non-targeting cargo；每个体系用同一剂量/同一载体质量/同一检测方法；先做归因，不做材料排名。
3. **金属四层表**：总投料、可浸出（GI 液体 ICP-MS）、可吸收（肠上皮/动物 PK 文献或实验）、组织蓄积（肝/肾/骨/脾/尿/粪）；无数据 `NR`，不编造阈值；Mn 用 IOM/EFSA 外部参考、Zn 用 IOM UL、Zr 标 NR。
4. **结构定位**：对每篇“MOF 载大分子”明确标注 `PORE_IMPOSSIBLE` / `SURFACE_ADSORPTION` / `IN_SITU_OCCLUSION` / `POLYMER_OR_EV_COATING` / `SACRIFICIAL_TEMPLATE`；没有定位证据不得写孔内载药。
5. **临床对照更新**：持续登记非 MOF 口服 siRNA/抗体平台（LNP+微球、乳源外泌体、ColoPulse、糖玻璃片、SOR102 等），任何 MOF 增量主张必须与同载荷非 MOF 对照比较。
6. **决策：** E 只保留“归因/质量平衡/金属安全”程序；优先 UiO-66-NH₂@siRNA/EV 作为方法学试点，但不把它当作已证明的临床候选；Mn-ZIF/mAb 在 Mn 安全未解前 `NO_GO`；Gao 的 alginate@ZIF-8 降为外壳保护对照，不再作为 MOF 主线。

---

## 10. 最终判定

```text
DIRECTION = E_ORAL_MACROMOLECULE_MOF_DELIVERY
CURRENT_EVIDENCE = FOUR ORAL IBD STUDIES (Cui 2025; Wu 2023; Chen 2026; Gao 2022)
PORE_LOADING = NOT_SUPPORTED FOR siRNA/ANTIBODY (surface/occlusion/coating)
STRUCTURAL_VERIFICATION = ONLY CUI HAS XRD+BET (UiO-66-type; mixed-linker NH2 ratio unverified)
MOF_NECESSITY = NOT_PROVEN IN ANY OF FOUR (all lack physical mixture; most lack shell-only)
MASS_BALANCE = INCOMPLETE IN ALL FOUR (LC NR; total/intact recovery NR; EE != recovery)
TARGET_CAUSAL = Wu M3 (siNC; data wording issues); Chen M3 (TNF neutralization; Mn confound); Cui M2 (no siNC); Gao M2 (weak)
METAL_SAFETY = Zr NR; Zn NR; Ca NR; Chen Mn feed upper bound 62.2 mg/day adult >> IOM UL 11 mg/day
STRONGEST_RESEARCH_VALUE = UiO-66-NH2@siRNA/EV (attribution pilot; fix dose/LC/siNC/Zr first)
CLINICAL_INCREMENT_OVER_NON_MOF = NOT_DEMONSTRATED
DECISION = CONDITIONAL_GO ONLY AS ATTRIBUTION/MASS-BALANCE/METAL-SAFETY RESEARCH PROGRAM; NO_GO FOR "CURRENT PAPERS PROVE MOF NECESSITY"; Mn-ZIF/mAb NO_GO UNTIL Mn-SAFE REDESIGN
SUBPROPOSITION = "MOF pore-loaded siRNA/antibody" = NO_GO
```

**一句话：** 现有四篇论文把“MOF 复合体系口服有效”推进到了可复核的候选假设，但还没有把“为什么必须是 MOF”证明出来；下一步的价值不在于再加一个 MOF，而在于用统一质量平衡和七类对照把载体必要性做成可证伪的归因问题。
