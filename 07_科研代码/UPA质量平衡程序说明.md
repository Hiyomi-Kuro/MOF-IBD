# UPA 质量平衡导入与分析程序

## 数据状态与适用范围

`src/mof_ibd/quality_balance.py` 与 `scripts/upa_quality_balance.py` 只读取显式填写的实验数据，不创建样本测定值。三个导入CSV在 `08_实验研究设计` 中，目前只有表头。单元测试中的合成数字仅用于验证代码算术，不是研究结果。

本程序把母体UPA和经分析方法确认的降解物分别量化；总质量平衡以“UPA游离碱当量”汇总。只有当每个计划分相、每个目标分析物都录入实测值或明确的低于LOQ记录时才计算。任何缺行、空响应、未声明的分相或超出校准范围都会拒绝计算或将对应指标标为“未测”。

程序按清单中的 `expected_fraction_ids × expected_analytes` 检查数据完整性。实验负责人须在开始测定前按实际流程声明全部输出流，例如：`solid_extract;loading_supernatant;wash_01;precipitate;filter_rinse;vessel_rinse`，并为每个目标分析物记录每个分相。程序能验证声明的网格无缺项，但不能替代实验人员确认这个清单覆盖了所有物料去向。

## CSV字段

### 样本清单

文件：`08_实验研究设计/UPA质量平衡_样本模板.csv`

- `sample_id`：唯一的工艺样本编号。独立工艺重复须使用不同编号。
- `batch_id`、`material`、`process_replicate`：批次、材料、工艺重复标识，用于统计分组。
- `initial_mass_mg`：投入的UPA物料称量质量；新模板另有 `initial_mass_unit`，可写 `mg`、`µg`、`ng` 或 `g`，分析前统一换算为mg。旧CSV没有单位列时按mg读取。
- `drug_form`：只接受 `free_base` 或 `hemihydrate`。
- `assay_fraction`：该称量形态的实测含量比例，范围为0到1；例如98.5%填 `0.985`。
- `assay_basis`：`drug_form` 表示含量针对实际称量形态；`free_base_equivalent` 表示证书/方法已经给出游离碱当量，程序不再扣除结晶水。
- `initial_mass_sd_mg`、`assay_fraction_sd`：各自测量标准不确定度；`initial_mass_sd_unit` 可单独声明称量SD单位。要报告完整起始质量SD，两列都须有依据；缺值不会当作零。
- `carrier_mass_mg`、`carrier_mass_sd_mg`：投入载体质量及其SD；`carrier_mass_unit` 和 `carrier_mass_sd_unit` 可声明mg、µg、ng或g。载体质量缺失时DL标记未测；EE仍可基于固相提取计算。
- `curve_id`：该样本所用校准曲线编号；仅当测量CSV使用峰面积定量时必填。
- `expected_fraction_ids`：分号分隔的全部预期分相ID。
- `expected_analytes`：分号分隔的全部目标分析物ID，至少含一个母体UPA分析物。

当 `drug_form=hemihydrate` 且 `assay_basis=drug_form` 时，起始游离碱当量为：

```text
initial_mass_mg × assay_fraction × 380.38 / 389.38
```

