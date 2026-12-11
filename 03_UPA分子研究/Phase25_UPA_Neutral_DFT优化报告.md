# Phase 25 UPA Neutral DFT 优化报告

**日期：** 2026-12-11
**状态：** `WAIT_TARGET_HPC`
**一句话：** 分阶段 Neutral UPA GEO_OPT 与独立 final XYZ 证据链已实现并通过单元测试；**没有新的 UPA DFT 运行，没有收敛几何**。

---

## 1. 已有事实

| 项目 | 状态 |
|---|---|
| 46 原子 Neutral UPA 参考几何 | `03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz`（Phase 20 8 步预优化，**不是收敛结构**） |
| 收敛的 UPA 几何 | 无 |
| 四项 GEO_OPT 收敛 | 未发生 |
| 频率/Hessian | 未运行；不能证明局部极小 |
| WFN restart（UPA 46 原子） | 未验证 |

## 2. Phase 25 实现

### 2.1 分阶段输入

`phase25_build_upa_inputs.py`：

- s1…s4，每阶段默认 50 步；
- 每阶段独立 PROJECT/目录/input/output/resources/WFN/restart/trajectory；
- 下一阶段几何只来自上一阶段 `-pos-1.xyz` 的**最后一帧**；
- 输入坐标与源最后一帧差 >1×10⁻⁸ Å 即拒绝；
- 上一阶段 WFN QC 必须 `wfn_upa_verified=true` 才复制 WFN；
- s1 收敛即停止，不机械跑满 200 步。

### 2.2 收敛判据（冻结）

| 指标 | 阈值 |
|---|---:|
| MAX_DR | ≤ 3.0×10⁻³ bohr |
| RMS_DR | ≤ 1.5×10⁻³ bohr |
| MAX_FORCE | ≤ 4.5×10⁻⁴ Ha/bohr |
| RMS_FORCE | ≤ 3.0×10⁻⁴ Ha/bohr |

同时要求：exit 0、`PROGRAM ENDED`、无 abort、SCF 正向收敛、四个 CP2K flag 全 YES、46 原子、元素顺序正确、坐标有限、restart 与最终几何一致、final XYZ 是独立单帧、resources 完整、SHA 一致、target build fingerprint 一致。

### 2.3 final XYZ

`phase25_upa_geometry.py` 使用 Phase 24 已修复的严格轨迹解析，但 Phase 25 独立重开：

- input/output/resources/exit_code/trajectory/final XYZ/restart/WFN；
- 重算 SHA；
- 重算四项判据；
- `trajectory[-1]` 与 `final_converged.xyz` 最大坐标差 ≤1×10⁻⁸ Å；
- `final_xyz_sha256 ≠ trajectory_sha256`；
- 未做频率时状态为 `GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED`。

### 2.4 WFN restart

`phase25_wfn_restart_qc.py`：

- 不再接受 `--atoms`；
- 从 selected screen QC 读取 WFN 路径/SHA、trajectory、last frame；
- 阶段输入几何必须与该 last frame 一致；
- resources 分离 `input_wfn_path/sha256` 与 `output_wfn_path/sha256`；
- 只有日志出现 `Density guess: RESTART`、无 ATOMIC fallback、SCF 收敛、`PROGRAM ENDED`、exit 0，且 WFN 复制 SHA 一致，才 `WFN_UPA_VERIFIED=true`；
- 6 原子 probe 仅用于解析器标定，永远不能改变该状态。

## 3. 验收测试

`test_phase25_upa_geometry.py` 8 项：

- 最后一帧 ≠ 第 0 帧；
- 单帧 trajectory 被拒绝；
- 原子数错误被拒绝；
- evidence 通过独立重算；
- final XYZ 篡改被拒绝；
- 未收敛几何被拒绝；
- 频率永远 `UNVERIFIED`；
- 缺失 evidence 被拒绝。

`test_phase25_wfn_restart.py` 11 项：输入/输出 SHA 分离、6 原子误报、ATOMIC fallback、SCF 不收敛、非零 exit、复制 WFN 错误、源 WFN SHA、来源不属于 selected screen、输入输出同文件、输出 SHA 篡改、6 原子 probe 不能变成 UPA。

## 4. 当前结论

| 问题 | 答案 |
|---|---|
| 是否获得四项收敛的 Neutral UPA 几何？ | **否** |
| final XYZ 是否对应 trajectory 最后一帧？ | 机制已实现并测试；**没有真实 final XYZ** |
| 是否证明真实 UPA WFN 被读取？ | **否**，`WFN_UPA_VERIFIED=false` |
| 是否运行频率？ | **否** |

## 5. 不能得出的结论

- 不能把 Phase 20 8 步预优化写成收敛结构。
- 不能把 MAX_ITER 达到 20/50 写成几何收敛。
- 不能在没有频率分析时声称局部极小值。
- 不能把 6 原子 WFN 实验写成 UPA WFN 验证。
