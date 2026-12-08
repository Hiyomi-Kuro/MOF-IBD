# Phase 17｜UPA QM 作业包（未执行）

**状态：** `QM_REFERENCE_PENDING` / `NOT_EXECUTED`

本目录包含 UPA Neutral / N9⁺ 各 5 个 MMFF94s 代表构象的 CP2K 输入与 Slurm 模板。
它**不是** QM 结果，也没有提交到任何集群。

- `conformer_manifest.csv`：构象、电荷、多重度、坐标 SHA、输入路径；
- `coordinates/`：中心化后的 XYZ；
- `inputs/`：单点 (`_sp`) 与几何优化 (`_opt`) 输入；
- `slurm/upa_conformer_jobs.slurm`：数组作业模板（未提交）；
- `improper_qm_priority.csv`：优先验证的 improper 项；
- `improper_qm_scan_protocol.md`：约束扫描协议；
- `software_probe.json`：本机软件探测结果；
- `charge_original_vs_normalized.csv`：原始与归一化电荷逐原子对照。

## 边界

- MMFF94s 构象不是 QM 构象；`_sp` 输入只用于方法学 smoke/单点；
- 生产相对能量必须来自 QM 优化 + 频率；
- 输入中的电荷/多重度已按微观态设置（Neutral 0/1，N9⁺ +1/1）；
- 没有 QM 运行时，不得填写任何“QM 能量”或“QM 验证通过”。
