# Phase 30 执行报告

- 阶段：Phase 30（2026-12-12 起）
- 唯一基线：`a897056ce5aea6a4ad568dc45edde9e57e89be51`（短 SHA `a897056`，Phase 28 发布提交）
- 上一阶段：Phase 29（同一基线；交付已核验，未提交）
- 路线：**冻结 HPC 计算；转入不依赖 HPC 的 UPA 三材料最小判别实验准备**
- 实验侧状态：`PREPARATION_ONLY`
- 计算侧状态：`BLOCKED_EXTERNAL_PREREQUISITE`
- 实验数据：**0 条**；远程作业：**0**；真实 QM 数据：**0 条**

## 1. 任务书最终 13 问

| # | 问题 | 回答 |
|---:|---|---|
| 1 | Phase 29 交付是否完整保留？ | **是**。5 份报告 + 4 份被修改文档逐文件重算，**9/9 SHA 一致**；但 Phase 29 **尚未提交**，HEAD 树内 0 条 Phase 29 条目。 |
| 2 | 当前 Git HEAD 与工作区状态？ | HEAD=`origin/main`=`a897056`；工作区为 Phase 29 的 4 个 `M` + 7 条 `??`，外加受保护未跟踪 `02_GitHub工具/third_party/zeopp-lsmo/source/`；无未知改动。 |
| 3 | HPC 是否仍然阻断？ | **是**。本阶段未重新探测、未提交作业、未冻结 fingerprint；状态保持 `BLOCKED_EXTERNAL_PREREQUISITE`。 |
| 4 | 是否发现实验设计中的真实缺陷？ | **是，5 项**：D30-01 MOF-808 子批数冲突；D30-02 物理混合缺载量匹配臂；D30-03 洗涤/分离参数未冻结；D30-04 n=3 无预试依据；D30-05 t0 feed/DL 干基/独立单位的流程耦合。 |
| 5 | UPA 分析方法处于什么状态？ | `METHOD_DEVELOPMENT_PENDING`。只有文献起点（C18、乙腈/0.1% 甲酸、290 nm，片剂基质），14 项色谱要素未在项目内定义；0 项验证数据；接受标准全部 `PENDING_METHOD_OWNER_APPROVAL`。 |
| 6 | 三种材料的批次放行条件是否明确？ | **是**。统一批次放行表字段与状态已定义（身份/来源/CoA/称量/干基/含水/残溶/活化/PXRD/BET/元素/配体/SHA/审核）；三种材料当前均 `MATERIAL_BATCH_NOT_VERIFIED`。 |
| 7 | 共同溶剂门是否具备执行条件？ | **否**。`DESIGN_ONLY`；缺 UPA API、材料批次、已验证方法；无溶解度/析出/稳定性/器皿滤膜回收数据。 |
| 8 | Stage 1 是否达到 `READY_FOR_STAGE1`？ | **否**。8 项放行条件 0 项满足，状态 `STAGE1_NOT_RELEASED`。 |
| 9 | Stage 2 是否具备放行条件？ | **否**。依赖 Stage 1；`NOT_RUN`。 |
| 10 | Stage 3 是否具备放行条件？ | **否**。依赖 Stage 1（及 Stage 2）；`NOT_RUN`。 |
| 11 | 本阶段是否真正产生实验数据？ | **否，0 条**。未上机、未称量、未载药、未释放、未浸出；未购买试剂、未联系供应商、未提交实验申请。 |
| 12 | 哪些任务需要用户/实验室补充输入？ | 药物（API + CoA + 批号 + 盐型/assay basis + 可用量）；三材料（来源/批号/活化/PXRD/BET/含水/残溶/Zr/K/Si/BTC/γ-CD）；仪器（HPLC 柱与检测器、LC-MS/MS、ICP、PXRD、BET、KF/TGA）；方法负责人与接受标准批准人；Stage 1 设计参数（n、随机化、洗涤/分离）批准；湿实验授权。详见放行矩阵 §6。 |
| 13 | 下一阶段最有价值的科研任务？ | **取得 A + D 的真实输入**（UPA CoA、三材料真实批次及 PXRD/BET/含水/元素），并在此基础上做 **B + E**（真实方法开发与专属性/回收验证）与 **C**（共同溶剂门）。没有 A/D，其余全部空转；继续写文档不再增加科研价值。 |

