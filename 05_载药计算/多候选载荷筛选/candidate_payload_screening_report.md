# Phase 11｜IBD 候选活性小分子载荷筛选报告

**版本日期：** 2026-11-24（Asia/Singapore）  
**证据截止：** 2026-11-24 检索/访问；监管标签为当日 DailyMed 所载版本。  
**执行边界：** 本阶段**没有开展任何湿实验**。所有“适配性”结论均为文献证据分层、分子几何与刚性周期模型硬球筛选；不是载药率、吸附能、扩散系数、释放率、安全性或疗效结论。动物的 GO/NO-GO 维持 **NO-GO**。

> 本报告的项目内部证据等级（A–E）只用于候选分层，不替代 GRADE，也不构成治疗推荐。临床证据与药剂学/载体适配性**分开评价**，不合并为“疗效总分”。

---

## 1. 一句话结论

在 13 个长名单候选中，**5 个值得保留进入下一轮载体研究**：**budesonide（先导）、upadacitinib（项目基线/对照）、curcumin（天然产物先导）、quercetin（临床前探针）、mesalamine（已批准 UC 基准）**。  
**berberine、resveratrol、etrasimod 暂缓（HOLD）**；**tofacitinib、ozanimod、EGCG、sulforaphane、urolithin A 本轮排除（EXCLUDE）**。  
最重要的反证是：curcumin 的临床证据并不一致（2025 Meta 分析阳性但 I²=80%，2026 RCT 未见显著缓解率差异）；5-ASA 虽最容易进入 MOF-808 理论孔道，但 2–4.8 g/日的临床剂量使“载体质量经济性”成为硬约束；curcumin 与 quercetin 的强金属螯合位点可能直接破坏 Zr/Zn 节点，不能只因“天然抗氧化”就视为良好载荷。

---

## 2. 本阶段做了什么、没做什么

### 2.1 已完成

1. 阅读并冻结 V10 基线：根 `AGENT.md`、`README.md`、研究导航、V10 执行报告、UPA 分子/载药/结构/孔道/实验设计/候选材料归并版与代码 README。
2. 本地文献去重：确认 `Si 2025`（5-ASA/γ-CD-MOF）、`Liang 2026`（curcumin-Zn-MOF）、`Zhao 2025`（quercetin/CD-MOF）、`Li 2026`（UPA/SBA-15 微针）等原件已在库，**未重复下载**。
3. 外部核验：7 个 FDA/DailyMed 标签、ACG 2025 UC/CD 指南、15 项人体研究/系统评价（PubMed/Europe PMC）、13 个 PubChem 身份记录；4 篇开放全文（PMC）落盘。
4. 分子库：13 个候选的化学身份、PubChem/RDKit 描述符、ETKDGv3/MMFF94s 构象（每态保留 5 个低能构象）、方向性 vdW 尺寸。
5. 多载荷几何：8 个载荷微观态 × 7 个 V10 过门 MOF-808 模型 × 150 次静态姿态（共 8,400 次）+ 56 条周期内部路径检查。
6. 六张核心 CSV + 本报告 + 证据缺口清单 + 执行报告。

### 2.2 未做（明确边界）

- 未做本项目载药、释放、稳定性、PXRD/BET/ICP、细胞、动物或 PK 实验。
- 未计算吸附能、结合自由能、MD、对接分数或“载药概率”。
- 未把 γ-CD-K 的 CCDC 结构当作已活化定量孔模型；未对 γ-CD-K 做跨材料孔径排名。
- 未把 SBA-15 的文献孔径当作本项目批次数据。
- 未核验 EMA/NMPA 标签；**不得用 FDA 状态替代欧盟/中国批准状态**。
- 未取得 budesonide CORE、mesalamine ASCEND、tofacitinib/ozanimod/etrasimod 等付费全文；这些行标记 `ABSTRACT_ONLY`。

---

## 3. 证据分层标准（本项目内部）

| 等级 | 定义 | 本阶段对应 |
|---|---|---|
| A | 有当前监管机构 IBD 适应证 + 高质量临床证据（按具体适应证/制剂/表型） | 6 个获批小分子，在其**标签适应证内** |
| B | 有指南/多项 RCT 或系统评价支持，但适应证或地区标签有限 | 本阶段无候选达到；curcumin 因异质性与阴性 RCT 未上调 |
| C | 有小样本人体试验/探索性临床证据，结论不确定 | curcumin、berberine、resveratrol |
| D | 只有细胞、类器官或动物结肠炎模型 | quercetin（本地 DSS 小鼠 + CD-MOF 载体研究） |
| E | 仅间接机制或其他疾病证据；或无该表型直接证据 | 各 UC-only 药物在 CD 名下；无 CD 证据的天然产物 |

