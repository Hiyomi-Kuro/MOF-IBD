# Phase 39｜研究问题与执行路线

**阶段代号：** `SU102_DEEP_VERIFICATION_AND_ORAL_MACROMOLECULE_MOF_ATTRIBUTION`
**日期：** 2027-01-01
**执行基线：** `main` = `origin/main` = `55489a4daa53bbf6e1b745f2659b666d82f9b812`（Phase 38 记录提交）
**上游入口：** [Phase 38 执行报告](../99_执行报告/Phase38_执行报告.md)、[Phase 38 六类方向研究问题与执行路线](Phase38_六类候选方向研究问题与执行路线.md)、[Phase 38 Zr-鞣花酸 MOF 证据审计](../04_MOF_MCOF/Phase38_Zr-鞣花酸MOF证据审计.md)、[Phase 38 MOF 载药体系证据审计](../05_载药计算/Phase38_MOF载药体系证据审计.md)
**项目定位：** `NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH`
**本阶段性质：** 非湿实验深度证据审计 + 文献/结构/计量/剂量边界复核；**本项目湿实验数据 0 条**。

---

## 1. P0 基线核验与历史保护

| 检查 | 实际结果 |
|---|---|
| 分支 | `main`，跟踪 `origin/main` |
| `git rev-parse HEAD` | `55489a4daa53bbf6e1b745f2659b666d82f9b812` |
| `git rev-parse origin/main` | 同上；执行前 `HEAD...origin/main` = `0 0` |
| 工作区（执行前） | `git status --short` 为空；无未提交文件 |
| Phase 38 状态 | 已完成提交并推送；最新提交为记录校正提交 `55489a4` |
| 是否已有 Phase 39 成果 | 未发现 Phase 39 或同主题未归并成果 |
| 历史保护 | 未修改原始 PDF、SI、CIF、CCDC、SDF、CSV/JSON、计算结果、V6–V10 及 Phase 11–38 SHA 台账、Phase 35–38 结论 |
| Git 操作边界 | 未使用 `git reset --hard`、`git clean -fd`、覆盖 checkout 或 force push；本阶段按用户明确授权 commit/push |

**保护对象：** 原始 PDF/SI/结构文件、Phase 35–38 报告与结论、现有 MOF-808/UPA/CD-MOF/CUR-Zn 结构及计算资产、历史 `.tmp` 归档。本阶段不重写历史结论，不把 Phase 38 对 B、C、D、F 的判断带入本阶段改写；仅在直接新增证据时记录增量。

---

## 2. 本阶段只深入两条主线

Phase 38 将 A（Zr-鞣花酸 MOF，SU-102）与 E（MOF 口服大分子递送，收窄为归因/质量平衡）列为两个 `CONDITIONAL_GO` 主要方向。Phase 39 不重复六类材料筛选，只回答：

### A. SU-102

**核心假设：** SU-102 的结构化学特征能够在可接受的金属及反离子暴露下，为鞣花酸提供具有实际意义的口服递送或局部生物活性增益。

必须验证的前置条件：

1. 结构身份可追溯（官方 CIF/CCDC、空间群、拓扑、Zr 配位、化学计量、水合物/活化、DMA/Na/K 交换、配体化学变化）；
2. 胃肠道稳定性有直接依据（pH 1.2–1.5、pH 6–7、pH 7.5、PBS、胆汁盐、酶、黏液；区分 PXRD/ICP-MS/HPLC/BET 证明能力）；
3. DMA⁺ 可控（残余量、Na/K 交换效率、DMA-free 是否成立、潜在残留风险）；
4. Zr 浸出和剂量边界可评估（总金属、可浸出、可吸收、组织蓄积分开）；
5. 框架或释放配体具有合理的作用机制（M1/M2/M3 拆分；ROS/NLRP3/屏障/黏蛋白/菌群/GPR35；不得套用 Ce-MOF SOD/CAT）；
6. 相较游离 EA、SU-101 等存在明确差异化价值。

### E. MOF 口服大分子递送

**核心假设：** MOF 能够在口服胃肠道环境下为大分子载荷提供聚合物、EV 或物理混合体系不能完全替代的保护或递送优势。

必须验证：

