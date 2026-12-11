# Phase 23 UPA C17 方法学状态报告

**结论：** C17 继续保持 `QM_REFERENCE_PENDING_METHOD`。Phase 23 **没有**生成 C17 QM 曲线，也**没有**把乙酰胺 K=10/K=20 的四项几何收敛当作 C17 坐标控制成功。

---

## 1. 为什么 C17 不能像 C16 那样刚性扫描

| 项目 | 值 |
|---|---|
| Amber 顺序 | **22-25-26-27** |
| 中心原子 | 位置 3（C17） |
| 参数模式 | `cc-cc-cd-cc` 类稠合环 improper |
| `k-l` 键 | C17–N6，**在稠合环内** |
| 扫描可行性 | `RING_CLOSURE_REQUIRES_COLLECTIVE` |

单原子旋转 N6（或 C14）会拉断/压缩环内其它键，正是 Phase 21 13 点 fused scan 出现最大 0.458 Å 键长破坏的原因（Phase 22 已将 12 个非零点全部标为 `INVALID_GEOMETRY_PENDING_REBUILD`）。Phase 23 不复用这些输入。

---

## 2. Phase 22 乙酰胺 restraint 的真实结果

9 原子乙酰胺（**不是 UPA**），目标 −168°，`CP2K_TORSION = -IUPAC_dihedral`：

| K (kcal/mol/rad²) | 四项 GEO_OPT | 最终偏离目标 | restraint 能量 | SCF |
|---:|---|---:|---:|---|
| 10 | PASS | **7.965°** | 0.193 kcal/mol | 收敛 |
| 20 | PASS | **6.274°** | 见 JSON | 收敛 |
| 50 | FAIL | 3.774° | 0.217 kcal/mol | 收敛 |
| 200 | 未达 | — | — | 首步 SCF 不收敛 |

关键事实：**四项几何判据通过 ≠ 扭转角到位**。K=10/20 的梯度/位移都收敛，但角度仍差 6–8°。把这两行写成“C17 方法已验证”是错误结论。

来源：`04_MOF_MCOF/Phase22_restraint/restraint_validation.json`。

---

## 3. Phase 23 的门控实现

`phase23_c17_method.py` 读取上述真实 JSON，逐 K 计算：

```
passes_all = geo_opt_criteria_pass
           and status == OK_GEO_OPT and exit_code == 0
           and |final_deviation| <= tolerance
           and restraint_active and colvar_recognised
```

Phase 22 数值在默认容差 **1.0°** 下 `n_pass = 0`：

```
deviations = [7.965021, 6.273572, 3.774412]
```

即使把容差放宽到能让 K=10 通过，状态仍不会变成 `METHOD_VALIDATED`，因为：

```python
ring_ok = False   # 9 原子乙酰胺没有稠合环，UPA 环闭合未验证
```

输出 `03_UPA分子研究/Phase23_improper_QM/C17_method_status.json`：

```json
{
  "kind": "c17_method_validation",
  "status": "QM_REFERENCE_PENDING_METHOD",
  "method_validated": false,
  "ring_structure_ok": false,
  "tolerance_deg": 1.0,
  "c17_parameter_order": "22/25/26/27",
  "c17_scan_feasibility": "RING_CLOSURE_REQUIRES_COLLECTIVE",
  "acetamide_is_not_upa": true,
  "c17_can_submit": false
}
```

HPC gate 的 `validate_c17_method()` 要求 `status=METHOD_VALIDATED`、声明容差、`ring_structure_ok=true`；当前证据在第一步即失败，`improper_C17` 保持 `WAIT_METHOD_VALIDATION`。

---

## 4. 预声明的方法学路线（尚未执行）

若继续推进，必须先固定并记录：

1. **符号校准**：CP2K 的 `TORSION` 与 IUPAC dihedral 反号（Phase 21 经验），需在 UPA 上用同一坐标独立复算确认；
2. **目标角与物理定义一致**：明确是环耦合集体坐标还是单一 improper；
3. **staged restraint**：K = 10 → 20 → 30 → 50，每步检查 SCF；
4. 每步检查四项 GEO_OPT；
5. 记录实际 CV 偏差（不是请求角）；
6. 检查全部环内键长与环闭合；
7. restraint 能量与 QM 能量**分开报告**；
8. 预声明容差：先以 ≤1° 作为方法学筛选目标，再论证物理适用性。

若无法同时满足“四项收敛 + 容差 + SCF + 环结构合理”，继续 `QM_REFERENCE_PENDING_METHOD`，**不生成曲线**。

候选方法（Phase 22 已列出，未验证）：

* 正确的环耦合集体坐标（两个耦合 torsion）；
* 在完整分子上做受约束 GEO_OPT（K 需验证，不能用 K=200）；
* 收敛结构的 QM Hessian 投影到面外本征向量；
* 保留原子类型与连接性的局部 QM 模型。

---

## 5. 测试

`07_科研代码/tests/test_phase23_c17_method.py`（6 项）：

* Phase 22 四个 K 在 1° 容差下 `n_pass=0`；
* 宽容差下几何可通过，但主程序仍因 `ring_structure_ok=false` 保持 PENDING；
* 非正容差拒绝；
* gate 拒绝 PENDING 状态；
* 真实状态文件存在且字段正确；
* 状态文件不含能量曲线字段（防止伪造）。

---

## 6. 状态

| 项目 | 状态 |
|---|---|
| 方法验证 | `QM_REFERENCE_PENDING_METHOD` |
| C17 QM 输入 | 未生成 |
| C17 QM 能量 | 无 |
| 环闭合检查 | 未执行 |
| 门控 C | 仍 `PARTIAL`（C16 亦未完成） |

---

## 7. 不可声称

* K=10/K=20 的收敛等于 C17 坐标控制成功；
* 乙酰胺结果等于 UPA 本体结果；
* C17 可以用单原子刚性旋转；
* C17 已有 QM 参考或曲线；
* 可以用 C16/C12 的结果替代 C17。
