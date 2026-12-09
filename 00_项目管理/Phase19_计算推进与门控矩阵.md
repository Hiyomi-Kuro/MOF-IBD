# Phase 19｜计算推进与门控矩阵

**日期：** 2026-12-09
**上游：** Phase 18 `CONDITIONAL_GO`
**本阶段总体：** **`CONDITIONAL_GO`**（方法学与独立 QM 参考推进；**不是**局部 QM 放行，**不是**生产 MD 放行）
**证据标签：** `MODEL_ONLY`；**无湿实验**

---

## 1. 门控总表

| 门控 | Phase 19 前的状态 | Phase 19 状态 | 依据 |
|---|---|---|---|
| **A** T1 结构化学审核 | `BLOCKED` | **`BLOCKED`** | 十项审核仍 10/10 `PENDING`，无姓名/日期/签字；Phase 19 只重建了资料包，未代签 |
| **B** UPA 独立 QM | `PARTIAL` | **`PARTIAL`** | Neutral c1 已做 QM 几何优化（见 §3，收敛性见 UPA 报告）；N9⁺ 状态见 §3；频率 `FREQUENCY_PENDING`；构象扩展未做 |
| **C** UPA 力场 | `PARTIAL` | **`PARTIAL`** | improper QM 曲线状态见 §4；C16/C17 仍 `ATOMTYPE_UNVERIFIED`；AM1-BCC 仍 `PARTIAL` |
| **D** DFT 方法 | `PARTIAL` | **`PARTIAL`** | 含 Zr 体系 SCF 在三原子模型上找到可重复收敛设置（ALPHA 0.2，54 步）；**无 E_int、无生产 BSSE** |
| **E** CP2K 输入 | `PASS` | **`PASS`** | Phase 18 的 11/11 套静态验证保留；Phase 19 新增输入全部通过同一校验器（见 §6） |
| **F** 局部 QM（UPA–Zr₆） | `BLOCKED` | **`BLOCKED`** | T1 未签字 → 未运行任何 complex/host/guest QM；**仍无 E_int** |
| **G** 交叉力场 | `NO_GO` | **`NO_GO`** | 只有单点级 QM 参考，没有多姿态 QM 能量/力；无验证集分离 |
| **H** 生产 MD | `NO_GO` | **`NO_GO`** | 依赖 A/C/D/F 全部通过 |

**总体：`CONDITIONAL_GO`** —— 允许继续方法学与独立分子 QM；**不允许**任何生产级 UPA@MOF-808 MD/PMF/GCMC。

---

## 2. A：T1 结构化学审核

| 项 | 状态 |
|---|---|
| 审核项 | 10 项 + 1 项模型选择 |
| 已决定 | **0** |
| 审核者字段 | 全空 |
| 资料包 | `04_MOF_MCOF/Phase19_T1结构化学审核资料包/` |
| 独立重算 | 84 原子、Zr6C18H28O32、6×8 配位、8 μ3-O（4 带 H → μ3-OH）、24 端基 O、电荷 0 |
| 与 Phase 17 的差异 | Phase 17 联合模型与本阶段重算的 v3 最大位移 2.406×10⁻⁵ Å（同一结构） |

**为什么仍然 BLOCKED：** 缺少的是**人**，不是资料。Phase 19 不能、也不允许替审核者做结构化学判断。

**放行条件：** 十项全部 ACCEPT + 模型选择明确 + 审核者署名/日期 → 才能进入 P6。

---

## 3. B：UPA 独立 QM

| 项 | Neutral c1 | N9⁺ c1 |
|---|---|---|
| QM 单点（Phase 18，250/30） | −255.634644633647 Ha | −255.996107627161 Ha |
| Phase 19 几何优化设置 | 300 Ry / REL 80 / 30 Å / TZV2P / ANALYTIC / SMEAR OFF | 同左，电荷 +1 |
| 几何优化执行 | **是（见 UPA 报告 §3）** | **见 UPA 报告 §3** |
| 是否收敛到 `MAX_FORCE 4.5e-4` | 见 UPA 报告 §3 的 `geo_opt_completed` | 同左 |
| 频率 | `FREQUENCY_PENDING` | `FREQUENCY_PENDING` |
| 构象 c2–c5 | **未执行** | **未执行** |
| 代表构象 | **未确定**（只有 c1） | **未确定** |

**为什么是 PARTIAL 而不是 PASS：** 判据要求"几何优化、频率及代表构象验证"。只有 c1 一个构象、没有频率、没有跨构象比较，所以最多 PARTIAL。

**已知的方法学限制（不是失败，是边界）：**

- 盒子 30 Å 的收敛性**没有**解决（Phase 18：30→35 Å +2.68 kcal/mol、30→40 Å +1.66 kcal/mol，非单调）；
- WAVELET 泊松求解在本机比 ANALYTIC 慢 5–6 倍（170–208 s vs 33–40 s 每 SCF 步），已否决；
- 40 Å + ANALYTIC 单点需 42 min（Phase 18 实测），无法用于几何优化。

---

## 4. C：UPA 力场（improper / 原子类型 / 电荷）

| 项 | 状态 |
|---|---|
| improper QM 曲线 | 见 `03_UPA分子研究/Phase19_UPA_improper_QM扫描与GAFF2比较报告.md`（`RIGID_SCAN_NO_RELAXATION`） |
| GAFF2 对照 | 同一几何用 Amber 26 `sander` 零步单点（`nstlim=0, ntb=0`），不是自制公式 |
| 原始 frcmod | 三个态的 `*.frcmod` **字节未变**（有测试对照 Phase 15 清单） |
| C16/C17 | 仍 `ATOMTYPE_UNVERIFIED` |
| AM1-BCC | 仍 `PARTIAL`（电荷和 0.996/0.997，根因 sqm 3 位小数） |

