# Phase 31 执行报告

- 阶段：Phase 31（2026-12-12）
- 唯一基线：`d42c2ffb14e65160a0c8ad01c0332401c73547d4`（Phase 30 发布提交，`origin/main`）
- 定位：`SOFTWARE_DATA_CONTRACT_HARDENING_AND_EXPERIMENTAL_DESIGN_RECONCILIATION`
- 实验侧：`PREPARATION_ONLY`
- 计算侧：`BLOCKED_EXTERNAL_PREREQUISITE`（本阶段未触碰 HPC 路线）
- **实验数据：0 条；远程作业：0；真实 QM 数据：0**

## 1. 任务书 18 问

| # | 问题 | 回答 |
|---:|---|---|
| 1 | 当前 main HEAD 是否与指定基线一致？ | **是**。HEAD=`origin/main`=`d42c2ffb14e65160a0c8ad01c0332401c73547d4`；工作区仅受保护 Zeo++ 源码树未跟踪。 |
| 2 | Phase 30 历史交付是否完整？ | **是**。9/9 SHA 一致；Phase 30 报告、矩阵、受控表、SHA 台账均保留未改。 |
| 3 | group_id/timepoint_id 是否得到保留？ | **是**。`TEMPLATE_HEADERS["samples"]` 已含 `material_batch_id/group_id/timepoint_id/independent_unit_id`，Bundle→临时 CSV 不再丢字段；结果文件输出这些列。 |
| 4 | 不同实验组是否真正独立统计？ | **是**。统计键为 `(material, material_batch_id, batch_id, group_id, timepoint_id)`，测试证明 FREE-UPA/LOAD-GCDK 不合并。 |
| 5 | independent_unit_id 是否有效防止伪重复？ | **是**。统计 n 只数独立单位；同一单位同一时间点出现多条 sample 直接报错；拆 `sample_id` 不能增加 n。 |
| 6 | 技术重复是否与独立重复彻底区分？ | **是**。技术重复在 `sample × fraction × analyte` 内先平均，`technical_replicate_n` 只作审计；统计 n 不含技术进样。 |
| 7 | DL 是否能够验证干基质量？ | **是（契约层）**。Bundle 1.2 结构化 `carrier_mass` 复算干基；CSV 核心只在 `carrier_mass_basis=dry` 时输出 DL；湿基/缺失 → `UNVERIFIED_CARRIER_MASS_BASIS`。真实批次未验证。 |
| 8 | 提取回收校正是否具备结构化证据链？ | **是（契约层）**。注册表 + 行级校正 + 验证/批准记录 SHA + 方法/材料/分相范围 + 原始值保留；未验证/重复/跨材料校正拒绝。无真实校正数据。 |
| 9 | 是否保留真实 t0 feed 分母？ | **是**。Bundle 1.2 强制 `feed_measurements`（实测母体 UPA、≥2 技术进样、LOQ/SHA/注入身份）；CSV CLI 拒绝真实数据。 |
| 10 | Bundle 1.2 是否保持旧版本兼容与失败关闭？ | **是**。1.0/1.1 可读；统计标 `NOT_COMPUTABLE_MISSING_DESIGN_FIELDS`、DL 未验证；不自动补齐。 |
| 11 | M10 与 Stage 1 的时序问题是否解决？ | **是（设计层）**。M10 拆为第二层（Stage 1 后真实样品桥接）与第三层（Stage 3 前介质确认）；第一层 M01–M09 为 Stage 1 前置；三层均未执行。 |
| 12 | D30-01 至 D30-04 是否形成可签核决策？ | **是**。见 `Phase31_D30设计决策与签核记录.md`；全部 `PENDING_DESIGN_APPROVAL`，无擅自签署、无虚构数值。 |
| 13 | 全部新增测试是否通过？ | **是**。新增 41 项全部通过（35 项数据契约 + 6 项样本量）。 |
| 14 | 原有回归测试是否通过？ | **是**。全量 956 项：954 通过、2 跳过、0 失败。 |
| 15 | portability 和导航是否通过？ | **portability 通过**（PASS=11 WARN=0 FAIL=0）；**导航 598 链接、0 issue**（6 条 `.tmp` 历史 warning 属允许项）。 |
| 16 | SHA-256 清单是否完整？ | **是**。`Phase31_新增文件SHA256.csv` 与 `Phase31_修改文件SHA256.csv`（含旧/新 SHA）。 |
| 17 | 是否存在未经授权的实验或远程作业？ | **否**。0 湿实验、0 试剂购买、0 供应商联系、0 远程作业、0 本机替代 DFT。 |
| 18 | Stage 1 是否仍严格遵守八项放行条件？ | **是**。8 项 0 项满足；`STAGE1_NOT_RELEASED`。 |

