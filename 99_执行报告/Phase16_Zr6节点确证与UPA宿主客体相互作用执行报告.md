# Phase 16｜Zr6 节点确证与 UPA 宿主–客体相互作用执行报告

**日期：** 2026-12-08  
**上游：** Phase 15 `CONDITIONAL_GO`  
**本阶段总体：** **`CONDITIONAL_GO`**（仅方法学/证据链推进；**不是**生产 MD 放行）  
**三个研究门控：** A 局部 QM = `BLOCKED`；B 生产交叉力场 = `NO_GO`；C 生产 MD = `NO_GO`  
**证据标签：** `MODEL_ONLY`；全项目 `NO_WET_LAB`

---

## 1. 执行摘要

Phase 16 没有追求“跑完所有 DFT”，而是按 P0→P8 逐项提高证据等级。最重要的结果：

1. **T1 甲基 H 修正算法确有缺陷。** Phase 15 v2 的 `score = (nclash, min_o, min_h)` + `score < best[0]` 在冲突数相同时选择**最小** H···O/H···H，且评分不含 H···Zr。Phase 16 独立重算 6×24 个扭转，建立 **T1_v3**（仅甲基 H 扭转；重原子 0 位移）；v2 在 6/6 甲基上都不是最优，v3 改善 H···O 0.05–0.28 Å。v1/v2/v3 都没有严重非键冲突，但 **T1 仍 `STRUCTURE_CHEMISTRY_REVIEW_PENDING`，无人工签字**。
2. **UPA 电荷和偏差的根因找到了。** 0.996000 / 0.997002 不是 BCC 不守恒，也不是原子映射错误；根因是 `sqm.out` 的 Mulliken 电荷只按 **3 位小数**输出，antechamber 把舍入后的逐原子电荷带入 BCC。BCC 增量总和 ≈0，mol2/prmtop 与 PRE.AC 一致。严格 ≤1×10⁻⁴ 在这条路线下不可达。
3. **C16/C17 警告是通用歧义，不是 UPA 特有错误。** 同样的 `cc/cd` 警告出现在 imidazo[1,2-a]pyridine（与 UPA 核心最接近的 5/6 氮杂稠合参考）上；indole/7-azaindole/purine 不警告。标记 **`ATOMTYPE_UNVERIFIED`**，不手工改类型。
4. **Phase 15 T1 DFT 实际是 PBEsol-D3(0)，不是 D3(BJ)。** `.dftd` 直接显示 `Zero Damping parameter (sr6)=1.345, sr8=1.0`；XC 通过水分子显式 PBEsol 逐位复现。50/60 Ry 差 **5.909253353 Ha**，说明网格远未收敛；本机 50 Ry 变体 `mmap errno 12`。
5. **P4 仍无 E_int。** 用 T1 v3 重新生成 24 个 `INITIAL_GEOMETRY_ONLY`（最短 4.925 Å，0 个 <2.5 Å 冲突）和 12 个代表；建立 complex/host/guest 模板与 E_int/BSSE 协议；没有输出任何相互作用能。
6. **交叉项只到风险表。** LB 候选已算，Zr–water LB 与 Phase 13 一致；但 CM5 vs AM1-BCC、GAFF vs GAFF2、Zr UFF/GA 拟合、N9⁺ 净 +1 反离子等问题未解决，`NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD`。
7. **HPC 方案可执行但未提交。** 250 Ry / TZV2P / D3(BJ) 模板与 6 个 Slurm 模板已建立；资源数字是规划起点，需 HPC benchmark。

---

## 2. 工作包结果

### P0 基线与证据审计

