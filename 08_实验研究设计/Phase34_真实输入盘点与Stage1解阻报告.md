# Phase 34｜真实输入盘点与 Stage 1 解阻报告

- 阶段：Phase 34（2026-12-13）
- 阶段代号：`REAL_INPUT_EVIDENCE_INTAKE_AND_STAGE1_RELEASE_READINESS`
- 性质：**证据盘点与数据契约审计，不是实验记录、不是方法验证、不是湿实验授权**
- 盘点范围：整个工作区（含未跟踪文件），排除 `.git`、`.tmp`、`node_modules`、`third_party`、随项目附带的 Python/Cygwin 运行时
- 结论先行：
  - 真实实验数据：**0 条**；真实材料批次：**0 个已放行**；真实方法验证记录：**0 份**；负责人签字：**0 项**
  - 真实来源原件：**4 个结构文件**（3 个 CCDC CIF + 1 个 RSC 补充材料 ZIP），仅支持结构来源，不构成材料批次放行
  - A1–A8：**0/8 满足**；Stage 1：`STAGE1_NOT_RELEASED`
  - 软件层 A6：Bundle 1.2 契约存在且可用合成夹具验证，但**无真实 Bundle 导入**，仍 `PARTIAL`
  - 发现并复现 1 个失败关闭缺陷（已最小修复）与 1 个契约枚举缺口（未改代码，待设计负责人决定）

## 1. 盘点方法

1. 以文件内容与来源为准，不以文件名、时间戳或目录名判断真实性。
2. 全工作区按可能承载原始记录的后缀枚举：`.xlsx/.xls/.csv/.json/.ndjson/.txt/.pdf/.zip/.png/...`，并单独检索仪器原生格式（`.raw/.wiff/.cdf/.spc/.xy`）。
3. 对文本类记录检索 CoA、批号、供应商、纯度、PXRD、BET、ICP、含水率、残溶、回收率、滤膜/器皿吸附等标记。
4. 对 4 个 XLSX 解包检查工作表、数据行、数值单元格，判断“空白模板”还是“已填记录”。
5. 对每个候选真实文件计算 SHA-256，并核对是否已被 Git 跟踪、是否有历史台账。
6. 历史 CIF、理论结构、文献参数、合成夹具一律不计入本项目真实输入。

原始扫描输出：`.tmp/runs/2026-12-13/phase34/real_input_scan.json`、`real_input_scan.txt`。

### 1.1 工作区记录类候选文件

| 后缀 | 数量 | 实际内容 |
|---|---:|---|
| `.txt` | 1125 | 绝大多数为 Zeo++/CP2K/LAMMPS 运行日志与计算中间输出 |
| `.json` | 455 | 计算登记、校验结果、工作簿检查、合成夹具 |
| `.csv` | 325 | 计算汇总、文献数据库、材料/结构登记、合成测试、**空白模板** |
| `.pdf` | 53 | 全部位于 `01_科研文献/`，为文献或 SI |
| `.ndjson` | 47 | 工作簿单元格检查输出 |
| `.png` | 6 | 文献页面快照、结构示意图 |
| `.xlsx` | 4 | 3 个 `08_实验研究设计/` 空白/计划模板 + 1 个 `01_科研文献/` 文献数据库 |
| `.zip` | 1 | `04_MOF_MCOF/结构文件/用户补充原始结构/d1ma00330e2_suppl.zip`（RSC SI） |
| 仪器原生格式 | 0 | 无 `.raw/.wiff/.cdf/.spc/.xy/.asc/.dpt` |

**关键判定：** 全项目没有任何本项目产生的色谱、质谱、天平、KF/TGA、PXRD、N₂ 吸附或 ICP 原始仪器文件。

### 1.2 四个 XLSX 的实际状态

| 文件 | 工作表 | 数据行 | 判定 |
|---|---|---:|---|
| `08_实验研究设计/UPA质量平衡空白工作簿.xlsx` | 样本清单/分相汇总/样本结果/原始进样/标准曲线 | 仅表头与空白行，数值单元格 0 | **空白模板** |
| `08_实验研究设计/胃肠释放与浸出矩阵.xlsx` | 释放矩阵/浸出矩阵/条件冻结 | 仅表头与说明，数值单元格 0 | **计划模板** |
| `08_实验研究设计/UPA_MOF载药优化实验设计.xlsx` | DOE矩阵/因子与响应定义/分析控制 | 仅设计因子水平，无数值结果 | **设计矩阵** |
| `01_科研文献/综合文献数据库.xlsx` | 文献/理化/材料/载药/水凝胶/疾病/创新性/原始证据 | 文献条目 | **文献数据库** |

