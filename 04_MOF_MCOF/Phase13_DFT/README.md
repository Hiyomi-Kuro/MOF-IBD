# Phase 13｜MOF-808 周期 DFT 运行目录

**状态：** `READY`（输入/软件） / `BLOCKED_BY_MEMORY`（MOF-808 SCF）
**主报告：** [`../Phase13_MOF808周期DFT复现报告.md`](../Phase13_MOF808周期DFT复现报告.md)

| 子目录 | 内容 | 结果 |
|---|---|---|
| `00_inputs/` | Model I（312 原子 P1 原胞）PBEsol-D3 生产/smoke 输入、manifest | 输入 SHA 已记录 |
| `run01_smoke/` | 312 原子、100 Ry、MAX_SCF 2 | SCF 初始化后 **ENOMEM**（mmap errno 12） |
| `run02_water_smoke/` | H₂O 周期盒、100 Ry | **10 步收敛**，E = −16.9930497949754 Ha |

**协议：** PBEsol-D3；GTH；Zr DZVP-MOLOPT-SR-GTH；C/H/O TZVP-MOLOPT-GTH；200 Ry（生产）/100 Ry（smoke）；Γ 点。

**为什么没完成：** 312 原子周期 SCF 在空闲约 6.2 GB 的笔记本上内存不足；不是输入语法或软件安装问题。生产级基准需要 ≥128 GB 内存节点（建议 32–64 核）。

**边界：** 没有晶格优化、没有 PA、没有 T1 簇 DFT、没有 UPA 相互作用；不能把 H₂O smoke 当作 MOF-808 基准。
