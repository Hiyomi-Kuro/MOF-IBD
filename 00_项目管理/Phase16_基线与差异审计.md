# Phase 16｜基线与差异审计

**日期：** 2026-12-08  
**范围：** Git 基线、Phase 15 交付物完整性、AGENTS/README 同步、质量基线、未跟踪文件、Phase 15→16 差异  
**结论：** **仓库处于 Phase 15 交付提交，工作区无已跟踪修改；Phase 15 的 214 个登记文件 SHA-256 全部匹配；AGENTS.md 仍有 V10/92 测试的过时描述，需要明确勘误。**

---

## 1. Git 基线

| 项 | 值 |
|---|---|
| 当前分支 | `main` |
| 本地 HEAD | `94e0d2bcf746e4a13ed1f30e3094273ec96d524c` |
| `origin/main` | `94e0d2bcf746e4a13ed1f30e3094273ec96d524c` |
| HEAD 父提交 | `1d8af5215f9b21f5db48cf1ba01353bb585401e4` |
| 工作区（已跟踪） | **无修改** |
| 未跟踪 | Phase 16 新增输出；`02_GitHub工具/third_party/zeopp-lsmo/source/` |

### 1.1 关于两个 HEAD

- `1d8af52` 是 **Phase 15 执行前的父提交**，也是 Phase 15 报告内部记录的历史 HEAD；
- `94e0d2b` 是 **Phase 15 交付提交**，新增 208 个文件、+31,741/−153 行，包含 Phase 15 报告、UPA 力场、T1 v2、CP2K 诊断、RASPA 冻结等；
- 因此 `1d8af52` **不是**“最新 GitHub HEAD”，也不能用来判断 Phase 15 交付物是否完整；`94e0d2b` 才是当前基线。
- 没有发现 Phase 15 之后的新提交；`94e0d2b` 与 `origin/main` 一致。

### 1.2 未跟踪文件

| 路径 | 判定 | 处理 |
|---|---|---|
| `02_GitHub工具/third_party/zeopp-lsmo/source/` | 第三方 Zeo++ 源码树，非 Phase 16 输出，非本项目原始证据 | **不移动**；它不是本项目维护代码，可能是环境重建/参考源；记录为外部工具源 |
| Phase 16 新增文件（`00_项目管理/Phase16_*`、`03_UPA分子研究/Phase16_*`、`04_MOF_MCOF/Phase16_*`、`05_载药计算/Phase16_*`、`99_执行报告/Phase16_*`） | 本阶段交付 | 保留；待阶段结束时统一登记 SHA |

**没有执行** `git add`、`commit`、`push`、`reset` 或强制覆盖。

---

## 2. Phase 15 交付物完整性

Phase 15 的 SHA 清单：`00_项目管理/Phase15_输入与输出SHA256.csv`（214 条）。

| 检查 | 结果 |
|---|---|
| 清单条数 | 214 |
| 存在且 SHA 匹配 | **214 / 214** |
| 缺失 | 0 |
| SHA 不匹配 | 0 |

清单覆盖：Phase 15 报告、UPA 构象/力场、T1 v2、CP2K 输入/输出、RASPA 冻结输出、软件基线、门控矩阵等。Phase 15 的 `T1_v1`、`T1_v2`、原始 `mol2/frcmod/prmtop`、`frcmod`、CP2K 50/60 Ry 输出均未覆盖或重写。

**Phase 15 `__pycache__` 哈希漂移：** `check_portability.py` 的 `vendor-hashes` 仍为 FAIL（827 项），与 Phase 15 报告一致；这是 `python-3.12.10-site-packages` 的字节码缓存问题，不是科学文件损坏。**没有**用当前字节重写 `runtime_sha256.csv`。

---

## 3. AGENTS.md 与 README 同步

| 文档 | 当前状态 | 问题 | Phase 16 动作 |
|---|---|---|---|
| `README.md` | 已更新到 Phase 15（2026-12-08） | 顶部仍写“截至 Phase 15”；缺 Phase 16 入口 | 增加 Phase 16 条目；更新“截至 Phase 16” |
| `AGENTS.md` | 仍写“截至 V10”“92 项测试” | 把 V10 当当前项目状态；测试基线与实际 109 项不符 | 增加“当前阶段（Phase 16）”状态；把 V10/92 标为历史勘误；测试基线改为 109（108 过/1 跳） |
| `00_项目管理/研究资料导航_2026-10-27.md` | 已含 Phase 15 | 缺 Phase 16 入口 | 增加 Phase 16 链接块 |

**原则：** 历史 V10 内容保留，只做明确勘误；不删除旧阶段报告。

---

## 4. 质量基线（Phase 16 开始时实测）

命令（PowerShell，Python 3.12.10）：

```powershell
. .\07_科研代码\scripts\set_workspace_env.ps1
python -m unittest discover -s .\07_科研代码\tests -p "test_*.py" -v
python .\07_科研代码\scripts\check_portability.py
python .\07_科研代码\scripts\validate_workspace_navigation.py
```

