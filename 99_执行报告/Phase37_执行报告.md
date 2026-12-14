# Phase 37 执行报告

**阶段代号：** `IBD_MECHANISM_DRIVEN_MOF_MATCHING_AND_DEEP_CANDIDATE_SCREENING`
**研究方向：** `MOF FOR IBD: MECHANISM–MATERIAL MATCHING, STRUCTURAL-CHEMICAL FEASIBILITY AND CAUSAL EVIDENCE`
**日期：** 2026-12-14
**执行基线：** `origin/main` = `0fee90419ea4088a94b56c0f73cc4aa7fc6a2c56`（Phase 36 发布提交）
**性质：** `NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH`；**本项目湿实验数据 0 条。**

---

## 1. Git 基线与历史保护

| 检查 | 结果 |
|---|---|
| `git rev-parse HEAD` | `0fee90419ea4088a94b56c0f73cc4aa7fc6a2c56` |
| `git rev-parse origin/main` | `0fee90419ea4088a94b56c0f73cc4aa7fc6a2c56` |
| `git ls-remote origin refs/heads/main` | `0fee90419ea4088a94b56c0f73cc4aa7fc6a2c56` |
| 工作区状态（基线时） | `## main...origin/main`；唯一未跟踪路径为 `02_GitHub工具/third_party/zeopp-lsmo/source/`（受保护 Zeo++ 源码）；Phase 37 执行后新增文件为未跟踪，见下方最终状态 |
| Phase 36 新增文件 SHA | 10/10 存在，字节数与 SHA-256 全部一致 |
| Phase 36 修改文件 SHA | 4/4 存在，`sha256_after` 与字节数全部一致 |

- 未执行 `git reset --hard`、`git clean -fd`、覆盖性 checkout、rebase 或任何 push。
- 未修改任何原始 PDF/SI/CIF/CCDC/SDF/CSV/JSON；未修改 Phase 36 历史报告与评分；未修改 V9/V10 证据与历史 SHA 台账。
- 最终 `git status --short` 显示 **4 个已修改跟踪文件**（`README.md`、`00_项目管理/研究资料导航_2026-10-27.md`、`09_候选材料筛选/候选材料证据和GO_NO_GO_阶段归并版.md`、`AGENTS.md`）与 Phase 37 新增文件；**无 PDF/CIF/SI/历史 SHA 台账改动**。
- 本阶段交付全部留在工作区，未 commit、未 push。

---

## 2. 本阶段做了什么

### P0｜基线与证据边界

1. 核验 Git 与 Phase 36 SHA。
2. 定位并阅读原始全文：Dou 2023、Si 2025、Zhao 2025、Liang 2026、Cui 2025、Wu 2023、Chen 2026 等。
3. 只读复核三份 CCDC CIF、V9/V10 结构审计、Phase 35 结构身份审计。
4. 建立 A–E 证据属性、硬门控 G1–G8、计算登记与证伪/停止条件。

### P1｜三条主线深挖

- **A｜HUR-H₂S**：材料四层拆解（UiO-66 / CR / UR / HUR）→ Cu 价态 → 检测方法 → 物种分布 → 化学计量 → 容量上限 → 机制链 → 与 MOF-808 的节点比较。
- **B｜CD-MOF**：C01/C02 分开 → CCDC 1967053/54/55 审计 → DCM 相变触发 → 峰位匹配 → GI 稳定性证据表 → 组分归因 → 孔道计算可用性判定。
- **C｜CUR-Zn**：投料/配位 → 七项身份门控 → 孔隙数据一致性 → 框架化增益 → Zn/CUR/L1 归因 → 安全/批次。

### P2｜基准、矩阵与决策

- TNF-α 三体系八项比较（C05/C04/C08）；
- ROS/RNS 储备线风险比较（C11/C12/C13/C10）；
- 机制—材料匹配矩阵（32 行）与因果/反证矩阵（25 行）；
- Phase 36 评分 12 项复核；
- 分赛道 `CONDITIONAL_GO` / `HOLD_UNVERIFIED` / `NO_GO_FOR_ORAL`。

---

## 3. 交付文件

