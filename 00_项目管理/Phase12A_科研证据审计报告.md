# Phase 12A 科研证据审计报告

**执行日期：** 2026-12-07（Asia/Shanghai）  
**阶段性质：** 只读审计 + 有原始数据可直接验证的派生表修订；**没有开展湿实验，没有安装/升级依赖，没有 Git commit/push。**  
**审计对象：** V1—V11 已有科研证据、V9—V11 计算方法、Phase 11 多载荷筛选、现有代码与测试、外部资料缺口。  
**总体状态：** `AUDIT_COMPLETE_WITH_OPEN_GAPS`。已有计算在“模型层”大体可复现；UPA 专属文献语料已定位到 `01_科研文献/UPA文献索引/`（17/19 PDF、18/18 MD，SHA 匹配），FDA ClinPharm、Ohshima 2026、Pan 2025 已补入 `Phase12_补充资料/` 并 SHA 验证；V9 路径标签语义过宽、V10 敏感性表列错位（已修订）、budesonide 官能团文字错误（已出勘误），且没有任何本项目湿实验数据。

---

## 0. 一句话结论

1. **真正可靠的是“模型层几何”**：Yang 2021 的 15/18 个 pristine MOF-808 理论模型 Zeo++ 结果，能从原始 `.res/.sa/.vol` 逐项复算并与 CSV 对齐；15/15 模型的所有原始输出 SHA-256 匹配。
2. **仍然只是理论模型的是**：MOF-808 的孔径/表面积/孔容、UPA 与多载荷的静态姿态/周期内部路径、γ-CD-K 的拓扑与孔道、所有“载体适配”结论。它们不是批次、载药、释放、稳定性、细胞或动物证据。
3. **确有算法/数据质量问题**：V9 的 `GEOMETRIC_PATH_IN_MODEL` 判据是“最大可及连通分量跨度 >2 Å”，不是“穿过孔窗/到达对侧”；V10 敏感性表把 ASA/AV 交错写入却按分列读取；budesonide 被误标“酯”；UPA 语料已重定位到 `01_科研文献/UPA文献索引/`，FDA ClinPharm 已补，仅剩可选 PSG。
4. **能仅靠现有数据修复的**：V10 敏感性表（已修复）、budesonide 官能团勘误（已记录）、README/导航指向（已更新）、V9/V10 差异说明（本报告）。
5. **需要新增文献/数据的**：UPA PBPK/关键监管与方法学全文（FDA ClinPharm、Ohshima 2026、Pan 2025 已入库；Riad/Favaron/PSG 等仍需补）、MOF-808 液相 MC 与力场方法、Zr6 节点 DFT 簇模型、鞣花酸 UC/MOF 证据、IBD 公共组学 processed matrix、MOF 数据库元数据。
6. **必须等湿实验的**：真实载药量/包封率、释放、GI 稳定性、Zr/BTC 浸出、细胞与动物 PK/疗效。
7. **现阶段可实施的计算**：Zeo++ 几何复核、RDKit 身份/构象、已有硬球几何的重跑与收敛性测试、基于已发表方法的 DFT/MC **方法学预研**。
8. **暂时不应运行的生产级模拟**：以未经验证的 UFF/DREIDING 混合参数做 UPA@MOF-808 MD/PMF、把真空吸附能写成水相自由能、把 GCMC 1 bar 结果写成真实载药量。

---

## 1. 阅读、文件存在性与工作区状态

### 1.1 必读文件

任务指定的 13 份文件均已读取，且均存在：

| # | 文件 | 状态 |
|---:|---|---|
| 1 | `AGENTS.md` | 存在；当前唯一有效规范 |
| 2 | `README.md` | 存在 |
| 3 | `00_项目管理/研究资料导航_2026-10-27.md` | 存在 |
| 4 | `07_科研代码/README.md` | 存在 |
| 5 | `10_最终科研成果/完整研究报告/阶段执行报告_归并版_截至V10.md` | 存在 |
| 6 | `03_UPA分子研究/UPA分子研究_阶段归并版.md` | 存在 |
| 7 | `04_MOF_MCOF/结构文件/MOF候选结构来源与化学审计_阶段归并版.md` | 存在 |
| 8 | `04_MOF_MCOF/孔道分析/MOF孔隙计算和采样复现_阶段归并版.md` | 存在 |
| 9 | `05_载药计算/UPA载药计算与几何研究_阶段归并版.md` | 存在 |
| 10 | `05_载药计算/多候选载荷筛选/candidate_payload_screening_report.md` | 存在 |
| 11 | `05_载药计算/多候选载荷筛选/evidence_gaps_and_future_data_requirements.md` | 存在 |
| 12 | `09_候选材料筛选/候选材料证据和GO_NO_GO_阶段归并版.md` | 存在 |
| 13 | `99_执行报告/Phase11_候选IBD小分子筛选执行报告.md` | 存在 |

**未找到的文件/目录（如实记录）：**

**原 `UPA/` 目录的位置与当前实际状态（2026-12-07 复核）：**

- `UPA/pdf/`、`UPA/md/` 这两个旧路径已不存在；用户说明其内容已移动到 `01_科研文献/UPA文献索引/`。该目录现有 `pdf/` 17 个文件、`md/` 18 个文件。
- 与 `00_项目管理/文件清单.csv` 逐条核对：UPA 记录共 37 项（19 PDF + 18 MD）；**35 项在 `UPA文献索引` 中且 SHA-256 全部匹配**；`211675Orig1s000ClinPharmR.pdf`（FDA ClinPharm 审评）已由用户补入并移动到 `01_科研文献/Phase12_补充资料/PBPK_UPA/web_pages/FDA_2019_211675_ClinPharmR.pdf`（SHA `9511058a…e24`，与 ledger 一致）；**仅 `PSG_211675.pdf` 未定位（可选）**。
- FDA ClinPharm 审评第 8 页 Table 1 已核：pKa 4.7、37 °C 水中 0.2 mg/mL、半水合物 MW 389.38、无水游离碱 380.38、渗透率 11.5×10⁻⁶ cm/s、pH 7.4 分配系数 2.5。此前“pKa/溶解度只能算元数据级”的限制已解除。
- 核对明细：`00_项目管理/Phase12A_UPA文献索引核对.csv`（37 行，含 ledger SHA、实际 SHA、匹配状态）与 `00_项目管理/Phase12A_新增资料迁移账本_2026-12-07.csv`（6 个新文件的 SHA 与回滚路径）。
- 因此，原“UPA 语料整体缺失”的 Critical 判断已被纠正为“已重定位、ClinPharm 已补、仅 PSG 可选”。页级引用仍应以新路径 + SHA 为准，不能继续写旧 `UPA/pdf/...` 路径。
- **20 篇 IBD PDF+MD** 在 `01_科研文献/原始20篇IBD文献/`，与 UPA 语料分开，未混入。
- `AGENT.md`：根目录不存在。已在 `.tmp/清理归档_2026-12-07/AGENT.md` 找到 353 字节兼容占位文件，账本 `00_项目管理/清理归档操作账本_2026-12-07.csv` 记录 2026-12-06T17:07:39Z 归档、SHA-256 `0e087bd5f2d710cdd4fe46c688f0eb100938d80e66ceff4ef2ad3451055a5e7f`、可回滚。其内容明确：“本项目的工作区规范以 `AGENTS.md` 为唯一正文；本文件仅为旧链接与旧习惯保留兼容入口，不承载独立规则；若存在差异，以 `AGENTS.md` 为准。” **当前以 `AGENTS.md` 为准，未发现规则冲突。**

### 1.2 工作区体量与文件分类

对 `00_项目管理`、`01_科研文献`、`02_GitHub工具`、`03_UPA分子研究`、`04_MOF_MCOF`、`05_载药计算`、`06_水凝胶`、`07_科研代码`、`08_实验研究设计`、`09_候选材料筛选`、`10_最终科研成果`、`90_临时文件`、`99_执行报告` 做只读扫描（排除 `node_modules` 与 `__pycache__`）：

| 目录 | 文件数 | 字节 |
|---|---:|---:|
| 00_项目管理 | 40 | 66,006,560 |
| 01_科研文献 | 153 | 425,094,953 |
| 02_GitHub工具 | 733 | 18,605,250 |
| 03_UPA分子研究 | 47 | 559,463 |
| 04_MOF_MCOF | 1,718 | 34,876,672 |
| 05_载药计算 | 109 | 4,766,879 |
| 06_水凝胶 | 1 | 2,867 |
| 07_科研代码 | 16,175 | 1,234,950,528 |
| 08_实验研究设计 | 28 | 2,750,766 |
| 09_候选材料筛选 | 13 | 85,442 |
| 10_最终科研成果 | 3 | 114,184 |
| 90_临时文件 | 1 | 1,186 |
| 99_执行报告 | 19 | 552,391 |
| **合计** | **19,040** | — |

> 上表为 2026-12-07 收尾扫描（含本轮新增交付物、UPA 文献索引 35 个文件，以及用户补入后移位的 FDA/Ohshima/Pan 6 个文件）；与审计开始时的 18,987 个文件相比，增加的是文献副本与文档，不是新的科研计算结果。

分类计数：表格/JSON 497、Markdown 217、PDF 76、结构文件 247、Python 2,827（绝大多数是随项目快照的科学包）、图像 119、压缩包 1,553、其他 13,480。`07_科研代码` 的 1.23 GB 主要是 `environments/python-3.12.10-site-packages/` 与 `legacy-cygwin-runtime/`，属于可移植运行时，不是科研数据异常。

