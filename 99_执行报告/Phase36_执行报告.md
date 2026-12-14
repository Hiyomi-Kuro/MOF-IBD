# Phase 36 执行报告

**阶段代号：** `IBD_MECHANISM_MAPPING_AND_MOF_CANDIDATE_PRIORITIZATION`
**研究方向：** `MOF FOR IBD: PATHOLOGICAL MECHANISMS, MATERIAL ARCHITECTURES AND EVIDENCE-BASED SCREENING`
**日期：** 2026-12-14
**执行基线：** `origin/main` = `5befacc68fc50bed0e060a4f97206ea90c88a587`（Phase 35 发布提交）

## 1. Git 基线与历史保护

| 检查 | 结果 |
|---|---|
| `git rev-parse HEAD` | `5befacc68fc50bed0e060a4f97206ea90c88a587` |
| `git rev-parse origin/main` | `5befacc68fc50bed0e060a4f97206ea90c88a587` |
| `git ls-remote origin refs/heads/main` | `5befacc68fc50bed0e060a4f97206ea90c88a587` |
| 工作区状态 | `## main...origin/main`；唯一未跟踪路径为 `02_GitHub工具/third_party/zeopp-lsmo/source/`（受保护 Zeo++ 源码，预期内） |

- **未执行** `git reset --hard`、`git clean -fd`、任何覆盖原始 PDF/CIF 的操作。
- Phase 30–35 历史报告、Phase 35 SHA 台账、原始 PDF/SI/CIF/CCDC、UPA 结构与计算原始文件、历史排序与评分记录**均未修改**。
- 本阶段所有新结论写入独立的 Phase 36 文件，**不改写历史排名**。

## 2. 本阶段做了什么

1. **文献身份核验（P1）：** 23 个独立文献身份全部经 Crossref/OpenAlex 核验；修正 3 条实质性 DOI/题录错误，消除 3 组重复计数，纠正 6 处材料身份误分类。
2. **机制图谱（P2–P3）：** 建立 ROS/RNS、H₂S、免疫、屏障、菌群、刺激响应六模块图谱，统一 M0–M4 证据等级；明确"催化活性 ≠ 动物疗效"等四层区分。
3. **架构分类（P4）：** 建立 A–G 七类架构，明确七类活性来源与风险类型。
4. **候选长名单与矩阵（P5–P6）：** 16 个 MOF 候选 + 5 个非 MOF 对照；双维度 13 指标序数评分；三情景权重敏感性。
5. **假设与路线（P7–P8）：** 5 条假设，选定 3 条主线，2 条明确暂缓；给出 Phase 37 五项非湿实验任务与证伪标准。

## 3. 交付文件

| 类型 | 路径 |
|---|---|
| 文献审计 | `01_科研文献/Phase36_IBD_MOF文献逐篇审计.md` |
| 机制登记表 | `01_科研文献/Phase36_IBD_MOF机制证据登记表.csv`（23 行） |
| 机制图谱 | `09_候选材料筛选/Phase36_IBD核心病理机制图谱.md` |
| 架构分类 | `09_候选材料筛选/Phase36_MOF材料架构分类.md` |
| 证据矩阵 | `09_候选材料筛选/Phase36_MOF候选材料多维证据矩阵.csv`（21 行） |
| 权重敏感性 | `09_候选材料筛选/Phase36_候选材料权重敏感性.csv`（48 行） |
| 决策 | `09_候选材料筛选/Phase36_MOF候选材料GO_NO_GO决策.md` |
| 路线 | `00_项目管理/Phase36_核心研究假设与下一阶段路线.md` |
| SHA | `00_项目管理/Phase36_新增文件SHA256.csv`、`Phase36_修改文件SHA256.csv` |

## 4. 关键科学发现

