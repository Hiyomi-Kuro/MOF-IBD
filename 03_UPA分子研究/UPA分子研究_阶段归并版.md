# UPA分子研究：阶段归并版

> 统一阅读入口。整合历史Markdown原文，保留各阶段小标题和来源路径，不是新的计算或实测结果。阶段原件当前仍在原位用于脚本/历史SHA复现；归档搬迁须重新核对引用并获本机文件生命周期授权。

## 截至V10的统一结论

当前UPA具有中性及N9/N17两个候选单质子化状态的RDKit/MMFF94s分子建模成果，结构身份以原始PubChem CID58557659与项目SDF为准。尚未开展实验室UPA CoA/定量/稳定性验证；历史文献假设不可当成本项目测量。

## 合并来源（4份）

1. 03_UPA分子研究/UPA完整分子分析.md
2. 03_UPA分子研究/UPA稳定性与材料响应兼容性报告.md
3. 03_UPA分子研究/高级构象分析/UPA高级构象研究报告.md
4. 03_UPA分子研究/V8_UPA实验前药学约束与证据摘录.md

## 完整历史内容


---

## 原文归并｜UPA完整分子分析.md

来源文件：03_UPA分子研究/UPA完整分子分析.md

> 历史阶段原文，仅作为当时的研究记录；其中已过时的阻塞/推断以当前统一状态与原始新数据修正。

# Upadacitinib（UPA）完整分子分析

## 1. 分子身份与固态形式

本项目分析对象为upadacitinib中性母体游离碱，PubChem CID 58557659，异构SMILES：

`CC[C@@H]1CN(C[C@@H]1C2=CN=C3N2C4=C(NC=C4)N=C3)C(=O)NCC(F)(F)F`

母体分子式 C17H19F3N6O；RDKit平均分子量380.374 g/mol，精确质量380.157244 Da。标签中的药用原料为半水合物 C17H19F3N6O·0.5H2O，分子量389.38。二者用于计算、称量和定量时必须区分；处方称量按药品实际水合形态/含量校正，分子孔道尺寸按母体结构讨论。立体化学标示为(3S,4R)。

![UPA二维结构](/D:/Download/Codex/MOF_IBD/03_UPA分子研究/UPA_2D.png)

## 2. 理化描述符

| 描述符 | 数值 | 性质/来源 |
|---|---:|---|
| HBD | 2 | RDKit/PubChem |
| HBA | RDKit Lipinski 3；PubChem Cactvs 6 | 算法定义不同，保留来源，不强行统一 |
| 可旋转键 | 3 | RDKit/PubChem |
| TPSA | 78.32 Å² | 计算描述符 |
| cLogP | RDKit 2.908；PubChem XLogP3-AA 2.7 | 计算算法值，不等于实测分配系数 |
| pKa | 约4.7 | FDA临床药理审评资料，弱碱 |
| pH 7.4分配/partition报告值 | 约2.5 | FDA审评报告的pH相关值；与XLogP不是同一参数 |
| 水溶解度 | 受pH影响显著 | FDA标签报告在37°C、pH2–9范围约38至低于0.2 mg/mL |

以pKa=4.7的单碱Henderson–Hasselbalch模型计算，UPA质子化比例约为：pH1.2时99.997%、pH3时98.0%、pH4.7时50%、pH6.8时0.79%、pH7.4时0.20%。这是理想稀溶液中的计算估计，不是测量值；局部离子强度、溶剂、盐型、固态溶出和活度系数均会影响实际行为。

## 3. 构象与尺寸

使用RDKit ETKDGv3生成并以MMFF94s优化88个中性游离碱构象。最低能构象的范德华包围盒约16.44 × 8.944 × 6.905 Å；构象集合的长轴约13.239–16.75 Å，短轴维度范围约5.769–8.906 Å。该几何仅描述真空构象外形，不是动力学直径，也不包含晶格柔性、溶剂化壳层、质子化、孔窗涨落或吸附能。用于孔道匹配时只作“窗口是否可能进入”的筛选，不能换算成载药率。

## 4. 对材料设计的含义