**按主题的补充盘点：**

- `02_GitHub工具/`（733 个文件，18.6 MB）：参考软件、Zeo++-LSMO 上游源码、许可证、工具评估日志；是方法学来源，不是本项目实测数据。
- `06_水凝胶/`（1 个文件）：`MOF_UPA_海藻酸盐复合兼容性研究.md`；**没有**水凝胶配方、溶胀/释放数据或模型。
- `08_实验研究设计/`（28 个文件，2.75 MB）：V8 预注册、最小判别实验包、空白工作簿/模板、DOE；全部 `DESIGN_ONLY`，无真实响应。
- `10_最终科研成果/`（3 个文件）：阶段归并版主报告；不是新的实验数据。
- `99_执行报告/`（19 个文件）：V1—V11 历史报告与阶段 SHA 快照；本阶段未改写。
- **重复内容核对：** 按 ≥100 KB 的 PDF/CIF/ZIP/XLSX 做 SHA 分组，得到 4 组重复：EHU-30 源 CIF 的 5 份运行副本、CCDC 1967053/54/55 在 `V9_导入运行/.../source_artifacts/` 下的 3 份导入副本。它们分别是“运行输入副本”和“导入事件副本”，**不是重复文献**，均保留。
- **失效链接：** 导航 184 条链接中 0 条失效；6 条 archive warning 指向 2026-10-27 `.tmp` 验收文件，属于历史记录引用，不影响当前主入口。


**Git 状态提示（不涉及证据内容）：** `git status` 显示 1,194 个文件“已修改”，但 `git diff --ignore-cr-at-eol` 显示真实内容差异为 **0**，即全部是 CRLF/LF 行尾差异。该现象来自工作区检出行尾设置，不是本轮修改，也不改变任何 SHA-256（对文件字节有影响，但对历史清单不应重写；历史清单是当时快照）。

### 1.3 本轮真实运行的检查

| 检查 | 命令 | 结果 |
|---|---|---|
| 可移植性 | `python 07_科研代码/scripts/check_portability.py` | `PASS=11 WARN=0 FAIL=0`，退出码 0 |
| 导航 | `python 07_科研代码/scripts/validate_workspace_navigation.py` | 168 条链接，issues 0，archive warnings 6；退出码 0 |
| 全量测试（第一次） | `python -m unittest discover -s 07_科研代码/tests -p "test_*.py" -v` | Ran 92，1 error，1 skip；退出码 1（临时目录清理时 WinError 32） |
| 全量测试（第二次） | 同上 | 同样 1 error（不同的临时目录名），说明是外部文件锁，不是随机逻辑失败 |
| 除 workbook 模块外 8 个模块 | 显式列出 8 个 test 文件 | **Ran 88，OK**，退出码 0 |
| workbook 模块单独 | `test_workbook_reexport.py` | **Ran 4，OK（skipped=1）**，退出码 0 |

**测试失败的准确解释：** 失败发生在 `tempfile.TemporaryDirectory.__exit__` 删除 `.tmp/runs/2026-10-27/test_workbook_reexport/...` 下的 xlsx 副本时，Windows 报“另一个程序正在使用此文件”（WinError 32）。断言本身已经全部执行并通过。`.tmp` 位于同步盘，BaiduSync/杀毒软件会对新生成的 xlsx 短暂加锁。**这不是科学门控失败，也不是测试逻辑失败；但它意味着“单进程全量 92 项一次跑通”的基线在当前同步盘上不可稳定复现。** 处理建议：把测试临时根移出同步盘，或在 Phase 12B 的 CI 中排除 `.tmp` 扫描；不得为了通过而删除测试或放宽断言。

---

## 2. 现有科研证据总账（A—I）

| 类别 | 内容 | 主要位置 | 数量/状态 |
|---|---|---|---|
| **A 原始文献与官方数据库** | 20 篇 IBD 论文 PDF+MD；UPA 文献索引 17 PDF + 18 MD（35/37 ledger 项，SHA 全匹配）；FDA ClinPharm 审评（1 PDF，p.8 已核）；Ohshima 2026（PDF+MD）；Pan 2025（PDF+36 页 SI+MD）；37 个唯一 DOI（Crossref 全部可解析、题名匹配）；16 个 Phase 11 PMID（Europe PMC 全部可解析、题名/DOI 匹配）；7 份 FDA/DailyMed SPL；2 份 ACG 2025 摘要页；4 篇 PMC 开放全文；13 个 PubChem 属性 JSON；Yang 2021 主文+SI；Hsieh 2026 主文+SI；Bůžek 2024；Si 2025；Liang 2026；Zhao 2025；Krūkle-Bērziņa 2020 | `01_科研文献/`、`01_科研文献/UPA文献索引/`、`01_科研文献/Phase12_补充资料/` | 大体完整；**仅 PSG_211675.pdf 未定位（可选）** |
| **B 原始晶体/分子结构** | Yang 2021 27 个 CIF（18 pristine + 9 sulfated）；CCDC 1967053/54/55；COD 4121463、1871192、1516287、7123330、7111973；UPA 3 态 SDF；13 候选分子 SDF | `04_MOF_MCOF/结构文件/`、`03_UPA分子研究/` | 原件与 SHA 多数已登记；CCDC 1967053 身份冲突未解 |
| **C 可复现真实计算输出** | V6—V10 Zeo++ 原始 `.res/.chan/.sa/.vol/.psd`、命令/退出码/stderr、JSON/CSV；V9/V10 UPA 姿态与路径 JSON/CSV/SDF；Phase 11 8,400 条姿态 CSV、56 条路径 JSON、56 个 best-pose SDF | `04_MOF_MCOF/孔道分析/`、`05_载药计算/` | 本轮验证：15/15 模型数值与 SHA 均匹配 |
| **D 理论模型与派生结果** | Di/Df/Dif、ASA、AV、通道维数、PSD；UPA/多载荷静态命中与路径；候选适配矩阵；端基分组统计 | 同上 | 均为模型层；**不是批次/载药/释放证据** |
| **E 代码、环境、测试** | `src/`、`scripts/`、`tests/`、`configs/`、`environments/`；Python 3.12.10 科学包快照；Zeo++-LSMO runtime；92 项测试 | `07_科研代码/` | 环境可移植；测试见 §5 |
| **F 文献汇总、报告、决策** | 8 份阶段归并版；Phase 11 六张核心 CSV；GO/NO-GO；V8 预注册；Phase 11 报告 | `00_项目管理/`、`05_载药计算/`、`09_候选材料筛选/`、`10_最终科研成果/` | 叙述性资料完整；FDA ClinPharm 已补，仅 PSG 可选 |
| **G 预注册与空白模板** | V8 第一批 UPA 实验预注册与否证矩阵、最小判别实验包、空白工作簿、DOE 模板 | `08_实验研究设计/` | `DESIGN_ONLY`；无真实响应 |
| **H 合成夹具/模拟数据** | `tests/fixtures/`、`SYNTHETIC_TEST_ONLY`、V6 合成 E2E、工作簿公式夹具 | `07_科研代码/tests/` | 仅测试；不得当作实验数据 |
| **I 缺失/无法验证** | PSG_211675.pdf（可选）；Hsieh 原始数据（作者不共享）；CCDC 1967053 refcode/相名；budesonide 22R/22S 单一差向异构体假设；V9 路径语义；Phase 11 部分付费全文（CORE/ASCEND 等仅摘要） | — | 见 §7、§8 |

**去重结论：** 同一论文的 PDF 与 Markdown 只算一篇；`source_registry.csv` 47 行中 37 个 DOI 无重复、16 个 PMID 无重复；20 篇 IBD PDF 与 20 份 MD 为同一批文献的两种格式，不是 40 篇。

---

## 3. 关键结论 → 证据链

