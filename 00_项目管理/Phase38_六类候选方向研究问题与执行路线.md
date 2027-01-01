# Phase 38｜六类候选方向研究问题与执行路线

**阶段代号：** `SIX_CANDIDATE_DIRECTIONS_SYSTEMATIC_EVIDENCE_AUDIT`
**日期：** 2027-01-01
**执行基线：** `main` = `origin/main` = `18d054514064e2c28d23d9e0af5e2bcf25ae0494`（`fix: support Windows and Ubuntu environments`）
**上游入口：** [Phase 37 执行报告](../99_执行报告/Phase37_执行报告.md)、[Phase 37 研究问题与执行路线](Phase37_研究问题与执行路线.md)、[鞣花酸 MOF 候选载荷初筛](../09_候选材料筛选/鞣花酸MOF_IBD候选载荷_证据与几何初筛_2026-12-22.md)
**项目定位：** `NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH`

---

## 1. P0 基线核验与历史保护

### 1.1 Git 与阶段状态

| 检查 | 实际结果 |
|---|---|
| 分支 | `main`，跟踪 `origin/main` |
| `git rev-parse HEAD` | `18d054514064e2c28d23d9e0af5e2bcf25ae0494` |
| `git rev-parse origin/main` | 同上；`HEAD...origin/main` 为 `0 0`，无本地/远程分叉 |
| 工作区（执行前） | `git status --short` 为空；无未提交研究成果 |
| 最新已完成 Phase | **Phase 37**（2026-12-14，基线 `0fee904`）；Phase 38 尚未完成 |
| 未编号补充 | 2026-12-22 的 `鞣花酸MOF_IBD候选载荷_证据与几何初筛` 与 `05_载药计算/鞣花酸MOF_载荷几何初筛/` 已由后续提交 `3b8897f` 纳入版本库；本阶段保留并引用，不覆盖 |
| 保护边界 | 未执行 `git reset --hard`、`git clean -fd`、覆盖性 checkout、rebase、commit 或 push |

### 1.2 受保护对象

以下对象本阶段只读，不修改、不重排、不重写哈希：

- 原始 PDF、SI、CIF、CCDC 文件及历史 SHA-256 台账（V6–V10、Phase 11–37 各阶段台账）；
- `04_MOF_MCOF/结构文件/` 下的原始/派生结构、审计 JSON 与 CIF 来源记录；
- Phase 35–37 的研究结论、源数据、计算脚本与执行报告；
- Zeo++ 受保护源码 `02_GitHub工具/third_party/zeopp-lsmo/source/`（工作区未跟踪状态保持不动）；
- `03_UPA分子研究/`、`05_载药计算/`、`06_水凝胶/` 的历史结果与模型；
- 2026-12-22 鞣花酸补充初筛的 SDF/CSV/JSON 与脚本。

### 1.3 六类方向已有覆盖（Phase 35–37 + 2026-12-22）

| 方向 | 已有成果 | 覆盖程度 | 本阶段新增问题 |
|---|---|---|---|
| A. Zr-鞣花酸 MOF | `03_UPA分子研究/Phase12B_EllagicAcid_Evidence_and_MOF_Architecture.md`；2026-12-22 EA 初筛；SU-101/SU-102 文献条目 | **部分**：识别 EA 是配体不是 MOF-808 客体；未系统审计 SU-102 结构/稳定性/浸出/IBD 匹配 | SU-102 是否真有可追溯结构、能否口服、与 SU-101/游离 EA 的差异 |
| B. Ce-鞣花酸 MOF | Phase 36 C10 `Ce-MOF@PSS`（灌肠）；无 Ce-ellagate 条目 | **很弱**：Ce-MOF@PSS 不是 EA 配体；Ce 纳米酶文献未系统区分 | 是否存在真实 Ce-ellagate MOF；Ce 节点与 EA 的化学/机制能否拆开 |
| C. Se–Se 响应结构 | Phase 36 仅有 thioketal COF 对照 R03；无 Se–Se 条目 | **几乎空白** | Se–Se 化学、ROS vs GSH、MOF/COF/聚合物分类、安全窗 |
| D. 偶氮低氧响应结构 | Phase 36 C06 `Azo-MOF/β-CD/6-MP`；Phase 37 M09 标 `HOLD_UNVERIFIED`（金属未确认） | **部分**：金属节点、缺氧机制、pH 混杂、Zn/6-MP 安全均未审计 | 真实组成；所谓“缺氧响应”是 O₂、细菌酶还是还原剂/pH；相对肠溶/菌群响应材料的增量 |
| E. MOF 负载药物 | Phase 35–37 UPA/MOF-808/CD-MOF/CUR-Zn 深度审计；Phase 36 多条载荷证据；2026-12-22 六种载荷几何初筛 | **较强**：但多为单篇/项目几何，缺统一载药量—剂量—金属负担/质量平衡审计 | 哪些载荷/框架配对有可验证增益；UPA/MOF-808/CD-MOF 哪些计算证据可复用 |
| F. MOF–水凝胶复合体系 | Phase 36 C01/C02/C09；`06_水凝胶/Phase12B_海藻酸盐多尺度模型可行性.md`；MOF-UPA-藻酸盐兼容性风险表 | **部分**：识别壳/水凝胶贡献未拆；无 2×2 与传输/质量负担定量 | 水凝胶是否提高远端结肠局部药物暴露，而非只延长滞留；机制归因框架 |

