# Phase 26 基线与 Phase 25 缺陷审计

- 阶段：Phase 26（2026-12-11）
- 唯一基线：`d9756c8e2fdb99eef1c9be9b6e179a2d949787a9`（短 SHA `d9756c8`，= `origin/main`）
- 上一阶段：Phase 25
- 工作区状态：除历史未跟踪目录 `02_GitHub工具/third_party/zeopp-lsmo/source/` 外干净；未执行 commit / push / reset
- 证据等级：本文件只记录工程缺陷与修复。Phase 26 **没有**任何 HPC、QM、载药、释放、细胞或动物结果。

## 1. 基线核验

| 项目 | 结果 |
|---|---|
| HEAD | `d9756c8e2fdb99eef1c9be9b6e179a2d949787a9` |
| origin/main | 同一 SHA |
| Phase 14–25 历史 SHA 清单 | `missing=0`；Phase 19 仍有 1 条已登记 `changed`（`test_phase19_collector.py`，历史已知）；README/AGENTS/导航的 doc snapshot 变化属于预期 |
| Phase 22/23/24/25 bundle | 四个独立验证器均 `ok=true` |
| Phase 25 测试 | 737 项（735 通过、2 跳过） |
| 本地 CP2K | 不可用于 46 原子生产（内存不足；WSL 运行环境与历史报告一致） |
| 目标 HPC / allocation / 远程授权 | **无** |
| 执行路径 | **路径 B**：完成全部工程修复与模拟调度器集成测试，不提交任何远程作业 |

### 1.1 环境注意事项（不修改 Phase 25 历史文件）

项目脚本 `set_workspace_env.ps1` 会设置 `PYTHONUTF8=1`。在本机控制台代码页下，Phase 25 的历史测试
`test_phase25_hpc_bundle.test_bundled_verifier_runs_without_the_repo` 会因为父进程用 UTF-8 解码子进程
的 GBK 输出而报 `UnicodeDecodeError`。该测试在不设置 `PYTHONUTF8` 时通过。Phase 26 的验证器全部输出
`ensure_ascii=True`，并且新测试显式指定 `encoding="utf-8"`，因此不再受该问题影响。历史 Phase 25 文件
未修改。

## 2. 缺陷总览

Phase 25 的 15 项跨模块缺陷：**P0 9 项、P1 6 项**。逐项机器可读记录见
`00_项目管理/Phase26_code_defect_audit.json`，每条包含 Phase 25 原始位置、触发条件、后果、Phase 26
修复、回归测试和当前文件 SHA-256。

| ID | 级别 | 缺陷 | Phase 26 修复 |
|---|---|---|---|
| D26-01 | P0 | runner 把 `scheduler_accounting_sha256` 与 `OMP_NUM_THREADS` 写在同一行 | 每键一行；临时文件 + 严格解析 + 原子安装 |
| D26-02 | P0 | preflight 失败仍启动 CP2K（`|| true`） | `PREFLIGHT_FAILED`，退出 20，不启动 CP2K |
| D26-03 | P0 | launcher RSS 在 subshell 中赋值，父 shell 永远拿不到 | 独立 `rss_launcher` / `rss_group` 文件；四种内存口径分离 |
| D26-04 | P0 | 默认 `PROJECT == input basename` | 唯一命名解析器；runner 用 basename，CP2K 产物用 PROJECT |
| D26-05 | P0 | 合法的输入 WFN 被旧产物规则拒绝 | 声明式 WFN allowlist + 输入归档 + SHA/名称校验 |
| D26-06 | P0 | screen QC 没有 `selected_candidate`，WFN QC 却强制读取 | 统一 `phase26_screen_qc` schema + `load_validated()` |
| D26-07 | P0 | promotion 只检查 `status == "PASS"` | 按证据类型调用独立验证器，重开原始文件并重算 |
| D26-08 | P0 | 没有独立 250 Ry run QC | `phase26_force_run_qc` 分别验证两侧，再比较 |
| D26-09 | P0 | fingerprint 可省略且模板/查找路径不一致 | bundle 内唯一权威路径；所有 46 原子 QC 强制 |
| D26-10 | P1 | 无动态作业注册，screen/continuation 永远 0 作业 | `phase26_register_jobs` + 原子 manifest/sums/log |
| D26-11 | P1 | PBS 状态依赖 token 位置，未知状态当作 inactive | 显式状态映射；未知状态 fail closed |
| D26-12 | P1 | 快速结束的作业因离开队列被当作提交失败 | submitted/accepted/visible/completed/accounting_verified |
| D26-13 | P1 | 含空格的 bundle 路径进入 `#SBATCH/#PBS` 指令 | 明确拒绝含空格的指令路径 |
| D26-14 | P1 | cutoff 比较可能信任存储的 `evaluation.pass` | 从两个 run QC 与原始输出重算；CSV 逐格核对 |
| D26-15 | P1 | 原子数可来自命令行或手写 selected 对象 | 输入 + screen QC + source final XYZ 三方独立核对 |

## 3. 修复后的强制顺序

```text
smoke_run
  -> phase26_hpc_gate smoke-qc          (job-bound, accounting verified)
  -> phase26_fingerprint freeze         (bundle 内唯一 fingerprint)
  -> promote force250_reference         (evidence = smoke_qc)
  -> force250_run
  -> phase26_force_run_qc               (250 Ry 单次运行 QC)
  -> promote force300                   (evidence = force250_run_qc)
  -> force300_run
  -> phase26_force_run_qc               (300 Ry 单次运行 QC)
  -> phase26_force_compare compare+qc  (冻结 Phase 22 判据)
  -> register optimizer_screen A–D      (cutoff QC 通过后)
  -> screen QC -> register production_s1 -> WFN QC -> s1
  -> s2..s4（上一阶段未收敛时才继续）
  -> C16 七点（仅收敛几何 + cutoff QC 通过）
```

任何一步失败都不得跳级；promotion 失败时不写入 manifest。

## 4. 未做与禁止

- 未提交任何远程作业；未获得 allocation；未运行 46 原子 DFT。
- 未生成任何 QM 能量、力、频率、E_int、BSSE、吸附自由能或湿实验数据。
- 未代签 T1 审核；未运行 UPA–Zr₆ host/guest/complex QM。
- C17 仍为 `QM_REFERENCE_PENDING_METHOD`，本阶段没有用 C16 或 C12 结果替代。
- 未修改 Phase 22 冻结判据（SHA `cff6a3b0…b64ac`），未修改 Phase 24/25 历史结果。
