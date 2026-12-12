# Phase 31 数据契约与统计单位审计

- 阶段：Phase 31（2026-12-12）
- 审计对象：`quality_balance.py`、`experiment_bundle.py`、`upa_quality_balance.py`、模板、测试
- 审计基线：Phase 30 发布提交 `d42c2ff`
- 性质：软件与数据契约审计 + 已实施的修复；**不含任何真实实验数据**
- 所有测试夹具标记 `SYNTHETIC_TEST_ONLY`

## 1. 修复前缺陷（Phase 30 记录 + Phase 31 新发现）

| 编号 | 严重度 | 修复前行为 | 真实风险 |
|---|---|---|---|
| F30-SW-01 | 高 | CSV CLI 不支持 t0 feed 分母，只有 Bundle 路径支持 | 真实 Stage 1 若误用 CSV，会把“称量 × CoA”当分母，违反 V8 预注册 |
| F30-SW-02 | 高 | `carrier_mass_mg` 无干基/湿基字段，程序直接作 DL 分母 | 湿基质量可冒充干基，DL 系统性偏低且状态仍显示 `DIRECT_SOLID_EXTRACT` |
| F30-SW-03 | 高 | `process_replicate` 只作标签；`sample_id` 唯一不等于独立单位唯一 | 拆分 `sample_id` 可虚增 n；技术重复可能被当独立样本 |
| F30-SW-04 | 中 | 回收校正只有 `quality_note` | 无法机器审计是否校正、校正因子、适用材料/分相、原始记录 |
| F31-SW-05 | 高 | Bundle → 临时 CSV 使用 `TEMPLATE_HEADERS["samples"]`，其中不含 `group_id`/`timepoint_id`/`material_batch_id` | **分组信息在进入核心时丢失**；不同实验组或时间点被合并统计 |
| F31-SW-06 | 中 | CSV CLI 输出只写算术结果，不区分“核心通过”和“真实数据放行” | 合成/旧 CSV 结果可能被误当 Stage 1 放行证据 |

## 2. 已实施修复

### 2.1 分组字段不再丢失（F31-SW-05）

- `TEMPLATE_HEADERS["samples"]` 新增：`material_batch_id`、`group_id`、`timepoint_id`、`independent_unit_id`、`carrier_mass_basis`。
- Bundle 写临时 CSV 时沿同一表头，因此分组与独立单位字段完整进入核心。
- 这些字段**不是** `REQUIRED_TEMPLATE_HEADERS` 的必填列：旧 CSV 仍可读，但聚合统计会被明确禁用（见 2.3），而不是自动补齐。

### 2.2 统计键改为五元组

`_statistics_rows()` 的分组键由 `(material, batch_id)` 改为：

```
(material, material_batch_id, batch_id, group_id, timepoint_id)
```

因此：

- `FREE-UPA`、`BLANK`、`PHYSICAL-MIX`、`LOAD-GCDK`、`LOAD-MOF808`、`LOAD-SBA15` 不会合并；
- 同一实验组的不同时间点不会合并；
- 同一材料的两个 `material_batch_id` 不会合并；
- 批间统计按 `(material, material_batch_id, group_id, timepoint_id, metric)` 分层。

输出列：

| 列 | 含义 |
|---|---|
| `material` / `material_batch_id` / `batch_id` | 材料与工艺区组 |
| `group_id` / `timepoint_id` | 实验组与时间点 |
| `metric` | MB / EE / DL |
| `independent_unit_n` | 独立制备单位数（统计 n） |
| `sample_n` | 物理样品行数（仅审计，不作 n） |
| `mean` / `sd_between_independent_units` / `cv_percent` | 按独立单位均值计算 |
| `status` | `CALCULATED` / `DESCRIPTIVE_SINGLE_INDEPENDENT_UNIT` / `NOT_COMPUTABLE_*` |

### 2.3 独立实验单位（F30-SW-03）

数据层级与字段：

| 层级 | 字段 | 说明 |
|---|---|---|
| 材料批次 | `material_batch_id` | 供应商/制备批次 |
| 工艺批次或实验区组 | `batch_id` | 一次工艺运行或统计区组 |
| 独立制备单位 | `independent_unit_id` | 统计 n 的唯一来源 |
| 物理样品 | `sample_id` | 具体取样容器/样品 |
| 实验分相 | `fraction_id` | 上清、洗液、固相等 |
| 技术重复 | `technical_replicate_id` | 同一分相的进样重复，先独立记录后聚合 |

强制规则（`validate_independent_units()`）：

