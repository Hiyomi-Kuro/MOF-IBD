# Phase 38 执行报告

**阶段代号：** `SIX_CANDIDATE_DIRECTIONS_SYSTEMATIC_EVIDENCE_AUDIT`
**研究方向：** `MOF FOR IBD: SIX CANDIDATE DIRECTIONS — STRUCTURE, MECHANISM, IBD MATCH, FEASIBILITY AND DECISION`
**日期：** 2027-01-01
**执行基线：** `main` = `origin/main` = `18d054514064e2c28d23d9e0af5e2bcf25ae0494`
**性质：** `NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH`；**本项目湿实验数据 0 条；不 commit、不 push。**

---

## 1. Git 基线与历史保护

| 检查 | 结果 |
|---|---|
| `git rev-parse HEAD` | `18d054514064e2c28d23d9e0af5e2bcf25ae0494` |
| `git rev-parse origin/main` | 同上 |
| 分支/远程关系 | `main` 跟踪 `origin/main`；`HEAD...origin/main` = `0 0`，无分叉 |
| 执行前工作区 | `git status --short` 为空；无未提交研究成果 |
| 最新已完成 Phase | Phase 37（2026-12-14，基线 `0fee904`）；Phase 38 尚未完成，使用 Phase 38 |
| 未编号补充 | 2026-12-22 鞣花酸初筛及几何脚本已由提交 `3b8897f` 纳入版本库；本阶段保留引用，未覆盖 |
| 受保护对象 | 原始 PDF/SI/CIF/CCDC、V6–V10 与 Phase 11–37 SHA 台账、Phase 35–37 结论/证据、Zeo++ 源码均未修改 |
| Git 操作 | 未执行 `git reset --hard`、`git clean -fd`、覆盖 checkout、rebase；本阶段原任务完成时未 commit/push，随后按用户明确指令提交并 push（见 §9） |

**最终工作区（本阶段结束时）：** 5 个已修改跟踪文件 + 14 个新增正式文件 + 2 个 SHA 台账；未修改任何 PDF/CIF/SI/SDF/历史 SHA 台账；详见 §6。

---

## 2. 本阶段做了什么

### P0｜基线、保护与盘点

1. 记录 HEAD/origin/分支/Git 状态；
2. 核对 Phase 37 与 2026-12-22 鞣花酸初筛的存在与边界；
3. 清点六类方向已有文档、结构、CSV、脚本与证据；
4. 建立临时目录 `.tmp/runs/2027-01-01/phase38_candidate_directions/`。

### P1｜六类方向独立深挖

- **A Zr-鞣花酸：** SU-102 结构（`R-3c`、`pts`、孤立 `ZrO8`、12 Å 1D 通道、CCDC 2167934）、EA 框架配体角色、pH 3–12/PBS 稳定性、pH 0 转化、DMA/Na-K 交换、Zr 浸出/EA 释放缺口、SU-101 Bi 类似物与游离 EA 动物证据。
- **B Ce-鞣花酸：** 负检索无 Ce-ellagate MOF；Ce-MOF@PSS（PTA，灌肠）、Ce-BTC、Ce-TA/Ce-rutin CP、CeO₂-EA 纳米粒、Ce 价态/SOD-CAT 底物与价态矛盾、Ce 蓄积/菌群缺口。
- **C Se–Se：** Se–Se 键能/氧化还原双响应、GSH vs ROS、选择性与背景降解、Se 安全窗、聚合物/二氧化硅/COF/水凝胶 vs 无框架 MOF、PCN(Fe)+PEG-Se-Se 涂层误分类。
- **D 偶氮低氧：** Azo-MOF `[Zn3(L)3(O)2]` 真实结构/载药/释放、pH 7.4 坍塌混杂、SDT/微粒体≠可控 O₂/细菌酶、Zn/6-MP 剂量边界、临床偶氮前药/肠溶包衣比较。
- **E MOF 载药：** 小分子/核酸/抗体差异、载药方式、孔径-载荷匹配、质量平衡/EE/释放、归因四组、UPA/MOF-808/CD-MOF/CUR-Zn 复用边界、5-ASA/UPA/6-MP 载体质量与金属负担。
- **F MOF–水凝胶：** 海藻酸盐/壳聚糖/HA/菊粉组合、分散/稳定/黏膜滞留、溶胀/扩散、2×2 归因、局部暴露 vs 滞留、水凝胶稀释/金属负担、口服可行性。