1. **Phase 35 登记表与本地语料不是同一集合**：登记表覆盖 17/20 篇本地全文，漏登 3 篇（Du plantaricin、Xiong 硫缩酮 COF、Pan 核黄素水凝胶），另含 2 篇综述 + 1 篇结构稳定性研究。因此"按文件数量统计"会出错。
2. **LIT-16 引用的是勘误 DOI**：`10.1186/s12951-025-03413-y` 是 Correction，原文是 `10.1186/s12951-025-03376-0`。
3. **LIT-20 的 DOI 完全错误**：原记录 `10.7573/dic.212572` 与论文不符，正确为 `10.1186/s12951-022-01603-6`。
4. **材料身份误分类 7 处**：Chen 2025 是 Mn-ZIF 而非 Zr；Ru-MOF 的 DSS 模型是**口服**；Ce-MOF 是**灌肠**；BCOF/TCOF 是**非 MOF**；Cu₂(Olsa) 是配位聚合物。
5. **无一篇达到 M4。** 最高 M3（TNF-α 轴：siRNA 敲低 3 篇 + 抗体中和 1 篇）。所有 MOF 候选均为单一研究，**无独立重复**。
6. **权重敏感性证明不应输出单一 TOP1**：C05 在等权/材料重下第 1、生物重下第 2；C08 在生物重下第 1、材料重下第 7；MOF-808 三情景均末位。

## 5. 门控与状态

| 门控 | 状态 | 说明 |
|---|---|---|
| A 湿实验输入 | `PENDING_USER_INPUT` | 用户已声明不提供；**不阻断计算研究** |
| B 方法验证 | `PENDING_METHOD_VALIDATION` | 无变更 |
| C 实验设计 | `DESIGN_ONLY` | 无变更 |
| D 材料批次 | `PENDING_MATERIAL_BATCH` | 无变更 |
| E 分析方法 | `PENDING_METHOD_VALIDATION` | 无变更 |
| F 软件/证据契约 | `PARTIAL` | 文献证据层面加强；无真实数据 |
| G Stage 1 | `STAGE1_NOT_RELEASED` | 无变更 |
| H/I 体内/临床 | `NOT_RUN` | 无变更 |
| J HPC | `BLOCKED_EXTERNAL_PREREQUISITE` | 本阶段未触及 |

**总体：** `NON_WETLAB_RESEARCH_ONLY`（文献与方法学推进）；**实验数据 0 条**。

```text
PROJECT_SCOPE = NON_WETLAB_COMPUTATIONAL_RESEARCH
USER_WETLAB_DATA = WILL_NOT_BE_PROVIDED
PHASE36 = IBD_MECHANISM_MAPPING_AND_MOF_SCREENING
LITERATURE_EVIDENCE = TRACEABLE
MECHANISM_EVIDENCE = GRADED
MOF_ARCHITECTURE = CLASSIFIED
MATERIAL_SCREENING = EVIDENCE_BASED
MOF808 = CONDITIONAL_CANDIDATE
CD_MOF = LITERATURE_SUPPORTED_CARRIER_CANDIDATE
CUR_ZN_MOF = BIOACTIVE_FRAMEWORK_CANDIDATE
NANOZYME_MOF = MECHANISTIC_CANDIDATE
PRODUCTION_MD = NO_GO
PRODUCTION_PMF = NO_GO
PRODUCTION_GCMC = NO_GO
WETLAB_DATA_AS_PREREQUISITE = PROHIBITED
SYNTHETIC_DATA_AS_EXPERIMENT = PROHIBITED
```

## 6. 验收测试

- `check_portability.py`：`PASS=11 WARN=0 FAIL=0`。
- `validate_workspace_navigation.py`：672 链接，`issues: 0`；6 条 `.tmp` 历史归档 warning（预期，非新增）。
- 全量 unittest：见 §6.1（本阶段未修改核心代码，仅新增文档与 CSV）。

### 6.1 测试结果

本阶段**未修改 `07_科研代码/src`、`scripts`、`tests`、`configs` 或任何代码路径**，仅新增文档与数据表。

- 首次直接运行 `py -3.12 -m unittest`：`Ran 992 tests`，1 个 `ImportError: No module named 'mof_ibd'`（`test_doe_analysis` 加载失败）。**根因为未设置 `PYTHONPATH`，与 Phase 36 改动无关。**
- 按 `AGENTS.md` §6 手工设置 `PYTHONPATH`（`environments/python-3.12.10-site-packages`、`src`、`scripts`、`tests`、`tests/fixtures/zeopp_edi`）与 `MOF_IBD_ROOT` 后重跑：

