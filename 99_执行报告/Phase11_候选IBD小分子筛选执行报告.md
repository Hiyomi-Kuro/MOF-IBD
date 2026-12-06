# Phase 11｜候选 IBD 小分子筛选执行报告

**执行日期：** 2026-11-24（Asia/Singapore）  
**执行者：** DSH lead agent  
**项目根：** `D:\Download\Codex\MOF_IBD`  
**阶段性质：** 文献证据整合 + 候选活性小分子药剂学数据建设 + 既有 MOF/载药计算管线的多分子扩展。  
**湿实验状态：** **本阶段没有开展任何湿实验。** 没有载药、释放、稳定性、PXRD/BET/ICP、细胞、动物或 PK 数据；动物研究维持 **NO-GO**。

---

## 1. 任务目标与完成度

| 目标 | 状态 | 证据 |
|---|---|---|
| 建立可复核的候选分子证据库 | **完成** | 13 个候选、32 条候选—来源证据、47 条来源登记 |
| 至少 3 个获批 IBD 小分子 + 至少 3 个天然小分子的证据层级 | **完成** | 6 个获批 + 7 个天然纯品，UC/CD 分开列级 |
| 给出 4–6 个优先候选及保留/排除理由 | **完成** | 5 个 INCLUDE、3 个 HOLD、5 个 EXCLUDE |
| 可复用的分子数据与载体适配矩阵 | **完成** | 13 个分子库、8 个载荷微观态 × 7 个 MOF-808 模型 |
| 清楚说明哪些结论仍需真实实验 | **完成** | `evidence_gaps_and_future_data_requirements.md`（P0/P1/P2） |

**没有把“写了方案/做了计算”写成“研究完成”。** 本阶段完成的是“可复核的筛选体系”，不是载药研究。

---

## 2. 基线阅读与冻结

完整阅读（或按任务要求读取）：

- `AGENT.md`、`AGENTS.md`、`README.md`
- `00_项目管理/研究资料导航_2026-10-27.md`
- `99_执行报告/第十阶段MOF808多配位模型孔道与UPA几何计算报告.md`
- `09_候选材料筛选/V10_理论孔道与实际制剂可行性证据分层.md`
- `03_UPA分子研究/UPA分子研究_阶段归并版.md`
- `04_MOF_MCOF/结构文件/MOF候选结构来源与化学审计_阶段归并版.md`
- `04_MOF_MCOF/孔道分析/MOF孔隙计算和采样复现_阶段归并版.md`
- `05_载药计算/UPA载药计算与几何研究_阶段归并版.md`
- `08_实验研究设计/UPA载药实验设计与预注册_阶段归并版.md`（主入口与关键章节）
- `09_候选材料筛选/候选材料证据和GO_NO_GO_阶段归并版.md`
- `07_科研代码/README.md`、关键脚本、`src/mof_ibd` 模块

**未修改任何 V1–V10 历史报告、原始 PDF/CIF/SDF、V10 结果或历史 SHA-256 清单。**

---

## 3. 本地盘点与去重

- 本地 `UPA/pdf/` 18 篇、`01_科研文献/原始20篇IBD文献/` 20 篇 PDF + 对应 Markdown、`新增候选材料证据/SI/` 若干。
- 确认以下关键原件已在库，**未重复下载**：
  - `Si 等 - 2025 - CD‐MOF Based pH_ROS Sensitive 5‐ASA Delivery System for Ulcerative Colitis Therapy.pdf`（DOI 10.1002/adhm.202501160）
  - `Liang 等 - 2026 - Engineered curcumin–zinc metal–organic frameworks...pdf`（DOI 10.1016/j.cej.2026.175527）
  - `Zhao 等 - 2025 - Orally administered metal–organic framework nanocubes...quercetin...pdf`（DOI 10.1016/j.cej.2025.160373）
  - `Li 等 - 2026 - ... Upadacitinib‐Loaded Mesoporous Silica ...pdf`（DOI 10.1002/mabi.202500530）
  - `Bůžek 等 - 2024 ... Zr-MOF ...pdf`（DOI 10.1039/d4qi01366b）
  - `Hsieh 等 - 2026 ... MOF-808 ...pdf`（DOI 10.1002/ijch.70030）
- 新增外部来源只落盘一次：7 个 FDA 标签（另保留 1 个未使用的 Uceris 直肠泡沫标签）、2 个 ACG 指南页、4 篇 PMC 开放全文、13 个 PubChem 属性 JSON。

---

## 4. 外部来源抓取与核验