### P2｜统一证据审计与计算

- 文献登记表：`01_科研文献/Phase38_候选方向文献证据登记表.csv`（87 行：A 15 / B 11 / C 16 / D 14 / E 17 / F 14；含 DOI/PMID/PMCID、模型、关键结果、对照、机制、安全、限制、M/A–E/G1–G8、撤稿/勘误检查）。
- 所有 DOI 经 Crossref/Europe PMC 核验；未发现撤稿；Cui 2025 有勘误 `10.1186/s12951-025-03413-y`，非撤稿；ChemRxiv Zr-ellagate 家族为预印本。
- 计算脚本：`07_科研代码/scripts/phase38_candidate_direction_audit.py`（标准库，C1–C8）；输出目录拒绝覆盖。
- 输出：`.tmp/runs/2027-01-01/phase38_candidate_directions/outputs_final/`（9 个文件：JSON + 8 CSV）。

### P3｜横向比较与权重敏感性

- `09_候选材料筛选/Phase38_六类方向比较矩阵.csv`（6 行 × 9 个 1–5 分维度 + G1–G8 + 状态/角色/停止条件）。
- `09_候选材料筛选/Phase38_六类方向权重敏感性.csv`（等权/证据优先/创新优先 × 3 赛道 × 2 方向 = 18 行；仅赛道内排序，不输出跨架构 TOP1）。
- 赛道结果：T1 A > B（3.556/2.000）；T2 D > C（3.000/2.667；创新优先 2.930 并列）；T3 E > F（3.222/2.778）。

### P4｜最终决策

- 主要方向：**A Zr-鞣花酸（CONDITIONAL_GO）+ E MOF 载药（CONDITIONAL_GO，收窄为口服大分子载荷归因/质量平衡）**。
- 储备：**D 偶氮（重新分类为细菌偶氮还原酶/pH；CONDITIONAL_GO）+ F MOF–水凝胶（2×2 归因；CONDITIONAL_GO）**。
- 暂缓：**B Ce-ellagate（HOLD_UNVERIFIED）+ C Se–Se（作为 MOF，HOLD_UNVERIFIED）**。
- **NO_GO 子命题：** “偶氮=真正低氧/O₂ 传感器”；“UPA@MOF-808 默认最优”；“Ce-MOF@PSS/Ce 纳米酶代表 Ce-ellagate MOF”；“PEG-Se-Se 涂层 MOF 是 Se–Se 框架 MOF”；“水凝胶仅靠延长滞留就是机制创新”。
- 不输出统一 TOP1。

### P5｜交付与验收

- 交付文件见 §3；更新 README、研究导航、`AGENTS.md`、候选材料阶段归并入口、99 执行报告 README；
- 新增测试 `07_科研代码/tests/test_phase38_candidate_audit.py`（8 项）；
- 全量测试、portability、导航、SHA 台账见 §6–§8。

---

## 3. 交付文件

| 类型 | 路径 |
|---|---|
| 路线 | `00_项目管理/Phase38_六类候选方向研究问题与执行路线.md` |
| A 证据审计 | `04_MOF_MCOF/Phase38_Zr-鞣花酸MOF证据审计.md` |
| B 证据审计 | `04_MOF_MCOF/Phase38_Ce-鞣花酸MOF证据审计.md` |
| C 证据审计 | `04_MOF_MCOF/Phase38_Se-Se响应结构证据审计.md` |
| D 证据审计 | `04_MOF_MCOF/Phase38_偶氮低氧响应结构证据审计.md` |
| E 证据审计 | `05_载药计算/Phase38_MOF载药体系证据审计.md` |
| F 证据审计 | `06_水凝胶/Phase38_MOF-水凝胶复合体系证据审计.md` |
| 比较矩阵 | `09_候选材料筛选/Phase38_六类方向比较矩阵.csv` |
| 权重敏感性 | `09_候选材料筛选/Phase38_六类方向权重敏感性.csv` |
| 决策 | `09_候选材料筛选/Phase38_六类方向优先级与GO_NO_GO决策.md` |
| 文献登记表 | `01_科研文献/Phase38_候选方向文献证据登记表.csv` |
| 计算脚本 | `07_科研代码/scripts/phase38_candidate_direction_audit.py` |
| 测试 | `07_科研代码/tests/test_phase38_candidate_audit.py` |
| 执行报告（本文件） | `99_执行报告/Phase38_执行报告.md` |
| SHA 台账 | `00_项目管理/Phase38_新增文件SHA256.csv`、`Phase38_修改文件SHA256.csv` |