### 1.3 真实来源原件（非实验数据）

| 文件 | 字节 | SHA-256 | 性质 |
|---|---:|---|---|
| `04_MOF_MCOF/结构文件/用户补充原始结构/1967053.cif` | 331793 | `20e75d5b9c2d211bf0414826fc184b516960211ac7e25fa5093953dbef8c7d50` | CCDC 晶体原件（γ-CD-K 候选相） |
| `.../1967054.cif` | 966223 | `06696c25ef35e2f1e0caa6bdc8c161bb480eead64dfbec7ecd3641e6761a26ba` | CCDC 晶体原件 |
| `.../1967055.cif` | 1522814 | `a84360dad4ee916a9ca931eba104c0e96b91c5fb2d649fced487d8d91f767c02` | CCDC 晶体原件 |
| `.../d1ma00330e2_suppl.zip` | 149383 | `2b296dafcb71e58627b7f98b16c43bc1d820587053071b5783f3145dddfe1053` | RSC 补充材料原件（含模型 CIF） |

这 4 个文件是**结构来源证据**，可支持结构身份/相态审计，但不能替代实际材料批次的 PXRD、BET、含水率、残溶、元素分析与批次放行记录。

## 2. A1–A8 逐项证据核验

> 状态定义：`PENDING_USER_INPUT`、`PENDING_METHOD_VALIDATION`、`DESIGN_ONLY`、`PENDING_MATERIAL_BATCH`、`PARTIAL`、`PENDING_DESIGN_APPROVAL`。只有同时具备原始记录、来源、SHA-256、预先冻结的接受标准和正式批准，才可能升级。

### A1｜UPA API 身份与 CoA

| 检查项 | 结果 |
|---|---|
| 原始 CoA | **无**。全工作区无 CoA 扫描件、PDF、供应商证书或检验报告 |
| 供应商/批号 | **无**（仅合成夹具与模板中有占位字符串 `SYNTHETIC_TEST_ONLY_LOT`） |
| 化学形态/盐型 | 仅有文献与标签讨论（游离碱 380.38、半水合物 389.38），**不是本项目批次的形态证据** |
| 含量及测定基准 | 无 |
| 游离碱当量 | 无实测；Bundle 1.2 字段存在但无输入 |
| 储存条件/有效期 | 无 |
| 证据 SHA-256 | 无 |
| 负责人/批准 | 无 |

**状态：`PENDING_USER_INPUT`。** 不得用文献、DailyMed 标签或市售片剂说明替代 API CoA。

### A2｜分析方法 M01–M09

| 检查项 | 结果 |
|---|---|
| 方法开发记录 | 仅 `08_实验研究设计/分析方法开发与验证包.md`（2026-10-23，计划与记录工具） |
| 色谱条件 | 只有文献起点（C18、乙腈/0.1% 甲酸、290 nm），14 项要素未在项目内定义 |
| 标准品与校准曲线 | 无原始标准品 CoA、无校准序列、无曲线数据 |
| 专属性/线性/准确度/精密度 | 无 |
| LOD/LOQ | 无项目实测值 |
| 基质效应 | 无 |
| 稳定性 | 仅设计，无数据 |
| 接受标准 | 10 个专属性矩阵与 11 项验证矩阵已设计，标准全部 `PENDING_METHOD_OWNER_APPROVAL` |
| 方法负责人签字 | 无 |

文献依据：`01_科研文献/UPA文献索引/pdf/Kashid和Kaldate - 2025 - ...RP-HPLC...pdf`，SHA-256 `4fcd90f048b310d2c397928f57152a6a03715ced40a0244006fc556e42f2fd5e`。该文献**仅作方法开发起点**，不是本项目验证结果。

**状态：`METHOD_DEVELOPMENT_PENDING`（放行矩阵口径 `PENDING_METHOD_VALIDATION`）。** 不得把文献 R²/LOD/LOQ/回收率写成本项目方法性能。

### A3｜共同溶剂与 UPA 母体稳定性