| # | 结论 | 原始来源 | 输入 | 脚本 | 关键参数 | 原始输出 | 当前报告 | 状态 |
|---:|---|---|---|---|---|---|---|---|
| 1 | 15/18 个 Yang 2021 pristine MOF-808 模型完成 Zeo++ | Yang 2021, DOI 10.1039/D1MA00330E；SI ZIP SHA `2b296d…1053` | 18 个 pristine CIF | `run_v10_yang_zeopp_high_batch.py` | 1.2 Å 主探针；100,000 面积点/原子、200,000 体积点/胞、20,000 PSD 点/胞；H 1.09/C 1.70/O 1.52/Zr 2.00 Å；Zeo++ commit `e4bb4db…`；binary SHA `1d07f47…` | `.res/.sa/.vol/.chan/.psd` + `zeopp_result.json` | V10 报告、主比较 CSV | **PASS_VERIFIED**：15/15 数值与 SHA 匹配 |
| 2 | VI/VII/XVIII 被门控阻断 | 同上 + Table S1 | 3 个 CIF | `run_v10_yang_audit.py` | 组成/甲酸根连通/孔水计数 | audit JSON/CSV | V10 报告 | **PASS_CONSISTENT**；空值不是 0 |
| 3 | Model I V9→V10 同参回归 | V9 Zeo++ run | Model I CIF | `run_v10_yang_zeopp_high_batch.py` | 同上 | 原始输出 | 回归表 | **PASS**：Di/Df/Dif 18.69382/11.61867/18.62780 Å；ASA 1956.19；AV 0.657563 |
| 4 | UPA 3 个建模微观态 | PubChem CID 58557659 | 中性 SMILES | `upa_advanced_conformers.py` | ETKDGv3；MMFF94s；100/态；seed 20261023；10 kcal/mol 窗 | CSV/SDF/JSON | UPA 高级构象报告 | **PASS**（模型层）；15 条 SDF 记录 |
| 5 | V9 Model I 三态“有路径” | V9 JSON | 5 构象/态 | `sample_upa_v9_periodic_geometry.py` | 8×8×8；固定取向；0.50 Å 插值；seed 2026102501；200/态 | `upa_v9_geometry_summary.json` | V9 报告 | **TRACEABILITY_COMPLETE / INTERPRETATION_OVERSTATED**：判据为跨度 >2 Å |
| 6 | V10 7 模型 49 条路径、4 条找到 | V10 JSON/CSV | 7 模型 | `sample_upa_v10_multimodel_geometry.py` | 8×8×8；12 个四面体取向；15° 旋转边；0.50 Å 平移；target=start+0.5a | JSON/CSV/SDF | V10 报告 | **PASS_MODEL_ONLY**；Model I 0/7 |
| 7 | Phase 11 8,400 姿态、56 路径、11 找到 | 13 候选分子库 | 8 微观态 SDF | `sample_payloads_v11_multimodel_geometry.py` | 150/态/模型；8×8×8；12 取向；seed 20261124 | CSV/JSON/SDF | Phase 11 报告 | **PASS**：计数与命中完全一致 |
| 8 | γ-CD-K 54/55 有八葡萄糖环 | CCDC 1967054/55 | CIF | `audit_v10_ccdc_gamma_cd.py` | 全占位 C/O；≤1.75 Å 报告键；3×3×3 周期图 | JSON | V10 CCDC 报告 | **PASS**（拓扑）；**1967053 PENDING** |
| 9 | MOF-808 在 PBS/碳酸盐中失稳 | Hsieh 2026 主文+SI | 本地 PDF | 无（文献） | 50 mg/40 mL；0.1 M；2 h；室温 | 论文图/表 | V4/V8/V9/V10 稳定性段 | **PASS_PRIMARY_LOCAL**；原始数据不共享 |
| 10 | Budesonide 官能团 | SDF + FDA 标签 | 分子图 | RDKit SMARTS | 酯/缩醛/酮/羟基 | 审计 JSON | Phase 11 §8.3 | **ERROR_TEXT**：无酯；已出勘误 |
| 11 | UPA pKa 4.7、溶解度 0.2 mg/mL、HPLC 条件 | FDA 审评、Kashid 2025 | Kashid PDF 已定位（`01_科研文献/UPA文献索引/pdf/`，SHA 匹配）；FDA ClinPharm PDF 已定位（`Phase12_补充资料/PBPK_UPA/web_pages/`，p.8 Table 1） | 无 | — | — | UPA 报告/V8 | **PASS**：pKa 4.7、0.2 mg/mL、半水合物 MW 389.38 已核；Kashid 条件可核 |

**判定规则：** 第 1—4、6—9、11 条可建立完整链；第 5 条链完整但解释需改写；第 10 条是文字错误。

---

## 4. V9—V11 计算方法学一致性审计

### 4.1 MOF-808 结构与孔道（优先级最高）

- **18 个模型：** Yang 2021 SI ZIP 内 27 个 CIF，其中 `01 periodic MOF-808 models/` 18 个 pristine、`02 periodic S-MOF-808 models/` 9 个 sulfated。18 个 pristine 必须逐模型登记；**不能把 sulfated 与 pristine 合并**。
- **15/18 通过：** I、II、III、IV、V、VIII、IX、X、XI、XII、XIII、XIV、XV、XVI、XVII。
- **3 个阻断：**
  - VI：Table S1 推导原子数 320 vs CIF 316（多 4 个 H）。
  - VII：Table S1 的 κ1-formate 与 CIF 周期几何诊断（22 κ1 + 1 κ2 + 1 μ2）不一致。
  - XVIII：Table S1 无孔水而 CIF 有 10 个 unbound H₂O；组成与孔水均不匹配。
  - **未补氢、未删水、未猜修复**；空值不是 0。
- **7 个代表模型：** I（μ2-formate 基线）、II（混合端基）、V（μ2 + hydroxo/aqua）、VIII（κ2 且高 Df）、XI（μ2 + 保留孔水）、XV（κ1 + aqua）、XVI（aqua/hydroxo + 孔水，AV 低端）。这是化学分层，不是“只挑最大孔径”。
- **参数：** Zeo++-LSMO commit `e4bb4db054bd3a8b11f1075e4bc48ae73bc22ba9`；`network.exe` SHA-256 `1d07f47fe0dafbe0ed936d2b8526d4f7adcb64ccb689a7aab9d0c51d67769663`；半径 H 1.09、C 1.70、O 1.52、Zr 2.00 Å；1.2 Å 主探针；100,000 面积点/原子、200,000 体积点/胞、20,000 PSD 点/胞；1.0/1.5 Å 敏感性 10,000/20,000。MC 单次估计不是置信区间；CLI 不暴露种子。
- **Di/Df/Dif：** 项目定义 `Di`=最大内含球（LCD）、`Df`=最大自由球（项目 PLD 别名）、`Dif`=自由球路径上的最大内含球，三列独立保留。**这是项目约定，不是实验 PLD**；报告必须同时写定义。
- **数值范围（15 个模型）：** Di 16.79852–18.69993 Å；Df 11.47231–13.34253 Å；Dif 16.79852–18.69993 Å；ASA 1652.09–2054.06 m²/g；AV 0.52759–0.681794 cm³/g。与 README/归并版中的四舍五入范围一致。
- **原始输出核验：** 15/15 模型的 `.res` Di/Df/Dif、`.sa` ASA、`.vol` AV 与 CSV 在 1e-5/0.02 容差内一致；15/15 模型的全部原始输出 SHA-256 与 CSV 登记值一致；binary SHA 与 commit 一致。**这是本阶段最强的可复现证据。**
- **单位/晶胞：** 三斜原胞与 Table S1 平均立方晶胞是四倍体积关系；不能逐列相减。质量归一使用 CIF 实际每胞组成，孔水保留并计入质量。
- **不同模型不能因都叫 MOF-808 就合并：** 端基、孔水、甲酸根拓扑、晶胞体积不同；15 个模型是 15 个不同理论结构，不是 15 次重复测量。

#### 4.1.1 CIF/accession、晶胞与来源核验

| 结构/编号 | 本地文件 | SHA-256 状态 | 身份/晶胞 | 备注 |
|---|---|---|---|---|
| Yang 2021 pristine I—XVIII | `04_MOF_MCOF/结构文件/V9_来源派生结构/Yang2021_SI原始CIF/SI-structures/01 periodic MOF-808 models/` | 登记在 `V9_Yang2021_MOF808周期模型清单.csv`；ZIP 容器 SHA `2b296d…1053` | P1 三斜；约 25 Å 原胞；24 Zr/胞 | 18 个 pristine；9 个 sulfated 另列，不合并 |
| Yang 2021 sulfated A—J | 同上 `02 periodic S-MOF-808 models/` | 同上 | P1 | 9 个；不是 pristine 目标 |
| CCDC 1967053 | `04_MOF_MCOF/结构文件/用户补充原始结构/1967053.cif` | 实际 SHA = 登记 `20e75d…7d50` | `mof23ktol`；I222；15 个部分占位 | refcode/相名冲突：CCDC 页面 ZUGDAJ + “α-cyclodextrin”，论文相为 ε·tol；**PENDING** |
| CCDC 1967054 | `.../1967054.cif` | 实际 SHA = 登记 `06696c…a26ba` | `232`；I222；坐标有序；SQUEEZE | ε 候选相；八葡萄糖拓扑通过 |
| CCDC 1967055 | `.../1967055.cif` | 实际 SHA = 登记 `a84360…67c02` | `23ke`；I4；坐标有序；SQUEEZE | δ 候选相；八葡萄糖拓扑通过 |
| CCDC 1871192 | `04_MOF_MCOF/结构文件/CIF/external_raw/MOF-808_CCDC-1871192_Nature-2019_original.cif` | SHA `f8cfca…42dd` | Fd-3m；a=35.1364 Å；16 个部分占位/无序组 1–8 | 孔计算 REJECT；保留原件 |
| COD 4121463 | `04_MOF_MCOF/结构文件/CIF/MOF-808_COD-4121463.cif` | SHA `d114ab…5da7` | Fd-3m；a=35.0764 Å；19/25 部分占位 | 只作语法/晶胞诊断；不作孔计算 |
| COD 1516287（MOF-5） | `04_MOF_MCOF/结构文件/新获原始文献结构/MOF-5_COD-1516287_280K_original.cif` | SHA `4da880…e2bd` | Fm-3m；a=25.8247 Å；全占位 | 仅方法学回归，不是候选 |
| COD 7123330（EHU-30） | 本地 CIF | 已登记 | — | 缺 μ3-OH 氢；孔隙数值撤销 |
| COD 7111973（ZIF-8） | 本地 CIF | 已登记 | — | 3 个部分占位；拒绝 |

