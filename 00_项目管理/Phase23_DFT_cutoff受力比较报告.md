# Phase 23 DFT cutoff 逐原子受力比较报告

**问题：** 250 Ry 参考几何上，更高 cutoff 是否达到冻结的受力判据？
**答案：** **尚未运行**。300 Ry 的 46 原子 `ENERGY_FORCE` 作业没有获得目标 HPC 授权，本机 6.6 GB 可用内存低于 11.9 GB 需求。本阶段完成的是**判定逻辑修复、输入审计、参考运行复核、冻结判据审计和合成正/负例测试**，状态 `NOT_RUN`。

---

## 1. 冻结判据（未修改）

| 项目 | 值 |
|---|---|
| 文件 | `00_项目管理/Phase22_force_criteria.json` |
| SHA-256 | `cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac` |
| 冻结时间 | `2026-12-10T12:36:24Z` |

| 判据 | 阈值 |
|---|---:|
| 非近零分量 RMS 相对误差 | ≤ 5% |
| 最大单分量绝对误差 | ≤ 1×10⁻⁴ Ha/bohr |
| 力分量相关系数 | ≥ 0.999 |

Phase 23 的 `phase23_force_compare.criteria_audit()` 只读打开该文件，比较 SHA 与 `EXPECTED_CRITERIA_SHA` 常量、逐项比较阈值；任何不同都会直接判 `INVALID`，不进入数值评估。审计结果写入：

`00_项目管理/Phase23_force_comparison_criteria_audit.json`

```json
{
  "sha256": "cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac",
  "sha_matches_phase23_audit_constant": true,
  "thresholds_unchanged": true,
  "problems": []
}
```

读取代码路径中没有任何写回判据文件的函数。

---

## 2. Phase 22 的必然 INVALID 缺陷与修复

### 2.1 缺陷

```python
keys = ("cutoff_Ry", "rel_cutoff_Ry", "psolver", "charge", "multiplicity", "box")
diffs = [k for k in keys if str(a.get(k)) != str(b.get(k))]
```

`cutoff_Ry` 被当作方法一致性字段。250 vs 300 Ry 的**唯一合法差异**就是 cutoff，因此 Phase 22 的实现无论数据多好都会返回：

```
METHOD_DIFFERS: ["cutoff_Ry"] → status = INVALID
```

Phase 22 的 `test_method_difference_detected` 断言了“不同 cutoff 必须被拒绝”，与项目的 cutoff 收敛任务直接冲突。Phase 22 代码与测试保持只读。

### 2.2 Phase 23 判定

`same_method_except_cutoff()` 不是再挑几个字段，而是：

1. 逐行去掉 `#` 注释与空行；
2. 去掉 `PROJECT` 行；
3. 折叠空白；
4. **只**把 `&MGRID` 内的 `CUTOFF <数值>` 替换为 `CUTOFF <CUTOFF>`；
5. 要求两份规范化文本**完全相等**；
6. 要求 `CUTOFF` 在 `&MGRID` 中恰好出现 1 次；
7. reference cutoff 必须为 250 Ry，candidate 必须属于 `{300, 350, 400}`；
8. 几何：原子数、元素顺序一致，坐标逐分量差 ≤ 1×10⁻⁹ Å。

这比字段白名单更严格：任何未被 Phase 22 检查的关键字（NGRIDS、SMEAR、OUTER_SCF、MGRID 之外的设置、KIND 顺序……）变化都会破坏文本相等。

### 2.3 额外发现：FORCES 打印块

Phase 21/22 把 `&FORCE_EVAL/&PRINT/&FORCES ON` 删除了。Phase 23 用真实 CP2K 2026.2、6 原子水二聚体实测：

| 输入 | FORCES 表 |
|---|---|
| 无打印块 | **没有**（exit 0、SCF 收敛、`PROGRAM ENDED`，但输出无 `FORCES\| Atomic forces`） |
| 有打印块 | 有，且 `FORCES\| Total atomic force` 正常 |

因此 Phase 21/22 的 force300 即使运行成功也无法做逐原子比较。Phase 23：

