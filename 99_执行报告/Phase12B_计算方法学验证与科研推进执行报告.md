# Phase 12B｜计算方法学验证与科研推进执行报告

**执行日期：** 2026-12-07（Asia/Shanghai）
**阶段性质：** 计算方法学验证、既有证据修正、资料/软件门控；**没有开展任何湿实验、细胞实验或动物实验**。
**总体状态：** `CONDITIONAL_GO_FOR_METHOD_AND_ACQUISITION`（方法层可继续；生产级 UPA@MOF-808 模拟 `BLOCKED`）
**证据标签：** 全项目 `NO_WET_LAB`；新计算 `MODEL_ONLY` / `MODEL_ONLY_GEOMETRY`；未测参数 `NOT_MEASURED`。

---

## 0. 一句话结论

Phase 12B 完成了三件“能立刻降低科研风险”的事：

1. **纠正了 V9 的路径标签**：`GEOMETRIC_PATH_IN_MODEL` 实际是“固定取向下可及连通分量跨度 >2 Å”，已正式勘误为 `ACCESSIBLE_COMPONENT_SPAN_GT_2A`；同输入回归逐位复现 16.2594 / 9.3572 / 20.7663 Å，并证明该判据在 24/24 组都“成功”、几乎没有判别力。
2. **把 Zeo++ 结果从“一次运行”推进到“采样收敛性可审计”**：对 5 个代表模型做多档采样 + 重复运行，全部原始输出、命令、退出码、SHA 保留（详见 §5.3）。
3. **把 DFT/MD/MC 从“想法”推进到“可审计的协议 + 参数清单 + 阻断原因”**：DFT 给出簇截断/电荷/BSSE 方案与输入模板；MD 从 Pan 2025 SI 转录 138 行力场参数并标出来源缺口；MC 给出 CMC–GCMC 复现方案。三者均因软件/来源缺失而 `BLOCKED`，**没有伪造任何计算结果**。

一句话：**方法学体系建立起来了，但还不能做 UPA@MOF-808 的生产级预测。**

---

## 1. 本阶段完成的任务（B0–B9）

| 工作包 | 任务 | 状态 | 主要交付 |
|---|---|---|---|
| **B0** | 资料与软件环境核验 | 完成 | `Phase12B_资料与软件状态.csv/.json` |
| **B1** | V9 判据纠正、V9/V10 回归、采样敏感性 | 完成 | `V9路径判据勘误_Phase12B.md`、`Phase12B_几何算法回归与收敛性报告.md` |
| **B2** | Zeo++ 代表性模型收敛性复核 | 完成 | `Phase12B_ZeoPP收敛性复核_run01/`、`Phase12B_ZeoPP采样收敛性复核.md` |
| **B3** | UPA/鞣花酸/13 候选身份与微观态 | 完成 | `Phase12B_分子身份与微观态核验/`、2 份主题文档 |
| **B4** | Zr6 节点 DFT 方法学 | 协议完成，执行 `BLOCKED` | `Phase12B_MOF808_Zr6节点DFT模型方案.md` + 模板 |
| **B5** | Pan 2025 力场清单与 MD 复现评估 | 清单完成，执行 `BLOCKED` | `Phase12B_MOF808_forcefield_manifest.csv`、评估报告 |
| **B6** | Ohshima 2026 液相 MC 方法学 | 分析完成，执行 `BLOCKED` | `Phase12B_CMC_GCMC_method_validation.md` |
| **B7** | 鞣花酸证据与 MOF 架构 | 完成 | `Phase12B_EllagicAcid_Evidence_and_MOF_Architecture.md` |
| **B8** | IBD 公共组学 | 获取方案完成，未下载 | `Phase12B_IBD公共组学数据获取方案.md` |
| **B9** | 海藻酸盐多尺度 | 可行性/参数清单完成 | `Phase12B_海藻酸盐多尺度模型可行性.md` |
| 附加 | PBPK 参数审计 | 完成 | `Phase12B_UPA_PBPK_parameter_audit.csv`、可识别性报告 |
| 附加 | 工具文档 | 完成 | `02_GitHub工具/Phase12_工具文档/README.md` |

---

## 2. 实际运行的计算

