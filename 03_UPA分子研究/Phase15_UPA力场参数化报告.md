# Phase 15｜UPA 力场参数化报告（GAFF2 + AM1-BCC）

**日期：** 2026-12-08  
**对象：** UPA 中性、N9⁺、N17⁺ 三种建模微观态  
**主路线：** **GAFF2 + AM1-BCC**（AmberTools 26.0）  
**状态：** 三条拓扑全部生成并可运行；**总体 `PARTIAL`**（原始 AM1-BCC 电荷和偏差约 1×10⁻³–4×10⁻³ e，需记录/归一化；parmchk2 自动补充 13 个 improper）  
**证据标签：** `MODEL_ONLY`；全部为计算模型，无本项目实测；全项目 `NO_WET_LAB`

---

## 1. 一句话结论

本阶段在**独立、可复现的 AmberTools 26.0 环境**中，对 UPA 中性、N9⁺、N17⁺ 分别完成了：

1. 输入结构规范化与原子映射；
2. **GAFF2** 原子类型分配；
3. **AM1-BCC** 部分电荷（antechamber `-c bcc`，sqm/AM1）；
4. `parmchk2 -s gaff2` 缺失参数检查；
5. `tleap` 生成 **prmtop/inpcrd**；
6. `sander` 气相 2000 步最小化与几何/能量检查。

三条拓扑均 **tleap 0 errors**、**无未定义原子类型**、**能量无 NaN/Inf**、最小化后键长 1.006–1.573 Å、键角 100.0–135.2°，没有病态几何。

但必须明确两点：

- **原始 AM1-BCC 电荷和不是精确整数**：中性 1×10⁻⁶ e；N9⁺ **0.996000**（偏差 −4×10⁻³ e）；N17⁺ **0.997002**（偏差 −3×10⁻³ e）。这**不满足任务表中“原则上 ≤1×10⁻⁴ e”**的严格阈值；本报告保留原始值，并另建**电荷归一化拓扑**（均匀加残差，使总和精确等于净电荷）用于能量/几何验证。归一化是后处理，不是 AM1-BCC 本身。
- **parmchk2 为每个微观态补充了 13 个 improper**，其中多数是 GAFF2 的通用芳香 improper 回退（`X-X-cc-X`，penalty score 9.0），不是分子特异性参数；拓扑完整不等于这些通用项已被独立验证。

**结论：** GAFF2/AM1-BCC 能完整描述 UPA 的连接、原子类型和键合项，三条拓扑可生成、可最小化；但阳离子电荷和与通用 improper 仍是 `PARTIAL` 的依据。**UPA–MOF 交叉项仍未生成，也不得由本报告直接生成。**

---

## 2. 软件环境与许可证

| 项 | 值 |
|---|---|
| 环境 | `/opt/phase15_ambertools`（WSL1 Ubuntu 24.04，独立 conda 前缀） |
| AmberTools | **26.0**，conda-forge `ambertools-26.0-cuda_None_nompi_py314h757aa3a_101` |
| Python（环境内） | 3.14.10 |
| 关键可执行文件 | `antechamber`、`sqm`、`parmchk2`、`tleap`、`sander`（SHA 见 `Phase15_软件环境基线.csv`） |
| 许可证 | AmberTools 学术/非商业许可；本阶段未使用商业 Amber |
| 是否修改项目 Python 3.12.10 快照 | **否**；AmberTools 使用独立前缀，不写入 `07_科研代码/environments/python-3.12.10-site-packages` |
| 是否修改系统 PATH | **否**；仅在每次运行的子进程内设置 `AMBERHOME/PATH` |
| 是否申请付费资源/上传资料 | **否** |

**路线选择：** 优先 GAFF2 + AM1-BCC，因为 Phase 13 已核验 MOF-808 框架配体使用 GAFF 参数体系；但 **GAFF 与 GAFF2 不是同一套参数**，不能因为同属 Amber 家族就假设所有交叉项自动兼容。OpenFF Sage 未安装，也未与 GAFF2 混用。

