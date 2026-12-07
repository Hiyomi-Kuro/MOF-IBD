# MOF晶体结构来源、晶相、化学审计｜阶段归并版

## 截至V10当前状态

Yang 2021官方原始周期CIF共18个pristine与9个sulfated；V10对18个pristine模型逐节点审计，15个通过模型计算门、3个因组成/甲酸根拓扑/孔水差异保持阻断。γ-CD-K的CCDC 1967054/55可以支持八葡萄糖宏环拓扑，1967053占位未解决；三个单晶条目均不等于项目实际制剂载体活化结构。CCDC网站component name（α-CD）与2020文章γ-CD-K对照仍未完全澄清。未开展实验，不得声称真实批次一致。

本文件仅合并历史**说明和审计Markdown**，原始CIF、源模型、派生坐标、哈希、Table S1 JSON/CSV均未合并或移动；不以本文件替代原始复现证据。

## 内容来源

1. 04_MOF_MCOF/MOF-808晶体结构深度审计报告.md
2. 04_MOF_MCOF/MOF胃肠环境稳定性与风险分析.md
3. 04_MOF_MCOF/结构文件/V6_结构交接_2026-10-23.md
4. 04_MOF_MCOF/结构文件/V6_结构验证报告_2026-10-23.md
5. 04_MOF_MCOF/结构文件/V7_结构自动导入与人工下载入口.md
6. 04_MOF_MCOF/结构文件/V8_补件事件门与来源审计.md
7. 04_MOF_MCOF/结构文件/V9_γCDK晶相与糖环身份交叉核验报告.md
8. 04_MOF_MCOF/结构文件/V10_CCDC_结构身份与宏环拓扑再核验.md
9. 04_MOF_MCOF/结构文件/V10_Yang_18模型化学完整性审计.md

---

## 来源文档 1｜MOF-808晶体结构深度审计报告.md

来源：04_MOF_MCOF/MOF-808晶体结构深度审计报告.md

> 此节按历史阶段原样保留。具体孔径/结构审计以对应CSV/JSON和原始CIF为准。

# MOF-808 晶体结构深度审计报告

审计日期：2026-10-23  
对象：`结构文件/CIF/MOF-808_COD-4121463.cif`（原始 COD CIF；未改写）  
目的：判定该结构能否为真实孔径/UPA 放置计算提供有效输入。

## 决策

**该 CIF 不能作为唯一真实有序框架直接计算 PLD/LCD。** Gemmi 成功解析并展开空间群，但“可解析”不等于“计算就绪”。19/25 个非对称单元位点为部分占位，存在两个无序组，且数个 Zr–O 配位 O 位点占位率为 0.5。没有选择、修复这些互斥位点的充分实验或化学依据；因此停止构建唯一有序模型并阻止正式孔径结果。

## 输入与来源完整性

