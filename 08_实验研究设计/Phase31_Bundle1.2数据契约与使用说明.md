# Bundle 1.2 数据契约与使用说明

- 阶段：Phase 31（2026-12-12）
- 适用：UPA 载药 Stage 1 及后续真实实验数据的受控导入
- 实现：`07_科研代码/src/mof_ibd/experiment_bundle.py`
- 入口：`07_科研代码/scripts/ingest_experiment_bundle.py`
- 状态：**软件契约已实现并仅经合成测试验证；未被任何真实数据验证**

## 1. 设计目标

Bundle 1.2 在 1.1 的基础上补齐三件事：

1. **独立实验单位**：`independent_unit_id`，统计 n 的唯一来源；
2. **干基载体质量**：结构化 `carrier_mass`，DL 分母可复算；
3. **提取回收校正**：结构化 `recovery_corrections`，原始值永久保留。

1.0/1.1 仍可读；其统计与干基声明被明确降级，不自动补齐。

## 2. 顶层字段

| 字段 | 必填 | 说明 |
|---|---|---|
| `schema_version` | 是 | `"1.2"` |
| `data_class` | 是 | `REAL_EXPERIMENTAL_DATA` 或 `SYNTHETIC_TEST_ONLY` |
| `bundle_id` / `study_id` | 是 | 研究标识 |
| `sample_collection_started_utc` | 是 | ISO-8601 带时区；QC 冻结时间必须早于它 |
| `upa_coa` | 是 | 见 §3 |
| `method` | 是 | `method_id`、`method_version`、`method_status`；1.2 另需 `feed_aggregation=ARITHMETIC_MEAN_OF_TECHNICAL_INJECTIONS`（预冻结）；真实数据须 `LAB_VALIDATED` 且 `validation_record_id` 指向已哈希原始记录 |
| `raw_artifacts` | 是 | 每个原始文件的 `record_id`、相对路径/URL、SHA-256 |
| `samples` | 是 | 见 §4 |
| `measurements` | 是 | 见 §5 |
| `calibration` | 视定量方式 | 峰面积定量时必需 |
| `feed_measurements` | 是（1.2） | t0 feed 母体 UPA，≥2 技术进样 |
| `qc_records` | 是 | 每样本 UPA 方法 QC；标准须在采样前冻结 |
| `recovery_corrections` | 可选 | 见 §6；有回收校正时必需 |
| `serial_sampling` / `elemental_leaching` / `analysis_events` | 可选 | 沿用 1.1 规则 |

## 3. `upa_coa`（1.2 新增字段）

```json
{
  "coa_id": "…",
  "upa_lot": "…",
  "drug_form": "free_base | hemihydrate",
  "assay_fraction": 0.995,
  "assay_basis": "drug_form | free_base_equivalent",
  "free_base_equivalent_fraction": 0.995,
  "coa_record_id": "coa_file"
}
```

规则：

- `free_base_equivalent_fraction` 必填，`(0,1]`；
- 当 `assay_basis=free_base_equivalent` 时须等于 `assay_fraction`；
- 当 `assay_basis=drug_form` 且 `drug_form=hemihydrate` 时须等于 `assay_fraction × 380.38/389.38`；
- 当 `drug_form=free_base` 时须等于 `assay_fraction`；
- 不一致直接拒绝。**不得手写 CoA 数值；必须来自真实 CoA 原始文件。**

## 4. `samples`（1.2）

```json
{
  "sample_id": "MOFIBD__<study>__<material>__<lot>__<material_batch>__<batch>__<unit>__<group>__<timepoint>",
  "batch_id": "…",
  "material": "…",
  "material_batch_id": "…",
  "process_replicate": "…",
  "independent_unit_id": "…",
  "group_id": "…",
  "timepoint_id": "…",
  "initial_mass_mg": 10.0,
  "initial_mass_unit": "mg",
  "drug_form": "free_base",
  "assay_fraction": 0.995,
  "assay_basis": "free_base_equivalent",
  "carrier_mass": { … },
  "curve_id": "…",
  "expected_fraction_ids": "bound_solid;supernatant;wash_01;precipitate;filter_rinse;vessel_rinse",
  "expected_fraction_classes": ["bound_solid", "supernatant", "wash", "precipitate", "filter_rinse", "vessel_rinse"],
  "expected_analytes": "UPA",
  "coa_id": "…",
  "source_record_id": "…"
}
```

### 4.1 身份与独立单位

- `sample_id` 必须等于 `build_sample_id_v12(study, material, upa_lot, material_batch_id, batch_id, independent_unit_id, group_id, timepoint_id)` 的规范值；
- 同一 `independent_unit_id` 只能属于一个 `(material, material_batch_id, batch_id, group_id, process_replicate)`；
- 同一 `(independent_unit_id, timepoint_id)` 只能有一个 sample；
- 同一独立单位可有多个时间点（如 T0/T24），每个时间点单独统计；
- 技术进样写在 `measurements.technical_replicate_id`，不得新建 sample 或 unit。

### 4.2 `carrier_mass`（1.2 必填）

```json
{
  "as_weighed_value": 10.0,
  "as_weighed_unit": "mg",
  "basis": "wet",
  "water_content_fraction": 0.10,
  "water_content_method": "KARL_FISCHER",
  "water_content_record_id": "kf_raw",
  "dry_mass_mg": 9.0,
  "weighing_record_id": "balance_raw",
  "conversion_record_id": "mass_conversion",
  "conversion_equation": "dry_mass_mg = as_weighed_mg * (1 - water_content_fraction)"
}
```

校验：