---

## 2. 本阶段要回答的问题

1. 六类方向中，哪些有**真实、可验证**的化学结构/材料身份与原始文献证据？
2. 哪些能形成**区别于现有文献**的创新研究问题，而不是重复已有材料叙事？
3. 哪些在**化学结构**和 **IBD 病理机制**上真正匹配（包括给药途径、响应触发、金属/配体安全）？
4. 哪些适合当前**非湿实验**项目继续推进（文献、结构、计量、模型、证据审计），而不依赖用户湿实验数据？
5. 最终应选择哪**一至两个**方向作为下一阶段主要研究主线？储备、暂缓、不建议的分界在哪？
6. 既有 UPA、MOF-808、CD-MOF、鞣花酸初筛、水凝胶模型，哪些证据可复用，哪些必须降级或停止？

**不预设任何候选方向一定可行，不强行输出跨架构 TOP1。** 采用分赛道评价（生物活性框架 / 响应连接 / 递送复合）与权重敏感性分析；每个方向都必须写明最关键反证和停止条件。

---

## 3. 继承的统一证据框架（不另造不兼容标准）

### 3.1 M0–M4 结论等级

沿用 Phase 36/37：

- **M0**：无材料相关直接实验，只有结构/物性/计算或引用。
- **M1**：仅体外/离体/理化或描述性证据；无动物疾病模型。
- **M2**：体外 + 动物表型（或材料+动物），但无靶点因果（无敲低/中和/阻断/救援）。
- **M3**：有靶点特异性因果证据（如 siRNA 敲低 + siNC、抗体中和/竞争 ELISA）；可以同时有动物表型。
- **M4**：M3 + 体内靶点参与 + 独立重复 + 多层级读数；**本项目当前语料仍为 0**。

### 3.2 A–E 五类证据属性

| 属性 | 含义 |
|---|---|
| **A 生化/催化活性** | 无细胞体系中的明确材料功能（酶动力学、ROS 清除、释放、响应断裂） |
| **B 材料组分归因** | 能区分活性来自哪个组分（空载 MOF、游离药、物理混合、壳/水凝胶、金属/配体） |
| **C 靶点特异性因果** | 敲低、中和、阻断、救援等 |
| **D 体内靶点参与** | 动物体内测得靶点变化，而非仅表型 |
| **E 独立重复** | ≥2 个独立课题组/独立批次重复 |

**规则：** B 不能替代 C；D 不能替代 C；A 不能替代 B；动物表型不能自动升为 M3；综述/二手引用不计入原始证据等级。

### 3.3 八项硬门控 G1–G8

| 门控 | 触发条件 | 处理 |
|---|---|---|
| G1 化学身份 | 金属节点、配体、相或化学计量不可追溯 | `HOLD_UNVERIFIED`，不得进入定量比较 |
| G2 材料分类 | 配位聚合物、COF、聚合物、二氧化铈纳米粒、金属多酚复合物被当作 MOF | 归入正确类别/对照，不计 MOF 主证据 |
| G3 配体/客体 | 活性配体被当载荷，或载荷被当框架配体 | 必须显式标注 `FRAMEWORK_LIGAND` / `GUEST` / `COATING` |
| G4 给药途径 | 灌肠/i.p./局部被写成口服有效 | 仅作机制基准；不作口服候选 |
| G5 结构完整性 | 只有 PXRD 峰，无 GI 后结构/孔隙/组成证据；或响应即解体却被写成“框架完整” | 不得称 `CONFIRMED_ORAL_FRAMEWORK` |
| G6 金属/含硒浸出 | Zr/Ce/Zn/Mn/Cu/Pt 或 Se 物种浸出/体内归趋未量化 | 声明级 `HOLD`；不得宣称安全 |
| G7 因果证据 | 只有标志物变化，无靶点阻断/救援/组分拆分 | 结论上限 M1–M2 |
| G8 来源可追溯 | DOI/PMID/题录/SHA/原文不可核验 | 不进入矩阵 |