**为什么仍是 PARTIAL：** 即便得到一条 improper 曲线，也只覆盖 13 个 improper 中的 1 个（酰胺），而且没有 relaxed scan、没有 N9⁺ 咪唑 N–H、没有跨构象验证。

---

## 5. D：DFT 方法

| 项 | 状态 |
|---|---|
| 含 Zr SCF | **三原子 ZrO₂：ALPHA 0.2 → 54 步收敛**（−78.891520 Ha）；ALPHA 0.1 → 67 步收敛（−78.891533 Ha），两者差 0.008 kcal/mol |
| 默认设置 | **100 步不收敛**，能量两态振荡 71.5 kcal/mol |
| 84/130 原子片段 | **未测试**（T1 未签字 + 内存不足） |
| PBEsol-D3(BJ) | Phase 18 已实跑确认，本阶段未改 |
| E_int 收敛 | **`NOT_EVALUATED_FOR_E_INT`** |
| 生产 BSSE | **`BSSE_NOT_DONE`** |

**判定：** D 只能给 PARTIAL —— 收敛问题在**最小模型**上解决了，但在**真正的体系**上没有验证。

---

## 6. E：CP2K 输入完整性

| 检查 | 结果 |
|---|---|
| Phase 18 的 11/11 套验证 | 保留（未改） |
| Phase 19 新增输入 | ZrO₂ 7 个变体 + UPA 方法测试 6 个 + UPA geo_opt 2 个 + 扫描输入 |
| 元素/基组/赝势 | 全部由同一 `BASIS_FAMILIES` 表生成，Zr 用 `TZV2P-MOLOPT-SR-GTH`/`GTH-PBE-q12` |
| 电荷/多重度 | Neutral 0/1、N9⁺ +1/1 |
| 坐标映射 | host/guest/complex 未变（本阶段未生成新片段） |
| 禁止项 | `&PRINT &FORCES` 已确认是非法子节（真实运行报 `unknown subsection FORCES`），生成器已移除 |

**注意：** E = `PASS` 只表示"输入能被正确构造和静态验证"，**不表示** CP2K 已经成功解析并跑完所有体系。

---

## 7. F / G / H

### F 局部 QM（UPA–Zr₆）

```
BLOCKED  ←  T1 未签字（门控 A）
         ←  84/130 原子 SCF 未验证
         ←  内存不足以安全运行 130 原子作业
```

**没有** E_int，**没有** BSSE，**没有** host/guest/complex 输出。`05_载药计算/Phase19_UPA_Zr6局部QM相互作用报告.md` **不存在**（有测试守住）。

### G 交叉力场

要推进至少需要：多个化学靶向 QM 姿态 + 可靠 QM 能量 + 可靠 QM 力/梯度 + 能量与力的独立验证 + UPA/MOF 电荷模型一致性审计 + 参数拟合与独立测试集分离。

目前：**0 个 QM 姿态能量**（只有分子内 improper 曲线），因此 `NO_GO`。

### H 生产 MD

需要周期 MOF、水、离子、反离子、参数化、重复模拟全部验证。全部缺失 → `NO_GO`。

---

## 8. 本阶段实际"推进了什么"

| 推进 | 证据 |
|---|---|
| 修复了 CP2K 解析器（状态分类 + BSSE） | `04_MOF_MCOF/Phase19_CP2K结果解析与BSSE审计.md`，22 项测试 |
| 第一次证明含 Zr 体系可以收敛（并有可重复参数） | `04_MOF_MCOF/Phase19_Zr体系SCF收敛策略报告.md` |
| 第一次在 300 Ry 下对 UPA 做几何优化 | `03_UPA分子研究/Phase19_UPA_QM/geo_opt/` |
| 第一次建立 QM/MM 同几何 improper 比较管线 | `07_科研代码/scripts/phase19_improper_scan.py` |
| 把 T1 审核包做成可独立复核的形式 | `04_MOF_MCOF/Phase19_T1结构化学审核资料包/` |
| 记录并否决了 WAVELET 方案、记录了串行化策略 | `00_项目管理/Phase19_QM运行时与资源报告.md` |

## 9. 本阶段"没有推进什么"（防止误读）

| 没有 | 原因 |
|---|---|
| 没有任何 UPA–Zr₆ 相互作用能 | T1 未签字 |
| 没有生产体系 BSSE | 无获批体系 |
| 没有频率验证 | 资源（一次 Hessian = 138 次位移） |
| 没有 N9⁺ 之外的构象 | 资源 |
| 没有跨质子化态的能量比较 | **科学上不允许**（不同电子数/质子数） |
| 没有 pKa、没有生理 pH 结论 | 需要热力学循环 + 溶剂化 |
| 没有湿实验 | 本阶段不涉及 |

---

## 10. 允许与禁止（本阶段结束后）

**允许：**

- 继续 UPA 的几何优化/频率/构象扩展；
- 把 Zr SCF 的 ALPHA 0.2 设置带到 84/130 原子做**收敛测试**（不是生产）；
- 在获得 T1 真实签字后，按 P6 的三件套流程执行单点 E_int。

**禁止：**

- 生产级 UPA@MOF-808 MD / PMF / GCMC；
- 把真空 E_int 写成水相吸附自由能；
- 把 MM 对和写成结合能；
- 把 UPA 单点写成几何优化；
- 把静态输入验证写成"CP2K 已解析"；
- 把文献/模型值写成本项目实测；
- 伪造 T1 签字；
- 用本阶段任何数字支持载药/释放/稳定性/细胞/动物结论。