**一句话结论：** Phase 30 按任务书停止重复建设计算工程，把 UPA 载药实验从「DESIGN_ONLY 文档」推进到「有明确门控、证据要求、负责人字段和受控记录表的放行体系」，并诚实记录了一个都还没放行——**分析方法只有文献起点、三种材料都没有真实批次、共同溶剂门没有数据、Stage 1 未放行、实验数据为 0**。

## 2. 基线核验（P0）

| 项目 | 结果 |
|---|---|
| `git rev-parse HEAD` | `a897056ce5aea6a4ad568dc45edde9e57e89be51` |
| `git rev-parse origin/main` | 同 HEAD |
| `git branch -vv` | `* main a897056 [origin/main]` |
| `git diff --stat` | 4 files changed, 56 insertions(+), 10 deletions(-) |
| `git ls-tree -r HEAD --grep Phase29` | **0 条**（Phase 29 未提交） |
| Phase 29 SHA 复核 | **9/9 一致**（5 新 + 4 改） |
| 本阶段 Git 操作 | 无 commit/push/reset/clean/checkout |

详细见 `00_项目管理/Phase30_基线与Phase29交付审计.md`。

## 3. 路线执行（P1：HPC 冻结）

按任务书要求，本阶段：

- 保留 Phase 28 HPC bundle **原样**，未重建、未改 submitter/runner/fingerprint/WFN QC；
- **未**重跑 915 项全量测试；
- **未**重复全套本机环境探测；
- **未**执行本机替代 DFT；
- **未**创建任何 `jobs/`、`runs/`、`qc/` 或伪运行目录。

计算状态继续 `BLOCKED_EXTERNAL_PREREQUISITE`。本阶段实验准备不依赖 HPC 解锁。

## 4. 实验资料审计（P2）

已阅读并交叉核对 12 类资料，包括最小判别执行包、分析方法包、材料平行 SOP、预注册归并版（含 V8/V9）、TOP1 验证方案、TOP3 决策、海藻酸盐兼容性、UPA 分子归并版、质量平衡程序说明与代码、三类质量平衡 CSV 模板、胃肠/浸出 CSV 模板，以及工作簿字段与公式说明（经程序说明、模板字段与既有工作簿测试核对，未逐单元格重算）。

分层结论：

| 层级 | 内容 | 能否当实验数据 |
|---|---|---|
| 已完成的方法学设计 | 阶段顺序、组别、分相清单、EE/DL 定义、停止/升级门 | 否，仅设计 |
| 仅有文献依据 | C18/乙腈-甲酸/290 nm；UPA 0.2 mg/mL；MOF-808 介质风险 | 否 |
| 合成测试 | 质量平衡 7 项单元测试、串行取样算术 | 否（标 `SYNTHETIC_TEST_ONLY`） |
| 必须真实测量 | 方法性能、溶解度、稳定性、回收、载药、释放、浸出 | 当前全部 `NOT_RUN` |
| 需负责人预先批准 | 接受标准、n、洗涤/分离、闭合窗口、放行签署 | 当前全部 `PENDING_*` |
| 当前具备执行条件 | 无（缺 A/D/B/E） | — |

## 5. 分析方法验证准备（P3）

- 统一质量单位：UPA 游离碱当量；半水合物换算仅当 CoA 的 assay basis 是称量形态时使用 `380.38/389.38`；CoA 已给游离碱当量时不再折算；其他盐型/水合态须单独确认因子；市售片剂粉末不得替代 API。
- 现有 HPLC 方法审计：14 项要素逐项标注状态，**项目内无方法版本**。文献 R²/LOD/LOQ/回收率不得复制。
- 建立 **10 个基质专属性矩阵**（标准液、三材料空白提取物、三种胃肠介质空白、空白加标、应力降解、真实载药/释放样）。
- 建立 **11 项验证矩阵**（Specificity、Calibration、Accuracy、Precision、Recovery、LOD/LOQ、Dilution integrity、Carryover、Matrix effect、Stability、Robustness）；接受标准全部留空待批准，未创造通用阈值。
- 明确 LC-MS/MS 升级判据（5 类触发）。
- 方法放行五态：当前 `METHOD_DEVELOPMENT_PENDING`；`METHOD_VALIDATED` 的最低证据包已列明。

## 6. 材料批次审核（P4）