* 所有 `ENERGY_FORCE` 输入保留该节；
* `cutoff_rule()` 把 `CANDIDATE_FORCES_PRINT_BLOCK_MISSING` 列为 INVALID；
* 合成测试覆盖该分支。

---

## 3. 输入审计（真实文件）

| 项目 | 250 Ry 参考 | 300 Ry 候选（Phase 23 bundle） |
|---|---|---|
| 输入 | `03_UPA分子研究/Phase20_UPA_QM/forces/upa_neutral_c1_force250.inp` | `00_项目管理/Phase23_HPC_submission_bundle/inputs/force_convergence/upa_neutral_c1_force300.inp` |
| 输入 SHA-256 | `61832f9148328e881f46ca302245deca8e6e7a318381b83861b1e47a27209e0a` | 见 `job_manifest.csv`（每次构建记录） |
| 原子数 | 46 | 46 |
| 元素顺序 | 相同 | 相同（校验通过） |
| 最大坐标差 | — | **0.0 Å** |
| RUN_TYPE | ENERGY_FORCE | ENERGY_FORCE |
| XC | PBEsol + D3(BJ) | 相同 |
| 基组 | TZV2P-MOLOPT-GTH | 相同 |
| REL_CUTOFF | 80 Ry | 80 Ry |
| NGRIDS / PSOLVER / box | 4 / ANALYTIC / 30 Å | 相同 |
| 电荷 / 多重度 / SCF / SMEAR | 0 / 1 / 同 / OFF | 相同 |
| cutoff | 250 Ry | 300 Ry |
| 规范化全文 | — | **完全相等（仅 CUTOFF 不同）** |

候选输入由 `phase23_force_compare.build_candidate_input()` 从 250 Ry 输入生成：逐字节复制，只改 `&MGRID CUTOFF` 一处，并加两行说明注释；生成后立即重新解析并断言“只有 cutoff 不同”。

---

## 4. 250 Ry 参考运行复核（只读）

| 项目 | 值 |
|---|---|
| 输出 | `03_UPA分子研究/Phase20_UPA_QM/forces/upa_neutral_c1_force250.out` |
| 输出 SHA-256 | `ab932fc87954dd5d7d32a699453b8ed6289e1b51ff3b902c86c1f09ec6201548` |
| exit code | 0 |
| SCF | `*** SCF run converged in 21 steps ***` |
| 力表 | 46 原子，索引 1–46，无重复/缺失 |
| 总力 | `3.80250764E-02` |
| 总能量 | −255.642176178069661 Ha |
| 墙钟 | 506 s |
| 峰值 RSS | 8701 MB（`ps_sampling`） |
| 运行记录输入 SHA | `61832f91…09e0a`（与输入一致） |

Phase 20 的 `.resources` 没有 `output_sha256` 字段（历史记录方式）。Phase 23 **不改写**该文件，而是用冻结判据里的 `reference.output_sha256` 作为独立证据交叉校验：实际输出 SHA 必须等于 `ab932fc8…1548`，否则 `INVALID`。

`phase23_force_compare.py` 对历史参考记录的校验结果：

```json
{"reference_failures": [], "geometry_identical": true,
 "same_method_except_cutoff": true}
```

---

## 5. 强制完整性验收（每一例都检查）

1. `FORCES| Atomic forces` 存在；
2. 表头 `Atom x y z |f|` 存在；
3. 原子数等于输入原子数（本体系 46）；
4. 索引严格为 1..N；
5. 无重复、无缺失；
6. 所有分量有限；
7. 力矢量模与打印 `|f|` 一致（容差 `max(1e-9, 1e-4·|f|)`）；
8. `FORCES| Total atomic force` 存在；
9. `ENERGY| Total FORCE_EVAL ( QS ) energy [hartree]` 存在；
10. 输入与输出的 `RUN_TYPE` 都是 `ENERGY_FORCE`；
11. `PROGRAM ENDED` 存在；
12. 无 `[ABORT]` / SEGFAULT / MPI_ABORT；
13. SCF 收敛且无 `NOT converged`；
14. exit code = 0；
15. 输入 SHA 与 `.resources` 一致；
16. 输出 SHA 与 `.resources` 一致（候选必须记录；历史参考缺失时按 §4 处理）；
17. 候选 `ENERGY_FORCE` 资源字段齐全：job_id、hostname、cp2k_version、binary SHA、data dir、input/output SHA、wall、peak RSS、RSS source、allocated CPU/memory。