### 2.1 B0：资料与软件核验（真实运行）

脚本：`07_科研代码/scripts/phase12b_verify_inputs_and_software.py`

| 检查 | 结果 |
|---|---|
| Phase 12A 迁移账本 | **6/6 SHA-256 匹配** |
| UPA 语料核对表 | **35/37 SHA 匹配、2 缺失（PSG 可选 + ClinPharm 已另存）、0 哈希不符** |
| P0 文件/结构（FDA/Ohshima/Pan/Yang/Hsieh + 2 个 CIF 计数） | **12/12 检查项通过**（10 个文件 + 18 pristine / 9 sulfated CIF 计数） |
| Yang pristine CIF | **18**；sulfated **9**（未合并） |
| Python 科学包 | RDKit 2026.09.1、NumPy 2.5.4、SciPy 1.18.1、Gemmi 0.7.5、openpyxl 3.1.5、matplotlib 3.11.1、PyMuPDF 1.28.2 全部可用 |
| DFT/MD/MC 软件 | **16/17 缺失**；仅项目自带 Zeo++（`network.exe`）可用 |

### 2.2 B1：V9/V10 同输入回归（真实运行）

脚本：`phase12b_upa_path_regression.py`
输入：Model I/V/VIII/XVI；UPA SDF SHA `875653de…eb6d`；seed 2026102501（及 V10 逐模型派生种子）。
输出：72 条 V9 span 记录 + 84 条 V10 path 记录。

### 2.3 B2：Zeo++ 采样收敛性（真实运行）

脚本：`phase12b_zeopp_convergence.py`
模型：I、II、V、VIII、XVI。

- 每个模型 9 个 Zeo++ 调用（`.res` + 3 档面积 + 3 档体积 + 2 个中档重复），共 **45 次调用，全部退出码 0**。
- 每个模型保留 30 个原始文件（共 **150 个**），另有 2 个汇总文件（合计 **152 个**）。
- 探针 1.2 Å；面积 10k/50k/100k 点/原子；体积 20k/100k/200k 点/胞；中档重复一次。
- 输入 CIF 与 V10 模型记录 SHA-256 逐模型校验通过。

### 2.4 B3：分子身份（真实运行）

脚本：`phase12b_molecular_identity.py`
结果：13/13 身份匹配；17 个保留微观态文件核验；鞣花酸 1 中性 + 2 单阴离子 + 4 双阴离子 SDF。

**没有运行的东西：** DFT、MD、MC、PBPK 仿真、组学下载、水凝胶模拟。原因见 §3。

---

## 3. 未能运行的计算及原因

| 计算 | 状态 | 原因 | 是否可用猜测值绕过 |
|---|---|---|---|
| DFT 簇基准（ORCA/CP2K/Gaussian） | `BLOCKED` | 软件缺失；簇坐标需专家批准；Conic 2020 全文缺失 | **否** |
| 周期 DFT 晶格/PA 复现 | `BLOCKED` | 无 CP2K；无批准输入 | **否** |
| Pan 2025 水/离子 MD | `BLOCKED` | 无 LAMMPS/PLUMED；Frank 2024 全文缺失（电荷/DFT 级别）；无作者输入卡 | **否** |
| UPA/budesonide/EA MD/PMF | `NO-GO` | 无药物参数/交叉项；力场未验证 | **否** |
| Ohshima 5FU/ZIF-8 CMC-GCMC | `BLOCKED` | 无 RASPA2；Ohshima SI 未本地；ZIF-8 CIF 门控拒绝 | **否** |
| UPA@MOF-808 载药量 MC | `NO-GO` | 方法未复现；电荷/端基/逸度未定 | **否** |
| PBPK 仿真 | `NOT_RUN` | 无本地软件/模型；Favaron 2024 全文缺失 | **否**（不据摘要补参数） |
| IBD 组学 | `PLANNED` | 本轮只做方案，未下载 | — |
| 海藻酸盐原子级/连续模型 | `NOT_RUN` | 无实测参数；工具缺失 | **否**（只允许假设范围敏感性） |

---

## 4. 关键参数

### 4.1 几何/路径

