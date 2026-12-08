# Phase 17｜DFT 方法学与收敛性交付

**状态：** `METHOD_DIAGNOSTIC_ONLY`；本机 `BLOCKED_BY_MISSING_SOFTWARE`
（Phase 16 的 CP2K 在 WSL 中；本阶段 WSL 启动失败，Windows 无 CP2K）

## 内容

| 文件 | 内容 |
|---|---|
| `template_audit.json` | 对 Phase 16 全部 `.inp` 的静态审计与一致性检查 |
| `template_settings_phase16.csv` | 逐模板设置表 |
| `template_consistency_checks.csv` | 同组模板的一致性 |
| `interaction_charge_bookkeeping.csv` | host/guest/complex 电荷记账 |
| `convergence_plan.csv` | 200/250/300/350 Ry × REL_CUTOFF × 盒子 |
| `interaction_energy_protocol.md` | E_int / 形变能 / BSSE / 收敛判据 |
| `smearing_decision.md` | 有限簇 smearing 决策顺序 |
| `d3_verification_plan.md` | D3(BJ) 参数核实步骤 |
| `fragments/` | 2 组 complex/host/guest 45 Å 输入（1 Neutral + 1 N9⁺），未执行 |

## 本阶段没有做

- 没有运行任何 CP2K SCF；
- 没有 200/250/300 Ry 收敛数据；
- 没有几何优化/频率；
- 没有 BSSE；
- 没有 E_int；
- 没有核实 `dftd3.dat`、基组或赝势文件内容。

因此 250 Ry / TZV2P / D3(BJ) 仍然只是**模板起点**，不是已收敛的生产参数。