| 项 | 结果 |
|---|---|
| unittest | **109 项：108 通过、1 跳过、0 失败**（14.969 s）；Phase 16 最终 **116 项（115 过/1 跳/0 失败）** |
| portability | **PASS 10 / WARN 0 / FAIL 1**；FAIL = `vendor-hashes`（827 项 `__pycache__` 漂移） |
| navigation | **Phase 16 开始 279 链接、0 issues、6 个 `.tmp` archive warnings；新增 Phase 16 链接后最终 305 链接、0 issues、6 warnings** |
| `vendor-import` | numpy 2.5.4、scipy 1.18.1、gemmi 0.7.5、rdkit 2026.09.1、openpyxl 3.1.5、matplotlib 3.11.1、PyMuPDF 1.28.2、mof_ibd OK |
| absolute-paths | 157 个受维护代码/活动文档，未发现盘符绝对路径 |

日志：`.tmp/runs/2026-12-08/phase16/baseline/`。

**与 Phase 15 的差异：** 开始时测试数 109 与 Phase 15 一致；portability 仍是 10/1；navigation 开始时 279/0/6，新增 Phase 16 链接后最终 305/0/6。Phase 16 新增 7 项证据测试，最终 116 项。没有发现 Phase 15 交付后被破坏的基线。

---

## 5. Phase 15 → Phase 16 的主要差异

| 主题 | Phase 15 | Phase 16 |
|---|---|---|
| T1 甲基 H | v2 修正到 109.47°，但扭转选择函数写反；未含 H···Zr | 发现并复现该缺陷；建立 v3（正确目标函数）；v2 保留 |
| T1 状态 | `STRUCTURE_CHEMISTRY_REVIEW_PENDING` | 仍 `PENDING`；新增 BTC-edge 可选候选（带封端假设） |
| UPA 电荷和 | 记录 0.996/0.997，归因未定 | 根因定位：sqm.out 3 位小数输出精度；BCC 增量总和 ≈0；映射 1:1 |
| C16/C17 | 三态均有警告（报告表述） | 实际 neutral/N9⁺ 有、N17⁺ 无；标记 `ATOMTYPE_UNVERIFIED`；稠合芳环对照 |
| improper | 13 个通用回退/态 | 12 通用 + 1 specific；映射到中心原子；优先 QM 项明确 |
| DFT D3 | 报告写 PBEsol-D3(BJ) | 实际为 **PBEsol-D3(0)**；`.dftd` 直接证据；模板改 D3(BJ) |
| DFT XC | 报告写 PBEsol | 实测确认；水分子显式 PBEsol 逐位复现 |
| DFT cutoff | 50/60 Ry 差 5.9 Ha | 仍为 `METHOD_DIAGNOSTIC_ONLY`；本机 50 Ry 变体 `mmap errno 12`；生产模板 250 Ry/TZV2P |
| P4 | 24 个 `INITIAL_GEOMETRY_ONLY` | 用 T1 v3 重生成 24 个 + 12 代表；仍无 E_int；`BLOCKED_BY_T1_CHEMISTRY_REVIEW` + `BLOCKED_BY_DFT_CONVERGENCE` |
| 交叉项 | 计划/未生成 | 建立 LB 候选与风险表；`NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD` |
| HPC | 建议 + 2 个 Slurm 模板 | 资源表 + 6 个 Slurm 模板（含批量）；未提交 |

---

## 6. 证据分类（本阶段新增）

| 类别 | 示例 | 位置 |
|---|---|---|
| 可复现代码 | `phase16_t1_geometry_audit.py`、`phase16_upa_parameter_audit.py`、`phase16_build_btc_edge.py`、`phase16_build_dft_templates.py` 等 | `07_科研代码/scripts/` |
| 正式审查证据 | T1 扫描/位移/几何 JSON、UPA 电荷/原子类型/improper 表、DFT 诊断输出 | `04_MOF_MCOF/Phase16_T1_review_packet/`、`03_UPA分子研究/Phase16_UPA_ForceField/`、`04_MOF_MCOF/Phase16_DFT/diagnostics/` |
| 正式报告 | Phase 16 各主题报告、门控矩阵、HPC 规划 | `00_项目管理/`、`03_UPA分子研究/`、`04_MOF_MCOF/`、`05_载药计算/` |
| 中间/失败产物 | T1 50 Ry 变体 segfault 输入/输出、靶向放置失败尝试、临时日志 | `.tmp/runs/2026-12-08/phase16/` |
| 保留的 Phase 15 原始证据 | T1_v1/v2、原始 mol2/frcmod/prmtop、CP2K 50/60 Ry 输出 | 原位，未覆盖 |

---

## 7. P0 判定

| 项 | 判定 |
|---|---|
| Git 基线是否一致？ | **是**（HEAD = origin/main = 94e0d2b；无已跟踪修改） |
| Phase 15 交付物是否完整？ | **是**（214/214 SHA 匹配） |
| AGENTS/README 是否同步？ | **否**（Phase 16 已修正 AGENTS/README/导航） |
| 测试基线是否清楚？ | **是**（109 项：108 过/1 跳/0 失败） |
| portability 是否可通过？ | **否，已知 FAIL 1**（`__pycache__`；不重写旧哈希） |
| navigation 是否可通过？ | **是**（305/0；6 个 `.tmp` warning） |
| 是否有未处理的 Phase 15 破坏？ | **否** |
| 是否执行 Git 写操作？ | **否** |