---

## 3. 输入与原子映射

| 项 | 中性 | N9⁺ | N17⁺ |
|---|---|---|---|
| 输入构象 | `UPA_neutral_lowest_MMFF94s.sdf` | `UPA_N9_plus_lowest_MMFF94s.sdf` | `UPA_N17_plus_lowest_MMFF94s.sdf` |
| 输入 SHA-256 | `37acf3b5…a0a78` | `47eb6872…2f4b9` | `8a50e833…58981` |
| 来源 | Phase 15 P1 最低 MMFF94s 构象（与 FF 输入逐字节一致） | 同左 | 同左 |
| 分子式 | C17H19F3N6O | C17H20F3N6O⁺ | C17H20F3N6O⁺ |
| 原子数 | 46 | 47 | 47 |
| 净电荷 | 0 | +1 | +1 |
| 多重度 | 1 | 1 | 1 |

原子映射、形式电荷、邻居、环成员见 `03_UPA分子研究/Phase14_UPA_ForceField/atom_mapping.csv` 与 P1 报告 §2。

---

## 4. 参数化流程（实际命令）

每个微观态在独立目录执行：

```bash
export AMBERHOME=/opt/phase15_ambertools
export PATH="$AMBERHOME/bin:$PATH"

antechamber -i lowest.sdf -fi sdf -o UPA_<state>_gaff2.mol2 -fo mol2 \
  -c bcc -nc <0|1> -m 1 -at gaff2 -s 2 -pf n

parmchk2 -i UPA_<state>_gaff2.mol2 -f mol2 \
  -o UPA_<state>_gaff2.frcmod -s gaff2

tleap -f tleap.in    # source leaprc.gaff2; loadamberparams; loadmol2; check; saveamberparm

sander -O -i min.in -p UPA_<state>_charge_normalized.prmtop \
  -c UPA_<state>_charge_normalized.inpcrd -o sander_min.out -r sander_min.rst
```

运行脚本：`07_科研代码/scripts/phase15_upa_gaff2_parameterization.sh`（已归档）与 `.tmp/runs/2026-12-08/phase15/run_antechamber.sh`（原始运行记录）。

---

## 5. 逐状态验收

### 5.1 中性 UPA

| 检查项 | 结果 | 判定 |
|---|---|---|
| 总形式电荷 | 0 | PASS |
| 原始 AM1-BCC 电荷和 | **+0.000001 e** | PASS（≤1e-4） |
| 原子类型 | 16 种：`c, c3, c5, cc, cd, f, h1, h4, ha, hc, hn, n, na, nd, ns, o` | PASS，无未定义 |
| 键参数 | gaff2 基础库覆盖；frcmod 无 BOND 补充 | PASS |
| 角参数 | gaff2 基础库覆盖；frcmod 无 ANGLE 补充 | PASS |
| 二面角 | gaff2 基础库覆盖；frcmod 无 DIHEDRAL 补充 | PASS |
| improper | frcmod **13** 项（见 §5.4） | **PARTIAL**（通用回退） |
| LJ | gaff2 基础库覆盖 | PASS |
| 拓扑生成 | tleap：**Errors = 0, Warnings = 0, Notes = 0**；46 atoms / 49 bonds / 89 angles / 158 dihedrals / 13 impropers | PASS |
| 能量 | sander 2000 步：E = **+7.7280 kcal/mol**，RMS = 2.61×10⁻²，无 NaN | PASS |
| 几何 | 键长 1.0065–1.5701 Å；键角 100.37–131.98°；无 <95°/>150° 异常角 | PASS |

### 5.2 N9⁺ UPA