**格式修复的来源边界：** Model IV、VI、XIII 的源 CIF 坐标行有六列值但只声明五个 `_atom_site` 列；V9 只在**派生计算副本**中补了 `_atom_site_occupancy` 列名（第六值均为 1.000/1.0000），坐标/元素/氢/分数位点逐值不变；原始 ZIP 未改写。这一点必须在任何复用中保留说明，不能把派生副本当作原始沉积件。

**单位：** 所有 CIF 坐标与晶胞为 Å/度；Zeo++ `.res` 的 Di/Df/Dif 为 Å；ASA 原始为 Å²/胞，报告同时给 m²/g（按实际整胞组成归一）；AV 原始为 Å³/胞，报告同时给 cm³/g 与体积分数。**不同模型的晶胞体积/质量不同，不能直接比较“每胞”数值而不归一。**

### 4.2 V9 与 V10 UPA 几何算法

| 维度 | V9 | V10 | 是否改变解释 |
|---|---|---|---|
| 分子 SDF | `UPA_3_modeled_protomers_low_energy_MMFF94s.sdf`，SHA `875653de…eb6d` | 同一 SDF，同一 SHA | 否 |
| 微观态 | neutral、N9+、N17+ | 同 | 否 |
| 构象生成 | ETKDGv3/MMFF94s，seed 20261023，100/态，10 kcal/mol 窗 | 复用，不重生成 | 否 |
| 原子半径 | 宿主 H 1.09/C 1.70/O 1.52/Zr 2.00；客体 H 1.09/C 1.70/N 1.55/O 1.52/F 1.47 | 同 | 否 |
| 静态采样 | 200/态；5 构象/态；均匀随机 + 随机单位四元数；seed 2026102501 | 200/态/模型；同；seed 2026102501 + 10,000×模型序号 | 否 |
| 路径网格 | 8×8×8 | 8×8×8 | 否 |
| 取向 | **固定为最佳静态姿态取向；路径中不旋转** | **12 个四面体固有旋转；旋转边 ≤15°** | **是** |
| 平移边插值 | 0.50 Å | 0.50 Å | 否 |
| 起点 | 最大可及连通分量的任一点 | 最佳采样姿态附近 27 个网格中心 | 是 |
| 终点/成功判据 | 分量内最远点；**跨度 >2.0 Å 即标 `GEOMETRIC_PATH_IN_MODEL`** | **target = start + 0.5a（对侧半胞）**；到达才标 `PATH_FOUND_GRID_APPROXIMATION` | **是，根本不同** |
| 结果 | 3/3 找到 | Model I 0/7；全 7 模型 4/49 | 由算法差异解释 |

**结论：**

1. V9 的“路径”实际上是**同一可及分量内的连通跨度**，不是“从孔窗一侧到另一侧”，更不是“从晶体外表面进入”。V9 报告虽写“周期内路径”，但标签 `GEOMETRIC_PATH_IN_MODEL` 仍会被读者理解为“穿过模型”。**必须降级表述为 `ACCESSIBLE_COMPONENT_SPAN_GT_2A` 或类似，不得与 V10 的 `PATH_FOUND_GRID_APPROXIMATION` 合并。**
2. V10 的判据更严格、语义更接近“周期内部对侧连通”，但仍不是外表面进入、扩散或自由能；`NOT_FOUND_UNDER_MODEL_AND_SAMPLING` 不是“不存在通路”。
3. 两者差异**不改变**“UPA 在 MOF-808 中的真实载药/扩散未知”这一结论；它改变的是“V9 曾报告 3 条路径”这一表述的可信度。V9 历史报告不得重写，但后续引用必须加方法标签。
4. 统一建议（Phase 12B）：以 V10 的 target/orientation 定义为基线；增加网格 6/8/10、角度 30/15/10°、半径 0.95/1.00/1.05 的收敛性测试；若要做“孔口进入”，必须建立有限晶面/外部储库，而不是继续用周期胞内路径。

### 4.3 Phase 11 多载荷筛选

- **13 个候选身份：** mesalamine、budesonide、upadacitinib、tofacitinib、ozanimod、etrasimod、curcumin、berberine、quercetin、resveratrol、EGCG、sulforaphane、urolithin A。`candidate_payload_master.csv` 13 行；`candidate_evidence_matrix.csv` 32 行；`clinical_trial_extraction.csv` 15 行；`source_registry.csv` 47 行。
- **14 个建模微观态：** 13 个候选 + mesalamine 的 neutral/carboxylate + quercetin 的 neutral/7-phenolate = 14；`候选分子构象与方向尺寸.csv` 70 行 = 14×5，确认。
- **8 个载荷微观态：** 6 个分子（mesalamine×2、budesonide、curcumin、berberine、quercetin×2、resveratrol）= 8；UPA 复用 V10，未重复跑。
- **7 个 MOF-808 模型：** I、II、V、VIII、XI、XV、XVI。
- **8,400 次静态姿态：** 8×7×150 = 8,400，CSV 行数确认。
- **56 条路径：** 8×7 = 56，JSON `path_records` 确认；11 `PATH_FOUND_GRID_APPROXIMATION` / 45 `NOT_FOUND_UNDER_MODEL_AND_SAMPLING`。
- **静态命中一致性：** 各态 1.00 半径无碰撞数（226/222/47/31/92/77/103/54，合计 852）与 `mof_payload_compatibility.csv` 逐项一致。
- **决策 5/3/5：** INCLUDE = budesonide、UPA、curcumin、quercetin、mesalamine；HOLD = berberine、resveratrol、etrasimod；EXCLUDE = tofacitinib、ozanimod、EGCG、sulforaphane、urolithin A。决策依据是监管/临床证据 + 化学/剂量/几何，**不是**几何命中率；报告明确“静态命中不是载药概率”。
- **一致性结论：** 结果矩阵、原始 CSV/JSON、SDF、执行日志在计数与命中上一致；`source_registry` 44 个本地文件 SHA 匹配、3 行无本地文件（设计如此）、0 行路径缺失（Li 2026 已更新到 `UPA文献索引/pdf/`）。**Phase 11 的“筛选体系”可复核；“载体适配”仍是模型层。**

### 4.4 V10 ASA/AV 表格问题（已修复）

- **实际文件：** `04_MOF_MCOF/孔道分析/V10_端基类型与孔道敏感性研究.md`。
- **错误机制：** `generate_v10_reports.py` 第 242 行按 `for k in ("1.0","1.2","1.5") for field in ("ASA_m2_g","AV_cm3_g")` 输出，实际顺序是 `ASA1.0, AV1.0, ASA1.2, AV1.2, ASA1.5, AV1.5`；表头却声明 `ASA1.0, ASA1.2, ASA1.5, AV1.0, AV1.2, AV1.5`。
- **核对：** 15/15 行数值与交错顺序完全吻合；按原表头读取时每行 4 个单元格错位，共 60/90。
- **修订：** 已生成 `V10_MOF808_探针敏感性_ASA_AV修订表_2026-12-07.csv`（SHA `333ce035…1ac3`）和逐行核对 CSV（SHA `3b0bb57b…4b4b`）；记录见 `V10_ASA_AV列错位修订记录_2026-12-07.md`。
- **影响：** 主比较表、端基分组统计、分组图均直接读取主 CSV 的独立列，**结论不变**；只有敏感性表的二次引用受影响。物理方向（ASA 基本不变、AV 随探针增大而下降、三档均 3D）在修订后仍成立。
- **未做：** 没有覆盖历史 Markdown，没有重写 V10 历史 SHA 清单，没有改生成器代码（建议 Phase 12B 修复并加回归测试）。

### 4.5 化学身份与官能团

RDKit 2026.09.1 对 13 个候选的 SDF/CSV 重算（`rdkit_identity_audit.json`）：

- **分子式/InChIKey：** 除微观态阴离子（mesalamine carboxylate、quercetin 7-phenolate）按设计不同外，13 个母体分子的分子式与 InChIKey 均与 `化学身份.csv`/PubChem 记录一致。
- **Budesonide：** **0 个酯基**、1 个缩醛碳、2 个酮、2 个脂肪族羟基；报告 §8.3 的“酯”是错误。FDA 标签明确 budesonide 是 22R/22S 两种差向异构体混合物；建模 SDF 只定义一个缩醛构型（InChIKey `VOVIALXJUBGFJZ-VXKMTNQYSA-N`，PubChem 为 `...KWVAZRHASA-N`）。已出 `Phase12A_勘误_budesonide官能团与微观态.md`。**INCLUDE 决策与金属风险等级不变**，但文字与建模假设必须改。
- **Sulforaphane：** SDF 给亚砜指定了 R 构型，母体 SMILES 未指定；因该分子为 EXCLUDE，影响低，但应在方法中注明“单一亚砜对映体”。
- **TPSA/HBA 来源：** Phase 11 表用的是 PubChem/Cactvs 值（如 quercetin 127、urolithin A 66.8），RDKit 重算为 131.36/70.67；etrasimod HBA 6（PubChem）vs 3（RDKit Lipinski）。**数值不是错误，是算法定义不同；报告应加来源标签，不能混用。**
- **鞣花酸（拟新增）：** PubChem CID 5281855，C14H6O8，MW 302.19，InChIKey `AFSDNFLWKVMVRB-UHFFFAOYSA-N`，XLogP 1.1，TPSA 134，HBD 4，HBA 8，可旋转键 0；是 dilactone + 两个 catechol，**不是** ellagitannin、punicalagin 或 urolithin A。未进入 Phase 11 的 13 候选名单，未建模。