| 类型 | 路径 |
|---|---|
| 研究问题与路线 | `00_项目管理/Phase37_研究问题与执行路线.md` |
| H₂S 主线 | `04_MOF_MCOF/Phase37_HUR-H2S化学机制与容量边界.md` |
| CD-MOF 主线 | `04_MOF_MCOF/Phase37_CD-MOF相态配方匹配与GI稳定性.md` |
| CUR-Zn 主线 | `04_MOF_MCOF/Phase37_CUR-Zn框架身份与框架化增益审计.md` |
| 筛选主报告 | `09_候选材料筛选/Phase37_机制驱动MOF候选筛选主报告.md` |
| 匹配矩阵 | `09_候选材料筛选/Phase37_机制材料匹配矩阵.csv`（32 行） |
| 因果/反证矩阵 | `09_候选材料筛选/Phase37_机制因果证据与反证矩阵.csv`（25 行） |
| 评分复核 | `09_候选材料筛选/Phase37_Phase36评分复核.csv`（12 项） |
| 计算脚本 | `07_科研代码/scripts/phase37_structural_chemistry_audit.py` |
| 运行输出 | `.tmp/runs/2026-12-14/phase37_mechanism_material_screening/outputs/` |
| SHA 台账 | `00_项目管理/Phase37_新增文件SHA256.csv`、`Phase37_修改文件SHA256.csv` |

---

## 4. 关键科学发现

### 4.1 HUR 的 H₂S 容量不能由 31.92% 直接换算

论文条件：3 mM Na₂S、160 µg/mL、30 min、残余 31.92%。按 1:1 Cu:S 反算：

- 去除 2.043 mM；每克材料 12.77 mmol；
- 需要 12.77 mmol Cu/g = **811 mg Cu/g = 81.1 wt% Cu**。

HUR 以 UiO-66（Zr）与 HPMCAS 为主，不可能达到 81 wt% Cu。**因此 31.92% 必然包含未量化的汇（顶空损失、氧化、检测干扰、UiO-66 非化学计量吸附）或非化学计量机制；不能直接写成 mmol/g 容量。**

### 4.2 Cu 不是 UiO-66 的节点，且更可能是 Cu(I)

- UiO-66 节点是 Zr₆；Cu 在独立的 CR 纳米组分中，通过静电吸附结合（ζ：−31.5 → −5.46 mV）。
- 合成使用 D-青霉胺（硫醇）+ 羟胺（还原剂）；XPS Cu 2p₃/₂ = 932.45 eV，接近 Cu(I)（932.2–932.6 eV），而非纯 Cu(II)（933.5–934.5 eV + 卫星峰）。
- **判定：活性相更可能是 Cu(I)-硫醇盐/硫化物；最终价态待 XANES。`CU_OXIDATION_STATE_PROVISIONAL`。**

### 4.3 UiO-66 不是主要 H₂S 吸附位点

- Zr(IV) 是硬酸，HS⁻ 是软碱；硬-软不匹配。
- 论文自己的四组分数据：CR > UiO-66。
- BET 1630→1330 m²/g 只能说明"部分孔容被占据/覆盖"，不能证明"孔内 H₂S 吸附"。
- **判定：HUR 的主要化学位点是 Cu；UiO-66 是分散/黏附/孔容载体。**

### 4.4 CD-MOF 的相态比 Phase 36 认为的更不确定

- C01 的合成包含 **DCM 浸泡 3 天**；2020 年相变研究显示 α 相在 DCM 中 **3–6 天转化为 ε 相**。
- C01 的 6 个 XRD 峰中，7.1°/13.5°/16.7°/20.9° 可在 ε/ε·tol 的 ±0.2° 内匹配；**5.8°/8.2° 无 CCDC 解释**。
- **判定：C01 很可能是 ε/α 混合物或水合变体，不是纯 α；`PHASE_MIXTURE_OR_UNRESOLVED`。**
- 三份 CCDC 都有部分占位/SQUEEZE，**不能用于定量孔计算**。

### 4.5 C02 是交联复合材料，不是原始 CD-MOF

- 碳酸酯 + DMF/TEA + 80 °C 24 h 交联；再包壳聚糖/HAS。
- 论文只报告 QT 晶峰消失；没有明确说 CMOF 自身保留 CD-MOF 峰；没有 BET。
- **判定：`CMOF_CRYSTALLINITY_PARTIALLY_DOCUMENTED`；不能把起始物身份自动继承给交联产物。**

