# Phase 13｜Ohshima 2026 液相 CMC–GCMC 复现

**日期：** 2026-12-07
**对象：** Ohshima K, Ohsaki S, Nakamura H, Watano S. *ACS Omega* 2026, 11, 21857–21869. DOI 10.1021/acsomega.5c12120
**状态：** SI **`RECOVERED`**；RASPA2 **`BUILT`**；CMC/GCMC **`BLOCKED_BY_MISSING_MOLECULE_DEFINITIONS`**
**证据标签：** `LITERATURE_ONLY` / `MODEL_ONLY`；无湿实验

---

## 1. 一句话结论

Ohshima 2026 的 Supporting Information 已完整恢复（16 页，SHA-256 见来源账本），并纠正了 Phase 12B 对“5-FU/EtOH 是最佳复现体系”的默认假设：**5-FU/ZIF-8 在 EtOH 中的实验载量只有 54.65 mg/g，而在 MeOH 中是 330 mg/g**；IBU/MIL-101(Cr) 在正己烷中是 876.8 mg/g。RASPA2 已从源码构建，但**没有完成 CMC/GCMC 复现**：SI 不含 ZIF-8 的结构/电荷（引自 ref 74）、5-FU 的坐标与键合项、EtOH 的键合项（引自 Hille ref 72），也没有 RASPA 分子定义文件。不能用猜测补齐这些输入。

---

## 2. SI 恢复与完整性

| 项 | 值 |
|---|---|
| 文件 | `01_科研文献/Phase13_公开资料/Ohshima2026/Ohshima2026_SI_ao5c12120_si_001.pdf` |
| 来源 | PMC13084436 instance copy（pubs.acs.org 对非浏览器客户端返回 403） |
| 页数 | 16 |
| SHA-256 | 见 `00_项目管理/Phase13_公开资料获取与来源账本.csv` |
| 内容 | S1 实验（5FU/ZIF-8 EtOH、5FU/ZIF-8 MeOH、IBU/MIL-101 hexane）；S2 CMC 盒子确定；S3 逸度–浓度；S4 UiO-66 晶胞；S5 结构与力场表 S1–S7 |
| 完整性 | 目录、图 S1–S9、表 S1–S7 均在；无缺页 |

---

## 3. 原文体系配对（必须按原文，不得默认 EtOH）

| 药物 | MOF | 溶剂 | 实验载量 | SI 位置 |
|---|---|---|---:|---|
| 5-FU | ZIF-8 | **EtOH** | **54.65 mg/g** | §S1.1 |
| 5-FU | ZIF-8 | **MeOH** | **330 mg/g** | §S1.2 |
| IBU | MIL-101(Cr) | **正己烷** | **876.8 mg/g** | §S1.3 |

**对 Phase 12B 的修正：** 5-FU/EtOH/ZIF-8 是原文真实配对，不是错误选择；但它是**低载量**体系（54.65 mg/g），信噪比和相对误差更不利。若目标是“载量趋势 + 溶剂竞争”，5-FU/MeOH/ZIF-8（330 mg/g）或 IBU/hexane/MIL-101（876.8 mg/g）更有区分度。**不能**因为 EtOH 在 Phase 12B 中被选中，就继续默认它是最佳体系。

---

## 4. 方法参数（原文，非本项目运行值）

| 项 | 值 | 位置 |
|---|---|---|
| 软件 | **RASPA version 2** | §2.2.2 |
| 采样 | CBMC（CB-CMC + CB-GCMC） | §2.2.2 |
| 温度 | 298 K | §2.2.2 |
| 短程截断 | 12.0 Å | §2.2.2 |
| 长程静电 | Ewald | §2.2.2 |
| 混合规则 | Lorentz–Berthelot | §2.1 |
| 框架力场 | DREIDING（Zr、Zn、5FU 用 UFF） | §2.1 |
| 电荷 | DFT（MIL-101(Cr) 除外；ZIF-8 用 Mulliken） | §2.1 |
| DFT | CP2K/QUICKSTEP，GTH，PBE-D3，400 Ry，DZVP | §2.1 |
| CMC 盒子 | 1 个药物分子；L 由浓度按式 S1/S2 反算；溶剂数由本体密度按式 S3 | SI §S2 |
| CMC 循环 | 10⁴ 初始化；5FU 10⁵、IBU 8×10⁵ 平衡 | §2.2.2 |
| GCMC 循环 | 10⁵ 初始化；10⁶ 平衡 | §2.2.2 |
| GCMC 输入压力 | 1.013×10⁵ Pa（仅参考压力；载量由逸度决定） | §2.2.2 |
| GCMC 摩尔比 | 0.5 | §2.2.2 |
| 误差 | block averaging，95% CI | §3 / Figure 2 |
| 晶胞 | UiO-66-NH₂ 14.833 Å 2×2×2；UiO-66-H 14.834/14.748/14.765 Å 2×2×2；ZIF-8 16.99 Å 2×2×2；MIL-101 62.8399 Å 1×1×1 | SI Table S1 |

