# UPA孔道匹配和几何路径：阶段归并版

> 统一阅读入口。整合历史Markdown原文，保留各阶段小标题和来源路径，不是新的计算或实测结果。阶段原件当前仍在原位用于脚本/历史SHA复现；归档搬迁须重新核对引用并获本机文件生命周期授权。

## 截至V10的统一结论

V10已在7个MOF-808代表周期理论模型完成4200次静态取向试探与49条周期内部路径测试，4条有限网格几何见证；V9与V10对Model I路径发现不同，尚待同条件回归。所有结果是刚性模型几何而非入孔、吸附能、载量或释放实验。以V10原始CSV/JSON为准。

> **Phase 12B（2026-12-07）更新：** V9 的 `GEOMETRIC_PATH_IN_MODEL` 实际判据是“固定取向下最大可及连通分量跨度 >2 Å”，已正式勘误为 `ACCESSIBLE_COMPONENT_SPAN_GT_2A`，不是穿孔/进入/扩散证据。同输入回归逐位复现 V9 的 16.2594/9.3572/20.7663 Å；2×2 回归显示该判据在 24/24 组均“成功”，无判别力。详见 [V9 路径判据勘误](V9路径判据勘误_Phase12B.md) 与 [几何回归与收敛性](Phase12B_几何算法回归与收敛性报告.md)。V9/V10 状态仍不得合并；`NOT_FOUND_UNDER_MODEL_AND_SAMPLING` 不等于不存在通路。

## 合并来源（8份）

1. 05_载药计算/UPA_MOF孔道匹配报告.md
2. 05_载药计算/UPA_MOF相互作用研究.md
3. 05_载药计算/UPA真实孔道进入性分析.md
4. 05_载药计算/第五阶段UPA可达性分析.md
5. 05_载药计算/第六阶段UPA多构象进入性与模型限制.md
6. 05_载药计算/V7_UPA可容纳与几何路径证据.md
7. 05_载药计算/V9_UPA在γCDK和MOF808的几何可达性报告.md
8. 05_载药计算/V10_UPA多模型孔腔容纳与路径可达性.md

## 完整历史内容


---

## 原文归并｜UPA_MOF孔道匹配报告.md

来源文件：05_载药计算/UPA_MOF孔道匹配报告.md

> 历史阶段原文，仅作为当时的研究记录；其中已过时的阻塞/推断以当前统一状态与原始新数据修正。

# UPA–MOF/MCOF孔道匹配初筛

## 范围与结论

用RDKit ETKDGv3/MMFF94s中性UPA真空构象的包围盒与文献名义窗口/孔腔做定性筛查。最佳构象约16.44 × 8.944 × 6.905 Å；构象集合会改变长度与截面。UPA柔性、质子化、溶剂化、孔窗动态和材料缺陷均未建模，因此此处不等于动力学直径、Ze​​o++孔限径、吸附量、对接、MD或载药率预测。

| 候选 | 文献名义孔窗/孔腔 | 判断 |
|---|---|---|
| MOF-808 | ~14 Å窗口；~18.4 Å主笼 | 截面有望进入，长轴接近主笼，条件可行 |
| γ-CD-K MOF | ~4–8 Å窗口；~17 Å腔 | 边界，仅大窗口端接近UPA截面 |
| MIL-101(Fe) | ~12/16 Å窗口；~29/34 Å腔 | 名义尺寸可行；Fe兼容性未验证 |
| Cu-DT MCOF | 报告孔约3.69 nm | 尺寸足够，但实际孔可达性和浸出未知 |
| UiO-66-NH2 | ~6 Å窗口；~8/11 Å腔 | 可能受窗口限制，缺陷样品需实测 |
| MIL-100(Fe) | ~4.8/8.6 Å窗口；~25/29 Å腔 | 较大窗口边界，小窗口不通过 |
| ZIF-8 | ~3.4 Å窗口；~11.6 Å腔 | 排除完整分子孔内进入；表面吸附是另一机制 |

## 后续实验

先验证药物身份/含量和LC-MS/MS质量平衡；比较MOF-808、γ-CD-K MOF与SBA-15非MOF对照的浸渍/沉积条件。分析初始液、上清、洗液、载体提取物和模拟释放液中的完整UPA与降解物；同步检查孔结构、晶相、金属/配体浸出。在化学稳定性、载体安全和释放回收门槛通过前，不做动物疗效结论。