### 4.6 CUR-MOF 的孔隙数据内部矛盾

- 报告：CUR-MOF BET 1635 m²/g、Vp 6.709 cm³/g、d 3.3 nm；CUR-MOF/L1 1959、8.091、3.8 nm。
- 按圆柱孔 S=4V/d：应约 **8132/8517 m²/g**，是报告 BET 的 **4.3–5.0 倍**；按狭缝孔 S=2V/d：仍为 **2.1–2.5 倍**。
- Vp 是母相 medi-MOF-1（0.34 cm³/g）的 **19.7–23.8 倍**，孔径是母相（1.007 nm）的 **3.3–3.8 倍**；同构框架不可能同时如此。
- 隐含骨架密度 **0.149/0.124 g/cm³**，低于任何含 Zn/芳香配体的凝聚相。
- **判定：`POROSITY_CLAIM_INVALID`；最可能是单位/计算错误或颗粒间冷凝被当作框架孔容。**

### 4.7 CUR-MOF 的"同构"有支持，但"已确认多孔 MOF"不成立

- PXRD 与 CCDC 1039284（medi-MOF-1，[Zn₃(curcumin)₂]）模拟谱一致，这是实质支持。
- 但没有新 CIF、无元素分析/ICP、无 Rietveld、L1 是否在框架内未证。
- 投料 Zn:CUR = 0.677:1，而 Zn₃(curc)₂ 要求 1.5:1；差 2.2 倍，不能由投料推分子式。
- **分类：`ISOSTRUCTURAL_CRYSTALLINE_FRAMEWORK_POROSITY_UNVERIFIED`。**

### 4.8 CUR-MOF 的"结肠靶向"与自己的 PXRD 冲突

- 论文报告 CUR-MOF 在 SIF 后特征峰**几乎消失**；CUR-MOF/L1 峰基本保留。
- 若 CUR-MOF 在 SIF 已解体，则"完整到达结肠、孔道控释"不成立；CUR-MOF/L1 更稳定，但也没有 GI 后孔容/结晶度定量。
- **判定：`COLON_TARGETING_PARTIAL`；`FRAMEWORK_INTEGRITY_SIF_LOST_FOR_CUR_MOF`。**

### 4.9 CUR-MOF 的 Zn 剂量是一个被忽略的安全问题

按 [Zn₃(curcumin)₂] 估算 Zn ≈ 21.0 wt%：

| 组 | 材料剂量 | Zn（小鼠） | HED | 70 kg 成人等效 |
|---|---:|---:|---:|---:|
| CUR-MOF | 49.5 mg/kg | 10.41 mg/kg/day | 0.843 mg/kg/day | **59.0 mg/day** |
| CUR-MOF/L1 | 52 mg/kg | 10.93 mg/kg/day | 0.885 mg/kg/day | **62.0 mg/day** |

常见成人锌 UL 约 40 mg/day。**这是假设依赖的估算**（实际分子式/生物利用度未知），但足以要求下一阶段正面回答 Zn 暴露。

### 4.10 TNF-α 的 M3 是靶点因果，不是材料最优

- C05：siRNA + siNC；但 EV vs UiO-66 未拆；EV 批次异质。
- C04：siRNA + siNC；但 Zn/Ca 未拆；肝模型混淆。
- C08：竞争 ELISA + 口服 vs i.v. + 慢性模型；包覆层对照最好；但 Mn 未定量、抗体成本高。
- **共同：单研究、无独立重复；M3 不等于 M4，也不等于材料学最优。**

### 4.11 Phase 36 评分的 12 项问题

最重要的五项：

1. **NR 当 0**：C12 B2=NR、C06 T3=NR，却按 6×4/7×4 归一；NR 多的候选被系统性低估。
2. **B3/B4/B5 重复计分**：靶点清晰度、因果、多层一致性高度相关，等于给因果三倍权重。
3. **B6 独立重复是常数**：所有候选 =1，对排序无区分度；应作门控。
4. **C07 的 TIER_A 与身份门控冲突**：T1=3，但孔隙/组成/缺陷正在被审计。
5. **C02 的 flag 事实错误**：原文有 HA 竞争 CD44（摄取比 88.64→68.28%），不是 "receptor blockade absent"。

