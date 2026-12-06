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