- 所有字段必填；
- `basis` 为 `wet` 或 `dry`（描述称量基准；两者都按含水率换算干基）；
- `water_content_fraction ∈ [0,1)`；
- `dry_mass_mg` 必须等于 `as_weighed_mg × (1 - water_content_fraction)`（相对/绝对容差 1e-9）；
- `water_content_record_id`、`weighing_record_id`、`conversion_record_id` 必须指向已哈希原始记录；
- 换算后核心只看到 `carrier_mass_mg=干基` 与 `carrier_mass_basis=dry`。

**没有结构化干基证据时，核心不会输出 DL 数值。**

## 5. `measurements`

沿用 1.1 的必填字段，并新增可选：

| 字段 | 说明 |
|---|---|
| `raw_measured_value` | 校正前原始测量值（由导入器写入，永久保留） |
| `recovery_correction_id` | 已应用的回收校正 ID |
| `recovery_correction` | 行级校正对象（见 §6） |
| `blank_correction` | 空白扣除对象（沿用 1.1） |

`measurement_status` 仍只允许 `measured`、`below_lod`、`below_loq`、`zero_reported`；缺失/未测不得填 0。

## 6. `recovery_corrections`

```json
{
  "correction_id": "REC_001",
  "correction_type": "EXTRACTION_RECOVERY",
  "factor_definition": "corrected_amount = raw_amount / recovery_fraction",
  "recovery_fraction": 0.85,
  "analyte": "UPA",
  "material": "GAMMA_CD_K_MOF",
  "material_batch_id": "…",
  "fraction_class": "bound_solid",
  "matrix": "…",
  "method_id": "…",
  "method_version": "…",
  "validation_status": "VALIDATED",
  "validation_record_id": "recovery_raw",
  "approval_record_id": "recovery_approval",
  "approved_utc": "2026-12-01T09:00:00Z"
}
```

行级：

```json
"recovery_correction": {
  "correction_id": "REC_001",
  "raw_value": 1.5,
  "corrected_value": 1.7647058823529411,
  "target_field": "concentration_value",
  "input_already_corrected": false
}
```

规则：

- 只有 `VALIDATED` 且验证/批准记录均以 SHA-256 链接的校正可应用；
- `corrected_value = raw_value / recovery_fraction`，且必须等于送入核心的值；
- 原始值写入 `raw_measured_value`，登记表 `original_value_retained=True`；
- 跨材料、跨分相、跨方法版本、重复校正、数学不一致全部拒绝；
- 与 `blank_correction` 同时存在时，`raw_value` 必须等于空白校正后响应（空白先、回收后）。

## 7. 使用方式

```powershell
# 真实数据（CLI 默认拒绝 SYNTHETIC_TEST_ONLY）
py -3.12 07_科研代码/scripts/ingest_experiment_bundle.py `
  --bundle path/to/bundle.json --outdir path/to/new_output_dir
```

输出目录必须不存在；工具拒绝覆盖。主要输出：

| 文件 | 内容 |
|---|---|
| `ingestion_report.json` | 契约版本、统计单位、干基状态、回收校正计数、方法状态 |
| `quality_balance/quality_balance_sample_results.csv` | 每样本 MB/EE/DL 与干基标记 |
| `quality_balance/quality_balance_batch_statistics.csv` | 按材料批次/区组/组/时间点分层统计 |
| `quality_balance/quality_balance_between_batch_statistics.csv` | 批间分层统计 |
| `quality_balance/quality_balance_measurement_details.csv` | 含 `raw_measured_value`、`recovery_correction_id` |
| `recovery_correction_register.csv` | 校正审计表 |
| `feed_assay_register.csv` | t0 feed 技术进样记录 |
| `raw_artifact_register.csv` | 原始文件 SHA 与本地副本 |
| `sha256_index.csv` | 输出目录哈希 |

## 8. 兼容性

| 版本 | 行为 |
|---|---|
| 1.0 | 可读；统计 `NOT_COMPUTABLE_MISSING_DESIGN_FIELDS`；DL `UNVERIFIED_CARRIER_MASS_BASIS`；真实数据拒绝 |
| 1.1 | 可读；统计 `NOT_COMPUTABLE_MISSING_DESIGN_FIELDS:independent_unit_id`；DL 未验证；真实数据允许但报告 `V1_1_PARTIAL_NO_UNIT_OR_DRY_BASIS` |
| 1.2 | 完整契约；统计按独立单位；DL 需干基；回收校正可选 |

**不得把 1.1 数据“升级”为 1.2 后继续使用原有 n**：升级时必须补充真实 `independent_unit_id` 与干基/含水原始记录，否则仍按缺失处理。

## 9. 明确不能证明的事项

1. 不能证明材料批次身份或 PXRD/BET/元素/配体表征；
2. 不能证明分析方法已验证（报告固定 `NOT_VALIDATED_BY_THIS_PIPELINE`）；
3. 不能证明孔内包合、缓释、结肠靶向、体内 PK、安全或疗效；
4. 不能证明独立单位的真实性（只能保证声明一致、冲突/重复失败关闭）；
5. 不能把合成夹具结果当真实实验数据。

## 10. 最小真实数据前置

在导入任何真实 Bundle 1.2 之前，必须已有：

- 真实 UPA CoA（批号、形态、assay basis、游离碱当量）；
- 三种材料真实批次及放行表征；
- 已验证分析方法与原始文件 SHA；
- t0 feed 实测母体 UPA；
- 每个分相的原始仪器文件与 SHA；
- 方法负责人、材料负责人与湿实验授权。

缺任一项，Bundle 导入即使软件通过，也不能进入 Stage 1。