| 参数 | 值 |
|---|---|
| 宿主半径 | H 1.09 / C 1.70 / O 1.52 / Zr 2.00 Å |
| 客体半径 | H 1.09 / C 1.70 / N 1.55 / O 1.52 / F 1.47 Å |
| V9 | 固定取向；8×8×8；0.50 Å；span>2 Å |
| V10 | 12 取向；15°；0.50 Å；target=start+0.5a |
| 敏感性 | grid 6/8/10；取向 12/24；半径 0.95/1.00/1.05 |
| 种子 | 2026102501；V10 每模型 +10000×序号 |

### 4.2 Zeo++

| 参数 | 值 |
|---|---|
| 软件 | Zeo++-LSMO commit `e4bb4db…`；binary SHA `1d07f47…` |
| 探针 | 1.2 Å |
| 半径 | H 1.09 / C 1.70 / O 1.52 / Zr 2.00 Å |
| 采样档 | 面积 10k/50k/100k per atom；体积 20k/100k/200k per cell；中档重复 |
| 定义 | Di=最大内含球；Df=最大自由球（PLD 别名）；Dif=自由路径上最大内含球 |

### 4.3 分子身份

| 参数 | 值 |
|---|---|
| RDKit | 2026.09.1 |
| EA 中性 SMILES | `C1=C2C3=C(C(=C1O)O)OC(=O)C4=CC(=C(C(=C43)OC2=O)O)O` |
| EA InChIKey | `AFSDNFLWKVMVRB-UHFFFAOYSA-N` |
| EA 微观态 | 1 中性 + 2 单阴离子 + 4 双阴离子 |
| 构象重生成 | 否 |

### 4.4 DFT/MD/MC（协议，不是运行值）

- DFT：CP2K PBEsol-D3 200 Ry；ORCA M06-L/SDD/def2-TZVP；T1 簇 `Zr6O4(OH)4(HCOO)6(OAc)6`（电荷 0，单线态）。
- MD：TIP4P-Ew；Joung–Cheatham 离子；Lorentz–Berthelot；LAMMPS；NPT 298 K/1 atm；1 fs；12/10 Å；PPPM。
- MC：RASPA2；CBMC；298 K；12 Å；Ewald；CMC+Widom 逸度；block averaging。

---

## 5. 重要计算结果

### 5.1 V9 判据勘误（核心）

| UPA 态 | V9 原值 / Å | 复算 / Å | 新标签 |
|---|---:|---:|---|
| neutral | 16.2594 | **16.2594** | `ACCESSIBLE_COMPONENT_SPAN_GT_2A` |
| N9+ | 9.3572 | **9.3572** | 同上 |
| N17+ | 20.7663 | **20.7663** | 同上 |

**判别力检验：** 72 条 span 记录（24 组 × 3 网格）全部 >2 Å（最小 4.17、中位 17.29、最大 24.74 Å）。该阈值对这批模型几乎不筛选任何东西。

### 5.2 V9/V10 2×2 回归

| 判据 | V9 起始姿态 | V10 起始姿态 |
|---|---:|---:|
| V9 span >2 Å | 12/12 | 12/12 |
| V10 到对侧半胞 | 0/12 | **2/12**（Model V neutral、Model VIII N9+） |

**解释：** 差异由“判据 + 起始孔腔 + 取向自由度”共同造成；不是新的物理发现。两套状态不得合并。

**采样敏感性：** grid 10 使 Model V / N9+ 翻为 FOUND；24 取向未翻转任何 NOT_FOUND；半径 0.95/1.05 未改变 FOUND 集合。

### 5.3 Zeo++ 收敛性

| 指标 | 结果 | 与 V10 比较 |
|---|---|---|
| Di / Df / Dif | 5/5 模型逐位一致 | 差值 **0.00e+00** |
| ASA（100k/原子） | 1956.19 / 2054.06 / 1949.23 / 1866.34 / 1652.09 m²/g | 相对差 **0.00%** |
| AV（200k/胞） | 0.6576 / 0.6244 / 0.6729 / 0.6473 / 0.5276 cm³/g | 相对差 **0.00%** |
| ASA 10k→100k | 最大 **0.314%**（Model XVI） | 仅影响低采样档 |
| ASA 50k→100k | 最大 **0.138%**（Model VIII） | — |
| AV 20k→200k | 最大 **0.671%**（Model XVI） | — |
| AV 100k→200k | 最大 **0.356%**（Model I） | 限制有效位数 |

