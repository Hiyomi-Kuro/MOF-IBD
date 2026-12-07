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

