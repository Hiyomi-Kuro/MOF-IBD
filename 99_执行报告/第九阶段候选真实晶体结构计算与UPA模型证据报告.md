# 第九阶段｜候选真实晶体结构计算与UPA模型证据报告

**执行日期：** 2026-10-25（Asia/Singapore）  
**状态：** `SOURCE_AUDIT_COMPLETE`；`MODEL_GEOMETRIC_POROSITY_PROVISIONAL`（Yang 2021 Model I）；`UPA_GEOMETRY_ONLY`；`UPA_LOADING_NOT_MEASURED`。  
**实验边界：** 未做湿实验、临床或动物实验；UPA包封率、载药量、释放、浸出、细胞毒性和药效均没有项目实测值。动物PK/DSS/TNBS继续`NO-GO`。

## 1. V8→V9实际新增的证据

V9在本机读取了此前已补入的四份原件，而不是沿用V8的空来源状态：三份CCDC CIF和Yang 2021官方补充ZIP。原件完整SHA、大小、路径、时间和成员模型映射见`04_MOF_MCOF/结构文件/V9_四个新原件来源与SHA256登记.csv`。

| 原始文件 | 字节 | SHA-256 | 类型 | 自动化学/结构状态 | 客体状态 |
|---|---:|---|---|---|---|
| 1967053.cif | 331793 | `20e75d5b9c2d211bf0414826fc184b516960211ac7e25fa5093953dbef8c7d50` | CCDC_CIF | METADATA_CONFLICT_PENDING | TOLUENE_PLUS_UNRESOLVED_SOLVENT |
| 1967054.cif | 966223 | `06696c25ef35e2f1e0caa6bdc8c161bb480eead64dfbec7ecd3641e6761a26ba` | CCDC_CIF | AUTO_TECHNICAL_PASS_CHEMISTRY_PENDING | UNKNOWN_SQUEEZE_SOLVENT |
| 1967055.cif | 1522814 | `a84360dad4ee916a9ca931eba104c0e96b91c5fb2d649fced487d8d91f767c02` | CCDC_CIF | AUTO_TECHNICAL_PASS_CHEMISTRY_PENDING | UNKNOWN_SQUEEZE_SOLVENT |
| d1ma00330e2_suppl.zip | 149383 | `2b296dafcb71e58627b7f98b16c43bc1d820587053071b5783f3145dddfe1053` | ZIP_CONTAINER | SOURCE_MODELS_REVIEWED_SEPARATELY | MIXED_MODEL_ENDPOINTS; SEE MODEL REGISTER |

ZIP安全预检：29个目录/文件项，其中27个CIF、2个目录；展开共508,599字节；路径、重复名、符号链接、加密和CRC检查通过。安全扫描后将27个结构成员分别原字节复制到正式`V9_来源派生结构/Yang2021_SI原始CIF/`，逐模型保留member SHA与容器成员路径。18个模型归为pristine MOF-808，另9个归为sulfated MOF-808；不混为一个材料模型。论文引用的Table S1不在本地ZIP，未用猜测填补剩余模型的端基映射。

IV、VI、XIII的来源CIF坐标行包含六列值但仅声明五个`_atom_site`列。本轮逐原子确认第六值均为1.000/1.0000后，仅在派生计算副本中补上`_atom_site_occupancy`列名，原坐标/元素/氢/分数位点与原始ZIP成员保持逐字节、逐值不变；三份标准化模型SHA单独列于模型清单。原ZIP未改写。

## 2. γ-CD-K相、糖环身份和孔计算门

### CCDC相/客体诊断

| accession | 原子坐标块 | 主要诊断 | V9孔隙判定 |
|---|---|---|---|
| 1967053 | `mof23ktol` | I222，150(1) K；15个部分占位位点；占位加权整胞C206；部分溶剂/甲苯取向；六个展开K位点在3 Å内各有8个O | `NOT_CALCULATED`；无唯一有序模型，身份冲突及客体未解 |
| 1967054 | `232` | I222，170(2) K；坐标有序；ε候选相；含PLATON SQUEEZE，未知溶剂 | `NOT_CALCULATED`；未知客体质量不可设为0 |
| 1967055 | `23ke` | I4，170(2) K；坐标有序；δ候选相；含PLATON SQUEEZE，未知溶剂 | `NOT_CALCULATED`；未知客体质量不可设为0 |

