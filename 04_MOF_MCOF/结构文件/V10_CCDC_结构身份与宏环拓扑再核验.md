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
