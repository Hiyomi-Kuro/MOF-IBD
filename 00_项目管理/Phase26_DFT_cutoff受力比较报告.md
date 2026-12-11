# Phase 26 DFT cutoff 受力比较报告

- 阶段：Phase 26（2026-12-11）
- 状态：**NOT_RUN**（250/300 两侧均未在目标 HPC 运行）
- 判据：Phase 22 冻结文件，SHA `cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac`
- 证据等级：工程实现 + 合成测试；**无真实逐原子力对照**

## 1. 冻结判据（未修改）

| 指标 | 阈值 |
|---|---:|
| RMS relative error（非近零分量） | ≤ 5% |
| Maximum component error | ≤ 1×10⁻⁴ Ha/bohr |
| Force component correlation | ≥ 0.999 |

Phase 22 判据文件只读；`phase26_force_compare.py` 在运行时重算其 SHA，任何改动都会
`CRITERIA_SHA_NOT_PHASE22_FROZEN`。

## 2. 比较链路

```text
force250_run  -> phase26_force_run_qc (250)  ─┐
                                             ├─> phase26_force_compare.compare
force300_run  -> phase26_force_run_qc (300)  ─┘
                                             -> per-atom CSV
                                             -> phase26_force_compare.qc
```

`compare` 不接受准备态输入：任一侧 run QC 不是 PASS 即 `INVALID`。比较前还要求：

- 两侧几何逐坐标一致（≤1×10⁻⁹）；
- 除 `MGRID CUTOFF` 外方法文本一致（REL_CUTOFF、XC、D3、basis、box、PSOLVER、charge、multiplicity）；
- 两侧 binary/version/revision/四个 data SHA 与 cluster identity 一致；hostname 允许不同；
- 两侧各有完整 46 原子 force table。

`qc` 重新读取两个 run QC 所指向的原始输入与输出，重算三个指标，并与存储 JSON 逐项比较
（1e-12 / 1e-10 / 1e-10），同时逐格核对 per-atom CSV。任何一项不一致都失败。

## 3. 晋级顺序（未执行）

| 结果 | 下一步 |
|---|---|
| 300 Ry PASS | `optimizer_screen` |
| 300 Ry FAIL | 350 Ry |
| 350 Ry FAIL | 400 Ry |
| 400 Ry FAIL | `method_reassessment` |

`status=FAIL` 是合法的科学结论，但不能晋级；`INVALID` 表示运行或证据本身无效，必须修复后重跑。

## 4. 本阶段实际结果

- 250 Ry reference：**未运行**。
- 300 Ry candidate：**未运行**。
- 真实逐原子比较：**不存在**。
- 合成测试：`test_phase26_force300_comparison.py` 使用 250/300 合成力表，验证 PASS、250/250 拒绝、
  缺输出拒绝、指标篡改拒绝、CSV 篡改拒绝、异 build 拒绝。该合成数据不进入主登记表。

## 5. 用户 HPC 命令

```bash
python3 <repo>/07_科研代码/scripts/phase26_force_compare.py compare \
  --reference-qc qc/force250_run_qc.json \
  --candidate-qc qc/force300_run_qc.json \
  --fingerprint target_build_fingerprint.json \
  --out qc/cutoff_comparison.json --detail qc/cutoff_per_atom.csv

python3 <repo>/07_科研代码/scripts/phase26_force_compare.py qc \
  --comparison qc/cutoff_comparison.json \
  --fingerprint target_build_fingerprint.json \
  --expected-cutoff 300 --detail qc/cutoff_per_atom.csv \
  --out qc/cutoff_force_qc.json
```

## 6. 禁止

- 不得把 300 Ry 未运行写成“cutoff 已收敛”；
- 不得用总能量接近代替逐原子力比较；
- 不得为了让比较通过而修改冻结判据；
- 不得把不同 target build 的差异归因于 cutoff。