原文2020的“α相”指γ-CD-K的晶体相标签，不代表α-环糊精分子。1967053晶胞`15.8765×28.1409×20.1735 Å`与论文ε·tol晶胞只差b/c轴顺序；整胞C206可由4个γ-CD的C192和2个甲苯的C14解释，支持ε·tol候选相，但不足以定案。该CIF引用CCDC DOI `10.5517/ccdc.csd.cc240wbd`，文件无refcode/常用名；用户此前看到的CCDC页面`ZUGDAJ`及“α-cyclodextrin”标签与本地坐标/文章标签尚冲突。按原始`_geom_bond`表对全占位C/O键图独立识别到非对称单元3个完整C5O六元环；由于其他部分占位原子被排除，这不能恢复整分子环数或解开网页身份冲突。机器结果和限制保存在`V9_来源审计/CCDC/1967053_sugar_ring_audit.json`，状态继续`METADATA_CONFLICT_PENDING`。

2020原文方法记载初始γ-CD-K α相通过水/KOH/甲醇扩散制备；ε/ε·tol通过后续溶剂浸泡形成。三份CIF都是溶剂处理后的晶体结构，不能把甲苯或SQUEEZE客体删除后称为已制备的无水α相。本轮未改造/去客体CCDC模型，也未将其送入Zeo++。

## 3. Yang周期模型登记与新事件门

机器清单`V9_Yang2021_MOF808周期模型清单.csv`覆盖27个源模型及原始/派生SHA、pristine/sulfated组、坐标类型、单位胞、占位、端基、客体与审批状态。只有Model I的论文端基描述与坐标筛查足以支持一次**模型级**计算；其余26个模型保留未计算和对应端基/化学审查阻塞，不填0。

V9独立事件ledger记录输入SHA快照`451362332e7db9d814684bed2079e0ee3903f4e9cbed5ee4fa99e0844323c534`；导入运行`20261025T113500SG`的结果为`NEW_OR_CHANGED_SOURCE_EVENT`，30个CIF、0个拒绝。严格的项目候选门没有自动启动Zeo++（`zeopp_runs=[]`）；这一状态已与Model I单独、明确批准的来源模型级运行区分。V8事件账本、V8报告、原始CIF/ZIP和旧工作簿均保留原样。

Model I坐标是P1三斜周期DFT模型：312个位点，展开组成`C96H64O128Zr24`，单胞体积`10979.90775 Å³`，按该实际整胞组成换算单胞摩尔质量`5454.81600 g/mol`、密度`0.824955 g/cm³`。几何筛查里24个Zr各有8个O处于2.5 Å内，Zr–O范围2.05114–2.26098 Å；六个μ2桥联甲酸基的Model I端基描述来自Yang论文p.4。CIF部分电荷和接近0只是模型部分电荷求和，不是形式电荷证明。理论结构仍需结构化学专家审核、项目实际批次PXRD/端基/活化匹配；状态`EXPERT_APPROVAL_PENDING`、`BATCH_MATCH_PENDING`。

## 4. 本轮实际Zeo++模型孔隙计算

本轮唯一可计算模型是Yang 2021 pristine Model I；运行分类`PASS_MODEL_POROSITY_PROVISIONAL`，**只表示理论周期模型几何孔隙**。原始输入SHA `8b3974a03d975d1b5d6a4f6cd5ac0781e293f3b4e570084e67063bf724c8d933`，派生坐标与ZIP成员逐字节一致。没有作去客体或删原子假设；末端水/羟基为模型中的框架化学。工件、命令/输出、`.res/.chan/.sa/.vol/.psd`、stderr/stdout和结果JSON全部保存在`04_MOF_MCOF/孔道分析/V9_ZeoPP原始运行/YANG2021_MOF808_MODEL_I/`。