- 分支 `main`，HEAD `94e0d2b` = `origin/main`；父提交 `1d8af52` 是 Phase 15 执行前快照，不是最新 HEAD。
- 工作区无已跟踪修改；未跟踪 Phase 16 输出 + `02_GitHub工具/third_party/zeopp-lsmo/source/`（第三方源码，未移动）。
- Phase 15 **214/214** 登记文件 SHA-256 匹配；无缺失/不匹配。
- 测试：开始时 **109 项（108 过/1 跳/0 失败）**；Phase 16 最终 **116 项（115 过/1 跳/0 失败）**；portability **PASS 10 / FAIL 1**（`__pycache__` 827 项）；navigation 开始 279/0/6，最终 **305/0/6**。
- AGENTS.md 仍有 V10/92 测试的过时描述；已更新为 Phase 16 当前状态与 116 项测试基线（见 §6）。
- 详见 `00_项目管理/Phase16_基线与差异审计.md`。

### P1 T1 模型

- 独立复现 Phase 15 v2 的排序反转、H···Zr 缺失、1–2/1–3 未显式排除。
- 6×24 扫描；v3 的 H–C–C/H–C–H = 109.47°，C–H = 1.09 Å，H···Zr 4.61–4.72 Å，0 严重冲突。
- v2→v3 的 H 最大位移 2.054 Å；重原子 0 位移。
- 可选 **T1_BTC_edge**：97 原子，C25H30O36Zr6；环 C–C 1.3986–1.4001 Å，平面偏差 0.0018 Å；两个远程羧酸根以 COOH 封端（C–OH 1.31、C=O 1.21 Å），非键最短 C···O 2.762 Å（ratio 0.858，无严重冲突）；带 `CAP_GEOMETRY_ASSUMPTION`。
- 审查包 `04_MOF_MCOF/Phase16_T1_review_packet/`：原子表、配位表、电荷、键长、羧酸根模式、Zr–Zr、甲基几何、全扫描、位移、来源 SHA、空白审查表。
- 状态仍 **`STRUCTURE_CHEMISTRY_REVIEW_PENDING`**。

### P2 UPA 参数

- 电荷 trace：AM1 报告总电荷 1.000；sqm 3 位小数和 0.996/0.997002；PRE.AC 同；BCC 增量总和 ≈0；mol2/prmtop 同；映射 1:1。
- `-eq 1` 等化解释了 F 原子的逐原子差（总和不变），不是映射错误。
- C16/C17：neutral/N9⁺ 有警告，N17⁺ 无（C17 变 `cd`）；稠合 5/6 氮杂芳环通用歧义；`ATOMTYPE_UNVERIFIED`。
- 13 improper = 12 通用 + 1 specific；优先 QM 项：酰胺 C5 的 X–X–c–o；稠合芳环 C12/C14/C17/C10/C11 的 X–X–cc–X/X–X–cd–X。
- 未做 QM 参考；`PARTIAL`。
- 详见 `03_UPA分子研究/Phase16_UPA_GAFF2参数质量复核报告.md`。

### P3 DFT

- XC=PBEsol（水分子显式 PBEsol 逐位复现；纯 PBE 差 0.071 Ha）。
- D3=`DFTD3`（零阻尼），不是 `DFTD3(BJ)`；`.dftd` 直接证据；水二聚体 D3(0) −0.0005711 Ha vs D3(BJ) −0.0004729 Ha。
- 缺失 REL_CUTOFF 不是 5.9 Ha 来源（水分子 <6×10⁻⁸ Ha）。
- 50/60 Ry 差 5.909253353 Ha；本机 50 Ry 变体 segfault（mmap errno 12）。
- Zr TZV2P 在 `BASIS_MOLOPT_UCL`，不在 `BASIS_MOLOPT`；模板同时加载。
- 生产模板：250 Ry、REL_CUTOFF 80、TZV2P、PBEsol、D3(BJ)、EPS_SCF 1e-6、smearing、40/45 Å 盒、charge/mult 显式；6 个 Slurm 模板。
- 详见 `04_MOF_MCOF/Phase16_DFT方法学与收敛性报告.md`、`04_MOF_MCOF/Phase16_DFT/`。

### P4 UPA–Zr6