---

## 5. 门控与状态

| 门控 | 状态 | 说明 |
|---|---|---|
| A 湿实验输入 | `PENDING_USER_INPUT` | 用户已声明不提供；**不阻断计算研究** |
| B 方法验证 | `PENDING_METHOD_VALIDATION` | 无变更 |
| C 实验设计 | `DESIGN_ONLY` | 无变更 |
| D 材料批次 | `PENDING_MATERIAL_BATCH` | 无变更 |
| E 分析方法 | `PENDING_METHOD_VALIDATION` | 无变更 |
| F 软件/证据契约 | `PARTIAL` | 文献证据与计算审计加强；无真实数据 |
| G Stage 1 | `STAGE1_NOT_RELEASED` | 无变更 |
| H/I 体内/临床 | `NOT_RUN` | 无变更 |
| J HPC | `BLOCKED_EXTERNAL_PREREQUISITE` | 本阶段未触及 |

**总体：** `NON_WETLAB_RESEARCH_ONLY`；**实验数据 0 条**。

```text
PHASE37 = IBD_MECHANISM_DRIVEN_MOF_MATCHING_AND_DEEP_CANDIDATE_SCREENING
PROJECT_SCOPE = NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH
USER_WETLAB_DATA = WILL_NOT_BE_PROVIDED
WETLAB_DATA_COUNT = 0
STAGE1 = STAGE1_NOT_RELEASED
CIF_REPAIR = NOT_PERFORMED
PORE_SIMULATION = NOT_PERFORMED
UNIFIED_TOP1 = NOT_OUTPUT
DECISION_UNIT = MECHANISM_TRACK
EVIDENCE_CEILING = M3 (no M4)
```

---

## 6. 工程验收

### 6.1 全量 unittest

- **环境：** Python **3.12.10**（`C:\Users\Helioscope\AppData\Local\Python\pythoncore-3.12-64\python.exe`）；`PYTHONPATH` = 项目 3.12 site-packages + `src` + `scripts` + `tests/fixtures/zeopp_edi`；未设置 `PYTHONUTF8`（避免 Phase 25 历史子进程测试的控制台编码问题）。
- **结果：** **996 项，`OK (skipped=2)`**，退出码 0；与 Phase 36 的 996 项基线一致，**无回归**。
- **说明：** 首次误用 PATH 上的 Python 3.8.10，出现 329 个与解释器版本相关的错误（如 `Path.write_text(newline=)`、`mof_ibd` 未找到），该结果已弃用；随后用 3.12.10 复跑得到上述结果。**测试通过不等于科研结论通过。**

### 6.2 Portability

- `python 07_科研代码/scripts/check_portability.py`
- **`PASS=11 WARN=0 FAIL=0`**，退出码 0。
- 维护代码/活动文档绝对路径扫描 363 项，未发现盘符绝对路径。

### 6.3 导航

- `python 07_科研代码/scripts/validate_workspace_navigation.py`
- **726 个链接，0 issue，6 个 `.tmp` 历史 archive warning**，退出码 0。
- 新增文档的相对链接已检查；历史 warning 均来自 `00_项目管理/90临时文件归位_...`，非本阶段新增。

### 6.4 计算登记与输入/输出 SHA

| ID | 计算 | 输入 | 输入 SHA-256（前 16） | 输出 | 输出 SHA-256（前 16） |
|---|---|---|---|---|---|
| C1 | H₂S/HS⁻ 物种分布 | pKa1=7.00（文献） | — | `phase37_H2S_speciation.csv` | `daf0938e4b6ddc46…` |
| C2 | Cu 容量上限 | Cu 原子量 63.546 | — | `phase37_Cu_capacity_bounds.csv` | `775feabe1dabe18b…` |
| C3 | 31.92% 反算 | 论文条件 | — | `phase37_calculations.json` | `478902bd1f3da4fb…` |
| C4 | 日剂量需求 | 1:1 化学计量 | — | `phase37_daily_material_demand.csv` | `6e857da0fbc8ea5e…` |
| C5 | 节点位点密度 | 理想化学式 | — | `phase37_node_site_density.csv` | `ca1b4111b51098b8…` |
| C6 | CUR-MOF 孔隙一致性 | 论文 BET/Vp/d；母相 2531/0.34/1.007 | — | `phase37_CURMOF_pore_consistency.csv` | `c1b5c1976587d443…` |
| C7 | C01 峰位匹配 | `1967053.cif` | `20e75d5b9c2d211b…` | `phase37_C01_peak_matching.csv` | `2120fc9feb407bc0…` |
| C7 | 同上 | `1967054.cif` | `06696c25ef35e2f1…` | 同上 | 同上 |
| C7 | 同上 | `1967055.cif` | `a84360dad4ee916a…` | 同上 | 同上 |