### 3.4 结构/定量审计规则

- 缺失数据一律记 **NR**，不得当 0，不得用推测填补实验值；
- 所有计算写明公式、输入、单位、来源、假设、不确定性；
- 文献实验值写成“文献报道”，不得写成本项目实测；
- 结构分类必须以实际连接方式/孔道/拓扑为准，不以论文标题中的“MOF”字样为准。

---

## 4. 执行路线 P0 → P5

### P0｜基线、保护与盘点（已完成）

1. 记录 HEAD/origin/分支/Git 状态；
2. 核验 Phase 37 及 2026-12-22 补充初筛的存在与边界；
3. 清点六类方向已有结构/CSV/脚本/证据；
4. 建立本阶段临时目录 `.tmp/runs/2027-01-01/phase38_candidate_directions/`。

### P1｜六类方向独立深挖（A–F）

每个方向形成独立审计文档（放入对应主题目录），必须覆盖：

- 材料身份、化学结构/配位、真实结构/CCDC/CIF 可得性、材料分类；
- 机制与 IBD 病理匹配、M0–M4 与 A–E、G1–G8；
- 定量审计（化学计量、载药/释放、金属/Se 暴露、剂量/质量负担、结构-尺寸匹配）；
- 关键反证、可证伪预测、停止条件；
- 适合非湿实验的下一步任务。

### P2｜统一证据审计

- 文献证据登记表：`01_科研文献/Phase38_候选方向文献证据登记表.csv`；
- 结构/定量计算：`07_科研代码/scripts/phase38_candidate_direction_audit.py`，输出到 `.tmp/runs/2027-01-01/phase38_candidate_directions/outputs_final/`；
- 所有 DOI 经 Crossref/Europe PMC 核验；检查勘误/撤稿；
- 结构与定量数据来源逐项登记；NR 保持 NR。

### P3｜横向比较矩阵与权重敏感性

- `09_候选材料筛选/Phase38_六类方向比较矩阵.csv`；
- `09_候选材料筛选/Phase38_六类方向权重敏感性.csv`（等权 / 证据优先 / 创新优先，分赛道排序，不输出跨架构 TOP1）；
- 每个方向列出：已有可靠证据、未解决问题、最重要科学假设、最关键反证、创新来源、下一步非湿实验任务、停止条件。

### P4｜最终决策

- 每个方向状态：`GO` / `CONDITIONAL_GO` / `HOLD_UNVERIFIED` / `NO_GO`；
- 主要方向 1–2 个；储备 1–2 个；暂缓说明解除条件；不建议继续的明确依据；
- 明确回答任务书五个最终问题；
- 不因新颖强行推荐，不因数据缺失停止非湿实验。

### P5｜交付、验收与清场

- 交付文件见 §6；
- 更新 README、研究导航、候选材料阶段归并入口；
- 新增/修改文件 SHA-256 台账；
- 运行新增测试与全量 unittest；
- 运行 `check_portability.py` 与 `validate_workspace_navigation.py`；
- 临时产物归档至 `.tmp/runs/2027-01-01/phase38_candidate_directions/`；
- **不 commit、不 push**（未经明确授权）。

---

## 5. 计算登记（本阶段新增）

脚本：`07_科研代码/scripts/phase38_candidate_direction_audit.py`（仅 Python 3.12 标准库；输出目录必须不存在，拒绝覆盖）。