**一句话结论：** Phase 31 把质量平衡程序从“算术正确但统计分组会丢”的状态，加固为“分组隔离、独立单位计数、干基可复算、回收校正可审计、真实数据只能走 Bundle 1.2”的数据契约；同时把 D30 设计冲突与 M10 时序写成可签核决策。**所有结论仍停留在软件与设计层；实验数据 0 条，Stage 1 未放行。**

## 2. 基线核验（P0）

| 项目 | 结果 |
|---|---|
| HEAD / origin/main | `d42c2ffb14e65160a0c8ad01c0332401c73547d4` / 同 |
| 分支 | `main` |
| 工作区 | 仅 `?? 02_GitHub工具/third_party/zeopp-lsmo/source/`（受保护） |
| Phase 30 SHA | 9/9 一致 |
| Phase 29 提交 | `0996f35`，已在 HEAD 历史 |
| Git 破坏性操作 | 无 reset/clean/checkout/force push；本阶段未 commit/push |

详见 `00_项目管理/Phase31_基线与Phase30交付审计.md`。

## 3. 软件修复（P1–P4）

### 3.1 统计分组与独立单位

- 统计键：`(material, material_batch_id, batch_id, group_id, timepoint_id)`。
- 新增独立单位校验 `validate_independent_units()`：
  - 同一单位跨材料/批次/组/工艺标签冲突 → 抛错；
  - 同一单位同一时间点重复 → 抛错；
  - 旧 CSV 缺字段 → 不抛错，但所有均值/CV 状态为 `NOT_COMPUTABLE_MISSING_DESIGN_FIELDS`，数值留空。
- 输出列：`independent_unit_n`（统计 n）、`sample_n`（审计）、`sd_between_independent_units`、`cv_percent`、`status`。

### 3.2 DL 干基

- CSV 核心：`carrier_mass_basis` 仅接受 `dry/wet`；非 `dry` 不输出 DL，状态 `UNVERIFIED_CARRIER_MASS_BASIS`；新增 `dl_denominator_basis`。
- Bundle 1.2：`carrier_mass` 对象要求原始称量、单位、湿/干属性、含水率、含水方法、干基换算、称量/含水/换算记录 SHA；复算 `dry_mass_mg = as_weighed_mg × (1 - water)`，不一致拒绝。

### 3.3 提取回收校正

- 顶层 `recovery_corrections` + 行级 `recovery_correction`。
- 只接受 `VALIDATED`；验证/批准记录必须链接已哈希原始文件；材料/批次/分相/分析物/方法版本范围强制匹配。
- 原始值写入 `raw_measured_value`，登记表 `original_value_retained=True`。
- 拒绝：未验证、缺验证文件、跨材料、重复校正、数学不一致、空白/回收顺序不一致。
- 空白扣除与回收校正分属不同登记表；同时存在时空白先、回收后。

### 3.4 t0 feed 与 CSV 边界

- CSV CLI 新增 `--data-class`；`REAL_EXPERIMENT_DATA` 直接返回 2，提示使用 Bundle 1.2。
- 每次 CSV 分析写 `quality_balance_run_scope.json`：`PASS_ARITHMETIC_ONLY`、`real_experiment_data_release=NOT_RELEASED`、`stage1_release=STAGE1_NOT_RELEASED`。
- Bundle 报告新增 `feed_aggregation`、`statistics_unit`、`statistics_status`、`carrier_mass_basis`、`recovery_correction_count`、`real_data_contract_completeness`。

## 4. 设计收敛（P5–P6）

