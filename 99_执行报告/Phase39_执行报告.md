# Phase 39 执行报告

**阶段代号：** `SU102_DEEP_VERIFICATION_AND_ORAL_MACROMOLECULE_MOF_ATTRIBUTION`
**研究方向：** `SU-102 Zr-ELLAGATE ORAL FEASIBILITY + ORAL MACROMOLECULE MOF DELIVERY ATTRIBUTION`
**日期：** 2027-01-01
**执行基线：** `main` = `origin/main` = `55489a4daa53bbf6e1b745f2659b666d82f9b812`（Phase 38 记录提交）
**项目定位：** `NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH`
**性质：** 非湿实验深度验证与证据审计；**本项目湿实验数据 0 条；Stage 1 `STAGE1_NOT_RELEASED`；不运行新 DFT/MD/GCMC/PMF/HPC；git push 已获用户明确授权。**

---

## 1. Git 基线与历史保护

| 检查 | 结果 |
|---|---|
| `git rev-parse HEAD` | `55489a4daa53bbf6e1b745f2659b666d82f9b812` |
| `git rev-parse origin/main` | 同上 |
| 分支/远程关系 | `main` 跟踪 `origin/main`；执行前 `HEAD...origin/main` = `0 0`，无分叉 |
| 执行前工作区 | `git status --short` 为空；无未提交文件 |
| Phase 38 状态 | 已完成提交与推送；最新提交为记录校正提交 `55489a4` |
| Phase 39 既有成果 | 无；本阶段首次建立 |
| 受保护对象 | 原始 PDF/SI/CIF/CCDC/SDF/CSV/JSON、历史计算结果、V6–V10 与 Phase 11–38 SHA 台账、Phase 35–38 结论与报告、Zeo++ 源码树均未修改 |
| Git 操作 | 未执行 `git reset --hard`、`git clean -fd`、覆盖 checkout、rebase 或 force push；按用户明确授权在末尾 commit/push |

**工作区边界：** 本阶段只新增 Phase 39 文件并更新根 `README.md`、`00_项目管理/研究资料导航_2026-10-27.md`、`09_候选材料筛选/候选材料证据和GO_NO_GO_阶段归并版.md`、`AGENTS.md`、`99_执行报告/README.md`；未修改任何历史 PDF/CIF/SI/SDF/历史 SHA 台账/Phase 38 报告正文。

---

## 2. 本阶段做了什么

### P0｜基线、保护与盘点

1. 核对 HEAD/origin/分支/工作区与 Phase 38 提交推送状态；
2. 阅读 Phase 38 执行报告、六类方向决策、SU-102 证据审计、MOF 载药证据审计、Phase 37 主报告、现有 MOF-808/UPA/CD-MOF 资产；
3. 清点《Phase 38 候选方向文献证据登记表》A/E 行；
4. 建立临时目录 `.tmp/runs/2027-01-01/phase39/`（sources/outputs/logs）。

### P1｜主线 A：SU-102 深度验证

- **A1 结构/化学身份：** 重新提取 *Nature Water* 2023 正文/SI、CCDC 2167934 DataCite 元数据、2025 *Nature Communications* SU-102 水吸附/离子交换正文与 SI；尝试官方 CCDC Access Structures 下载，遇到交互式验证/captcha，**未取得 CIF，未构造/伪造 CIF**；复核 `R-3c`、`pts`、孤立 ZrO8 CN=8、12 Å 通道、水合/活化式、电荷平衡、Li/Na/K/Mg/TMA 交换、残余 DMA、官能团化学变化；区分已发表结构/CCDC 元数据/文献推测/本项目公式层计算。
- **A2 胃肠道稳定性：** 环境矩阵覆盖 pH 1.2–1.5/SGF、pH 2、pH 3–12、pH 0/14、PBS 37 °C、胆汁盐、酶、黏液、水处理配体浸出；区分 PXRD/ICP-MS/HPLC/BET 证明能力；补入 pH 2 SMT PXRD（峰位保留、强度变）与水热后 PXRD 保留但 BET 472→361 m²/g 的反例；明确不得插值、不得将 PXRD 当全结构完整；分析肠溶包衣的可行性与归因混杂。
- **A3 安全：** 建立 Zr 总/浸出/吸收/蓄积四层情景（5 mg/kg 小鼠仅为锚定 SU-101 剂量的情景）；纳入人 Zr 吸收 0.1–0.7%、ICRP 骨沉积/长期滞留、LOKELMA 不吸收硅酸锆对照、EPA PPRTV 无口服限值；残余 DMA/NDMA 最坏情景与示例产率情景；长期安全缺口。
- **A4 机制：** M1/M2/M3、M0–M4、A–E；邻苯二酚占位/残余酚羟基/Zr(IV) 价态/光催化促 ROS 风险；EA 释放与游离 EA 机制适用性；明确不得套用 Ce-MOF SOD/CAT。
- **A5 差异化：** 对比游离 EA、Bi-SU-101、普通 Zr-多酚 CP、MOF-808、其他抗氧化 MOF；判断 SU-102 独立价值。