| 检查项 | 结果 | 判定 |
|---|---|---|
| 总形式电荷 | +1 | PASS |
| 原始 AM1-BCC 电荷和 | **+0.996000 e**（偏差 **−0.004**） | **FAIL_STRICT_1E-4** |
| 归一化后电荷和 | **1.00000000 e**（均匀残差 +8.511×10⁻⁵ e/atom） | PASS（但非原始 AM1-BCC） |
| 原子类型 | 16 种，同中性集合；无未定义 | PASS |
| 键/角/二面角 | gaff2 基础库覆盖；frcmod 无相应补充 | PASS |
| improper | frcmod **13** 项 | **PARTIAL** |
| LJ | gaff2 基础库覆盖 | PASS |
| 拓扑生成 | tleap：**Errors = 0, Warnings = 2, Notes = 1**；警告为“unperturbed charge 0.996 not zero”；47 atoms / 50 bonds / 91 angles / 163 dihedrals / 14 impropers | PASS（带电荷警告） |
| 能量 | sander 2000 步：E = **+76.935 kcal/mol**，RMS = 4.78×10⁻²，无 NaN | PASS（气相阳离子，绝对值无物理意义） |
| 几何 | 键长 1.0082–1.5691 Å；键角 102.00–135.18°；无 <95°/>150° | PASS |

### 5.3 N17⁺ UPA

| 检查项 | 结果 | 判定 |
|---|---|---|
| 总形式电荷 | +1 | PASS |
| 原始 AM1-BCC 电荷和 | **+0.997002 e**（偏差 **−0.002998**） | **FAIL_STRICT_1E-4** |
| 归一化后电荷和 | **1.00000000 e**（+6.379×10⁻⁵ e/atom） | PASS（非原始 AM1-BCC） |
| 原子类型 | 16 种，同中性集合；无未定义 | PASS |
| 键/角/二面角 | gaff2 基础库覆盖；frcmod 无相应补充 | PASS |
| improper | frcmod **13** 项 | **PARTIAL** |
| LJ | gaff2 基础库覆盖 | PASS |
| 拓扑生成 | tleap：**Errors = 0, Warnings = 2, Notes = 1**；警告为“unperturbed charge 0.997 not zero”；47 atoms / 50 bonds / 91 angles / 163 dihedrals / 14 impropers | PASS（带电荷警告） |
| 能量 | sander 2000 步：E = **+51.211 kcal/mol**，RMS = 4.62×10⁻²，无 NaN | PASS（气相阳离子） |
| 几何 | 键长 1.0078–1.5731 Å；键角 99.96–134.16°；无 <95°/>150° | PASS |

### 5.4 parmchk2 自动补充的 improper

每个状态 frcmod 的 `IMPROPER` 段有 **13 项**，没有 `BONDS/ANGLES/DIHEDRALS` 补充。逐项内容见各状态的 `UPA_<state>_gaff2.frcmod`。典型项：

| 项 | 参数 | 来源/置信度 |
|---|---|---|
| `c -c5-n -c5` | 1.1 / 180.0 / 2.0 | `Using the default value`；**通用回退**，未独立验证 |
| `n -ns-c -o` | 10.5 / 180.0 / 2.0 | `Using general improper torsional angle X-X-c-o`，penalty score 6.0；**通用回退** |
| `c -c3-ns-hn` | 1.1 / 180.0 / 2.0 | `Same as c-c3-n-hn`，penalty 0.0；**有同类参数匹配** |
| `c5-cd-cc-na` | 10.5 / 180.0 / 2.0 | `X-X-cc-X`，penalty 9.0；**通用芳香回退** |
| `cc-h4-cd-nd` / `cc-na-cc-nd` / `cc-h4-cc-nd` / `cc-na-cd-nd` / `cd-h4-cc-na` / `cc-cc-cd-ha` / `cd-cd-cc-na` | 10.5 / 180.0 / 2.0 | `X-X-cc-X` / `X-X-cd-X`，penalty 9.0；**通用芳香回退** |
| `cc-cd-na-hn` | 1.1 / 180.0 / 2.0 | `X-X-na-hn`，penalty 6.0；**通用回退** |
| `cc-cc-na-cc` | 1.1 / 180.0 / 2.0 | `Using the default value`；**通用回退** |