| 检查项 | 结果 |
|---|---|
| 三材料共同溶剂相容性 | 无实验数据 |
| UPA 溶解度 | 无本项目实测 |
| 母体稳定性（温度/时间/pH） | 无 |
| 析出 | 无 |
| 滤膜/器皿吸附 | 无（仅有设计分类） |
| 材料空白干扰 | 无 |
| 证据 SHA-256 | 无 |

`08_实验研究设计/Phase30_UPA分析方法验证与材料批次准备报告.md` 中的共同溶剂门是**七类损失的判别设计**，不是实测。**状态：`DESIGN_ONLY`。**

### A4｜三种材料真实批次

| 材料 | 实际批次 | PXRD | BET/孔径 | 含水率 | 残溶 | ICP/元素 | 配体/组成 | 批次放行 |
|---|---|---|---|---|---|---|---|---|
| γ-CD-K MOF | **无** | 无 | 无 | 无 | 无 | 无 | 无 | 无 |
| MOF-808 | **无** | 无 | 无 | 无 | 无 | 无 | 无 | 无 |
| SBA-15 | **无** | 无 | 无 | 无 | 无 | 无 | 无 | 无 |

已核验：
- `04_MOF_MCOF/结构文件/` 登记的是文献/数据库晶体结构与计算模型（如 COD-4121463），不是采购/合成批次。
- 4 个用户补充原件是 CCDC/RSC 结构来源，未绑定任何材料批号。
- `04_MOF_MCOF/candidate_materials.csv` 明确为 `Literature nominal`。
- 无 `material_batch_id` 与真实表征记录的对应关系。

术语边界：`batch_id` 是工艺区组；`material_batch_id` 是材料独立批次。二者不得混用；3 个工艺区组不等于 3 个材料批次。

**状态：`PENDING_MATERIAL_BATCH`。**

### A5｜全过程回收验证

| 检查项 | 结果 |
|---|---|
| 滤膜回收 | 无实测；`08_实验研究设计/UPA质量平衡_回收模板.csv` 为空白模板 |
| 器皿回收 | 无实测 |
| 固相提取回收 | 无实测 |
| 全流程质量平衡 | 仅合成夹具运行验证 |
| 回收校正验证 | 软件结构化注册表已实现；无真实 `VALIDATED` 记录 |
| 校正方法版本 | 无 |
| 方法批准记录 | 无 |

**状态：`PENDING_METHOD_VALIDATION`。** 文献回收率不得用于补齐；未 `VALIDATED` 的校正不得应用。

### A6｜Bundle 1.2 真实数据契约

| 检查项 | 结果 |
|---|---|
| 真实 Bundle 文件 | **0 个**。仅 2 个旧模板（v7/v8，空数组）、1 个 1.2 空白字段模板、1 个合成夹具 |
| 真实 `REAL_EXPERIMENTAL_DATA` 导入 | 无 |
| 合成夹具导入 | 有（`SYNTHETIC_TEST_ONLY`），仅证明软件路径 |
| 独立单位校验 | `validate_independent_units` 已实现；无真实数据 |
| 干基复算 | 结构化 `carrier_mass` 与干基算术已实现；无真实称量/KF |
| 回收校正 | 结构化注册表已实现；无真实验证记录 |
| 原始文件 SHA 映射 | 代码强制；无真实原件 |
| 字段清单逐字段对照 | 见 §3 |

**状态：`PARTIAL`（软件层）。** 不得用合成夹具把 A6 标记为完成。

### A7｜统计设计及 SAP

| 决策 | 当前状态 |
|---|---|
| C-01（U=1 还是 U≥2） | `PENDING_DESIGN_APPROVAL` |
| C-02（三材料是否共享区组） | `PENDING_DESIGN_APPROVAL` |
| C-03（batch_id/material_batch_id 语义） | `DOCUMENTED_NOT_APPROVED` |
| D30-01（材料批次结构） | `PENDING_DESIGN_APPROVAL` |
| D30-02（载量匹配臂） | `PENDING_DESIGN_APPROVAL` |
| D30-03（洗涤/分离参数） | `PENDING_DESIGN_APPROVAL` |
| D30-04（样本量） | `PENDING_DESIGN_APPROVAL`；9 项前提 0/9 满足 |
| S-01…S-07（终点/family/误差项/Δ/α/power/并入规则） | 全部 `PENDING_DESIGN_APPROVAL` |
| 真实 `CV_unit`/`CV_interaction`/`CV_meas` | **空** |
| 真实配对差值 SD | **空** |
| 负责人批准 Δ/α/power | **无** |
| SAP 签字 | **无**（`Phase33_Stage1统计分析计划_SAP_DRAFT_PENDING_APPROVAL.md` 为草案） |

