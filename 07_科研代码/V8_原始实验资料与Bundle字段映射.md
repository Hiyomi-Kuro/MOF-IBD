# V8｜原始实验资料与 Bundle 1.1 字段映射

**接口状态：** `SCHEMA_READY / NO_REAL_EXPERIMENTAL_DATA`。`templates/v8_experiment_bundle.template.json` 是空模板；它不含样本结果。`schema_version=1.1` 的真实数据在 CoA、已验证方法、t0 feed assay、批次、原始文件、QC 与级分记录齐全前不得分析。

## Bundle 顶层与原始文件映射

| Bundle 字段 | 实验室填写什么 | 验证/用途 |
|---|---|---|
| `study_id`, `bundle_id`, `sample_collection_started_utc` | 项目/采集轮次唯一 ID 与 ISO-8601 含时区采集开始时间 | 真实数据必须非空；采样时间用于确认 QC 准则已预先冻结 |
| `method.method_id`, `method_version`, `method_status` | SOP 编号与版本 | 真实数据必须为 `LAB_VALIDATED`；`IN_DEVELOPMENT` 仅表示模板/准备阶段 |
| `method.validation_record_id` | `raw_artifacts` 中方法验证报告的 `record_id` | SHA-256 本地核验；缺方法验证原件就拒绝真实数据分析 |
| `upa_coa` | CoA ID、UPA lot、free base/hemihydrate、assay fraction/basis、CoA 原件 record ID | 连接原始 CoA 和每个样本；不从文件名/片剂标签推断形态 |
| `raw_artifacts[]` | 每份 CoA、方法验证、校准/QC、仪器原始数据、批次/PXRD/吸附/ICP/称量表的相对路径或引用、类型和 SHA-256 | 本地文件需 SHA 一致；项目内路径禁止穿越；原件保留且不能由汇总表替代 |
| `analysis_events[]` | 仪器/分析失败、偏差、复测、排除原因及状态 | 只有 `RESOLVED` 或 `DOCUMENTED_NONBLOCKING` 可继续 |

## 样本身份与分组字段

物理样本 `sample_id` 由 `build_sample_id(study_id, material, upa_lot, material_batch_id, batch_id, process_replicate, group_id, timepoint_id)` 生成，格式为：

```text
MOFIBD__<study>__<material>__<UPA lot>__<material lot>__<process batch>__<process replicate>__<group>__<timepoint>
```

每个字段只允许 ASCII 字母/数字/点/下划线/连字符，保留 `__` 作为分隔符。1.1 真实样本必须 `group_id` 与 `timepoint_id` 非空并与规范 ID 相等；重复 ID、串批或跨样本测量会被拒绝。fraction、进样与技术重复分别用 `fraction_id`、`technical_replicate_id` 和 `injection_id`，不另造样本编号。

| `samples[]` 字段 | 记录内容 |
|---|---|
| `material`, `material_batch_id`, `batch_id`, `process_replicate` | 材料/实际批次、独立工艺瓶、区组/制备批标识 |
| `group_id`, `timepoint_id` | 组别与工艺终点；重复取样另进入 `serial_sampling` |
| `initial_mass_mg`, `drug_form`, `assay_fraction`, `assay_basis`, `coa_id` | API 名义称量与 CoA 形式/basis，保留作称量核对与来源追溯 |
| `carrier_mass_mg` | 实际干基载体质量及单位；用于 DL 分母 |
| `expected_fraction_ids`, `expected_fraction_classes`, `expected_analytes` | 每个样本预声明分相/分析物完整网格；所有声明行必须出现，未测值不得略过 |
| `source_record_id` | 连接实际称量/制备与批次记录 |

## t0 feed 独立输入流

Bundle 1.1 新增顶层 `feed_measurements[]`。它测量进入装载步骤的**实际完整 UPA 母体 feed**，与处理后的回收级分分开；这样输入量只作分母，不会因重复放进 `measurements[]` 而使质量平衡分子重复计入。每个物理样本至少两次高于 LOQ 的技术进样，记录：

- `feed_id`, `sample_id`, `batch_id`, `analyte=UPA`, `analyte_role=parent`；
- `measurement_status=measured`, `technical_replicate_id`；
- `concentration_value`, `concentration_unit`, `dilution_factor`, `feed_volume_ml`, `upa_equivalent_factor`；
- `loq_value`, `loq_unit`，以及原始 HPLC/LC-MS 的 `instrument_run_id`, `injection_id`, `source_record_id`；
- 进样的原始响应、曲线和标准序列必须在 `raw_artifacts`/`calibration[]` 中有哈希链。

导入器将浓度×稀释倍数×实际总 feed 体积×游离碱当量因子计算为每个 feed technical injection 的 UPA 当量，取技术进样均值作为 Bundle 1.1 质量平衡输入分母；技术进样间 SD 单独保留。缺少 feed、低于 LOQ、少于两次技术进样、重复复合键或批次不一致时拒绝计算。CoA/称量数据仍保留，用来对照 feed 制备，但不替代 t0 实测量。