**关键规则：** 一个分子可以同时是“UC 的 A”和“CD 的 E”。本报告因此把 UC 与 CD 分开列级，不把一个适应证的证据外推到另一个。

---

## 4. 候选长名单（13 个）

| # | 候选 | 类别 | 机制/定位 | UC 等级 | CD 等级 | 决策 |
|---:|---|---|---|---|---|---|
| 1 | Mesalamine / 5-ASA | 已批准 | 氨基水杨酸 | A | E | INCLUDE（基准） |
| 2 | Budesonide | 已批准 | 局部糖皮质激素 | A | A | INCLUDE（先导） |
| 3 | Upadacitinib | 已批准/项目基线 | JAK1 | A | A | INCLUDE（基线） |
| 4 | Tofacitinib | 已批准 | pan-JAK | A | E | EXCLUDE |
| 5 | Ozanimod | 已批准 | S1P1/5 | A | E | EXCLUDE |
| 6 | Etrasimod | 已批准 | S1P1/4/5 | A | E | HOLD |
| 7 | Curcumin | 天然纯品 | 多酚/抗氧化 | C | E | INCLUDE（天然先导） |
| 8 | Berberine | 天然纯品 | 异喹啉生物碱 | C | E | HOLD |
| 9 | Quercetin | 天然纯品 | 黄酮 | D | D | INCLUDE（临床前探针） |
| 10 | Resveratrol | 天然纯品 | 二苯乙烯 | C | E | HOLD |
| 11 | EGCG | 天然纯品 | 儿茶素 | E | E | EXCLUDE |
| 12 | Sulforaphane | 天然纯品 | 异硫氰酸酯 | E | E | EXCLUDE |
| 13 | Urolithin A | 天然纯品（微生物代谢物） | 鞣花酸代谢物 | E | E | EXCLUDE |

**为什么不是 15 个：** 本阶段只扩展到能明确单体的纯化小分子；未纳入中药复方、饮片、标准提取物（如总姜黄素、绿茶提取物）和未定结构多酚。这样避免把“提取物”的临床证据误记到某个单体头上。

---

## 5. 监管适应证核验（FDA，2026-11-24 访问）

> 以下均为 **US FDA 标签**。EMA/NMPA 未核验（`NOT_VERIFIED_THIS_PHASE`），不得互相替代。

| 分子 | 产品/标签 | 标签适应证（摘要） | 年龄/严重度 | 标签版本 | 剂量要点 |
|---|---|---|---|---|---|
| Mesalamine | Lialda DR tablet | 成人轻中度 UC 的诱导与维持；≥24 kg 儿童轻中度 UC | 成人/儿童；轻中度 | effective 2026-10-26 | 2.4–4.8 g/日，随餐 |
| Budesonide（UC） | Uceris ER tablet (MMX) | 活动性轻中度 UC 的**诱导缓解** | 成人；轻中度 | effective 2024-10-21 | 9 mg/日，晨服，8 周 |
| Budesonide（CD） | Budesonide DR capsule | 回肠和/或升结肠轻中度活动性 CD（≥8 岁）；成人轻中度 CD 临床缓解**维持最多 3 个月** | ≥8 岁；轻中度 | effective 2025-04-30 | 9 mg/日 |
| Upadacitinib | RINVOQ / RINVOQ LQ | 中重度 UC 与 CD，TNF 抑制剂应答不足/不耐受（或 TNF 不宜且有≥1 种系统治疗） | 成人；中重度 | effective 2026-06-30 | UC 诱导 45 mg×8 周，维持 15/30 mg；CD 诱导 45 mg×12 周，维持 15/30 mg |
| Tofacitinib | XELJANZ / XR | 中重度 UC，TNF 抑制剂应答不足/不耐受；**无 CD 适应证** | 成人；中重度 | effective 2026-11-10 | 10 mg BID×8 周，维持 5/10 mg BID |
| Ozanimod | ZEPOSIA | 中重度 UC；另有多发性硬化；**无 CD 适应证** | 成人；中重度 | effective 2026-04-16 | 0.92 mg/日（1 mg HCl） |
| Etrasimod | VELSIPITY | 中重度 UC；**无 CD 适应证** | 成人；中重度 | effective 2025-08-18 | 2 mg/日（精氨酸盐） |