Phase 33 的推荐不是批准；精确非中心 t 认证（`POWER_TARGET_MET`）不等于精确功效证明，也不得在 `power_target_certified=False` 时冻结 n。**状态：`PENDING_DESIGN_APPROVAL`。**

### A8｜实验授权与安全

| 角色/条件 | 结果 |
|---|---|
| 项目负责人批准 | 无 |
| 方法负责人批准 | 无（`Phase30_方法验证与材料批次受控记录表.md` 全为空白栏） |
| 材料负责人批准 | 无 |
| 统计/设计负责人批准 | 无（`Phase31_D30设计决策与签核记录.md` 签字栏为 `____`，状态 `PENDING_DESIGN_APPROVAL`） |
| 湿实验授权 | 无 |
| 人员培训记录 | 无 |
| 安全/废弃物管理 | 无 |
| 伦理审批（如适用） | 无 |

**状态：`PENDING_USER_INPUT`。** 没有正式授权不得启动湿实验。

## 3. A6 字段契约逐项对照

对照对象：`08_实验研究设计/Phase33_先导数据字段清单.csv`（52 字段）↔ `07_科研代码/src/mof_ibd/experiment_bundle.py` + `quality_balance.py` + `08_实验研究设计/Bundle1.2_空白字段模板_不可直接导入.json`。

### 3.1 汇总

| 判定 | 数量 | 含义 |
|---|---:|---|
| 一致 | 33 | 字段名与语义均被 Bundle 接收 |
| 名称/位置不同 | 12 | 语义存在，但实际字段名或嵌套位置不同 |
| 推导 | 1 | 由行数/校验推导，无独立字段 |
| 缺失 | 4 | Bundle 1.2 无对应字段 |
| 规则不一致 | 2 | 字段存在但允许值与字段清单不同 |

### 3.2 逐字段

