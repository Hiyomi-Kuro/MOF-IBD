# Phase 22 CP2K 受约束几何优化方法验证

**目的：** 在把 CP2K restraint 用到 UPA 稠合环坐标之前，先用 9 原子乙酰胺模型验证：

1. COLVAR 扭转被真正识别；
2. restraint 进入实际势能（总能量包含人工项）；
3. 实际坐标向目标靠近；
4. 四项 GEO_OPT 指标可解析；
5. SCF 收敛；
6. 没有非物理键长；
7. 人工 restraint 能量与 QM 能量分别记录。

**模型：** `03_UPA分子研究/Phase19_improper_QM/acetamide_model/acetamide_start.xyz`（9 原子，**不是 UPA**）。
**方法：** PBEsol-D3(BJ)、TZV2P-MOLOPT-GTH、250 Ry、REL_CUTOFF 80、20 Å box、ANALYTIC、SMEAR OFF、BFGS、`MAX_ITER 30`。
**本机：** WSL1 `phase13-ubuntu`，CP2K 2026.2，`OMP_NUM_THREADS=2`，串行。

---

## 1. CP2K 关键字（已由真实运行确认）

```
&FORCE_EVAL
  &SUBSYS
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
        K [kcalmol] 10
      &END RESTRAINT
    &END COLLECTIVE
  &END CONSTRAINT
&END MOTION
```

运行输出确认：

```
COLVARS| COLVAR INPUT INDEX:        1
COLVARS| TORSION       >>> ATOMS:                     1       4       2       3
RESTRAINT| Active restraint on COLLECTIVE section Nr.     1. K [a.u.]= ...
```

因此 restraint **确实进入实际计算**，不是只在输入文件里写了一个未识别的块。

---

## 2. 符号约定

Phase 21 的经验关系：

```
CP2K_TORSION = -IUPAC_dihedral
```

本报告统一报告：

* `final_torsion_deg` = CP2K torsion；
* `final_iupac_torsion_deg` = IUPAC；
* `deviation = wrap(CP2K_torsion - (-168))`；
* `restraint_energy_kcal = K * (deviation_rad)²`（与 Phase 21 的 derived 值一致）。

K=50 的复算给出 **−3.774412° / 0.216982 kcal/mol**，与 Phase 21 冻结分析完全一致，说明符号与能量换算没有漂移。

---

## 3. 运行命令

```
EST_RSS_MB=3500 HISTORICAL_PEAK_MB=3000 MIN_FREE_MB=1500 OMP_NUM_THREADS=2 \
  bash 07_科研代码/scripts/phase21_run_cp2k.sh restraint_acetamide_k010.inp 2
```

运行器在启动前检查：另一个 CP2K 进程、MemFree、SwapFree、磁盘、输入 SHA、已有输出/artefact；运行后记录 `wall_seconds`、`peak_rss_mb`、`peak_rss_source`、exit code 与所有 artefact 的 SHA。

---

## 4. 结果

| K (kcal/mol/rad²) | 状态 | 步数 | 最终 CP2K 扭转 | 最终偏离目标 | derived restraint | MAX_FORCE | RMS_FORCE | MAX_DR | RMS_DR | 四项通过 | 墙钟 | 峰值 RSS |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| 10 | **`OK_GEO_OPT`** | 18 | −175.965° | **−7.965°** | 0.1933 kcal/mol | 1.636×10⁻⁴ | 6.714×10⁻⁵ | 2.371×10⁻³ | 1.109×10⁻³ | **是** | 1463 s | 2680 MB |
| 20 | **`OK_GEO_OPT`** | 19 | −174.274° | **−6.274°** | 0.2398 kcal/mol | 9.111×10⁻⁵ | 3.982×10⁻⁵ | 2.829×10⁻³ | 1.094×10⁻³ | **是** | 1529 s | 2680 MB |
| 50 | `GEO_OPT_NOT_CONVERGED` | 30（MAX_ITER） | −171.774° | −3.774° | 0.2170 kcal/mol | 7.714×10⁻⁵ | 3.681×10⁻⁵ | 3.993×10⁻³ | 1.654×10⁻³ | 否（仅位移超限） | 2281 s | 2680 MB |