**必须同时记录的两个“标签—指南不一致”：**

1. **Budesonide CD 标签**允许“维持最多 3 个月”，但 **ACG 2025 CD 指南**对 budesonide 维持治疗为“recommended against”。本报告保留两者，不把标签文字改写成“指南推荐长期维持”。
2. **Budesonide UC（MMX）标签**只写诱导；**ACG 2025 UC 指南**明确“recommend against systemic, budesonide MMX, or topical corticosteroids for maintenance”。因此不能把 UC 的 budesonide 写成维持治疗。

**5-ASA 的 CD 边界：** Lialda 标签无 CD 适应证；**ACG 2025 CD 指南**对轻中度腔内 CD 的 mesalamine 为“strongly discouraged for both induction and maintenance”。因此本报告把 mesalamine 的 CD 等级定为 **E**，并明确区分“UC 的 A”与“CD 的不推荐”。

---

## 6. 人体临床证据逐项解读

完整字段见 [`clinical_trial_extraction.csv`](clinical_trial_extraction.csv)。以下只抓对本项目决策最关键的数字与限制。

### 6.1 已批准小分子

| 试验 | 设计/样本 | 关键结果 | 对本项目的含义 |
|---|---|---|---|
| UPA UC（U-ACHIEVE/U-ACCOMPLISH） | 3 项 III 期；UC1 474、UC2 522、UC3 451 | 诱导临床缓解 26%/34% vs 5%/4%（p<0.0001）；维持 15/30 mg 优于安慰剂 | 批准证据强；但盒装警告与系统暴露是载体叙事必须面对的限制 |
| UPA CD（U-EXCEL/U-EXCEED/U-ENDURE） | 3 项 III 期；526/495/502 | 诱导缓解 49.5% vs 29.1%、38.9% vs 21.1%；维持 37.3%/47.6% vs 15.1% | CD 证据同样强；不能把 UC 结果直接搬到 CD |
| Tofacitinib（OCTAVE） | 3 项 III 期；598/541/593 | 诱导 18.5% vs 8.2%、16.6% vs 3.6%；维持 34.3%/40.6% vs 11.1% | UC 有效，但机制与 UPA 重复；无 CD |
| Ozanimod（True North） | III 期；诱导 645、维持 457 | 诱导 18.4% vs 6.0%；维持 37.0% vs 18.5% | UC 有效；分子大而柔，无载体先例 |
| Etrasimod（ELEVATE UC 52/12） | 2 项 III 期；433/354 | UC52：12 周 27% vs 7%，52 周 32% vs 7%；UC12：25% vs 6% | 低剂量、UC 有效；但分子大、带羧酸盐 |
| Budesonide MMX（CORE I） | III 期；509 | 8 周缓解 17.9%（9 mg）vs 7.4% 安慰剂（p=0.0143） | 局部作用、低剂量；UC 仅诱导 |
| Budesonide MMX（CORE I+II 汇总） | 改良 ITT 672 | 临床+内镜联合缓解 17.7% vs 6.2%（p=0.0002） | 支持诱导；不改变“不用于维持”的结论 |
| Budesonide CD（1994） | 双盲多中心；258 | 8 周缓解 51%（9 mg）vs 20% 安慰剂 | 回肠/升结肠 CD 的经典证据；老试验，需现代剂量/制剂复核 |
| Mesalamine（ASCEND II） | 随机双盲；386（主分析 268） | 6 周治疗成功 72% vs 59%（4.8 vs 2.4 g/日） | UC 剂量-效应证据；不是 CD 证据 |

### 6.2 天然来源纯化小分子