`380.38 g/mol` 与 `389.38 g/mol` 分别对应无水UPA和UPA半水合物。若 `assay_basis=free_base_equivalent`，质量已是游离碱当量，不重复做半水合物换算。当前实现不接收未知水合态或盐型；确认供应品形态后再填表。[DailyMed RINVOQ标签](https://dailymed.nlm.nih.gov/dailymed/lookup.cfm?setid=2966aec7-2ef0-923c-d8ff-fe1a957bf095)列出半水合物分子式与分子量。

### 标准曲线

文件：`08_实验研究设计/UPA质量平衡_标准曲线模板.csv`

每行是一个标准溶液的实测响应。浓度填写经标准品证书含量和配液稀释修正后的分析物浓度。浓度单位支持 `mg/mL`、`mg/L`、`µg/mL`、`µg/L`、`ng/mL`（也接受 `ug`、`mcg` 拼法），程序统一换算为mg/mL。同一曲线至少需要5个不同的非零浓度水平；有空白时可额外录入零浓度。程序使用普通最小二乘直线并报告斜率、截距和R²；不默认加权，也不把R²自动解释为方法通过。只有用户显式设置 `--min-r-squared` 时才按该门槛拒绝曲线。样品反算浓度不得超出正浓度标准范围，程序不外推。

若实验室已经用经过验证的方法把仪器响应换算成浓度，可直接在测量CSV填浓度，不需要校准CSV。峰面积和浓度不能混填或互相替代。

### 分相测量

文件：`08_实验研究设计/UPA质量平衡_测量模板.csv`

- `sample_id`、`fraction_id` 与样本清单对应；每个 `fraction_id × analyte` 可有多条技术进样记录。技术进样不是独立工艺重复。
- `fraction_class` 可填 `bound_solid`、`supernatant`、`wash`、`precipitate`、`filter_rinse`、`vessel_rinse`、`other`。
- `analyte_role` 为 `parent` 或 `degradant`。新模板增加 `analyte_kind`（`drug_parent`、`drug_degradant`）；标记为金属/元素/ICP浸出的记录会被拒绝，必须另用独立的浸出数据分析，不能和UPA母体当量相加。母体UPA当量系数必须是1。
- `quantitation_basis` 为 `concentration` 或 `peak_area`。后者用样本清单的 `curve_id` 反算。
- `measurement_status` 为 `measured`、`below_lod`、`below_loq` 或 `zero_reported`。空白、`missing`、`not_measured`、未定性的ND或缺行都会拒绝计算；负浓度/峰面积拒绝。
- `below_lod` 需要正的 `lod_value`/`lod_unit` 且 LOD≤LOQ；`below_loq` 需要LOQ。两者均留空浓度和峰面积，分别按 `[0, LOD]` 或 `[0, LOQ]` 计算质量区间。精确录入的0必须标记 `zero_reported`；输出仍作为 `[0, LOQ]` 区间，不能当作定量到零。
- 浓度及LOQ/LOD单位支持mg/mL、mg/L、µg/mL、µg/L或ng/mL；`fraction_volume_unit` 支持mL、L或µL。程序统一换算为mg/mL和mL。旧模板无单位列时按mg/mL及mL读取。
- `dilution_factor` 是从仪器进样溶液回算到提取液的总稀释倍数；未稀释填1。
- `fraction_volume_ml` 是该浓度所代表的整份分相/提取液体积，不是进样体积；新模板的 `fraction_volume_unit` 可写mL、L或µL。测定液浓度×稀释倍数×代表体积得到分相中该分析物mg数。
- `upa_equivalent_factor` 将分析物mg换成UPA游离碱当量mg。母体固定为1；降解物必须基于已确认的分子量、化学计量及响应因子填写。尚无可靠换算依据的降解物不能纳入总质量平衡，不能用峰面积百分比替代。
- `concentration_sd`、`dilution_factor_sd`、`fraction_volume_sd_ml` 供一阶误差传播使用。相应不确定度字段不完整时，程序保留点估计，但SD留空。
- `quality_note` 可记录溶解、沉淀、滤膜损失、基质干扰或复测备注。

完整的母体和降解物质量平衡需要在每个计划分相里记录所有分析物。对无可检出量的分相也要明确记录 `below_loq` 和对应LOQ；不能省略一行来代表零。

## 指标定义

- **分相量** = 浓度 × 稀释倍数 × 代表体积；同时输出实测分析物mg与UPA当量mg。
- **全过程质量回收率** = 所声明全部分相、全部分析物的UPA当量之和 ÷ 起始UPA游离碱当量 × 100%。出现低于LOQ的值时输出区间，不输出单点回收率。
- 样本汇总分列总母体UPA与总降解物UPA当量；降解物只按用户输入的已验证换算因子计入总回收。固相中的母体与降解物也分别列出。
- **EE（母体UPA）** = `bound_solid` 分相中直接提取到的母体UPA游离碱当量 ÷ 起始UPA游离碱当量 × 100%。这是操作性直接固相提取指标，依赖预先定义洗涤/分相步骤；不从上清液减少量反推。
- **DL（母体UPA）** = `bound_solid` 中的母体UPA质量 ÷（载体投料质量 + `bound_solid` 中的母体UPA质量）× 100%。缺载体称量或固相提取数据时标记未测。
- **误差传播**：对浓度、稀释倍数、代表体积和称量/含量输入使用相互独立的一阶相对误差平方和；对分相和及比例也按独立误差传播。只有所需SD均录入时才输出SD。该假设不覆盖系统偏倚、相关校准误差或方法回收偏差。
- **批内统计**：按独立 `sample_id` 汇总同一材料/批次的样本结果，给出n、均值、SD、CV。技术进样先在同一分相内平均。
- **批间统计**：计算同一材料各批次均值之间的SD与CV；只有一个批次时标记 `INSUFFICIENT_BATCHES`。

## 连续取样与补液修正

`src/mof_ibd/serial_sampling.py` 与 `scripts/correct_serial_sampling.py` 用于同一、充分混匀的释放容器内连续取样。输入副本见 `08_实验研究设计/胃肠释放取样补液修正模板.csv`。每行记录取样前液体浓度/状态、取样前实际体积、本次取样体积、补液体积、补液UPA浓度/状态；首行给出基线液相UPA质量上下限。程序将此前取走样品的UPA质量加回当前液相质量，并扣除此前补液带入的UPA质量；同时输出体积账差，不会自动修补不明的体积变化。

- 新模板可为浓度、LOQ/LOD、体积和基线质量声明单位；程序统一换算为mg/mL、mL和mg。旧模板默认浓度mg/mL、体积mL、基线质量mg。`measurement_status` 与 `replacement_measurement_status` 可填 `quantified`、`below_lod`、`below_loq` 或 `zero_reported`。低于LOD/LOQ时按对应区间计算；零必须明确标记为 `zero_reported`，按 `[0, LOQ]` 保留区间。空状态拒绝，不默认为零。
- 累计净释放量是“当前液相量 + 既往取样量 − 初始液相量 − 既往补液带入量”，以区间方式输出。取样前浓度须代表均匀液相；应使用实际体积，不以名义容积替代。
- 该修正只适用于同一连续容器/介质序列；同一 `series_id` 中不得更换 `stage_id`。胃肠阶段切换时建立新 `series_id` 和新基线，前阶段回收液、沉淀、固体和器皿冲洗另按完整质量平衡分相登记。程序使用每个时间点实测的取样前体积；溶剂蒸发本身不移除UPA，但实际体积必须记录，体积账差保留并在 `volume_change_context` 解释，未查明的转移/溢出不能自动修正。

```powershell
python '07_科研代码\scripts\correct_serial_sampling.py' `
  --input '08_实验研究设计\你的连续取样数据副本.csv' `
  --out '08_实验研究设计\结果副本\连续取样修正结果.csv'
```

该程序拒绝空模板、覆盖原始输入和覆盖既有结果。其 `[0, LOQ]` 处理是分析物质量范围，不表示检测到零；若还需传播校准、体积等测量不确定度，应结合主质量平衡程序与方法学验证评估。

分析输出包括样本级结果、分相聚合结果、逐条技术测量换算明细、批内统计、批间统计和标准曲线拟合明细。原始CSV不会被改写；逐条明细保留校准曲线编号、录入浓度/峰面积、反算浓度、稀释倍数、代表体积、LOQ与UPA当量因子，便于复核换算链。质量平衡状态附带 `USER_DECLARED_STREAMS_ONLY_COMPLETENESS_NOT_INDEPENDENTLY_VERIFIED`，提醒清单覆盖性须由实验记录确认。

可选闭合窗口与R²阈值必须由分析方法验证和预先规定的项目方案决定。程序不内置通用通过区间；没有设闭合窗口时输出 `NOT_ASSESSED`。无真实响应时不拟合、不补值，也没有DOE回归功能。

## 方法与解释限制

本地Kashid和Kaldate 2025研究提供了UPA稳定性指示RP-HPLC方法的文献起点（C18柱、乙腈/0.1%甲酸、290 nm等），其报道线性范围、LOQ及强制降解结果不是本项目MOF/海藻酸盐提取物中的已验证方法性能。[论文 DOI:10.1007/s44371-025-00310-z](https://doi.org/10.1007/s44371-025-00310-z)。必须另行验证基质专属性、提取回收、滤膜/容器吸附、LOQ、降解物识别与定量因子；强制应力不能用于推定生理降解速率。

峰面积标定使用未加权直线，属于可审核的计算入口，不构成HPLC或LC-MS/MS方法验证。R²也不能替代残差、精密度、准确度、专属性、回收率、系统适用性和LOQ评估。EE和DL反映预定义操作流程下的固相提取结果，不单独证明分子进入MOF孔道。

## 环境与运行

程序与单元测试仅依赖Python标准库；项目已有环境为Python 3.12.10。无需NumPy、Gemmi、RDKit、Excel或网络连接。PowerShell从项目根目录运行：

```powershell
python '07_科研代码\scripts\upa_quality_balance.py' template --outdir '08_实验研究设计\CSV模板_新建副本'
python '07_科研代码\scripts\upa_quality_balance.py' analyze `
  --samples '08_实验研究设计\UPA质量平衡_样本模板.csv' `
  --measurements '08_实验研究设计\UPA质量平衡_测量模板.csv' `
  --calibration '08_实验研究设计\UPA质量平衡_标准曲线模板.csv' `
  --outdir '08_实验研究设计\质量平衡结果'
```

第二个命令对当前全空模板会返回退出码2并显示“未测/拒绝计算”，这是预期的防伪行为。实际分析时应先复制模板到独立数据目录、由实验记录员填写真实值，然后把 `--samples`、`--measurements`、可选的 `--calibration` 指向这些副本。输入文件不会被程序改写。结果默认拒绝覆盖已有同名文件；仅在明确替换时才传 `--overwrite`。

标准库单元测试入口（由统一验收时运行；其中数值均为合成夹具）：

```powershell
python -m unittest discover -s '07_科研代码\tests' -p 'test_quality_balance.py' -v
```