| 类别 | 数量 | 结果 |
|---|---:|---|
| FDA/DailyMed SPL 标签 | 8 份 XML | Lialda、Uceris 片、budesonide DR 胶囊、RINVOQ、XELJANZ、ZEPOSIA、VELSIPITY，以及未使用的 Uceris 泡沫 |
| ACG 2025 指南摘要页 | 2 份 HTML | UC（Rubin 2025）与 CD（Lichtenstein 2025） |
| PubMed/Europe PMC 记录 | 15 项 | 9 项关键试验 + 7 项天然产物/系统评价（有重叠） |
| PMC 开放全文 | 4 篇 | curcumin 2026 RCT、berberine Meta、BBR/CUR 微胶囊、dietary polyphenol Meta |
| PubChem 身份 | 13 个 CID | 属性与同义词（CAS 从同义词表提取） |
| EMA/NMPA | 0 | **未访问/未核验**，明确标记 `NOT_VERIFIED_THIS_PHASE` |

**关键核验结果：**

- 6 个获批小分子的 FDA 适应证、年龄/严重度、标签 effectiveTime 均逐份提取；未用 FDA 状态替代 EMA/NMPA。
- ACG 2025 UC：budesonide MMX 用于诱导、**不推荐维持**；ozanimod/etrasimod、tofacitinib、UPA 用于中重度 UC；5-ASA 用于轻中度 UC。
- ACG 2025 CD：mesalamine **强烈不推荐**用于轻中度腔内 CD；budesonide 9 mg 用于回肠/回盲部轻中度诱导、**不推荐维持**；UPA 用于中重度 CD。
- 保留阴性/矛盾证据：curcumin 2026 RCT 无显著缓解率差异；curcumin Meta I²=80%；dietary polyphenol Meta 明确 CD 证据不足。

---

## 5. 分子库构建

- 13 个候选：mesalamine、budesonide、upadacitinib、tofacitinib、ozanimod、etrasimod、curcumin、berberine、quercetin、resveratrol、EGCG、sulforaphane、urolithin A。
- 12 个新分子由 PubChem 身份 + RDKit 构建；UPA 复用 V8/V10 的 SDF/JSON，**未重新生成不兼容结构**。
- 14 个建模微观态 × 5 个 MMFF94s 低能构象 = 70 条构象记录（UPA 3 态另计，未在本目录重生成）。
- 参数：ETKDGv3、单线程、每态固定种子（基值 20261124）、MMFF94s 气相、最多 1000 次迭代、10 kcal/mol 窗内保留 5 个。
- 方向性尺寸：2,000 个球面方向的 vdW 包络宽度；**不是动力学直径**。

**产物：** `03_UPA分子研究/候选活性小分子库/`（SDF、化学身份、描述符、构象/尺寸、参数 JSON）。

---

## 6. 多载荷 MOF-808 几何筛选

- 宿主：V10 过化学门控的 7 个 Yang 2021 pristine 周期模型（I、II、V、VIII、XI、XV、XVI）。
- 客体：6 个分子/8 个微观态（5-ASA 中性/阴离子、budesonide、curcumin、berberine、quercetin 中性/阴离子、resveratrol）。
- 静态：每模型/每态 150 次；半径缩放 0.90/1.00/1.10；周期最小像碰撞；共 **8,400 条**姿态记录。
- 路径：8×8×8 网格、12 个四面体取向、15°/0.50 Å 插值；**56 条**路径记录。
- 结果：**11 条 `PATH_FOUND_GRID_APPROXIMATION`，45 条 `NOT_FOUND_UNDER_MODEL_AND_SAMPLING`**。
- 有内部路径的载荷/模型：5-ASA（I；阴离子 I/VIII）、budesonide（VIII/XVI）、quercetin（II；阴离子 I/XV）、resveratrol（XI）、berberine（I/XVI）；curcumin 无。
- **所有结果仅 `MODEL_ONLY_GEOMETRY`**；不是载药、吸附、扩散或外表面进入。

**产物：** `05_载药计算/多候选载荷筛选/V11_MOF808多载荷几何_run01/`。

---

## 7. 表格与报告

六张核心 CSV + 两份报告 + 三个 README + 09 增量分层文件，均在新目录，未覆盖 V10：

- `candidate_payload_master.csv`（13 行）
- `candidate_evidence_matrix.csv`（32 行）
- `clinical_trial_extraction.csv`（15 行 × 32 字段）
- `molecular_properties.csv`（13 行）
- `mof_payload_compatibility.csv`（8 行）
- `source_registry.csv`（47 行）
- `candidate_payload_screening_report.md`
- `evidence_gaps_and_future_data_requirements.md`
- `09_候选材料筛选/V11_载荷候选与载体适配证据分层.md`

---

## 8. 失败、修复与未采用路径（真实记录）