| 证据 | 设计/样本 | 结果 | 限制与反证 |
|---|---|---|---|
| Curcumin + mesalamine（2015, PMID 25724700） | 随机、双盲、安慰剂对照；n=50；3 g/日×4 周 | ITT 临床缓解 53.8% vs 0%（p=0.01）；内镜缓解 38% vs 0% | 单中心规模小、样本量小、效应量极大；需独立重复 |
| Curcumin Meta（2025, PMID 39612780） | 8 RCT、482 例 | 临床缓解 RR 2.33（95% CI 1.25–4.34；I²=80%）；内镜缓解 RR 4.17（0.63–27.71，NS） | 异质性很高；内镜证据不显著；不能只引用阳性汇总 |
| Curcumin RCT（2026, PMID 42889712） | 随机对照；n=60；2 g/日×2 月 | **缓解率无显著差异**；SCCAI 变化 -2.76 vs -0.87（p=0.0004），但对照组也从 5.13 降至 3.65 | 与 2015 阳性试验方向不完全一致；说明“curcumin 一定有效”不成立 |
| Berberine + 5-ASA Meta（2024, PMID 39241013） | 10 RCT、952 例 | 临床有效率 RR 1.22（1.15–1.30）；Baron 评分、DAI 改善 | 试验异质、含中文文献；作者明确呼吁低偏倚 RCT；不能当作获批治疗 |
| Resveratrol 先导（2015, PMID 26002728） | 随机双盲安慰剂对照；n=50；500 mg/日×6 周 | TNF-α、hs-CRP、NF-κB 下降；临床活动指数 32.72→47.64 vs 35.54→41.08（摘要称“下降”但印刷数值上升，方向不解释） | 小样本先导；缓解不是主要终点；不能夸大为“临床缓解” |
| Dietary polyphenol Meta（2026, PMID 42942906） | 19 RCT、1048 例 | UC 临床缓解 OR 5.98（3.08–11.59）；内镜缓解 OR 10.81（1.67–69.93，不精确）；**CD 证据不足，未合并** | 不能把 UC 的汇总效应外推到 CD；安全性报告稀疏 |
| Quercetin | 本阶段未检出人体 IBD 试验 | 只有 DSS 小鼠/细胞与载体研究 | 按 D 级管理；不能写“人体有效” |
| EGCG / sulforaphane / urolithin A | 本阶段未检出人体 IBD 试验 | 未取得直接 IBD 临床前证据；仅有一般抗氧化/抗炎或非 IBD 文献线索 | 按 E 级管理；需先补直接结肠炎模型文献 |

**结论：** 天然产物中只有 **curcumin** 具备“多项 RCT + Meta 分析”的体量，但正因存在 2026 阴性 RCT 与 I²=80%，只能定为 **C**，不能定为 B。Berberine 和 resveratrol 同样是 C；quercetin 及以后是 D。**没有一种天然产物达到“已获批 IBD 治疗”或“已证实人体疗效”的级别。**

---

## 7. 分子化学身份与药剂学数据

完整字段见 [`molecular_properties.csv`](molecular_properties.csv) 与 [`化学身份.csv`](../../03_UPA分子研究/候选活性小分子库/化学身份.csv)。

| 候选 | 分子式 | MW | XLogP3 | TPSA | HBD/HBA | 可旋转键 | pKa（实验） | 盐/水合物 |
|---|---|---:|---:|---:|---|---:|---|---|
| Mesalamine | C7H7NO3 | 153.14 | 1.3 | 83.6 | 3/4 | 1 | NOT_VERIFIED | 游离酸 |
| Budesonide | C25H34O6 | 430.50 | 2.5 | 93.1 | 2/6 | 4 | 无生理范围可电离基团 | 游离醇 |
| Upadacitinib | C17H19F3N6O | 380.40 | 2.7 | 78.3 | 2/6 | 3 | 4.7（FDA 审评，弱碱） | 半水合物 |
| Tofacitinib | C16H20N6O | 312.37 | 1.5 | 88.9 | 1/5 | 3 | NOT_VERIFIED | 枸橼酸盐 |
| Ozanimod | C23H24N4O3 | 404.50 | 3.1 | 104.0 | 2/7 | 7 | NOT_VERIFIED | 盐酸盐 |
| Etrasimod | C26H26F3NO3 | 457.50 | 6.4 | 62.3 | 2/6 | 6 | NOT_VERIFIED | 精氨酸盐 |
| Curcumin | C21H20O6 | 368.40 | 3.2 | 93.1 | 2/6 | 8 | NOT_VERIFIED（β-二酮，常报 ~8） | 游离多酚 |
| Berberine | C20H18NO4+ | 336.40 | 3.6 | 40.8 | 0/4 | 2 | 不适用（永久季铵阳离子） | 常用氯化物；研究品盐型未核 |
| Quercetin | C15H10O7 | 302.23 | 1.5 | 127.0 | 5/7 | 1 | NOT_VERIFIED（多酚多级） | 游离黄酮 |
| Resveratrol | C14H12O3 | 228.24 | 3.1 | 60.7 | 3/3 | 2 | NOT_VERIFIED（常报 ~9） | 游离二苯乙烯 |
| EGCG | C22H18O11 | 458.40 | 1.2 | 197.0 | 8/11 | 4 | NOT_VERIFIED | 游离儿茶素 |
| Sulforaphane | C6H11NOS2 | 177.30 | 1.4 | 80.7 | 0/4 | 5 | NOT_VERIFIED | 游离异硫氰酸酯 |
| Urolithin A | C13H8O4 | 228.20 | 2.3 | 66.8 | 2/4 | 0 | NOT_VERIFIED | 游离苷元 |