- **软件：** Python 3.12.10 标准库；无新依赖。
- **脚本：** `07_科研代码/scripts/phase37_structural_chemistry_audit.py`；SHA-256 见新增文件台账。
- **单位/假设/不确定性：** 见脚本 docstring 与 `phase37_calculations.json`；C5 为理想上限，C6 只检验物理/几何一致性，C7 只做峰位匹配（不做全谱拟合/相定量）。
- **输入说明：** C1–C6 的输入是文献常数/论文报告值（pKa1、原子量、BET/Vp/d 等），不是本地文件，故无文件 SHA；所有常数、公式与舍入规则均写在脚本和 JSON 中。C7 的输入是三份本地 CIF，SHA 已列。
- **失败/阻断：** 本阶段无计算失败；C7 为 `CONDITIONAL`（峰位匹配，非相定量），CD-MOF 孔道计算为 `BLOCKED`（相态/客体不合格），未强行生成结果。
- **SHA 台账：** 两份台账（`Phase37_新增文件SHA256.csv`、`Phase37_修改文件SHA256.csv`）为自引用清单，按 Phase 36 惯例不把自身列入；其条目已逐项重算验证 **10/10** 与 **4/4** 一致。

### 6.5 原始文件保护

- 三份 CIF 的 SHA-256 与 Phase 35/V9 台账一致；本阶段只读。
- 原始 PDF/SI 未修改；Phase 36 评分与历史报告未修改。
- 未生成任何"CIF 修复版""活化结构""假想孔道"。

---

## 7. 清场

本阶段产生的临时/中间产物：

| 类型 | 去向 |
|---|---|
| 计算脚本运行目录与输出 | `.tmp/runs/2026-12-14/phase37_mechanism_material_screening/outputs/` |
| 全量测试日志 | `.tmp/runs/2026-12-14/phase37_mechanism_material_screening/unittest_py312.log` |
| 误用 3.8 的测试日志 | `.tmp/runs/2026-12-14/phase37_mechanism_material_screening/unittest_full.log` |
| CSV 生成脚本、SHA 计算脚本、Phase 36 校验脚本 | 同目录 `make_phase37_csv.py`、`compute_shas.py`、`head_shas.py`、`verify_phase36.py` |
| `__pycache__` / `.pytest_cache` | 首次 3.8 运行生成的 4 个 `__pycache__` 目录已移入 `.tmp/runs/2026-12-14/phase37_mechanism_material_screening/__pycache__/`；3.12 复跑使用 `PYTHONDONTWRITEBYTECODE=1`，未再生成；无 `.pytest_cache` |

- 未清空 `.tmp`；未覆盖同名档案；未删除任何受保护文件。
- 正式交付文档与 CSV 保留在主题目录；运行中间物保留在 `.tmp`。

---

## 8. 逐条回答任务书 15 问

### 8.1 当前最值得 MOF 干预的 IBD 病理机制是什么？为什么？

**最值得的是"肠腔局部、可定量、材料有明确化学功能"的机制：大分子（siRNA/抗体）局部递送与 H₂S/硫化物清除。**

- **大分子递送**：靶点因果已是 M3；口服大分子是真实未满足需求；MOF 的酸/酶保护与局部释放是聚合物难以完全替代的功能；风险可按 Zr/Zn/Mn 分级。
- **H₂S 清除**：Cu–S 化学计量明确，容量可以用 mmol/g 与日剂量直接检验；是最可证伪的机制。
- **不适合作为主战场**：屏障修复（只有标志物，无材料特异功能）、菌群因果（无 FMT/无菌鼠）、ROS 催化（未达 M3，金属风险高）。

