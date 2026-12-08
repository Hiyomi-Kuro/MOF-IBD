# Phase 17｜DFT 方法学与收敛性报告

**日期：** 2026-12-08  
**对象：** Phase 16 CP2K 生产模板（T1 / UPA / complex / 频率 / 优化）与 Phase 17 收敛计划  
**状态：** **`METHOD_DIAGNOSTIC_ONLY`**；本机 **`BLOCKED_BY_MISSING_SOFTWARE`**（Phase 16 的 CP2K 仅在 WSL 中，本阶段 WSL 无法启动；Windows 无 CP2K）  
**证据标签：** `MODEL_ONLY`；无湿实验

---

## 1. 一句话结论

Phase 16 的 9 个 CP2K 模板在 XC（PBEsol）、D3 请求（`DFTD3(BJ)`）、基组、CUTOFF 250 Ry、REL_CUTOFF 80 Ry、EPS_SCF 1e-6、MAX_SCF 100、smearing、Poisson 与电荷记账上**彼此一致**，但有两个不能忽略的问题：

1. **盒子不一致**：UPA guest 模板 30 Å、T1 host 模板 40 Å、complex 模板 45 Å。若直接用它们算 E_int，三个能量来自不同盒子，不满足“片段与复合物同设置”的要求。Phase 17 因此要求在 45 Å 下重建 host/guest 片段输入。
2. **smearing 未经运行验证**：`SMEAR ON` + `FERMI_DIRAC 300 K` + `ADDED_MOS 20` 对闭壳层 d0 Zr(IV) 与闭壳层 UPA 可能产生分数占据；在没有 SCF 输出的情况下不能声称合适。

本阶段**没有**运行任何 CP2K SCF、优化、频率或 BSSE；250 Ry 仍只是模板起点，不是已收敛的生产参数。Phase 15 的 50/60 Ry 诊断（差 5.909 Ha）仍为 `METHOD_DIAGNOSTIC_ONLY`。

---

## 2. 运行时阻断（实测）

| 探测 | 结果 |
|---|---|
| Windows PATH 上的 `cp2k` / `cp2k.popt` / `cp2k.psmp` | **不存在** |
| Windows PATH 上的 `xtb` / `orca` / `psi4` / `sqm` | **不存在** |
| WSL 发行版 | `Ubuntu-24.04`、`phase13-alpine`、`phase13-ubuntu` 均为 `Stopped` |
| `wsl -d Ubuntu-24.04 -- echo ok` | **失败**：`Wsl/Service/CreateInstance/CreateVm/ConfigureGpu/HCS/VM_E_INVALID_STATE`（另一次为 `WSL_E_NETNAME_DELETED`） |
| Phase 16 的 CP2K 路径 | `/opt/micromamba/envs/cp2k/bin/cp2k.popt`（仅在 WSL 内，当前不可达） |

因此**不能**重复运行已确认失败的高内存 T1 计算，也不能做 200/250/300 Ry 收敛。失败探测记录在 `.tmp/runs/2026-12-08/phase17/logs/`。

---

## 3. 模板静态审计

脚本：`07_科研代码/scripts/phase17_dft_template_audit.py`  
输出：`04_MOF_MCOF/Phase17_DFT/template_settings_phase16.csv`、`template_consistency_checks.csv`、`template_audit.json`

### 3.1 逐项设置

| 模板组 | CUTOFF / Ry | REL_CUTOFF / Ry | EPS_SCF | MAX_SCF | XC | D3 | 盒子 / Å | 电荷/多重度 |
|---|---:|---:|---|---:|---|---|---|---|
| T1 单点/优化/频率 | 250 | 80 | 1e-6 | 100 | PBEsol | DFTD3(BJ) | 40 | 0 / 1 |
| UPA neutral | 250 | 80 | 1e-6 | 100 | PBEsol | DFTD3(BJ) | 30 | 0 / 1 |
| UPA N9⁺ | 250 | 80 | 1e-6 | 100 | PBEsol | DFTD3(BJ) | 30 | +1 / 1 |
| complex neutral | 250 | 80 | 1e-6 | 100 | PBEsol | DFTD3(BJ) | 45 | 0 / 1 |
| complex N9⁺ | 250 | 80 | 1e-6 | 100 | PBEsol | DFTD3(BJ) | 45 | +1 / 1 |