---

## 4. 关键科学发现

### 4.1 A. Zr-鞣花酸 MOF（SU-102）

- SU-102 = `DMA2[Zr(C14H3O8)2]·6H2O`（活化 `DMA2[Zr(C14H3O8)2]`）；`R-3c`、`pts` 网、孤立 `ZrO8` CN=8、4 个 ellagate 螯合、12 Å 1D 通道；CCDC 2167934（原文引用；本地无 CIF）。
- 化学计量：水合物 MW 889.84，Zr 10.25 wt%，ellagate 67.24 wt%，DMA 10.36 wt%，H₂O 12.15 wt%；活化 Zr 11.67 wt%，ellagate 76.54 wt%。
- BET 472（DMA）/573（Na）/580（K）m²/g；孔容 0.32/0.33/0.35 cm³/g；稳定 pH 3–12、PBS >14 d；pH 0 转化为鞣花酸水合物；**pH 1.2 未测**；**Zr 浸出 NR**；DMA 可部分 Na/K 交换（EDX 1.6–1.7:1）。
- EA 是框架配体（不是客体）；配位消耗 catechol，抗氧化活性是否保留未知；无 SU-102 的 IBD 数据；SU-101（Bi）口服 DSS 2026 仅摘要级，不能外推。
- 判定：`CONDITIONAL_GO` 主要方向 1；关键缺口：SGF pH 1.2、Zr 浸出、DMA-free、EA 释放/活性归因。

### 4.2 B. Ce-鞣花酸 MOF

- 未检索到同行评审 Ce-ellagate MOF 结构；Ce-MOF@PSS 为 Ce + PTA、灌肠；Ce-TA/Ce-rutin 为配位聚合物；CeO₂-EA 为纳米粒。
- Ce³⁺/Ce⁴⁺ 的 SOD/CAT 化学真实，但 SOD 需 Ce³⁺ 高、CAT 与较高 Ce⁴⁺ 相关（价态需求相反）；Ce⁴⁺ 可能氧化 catechol。
- 判定：`HOLD_UNVERIFIED`；解除条件：真实 Ce-ellagate 结构 + Ce 价态/配体完整性 + MOF 分类 + 催化拆解 + 口服安全。

### 4.3 C. Se–Se 响应结构

- Se–Se 172 kJ/mol、C–Se 244 kJ/mol；氧化/还原双响应；GSH 与 ROS 均可裂解。
- 真实 IBD 证据为非 MOF：CMC-Se-Se/姜黄素（2025，M2）、二硒二氧化硅/Fer-1（2026，M2）；Se–Se COF 用于肝损伤；二硒二氧化硅用于 CRC/放射性结肠炎。
- 无 Se–Se 框架 MOF；2026 “Diselenide-Bridged Iron-Porphyrin MOF” 是 PCN(Fe)+PEG-Se-Se-PEG 表面涂层。
- Se 安全窗：1/2/5/10 wt% Se 时，28.38 mg/day HED 材料对应 Se 0.284/0.568/1.419/2.838 mg/day（71/142/355/710% of 400 µg UL，情景）。
- 判定：`HOLD_UNVERIFIED`（作为 MOF）；非 MOF 仅作机制对照。

### 4.4 D. 偶氮低氧响应结构

- Azo-MOF `[Zn3(L)3(O)2]` 真实 MOF；19.3 Å 通道、BET 594 m²/g、热稳 425 °C；6-MP 14.7 wt%、EE 83%；GI 泄漏 <5%；pH 7.4 无还原剂释放 16.0%/4 h→84.3%/72 h；微粒体+NADPH 67.3%/36 h；GI transit 91.3%/96 h；DSS 疗效。
- “低氧”未用可控 O₂ 对照；用 SDT/肝微粒体+NADPH，属还原剂/宿主酶响应；pH 7.4 框架坍塌是强混杂。
- Zn 剂量：理想式 Zn 13.17 wt%；7.644 mg/kg 6-MP、14.7 wt%→载体 52.0 mg/kg→Zn 6.85 mg/kg→HED 0.555 mg/kg/day→70 kg 成人 **38.9 mg/day**（约 UL 40 mg/day 的 97%）；10 wt% 载荷时 57.1 mg/day（143% UL）。
- 判定：`CONDITIONAL_GO` 储备（重分类为细菌偶氮还原酶/pH）；**“真正低氧/O₂ 传感器”子命题 NO_GO**。