**重要限制：**

- pKa 只在 UPA 上有本项目已核验的实验值（4.7，FDA 临床药理审评）。其余 `NOT_VERIFIED_THIS_PHASE`；**没有用预测值冒充实验值**，也没有用中性 canonical SMILES 当作胃肠 pH 下的真实微观态。
- 溶解度只记录有出处的定性/定量值：UPA 0.2 mg/mL（37 °C 纯水）；budesonide“practically insoluble in water”；etrasimod 精氨酸盐“slightly soluble”；ozanimod HCl“freely soluble”；curcumin/quercetin 的“practically insoluble/poorly soluble”来自本地全文的文献陈述，不是本项目测量。
- `microstates_modelled` 列明确区分“中性酸/羧酸根”“中性/7-酚氧负离子”“季铵阳离子”等；这些是**建模微观态**，不是溶液物种分数。
- 13 个候选的 2D/3D SDF、构象 CSV 与参数在 [`03_UPA分子研究/候选活性小分子库/`](../../03_UPA分子研究/候选活性小分子库/README.md)。UPA 复用 V8/V10 的 SDF，未重新生成一套不兼容结构。

---

## 8. 与 MOF-808 的几何适配性（仅模型层）

### 8.1 方法

- 宿主：V10 已通过化学门控的 **7 个 Yang 2021 pristine MOF-808 周期模型**（I、II、V、VIII、XI、XV、XVI）；理论模型，不是本项目批次。
- 客体：本阶段 6 个分子/8 个微观态的 MMFF94s 低能构象；UPA 沿用 V10 结果，不重复跑。
- 静态：每模型/每态 150 次随机平移+随机四元数取向；半径缩放 0.90/1.00/1.10；周期最小像碰撞。
- 路径：8×8×8 空间网格、12 个四面体取向、15° 取向边插值、0.50 Å 平移边插值；目标为周期内沿 a 半胞的几何连通。
- Zeo++ 参考：15 个过门模型的 **Df 11.472–13.343 Å**、**Di 16.799–18.700 Å**（V10 高采样主比较）。

### 8.2 结果

完整矩阵见 [`mof_payload_compatibility.csv`](mof_payload_compatibility.csv)。

| 载荷/微观态 | 最大 vdW 尺寸 Å | 最小截面 Å | 尺寸判断 | 1.00 半径静态无碰撞/1050 | 有内部路径的模型 |
|---|---:|---:|---|---:|---|
| Mesalamine 中性酸 | 9.61 | 3.47 | 截面< Df 且长轴< Di | 226 | I |
| Mesalamine 羧酸根 | 9.60 | 3.50 | 截面< Df 且长轴< Di | 222 | I, VIII |
| Budesonide 中性 | 15.42 | 7.99 | 截面< Df；长轴接近但< Di 下限 | 47 | VIII, XVI |
| Curcumin 中性 | 18.65 | 8.04 | 截面< Df；长轴接近 Di 上限 | 31 | 无 |
| Quercetin 中性 | 14.50 | 5.09 | 截面< Df 且长轴< Di | 92 | II |
| Quercetin 7-酚氧负离子 | 14.23 | 4.76 | 截面< Df 且长轴< Di | 77 | I, XV |
| Resveratrol 中性 | 14.71 | 4.39 | 截面< Df 且长轴< Di | 103 | XI |
| Berberine 季铵阳离子 | 17.05 | 5.91 | 截面< Df；长轴接近 Di 上限 | 54 | I, XVI |
| UPA（V10 参考） | ~16.75 | ~5.77–8.91 | V10 已做 7 模型/4200 次 | 4 条路径/49 条记录 | 见 V10 |

**读法（必须同时读）：**

