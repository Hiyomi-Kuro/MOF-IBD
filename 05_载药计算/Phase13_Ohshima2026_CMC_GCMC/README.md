# Phase 13｜Ohshima 2026 CMC–GCMC 运行目录

**状态：** `BLOCKED_BY_MISSING_MOLECULE_DEFINITIONS`
**主报告：** [`../Phase13_Ohshima2026_CMC_GCMC复现.md`](../Phase13_Ohshima2026_CMC_GCMC复现.md)

| 子目录 | 内容 | 结果 |
|---|---|---|
| `run00_raspa_smoke/` | RASPA2 官方 BookChapter ITQ-29/methane 示例（cycles 缩减为 5000） | 读 CIF 后 **segfault**；未通过 |
| `run01_raspa_water_box/` | RASPA2 官方 TIP5P 水盒示例（512 分子，5000 cycles） | 只完成初始化，超时中止 |

**没有运行任何 CMC、Widom 或 GCMC 生产计算。**

**缺什么：**
- ZIF-8 结构 + Mulliken 电荷（Ohshima 引自 ref 74，SI 未给）；
- 5-FU 坐标与键/角/二面角（SI Table S4 只有 LJ/电荷）；
- EtOH/MeOH/hexane 的键合项（引自 Hille et al.）；
- RASPA 分子定义文件（`.def`）。

**不能做的事：** 用猜测的坐标/键合项补齐后声称“复现”；把 1 bar 单组分 GCMC 当液相载量。