**判定：** 拓扑“完整”（tleap 可生成、无缺失项报错），但 **13 个 improper 中多数是通用回退，不是分子特异参数**。不得把它们写成“已验证的 UPA improper”。若要生产级使用，应：(a) 用更高水平 QM 或参考分子拟合；(b) 做扭转扫描验证；(c) 在 MD 中监测芳香平面性。

### 5.5 电荷归一化的透明记录

| 状态 | 原始和 | 残差 | 每原子修正 | 归一化和 | 文件 |
|---|---:|---:|---:|---:|---|
| 中性 | +0.000001 | −0.000001 | −2.08×10⁻⁸ | 0.00000000 | `UPA_neutral_charge_normalized.prmtop` |
| N9⁺ | +0.996000 | +0.004000 | +8.511×10⁻⁵ | 1.00000000 | `UPA_N9_plus_charge_normalized.prmtop` |
| N17⁺ | +0.997002 | +0.002998 | +6.379×10⁻⁵ | 1.00000000 | `UPA_N17_plus_charge_normalized.prmtop` |

- 原始 `UPA_<state>.prmtop` 与 `UPA_<state>_gaff2.mol2` 保留，未覆盖；
- 归一化拓扑仅用于 sander 能量/几何验证；
- **不要把归一化后的拓扑称为“原始 AM1-BCC”**；报告和下游必须同时引用两者。

---

## 6. 独立小分子路线验证

为确认“同一 GAFF2 + AM1-BCC 路线”不是只对 UPA 偶然成功，本阶段对 5 个代表分子执行了完全相同的 antechamber/parmchk2/tleap/sander 流程（`small_molecule_validation/`）：

| 分子 | SMILES | 分子式 | 净电荷 | 原子 | 原始电荷和 | 偏差 | GAFF2 类型 | tleap | sander 最终 E / kcal·mol⁻¹ |
|---|---|---|---:|---:|---:|---:|---|---:|---:|
| 吡啶 | `c1ccncc1` | C5H5N | 0 | 11 | +0.001000 | +0.001 | `ca, h4, ha, nb` | 0 errors | −12.845 |
| 乙酰胺 | `CC(=O)N` | C2H5NO | 0 | 9 | +0.000999 | +0.000999 | `c, c3, hc, hn, nt, o` | 0 errors | −32.411 |
| 1,1,1-三氟乙烷 | `CC(F)(F)F` | C2H3F3 | 0 | 8 | +0.001000 | +0.001 | `c3, f, hc` | 0 errors | −16.365 |
| 吡咯烷 | `C1CCNC1` | C4H9N | 0 | 14 | −0.000000 | 0 | `c5, h1, hc, hn, n7` | 0 errors | +7.941 |
| **咪唑鎓** | `c1c[nH+]c[nH]1` | C3H5N2⁺ | +1 | 10 | **+1.001000** | **+0.001** | `cc, cd, h4, h5, hn, na` | 0 errors | +58.703 |

**解读：**
- 五个代表分子全部完成参数化、拓扑生成和最小化；**无未定义类型**。
- 即使简单的咪唑鎓阳离子，原始 AM1-BCC 电荷和也有 **+0.001 e** 偏差；因此 **≤1×10⁻⁴ e 的严格阈值在这条 antechamber/AM1-BCC 路线上本身就不能普遍满足**。
- UPA 阳离子的 0.003–0.004 e 偏差比小分子大 3–4 倍，但仍属同一数量级；不能据此说 UPA 参数“失败”，也不能说“精确通过”。
- 吡啶的 `nb`（芳香 N 无 H）和咪唑鎓的 `na/cd/cc` 与 UPA 的芳香 N 类型一致，说明类型分配路线可比。