### P2｜主线 E：MOF 口服大分子递送

- **E1 四篇逐篇复核：** Cui 2025（UiO-66-NH₂@siRNA/EV，PMC/SI/correction）；Wu 2023（ZIF-8/siTNF/GSH@CaCO₃，Elsevier SI Table S1/S2）；Chen 2026（Mn-ZIF/mAb+HA-PEG+ES100，Elsevier SI + 2025 CRS 幻灯片）；Gao 2022（Alginate@ZIF-8-siRNA，20:404；无 SI/LC）。
- **E2 孔径/位置：** siRNA ~20 Å、抗体 ~100–150 Å 不能进入 UiO-66 ~6 Å / ZIF-8 3.4 Å / 未证 Mn-ZIF；分类为表面吸附、原位包埋/occlusion、聚合物/EV 包覆，非孔内载药。
- **E3 归因：** 四篇 × 7 类对照（游离载荷、空载 MOF、物理混合、载药 MOF、聚合物/涂层单独、MOF+涂层、非靶向 siRNA）共 32 行矩阵；确认物理混合四篇全缺、MOF 必要性全部未证。
- **E4 质量平衡：** 定义 DLC、EE、总质量回收、完整载荷回收、释放百分比、未回收分数；逐篇审计；确认四篇 LC 全 NR、EE 不可当回收、缺失流股全部 NR。
- **E5 剂量/金属：** Cui 200 nmol 剂量与 1 mg/2 nmol 投料不闭合（反算 100 mg MOF/鼠、5 g/kg、Zr 1.56–1.64 g/kg）；Wu/Gao LC 缺失不补值；Chen Mn:mAb 投料 1.097 w/w，10 mg/kg mAb 时 Mn 投料上界成人 62.2 mg/day（IOM UL 11 的 566%、EFSA 8 的 778%）；ZN/Zr/Ca 浸出均 NR。
- **E6 临床转化：** 对比口服小分子、注射生物制剂、LNP+肠溶微球、乳源外泌体、ColoPulse/糖玻璃 infliximab 片、口服 SOR102 等；判断 MOF 尚未解决现有技术无法解决的问题。
- **Phase 38 更正：** Cui 无 siNC（Phase38 E03 误记“siRNA vs siNC”），降为 M2；Gao 文章号 20:404（非 384）；Cui correction 仅通讯作者署名；Wu/Chen/Gao 无 XRD/BET，MOF 身份仅为合成推断。

### P3–P4｜假设、决策、交付与验收

- 建立可证伪假设与停止/重开条件；
- A = `HOLD_UNVERIFIED`（退出并行口服材料主线，仅保留窄结构/阳离子交换储备）；
- E = `CONDITIONAL_GO`（仅“载体必要性/质量平衡/金属安全”归因程序；MOF 必要性未证；Mn-ZIF/mAb 当前形式 `NO_GO`）；
- **两条主线收敛为一条（E 归因程序）**；不输出统一 TOP1；
- 生成结构化 CSV、计算脚本/测试、SHA 台账、更新导航/README/AGENTS/归并入口；
- 运行测试、portability、导航、链接/CSV/SHA 核验；临时产物归档到 `.tmp/runs/2027-01-01/phase39/`。

---

## 3. 交付文件

| 类型 | 路径 |
|---|---|
| 路线 | `00_项目管理/Phase39_研究问题与执行路线.md` |
| SU-102 审计 | `04_MOF_MCOF/Phase39_SU-102口服可行性与机制归因审计.md` |
| 大分子递送审计 | `05_载药计算/Phase39_MOF口服大分子递送架构与归因审计.md` |
| 候选决策 | `09_候选材料筛选/Phase39_两条主线比较与GO_NO_GO决策.md` |
| 文献增量登记表 | `01_科研文献/Phase39_核心文献增量证据登记表.csv` |
| SU-102 门控矩阵 | `09_候选材料筛选/Phase39_SU-102关键门控矩阵.csv` |
| 大分子归因矩阵 | `09_候选材料筛选/Phase39_大分子递送归因矩阵.csv` |
| 剂量与金属暴露边界 | `09_候选材料筛选/Phase39_剂量与金属暴露边界.csv` |
| 大分子质量平衡审计 | `09_候选材料筛选/Phase39_大分子质量平衡审计.csv` |
| 计算脚本 | `07_科研代码/scripts/phase39_deep_audit.py` |
| 新增测试 | `07_科研代码/tests/test_phase39_deep_audit.py` |
| 执行报告（本文件） | `99_执行报告/Phase39_执行报告.md` |
| SHA 台账 | `00_项目管理/Phase39_新增文件SHA256.csv`、`00_项目管理/Phase39_修改文件SHA256.csv` |