1. MOF 的实际结构角色（孔道包载、表面吸附、静电组装、原位包埋、聚合物/EV 包覆、牺牲模板；不得把表面/包覆写成孔内载药）；
2. 大分子完整性（载药量、包封率、上清/洗液/固体/释放液/降解产物/不可回收的完整质量平衡）；
3. MOF 的独立贡献（游离大分子、空载 MOF、物理混合、载药 MOF、聚合物/涂层单独、MOF+涂层、非靶向 siRNA 七类对照）；
4. 质量平衡（DLC、EE、总回收、完整载荷回收、释放百分比、未回收分数；EE ≠ 回收率；缺失标 NR）；
5. 金属暴露（Zn/Mn/Zr 总投料、载体质量、剂量、释放/浸出、长期蓄积）；
6. 靶点与疾病机制匹配（siRNA/抗体 TNF-α 轴 M3 不等于 MOF 载体必要性）与临床转化（与口服小分子、注射生物制剂、LNP、EV、肠溶片、其他非 MOF 体系比较）。

### 最终必须回答的七个问题

1. SU-102 是否值得作为真正的口服 IBD 候选材料继续研究？
2. SU-102 的核心优势来自框架、鞣花酸释放，还是离子交换？
3. 胃酸稳定性、Zr 浸出及 DMA 残留是否构成不可接受的前置风险？
4. MOF 对 siRNA 和抗体的递送究竟贡献了什么？
5. 现有大分子递送论文是否真正证明了 MOF 的必要性？
6. 哪一种大分子递送架构具有最强的研究价值？
7. 两条主线是否应该继续并行，还是应当进一步收敛为一条？

**不预设两条主线都能通过最终门控；允许从 CONDITIONAL_GO 降级为 HOLD_UNVERIFIED 或 NO_GO。**

---

## 3. 继承与扩展的证据框架

### 3.1 M0–M4 结论等级（沿用 Phase 36–38）

- **M0**：只有结构/物性/计算/文献引用，无材料相关直接生物实验；
- **M1**：体外/离体/理化或描述性证据，无动物疾病模型；
- **M2**：体外 + 动物表型（或材料 + 动物），但无靶点特异性因果；
- **M3**：有靶点特异性因果证据（如 siRNA 敲低 + siNC、抗体中和/竞争 ELISA）；可同时有动物表型；
- **M4**：M3 + 体内靶点参与 + 独立重复 + 多层级读数；当前仍为 0。

### 3.2 A–E 证据属性（沿用 Phase 38）

| 属性 | 含义 |
|---|---|
| **A 生化/催化活性** | 无细胞体系明确材料功能（ROS 清除、酶动力学、释放、响应断裂） |
| **B 材料组分归因** | 能区分空载 MOF、游离药、物理混合、壳/水凝胶、金属/配体 |
| **C 靶点特异性因果** | 敲低、中和、阻断、救援 |
| **D 体内靶点参与** | 动物体内测得靶点变化 |
| **E 独立重复** | ≥2 个独立课题组/独立批次 |

**规则：** B ≠ C；D ≠ C；A ≠ B；动物表型不能自动升为 M3；综述/二手引用不计原始证据等级；Phase 39 对 Phase 38 的错标做显式更正（见 §5）。

### 3.3 八项硬门控 G1–G8（沿用）

G1 化学身份；G2 材料分类；G3 配体/客体；G4 给药途径；G5 结构完整性；G6 金属/含硒浸出；G7 因果证据；G8 来源可追溯。任一未过不得升级为“已证明”。

### 3.4 Phase 39 新增的安全/质量分层规则

1. **金属四层分开：** 总金属摄入 ≠ 可浸出金属 ≠ 可吸收金属 ≠ 组织蓄积金属；不得用总金属量或不可溶材料剂量直接推断毒性，也不得用“未测”写成“未浸出”。
2. **安全阈值：** 仅使用权威适用的公开限值；无适用口服阈值时明确写 `NR`，不编造 Zr 口服安全限值。Mn 采用 IOM 11 mg/day 与 EFSA 安全摄入 8 mg/day 作为外部参考；Zn 采用 IOM 40 mg/day；均非 IBD 专属或纳米材料专属阈值。
3. **反离子：** `DMA-free` 必须有定量低检出限证据；近完全交换不等于绝对无残留；残余 DMA 的亚硝化风险作为独立安全层，不以“天然存在于植物/动物”一笔带过。
4. **质量平衡：** 分别定义 DLC、EE、总质量回收、完整载荷回收、释放百分比、未回收分数；EE 不能当总回收；未检测到的载荷不能自动记 0。
5. **剂量重建：** 优先采用原论文实际剂量；文献缺载药量/金属含量时，载体质量与金属暴露写 `NR`，不自行补值；仅当论文同时给出合成投料量时才可计算 `FEED_STOICHIOMETRY` 并显式标注不是实测载药/暴露。
6. **结构来源：** 无法取得官方 CIF 时只能写“已发表结构/CCDC 元数据”，不得构造、修复或伪造 CIF；不得把原文结构参数写成项目独立计算结果。