1. **静态命中不是“能进入”。** 只要分子在晶胞内某处找到一个无碰撞姿态，就会计入；这与“从晶体外表面经孔口进入”不是同一件事。
2. **路径命中也不是“能扩散”。** 它只是固定刚性模型、固定半径、有限网格下的周期内部几何见证；未找到路径同样不证明不存在。
3. **5-ASA 的几何“容易”是尺寸必然结果**（最小截面 ~3.5 Å），但这不等于高载药量；其临床剂量 2–4.8 g/日，若按载体/药物质量比换算，所需载体量可能不可接受。这是本报告把它保留为“基准”而不是“先导”的原因之一。
4. **Curcumin 在本次 7 模型/150 次采样下无内部路径**，且最大尺寸 18.65 Å 接近 Di 上限；这与其强金属螯合风险叠加，说明它更适合探索“作为框架配体”的 CUR-MOF 路线，而不是简单孔内客体。
5. **Budesonide 在 VIII、XVI 找到内部路径，Quercetin 在 II（中性）/I、XV（阴离子），Resveratrol 在 XI，Berberine 在 I、XVI。** 这些是“值得做真实载药小试”的几何线索，但不是成功概率。

### 8.3 化学相互作用与配位竞争风险

| 载荷 | 关键官能团 | 与 Zr/Zn 节点风险 | 主要相互作用 | 载体证据类型 |
|---|---|---|---|---|
| Mesalamine | 羧酸、酚、苯胺 | **中高**：羧酸/酚可竞争配位；苯胺可氢键/配位 | H-bond、静电、π | γ-CD-MOF/藻酸盐**客体**（Si 2025） |
| Budesonide | 缩醛、羟基、酯 | **低中**：无 catechol/羧酸；羟基可 H-bond | H-bond、疏水 | 无 MOF 先例 |
| UPA | 酰胺、杂环 N、CF3 | **中**：N 供体可配位但位阻大 | H-bond、π、疏水 | 无 MOF；SBA-15 仅为外用微针先例 |
| Curcumin | β-二酮/烯醇、酚 | **高**：强金属螯合；已知可作 Zn-MOF 配体（CCDC 1039284） | 螯合、π、H-bond | **框架配体**（Liang 2026）与 CD-MOF 客体两条不同路线 |
| Berberine | 季铵 N、亚甲二氧基 | **低**：无螯合口袋；永久阳离子 | 阳离子-π、静电、疏水 | 非 MOF 微胶囊先例 |
| Quercetin | 邻苯二酚、3-OH/4-酮 | **高**：强金属螯合、易氧化 | 螯合、H-bond、π | CD-MOF 中的 **TPP 偶联物客体**（Zhao 2025），不是游离 quercetin |
| Resveratrol | 酚 | **中**：酚可 H-bond；螯合弱 | H-bond、π、疏水 | 仅有二手 CD-MOF 文献线索 |

**不能混称的三种材料架构：**

1. **孔内/表面客体**：5-ASA@γ-CD-MOF、quercetin-TPP@CD-MOF、resveratrol@CD-MOF（后者仅二手）。
2. **活性分子作为框架配体**：curcumin-Zn-MOF（CUR-MOF，CCDC 1039284）。此时 curcumin 是骨架的一部分，不是“被装载的客体”；载药量、释放和稳定性机制都不同。
3. **分子-靶向基团复合物**：quercetin-TPP 是共价偶联物，不等同于 quercetin 单体。

---

## 9. γ-CD-K、SBA-15 与藻酸盐的边界

| 载体 | 本阶段可说的 | 不能说的 |
|---|---|---|
| γ-CD-K / CD-MOF | 已有 3 份 CCDC 结构；1967054/55 的八葡萄糖大环拓扑通过，1967053 仍有占位/身份冲突；文献孔窗约 4–8 Å | 不能给定量孔容/载药排序；未知客体不能当零质量；不能因 5-ASA 先例就说 UPA/curcumin 能进孔 |
| SBA-15 | 非 MOF 介孔 SiO2；UPA@SBA-15 有外用微针先例（Li 2026） | 不能把文献孔径当本项目批次；不能把外用/银屑病结果搬到口服 IBD |
| Alginate/Ca²⁺ | 后续复合基质候选；5-ASA/SA-LA 微球有 UC 先例 | 不能把 5-ASA 的 pH/ROS 响应迁移给 UPA；本项目未制备 |

---

## 10. 最终决策：INCLUDE / HOLD / EXCLUDE

### 10.1 INCLUDE（5 个，按下一轮优先级）