**同步更新：** `README.md`、`00_项目管理/研究资料导航_2026-10-27.md`、`09_候选材料筛选/候选材料证据和GO_NO_GO_阶段归并版.md`、`AGENTS.md`、`99_执行报告/README.md`。

---

## 4. 关键科学发现

### 4.1 A. SU-102

- 已发表结构真实：`R-3c`、`pts`、孤立 `ZrO8` CN=8、12 Å 1D 通道、ellagate 为框架配体、CCDC 2167934 元数据可核；**官方 CIF 因交互验证未取得，无本地 CIF，无独立精修**。
- 2025 年两次 1 天 1 M 盐交换给出 Li 99.75%、Na 98.25%、K 98.95%、Mg 95.7%、TMA ~100%；残余 DMA 0.005–0.086/Zr（Na 0.18 wt%、K 0.10 wt%、Mg 0.44 wt%），**近完全但非绝对 DMA-free**。
- pH 3–12/PBS 稳定；pH 0 转化为 EA 水合物；pH 2 PXRD 峰位保留但强度变化；**pH 1.2–1.5/SGF 仍 NR，不得插值**；水热后 PXRD 保留但 BET 472→361 m²/g，**PXRD 不足**。
- Zr 浸出 NR、无权威口服 Zr 限值；5 mg/kg 情景总 Zr 2.73–3.31 mg/day 成人；若 100% 浸出 + 0.1–0.7% 吸收系统暴露 0.003–0.020 mg/day，但骨长期滞留；LOKELMA 为不吸收硅酸锆，不能等同。
- 残余 DMA 的 NDMA 情景：Na 型 100% 亚硝化上界约 82,000 ng/day（AI 96 ng/day）；示例低产率 0.0275% 约 23 ng/day；未测 NDMA；必须规格化。
- EA 释放无胃肠数据；抗氧化保留无数据；catechol 被占用；Zr(IV) 无 Ce 型氧化还原；可见光 2.73 eV 光催化有促 ROS 反向可能；M3 仅阳离子交换材料功能（atenolol 吸附 ~20 wt%、NaCl 再生），不适用于 EA。
- 与 SU-101/游离 EA 的独立差异化未证；SU-101 已有 5 mg/kg 口服 DSS 摘要级 M2 且 pH 2–14 更稳；SU-102 无 IBD 数据。→ **`HOLD_UNVERIFIED`**。

### 4.2 E. MOF 口服大分子

- 四篇均未证明 MOF 必要性；实际位置为表面吸附（Cui）/原位包埋（Wu/Gao/Chen）/壳或 EV 包覆，**无孔内载药**。
- 仅 Cui 有 XRD/BET（UiO-66 型，混合 linker NH₂-BDC ~5.04 mol%）；Wu/Chen/Gao 无 PXRD/BET。
- 保护/靶向/活性主要来自 EV（Cui）、CaCO₃+GSH（Wu）、HA-PEG+ES100+Mn（Chen）、alginate（Gao）；物理混合四篇全缺。
- 四篇 LC 全 NR、质量平衡全缺；EE 仅 Wu 68.84%/GSH LE 37.45%、Gao 84.2/79.3%、Chen 94.64%，Cui 仅图无数值。
- Meta：Cui 200 nmol 与制备投料不闭合（反算 100 mg MOF/鼠、5 g/kg、Zr 1.56–1.64 g/kg；成人 8.85–9.33 g Zr/day 情景）；Chen Mn 投料上界 62.2 mg/day 成人 > IOM UL 11 mg/day 5.7 倍；Wu/Gao Zn/Ca NR；Cui Zr NR。
- Cui 无 siNC（Phase 38 误记）降为 M2；Wu M3（siNC；存在文字数据不一致）；Chen M3（TNF 中和/竞争 ELISA；Mn 混杂）；Gao M2（弱）。
- 研究价值最高：**UiO-66-NH₂@siRNA/EV**（唯一 XRD/BET 结构、相对可拆分；须先修剂量/LC/siNC/Zr）；次选 Wu；Mn-ZIF/mAb 当前 Mn 安全不合格；Gao 最低。
- 非 MOF 临床/前临床对照（LNP+肠溶微球、乳源外泌体、ColoPulse、糖玻璃片、口服 SOR102）说明 MOF 当前无独特临床增量。→ **E 仅 `CONDITIONAL_GO` 归因程序；收敛为 E；A HOLD。**