---

## 5. 代码与复现审计

### 5.1 通过项

- 可移植性：11 项 PASS，0 WARN/FAIL；绝对路径扫描 117 个受维护文件未发现盘符路径；无 junction。
- 导航：168 条链接，0 issues；6 条 archive warning 均指向 `.tmp/runs/2026-10-27/...` 下已不存在的文件（历史验收记录引用），不影响当前主入口。
- 除 workbook 模块外 88 项测试全过；workbook 模块 4 项单独全过（1 skip 为设计跳过）。

### 5.2 测试覆盖的边界

- **覆盖到的：** 周期最小像、硬球碰撞、碰撞阈值、无序门控、Zeo++ `.res` 单位、MOF-808 CIF 哈希/位点计数、UPA 公式/立体化学/质子化、构象种子确定性、pH 情景、审计 JSON 完整性、结构导入事件门、质量平衡/LOQ/连续取样、工作簿重导出、EDI 五类输出。
- **未覆盖/不足的：**
  1. 没有“V9 路径判据 vs V10 路径判据”的语义回归测试；因此 V9 的过度标签没有被测试捕获。
  2. 没有网格/角度/半径收敛性测试；`PATH_FOUND/NOT_FOUND` 只代表当前采样。
  3. 没有真实候选结构的独立化学验证（除 MOF-808 哈希/计数）；测试不能证明节点端基或批次匹配。
  4. workbook 测试在同步盘上受外部文件锁影响，单进程全量运行不稳定；这不是放宽门控的理由，但需要隔离临时目录。
- **结论：** 测试证明“代码按设计运行”，不证明“科学结论正确”。不得把 92 项测试当作结构/载药验证。

### 5.3 是否为了通过而放宽门控

**没有。** 本轮没有修改任何测试、没有删除断言、没有把 `SYNTHETIC_TEST_ONLY` 改成真实数据、没有把 `NOT_CALCULATED` 填成 0。V9 的过度标签是**记录问题**，不是通过修改测试来掩盖。

---

## 6. 外部文献与数据缺口调查（7.1—7.9）

> 本节只做检索、元数据/摘要/公开方法核验；没有批量下载论文 PDF 或完整数据库。所有 DOI/PMID 均来自 Crossref/Europe PMC/出版社/官方页面；未编造。

### 6.1 DFT：药物–MOF 相互作用

**已有证据：** Yang 2021 同时做了 periodic 与 cluster DFT，给出 18 个配位结构、质子亲和能、N₂/Ar 吸附；Conic 2020 用单 Zr6 簇（Zr6O8(BTC)6(HCOO)6，BTC 截为 benzoate）研究节点物种与肽键水解；2025 年有 MOF-808 node1/node2/unit-cell 多尺度模型；UiO-66 的 DFT+D 药物吸附研究较多。

**软件评价：**

| 软件 | 适合解决 | 不能解决 |
|---|---|---|
| **ORCA** | 分子/簇模型杂化 DFT、DLPNO-CCSD(T)、NBO/QTAIM、counterpoise BSSE、CPCM/SMD 隐式溶剂；适合 Zr6 簇+药物+水的电子结构/结合能 | 原生不是周期程序；不能直接做 MOF 周期框架弛豫；大簇 cost 高 |
| **CP2K** | 周期 DFT（GPW）、MOF 晶胞弛豫、从头 MD、隐式溶剂（SCCS）、D3/D4；适合周期吸附/电子密度差 | 簇模型 BSSE/后 HF 校正不方便；参数/收敛设置复杂；Zr 需要合适赝势/基组 |
| **xTB** | GFN2-xTB 快速预筛、大体系构象/结合口袋排序、ALPB 隐式溶剂 | 不能给出可靠的反应/配位能；Zr 参数与电荷转移误差大；只能做筛选，不做结论 |
| **CREST** | 与 xTB 联用的构象/质子化/微态搜索；适合药物在孔内的初始构象 | 不解决周期框架、溶剂、自由能；不能替代 DFT |
| **Multiwfn** | 波函数分析：ESP、QTAIM、RDG/NCI、IGMH、电荷转移、电子密度差；适合解释“为什么结合” | 不是计算引擎；依赖 ORCA/CP2K/Gaussian 产生的波函数；不能独立给吸附自由能 |
| **ASE** | Python 工作流、结构操作、NEB/优化、连接多种计算器；适合批量/可复现 | 不是 DFT 代码；不提供力场/溶剂模型；结果取决于后端 |

**关键判断：**

- **Zr6 节点簇的化学终止是核心难题。** Yang/Conic 的起点是 `Zr6(μ3-O)4(μ3-OH)4(BTC)2(HCOO)6` 或 `Zr6O8H4` 核心；截断 BTC 为 benzoate/formate、补齐 μ3-OH 氢、保持净电荷为零。不同截断会改变质子亲和能/吸附能，**不能跨论文直接比较**。
- **周期 vs 簇：** 周期 CP2K 更适合框架弛豫和电子密度差；簇 ORCA 更适合 BSSE/后 HF/局部相互作用。两者应互为对照，而不是二选一。
- **色散：** 必须用 D3(BJ)/D4 或非局部 vdW；不包含色散的 PBE 会严重低估药物–芳环/孔壁结合。
- **BSSE：** 簇模型必须做 counterpoise；不报 BSSE 的结合能只能作相对趋势，不能作绝对值。
- **水/离子：** 真空吸附能不是水相吸附自由能；至少需要隐式溶剂 + 1–2 个显式水 + pH 相关质子化；磷酸盐/碳酸盐/胆盐的竞争吸附目前没有 MOF-808 定量数据。
- **配体交换/节点稳定性：** Bůžek 2024 与 Hsieh 2026 提供实验约束；DFT 可算 Zr–O 键解离/配体交换能，但需要显式水/质子与可靠的 Zr 赝势。

**现阶段可行性：** 可以做“方法学预研 + 小体系基准”，不能直接产出“UPA 在 MOF-808 中的水相吸附自由能”作为结论。

### 6.2 MD：动态吸附与扩散

**已有证据：**

- **Pan et al. 2025, Chem. Sci., DOI 10.1039/d5sc01596k**：MOF-808 柔性力场（GA 拟合键合项到 ωB97X-D/def2-TZVP；CM5 电荷；Zr LJ 取 UFF），用于水相碱金属离子 uptake 的自由能/增强采样。**这是目前最可信的 MOF-808 力场起点。**
- **Frank et al. 2024, J. Chem. Phys., DOI 10.1063/5.0189569**：MOF-808 与 UiO-66 的水吸附驱动力的 MD/模拟对比。
- UiO-66 有独立力场（Rogge/QuickFF、nb-UiO-FF 等），但**不能直接移植到 MOF-808**（节点连接数、孔道、端基不同）。
- 没有检索到“经过验证的 MOF-808 + UPA/budesonide/鞣花酸 + 水/磷酸盐/胆盐”的完整力场与交叉项。

**软件评价：**

| 软件 | 适合 | 不适合/风险 |
|---|---|---|
| **GROMACS** | 生物/药物力场成熟；umbrella/FEP；与 PLUMED 接口；性能好 | MOF 键合/节点参数需自建；Zr6 参数化困难；对非常规力场支持不如 LAMMPS |
| **LAMMPS** | 灵活的自定义势、MOF-FF/ReaxFF/COMB、大规模、多尺度 | 生物分子力场/水模型生态不如 GROMACS；输入复杂；验证成本高 |
| **OpenMM** | GPU 加速、Python 自定义力、与 PLUMED 接口；适合快速原型 | MOF 专用力场/恒压/极化支持需自行实现；社区 MOF 案例少 |
| **PLUMED** | umbrella/metadynamics/自由能面；与三者耦合 | 只是增强采样库，不提供力场；收敛/偏置分析需统计训练 |

**关键判断：**

- **存在 MOF-808 力场，但只 validated for water/alkali ions。** 不能把 Pan 2025 的力场直接当成“UPA/胆盐/磷酸盐生产级”方案；必须先用它复现水/离子验证，再扩展到药物。
- **普通 UFF/DREIDING 混合不是生产级。** 没有 Zr–O 键合项、没有 CM5/REPEAT 电荷、没有交叉项验证，得到的扩散系数/PMF 不可信。
- **药物质子化：** UPA pKa 4.7（实验，FDA）；budesonide 中性；鞣花酸多级酚解离。必须按 pH 设定微态，不能只用中性 SMILES。
- **水/离子/胆盐：** 水模型（TIP3P/TIP4P/SPC/E）要固定；Na/Cl/磷酸盐/碳酸盐/胆盐参数要来自验证过的力场；胆盐（taurocholate/glycocholate）在 MOF 孔内的参数目前没有项目验证。
- **PMF/umbrella：** 只有在力场/电荷/质子化验证后才能做；必须报告收敛、滞回、误差，不能只给一个 ΔG。
- **MOF 水相稳定性 MD：** 需要反应力场或 CDA/ReaxFF 类方法；普通非反应力场不能模拟 Zr–O 水解/配体交换。

**现阶段可行性：** 可以复现 Pan 2025 的水/离子验证；**不应**直接跑 UPA@MOF-808 的 production MD/PMF。

### 6.3 Monte Carlo：液相药物吸附

