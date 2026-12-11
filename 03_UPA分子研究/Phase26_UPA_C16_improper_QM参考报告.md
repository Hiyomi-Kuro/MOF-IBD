# Phase 26 UPA C16 improper QM 参考报告

- 阶段：Phase 26（2026-12-11）
- 状态：`WAIT_GEOMETRY`
- 真实 QM 扫描：**未运行**
- 证据等级：工程实现；**无 C16 QM 能量**

## 1. 冻结拓扑

| 项目 | 值 |
|---|---|
| improper 原子（1-based） | `24-26-25-46` |
| 化学描述 | C15-C17-C16-H19，中心 C16（position 3） |
| GAFF2 参数 | `cc-cc-cd-ha`，K=10.5 kcal/mol |
| phase | 180° |
| periodicity | 2 |
| 扫描点 | −15, −10, −5, 0, +5, +10, +15° |
| 移动原子 | 仅 H19 |
| 键长容差 | <5×10⁻⁶ Å |
| 坐标一致性 | XYZ 与 CP2K ≤1×10⁻⁹ Å |

## 2. Phase 26 门控

`phase26_build_c16_inputs.py` 只有在以下条件全部满足时才生成七点输入：

1. `phase26_upa_geometry.validate` 通过，且 `converged=True`；
2. 几何是该证据的独立 final XYZ，SHA 一致；
3. 46 原子单帧；
4. `phase26_force_compare.validate_qc` 通过（cutoff 300/350/400 之一）；
5. 目标 build fingerprint 为 FROZEN。

任何一项缺失即拒绝生成。当前收敛几何不存在，因此 C16 仍为 `WAIT_GEOMETRY`。

## 3. 生成后的保证

- 只移动 H19；其他原子按 1×10⁻⁶ 精度逐位比较；
- 所有键长变化 <5×10⁻⁶ Å；
- 环闭合不被破坏；
- 每个点记录 requested/achieved/signed torsion、键长与角度变化、非键最小距离；
- 出现非键冲突时状态为 `HOLD_NONBONDED_CLASH`，不自动当作可提交输入；
- 不产生任何 QM 或 MM 能量。

## 4. 本阶段实际结果

- C16 输入：**未生成**（无收敛几何）。
- C16 QM 能量：**无**。
- C12 或 C17 结果未冒充 C16。
- 合成测试 `test_phase26_upa_geometry.py` 验证几何证据与单帧提取；C16 生成器本身未在无收敛几何时运行。

## 5. 禁止

- 不得用未收敛几何生成 C16；
- 不得人工声明 XYZ 已收敛；
- 不得把 C12/C17 结果写成 C16；
- 不得把刚性扫描写成弛豫势能面；
- 不得伪造 C16 QM 能量或曲率。