- **D30-01**：推荐 A（1 个放行批次 + 批内独立工艺重复）；明确不能证明批间重现；B 留作后续。`PENDING_DESIGN_APPROVAL`。
- **D30-02**：推荐增加载量匹配物理混合（匹配实测固相 UPA 质量，先导数据独立、主实验前冻结、禁止事后调节）；若不增加，结论限缩为名义投料比。`PENDING_DESIGN_APPROVAL`。
- **D30-03**：列出必须冻结的分离/洗涤/回收参数；要求统一可比工艺，材料特异调整须预试批准，否则退出跨材料排名。全部未填数值。
- **D30-04**：建立 `sample_size.py` + `upa_sample_size.py`，两水平方差模型、精度/把握度两种模式、敏感性表；无默认 CV/效应量；n 仍 `PENDING_DESIGN_APPROVAL`。
- **D30-05**：t0 feed、干基、独立单位三项流程耦合已在软件层关闭，剩余人工核对。
- **M10**：第一层 M01–M09（Stage 1 前方法学放行）、第二层真实载药样品桥接、第三层释放介质确认。M10 不再作为 Stage 1 前置，但专属性要求未降低。
- **V9r1**：预注册修订草案 `DRAFT_PENDING_APPROVAL`，未覆盖 V8 或既有 V9。

## 5. 交付物

| 交付物 | 路径 | 状态 |
|---|---|---|
| 本报告 | `99_执行报告/Phase31_执行报告.md` | 新增 |
| 基线与 Phase 30 交付审计 | `00_项目管理/Phase31_基线与Phase30交付审计.md` | 新增 |
| 数据契约与统计单位审计 | `00_项目管理/Phase31_数据契约与统计单位审计.md` | 新增 |
| D30 设计决策与签核记录 | `08_实验研究设计/Phase31_D30设计决策与签核记录.md` | 新增 |
| 分析方法分层放行与 M10 时序 | `08_实验研究设计/Phase31_分析方法分层放行与M10时序.md` | 新增 |
| Bundle 1.2 契约与使用说明 | `08_实验研究设计/Phase31_Bundle1.2数据契约与使用说明.md` | 新增 |
| Bundle 1.2 空白字段模板 | `08_实验研究设计/Bundle1.2_空白字段模板_不可直接导入.json` | 新增（不可导入） |
| V9r1 预注册草案 | `08_实验研究设计/V9r1_Stage1预注册修订草案_DRAFT_PENDING_APPROVAL.md` | 新增（未签核） |
| 样本量模块/CLI | `07_科研代码/src/mof_ibd/sample_size.py`、`07_科研代码/scripts/upa_sample_size.py` | 新增 |
| Phase 31 测试 | `07_科研代码/tests/test_phase31_data_contract.py`、`test_phase31_sample_size.py` | 新增 41 项 |
| 新增/修改 SHA | `00_项目管理/Phase31_新增文件SHA256.csv`、`Phase31_修改文件SHA256.csv` | 新增 |

同步更新（不重写历史）：`README.md`、`AGENTS.md`、`00_项目管理/研究资料导航_2026-10-27.md`、`08_实验研究设计/README.md`、三份质量平衡模板、`test_quality_balance.py`、V6 合成夹具 samples CSV。

未修改：Phase 29/30 报告与台账、Phase 22–28 HPC bundle、任何 `.inp`、历史 SHA 清单、受保护 Zeo++ 源码树。

## 6. 测试与验收

| 检查 | 结果 |
|---|---|
| 全量 unittest | **956 项（954 通过、2 跳过、0 失败）**，87.6 s |
| Phase 31 新增 | **41 项全部通过**（数据契约 35 + 样本量 6） |
| 质量平衡单文件 | 7 项通过 |
| Bundle/V7 回归 | 38 项通过 |
| portability | `PASS=11 WARN=0 FAIL=0`（357 个受维护代码/活动文档） |
| workspace navigation | **598 链接、0 issue**；6 条 `.tmp` 历史 warning（允许） |
| 远程作业 | 0 |
| 湿实验 | 0 |
| 历史 SHA 清单 | 未改写 |

失败/修复记录（如实）：

1. 全量首跑出现 1 个回归失败：`test_v6_analysis_hardening` 的合成夹具 `samples_SYNTHETIC_TEST_ONLY.csv` 未声明 `carrier_mass_basis`，DL 因新规则变为 `UNVERIFIED_CARRIER_MASS_BASIS`。处置：给**合成夹具**补 `carrier_mass_basis=dry`（不改变任何真实数据或科研结论），复跑通过。
2. `test_quality_balance.py` 的合成样本同样补 `carrier_mass_basis=dry`；DL 期望值 37.5% 不变。
3. 测试过程中修正了回收校正与空白校正的顺序校验实现（首版把空白块误缩进到不可达分支），修正后全部通过。

## 7. 中间产物与 `.tmp`

