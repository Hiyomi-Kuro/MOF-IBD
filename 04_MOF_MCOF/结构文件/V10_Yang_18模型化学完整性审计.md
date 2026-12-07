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