## 结构来源

- MOF-808尺寸：[primary structural context](https://www.sciencedirect.com/science/article/pii/S2773058124000346)；本地COD 4121463结构文件的基础解析只报告晶胞/占位，不计算孔径。
- γ-CD-K MOF IBD系统：[Si et al. 2025](https://doi.org/10.1002/adhm.202501160)。
- MIL-101(Fe)：[结构/孔道研究](https://www.sciencedirect.com/science/article/abs/pii/S0021979726001451)。
- Cu-DT MCOF：[Luo et al. 2024](https://doi.org/10.1002/eem2.12732)。
- [UiO-66](https://doi.org/10.1021/ja8057953)、[MIL-100](https://doi.org/10.1021/jacs.5c12269)、[ZIF-8](https://doi.org/10.1126/science.1152516)。


---

## 原文归并｜UPA_MOF相互作用研究.md

来源文件：05_载药计算/UPA_MOF相互作用研究.md

> 历史阶段原文，仅作为当时的研究记录；其中已过时的阻塞/推断以当前统一状态与原始新数据修正。

# UPA–MOF 相互作用研究

## 本阶段判定

本地没有适用于 UPA–MOF-808 的原子电荷、框架力场、溶剂化参数、经过验证的周期结构或宿主–客体基准数据。未计算吸附能、结合自由能、分子动力学轨迹或客体取向能量；下文是提出实验可区分的机制假设，不是计算结果。

## 可检验的作用假设

| 假设 | 可能来源 | 区分它的实验 |
|---|---|---|
| 氢键/极性作用 | UPA 的杂环 N、环 NH 与羰基，和框架羟基/水/羧酸氧之间 | 改变含水量和竞争溶剂，比较洗脱速率；红外位移仅作为辅助证据 |
| 静电与质子化态作用 | 酸性下 UPA 单质子阳离子比例增加；材料端基与残余对离子会改变量 | pH/离子强度梯度，完整 UPA 定量并同步测 Zr/配体浸出；先确认材料不因介质改变 |
| π/疏水及色散接触 | UPA 芳香稠环与 BTC/孔壁芳香面 | 与 SBA-15 或无芳香表面比较；用竞争芳香客体/溶剂和可逆洗脱做机制探针 |
| 配位或强表面结合 | 开放 Zr 位点可能与杂原子接触 | 检测是否出现难以温和洗脱、配体置换或 Zr/BTC 浸出；出现框架损坏时不解释为有利载药 |

上述作用在水相中会受竞争水合、盐、胆盐和位点封端影响。MOF-808 的节点封端和缺陷状态与合成批次相关；现有 CIF 的部分占位不能用于定位可接近 Zr 位点。

## 首轮实验对照

用完整 UPA LC-MS/MS/HPLC 方法测初始液、装载上清、逐次洗液、材料提取液及容器/滤膜冲洗液；拆分母体与降解物，完成质量平衡。干燥材料比较 PXRD、孔容/BET 与 TGA/DSC，并加入空白 MOF、无 MOF 的 UPA 过程对照及 SBA-15 比较。只有当温和洗涤后保留量、孔容变化和可逆释放等正交证据一致时，才称“支持孔内负载”；FTIR 峰位或表面元素信号不能单独证明。

## 计算放行条件

先取得可追溯有序 MOF 结构并验证节点/客体；为 UPA 的中性、单质子态生成构象；检验 MOF 力场覆盖 Zr–O 节点、UPA 电荷模型、交叉项与溶剂设置；通过已知小分子吸附基准后再比较不同模型。否则不报 eV/kcal·mol⁻¹ 结合强弱。



---

## 原文归并｜UPA真实孔道进入性分析.md

来源文件：05_载药计算/UPA真实孔道进入性分析.md

> 历史阶段原文，仅作为当时的研究记录；其中已过时的阻塞/推断以当前统一状态与原始新数据修正。

# UPA 真实孔道进入性分析

## 结论

**当前没有可报告的 MOF-808/UPA 原子级进入或通过结果。** 原因是源 CIF 的互斥部分占位没有化学解析，也未取得已验证有序替代结构；不在多个模糊孔腔里摆放分子来制造“进入率”。此前按分子盒与文献孔窗比较的筛查保留为历史基线，但不是本阶段真实晶体进入证据。

## 已完成的计算准备与验证

新增 `07_科研代码/src/mof_ibd/crystal_geometry.py`，含：

- 任意三维分数坐标映射至 [0,1) 和 Gemmi 周期最小镜像距离；
- 对 Cartesian 原子球执行重叠检查；
- 在单位晶胞及 26 个相邻周期影像中做宿主–客体原子球碰撞检测；
- 前置拒绝部分占位/显式无序模型；
- Zeo++ `.res` 的 `Di/Df/Dif` 数值与 Å 列解析。

这些函数只表示给定半径下的硬球空间筛选；没有静电、色散、去溶剂化自由能、框架柔性或溶液效应。周期碰撞算法由合成的 10 Å 立方周期测试夹具验证；那只是单元测试，不是 MOF-808/UPA 计算。测试中也确认 disordered CIF 会被 gate 拒绝。

## 本阶段状态

1. 新的 UPA 多构象工作已完成，三种质子化模型的 vdW 尺寸分布见高级构象报告。
2. MOF-808 的真实孔窗、沿通道姿态、转动扫描、最小碰撞距离和穿越路径均**未计算**。
3. 不把名义 14 Å 孔窗或 18.4 Å 主笼写作本地新测 PLD/LCD。
4. 也不把 MOF 粉末中 UPA 浓度下降等同于孔内负载；第一轮实验用洗脱动力学、孔容变化、质量平衡与表面/孔内对照共同判别。

## 继续计算的输入门

取得并验证一个有序周期模型后，先对 UPA 的中性和合理质子化微观态采样构象及刚体取向；用明确的原子半径表和周期宿主搜索进行硬球碰撞，报告无碰撞姿态比例及其对半径/构象的敏感性。入口路径要在同一框架坐标中连续采样，不能只比较静态孔窗。仅在力场、电荷和溶剂处理经验证后，再评估能量或分子动力学。



---

## 原文归并｜第五阶段UPA可达性分析.md

来源文件：05_载药计算/第五阶段UPA可达性分析.md

> 历史阶段原文，仅作为当时的研究记录；其中已过时的阻塞/推断以当前统一状态与原始新数据修正。

# 第五阶段 UPA 可达性分析

日期：2026-10-23  
结论：**暂时无法给任何本项目候选材料下“孔道可进入”或“孔道不可进入”的数值结论。**

## 本轮可用证据

1. UPA 既有高级构象结果是游离分子构象采样，不包含真实材料晶胞、孔窗、溶剂、节点封端、缺陷、表面化学或框架柔性。它只能描述所建模分子的几何，不等于 host–guest 可进入性。
2. MOF-808 的本地 COD-4121463 CIF 有部分占位与显式无序组，客体/溶剂身份、节点封端和唯一有序模型均未解决。现有 CIF 门控拒绝 PLD/LCD、通道、可及体积、表面积和 PSD 计算。
3. γ-CD-K MOF 的 CCDC 1967053、1967054、1967055 尚未取得 CIF；相名编号对应关系以及 SQUEEZE 状态尚未逐条核验。
4. SBA-15 是非 MOF 介孔 SiO₂，不存在可由本轮代替真实批次表征的唯一晶体模型。MOF-808 或 γ-CD-K 的一个公开单晶模型也不能自动代表本项目粉末批次。

逐条文件与访问状态见 `04_MOF_MCOF/结构文件/结构获取与计算就绪状态.csv`；真实材料结果表为 `04_MOF_MCOF/孔道分析/第五阶段真实孔径结果.csv`。孔径数值保持空白，不以文献名义孔径、SBA-15 其他批次或 EDI 回归值填充。

## 几何与化学判读边界

取得合格有序结构后，Zeo++ `.res` 中 `Di` 是最大内含球直径（常用于 LCD），`Df` 是最大自由球直径（本项目明确作为几何瓶颈/PLD 别名），`Dif` 是自由球路径上的最大内含球直径。项目代码现保留三个原始字段，避免把 `Dif` 误作 PLD。详细字段、探针与软件基准见 [`孔隙分析环境与基准报告`](../../02_GitHub工具/工具评估/孔隙分析环境与基准报告.md)。

几何筛选还需按 UPA 的多构象/可质子化状态、最低截面方向、溶剂和温度条件评估。即使最小静态截面小于名义孔窗，也不能单凭静态球径断言扩散绝对不可能；同样，`Df` 较大也不证明高载量或高亲和力。需要报告 probe 半径、框架模型和孔道连通性。仅有静态球探针计算不提供结合能、吸附自由能或扩散系数。

## 更新结论

- γ-CD-K MOF：保持为**第一顺位比较性小试**，理由是已有同类 γ-CD-MOF/藻酸盐/5-ASA IBD 工艺先例；这不是 UPA 孔内装载证据。必须用直接固相提取和完整质量平衡检验。若只证明表面吸附，应按实际机制重命名或停止升级。
- MOF-808：保持**条件性并行挑战材料**。取到有序结构后再讨论 UPA 几何进入；并行测介质稳定性、Zr/BTC 浸出和晶相变化。
- SBA-15：仅作为**非 MOF、批次表征驱动的比较材料**。应按本项目批次 BET/孔径分布，而不是周期 CIF 进行比较。

任何体外几何或小试结果都不能证明临床结肠靶向、口服安全、体内 PK 或 IBD 疗效；本阶段未执行动物实验。


---

## 原文归并｜第六阶段UPA多构象进入性与模型限制.md

来源文件：05_载药计算/第六阶段UPA多构象进入性与模型限制.md

> 历史阶段原文，仅作为当时的研究记录；其中已过时的阻塞/推断以当前统一状态与原始新数据修正。

# 第六阶段 UPA 多构象进入性与模型限制

日期：2026-10-23  
结论：**当前 TOP3 材料的 UPA 周期几何进入性仍为 BLOCKED；MOF-5 仅增加独立框架上的静态几何方法演示。**

## UPA 输入沿袭

沿用项目 PubChem CID 58557659 的异构 SMILES。中性模型为 `C17H19F3N6O`，分子量 380.374 g/mol；立体中心经 RDKit 检查为 (2S,6R)。半水合物称量以游离碱当量 380.38/389.38 换算，但不用于本几何姿态筛选。

已有 ETKDGv3/MMFF94s 真空构象工作流各自保留中性游离碱、候选 N9 单质子化态、候选 N17 单质子化态。三态分别保留 69、50、63 个 10 kcal/mol 窗内结构用于原结果表；现存 SDF 含每态 5 个低能代表结构，本轮静态姿态演练从这 5 个/态结构中均匀抽取。微观态总能量不跨态比较；N9/N17 是候选位点而非经实验证实的优势态。既有状态与坐标见 [`UPA 高级构象研究`](../03_UPA分子研究/高级构象分析/UPA高级构象研究报告.md) 及配套 JSON/SDF。

## 框架门控

| 材料/结构 | 本阶段门控 | UPA 姿态/进入结果 |
|---|---|---|
| MOF-808 COD 4121463 | 19 个部分占位位点及无序组未解；拒绝有序孔计算 | **BLOCKED**；不放置 UPA |
| MOF-808 CCDC 1871192 | 原始 CIF 已取得并校验哈希，但有 16 个部分占位位点和无序组 1–8 | **BLOCKED**；不修复/选择占位 |
| γ-CD-K CCDC 1967053/54/55 | CIF 未取得；相名、SQUEEZE/客体对应仍未核实 | **BLOCKED**；需人工通过 CCDC 官方入口下载 |
| SBA-15 | 本项目是批次材料，不存在唯一周期 CIF | **BLOCKED_FOR_BATCH_CLAIM**；需批次 BET/孔容及孔径分布 |
| EHU-30 COD 7123330 | CIF 计量缺两个预期 μ3-OH 氢原子；只留几何执行记录 | **CONDITIONAL_GEOMETRY_ONLY**；所有孔隙指标从科学结果中排除 |
| ZIF-8 COD 7111973 | 3 个部分占位位点，未重建有序模型 | **REJECT**；未计算孔隙/UPA |
| MOF-5 COD 1516287，280 K | 全占位、无无序；原始键长表支持 Zn₄O-BDC 连接；独立方法验证框架 | **静态几何演示**；不是项目候选、不是 TOP3 结果 |

来源、原始文件路径和哈希见 `04_MOF_MCOF/结构文件/V6_结构来源台账_2026-10-23.csv` 和第六阶段结构状态表。没有取得的结构没有写入估算孔径或零值。

## MOF-5 静态硬球演练

使用 COD 1516287 原始 280 K CIF、15 个现存低能 SDF 代表构象（每个微观态 5 个）、每态 1,000 个随机位置/均匀四元数取向。采用周期性最小像碰撞检查。宿主与客体均按 Zeo++ 源码中的 CCDC 表半径：H 1.09、C 1.70、N 1.55、O 1.52、F 1.47、Zn 1.39 Å；对全部半径乘数 0.90、1.00、1.10 做敏感性筛查。随机种子 `2026102301`。完整 3,000 姿态逐条记录在 `04_MOF_MCOF/孔道分析/V6_MOF5_UPA_static_pose_geometry_run01/upa_static_pose_trials.csv`。

| 微观态 | 0.90 半径倍数 | 1.00（基准） | 1.10 半径倍数 |
|---|---:|---:|---:|
| 中性游离碱 | 5/1,000 | 1/1,000 | 0/1,000 |
| N9 单质子化候选 | 8/1,000 | 5/1,000 | 4/1,000 |
| N17 单质子化候选 | 9/1,000 | 6/1,000 | 0/1,000 |

**解释范围仅为静态放置：**有限随机搜索中至少找到一组基准半径下无碰撞的 pose。命中比例受本次采样、现存 SDF 五个代表构象和硬球半径影响，不能解释成吸附概率、平衡占有率或进入率。N9/N17 态也不表示溶液优势形态。

本演练没有计算 6D 姿态路径连通性、溶液扩散、框架柔性、脱溶剂化、吸附能、自由能或载药量；没有将 MOF-5 结果外推至 γ-CD-K、MOF-808、SBA-15 或实际样品。数值和每个姿态的中心/四元数见 `upa_static_pose_summary.json` 与 CSV。

## 升级所需证据

1. 通过人工交接取得 γ-CD-K CCDC CIF 与 RSC pristine MOF-808 真实附件；记录文件原名、哈希、晶相、SQUEEZE/客体和实际项目批次对应关系。
2. 对各模型冻结化学式、节点封端、客体处理、原子占位及独立结构模型编号；若无序不能解析，继续保持 BLOCKED。
3. 通过门控后才对项目框架进行 PBC 多取向碰撞、静态空腔、路径连通和半径/阈值敏感性分析；分开报告 `静态可放置`、`硬球几何路径可能可达`、`真实吸附/溶液扩散`。
4. UPA 吸附自由能、加载量或扩散只有在可验证的力场、电荷和溶剂模型或实验测量充分后再研究；仅凭静态球探针或硬球姿态不作这些结论。

当前阶段没有 UPA@γ-CD-K、UPA@MOF-808 的几何进入结论，且没有任何真实载药/释放数据。


---

## 原文归并｜V7_UPA可容纳与几何路径证据.md

来源文件：05_载药计算/V7_UPA可容纳与几何路径证据.md

> 历史阶段原文，仅作为当时的研究记录；其中已过时的阻塞/推断以当前统一状态与原始新数据修正。

# V7 UPA 可容纳与几何路径证据

**候选结果：BLOCKED。** 本阶段没有取得通过晶体化学与模型身份审查的 γ-CD-K CIF 或有序、化学明确的 pristine MOF-808 周期模型。因此不报告候选 PLD/LCD、静态姿态、空间路径、吸附能、扩散、实际载药量或孔内定位。MOF-808 COD-4121463 与 CCDC-1871192 原始 CIF 都存在未解析部分占位/无序；MOF-808 理论 SI 尚未取得。γ-CD-K CCDC-1967053/54/55 尚无本地 CIF。

UPA 身份沿用项目保留的 [PubChem CID 58557659 异构 SMILES 与构象审计](../03_UPA分子研究/高级构象分析/UPA高级构象研究报告.md)：RDKit 核对中性游离碱分子式 `C17H19F3N6O`、(2S,6R)；中性态、N9 与 N17 单质子化态分别作为候选状态。固体半水合物称量仅在 UPA assay basis 对应该水合形态时折算游离碱当量，不把半水合物作为孔道内的几何客体。

## 本阶段新增算法审查

新增 `07_科研代码/src/mof_ibd/configuration_space.py`：在周期晶胞内部构建有限平移网格与离散刚体取向图，使用明确的硬球半径进行宿主—UPA 碰撞检查，并对边的平移/转动插值采样后执行图搜索。这个原型尚未表示晶体外部的体相溶液储库或“外部→孔口”入口；因此即使未来在候选模型上找到胞内路径，也不能自动称为从溶液进入。成功标签 `PATH_FOUND_GRID_APPROXIMATION` 仅表示固定模型、网格和角度采样下存在胞内几何路径；失败标签 `NOT_FOUND_UNDER_MODEL_AND_SAMPLING` 仅表示当前有限搜索未找到路径。有限分辨率可能漏掉狭窄通路或碰撞；模型假设不含热涨落、框架柔性、溶剂竞争、脱溶剂化、自由能或扩散系数。

独立合成开孔与封闭墙夹具分别返回有路径与无路径；测试输入标记为 `SYNTHETIC_TEST_ONLY`，在 `07_科研代码/tests/fixtures/v7_structure_import/`。既有第六阶段测试覆盖周期最小像碰撞、边界行为和 MOF-5 静态摆放半径敏感度；本阶段路径 routine 自身的测试只证明简单开/闭夹具真值。该 routine 尚未接上候选晶体全分子构象/可信范德华半径自动准备管线。已有 MOF-5 统计仅作第六阶段独立方法参考，不追加姿态数，也不外推为候选结果。

## 结构到机制的证据分层

1. **结构门 PASS**：说明所登记的来源模型能进入几何计算；需另有晶体化学审查。
2. **空间可容纳**：某一指定微观态和构象在给定半径假设下存在无碰撞姿态。
3. **几何路径可达**：指定起终态之间在有限配置空间网格上找到连续近似路线。
4. **溶液进入/吸附/载药**：本项目尚无能支持这些结论的自由能、溶剂模型或实验质量平衡证据。

下一步：用户提供 CCDC/RSC 原始附件后逐模型核验相、客体/溶剂、SQUEEZE、节点端基、电荷与连通；仅通过审查的候选模型才开展多构象容纳、路径和采样敏感度分析。UPA 中性态与 N9/N17 单质子化候选态分别分析；不同微观态的真空 MMFF 能量不跨态比较。实验固态半水合物称量的游离碱当量换算也不能当作孔道客体几何。


---

## 原文归并｜V9_UPA在γCDK和MOF808的几何可达性报告.md

来源文件：05_载药计算/V9_UPA在γCDK和MOF808的几何可达性报告.md

> 历史阶段原文，仅作为当时的研究记录；其中已过时的阻塞/推断以当前统一状态与原始新数据修正。

# V9｜UPA在γ-CD-K和MOF-808的几何可达性报告

## 化学身份与计算边界

中性UPA以PubChem CID 58557659异构SMILES为准：`CC[C@@H]1CN(C(=O)NCC(F)(F)F)C[C@@H]1c1cnc2cnc3[nH]ccc3n12`，式`C17H19F3N6O`、InChIKey `WYQFJHHDOKWSHR-MNOVXSKESA-N`。PubChem名称立体编号为(3S,4R)；RDKit在当前canonical原子编号中报告0-based atom 2为S、atom 6为R，两者是不同编号体系的同一立体结构。该异构结构和立体化学核对以[PubChem CID 58557659](https://pubchem.ncbi.nlm.nih.gov/compound/58557659)及项目RDKit记录为依据。

游离碱/半水合物只影响称量换算。本几何模型不额外加入“半个水分子”。N9/N17分别是两个候选单质子化微观态；未跨微观态比较孤立分子的MMFF真空总能量。

状态：`PASS_ALGORITHM_ONLY_PROVISIONAL_HOST_MODEL`。科学范围为周期性MOF-808 Model I的静态刚性框架几何；Model I是来源于Yang 2021的理论周期坐标，不是项目实批次。γ-CD-K的三个CCDC条目因占位/未知SQUEEZE客体/来源身份冲突未通过UPA宿主几何门，所以本轮不对其摆放或路径作数值报告。

## 可复现设置

- 宿主源：Yang 2021模型I，数据块`mof808`，周期三斜胞`25.001, 25.000, 24.997 Å; 59.70°, 59.72°, 59.77°`，312个宿主位点；输入CIF SHA-256 `8b3974a03d975d1b5d6a4f6cd5ac0781e293f3b4e570084e67063bf724c8d933`。
- 原子半径（Å）：宿主H 1.09、C 1.70、O 1.52、Zr 2.00；客体H 1.09、C 1.70、N 1.55、O 1.52、F 1.47。UPA SDF SHA-256 `875653de774dd4197a71ce0bec7a83b3daade53775285814ead097b60637eb6d`。
- 既有SDF每微观态保留5个构象；每态200个固定随机种子`2026102501`的均匀平移/随机旋转试放。周期三斜距离用Gemmi晶胞转换和27邻胞图像壳处理。仅报告无硬球碰撞姿态的采样计数，不将其称为概率。
- 碰撞半径总和缩放0.90/1.00/1.10作敏感性；路径用8×8×8周期网格，中心间连边按固定最佳采样取向插值，最大平移步长0.5 Å。路径中不旋转UPA；网格不做更细分收敛外推。

## 结果

| UPA状态 | 无碰撞姿态（半径缩放0.90 / 1.00 / 1.10；每态200次） | 周期路径状态（缩放1.00） | 可达网格点/最大周期连通分量 | 端点最小像距 |
|---|---:|---|---:|---:|
| 中性游离碱 | 12 / 6 / 4 | `GEOMETRIC_PATH_IN_MODEL` | 33 / 30 | 16.2594 Å |
| N9候选单质子化态 | 11 / 9 / 7 | `GEOMETRIC_PATH_IN_MODEL` | 37 / 20 | 9.3572 Å |
| N17候选单质子化态 | 11 / 10 / 5 | `GEOMETRIC_PATH_IN_MODEL` | 28 / 25 | 20.7663 Å |


这些是**有限随机采样的静态硬球无碰撞命中数**和固定取向的周期内几何路径。状态均能找到模型内的周期路径；不能据此说明从真实晶体外表面进入，因为没有有限晶面或孔口边界模型，也未考虑构象柔性、溶剂、宿主柔性、电荷、宿主-客体能量或跨向旋转。

## 输出与解释

`V9_ModelI_UPA_geometry_run01/`保留：运行JSON、每态200条采样CSV、每态best pose SDF、输入拷贝/审计。SDF记录是示例无碰撞构型，不是结合构象。`GEOMETRIC_PATH_IN_MODEL`不等于分子动力学扩散、吸附自由能、装载概率、释放速率或载药实测。未运行γ-CD-K路径，不以Model I结果替代；未建立候选批次对应关系，结论只可标`UPA_GEOMETRY_ONLY`。

后续要做有效的科学复核，应由MOF结构研究者确认Model I末端水/节点化学并用更高分辨率网格/显式取向自由度验证瓶颈；若实际样品与模型不匹配，需用实际批次PXRD和活化模型重新建立宿主。UPA实测载药、回收、稳定性与动物/疗效状态继续未测/NO-GO。



---

## 原文归并｜V10_UPA多模型孔腔容纳与路径可达性.md

来源文件：05_载药计算/V10_UPA多模型孔腔容纳与路径可达性.md

> 历史阶段原文，仅作为当时的研究记录；其中已过时的阻塞/推断以当前统一状态与原始新数据修正。

# UPA 在多个 MOF-808 周期模型中的几何容纳与路径筛选（V10）

本报告只描述周期模型中的硬球几何筛选。UPA 中性、N9+、N17+ 是建模微观态；各态由已有 MMFF94s 最低能构象 SDF 提供，不据此推断介质中比例，也不跨电荷态比较真空 MMFF 绝对能。

输入核验：原 SDF 共 15 条（neutral/N9+/N17+ 分别 5/5/5 条），逐条核对分子式、形式电荷、显式氢、CIP 立体中心、质子化 N 位点和收敛标志。SDF 上游采用 ETKDGv3, one thread per state, deterministic state-specific seeds，MMFF94s, gas phase, up to 1000 iterations；随机种子基值 20261023，各状态在基值上递增 997；每态请求 100 个构象，按态内最低能 ±10.0 kcal/mol 保留，输出供筛选的低能 SDF 构象。

静态姿态采样：每模型/微观态 200 次，均匀抽取现有 SDF 构象并随机单位四元数，半径比例 0.90/1.00/1.10。命中比例是采样器命中率，不是装载概率。路径采用 8×8×8 空间网格、12 个四面体旋转方向、15° 方向边插值和 0.50 Å 平移边插值。

周期内部路径从最佳采样姿态附近 27 个网格中心与旋转自由度检查；目标为沿 a 方向半个周期的另一侧。没有构建有限晶面、孔口或外部溶液，因此不能推出外表面进入。

|模型|Table S1 端基组|保留孔内水/胞|微观态|无碰撞数/200（半径 0.9/1.0/1.1）|路径 1.0|路径 0.9/1.1（只对 neutral/N17+）|
|---|---|---:|---|---|---|---|
|I|μ2-formate 基线|0|neutral_free_base|12 / 6 / 4|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|I|μ2-formate 基线|0|protonated_N9|11 / 9 / 7|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|未测 / 未测|
|I|μ2-formate 基线|0|protonated_N17|11 / 10 / 5|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|II|混合端基|0|neutral_free_base|15 / 9 / 5|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|II|混合端基|0|protonated_N9|12 / 7 / 6|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|未测 / 未测|
|II|混合端基|0|protonated_N17|10 / 7 / 5|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|V|μ2-formate + hydroxo/aqua|0|neutral_free_base|15 / 10 / 7|PATH_FOUND_GRID_APPROXIMATION|PATH_FOUND_GRID_APPROXIMATION / PATH_FOUND_GRID_APPROXIMATION|
|V|μ2-formate + hydroxo/aqua|0|protonated_N9|17 / 13 / 10|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|未测 / 未测|
|V|μ2-formate + hydroxo/aqua|0|protonated_N17|10 / 8 / 6|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|VIII|κ2-formate|0|neutral_free_base|20 / 14 / 11|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|VIII|κ2-formate|0|protonated_N9|13 / 11 / 9|PATH_FOUND_GRID_APPROXIMATION|未测 / 未测|
|VIII|κ2-formate|0|protonated_N17|16 / 12 / 9|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|XI|μ2-formate + 保留孔水|6|neutral_free_base|19 / 15 / 8|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|XI|μ2-formate + 保留孔水|6|protonated_N9|17 / 13 / 10|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|未测 / 未测|
|XI|μ2-formate + 保留孔水|6|protonated_N17|22 / 17 / 9|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|XV|κ1-formate + aqua|0|neutral_free_base|13 / 10 / 6|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|XV|κ1-formate + aqua|0|protonated_N9|12 / 9 / 6|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|未测 / 未测|
|XV|κ1-formate + aqua|0|protonated_N17|12 / 10 / 6|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|XVI|hydroxo/aqua + 保留孔水（高采样 AV 极低端）|10|neutral_free_base|13 / 12 / 6|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|XVI|hydroxo/aqua + 保留孔水（高采样 AV 极低端）|10|protonated_N9|12 / 8 / 5|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|未测 / 未测|
|XVI|hydroxo/aqua + 保留孔水（高采样 AV 极低端）|10|protonated_N17|9 / 6 / 5|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|

## 方法和文件

逐试探姿态保存在 `V10_UPA_多模型几何路径/UPA_v10_static_pose_trials.csv`；在 scale 1.0 下有非重叠构型时，保存其带元数据 SDF。逐条路径含网格点序列、姿态、试探计数和状态，见 `UPA_v10_periodic_paths.json`。

主筛选模型在高采样孔隙结果后按化学类别分层：I（μ2-formate 基线）、II（混合端基）、V（μ2 + hydroxo/aqua）、VIII（κ2-formate 且高 Df）、XI（μ2 + 保留孔水）、XV（κ1 + aqua）和 XVI（aqua/hydroxo + 保留孔水，AV 低端）；并未只按最大孔径选样。

## 结论边界

- PATH_FOUND_GRID_APPROXIMATION 只是一条在给定硬球半径、周期晶胞和有限网格上的几何见证；NOT_FOUND_UNDER_MODEL_AND_SAMPLING 不是证明不存在通路。
- 结果未包含主客体能量、溶剂、对离子、框架柔性、配体/水移动或扩散动力学。没有经过验证的 Zr6–BTC–端基–UPA 统一参数和参考实验，本阶段不计算吸附能或 MD。
- 项目实际批次证据固定为 NO；不推断载药量、释放率、安全性或体内行为。
