# Phase 35｜非湿实验研究资产与缺口盘点

**执行日期：** 2026-12-14
**执行基线：** `c9562b6ff2abd81c8fa5dbce276f5b0fe3e11786`
**盘点原则：** 按内容、来源与 SHA 判断，不按文件名或“旧”字判断；不把代码测试通过等同于科研结果通过。

---

## 0. 一句话结论

项目拥有**可复用的结构来源、分子构象、几何算法、有限真实 QM 运行记录与 996 项软件测试**，但**没有任何本项目湿实验数据**，也**没有 UPA–MOF 相互作用能、没有 300 Ry 受力对照、没有收敛 UPA 几何、没有 300 Ry cutoff QC、没有目标 HPC 作业**。Phase 35 起，缺口不再以“等用户实验数据”表达，而是按结构、参数、算力、外部证据四类分别登记。

---

## 1. 资产分级（按 Phase 35 定义）

### 1.1 `SOURCE_VERIFIED`

| 资产 | 数量/状态 | 来源与 SHA | 说明 |
|---|---|---|---|
| UPA 分子身份 | PubChem CID 58557659；C₁₇H₁₉F₃N₆O；InChIKey `WYQFJHHDOKWSHR-MNOVXSKESA-N` | 公开数据库 + 本地文献 | 立体化学 (3S,4R) 已记录；不是批次实测 |
| MOF-808 实验 CIF | COD-4121463（18,881 bytes）、CCDC 1871192（1,391,588 bytes） | SHA 见结构审计 JSON | 原始字节保留；均未解析为有序孔道模型 |
| Yang 2021 SI 周期模型 | 18 pristine + 9 sulfated CIF | 原始 CIF 目录 | 理论模型，不是实验批次 |
| γ-CD-K MOF CIF | CCDC 1967053/54/55 | 原始 CIF 目录 | 含部分占位/SQUEEZE/未知客体 |
| 文献 | 53 个 PDF；57 个 Markdown 抓取页 | `01_科研文献/`、`UPA/pdf/` | 需逐条登记 DOI 与证据等级 |
| 历史 SHA 台账 | Phase 14–34 | `00_项目管理/` | 历史快照，不重写 |

### 1.2 `MODEL_VALIDATED`

| 资产 | 状态 | 边界 |
|---|---|---|
| Yang Model I 周期模型 | 312 位点、24 Zr 全 8 配位、24 个 μ₂-甲酸根、0 个孔水 | 理论模型；不是项目批次 |
| Yang Model II/III/V/VIII/XI/XV/XVI 等 | 通过历史 V10 化学门（15/18） | 端基/孔水不同；分别登记 |
| T1_v3 Zr₆ 节点簇 | 几何审计通过 | **结构化学审核 11 项仍 `PENDING`，无签字** |
| UPA 三微观态构象 | 49/34/39 个不同几何；GAFF2/AM1-BCC 拓扑 | 阳离子电荷和 0.996/0.997；C16/C17 `ATOMTYPE_UNVERIFIED` |

### 1.3 `COMPUTATION_EXECUTED`

| 计算 | 真实运行 | 结果状态 |
|---|---|---|
| UPA Neutral c1 250 Ry 单点 | 555 s / 8 674 MB | `OK_ENERGY`（历史） |
| UPA Neutral c1 250 Ry 几何优化 | 8 步后 `MAX_ITER` | `GEO_OPT_NOT_CONVERGED`（最大力 8.40×10⁻³ Ha/bohr） |
| 250 vs 300 Ry 同几何单点 | 已运行 | 能量差 1.718 kcal/mol；**不是**逐原子力对照 |
| 水二聚体 BSSE | Phase 18/19 | CP 校正 E_int 3.750 kcal/mol（方法学验证，不是 UPA） |
| ZrO₂ SCF 收敛诊断 | Phase 19 | `ALPHA 0.2` 54 步收敛；仅三原子模型 |
| Zeo++ 孔道计算 | 15/18 模型 | 模型层数值；3 个模型化学门阻断 |
| V9/V10 几何筛选 | 4200 次静态试探 + 49 条路径 | `MODEL_ONLY`；判据已勘误 |
| Phase 35 几何判据审计 | 本次新增 | 见 §2 |

### 1.4 `COMPUTATION_QC_PASSED`

| 项目 | QC 内容 | 结论 |
|---|---|---|
| 水二聚体 BSSE 解析 | 与打印表交叉校验 | PASS（方法学） |
| Phase 28 HPC bundle | 独立验证器 `ok=true` | PASS（工程层，未提交作业） |
| 结构身份复核（Phase 35） | 18 模型 + 3 CCDC + 2 实验 CIF 重算，与 V10 台账逐项比对 | 一致；3 个 SI CIF 存在 loop arity 缺陷 |
| 几何判据（Phase 35） | 同输入复现 V9 span、V10 路径、正对照、插值收敛 | 见 §2 |

### 1.5 `LITERATURE_DERIVED`