---

## 4. 执行路线 P0 → P4

### P0｜基线、保护与盘点

1. 记录 HEAD/origin/分支/工作区；
2. 核对 Phase 38 报告、六类决策、SU-102 审计、MOF 载药审计、Phase 37 主报告与现有 MOF-808/UPA/CD-MOF 资产；
3. 建立临时目录 `.tmp/runs/2027-01-01/phase39/`。

### P1｜主线 A（SU-102）深度研究

- A1 原始结构/化学身份：Nature Water 2023 正文/SI、CCDC 2167934 DataCite 元数据与 CCDC Access Structures 访问记录、2025 Nat Commun SU-102 水吸附/离子交换 SI；
- A2 胃肠道稳定性证据矩阵：pH 1.2–1.5、pH 2、pH 3–12、pH 0/14、PBS、胆汁盐、酶、黏液；
- A3 三个独立安全体系：Zr 暴露、DMA⁺、长期安全性；
- A4 活性保留与机制归因：M1/M2/M3、M0–M4、A–E、邻苯二酚/酚羟基/Zr 价态/EA 释放/ROS/NLRP3/屏障/黏蛋白/菌群/GPR35；
- A5 差异化：游离 EA、Bi-SU-101、普通 Zr-多酚配位聚合物、MOF-808、其他抗氧化 MOF。

### P2｜主线 E（口服大分子）深度研究

- E1 四篇代表体系：UiO-66-NH₂@siRNA/EV、ZIF-8/siTNF/CaCO₃、Mn-ZIF/抗 TNF-α 抗体、Alginate@ZIF-8-siRNA；逐篇提取 DOI/SI、组成/合成、载荷、载药/EE、GI 保护、释放、靶点、剂量、金属、组织分布/安全；
- E2 孔径不匹配与载荷实际位置分类；
- E3 七类对照的统一归因矩阵；
- E4 统一质量平衡模型（公式、单位、检测方法、来源；缺失 NR）；
- E5 剂量—载体质量—金属负担（siRNA 与抗体分开；Mn/Zn/Zr；外层保护材料占比）；
- E6 临床转化比较（口服小分子、注射生物制剂、LNP、EV、肠溶片、其他非 MOF 体系）。

### P3｜科学假设与决策

- 分别建立可证伪假设（结构身份、GI 稳定性、DMA/Zr 边界、EA 释放/活性、MOF 必要性、完整性、质量平衡、金属暴露、靶点匹配）；
- 每条主线最终给出 `GO` / `CONDITIONAL_GO` / `HOLD_UNVERIFIED` / `NO_GO`；
- 不等于 Phase 38 的延续，不强行保留两条并行主线。

### P4｜交付、验收与清场

- 交付文件见 §6；
- 运行新增测试与全量 unittest；
- 运行 `check_portability.py` 与 `validate_workspace_navigation.py`；
- 生成新增/修改文件 SHA-256 台账；
- 临时文献、提取文本、计算输出、日志统一归档于 `.tmp/runs/2027-01-01/phase39/`；
- 保留所有历史 `.tmp` 内容，不清理旧归档；
- 按用户明确授权 commit + push（仅暂存本任务文件）。

---

## 5. 对 Phase 38 记录的显式更正（只改 Phase 39 台账，不改历史文件）