---

## 5. 门控与计算登记

### 5.1 状态汇总

| 主线 | 关键门控 | 状态 |
|---|---|---|
| A SU-102 | G1 结构 | 已发表结构 PASS；官方 CIF 未取得、无独立重算 PARTIAL |
| A SU-102 | G2 分类/配体角色 | MOF、EA 框架配体 PASS |
| A SU-102 | G5 胃肠完整性 | pH 1.2/SGF NR；pH 0 解体；PXD 不足；FAIL/PARTIAL |
| A SU-102 | G6 Zr 浸出 | NR（无口服限值） |
| A SU-102 | G7 因果/机制 | M0（无 IBD）；M3 仅材料功能；FAIL |
| A SU-102 | 总体 | `HOLD_UNVERIFIED` |
| E 口服大分子 | G1 结构 | 仅 Cui XRD/BET；3/4 PARTIAL/FAIL |
| E 口服大分子 | G3 载荷位置 | 无孔内；表面/包埋/包覆 PASS 分类 |
| E 口服大分子 | G5 质量平衡 | 四篇全部 INCOMPLETE；LC NR |
| E 口服大分子 | G6 金属 | Zr/Zn/Ca NR；Mn 上界超 UL；FAIL |
| E 口服大分子 | G7 因果 | Wu/Chen M3 靶点；Cui/Gao M2；载体必要性未证 |
| E 口服大分子 | 总体 | `CONDITIONAL_GO` 仅归因程序；Mn-ZIF/mAb 当前 `NO_GO` |

### 5.2 计算与数据输出（`.tmp/runs/2027-01-01/phase39/outputs_final/`）

- `phase39_calculations.json`：全部指标、情景、假设、行数；
- `Phase39_核心文献增量证据登记表.csv`（36 行：A 13 / S 10 / E 13）；
- `Phase39_SU-102关键门控矩阵.csv`（25 行）；
- `Phase39_大分子递送归因矩阵.csv`（32 行：四篇 × 7 对照 + 总评）；
- `Phase39_剂量与金属暴露边界.csv`（47 行）；
- `Phase39_大分子质量平衡审计.csv`（4 行）。

**边界：** 全部为文献/监管值或显式 `MODEL_ASSUMPTION`/`FEED_STOICHIOMETRY`；NR 保持 NR；未把 5 mg/kg 情景写成 SU-102 实测剂量；未把 NDMA 情景写成实测；未运行生产级计算；未引入新依赖。

---

## 6. 工程验收

### 6.1 新增测试

- `07_科研代码/tests/test_phase39_deep_audit.py`：8 项（SU-102 公式/交换、DMA/NDMA、比较物/大分子指标、NR 情景、输出行数/拒绝覆盖、Phase38 更正、交付 CSV/文档）→ **8/8 PASS**。

### 6.2 全量 unittest

- 环境：`.venv/bin/python` Python 3.12.16；`PYTHONPATH=07_科研代码/src:07_科研代码/scripts:07_科研代码/tests:07_科研代码/environments/python-3.12.10-site-packages`；`PYTHONDONTWRITEBYTECODE=1`。
- 结果：**1016 项，OK (skipped=5)**，退出码 0；日志 `.tmp/runs/2027-01-01/phase39/logs/unittest_full.log`。
- 相比 Phase 38 基线 1008 项（1003 通过、5 跳过）新增 8 项 Phase 39 测试；无回归。
- 测试通过不等于科研结论成立；本阶段无湿实验/无 HPC。

### 6.3 Portability

- `.venv/bin/python 07_科研代码/scripts/check_portability.py`：退出码 0；结果 `PASS=11 WARN=1 FAIL=0`（Linux 环境 Node.js 缺失的历史工作簿重建 warning，非本阶段引入）；日志 `.tmp/runs/2027-01-01/phase39/logs/portability.log`。

### 6.4 导航

- `.venv/bin/python 07_科研代码/scripts/validate_workspace_navigation.py`：退出码 0；详细计数见 `.tmp/runs/2027-01-01/phase39/logs/navigation.log`；历史 `.tmp` warning 保持原样。

### 6.5 SHA 台账与原始文件保护