> 如果只能在 Phase 36 的 A/B/C 三条主线内选，答案是 **A（H₂S）**；跨机制比较时，大分子递送排第一。

### 8.2 HUR 的 H₂S 清除是否具有可解释的化学基础？其主要活性来源是什么？

**有化学基础，主要活性来源是 CR 的 Cu 组分，不是 UiO-66 孔道。**

- Cu(I)-硫醇盐/硫化物与 HS⁻ 形成 Cu–S，软酸-软碱匹配；四组分拆分显示 CR > UiO-66。
- UiO-66 是分散/黏附/孔容载体；Zr(IV) 硬酸对 HS⁻ 亲和弱。
- 31.92% 无法用 1:1 Cu:S 解释（需 81 wt% Cu）；没有 Cu 负载/浸出/产物分析，**容量未建立**。
- 机制只到 M2：有 H₂S 定量、组分拆分、TJ/FD-4、粪便 H₂S；缺供体救援/合成酶阻断。

### 8.3 CD-MOF 是否具有真实、可重复的口服递送平台价值？

**有"CD 基载体概念"的可复用价值，但没有"同一 CD-MOF 相平台"的可复用证据。**

- C01 是 CD-MOF 物理复合 SA-LA；C02 是碳酸酯交联 CMOF + 壳聚糖/HAS。两者不是同一材料。
- C01 的 DCM 3 d 是 α→ε 触发；峰位只 4/6 匹配；相未定。
- C02 交联后结晶性/孔容未证；没有 BET；XRD 只讨论 QT 峰消失。
- 两篇的口服保护主要来自外层（SA-LA / HAS），不是 MOF 孔道；MOF 必要性未被 2×2 证明。
- **孔道计算 `BLOCKED`。**

### 8.4 CUR-Zn 是否具有足够的结构证据证明其为真正的 MOF？

**有"同构于已知 Zn-姜黄素三维框架"的支持，但没有达到"已确认三维多孔 MOF"。**

- PXRD 与 CCDC 1039284（medi-MOF-1）一致；这是实质证据。
- 但孔容/孔径/BET 内部矛盾；无元素分析/ICP；无新 CIF；L1 是否在框架内未证；投料 Zn:CUR 与 Zn₃(curc)₂ 差 2.2 倍。
- **分类：`ISOSTRUCTURAL_CRYSTALLINE_FRAMEWORK_POROSITY_UNVERIFIED`；不是 `CONFIRMED_3D_POROUS_FRAMEWORK`。**

### 8.5 TNF-α 递送体系为什么具有最强的因果证据？材料本身还有哪些限制？

**因为靶点可敲低/中和，且有对照；M3 是靶点因果，不是材料最优。**

- C05/C04：siRNA + siNC；C08：竞争 ELISA + 口服 vs i.v. + 慢性模型。
- 限制：C05 的 EV vs UiO-66 未拆；C04 的 Zn/Ca 未拆；C08 的 Mn 未定量、抗体成本高；全部单研究、无独立重复。
- 口服完整性：C04 的 ZIF-8 酸解；C05 的 pH 3 释放 >90%/24 h；C08 的 ES100 最好。

### 8.6 哪些 MOF 是活性载体，哪些本身就是活性治疗材料？

**本身有活性（材料即药）：**

- C03（Cu 化学清除 H₂S；UiO-66 是载体，CR 是活性组分）；
- C07（姜黄素配体即药，Zn 可能协同）；
- C11/C12/C13（纳米酶催化）；
- C10（Ce 催化 + 载体）；
- C14（olsalazine 配体即药）。

**主要是活性载体（载荷驱动）：**

- C01、C02、C04、C05、C06、C08、C09、C18。

**混合：** C03（载体 + 活性 Cu）、C07（框架即药）。

### 8.7 哪些材料的优势来自框架，哪些可能主要来自包覆、载荷或水凝胶？