- 来源：Crystallography Open Database COD 4121463，原始结构论文 DOI [10.1021/ja500330a](https://doi.org/10.1021/ja500330a)，[COD 条目/原始 CIF](https://www.crystallography.net/cod/4121463.cif)。
- SHA-256：`d114abff4615254ed37cb0fafd82af7dc0d8884878f1de5445c3502d3b955da7`
- 文件大小：18,881 bytes。
- 原文件复制到 `结构文件/计算就绪结构/来源原始文件/`；没有对源文件改写。
- 复现脚本：`07_科研代码/scripts/deep_cif_audit.py`；结果 JSON：`结构文件/CIF/MOF-808_COD-4121463_deep_audit.json`。

## 晶胞与组成核验

| 项目 | CIF/Gemmi 结果 |
|---|---:|
| 晶系/空间群 | cubic，Fd-3m，No. 227 |
| 晶胞参数 | a=b=c=35.0764 Å；α=β=γ=90° |
| 本地计算晶胞体积 | 43156.3833 Å³ |
| CIF 报告体积 | 43156(2) Å³；与计算值一致 |
| `_chemical_formula_sum` | C24 H6 O44.35 Zr6 |
| 非对称单元记录 | 25：Zr 1、O 18、C 5、H 1 |

Gemmi 对称扩展给出 2,960 个位点（其中包含无序替代位点，而非 2,960 个独立框架原子）：Zr 96、O 2,192、C 576、H 96。按占位率加权的常规晶胞组成是 C384 H96 O709.6 Zr96；归一化到 Zr6 后恰为 C24 H6 O44.35 Zr6。该一致性确认占位率读取与晶胞倍数关系，但不解决各替代位点在同一晶体中的实际关联方式。

## 无序、配位与化学检查

- 非对称单元位点占位率范围 0.10–1.00；19 个非 1 占位位点。disorder group 1、2 均存在。
- CIF `_geom_bond` 表中 Zr–O 距离为 2.0361–2.3040 Å。多个键关联的 O 位点是 0.5 占位并带 disorder group。这里的表列值是原始 CIF 几何记录；近邻距离不能补足占位相关性或节点封端化学。
- 对称扩展的最近 Zr–O 距离范围约 2.03609 Å；这是几何诊断量，不是配位数或有序模型证明。
- O14 的分数坐标记录为 (1.502, 1.002, −0.252)，在晶胞范围外。晶体坐标允许周期等价位置，因此不将其判作坏坐标；分析时应按周期边界映射。
- 未发现 `_atom_site_charge`，所以未完成框架总电荷/节点封端验证。
- CIF 没有足够明确的组分标签把高度部分占位 O/C 位点可靠地分成框架、客体或溶剂。审计未凭空间位置猜测水/溶剂身份。
- CIF 有局部 `_geom_bond` 数据，但尚未对周期展开框架完成键连通图、连接体完整性与各 Zr₆ 节点封端的化学验证。

## 修复与模型选择

本轮**不做结构修复**。将所有 occupancy 改为 1、删除低占位 O/C、随机选择 disorder group 或用宽松距离阈值补键都会引入未经验证的结构假设，尤其可能改动 Zr₆ 节点配位及孔窗。没有生成所谓经验证的计算 CIF。

2021 年 Yang 等的同行评审论文明确研究了 MOF-808 不同周期配位结构，并说明 SI 含多种 MOF-808 和硫酸化模型 CIF；论文以计算晶格常数与实验值比较，并对 N₂/Ar 吸附等温线作了验证。[RSC 原始论文/补充文件页面](https://pubs.rsc.org/en/content/articlelanding/2021/ma/d1ma00330e)。本轮对 RSC 文章和 SI 的下载请求均返回 403，故尚不能将其 18 个模型作为本地输入；不声称使用或验证了其中任一模型。

## 可复现审计与下一道放行门

深度审计数据和脚本已保留。孔径分析输入必须同时满足：占位/替代无序有化学上可辩护的解析；周期键连通、Zr 配位和连接体完整；客体/溶剂状态有说明；净电荷/封端成立；源、处理步骤和哈希可追溯。之后才可用官方基准结构验证软件解析、单位、半径选项和采样收敛。

## 结论

COD-4121463 是真实、可追溯且基础晶胞信息自洽的实验来源 CIF；它不是已验证的有序孔道模型。结构审计门控为 **FAIL for PLD/LCD; PASS for CIF syntax/cell/symmetry diagnostics**。MOF-808 孔径、可达体积、比表面积、通道维度与 UPA 孔内进入均未从此文件计算。



---

## 来源文档 2｜MOF胃肠环境稳定性与风险分析.md

来源：04_MOF_MCOF/MOF胃肠环境稳定性与风险分析.md

> 此节按历史阶段原样保留。具体孔径/结构审计以对应CSV/JSON和原始CIF为准。

# MOF-808 胃肠环境稳定性与风险分析

日期：2026-10-23  
材料：MOF-808 (Zr-BTC)，目标场景为口服 UPA/藻酸盐复合物。此处讨论材料风险，不是本项目实测。

## 最新证据与适用边界

Hsieh 等 2026 年原始研究将 MOF-808 暴露于九种常见未缓冲水系电解质和九种 0.1 M 缓冲液，并检查暴露后结晶度、形貌、孔隙度和离子吸附；原文摘要确认介质组成是研究变量。[Wiley 原始论文](https://onlinelibrary.wiley.com/doi/10.1002/ijch.70030)。该页说明作者未共享研究数据，SI PDF 虽列出但当前下载返回 HTTP 403，故未能逐图核查完整方法、时间点与全部数值。

2026 年一篇综述对上述实验结果的二次归纳称：0.1 M 酸性/中性电解质 2 h 后通常保留结晶度与孔隙；强碱 NaOH 会破坏；缓冲液影响不只由 pH 决定，acetate/citrate/MOPS 较温和，ammonium/bicarbonate/Tris 出现部分长程有序损失，PBS/carbonate/borate 破坏更严重，并报告 PBS 处理后 BET 约 35 m²/g。[二次综述](https://www.mdpi.com/2076-3417/16/12/6133)。这些细节在本轮只能按二手综述引用，不能当作已复核的原始图表数据，也不能直接外推到本项目粒径、缺陷/封端、藻酸盐包衣、不同固液比或肠道动态暴露。

## 对本路线的含义

“Zr-MOF 水中稳定”不能推出“MOF-808 在胃肠条件、PBS 或结肠缓冲中保持载药孔道”。尤其需要关注：

1. 胃段低 pH 对框架/表面封端与完整 UPA 的共同影响；
2. 小肠/结肠盐、胆盐、磷酸盐/碳酸盐和有机酸对节点配位与 Zr/BTC 释放的影响；
3. 海藻酸盐-Ca²⁺微球与离子介质的交联/崩解对局部微环境的影响；
4. 吸附/释放试验中母体 UPA 降解与框架降解释放需要分别计量；
5. 粉末 XRPD 仍有峰不代表孔体积、表面可达性或 UPA 负载功能仍保留。

## 建议的稳定性试验矩阵

对同一批 MOF-808 做未处理对照、去离子水、模拟胃液、模拟肠液/胆盐介质、磷酸盐挑战液、乙酸盐或 MOPS 参考液；每一介质记录 pH、缓冲种类/浓度、离子强度、固液比、温度、搅拌和暴露时间。至少在起点与各阶段末端分别测：

- PXRD 结晶相与相对峰变化；
- 充分洗涤/干燥后的 N₂-BET/孔容（避免盐残留假性堵孔）；
- ICP-MS/OES 上清及沉淀中 Zr；HPLC/LC-MS 测 BTC 或其他可定量配体；
- SEM/TEM、DLS/粒径仅作形貌/分散状态的补充；
- 若含 UPA，分别定量母体、已知/未知降解物、未释放固相、沉淀和容器冲洗液。

试验浓度、时间和可接受损失界限应按目标动物给药与已验证分析方法预先设定；不以当前文献中其他条件下的数值替代本项目门槛。

## 阶段决策

MOF-808 保留为**有条件的并行材料验证对象**，但新稳定性证据让它不再适合作为未过关的默认唯一 TOP1。若磷酸盐/胃肠介质中 Zr/BTC 浸出、结晶/孔容丢失，或完整 UPA 质量平衡不可接受，则停止 MOF-808 进入动物研究；藻酸盐包覆不能在未经测量时视为解决了框架稳定问题。



---

## 来源文档 3｜V6_结构交接_2026-10-23.md

来源：04_MOF_MCOF/结构文件/V6_结构交接_2026-10-23.md

> 此节按历史阶段原样保留。具体孔径/结构审计以对应CSV/JSON和原始CIF为准。

# V6 结构交接：MOF-808 原始 CIF 与孔计算门控

日期：2026-10-23（Asia/Singapore）  
范围：仅核查 `04_MOF_MCOF/结构文件/` 的来源、原始 CIF 和结构就绪状态，以及 `04_MOF_MCOF/孔道分析/` 的输入/结果记录。

## 决定

**当前正式孔道输入状态：BLOCKED。** 找到并下载了可信、公开可直取的 MOF-808 实验沉积 CIF（Nature 2019 补充文件，CCDC 1871192），但该原始文件有 16 个部分占位位点及 8 个无序组。没有经晶体学确认的唯一有序、客体/封端和活化模型，因此不能作为当前项目的正式孔计算输入。原有 COD-4121463 CIF 也仍被门控拒绝；两份原件均保留，不覆盖、不修补、不计算孔径。

## 证据状态

| 状态 | 证据 |
|---|---|
| **PASS — 来源与下载完整性** | [Nature Chemistry 官方文章页](https://www.nature.com/articles/s41557-018-0171-z)将附件标为 “CIF for MOF-808; CCDC reference 1871192”，文章数据说明将该编号对应 MOF-808；[精确附件直链](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41557-018-0171-z/MediaObjects/41557_2018_171_MOESM2_ESM.cif) GET 200、`application/octet-stream`、1,391,588 bytes。下载与本地拷贝的 SHA-256 均为 `f8cfca8c596e10d3023c927ddfd4721263449fba5d2c748b235fccb8d85342dd`。 |
| **PASS — 基本 CIF 解析** | Gemmi 0.7.5 读取成功；块 `mof-808`；空间群 F d -3 m No. 227；a=b=c=35.1364(13) Å，α=β=γ=90°；报告式 C23 H15 O37.12 Zr6。只代表语法、晶胞和原子位点字段可解析，不代表无序已解决或孔径计算就绪。 |
| **BLOCKED — 有序输入门控** | 22 个 ASU 原子位点记录中 16 个部分占位，disorder groups 1–8；客体、溶剂、节点封端及活化模型未核定。`真实孔道计算结果.csv` 的新记录将计算指标留空并标为 `NOT_COMPUTED`。 |
| **CONDITIONAL — 文件再利用条款** | 文件由出版商公开补充附件下载。所查看文章页未声明该单个 CIF 的 CC 许可；如需再分发，应先核实适用的 CCDC/出版商使用条款并保留出处。未接受或绕过任何访问条件。 |
| **FAIL — 直接页面/检索路径** | Nature 文章页的直接 HTTP GET 返回 200 但正文是 3,038-byte `Client Challenge` HTML；CCDC 公共搜索对 1871192 返回 2,843-byte `General Enquiry` HTML，与既有无关对照的哈希相同。两者都没有提供相应正文/结构摘要；这不证明 DOI 或沉积不存在。可见官方文章页提供的补充文件直链则成功下载。 |

## 保留的结构文件

- 原有 COD 原件：`CIF/MOF-808_COD-4121463.cif`，SHA-256 `d114abff4615254ed37cb0fafd82af7dc0d8884878f1de5445c3502d3b955da7`，仍不通过输入门控。
- 新增 CCDC 原始沉积件：`CIF/external_raw/MOF-808_CCDC-1871192_Nature-2019_original.cif`，1,391,588 bytes，SHA-256 `f8cfca8c596e10d3023c927ddfd4721263449fba5d2c748b235fccb8d85342dd`。原始文件按字节保留，没有改变坐标、占位、无序或客体。
- 基本解析记录：`CIF/MOF-808_CCDC-1871192_audit.json`。来源台账和逐次请求响应哈希见 `V6_结构来源台账_2026-10-23.csv` 与 `来源访问尝试_A1_2026-10-23.csv`。

## 需要的人工交接

晶体学/材料负责人需确认拟分析的实验或活化状态，解释部分占位和无序组（含客体/溶剂、节点封端及化学计量），并书面指定一个可复现的有序模型。只有在该模型被确认并作为派生文件另存、记录其生成规则和 SHA-256 后，才可进入 Zeo++/PoreBlazer 基准与孔道分析。不得在原 CIF 上强制占位率、删点或挑选 disorder group 来制造输入。

## 改动范围

新增了原始 CIF、只读解析 JSON、V6 来源台账/交接/验证文件；向结构来源登记、结构状态和真实孔道结果 CSV 追加一条候选记录。已有 COD 原件与既有孔径结果行未覆盖，孔径/表面积/孔容/连通性均未计算。


---

## 来源文档 4｜V6_结构验证报告_2026-10-23.md

来源：04_MOF_MCOF/结构文件/V6_结构验证报告_2026-10-23.md

> 此节按历史阶段原样保留。具体孔径/结构审计以对应CSV/JSON和原始CIF为准。

# V6 结构验证报告：CCDC 1871192 MOF-808

核验日期：2026-10-23（Asia/Singapore）

## 文件来源

Nature Chemistry 官方文章《Identification of the strong Brønsted acid site in a metal–organic framework solid acid catalyst》（DOI [10.1038/s41557-018-0171-z](https://doi.org/10.1038/s41557-018-0171-z)）的数据部分将 CCDC 1871192 标为 MOF-808；文章补充材料列表将 MOESM2 标为该 CIF。附件直链由出版商文章页可见链接读取，未拼接或猜测：

- 官方文章页：<https://www.nature.com/articles/s41557-018-0171-z>
- 官方附件：<https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41557-018-0171-z/MediaObjects/41557_2018_171_MOESM2_ESM.cif>
- 本地原始件：`CIF/external_raw/MOF-808_CCDC-1871192_Nature-2019_original.cif`
- 下载响应：HTTP 200；`application/octet-stream`；1,391,588 bytes；SHA-256 `f8cfca8c596e10d3023c927ddfd4721263449fba5d2c748b235fccb8d85342dd`。重新请求和复制后的散列相同。

官方 CCDC [Access Structures 获取说明](https://ccdc-support.freshdesk.com/support/solutions/articles/103000306200-how-do-i-obtain-data-already-deposited-with-the-ccdc-)表示，已发表结构可免费检索/取得 CIF，但用户需在成功搜索后查看结构摘要并接受使用条件。本轮公开搜索没有进入结构摘要页，故登记表保留其 General Enquiry 响应，并以出版商公开附件取得原始文件；未推断 CCDC 搜索失败代表沉积缺失。

## 只读 CIF 解析

运行既有 `07_科研代码/scripts/cif_structure_audit.py`，使用本地 Gemmi 0.7.5。输出保存在 `CIF/MOF-808_CCDC-1871192_audit.json`。

| 字段 | 解析结果 |
|---|---|
| 数据块 | `mof-808` |
| 化学式（沉积报告） | C23 H15 O37.12 Zr6 |
| 晶系/空间群 | 立方；F d -3 m；No. 227 |
| 晶胞 | a=b=c=35.1364(13) Å；α=β=γ=90°；体积 43378(5) Å³ |
| 非对称单元位点记录 | 22 |
| 元素位点记录数 | Zr 1、O 13、C 4、H 4 |
| 部分占位记录 | 16 |
| 无序组 | 1–8 |
| 基本语法/位点/晶胞一致性 | PASS（本检查仅为基本解析） |

## 门控结论与限制

**孔计算输入门控：REJECT。** 部分占位和多组无序未转化为经验证的唯一结构；本轮没有确认溶剂身份、节点封端、电荷、活化状态，也没有构造有序派生 CIF。文件名和出版商“MOF-808”标签不能替代这些校验。

本报告没有进行对称扩展、结构修复、选择无序替代组、孔径/表面积/孔容计算或 UPA 放置。`真实孔道计算结果.csv` 的该候选指标字段保持空白，状态为 `NOT_COMPUTED`，表示未计算而非零值。


---

## 来源文档 5｜V7_结构自动导入与人工下载入口.md

来源：04_MOF_MCOF/结构文件/V7_结构自动导入与人工下载入口.md

> 此节按历史阶段原样保留。具体孔径/结构审计以对应CSV/JSON和原始CIF为准。

# V7 结构自动导入与人工下载入口

日期：2026-10-23。固定补件目录：`04_MOF_MCOF/结构文件/用户补充原始结构/`。本次目录扫描无新增 CIF、ZIP、tar.gz 或 SI 文件；导入运行记录为 `V7_导入运行/20261023T150252Z/`，状态 `BLOCKED_NO_CIF`，未调用 Zeo++。

## 官方文件入口

**MOF-808 周期模型。** Yang et al., *Computational determination of coordination structure impact on adsorption and acidity of pristine and sulfated MOF-808*, DOI [10.1039/D1MA00330E](https://doi.org/10.1039/D1MA00330E)。请在 [RSC 官方文章页](https://pubs.rsc.org/en/content/articlelanding/2021/ma/d1ma00330e) 获取页面实际列出的 Supporting Information PDF 与 ZIP。论文涵盖 pristine 与 sulfated 周期模型；只选择经文件内容确认的 pristine 模型，记录 ZIP 原始名、内部文件名、每个模型端基/配位/电荷与哈希。不要把硫酸化结构登记为 pristine，也不要将理论模型当作实际批次结构。以网站显示的实际附件名为准。

**γ-CD-K 晶体。** Krūkle-Bērziņa et al., *Stability and Phase Transitions of Nontoxic γ-Cyclodextrin-K+ Metal-Organic Framework in Various Solvents*, DOI [10.3390/cryst10010037](https://doi.org/10.3390/cryst10010037)。在 [CCDC Access Structures](https://www.ccdc.cam.ac.uk/structures/) 分别检索并下载原始 CIF：`1967053`、`1967054`、`1967055`。这组文献涉及多个溶剂相与晶相，且其中两项结构以 SQUEEZE 处理无序溶剂；当前尚未可靠核对“编号—相名—溶剂状态”的逐项映射，因此每份 CIF 都需要对照文章和 CCDC 记录重新确认，保留未确定项而不猜测。CCDC 可通过编号检索和取回结构；本轮交互查询页未返回可落盘的 CIF，不代表结构不存在。

**与 Si et al. 2025 配方的相匹配边界。** 本地论文全文报告 γ-CD/KOH 约 1:8 水相、甲醇与 PEG 诱导成核，甲醇洗涤、二氯甲烷浸泡置换后 40 °C 真空干燥；用粉末 XRD 和 N₂ 吸附表征 CD-MOF，并制备 5-ASA/海藻酸盐-L-精氨酸/CaCl₂ 微球。论文未把其批次指定为上述某个 CCDC 单晶相编号，因此这只是工艺先例，不足以将 Si 批次与任一 CCDC 相等同，更不证明 UPA 孔内进入。见本地全文 [Si et al. 2025](<../../01_科研文献/原始20篇IBD文献/md/CD‐MOF Based pH_ROS Sensitive 5‐ASA Delivery System for Ulcerative Colitis Therapy - Si - 2025 - Advanced Healthcare Mat.md>) 和 [DOI 10.1002/adhm.202501160](https://doi.org/10.1002/adhm.202501160)。

## 用户下载后运行

将 CCDC CIF 和 RSC SI 原件放入上述补件目录，文件名保持下载时原样；无需在本机手动解压。可在同目录复制 `structure_import_metadata.template.json` 并按原始文件名填写来源、模型身份及人工化学审查。来源、许可证或样品相匹配未知时保留 `UNKNOWN` / `PENDING`，不得填写推测值。

```powershell
$env:PYTHONPATH = (Resolve-Path '.\07_科研代码\environments\python-3.12.10-site-packages').Path + ';' + (Resolve-Path '.\07_科研代码\src').Path
python '.\07_科研代码\scripts\import_user_structures.py' --run-zeopp
```

程序为每次运行创建新的 `04_MOF_MCOF/结构文件/V7_导入运行/<UTC时间>/` 目录，保留源哈希、处理记录、拒绝原因和运行哈希索引；不原地改写或解包覆盖原件。未通过晶体学、身份和人工化学连通审查的结构不会进入 Zeo++。模型几何 PASS 仍不等于目标候选相或项目批次匹配。

### CoRE 公开轻量索引结果

已本地审计 CoRE 2019 ASR/FSR 与 2024-11-19 ASR/FSR 四份公开 CSV，不下载庞大 CIF 压缩包。四份索引共 12,020 / 7,061 / 12,021 / 7,061 条记录。文件名搜索未发现 MOF-808、MIL-101 或 Fe-BDC；查到的 UiO-66 名称实际为 Ce/Zr 混合框架，不能代替 UiO-66-NH₂；MIL-53 命中为 Al，不是 Fe。CoRE 索引字段不含足以完整确认配体、节点端基和样品批次的信息，且没有下载对应 CIF，故没有候选升级。ASR 去除全部溶剂，FSR 保留结构内配位溶剂、移除自由溶剂；两者均是清理模型，不等于原始实验沉积 CIF 或活化批次模型。逐条命中、查询计数及索引 SHA-256 在 [`V7_CoRE_index_search.csv`](V7_CoRE_index_search.csv)。

检索数据来源为 [CoRE-MOF 2019 仓库](https://github.com/coudertlab/CoRE-MOF)、[CoRE 公开数据 DOI 10.5281/zenodo.7691378](https://doi.org/10.5281/zenodo.7691378)、[CoRE-MOF-Tools](https://github.com/Chung-Research-Group/CoRE-MOF-Tools) 及更新数据集 [Zenodo 10.5281/zenodo.14184621](https://doi.org/10.5281/zenodo.14184621)。已核对仓库状态与许可线索；CoRE-MOF-Tools README 支持 Python 3.9–3.11，本项目 Python 3.12.10 环境未安装它。公开数据集标注 CC-BY-4.0。轻量索引足以拒绝上述名称命中，不足以证明其余索引完全没有化学等价结构。


---

## 来源文档 6｜V8_补件事件门与来源审计.md

来源：04_MOF_MCOF/结构文件/V8_补件事件门与来源审计.md

> 此节按历史阶段原样保留。具体孔径/结构审计以对应CSV/JSON和原始CIF为准。

# V8 结构补件事件门与来源审计

日期：2026-10-24。状态：`WAITING_USER_SOURCE`。本文件只报告结构来源和软件门控，不代表候选结构计算或实验样品表征。

## 本轮真实扫描

| 字段 | 结果 |
|---|---|
| 输入入口 | `04_MOF_MCOF/结构文件/用户补充原始结构/` |
| 入口扫描文件数 | 0 |
| CIF / SI / 拒绝文件数 | 0 / 0 / 0 |
| 命令退出码 | 0 |
| 导入状态 | `WAITING_USER_SOURCE` |
| `--run-zeopp` 请求 | 是；门控在无 CIF 时停止 |
| 实际 Zeo++ 子进程 | 0 次 |
| 输入快照 SHA-256 | `44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a`（空快照） |
| 事件账本 | `04_MOF_MCOF/结构文件/V8_导入运行/source_event_ledger.json`；`inputs: {}`，末次状态 `WAITING_USER_SOURCE` |

唯一生产扫描日志为 `07_科研代码/logs/V8_structure_intake_command.log`，机器报告保存在 `04_MOF_MCOF/结构文件/V7_导入运行/20261024T060339Z/`。扫描后发现 CLI 的默认运行输出路径仍指向 V7；本轮没有再次扫描，已修正 `scripts/import_user_structures.py`，今后默认运行目录为 `V8_导入运行/<UTC时间>/`。V8 事件账本已在本轮正式入口下保留。该路径修正不改变这次扫描结果或输入目录。

## 事件门行为

`structure_import.py` 对入口作一次目录快照，保存相对路径和 SHA-256；元数据文件也参与快照。首次空快照给出 `WAITING_USER_SOURCE`。如果再次看到完全相同的文件字节，导入器仍会为检测新事件读取文件并计算快照，但随后写 `NO_NEW_SOURCE_EVENT` 收据并停止，不解析 CIF、不重导入模型、不检查/启动 Zeo++。发现新增或改动文件时，只有该哈希事件会进入一次安全导入；以后同一事件不会被重复计算。事件账本不写进原件目录。

测试覆盖：空目录首次等待与重复调用的确定性停止；相同结构文件字节不重复导入；新字节触发单次导入；未知模型身份和化学门失败时不得进入 Zeo++。详见 `07_科研代码/tests/test_v7_intake.py` 的 V8 增量测试及 `07_科研代码/logs/V8_full_tests_2026-10-24.log`。

## 只保留四项结构原件请求

| 目标原件 | 正式来源 | 收件后核对 |
|---|---|---|
| CCDC 1967053 原始 CIF | [CCDC Access Structures](https://www.ccdc.cam.ac.uk/structures/)，Krūkle-Bērziņa 等，DOI [10.3390/cryst10010037](https://doi.org/10.3390/cryst10010037) | 该编号实际相名、溶剂/客体、SQUEEZE 记录；不按编号猜相名 |
| CCDC 1967054 原始 CIF | 同上 | 同上，逐件保留来源文件名和 SHA-256 |
| CCDC 1967055 原始 CIF | 同上 | 同上，逐件保留来源文件名和 SHA-256 |
| Yang 等 2021 MOF-808 Supporting Information PDF 与 ZIP | [RSC 官方文章页](https://pubs.rsc.org/en/content/articlelanding/2021/ma/d1ma00330e)，DOI [10.1039/D1MA00330E](https://doi.org/10.1039/D1MA00330E) | 将 pristine 与 sulfated 理论周期模型分开；逐模型核对端基、节点配位、电荷、客体与模型身份；理论模型不得自动等同项目批次 |

人工下载后保留原文件名，放进 `04_MOF_MCOF/结构文件/用户补充原始结构/`。缺一件时也可独立审计已收到的文件。单条入口命令见 `00_项目管理/V8_科研停滞解除与用户补件清单.md`；不再重复尝试本轮前已遇到阻断的同一路径。

## 现有本地模型门状态

- `COD-4121463_MOF808`：沉积 CIF 可解析，但有 19 个部分占位位点、10 个无序位点记录；`REJECT_UNRESOLVED_DISORDER`。保留原件，不填候选孔径。
- `CCDC-1871192_MOF808_NATURE2019`：16 个部分占位位点，存在无序组 1–8（14 条无序位点记录）；`REJECT_UNRESOLVED_DISORDER`。不修复、不去客体。
- `CCDC-1967053/54/55`：原件未取得；三项均 `WAITING_USER_SOURCE`。
- `YANG2021_MOF808_PRISTINE_PERIODIC_MODEL_SET`：SI 原件未取得；`WAITING_USER_SOURCE`。sulfated 集合另列，不能并作 pristine。
- MOF-5 COD-1516287：只作方法学回归参考，不进入 V8 候选表，也不把既有数值复制成候选结果。
- 实际 MOF-808 与 SBA-15 批次：当前没有批次 PXRD/活化/吸附/浸出实测；分别保持 `PENDING_BATCH_MATCH`。SBA-15 是介孔二氧化硅，不是 MOF。

结构模型、Zeo++ 几何、项目批次孔结构、UPA 进入路径和真实载药分别是不同证据门。收到 CIF 也不代表化学签核或批次匹配通过。V8 候选表的几何数值字段在没有合格模型及真实运行时全部留空。


---

## 来源文档 7｜V9_γCDK晶相与糖环身份交叉核验报告.md

来源：04_MOF_MCOF/结构文件/V9_γCDK晶相与糖环身份交叉核验报告.md

> 此节按历史阶段原样保留。具体孔径/结构审计以对应CSV/JSON和原始CIF为准。

# V9｜γ-CD-K晶相与糖环身份交叉核验

## 结论

论文中“α相”是γ-环糊精-K框架的**晶体相标签**，并不等于α-环糊精分子。三份新CCDC原件都属于Krūkle-Bērziņa等2020年γ-CD-K溶剂转化晶相研究范围，但三份都不能直接代表初始α相，也不能作为已活化/无客体模型。CCDC 1967053同时保留`METADATA_CONFLICT_PENDING`：本地CIF没有refcode或common name；用户此前见到的CCDC网页`ZUGDAJ`及“α-cyclodextrin”描述，与该CIF和论文相映射存在来源冲突。

## 逐结构审计

| CCDC | 选择的数据块 | CIF原报组成/相信息 | 位点/节点筛查 | 全占位C₅O六元环/ASU | 客体与孔计算门 |
|---|---|---|---|---:|---|
| 1967053 | `mof23ktol` | C103 H160 K3 O114; I 2 2 2; 150(1) K | 15 partial-occupancy sites (0.25–1.00); occupancy-weighted cell C206/H342/K6/O228; 6 expanded K sites each have 8 O neighbors <3 Å | 3 | toluene explicitly modeled with alternate orientations plus other unresolved partial solvent sites; PLATON SQUEEZE section; `METADATA_CONFLICT_PENDING`，不作定量孔计算。 |
| 1967054 | `232` | C24 H41 K0.75 O25 + unassigned solvent; Z=8; I 2 2 2; 170(2) K | ordered listed sites; four expanded K sites CN4 and two CN8 under <3 Å screen | 4 | PLATON SQUEEZE; guest composition unknown; `AUTO_TECHNICAL_PASS_CHEMISTRY_PENDING`，不作定量孔计算。 |
| 1967055 | `23ke` | C24 H29 K O23 + unassigned solvent; Z=8; I 4; 170(2) K | ordered listed sites; all 8 expanded K sites CN6 under <3 Å screen | 4 | PLATON SQUEEZE; guest composition unknown; `AUTO_TECHNICAL_PASS_CHEMISTRY_PENDING`，不作定量孔计算。 |

### CCDC 1967053与α-cyclodextrin标签

- 本地数据块`mof23ktol`报告经验式`C103 H160 K3 O114`，整胞占位加权组成`C206 H342 K6 O228`；空间群I222，晶胞`15.8765 × 28.1409 × 20.1735 Å`，150(1) K。CIF引用DOI为`10.5517/ccdc.csd.cc240wbd`；关联研究DOI为`10.3390/cryst10010037`。本地文件未给出数据库refcode/常用名称。
- 论文ε·tol表列晶胞轴顺序`15.8765 × 20.1735 × 28.1409 Å`，只是b/c互换，体积相同；论文称ε·tol由γ-CD二聚构筑并含甲苯的50:50取向。CIF C计数可由4个γ-CD的C192加2个甲苯的C14解释，且明示末端“T”位点/甲苯取向；这是强的候选相匹配证据，但不是CCDC accession—refcode映射的权威确认。
- 2020文章Table 1将文章相标签与三份CCDC条目主要按晶胞度量对应：1967054的度量接近ε相，1967053接近ε·tol，1967055接近δ相。该映射来自晶胞/化学内容交叉比对；论文未在该表逐条给出 accession-refcode 的完整证据链。
- “α相”在该文献是γ-CD-K晶体相名称。α-CD与γ-CD分别含6与8个葡萄糖单元。按三份CIF的`_geom_bond`表对全占位C/O共价图检查：1967053非对称单元检出3个完整C5O六元环，因部分占位被排除；1967054与1967055各检出4个。后两者的整胞C192与4个γ-CD（4×C48）相符，循环计数及配方均支持γ-CD构件；但环计数算法不靠局部六元环单独指定整条大环拓扑或CCDC数据库refcode。1967053的占位加权C206与4个γ-CD的C192加2个甲苯的C14相符，仍不能解决网页`ZUGDAJ`/“α-cyclodextrin”条目冲突。此处保留糖环身份/宏环拓扑与refcode人工核验，不把CCDC网页标签静默覆盖。

## 其余两条CCDC条目

1967054与1967055的坐标位点是有序的，但都含PLATON SQUEEZE段，客体溶剂的种类/数量无法从原子位点恢复；不得将未知客体默认为空、删除原子或以假设干质量归一ASA/AV。两者作为已沉积单晶模型可供晶体学对照，不进入本轮严格定量孔隙计算。

1967053有15个部分占位位点、无明确disorder group且含部分溶剂/甲苯取向；一份“对称展开坐标”不是唯一有序框架。不得用某个任选occupancy阈值删除位点来生成伪激活结构。全部三份CIF均保留原字节；自动审计JSON位于`V9_来源审计/CCDC/`，当前状态是结构诊断而非化学人工签核。

## 与实验批次的关系和解除事项

三份晶体来自论文的溶剂处理/单晶分析；论文方法写明起始γ-CD-K α相经二氯甲烷/甲苯浸泡后获得不同转化相。它们不证明项目候选批次经历相同处理，也不等同于原始α相或干燥活化样。实验前须取得实际批次PXRD、含水/残溶与活化日志；对1967053需向CCDC/作者核实ZUGDAJ/α-cyclodextrin网页条目对应信息，并由结构化学研究者确认环糊精共价环单元数和溶剂位点归属。完成前，γ-CD-K的批次匹配及UPA几何路径均为`PENDING`。

## 来源与可复核文件

- 原件登记：`V9_四个新原件来源与SHA256登记.csv`。
- Yang模型登记：`V9_Yang2021_MOF808周期模型清单.csv`。
- 三份机器结构审计：`V9_来源审计/CCDC/1967053_audit.json`、`1967054_audit.json`、`1967055_audit.json`；糖环键图边审计：同目录下三个`*_sugar_ring_audit.json`。
- 原文：`01_科研文献/新增候选材料证据/SI/crystals-10-00037-v2.pdf`，SHA-256 `77243cfd5ef679f1cc7b07a3ebe5dfc2f1ae2f7966fc45ccc310174859c27096`，重点Table 1 p.3、制备p.4、SQUEEZE/ε·tol描述p.11。



---

## 来源文档 8｜V10_CCDC_结构身份与宏环拓扑再核验.md

来源：04_MOF_MCOF/结构文件/V10_CCDC_结构身份与宏环拓扑再核验.md

> 此节按历史阶段原样保留。具体孔径/结构审计以对应CSV/JSON和原始CIF为准。

# CCDC 环糊精条目身份、晶相与宏环拓扑再核验

## 身份与晶相

2020 原文研究对象是 γ-CD-MOF-1。文中 α、β、δ、ε 是晶体**相名**；α-CD 分子由 6 个葡萄糖单元组成，γ-CD 分子由 8 个葡萄糖单元组成。文章结构段明确说明 ε 相 γ-CD 环有 4 个对称独立葡萄糖单元和 C2 对称安排（4×2=8）；δ 相有 2 个独立葡萄糖单元和 C4 对称安排（2×4=8）。

三份 CIF 的晶胞度量分别与论文表 1 的 ε·tol、ε、δ 条目相符；1967053 的 b/c 轴顺序与论文表格不同。三个本地 CIF 都带 DOI 10.3390/cryst10010037 的引用，存档关联支持该相映射。

|CCDC|页面 refcode|页面组分描述|论文晶相候选|完整 CIF 中每胞 C 数证据|局部全占位 C5O 环|对称扩展八糖环图|客体/占位门|
|---|---|---|---|---:|---:|---|---|
|1967053|ZUGDAJ|tri-potassium tris(hydroxide) α-cyclodextrin toluene unknown solvate hentriacontahydrate|ε·tol|206|3|0/0|partial=15; SQUEEZE=False|
|1967054|ZUGDEN|tri-potassium tris(hydroxide) α-cyclodextrin dichloromethane unknown solvate tetradecahydrate|ε|192|4|10/10|partial=0; SQUEEZE=True|
|1967055|ZUGDIR|tri-potassium tris(hydroxide) α-cyclodextrin trihydrate unknown solvate|δ|192|4|15/15|partial=0; SQUEEZE=True|

表中拓扑列为‘确认八糖环组分 / 中心胞触及的 C48O40 候选组分’。后一个数来自 3×3×3 有限周期图，环糊精分子可跨晶胞边界，因此它不是每个晶胞的分子数或 CIF 的 Z。详细环计数、糖苷 O 桥和度数在同目录 JSON 的 `macrocycle_topology_diagnostic` 中。

## 宏环图与 CCDC 名称冲突

CIF `_geom_bond` 局部图对完整占位 C/O 找到 1967053、1967054、1967055 分别为 3、4、4 个 C5O 六元糖环。随后将 `_geom_bond_site_symmetry_2` 操作号/晶格平移展开为 3×3×3 周期图，只纳入全占位、无序组为 0 的 C/O 及 ≤1.75 Å 的报告键；检验 C48O40 连通组分、八个不重叠 C5O 环和外环 O 桥是否形成单一八节点二度环。**1967054 和 1967055 的全占位 CIF 图均通过：每个候选 C48O40 分量有 8 个 C5O 环、8 个连接两种糖环的外环 O、一个连通糖环图，且 8 个糖环的度数均为 2。** 1967053 的严格全占位图未获得完整 C48O40 分量，故保持 PENDING；其部分占位替代被排除。详细组分、键环计数、符号代码与限制逐条保存在 JSON。即使 54/55 的八糖环拓扑通过，也仅证明这些有序坐标存在完整八单元环，不会解决网页 `α-cyclodextrin` 组分名、refcode/论文相映射或未识别客体。1967053 的 C206 与四个 C48 γ-CD 加两个 C7 甲苯碳数相符，仍只是配方一致性线索。

CCDC 三个保存页面分别显示 ZUGDAJ、ZUGDEN、ZUGDIR，且页面描述都写有“α-cyclodextrin”；本地 CIF 未含相同 refcode 字段。论文和 CIF 的晶胞/配方证据支持 γ-CD-K 溶剂转化相映射，但 CCDC component label/refcode 与论文相映射的来源链仍有冲突，报告保持原标签，不进行静默改名。

## 客体和定量孔隙门

1967053 含部分占位、甲苯和其他未识别溶剂/无序位点；1967054/55 的 CIF 含 PLATON SQUEEZE 未知客体。未知客体质量不能设为零；三份结构都不做 ASA、AV、UPA 几何筛选或跨材料孔径排名。真实 γ-CD-K 批次的晶相、含水/残溶、活化与稳定性需要本项目样品证据。

## 可供 CCDC/作者核实的精确问题

- For deposition 1967053, is official refcode ZUGDAJ the ε·tol structure of γ-CD-MOF-1 reported in Crystals 2020, despite the CCDC component description naming α-cyclodextrin? Please confirm the correct deposited component identity and refcode-to-phase mapping.
- For 1967053, can the full-occupancy and disordered atom-site symmetry mapping be supplied for every glucose residue in the complete γ-CD macrocycles, including the partially occupied positions and toluene/other solvent sites?
- For 1967054 and 1967055, what are the SQUEEZE solvent identities, electron counts, and corresponding cell mass/composition needed for a chemically meaningful activated-state model?


---

## 来源文档 9｜V10_Yang_18模型化学完整性审计.md

来源：04_MOF_MCOF/结构文件/V10_Yang_18模型化学完整性审计.md

> 此节按历史阶段原样保留。具体孔径/结构审计以对应CSV/JSON和原始CIF为准。

# Yang 2021 MOF-808 18 模型化学完整性审计

## 原文 Table S1 转录

已将 SI 印刷页 S2（PDF 第 2 页）以 220 dpi 渲染，并逐行目视核对 18 个模型、六组 Zr–Zr 边的 α/β 子位点、跨 α/β 显示的 μ²-formate、孔内水和平均立方晶胞常数。跨两列的 μ²-formate 只作为一个边桥联配体记录，未重复计数。逐位点转录见结构文件目录中的 V10 CSV/JSON。原文是理论结构模型，不是本项目实物批次。

Table S1 的 Model III 晶胞参数印刷为 **35.000 Å**；正文第 4 页叙述为 **35.033 Å**。本表逐字保留 Table S1 的 35.000，正文差异单独登记，不用正文值覆盖表格。

## CIF 与晶胞核验

18 份 CIF 均为 P1 三斜周期坐标，24 个 Zr（四个 Zr₆ 节点）/晶胞，约 25 Å 的原胞边长与约 59–60° 夹角。Table S1 的 a=b=c 是平均立方晶胞常数，不能与 CIF 的 a、b、c 逐列相减。以 CIF 体积四倍开方得到的立方等效边长与 Table S1 同量级，反映四倍体积的常规立方表示；每个模型的原值和差值在 JSON 中保留。

所有模型按 Table S1 配体计数独立推导原子组成（四个 Zr₆ 节点/晶胞）。IX–XIV 以及 XVI 的 Table S1 孔水数字按两个四面体孔/周期 CIF 晶胞解释；坐标中的显式 H₂O 数恰为表值的两倍，这一重复数解释属于结构推断，因为 Table S1 未说明计数分母。水客体均保留在 AS_REPORTED 结构中，未做去客体计算。CIF 中无 `_chemical_formula_sum`；形式氧化态/总形式电荷没有由这些坐标独立确立。若存在 `_atom_site_charge`，只作为部分模型电荷和报告，不能当作形式价态证明。每个 Zr 的 O 邻居数使用周期最小像、2.50 Å 诊断阈值，且仍属几何壳层筛查。

## CIF 格式修复复验

- Model IV: 304 atom rows; only `_atom_site_occupancy` plus explicit `1.0000` values were added; labels/types/fractional coordinates matched row-for-row: **True**. Source SHA `c9b00844725a1e53c965701cc02b694608c5560c7155de14e1cd3a38412e7f3a`; derived SHA `1356692fbc151f423530002b696c87006604d7ff648792ab9dca7a3b5ecad3c7`.
- Model VI: 316 atom rows; only `_atom_site_occupancy` plus explicit `1.0000` values were added; labels/types/fractional coordinates matched row-for-row: **True**. Source SHA `20c2d92805c41cc43361d2c658d6759df5e01b4474c77ef7de55c86d02c56400`; derived SHA `51076f7594d96714cf485612ae1cc82186a54815be602d04929e62db0bd1b012`.
- Model XIII: 342 atom rows; only `_atom_site_occupancy` plus explicit `1.0000` values were added; labels/types/fractional coordinates matched row-for-row: **True**. Source SHA `3a1aff7bed7ca1e92e3a62b9dd1badeba7e2b551a0fa2a814d63fa678f2dafd2`; derived SHA `7d6ad11f1bbe17e6351df7f57e691c018af83c9dcde5ba079bae434dce40a601`.

## 门控结论

- ELIGIBLE_MODEL_POROSITY：I, II, III, IV, V, VIII, IX, X, XI, XII, XIII, XIV, XV, XVI, XVII（专家人工签核与实验批次匹配仍待定；只表示可进入来源理论周期模型孔隙计算）。
- BLOCKED_REASON：VI, VII, XVIII。

|模型|Table S1 期望原子数|CIF 原子数|组成核验|formate 拓扑核验|孔内水核验|状态/阻塞理由|
|---|---:|---:|---|---|---|---|
|I|312|312|True|True|True|ELIGIBLE_MODEL_POROSITY|
|II|312|312|True|True|True|ELIGIBLE_MODEL_POROSITY|
|III|312|312|True|True|True|ELIGIBLE_MODEL_POROSITY|
|IV|304|304|True|True|True|ELIGIBLE_MODEL_POROSITY|
|V|316|316|True|True|True|ELIGIBLE_MODEL_POROSITY|
|VI|320|316|False|True|True|BLOCKED_REASON: TABLE_S1_DERIVED_ATOM_COUNTS_MISMATCH|
|VII|312|312|True|False|True|BLOCKED_REASON: PERIODIC_FORMATE_CONNECTIVITY_COUNTS_MISMATCH|
|VIII|312|312|True|True|True|ELIGIBLE_MODEL_POROSITY|
|IX|318|318|True|True|True|ELIGIBLE_MODEL_POROSITY|
|X|324|324|True|True|True|ELIGIBLE_MODEL_POROSITY|
|XI|330|330|True|True|True|ELIGIBLE_MODEL_POROSITY|
|XII|336|336|True|True|True|ELIGIBLE_MODEL_POROSITY|
|XIII|342|342|True|True|True|ELIGIBLE_MODEL_POROSITY|
|XIV|348|348|True|True|True|ELIGIBLE_MODEL_POROSITY|
|XV|384|384|True|True|True|ELIGIBLE_MODEL_POROSITY|
|XVI|414|414|True|True|True|ELIGIBLE_MODEL_POROSITY|
|XVII|348|348|True|True|True|ELIGIBLE_MODEL_POROSITY|
|XVIII|336|366|False|True|False|BLOCKED_REASON: TABLE_S1_DERIVED_ATOM_COUNTS_MISMATCH, TABLE_S1_PORE_WATER_COUNT_MISMATCH|

所有结构门均为自动化几何/化学计量诊断，没有冒充独立结构化学家签字。合格模型的状态是 PROVISIONAL，仍须专家审查其节点端基化学、模型参数与实际批次的 PXRD/活化状态。被阻断模型的结果字段保持空值，不能用零代替。
