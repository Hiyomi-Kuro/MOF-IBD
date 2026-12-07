# Phase 13｜MOF-808 MD 模型输入与结构审计

**日期：** 2026-12-07
**范围：** Pan 2025 TIP4P-Ew 分支的 1×1×1 MOF-808 模型（空框架 + 1040 水）
**状态：** 输入 `VALIDATED_WITH_KNOWN_SOURCE_DEFECT`；MD `RUN`
**证据标签：** `MODEL_ONLY`；`NO_WET_LAB`

---

## 1. 结构来源与字节

| 文件 | 来源 | SHA-256 | 用途 |
|---|---|---|---|
| `mof808_1040wat.data` | 作者仓库 commit `43f9413…`，`updated_parameters_2025/structure/` | `bbb18072…0a8802` | 4368 原子：1248 MOF + 3×1040 水 |
| `mof808_empty.data` | 同上 | `26dbe3ae…1973a3` | 1248 原子空框架（**有缺陷，仅存档**） |
| `coefficients` | 同上，`force_field/` | `e0a27918…96c54d` | 11 键 / 27 角 / 29 二面角 / 3 improper |
| `PAIR_COEFFICIENTS_EMPTY_MOF` | 同上 | `f37a845f…`（Git blob） | 11 类 MOF LJ |
| `PAIR_COEFFICIENTS` | 同上 | `689aea68…`（Git blob） | 含 MB-pol 混合项，**未用于 TIP4P-Ew** |

**Git blob SHA 与本地 SHA-256 的逐文件对照见** `00_项目管理/Phase13_公开资料获取与来源账本.csv`（18 个仓库文件）。

---

## 2. 结构完整性检查

| 检查 | 期望 | 实际 | 判定 |
|---|---:|---:|---|
| 水合原子数 | 1248 + 3×1040 = 4368 | 4368 | PASS |
| 水 O 数 | 1040 | 1040 | PASS |
| 水 H 数 | 2080 | 2080 | PASS |
| 水合总电荷 | 0 | 0.000000 | PASS |
| 框架电荷 vs SI（11 类） | 0 | 0（最大差 0.0） | PASS |
| 水 O–H 键长 | 0.9572 Å | 0.95721 Å | PASS |
| MOF LJ like-pair | 11 | 11 | PASS |
| 空框架文件总电荷 | 0 | **+0.991936** | **KNOWN_SOURCE_DEFECT** |

### 2.1 空框架文件的两个缺陷

1. **电荷不中性：** c2 = 0.272509（SI 0.262510）、h = 0.247968（SI 0.247635），总电荷 +0.991936 e。PPPM 会报 “System is not charge neutral”。
2. **无 image flags：** Atoms 段只有 7 列（id mol type q x y z），没有 ix iy iz；LAMMPS 的 `domain` 会报 “Inconsistent image flags”。水合文件有 10 列，没有这个问题。

**处理：** 不修改作者原始文件。从水合文件用 LAMMPS `delete_atoms group water` 派生空框架：

```
read_data mof808_1040wat.data
group water type 12 13
delete_atoms group water
write_data mof808_empty_derived.data nocoeff
```

派生文件 `mof808_empty_derived.data`（1248 原子，总电荷 0，SHA `38b5b48a…4cfc1ad`）保留 SI 电荷与 image flags；原始 `mof808_empty.data` 按字节保留。

### 2.2 水的 image flags

作者水合文件的坐标是 wrapped，但 image flags 全为 0；1040 个水分子中有 102 个 O–H 对在 LAMMPS 的 image 解释下相距 >1.2 Å（最大 36.1 Å）。这会让 SHAKE 在跨边界分子上施加巨大约束力，导致温漂与虚假膨胀。

**处理：** `phase13_fix_small_molecule_images.py` 仅对 ≤4 原子的连通分量（水）按键图重建连续坐标并写入正确 image flags；框架不动。修复后 2080 条 O–H 全部为 0.9572 Å（最大 0.9572）。输出 `mof808_1040wat_fixed.data`（SHA `5b4657a4…d514d6`）。

**边界：** 这是格式修复，不改坐标、电荷、拓扑；不是“调参”。

---

## 3. 生成的可执行输入

脚本：`07_科研代码/scripts/phase13_prepare_md_inputs.py`
校验输出：`00_inputs/phase13_md_input_validation.json`