- 在低pH环境下UPA预计主要质子化，水相溶解度、表面静电和框架/配体相互作用可能改变；进入较高pH区后中性比例升高，可能改变沉淀与解吸。
- 中性母体的TPSA和氢键位点可参与氢键/偶极相互作用；多氮芳杂环、酰胺和CF3基团可能改变局部疏水/极性匹配。该机制属于假设，应以吸附等温线和完整药物回收验证。
- MOF-808名义窗口约14 Å，相比UPA最小截面有几何余量，但最长尺寸接近主笼，不能由孔径推算可装载量。γ-CD-K MOF孔窗约4–8 Å，处在边界；需要验证湿态通道能否进入完整分子。
- MOF的金属、配体及缺陷会影响浸出和药物稳定。Fe/Ce/Cu材料需额外进行金属离子浸出、氧化应激/UPA完整性检查。

## 5. 当前可交付计算

RDKit计算脚本：`07_科研代码/scripts/upa_rdkit_descriptors.py`。分子描述符JSON/CSV、构象尺寸CSV、最低能构象SDF和2D结构PNG均位于 `03_UPA分子研究/`。全部数值带有来源类型；没有实施量子化学、蛋白靶点对接、MOF吸附模拟、MD或装载量回归。

## 主要来源

- [PubChem UPA CID 58557659](https://pubchem.ncbi.nlm.nih.gov/compound/58557659)
- FDA clinical pharmacology review，2019，项目文件 `UPA/pdf/211675Orig1s000ClinPharmR.pdf`
- [FDA 2025标签](https://www.accessdata.fda.gov/drugsatfda_docs/label/2025/211675Orig1s028%2C218347Orig1s005lbl.pdf)
- RDKit ETKDGv3/MMFF94s本地计算结果，见上述JSON/CSV。


---

## 原文归并｜UPA稳定性与材料响应兼容性报告.md

来源文件：03_UPA分子研究/UPA稳定性与材料响应兼容性报告.md

> 历史阶段原文，仅作为当时的研究记录；其中已过时的阻塞/推断以当前统一状态与原始新数据修正。

# UPA稳定性与材料响应兼容性报告

## 结论

现有UPA强制应力研究表明在酸、碱、氧化、热和光条件下可观察到色谱峰面积变化；它没有给出足以预测结肠制剂货架期或体内降解速率的动力学模型。强氧化条件尤其不能直接等同IBD黏膜环境。首选材料方案应先用非ROS触发的物理保护/释放验证，再将响应性作为后续可选支路。

## 已核对的强制应力方法

Kashid与Kaldate（2025）使用C18 RP-HPLC（250×4.6 mm），乙腈:0.1%甲酸水相=60:40，流速0.8 mL/min，290 nm；线性范围2.5–7.5 ppm，R²=0.9996，LOD 0.298 ppm，LOQ 0.905 ppm。文中描述的处理包括：

- 酸：5 ppm UPA与1N HCl等体积，室温1 h，NaOH中和；
- 碱：与1N NaOH等体积，室温1 h，HCl中和；
- 氧化：与3% H2O2等体积，室温30 min；
- 热：固体60°C 1 h；光照：阳光1 h。

论文以峰面积归一报告酸15.75%、碱22.14%、氧化11.79%、热9.39%、光4.93%、中性条件3.26%的变化/降解。该结果仅是指定条件下的强制应力读数。面积归一方法不能单独确认降解产物身份或质量平衡，后续需要UPA母体与降解产物的LC-MS/MS定量。

## 与候选材料的兼容性假设

| 条件/材料 | 可预期问题 | 判别实验 |
|---|---|---|
| 酸性胃段 | UPA质子化和溶解度升高；MOF可能发生水解/金属浸出 | SGF中同步测完整UPA、降解物、溶出金属及框架质量变化 |
| 中性/偏碱肠段 | UPA中性比例增加，可能析出或吸附增强 | pH 6.8–7.4介质中作溶液回收、沉淀和载体解吸质量平衡 |
| H2O2/ROS响应 | 响应性释放可能与UPA氧化不稳定耦合 | 先测UPA在0、低µM及较高应力H2O2中的母体回收；不把高浓度加速应力当生理暴露 |
| Fe/Ce/Cu材料 | 金属氧化还原或离子浸出可能改变UPA完整性 | 材料空白、金属盐对照、抗氧化剂/螯合剂对照；LC-MS/MS识别产物 |
| Zr-MOF/藻酸盐 | 配体/节点可能浸出，孔表面吸附和水凝胶扩散混杂 | UPA-only、MOF-only、MOF+UPA、SA-only、SA+UPA、MOF@UPA/SA完整对照 |

## 建议的稳定性指示方法开发

1. 以UPA标准品和实际制剂分别做方法适用性评估；优先LC-MS/MS，或建立能分离已生成主要降解峰的稳定性指示HPLC方法。
2. 设立母体UPA质量平衡：初始输入量、上清、洗液、材料提取物、释放介质及沉淀/滤膜回收；报告回收率、LOQ和重复性。
3. 同一实验中记录pH、温度、避光状态、氧化剂浓度、反应时间和淬灭步骤；淬灭剂本身需验证不会干扰UPA或色谱分析。
4. 进行模拟胃液/肠液及材料浸出液稳定性。ROS方案先做低暴露梯度与快速时间点；只有母体稳定且材料响应可控后再评估疾病相关触发。
5. 释放动力学用完整UPA浓度随时间拟合，并把吸附、沉淀和化学降解分开；不能用“溶液中浓度下降”直接称为释放或降解。

## 来源与解释边界

- Kashid & Kaldate 2025，DOI [10.1007/s44371-025-00310-z](https://doi.org/10.1007/s44371-025-00310-z)，本地PDF pp.5–6, 10–11。
- FDA pKa/溶解度资料：项目本地 `UPA/pdf/211675Orig1s000ClinPharmR.pdf`；[FDA 2025标签](https://www.accessdata.fda.gov/drugsatfda_docs/label/2025/211675Orig1s028%2C218347Orig1s005lbl.pdf)。
- 本文把与铁/铜/铈材料的相互作用表述为风险假设和待测事项，不声称已证明它们会降解UPA。


---

## 原文归并｜UPA高级构象研究报告.md

来源文件：03_UPA分子研究/高级构象分析/UPA高级构象研究报告.md

> 历史阶段原文，仅作为当时的研究记录；其中已过时的阻塞/推断以当前统一状态与原始新数据修正。

# UPA 高级构象研究报告

日期：2026-10-23  
分子输入：现有项目 RDKit 脚本沿用的 PubChem CID 58557659 中性游离碱异构 SMILES；CIF/载体中未放入 UPA。

## 计算设置

- RDKit 2026.09.1、NumPy 2.5.4。
- 每个状态请求 100 个 ETKDGv3 构象，1 个线程、固定基种子 20261023；不同微观态种子按确定规则派生。
- MMFF94s 真空构象优化，最多 1,000 次迭代；相对每个微观态自己的最低优化能量保留 10 kcal/mol 窗内构象。
- 计算中性游离碱、N9 质子化、N17 质子化三个结构微观态。原子序号从 0 开始；这两个位置是经 RDKit 价态检查的二配位芳香 N 候选位点，不表示已确认哪一个是溶液主质子化位点。
- 立体化学保留为两个碳手性中心 (2S,6R)。质子化态使用 RDKit 形式电荷 +1。

## 实际输出

| 微观态 | 嵌入成功数/请求数 | 优化收敛 | 10 kcal/mol 窗内 | 窗内最长 vdW 主轴 min/median/max (Å) |
|---|---:|---:|---:|---:|
| 中性游离碱 | 81/100 | 81 | 69 | 13.4475 / 15.9148 / 16.7498 |
| N9 质子化 | 80/100 | 80 | 50 | 13.5709 / 15.2130 / 16.4955 |
| N17 质子化 | 69/100 | 69 | 63 | 12.9124 / 15.6374 / 16.8533 |

中性态 RDKit 计算式 C17H19F3N6O、MW 380.374 g/mol、TPSA 78.32 Å²、HBD/HBA 2/3；带单质子的状态为 C17H20F3N6O⁺。这些是软件模型输出，不是溶液实验数据。每个态的最低绝对 MMFF94s 能量都保存在 JSON 中，但**不同质子化态的真空绝对能量不可直接比较**，不据此推断质子化优势。

EMA 评估报告给出 pKa₁=4.7（咪唑氮）和 pKa₂=12.8（酰胺氮），并称 UPA 有两个手性中心、按单一立体异构体生产。[EMA Rinvoq EPAR](https://www.ema.europa.eu/en/documents/assessment-report/rinvoq-epar-public-assessment-report_en.pdf)。本脚本仅将 pKa 4.7 用于理想单一位点 Henderson–Hasselbalch 情景；不对 pKa₂及其微观解释建模：

| pH 情景 | 理想估算单质子化比例 | 理想估算中性比例 |
|---:|---:|---:|
| 1.2 | 99.9684% | 0.0316% |
| 5.5 | 13.6807% | 86.3193% |
| 6.8 | 0.7881% | 99.2119% |
| 7.4 | 0.1991% | 99.8009% |

这些是恒定活度、单一 pKa 的粗略比例，不解析 N9/N17 位点分配、互变异构、活度系数、固态形式或局部微环境；不能当作胃肠液真实物种分数。

## 解释与限制

vdW 包围盒比上一阶段单一最低构象盒更广地覆盖多个质子化/构象状态，但主轴长度仍只是孤立分子的几何描述。盒轴不是动力学直径，也不含分子取向、溶剂、孔壁柔性、缺陷、去溶剂化和相互作用。因此本计算**不能证明或排除** UPA 进入 MOF-808；需要真实有序框架才能做周期边界的姿态碰撞/路径分析。

## 可复现文件

- 脚本：`07_科研代码/scripts/upa_advanced_conformers.py`
- 全量构象表：`UPA_3_modeled_protomers_conformer_results.csv`
- 低能构象 SDF：`UPA_3_modeled_protomers_low_energy_MMFF94s.sdf`
- 参数、逐态汇总和局限：`UPA_advanced_conformer_results.json`
- 执行日志：`90_临时文件/UPA_advanced_conformers.log`



---

## 原文归并｜V8_UPA实验前药学约束与证据摘录.md

来源文件：03_UPA分子研究/V8_UPA实验前药学约束与证据摘录.md

> 历史阶段原文，仅作为当时的研究记录；其中已过时的阻塞/推断以当前统一状态与原始新数据修正。

# V8｜UPA 实验前药学约束与证据摘录

**证据状态：** 文献/监管资料核对完成；本项目 UPA 原料 CoA、材料批次、HPLC/LC-MS 验证与载药/释放测量均未提供。此文件是 `DESIGN_ONLY` 研究依据，不是临床建议，也不证明任何 UPA@MOF 制剂有效或安全。

## 可用于本项目的直接事实

| 来源与定位 | 原文事实 | 可用于本项目 | 不可外推 |
|---|---|---|---|
| FDA NDA 211675 临床药理审评，本地 PDF `UPA/pdf/211675Orig1s000ClinPharmR.pdf`，PDF p.8 Table 1；[FDA 原件](https://www.accessdata.fda.gov/drugsatfda_docs/nda/2019/211675Orig1s000ClinPharmR.pdf) | UPA 分子式列为 C₁₇H₁₉F₃N₆O·½H₂O；半水合物 MW 389.38、无水游离碱当量 MW 380.38 g/mol；pKa 4.7；37°C 水中溶解度 0.2 mg/mL；pH 6.5 渗透率数据为 11.5×10⁻⁶ cm/s。 | 开始试验前核实 CoA 的 free base/hemihydrate 与 assay basis；所有质量平衡以游离碱当量一致换算；0.2 mg/mL 仅是纯水中报告值，提醒直接测本项目介质。 | 不代表候选载体/缓冲液/混合溶剂中的实际溶解度，不是装载上限，也不是降解稳定性。 |
| Kashid & Kaldate 2025，DOI [10.1007/s44371-025-00310-z](https://doi.org/10.1007/s44371-025-00310-z)，本地 PDF `UPA/pdf/Kashid和Kaldate - 2025 - Development and validation of a green stability-indicating RP-HPLC method for upadacitinib a select.pdf`，PDF pp.3–7、9 | C18 250×4.6 mm；乙腈/0.1%甲酸 60:40 (v/v)，0.8 mL/min，UV 290 nm；2.5–7.5 ppm 线性；报告 LOD 0.298 ppm、LOQ 0.905 ppm。研究样品是片剂，并含强制降解评估。 | 作为候选色谱方法起点；先做载体、洗液、滤膜、器皿提取物的专属性/加标回收、母体稳定与降解峰确认，再锁定各自 LOD/LOQ/QC 界限。 | 不能把片剂基质的线性、LOD/LOQ、回收率直接声称适用于 MOF/二氧化硅/藻酸盐或模拟胃肠介质；“稳定性指示”不等于本项目方法已验证。 |
| Mow et al. 2026，DOI [10.3390/ijms27093758](https://doi.org/10.3390/ijms27093758)，本地 PDF `UPA/pdf/Mow 等 - 2026 - Oral Colon-Targeted Lipid Nanoparticles Enhance Upadacitinib Delivery and Efficacy in a Murine Model.pdf`，PDF pp.12–14（制备、EE 与动物给药方法） | UPA 实际进入口服结肠靶向天然脂质纳米粒；作者用 DGDG/MGDG/PA 和薄膜水化工艺，离心滤膜分离后以甲醇溶解脂质并用 HPLC 测 EE；模拟 SGF/SIF 条件与 LC–MS/MS 另行评估；动物口服比较中游离 UPA 载体液为 50 mM citrate pH 4，UPA-nLNP 分散于 PBS。 | 证明“有真实口服 UPA 递送研究”及质量平衡/分相应先解决；pH4 citrate 仅是其自由药动物给药车辆，可列为文献对照候选，不直接当三种多孔材料共同溶剂。 | 其脂质体系与小鼠 DSS-UC 证据不支持 MOF/γ-CD-K/SBA-15 的装载、人体疗效或降低系统暴露的结论；动物结论不得迁移给本项目。 |
| Dai et al. 2026，DOI [10.1186/s12951-026-04421-2](https://doi.org/10.1186/s12951-026-04421-2)，本地 PDF `UPA/pdf/Dai 等 - 2026 - Layer-by-layer engineered outer membrane vesicles enable oral upadacitinib delivery for inflammation.pdf`，PDF pp.1–5、14–15 | 直接口服 UPA/UC 的非 MOF 竞争路径：EcN 来源 OMV 载 UPA，再用 chitosan 与 trans-cinnamic acid 层层组装；载量用甲醇裂解/UV–Vis，释放实验用透析膜与 HPLC，另有 DSS 小鼠研究。作者报告在该自有体系中用洗涤/盐洗和裂解信号分析区分载药与表面吸附。 | 说明实际口服 UPA/UC 路线并不必需 MOF；首轮要有 no-carrier、物理混合、完整母体回收和直接固体提取机制对照。 | OMV 生物活性、膜封装与层层组装都不同于 MOF；其 UV–Vis/EE、小鼠安全与疗效值不可搬到本项目，也不证明 MOF 的孔内位置。 |
| Li et al. 2026，DOI [10.1002/mabi.202500530](https://doi.org/10.1002/mabi.202500530)，本地 PDF `UPA/pdf/Li 等 - 2026 - A Double‐Layer Microneedle Patch Containing Methylprednisolone and Upadacitinib‐Loaded Mesoporous Si.pdf`，PDF pp.1、4、6 | 论文将 UPA 与 SBA-15 形成复合物，并纳入 MeHA/明胶-PVA 双层微针；PDF p.4 方法写 100 mg SBA-15 分散于 10 mL 水，加入 20 mg UPA，室温搅拌 8 h、真空 2 h。研究对象是银屑病经皮微针。 | 可作为 SBA-15 与 UPA 有直接接触先例；给出一个需重新评估的工艺观察点。 | 不是口服或 IBD 研究；不能证明 SBA-15 粒径/孔批次、装载量、游离药回收或本项目胃肠释放。文中局部水相条件也不是跨材料比较的已验证窗口。 |
| Xiong et al. 2025，DOI [10.1021/acs.molpharmaceut.5c00647](https://doi.org/10.1021/acs.molpharmaceut.5c00647)，本地 PDF `UPA/pdf/Xiong 等 - 2025 - Preparation and Evaluation of Upadacitinib-Loaded Binary Ethosomal Hydrogel A Topical Delivery Syst.pdf`，PDF pp.1–5 | UPA 被制备为醇质体并装入卡波姆水凝胶，用于银屑病外用/经皮；制剂用 DSC/XRD/TEM/DLS 与超滤等方法表征。 | 提醒 UPA 制剂表征与剂型路线必须按给药途径解释。 | 外用/皮肤渗透文献不是口服结肠靶向，也不是 UPA–MOF 证据。 |
| Si et al. 2025，DOI [10.1002/adhm.202501160](https://doi.org/10.1002/adhm.202501160)，本地 PDF `01_科研文献/原始20篇IBD文献/pdf/Si 等 - 2025 - CD‐MOF Based pHROS Sensitive 5‐ASA Delivery System for Ulcerative Colitis Therapy.pdf`，PDF pp.1、3–5、12–13 | γ-CD-MOF 被用于 5-ASA；5-ASA@CD-MOF 再进入藻酸盐/L-精氨酸复合微球，用于口服 UC 研究。论文把 pH/ROS 响应归于 5-ASA 配方与 SA-LA 体系；Figure 1 报告 CD-MOF、载药粉末等表征，未建立与本项目 CCDC 单晶相/批次相同。 | 是 γ-CD-MOF/藻酸盐工艺先例；给后续控制组和结构表征提供可比项目。 | 药物不是 UPA；不能迁移 UPA 的孔内位置、装载量、pH/ROS 响应或安全性。 |
| Zr-MOF 水中稳定性原始研究，DOI [10.1039/D4QI01366B](https://doi.org/10.1039/D4QI01366B)，[RSC 全文](https://pubs.rsc.org/en/content/articlehtml/2024/qi/d4qi01366b)，2024 年，MOF-808 Fig.3/Table 2 | 论文在其水相、端基与定时条件下报告：自然 pH≈3.8 未检出 BTC；4 h pH 7/8 条件的 BTC 浸出约 5%/33%，且结晶性与 N₂ 孔隙也发生变化。 | MOF-808 每个真实批次都需要按拟用介质实测框架/配体与 Zr 浸出、PXRD/孔隙变化；要同时看配体释放和孔结构。 | 不支持“MOF-808 通用耐水”或“只要 BTC 低就结构稳定”；论文是特定模型与催化水相，不是 UPA 制剂或所有端基。 |

## 疾病、给药路线与系统暴露边界

UC 与 CD 是不同 IBD 表型；局部直肠给药、口服胃/小肠通过和全身口服给药也不是可互换的暴露路线。当前 FDA/DailyMed 标签列有成人 UC 与 CD 等适应证、对应的口服制剂和限制；盒装警告包括严重感染、死亡、恶性肿瘤、MACE 与血栓风险。[当前 RINVOQ/RINVOQ LQ 标签](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2966aec7-2ef0-923c-d8ff-fe1a957bf095)；[FDA JAK 抑制剂安全通告](https://www.fda.gov/drugs/drug-safety-and-availability/fda-requires-warnings-about-increased-risk-serious-heart-related-events-cancer-blood-clots-and-death)。把 UPA 放入 MOF 不构成降低全身暴露、局部增效、降低不良反应或改剂量的证据；这些只能在合适的药代/安全研究中检验。V8 只设计体外方法学与材料机制小试；细胞、动物与临床结论均不在本轮范围。

Si 等 2025 里的 pH/ROS 逻辑来自 5-ASA 与 SA-LA 微球，不得标注成 UPA 的已证实触发机制。Mow 等 2026 的 SGF/SIF pH 也只是特定模型条件；本项目应记录胃、小肠、结肠阶段所用介质、pH、离子/缓冲组成和时长，不把单个 pH 当所有患者或疾病部位的常数。

## 进入第一批载药前的药学清单

1. 取得 UPA API 原始 CoA、供应商、批号、盐/水合物形态、assay basis 与含量；明确实际投料换算到无水游离碱当量。不能用市售缓释片粉末替代 API。
2. 对拟用溶剂或缓冲介质测实际 UPA 溶解度、析出时间、容器/滤膜损失、避光及室温/37°C母体稳定性；确认三个载体有无共同可比介质。失败则分开做工艺可行性，不横向排名。
3. 建立 UPA 母体与降解峰的 RP-HPLC/LC-MS 方法：空白材料/介质基质专属性、标准曲线、加标回收、稀释完整性、滤膜/器皿回收、样品/储液稳定性、LOD/LOQ 与接受区间；阈值在真实样本采集前冻结。
4. 对 γ-CD-K、MOF-808 与 SBA-15 实际批次记录身份、批号、干基、水合/残溶、活化、PXRD/吸附结果及对应元素/连接体浸出。方法未验证、批次身份不明或空白材料即解体时不得进入跨材料载药比较。
5. 只有上述门通过，才按 `08_实验研究设计/V8_第一批UPA实验预注册与否证矩阵.md` 开始小试；任何实验数据均须保留仪器原件并写入 1.1 Bundle。