**限制：** 这只是路线级验证，不是 UPA 的 QM 验证；没有做二面角 QM 扫描，也没有与实验比较。

---

## 7. 参数完整性 JSON 与文件

目录：`03_UPA分子研究/Phase15_UPA_ForceField/{neutral,N9_plus,N17_plus}/`

| 文件 | 内容 |
|---|---|
| `UPA_<state>_gaff2.mol2` | GAFF2 原子类型 + AM1-BCC 电荷 |
| `UPA_<state>_gaff2.frcmod` | parmchk2 补充参数（13 impropers） |
| `UPA_<state>.prmtop` / `.inpcrd` | 原始拓扑/坐标 |
| `UPA_<state>_charge_normalized.prmtop` / `.inpcrd` | 电荷归一化拓扑（用于验证） |
| `UPA_<state>.pdb` | tleap 输出结构 |
| `parameter_check.json` | 电荷和、原子类型、拓扑计数、frcmod 段 |
| `charge_normalization.json` | 原始和、残差、每原子修正、归一化和 |
| `antechamber.log` / `sqm.in` / `sqm.out` / `parmchk2.log` / `tleap.log` / `ATOMTYPE.INF` | 原始运行记录 |
| `sander_sp.out` | 一步能量检查 |
| `sander_min.out` / `sander_min.rst` | 2000 步最小化与末帧 |
| `UPA_<state>_input_lowest_MMFF94s.sdf` | 参数化输入（与 P1 最低构象逐字节一致） |

小分子验证：`03_UPA分子研究/Phase15_UPA_ForceField/small_molecule_validation/`（每个分子含 input.sdf、mol2、frcmod、prmtop、inpcrd、日志、summary.json、sander_min.out）。

---

## 8. 没有做的事（边界）

- **没有**做 UPA–MOF-808 交叉项；
- **没有**用 Lorentz–Berthelot 或任何混合规则生成生产级 UPA–MOF LJ；
- **没有**做 UPA 的 QM 二面角扫描 / RESP / 更高水平电荷；
- **没有**做水相 MD、自由能、PMF 或 GCMC；
- **没有**把 Gasteiger、MMFF94 或 UFF 电荷冒充 AM1-BCC；
- **没有**把 parmchk2 的通用 improper 写成“已验证”；
- **没有**把气相 sander 能量解释为结合能或吸附自由能。

---

## 9. 判定

| 问题 | 判定 |
|---|---|
| 三微观态是否都生成 GAFF2 拓扑？ | **是**（46/47/47 原子；tleap 0 errors） |
| 原子类型是否完整？ | **是**（16 种/态，无未定义） |
| 键/角/二面角/LJ 是否完整？ | **是**（gaff2 基础库覆盖；frcmod 无相应补充） |
| improper 是否完整？ | **拓扑完整，但 13 项/态为通用回退** → **PARTIAL** |
| 原始 AM1-BCC 电荷和是否 ≤1e-4？ | 中性 **是**；N9⁺ **0.996**、N17⁺ **0.997002** → **否** |
| 归一化后是否精确？ | **是**（1.00000000） |
| 能量是否无 NaN/Inf？ | **是** |
| 几何是否无病态键长/键角？ | **是**（1.006–1.573 Å；100.0–135.2°） |
| 是否有独立小分子路线验证？ | **是**（5 个分子，含咪唑鎓） |
| 是否可称“生产级 UPA 力场已完全验证”？ | **否**（电荷和/通用 improper/QM 参考仍缺） |

**总体：`PARTIAL`。**  
**可以声称：** “UPA 三微观态已获得可生成、可运行的 GAFF2/AM1-BCC 拓扑，键合项完整，几何/能量无病态，并有 5 个代表分子的同路线验证。”  
**不可以声称：** “UPA 力场已生产级验证”或“UPA–MOF 交叉项已完成”。
