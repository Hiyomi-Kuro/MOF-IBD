# Phase 13｜Pan 2025 MOF-808 MD 基准运行目录

**状态：** `CONDITIONAL_PASS`（TIP4P-Ew 分支）
**主报告：** [`../Phase13_Pan2025_MD基准复现.md`](../Phase13_Pan2025_MD基准复现.md)

| 子目录 | 内容 | 结果 |
|---|---|---|
| `00_inputs/` | 作者数据副本、清洗后的 pair coefficients、输入卡、校验 JSON | 输入哈希与校验见 `phase13_md_input_validation.json` |
| `run01_empty_mof/` | 空 MOF-808：298 K 70 ps；100.15 K 25 ps；诊断与派生空框架 | 100.15 K **a = 35.0820 ± 0.0227 Å** vs Pan 35.0803 Å |
| `run02_bulk_water/` | 512 TIP4P-Ew 水盒 smoke | 初始格点过密，未用于结论 |
| `run03_hydrated_mof/` | 1040 水 + MOF-808，NPT 298 K，20 ps；RDF | a = 35.2025 ± 0.0354 Å；T 298.11 K |

**关键修复（不是调参）：**
1. 空框架原始文件非中性 / 无 image flags → 从水合文件派生；
2. 水的 image flags 全 0 → `phase13_fix_small_molecule_images.py`；
3. `special_bonds amber` → 补齐作者 MBX `coul/exclude` 的 1-4 语义。

**边界：** 没有 MB-pol/MBX、没有 1–2 ns 生产长度、没有独立重复/95% CI、没有离子或 PMF。所有结果 `MODEL_ONLY`，不是实验数据。
