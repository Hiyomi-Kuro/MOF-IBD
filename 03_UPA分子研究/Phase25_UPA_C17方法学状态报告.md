# Phase 25 UPA C17 方法学状态报告

**日期：** 2026-12-11
**状态：** `QM_REFERENCE_PENDING_METHOD`
**一句话：** C17 是环闭合相关的 improper，不能用单原子刚性旋转定义；本阶段没有生成 C17 输入，也没有 QM 参考。

---

## 1. 为什么 C17 仍被阻断

- C17 参数顺序（Phase 22 审计）：`22-25-26-27`，属于环闭合耦合。
- Phase 21 的 1° 容差下，乙酰胺模型 `K=10/20/50` 分别偏离 7.965/6.274/3.774°；乙酰胺结果不能冒充 UPA 本体。
- `collective_coordinate` 仍为 `NOT_ESTABLISHED`。
- 单原子旋转会破坏稠合环键长；Phase 22 已把 13 个 fused-ring 输入标为 `INVALID_GEOMETRY_PENDING_REBUILD`。

## 2. Phase 25 的处理

- 不生成 C17 输入；
- 不生成假曲线；
- 不修改 Phase 15 `frcmod`；
- 不把 C16 的 `24-26-25-46` 结果当作 C17；
- 保持 `QM_REFERENCE_PENDING_METHOD`，直到：
  1. 定义可复核的集体坐标；
  2. 给出环闭合约束下的几何生成方法；
  3. 在收敛 UPA 几何上验证键长与环完整性；
  4. 通过独立方法审计。

## 3. 当前证据

| 项目 | 状态 |
|---|---|
| C17 QM 输入 | 无 |
| C17 QM 能量 | 无 |
| collective coordinate | `NOT_ESTABLISHED` |
| 方法状态 | `QM_REFERENCE_PENDING_METHOD` |

## 4. 不能得出的结论

- 不能把乙酰胺 K 扫描写成 UPA C17 参考。
- 不能用 C16 或 C12 的结果替代 C17。
- 不能在方法未建立时生成“拟合参数”。