| 体系 | 主要优势来源 | 框架的独立贡献 |
|---|---|---|
| C01 | SA-LA 壳（pH/ROS、黏附）+ 5-ASA；CD-MOF 增溶 | 未单独量化 |
| C02 | HAS 壳（CD44、GSH、GI 保护）+ QT；CMOF 负载 | 未单独量化 |
| C03 | Cu（H₂S 清除）+ HPMCAS（胃保护）；UiO-66 分散/黏附 | 次要 |
| C07 | 框架即药（CUR + Zn）；L1 调节 | 稳定化/缓释有支持；孔道控释未证 |
| C09 | 水凝胶（滞留）+ ZIF-8（pH 释放）+ plantaricin | 未 2×2 |
| C14 | olsalazine 配体 + 菊粉凝胶 | 配位聚合物，非经典 MOF |

### 8.8 哪些材料存在金属浸出、结构解体或长期安全性风险？

- **最高：** C03/C14（Cu）、C12（V）、C11（Ru）、C08/C13（Mn）、C13（Pt）。
- **中：** C04/C07/C09（Zn；C07 剂量估算接近/超过 UL）、C10（Ce，灌肠）。
- **较低但非零：** C05/C15/C16（Zr；C15 在 PBS/碳酸盐中失稳）。
- **结构解体：** C01（相未定，GI 后无 PXRD）、C02（交联 CMOF 孔容未证）、C07（CUR-MOF 在 SIF 后 PXRD 峰几乎消失）、C04（ZIF-8 酸解）。

### 8.9 哪些机制仍然缺少真正的因果证据？

- ROS/RNS 催化 → 疗效（无失活对照/通路阻断）；
- 巨噬细胞 M1→M2 → 疗效（无极化阻断/救援）；
- 屏障修复（只有标志物，无功能/结构/动力学三联）；
- 菌群介导（16S 相关，无 FMT/无菌鼠/单菌）；
- NLRP3（语料几乎未直接检验）；
- H₂S → 线粒体 → TJ 全链（无供体救援/合成酶阻断）；
- CD44 体内靶向（C02 只有体外竞争）；
- 缺陷工程 → 滞留（C07 粒径混淆）；
- Zn²⁺ 协同（C07 未测 Zn 释放）。

### 8.10 哪些材料值得进入下一阶段的计算研究？

- **C03**：Cu 负载/价态/浸出 + 容量/日剂量（最有价值，因为可证伪）。
- **C07**：元素/ICP + N2 重复 + L1 NMR + 孔隙一致性（身份问题可解）。
- **C01/C02**：相鉴定 + GI 后 PXRD + 壳 vs MOF 的 2×2 设计；**孔道计算仍 BLOCKED**。
- **C05/C04/C08**：载体 vs 载荷归因、GI 完整性、金属释放证据。
- **C15**：仅节点级 Cu 负载假设，不做 IBD 疗效计算。

### 8.11 哪些材料应当暂缓，哪些应当 NO-GO？

**`HOLD_UNVERIFIED`：**

- C06（金属节点未知）、C12（V/途径）、C07（仅孔隙/缺陷声明）、C02（仅 CMOF 身份）、C15（仅 IBD 候选）。

**`NO_GO_FOR_ORAL`（保留机制基准）：**

- C10（灌肠）、C13（i.p.）、C11/C12（作为口服候选）、C14（作为 MOF 平台）。

**`REFERENCE_ONLY`：**

- C16、R01–R05。

### 8.12 MOF-808 是否仍有必要保留？如果保留，其独立科学假设是什么？

**保留为 `CONDITIONAL_CANDIDATE`，只保留一个节点级独立假设：**

> **H-M808：** MOF-808 的 Zr₆ 节点有 6 个端基甲酸根，理想端基位点密度约 4.29 mmol/g，高于 UiO-66 缺 1–2 个配体的 1.30–2.85 mmol/g；若端基可交换为 Cu 而不破坏框架，MOF-808 可能支持更高 Cu 负载与更高 H₂S 容量。

**这不是"MOF-808 能治疗 IBD"的假设，也不是 UiO-66 HUR 结果的外推。** 停止条件：端基交换导致框架塌陷、Cu 浸出超阈值、容量低于日需求，或始终无直接 IBD 证据。

### 8.13 是否存在比 Phase 36 更合理的机制—材料匹配方案？

**是。** Phase 36 用 13 指标跨架构统一评分；Phase 37 改为"机制步骤 → 材料功能 → 硬门控 → 赛道内比较"。具体修正：