所有模板：`PERIODIC NONE`、`PSOLVER ANALYTIC`、`NGRIDS 4`、`SMEAR ON` + `FERMI_DIRAC` + 300 K + `ADDED_MOS 20`；同时加载 `BASIS_MOLOPT` 与 `BASIS_MOLOPT_UCL`。

### 3.2 一致性检查

| 检查 | 结果 |
|---|---|
| 交互组内 XC 一致 | **是**（PBEsol） |
| 交互组内 D3 类型一致 | **是**（DFTD3(BJ) 请求） |
| 交互组内参考泛函一致 | **是**（PBEsol） |
| 交互组内 CUTOFF / REL_CUTOFF / SCF / smearing 一致 | **是** |
| 交互组内基组文件一致 | **是**（MOLOPT + MOLOPT_UCL） |
| 交互组内**盒子一致** | **否**：30 / 40 / 45 Å |
| 电荷记账 | **通过**：neutral complex 0 = host 0 + guest 0；N9⁺ complex +1 = host 0 + guest +1 |
| 多重度 | 三套均为 1 |

### 3.3 不能核实的内容

| 项 | 状态 |
|---|---|
| `BASIS_MOLOPT` / `BASIS_MOLOPT_UCL` 中 Zr TZV2P 是否存在 | `NOT_VERIFIABLE_WITHOUT_CP2K_DATA` |
| `GTH_POTENTIALS` 中 q12/q6/q4/q1/q5/q7 是否存在 | 同上 |
| `dftd3.dat` 中 PBEsol 的 s6/s8/a1/a2 参数 | 同上 |
| CP2K 2026.2 实际解析与 SCF 行为 | `NOT_EXECUTED` |

**不能只凭输入文本写“PBEsol-D3(BJ) 已验证”。**

---

## 4. XC 与 D3

### 4.1 XC

- Phase 16 已用显式 PBEsol 水分子逐位复现 Phase 15 的 `PBE + PARAMETRIZATION PBEsol`（−14.462920417083225 Ha）；纯 PBE 为 −14.533934617565796 Ha。
- Phase 17 模板继续用 PBEsol；未重新运行。

### 4.2 D3：历史方法与新候选必须分开

| 标签 | 方法 | 证据 |
|---|---|---|
| Phase 15 实际 | **D3(0)** 零阻尼 | `.dftd` 输出：sr6=1.345、sr8=1.0；水二聚体色散 −0.00057110535159 Ha |
| Phase 15 报告文字 | 写成 D3(BJ) | **文档错误** |
| Phase 17 模板请求 | `TYPE DFTD3(BJ)` + `REFERENCE_FUNCTIONAL PBEsol` | 仅输入文本；`dftd3.dat` 未核实 |
| 水二聚体 D3(BJ) 对照 | −0.00047285050476 Ha | Phase 16 诊断，保留 |

**结论：** 在 CP2K 运行时核实 `dftd3.dat` 的 PBEsol 条目之前，只能写“模板请求 D3(BJ)”，不能写“PBEsol-D3(BJ) 已验证”。

---

## 5. Smearing

Phase 16 模板：`&SMEAR ON`、`METHOD FERMI_DIRAC`、`ELECTRONIC_TEMPERATURE 300`、`ADDED_MOS 20`。

问题：

- T1 假设 Zr(IV) d0 闭壳层；UPA 假设闭壳层单重态。若 HOMO–LUMO gap 远大于 kT，smearing 只应产生极小占据；但若出现 0.01–0.99 的分数占据，总能量与 E_int 都会被污染。
- 不能为了“让 SCF 收敛”而默认保留 smearing。

Phase 17 决策顺序（`Phase17_DFT/smearing_decision.md`）：

1. 先 `SMEAR OFF`；记录 SCF 步数、gap、是否整数占据；
2. OFF 收敛 → 首选 OFF；
3. OFF 不收敛 → 再 ON，并报告每个自旋通道占据、电子熵项 `−TS`、是否出现分数占据；
4. host / guest / complex 必须使用完全相同的 smearing 设置；
5. 使用 smearing 时，E_int 不能用混合设置。