| 文件 | 说明 | SHA-256 |
|---|---|---|
| `in.empty_mof_nvt` | 空框架 NVT 300 K → NPT 298.15 K/1 atm | `523b8d93…09833c` |
| `in.mof808_1040wat_tip4pew` | 1040 水 NPT 298.15 K/1 atm，TIP4P-Ew + SHAKE + RDF | `dff14448…f6d9e6` |
| `in.bulk_water_tip4pew` | 512 水 TIP4P-Ew 体相基准 | `1a9e15d7…2c8155` |
| `pair_coeff_empty_tip4pew.dat` | 去 hybrid 子样式、补 12/13 零项 | `1cf5d0a6…7cfb214` |
| `pair_coeff_hydrated_tip4pew.dat` | MOF–MOF + TIP4P-Ew 的 MOF–O 交叉项（LB） | `d163225d…4e1d40` |
| `water_box_512.data` | 8×8×8、3.10 Å 间距、随机取向的初始水盒 | `89481e0e…6bf14` |

### 3.1 非键设置（TIP4P-Ew 分支）

| 项 | 值 | 依据 |
|---|---|---|
| `pair_style` | `lj/cut/coul/long 12.0 10.0`（空）/ `lj/cut/tip4p/long 12 13 12 28 0.1250 12.0 10.0`（水合） | Pan 2025 SI §1.3：LJ 12 Å、Coulomb 10 Å |
| `kspace_style` | `pppm` / `pppm/tip4p 1.0e-5` | 同上（PPPM） |
| `special_bonds` | **amber** | 作者 MBX `coul/exclude` 的 1-4 语义；见来源链文档 §5 |
| 水 | TIP4P-Ew：qH=+0.52422，qM=−1.04844，σ=3.16435 Å，ε=0.16275 kcal/mol，qdist=0.1250 Å | Horn 2004；数据文件一致 |
| 框架–水交叉 | Lorentz–Berthelot：ε=√(ε_MOF·ε_O)，σ=(σ_MOF+σ_O)/2；MOF–H 为 0 | Pan 2025：LB |
| 时间步长 | 1 fs | Pan 2025 |
| 系综 | NPT 298.15 K / 1 atm；Nosé–Hoover 链 4/3 | Pan 2025 |

**没有**复用作者 `PAIR_COEFFICIENTS` 中的 MB-pol 混合项（σ_O=3.26393, ε_O=0.26948）；TIP4P-Ew 的交叉项按 σ_O=3.16435、ε_O=0.16275 重算。这是两条分支不能混用的直接后果。

### 3.2 与水合模型无关的已知偏差

| 偏差 | 影响 | 处理 |
|---|---|---|
| 作者 MB-pol 示例用 0.5 fs 柔性水；SI 用 1 fs 固定几何 | 若误用 1 fs + 柔性水会不稳定 | 本阶段用 SHAKE 固定几何 + 1 fs |
| 作者仓库示例非生产协议 | 不能称为“论文生产输入” | 报告明确标注 |
| stock LAMMPS 无 MBX | MB-pol/MB-nrg 分支未运行 | 记为 `BLOCKED` |
| 框架 image flags 不一致警告（大连通网络） | 键合项用 minimum image，能量正常；dump 展开可能不准 | 记录；RDF/热力学不受影响 |

---

## 4. 复现命令

```bash
# 在 WSL Ubuntu 24.04 (phase13-ubuntu) 中
cd "/mnt/d/BaiduSyncdisk/MOF_IBD/05_载药计算/Phase13_Pan2025_MD基准复现/run01_empty_mof"
mpirun --allow-run-as-root --oversubscribe -np 8 lmp -in in.empty_mof_nvt \
  -log log.lammps -var nvt_steps 20000 -var npt_steps 50000

cd ../run03_hydrated_mof
mpirun --allow-run-as-root --oversubscribe -np 8 lmp -in in.mof808_1040wat_tip4pew \
  -log log.lammps -var steps 50000
```

软件：LAMMPS 7 Feb 2024 (Ubuntu 24.04 `lammps` 20240207+dfsg-1.1build3)，8 MPI ranks，1 fs。

---

## 5. 结论

- 模型规模、电荷、拓扑、水几何均可追溯；**1040 水**已按 SI 与作者数据双重确认。
- 空框架原始文件不可直接使用；派生文件与修复后的水合文件是本阶段实际输入。
- 所有输入 SHA-256、生成脚本、校验 JSON 均保留。
- **本审计不证明实验结构、载药或稳定性；只证明输入模型内部一致且可执行。**
