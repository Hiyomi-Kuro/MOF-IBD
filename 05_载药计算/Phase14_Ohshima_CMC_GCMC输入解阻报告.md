# Phase 14｜Ohshima 2026 CMC-GCMC 输入解阻报告

**日期：** 2026-12-08  
**对象：** Ohshima et al. *ACS Omega* 2026, 11, 21857–21869（DOI 10.1021/acsomega.5c12120）CMC–GCMC；RASPA2  
**状态：** RASPA2 官方示例 **`PASS`（2/2）**；CMC-GCMC 输入 **`BLOCKED_BY_MISSING_INPUT`**  
**证据标签：** `LITERATURE_ONLY` / `MODEL_ONLY`；无湿实验

---

## 1. 一句话结论

Phase 13 的“RASPA2 框架示例 segfault / 水盒示例未完成”在 Phase 14 被定位并解决：**不是 RASPA2 的代码缺陷，而是 WSL1 在 `/mnt/d`（DrvFs）上创建/打开运行目录失败，`PrintRestartFile` 对空 `FILE*` 调用 `fwrite` 导致段错误**。把同一示例复制到 WSL 原生目录（`/opt/raspa_runs`）后：

- **Basic/1_MC_Methane_in_Box**：退出码 **0**，104 s，10000 循环，100 个甲烷，0 warnings；
- **Basic/7_Adsorption_of_Methane_in_MFI**：退出码 **0**，1255 s，25000 循环，0 warnings；1 bar、300 K 下甲烷在 MFI 的过量载量 **0.5013 ± 0.0101 mol/kg（8.04 ± 0.16 mg/g）**。

因此 RASPA2 现在**通过两个完整官方示例**，不再只是“能启动”。

但 Ohshima 的 CMC–GCMC **仍不能复现**：SI 只给了 LJ 参数和电荷，缺 ZIF-8 结构/Mulliken 电荷、5-FU 坐标与键合项、EtOH/MeOH 键合项、RASPA 分子定义和数值逸度表。本阶段**没有**用猜测补齐，也**没有**运行任何 CMC/GCMC 生产。

---

## 2. RASPA2 工具链验收

| 项 | 值 |
|---|---|
| 版本 | RASPA2 **2.0.47** 源码 tag；二进制内部字符串 2.0.41 |
| 二进制 | `/opt/src/RASPA2-2.0.47/src/.libs/simulate` |
| SHA-256 | `c3406da2ab2a3d3d476311b2a10d88e2da23de5413fc32de11d22fa5547a744e` |
| 编译器 | gcc 13.3.0 |
| 依赖 | FFTW3、LAPACK、BLAS（已存在） |
| 许可证 | MIT |

### 2.1 段错误根因

`gdb` 回溯（在 `/mnt/d` 运行）：

```
Thread 1 "simulate" received signal SIGSEGV
#0 __GI__IO_fwrite (buf=..., size=1, count=11, fp=0x0)
#1 PrintRestartFile () from libraspa2.so.0
#2 MonteCarloSimulation ()
```

`fp=0x0` 说明 `fopen` 失败后未检查。WSL1 的 `/mnt/d` 对 RASPA 的目录/文件创建行为不兼容；同一示例在 `/opt/raspa_runs` 正常。**修复方式：在原生 Linux 目录运行，再把 `Output/` 复制回项目；不修改 RASPA 源码。**

### 2.2 官方示例结果

| 示例 | 退出码 | 墙钟 | 循环 | 结果 |
|---|---:|---:|---:|---|
| Basic/1 methane box | **0** | 104 s | 10,000 | 100 CH4；PE = −18,467.9 K；密度 98.66 kg/m³；0 warnings |
| Basic/7 methane/MFI | **0** | 1,255 s | 25,000 | 1 bar, 300 K：**0.5013 ± 0.0101 mol/kg**（8.04 ± 0.16 mg/g）；0 warnings |

输出保存在 `05_载药计算/Phase14_Ohshima_CMC_GCMC/run00_raspa_official_tests/ex1_completed/` 与 `ex7_completed/`（含 `Output/`、`run.log`、`run_status.txt`、`simulation.input`）。

**限制：** 框架示例需要 `structures/cif`；本机通过符号链接把源码的 `structures/zeolites/cif` 指到 `share/raspa/structures/cif`。这是**环境布置**，不是科学参数修改，已在报告中记录。