| # | 字段清单 | Bundle 1.2 实际 | 判定 | 说明 |
|---:|---|---|---|---|
| 1 | `study_id` | `study_id` | 一致 | 必填 |
| 2 | `data_class` | `data_class` | 一致 | 真实数据必须 `REAL_EXPERIMENTAL_DATA` |
| 3 | `schema_version` | `schema_version` | 一致 | 必须 `1.2` |
| 4 | `material` | `samples[].material` | 一致 | 自由字符串 |
| 5 | `material_batch_id` | `samples[].material_batch_id` | 一致 | 必填 |
| 6 | `material_source_record_id` | `samples[].source_record_id` | 名称不同 | 需指向已哈希 `raw_artifacts` |
| 7 | `batch_id` | `samples[].batch_id` | 一致 | 工艺区组 |
| 8 | `group_id` | `samples[].group_id` | 一致 | 必填 |
| 9 | `independent_unit_id` | `samples[].independent_unit_id` | 一致 | 统计 n 唯一来源 |
| 10 | `process_replicate` | `samples[].process_replicate` | 一致 | 参与 sample_id 血统 |
| 11 | `sample_id` | `samples[].sample_id` | 一致 | 必须由 `build_sample_id_v12` 生成 |
| 12 | `timepoint_id` | `samples[].timepoint_id` | 一致 | 必填 |
| 13 | `randomization_seed` | 无 | **缺失** | 随机化表/种子需放 `raw_artifacts` 旁车，Bundle 不接收 |
| 14 | `fraction_id` | `measurements[].fraction_id` | 一致 | 必填 |
| 15 | `fraction_class` | `measurements[].fraction_class` | 一致 | 允许值与清单一致 |
| 16 | `expected_fraction_ids` | `samples[].expected_fraction_ids` | 一致 | 分号分隔 |
| 17 | `analyte_id` | `measurements[].analyte` | 名称不同 | 无 `analyte_id` 字段 |
| 18 | `measurement_status` | `measurements[].measurement_status` | 一致 | 四值枚举一致 |
| 19 | `concentration_value` | `measurements[].concentration_value` | 一致 | 非负 |
| 20 | `concentration_unit` | `measurements[].concentration_unit` | 一致 | 代码额外接受 mg/L、µg/L |
| 21 | `dilution_factor` | `measurements[].dilution_factor` | 一致 | 正数 |
| 22 | `technical_replicate_id` | `measurements[].technical_replicate_id` | 一致 | 不计 n |
| 23 | `raw_measured_value` | `measurements[].raw_measured_value` | 一致 | 仅在校正应用时写入；未校正行为空 |
| 24 | `recovery_correction_id` | `measurements[].recovery_correction_id` + `recovery_correction` | 名称不同 | 仅 ID 不再被接受；必须同时提供结构化对象（Phase 34 修复） |
| 25 | `feed_concentration` | `feed_measurements[].concentration_value` | 名称不同 | feed 行独立校验 |
| 26 | `feed_volume` | `feed_measurements[].feed_volume_ml` | 名称不同 | mL |
| 27 | `feed_dilution_factor` | `feed_measurements[].dilution_factor` | 名称不同 | 正数 |
| 28 | `feed_lod` | 无 | **缺失** | 仅有 `loq_value/loq_unit`；LOD 需旁车记录 |
| 29 | `feed_loq` | `feed_measurements[].loq_value/loq_unit` | 名称不同 | 低于 LOQ 拒绝 |
| 30 | `feed_injection_count` | 由技术重复行数推导 | 推导 | 强制 ≥2 次 |
| 31 | `feed_raw_file_sha256` | `raw_artifacts[].sha256` | 名称不同 | 经 `source_record_id` 关联 |
| 32 | `carrier_as_weighed_value` | `samples[].carrier_mass.as_weighed_value` | 一致 | 需配 `as_weighed_unit` |
| 33 | `carrier_basis` | `carrier_mass.basis` | 一致 | `wet/dry` |
| 34 | `water_content_fraction` | `carrier_mass.water_content_fraction` | 一致 | `[0,1)` |
| 35 | `water_content_method` | `carrier_mass.water_content_method` | 一致 | 方法名 |
| 36 | `dry_mass_mg` | `carrier_mass.dry_mass_mg` | 一致 | 必须与复算一致 |
| 37 | `weighing_record_id` | `carrier_mass.weighing_record_id` | 一致 | 必须哈希 |
| 38 | `conversion_record_id` | `carrier_mass.conversion_record_id` | 一致 | 另强制 `conversion_equation` 与 `water_content_record_id` |
| 39 | `correction_id` | `recovery_corrections[].correction_id` | 一致 | 唯一 |
| 40 | `correction_type` | 仅 `EXTRACTION_RECOVERY` | **规则不一致** | 字段清单允许 `FILTER_RECOVERY`/`VESSEL_RECOVERY`，代码拒绝（F34-SW-02） |
| 41 | `recovery_fraction` | `(0, 1.5]` | **规则不一致** | 字段清单写 `(0,1]`，代码允许 >1 |
| 42 | `validation_status` | `VALIDATED`/`NOT_VALIDATED` | 一致 | 仅 VALIDATED 可应用 |
| 43 | `validation_record_id` | 同名字段 | 一致 | 必须哈希 |
| 44 | `approval_record_id` | 同名字段 | 一致 | 必须哈希 |
| 45 | `approved_utc` | 同名字段 | 一致 | ISO-8601 带时区 |
| 46 | `qc_record_id` | `qc_records[].qc_id` | 名称不同 | 无 `qc_record_id` |
| 47 | `acceptance_standard_frozen_utc` | `qc_records[].criterion_frozen_utc` | 名称不同 | 必须早于采样开始 |
| 48 | `blank_result` | 无独立字段 | **缺失** | 用独立 QC 行或 `blank_correction` 表达 |
| 49 | `spike_recovery` | 无独立字段 | **缺失** | 用 analyte 特异 QC 行表达 |
| 50 | `raw_record_id` | `raw_artifacts[].record_id` | 名称不同 | 唯一 |
| 51 | `raw_relative_path` | `raw_artifacts[].uri` | 名称不同 | 必须项目相对路径 |
| 52 | `raw_sha256` | `raw_artifacts[].sha256` | 一致 | 64 位十六进制 |

### 3.3 Bundle 额外强制、但 52 字段清单未列出的项