K=10 的 `GEOMETRY OPTIMIZATION COMPLETED`、`geo_opt_completed=true`、`geo_opt_converged=true`，四项指标全部低于阈值，exit code 0，SCF 每步收敛。最终 `-FINAL-1_18.xyz` 与 `-pos-1.xyz` 最后一帧逐坐标差 **0.0 Å**。

K=50 在 30 步内未满足四项阈值（`GEO_OPT_NOT_CONVERGED`），尽管其力已很小；这再次说明**只看力或只看完成标记都不够**。

### 4.1 键长检查（K=10）

| 键 | 起始 | 最终 | 相对变化 |
|---|---:|---:|---:|
| C1–C2 | 1.5024 Å | 1.5118 Å | +0.62% |
| C2=O3 | 1.2250 Å | 1.2293 Å | +0.35% |
| C2–N4 | 1.3617 Å | 1.3718 Å | +0.74% |
| C1–H5 | 1.0928 Å | 1.1016 Å | +0.80% |
| C1–H6 | 1.0929 Å | 1.1015 Å | +0.79% |
| C1–H7 | 1.0939 Å | 1.1015 Å | +0.70% |
| N4–H8 | 1.0095 Å | 1.0153 Å | +0.57% |
| N4–H9 | 1.0117 Å | 1.0181 Å | +0.64% |

最大相对变化 0.80%，无断键、无非物理键长。

---

## 5. 解释

1. **K=10 与 K=20 都四项收敛。** K=10 用 18 步、K=20 用 19 步；两者都有 `GEOMETRY OPTIMIZATION COMPLETED`、四个 convergence flag 为 YES、exit code 0、SCF 逐步收敛。这证明 CP2K 2026.2 的 `SUBSYS/COLVAR/TORSION` + `CONSTRAINT/COLLECTIVE/RESTRAINT` 可以实际工作。
2. **K 越大，最终偏离越小**：K=10 的 7.97° → K=20 的 6.27° → K=50 的 3.77°。但 K=50 在 30 步内没有满足位移阈值；不能把“K 大”简单等同于“更好”，也不能只看最终偏离而忽略是否收敛。
3. **K=200 在 Phase 21 首步 SCF 不收敛**，本阶段不再使用；也不得直接用于 UPA。
4. **约束优化的收敛 ≠ 无约束局部极小。** 总能量包含人工 restraint；本报告没有重构无约束 QM 能量。
5. **严格刚性扫描 ≠ 约束弛豫扫描。** 本方法允许除约束坐标外的几何弛豫，不能与 Phase 20/21 的 `RIGID_SCAN_NO_RELAXATION` 曲线直接比较。

---

## 6. 对 UPA C17 的适用边界

* 本验证只在乙酰胺上完成，**不能**据此声称 UPA 的 C17 环耦合坐标已经可用；
* 若要把 C17 作为 COLVAR，需要定义能保持稠合环键长的集合坐标（例如两个耦合 torsion），并在 UPA 上重新验证；
* 不能把乙酰胺的 K=10 直接搬到 UPA；
* 在 UPA 上使用前，必须先有收敛的 Neutral 几何，并检查四项指标、环键长、SCF 与 restraint 能量；
* 如果 CP2K 2026.2 在 UPA 上无法可靠约束，继续使用经过验证的方法，**不得伪造 restrained scan**。

---

## 7. 证据

| 文件 | 内容 |
|---|---|
| `04_MOF_MCOF/Phase22_restraint/restraint_acetamide_k010.inp` | K=10 输入 |
| `restraint_acetamide_k010.out` / `.exit_code` / `.resources` | 原始输出与资源 |
| `phase22_restraint_k010-pos-1.xyz` | 轨迹（用于逐帧扭转） |
| `restraint_acetamide_k020.inp` | K=20 输入 |
| `restraint_validation.json` / `.csv` | 三组 K 的汇总、逐帧扭转、键长、资源 |
| `04_MOF_MCOF/Phase21_restraint/restraint_acetamide_k050.*` | K=50 冻结参考 |

---

## 8. 不可得出的结论

* 不能把乙酰胺的 restraint 结果冒充 UPA 本体；
* 不能把 K=10 的收敛当成 UPA 几何收敛；
* 不能把含 restraint 的总能量当成无约束 QM 能量或自由能；
* 不能把约束弛豫扫描与刚性扫描混为同一势能面；
* 不能因为 K=50 力很小就宣称它已收敛（位移未过）；
* 不能直接用 K=200。