**关键：** 1 atm 只是 GCMC 的参考压力；真正决定载量的是 CMC+Widom 给出的**逸度**。不能把“1 atm”读成“1 bar 气相吸附”。

---

## 5. 复现所需的输入与本地状态

| 输入 | 本地状态 | 处理 |
|---|---|---|
| RASPA2 | **已构建**（v2.0.47，MIT，源码 SHA 见软件锁定表） | 可执行 |
| ZIF-8 结构 | SI 只给晶胞 16.99 Å；结构“fixed to the reported structure”（ref 74） | **缺失**；Phase 12B 已拒绝 COD 7111973 的部分占位 CIF |
| ZIF-8 电荷 | Mulliken（ref 74） | **缺失** |
| 5-FU LJ/电荷 | SI Table S4 给出原子类型/σ/ε/电荷 | **部分**；缺坐标、键/角/二面角 |
| 5-FU 键合项 | 未给（UFF 类型暗示可用 UFF，但需完整定义） | **缺失** |
| EtOH 参数 | SI Table S6：4 位点 LJ/电荷 | **部分**；缺键/角（Hille ref 72） |
| MeOH 参数 | SI Table S7：3 位点 | **部分**；同上 |
| hexane 参数 | SI Table S5：6 位点 | **部分**；同上 |
| UiO-66 结构/电荷 | SI 只给晶胞；CP2K 优化但坐标不在 SI | **缺失** |
| MIL-101 结构/电荷 | 未优化；引用 ref 73 | **缺失** |
| RASPA 分子定义 | 未提供 | **缺失** |
| 逸度表 | SI 只有图 S5，无数值表 | 只能读图，不能逐点复现 |

**结论：** 目前能确定的是“**方法参数**”，不是“**可执行输入**”。在没有作者结构/电荷/分子定义的情况下，任何 GCMC 载量都只能是自建模型的结果，不能称为复现。

---

## 6. RASPA2 构建与运行状态

| 项 | 值 |
|---|---|
| 版本 | RASPA 2.0.47（源码 tag `v2.0.47`） |
| 许可证 | MIT（`COPYING` 已核验） |
| 构建 | WSL1 Ubuntu 24.04，gcc 13.3，autoconf/automake/libtool，FFTW3/LAPACK/BLAS |
| 二进制 | `/opt/src/RASPA2-2.0.47/src/simulate`（libtool wrapper；实文件在 `.libs/`） |
| 版本输出 | `RASPA 2.0.41 (2021)`（内部版本字符串，源码 tag 为 2.0.47） |
| 冒烟测试 1 | BookChapter ITQ-29/methane：读 CIF 后 **segfault**（框架示例） |
| 冒烟测试 2 | Basic TIP5P 水盒（512 分子，5000 cycles）：只完成初始化（"Shift all potentials"），未在可接受时间内完成，已中止 |

**判定：** 软件“能启动、能读输入”，但**没有通过一个完整的官方示例**；因此不能声称“RASPA2 已适用于 MOF-808”。这与 Phase 12B 的 `BLOCKED` 相比前进了一步（有二进制、有源码、有版本），但仍不是“工具链验收通过”。

---

## 7. 复现判据（预先设定，未运行）

若后续取得完整输入，按以下顺序：

1. 5-FU/EtOH 或 5-FU/MeOH 的 CMC+Widom：比较 μ_ex / 逸度随浓度的趋势（图 S5）。
2. 二元 GCMC：药物载量、溶剂载量、药物/溶剂比。
3. 与实验 54.65 / 330 mg/g 比较；允许趋势与量级差异，但必须解释。
4. block averaging + 95% CI；至少 3 个独立种子。
5. 失败则记录 `FAILED_BENCHMARK`，**不得调参直到匹配**。

**本阶段没有产生任何逸度、载量或 95% CI 数值。**

---

## 8. 迁移到 MOF-808 的条件（未启动）

只有在上述基准通过后才评估。仍需解决：

- MOF-808 端基/电荷模型（V10 模型）与反离子；
- 水相模型（TIP4P-Ew 或 TIP3P）与药物–水交叉项；
- UPA 质子化态（pKa 4.7）与电荷；
- 药物 LJ/电荷（GAFF/OpenFF + RESP/AM1-BCC）与 DFT 对照；
- Ewald 中性、逸度按目标浓度重算；
- 实验载药/释放数据（本项目无）。

**本阶段不输出 UPA@MOF-808 的载药量。**

---

## 9. 判定

| 问题 | 判定 |
|---|---|
| Ohshima SI 是否完整恢复？ | **是**（16 页，SHA 记录） |
| 5-FU/EtOH 是否最佳体系？ | **不是默认最佳**；EtOH 载量 54.65 mg/g，MeOH 330 mg/g |
| RASPA2 是否可独立运行？ | **部分**（已构建、可启动；未通过完整官方示例） |
| CMC–GCMC 是否复现？ | **否**（缺结构/电荷/分子定义） |
| 能否给 UPA@MOF-808 载量？ | **不能** |