### 4.5 E. MOF 载药

- 直接口服 IBD 证据：5-ASA/CD-MOF、QT-CMOF、Azo-MOF/6-MP、UiO-66-NH₂/siRNA、ZIF-8/siRNA、Mn-ZIF/mAb、ZIF-8 水凝胶等；siRNA/抗体为 M3 靶点因果，其余多为 M2。
- 质量平衡/归因缺失：多数只报载药量/EE，缺全流程回收、空载 MOF/游离药/物理混合/壳-only 四组。
- 5-ASA 2.4 g/day：CD-MOF 29.9%→8.0 g/day；微球 12%→20.0 g/day；Ce-MOF 33.4%→7.2 g/day（灌肠非口服）。
- 6-MP 50 mg/day：Azo-MOF 14.7%→340 mg/day，Zn 44.8 mg/day（>UL）。
- UPA 15 mg/day、假设 20 wt%：载体 75 mg/day；MOF-808 Zr 30.1 mg/day（UiO-66 24.7；ZIF-8 Zn 21.5）；45 mg 诱导→载体 225 mg/day、MOF-808 Zr 90.3 mg/day。无 UPA-MOF 实验；V10 多数路径 NOT_FOUND；已有口服 LNP UPA 对照。
- CD-MOF 相态/CCDC 问题（Phase 37）；CUR-Zn 孔隙 invalid；SU-102 EA 是配体不是客体。
- 判定：`CONDITIONAL_GO` 主要方向 2（收窄为口服大分子载荷归因/质量平衡）；**UPA@MOF-808 默认组合 NO_GO**。

### 4.6 F. MOF–水凝胶

- 直接口服 IBD 复合物：CD-MOF/5-ASA@SA-LA、CMOF/QT@HAS、SA@ZIF-8-siRNA、SH-CMCS/ZIF-8/OHA-RX-8、Pt-ZIF/alginate；非 MOF 对照 Cu₂(Olsa)/inulin、azo-alginate。
- 无完整 2×2（MOF 单独/水凝胶单独/物理复合/载药复合）；保护多来自壳/水凝胶；无局部游离药物浓度/AUC；多数未测金属浸出。
- 扩散 t≈L²/D：100 µm/10⁻¹¹ m²/s≈0.28 h；1000 µm≈27.8 h（仅数量级）。
- 复合物稀释：5 wt% MOF × 20 wt% 载药 = 1 wt% 药物；15 mg 药需 1.5 g 复合物；MOF-808 对应 Zr 30.1 mg（情景）。
- 判定：`CONDITIONAL_GO` 储备（2×2 归因/局部暴露/扩散边界）；不把滞留延长当机制创新。

---

## 5. 门控与计算登记

### 5.1 方向门控/状态

| 方向 | 结构身份 | 材料分类 | 配体/客体 | 给药 | 结构完整性 | 金属/Se 浸出 | 因果 | 来源 | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| A | PASS（SU-102；本地 CIF 缺） | PASS MOF | PASS 配体 | NA | PASS（GI pH 1.2 缺口） | NR | FAIL | PASS | CONDITIONAL_GO |
| B | FAIL 无结构 | FAIL 无 MOF | NA | FAIL 灌肠类似物 | NA | NR | FAIL | PASS 类似物 | HOLD_UNVERIFIED |
| C | FAIL 无 Se–Se MOF | FAIL 无框架 | PASS 非 MOF | NR/部分 | NR | NR（Se 安全） | FAIL | PASS | HOLD_UNVERIFIED |
| D | PASS | PASS MOF | PASS | PASS 口服 | FAIL pH 7.4 坍塌 | NR Zn | FAIL | PASS | CONDITIONAL_GO（储备） |
| E | PASS/PARTIAL | PASS/PARTIAL | PASS | PASS 口服 | PARTIAL 多靠壳 | NR 多数 | M3 大分子/其他 FAIL | PASS | CONDITIONAL_GO（主线 2） |
| F | PARTIAL | PARTIAL | PASS | PASS 口服 | PARTIAL | NR | FAIL | PASS | CONDITIONAL_GO（储备） |