| # | 事件 | 退出码/表现 | 处置 |
|---:|---|---|---|
| 1 | 首次外部抓取脚本把多次 `pubmed_esummary` 写到同一文件名 | exit 1：`refusing to overwrite changed frozen file` | 改为按查询 tag 命名；失败文件移入 `raw/_superseded/`，未删除 |
| 2 | NCBI E-utilities 连接被远端关闭 | exit 1：`RemoteDisconnected` | 增加 4 次重试与退避；后续成功 |
| 3 | Europe PMC `resultType=core` 超时 | exit 1：`TimeoutError` | 改用 `resultType=lite`、120 s 超时、3 次重试；成功 |
| 4 | budesonide DR 标签首次下载截断（150,869 B，XML line 1831 解析失败） | XML parse error | 移入 `raw/_superseded/` 并以 `curl.exe --retry 3` 重下（190,906 B，解析通过） |
| 5 | 首版构象 SDF 属性块缺空行，RDKit 报 `Problems encountered parsing data fields` | 运行仍完成，但属性不可靠 | 修正 SDF 属性块；将 `V11_MOF808多载荷几何_run01` 移入 `.tmp/.../superseded_geometry_run01_malformed_sdf_properties`；重新生成分子库并重跑几何 |
| 6 | `Descriptors.QED` 不存在 | exit 1：`AttributeError` | 改用 `rdkit.Chem.QED.qed` |
| 7 | 身份 CSV 的 fieldnames 由首行决定，UPA 额外字段导致 `ValueError` | exit 1 | 改为 union fieldnames；重跑成功 |
| 8 | Uceris 初次检索命中直肠泡沫而非口服片 | 非错误，但对象不对 | 显式下载 Uceris 片（setid 92cbb…）与 budesonide DR 胶囊（3a18d5a7…）；泡沫标签保留但未用于表格 |

**未采用/未访问：**

- EMA、NMPA 官方数据库：未访问，未核验；相关字段为 `NOT_VERIFIED_THIS_PHASE`。
- budesonide CORE、mesalamine ASCEND、tofacitinib/ozanimod/etrasimod 的付费全文：仅摘要，标记 `ABSTRACT_ONLY`。
- ChEMBL/靶点数据库：未系统提取；`molecular_properties.csv` 不含 ChEMBL ID。
- 未安装/升级任何依赖；使用项目既有 RDKit 2026.09.1、Gemmi 0.7.5、NumPy 2.5.4。

---

## 9. 测试与回归

命令：

```powershell
$env:PYTHONPATH = (Resolve-Path '.\07_科研代码\environments\python-3.12.10-site-packages').Path + ';' + (Resolve-Path '.\07_科研代码\src').Path + ';' + (Resolve-Path '.\07_科研代码\scripts').Path + ';' + (Resolve-Path '.\07_科研代码\tests\fixtures\zeopp_edi').Path
python -m unittest discover -s '.\07_科研代码\tests' -p 'test_*.py'
```

结果：**Ran 92 tests in 29.203s; OK (skipped=1); exit code 0**。  
跳过项：`test_safe_builder_output_matches_existing_workbooks`（需设置 `WORKBOOK_EXPORT_OUTPUT_DIR`），与 V10 基线一致。

日志：`.tmp/runs/2026-11-24/phase11_candidate_payload_screening/phase11_full_tests_stderr.log`（SHA-256 `256261b80166a856a6336f65e0d59d16d28e380ef10788f77b96f45f658edbce`）。

> 说明：unittest 把进度写入 stderr，PowerShell 会显示 `NativeCommandError` 文本；实际退出码为 0，且汇总为 `OK (skipped=1)`。

**未修改现有 `src/`/`tests/` 逻辑**；只新增 Phase 11 脚本。因此 92 项回归用于确认没有破坏既有管线。

**历史清单核对（如实记录）：** 用 `99_执行报告/V10_成果SHA256_2026-10-25.csv` 逐项复核 1,344 个可定位文件，发现 2 个**本阶段之前已存在**的不匹配：

- `07_科研代码/scripts/create_v10_sha256_index.py`（mtime 2026-10-27 14:35:51）
- `07_科研代码/scripts/generate_v10_reports.py`（mtime 2026-10-27 14:35:51）

这两个脚本的 mtime 晚于 V10 清单日期（2026-10-25），说明 V10 清单是**当时快照**，之后文件被改过；本阶段未触碰这两个文件，也**没有重写 V10 历史清单**。`07_科研代码/README.md` 曾被本阶段临时追加一段 Phase 11 说明，随后已恢复为原字节（23,319 bytes）；其历史哈希不匹配同样属于 2026-10-27 的既有差异。建议另立更正记录，而不是改写 V10 快照。

**导航校验：** `validate_workspace_navigation.py` 报告 9 项缺失链接，全部是既有问题（`90_临时文件/README.md` 与 `2026-10-27` 运行日志），不在 Phase 11 新增目录中。Phase 11 的 8 份 Markdown 用独立相对链接检查，失效链接 **0**。

