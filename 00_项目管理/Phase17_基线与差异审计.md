# Phase 17｜基线与差异审计

**日期：** 2026-12-08  
**范围：** Git 基线、Phase 15/16 证据完整性、工作区、未跟踪文件、质量基线、Phase 16→17 差异  
**结论：** **Git HEAD = `origin/main` = `43e4389`；Phase 17 开始时工作区无已跟踪修改；Phase 15 214/214 匹配；Phase 16 的 154 个证据文件全部匹配（其 157 条清单中另有 3 条 doc 因 Phase 17 更新 README/AGENTS/导航而按历史快照不再匹配，属预期）；Phase 16 的原始 CIF/XYZ/mol2/prmtop/frcmod/DFT 诊断均未改变。Phase 17 新增文件均为未跟踪状态，未执行任何 Git 写操作。**

---

## 1. Git 基线

| 项 | 值 |
|---|---|
| 分支 | `main` |
| 本地 HEAD | `43e438935f94846e6056804b84556d08a03e026d` |
| `origin/main` | `43e438935f94846e6056804b84556d08a03e026d` |
| Phase 16 报告内记录 HEAD | `94e0d2bc…`（历史，不是当前 HEAD） |
| 工作区（已跟踪） | **Phase 17 开始时无修改**；交付时 README/AGENTS/导航按本阶段更新（未提交） |
| 未跟踪 | Phase 17 新增输出 + 既有 `02_GitHub工具/third_party/zeopp-lsmo/source/` |

**没有执行** `git add`、`commit`、`push`、`reset` 或强制覆盖。

### 1.1 未跟踪文件判定

| 路径 | 判定 |
|---|---|
| `02_GitHub工具/third_party/zeopp-lsmo/source/` | 既有第三方 Zeo++ 源码树；**不移动**，非 Phase 17 产物 |
| `03_UPA分子研究/Phase17_UPA_QM/` | Phase 17 交付（作业包） |
| `04_MOF_MCOF/Phase17_DFT/` | Phase 17 交付（审计/计划） |
| `04_MOF_MCOF/Phase17_T1_review_packet/` | Phase 17 交付（审计证据） |
| `05_载药计算/Phase17_UPA_Zr6_chemical_pose_set/` | Phase 17 交付（初步构型） |
| `05_载药计算/Phase17_cross_term_reference/` | Phase 17 交付（敏感性表） |
| `07_科研代码/scripts/phase17_*.py` | Phase 17 可复现代码 |

---

## 2. Phase 15 / Phase 16 证据完整性

| 清单 | 条数 | 存在且 SHA 匹配 | 缺失 | 不匹配 |
|---|---:|---:|---:|---:|
| `00_项目管理/Phase15_输入与输出SHA256.csv` | 214 | **214** | 0 | 0 |
| `00_项目管理/Phase16_新增文件SHA256.csv` | 157 | **154/157**（开始时 157/157；3 条 `doc` 为 Phase 17 更新的 README/AGENTS/导航，历史快照不匹配属预期） | 0 | 3（仅上述 doc） |

清单本身未被重写：

| 清单 | SHA-256 |
|---|---|
| Phase 15 清单 | `77ca7d95…c5ca446` |
| Phase 16 清单 | `3b40867c…560c20a` |

### 2.1 关键原始文件

| 文件 | SHA-256 |
|---|---|
| Model I CIF | `8b3974a0…8a563` |
| T1_v1 | `c1f70787…891afa6` |
| T1_v2 | `b9e54ee7…e0309f03` |
| T1_v3 | `cb367003…2c0ef74` |
| T1_BTC_edge | `9af645e7…acb1f234d` |
| UPA neutral mol2 | `d7a8a8b1…40584dd` |
| UPA neutral prmtop | `750c2208…73fffa7` |
| UPA neutral frcmod | `f16622af…77a71e` |
| UPA N9⁺ mol2 | `50405649…ec1b75` |
| UPA N9⁺ prmtop | `295455578…73ad83e` |
| UPA N9⁺ frcmod | `e80d1f64…72f904c` |
| Phase 16 D3(0) 证据 `.dftd` | `cf1aff6a…7d8b34` |

---

## 3. 质量基线（Phase 17 开始时实测）

命令（PowerShell，Python 3.12.10）：

```powershell
. .\07_科研代码\scripts\set_workspace_env.ps1
python -m unittest discover -s .\07_科研代码\tests -p "test_*.py" -v
python .\07_科研代码\scripts\check_portability.py
python .\07_科研代码\scripts\validate_workspace_navigation.py
```

