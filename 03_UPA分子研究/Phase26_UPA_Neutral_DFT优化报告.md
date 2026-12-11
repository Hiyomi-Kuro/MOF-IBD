# Phase 26 UPA Neutral DFT 优化报告

- 阶段：Phase 26（2026-12-11）
- 对象：Neutral UPA（46 原子，charge 0，multiplicity 1）
- 状态：`WAIT_FORCE_QC` → 后续 `WAIT_SCREEN_RUN`
- 真实 QM 结果：**无**
- 收敛几何：**无**
- 证据等级：工程实现 + `SYNTHETIC_TEST_ONLY` 测试

## 1. 本阶段完成的工作

| 项目 | 结果 |
|---|---|
| PROJECT/basename 分离 | 筛选、几何、续算、runner 全部使用统一解析器 |
| 筛选分析器 | 独立实现，不再依赖 Phase 24 的命名假设 |
| screen QC | 单一 schema，完整 selected_candidate |
| WFN 输入 allowlist | 声明 + SHA + 名称 + 归档；未登记拒绝 |
| WFN QC | 强制 fingerprint；输入/输出 WFN 分离；46 原子三方核对 |
| s1–s4 构建 | 上一阶段最后一帧；收敛即停止；每阶段独立 PROJECT |
| 几何证据 | trajectory → 独立单帧；四判据 + restart + fingerprint |
| 动态注册 | 四种优化器、s1–s4、C16 可按前置证据注册 |

## 2. 未完成的工作

- 没有运行四个 20 步筛选；
- 没有真实 46 原子 WFN，因此没有 `WFN_UPA_VERIFIED`；
- 没有 s1–s4 运行，没有收敛几何；
- 没有频率分析，因此即使未来几何收敛也只能是
  `GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED`；
- 没有 N9⁺ 或构象扩展。

## 3. 方法（冻结）

- PBEsol-D3(BJ)，TZV2P-MOLOPT-GTH，30 Å box，ANALYTIC，SMEAR OFF；
- `CUTOFF` 由通过 cutoff QC 的候选值决定（300/350/400 Ry），`REL_CUTOFF 80 Ry`；
- 筛选 20 步；生产每阶段默认 `MAX_ITER 50`；
- 四项收敛阈值：MAX_DR ≤3.0×10⁻³ bohr、RMS_DR ≤1.5×10⁻³ bohr、
  MAX_FORCE ≤4.5×10⁻⁴ Ha/bohr、RMS_FORCE ≤3.0×10⁻⁴ Ha/bohr。

## 4. 证据链

```text
cutoff_force_qc PASS
  -> register screen A–D
  -> screen_run -> phase26_upa_screen_analyze -> phase26_screen_qc
  -> register production_s1 (prerequisite = selected screen job)
  -> s1_run -> WFN QC + geometry evidence
  -> if converged: STOP
  -> else register s2 ... s4
```

## 5. 当前结论

Phase 26 把 UPA Neutral 的“程序接口”修到可以持续产生可信数据的程度，但**没有产生任何 UPA QM 数据**。
任何关于 UPA 几何、能量、质子化或吸附的结论都必须等待目标 HPC 真实运行。

## 6. 禁止

- 不得把筛选输入写成已运行；
- 不得把六原子 WFN 探针写成 UPA 验证；
- 不得用 trajectory SHA 冒充 final XYZ SHA；
- 不得在没有频率分析时声称局部极小值；
- 不得把本报告的工程状态写成科学完成。
