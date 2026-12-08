# Phase 17｜D3(BJ) 参数核实计划（未执行）

Phase 16 已证明 Phase 15 实际执行的是 `DFTD3`（零阻尼），不是 `DFTD3(BJ)`。Phase 17
模板写的是 `TYPE DFTD3(BJ)` + `REFERENCE_FUNCTIONAL PBEsol`，但**没有**在 CP2K 运行时
核实 `dftd3.dat` 中 PBEsol 的参数。

## 必须在 HPC 上核实

1. 打印 CP2K 版本与二进制 SHA；
2. 找到 `dftd3.dat`，确认 `PBEsol` 条目存在且 s6/s8/a1/a2 被读取；
3. 用同一小分子（水二聚体或甲烷二聚体）比较 `DFTD3` 与 `DFTD3(BJ)` 的色散能；
4. 记录 CP2K 输出中的 D3 设置块；
5. 若 PBEsol 条目缺失或参数不明确，不得声称 PBEsol-D3(BJ) 是可靠组合；
6. 保留 PBEsol-D3(0) 作为历史诊断对照，但必须标 `HISTORICAL_DIAGNOSTIC`。

**本阶段没有 CP2K 运行时，未核实。**