| 指标（1.2 Å探针/通道半径） | 实际值 | 定义/归一化 |
|---|---:|---|
| Di | 18.69382 Å | 最大内含球直径；不与Df合并 |
| Df | 11.61867 Å | 最大自由球直径；项目PLD近似别名 |
| Dif | 18.6278 Å | 自由球路径上的最大内含球直径 |
| 贯通通道 | 1个；维度[3] | `.chan`拓扑 |
| ASA | 1771.9 Å²/单胞；1956.19 m²/g | 面积按占位加权整胞式重新归一 |
| AV | 5956.16 Å³/单胞；占单胞0.5425；0.6576 cm³/g | 体积与质量基于审计的完整整胞组成 |
| PSD | 探针1.2 Å，1000 bins | `.psd_histo`；20,000次/单胞采样 |

**设置：** Zeo++-LSMO commit `e4bb4db054bd3a8b11f1075e4bc48ae73bc22ba9`；network二进制SHA `1d07f47fe0dafbe0ed936d2b8526d4f7adcb64ccb689a7aab9d0c51d67769663`；高精度`-ha`；半径文件`framework_CCDC_radii.rad`，H 1.09/C 1.70/O 1.52/Zr 2.00 Å。Zeo++面积每原子100,000采样，体积基准200,000次/单胞；敏感性额外跑1.0/1.5 Å探针的面积、体积各100,000次/单胞，通道半径1.0/1.2/1.5 Å；PSD 20,000次/单胞。该版本采样器默认种子为`994879221`，未由CLI覆盖。1.0/1.2/1.5 Å通道维数分别为`[3]`、`[3]`、`[3]`；敏感性面积/体积的完整值在孔隙CSV `sensitivity_json` 和Zeo++ JSON中，不把单次Monte Carlo点估计误称为置信区间。

### 探针敏感性

| 探针半径 Å | 通道数 / 维度 | ASA m²/g | AV cm³/g | AV/晶胞体积分数 | AV样本数/单胞 |
|---:|---:|---:|---:|---:|---:|
| 1.0 | 1 / [3] | 1942.88 | 0.6995 | 0.5771 | 100000 |
| 1.2 | 1 / [3] | 1956.19 | 0.6576 | 0.5425 | 200000 |
| 1.5 | 1 / [3] | 1965.09 | 0.6009 | 0.4957 | 100000 |

三档探针半径均保留一个三维连通通道；探针增大时可达体积下降。1.2 Å主面积/体积与1.0/1.5 Å敏感性结果的采样数不同，表中不作为误差区间。本模型未取得独立同模型、同参数参考对照；这组数值仍是单次模型级Zeo++计算。PSD子进程stderr有`Vertex memory scaled up to 512`和`Order 3 vertex memory scaled up to 512`内存诊断，退出码为0且PSD输出非空；完整诊断保存在原始日志。

孔隙结果CSV `04_MOF_MCOF/孔道分析/V9_候选真实模型孔隙计算结果.csv`为30个模型逐项登记：Model I有上述数值，其余26个Yang模型及3个CCDC模型均为`NOT_CALCULATED`并附阻塞理由。结果不代表实际材料批次孔隙、UPA进入、吸附/载药、释放或体内可达。

## 5. UPA在Model I中的静态几何

中性UPA结构/立体化学与PubChem CID 58557659的isomeric SMILES和项目RDKit记录一致；(3S,4R)是IUPAC原子编号，RDKit在其canonical原子序号下给出atom 2=S、atom 6=R。半水合物只用于称量换算，没有加入半个水分子。计算采用既有孤立分子MMFF94s构象SDF，对neutral free base、protonated_N9、protonated_N17各5个构象、每态200次随机刚性放置；种子`2026102501`，宿主三斜周期边界用27图像壳处理。Van der Waals半径和0.90/1.00/1.10缩放敏感性、固定取向8×8×8路径网格及0.5 Å插值均记录在UPA JSON。

| 状态 | 200次中无硬球碰撞姿态（0.90/1.00/1.10） | 1.00半径路径结果 |
|---|---:|---|
| neutral | 12/6/4 | `GEOMETRIC_PATH_IN_MODEL`; grid 33, largest periodic component 30 |
| N9+ | 11/9/7 | `GEOMETRIC_PATH_IN_MODEL`; grid 37, largest periodic component 20 |
| N17+ | 11/10/5 | `GEOMETRIC_PATH_IN_MODEL`; grid 28, largest periodic component 25 |