1. 五个设计字段任一缺失 → 不报错，但所有均值/CV 状态为 `NOT_COMPUTABLE_MISSING_DESIGN_FIELDS:<字段>`，数值留空。
2. 同一 `independent_unit_id` 映射到不同材料/批次/实验组/工艺标签 → **抛错**。
3. 同一 `(independent_unit_id, timepoint_id)` 出现多条 sample → **抛错**（拆 `sample_id` 不能增加 n）。
4. 同一独立单位的不同时间点允许共享 `independent_unit_id`；每个时间点单独统计，n 各为 1。
5. 技术重复在 `sample × fraction × analyte` 内先平均；`technical_replicate_n` 只作审计，不进入统计 n。

### 2.4 DL 干基契约（F30-SW-02）

CSV 核心新增 `carrier_mass_basis`：

- `dry`：允许计算 DL；
- `wet`：**不计算**，`dl_status=UNVERIFIED_CARRIER_MASS_BASIS`；
- 空白或未知值：同样不计算；
- `carrier_mass_mg` 缺失：`UNMEASURED_CARRIER_MASS_MISSING`。

输出新增 `dl_denominator_basis`：

- `DRY_CARRIER_MASS`（仅在 `dl_status=DIRECT_SOLID_EXTRACT` 时）；
- `NOT_ESTABLISHED_DRY_BASIS`（湿基/未声明）；
- `NOT_APPLICABLE`（无固相提取或载体缺失）。

Bundle 1.2 进一步要求结构化 `carrier_mass` 对象（见 §3），核心只接收已换算的干基 `carrier_mass_mg` 与 `carrier_mass_basis=dry`。

### 2.5 结构化提取回收校正（F30-SW-04）

Bundle 1.2 新增顶层 `recovery_corrections` 与行级 `recovery_correction`：

- 注册表字段：`correction_id`、`correction_type=EXTRACTION_RECOVERY`、`factor_definition`、`recovery_fraction`、`analyte`、`material`、`material_batch_id`（可选）、`fraction_class`（可选）、`matrix`、`method_id`、`method_version`、`validation_status`、`validation_record_id`、`approval_record_id`、`approved_utc`。
- 行级字段：`correction_id`、`raw_value`、`corrected_value`、`target_field`、`input_already_corrected`。
- 校验：`corrected = raw / recovery_fraction`；`corrected` 必须等于送入核心的值；原始值写入 `raw_measured_value` 并保留在 `recovery_correction_register.csv`；`original_value_retained=True`。
- 失败关闭：`NOT_VALIDATED`、缺验证/批准原始文件、跨材料或跨分相、重复校正、数学不一致、空白扣除与回收校正顺序不一致，全部拒绝。
- 空白扣除与提取回收校正**分属不同字段、不同登记表**；两者同时存在时强制 `raw_value` 等于空白校正后响应。

### 2.6 t0 feed 与 CSV 边界（F30-SW-01 / F31-SW-06）

- CSV CLI **不暴露** `input_amount_overrides`，不伪造 t0 feed。
- `upa_quality_balance.py analyze` 新增 `--data-class`：
  - `SYNTHETIC_TEST_ONLY`：允许；
  - `LEGACY_CSV_ANALYSIS`（默认）：允许，输出明确标记旧数据再分析；
  - `REAL_EXPERIMENT_DATA`：**直接拒绝**，退出码 2，提示改用 Bundle 1.2。
- 每次 CSV 分析写 `quality_balance_run_scope.json`，固定：
  - `calculation_core_status=PASS_ARITHMETIC_ONLY`
  - `real_experiment_data_release=NOT_RELEASED`
  - `stage1_release=STAGE1_NOT_RELEASED`
- Bundle 1.2 强制 `method.feed_aggregation=ARITHMETIC_MEAN_OF_TECHNICAL_INJECTIONS`（预冻结），否则拒绝导入。
- Bundle 报告新增 `feed_aggregation`：技术进样先独立记录、再取算术均值作 t0 分母；`TECHNICAL_N_IS_NOT_INDEPENDENT_N`。

## 3. Bundle 版本策略