- 24 个 `INITIAL_GEOMETRY_ONLY`（T1 v3）；最小重原子接触 4.925 Å；0 个 <2.5 Å 冲突；12 个代表。
- 这些是长轴刚性放置，**不是化学靶向**；代表构型最短接触多为 F。靶向放置尝试因 H 键角 82–92°、碰撞推出 4–10 Å 后实际接触距离变成 7.8–13.2 Å 而**不作为交付**，归档在 `.tmp/runs/2026-12-08/phase16/targeted_attempt_flawed/`。
- 无 E_int；`BLOCKED_BY_T1_CHEMISTRY_REVIEW` + `BLOCKED_BY_DFT_CONVERGENCE`。
- 详见 `05_载药计算/Phase16_UPA_Zr6局部QM相互作用报告.md`。

### P5 交叉参数

- 三套参数来源核对；LB 候选表；Zr–water LB 与 Phase 13 `pair_coeff 1 12 0.105970515 2.973675` 一致。
- 关键风险：GAFF vs GAFF2、CM5 vs AM1-BCC、Zr UFF/GA 拟合、N9⁺ 净 +1、H 键交叉 ε 对混合规则 2.4× 敏感。
- `NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD`。
- 详见 `05_载药计算/Phase16_UPA_MOF交叉参数验证报告.md`、`Phase16_cross_terms_risk_table.csv`。

### P6 HPC

- 本机边界：60 Ry / 32 Å 成功（1.66 GB，129.6 s）；70 Ry、50 Ry/40 Å、Phase 16 50 Ry 变体 segfault。
- 资源表：UPA 47 原子 8–16 核/32–64 GB；T1 84 原子单点 16–32 核/64–128 GB；优化 32 核/128 GB；频率 32–64 核/128–256 GB；复合物 32–64 核/128–256 GB。
- 6 个 Slurm 模板（含 `--array` 批量）；未提交。
- 详见 `00_项目管理/Phase16_HPC资源规划与作业模板.md`。

### P7 其他分支

- 未重复 MBX 编译/RASPA 官方示例/TIP4P-Ew 多种子；Phase 13/14/15 证据保留。
- Ohshima CMC-GCMC 仍缺完整输入；未加离子、未启动 PMF。
- 判定：`PASS`（审计）/ `BLOCKED_BY_MISSING_INPUT`（Ohshima）。

### P8 统一门控

- 详见 `00_项目管理/Phase16_计算推进与门控矩阵.md`。
- A=`BLOCKED`；B=`NO_GO`；C=`NO_GO`；总体 `CONDITIONAL_GO`（仅方法学推进）。

---

## 3. 关键数值

| 项 | 值 |
|---|---:|
| T1 v3 原子 | 84 |
| T1 v3 重原子位移（v1→v3） | 0.000 Å |
| T1 v3 H 最大位移（v1→v3） | 1.385 Å |
| v2→v3 H 最大位移 | 2.054 Å |
| v3 最小 H···O（6 甲基） | 4.182–4.254 Å |
| v3 严重非键冲突 | 0 |
| BTC-edge 原子/式 | 97 / C25H30O36Zr6 |
| BTC-edge 环平面偏差 | 0.0018 Å |
| BTC-edge 最短非键 C···O | 2.762 Å（ratio 0.858） |
| UPA N9⁺ mol2 电荷和 | 0.996000 |
| UPA N17⁺ mol2 电荷和 | 0.997002 |
| BCC 增量总和 | ≈0 |
| T1 50 Ry E | −918.993779782448883 Ha |
| T1 60 Ry E | −913.084526429374591 Ha |
| 50−60 Ry 差 | −5.909253353 Ha |
| UPA–Zr6 最短接触 | 4.925 Å |
| UPA–Zr6 冲突 | 0 个 <2.5 Å |
| E_int | **未计算** |

---

## 4. 交付物

