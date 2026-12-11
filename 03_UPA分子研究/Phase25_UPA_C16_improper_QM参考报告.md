# Phase 25 UPA C16 improper QM 参考报告

**日期：** 2026-12-11
**状态：** `WAIT_GEOMETRY`（无收敛几何；**没有 QM/MM 能量**）
**一句话：** C16 七点几何生成器、单帧证据门控和静态审计已就绪；只有真实收敛几何才能生成输入，本阶段没有生成正式扫描。

---

## 1. 拓扑与参数（沿用 Phase 24 修正）

- improper 参数顺序：`24-26-25-46`
- 描述：`C15-C17-C16-H19`（中心 C16，第 3 位）
- GAFF2：`K = 10.5 kcal/mol`，`phase = 180°`，`periodicity = 2`
- 只移动 H19（原子 46）
- 七点：−15、−10、−5、0、+5、+10、+15°

## 2. 生成器

`07_科研代码/scripts/phase25_build_c16_inputs.py`

前置门控：

1. `phase25_upa_geometry.validate_evidence()` 必须 PASS 且 `converged=true`；
2. 几何必须是 evidence 记录的独立单帧 XYZ，SHA 一致，46 原子；
3. `phase25_force_compare.validate_qc()` 必须 PASS，cutoff 一致；
4. target build fingerprint 必须 FROZEN 且两侧匹配。

每个点检查：

- 只移动 H19；
- 所有键长变化 < 5×10⁻⁶ Å；
- 环内重原子坐标不变（`changed_atoms=46`）；
- 原子顺序不变；
- XYZ 与 CP2K 输入逐坐标一致（<1×10⁻⁹ Å）；
- 局部键角与非键接触；
- 严重冲突标 `HOLD_NONBONDED_CLASH`。

## 3. 测试证据

`test_phase25_c16_inputs.py` 4 项（合成 `SYNTHETIC_TEST_ONLY` 几何）：

- 七点只移动 H19；
- 无能量字段被写入；
- 未收敛几何被拒绝；
- 冲突点标记 HOLD。

这些测试验证生成器，不是 C16 QM 结果。

## 4. 当前结果

| 项目 | 状态 |
|---|---|
| 收敛 Neutral UPA 几何 | 无 |
| C16 正式输入 | 未生成 |
| C16 QM 能量 | 无 |
| C16 MM 能量 | 无 |
| 拟合 `E(θ)=c+bθ+aθ²` | 未进行 |
| 顶点/曲率/k=2a/R²/RMSE/残差 | 无数值 |

## 5. 未来报告必须包含

- 顶点、曲率、`k=2a`；
- R²、RMSE、逐点残差；
- 不对称性、相邻点耦合；
- 明确区分 QM 与 MM 能量；
- 不得把全部 QM−MM 差异归因于 improper K。

## 6. 不能得出的结论

- 不能把 C16 结果冒充 C17。
- 不能在没有真实几何时生成“参考曲线”。
- 不能把刚性扫描写成弛豫势能面。