| 版本 | 接受性 | 统计 | DL 干基 | 回收校正 | 真实数据 |
|---|---|---|---|---|---|
| 1.0 | 继续可读 | `NOT_COMPUTABLE_MISSING_DESIGN_FIELDS` | `UNVERIFIED_CARRIER_MASS_BASIS` | 不支持（`recovery_corrections` 被拒） | 拒绝（真实数据要求 ≥1.1） |
| 1.1 | 继续可读 | `NOT_COMPUTABLE_MISSING_DESIGN_FIELDS:independent_unit_id` | `UNVERIFIED_CARRIER_MASS_BASIS` | 不支持 | 允许但报告 `V1_1_PARTIAL_NO_UNIT_OR_DRY_BASIS` |
| 1.2 | 新契约 | `INDEPENDENT_PREPARATION_UNIT` | 结构化干基并复算 | 结构化、仅 VALIDATED | 允许；报告 `V1_2_FULL` |

**1.0/1.1 的含义未被静默改变**：它们仍是原来的 sample_id 规则与称量/feed 规则；新增的只是“无法证明的统计与干基声明不再输出数值”。

## 4. 模板变更

| 模板 | 变更 |
|---|---|
| `08_实验研究设计/UPA质量平衡_样本模板.csv` | 追加 5 列（材料批次/组/时间点/独立单位/干基标记） |
| `08_实验研究设计/UPA质量平衡_测量模板.csv` | 追加 `raw_measured_value`、`recovery_correction_id` |
| `08_实验研究设计/UPA质量平衡_标准曲线模板.csv` | 未变 |

旧模板哈希与迁移记录见 `00_项目管理/Phase31_修改文件SHA256.csv`。

## 5. 回归测试映射

| 要求 | 测试 |
|---|---|
| 不同 group 不合并 | `test_groups_sharing_material_and_batch_are_never_pooled` |
| 不同 timepoint 不合并 | `test_timepoints_are_statistically_isolated` |
| 同一单位不同时间点不虚增 n | `test_same_unit_two_timepoints_does_not_inflate_n` |
| 技术重复不增加 n | `test_technical_replicates_do_not_increase_independent_n` |
| 不同材料批次不合并 | `test_different_material_batches_are_not_merged` |
| 重复/冲突单位失败关闭 | `test_duplicate_unit_and_timepoint_fails_closed`、`test_conflicting_unit_identity_fails_closed` |
| 旧版统计禁用 | `test_missing_design_fields_disable_statistics_instead_of_pooling`、`test_v1_1_remains_readable_but_independent_n_is_not_claimed` |
| 湿基/缺干基拒绝 DL | `test_missing_carrier_basis_blocks_dl`、`test_wet_basis_mass_cannot_be_used_as_dry_denominator` |
| 干基 DL 正确 | `test_declared_dry_basis_produces_dl`、`test_v1_2_bundle_is_accepted_with_full_contract` |
| 回收校正证据链 | `test_validated_recovery_correction_is_applied_and_raw_value_retained` 等 7 项 |
| 重复校正拒绝 | `test_double_recovery_correction_is_refused` |
| CoA/干基/独立单位契约 | `SyntheticBundleContractTests` |
| 合成数据不能进真实通道 | `test_synthetic_bundle_cannot_be_relabelled_as_real_even_with_test_flag` |
| CSV 真实数据拒绝 | `test_csv_cli_refuses_real_experiment_data` |

## 6. 残留风险与未做事项

1. **Bundle 1.2 未被任何真实数据验证**：所有测试均为合成夹具；不得据此声称契约在真实实验室数据上可用。
2. **`recovery_fraction` 上限 1.5 是软件保护，不是方法学接受标准**；真实校正因子须由方法负责人提供并验证。
3. **独立单位仍依赖人工声明**：软件能拒绝冲突与重复，但不能证明两次制备真的独立；需要受控记录表与负责人核对。
4. **未改为随机效应模型**：统计输出是分层描述统计（独立单位均值、SD、CV），不是混合效应推断；样本量框架使用两水平方差模型并在文档中声明假设。
5. **CSV CLI 仍可计算旧数据**：输出 `LEGACY_CSV_ANALYSIS` 与 `NOT_RELEASED`，但无法阻止有人离线误用结果；组织措施仍是 Stage 1 强制 Bundle 1.2。
6. **未新增真实方法验证、材料批次或湿实验数据**。

## 7. 审计结论

- group/timepoint/material_batch 丢失问题已修复并在结果文件中输出。
- 独立单位已成为统计 n 的唯一来源；技术重复不再能增加 n。
- DL 只有在可复算的干基载体质量下才输出数值。
- 回收校正具备结构化证据链，原始值永久保留，重复/未验证/跨材料校正全部失败关闭。
- 旧 Bundle 1.0/1.1 仍可读，但其统计与干基声明被明确降级，不自动补齐。
- 这些是**软件契约**结论，不是实验放行结论。