| ID | 问题 | 方法/公式 | 关键输入 | 输出 | 状态 |
|---|---|---|---|---|---|
| C1 | SU-102 化学计量、电荷与金属/配体质量分数 | 摩尔质量加和；质量分数 = 元素质量/总摩尔质量 | SU-102 水合物/活化式；SI 公式 | `phase38_formula_stoichiometry.csv` | `PROJECT_COMPUTED` |
| C2 | SU-102 孔隙/配体释放情景 | Vp 实测值；EA 当量 = 2×M(ellagate)/M(SU-102) | Vp 0.32–0.35 cm³/g；BET 472–580 m²/g | JSON + 输入表 | `PROJECT_COMPUTED` + `MODEL_ASSUMPTION` |
| C3 | Azo-MOF Zn/6-MP 剂量上限 | 载体剂量 = 6-MP 剂量/载药量；Zn 剂量 = 载体剂量×Zn wt%；HED=鼠标剂量×3/37 | 6-MP 7.644 mg/kg；载药 147 mg/g；理想 Zn₃(L)₃(O)₂ 式 | `phase38_dose_metal_bounds.csv` | `PROJECT_COMPUTED` + `MODEL_ASSUMPTION` |
| C4 | 含 Se 材料安全边界 | 达 400 µg Se 所需材料质量 = 0.4 mg/(Se wt%)；HED 情景 | Se wt% 1–10%；UL 400 µg/day；Km 3/37 | `phase38_se_safety_bounds.csv` | `MODEL_ASSUMPTION` |
| C5 | 临床/参考日剂量下载体质量与金属负担 | 载体质量 = 日剂量/载药量；金属质量 = 载体质量×金属 wt% | 5-ASA 2.4 g/d；UPA 15/45 mg/d；布地奈德 9 mg/d；6-MP 50 mg/d；已发表载药量 | `phase38_payload_mass_burden.csv` | `PROJECT_COMPUTED` + `MODEL_ASSUMPTION` |
| C6 | 释放/质量平衡复核 | 回收率/未回收 = 100% − 累计释放；NR 保持 NR | 已发表释放值 | `phase38_release_mass_balance.csv` | `PROJECT_COMPUTED` |
| C7 | 水凝胶扩散时间尺度 | t ≈ L²/D；L=50–1000 µm，D=10⁻¹⁰–10⁻¹² m²/s | 文献范围假设 | `phase38_hydrogel_transport.csv` | `ASSUMPTION_RANGE_ONLY` |
| C8 | 水凝胶稀释与金属负担 | 药物 wt%复合 = MOF wt%×载药 wt%；复合物质量 = 剂量/药物 wt%；金属质量 = 复合物×MOF wt%×金属 wt% | 5–20% MOF；10–30% 载药；理想 MOF-808/UiO-66/ZIF-8 | `phase38_hydrogel_composite_burden.csv` | `MODEL_ASSUMPTION` |

**计算边界：** C2 的孔隙填充/配体释放情景不是 SU-102 的实测载药或释放；C3–C8 的金属/剂量情景不是本项目制剂或毒性结论；所有输出保留 NR，不将 NR 记为 0。

---

## 6. 交付文件

| 类型 | 路径 |
|---|---|
| 路线（本文件） | `00_项目管理/Phase38_六类候选方向研究问题与执行路线.md` |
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
| 新增测试 | `07_科研代码/tests/test_phase38_candidate_audit.py` |
| 执行报告 | `99_执行报告/Phase38_执行报告.md` |
| SHA 台账 | `00_项目管理/Phase38_新增文件SHA256.csv`、`Phase38_修改文件SHA256.csv` |

---

## 7. 证伪/停止标准（先写，后做）

| 方向 | 若出现以下结果，假设被削弱/否定 |
|---|---|
| A | SU-102 在 SGF pH 1.2 快速解体/释放 EA；Zr 浸出高于可接受边界；DMA 无法去除；无 EA 释放/活性保留；与游离 EA 或 Bi-SU-101 相比无架构增益 |
| B | 只能得到无定形 Ce-多酚配位聚合物/CeO₂ 混合物；Ce 价态不可控；SOD/CAT 活性不能与游离 Ce/EA 混合区分；Ce 蓄积/口服安全无法界定 |
| C | Se–Se 在肠腔还原/氧化背景中无法保持选择性；Se 释放超过安全窗；Se 物种不可控；始终无真实 Se–Se MOF/COF 结构 |
| D | 去除 pH 7.4 解体后仍无 azo 依赖释放；细菌/宿主酶/pH 无法拆分；Zn/6-MP 安全窗不足；相对肠溶/临床 azo 前药无增量 |
| E | 载药/EE 无质量平衡；空载 MOF/游离药/物理混合不能区分；GI 后框架/药物完整性不成立；载体质量或金属负担超过可行范围 |
| F | 水凝胶单独即可解释保护/疗效；复合物局部游离药物暴露不高于 MOF 或水凝胶单独；水凝胶只增加滞留且降低释放；无口服可行性 |

---

## 8. 完成定义

```text
PHASE38 = SIX_CANDIDATE_DIRECTIONS_SYSTEMATIC_EVIDENCE_AUDIT
PROJECT_SCOPE = NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH
BASELINE = 18d054514064e2c28d23d9e0af5e2bcf25ae0494
USER_WETLAB_DATA = WILL_NOT_BE_PROVIDED
WETLAB_DATA_COUNT = 0
UNIFIED_TOP1 = NOT_OUTPUT
DECISION_UNIT = TRACK + DIRECTION
EVIDENCE_CEILING = M3 (no M4)
PUBLIC_COMMIT_PUSH = NOT_PERFORMED
```

**一句话：** 本阶段的任务不是把六个方向都写成“可行”，而是把它们各自的真实结构、机制混杂、定量边界和反证摊开，据此决定哪些值得进入下一阶段非湿实验主线。