| # | 文件/目录 |
|---:|---|
| 1 | `00_项目管理/Phase16_基线与差异审计.md` |
| 2 | `00_项目管理/Phase16_计算推进与门控矩阵.md` |
| 3 | `00_项目管理/Phase16_HPC资源规划与作业模板.md` |
| 4 | `03_UPA分子研究/Phase16_UPA_GAFF2参数质量复核报告.md` |
| 5 | `03_UPA分子研究/Phase16_UPA_ForceField/` |
| 6 | `04_MOF_MCOF/Phase16_T1节点结构与封端模型审计报告.md` |
| 7 | `04_MOF_MCOF/Phase16_T1_review_packet/` |
| 8 | `04_MOF_MCOF/Phase16_DFT方法学与收敛性报告.md` |
| 9 | `04_MOF_MCOF/Phase16_DFT/` |
| 10 | `05_载药计算/Phase16_UPA_Zr6局部QM相互作用报告.md` |
| 11 | `05_载药计算/Phase16_UPA_MOF交叉参数验证报告.md` |
| 12 | `99_执行报告/Phase16_Zr6节点确证与UPA宿主客体相互作用执行报告.md`（本文件） |

新增代码（`07_科研代码/scripts/`）：

- `phase16_t1_geometry_audit.py`
- `phase16_upa_parameter_audit.py`
- `phase16_t1_review_packet.py`
- `phase16_build_btc_edge.py`
- `phase16_upa_zr6_initial_geometry.py`
- `phase16_cross_terms_audit.py`
- `phase16_build_dft_templates.py`

新增测试：`07_科研代码/tests/test_phase16_evidence.py`（7 项）。

---

## 5. 质量验收

| 项 | 结果 |
|---|---|
| 全量 unittest | **116 项：115 通过、1 跳过、0 失败** |
| check_portability | **PASS 10 / WARN 0 / FAIL 1**（`vendor-hashes`，827 项 `__pycache__`；不重写旧哈希） |
| validate_workspace_navigation | **305 链接、0 issues、6 个 `.tmp` archive warnings** |
| Phase 15 SHA | **214/214** 匹配 |
| Phase 16 新增文件 SHA | **157 条；自检 157/157 匹配**（`00_项目管理/Phase16_新增文件SHA256.csv`） |
| 原始 CIF/SDF/SHA | CIF `8b3974a0…c8d933` 未改；T1 v1/v2 未覆盖；UPA 原始拓扑未覆盖 |
| CP2K 输入/输出对应 | 50/60 Ry 输入/输出在位；Phase 16 变体失败记录在 `.tmp` |
| AmberTools 参数来源 | trace 中间文件已复制到项目内；原始 prmtop/mol2/frcmod 未覆盖 |
| 相对路径 | portability `absolute-paths` PASS（157 个受维护代码/活动文档） |
| 失败计算归档 | T1 50 Ry 变体、靶向放置失败尝试在 `.tmp/runs/2026-12-08/phase16/` |
| Git 写操作 | **未执行 commit/push/reset** |

---

## 6. 测试基线变化

- Phase 14/15：109 项（108 过/1 跳）。
- Phase 16：新增 `test_phase16_evidence.py` 7 项，**116 项（115 过/1 跳）**。
- 新增测试只读 Phase 16 证据，不依赖外部工具；覆盖 T1 v3 重原子不变/甲基几何/电荷配位、UPA 电荷根因、BTC-edge 组成、审查表 PENDING、关键报告存在。

---

## 7. `.tmp` 去向

| 内容 | 去向 |
|---|---|
| Phase 16 基线日志（unittest/portability/navigation） | `.tmp/runs/2026-12-08/phase16/baseline/` |
| CP2K 水分子 XC/REL_CUTOFF/D3 诊断原始运行 | `.tmp/runs/2026-12-08/phase16/cp2k_xc_test/`、`cp2k_small_tests/` |
| T1 50 Ry 变体失败输入/输出（segfault） | `.tmp/runs/2026-12-08/phase16/cp2k_t1_tests/` |
| 靶向放置失败尝试（不作为交付） | `.tmp/runs/2026-12-08/phase16/targeted_attempt_flawed/` |
| 临时探测脚本 | `.tmp/runs/2026-12-08/phase16/` |
| 正式诊断副本 | `04_MOF_MCOF/Phase16_DFT/diagnostics/`（仅成功/负对照，含 README） |