**方法学发现：** 同采样数重复运行的解析数值完全相同（仅输出文件名不同），说明该 Zeo++ 构建的面积/体积采样是确定性的。**重复运行不能估计随机误差**；误差只能由采样数变化估计。

**结论：V10 主比较不需要修正。** 模型间差异（Df 11.47–13.34 Å、ASA 1652–2054 m²/g、AV 0.528–0.682 cm³/g）远大于采样误差；但 ASA/AV 不应引用超过 3 位有效数字。VI/VII/XVIII 仍保持结构门控阻断，未尝试修复。

### 5.4 分子身份

- 13/13 候选 InChIKey/分子式/电荷与 Phase 11 表一致。
- 17 个保留微观态 SDF（每态 5 构象）全部 `RETAINED_NOT_REGENERATED`。
- budesonide 单差向异构体、berberine 永久阳离子、quercetin 7-酚氧负离子等限制已记录。
- EA：1 中性 + 2 单阴离子 + 4 双阴离子；内酯开环排除；跨电荷态能量不比较。

### 5.5 力场清单

- Pan 2025 SI Table S1–S5 转录 **138 行**，全部数值在 SI 文本中复核存在（0 失败）。
- **来源缺口（关键）：** 电荷推导方法、GA 拟合的电子结构级别、Zr LJ 的 UFF 归属，在本地 Pan 2025 文件中均未说明；SI §1.1 指向 Frank & Paesani 2024（本地缺失）。
- **结论：** 参数“有什么”清楚，“怎么来的”不完整；不能称“已验证力场”。

### 5.6 PBPK

- 33 行参数审计；FDA p.8 Table 1 已核（pKa 4.7、0.2 mg/mL、389.38/380.38、11.5×10⁻⁶ cm/s、2.5）。
- FDA 申请人 Simcyp V17（ADAM + minimal PBPK）；Riad 2026 Simcyp V22（Peff 4.484×10⁻⁴ cm/s；2.67 L/kg；%PE≤20%）。
- 现有模型覆盖 ER 片剂全身暴露，**不覆盖** MOF/藻酸盐结肠局部递送；Favaron 2024 缺失。

### 5.7 鞣花酸

- 无直接人体 RCT；石榴汁研究不是 EA。
- 材料学上更合理的是**配体**（Bi/Zr-ellagate），不是 MOF-808 客体。
- catechol 与 Zr6 竞争配位风险高；**不得默认加入 MOF-808 载荷列表**。

---

## 6. 原始数据位置

| 内容 | 路径 |
|---|---|
| B0 状态台账 | `00_项目管理/Phase12B_资料与软件状态.csv` / `.json` |
| V9/V10 回归 | `05_载药计算/Phase12B_几何算法勘误与收敛性/` |
| Zeo++ 收敛性 | `04_MOF_MCOF/孔道分析/Phase12B_ZeoPP收敛性复核_run01/` |
| 分子身份/微观态 | `03_UPA分子研究/Phase12B_分子身份与微观态核验/` |
| 力场清单 | `04_MOF_MCOF/Phase12B_力场与DFT方法/` |
| DFT 模板 | `04_MOF_MCOF/Phase12B_力场与DFT方法/input_templates/` |
| PBPK 审计 | `00_项目管理/Phase12B_UPA_PBPK_parameter_audit.csv` / `.json` |
| 执行命令与结果 SHA-256 | `07_科研代码/logs/Phase12B_执行命令与结果SHA256清单.md` |
| 本轮临时日志/中间物 | `.tmp/runs/2026-12-07/phase12b/` |

---

## 7. 代码位置

| 脚本 | 用途 |
|---|---|
| `phase12b_verify_inputs_and_software.py` | 资料 SHA + 软件盘点 |
| `phase12b_upa_path_regression.py` | V9/V10 同输入回归 + 敏感性 |
| `phase12b_zeopp_convergence.py` | Zeo++ 多档采样 |
| `phase12b_molecular_identity.py` | RDKit 身份/微观态 |
| `phase12b_build_forcefield_manifest.py` | Pan 2025 力场清单 |
| `phase12b_build_pbpk_audit.py` | PBPK 参数审计 |
| `tests/test_phase12b_contracts.py` | 交付物一致性测试 |