---

## 6. 输出内容

通过验收后写两份文件：

* 逐原子 CSV：`03_UPA分子研究/Phase23_UPA_QM/forces/force_cutoff_per_atom.csv`
  字段：`atom_index, element, Fref_{x,y,z}, Fcand_{x,y,z}, dF{x,y,z}, delta_norm, Fref_norm, Fcand_norm, reference_cutoff_Ry, candidate_cutoff_Ry`
* 汇总 JSON：`.../force_cutoff_comparison.json`
  含：最大单分量误差、RMS 分量误差、最大/ RMS 原子矢量差、分量相关系数、近零分量计数、能量差、总力、墙钟、峰值 RSS、两端 cutoff、输入/输出 SHA、判据逐项结果。

字段不写死 `F300`：同一脚本可直接用于 350/400 Ry。

**`NOT_RUN` 时不写逐原子 CSV**（测试覆盖）。

---

## 7. 测试

`07_科研代码/tests/test_phase23_force_compare.py`（29 项）：

| 类别 | 覆盖 |
|---|---|
| 方法一致性 | 250/300、250/350 通过；REL_CUTOFF、XC、D3、基组、box、PSOLVER 改变拒绝；缺 FORCES 块拒绝 |
| 几何 | 元素顺序、坐标差 |
| 力表 | 缺原子、重复索引、非有限、|f| 不一致、缺能量、缺总力 |
| 运行有效性 | 输出 SHA 缺失、SCF 失败、exit≠0、资源字段缺失 |
| 端到端 | 合成 250/300 成功 → `PASS`；1.5 倍偏差 → `FAIL`；缺输出 → `NOT_RUN` 且无 CSV；篡改判据 → `INVALID` |
| 候选生成 | 只改 cutoff、保留几何与 FORCES 块、拒绝 275 Ry |

所有合成文本带 `SYNTHETIC_TEST_ONLY`，不写入真实结果表。

---

## 8. 当前状态与后续

```json
03_UPA分子研究/Phase23_UPA_QM/forces/force_cutoff_comparison.json
status = NOT_RUN
reference_cutoff_Ry = 250, candidate_cutoff_Ry = 300
geometry_identical = true, same_method_except_cutoff = true
force_candidate.failures = ["OUTPUT_MISSING"]
```

原因：

* 本机 6.6 GB 可用 < 11.9 GB 需求；
* 无目标集群、无 allocation、无用户 HPC 授权；
* 未提交远程作业。

后续决策（判据不降）：

| 结果 | 决策 |
|---|---|
| 300 Ry PASS | 300 Ry 作为当前候选生产 cutoff |
| 300 Ry FAIL | `phase23_force_compare.py --build-candidate 350 --out ...`，或 `phase23_hpc_bundle.py --add-force-candidate 350 --prior-comparison <FAIL json>` |
| 350 Ry FAIL | 同样生成 400 Ry 输入 |
| 400 Ry 仍 FAIL | D 继续 `PARTIAL`，重新评估方法 |

`--add-force-candidate` 只在先前比较 `status = FAIL` 且新 cutoff 更高时允许，且会重新校验 bundle。

---

## 9. 不可得出的结论

* 不能把“输入已准备/方法一致性通过”写成“cutoff 已收敛”；
* 不能把 250 Ry 宣布为生产精度；
* 即使 300 Ry PASS，也只是**单一几何上的 cutoff 受力收敛**，不是基组收敛，也不是全部构象/全部体系的收敛；
* 不能用其它几何替代 Phase 20 force250 的参考几何；
* 不能在看到 300 Ry 数值后修改阈值；
* 不能用合成测试值填入真实结果表。