| 内容 | 去向 |
|---|---|
| 全量 unittest 日志（首跑/最终） | `.tmp/runs/2026-12-12/phase31/unittest_full.log`、`unittest_full_final.log` |
| portability 日志 | `.tmp/runs/2026-12-12/phase31/portability.log` |
| 导航日志 | `.tmp/runs/2026-12-12/phase31/navigation.log` |
| 测试产生的 `__pycache__` | `.tmp/runs/2026-12-12/phase31/pycache/` |

未删除任何正式证据，未覆盖既有 `.tmp` 档案，未移动受保护 Zeo++ 源码树。

## 8. 真实输入审计（P7）

重新检查项目内是否新增真实输入：UPA API/CoA/批号、三材料实际批次、PXRD/BET/含水/残溶/Zr/K/Si/BTC/γ-CD、HPLC/LC-MS/ICP 条件、方法负责人、材料负责人、湿实验授权。

**结论：没有新增真实原件。** 所有相关项保持 `PENDING_USER_INPUT` / `PENDING_METHOD_VALIDATION` / `PENDING_MATERIAL_BATCH`。未创建虚假 CoA、未虚构批次、未把 CIF/模型当实物表征。最小缺失输入仍是：UPA CoA（形态/assay basis/游离碱当量）、三材料批次及放行表征、真实方法验证原始文件、方法/材料负责人签字、湿实验授权。

## 9. 门控（如实）

```text
A UPA 原料身份与 CoA        PENDING_USER_INPUT
B 分析方法验证              PENDING_METHOD_VALIDATION
C 共同溶剂及母体稳定性       DESIGN_ONLY
D 三材料实际批次放行         PENDING_MATERIAL_BATCH
E 滤膜/器皿/提取回收         PENDING_METHOD_VALIDATION
F 质量平衡软件输入与计算审计  PARTIAL（软件契约加固完成；真实数据未验证）
G Stage 1 放行              STAGE1_NOT_RELEASED
H Stage 2 放行              NOT_RUN
I Stage 3 放行              NOT_RUN
J HPC 计算路线解锁          BLOCKED_EXTERNAL_PREREQUISITE
总体：PREPARATION_ONLY（准备 GO；湿实验 NO-GO）
实验数据：0 条
```

## 10. 未完成项与阻断

| 项目 | 状态 | 原因 |
|---|---|---|
| 真实方法验证 | `NOT_RUN` | 无 UPA CoA、无仪器条件、无方法负责人 |
| 三材料批次表征 | `NOT_RUN` | 无实际批次/PXRD/BET/元素/配体原始文件 |
| 共同溶剂门 | `DESIGN_ONLY` | 无溶解度/稳定性/回收数据 |
| Bundle 1.2 真实数据验证 | `NOT_RUN` | 0 条真实数据 |
| D30-01…04 签核 | `PENDING_DESIGN_APPROVAL` | 负责人未批准 |
| M10 第一/二/三层 | `NOT_RUN` / `PENDING_METHOD_OWNER_APPROVAL` | 无方法与真实样品 |
| Stage 1 | `STAGE1_NOT_RELEASED` | 8 项放行条件 0 项满足 |
| HPC | `BLOCKED_EXTERNAL_PREREQUISITE` | 无调度器/allocation/CP2K/授权；本阶段未触碰 |

## 11. 下一阶段准入（不自动启动）

- **若用户提供 UPA CoA + 三材料真实批次**：进入真实分析方法开发（第一层 M01–M09）、材料批次放行与共同溶剂预试。
- **若方法第一层通过**：进入共同溶剂与母体稳定性验证；仍不得直接进 Stage 1。
- **若无新增真实输入**：保持阻断，等待补件；不再重复生成补件清单或重复开发已有文档。
- **只有 8 项放行条件全部满足并获得负责人授权**，才进入 Stage 1；进入后先做 M10 第二层真实样品桥接。
- **HPC**：仅在用户提供真实目标集群条件时针对性核验变化项，不重建 bundle。

## 12. 明确禁止（Phase 31 追加）

1. 把 956 项测试通过写成 Stage 1 放行或方法已验证。
2. 把合成夹具当真实实验数据或回收校正结果。
3. 用 1.0/1.1 缺失字段推断独立 n 或干基。
4. 把技术重复当独立重复。
5. 用湿基质量计算 DL。
6. 未经验证、跨材料或重复回收校正。
7. 用主实验结果事后调节载量匹配对照。
8. 因 M10 循环依赖删除 M10 或降低专属性要求。
9. 把 D30 决策草案当作已签核。
10. 未经授权购买试剂、联系供应商、启动湿实验或提交远程作业。