## 回收级分与测量记录

首轮每个瓶的 `expected_fraction_ids` 至少包含 `SUPERNATANT_T4H`、`WASH_01`、`WASH_02`、`WASH_03`、`PRECIPITATE_T4H`、`FILTER_RINSE`、`VESSEL_RINSE`、`BOUND_SOLID_DIRECT_EXTRACT`。对应 `fraction_class` 为 `supernatant`、逐个 `wash`、`precipitate`、`filter_rinse`、`vessel_rinse`、`bound_solid`。t0 input 仅在 `feed_measurements[]`。

| `measurements[]` 字段族 | 具体字段与检查 |
|---|---|
| 行身份 | `sample_id`, `batch_id`, `fraction_id`, `fraction_class`, `analyte`, `analyte_role`, `analyte_kind` |
| 进样来源 | `technical_replicate_id`, `instrument_run_id`, `injection_id`, `source_record_id`；SHA 连接真实仪器文件 |
| 定量结果 | `quantitation_basis` 是 `concentration` 或 `peak_area`；相应值、单位、SD、稀释倍数；浓度、峰面积与体积均保留原始分相记录 |
| 总量换算 | `fraction_volume_ml`, 单位/SD、`upa_equivalent_factor`；未知因子不能默认为 1，须由方法确认 |
| 低端结果 | schema 1.1 要求每行 `lod_value/lod_unit/loq_value/loq_unit`；`below_lod`、`below_loq`、`zero_reported` 是不同的区间状态，不能改写为 0 |
| 复合记录键 | `sample_id + fraction_id + analyte + technical_replicate_id` 必须唯一；同一物理样本的技术复测另有 injection ID |

UPA 父体和已确认降解物分开编码；每个样本恰有一个 parent analyte。分相类别必须覆盖固体、上清、洗液、沉淀、滤膜冲洗、器皿冲洗。重复洗液由不同 `fraction_id` 区分，全部进入回收总量。负空白校正、跨批、未测级分和原始文件缺失都会阻断。

## 校准、QC、连续取样与浸出

- `calibration[]` 逐条保存 curve、analyte、浓度/单位、峰面积、标准重复 ID、run ID 和原件 record ID；真实曲线及残差范围以冻结方法为准。
- `qc_records[]` 记录 `qc_id`, sample/analyte, status, observed value/unit, pre-frozen lower/upper limit, `criterion_frozen_utc`, `criterion_reference` 与 QC 原件 `source_record_id`。冻结时间须早于 `sample_collection_started_utc`；FAIL、超限或未通过都停止。
- `serial_sampling[]` 保存真实的取样前容器体积、采样量、补液量、UPA 浓度/状态、时间点/series/batch 与 chromatogram record；算法检查容器体积平衡，报告取样带出的量和补液贡献。补液不能超过取样体积；容差由预注册方法冻结。
- `elemental_leaching[]` 仅放 ICP/连接体等非药物分析物及单位、sample/batch 和原始 ICP 文件 record ID。`analyte=UPA` 被明确拒绝，金属/配体不得加进 UPA 质量平衡。

## 输出口径、模板状态和隔离

- Bundle 1.1 的 parent UPA mass balance 分母是 measured t0 feed UPA-equivalent；回收分子只加处理后液/固各真实级分。EE/DL 的直接固体提取口径见 `08_实验研究设计/V8_第一批UPA实验预注册与否证矩阵.md`。
- 质量平衡 core 输出的 scope 是用户声明流集合；它不能自行证明没有遗漏未声明的物理流。实验负责人须按 SOP 核对回收流完整性。
- `v8_experiment_bundle.template.json` 的 `data_class` 为 `REAL_EXPERIMENTAL_DATA` 但 method status 为 `IN_DEVELOPMENT`、数组为空；这是刻意的待填模板，实际直接运行须安全拒绝。真实 Bundle 只接受 1.1、`LAB_VALIDATED` 方法及哈希验证记录。
- v1.0 只为历史/合成兼容，不可作为 1.1 真实研究输入。自动合成标记 `SYNTHETIC_TEST_ONLY` 的 fixture 只用于单测，拒绝伪装成真实数据。
- 导入命令：`python .\07_科研代码\scripts\ingest_experiment_bundle.py --bundle <bundle.json> --outdir <new_analysis_run>`；输出目录必须是新目录。没有真实 bundle 时不运行，不生成任何实验结果。

V8 新增回归：规范样本 ID/复合测量键、直接 feed 测量进入分母、t0 低于 LOQ/不足重复拒绝、真实方法须已验证且链接 hash、结构事件门新字节与重复字节行为。完整执行结果见 `07_科研代码/logs/V8_full_tests_2026-10-24.log`。所有通过仅表示数据接口测试通过，不代表湿实验或方法验证完成。