### 5.2 计算输出 SHA-256（`.tmp/runs/2027-01-01/phase38_candidate_directions/outputs_final/`）

| 文件 | SHA-256 |
|---|---|
| `phase38_calculations.json` | `b141fc79356eaec842017f2c8a8e42f04fc7847dca9c3e695d3f44424c07484c` |
| `phase38_formula_stoichiometry.csv` | `958954e570658152394c5657caaeda0b59902c886b15ef440ef21900f1309be7` |
| `phase38_inputs_and_assumptions.csv` | `74de132192fc1899a737ea43935512af70bc266a2163ec6a861cf6bdeec0e465` |
| `phase38_dose_metal_bounds.csv` | `2f491c205c11fd425147d924a847f06bf705301de3673b60f30fd564989799d8` |
| `phase38_se_safety_bounds.csv` | `e6793aa3bdb7cb53da8b1b0d32e31677540bc172b366f4d2b41304a7c2c7ba2e` |
| `phase38_payload_mass_burden.csv` | `c3fe63699d5a614788ae8b1cbcff7316963ed8f36376a25800791738ea9b7e4a` |
| `phase38_release_mass_balance.csv` | `bda0380a00ab9c306c1bf3fb811143c302ab7333e47d95932a8a1d5822e29820` |
| `phase38_hydrogel_transport.csv` | `26098d23b98fd4f0a88320ef266eb892a6ae087fc386f6d3ffdf582a61d034f7` |
| `phase38_hydrogel_composite_burden.csv` | `93c2c052216f3c795a94a502319e0639b8b2ce8b541962559f8fcdd49eff2a0e` |

**计算边界：** 全部为文献值/理想式/情景假设；`MODEL_ASSUMPTION`/`ASSUMPTION_RANGE_ONLY` 不是实测预测；NR 未当 0；未运行 DFT/MD/PMF/GCMC/HPC；未引入新软件依赖。

---

## 6. 工程验收

### 6.1 新增测试

- `07_科研代码/tests/test_phase38_candidate_audit.py`：8 项（公式/计量、NR 保留、拒绝覆盖、矩阵 6 行/无全局排名、敏感性赛道内、证据登记表六方向）→ **8/8 PASS**。

### 6.2 全量 unittest

- 环境：`.venv/bin/python` Python **3.12.16**；`PYTHONPATH=07_科研代码/src:07_科研代码/scripts:07_科研代码/tests:07_科研代码/environments/python-3.12.10-site-packages`；`PYTHONDONTWRITEBYTECODE=1`。
- 结果：**1008 项，OK (skipped=5)**，退出码 0；日志 `.tmp/runs/2027-01-01/phase38_candidate_directions/unittest_full.log`（verbose 版 `unittest_full_verbose.log`）。
- 与 2026-12-22 基线 1000 项（998 通过、2 跳过）相比：新增 8 项 Phase38 测试，总计 1008；**另有 3 项 skipped 为历史 `.tmp` 归档/报表 fixture 不在当前 checkout 的环境性跳过**（非本阶段回归；Phase 19 2 项、Phase 20 1 项、工作簿 1 项、collector 1 项，共 5 skip）。
- 测试通过不等于科研结论成立；本阶段无湿实验/无 HPC。

### 6.3 Portability

- `.venv/bin/python 07_科研代码/scripts/check_portability.py`：**PASS=11 WARN=1 FAIL=0**，退出码 0。
- 唯一 WARN：Linux 环境未找到 Node.js（仅影响历史工作簿重建；与 Phase37 Windows 的 `WARN=0` 环境差异，不是本阶段引入）；绝对路径扫描 388 项通过；无 symlink/junction。
- 日志：`.tmp/runs/2027-01-01/phase38_candidate_directions/portability.log`。

### 6.4 导航

- `.venv/bin/python 07_科研代码/scripts/validate_workspace_navigation.py`：**777 links，0 issues，6 historical `.tmp` warnings**，退出码 0（在创建本报告、SHA 台账后复核；见日志 `navigation.log`）。
- 新增文档相对链接已检查；历史 warning 来自 `00_项目管理/90临时文件归位_最终验收报告_2026-10-27.md`，非本阶段。

### 6.5 SHA 台账与原始文件保护