- `00_项目管理/Phase39_新增文件SHA256.csv`：新增正式文件（不含两份 SHA 台账自身）；含本报告。
- `00_项目管理/Phase39_修改文件SHA256.csv`：5 个修改跟踪文件（HEAD 旧 SHA → 新 SHA + bytes_after）：
  `README.md`、`00_项目管理/研究资料导航_2026-10-27.md`、`09_候选材料筛选/候选材料证据和GO_NO_GO_阶段归并版.md`、`AGENTS.md`、`99_执行报告/README.md`。
- 逐项重算验证；未修改任何 PDF/CIF/SI/SDF/历史 SHA 台账。
- Markdown 链接与 CSV 已核验；`.tmp` 输出目录/源文件/日志已归档至 `.tmp/runs/2027-01-01/phase39/`。

---

## 7. 清场

| 类型 | 去向 |
|---|---|
| 文献下载/提取：SU-102 Nature 文章 HTML、SI PDF、2025 Nat Commun 文章/SI PDF、CUI SI .doc、WU/CHEN SI .docx、CCDC DataCite JSON、CRS 幻灯片、本地 PDF 提取文本 | `.tmp/runs/2027-01-01/phase39/sources/` |
| 计算输出（最终/历史修订/测试输出） | `.tmp/runs/2027-01-01/phase39/outputs_final/` 及 `outputs_test*/`、`outputs_final_pre_revision/` |
| 全量测试/portability/导航日志 | `.tmp/runs/2027-01-01/phase39/logs/` |
| `__pycache__`/`.pytest_cache` | 使用 `PYTHONDONTWRITEBYTECODE=1`；未生成；如产生将移入 logs 子目录 |

- 未清空 `.tmp`；未覆盖既有 Phase 38 归档；未删除受保护文件；`/tmp/opencode` 中的外部临时提取物不作为项目交付（项目内 `.tmp/runs/.../sources` 保存关键来源副本）。

---

## 8. 最终状态

```text
BASELINE = 55489a4daa53bbf6e1b745f2659b666d82f9b812
PHASE39 = COMPLETED (NON_WETLAB)
DELIVERABLES = 12 NEW FORMAL FILES + 5 MODIFIED FILES + 2 SHA LEDGERS
LITERATURE_INCREMENT_ROWS = 36 (A13/S10/E13)
SU102_GATE_ROWS = 25
MACROMOLECULE_ATTRIBUTION_ROWS = 32
DOSE_METAL_BOUNDARY_ROWS = 47
MASS_BALANCE_AUDIT_ROWS = 4
DECISION_A = HOLD_UNVERIFIED (NOT_ORAL_CANDIDATE; narrow structural/ion-exchange reserve)
DECISION_E = CONDITIONAL_GO (attribution/mass-balance/metal-safety program ONLY; not material recommendation)
MOF_NECESSITY = NOT_PROVEN
CONVERGENCE = ONE LINE (E attribution program); A HOLD, NOT PARALLEL
UNIFIED_TOP1 = NOT_OUTPUT
TESTS = 1016 (1011 pass, 5 skip; 8 new Phase39 tests)
PORTABILITY = PASS=11 WARN=1 FAIL=0 (Node.js absent)
NAVIGATION = exit 0; see logs/navigation.log
WETLAB_DATA_COUNT = 0
REMOTE_HPC_JOBS = 0
CIF_OBTAINED = NO (CCDC interactive validation; no fabricated CIF)
NEW_DFT_MD_GCMC_PMF = 0
STAGE1 = STAGE1_NOT_RELEASED
OVERALL = NON_WETLAB_RESEARCH_ONLY
COMMIT_PUSH = AUTHORIZED_BY_USER; performed at end of phase (only Phase39 files)
```

---

## 9. 用户授权的 Git 提交与推送

- 用户在本阶段任务书中明确授权 `git push`。
- 本阶段末尾仅暂存 Phase 39 新增/修改文件与 SHA 台账，检查 `git status`/`git diff --cached` 后提交并推送至 `origin/main`；不使用 force push、不改写已推送历史、不带入其他任务文件。
- 若远程有新提交，按 AGENTS.md 使用 `git pull --rebase` 解决冲突并重新验证后再推送。

**一句话：** Phase 39 把两个 Phase 38 `CONDITIONAL_GO` 收敛为一个可证伪的归因程序：SU-102 因胃酸稳定性、Zr 浸出、DMA/NDMA、EA 释放/活性均未过而降为 `HOLD_UNVERIFIED`；MOF 口服大分子体系有真实靶点/药效线索，但四篇均未证明 MOF 必要性，当前只能以统一质量平衡、七类归因和金属安全边界继续推进，且 Mn-ZIF/mAb 当前形式因 Mn 暴露不合格为 `NO_GO`。