**本阶段没有 SCF 输出，smearing 仍 `UNVERIFIED`。**

---

## 6. Cutoff、基组、盒子与 E_int 收敛

### 6.1 不能只看总能量

本阶段目标是：

\[
E_{\mathrm{int}} = E_{\mathrm{complex}} - E_{\mathrm{host}}(R_{\mathrm{complex}}) - E_{\mathrm{guest}}(R_{\mathrm{complex}})
\]

因此必须验证 E_int 随 cutoff、基组、盒子的稳定性，而不是只看每原子总能量。Phase 15 的 50/60 Ry 差 5.909253353 Ha（约 −160.8 eV）已经证明该簇的平面波网格远未收敛；不能用它做任何结合能。

### 6.2 Phase 17 收敛计划

`Phase17_DFT/convergence_plan.csv`：

- CUTOFF：200 / 250 / 300 / 350 Ry；
- REL_CUTOFF：60 / 80 / 100 Ry；
- 盒子：35 / 40 / 45 Å（**host、guest、complex 必须同盒子**）；
- 基组：TZVP / TZV2P 敏感性；
- EPS_SCF：1e-6，必要时 1e-7；
- 同一冻结几何、同一 XC/D3/赝势。

建议判据：

- 200/250/300 Ry 的 E_int 变化 ≤0.5–1.0 kcal/mol；
- REL_CUTOFF 与盒子的 E_int 变化同量级；
- 基组变化必须报告；
- 不满足 → `NOT_CONVERGED`，不得输出正式 E_int。

### 6.3 盒子一致性修复

Phase 16 的 host/guest 模板分别用 40/30 Å，而 complex 用 45 Å。Phase 17 要求：

- 从复合物几何直接提取 host 与 guest 坐标；
- 用 **45 Å** 盒子分别计算 host、guest、complex；
- 三者的所有设置完全一致；
- 片段电荷：host 0，guest 0（Neutral）或 +1（N9⁺），complex 0 或 +1；
- 不为形式电中性随意加反离子。

片段输入生成器：`07_科研代码/scripts/phase17_build_fragment_inputs.py`。已为一个 Neutral 和一个 N9⁺ 初步姿态生成 `04_MOF_MCOF/Phase17_DFT/fragments/` 下的 complex/host/guest 三件套（45 Å 盒、同设置、电荷记账一致），但**未执行**。协议见 `Phase17_DFT/interaction_energy_protocol.md`。

---

## 7. BSSE

- CP2K 2026.2 是否可靠支持 ghost-basis counterpoise：**未验证**。
- 若支持：同一坐标、同一基组，计算复合物与带 ghost 的片段；
- 若不支持：做 TZVP/TZV2P 敏感性，明确写“未做 BSSE 修正”；
- 不把未修正结果称为 BSSE-free。

---

## 8. 判定

| 问题 | 判定 |
|---|---|
| Phase 16 模板 XC 是否是 PBEsol？ | **是**（Phase 16 已逐位复现） |
| 模板是否请求 D3(BJ)？ | **是**；但 `dftd3.dat` 未核实 |
| 交互组设置是否一致？ | **除盒子外一致**；盒子 30/40/45 Å 不一致 |
| 电荷记账是否一致？ | **是** |
| smearing 是否适合有限簇？ | **未验证** |
| 250 Ry 是否收敛？ | **否/未验证** |
| 是否完成 200/250/300 Ry、基组、盒子收敛？ | **否**（无运行时） |
| 是否完成优化/频率/BSSE？ | **否** |
| 是否可输出正式 E_int？ | **否** |
| DFT 门控 | **`METHOD_DIAGNOSTIC_ONLY` + `BLOCKED_BY_MISSING_SOFTWARE`（本机）** |

**可以声称：** “Phase 16 模板在 XC/D3/基组/SCF/smearing 上彼此一致；盒子 30/40/45 Å 不一致；D3(BJ) 仅是请求；本机无 CP2K 运行时，未做任何收敛或 E_int。”

**不可以声称：** “PBEsol-D3(BJ) 已验证”、“250 Ry 已收敛”、“smearing 已验证”、“已完成 BSSE”、“已获得 E_int”。
