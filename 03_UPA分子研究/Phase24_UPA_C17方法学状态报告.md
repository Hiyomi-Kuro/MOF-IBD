# Phase 24 UPA C17 方法学状态报告

**日期：** 2026-12-11
**状态：** `QM_REFERENCE_PENDING_METHOD`
**一句话：** C17 仍不可提交。Phase 24 没有建立环耦合集体坐标；乙酰胺 K 阶梯、C16 与 C12 的结果都不能替代 C17。

机器可读状态：`03_UPA分子研究/Phase24_improper_QM/C17_method_status.json`

---

## 1. 为什么 C17 与 C16 不同

| 项目 | C16 | C17 |
|---|---|---|
| 参数顺序 | `24/26/25/46` | `22/25/26/27` |
| 中心原子 | C16（位置 3） | C16（位置 3） |
| `k–l` 键 | 非环（C16–H19） | **环闭合**（C17–C16 在稠合环内） |
| 扫描方式 | 刚性片段旋转（只动 H19） | **必须集体坐标**，单原子旋转会撕裂环 |
| 当前可行性 | 可刚性扫描 | `RING_CLOSURE_REQUIRES_COLLECTIVE` |

参数顺序来自真实 prmtop 的 Amber 规范（第 4 原子为负 = improper，中心 = 第 3 原子）。

---

## 2. 已有证据（Phase 21/22，未改变）

9 原子乙酰胺 restraint 扫描，1° 容差：

| K (kcal/mol/rad²) | 状态 | 四项判据 | 最终偏离 | 绝对偏离 | 容差内 |
|---:|---|---|---:|---:|---|
| 10 | OK_GEO_OPT | 通过 | −7.965° | 7.965° | 否 |
| 20 | OK_GEO_OPT | 通过 | −6.274° | 6.274° | 否 |
| 50 | GEO_OPT_NOT_CONVERGED | 未通过 | −3.774° | 3.774° | 否 |

`n_pass = 0`。

**结论：** 四项几何收敛 ≠ 角度到位。乙酰胺也没有稠合环，不能证明 UPA 的环闭合行为。

来源：`03_UPA分子研究/Phase23_improper_QM/C17_method_status.json`（SHA-256 `995a7840…c0877`，只读）；`04_MOF_MCOF/Phase22_restraint/restraint_validation.json`（SHA-256 `55f1ea7a…6c7`）。

---

## 3. Phase 24 做了什么 / 没做什么

**做了：**

* 把 C17 状态量化并写入 Phase 24 独立文件，显式增加三个禁止项：
  * `c16_is_not_c17 = true`
  * `c12_is_not_c17 = true`
  * `forbidden_paths`：单原子刚性旋转环闭合键、复用 C16、复用 C12、把乙酰胺 K 阶梯搬到 UPA；
* 门控 `validate_c17_method()` 要求：
  * `kind = c17_method_validation`；
  * `status = METHOD_VALIDATED`；
  * `tolerance_deg` 已声明；
  * `ring_structure_ok = true`；
  * `collective_coordinate = RING_COUPLED`。

**没做：**

* 没有构建环耦合集体坐标；
* 没有定义 UPA 上的目标二面角；
* 没有生成任何 C17 输入；
* 没有运行任何 C17 QM。

原因：Phase 24 的优先项是 Neutral UPA 基准几何与 C16 参考；C17 是需要单独方法论验证的任务，不能在缺少集体坐标定义时「先跑再说」。

---

## 4. 门控后果

`c17_can_submit = false`。

因此：

* `improper_C17` 组保持 `WAIT_METHOD_VALIDATION`；
* 任何用 `geometry_evidence` 冒充 `c17_method_validation` 的尝试都会被 `validate_evidence` 拒绝（`WRONG_EVIDENCE_KIND`）；
* 任何 `status != METHOD_VALIDATED` 的记录都被拒绝。

---

## 5. 下一步（方法学，不是计算）

1. 定义 UPA 稠合环的环耦合集体坐标（至少包含环内多个二面角/键角，而不是单个扭转）；
2. 证明该坐标能连续改变 C17 improper 而不破坏环键长（阈值与 C16 相同：<5×10⁻⁶ Å）；
3. 在乙酰胺之外的体系上验证约束收敛性（K 阶梯、SCF、四项判据）；
4. 预声明目标角度与容差，再生成输入；
5. 只有 `METHOD_VALIDATED` 后，C17 才能进入作业链。

---

## 6. 不能得出的结论

* C17 的 `k = 2a`：不存在；
* C17 的 QM 曲线：不存在；
* 乙酰胺结果可用于 UPA：**不可以**；
* C16 或 C12 的结果可用于 C17：**不可以**；
* 单原子旋转可以扫描 C17：**不可以**。
