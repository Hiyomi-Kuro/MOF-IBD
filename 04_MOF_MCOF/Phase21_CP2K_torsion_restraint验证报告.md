# Phase 21｜CP2K torsion restraint 验证报告

**日期：** 2026-12-09
**对象：** CP2K 2026.2 的 `FORCE_EVAL/SUBSYS/COLVAR/TORSION` + `MOTION/CONSTRAINT/COLLECTIVE/RESTRAINT` 在 `GEO_OPT` 中的实际行为
**结论：** 在 9 原子乙酰胺模型上，**弱 restraint（K=50 kcal·mol⁻¹·rad⁻²）实际生效**：torsion 向目标移动，最终偏离 3.77°，derived restraint 能量 0.217 kcal/mol。**强 restraint（K=200）在第一步 SCF 不收敛**，不能作为有效响应点。**UPA 弛豫扫描仍未执行**；Phase 21 只保留 `RIGID_SCAN_NO_RELAXATION` 为生产可用模式。

---

## 1. Phase 20 的两个失败输入

| 输入 | 错误 | 原因 |
|---|---|---|
| `constraint_check_acetamide.inp` | `unknown subsection COLLECTIVE_VARIABLES of section CONSTRAINT` | Phase 19/20 把 `&COLLECTIVE_VARIABLES` 放在 `&CONSTRAINT` 下；CP2K 2026.2 不接受 |
| `constraint_check_acetamide_v2.inp` | `found an unknown keyword ATOMS in section COLLECTIVE` | 把 `ATOMS` 直接放在 `&COLLECTIVE` 下；CP2K 要求 `ATOMS` 属于 `&TORSION` |

两者都**没有**真正执行 restraint。Phase 20 报告已如实记录失败。

---

## 2. 正确的 CP2K 2026.2 结构

```text
&FORCE_EVAL
  &SUBSYS
    ...
    &COLVAR
      &TORSION
        ATOMS 1 4 2 3
      &END TORSION
    &END COLVAR
  &END SUBSYS
&END FORCE_EVAL

&MOTION
  &CONSTRAINT
    &COLLECTIVE
      COLVAR 1
      INTERMOLECULAR TRUE
      TARGET [deg] -168.0000
      &RESTRAINT
        K [kcalmol] 50
      &END RESTRAINT
    &END COLLECTIVE
  &END CONSTRAINT
&END MOTION
```

要点：

- `TORSION` 定义在 `FORCE_EVAL/SUBSYS/COLVAR`；
- `ATOMS` 属于 `&TORSION`，不在 `&COLLECTIVE`；
- `MOTION/CONSTRAINT/COLLECTIVE` 用 `COLVAR 1` 按输入顺序引用；
- `RESTRAINT` 的谐波形式是 `K*(X−TARGET)^2`；
- `K [kcalmol] 50` 被 CP2K 转成 `0.079680 a.u.`（= 50 kcal·mol⁻¹·rad⁻²，因为 torsion 的内部单位是 rad）；
- `INTERMOLECULAR TRUE`：CP2K 的 QS 模型没有分子拓扑，运行时提示 “All atoms are their own molecule”；因此这个四原子 torsion 被声明为跨分子 CV。**这是 CP2K 拓扑限制下的声明，不是声称物理上分子间。**

---

## 3. 实际验证（9 原子乙酰胺，不是 UPA）

输入：`04_MOF_MCOF/Phase21_restraint/restraint_acetamide_k050.inp`
输出：`04_MOF_MCOF/Phase21_restraint/restraint_acetamide_k050.out`
轨迹：`04_MOF_MCOF/Phase21_restraint/phase21_restraint_k050-pos-1.xyz`
分析：`04_MOF_MCOF/Phase21_restraint/restraint_acetamide_k050_analysis.json`

### 3.1 运行事实

| 项 | 值 |
|---|---|
| `RUN_TYPE` | `GEO_OPT` |
| COLVAR | `COLVARS| TORSION >>> ATOMS: 1 4 2 3`（已识别） |
| Restraint | `RESTRAINT| Active restraint ... K [a.u.]= 0.079680`（已激活） |
| `K` | 0.079680 a.u. = **50.0 kcal·mol⁻¹·rad⁻²** |
| `TARGET` | −168.0° |
| `MAX_ITER` | 30 |
| 完成步 | 30 |
| 状态 | **`GEO_OPT_NOT_CONVERGED`**（`MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED`） |
| exit code | 0 |
| 峰值 RSS | **2 680 MB** |
| 墙钟 | 2 281 s |

### 3.2 实际 torsion 轨迹（CP2K CV 约定）

**符号约定：** 对 quartet 1-4-2-3，CP2K 2026.2 的 `TORSION` 值与 IUPAC dihedral **符号相反**。这是由“向 TARGET 移动的方向”与“最终总能量只增加约 0.2 kcal/mol”共同确定的经验事实；本报告同时保存 IUPAC 与 CP2K 两个值。