```text
Ran 996 tests in 73.826s
OK (skipped=2)
EXIT=0
```

**结论：996 项（994 通过、2 跳过），与 Phase 35 基线完全一致；无回归。** 测试通过不等于科研结论通过。

## 7. 15 个验收问题的回答

1. **当前 IBD 最值得 MOF 干预的病理机制有哪些？**
   ROS/RNS 氧化应激（证据量最大）、H₂S/肠道化学环境（唯一有直接定量）、巨噬细胞–TNF-α 轴（唯一达 M3）、上皮屏障。菌群目前只是 **M1 相关层**。

2. **ROS/RNS、H₂S、巨噬细胞、上皮屏障和菌群之间是什么关系？**
   构成正反馈网络：菌群失衡 → H₂S↑ / SCFA↓ → 线粒体与 TJ 损伤 → 抗原易位 → 巨噬细胞活化 → ROS/细胞因子 → 进一步屏障损伤。**但没有任何单一研究做过纵向时间序列验证方向性**，因此图谱中的箭头是"文献支持的方向性假设"。

3. **哪些机制已有直接因果证据？**
   只有 **TNF-α 轴**：siRNA 敲低（EVID-07/08/13）与抗体中和（EVID-11）达 **M3**。H₂S 有组分拆分但无通路阻断（M2+）。ROS 催化 **无 M3**。菌群 M1。屏障 M1–M2。**无 M4**。

4. **哪些 MOF 有直接 IBD 口服研究证据？**
   TIER_A 六个：γ-CD-MOF/5-ASA（C01）、CMOF/Qu-TPP（C02）、HUR（C03）、ZTGC（C04）、EVs@UiO-66-NH₂（C05）、CUR-MOF/L1（C07）。另有口服但归 TIER_B：Azo-MOF/6-MP（C06）、mAb-MHPE（C08）、plantaricin 水凝胶（C09）。

5. **哪些 MOF 是活性载体，哪些本身是活性治疗材料？**
   - **活性治疗材料：** CUR-Zn（配体即药）、Cu₂(Olsa)（配体即药）、Ru-MOF / MIL-47(V) / Pt@PCN222-Mn（催化本体）、HUR（气体清除，半活性）。
   - **活性载体：** γ-CD-MOF、UiO-66-NH₂、ZIF-8、Azo-MOF、Mn-ZIF、Ce-MOF（部分兼具催化）。

6. **哪些体系依赖表面包覆、水凝胶或仿生材料？**
   包覆/仿生：HUR（HPMCAS）、mAb-MHPE（多酚多层）、QT-CMOF@HAS、Fe/W-MOF@LM（白细胞膜）、EVs@UiO-66（细菌囊泡）。水凝胶：plantaricin、SA@ZIF-8、CD-MOF/SA-LA、Cu₂(Olsa)/菊粉。

7. **哪些候选存在显著金属释放或胃肠稳定性风险？**
   Cu：HUR、Cu₂(Olsa)；Mn：mAb-MHPE；Ru：Ru-MOF；V：MIL-47(V)；Pt：Pt@PCN222-Mn；Zn：ZIF-8 族与 CUR-MOF；Zr：MOF-808（PBS/碳酸盐损伤）。CD-MOF 风险在水相稳定性与相态，而非金属。

8. **MOF-808 在新体系中应处于什么位置？**
   `CONDITIONAL_CANDIDATE`，TIER_C，三情景敏感性均末位。**无直接 IBD 证据**；UiO-66 的 H₂S 证据不能外推到 MOF-808；批次身份与缓冲稳定性未过。**不进入任何机制赛道短名单。**

9. **γ-CD-MOF 是否仍值得作为重要口服递送方向？**
   是，但定位为 **载体候选**（`LITERATURE_SUPPORTED_CARRIER_CANDIDATE`）。两条独立研究支持平台可复用；限制是相态、水稳定性与孔内定位未证。