| 编号 | 原 Phase 38 记录 | Phase 39 复核结果 | 依据 |
|---|---|---|---|
| C39-01 | E03 Cui 2025 “siRNA vs siNC” | **全文/补充材料无 siNC 对照**；只有 free TNF-α siRNA、空载 UiO-66-NH₂、EV、EV@UiO-66、UiO-66@siRNA、EV@UiO-66@siRNA；靶点因果降为 M2（siRNA 相关但序列特异性未证） | Cui 2025 PMC12007195 全文、SI MOESM1 |
| C39-02 | E06 Gao 2022 文章号 `20, 384` | 正确为 **`20, 404`** | Crossref / PubMed 36064365 |
| C39-03 | E03 Cui 2025 “correction” 被列为数据相关风险 | 更正 DOI `10.1186/s12951-025-03413-y` 仅更正通讯作者署名，**未改数据/图/方法** | Springer correction 页面、Crossref |
| C39-04 | Phase 38 SU-102 “DMA 可部分 Na/K 交换（EDX 1.6–1.7）” | 2023 短时协议为部分交换；**2025 两次 1 天 1 M 盐交换达到 Li 99.75%、Na 98.25%、K 98.95%、Mg 95.7%**，但残余 DMA 0.005–0.086/Zr，仍非绝对 DMA-free | Nat Commun 2025 SI Table S1 |
| C39-05 | Phase 38 SU-102 “pH 0 → EA 水合物；pH 3–12 稳定” | 补充：**pH 2 SMT 吸附后 PXRD 峰位保留但强度变化**（SI Fig 33b）；pH 1.2 仍 NR；**PXRD 保留不等于孔隙完整**（水热后 PXRD 保留但 BET 472→361 m²/g） | Nature Water 2023 SI Figs 22/33 |
| C39-06 | Phase 38 E05 “Mn release measured in GI fluids” | 确认有 Mn 释放曲线（Fig. S10/S17），但**无 Mn 组织分布/浸出/长期安全**；mAb-MHPE EE 99.69% 只见于 2025 CRS 非同行评审幻灯片，论文正文/SI 无数值；Mn-ZIF 无 PXRD/BET | Chen 2026 正文/SI；CRS slide |
| C39-07 | Phase 38 E04/E05/E06 默认称 ZIF-8/Mn-ZIF MOF | 三篇原始论文均**未提供 PXRD/BET**（Cui 有 XRD/BET）；Wu/Chen/Gao 的“MOF”身份为合成推断，G1/G2 只能 `PARTIAL/UNVERIFIED` | 逐篇正文/SI 检索 |

> 以上更正只进入 Phase 39 台账、审计与决策；Phase 38 历史文件保持原字节，不重写。

---

## 6. 计算与文献登记（本阶段新增）

脚本：`07_科研代码/scripts/phase39_deep_audit.py`（Python 3.12 标准库；输出目录必须不存在，拒绝覆盖）。测试：`07_科研代码/tests/test_phase39_deep_audit.py`。

| ID | 问题 | 方法/公式 | 关键输入 | 输出/状态 |
|---|---|---|---|---|
| C1 | SU-102 各水合/交换形态化学计量与质量分数 | 摩尔质量加和；wt% = 组分摩尔质量/总摩尔质量；交换率 = (2−DMA/Zr)/2 | 2023 正文/SI；2025 SI Table S1 | `PROJECT_COMPUTED`（基于已发表式，不是 CIF 重算） |
| C2 | DMA 残余与 NDMA 最坏情景 | DMA 质量→摩尔→NDMA 摩尔；100% 转化与 Mirvish 1970 示例产率 0.0275%；FDA NDMA AI 96 ng/day | 2025 SI；Mirvish 1970；FDA 2024 | `MODEL_ASSUMPTION`，非实测 NDMA |
| C3 | Zr 总/浸出/吸收情景 | 5 mg/kg 小鼠情景（锚定 SU-101 剂量，非 SU-102 实测）；HED=×3/37；浸出 0.1–100%；吸收 0.1/0.7/100%（Greiter 2011；ICRP 1989） | 2023 式；LOKELMA 标签 | `MODEL_ASSUMPTION`；**口服 Zr 限值 NR** |
| C4 | SU-101/SU-102/游离 EA 对照 | 理想式质量分数；SU-101 无水核心 C14H6Bi2O11；SU-102 水合物 | 2020 JACS；2023 Nature Water | `PROJECT_COMPUTED` |
| C5 | Cui/Wu/Chen/Gao 剂量与载体质量边界 | siRNA 质量 = nmol × MW（13.5–17.5 kDa，20 g 小鼠假设）；mAb 10 mg/kg；载体质量仅在 LC/投料可算时计算 | 四篇原始论文/SI | `LITERATURE_DERIVED` + `MODEL_ASSUMPTION`；缺失 LC 标 NR |
| C6 | Mn-ZIF 投料 Mn 上界 | 1.975 mg MnCl₂·4H₂O × Mn 质量分数 / 0.5 mg mAb；×10 mg/kg mAb → HED | Chen 2026 Methods；IOM 2001；EFSA 2023 | `FEED_STOICHIOMETRY_UPPER_BOUND`，非实测 Mn 暴露 |
| C7 | 质量平衡审计 | DLC、EE、总回收、完整载荷回收、释放%、未回收% 定义；EE 不等于回收；缺失 NR | 四篇论文/SI | `LITERATURE_AUDIT`；全部 `INCOMPLETE_MASS_BALANCE` |
| C8 | SU-102 配体官能团/价态审计 | 4 个酚羟基中 3 个去质子化/配位、1 个保留 H 键；Zr(IV) d⁰ 无 Ce 型价态循环 | 2023 正文/SI；2025 SI | `PROJECT_CHEMICAL_ACCOUNTING` |
| C9 | DOI/题录/更正核验 | Crossref/Europe PMC/DataCite；撤稿/更正检查 | 2027-01-01 | `SOURCE_VERIFIED`；Cui 更正为署名更正 |
| C10 | CCDC CIF 获取尝试 | CCDC Access Structures 检索/下载；DataCite 元数据 | 2027-01-01 | `ATTEMPTED_BLOCKED_INTERACTIVE_VALIDATION`；**无 CIF，不伪造** |