| 帧 | IUPAC torsion / deg | CP2K CV / deg | 与 TARGET 偏差 / deg | derived restraint / kcal·mol⁻¹ |
|---:|---:|---:|---:|---:|
| 1 | 139.61 | −139.61 | +28.39 | 12.279 |
| 2 | 171.78 | −171.78 | −3.78 | 0.217 |
| ... | ... | ... | ... | ... |
| 30 | **171.77** | **−171.77** | **−3.77** | **0.217** |

（完整 30 帧见 JSON。）

**解释：**

- 初始 IUPAC torsion ≈180°（CP2K CV ≈−180°），目标 −168°；
- 优化后 CP2K CV 稳定在 −171.77°，与目标相差 **−3.77°**；
- derived restraint 能量 `K*(Δθ)²` = **0.217 kcal/mol**；
- 总能量从 step 1 的 −40.1401 Ha 降到 step 30 的 −40.1917 Ha；
- 这说明 restraint **确实进入了势能/力**，不是“语法接受但无效”。

**注意：** 第一帧 139.61° 是 BFGS 初始大步长过冲；随后回到 171.8° 附近。它不是平衡结构。

### 3.3 QM 总能量与 restraint 能量

CP2K 2026.2 在 `PRINT_LEVEL MEDIUM` 下**不单独打印** restraint 能量列。本报告：

- **总能量**：CP2K 输出的 `Total energy`（包含人工 restraint）；
- **restraint 能量**：由 `K` 与轨迹的实际 CP2K CV 计算，标记 `DERIVED_FROM_COLVAR`；
- **未约束 QM 能量**：**不可用**（CP2K 没有把 QM 部分单独打印；本报告不重构）。

**禁止：** 把“总能量 − derived restraint”当作无约束 QM 能量；把带 restraint 的总能量当作自由能。

---

## 4. K=200：SCF 不收敛

输入：`04_MOF_MCOF/Phase21_restraint/restraint_acetamide_k200.inp`
输出：`04_MOF_MCOF/Phase21_restraint/restraint_acetamide_k200.out`
分析：`04_MOF_MCOF/Phase21_restraint/restraint_acetamide_k200_analysis.json`

| 项 | 值 |
|---|---|
| `K` | 0.31872 a.u. = **200 kcal·mol⁻¹·rad⁻²** |
| 状态 | **`SCF_NOT_CONVERGED`** |
| 失败位置 | 第 1 个几何步的 SCF（`qs_scf.F:702`） |
| exit code | 1 |
| 轨迹 | 未写出（0 帧） |
| 峰值 RSS | 2 679 MB |

**解释：** 更强的 restraint 把几何拉离酰胺平面，SCF 在 100 步内未收敛。没有使用 `IGNORE_CONVERGENCE_FAILURE`，也没有把失败点写成有效响应。

**结论：** K=50 是弱 restraint 的有效验证；K=200 暴露了强 restraint 下的 SCF 稳定性问题。生产用 restrained scan 需要：

- 更稳的 SCF（mixing/OT/level shift）；
- 更细的 K 扫描；
- 逐步增加 K，而不是一步到 200；
- 每个点单独检查 SCF 与几何。

---

## 5. 方法命名与放行

| 方法 | 状态 | 说明 |
|---|---|---|
| `RIGID_SCAN_NO_RELAXATION` | **允许** | Phase 20/21 唯一生产可用模式；单点 ENERGY |
| `RESTRAINED_GEO_OPT_SCAN` | **仅小体系验证** | 9 原子乙酰胺、K=50、MAX_ITER 30；未用于 UPA |
| UPA 弛豫扫描 | **`PENDING`** | 未执行；不得伪造 |

**Phase 21 没有**用 restraint 生成 UPA 的“弛豫 improper 曲线”。UPA improper 曲线仍是刚性扫描。

---

## 6. 复现

```powershell
$env:PYTHONPATH="$PWD\07_科研代码\environments\python-3.12.10-site-packages;$PWD\07_科研代码\src;$PWD\07_科研代码\scripts"
py -3.12 07_科研代码/scripts/phase21_torsion_restraint.py `
  --input "04_MOF_MCOF/Phase21_restraint/restraint_acetamide_k050.inp" `
  --out "04_MOF_MCOF/Phase21_restraint/restraint_acetamide_k050.out" `
  --trajectory "04_MOF_MCOF/Phase21_restraint/phase21_restraint_k050-pos-1.xyz" `
  --json "04_MOF_MCOF/Phase21_restraint/restraint_acetamide_k050_analysis.json"
```

---

## 7. 边界

- 本报告不把乙酰胺结果写成 UPA 结果。
- 本报告不把带 restraint 的总能量写成自由能或无约束 QM 势能。
- 本报告不把 K=200 的 SCF 失败写成“强 restraint 无效”；它是 SCF 稳定性问题。
- 本报告不声称 CP2K 2026.2 能在 46 原子 UPA 上稳定执行 restrained scan。
- 本报告不修改 Phase 20 的两个失败输入；它们保留为历史证据。