---

## 8. 测试结果

| 检查 | 命令 | 结果 |
|---|---|---|
| 可移植性 | `python 07_科研代码/scripts/check_portability.py` | **PASS=11 WARN=0 FAIL=0**，退出码 0；扫描 124 个受维护文件，0 盘符路径 |
| 导航 | `python 07_科研代码/scripts/validate_workspace_navigation.py` | 链接 210 条；Phase 12B 新增链接全部可达；历史 archive warning 仍为 6 条 |
| 全量测试 | `python -m unittest discover -s 07_科研代码/tests -p "test_*.py" -v` | **Ran 98, OK (skipped=1)**，退出码 **0** |
| 基线对照 | 原 92 项 + 新增 6 项 Phase 12B 契约测试 | 97 通过、1 跳过；**没有删除测试、没有放宽断言、没有新增跳过** |

**WinError 32 处理：** 将 `test_workbook_reexport.py` 的临时根从同步盘 `.tmp/runs/2026-10-27/` 改到系统临时目录（可用 `MOF_IBD_TEST_TMPDIR` 覆盖）。本轮单进程全量 98 项一次通过，**cleanup error 未再出现**。这不是放宽断言：所有 workbook 断言原样保留。

**测试的边界：** 这些测试证明“脚本按设计生成/校验交付物”，不证明“科学结论正确”。Zeo++ 收敛性是数值采样检查，不是实验孔径；路径回归是几何语义检查，不是扩散或载药。

---

## 9. 外部资料缺口

| 缺口 | 状态 | 影响 |
|---|---|---|
| Frank & Paesani 2024 全文 | `PAYWALL_USER_ACCESS_REQUIRED` | Pan 2025 力场来源无法完全核实 |
| Conic 2020 全文 + SI | `PAYWALL_USER_ACCESS_REQUIRED` | DFT 节点物种无法逐项对照 |
| Ohshima 2026 SI | 未本地 | CMC-GCMC 参数无法完整重建 |
| Favaron 2024 全文 | `PAYWALL_USER_ACCESS_REQUIRED` | 结肠局部暴露模型无法参数化 |
| Bala 2006 全文 | `PAYWALL_USER_ACCESS_REQUIRED` | EA 溶解度/pKa 仅二手 |
| Xiang 2026 / Wang 2026 | `PAYWALL_USER_ACCESS_REQUIRED` | EA 机制/材料证据仅摘要 |
| Liu 2026 / Grape 2020 | 开放获取，未下载 | 机制/结构细节未核 |
| PSG_211675.pdf | 可选缺失 | 不影响核心 |
| Hsieh 2026 原始数据 | 作者不共享 | 只能用论文图/SI |
| CCDC 1967053 身份 | 外部待答 | γ-CD-K 定量孔仍阻断 |

更新表：`00_项目管理/Phase12B_外部资料缺口更新.csv`（19 行）。

---

## 10. 下一阶段建议（最值得投入的三项）

1. **DFT 节点基准（最高优先）**
   取得 ORCA 与 CP2K；由结构化学负责人批准 T1 簇；完成 T1 优化 + 频率 + counterpoise + 隐式水；复现 Yang 2021 的晶格/PA 趋势。产出“节点化学/电荷/BSSE”可信基线。

2. **MOF-808 水/离子 MD 基准**
   取得 Frank 2024 全文；安装 LAMMPS + PLUMED；按 Pan 2025 参数复现水/离子体系；报告 RDF、配位、PMF 收敛与误差。通过后才讨论药物。

3. **液相 MC 基准**
   取得 RASPA2 与 Ohshima SI；复现 5FU/溶剂/ZIF-8；报告载量、溶剂竞争、block error 与实验差异。通过后才评估 MOF-808。

**不建议**在以上三项完成前启动“UPA@MOF-808 载药量预测”或任何湿实验。

---

## 11. 是否具备进入 UPA@MOF-808 正式计算的条件

**不具备。** 逐项：