- `samples[].expected_fraction_classes`：必须覆盖 `bound_solid/supernatant/wash/precipitate/filter_rinse/vessel_rinse` 六类，否则拒绝。
- `carrier_mass.as_weighed_unit`、`carrier_mass.water_content_record_id`、`carrier_mass.conversion_equation`。
- `feed_measurements[].feed_id`、`analyte`、`analyte_role`、`instrument_run_id`、`injection_id`、`source_record_id`、`upa_equivalent_factor`。
- `qc_records[].status/analyte/source_record_id/criterion_reference/unit/lower_limit/upper_limit/observed_value`。
- `recovery_corrections[].factor_definition`（固定字符串）、`analyte`、`material`、`matrix`、`method_id`、`method_version`。
- `raw_artifacts[].uri`、`record_type`（可选）。

### 3.4 数据类型枚举边界（不得改）

- Bundle 1.2：`data_class = REAL_EXPERIMENTAL_DATA`。
- CSV CLI：真实数据标记为 `REAL_EXPERIMENT_DATA`，并被**拒绝**，写 `NOT_RELEASED` 边界。
- 二者不是同一个枚举，不得互相替换，也不得为“方便”修改。
- 旧模板 `07_科研代码/templates/v7_experiment_bundle.template.json`、`v8_experiment_bundle.template.json` 虽声明 `REAL_EXPERIMENTAL_DATA`，但 `samples/raw_artifacts` 为空，不能导入；Phase 34 未修改它们，建议 Phase 35 决定是否统一为不可导入模板（需设计负责人确认）。

## 4. 先导实验 P0–P5 准备状态

| 臂 | 启动所需 | 当前 | 结论 |
|---|---|---|---|
| P0 FREE-UPA 无材料全流程 | A1 CoA + A2 方法 + 实验室授权 | 0/3 | **不可执行** |
| P1 滤膜/器皿/固相回收 | A2 方法 + A5 方案 + 授权 | 0/3 | **不可执行** |
| P2 空白材料工艺 | A4 批次 + A2 方法 + 授权 | 0/3 | **不可执行** |
| P3 方差分量 | P0–P2 数据 + B≥4 或 U≥2 | 0 | **无数据可估** |
| P4 载量目标 | 已验证固相提取 + A4 批次 | 0 | **不可执行** |
| P5 分析测量 CV | 已验证方法 + 重复进样 | 0 | **不可执行** |

- 真实先导数据：**0 条**，因此不存在可估计的 `CV_unit`、配对差值 SD、`CV_interaction`、`CV_meas`。
- B=3 时配对差值 df=2，即使有数据，SD 的相对不确定度约 50%；U=1 时纯单位误差与交互误差不可独立识别。
- 不得用 Phase 33 合成 CV/Δ/功效数值代替真实先导。

## 5. 软件层发现与处理

### 5.1 F34-SW-01｜回收校正 ID 被静默忽略（已修复）

- **复现**：构造 schema 1.2 合成 Bundle，`recovery_corrections` 注册 `VALIDATED` 校正，测量行只填 `recovery_correction_id`，不填结构化 `recovery_correction`。
- **原行为**：Bundle 被接受，`recovery_correction_count=0`；输出测量明细却保留 `recovery_correction_id=SYNTHETIC_RECOVERY_1`，`raw_measured_value` 为空——即“声称已校正但实际未校正”。
- **修复**：`experiment_bundle.py::_apply_recovery_correction` 改为失败关闭：有 ID 无对象 → 拒绝；ID 与对象 ID 不一致 → 拒绝。
- **回归测试**：`07_科研代码/tests/test_phase34_recovery_contract.py` 3 项，全部通过。
- **兼容性**：正常“ID + 结构化对象”路径不变；历史 synthetic 夹具与既有 73 项数据契约测试通过。

### 5.2 F34-SW-02｜`correction_type` 枚举窄于冻结设计（未改代码）

- 字段清单允许 `EXTRACTION_RECOVERY | FILTER_RECOVERY | VESSEL_RECOVERY`；代码只接受 `EXTRACTION_RECOVERY`。
- 复现：`FILTER_RECOVERY` 注册被拒绝（`correction_type must be EXTRACTION_RECOVERY`）。
- **未改代码原因**：是否把滤膜/器皿回收作为行级校正、以及其适用范围，属于方法/统计负责人的科学决定；Phase 34 不擅自扩展语义。
- **状态**：`OPEN_CONTRACT_GAP`，需 Phase 35 由方法负责人决定“扩枚举”或“改设计文档”。在决定前，A5 的滤膜/器皿回收不能以 `FILTER_RECOVERY`/`VESSEL_RECOVERY` 进入 Bundle 1.2。

### 5.3 其他审计结论