10. **CUR-Zn MOF 是否值得独立作为活性配体型 MOF 研究？**
    是。TIER_A，独立赛道 3。理由：配体即药、有物理混合与缺陷对照、多层读数。限制：Zn²⁺ 释放未定量，框架真实性待核查。

11. **哪些候选材料具有最强的机制证据？**
    TNF-α 轴一族（M3）：EVs@UiO-66（C05）、ZTGC（C04）、mAb-MHPE（C08）、SA@ZIF-8（C13/Gao）。

12. **哪些候选材料具有最好的口服递送研究基础？**
    CD-MOF 平台（C01、C02，两条独立研究）；HUR（C03，肠溶 + 口服）；大分子口服族（C04、C05）。

13. **哪些材料疗效证据强，但安全性或结构问题使其不适合优先深入？**
    Ce-MOF@PSS（多模型 + 人标本，但**仅灌肠**）；Pt@PCN222-Mn（级联机制最完整，但**仅 i.p.**）；Ru-MOF（有口服证据，但 Ru 非生理金属）；MIL-47(V)（构效最强，但 V 毒性 + 给药途径不明）；mAb-MHPE（M3，但 Mn 安全未量化 + 抗体成本）。

14. **UPA 是否仍是最合理的后续载荷？**
    **不自动是。** 无任何 UPA–MOF 直接装载证据；UPA 已有口服临床制剂；与 CD-MOF/ZIF-8 的孔径可能不匹配；与金属节点的配位冲突未评估。**保留为候选载荷之一**，需 Phase 37 任务 E 的配位可行性评估后再定。若目标是验证"MOF 递送机制"，5-ASA/槲皮素等已有先例的载荷反而更适合作为机制探针。

15. **下一阶段最值得深入的 2–3 个科学问题是什么？**
    **主线 1（H1）：** H₂S 清除→线粒体→紧密连接的可拆解性，以及 Cu 的必要性（UiO-66 体系）。
    **主线 2（H4）：** CD-MOF 的相态与水稳定性，决定"能否用 CCDC 孔径推断载药"。
    **主线 3（H3）：** CUR-Zn 是否真是周期框架，以及"框架化增益"是否真实。
    暂缓：H2（纳米酶，因注射为主 + 金属安全）、H5（水凝胶，因缺 2×2 拆分）。

## 8. 禁止事项遵守情况

- 未重建 HPC bundle；未探测 HPC 环境；未提交远程作业。
- 未开展生产级 MD / PMF / GCMC。
- 未将 MOF-808 作为唯一研究材料。
- 未为排名而修复 γ-CD-K 未知客体。
- 未重新生成大量 UPA 构型。
- 未设计依赖用户湿实验数据的任务。
- 未生成任何虚构的动物/细胞/稳定性数据。
- 未用测试数量替代科研成果。
- 未因期刊影响因子提升证据等级（Adv. Mater./Sci. Adv. 均未因此升级）。

## 9. 未解决与待办

1. EVID-05（MIL-47(V)）结肠给药途径、EVID-09（Azo-MOF）金属节点，在本地抓取中不可确认，已标 `NOT_REPORTED_IN_CAPTURE` / `HOLD_UNVERIFIED`；需取得 SI 后补。
2. 所有候选均无独立重复研究；这是下一阶段最大的证据缺口。
3. 机制图谱未纳入 2026 年新发表、尚未进入本地语料的文献；若扩展，需重新核验 DOI，不得直接追加。

## 10. 结论

Phase 36 完成了从"材料罗列"到"机制–架构–证据"三层体系的转变。最重要的产出**不是**选出最佳 MOF，而是：

- 一套**可追溯**的文献身份与证据登记（23 条，全部核验）；
- 一套**分级**的机制证据体系（M0–M4，最高 M3，无 M4）；
- 一套**分类**的材料架构（A–G，含非 MOF 对照隔离）；
- 一套**不依赖单一权重**的筛选矩阵（双维度 + 敏感性）；
- 三条**可证伪**的下一阶段主线。

Stage 1 仍 `STAGE1_NOT_RELEASED`；实验数据 0 条。