- C03：从"H₂S 吸附"改为"Cu 化学计量清除；UiO-66 是载体"；
- C02：从"CD-MOF 孔道靶向"改为"HAS 壳主导靶向/保护；CMOF 负载"；
- C07：从"高比表面 MOF"改为"同构晶态框架；孔隙未验证"；
- C05/C04/C08：从"MOF 治疗"改为"M3 载荷递送；载体归因是短板"；
- C10/C13：从"MOF 候选"改为"非口服机制基准"。

### 8.14 如果只能选择两条最值得继续投入的科学主线，应该是哪两条？依据是什么？

**在 Phase 36 的三条主线内：A（H₂S，C03）+ C（CUR-Zn，C07）。**

- **A**：化学最明确、最可证伪；容量/铜风险是决定性问题，可用非湿实验边界回答。
- **C**：唯一"配体即药"架构；身份/孔隙/框架化增益可用晶体学与元素分析审计；有 free CUR、CUR-Zn、L1 的内部对照。
- **为什么不选 B（CD-MOF）**：核心问题（MOF vs 壳）需要 2×2 湿实验；非湿实验只能审计，不能解决；且 C01 相态未定、C02 交联身份未证。
- **大分子递送**是证据最强的机制，但按任务书它是**基准线**，不自动升级为主线；若允许升级，它应排第一。

### 8.15 下一阶段最值得解决的三个科学问题是什么？

1. **HUR 的实际 Cu 负载/价态是多少？在 0.2–2 mM 总硫化物下，1:1 Cu:S 容量是否足以支持口服日剂量？**
   - 方法：文献 Cu 负载/价态复核 + ICP/XAS（若未来有实验）；非湿实验先做计量/热力学边界。
   - 停止：容量 < 日需求 → 停止口服转化。
2. **CUR-MOF/L1 是否真的与 medi-MOF-1 同构？真实孔容/可及位点是多少？L1 是否在框架内？**
   - 方法：元素分析/ICP + 独立 N2 重复 + L1 NMR + PXRD 精修；非湿实验先做数据一致性审计。
   - 停止：孔容不可复现 → 停止"高比表面/孔道控释"表述。
3. **C01/C02 的实际相是什么？聚合物壳是否单独就能解释口服保护？**
   - 方法：实际批次 PXRD 相鉴定 + GI 后 PXRD + 仅壳/仅 MOF 的 2×2；非湿实验先做相鉴定与文献稳定性证据表。
   - 停止：相不能指标化 → 停止 CCDC 孔径推断；壳等效 → 停止 MOF 必要性叙事。

---

## 9. 本阶段不做的判断

- 不判断任何人体的疗效或安全性。
- 不判断材料批次的真实性能（无湿实验）。
- 不把文献数值当作本项目结果。
- 不因为期刊影响因子提升证据等级。
- 不输出"最佳 MOF"或统一 TOP1。
- 不把"测试通过"写成"科研结论通过"。
- 不把"阶段完成"写成"Stage 1 放行"。

---

## 10. 最终状态

```text
BASELINE = 0fee90419ea4088a94b56c0f73cc4aa7fc6a2c56
PHASE37 = COMPLETED (NON_WETLAB)
DELIVERABLES = 6 MD (含本报告) + 3 CSV + 1 SCRIPT + SHA LEDGERS
MATCHING_MATRIX_ROWS = 32
CAUSAL_MATRIX_ROWS = 25
PHASE36_AUDIT_ITEMS = 12
TESTS = 996 (994 pass, 2 skip)
PORTABILITY = PASS=11 WARN=0 FAIL=0
NAVIGATION = 726 links, 0 issues, 6 historical .tmp warnings
WETLAB_DATA_COUNT = 0
REMOTE_HPC_JOBS = 0
CIF_MODIFICATIONS = 0
UNIFIED_TOP1 = NOT_OUTPUT
STAGE1 = STAGE1_NOT_RELEASED
OVERALL = NON_WETLAB_RESEARCH_ONLY
```

**一句话：** Phase 37 没有证明任何 MOF 能治疗 IBD；它做的是把"机制—材料—证据—风险"四件事对齐，并把三个最容易被叙事掩盖的问题（HUR 的 Cu 容量、CD-MOF 的相态、CUR-MOF 的孔隙）变成了可核查、可证伪的下一步问题。