| 材料 | 定位 | 当前状态 | 关键限制 |
|---|---|---|---|
| γ-CD-K MOF | 首轮优先比较 | `MATERIAL_BATCH_NOT_VERIFIED` | 3 份 CCDC 均为溶剂转化/溶剂化候选相，不代表 α 相或活化样；1967053 仍有 refcode/名称冲突；CCDC 不替代本批 PXRD |
| MOF-808 | 条件性并行挑战 | `MATERIAL_BATCH_NOT_VERIFIED` | 只有理论模型/结构记录；封端、缺陷、活化、Zr/BTC 总量、介质稳定性均未测 |
| SBA-15 | 非 MOF 介孔 SiO₂ 参照 | `MATERIAL_BATCH_NOT_VERIFIED` | 明确 `NON_MOF_MESOPOROUS_SILICA`；不得引用他批孔径；配体项 `NA_BY_DESIGN` |

统一批次放行表字段已定义；缺任一项即 `MATERIAL_BATCH_NOT_VERIFIED`，不得用模型参数填充。

## 7. 共同溶剂门（P5）

- 建立七类「UPA 消失」判别表：真实固相保留、溶液析出、器皿损失、滤膜损失、表面吸附、孔内吸附、药物降解，各自对应可区分证据与禁止的误写。
- 最小设计：载体矩阵（水/乙醇-水/必要时缓冲）、FREE-UPA 全流程、空白材料稳定性、溶解度-时间与沉淀回收、37 °C 避光、实测 pH。
- 判定：共同窗口成立才允许跨材料比较；否则只做材料独立探索，**取消性能排名**。
- 明令禁止为材料优势临时改乙醇比例、pH、接触时间、洗涤或滤材；未经稳定性门的磷酸盐/碳酸盐不得作默认装载液。
- 当前 `DESIGN_ONLY`，无任何数据。

## 8. Stage 1 放行（P6）

以 `08_实验研究设计/最小可判别UPA载药小试执行包.md` 为唯一主框架，未另建冲突方案。8 项放行条件逐项核对，**0 项满足 → `STAGE1_NOT_RELEASED`**。

已明确保留：完整分相（上清/每次洗液/沉淀/滤膜/器皿/固相直接提取）、固相载药量必须直接提取、不得由上清差减推算、技术重复不得当独立单位、质量平衡不得把缺失当零。

## 9. Stage 2/3 门控（P7/P8）

- Stage 2：仅 Stage 1 通过后启动；6 个组别（UPA@core、UPA@alginate-Ca、UPA@core+alginate、UPA@core+Ca、UPA@core/alginate-Ca、空白）与必测级分已沿用执行包；强调微球外观完整不能证明框架稳定，延迟释放不能写成孔内控释。当前 `NOT_RUN`。
- Stage 3：仅前两阶段通过后启动；胃/小肠/结肠分段、实测 pH、介质组成、取样/补液/转段、沉淀与滤膜器皿回收分别记录；UPA 与浸出分开分析（MOF-808：Zr+BTC；γ-CD-K：K+γ-CD；SBA-15：Si）；终点 PXRD/BET。不得用未验证阈值宣布安全，不得由体外曲线推断结肠靶向/PK/安全/疗效。当前 `NOT_RUN`。

## 10. 质量平衡软件审计（P9）

只读审计 + `SYNTHETIC_TEST_ONLY` 合成夹具，**未改代码、未新增测试**。

| 结论 | 内容 |
|---|---|
| 算术与失败关闭 | PASS：重复 ID、缺分相、无当量因子、峰面积外推、ICP 行混入均被拒绝；低于 LOQ 输出区间而非零 |
| 11 项能力核对 | 10 项 PASS，1 项 PARTIAL（独立单位 vs 技术重复） |
| 输入契约缺口 | F30-SW-01 t0 feed 仅 Bundle 导入器支持；F30-SW-02 DL 无干基字段；F30-SW-03 `process_replicate` 不参与独立性校验；F30-SW-04 无结构化回收校正字段 |
| 处置 | 本阶段不改代码；Stage 1 强制走 Bundle 1.1 + 受控记录表双人核对；是否打补丁由用户决定 |

单项回归：`test_quality_balance.py` **7 项全部通过**（0.047 s），与既有「7 项合成单元测试」口径一致。

## 11. 交付物