- `randomization_seed`、`feed_lod`、`blank_result`、`spike_recovery` 无 Bundle 字段：需旁车原始记录或独立 QC 行，当前文档未明确，列为 `DOCUMENTATION_GAP`。
- 52 字段清单与 Bundle 1.2 模板存在 12 处名称/位置差异；真实导入时应以 `Bundle1.2_空白字段模板_不可直接导入.json` 和验证器为准。Phase 33 历史文件不修改，Phase 34 在本报告登记差异。

## 6. 最短解阻路径

```text
A1 UPA CoA ─┐
A4 材料批次 ─┼→ A2 方法 M01–M09 ─┐
A5 回收方法 ─┘                    ├→ A3 共同溶剂/稳定性
                                  ├→ 先导 P0/P1/P2/P5
                                  ├→ P3 方差分量
                                  ├→ A6 真实 Bundle 验证
                                  ├→ A7 Δ/family/误差项/精确功效/SAP 签字
                                  └→ A8 四人签字 + 湿实验授权
                                             ↓
                                   Stage 1 放行（当前 NO）
```

### 6.1 用户补件清单（按解阻收益排序）

| 优先级 | 提供什么 | 谁提供 | 解除哪个阻断 | 验收要求 |
|---:|---|---|---|---|
| 1 | UPA 原始 CoA（供应商、批号、形态、含量及 basis、游离碱当量、储存/有效期） | 药品管理员/供应商 | A1 | 原件 + SHA-256 + `upa_coa` 全字段 |
| 2 | 三种材料实际批次与放行表征（来源/合成记录、批号、PXRD、N₂ 吸附/PSD、KF/TGA、残溶、ICP、配体） | 材料负责人 | A4 | 每材料至少 1 个 `material_batch_id` 与原始文件 SHA |
| 3 | 方法开发与 M01–M09 验证原始数据（色谱条件、标准品 CoA、曲线、专属性、线性、准确度、精密度、LOD/LOQ、基质、稳定性） | 方法负责人 | A2 | 预先冻结接受标准 + 原始序列 + 签字 |
| 4 | P0/P1 回收原始记录（滤膜、器皿、固相提取、全流程质量平衡） | 实验/方法负责人 | A5 | 每类 ≥3 独立重复 + 校正版本 + 批准记录 |
| 5 | 共同溶剂/稳定性预试原始数据 | 方法/项目负责人 | A3 | 溶解度、析出、37 °C 时间窗、材料空白 |
| 6 | 真实先导 Bundle 1.2（按模板填写，含 `independent_unit_id`、干基、QC、原始 SHA） | 数据/统计负责人 | A6 | 导入成功且不改枚举；失败记录保留 |
| 7 | C-01/C-02/D30-01–04/S-01–S-07 决策与 Δ/α/power/family/误差项签字 | 统计/设计/项目负责人 | A7 | 先导方差 → 精确功效 → SAP 签核 |
| 8 | 项目/方法/材料/统计负责人签字、湿实验授权、安全/废弃物/培训/伦理 | 项目负责人 | A8 | 正式签署记录 + SHA |

### 6.2 不建议现在做的事

- 不购买试剂、不联系供应商、不启动湿实验。
- 不在无真实 CV/Δ/冻结设计时计算“最终 n”。
- 不把结构 CIF、文献方法、合成夹具或空白模板写成真实输入。
- 不改 HPC bundle、不提交远程作业、不改历史 DFT/QM 输入。

## 7. 最终状态

```text
REAL_EXPERIMENT_DATA = 0
REAL_SOURCE_ORIGINALS = 4（仅结构来源：3 CCDC CIF + 1 RSC ZIP）
A1 = PENDING_USER_INPUT
A2 = PENDING_METHOD_VALIDATION（METHOD_DEVELOPMENT_PENDING）
A3 = DESIGN_ONLY
A4 = PENDING_MATERIAL_BATCH
A5 = PENDING_METHOD_VALIDATION
A6 = PARTIAL（软件契约可用；无真实 Bundle）
A7 = PENDING_DESIGN_APPROVAL
A8 = PENDING_USER_INPUT
STAGE1_RELEASE = STAGE1_NOT_RELEASED
HPC = BLOCKED_EXTERNAL_PREREQUISITE
OVERALL = PREPARATION_ONLY
```

满足项：**0/8**。本阶段没有制造任何阶段性 PASS；阻断原因均指向可提交的具体文件与负责人。