`.tmp` 不是垃圾桶；未覆盖既有同名档案；未使用 `Remove-Item -Recurse`/`rm -rf`。

---

## 8. 与 Phase 15 的差异（执行摘要）

| 主题 | Phase 15 | Phase 16 |
|---|---|---|
| T1 甲基 H | v2 修正但算法写反 | v3 正确目标函数；v2 保留 |
| T1 状态 | PENDING | PENDING（无签字） |
| UPA 电荷 | 记录 0.996/0.997，原因未定 | 根因=sqm 3 位小数；BCC/映射正常 |
| C16/C17 | 三态均有警告（表述） | neutral/N9⁺ 有，N17⁺ 无；UNVERIFIED |
| DFT D3 | 报告写 D3(BJ) | 实际 D3(0)；模板改 D3(BJ) |
| DFT XC | 报告写 PBEsol | 实测确认 |
| P4 | 24 个初始几何 | 24+12；仍无 E_int |
| 交叉项 | 计划 | LB 风险表；NO_GO |
| HPC | 2 个 Slurm | 6 个 Slurm + 资源表 |
| 测试 | 109 | 116 |

---

## 9. 判定

| 项 | 判定 |
|---|---|
| P0 | `PASS`（portability FAIL 1 已知） |
| P1 | `STRUCTURE_CHEMISTRY_REVIEW_PENDING` |
| P2 | `PARTIAL` |
| P3 | `METHOD_DIAGNOSTIC_ONLY` + `BLOCKED_BY_MEMORY`（本机） |
| P4 | `BLOCKED_BY_T1_CHEMISTRY_REVIEW` + `BLOCKED_BY_DFT_CONVERGENCE` |
| P5 | `NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD` / `PARTIAL` |
| P6 | `CONDITIONAL_PASS` |
| P7 | `PASS`（审计）/ `BLOCKED_BY_MISSING_INPUT`（Ohshima） |
| P8 | `PASS` |
| **A 局部 QM** | **`BLOCKED`** |
| **B 交叉力场** | **`NO_GO`** |
| **C 生产 MD** | **`NO_GO`** |
| **总体** | **`CONDITIONAL_GO`（仅方法学推进）** |

**可以声称：** T1 重原子/配位/电荷/羧酸根已复核；v2 甲基 H 算法缺陷已复现；v3 已建；UPA 电荷根因已定位；C16/C17 是通用歧义；Phase 15 DFT 是 PBEsol-D3(0)；50/60 Ry 未收敛；24 个无碰撞初始几何已建；交叉项风险表已建；HPC 模板已建。  
**不可以声称：** T1 已批准/已 DFT 优化；UPA 力场已生产级验证；C16/C17 已修正；13 improper 已 QM 验证；Phase 15 用了 D3(BJ)；T1 DFT 已收敛；已获得 UPA–Zr6 E_int；UPA 已与节点结合；可以跑生产 MD/PMF/GCMC；任何湿实验结论。

---

## 10. 下一步（最小路径）

1. **T1 人工结构化学签字**（审查 `Phase16_T1_review_packet/`；明确“仅局部节点”）。
2. **UPA 参数决策**（原始 AM1-BCC + 文档化 0.996/0.997，或更高精度电荷源；C16/C17 敏感性/参考；priority impropers 的 QM/监测）。
3. **HPC DFT 收敛**（200/250/300 Ry、TZV2P、D3(BJ)、EPS_SCF 1e-6、优化+频率；先 benchmark）。
4. **P4 化学靶向构型 + E_int**（complex/host/guest；BSSE/形变能/封端敏感性）。
5. **P5 交叉项**（先解决电荷模型一致性与 N9⁺ 反离子，再谈 LB/拟合）。
6. **P6 生产 MD**（最后；不得把真空/单构型结果写成水相载药量）。

**当前最重要的科学瓶颈：T1 人工结构化学签字 + 生产级 DFT 收敛（并列）；其次是 UPA 电荷/原子类型与交叉项验证。**