| 交付物 | 路径 | 状态 |
|---|---|---|
| 本报告 | `99_执行报告/Phase30_执行报告.md` | 新增 |
| 基线与 Phase 29 交付审计 | `00_项目管理/Phase30_基线与Phase29交付审计.md` | 新增 |
| 科研路线与实验放行矩阵 | `00_项目管理/Phase30_科研路线与实验放行矩阵.md` | 新增 |
| 分析方法验证与材料批次准备报告 | `08_实验研究设计/Phase30_UPA分析方法验证与材料批次准备报告.md` | 新增 |
| 受控记录表 | `08_实验研究设计/Phase30_方法验证与材料批次受控记录表.md` | 新增（空白，未填写） |
| 新增文件 SHA-256 | `00_项目管理/Phase30_新增文件SHA256.csv` | 新增 |
| 修改文件旧/新 SHA-256 | `00_项目管理/Phase30_修改文件SHA256.csv` | 新增 |

同步更新（不重写历史报告）：`README.md`、`AGENTS.md`、`00_项目管理/研究资料导航_2026-10-27.md`、`08_实验研究设计/README.md`。

未修改：Phase 29 报告与 SHA 台账、Phase 28 HPC bundle、任何 `.inp`、任何科研代码或测试、历史 SHA 清单。

## 12. 验收

| 检查 | 结果 |
|---|---|
| portability | `PASS=11 WARN=0 FAIL=0`（353 个受维护代码/活动文档；无盘符绝对路径） |
| workspace navigation | **580 链接、0 issue**；`.tmp` 6 条历史 warning（允许） |
| `test_quality_balance.py` | 7 项通过 |
| 全量 915 项测试 | **按任务书 P1 未重跑**（未改代码） |
| Phase 29 SHA | 9/9 一致 |
| 本地 CP2K 进程 | 无 |
| 远程作业 | 0 |
| 湿实验 | 0 |

## 13. 中间产物与 `.tmp`

| 内容 | 去向 |
|---|---|
| Phase 29 SHA 复核脚本与输出 | `.tmp/runs/2026-12-12/phase30/verify_p29.py`、`p29_sha_recheck.txt` |
| 质量平衡软件审计脚本 | `.tmp/runs/2026-12-12/phase30/audit_quality_balance.py` |
| 合成夹具（全部带 `SYNTHETIC_TEST_ONLY`） | `.tmp/runs/2026-12-12/phase30/synthetic_fixtures/` |
| 质量平衡测试日志 | `.tmp/runs/2026-12-12/phase30/quality_balance_tests.log` |
| 本次运行产生的 `__pycache__` | `.tmp/runs/2026-12-12/phase30/pycache/`（`environments/` 内的既有 `__pycache__` 属 `runtime_sha256.csv` 固定清单，未移动） |

未删除任何正式证据，未覆盖既有 `.tmp` 档案，未移动受保护 Zeo++ 源码树。

## 14. 门控判定

```text
A UPA 原料身份与 CoA        PENDING_USER_INPUT
B 分析方法验证              PENDING_METHOD_VALIDATION
C 共同溶剂及母体稳定性       DESIGN_ONLY
D 三材料实际批次放行         PENDING_MATERIAL_BATCH
E 滤膜/器皿/提取回收         PENDING_METHOD_VALIDATION
F 质量平衡软件输入与计算审计  PARTIAL
G Stage 1 放行              STAGE1_NOT_RELEASED
H Stage 2 放行              NOT_RUN
I Stage 3 放行              NOT_RUN
J HPC 计算路线解锁          BLOCKED_EXTERNAL_PREREQUISITE
总体：PREPARATION_ONLY（准备 GO；湿实验 NO-GO）
实验数据：0 条
```

## 15. 下一阶段准入

### 允许

- 取得并审计用户提供的 UPA CoA、材料批次与仪器条件；
- 在该实验室实际仪器上开发与验证分析方法；
- 用受控记录表记录方法版本、批次放行与共同溶剂门；
- 仅当用户提供真实 HPC 条件时，针对性核验变化项（不重复建设）。

### 禁止

- 把本阶段文档齐全写成 `READY_FOR_STAGE1` 或实验已开始；
- 用文献数值填充方法性能，或用 CIF/模型填充材料批次；
- 用合成夹具当方法验证或载药结果；
- 为材料优势临时改工艺；
- 未经授权购买试剂、联系供应商、提交实验申请或启动湿实验；
- 因实验准备顺手改 HPC bundle、历史清单或 Phase 29 报告。
