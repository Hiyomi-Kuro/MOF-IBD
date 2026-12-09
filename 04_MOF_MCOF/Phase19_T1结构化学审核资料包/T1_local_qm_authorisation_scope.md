# T1 局部 QM 授权范围（模板）

**状态：** `NOT_AUTHORISED`（未授权；审核者尚未填写）

> 本文件是**授权范围声明模板**。它当前只包含"默认禁止"的声明，不含任何真实授权。
> 没有审核者的明确决定时，Phase 19 的 P6（UPA–Zr₆ 局部 QM 相互作用能）**不得执行**。

---

## 1. 当前有效状态

| 项 | 值 |
|---|---|
| 授权状态 | `NOT_AUTHORISED` |
| 授权依据 | 无（`T1_review_form_phase19.csv` 十项均 `PENDING`） |
| 允许执行 complex/host/guest QM | **否** |
| 允许生成正式 E_int | **否** |
| 允许执行 BSSE | **否**（无获批体系） |
| 门控 F | `BLOCKED` |
| 门控 D | `PARTIAL`（方法学，不含真实 E_int） |

---

## 2. 授权生效所需的填写项

审核者需在下方逐项填写后，本文件才能从 `NOT_AUTHORISED` 变为 `AUTHORISED`：

| 字段 | 说明 | 当前值 |
|---|---|---|
| `reviewer` | 审核者姓名 | （空） |
| `reviewer_role` | 身份（结构化学/无机化学/计算化学） | （空） |
| `date_utc` | 审核日期（YYYY-MM-DD） | （空） |
| `signature` | 签字（文本或文件引用） | （空） |
| `approved_model` | `T1_acetate` / `T1_BTC_edge` / both | （空） |
| `approved_guest_states` | `neutral` / `N9_plus` / both | （空） |
| `approved_calculation_type` | `single_point_frozen_geometry` / `+BSSE` / `+relaxed_scan` | （空） |
| `approved_charge_bookkeeping` | 是否接受 0=0+0 与 +1=0++1 | （空） |
| `requires_dft_optimisation_first` | 是否要求先优化 T1 | （空） |
| `explicitly_excluded` | 明确排除的事项 | （空） |

---

## 3. 默认禁止清单（无论授权与否，本阶段都不做）

| 事项 | 状态 |
|---|---|
| 把真空 E_int 写成水相吸附自由能 | **禁止** |
| 用 MM 对和代替 QM E_int | **禁止** |
| 把单点 E_int 写成最低能构象结合能 | **禁止** |
| 未做 BSSE 却写 BSSE-free | **禁止** |
| 用 Neutral 与 N9⁺ 的总能量差判断质子化稳定性 | **禁止** |
| 在 T1 未批准时运行 host/complex/guest QM | **禁止**（当前即处于此状态） |
| 生产级 UPA@MOF-808 MD / PMF / GCMC | **禁止** |
| 自动生成审核者姓名/日期/意见/签字 | **禁止** |

---

## 4. 授权后的执行约束（预先登记，授权前不生效）

若将来获得授权，P6 必须满足：

1. 三件套（complex / host / guest）来自**同一个冻结几何**，坐标映射逐原子可核查；
2. 三件套的 XC / D3 / basis / pseudopotential / CUTOFF / REL_CUTOFF / SCF / smearing / box / Poisson **完全一致**；
3. 首个结果只能命名为 `E_int_single_point_frozen_geometry`；
4. BSSE 使用 CP2K 2026.2 原生 `RUN_TYPE BSSE`，并先在小体系验证 fragment 划分与 ghost KIND；
5. 对 **E_int 本身**（不是单独总能量）做 CUTOFF / REL_CUTOFF / box / basis 收敛；
6. 目标：相邻精度 E_int 差 ≤0.5 kcal/mol，最大允许 1.0 kcal/mol；达不到就标未收敛；
7. 任何失败运行保留原始输出，不得删除。

---

## 5. 恢复与撤销

- 授权可被审核者随时撤销；撤销后 P6 立即回到 `BLOCKED`。
- 本文件不得由脚本写入"已授权"状态。允许脚本写入的只有"未授权/待审核"。