- 20 篇本地 IBD/MOF 文献抓取页 + 53 个 PDF。
- 已建立 [Phase 35 IBD–MOF 文献证据登记表](../../01_科研文献/Phase35_IBD_MOF文献证据登记表.csv)。
- 所有条目保持文献属性；不得转写为本项目实验。

### 1.6 `MODEL_ONLY`

- Yang 18 个周期模型、γ-CD-K 三份单晶模型、T1 簇、UPA 三微观态、4200 次静态姿态、49 条路径、Phase 35 几何见证。
- 均不能支撑载药量、释放率、稳定性、疗效或安全性结论。

### 1.7 `SYNTHETIC_TEST_ONLY`

- `07_科研代码/tests/fixtures/` 下的合成 CIF、Bundle、质量平衡夹具。
- 仅用于软件失败关闭测试，不是科研证据。

### 1.8 `BLOCKED`

| 缺口 | 类型 | 具体阻断 |
|---|---|---|
| 300 Ry 逐原子力对照 | 算力 | 本机内存 < 11.9 GB；无 HPC 授权 |
| UPA 收敛 DFT 几何 | 算力 | 250 Ry 8 步未收敛；300 Ry 未运行 |
| UPA–Zr₆ E_int / BSSE | 科学前置 + 算力 | T1 未签字；无 host/guest/complex 真实运行 |
| UPA WFN 读取验证 | 方法 + 算力 | 仅 6 原子解析器标定；46 原子未验证 |
| s1–s4 生产续算 | 前置 | 无 screen QC、无收敛几何 |
| C16/C17 QM 参考 | 科学前置 | C16 `WAIT_GEOMETRY`；C17 `QM_REFERENCE_PENDING_METHOD` |
| 目标 HPC | 外部 | 无调度器、allocation、SSH、远程授权 |
| 生产 MD/PMF/GCMC | 参数 | `NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD` |
| 真实材料批次 | 外部证据 | 用户不提供；公开 CIF 不等于批次 |

---

## 2. Phase 35 新增的可复核科学工作

### 2.1 结构身份与化学模型独立复核

脚本：`07_科研代码/scripts/phase35_structure_identity_audit.py`
输出：`04_MOF_MCOF/Phase35_结构身份审计/`

- 23 条结构记录：18 Yang 模型 + 3 CCDC + 2 实验 MOF-808。
- 独立重算组成、占位、Zr–O 配位、甲酸根/BTC 碳分类、水/羟基氧分类、形式电荷记账。
- 与 V10 历史台账比对：已解析模型全部一致（组成、Zr CN、甲酸根计数、源 SHA）。
- **新发现：** Yang SI 的 IV、VI、XIII 三个 CIF 存在 `_atom_site_*` loop 值数多于标签数的格式缺陷，Gemmi 0.7.5 无法直接解析；项目已有“仅补 occupancy 标签”的派生副本，其重算结果与 V10 台账一致。原始文件未修改。

### 2.2 V9/V10 几何判据与插值收敛

脚本：`07_科研代码/scripts/phase35_geometry_path_criterion.py`
输出：`05_载药计算/Phase35_V9V10几何路径审计/`

- 同输入复现 V9 span：3 态 6 组全部 >2 Å（9.36–20.77 Å），判据无判别力。
- 同输入复现 V10：Model I 在 grid 6/8/10、12/24 取向、两个种子下全部 `NOT_FOUND`。
- 正对照：Model V/neutral（grid 8）、Model V/N9⁺（grid 10）、Model VIII/N9⁺（grid 8/10）找到路径。
- **新结果：** 4 条正对照路径在 0.25 Å / 5° 更细插值下仍成立，最小硬球间隙 0.053–0.645 Å；全部为固定取向平移路径（取向变化 0 次）。
- **新结果：** 网格密度非单调（Model V/neutral 在 grid 8 找到、grid 10 未找到），单网格 `NOT_FOUND` 不能读作“不存在通路”。

---

## 3. 缺口分类（不再以“等用户数据”表达）

| 缺口类别 | 具体内容 | 可由本项目独立解决？ |
|---|---|---|
| 结构 | γ-CD-K 的 SQUEEZE 客体身份、1967053 的 refcode/相名冲突 | 部分：需 CCDC/作者确认，不能靠删除客体解决 |
| 参数 | UPA 电荷精度、C16/C17 原子类型、MOF 节点力场、交叉项、溶剂模型 | 部分：需要 QM 参考与参数化工作 |
| 算力 | 300 Ry 力对照、46 原子 WFN、收敛几何、E_int | 否（当前资源） |
| 外部证据 | 真实材料批次、湿实验验证、HPC allocation | 否；但不阻断非湿实验研究 |
| 方法 | 连续路径判据、采样收敛、失败关闭 | 是（Phase 35 已推进） |

---

## 4. 不得混淆的边界

1. 996 项测试通过 ≠ 科研结论通过。
2. 结构 CIF 通过语法/晶胞检查 ≠ 孔道模型验证。
3. 硬球几何路径 ≠ 扩散路径。
4. 文献稳定性数据 ≠ 本项目材料稳定性。
5. 理论模型孔道 ≠ 真实批次孔道。
6. Stage 1 未放行 ≠ 项目停止。