- `00_项目管理/Phase38_新增文件SHA256.csv`：14 个新增正式文件（不含两份 SHA 台账自身）；
- `00_项目管理/Phase38_修改文件SHA256.csv`：5 个修改跟踪文件（HEAD 旧 SHA → 新 SHA + bytes_after）：
  `README.md`、`00_项目管理/研究资料导航_2026-10-27.md`、`09_候选材料筛选/候选材料证据和GO_NO_GO_阶段归并版.md`、`AGENTS.md`、`99_执行报告/README.md`；
- 逐项重算验证；未修改任何 PDF/CIF/SI/SDF/历史 SHA 台账；
- Phase 38 内容提交 `3b0a39e`（`Phase 38: 六类候选方向系统证据审计`）已按用户指令 push 到 `origin/main`；本记录校正提交随后推送（见 §9）。

---

## 7. 清场

| 类型 | 去向 |
|---|---|
| 下载的 SU-102 SI PDF 与文本 | `.tmp/runs/2027-01-01/phase38_candidate_directions/sources/` |
| 计算输出（初稿 outputs 与最终 outputs_final） | `.tmp/runs/2027-01-01/phase38_candidate_directions/` |
| 证据登记表/矩阵构建临时脚本 | `.tmp/runs/2027-01-01/phase38_candidate_directions/build_evidence_register.py`、`build_matrix_and_sensitivity.py` |
| 全量测试/portability/导航日志 | 同目录 `unittest_full.log`、`unittest_full_verbose.log`、`portability.log`、`navigation.log` |
| `__pycache__`/`.pytest_cache` | 使用 `PYTHONDONTWRITEBYTECODE=1` 未生成；若有由本任务产生的缓存将移入同目录 |

- 未清空 `.tmp`；未覆盖既有同名档案；未删除受保护文件。

---

## 8. 最终状态

```text
BASELINE = 18d054514064e2c28d23d9e0af5e2bcf25ae0494
PHASE38 = COMPLETED (NON_WETLAB)
DELIVERABLES = 14 NEW FILES + 2 SHA LEDGERS (one new one modified)
EVIDENCE_REGISTER_ROWS = 87 (A15/B11/C16/D14/E17/F14)
DIRECTION_STATUS = A CONDITIONAL_GO (main 1); B HOLD_UNVERIFIED; C HOLD_UNVERIFIED;
                   D CONDITIONAL_GO (reserve, reclassify; true O2 sensor NO_GO);
                   E CONDITIONAL_GO (main 2, focused); F CONDITIONAL_GO (reserve)
UNIFIED_TOP1 = NOT_OUTPUT
CALCULATIONS = C1-C8 PROJECT_COMPUTED / MODEL_ASSUMPTION / ASSUMPTION_RANGE_ONLY
TESTS = 1008 (1003 pass, 5 skip; 8 new Phase38 tests)
PORTABILITY = PASS=11 WARN=1 FAIL=0 (Node.js absent)
NAVIGATION = 777 links, 0 issues, 6 historical .tmp warnings
WETLAB_DATA_COUNT = 0
REMOTE_HPC_JOBS = 0
CIF_MODIFICATIONS = 0
COMMIT_PUSH = YES_BY_USER_REQUEST (content commit 3b0a39e pushed; record-correction commit follows)
STAGE1 = STAGE1_NOT_RELEASED
OVERALL = NON_WETLAB_RESEARCH_ONLY
```

---

## 9. 用户授权的 Git 提交与推送

- 用户在本阶段完成后明确指令 `git push`。
- 已提交 Phase 38 全部交付：内容提交 `3b0a39e`（21 files changed，2779 insertions(+)，5 deletions(-)）；已推送 `18d0545..3b0a39e  main -> main`，`HEAD` 与 `origin/main` 一致。
- 本执行报告关于 commit/push 状态的记录随后通过独立记录校正提交更新并推送；未使用 force push、未改写已推送历史、未带入其他任务文件。

**一句话：** Phase 38 把六类候选方向从“听起来可行”拆成“结构是否真实、机制是否成立、IBD 是否匹配、剂量/安全边界在哪里、下一步能否用非湿实验推进”，并明确建议：**A（Zr-鞣花酸 SU-102）与 E（收窄为口服大分子载荷归因/质量平衡）作为主要方向；D/F 作为有条件的储备；B/C 暂缓；不强行选跨架构 TOP1。**
