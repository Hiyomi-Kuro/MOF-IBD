# Phase 12 工具文档索引（DFT / MD / MC / 连续介质）

**访问/核对日期：** 2026-12-07
**状态：** 仅登记；**Phase 12B 没有安装、升级或运行任何下列软件**（Zeo++ 除外，其为项目自带运行时）。
**使用前：** 每个软件都必须在安装时锁定版本号、编译选项、许可证，并把版本写入运行日志。

> 许可证文本以官方页面为准。下表“许可证”列是常见发行许可，**安装前必须复核官方 LICENSE 文件**，不能仅凭本表分发或商用。

---

## 1. DFT / 电子结构

| 软件 | 官方入口 | 许可证（待复核） | 本项目用途 | 不能解决 | 状态 |
|---|---|---|---|---|---|
| **ORCA** | https://www.orcasoftware.de/ | 学术免费许可（非开源） | 簇模型杂化 DFT、DLPNO-CCSD(T)、NBO/QTAIM、counterpoise BSSE、CPCM/SMD | 原生非周期；大簇成本高 | `MISSING` |
| **CP2K** | https://www.cp2k.org/ | GPL-2.0 | 周期 DFT（GPW）、晶胞弛豫、从头 MD、SCCS、D3/D4 | 簇 BSSE 不便；Zr 赝势/基组需匹配 | `MISSING` |
| **xTB** | https://xtb-docs.readthedocs.io/ | LGPL-3.0 | GFN2-xTB 快速预筛、大体系构象/口袋排序、ALPB | 不能给可靠配位能；Zr 误差大 | `MISSING` |
| **CREST** | https://crest-lab.github.io/crest-docs/ | LGPL-3.0 | 与 xTB 联用的构象/质子化/微态搜索 | 不解决周期框架/溶剂/自由能 | `MISSING` |
| **Multiwfn** | http://sobereva.com/multiwfn/ | 免费软件（需复核分发条款） | ESP、QTAIM、RDG/NCI、IGMH、电荷转移 | 不是计算引擎 | `MISSING` |
| **ASE** | https://ase-lib.org/ | LGPL-2.1+ | Python 工作流、结构操作、NEB、连接计算器 | 不是 DFT 代码 | `MISSING` |

**最小输入示例（ORCA）**：见 `04_MOF_MCOF/Phase12B_力场与DFT方法/input_templates/orca_cluster_T1_template.inp`。
**最小输入示例（CP2K）**：见 `.../cp2k_periodic_template.inp`。

**关键限制：** 无 BSSE/色散的簇结合能不能作为绝对吸附能；真空值不能写成水相自由能。

---

## 2. 分子动力学

| 软件 | 官方入口 | 许可证（待复核） | 本项目用途 | 不能解决 | 状态 |
|---|---|---|---|---|---|
| **GROMACS** | https://www.gromacs.org/ | LGPL-2.1 | 生物/药物力场、umbrella/FEP、PLUMED 接口 | MOF 键合/节点参数需自建 | `MISSING` |
| **LAMMPS** | https://docs.lammps.org/ | GPL-2.0 | 自定义势、MOF-FF、大规模、Pan 2025 复现 | 生物力场生态弱；验证成本高 | `MISSING` |
| **OpenMM** | https://openmm.org/ | MIT | GPU 加速、Python 自定义力、PLUMED | MOF 专用力场需自建 | `MISSING` |
| **PLUMED** | https://www.plumed.org/doc | LGPL-3.0 | umbrella/metadynamics/自由能面 | 不提供力场 | `MISSING` |

**关键限制：** 未验证的 UFF/DREIDING 混合不能做生产级 UPA@MOF-808 MD/PMF。

---

## 3. Monte Carlo

| 软件 | 官方入口 | 许可证（待复核） | 本项目用途 | 不能解决 | 状态 |
|---|---|---|---|---|---|
| **RASPA2** | https://github.com/iRASPA/RASPA2 | RASPA 许可（学术；需复核） | GCMC/CMC、CBMC、Ewald、液相吸附 | 力场/电荷质量决定结果 | `MISSING` |
| **RASPA3** | https://github.com/iRASPA/RASPA3 | 需复核官方 LICENSE | GCMC/MD/CMC、Ewald、CBMC、柔性框架 | 对 Zr 无“自带正确答案” | `MISSING` |

**关键限制：** 1 bar 单组分 GCMC 不等于液相载药量；必须含溶剂与真实逸度。

---

## 4. 连续介质 / 多尺度

| 软件 | 官方入口 | 许可证（待复核） | 本项目用途 | 不能解决 | 状态 |
|---|---|---|---|---|---|
| **FEniCSx / DOLFINx** | https://docs.fenicsproject.org/dolfinx/ | LGPL-3.0（DOLFINx） | 1D 扩散–反应–溶胀/侵蚀、微球释放 | 需要实测扩散/溶胀参数 | `MISSING` |
| **DPD/粗粒化（LAMMPS 等）** | https://docs.lammps.org/ | 随宿主 | 凝胶网络、相分离、介观形貌 | 参数标定困难；不直接给释放 | `MISSING` |

**关键限制：** 无实测参数时只能做敏感性，不得写成真实制剂预测。

---

## 5. 已可用

| 软件 | 位置 | 版本/校验 | 用途 |
|---|---|---|---|
| **Zeo++-LSMO** | `07_科研代码/environments/zeopp-lsmo-cygwin/runtime/network.exe` | commit `e4bb4db054bd3a8b11f1075e4bc48ae73bc22ba9`；binary SHA `1d07f47fe0dafbe0ed936d2b8526d4f7adcb64ccb689a7aab9d0c51d67769663` | 周期孔几何（Di/Df/Dif、ASA、AV、PSD） |
| **RDKit** | 项目 site-packages | 2026.09.1 | 分子身份/构象/描述符 |
| **Gemmi** | 项目 site-packages | 0.7.5 | CIF/周期几何 |
| **NumPy / SciPy** | 项目 site-packages | 2.5.4 / 1.18.1 | 数值计算 |

---

## 6. 参考

1. Yang et al., *Mater. Adv.* 2021, 2, 4246. DOI 10.1039/D1MA00330E（CP2K PBEsol-D3；M06-L 簇）。
2. Pan et al., *Chem. Sci.* 2025, 16, 12129. DOI 10.1039/d5sc01596k（MOF-808 柔性力场；LAMMPS/MBX）。
3. Ohshima et al., *ACS Omega* 2026. DOI 10.1021/acsomega.5c12120（CMC-GCMC；RASPA2）。
4. Conic et al., *Phys. Chem. Chem. Phys.* 2020. DOI 10.1039/D0CP04775A（全文未本地）。
5. Frank & Paesani, *J. Chem. Phys.* 2024, 160, 094703（Pan 2025 力场来源；全文未本地）。

**注意：** 版本号在安装时锁定；本表不声称任何“最新版本”。