三种态都找到周期模型内部几何通路；这些静态放置计数不是概率，路径不包含沿途旋转、有限晶体外表面或孔口，也未建宿主柔性、溶剂/离子、热涨落或结合能。γ-CD-K本轮没有有效宿主模型，故没有候选姿态/路径结果。完整姿态SDF、试放CSV和脚本日志见`05_载药计算/V9_ModelI_UPA_geometry_run01/`；结论只标`UPA_GEOMETRY_ONLY`。

## 6. 九份文献增量审计和实验路线

本轮对9份MD和9个本地PDF/补充文件按全文题录区分来源：8份研究论文正文、1份Hsieh 2026真正SI；功能化CD-MOF 2017只有MD，无本地PDF，不采纳其定量主张。9个唯一DOI均不在旧综合文献库，本轮新增证据放入独立CSV/报告，旧XLSX没有改写。各条事实的页码、PDF角色、文件SHA、证据类型、适用性和外推限制见`01_科研文献/新增候选材料证据/V9_增量文献证据.csv`及同名审计报告。

新文献只支持：γ-CD-K相变化与客体审查；按其它药物方法形成UPA可证伪HPLC/质量平衡设计；MOF-808空白水相/离子/pH稳定性和Zr/BTC浸出预检查。其它药物的载量没有挪作UPA数据；Hsieh/Bůžek暴露条件不直接外推胃肠液或当前批次。V9实验修订增加相/端基/残溶/空白浸出门，保留V8 Stage 0先行、t0 feed与完整母体全质量平衡、上清下降不等于包封的规则，见`08_实验研究设计/V9_基于实际相与端基的实验方案修订.md`。

## 7. GO/NO-GO与未完成的真人证据门

- `GO`：四份来源事件的自动解析、原件安全和归档；Yang ZIP 27周期CIF分类；Model I来源模型级Zeo++；Model I三种UPA微观态几何试放与周期路径算法。
- `NO-GO`：γ-CD-K定量孔隙计算（客体/无序/身份未解决）；把Yang Model I认作本项目批次或实验单晶；UPA实载量、包封率、释放与制剂安全；跨材料UPA效能排序；细胞/动物PK/DSS/TNBS。
- 需要结构研究者：核实CCDC 1967053 refcode/网页名和环糊精完整宏环；审查MOF-808 Model I节点端基、部分电荷解释与具体材料批次PXRD/活化匹配。
- 需要实验室：UPA API CoA/lot/化学形式；真实分析方法验证及仪器原件；真实载体批次和空白介质稳定性；先通过无材料母体完整回收，再做分样质量平衡。

阶段GO/NO-GO逐项见`09_候选材料筛选/V9_候选结构证据升级与GO_NO_GO.md`。本轮不提高或重排候选TOP1。

## 8. 回归、文件保护和复现

Python编译检查退出码0。全套unittest运行79项，78项通过、1项按设计跳过，退出码0；日志`07_科研代码/logs/V9_full_tests_2026-10-25.log`。新增多CIF块、真实长CCDC解析、ZIP多结构/路径穿越/符号链接/扩展比、哈希漂移、来源身份/客体门等回归均在套件中。

受保护文件核对结果`True`：3份原CCDC CIF、原始Yang ZIP、V8事件ledger和旧文献XLSX的SHA均匹配登记基线；V8账本SHA `7bd25429c715e65867d41c372bce573632557b3af7be400a570b254be7adbe99`。全部V9可复现文件SHA、字节数及角色见`99_执行报告/V9_成果与复现文件SHA256_2026-10-25.csv`；清单不包含其自身SHA以避免自引用。

**复现入口：** `07_科研代码/README.md`的V9段落；逐条CLI和退出码在`07_科研代码/logs/V9_run_commands_2026-10-25.md`。真实Zeo++原始命令、每个子命令stdout/stderr、工具hash和结果JSON均保存在孔隙运行目录。临时目录没有保存唯一原始结构或关键日志。