**未运行：** 生产级 DFT、MD、GCMC、PMF、HPC；未新增软件依赖；未修改任何结构 CIF。

---

## 7. 交付文件

| 类型 | 路径 |
|---|---|
| 路线（本文件） | `00_项目管理/Phase39_研究问题与执行路线.md` |
| SU-102 审计 | `04_MOF_MCOF/Phase39_SU-102口服可行性与机制归因审计.md` |
| 大分子递送审计 | `05_载药计算/Phase39_MOF口服大分子递送架构与归因审计.md` |
| 候选决策 | `09_候选材料筛选/Phase39_两条主线比较与GO_NO_GO决策.md` |
| 文献增量登记 | `01_科研文献/Phase39_核心文献增量证据登记表.csv` |
| SU-102 门控矩阵 | `09_候选材料筛选/Phase39_SU-102关键门控矩阵.csv` |
| 大分子归因矩阵 | `09_候选材料筛选/Phase39_大分子递送归因矩阵.csv` |
| 剂量与金属暴露边界 | `09_候选材料筛选/Phase39_剂量与金属暴露边界.csv` |
| 大分子质量平衡审计 | `09_候选材料筛选/Phase39_大分子质量平衡审计.csv`（E4 直接配套，非平行报告） |
| 计算脚本 | `07_科研代码/scripts/phase39_deep_audit.py` |
| 新增测试 | `07_科研代码/tests/test_phase39_deep_audit.py` |
| 执行报告 | `99_执行报告/Phase39_执行报告.md` |
| SHA 台账 | `00_项目管理/Phase39_新增文件SHA256.csv`、`Phase39_修改文件SHA256.csv` |

**同步更新：** 根 `README.md`、`00_项目管理/研究资料导航_2026-10-27.md`、`09_候选材料筛选/候选材料证据和GO_NO_GO_阶段归并版.md`、`AGENTS.md`、`99_执行报告/README.md`。

---

## 8. 完成定义与边界

```text
PHASE39 = SU102_DEEP_VERIFICATION_AND_ORAL_MACROMOLECULE_MOF_ATTRIBUTION
PROJECT_SCOPE = NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH
BASELINE = 55489a4daa53bbf6e1b745f2659b666d82f9b812
USER_WETLAB_DATA = WILL_NOT_BE_PROVIDED
WETLAB_DATA_COUNT = 0
CIF_OBTAINED = NO (CCDC interactive validation; no fabricated CIF)
NEW_HPC_JOBS = 0
NEW_DFT_MD_GCMC_PMF = 0
PHASE38_B_C_D_F_DECISIONS = UNCHANGED
GIT_PUSH = AUTHORIZED_BY_USER
```

**一句话：** Phase 39 的任务不是为 Phase 38 的两个 `CONDITIONAL_GO` 背书，而是把它们拆成可证伪的前置条件；如果证据不足，就明确降级、收窄或停止。