**核心论文：** Ohshima et al. 2026, ACS Omega, DOI 10.1021/acsomega.5c12120, PMID 42004324, PMC13084436（CC BY-NC-ND）。方法：CMC + Widom 插入求药物/溶剂逸度，再做二元 GCMC；RASPA2；DFT（CP2K/Quickstep，PBE-D3，400 Ry）优化结构与电荷；DREIDING + UFF（Zr/Zn）；298 K；12 Å 截断；Ewald。体系：5-FU/IBU 在 ZIF-8、UiO-66-H、UiO-66-NH₂、MIL-101(Cr)；溶剂 EtOH/MeOH/hexane。结论：传统 1 bar GCMC 会给出零载药或 >2× 偏差；必须显式包含溶剂和真实逸度。

**GCMC vs 液相：**

- 传统 GCMC 用气相逸度/1 bar，忽略溶剂竞争与溶剂化自由能；对药物/MOF 体系常给出错误载量。
- 液相 MC 需要：溶剂分子、药物浓度→逸度、静电场（框架电荷/离子）、Ewald、足够长的平衡；计算量远高于气体 GCMC。
- 计算载药量与实验载药量不是同一个量：实验受动力学、表面积、缺陷、溶剂置换、洗涤、无定形化影响；MC 给的是热力学平衡上限（在给定力场/电荷下）。

**RASPA3 适用范围：** 支持 GCMC/MD/CMC、Ewald、CBMC、柔性框架；适合气体/液体吸附与扩散。**局限：** 力场/电荷质量决定结果；对 Zr 的 LJ/电荷没有“自带正确答案”；液相高浓度插入效率低；需要 block averaging 误差。

**MOF-808 现状：** 没有检索到“MOF-808 + UPA/鞣花酸 + 水/乙醇”的液相 MC 论文；Ohshima 的方法可以迁移，但必须先解决 MOF-808 的端基/电荷/力场（§6.1/6.2）。**不能把 ZIF-8/UiO-66 的载量直接搬到 MOF-808。**

**现阶段可行性：** 可以复现 Ohshima 的一个已发表体系（如 5-FU/EtOH/ZIF-8）作为方法学基准；**不应**直接给 MOF-808/UPA 的“预测载药量”作为项目结论。

### 6.4 MOF 胃肠环境稳定性

**Hsieh 2026（DOI 10.1002/ijch.70030）本地主文+15 页 SI 已核验，原始数据不共享。** 关键原始值（主文）：

-  pristine MOF-808 BET **2295 m²/g**。
-  0.1 M PBS：**完全去晶/无定形，BET <50 m²/g**。
-  0.1 M carbonate：PXRD 衍射峰严重宽化/消失；borate：主峰从 4.4° 移到 5.1°，节点间距显著收缩。
-  0.1 M acetate、ammonium、bicarbonate、citrate、MOPS、Tris：BET **1150–1350 m²/g**，其中 ammonium/bicarbonate/Tris 的 PXRD 峰宽化。
-  7 种未缓冲电解质（HCl、H₂SO₄、HClO₄、HNO₃、NaCl、Na₂SO₄、NaClO₄）：BET **1550–1800 m²/g**；0.1 M NaOH 无定形但仍有 525 m²/g。
-  条件：50 mg MOF-808 / 40 mL、0.1 M、室温 2 h；2 h 与 12/48 h 的 BET 接近，作者认为 2 h 足够。
-  **没有**胆盐、胃蛋白酶、真实 SGF/SIF、动态流动、不同固液比的数据。

**Bůžek 2024（DOI 10.1039/D4QI01366B，本地 PDF）：** 连接体 topicity 与 Zr-MOF 水相稳定性/连接体释放速率相关；不是药物制剂实验。

**判断：** MOF-808 的风险不是“怕酸”，而是“怕磷酸盐/碳酸盐/硼酸盐”；胃酸段（0.1 M HCl）反而基本保持。这个结论对口服递送很关键，但**不能外推到项目批次、胆盐、真实肠液或藻酸盐包覆**。Phase 12B 必须做空白批次的 SGF/SIF/PBS/碳酸盐/胆盐挑战，测 PXRD/BET/ICP/BTC。

### 6.5 海藻酸盐水凝胶

**已有证据：**

- Ca²⁺/alginate 的 egg-box 模型（Braccini & Pérez 2001, DOI 10.1021/bm010008g）；M/G 比对凝胶强度/弹性/收缩有影响；Lee & Mooney 2012（DOI 10.1016/j.progpolymsci.2011.06.003）总结生物医学应用。
- Si 2025（本地）提供 γ-CD-MOF/5-ASA/alginate-L-arginine/Ca²⁺ 的 UC 微球工艺先例；不是 UPA，也不是本项目批次。
- 没有本项目 alginate 的 M/G、分子量、Ca²⁺ 浓度、溶胀/侵蚀、UPA 扩散数据。

**建模尺度：**

| 尺度 | 工具 | 能做什么 | 不能做什么 |
|---|---|---|---|
| 原子 | GROMACS/LAMMPS | alginate 链、Ca²⁺ 配位、水/离子扩散；界面相互作用 | 微米级凝胶/微球太慢；需要粗粒化 |
| 介观 | DPD/粗粒化（LAMMPS/专用代码） | 凝胶网络、相分离、溶胀介观形貌 | 参数标定困难；不能直接给药物释放 |
| 连续 | FEniCSx（DOLFINx） | 扩散-反应-溶胀/侵蚀方程、微球释放曲线 | 需要实测的扩散系数/溶胀参数；不是分子机制 |

**判断：** 水凝胶是“可测假设”，不是已证保护层。Phase 12B 若要建模，先用 FEniCSx 做 1D 扩散/侵蚀敏感性分析，并用实测溶胀/释放标定；不要在无参数情况下做漂亮的连续介质拟合。

### 6.6 UPA PBPK 与局部递送

**核验到的 2026 研究：**

- **Riad et al. 2026, J. Pharm. Sci., DOI 10.1016/j.xphs.2026.104185, PMID 41621713**：UPA 15/30/45 mg ER 的 PBPK + Level A IVIVC；内部/外部验证；用 45 mg ER 的体外溶出预测另一临床试验暴露。**非开放获取。**
- **Favaron et al. 2024, J. Control. Release, DOI 10.1016/j.jconrel.2024.04.024, PMID 38641022**：用 in vitro/in silico 工具估计口服 ER 制剂的结肠浓度，案例为 UPA。**非开放获取。**
- **FDA NDA 211675 ClinPharm review（2019）**：包含申请人 PBPK 模型（IR→ER 桥接、DDI）；本地已补到 `01_科研文献/Phase12_补充资料/PBPK_UPA/web_pages/FDA_2019_211675_ClinPharmR.pdf`，p.8 Table 1 已核 pKa/溶解度。**公开。**
- **Bhatnagar et al. 2024, Clin. Pharmacol. Ther., DOI 10.1002/cpt.3359, PMID 38982567**：UPA CD 的 PK/暴露-反应与剂量选择。**非开放获取。**
- **Bhatnagar et al. 2025, Clin. Transl. Sci., DOI 10.1111/cts.70295, PMC12324812**：UPA 模型引导开发 end-to-end 案例。**开放获取。**

**判断：**

- 现有 UPA PBPK 是为 **ER 片剂全身暴露**建立的，不是为“MOF/水凝胶结肠局部递送”建立的；不能直接把 ER 片剂的参数搬到一个完全不同的释放机制。
- 要做局部递送 PBPK，至少需要：胃肠道分段转运/溶出、药物在管腔的释放/吸附/降解、结肠组织分配、系统吸收/首过、以及模型参数的来源与可识别性。**目前这些都没有。**
- “把 UPA 放进 MOF 可以降低系统暴露/降低盒装警告风险”**没有 PK/安全证据**，不得写。
- **禁止根据摘要推测论文的完整参数**；Riad 2026/Favaron 2024 必须取得全文后再提取。

### 6.7 鞣花酸（Ellagic acid）

**化学身份：** PubChem CID 5281855；C14H6O8；MW 302.19；InChIKey `AFSDNFLWKVMVRB-UHFFFAOYSA-N`；XLogP 1.1；TPSA 134；HBD 4；HBA 8；可旋转键 0。结构是 **dilactone + 两个 catechol**，平面、刚性。**不是** ellagitannin（可水解单宁，释放 EA）、**不是** punicalagin（ellagitannin 二聚体）、**不是** urolithin A（肠道微生物代谢物，C13H8O4）。三者不能混为同一分子。

**人体证据：** 本阶段检索未发现“鞣花酸本身”的 UC/CD 人体 RCT。最接近的人体证据是 **Minato et al. 2025（DOI 10.1002/mnfr.70067, PMC12319513）**：16 例 IBD 缓解期患者，12 周石榴汁 vs 安慰剂，粪便钙卫蛋白下降；干预是 **石榴汁（ellagitannins）**，不是纯鞣花酸，且 n 很小。**不能写成“鞣花酸人体有效”。**

**动物证据：** Marín 2013（DOI 10.1016/j.jep.2013.09.030, PMID 24140585）急/慢性 DSS 小鼠；Xiong 2025（DOI 10.1007/s00394-024-03577-7）DSS + ROS/NLRP3 + 菌群；Li 2023（DOI 10.1039/d3fo01226c）DSS + 菌群/转录组；Peng 2023（DOI 10.1080/09637486.2023.2230525）TNBS 屏障；Xiang 2026（DOI 10.1016/j.phymed.2026.158130）GPR35/SDH；Liu 2026（DOI 10.3390/biom16030434, PMC13024377）GPR35 激动剂。**均为动物/细胞，不是人体疗效。**