| 优先级 | 候选 | 保留理由 | 首要反证/风险 | 下一轮应先回答 |
|---:|---|---|---|---|
| 1 | **Budesonide** | 已批准 UC（诱导）与 CD（回肠/升结肠）；9 mg/日低剂量；局部作用机制与载体递送逻辑一致；MOF-808 几何有内部路径（VIII、XVI） | 无 MOF 先例；UC 不得写维持；CD 标签维持仅 3 个月且指南不推荐维持 | 真实载药量、洗脱可逆性、Zr/BTC 浸出、UC/CD 制剂区分 |
| 2 | **Upadacitinib** | 项目已有分子/微观态/几何基线；UC 与 CD 均批准；可直接与 V10 对照 | 盒装警告；不能声称载体降低系统暴露；V10 路径结果本身有限 | 真实载药/释放；与 V10 同条件复核；安全性叙事边界 |
| 3 | **Curcumin** | 天然产物中临床证据最多；已有 CUR-Zn-MOF 与 CD-MOF 两条载体先例；UC Meta 阳性 | 2026 RCT 阴性；I²=80%；强金属螯合；光/热/氧化不稳定 | 作为“客体”还是“配体”？两者不能混；降解产物与载量 |
| 4 | **Quercetin** | 已有 CD-MOF 纳米立方体临床前先例；几何尺寸适中；可作为“多酚-金属节点竞争”探针 | 仅 D 级；catechol 强螯合；TPP 偶联物不是 quercetin | 游离 quercetin 与偶联物的区分；节点稳定性 |
| 5 | **Mesalamine** | 已批准 UC 基准；唯一同时有“CD-MOF + 藻酸盐 + UC 体内数据”先例的载荷；几何最宽松 | 2–4.8 g/日剂量使载体质量经济性差；CD 不推荐；羧酸配位风险 | 载药量上限与剂量换算；作为阳性对照而非先导 |

**如果必须选 6 个：** 第一顺位替补是 **berberine**。理由不是临床证据更强，而是其“永久阳离子、无金属螯合”的化学性质与其余多酚形成互补；但必须先解决盐型/纯度、生物利用度和试验质量三个问题。

### 10.2 HOLD（3 个）

| 候选 | 暂缓理由 | 重新评估的触发条件 |
|---|---|---|
| **Berberine** | 10 RCT/952 例的 Meta 阳性，但试验异质、含中文文献、作者呼吁低偏倚 RCT；无 MOF 先例；季铵阳离子口服吸收差 | 出现独立、低偏倚、国际多中心 RCT；或明确其盐型/纯度与载体工艺 |
| **Resveratrol** | 只有一项 n=50 的 6 周先导；缓解不是主要终点；本地无 CD-MOF 全文，只有二手引用 | 取得并核验 CD-MOF 全文与原始数据；或出现更大的 UC RCT |
| **Etrasimod** | UC 已批准、2 mg/日低剂量有吸引力；但分子大（~22 Å）、带羧酸盐、无载体先例；首剂心脏监测 | 出现载体先例；或项目转向“UC-only 低剂量 S1P 载荷”问题 |

### 10.3 EXCLUDE（5 个）

| 候选 | 排除理由（本轮） |
|---|---|
| **Tofacitinib** | 与 UPA 同为 JAK 抑制剂，UC-only，安全性负担更广；加入只会重复 JAK 臂，不增加新的载体科学问题 |
| **Ozanimod** | 分子最大（~21.6 Å）、柔性高（7 可旋转键）、无载体先例、UC-only；首剂心脏监测 |
| **EGCG** | HBD/HBA 8/11、QED 0.21、易氧化、强金属螯合；无人体 IBD 证据；分析与稳定性风险过高 |
| **Sulforaphane** | 反应性异硫氰酸酯、挥发/不稳定；无人体 IBD 证据；不适合作为首批 MOF 载荷 |
| **Urolithin A** | 几何友好但无人体 IBD 证据、无载体先例；作为微生物代谢物，剂量与个体差异未解 |

**排除不等于否定临床价值。** 这是“本轮载体研究组合”的排除，不是对药物疗效的判断。

---

## 11. 敏感性分析：哪些权重会改变排序

本阶段不做伪精确加权总分；只做“结论对哪些假设敏感”的定性检查。

| 情景 | 排序变化 | 解释 |
|---|---|---|
| 更重视“已批准 + 临床证据” | budesonide、UPA、5-ASA 稳居前列；curcumin/quercetin 下降 | 监管证据不可由载体数据替代 |
| 更重视“低剂量/高 potency” | budesonide、UPA、etrasimod 上升；5-ASA 明显下降 | 5-ASA 的克级日剂量是载体质量经济性的硬约束 |
| 更重视“金属节点兼容/低配位风险” | budesonide、berberine、resveratrol 上升；curcumin、quercetin、5-ASA 下降 | catechol/β-二酮/羧酸是 Zr/Zn 竞争配位的高风险基团 |
| 更重视“已有载体先例” | 5-ASA、curcumin、quercetin 上升；budesonide/UPA 下降 | 但先例的药物/给药路线不同，不能直接迁移 |
| 更重视“几何可容纳/路径” | 5-ASA、resveratrol、quercetin 上升；curcumin 下降 | 几何只是必要条件，不是载药性能 |