| 项 | 结果 |
|---|---|
| unittest | **116 项：115 通过、1 跳过、0 失败**（开始时；Phase 17 最终 **131 项：130 通过、1 跳过、0 失败**） |
| portability | **PASS 10 / WARN 0 / FAIL 1**；FAIL = `vendor-hashes`（827 项 `__pycache__` 漂移） |
| navigation | **333 链接、0 issues、6 个 `.tmp` archive warnings** |
| absolute-paths | 168 个受维护代码/活动文档，未发现盘符绝对路径 |
| vendor-import | numpy 2.5.4、scipy 1.18.1、gemmi 0.7.5、rdkit 2026.09.1、openpyxl 3.1.5、matplotlib 3.11.1、PyMuPDF 1.28.2、mof_ibd OK |

日志：`.tmp/runs/2026-12-08/phase17/baseline/`、`.tmp/runs/2026-12-08/phase17/logs/`。

### 3.1 portability 已知 FAIL

`vendor-hashes` 的 827 项是 `python-3.12.10-site-packages` 的 `__pycache__` 字节码缓存问题（缺失/重导入哈希变化），不是科学文件损坏；Phase 14/15/16 已记录。**没有**用当前字节重写 `runtime_sha256.csv` 来“修好”检查。

---

## 4. Phase 16 → Phase 17 的主要差异

| 主题 | Phase 16 | Phase 17 |
|---|---|---|
| 甲基 H 扫描 | 六组独立、始终用 v1 评分 | **联合坐标下降，当前完整候选评分；5/5 起点收敛到 v3 角度** |
| 连接图 | 距离表含 Zr–Zr/Zr–C/Zr–H 键 | **CIF 推导显式键表；Zr–Zr 仅空间邻近；123 对重新分类** |
| 非键接触 | CSV 仅表头 | **0 严重；补齐全簇接触表；4 套半径方案敏感性** |
| T1 候选 | v3 | Phase17 联合候选（与 v3 数值等价，2.4×10⁻⁵ Å） |
| T1 审核 | 7 项 PENDING | **10 项 PENDING + 模型选择；仍无签字** |
| UPA QM | 无 | **10 个构象的 CP2K 输入（sp+opt）+ improper 协议；未执行** |
| UPA 电荷 | 根因定位 | **逐原子后果量化；路线 A/B 阻断；路线 C 完成** |
| DFT | 模板 + 诊断 | **静态一致性审计；发现盒子 30/40/45 Å 不一致；无运行时** |
| UPA–Zr6 构型 | 24 个长轴刚性放置 | **53 个化学靶向姿态（3600 尝试）；PRELIMINARY** |
| E_int | 无 | **仍无** |
| 交叉项 | LB 风险表 | **53 姿态 MM 对和敏感性；仍 `NO_GO`** |
| 测试 | 116 | **新增 Phase 17 测试（见验收）** |

---

## 5. 证据分类（本阶段新增）

| 类别 | 示例 | 位置 |
|---|---|---|
| 可复现代码 | `phase17_t1_joint_geometry_audit.py`、`phase17_t1_connectivity_audit.py`、`phase17_contact_threshold_sensitivity.py`、`phase17_t1_review_packet.py`、`phase17_upa_qm_readiness.py`、`phase17_dft_template_audit.py`、`phase17_upa_zr6_chemical_poses.py`、`phase17_cross_term_reference.py`、`phase17_io.py` | `07_科研代码/scripts/` |
| 正式审计证据 | 联合扫描、显式键表、接触表、阈值敏感性、审核表、模板审计 | `04_MOF_MCOF/Phase17_T1_review_packet/`、`04_MOF_MCOF/Phase17_DFT/` |
| 正式初步构型 | 53 个 `PRELIMINARY_GEOMETRY_ONLY` XYZ + manifest | `05_载药计算/Phase17_UPA_Zr6_chemical_pose_set/` |
| 敏感性表 | MM 对和、电荷/混合规则比较 | `05_载药计算/Phase17_cross_term_reference/` |
| 作业包（未执行） | 10 个 UPA CP2K 输入、Slurm 模板 | `03_UPA分子研究/Phase17_UPA_QM/` |
| 中间/失败产物 | 被拒绝姿态、WSL 失败探测、旧命名候选 | `.tmp/runs/2026-12-08/phase17/` |

---

## 6. P0 判定

| 项 | 判定 |
|---|---|
| Git 基线是否一致？ | **是**（HEAD = origin/main = 43e4389；无已跟踪修改） |
| Phase 15 交付物是否完整？ | **是**（214/214） |
| Phase 16 交付物是否完整？ | **是**（154/154 证据文件；3 条 doc 为 Phase17 更新，历史快照不匹配属预期） |
| 关键原始结构/拓扑是否改变？ | **否** |
| 测试基线是否清楚？ | **是**（开始 116：115/1/0；最终 131：130/1/0） |
| portability 是否通过？ | **否，已知 FAIL 1**（`__pycache__`；不重写旧哈希） |
| navigation 是否通过？ | **是**（见最终验收） |
| 是否有未处理的 Phase 16 破坏？ | **否** |
| 是否执行 Git 写操作？ | **否** |