**溶解度/稳定性：** Bala 2006（DOI 10.1016/j.jpba.2005.07.006, PMID 16111850）：水 9.7 µg/mL、pH 7.4 磷酸盐 33.1 µg/mL、甲醇 671 µg/mL；pKa1 ≈ 5.6（37 °C）；pH >9.6 内酯开环；BCS IV（低溶解度+低渗透）。这意味着：**口服游离 EA 的生物利用度很低；载体可能主要改善溶出/稳定性，而不是“孔内高载量”。**

**金属配位：** EA 的两个 catechol 是强螯合位点，可与 Zr(IV)、Zn(II)、Fe(III) 等配位。文献中 EA 主要作为 **MOF 配体**，不是客体：

- SU-101：Bi-ellagate，JACS 2020，DOI 10.1021/jacs.0c07525，PMC7586326；生物相容、微孔。
- SU-102：Zr-ellagate；SU-103–SU-112：10 个新 Zr-ellagate（ChemRxiv 2024/2025，DOI 10.26434/chemrxiv-2024-n90rn-v2，**预印本**）。
- Ca-ellagate、Ni-ellagate 也有报道。
- **Wang 2026, Biomater. Adv., DOI 10.1016/j.bioadv.2025.214646, PMID 41365274**：SU-101（EA-Bi MOF）口服 5 mg/kg 在结肠炎小鼠中优于 5-ASA；EA 是**框架配体**。
- **Huang 2026, Nanomedicine (Lond), DOI 10.1080/17435889.2026.2750966, PMID 42908329**：Bi-EA MOF 用于炎症预防。

**关键判断：** 把鞣花酸作为“MOF-808 的孔内客体会员”是**未经支持的架构假设**。EA 的 catechol 很可能与 Zr6 节点竞争配位、置换 BTC 或形成新相；已有证据支持的是“EA 作为配体形成 ellagate MOF”，不是“EA 装在 MOF-808 孔里”。如果 Phase 12B 要研究 EA，应先做“配体/竞争螯合”路线，而不是直接加入客体筛选。

### 6.8 IBD 公共组学数据

**已核验的 processed 数据入口：**

| 数据集 | 内容 | 访问 | 备注 |
|---|---|---|---|
| **SCP259**（Smillie 2019, Cell, DOI 10.1016/j.cell.2019.06.029, PMID 31348891） | 366,650 cells；18 UC + 12 healthy；51 个上皮/基质/免疫亚群 | Single Cell Portal SCP259；processed matrix 公开；raw 通过 Broad DUOS 受控访问 | 最适合 UC 炎症/非炎症、BEST4、IL13RA2+IL11+ 成纤维细胞、抗 TNF 抵抗 |
| **GSE134809**（Martin 2019, Cell, DOI 10.1016/j.cell.2019.08.008, PMID 31474370） | 回肠 CD 病变 scRNA-seq；GIMATS 模块 | GEO GSE134809；processed matrix 可用；Zenodo 10.5281/zenodo.3862132 有 besca 重处理版本 | 最适合 CD、抗 TNF 抵抗、IgG PC/巨噬/T/基质 |
| **E-MTAB-9543**（Elmentaite 2021, Nature, DOI 10.1038/s41586-021-03852-1, PMID 34497389） | 成人 gut 单细胞图谱（EBI SCA 显示 20,484 cells） | ArrayExpress E-MTAB-9543；EBI Single Cell Expression Atlas 有 processed | 健康区域参考；另有 E-MTAB-9532/9533/9536/10386 |
| **HCA / CellxGene** | 上述数据的整合视图 | HCA Data Explorer、CZ CELLxGENE | 适合快速查看，不替代原始 processed matrix |

**用途映射：** 上皮屏障（EPCAM、MUC2、TJP1、OCLN）、巨噬细胞（CD68、IL1B、TNF、S100A8/9）、中性粒细胞（FCGR3B、CXCR2、MPO）、JAK-STAT（JAK1/2/3、STAT1/3、SOCS1/3）、ROS/氧化应激（NQO1、HMOX1、GPX1）、MMP/重塑（MMP1/3/9/12）、缺氧（HIF1A、VEGFA、SLC2A1）、药物转运/代谢（ABCB1、ABCG2、SLCO2B1、CYP3A4）。

**边界：** 这些是**公共转录组**，不是本项目样本；不能证明 UPA/MOF 的疗效或安全性；不能把差异表达当作药物反应。Phase 12A 不下载 FASTQ，只取 processed matrix + metadata。

### 6.9 MOF 高通量数据库

| 数据库 | 版本/规模（已核验） | 许可/字段 | 对本题的用途 | 不能做什么 |
|---|---|---|---|---|
| **CoRE MOF 2019 / 2024** | 项目已审计 4 份轻量索引：2019 ASR 12,020 / FSR 7,061；2024-11-19 ASR 12,021 / FSR 7,061 行 | 公开数据 CC-BY-4.0；ASR 去全部溶剂，FSR 保留配位溶剂；字段有限 | 名称/拓扑线索；可复核索引 | 名称未命中≠不存在；索引不能确认端基/批次；2024 CIF 计数与子集定义需以官方 release 为准 |
| **QMOF** | v14 20,375；v18 20,372（GitHub/Figshare；CC BY 4.0） | 结构、DFT 能量、带隙、DDEC 电荷、自旋密度等 | 电子结构/电荷参考；机器学习 | 不是实验批次；不含 GI 稳定性；不能直接给力场 |
| **ARC-MOF** | ~280,000（Chem. Mater. 2023, 35:900–916, DOI 10.1021/acs.chemmater.2c02485） | DFT REPEAT 电荷、描述符、吸附数据；Zenodo/Figshare | 电荷/力场参数来源；ML | 结构质量/重复需核验；不是药物载量数据库 |
| **MOFid** | DOI 10.1021/acs.cgd.9b01050；MOFid 2024 | 节点/配体/拓扑/ catenation 标识 | 结构身份/去重 | 对 2D/棒状 MOF 覆盖有限；不证明稳定性 |
| **CCDC/CSD** | 订阅制；版本/结构数需在 CCDC 页面核验 | 晶体结构、refcode、文献 | 单晶身份/相 | 不能批量抓取；不是 MOF 专用；许可限制 |

**结论：** Phase 12A 不下载完整数据库。需要的是版本、许可、字段、重复结构处理和水稳定性数据来源的**元数据**；目前没有哪个数据库提供“MOF-808 在 GI 介质中的稳定性”标签。

---

## 7. 问题与严重程度

| 级别 | 问题 | 证据 | 影响 | 处置 |
|---|---|---|---|---|
| **Info（已解决）** | 原“UPA/pdf+md 整体缺失”经用户说明与两轮复核后纠正：35 项在 `01_科研文献/UPA文献索引/`（SHA 匹配），FDA ClinPharm 已补到 `Phase12_补充资料/PBPK_UPA/web_pages/`（SHA 匹配，p.8 已核）；仅 `PSG_211675.pdf` 可选未定位 | `Phase12A_UPA文献索引核对.csv`（35 匹配、2 历史缺失、0 哈希不符）+ `Phase12A_新增资料迁移账本_2026-12-07.csv`（6 文件 SHA 验证） | 当前无阻塞；PSG 不影响核心结论 | 可选补 PSG；把旧 `UPA/pdf` 引用改到新路径 |
| **High** | V9 `GEOMETRIC_PATH_IN_MODEL` 判据过宽 | V9 脚本 `best_distance > 2.0`；V9 JSON 3/3；V10 0/7 | 读者可能把“同一可及分量跨度”当成“穿孔路径” | 本报告明确降级；后续引用加方法标签；Phase 12B 重跑 |
| **Low** | `source_registry` 的 Li 2026 行已更新到新路径（`UPA文献索引/pdf`），44/47 本地文件 SHA 匹配，3 行无本地文件（设计如此） | 路径更新后重核：44 匹配、0 缺失、0 哈希不符 | 无；registry 与文件系统一致 | 保留 2026-12-07 路径说明；不重写旧账本 |
| **Medium** | V10 敏感性表 ASA/AV 列错位 | 15/15 行交错；60/90 单元格错读 | 二次引用会读错数值 | **已修复**：修订表+记录；历史原文保留 |
| **Medium** | Budesonide “酯”错误；单一 22R/22S 差向异构体 | RDKit 0 酯；FDA 标签 22R/22S 混合物 | 化学描述错误；几何只代表一个差向异构体 | **已出勘误**；Phase 12B 改文字/模型 |
| **Medium** | 描述符来源混用（PubChem vs RDKit） | quercetin TPSA 127 vs 131.36；urolithin A 66.8 vs 70.67；etrasimod HBA 6 vs 3 | 读者可能把不同算法当同一参数 | 加来源列/标签；不平均 |
| **Medium** | 全量测试在同步盘上因文件锁失败 | WinError 32；88+4 分开全过 | 不能声称“单进程 92 项一次通过” | 隔离测试临时目录；不放宽断言 |
| **Low** | 6 条导航 archive warning | 指向 2026-10-27 `.tmp` 已不存在文件 | 不影响主入口 | 恢复或标注不可恢复 |
| **Low** | 1,194 个文件 CRLF 差异 | `git diff --ignore-cr-at-eol` = 0 | 仓库噪声；不影响证据内容 | 单独处理行尾策略；不重写历史 SHA |