---

## 3. SI 参数转录与核验

脚本：`07_科研代码/scripts/phase14_ohshima_parameter_audit.py`  
输出：`05_载药计算/Phase14_Ohshima_CMC_GCMC/ohshima_SI_parameter_transcription.csv`、`ohshima_input_gap_audit.json`

- 逐项转录 **25 行**（5-FU 12、EtOH 4、MeOH 3、hexane 6）；
- 每个 σ、ε/k、电荷数值都在 SI PDF 文本中**逐一检索到**（`numbers_not_found_in_pdf_text = []`）；
- 电荷和：5-FU ≈ 0.000，EtOH 0.000，MeOH **+0.0018**（SI 四舍五入），hexane 0.000。

| 分子 | 表 | 页 | 位点数 | σ / Å | ε/k / K | 电荷 / e |
|---|---|---|---:|---|---|---|
| 5-FU | S4 | S14 | 12 | 2.571–3.431 | 22.14–52.84 | 逐原子，和 ≈0 |
| EtOH | S6 | S15 | 4 | 0–3.607 | 0–120.15 | 0 / +0.2556 / −0.69711 / +0.44151 |
| MeOH | S7 | S15 | 3 | 0–3.650 | 0–110.45 | +0.1564 / −0.6544 / +0.4998 |
| hexane | S5 | S14 | 6 | 3.76–3.96 | 56–108 | 全 0 |

---

## 4. 仍缺失的输入

| 输入 | 状态 | 说明 |
|---|---|---|
| ZIF-8 结构 | **缺失** | SI 只给 16.99 Å 晶胞，结构“fixed to the reported structure”（ref 74）；SI 参考文献只有 1–6，无法定位 ref 74；COD 7111973 部分占位结构**仍被拒绝** |
| ZIF-8 Mulliken 电荷 | **缺失** | 未给 |
| 5-FU 坐标 | **缺失** | 未给 |
| 5-FU 键/角/二面角 | **缺失** | 只给 UFF 原子类型/LJ/电荷 |
| EtOH 键合项 | **缺失** | 引 ref 5（Guevara-Carrion 2021），SI 未列 |
| MeOH 键合项 | **缺失** | 引 ref 6，SI 未列 |
| RASPA 分子定义 `.def` | **缺失** | 未提供 |
| 逸度–浓度数值表 | **缺失** | 只有 Figure S5，无数值表 |
| 5-FU 原子映射到 UFF 类型 | **部分** | 表 S4 有原子类型，但无坐标/连接顺序 |

**结论：** 可以复现的是“参数值”，不是“可执行体系”。在没有作者结构/电荷/键合项/分子定义的情况下，任何 CMC-GCMC 载量都只能是**自建模型**，不能称为 Ohshima 复现。

---

## 5. 未执行的 CMC–GCMC 步骤

按任务要求，以下步骤**全部未启动**，因为前置输入不完整且 RASPA2 基准虽通过但不能替代缺失的分子定义：

1. CMC 盒子建立 — 未执行
2. CMC 平衡 — 未执行
3. Widom 插入 — 未执行
4. 过量化学势 — 未执行
5. 逸度计算 — 未执行（无数值表）
6. GCMC — 未执行
7. 载量统计 — 未执行
8. Block averaging — 未执行
9. 95% CI — 未执行
10. 三个独立随机种子 — 未执行

**没有产生任何 5-FU/ZIF-8、IBU/MIL-101 或 UPA 的载量数值。**

---

## 6. 判定

| 问题 | 判定 |
|---|---|
| RASPA2 是否通过完整官方示例？ | **是（2/2）** |
| 段错误是否定位并解决？ | **是**（WSL1 DrvFs + NULL fopen） |
| SI LJ/电荷是否可恢复？ | **是**（25 行逐值核验） |
| ZIF-8 结构/电荷是否解决？ | **否**（`BLOCKED_BY_MISSING_INPUT`） |
| 5-FU/EtOH/MeOH 完整分子定义是否解决？ | **否** |
| CMC-GCMC 是否复现？ | **否** |
| 能否给 5-FU/ZIF-8 载量？ | **不能** |

**总体：`PARTIAL`（工具链验收通过；方法学复现仍 `BLOCKED_BY_MISSING_INPUT`）。**