---

## 10. SHA-256（关键交付物）

完整 144 行清单见 [`Phase11_成果SHA256_2026-11-24.csv`](Phase11_成果SHA256_2026-11-24.csv)。关键文件：

| 文件 | bytes | SHA-256 |
|---|---:|---|
| `05_载药计算/多候选载荷筛选/candidate_payload_master.csv` | 14,606 | `fd62cfe775bf4f0d96739ccb7676ef09ddc15a2fba1825d2ea5f9ea701b6127d` |
| `.../candidate_evidence_matrix.csv` | 9,512 | `34069d0f45f3abd3db581d5c90c60eb3eb5692b43fbb6dd9ab442fff83be7acb` |
| `.../clinical_trial_extraction.csv` | 14,041 | `1b7cda8d541135bc576aafe71d0fe853457a2a48516fd3fa4cd4728e95fcf5d2` |
| `.../molecular_properties.csv` | 8,821 | `16abc69b56f0729b54edc2e0c8683d3a7e5dd0fd37dcf9f434bc5412f57fc848` |
| `.../mof_payload_compatibility.csv` | 8,146 | `332f16e401bb0cf38d903e5f9751e8137b676ffe167e8190d3fcf62fc730711e` |
| `.../source_registry.csv` | 21,515 | `913cdb51d46e699df0b74d1469703f436394ee743a0a523c7151c699261661c3` |
| `.../candidate_payload_screening_report.md` | 28,721 | `7bd7a18fd931d422515704ef3843ab6ec55fd3e2cfb1a914f67c58004f3ad9b8` |
| `.../V11_MOF808多载荷几何_run01/V11_multi_payload_geometry.json` | 326,520 | `2c2de386c1dbd8b67c2b9132028448711a5c17acfd14760c9c0dc8ac97da7119` |

> 本报告自身也登记在清单中（`99_执行报告/Phase11_候选IBD小分子筛选执行报告.md`），其 SHA-256 以清单末次记录为准；若报告再修改，需重新生成清单。

---

## 11. 结论边界（再次明确）

1. 本阶段**没有**本项目载药/释放/稳定性/细胞/动物数据；所有“载药/释放/疗效”数字均来自外部文献或标签。
2. 5-ASA 在 MOF-808 中几何最容易，但克级日剂量使载体质量经济性成为主要问题；它是**基准**，不是先导。
3. Budesonide 是下一轮最值得做的载荷，但 UC 仅诱导、CD 维持仅限标签 3 个月且指南反对维持；不能写成通用维持治疗。
4. Curcumin 的临床证据不一致；其 CUR-Zn-MOF 是**配体路线**，不是孔内客体。
5. Quercetin 的 CD-MOF 先例使用 **TPP 偶联物**，不是游离 quercetin；且仅有临床前证据。
6. UPA 的盒装警告不能因载体而被“推断降低”；需要 PK/安全研究。
7. γ-CD-K 的相/客体问题未解决，不做定量孔容/载药排序。
8. 静态命中率不是载药概率；周期内部路径不是外表面进入或扩散。
9. EMA/NMPA 状态未核验；不得用 FDA 标签替代。
10. 动物研究维持 NO-GO。

---

## 12. 复现入口

```powershell
$env:PYTHONPATH = (Resolve-Path '.\07_科研代码\environments\python-3.12.10-site-packages').Path + ';' + (Resolve-Path '.\07_科研代码\src').Path + ';' + (Resolve-Path '.\07_科研代码\scripts').Path
python '.\07_科研代码\scripts\fetch_phase11_external_sources.py' --outdir '.\.tmp\runs\2026-11-24\phase11_candidate_payload_screening'
python '.\07_科研代码\scripts\parse_phase11_labels.py' --rawdir '.\.tmp\runs\2026-11-24\phase11_candidate_payload_screening\raw' --out '.\.tmp\runs\2026-11-24\phase11_candidate_payload_screening\parsed\labels.json'
python '.\07_科研代码\scripts\build_phase11_payload_dataset.py' --rawdir '.\.tmp\runs\2026-11-24\phase11_candidate_payload_screening\raw' --n-conformers 60 --keep-per-state 5 --seed 20261124
python '.\07_科研代码\scripts\sample_payloads_v11_multimodel_geometry.py' --models I II V VIII XI XV XVI --trials-per-state 150 --seed 20261124
python '.\07_科研代码\scripts\build_phase11_tables.py'
python '.\07_科研代码\scripts\build_phase11_manifest.py'
```

**临时缓存/失败运行：** `.tmp/runs/2026-11-24/phase11_candidate_payload_screening/`（含 `raw/_superseded/`、`superseded_geometry_run01_malformed_sdf_properties/`）。未永久删除。