---

## 8. 已修复与未修复

### 已修复（有原始数据可直接验证）

1. **V10 ASA/AV 列错位**：从主比较 CSV 的带键 JSON 重建 15 行正确表；保留原错误 MD；记录差异、理由、影响；更新 README 与孔道归并版指向。
2. **Budesonide 官能团勘误**：RDKit SMARTS + FDA 标签；记录“无酯、环状缩醛、22R/22S 混合物、建模只一个差向异构体”；Phase 11 原文暂不静默改写。
3. **导航/README 指针**：把“待修复”改为“已建修订表；引用用修订表/JSON”。
4. **UPA 语料重定位与新增资料核对**：`01_科研文献/UPA文献索引/` 的 35/37 项与 2026 ledger SHA 匹配（17/19 PDF、18/18 MD）；FDA ClinPharm、Ohshima 2026、Pan 2025 已按 `Phase12A_新增资料迁移账本_2026-12-07.csv` 移动到 Phase12 目录并逐文件 SHA 验证；仅 PSG 可选未补。

### 未修复（需要外部输入或属于历史）

1. **UPA 语料重定位已核验，FDA ClinPharm/Ohshima/Pan 已入库**：`01_科研文献/UPA文献索引/` 中 35/37 项 SHA 匹配；FDA ClinPharm 已移到 `Phase12_补充资料/PBPK_UPA/web_pages/` 并核到 p.8 Table 1；仅 `PSG_211675.pdf` 可选未补。旧 `UPA/pdf/...` 引用需在 Phase 12B 统一改到新路径；不能继续写旧路径。
2. **V9 报告标签**：V9 是历史阶段报告，不改写；本报告与后续引用加方法标签。
3. **Phase 11 报告文字**：已出勘误，不在本轮直接改原文；Phase 12B 更新。
4. **生成器代码 bug**：未改 `generate_v10_reports.py`，避免误重生成历史 V10 报告；Phase 12B 修复并加测试。
5. **CCDC 1967053 身份冲突**：需要 CCDC/作者答复；本轮保持 `PENDING`。
6. **MOF-808 力场/药物参数**：需要方法学研究，不是“修表”能解决。
7. **测试文件锁**：需要改测试临时目录/同步盘设置；本轮只记录。

### 明确没有做的事

- 没有删除/移动任何原始 PDF、CIF、SDF、CSV、JSON、代码、历史 SHA 清单。
- 没有把 `NOT_CALCULATED` 填成 0，没有把 `SYNTHETIC_TEST_ONLY` 当真实数据。
- 没有把文献结果、理论模型、硬球几何写成项目实测。
- 没有安装/升级依赖，没有 Git commit/push。

---

## 9. 只能等湿实验回答的问题

1. 真实 UPA/候选载荷的载药量、包封率、质量闭合率（以游离碱/母体当量计）。
2. 释放曲线：完整母体、已知降解物、未知峰、沉淀、滤膜/器皿残留的分别定量。
3. MOF-808 实际批次的 PXRD/BET/ICP/BTC 浸出，在 SGF/SIF/PBS/碳酸盐/胆盐中的前后对比。
4. γ-CD-K 实际批次的相/客体/活化态；CCDC 单晶不等于制剂批次。
5. 藻酸盐/Ca²⁺ 微球的包封率、粒径、溶胀/侵蚀、胃酸保护、肠段释放。
6. 细胞相容性、Caco-2/RAW264.7/类器官、上皮屏障与炎症模型。
7. 动物 PK/组织分布/DSS/TNBS 疗效与安全；当前 **NO-GO**。
8. “降低系统暴露/降低盒装警告风险”的任何主张，必须由 PK/安全研究支持。

---

## 10. Phase 12B 放行判断

按任务 §11 的 8 条标准逐项：

| # | 条件 | 状态 | 说明 |
|---:|---|---|---|
| 1 | 已有科研数据审计完成 | **PASS** | 本报告 + 矩阵 + 缺口表 |
| 2 | V9—V11 方法学差异明确 | **PASS** | §4.2 表；V9/V10 判据不同已明确 |
| 3 | 关键错误和数据风险记录 | **PASS** | §7；V10 表已修，budesonide 已勘误，UPA 重定位已核（35/37 SHA 匹配；ClinPharm/Ohshima/Pan 已补；仅 PSG 可选） |
| 4 | 外部资料完成去重 | **PASS** | 20 IBD PDF+MD、UPA 文献索引、Yang、Hsieh、Si/Liang/Zhao、Bůžek、CCDC 均已去重 |
| 5 | 必需下载来源明确到论文/数据集 | **PASS** | P0 5 项全部在库（实际待下载 0）、P1 20 项、P2 13 项已逐项登记；仅 PSG 可选 |
| 6 | 每项资料有准确保存路径 | **PASS** | 见下载清单 CSV/Markdown |
| 7 | 计算软件和方法学门控明确 | **PASS** | §6.1—6.3、§6.5；明确“可做方法学预研，不做生产级 MD/DFT 结论” |
| 8 | 没有把未验证模型写成生产级模拟 | **PASS** | 本报告与清单均标注 MODEL_ONLY / 未验证 |

**结论：** **可以有条件进入 Phase 12B，但只能做“资料补齐 + 方法学设计/基准复现”，不能直接做“UPA@MOF-808 生产级 DFT/MD/MC 预测”。**

放行前必须完成的最小动作：

1. P0 5 项已全部在库（FDA ClinPharm、Yang 2021、Hsieh 2026、Ohshima 2026、Pan 2025），实际待下载 0；`PSG_211675.pdf` 可选未补；把旧 `UPA/pdf` 引用统一改到 `01_科研文献/UPA文献索引/` 或 `Phase12_补充资料/`。
2. 取得 P0 方法学论文：Ohshima 2026（液相 MC）、Pan 2025（MOF-808 力场）。
3. 把测试临时目录移出同步盘，恢复“92 项一次通过”的可复现性。
4. 在 Phase 12B 开头冻结：MOF-808 端基/电荷模型、力场版本、DFT 泛函/基组/色散/溶剂、MC 软件/电荷/逸度方法；未冻结前不跑生产级模拟。
5. 任何湿实验仍按 V8 预注册执行；动物研究继续 **NO-GO**。

---

## 11. 交付物与本轮临时文件

### 新增/更新的主文件

- `00_项目管理/Phase12A_科研证据审计报告.md`（本文件）
- `00_项目管理/Phase12A_既有计算复核矩阵.csv`（25 条）
- `00_项目管理/Phase12A_UPA文献索引核对.csv`（37 条：35 匹配、2 历史缺失、0 哈希不符；其中 ClinPharm 已另行补入 `PBPK_UPA/web_pages/`，仅 PSG 可选）
- `00_项目管理/Phase12A_新增资料迁移账本_2026-12-07.csv`（6 个新文件：SHA-256、目标路径、回滚）
- `00_项目管理/Phase12A_外部资料缺口登记表.csv`（19 条）
- `00_项目管理/Phase12A_资料下载清单.md`（P0/P1 逐项 + P2 汇总）
- `00_项目管理/Phase12A_资料下载清单.csv`（38 条 × 18 字段）
- `00_项目管理/Phase12A_Phase12B执行门控.md`
- `04_MOF_MCOF/孔道分析/V10_MOF808_探针敏感性_ASA_AV修订表_2026-12-07.csv`
- `04_MOF_MCOF/孔道分析/V10_MOF808_探针敏感性_列错位核对_2026-12-07.csv`
- `04_MOF_MCOF/孔道分析/V10_ASA_AV列错位修订记录_2026-12-07.md`
- `05_载药计算/多候选载荷筛选/Phase12A_勘误_budesonide官能团与微观态.md`
- `README.md`、`04_MOF_MCOF/孔道分析/MOF孔隙计算和采样复现_阶段归并版.md` 的警告指针更新

### 本轮中间产物

全部在 `.tmp/runs/2026-12-07/phase12a_audit/`：inventory、审计脚本、RDKit 审计 JSON、Zeo++ 原始输出核对 JSON、测试日志、DOI/PMID 核验 JSON、PDF 文本抽取、修订表构建脚本等。未删除，未覆盖同名档案。

### 本轮没有移动/删除任何正式证据

没有使用 `Remove-Item -Recurse`/`rm -rf`；没有清空 `.tmp`；没有改写 V6—V10 历史 SHA 清单；没有覆盖 V1—V11 历史报告。

---

## 12. 最后的原则

- **没有证据就标记缺失**：PSG 可选、Hsieh 原始数据、CCDC 1967053 身份、budesonide 差向异构体，均按“缺失/待定”记录；已定位/已补的 UPA 文献按 SHA 与路径记录，不再标为缺失。
- **没有来源就不生成结论**：外部资料只写检索到的 DOI/PMID/页面，不补造。
- **没有真实运行就不声称计算完成**：本轮只跑了检查/测试/派生表重建，没有跑新的 Zeo++/DFT/MD/MC 生产计算。
- **没有湿实验就不写载药/释放/疗效**：截至本报告，本项目仍无载药、释放、稳定性、细胞、动物或 PK 实测数据。