**结论：** 前两名（budesonide、UPA）对权重变化最稳健；第 3–5 名（curcumin、quercetin、5-ASA）会随“临床证据/金属兼容/剂量经济性”权重互换。**不存在一个权重下都排第一的分子。**

---

## 12. 明确未成立的结论

1. 不能说任何天然产物“已获批治疗 IBD”或“已证实人体疗效”。
2. 不能说 5-ASA 是 CD 治疗药物；2025 ACG 对轻中度腔内 CD 的 mesalamine 为强烈不推荐。
3. 不能说 budesonide 是 UC 或 CD 的通用维持治疗；UC 指南反对维持，CD 标签仅限 3 个月且指南反对维持。
4. 不能说 tofacitinib/ozanimod/etrasimod 对 CD 有效；它们没有 CD 适应证。
5. 不能把 UPA 放入 MOF 说成“降低系统暴露/降低盒装警告风险”；没有 PK/安全数据。
6. 不能把静态硬球命中率称为“载药概率”；不能把周期内部路径称为“从外表面进入”或“扩散”。
7. 不能把 γ-CD-K 的 CCDC 结构当作已活化定量孔模型；不能给跨材料孔径排名。
8. 不能把 curcumin 的“框架配体”路线与“孔内客体”路线混为一谈；不能把 quercetin-TPP 偶联物等同于 quercetin 单体。
9. 不能把文献中其他药物/批次的载体数据迁移给本项目。
10. 不能把本报告的 A–E 等级当作 GRADE 或临床推荐。

---

## 13. 交付文件与复现

| 文件 | 内容 |
|---|---|
| [`candidate_payload_master.csv`](candidate_payload_master.csv) | 13 个候选的主表（身份、监管、等级、决策） |
| [`candidate_evidence_matrix.csv`](candidate_evidence_matrix.csv) | 32 条候选—来源证据行 |
| [`clinical_trial_extraction.csv`](clinical_trial_extraction.csv) | 15 项人体研究/系统评价逐项提取（32 字段） |
| [`molecular_properties.csv`](molecular_properties.csv) | 实验/预测分列的物化描述符 |
| [`mof_payload_compatibility.csv`](mof_payload_compatibility.csv) | 8 个载荷微观态的载体适配矩阵 |
| [`source_registry.csv`](source_registry.csv) | 47 条来源（DOI/PMID/标签/URL/本地路径/SHA/全文状态） |
| [`evidence_gaps_and_future_data_requirements.md`](evidence_gaps_and_future_data_requirements.md) | P0/P1/P2 证据缺口 |
| [`V11_MOF808多载荷几何_run01/`](V11_MOF808多载荷几何_run01/) | 原始几何运行（JSON/CSV/best-pose SDF） |
| [`../../99_执行报告/Phase11_候选IBD小分子筛选执行报告.md`](../../99_执行报告/Phase11_候选IBD小分子筛选执行报告.md) | 真实执行记录、命令、退出码、SHA |

**复现命令：**

```powershell
$env:PYTHONPATH = (Resolve-Path '.\07_科研代码\environments\python-3.12.10-site-packages').Path + ';' + (Resolve-Path '.\07_科研代码\src').Path + ';' + (Resolve-Path '.\07_科研代码\scripts').Path
python '.\07_科研代码\scripts\fetch_phase11_external_sources.py' --outdir '.\.tmp\runs\2026-11-24\phase11_candidate_payload_screening'
python '.\07_科研代码\scripts\build_phase11_payload_dataset.py' --rawdir '.\.tmp\runs\2026-11-24\phase11_candidate_payload_screening\raw' --n-conformers 60 --keep-per-state 5
python '.\07_科研代码\scripts\sample_payloads_v11_multimodel_geometry.py' --models I II V VIII XI XV XVI --trials-per-state 150 --seed 20261124
python '.\07_科研代码\scripts\build_phase11_tables.py'
```

**证据等级说明：** A–E 是本项目内部工作标签，不是 GRADE；所有“有效/缓解”数字均来自表中所列原始研究/标签，未做本项目实测。