| 条件 | 状态 |
|---|---|
| MOF-808 端基/电荷模型专家签字 | 未完成 |
| DFT 簇基准（优化/频率/BSSE） | 未运行 |
| MD 力场来源核验 + 水/离子基准 | 未完成 |
| 药物参数 + 交叉项验证 | 未开始 |
| MC 方法基准 | 未复现 |
| 实验载药/释放外部验证 | 无（`NO_WET_LAB`） |
| 软件/输入/SHA/误差完整 | 不具备（软件缺失） |

**结论：** 正式计算 `BLOCKED`；湿实验/动物 `NO-GO`。

---

## 12. 最终科研决策门

| # | 问题 | 判定 | 依据 |
|---:|---|---|---|
| 1 | MOF-808 结构与孔道计算是否足以支持后续研究？ | **CONDITIONAL GO** | 15/18 模型经原始输出核验；5 个代表模型收敛性已复核；但仍是理论模型，非项目批次 |
| 2 | V9/V10 几何算法问题是否纠正？ | **GO** | 正式勘误 + 同输入逐位复现 + 2×2 回归 + 采样敏感性 |
| 3 | UPA 与鞣花酸身份/微观态是否可靠？ | **GO（身份）/ CONDITIONAL（EA 微观态）** | 13/13 InChIKey 匹配；EA 位点为候选枚举，非实验物种分布 |
| 4 | Pan 2025 力场能否被独立复现？ | **BLOCKED** | 无 LAMMPS；Frank 2024 缺失；电荷/DFT 级别/Zr LJ 归属未证实 |
| 5 | Ohshima 2026 CMC-GCMC 能否被独立复现？ | **BLOCKED** | 无 RASPA2；SI 缺失；ZIF-8 结构门控 |
| 6 | DFT 簇模型是否有可靠节点化学/电荷/BSSE 依据？ | **BLOCKED** | 仅协议；无批准簇、无软件、无 BSSE 数值 |
| 7 | 是否具备 UPA@MOF-808 DFT/MD/MC 必要条件？ | **NO-GO / BLOCKED** | 上述 4–6 均未通过 |
| 8 | PBPK 能否支持未来局部递送研究？ | **CONDITIONAL GO（仅参数/假设）** | 参数审计完成；无结肠局部模型；Favaron 缺失 |
| 9 | 鞣花酸应作为独立活性分子、MOF 配体还是 MOF 客体？ | **MOF 配体（独立材料线）** | 已有 Bi/Zr-ellagate；客体路线无证据且有竞争配位风险 |
| 10 | 下一阶段最值得投入的三项计算任务？ | **DFT 节点基准；MD 水/离子基准；MC 液相基准** | 见 §10 |

### 12.1 分类结论

| 类别 | 内容 |
|---|---|
| **GO** | V9 勘误与标签统一；分子身份核验；Zeo++ 采样收敛性复核；PBPK 参数审计；EA 作为配体的独立评价 |
| **CONDITIONAL GO** | MOF-808 结构/孔道作为方法学基线；PBPK 作为假设生成；海藻酸盐参数需求清单 |
| **BLOCKED** | DFT 簇基准；周期 DFT；Pan 2025 MD 复现；Ohshima MC 复现；UPA@MOF-808 生产级模拟 |
| **NO-GO** | 湿实验/细胞/动物；任何“载药率/释放率/疗效”数字；1 bar GCMC 当液相载量；ER 片剂 PBPK 当 MOF 验证；EA 作为 MOF-808 默认客体；未验证力场的药物 PMF |

---

## 13. 最后的原则

- **没有真实运行，就不声称计算完成**：DFT/MD/MC 只有协议和清单，没有数值。
- **没有来源，就不补参数**：力场来源缺口、PBPK 全文缺口、EA 全文缺口均按缺失记录。
- **没有湿实验，就不写性能**：载药、释放、稳定性、靶向、疗效全部保持未测/NO-GO。
- **不覆盖历史**：V9/V10 JSON、历史报告、V6—V10 SHA 清单均未改写。

**Phase 12B 最重要的成果不是“算出了 UPA@MOF-808 的性能”，而是建立了一套能被独立复现、边界清楚、可以逐步迁移到真实体系的计算方法学。**
