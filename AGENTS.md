# AGENTS.md｜MOF_IBD 工作区规范

> 生效范围：本文件所在目录（项目根）及全部子目录，与盘符、用户名和项目文件夹名无关。任何代理在本目录执行科研、代码、资料整理或文档生成前，应先阅读本文件与根目录 README.md。更新日期：2027-01-01（Phase 39 SU-102 深度验证与口服大分子归因审计）。

## 0. 永久约束
0. **项目范围（Phase 35 起，长期有效）**：用户明确声明：不会向 MOF-IBD 项目提供湿实验数据。所有后续研究阶段不得将用户提供湿实验数据作为前置条件，不得反复要求用户补充湿实验数据。项目当前以公开文献、公开结构数据、计算建模、理论分析和可复现的软件研究为主要研究路线。湿实验结果缺失不构成当前非湿实验研究的停止条件。任何计算预测不得冒充真实实验结果。项目定位 `NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH`；A1–A8 湿实验门控保留历史状态但不再阻断计算研究；Stage 1 继续 `STAGE1_NOT_RELEASED`，且“未放行”不等于项目停止。详见 `00_项目管理/Phase35_项目范围调整与研究路线.md` 与 `Phase35_湿实验门控与计算研究范围映射.md`。
1. **真实证据优先**：不能将文献结果、理论结构、计算几何、合成测试夹具、计划中的实验写成“本项目实测”。截至 Phase 35（2026-12-14），本项目仍无载药、释放、稳定性、细胞或动物湿实验数据（实验数据 0 条，且用户已声明不会提供），也仍无任何目标 HPC 真实 QM 计算（V10 时亦无；“V10”是历史阶段，不是当前基线）。
2. **不得静默删改**：论文 PDF、CIF/CCDC 原件、原始实验数据、SDF/CSV/JSON、完整计算运行原始文件、科研源代码、配置、测试、许可证及 V6—V10 历史 SHA-256 清单应保留来源与字节。旧哈希清单是历史快照，不能因移动文件而重写。
3. **需要清理的文件或目录一律移动到项目内 `.tmp/`，禁止直接永久删除。** `.tmp` 是可恢复归档，不代表可随意清空；不得覆盖既有同名档案。不得将用户提供的未知独立证据视作缓存。
4. **移动前后查引用并校验**：检查 `src/`、`scripts/`、`tests/`、配置、README、Markdown 相对链接和历史哈希清单。若仍存在不可维护的运行依赖，暂不移动，报告原因；归档时保留旧相对路径、逐文件 SHA-256、迁移映射与恢复方法。
5. **科学结论不能因整理被修改**：V10 端基敏感性 Markdown 的 ASA/AV 列次错位仍待单独修正；V9/V10 UPA 路径状态不能擅自合并为同一结论。
6. **可移植性**：受维护代码、配置、模板与活动文档中的路径必须相对项目根解析（Python 用 `Path(__file__).resolve()`，PowerShell 用 `$PSScriptRoot`，Node 用 `import.meta.url`），不得新增盘符绝对路径、用户目录路径或 Codex 运行时缓存路径；外部工具改由命令行参数或 `MOF_IBD_*` 环境变量传入。历史日志、历史 CSV/JSON 与历史执行报告中的旧盘符路径属于来源记录，不因换机重写；新文件不得复制这种写法。

## 1. 每次任务的固定流程
1. **盘点**：读根 README、`00_项目管理/研究资料导航_2026-10-27.md`、最新 `99_执行报告/`、目标目录现有归并版与代码 README；确认输入路径、当前 Phase 36 基线（Phase 36 执行基线/Phase 35 发布提交 `5befacc`；Phase 35 执行基线/Phase 34 发布提交 `c9562b6`；Phase 34 执行基线/Phase 33 发布提交 `cde9360`；Phase 31 发布提交 `7a63176`；Phase 32/33 均已在 `cde9360` 发布；Phase 31 执行基线/Phase 30 发布提交 `d42c2ff`；Phase 30 执行基线 `a897056`、Phase 29 发布提交 `0996f35`、Phase 28 发布提交 `a897056`；Phase 28 执行基线 `4148272`、Phase 27 发布提交同为 `4148272`；Phase 26 发布提交 `782d4b7` 为历史；V10 为历史阶段）、受保护源文件。
2. **分类**：标识文件为【原始来源】【可复现代码/环境】【正式计算原始证据】【当前主报告/正式交付】【历史阶段报告】【可再生成中间物/安装缓存】。不凭文件名、时间戳或“旧”字判断可以清理。
3. **制定路径**：最终可阅读的 Markdown 只保留一个该主题主入口；新结果写到对应主题目录已有主文档或明确版本化结果，不能在根目录生成 `final2`/`新版本`/`最终最终` 等散文件。临时调试输出与下载缓存在 `.tmp/runs/YYYY-MM-DD/<任务名>/`；`90_临时文件/` 是历史兼容入口，只保留迁移说明，不再用作活动脚本输出目录。
4. **合并**：对重复的叙述性 Markdown 可建立主题归并版，注明每个来源路径、版本日期、过时观点、证据等级和当前结论。历史原文可以归并阅读，但原始科研证据不能只因摘要覆盖就移动。禁止把原始 CSV、CIF、SDF、PDF、工作簿、运行 JSON 混合改写成“合并真值”。
5. **归档**：按下面的归档规范处理确认可清理文件；先确认没有必须保留的内容，必要时保存哈希和迁移账本。不能确认安全的标为“待评估”，而非强行归档。
6. **验收**：更新导航和变更记录，检查主入口链接、保留文件存在性与哈希；涉及代码/数据路径调整须跑相关测试，需时运行全量 `python -m unittest discover -s 07_科研代码/tests -p 'test_*.py' -v` 并注明通过/失败/跳过数及基线差异。
7. **清场（.tmp 收尾，强制）**：**每次任务执行结束后**（包括只做调试、只读检查、测试、dry-run、失败尝试），必须把本次产生的中间垃圾移入 `.tmp`，不得留在根目录、`src/`、`scripts/`、`tests/`、主题目录或 `90_临时文件/`。规则：
   - 运行日志、临时导出、下载/抓取缓存、调试脚本、测试输出、`__pycache__`、`.pytest_cache`、临时截图/预览 → `.tmp/runs/YYYY-MM-DD/<任务名或时间戳>/`；
   - 从正式目录撤下的文件或目录 → `.tmp/清理归档_YYYY-MM-DD/<原项目相对路径>`，并在 `00_项目管理/` 记账（逐项 UTC 时间、原相对路径、目标路径、数量/字节、SHA-256、引用评估、回滚方法）；
   - 环境快照 `07_科研代码/environments/` 内的 `__pycache__` 属于 `runtime_sha256.csv` 固定清单，不按中间垃圾处理；正式证据、正式运行原始输出、历史报告与哈希清单也不因“像中间物”而移动；
   - `.tmp` 不是自动清空的垃圾桶；不得覆盖同名档案，禁止用 `Remove-Item -Recurse`/`rm -rf` 清空。
8. **汇报**：简述新增/更新的主文件、移动数量与体量、`.tmp` 中的去向（精确到 `.tmp/runs/...` 或 `.tmp/清理归档_...`）、未迁移原因、测试结论。不要把草稿、失败尝试或 dry-run 写成已交付。

## 2. 目录职责及“先看哪里”
| 目录 | 存放内容与主入口 |
|---|---|
| `README.md` | 全项目第一入口；只保留当前状态、各主题入口、重要警告 |
| `00_项目管理/` | 研究导航、输入/补件清单、复现说明、迁移账本、审计记录 |
| `01_科研文献/`、`UPA/pdf/`、`UPA/md/` | 原始文献、题录与逐篇笔记；不擅自改动原始 PDF |
| `02_GitHub工具/` | 参考软件、仓库索引、许可证和工具评价 |
| `03_UPA分子研究/` | UPA 结构、构象、药学约束；阅读 `UPA分子研究_阶段归并版.md` |
| `04_MOF_MCOF/` | MOF 结构源、模型与孔道原始计算；阅读 `结构文件/MOF候选结构来源与化学审计_阶段归并版.md` 和 `孔道分析/MOF孔隙计算和采样复现_阶段归并版.md` |
| `05_载药计算/` | UPA–MOF 的几何与计算证据；阅读 `UPA载药计算与几何研究_阶段归并版.md` |
| `06_水凝胶/` | 藻酸盐设计、相容性、响应机制（尚非湿实验结果） |
| `07_科研代码/` | 维护的 `src/scripts/tests/configs/environments` 与可复现 `logs`；先读目录 README 与 `科研程序与数据工作流说明_阶段归并版.md` |
| `08_实验研究设计/` | SOP、预注册、计划模板/空白工作簿；先看 `UPA载药实验设计与预注册_阶段归并版.md` 和 V8 实验预注册 |
| `09_候选材料筛选/` | 材料分层证据与 GO/NO-GO；先看 `候选材料证据和GO_NO_GO_阶段归并版.md` |
| `10_最终科研成果/` | 对外主线成品；先看 `完整研究报告/阶段执行报告_归并版_截至V10.md` |
| `90_临时文件/` | 仅保留 `README.md` 迁移地图；正式证据、代码与环境均归主题目录或 `07_科研代码/` |
| `99_执行报告/` | 不可重写的历史阶段执行报告与阶段哈希快照；最新单阶段报告为 **Phase 36**（`Phase36_执行报告.md`）；Phase 35 及更早报告保留 |
| `.tmp/` | 不可逆删除前的人工可恢复归档、重复副本、下载缓存、**任务中间产物**与临时运行输出；每次任务结束必须把中间垃圾移入此处，见 §1.7 |

## 3. 文件命名与版本管理
- 一类主题一个当前主阅读入口（推荐 `<主题>_阶段归并版.md` 或 `README.md`）；更新“当前结论”“适用边界”“来源清单”，旧章节保留日期和出处。
- 数据产物以 `V<阶段>_<对象>_<算法或证据类型>_<参数/批次>.<ext>` 区分，不用“最新/终极/最终2”。计算文件写明软件版本、模型输入 SHA-256、参数、单位、运行日期与失败/阻断。
- 多次运行只能放在各自独立运行目录，保留原始输出，不能覆盖或挑选性丢弃失败记录；合成夹具命名必须包含 `SYNTHETIC_TEST_ONLY`。
- 文本归并只用于导航与研究叙述；不能合并覆盖真实数据表或改变已经冻结的研究计算证据。

## 4. 统一归档路径、账本和恢复
- 默认：`.tmp/清理归档_YYYY-MM-DD/<原项目相对路径>`。将旧 `90_临时文件/` 内容归档时，保留原层级为 `.tmp/清理归档_YYYY-MM-DD/90_临时文件/<原90相对路径>`。重复文件特例沿用 `.tmp/待清理归档_2026-10-26/<原相对路径>`。不得在原目录留另一个“备份_副本”。
- 任务中间产物默认放 `.tmp/runs/YYYY-MM-DD/<任务名或时间戳>/`；只有从正式目录撤下的文件才进 `.tmp/清理归档_YYYY-MM-DD/` 并逐项记账。
- 账本置于 `00_项目管理/`，逐项写：UTC 时间、原相对路径、目标路径、保留副本（若有）、数量/字节、SHA-256、引用评估、迁移状态、回滚方法。移动大型目录生成逐文件哈希清单。
- 优先同盘移动、哈希校验；若跨盘则先复制→逐文件验证→移动/清理原位（仅在确证后）。失败应停止、保留可恢复副本并报告。**禁止直接 `Remove-Item -Recurse`、`rm -rf` 或自动清空 `.tmp`**。
- 恢复：先检查归档目标与原路径没有冲突，核对账本 SHA，再按账本的原始相对路径移动回项目；恢复后修复链接/重跑受影响测试。
- 已执行的 2026-10-27 归档账本：`00_项目管理/清理归档操作账本_2026-10-27.csv` 和 `清理归档逐文件SHA256_2026-10-27.csv`；重复文件账本：`归档重复文件_操作账本_2026-10-26.csv`。90 目录专项使用 `00_项目管理/90临时文件归位_逐文件迁移清单_2026-10-27.csv` 和 `90临时文件归位_失败与恢复账本_2026-10-27.jsonl`。

## 5. 科研边界与交付检查
- 分清原始实验、文献、来源 CIF、理论周期模型、几何硬球筛选、质量平衡合成单测与预注册计划；不得把任一种冒充另一种。
- **Phase 32（历史阶段，保留，2026-12-12）**：以 Phase 31 发布提交 `7a63176` 为唯一基线（Phase 31 执行基线是 `d42c2ff`，不可混用）。独立审计 V8/V9r1 的统计层级与 Phase 31 样本量模型：V8 在“每区组每组 1 瓶”解释下是 RCBD（B=3、U=1），但 V8 与 V9r1 在 U=1/U≥2（C-01）及三材料是否共享区组（C-02）上冲突，均 `PENDING_DESIGN_APPROVAL`。确认 Phase 31 `variance_of_mean` 对单组均值代数正确，但 `units_for_effect` 对 RCBD 不适用（忽略区组主效应抵消、忽略 t、无交互/多重比较）；B=3 df=2 时正态近似严重低估 n。新增 `units_for_blocked_effect`/`units_for_blocked_precision`、t 分位数、三个误差项（配对/合并批内/交互作误差）、Bonferroni、材料批次失败关闭与 CLI `--design`；旧 API 保留为 `INDEPENDENT_GROUPS` 专用。**真实 CV/Δ/交互 SD 仍为空；最终 n 仍 `PENDING_DESIGN_APPROVAL`；未启动湿实验、未提交远程作业、未改 HPC bundle。** 测试 978 项（976 通过、2 跳过）。门控 A=`PENDING_USER_INPUT`、B=`PENDING_METHOD_VALIDATION`、C=`DESIGN_ONLY`、D=`PENDING_MATERIAL_BATCH`、E=`PENDING_METHOD_VALIDATION`、F=`PARTIAL`、G=`STAGE1_NOT_RELEASED`、H/I=`NOT_RUN`、J=`BLOCKED_EXTERNAL_PREREQUISITE`；总体 `PREPARATION_ONLY`。**禁止**：把正态近似/模拟写成正式把握度证明；把 3 个工艺区组写成 3 个材料批次；把 `sd_between_batches` 当纯区组方差分量；在 family/Δ/误差项未冻结时冻结 n；把测试通过写成统计批准或 Stage 1 放行。
- **Phase 28（历史阶段，保留，2026-12-12）**：Phase 28 以 `4148272`（Phase 27 发布提交，= 执行时 `origin/main`）为唯一基线。修复 Phase 27 的 2 项缺陷：**F28-01** dry-run 无副作用（内存渲染；`--emit-plan` 只能写 bundle 外；`jobs/`/`runs/` 仅 `--submit` 创建；已有运行态拒绝提交）；**F28-02** 证据 JSON 兼容 UTF-8/UTF-8 BOM、SHA 按原始字节、失败返回稳定原因（`phase28_evidence.py` + 15 个仓库级读取点；历史清单未重写、Phase 26 bundle 未改动）。新建 `Phase28_HPC_submission_bundle/`：**3 个冻结输入（与 Phase 26 逐字节相同）/ 20 个静态文件**，自带严格验证器（默认拒绝 `runs/`、`jobs/`、`qc/`、`__pycache__/`）、独立 manifest、两次渲染一致的 Slurm/PBS 脚本、job-bound preflight、资源解析、单帧提取与调度器 accounting；独立验证 `ok=true`、`problems=[]`。测试 **915 项（913 通过、2 跳过）**，Phase 28 新增 53 项。**目标 HPC、allocation、CP2K binary/data 与用户作业级授权仍全部缺失；未提交任何作业、未冻结 fingerprint、未运行 250/300 Ry、未产生 cutoff QC 或 `PHASE28_UPA_OPTIMIZER_SCREEN_READY`。** 状态 `BLOCKED_EXTERNAL_PREREQUISITE`；门控 A=`BLOCKED`、B/C/D=`PARTIAL`、E1=`PASS`、E2=`NOT_VERIFIED`、F=`BLOCKED`、G/H=`NO_GO`；总体 `CONDITIONAL_GO`。**禁止**：把工程 PASS 写成科研 PASS；把本机 dry-run/合成测试当目标集群证据；手写或冻结 fingerprint；在 cutoff QC 未通过时宣布筛选准入；把 `--allow-runtime` 审计副本重新发布。
- **Phase 26（历史阶段，保留，2026-12-11）**：Phase 26 以 `d9756c8` 为唯一基线（`e0f497f` 是 Phase 25 历史基线）。修复 Phase 25 的 **15 项跨模块缺陷**（P0 9 / P1 6）：runner 资源字段拼接、preflight 失败仍启动 CP2K、launcher RSS 丢失、PROJECT 与输入 basename 混用、合法输入 WFN 被旧产物规则拒绝、screen QC 无 `selected_candidate`、promotion 只信任 `PASS`、无独立 250 Ry run QC、fingerprint 可省略/路径分裂、无动态作业注册、PBS 状态解析、快速结束作业、指令路径空格、cutoff 比较信任存储结果、原子数来自命令行。新建 `Phase26_HPC_submission_bundle/`：**3 输入 / 19 个静态文件（含 SHA256SUMS.csv）**，bundle 内自带 `phase26_verify_bundle.py` 及命名/资源/preflight/runner/单帧/调度器/提交器模块，独立验证 `ok=true`；`phase26_promote.py` 按证据类型调用独立验证器并原子写 manifest；`phase26_register_jobs.py` 支持四种优化器、s1–s4 与 C16 动态注册。测试 **862 项（860 通过、2 跳过）**。**无目标 HPC、无 allocation、无远程授权，未提交任何作业；仍无 250/300 Ry 真实力、无优化器筛选、无收敛 UPA 几何、无 UPA WFN 验证、无 C16/C17 QM 能量、无 E_int/BSSE、无 T1 签字、无湿实验。** 状态 `READY_FOR_USER_HPC`；门控 A=`BLOCKED`、B/C/D=`PARTIAL`、E1=`PASS`、E2=`NOT_VERIFIED`、F=`BLOCKED`、G/H=`NO_GO`；总体 `CONDITIONAL_GO`。
- **Phase 25（历史阶段，保留）**：Phase 25 以 `e0f497f` 为唯一基线（`622c550` 是 Phase 24 历史基线）。审计并修复 Phase 24 HPC bundle 与证据门控的 **22 项缺陷**（P0 19 / P1 3）：bundle 内缺验证器导致 `--submit` 必然 `ModuleNotFoundError`、Slurm/PBS 相对路径、run_dir/输出目录未创建、登录节点 hostname 与计算节点比较、不同 build 无法晋级、无 250 Ry reference 作业、rerun 校验不足、逐原子 CSV 使用历史 reference、WFN 输入/输出 SHA 混淆、`--atoms` 当结构证据、WFN 来源未绑定 screen、旧产物前缀错误、`final_xyz_sha256` 语义错误、PBS `C` 当 active、参数未 quote、进程组 VmHWM 冒充峰值、preflight 无作业身份、`approved_by` 自由文本等价性。新建 `Phase25_HPC_submission_bundle/`：**3 输入 / 16 个 SHA 登记文件（另含 SHA256SUMS.csv），bundle 内自带 `phase25_verify_bundle.py`**，独立验证 PASS；新增 `force250_reference`；preflight 在作业内生成并绑定 `scheduler_job_id`；`target_build_fingerprint` 只比较 cluster identity/binary/version/revision/data SHA，不比较 hostname；提交器 argv + `shell=False`、绝对路径、`shlex.quote`、提交后轮询确认 job id、失败 fail closed；PBS `-v` 只传标量；46 原子默认并发 1。`phase25_force_compare.py` 强制真实 250 Ry rerun 且 CSV 同源；`phase25_wfn_restart_qc.py` 删除 `--atoms`，分离输入/输出 WFN SHA 并绑定 selected screen QC。测试 **737 项（735 通过、2 跳过）**。**无目标 HPC、无 allocation、无远程授权，未提交任何作业；仍无 250/300 Ry 真实力、无优化器筛选、无收敛 UPA 几何、无 UPA WFN 验证、无 C16/C17 QM 能量、无 E_int/BSSE、无 T1 签字、无湿实验。** 状态 `READY_FOR_USER_HPC`；门控 A=`BLOCKED`、B/C/D=`PARTIAL`、E1=`PASS`、E2=`NOT_VERIFIED`、F=`BLOCKED`、G/H=`NO_GO`；总体 `CONDITIONAL_GO`。
- **Phase 24（历史阶段，保留）**：Phase 24 以 `622c550` 为唯一基线（`4a8504b` 是 Phase 23 历史基线）。审计并修复 Phase 23 的 **15 项缺陷**（critical 10 / high 5），核心是 `geometry_evidence.final_xyz` 指向完整 trajectory 而 C16 读第 0 帧：新建 `phase24_upa_geometry.py` 做严格轨迹解析与单帧提取（与最后一帧 ≤1×10⁻⁸ Å）、独立 SHA 与坐标摘要，`validate_evidence()` 重开全部引用文件并重算四项判据。新建 `phase24_hpc_gate/bundle/verify_bundle/submit`：scope 由 `preflight.json` + 调度器运行记录推导（**无 `--scope`**）、promotion 按作业（manifest 原子写、日志只追加，300 Ry READY 不阻断 350 Ry）、提交器 argv + `shell=False` + 真实 `squeue/qstat` 轮询 + fail closed、46 原子默认并发 1、MPI 内存按 sacct/cgroup/进程树/launcher 四级口径。`Phase24_HPC_submission_bundle/` 为 2 输入 / 13 静态文件，独立验证 PASS，**未提交任何远程作业**。`phase24_force_compare.py` 从原始文件重算并要求同 build 的 250 Ry 重跑（历史 250 Ry 无 binary/data 指纹）。`phase24_wfn_restart_qc.py` 用 **6 次真实 CP2K 2026.2 运行**标定 WFN 读取判据（成功 SCF 1 步 vs 回退 11 步；损坏 WFN exit 2），解析器自测 6/6 PASS，但 `WFN_UPA_VERIFIED=false`。C16 只接受单帧收敛几何 + 一致 cutoff，当前 `WAIT_GEOMETRY`；C17 仍 `QM_REFERENCE_PENDING_METHOD`。**300 Ry 仍未运行（本机空闲 5.8 GB / WSL 2.63 GB < 11.9 GB；无 HPC 授权）；仍无收敛 UPA 几何、无 C16/C17 QM 能量、无 UPA WFN 读取验证、无 E_int/BSSE、无 T1 签字、无湿实验。** 测试 **642 项（640 通过、2 跳过）**；门控 A=`BLOCKED`、B/C/D=`PARTIAL`、E1=`PASS`、E2=`NOT_VERIFIED`、F=`BLOCKED`、G/H=`NO_GO`；总体 `CONDITIONAL_GO`。
- **Phase 22（历史阶段，保留）**：Phase 22 以 `15de070` 为唯一基线。修复 Phase 21 HPC bundle 的 24 行 manifest / 26 个 `.inp` 不一致（`upa_fire.inp`、`upa_fire2.inp` 为未清理 orphan），新建 `Phase22_HPC_submission_bundle/`（19 输入 / 30 静态文件，manifest 与 SHA 一一对应，独立验证 PASS，提交脚本默认 dry-run、只认 READY、无 glob，**未提交任何远程作业**）。用真实 prmtop 按 Amber 规范（第 4 原子为负 = improper，中心 = 第 3 原子）重建 improper 顺序：C16=`24/26/25/46`（可刚性扫描）、C17=`22/25/26/27`、C12=`20/27/19/18`（后两者为环闭合，不可单原子旋转）；Phase 21 的 13 个 fused-ring 输入中 12 个非零点破坏键长（最大 0.458 Å），全部 `INVALID_GEOMETRY_PENDING_REBUILD`。冻结 250/300 Ry 受力判据（RMS 相对 ≤5%、最大分量 ≤1×10⁻⁴ Ha/bohr、相关 ≥0.999），但 **300 Ry 因本机 6.3 GB 可用 < 11.9 GB 需求而未运行**。生成 4 个 Neutral UPA 20 步优化器输入（只改优化器）并因资源闸门拒绝运行。9 原子乙酰胺 K=10/K=20 restraint 本机验证；K=200 仍不得用于 UPA。**仍无收敛的 UPA DFT 几何、无 C16/C17 QM 能量、无 UPA WFN 续算验证、无 E_int/BSSE、无 T1 签字、无湿实验。** 门控 A=`BLOCKED`、B/C/D=`PARTIAL`、E=`PASS`（作业包层）、F=`BLOCKED`、G/H=`NO_GO`；总体 `CONDITIONAL_GO`。
- **Phase 16/17 状态（历史阶段，保留）**：T1_v3/Phase 17 联合候选通过几何审计但无人工签字；UPA GAFF2/AM1-BCC `PARTIAL`（电荷和 0.996/0.997 根因为 sqm 3 位小数；C16/C17 `ATOMTYPE_UNVERIFIED`；12/13 improper 通用回退）；Phase 15 T1 DFT 实际为 **PBEsol-D3(0)**，50/60 Ry 差 5.909 Ha；Phase 17 有 53 个初步姿态、10 个 UPA CP2K 输入，但无 QM 运行时；UPA–Zr6 无 E_int；交叉项 `NO_GO`。
- **V10 历史结论（保留，不是当前状态）**：V10 的 15/18 个 MOF-808 pristine 理论模型通过 Zeo++ 模型层孔道计算，另外 3 个结构门控阻断；7 个代表模型的 UPA 几何不是载药/扩散/动物证据。
- 每轮收工确保根 README “从这里开始阅读”仍可打开；当前主报告能够追溯数据、脚本、原件。任何清理若影响复现必须先修复，不能用“已归并”作为丢失原件的借口。
- 每轮收工运行 `python 07_科研代码/scripts/check_portability.py` 与 `python 07_科研代码/scripts/validate_workspace_navigation.py`，两者应以退出码 0 结束（`.tmp` 中允许 warning）；涉及 Python/数据路径调整时再跑全量 unittest 并记录通过/失败/跳过数。

## 6. 跨电脑复制与可移植性
- **主入口**：`00_项目管理/跨电脑复制与环境重建说明.md`。复制、目标机要求、依赖范围、故障排查与历史绝对路径边界均以该说明为准。
- **运行环境**：目标机只需 Windows x64 与 `PATH` 上的 64 位 Python 3.12.x；项目自带科学包快照与 Zeo++/Cygwin 运行时，不需要 pip、Conda、Cygwin 或管理员权限。旧版 Cygwin 编译器（`legacy-cygwin-runtime/`，约 825 MB）仅在重建 Zeo++ 时需要，可用复制脚本的 `-ExcludeLegacyToolchain` 排除。
- **复制方式**：优先 `07_科研代码/scripts/copy_project.ps1`（内部执行 `robocopy /E /XJ` 并自检）；手动复制也必须带 `/XJ`。根目录与 `scripts/stage5_artifact_build/` 下的 `node_modules` 是 Codex 缓存 junction，不属于可移植内容，不得跟随复制。
- **复制后验收**：依次运行 `. .\07_科研代码\scripts\set_workspace_env.ps1`、`python .\07_科研代码\scripts\check_portability.py`、全量 `unittest` 和 `validate_workspace_navigation.py`；基线为 **996 项测试（994 通过、2 跳过；Phase 35 未改核心库，仍为 996；Phase 34 新增 3 项回收校正来源失败关闭测试；Phase 33 的 993 项 = 991 通过 + 2 跳过，含 15 项精确非中心 t 功效/认证测试；Phase 32 的 978 项 = 976 通过 + 2 跳过，含 22 项随机区组/样本量模型测试；Phase 31 的 956 项 = 954 通过 + 2 跳过，含 41 项数据契约/统计单位/回收校正/样本量测试；Phase 28 的 915 项 = 913 通过 + 2 跳过；Phase 29/30 未新增测试）**；Phase 26 的 862 项、Phase 25 的 737 项、Phase 24 的 642 项、Phase 23 的 509 项、Phase 22 的 406 项、Phase 21 的 342 项、Phase 20 的 265 项、Phase 14/15/16/17/18/19 的 92/109/116/131/152/206 项是历史基线，不再作为当前验收数。若 PowerShell 禁止运行脚本，先执行 `Set-ExecutionPolicy -Scope Process Bypass -Force`（仅当前窗口）。若 `python` 解析到 3.8，必须改用 `py -3.12` 并手工设置 `PYTHONPATH`，见 `00_项目管理/Phase19_QM运行时与资源报告.md` §5。注意：本机设置 `PYTHONUTF8=1` 时，Phase 25 的历史子进程测试可能因控制台编码报错；不设置该变量时全量通过，Phase 26/28 验证器已强制 ASCII 输出。
- **历史路径**：历史 `logs/`、`04_MOF_MCOF/` 与 `99_执行报告/` 中的旧盘符路径是当时来源记录，不重写；新生成内容必须使用相对路径。依赖 `@oai/artifact-tool` 的历史 `.mjs` 工作簿 builder 在非 Codex 环境通常不可用，工作簿成品已保留，重建不是复现科学结论的必要步骤。
- **双平台（2027-01-01 起）**：Windows 11 继续使用项目内 Python 3.12 快照与 `zeopp-lsmo-cygwin/runtime/network.exe`；Ubuntu/Linux 使用 `bash 07_科研代码/scripts/setup_linux_env.sh` 建立 `.venv` 并按锁定 requirements 安装依赖，同时从固定 commit 构建原生 Zeo++（产物在忽略的上游源码目录，不写入 Windows runtime）。`07_科研代码/src/mof_ibd/zeopp_runtime.py` 按平台解析 Zeo++，可用 `MOF_IBD_ZEOOP_BINARY` 覆盖；`check_portability.py` 按平台核验。Windows 快照、Cygwin runtime 与 `.tmp` 历史归档按设计不入 Git，不得伪造或把未恢复的 runtime 说成已恢复。

## 7. 当前阶段状态（Phase 39，2027-01-01）

### Phase 39（当前阶段）

- **Phase 39 主报告**：`99_执行报告/Phase39_执行报告.md`；研究问题与路线见 `00_项目管理/Phase39_研究问题与执行路线.md`；两条主线审计见 `04_MOF_MCOF/Phase39_SU-102口服可行性与机制归因审计.md`、`05_载药计算/Phase39_MOF口服大分子递送架构与归因审计.md`；决策见 `09_候选材料筛选/Phase39_两条主线比较与GO_NO_GO决策.md`；结构化数据见 `01_科研文献/Phase39_核心文献增量证据登记表.csv`、`09_候选材料筛选/Phase39_SU-102关键门控矩阵.csv`、`09_候选材料筛选/Phase39_大分子递送归因矩阵.csv`、`09_候选材料筛选/Phase39_剂量与金属暴露边界.csv`、`09_候选材料筛选/Phase39_大分子质量平衡审计.csv`。
- **唯一基线**：HEAD=`origin/main`=远程 `main`=`55489a4daa53bbf6e1b745f2659b666d82f9b812`（Phase 38 记录提交）。Phase 38 已提交并推送；本阶段按用户明确授权 commit/push。
- **核心结论**：A SU-102 已发表结构真实（`R-3c`/`pts`/孤立 `ZrO8`/12 Å；CCDC 2167934 元数据），但官方 CIF 未取得（交互验证）、无本地 CIF；2025 两次 1 天 1 M 盐交换近完全去 DMA（Na 98.25%/K 98.95%/Mg 95.7%，残余 0.005–0.086 DMA/Zr，仍非绝对 DMA-free）；pH 1.2–1.5 NR、pH 0 解体、pH 2 PXRD 部分保留；水热后 PXRD 保留而 BET 472→361 m²/g（PXRD≠孔隙完整）；Zr 浸出 NR、无口服 Zr 限值；残余 DMA/NDMA 风险需规格化；EA 释放/活性未证；M3 仅阳离子交换材料功能。→ A = **`HOLD_UNVERIFIED`**，退出并行口服材料主线，仅保留窄结构/阳离子交换储备。E 四篇口服大分子研究（Cui 2025/Wu 2023/Chen 2026/Gao 2022）均未证明 MOF 必要性：大分子不能入孔（表面吸附/原位包埋/外壳包覆）；仅 Cui 有 XRD/BET；四篇缺 LC/完整质量平衡/物理混合与多数壳-only；Zr/Zn/Ca 浸出 NR；Chen Mn 投料上界对应成人 62.2 mg Mn/day（IOM UL 11 mg/day 的 566%、EFSA 安全摄入 8 mg/day 的 778%），当前形式 `NO_GO`；Cui 无 siNC（Phase38 错标已更正，降为 M2）；Gao 文章号 20:404；UiO-66-NH₂@siRNA/EV 研究价值最高但须先修 200 nmol 剂量/LC/siNC/Zr。→ E 仅作 **`CONDITIONAL_GO`** 的“载体必要性/质量平衡/金属安全”归因程序；两条主线收敛为 E；不输出统一 TOP1；Mn-ZIF/mAb 当前形式 `NO_GO`；实验数据 0 条；Stage 1 `STAGE1_NOT_RELEASED`；总体 `NON_WETLAB_RESEARCH_ONLY`。
- **新增计算**：`07_科研代码/scripts/phase39_deep_audit.py`（标准库，C1–C10；输出 `.tmp/runs/2027-01-01/phase39/outputs_final/`）；新增测试 `07_科研代码/tests/test_phase39_deep_audit.py`。
- **禁止（Phase 39 追加）**：把已发表结构参数写成项目 CIF 独立精算；伪造/重建 CIF；把 pH 2 或 pH 0/3 插值成 pH 1.2 结论；把 PXRD 保留写成全部结构位点完整；把近完全交换写成绝对 DMA-free/无亚硝化风险；编造 Zr 口服限值；把文献 SU-101/游离 EA 数据写成 SU-102 数据；把 SU-102 写成已有口服 IBD 证据；把表面吸附/原位包埋/EV/壳包覆写成 MOF 孔内载药；把 siRNA/抗体 TNF 靶点 M3 写成 MOF 载体必要性；把 EE 当质量回收率；把 `FEED_STOICHIOMETRY`/`MODEL_ASSUMPTION` 当实测；把 Mn-ZIF 当前形式写成安全；把 E 的 `CONDITIONAL_GO` 写成材料推荐；改写 Phase 38 历史文件或历史 SHA 台账；未经授权 commit/push。

### Phase 38（历史阶段，保留）

- **Phase 38 主报告**：`99_执行报告/Phase38_执行报告.md`；研究问题与路线见 `00_项目管理/Phase38_六类候选方向研究问题与执行路线.md`；六份方向审计在 `04_MOF_MCOF/Phase38_Zr-鞣花酸MOF证据审计.md`、`04_MOF_MCOF/Phase38_Ce-鞣花酸MOF证据审计.md`、`04_MOF_MCOF/Phase38_Se-Se响应结构证据审计.md`、`04_MOF_MCOF/Phase38_偶氮低氧响应结构证据审计.md`、`05_载药计算/Phase38_MOF载药体系证据审计.md`、`06_水凝胶/Phase38_MOF-水凝胶复合体系证据审计.md`；筛选见 `09_候选材料筛选/Phase38_六类方向比较矩阵.csv`、`Phase38_六类方向权重敏感性.csv`、`Phase38_六类方向优先级与GO_NO_GO决策.md`；文献见 `01_科研文献/Phase38_候选方向文献证据登记表.csv`。
- **唯一基线**：HEAD=`origin/main`=远程 `main`=`18d054514064e2c28d23d9e0af5e2bcf25ae0494`。Phase 37 已完成；2026-12-22 鞣花酸初筛已提交（`3b8897f`）；本阶段未 commit/push。
- **六类结论**：A SU-102 是真实 Zr-ellagate MOF（`R-3c`/`pts`/`ZrO8`/12 Å；EA 是框架配体；pH 3–12/PBS 稳定；pH 1.2/Zr 浸出/DMA/EA 释放/活性保留为缺口）→ `CONDITIONAL_GO` 主要方向 1；B 无 Ce-ellagate MOF 结构（Ce-MOF@PSS 是 PTA+灌肠；Ce-TA/Ce-rutin 是 CP；CeO₂-EA 是纳米粒）→ `HOLD_UNVERIFIED`；C 无 Se–Se 框架 MOF（非 MOF Se–Se 有 IBD 前临床；PCN(Fe)+PEG-Se-Se-PEG 是涂层；Se 安全窗/GSH 背景未解）→ `HOLD_UNVERIFIED`；D Azo-MOF 真实（Zn₃(L)₃(O)₂；19.3 Å/BET 594/6-MP 14.7%/EE 83%/GI 漏 <5%/91.3% 释放）但“低氧”未用 O₂ 控制、pH 7.4 坍塌、Zn 约 38.9 mg/day 近 UL、6-MP 窄窗 → `CONDITIONAL_GO` 储备（重新分类为细菌偶氮还原酶/pH；**真正 O₂ 传感器子命题 NO_GO**）；E MOF 载药有多项口服 IBD 证据，siRNA/抗体 M3，但质量平衡/归因/浸出缺失，5-ASA 2.4 g/day 需 8–20 g 载体，UPA/MOF-808 仅几何且 Zr 25–90 mg/day 情景 → `CONDITIONAL_GO` 主要方向 2（收窄为口服大分子载荷归因/质量平衡）；F MOF–水凝胶无 2×2、滞留≠局部暴露、水凝胶稀释/金属负担/可能阻碍释放 → `CONDITIONAL_GO` 储备。
- **不输出跨架构 TOP1**；按赛道：T1 A>B；T2 D≥C（创新优先 C/D 持平）；T3 E>F。**实验数据 0 条；Stage 1 `STAGE1_NOT_RELEASED`；总体 `NON_WETLAB_RESEARCH_ONLY`。**
- **新增计算**：`07_科研代码/scripts/phase38_candidate_direction_audit.py`（标准库，C1–C8；输出 `.tmp/runs/2027-01-01/phase38_candidate_directions/outputs_final/`）；新增测试 `07_科研代码/tests/test_phase38_candidate_audit.py`。
- **禁止（Phase 38 追加）**：把文献数值写成项目实测；把 SU-102 写成已有口服 IBD 证据；把 Ce-MOF@PSS/Ce 纳米酶当作 Ce-ellagate MOF；把 Se–Se 涂层/掺杂/非 MOF 写成 Se–Se 框架 MOF；把 Azo-MOF 的还原剂/微粒体释放写成真正低氧/O₂ 响应；把 pH 7.4 框架坍塌忽略；把“高载药量/释放”写成疗效或框架完整；把 UPA@MOF-808 默认化；把水凝胶滞留等同于局部暴露/机制创新；把 `MODEL_ASSUMPTION` 当实验结论；未经授权 commit/push。

### Phase 37（历史阶段，保留）

- **Phase 37 主报告**：`99_执行报告/Phase37_执行报告.md`；研究问题与路线见 `00_项目管理/Phase37_研究问题与执行路线.md`；三条主线见 `04_MOF_MCOF/Phase37_HUR-H2S化学机制与容量边界.md`、`04_MOF_MCOF/Phase37_CD-MOF相态配方匹配与GI稳定性.md`、`04_MOF_MCOF/Phase37_CUR-Zn框架身份与框架化增益审计.md`；筛选见 `09_候选材料筛选/Phase37_机制驱动MOF候选筛选主报告.md`、`Phase37_机制材料匹配矩阵.csv`、`Phase37_机制因果证据与反证矩阵.csv`、`Phase37_Phase36评分复核.csv`。
- **唯一基线**：HEAD=`origin/main`=远程 `main`=`0fee90419ea4088a94b56c0f73cc4aa7fc6a2c56`（Phase 36 发布提交）。Phase 36 新增 10/10、修改 4/4 SHA 一致。工作区除受保护 Zeo++ 源码树外无未知改动。
- **路线**：`IBD_MECHANISM_DRIVEN_MOF_MATCHING_AND_DEEP_CANDIDATE_SCREENING`；未启动湿实验、未提交远程 HPC 作业、未修改 CIF、未做孔道/DFT/MD。
- **HUR/H₂S（C03）**：Cu 不在 UiO-66 节点上；CR 为独立 Cu 纳米组分；XPS 932.45 eV 更接近 Cu(I)，价态待 XANES；按论文 3 mM Na₂S/160 µg/mL/31.92% 残余反算，1:1 Cu:S 需约 **81 wt% Cu**，故 31.92% 不能直接换算容量；Cu 负载/浸出未测；机制仍 M2（无供体救援/合成酶阻断）；容量与 Cu 风险是决定性问题。
- **CD-MOF（C01/C02）**：C01 的 DCM 3 d 是已知 α→ε 触发；C01 的 6 个 XRD 峰仅 4 个在 ε/ε·tol ±0.2° 内匹配，5.8°/8.2° 无 CCDC 解释；三份 CCDC 均有部分占位/SQUEEZE，**不能用于定量孔计算**；C02 是碳酸酯交联 + 壳聚糖/HAS，交联后结晶性/孔容未证；两篇口服保护主要来自外层；C02 有 HA 竞争受体阻断（更正 Phase 36 的 "receptor blockade absent"）。
- **CUR-Zn（C07）**：PXRD 与 CCDC 1039284（medi-MOF-1）同构，但孔容 6.709/8.091 cm³/g 与 BET 1635/1959 m²/g 内部矛盾（几何约束应约 8132/8517 m²/g；孔容为母相约 20–24 倍）；无元素分析/ICP；L1 是否在框架内未证；分类 **`ISOSTRUCTURAL_CRYSTALLINE_FRAMEWORK_POROSITY_UNVERIFIED`**；Zn 剂量估算接近/超过 UL；`CONDITIONAL_GO` + 身份/孔隙 HOLD。
- **TNF-α 基准（C05/C04/C08）**：M3 是靶点因果，不是材料优越；载体归因、金属释放、放大/批次仍是短板；C08 的包覆层对照最好，但 Mn 未定量；C05/C04 的载体贡献未拆。
- **ROS/RNS 储备**：C11 Ru、C12 V、C13 Pt/Mn、C10 Ce；无失活对照/•OH 选择性/金属归趋；C13/C10 `NO_GO_FOR_ORAL`（i.p./灌肠）；C11 `HOLD`、C12 `HOLD_UNVERIFIED`。
- **Phase 36 评分复核**：12 项问题，含 NR 当 0、B3/B4/B5 重复计分、B6 常数、C07 TIER_A 与身份门控冲突、C02 flag 事实错误、途径/证据混淆、分母漂移、50/50 权重任意、纳米酶 T4 cargo 误用。**不输出统一 TOP1**；按赛道给出 `CONDITIONAL_GO`/`HOLD_UNVERIFIED`/`NO_GO_FOR_ORAL`。
- **定位**：`MOF808=CONDITIONAL_CANDIDATE`（仅保留节点级 Cu 负载假设，不进短名单）；`CD_MOF=LITERATURE_SUPPORTED_CARRIER_CANDIDATE`（配方）/`HOLD_UNVERIFIED`（孔道）；`CUR_ZN_MOF=BIOACTIVE_FRAMEWORK_CANDIDATE`（身份/孔隙 HOLD）；`NANOZYME_MOF=MECHANISTIC_RESERVE`。
- **测试**：**996 项（994 通过、2 跳过）**，与 Phase 36 基线一致；本阶段新增 1 个独立计算脚本，不改核心库。portability 与导航结果见执行报告。测试通过不等于科研结论通过。
- **总门控**：A=`PENDING_USER_INPUT`、B=`PENDING_METHOD_VALIDATION`、C=`DESIGN_ONLY`、D=`PENDING_MATERIAL_BATCH`、E=`PENDING_METHOD_VALIDATION`、F=`PARTIAL`、G=`STAGE1_NOT_RELEASED`、H=`NOT_RUN`、I=`NOT_RUN`、J=`BLOCKED_EXTERNAL_PREREQUISITE`；总体 `NON_WETLAB_RESEARCH_ONLY`；**实验数据 0 条**。
- **禁止（Phase 37 追加）**：把 Cu 写成 UiO-66 金属节点；把 31.92% 直接换算为 mmol/g 容量；在无 Cu 负载/浸出时声称 HUR 安全或高容量；把 CCDC 1967053/54/55 当作 C01/C02 的真实结构或用于定量孔计算；把 C01 写成纯 α 相；把 C02 交联 CMOF 当作原始 CD-MOF；把 CUR-MOF 写成 `CONFIRMED_3D_POROUS_FRAMEWORK`；在无 NMR/元素分析时声称 L1 进入框架；把 TNF-α 的 M3 写成材料最优；输出统一 TOP1；用 16S/标志物恢复写成菌群/屏障因果。

### Phase 36（历史阶段，保留）

- **Phase 36 主报告**：`99_执行报告/Phase36_执行报告.md`；文献逐篇审计见 `01_科研文献/Phase36_IBD_MOF文献逐篇审计.md`；机制登记表见 `01_科研文献/Phase36_IBD_MOF机制证据登记表.csv`；机制图谱见 `09_候选材料筛选/Phase36_IBD核心病理机制图谱.md`；架构分类见 `09_候选材料筛选/Phase36_MOF材料架构分类.md`；证据矩阵见 `09_候选材料筛选/Phase36_MOF候选材料多维证据矩阵.csv`、`Phase36_候选材料权重敏感性.csv`；决策见 `09_候选材料筛选/Phase36_MOF候选材料GO_NO_GO决策.md`；路线见 `00_项目管理/Phase36_核心研究假设与下一阶段路线.md`；SHA 见 `00_项目管理/Phase36_新增文件SHA256.csv` 与 `Phase36_修改文件SHA256.csv`。
- **唯一基线**：HEAD=`origin/main`=远程 `main`=`5befacc68fc50bed0e060a4f97206ea90c88a587`（Phase 35 发布提交）。工作区除受保护 Zeo++ 源码树外无未知改动。
- **路线**：`IBD_MECHANISM_MAPPING_AND_MOF_CANDIDATE_PRIORITIZATION`；`NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH`；未启动湿实验、未提交远程 HPC 作业、未购买试剂、未联系供应商、未改变历史计算路线。
- **文献身份核验（P1）**：23 个独立文献身份全部经 Crossref/OpenAlex 核验，`is_retracted=false`。修正 3 条实质错误：LIT-16 引用的是**勘误 DOI**（原文应为 `10.1186/s12951-025-03376-0`）、LIT-20 DOI **完全错误**（应为 `10.1186/s12951-022-01603-6`）、LIT-02 仅有 PII（应为 `10.1016/j.mtadv.2026.100790`）。**登记表与本地语料不是同一集合**：登记表覆盖 17/20 篇本地全文，漏登 Du plantaricin、Xiong 硫缩酮 COF、Pan 核黄素水凝胶 3 篇，另含 2 篇综述 + 1 篇结构稳定性研究。消除 3 组重复计数（HUR / Snap-Top / ZTGC）。
- **材料身份更正 7 处**：Chen 2025 是 **Mn-ZIF** 不是 Zr；Ru-MOF 的 DSS 模型是**口服 5 mg/kg**；Ce-MOF@PSS 是**经直肠灌肠**；BCOF 与 TCOF 是**非 MOF**；Cu₂(Olsa) 是配位聚合物。
- **机制证据等级（P2–P3）**：统一 M0–M4。**无一篇达到 M4**；最高 M3（TNF-α 轴：siRNA 敲低 EVID-07/08/13 + 抗体中和 EVID-11）。H₂S 有直接定量与组分拆分（M2+）；ROS 催化无 M3；菌群仅 M1（16S 相关性）；屏障仅 M1–M2，**`BARRIER_REPAIR` 未被证实**。
- **架构分类（P4）**：A 客体载荷、B 生物活性配体、C 催化纳米酶、D 气体清除、E 表面功能化、F MOF-水凝胶、G 非 MOF 对照。非 MOF 体系不计入 MOF 候选数量。
- **候选筛选（P5–P6）**：16 个 MOF 候选 + 5 个非 MOF 对照；双维度 13 指标序数评分，缺失值标 `NOT_REPORTED`、不赋中间分。`TIER_A` 六个（C01 γ-CD-MOF/5-ASA、C02 CMOF/Qu-TPP、C03 HUR、C04 ZTGC、C05 EVs@UiO-66、C07 CUR-MOF/L1）；`TIER_B` 七个；`TIER_C` 三个；`HOLD_UNVERIFIED` 两个（C06 Azo-MOF 金属节点、C12 MIL-47(V) 结肠途径）。
- **不输出单一 TOP1**：三情景敏感性显示 C05 稳健、C08 高度依赖权重、**MOF-808 三情景均末位**。不同架构分别成六条机制赛道短名单。
- **定位**：`MOF808=CONDITIONAL_CANDIDATE`（无直接 IBD 证据，不进短名单）；`CD_MOF=LITERATURE_SUPPORTED_CARRIER_CANDIDATE`；`CUR_ZN_MOF=BIOACTIVE_FRAMEWORK_CANDIDATE`；`NANOZYME_MOF=MECHANISTIC_CANDIDATE`。
- **下一阶段主线（P7）**：H1 H₂S/屏障（UiO-66 可拆解性）、H4 CD-MOF 相态与稳定性、H3 CUR-Zn 框架真实性；暂缓 H2 纳米酶（注射为主 + 金属安全）与 H5 水凝胶（缺 2×2 拆分）。全部为非湿实验任务，附证伪标准与停止条件。
- **UPA 定位**：不再是唯一载荷；**无任何 UPA–MOF 直接装载证据**；不自动作为第一载荷，需 Phase 37 配位可行性评估。
- **测试**：**996 项（994 通过、2 跳过）**，与 Phase 35 基线一致、无回归；本阶段未改核心代码。portability `PASS=11 WARN=0 FAIL=0`；导航 672 链接 0 issue（6 条 `.tmp` 历史 warning）。测试通过不等于科研结论通过。
- **总门控**：A=`PENDING_USER_INPUT`、B=`PENDING_METHOD_VALIDATION`、C=`DESIGN_ONLY`、D=`PENDING_MATERIAL_BATCH`、E=`PENDING_METHOD_VALIDATION`、F=`PARTIAL`、G=`STAGE1_NOT_RELEASED`、H=`NOT_RUN`、I=`NOT_RUN`、J=`BLOCKED_EXTERNAL_PREREQUISITE`；总体 `NON_WETLAB_RESEARCH_ONLY`；**实验数据 0 条**。
- **禁止（Phase 36 追加）**：把"机制图谱"写成已证实的 IBD 因果网络；把文献 M2 写成 M3/M4；把 16S 菌属变化写成菌群介导疗效的因果；把 `BARRIER_ASSOCIATED_MARKER_RECOVERY` 写成 `BARRIER_REPAIR`；把非口服（灌肠、i.p.）写成口服有效；把功能化包覆体系的性能全部归因于裸 MOF；把 CUR-MOF 的疗效全部归因于姜黄素或全部归因于 Zn；把 `TIER_A` 写成疗效或安全等级；为得到 TOP1 而人为加权；因期刊影响因子提升证据等级；再次要求用户提供湿实验数据。

### Phase 35（历史阶段，保留）

- **Phase 35 主报告**：`99_执行报告/Phase35_执行报告.md`；项目范围文件见 `00_项目管理/Phase35_项目范围调整与研究路线.md`；A1–A8 重分类见 `00_项目管理/Phase35_湿实验门控与计算研究范围映射.md`；资产与缺口见 `00_项目管理/Phase35_非湿实验研究资产与缺口盘点.md`；结构与几何审计见 `04_MOF_MCOF/Phase35_候选MOF结构身份与化学模型审计报告.md`、`05_载药计算/Phase35_V9-V10几何路径一致性审计.md`；文献登记见 `01_科研文献/Phase35_IBD_MOF文献证据登记表.csv`；SHA 见 `00_项目管理/Phase35_新增文件SHA256.csv` 与 `00_项目管理/Phase35_修改文件SHA256.csv`。
- **唯一基线**：HEAD=`origin/main`=远程 `main`=`c9562b6ff2abd81c8fa5dbce276f5b0fe3e11786`（Phase 34 发布提交；Phase 34 执行基线为 `cde9360`）。`c9562b6` 变更 12 个文件（Phase 34 交付）。工作区除受保护 Zeo++ 源码树外无未知改动。
- **路线**：`NON_WETLAB_COMPUTATIONAL_RESEARCH_PIVOT`；未启动湿实验、未提交远程 HPC 作业、未购买试剂、未联系供应商、未改变历史计算路线。
- **范围变更**：用户明确声明不会提供湿实验数据；`AGENTS.md` §0、根 `README.md`、研究导航与范围文件已同步。项目定位 `NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH`。A1–A8 保留历史状态（0/8），但不再阻断计算研究；Stage 1 继续 `STAGE1_NOT_RELEASED`。
- **结构身份复核**：独立重读 23 个 CIF（18 Yang 模型 + 3 CCDC + 2 实验 MOF-808），重算组成/占位/Zr–O 配位/甲酸根/水羟基分类并与 V10 台账比对；已解析模型全部一致。**新发现**：Yang SI 的 IV/VI/XIII 三个 CIF 存在 `_atom_site_*` loop 值数多于标签数的格式缺陷；项目已有“仅补 occupancy 标签”的派生副本，重算与 V10 一致，原始文件未改。MOF-808 实验 CIF 与 γ-CD-K 仍因无序/SQUEEZE/未知客体不能用于定量孔道。
- **几何审计**：同输入复现 V9 span（16.2594/9.3572/20.7663 Å；6/6 通过，判据无判别力）；同输入复现 V10 Model I 全 `NOT_FOUND`；正对照 Model V/VIII 的 4 条路径在 0.25 Å/5° 细插值下仍成立，最小间隙 0.053–0.645 Å，取向变化均为 0；网格密度非单调。结论：V9/V10 差异来自判据+起始姿态+采样，不是模型差异。**仍无扩散、载药或外表面进入证据。**
- **文献**：建立 20 条 `LITERATURE_DERIVED` 登记（19 条 DOI/题录 + 1 条未核实 DOI 的线索）；不转写为项目实验。
- **测试**：**996 项（994 通过、2 跳过）**，与 Phase 34 基线一致；本阶段新增脚本未新增 unittest（未修改核心库）。portability `PASS=11 WARN=0 FAIL=0`；导航链接见执行报告。测试通过不等于科研结论通过。
- **总门控**：A=`PENDING_USER_INPUT`、B=`PENDING_METHOD_VALIDATION`、C=`DESIGN_ONLY`、D=`PENDING_MATERIAL_BATCH`、E=`PENDING_METHOD_VALIDATION`、F=`PARTIAL`、G=`STAGE1_NOT_RELEASED`、H=`NOT_RUN`、I=`NOT_RUN`、J=`BLOCKED_EXTERNAL_PREREQUISITE`；总体 `NON_WETLAB_RESEARCH_ONLY`（准备与方法学推进）；**实验数据 0 条**。
- **禁止（Phase 35 追加）**：把范围变更写成湿实验门已满足；再次要求用户提供湿实验数据；把文献/合成/理论模型写成项目实测；把 `span>2 Å` 当穿孔证据；把单网格 `NOT_FOUND` 写成材料无通路；把 `PATH_FOUND` 写成扩散或载药；把结构 CIF 通过语法检查写成孔道模型验证；把 Yang Model I 写成真实批次；代签 T1 或据未签字结构输出 E_int；把 996 项测试通过写成科研结论或 Stage 1 放行。

### Phase 34（历史阶段，保留）

- **Phase 34 主报告**：`99_执行报告/Phase34_执行报告.md`；基线与 Phase 33 发布核验见 `00_项目管理/Phase34_基线与Phase33发布核验.md`；真实输入盘点与 A1–A8 解阻见 `08_实验研究设计/Phase34_真实输入盘点与Stage1解阻报告.md`；证据接收登记表见 `08_实验研究设计/Phase34_A1-A8证据接收登记表.csv`；SHA 见 `00_项目管理/Phase34_新增文件SHA256.csv` 与 `00_项目管理/Phase34_修改文件SHA256.csv`。
- **唯一基线**：HEAD=`origin/main`=远程 `main`=`cde9360e9b304522758d01c49c15e85343701d10`（Phase 33 发布提交，父提交 `7a63176`）。`cde9360` 变更 25 个文件（19 新增 / 6 修改 / 0 删除）。Phase 31 发布快照 23/23；Phase 32 新增 6/6、修改旧值 6/6、新值→Phase 33 old 6/6；Phase 33 新增 9/9、修改 6/6；工作区 38 个台账路径与 `cde9360` 一致（Phase 34 改代码前）。工作区除受保护 Zeo++ 源码树外无未知改动。
- **路线**：`REAL_INPUT_EVIDENCE_INTAKE_AND_STAGE1_RELEASE_READINESS`；未启动湿实验、未提交远程 HPC 作业、未购买试剂、未联系供应商、未改变历史计算路线。
- **真实输入盘点**：全工作区按内容、来源与 SHA 盘点，未凭文件名判断。**真实实验数据 0 条、真实 Bundle 1.2 0 个、已放行材料批次 0、已验证方法 0、回收校正 0、签字授权 0、仪器原生文件 0**。仅 4 个结构来源原件（3 个 CCDC CIF + 1 个 RSC SI ZIP）与 53 篇文献；3 个 `08_实验研究设计/` XLSX 为空白/计划模板（数值单元格 0）。
- **A1–A8**：A1 `PENDING_USER_INPUT`、A2 `PENDING_METHOD_VALIDATION`（方法 `METHOD_DEVELOPMENT_PENDING`）、A3 `DESIGN_ONLY`、A4 `PENDING_MATERIAL_BATCH`、A5 `PENDING_METHOD_VALIDATION`、A6 `PARTIAL`（仅软件契约）、A7 `PENDING_DESIGN_APPROVAL`、A8 `PENDING_USER_INPUT`；**满足 0/8**，Stage 1 `STAGE1_NOT_RELEASED`。
- **先导 P0–P5**：均不可执行；无真实先导数据，`CV_unit`、配对差值 SD、`CV_interaction`、`CV_meas` 无法估计；不讨论正式 n。
- **A6 契约审计**：52 字段逐项对照，33 一致、12 名称/位置不同、1 推导、4 缺失（`randomization_seed`、`feed_lod`、`blank_result`、`spike_recovery`）、2 规则不一致（`correction_type` 枚举、`recovery_fraction` 上限）。Bundle 1.2 使用 `REAL_EXPERIMENTAL_DATA`；CSV CLI 使用并拒绝 `REAL_EXPERIMENT_DATA`，两枚举不得互换或擅自修改。
- **软件修改**：修复 F34-SW-01——测量行只声明 `recovery_correction_id` 而无结构化对象时，原实现静默忽略并输出“声称已校正但未校正”的结果；现改为失败关闭（有 ID 无对象、ID 与对象不一致均拒绝）。新增 `test_phase34_recovery_contract.py` 3 项。F34-SW-02（`correction_type` 仅接受 `EXTRACTION_RECOVERY`，而字段清单允许 `FILTER_RECOVERY`/`VESSEL_RECOVERY`）记录为 `OPEN_CONTRACT_GAP`，未擅自扩语义。旧接口与历史科研证据未改。
- **测试**：**996 项（994 通过、2 跳过）**；Phase 33 基线 **993 项（991 通过、2 跳过）** 已复现；Phase 34 新增 3 项。portability `PASS=11 WARN=0 FAIL=0`；导航 648 链接 0 issue。测试通过不等于方法验证、统计批准或 Stage 1 放行。
- **总门控**：A=`PENDING_USER_INPUT`、B=`PENDING_METHOD_VALIDATION`、C=`DESIGN_ONLY`、D=`PENDING_MATERIAL_BATCH`、E=`PENDING_METHOD_VALIDATION`、F=`PARTIAL`（软件契约加固；真实数据未验证）、G=`STAGE1_NOT_RELEASED`、H=`NOT_RUN`、I=`NOT_RUN`、J=`BLOCKED_EXTERNAL_PREREQUISITE`；总体 `PREPARATION_ONLY`；**实验数据 0 条**。
- **禁止（Phase 34 追加）**：把 4 个结构来源原件写成材料批次放行；把文献方法/文献回收率写成项目验证；把空白 XLSX 或合成夹具写成真实输入；把 F34-SW-01 修复或 996 项测试通过写成 A6 完成、方法验证或 Stage 1 放行；在无真实 CV/Δ/冻结 family/误差项时讨论正式 n；擅自扩展 `correction_type` 或修改 `data_class`/CSV CLI 枚举；用旁车记录规范绕过 Bundle 校验；修改 Phase 31/32/33 历史报告与历史 SHA 台账。

### Phase 33（历史阶段，保留）

- **Phase 33 主报告**：`99_执行报告/Phase33_执行报告.md`；基线与 Phase 32 交付审计见 `00_项目管理/Phase33_基线与Phase32交付审计.md`；RCBD 独立验证与 SAP 审计见 `08_实验研究设计/Phase33_RCBD统计模型独立验证与SAP审计.md`；设计决策登记见 `08_实验研究设计/Phase33_Stage1设计决策登记表.md`；先导数据与 Stage 1 矩阵见 `08_实验研究设计/Phase33_先导数据采集与Stage1决策矩阵.md`；SAP 草案见 `08_实验研究设计/Phase33_Stage1统计分析计划_SAP_DRAFT_PENDING_APPROVAL.md`；V9r3 校正草案见 `08_实验研究设计/V9r3_Stage1统计设计修订草案_DRAFT_PENDING_APPROVAL.md`；先导字段清单见 `08_实验研究设计/Phase33_先导数据字段清单.csv`；SHA 见 `00_项目管理/Phase33_新增文件SHA256.csv` 与 `00_项目管理/Phase33_修改文件SHA256.csv`。
- **唯一基线**：HEAD=`origin/main`=`7a63176308c0775e765c8177d5855926b33fb4c5`（Phase 31 发布提交）。Phase 33 执行时交付在工作区、未 commit/push（该句为**执行时点**历史记录）；Phase 33 交付已由 **`cde9360`** 于 2026-12-13 正式发布，远程 SHA 已更新。Phase 31 历史快照 12/12 + 11/11 一致；Phase 32 交付在 Phase 33 修改前 6/6 + 6/6 一致。工作区除受保护 Zeo++ 源码树外无未知改动。
- **路线**：`RCBD_STATISTICAL_VALIDATION_AND_STAGE1_READINESS`；未启动湿实验、未提交远程 HPC 作业、未购买试剂、未联系供应商、未改变历史计算路线。
- **统计验证**：独立推导与模拟确认 RCBD 方差代数、区组主效应抵消、交互项、t 分位数（<3×10⁻¹¹）、三个误差项 df 均正确。独立非中心 t 积分发现 `(t_α+t_β)·SE` 近似在 B=3、U=5、df=2 时标 `POWER_TARGET_MET` 而精确功效仅 **0.7799**；已新增 `exact_power_at_target`、`power_target_certified`、`status_exact`，禁止据此冻结 n。合并批内误差在有交互时 Type I **0.102–0.110**（名义 0.05）；配对/交互作误差 0.041–0.052。三材料不校正 FWER **0.130**；Holm/Bonferroni 0.049。B=3、U=1 在 Δ=0.20、CV=0.10 合成情景下精确功效 0.291（配对）/0.615（交互作误差），不足以支持当前目标。
- **软件修改**：`sample_size.py` 新增精确非中心 t 功效、认证字段、`variance_of_blocked_mean` 可选交互项、非整数输入失败关闭、合并误差+交互 `assumption_violation`、U=1 文档更正；CLI 输出认证与警告；新增 `test_phase33_rcbd_exact_power.py` 15 项。旧接口、旧数值路径与 Phase 32 历史报告不变。
- **设计决策**：C-01（U）、C-02（共享区组）、D30-01–04、S-01–S-07 全部 `PENDING_DESIGN_APPROVAL`。统计推荐：优先增加 B；B=3 固定时配对 U≥6 才认证；U=1 不可行。C-02 能共享则共享；D30-01 首轮 A；D30-02 条件增加载量匹配；D30-03 三材料统一工艺并冻结；D30-04 当前 0/9 前提满足。**未代替任何负责人签字。**
- **先导与 Stage 1**：先导仍为 0 条数据；建立 P0–P5 臂、52 字段数据契约、12 类失败处置、方差分量与样本量衔接。Stage 1 八项 A1–A8 **0/8 满足**，`STAGE1_NOT_RELEASED`；M10 三层未删、未完成。
- **真实输入**：无新增 UPA CoA、材料批次、方法验证、稳定性/回收数据、负责人签字或湿实验授权。**真实 CV/Δ/交互 SD/最终 n 仍为空。**
- **测试**：**993 项（991 通过、2 跳过）**；Phase 32 基线 **978 项（976 通过、2 跳过）** 已独立复现；Phase 33 新增 15 项。测试通过不等于统计模型批准或 Stage 1 放行。
- **总门控**：A=`PENDING_USER_INPUT`、B=`PENDING_METHOD_VALIDATION`、C=`DESIGN_ONLY`、D=`PENDING_MATERIAL_BATCH`、E=`PENDING_METHOD_VALIDATION`、F=`PARTIAL`（软件模型加固；真实数据未验证）、G=`STAGE1_NOT_RELEASED`、H=`NOT_RUN`、I=`NOT_RUN`、J=`BLOCKED_EXTERNAL_PREREQUISITE`；总体 `PREPARATION_ONLY`；**实验数据 0 条**。
- **禁止（Phase 33 追加）**：把 `POWER_TARGET_MET` 当精确功效证明；在 `power_target_certified=False` 时冻结 n；先检验交互再决定误差项；在有交互时默认合并批内误差；对合取共同主要终点机械拆分 α；把 B=3、U=1 写成足以支持 Δ=0.20；把 Phase 33 的合成 CV/Δ/精确功效写成项目预试或最终 n；把 15 项或 993 项测试通过写成统计批准或 Stage 1 放行；把 SAP/V9r3 草案当已签核；修改 Phase 31/32 历史报告与历史 SHA 台账。

### Phase 32（历史阶段，保留）

- **Phase 32 主报告**：`99_执行报告/Phase32_执行报告.md`；基线与 Phase 31 交付审计见 `00_项目管理/Phase32_基线与Phase31交付审计.md`；区组设计与样本量方法学审计见 `08_实验研究设计/Phase32_区组设计与样本量方法学审计.md`；先导与 Stage 1 统计衔接见 `08_实验研究设计/Phase32_先导实验与正式Stage1统计衔接方案.md`；V9r2 统计设计草案见 `08_实验研究设计/V9r2_Stage1统计设计修订草案_DRAFT_PENDING_APPROVAL.md`；SHA 见 `00_项目管理/Phase32_新增文件SHA256.csv` 与 `00_项目管理/Phase32_修改文件SHA256.csv`。
- **唯一基线**：HEAD=`origin/main`=`7a63176308c0775e765c8177d5855926b33fb4c5`（Phase 31 发布提交）。Phase 31 执行基线是 `d42c2ffb14e65160a0c8ad01c0332401c73547d4`（Phase 30 发布提交），二者身份不可混用。Phase 31 的 12/12 新增与 11/11 修改 SHA 全部一致；工作区除受保护 Zeo++ 源码树外无未知改动；Phase 32 交付在工作区，未 commit/push。
- **路线**：`BLOCK_DESIGN_AND_SAMPLE_SIZE_MODEL_VALIDATION`；未启动湿实验、未提交远程 HPC 作业、未改变历史计算路线。
- **设计判定**：V8 Stage 1 在“每区组每组 1 瓶”的解释下是 **RCBD**（B=3 区组，k=10 组；V9r1 加载量匹配后 k=13，U=1）。V8 与 V9r1 在 U=1 还是 U≥2 上存在冲突（C-01）；三材料是否共享区组未逐字冻结（C-02）。两项均 `PENDING_DESIGN_APPROVAL`，不得自行选择对软件方便的解释。
- **统计审计**：Phase 31 的 `variance_of_mean` 对单组均值在随机区组模型下代数正确，但 `n_batches` 同时被当材料批次/工艺区组；`units_for_effect` 把两组当独立，忽略共享区组主效应抵消，且用正态近似；B=3 时 df=2，t 校正是主导误差。区组×组交互可从根本上限制分辨力：B=3、交互 CV=0.05 时 Δ=0.20 不可达；增加区组比增加批内单位更有效。三个误差项（配对/合并批内/交互作误差）必须在 SAP 中预声明；合并批内误差在有交互时会膨胀 Type I（模拟 0.109 vs 名义 0.05）。
- **已实施软件修改**：`sample_size.py` 新增 `units_for_blocked_effect`、`units_for_blocked_precision`、t 分位数、三个误差项、Bonferroni、材料批次失败关闭；旧 `units_for_effect` 保留为 `INDEPENDENT_GROUPS` 专用并显式标注；CLI 新增 `--design`、`--n-blocks`、`--n-groups`、`--cv-interaction`、`--n-comparisons`、`--n-material-batches`、`--error-term`，alpha/power 来源标注。Bundle 1.2 数据契约与独立单位定义未改。
- **真实输入**：无新增 UPA CoA、材料批次、方法验证、稳定性/回收数据、负责人签字或湿实验授权。**真实预试 CV、Δ、交互 SD 与最终 n 仍为空。**
- **测试**：**978 项（976 通过、2 跳过）**，Phase 32 新增 22 项随机区组/样本量模型测试；全量见执行报告。测试通过不等于统计模型获得科学批准。
- **总门控**：A=`PENDING_USER_INPUT`、B=`PENDING_METHOD_VALIDATION`、C=`DESIGN_ONLY`、D=`PENDING_MATERIAL_BATCH`、E=`PENDING_METHOD_VALIDATION`、F=`PARTIAL`（软件模型加固；真实数据未验证）、G=`STAGE1_NOT_RELEASED`、H=`NOT_RUN`、I=`NOT_RUN`、J=`BLOCKED_EXTERNAL_PREREQUISITE`；总体 `PREPARATION_ONLY`；**实验数据 0 条**。
- **禁止（Phase 32 追加）**：把正态近似/合成模拟写成正式把握度证明或预试 CV；把 3 个工艺区组写成 3 个材料批次；把 1 个材料批次的重复制备写成批间重现性；把 `sd_between_batches` 当纯区组方差分量；在主要对比 family、Δ、误差项未冻结时冻结 n；在有交互时默认合并批内误差；把 22 项测试通过写成统计模型批准或 Stage 1 放行；把 D30-01…04 草案当已签核；修改 Phase 31 历史报告/历史 SHA 清单。

### Phase 31（历史阶段，保留）

- **Phase 31 主报告**：`99_执行报告/Phase31_执行报告.md`；基线与 Phase 30 交付审计见 `00_项目管理/Phase31_基线与Phase30交付审计.md`；数据契约与统计单位审计见 `00_项目管理/Phase31_数据契约与统计单位审计.md`；D30 设计决策见 `08_实验研究设计/Phase31_D30设计决策与签核记录.md`；M10 分层放行见 `08_实验研究设计/Phase31_分析方法分层放行与M10时序.md`；Bundle 1.2 说明见 `08_实验研究设计/Phase31_Bundle1.2数据契约与使用说明.md`；预注册草案见 `08_实验研究设计/V9r1_Stage1预注册修订草案_DRAFT_PENDING_APPROVAL.md`；SHA 见 `00_项目管理/Phase31_新增文件SHA256.csv` 与 `00_项目管理/Phase31_修改文件SHA256.csv`。
- **基线身份**：Phase 31 执行基线=`d42c2ffb14e65160a0c8ad01c0332401c73547d4`（Phase 30 发布提交）；Phase 31 发布提交=`7a63176308c0775e765c8177d5855926b33fb4c5`；Phase 32 实际执行基线= `7a63176`。Phase 31 执行报告中的“交付在工作区、未 commit/push”是该阶段执行时点的历史记录，不代表当前工作区；Phase 31 交付已由 `7a63176` 发布。Phase 30 九份交付 9/9 SHA 一致。
- **路线**：`SOFTWARE_DATA_CONTRACT_HARDENING_AND_EXPERIMENTAL_DESIGN_RECONCILIATION`；未启动湿实验、未提交远程 HPC 作业、未改变历史计算路线。
- **已修复**：F31-SW-05 分组字段在临时 CSV 丢失 → 统计键改为 `(material, material_batch_id, batch_id, group_id, timepoint_id)`；F30-SW-03 伪重复 → `independent_unit_id` 成为统计 n 唯一来源，技术重复不计 n；F30-SW-02 干基 → 无 `carrier_mass_basis=dry` 时 DL 标 `UNVERIFIED_CARRIER_MASS_BASIS`；F30-SW-04 回收校正 → 结构化注册表 + 行级校正 + 原始值保留；F30-SW-01/F31-SW-06 → CSV CLI 拒绝 `REAL_EXPERIMENT_DATA` 并写 `NOT_RELEASED` 边界。
- **版本兼容**：Bundle 1.0/1.1 仍可读；1.0/1.1 的统计标 `NOT_COMPUTABLE_MISSING_DESIGN_FIELDS`、DL 标未验证；1.2 为完整契约。旧版不得自动补齐独立单位或干基。
- **设计决策**：D30-01 推荐 A（1 批 + 批内独立工艺重复，不能证明批间重现）；D30-02 推荐增加载量匹配物理混合或限缩结论；D30-03 洗涤/分离参数未冻结；D30-04 建立无默认值的样本量工具，n 仍 `PENDING_DESIGN_APPROVAL`；D30-05 软件层已关闭。所有决策待负责人签核。
- **方法时序**：M10 拆为第二层（Stage 1 后真实样品桥接）与第三层（Stage 3 前介质确认），第一层 M01–M09 为 Stage 1 前置；三层均 `NOT_RUN`/`PENDING_METHOD_OWNER_APPROVAL`，方法仍 `METHOD_DEVELOPMENT_PENDING`。
- **测试**：**956 项（954 通过、2 跳过）**，Phase 31 新增 41 项；portability 与导航结果见执行报告。
- **总门控**：A=`PENDING_USER_INPUT`、B=`PENDING_METHOD_VALIDATION`、C=`DESIGN_ONLY`、D=`PENDING_MATERIAL_BATCH`、E=`PENDING_METHOD_VALIDATION`、F=`PARTIAL`（软件加固完成，真实数据未验证）、G=`STAGE1_NOT_RELEASED`、H=`NOT_RUN`、I=`NOT_RUN`、J=`BLOCKED_EXTERNAL_PREREQUISITE`；总体 `PREPARATION_ONLY`；**实验数据 0 条**。
- **禁止（Phase 31 追加）**：把软件测试通过写成实验放行或方法已验证；把合成夹具当真实数据；用 1.0/1.1 缺失字段推断独立 n 或干基；把技术重复当独立 n；用湿基质量计算 DL；未经验证/跨材料/重复回收校正；用载量匹配对照事后调节主实验；把 M10 循环依赖当作删除 M10 的理由；把 D30 决策草案当作已签核；把 956 项测试通过写成 Stage 1 放行。

### Phase 30（历史阶段，保留）

- **Phase 30 主报告**：`99_执行报告/Phase30_执行报告.md`；基线与 Phase 29 交付审计见 `00_项目管理/Phase30_基线与Phase29交付审计.md`；科研路线与放行矩阵见 `00_项目管理/Phase30_科研路线与实验放行矩阵.md`；分析方法验证与材料批次准备见 `08_实验研究设计/Phase30_UPA分析方法验证与材料批次准备报告.md`；受控记录表见 `08_实验研究设计/Phase30_方法验证与材料批次受控记录表.md`；SHA 见 `00_项目管理/Phase30_新增文件SHA256.csv` 与 `00_项目管理/Phase30_修改文件SHA256.csv`；HPC 补件入口仍为 `00_项目管理/Phase28_HPC用户输入清单.md`。
- **唯一基线**：HEAD=`origin/main`=`a897056ce5aea6a4ad568dc45edde9e57e89be51`（Phase 28 发布提交）。Phase 29 交付 9/9 SHA 一致但**尚未提交**（HEAD 树内 0 条 Phase 29 条目，Phase 29 文件只在工作区）；工作区除 Phase 29 交付与受保护 Zeo++ 源码树外无未知改动。
- **路线**：**冻结 HPC 计算路线**（不重建 bundle、不改 submitter/runner/fingerprint/WFN QC、不重跑 915 项测试、不做本机替代 DFT、不创建运行目录），转入不依赖 HPC 的 UPA 三材料最小判别实验准备。计算状态仍 `BLOCKED_EXTERNAL_PREREQUISITE`；实验侧 `PREPARATION_ONLY`。
- **分析方法**：项目仅记录文献起点（C18、乙腈/0.1% 甲酸、290 nm；Kashid & Kaldate 2025 片剂基质），14 项色谱要素均未在项目内定义；方法状态 `METHOD_DEVELOPMENT_PENDING`。已定义 10 个基质专属性矩阵与 11 项验证矩阵，接受标准全部 `PENDING_METHOD_OWNER_APPROVAL`。
- **材料批次**：γ-CD-K MOF、MOF-808、SBA-15 均 `MATERIAL_BATCH_NOT_VERIFIED`；CCDC/CIF/理论模型不得替代实际批次 PXRD/BET/元素/配体。
- **共同溶剂门**：`DESIGN_ONLY`；建立七类损失（固相保留/析出/器皿/滤膜/表面吸附/孔内吸附/降解）判别设计与禁止事项；无本项目溶解度、稳定性、回收数据。
- **软件审计**：`quality_balance.py` 算术与失败关闭 PASS（合成夹具 `SYNTHETIC_TEST_ONLY`）；4 项输入契约缺口 F30-SW-01…04（t0 feed 仅 Bundle 路径、DL 干基字段、`process_replicate` 独立性、回收校正字段）；**未改代码、未新增测试**。
- **设计缺陷**：D30-01 MOF-808 子批数冲突（TOP1 3 子批 vs V8 1 批）；D30-02 物理混合缺载量匹配臂；D30-03 洗涤/分离参数未冻结；D30-04 n=3 无预试依据；D30-05 CSV CLI 与 t0 feed/DL 干基/独立单位的流程耦合。
- **总门控**：A=`PENDING_USER_INPUT`、B=`PENDING_METHOD_VALIDATION`、C=`DESIGN_ONLY`、D=`PENDING_MATERIAL_BATCH`、E=`PENDING_METHOD_VALIDATION`、F=`PARTIAL`、G=`STAGE1_NOT_RELEASED`、H=`NOT_RUN`、I=`NOT_RUN`、J=`BLOCKED_EXTERNAL_PREREQUISITE`；**0 条实验数据**；未购买试剂、未联系供应商、未提交实验申请、未启动湿实验。
- **禁止（Phase 30 追加）**：把准备完成写成实验已开始或方法已验证；用文献 R²/LOD/LOQ/回收率填充项目方法性能；用 CIF/理论模型填充材料批次表征；用合成夹具充当方法验证或载药结果；为材料优势临时改乙醇/pH/时间/洗涤/滤材；共同溶剂门未过就做跨材料排名；用微球外观或延迟释放推断框架稳定/孔内控释；用体外释放推断结肠靶向、体内 PK、安全或疗效；文档齐全即宣布 `READY_FOR_STAGE1`；未经授权购买试剂、联系供应商或启动湿实验；因实验准备顺手改 HPC bundle。

### Phase 29（历史阶段，保留）

- **Phase 29 主报告**：`99_执行报告/Phase29_执行报告.md`；基线与 Phase 28 交付审计见 `00_项目管理/Phase29_基线与Phase28交付审计.md`；目标 HPC 环境审计与阻断见 `00_项目管理/Phase29_目标HPC环境审计与阻断报告.md`；门控见 `00_项目管理/Phase29_计算推进与门控矩阵.md`；UPA 见 `03_UPA分子研究/Phase29_UPA_Neutral_DFT优化报告.md`；SHA 见 `00_项目管理/Phase29_新增文件SHA256.csv` 与 `00_项目管理/Phase29_修改文件SHA256.csv`；补件入口仍为 `00_项目管理/Phase28_HPC用户输入清单.md`。
- **唯一基线**：HEAD=`origin/main`=`a897056ce5aea6a4ad568dc45edde9e57e89be51`（Phase 28 发布提交；Phase 28 执行基线是 `4148272`，Phase 27 发布提交也是 `4148272`，身份不可混用）；`a897056` 的 71 项差异全部是 Phase 28 交付，无未知外部提交；Phase 14–28 清单 1865 行 missing 0；changed 为 Phase 19 已登记 1 条 + Phase 28 F28-02 受控修改 15 条。
- **执行路径 B**：SSH `Hiyomi-Kuro-Ubuntu2404` 不可解析、`~/.ssh` 无 `id_*` 且 ssh-agent Stopped、Windows/WSL1 无 Slurm/PBS、无 `PHASE2x_*`/`SLURM*`/`PBS*` 变量、无 allocation/partition、无 CP2K binary 与四个 data 文件、本机可用内存 5.50 GB < 11.9 GB、无任何作业级授权。**未提交作业、未冻结 fingerprint、无 250/300 Ry、无 cutoff QC、无 screen QC、无 46 原子 WFN 验证、无 s1–s4、无收敛几何。** 状态 `BLOCKED_EXTERNAL_PREREQUISITE`。
- **只读验证**：Phase 28 bundle `ok=true`、`problems=[]`、20 静态文件、3 作业、无运行产物；历史清单 missing=0、changed=16；portability `PASS=11 WARN=0 FAIL=0`；导航 566 链接 0 issue；915 项测试（913 通过、2 跳过）。未改代码、未新增测试。
- **总门控**：A=`BLOCKED`、B/C/D=`PARTIAL`、E1=`PASS`、E2=`NOT_VERIFIED`、F=`BLOCKED`、G/H=`NO_GO`；总体 `CONDITIONAL_GO`。
- **禁止（Phase 29 追加）**：把外部条件阻断写成计算完成或科研推进；把 WFN/s1–s4 代码契约审计写成 WFN 读取成功；在无 screen QC / `selected_candidate` 时执行 WFN 验证或 s1；在 WFN 未验证时执行 s2–s4；用本机 Windows/WSL 计算冒充 `TARGET_CLUSTER`；手写或冻结 fingerprint；无逐作业授权提交；跳过四项几何收敛判据；把 20 步筛选或 `PROGRAM ENDED` 当成收敛；代签 T1。

### Phase 28（历史阶段，保留）

- **Phase 28 主报告**：`99_执行报告/Phase28_执行报告.md`；基线与 Phase 27 审计见 `00_项目管理/Phase28_基线与Phase27审计.md`；HPC 接入与真实 DFT 验证见 `00_项目管理/Phase28_HPC接入与DFT验证报告.md`；门控见 `00_项目管理/Phase28_计算推进与门控矩阵.md`；缺陷审计见 `00_项目管理/Phase28_code_defect_audit.json`；bundle 验证见 `00_项目管理/Phase28_bundle_verification.json`；用户输入清单见 `00_项目管理/Phase28_HPC用户输入清单.md`；bundle 见 `00_项目管理/Phase28_HPC_submission_bundle/`；UPA 见 `03_UPA分子研究/Phase28_UPA_Neutral_DFT优化报告.md`；主登记表见 `04_MOF_MCOF/Phase28_QM_master_run_summary.csv/json`；SHA 见 `00_项目管理/Phase28_新增文件SHA256.csv` 与 `00_项目管理/Phase28_修改文件SHA256.csv`。
- **唯一基线**：HEAD=`origin/main`=`4148272ea2cfb1c6da30024dc271896d9dd94c74`（Phase 27 发布提交；Phase 27 执行基线是 `782d4b7`，Phase 26 发布提交也是 `782d4b7`，三者身份不可混用）；Phase 14–27 清单 1801 行 + Phase 28 两份台账 64 行 = 1865 行，missing 0；changed 为 Phase 19 已登记 1 条 + 本阶段 F28-02 受控修改 15 条。
- **执行路径 B**：仍无调度器客户端、无 `PHASE28_*`/`SLURM*`/`PBS*` 变量、无 allocation/partition、SSH 别名不可解析、无 CP2K、可用内存 6.02 GB < 11.9 GB、无授权。**未提交作业、未冻结 fingerprint、无 250/300 Ry、无 cutoff QC、无 screen QC。** 状态 `BLOCKED_EXTERNAL_PREREQUISITE`。
- **工程交付**：新 bundle 20 静态文件、3 冻结输入（与 Phase 26 逐字节相同）、独立验证 `ok=true`；dry-run 零副作用；BOM 证据 fail closed；严格发布态；915 项测试（913 通过、2 跳过）。
- **总门控**：A=`BLOCKED`、B/C/D=`PARTIAL`、E1=`PASS`、E2=`NOT_VERIFIED`、F=`BLOCKED`、G/H=`NO_GO`；总体 `CONDITIONAL_GO`。
- **禁止（Phase 28 追加）**：把工程 PASS 写成科研 PASS；把本机 dry-run/合成测试当目标集群证据；手写或冻结 fingerprint；在 cutoff QC 未通过时宣布 `PHASE28_UPA_OPTIMIZER_SCREEN_READY`；把 20 步筛选输出写成收敛几何；把 `--allow-runtime` 审计副本重新发布；无 job-bound preflight + scheduler accounting 就生成 `TARGET_CLUSTER` 证据。

### Phase 27（历史阶段，保留）

- **Phase 27 主报告**：`99_执行报告/Phase27_执行报告.md`；基线与 Phase 26 交付审计见 `00_项目管理/Phase27_基线与Phase26交付审计.md`；目标 HPC 部署与真实 DFT 验证见 `00_项目管理/Phase27_目标HPC部署与真实DFT验证报告.md`；用户输入清单见 `00_项目管理/Phase27_HPC用户输入清单.md`；bundle 验证新记录见 `00_项目管理/Phase27_bundle_verification.json`；主登记表见 `04_MOF_MCOF/Phase27_QM_master_run_summary.csv/json`；新文件 SHA 见 `00_项目管理/Phase27_新增文件SHA256.csv`。
- **唯一基线**：HEAD=`origin/main`=`782d4b7880f46bc2e6237e75037957d788758a08`（Phase 26 发布提交；Phase 26 执行基线是 `d9756c8`，二者不可混用）；Phase 14–26 清单 1794 行 missing 0，Phase 19 仅 1 条已登记 changed；bundle 独立验证 `ok=true`（19 静态文件、manifest SHA `7cc0cb35…20891`、判据 SHA `cff6a3b0…b64ac`）。
- **执行路径 B**：本执行环境无调度器客户端（`sbatch/squeue/qsub/qstat/…` 全部缺失）、无 `PHASE26_*` 环境变量、无 allocation/partition、SSH 别名不可解析、无 CP2K 可执行文件、本机可用内存 7.2 GB < 46 原子 300 Ry 约 11.9 GB，且无远程授权。**未提交任何作业，未冻结 fingerprint，无 250/300 Ry 结果。** 阶段状态 `BLOCKED_EXTERNAL_PREREQUISITE`。
- **已完成的工程核验**：bundle 部署演练（dry-run 生成 `sbatch --parsable` argv，无调度器调用）；门控不可绕过演练（无证据/伪造 PASS/伪造指纹/未列文件/篡改输入全部拒绝）；Phase 26 关键模块实现抽查；125 项 `test_phase26_*` 测试全部通过。
- **总门控**：A=`BLOCKED`、B/C/D=`PARTIAL`、E1=`PASS`、E2=`NOT_VERIFIED`、F=`BLOCKED`、G/H=`NO_GO`；总体 `CONDITIONAL_GO`。
- **禁止（Phase 27 追加）**：把路径 B 写成已获得真实 QM 结果；用本机 dry-run 或本地 smoke 冒充目标集群证据；因缺少 HPC 而手写或冻结 fingerprint；把 `Phase26_bundle_verification.json` 快照当 Phase 27 当前状态；把 bundle 演练产物（`jobs/`、`runs/`、`qc/`）随发布目录一起分发；在 cutoff QC 未通过时宣布 Phase 28 准入。

### Phase 26（历史阶段，保留）

- **Phase 26 主报告**：`99_执行报告/Phase26_执行报告.md`；基线与缺陷审计见 `00_项目管理/Phase26_基线与Phase25缺陷审计.md`；缺陷清单见 `00_项目管理/Phase26_code_defect_audit.json`；端到端集成见 `00_项目管理/Phase26_HPC端到端集成报告.md`；bundle 见 `00_项目管理/Phase26_HPC_submission_bundle/`；验证结果见 `00_项目管理/Phase26_bundle_verification.json`；fingerprint 指针见 `00_项目管理/Phase26_target_build_fingerprint.json`（权威文件在 bundle 内）；250 单次 QC 见 `00_项目管理/Phase26_force250_run_QC报告.md`；cutoff 见 `00_项目管理/Phase26_DFT_cutoff受力比较报告.md`；筛选续算见 `00_项目管理/Phase26_Neutral_UPA优化器筛选与续算报告.md`；门控见 `00_项目管理/Phase26_计算推进与门控矩阵.md`；UPA 见 `03_UPA分子研究/Phase26_UPA_Neutral_DFT优化报告.md`；C16 见 `03_UPA分子研究/Phase26_UPA_C16_improper_QM参考报告.md`；C17 见 `03_UPA分子研究/Phase26_UPA_C17方法学状态报告.md`；主登记表见 `04_MOF_MCOF/Phase26_QM_master_run_summary.csv/json`；新文件 SHA 见 `00_项目管理/Phase26_新增文件SHA256.csv`。
- **P0 基线**：Phase 26 执行基线 `d9756c8`（当时 = `origin/main`），Phase 26 发布提交 `782d4b7`（Phase 27 起点）；Phase 14–25 清单 missing 0（Phase 19 仅 1 条历史登记 changed）；Phase 22/23/24/25 bundle 独立验证 PASS；测试基线 **737** → Phase 26 **862 项（860 通过、2 跳过）**。
- **P0 缺陷审计**：Phase 25 共 **15 项**（P0 9 / P1 6），逐项含原代码、触发条件、修复、回归测试、SHA。核心：资源字段拼接、preflight fail-open、launcher RSS、PROJECT/basename、WFN 输入被拒、screen QC 契约、promotion 绕过、缺 250 run QC、fingerprint 可选。
- **P0 bundle**：`Phase26_HPC_submission_bundle/` 为 **3 输入 / 19 个静态文件（含 SHA256SUMS.csv）**，bundle 内自带 `phase26_verify_bundle.py`，独立验证 `ok=true`；绝对路径、`shlex.quote`、提交后 accounting 解析、fail closed、46 原子默认并发 1；**未提交远程作业**。
- **P0 命名/资源/WFN**：`phase26_project_artifacts.py` 统一 PROJECT 解析；`phase26_resources.py` 每键一行、SHA/数字/accounting 校验；runner 声明式 WFN allowlist 与输入归档；所有 46 原子 QC 强制 FROZEN fingerprint。
- **P1 证据/注册/调度**：`phase26_screen_qc.py` 单一 schema；`phase26_promote.py` 按 kind 独立验证并原子写；`phase26_register_jobs.py` 支持 screen/s1–s4/C16；Slurm/PBS 状态显式映射，未知状态 fail closed；quick completion 通过 accounting/history 解析。
- **总门控**：A=`BLOCKED`、B/C/D=`PARTIAL`、E1=`PASS`、E2=`NOT_VERIFIED`、F=`BLOCKED`、G/H=`NO_GO`；总体 `CONDITIONAL_GO`；状态 `READY_FOR_USER_HPC`。
- **禁止（Phase 26 追加）**：把 `READY_FOR_USER_HPC` 写成已提交/已获得结果；用登录节点 preflight 当目标证据；用 hostname 或 `approved_by` 代替 fingerprint；把历史 250 Ry 当目标 reference；在 250 run QC 未通过时晋级 300；跳过 screen QC 注册 s1；手写 `selected_candidate`；用 `--atoms` 作为原子数证据；把 6 原子 WFN 探针当 UPA 验证；把 trajectory SHA 当 `final_xyz_sha256`；把 PBS `C` 当 active；把进程组 VmHWM 当精确峰值。

### Phase 25（历史阶段，保留）

- **Phase 25 主报告**：`99_执行报告/Phase25_执行报告.md`；基线与缺陷审计见 `00_项目管理/Phase25_基线与Phase24缺陷审计.md`；缺陷清单见 `00_项目管理/Phase25_code_defect_audit.json`；HPC 可执行性见 `00_项目管理/Phase25_HPC工作流可执行性报告.md`；bundle 见 `00_项目管理/Phase25_HPC_submission_bundle/`；fingerprint 见 `00_项目管理/Phase25_target_build_fingerprint.json`；cutoff 见 `00_项目管理/Phase25_DFT_cutoff受力比较报告.md`；筛选续算见 `00_项目管理/Phase25_Neutral_UPA优化器筛选与续算报告.md`；门控见 `00_项目管理/Phase25_计算推进与门控矩阵.md`；UPA 见 `03_UPA分子研究/Phase25_UPA_Neutral_DFT优化报告.md`；C16 见 `03_UPA分子研究/Phase25_UPA_C16_improper_QM参考报告.md`；C17 见 `03_UPA分子研究/Phase25_UPA_C17方法学状态报告.md`；主登记表见 `04_MOF_MCOF/Phase25_QM_master_run_summary.csv/json`。
- **P0 基线**：HEAD `e0f497f`=`origin/main`；Phase 14–24 清单 missing 0（Phase 19 仅 1 条历史登记 changed）；Phase 22/23/24 bundle 独立验证 PASS；测试基线 **642** → Phase 25 **737 项（735 通过、2 跳过）**。
- **P0 缺陷审计**：Phase 24 共 **22 项**（P0 19 / P1 3），逐项含原代码、触发条件、复现测试、修复、回归测试、SHA。核心：bundle 缺验证器、相对路径/未建 run_dir、hostname 比较、不同 build 不可晋级、无 250 reference、CSV 用历史 reference、WFN SHA 混淆、`--atoms`、PBS `C`、未 quote、进程组 VmHWM、preflight 无作业身份、`approved_by`。
- **P0 HPC bundle**：`Phase25_HPC_submission_bundle/` 为 **3 输入 / 16 个 SHA 登记文件（另含 SHA256SUMS.csv）**，bundle 内自带 `phase25_verify_bundle.py`，独立验证 `ok=true`；新增 `force250_reference`；绝对路径、`shlex.quote`、提交后轮询 job id、fail closed、46 原子默认并发 1；**未提交远程作业**。
- **P0 build 身份**：`phase25_build_preflight.py` 在作业内生成 `job_bound` 记录；`phase25_fingerprint.py` 只比较 cluster identity/binary/version/revision/data SHA；hostname 不参与；`Phase25_target_build_fingerprint.json` 仍 `PENDING_TARGET_BUILD`。
- **P1 cutoff**：250/300 输入配对审计 PASS（46 原子、仅 CUTOFF 不同、`FORCES ON`）；**两侧均未运行**，`status=NOT_RUN`。比较器强制真实 250 rerun，CSV 同源。
- **P1 UPA**：cutoff QC 未通过 → 筛选输入**未生成**；s1..s4 生成器、WFN QC、final XYZ、C16 生成器均已实现并测试；无真实运行。
- **P2 C16/C17**：C16 `WAIT_GEOMETRY`；C17 `QM_REFERENCE_PENDING_METHOD`；T1 11 项仍 `PENDING`，未代签；无 E_int/BSSE。
- **总门控**：A=`BLOCKED`、B/C/D=`PARTIAL`、E1=`PASS`、E2=`NOT_VERIFIED`、F=`BLOCKED`、G/H=`NO_GO`；总体 `CONDITIONAL_GO`；状态 `READY_FOR_USER_HPC`。
- **禁止（Phase 25 追加）**：把登录节点 preflight 当目标证据；用 hostname 或 `approved_by` 代替 build fingerprint；把历史 250 Ry 当目标 reference；CSV 使用历史 reference；输入/输出 WFN 共用一个 SHA；用 `--atoms` 声明原子数；把 6 原子解析器标定当 UPA 验证；把 trajectory SHA 当 `final_xyz_sha256`；把 PBS `C` 当 active；把进程组 VmHWM 之和当精确峰值；把 `READY_FOR_USER_HPC` 写成已提交/已获得结果。

### Phase 24（历史阶段，保留）

- **Phase 24 主报告**：`99_执行报告/Phase24_执行报告.md`；基线与缺陷审计见 `00_项目管理/Phase24_基线与Phase23缺陷审计.md`；缺陷清单见 `00_项目管理/Phase24_code_defect_audit.json`；HPC 安全见 `00_项目管理/Phase24_HPC运行安全与证据门控报告.md`；cutoff/受力见 `00_项目管理/Phase24_DFT_cutoff受力比较报告.md`；UPA 筛选续算见 `00_项目管理/Phase24_Neutral_UPA优化器筛选与续算报告.md`；门控见 `00_项目管理/Phase24_计算推进与门控矩阵.md`；UPA 见 `03_UPA分子研究/Phase24_UPA_Neutral_DFT优化报告.md`；C16 见 `03_UPA分子研究/Phase24_UPA_C16_improper_QM参考报告.md`；C17 见 `03_UPA分子研究/Phase24_UPA_C17方法学状态报告.md`；主登记表见 `04_MOF_MCOF/Phase24_QM_master_run_summary.csv/json`。
- **P0 基线**：HEAD `622c550`=`origin/main`；Phase 14–23 清单 missing 0（Phase 19 仅 1 条历史登记 changed）；Phase 23 bundle 2/13 与 54 行清单 0 变化；测试基线 **509** → Phase 24 **642 项（640 通过、2 跳过）**。
- **P0 缺陷审计**：Phase 23 共 **15 项**（critical 10 / high 5）。核心：`geometry_evidence.final_xyz` 实为完整 trajectory（C16 读第 0 帧）、`TARGET_CLUSTER` 可由 `--scope` 声明、`version_matches_local` 未强制、cutoff/screen QC 信任存储 JSON、组级 promotion 阻断新 cutoff、`shell=True` 注入、`--max-concurrent` 无效、MPI launcher RSS 冒充作业 RSS、WFN 读取从未被证明、无正向 SCF 证据即通过。全部在独立 `phase24_*` 模块修复，Phase 23 文件只读。
- **P0 几何证据**：`phase24_upa_geometry.py` 严格解析轨迹（逐帧原子数/元素顺序/有限坐标/截断）、单帧提取（与最后一帧 ≤1×10⁻⁸ Å）、独立 SHA 与坐标摘要；`validate_evidence()` 重开 input/output/resources/exit_code/trajectory/final XYZ/restart/WFN 并重算 SHA、四项判据、四个 flag 与方法。无频率只能 `GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED`。
- **P0 HPC 门控**：`phase24_hpc_gate/bundle/verify_bundle/submit`；scope 由 `preflight.json` + 调度器运行记录推导（无 `--scope`）；promotion 按作业、manifest 原子写、`promotion_log.jsonl` 只追加；提交器 argv + `shell=False` + `squeue/qstat` 真轮询 + 查询失败 fail closed；46 原子默认并发 1。Phase 24 bundle **2 输入 / 13 静态文件**，独立验证 PASS，**未提交远程作业**。
- **P1 cutoff**：300 Ry **仍未运行**（本机空闲 5.8 GB / WSL 2.63 GB < 11.9 GB；无授权），`status=NOT_RUN`；比较器要求目标 build 上的 250 Ry 重跑（历史 250 Ry 无 binary/data 指纹），否则 `HISTORICAL_REFERENCE_NEEDS_RERUN`。
- **P1 UPA**：cutoff QC 未通过 → 筛选输入**未生成**；续算 `s1..s4` 每阶段独立 PROJECT/目录，几何只用上一阶段真实单帧最后一帧，已收敛即 `STOPPED_ALREADY_CONVERGED`。
- **P1 WFN**：`phase24_wfn_restart_qc.py` 用 **6 次真实 CP2K 2026.2 运行**标定（成功读取 SCF 1 步 vs 回退 11 步；损坏 WFN exit 2 且 stderr 报 `Unformatted file structure has been corrupted`）；解析器自测 6/6 PASS，`WFN_UPA_VERIFIED` 仍 **false**（需 46 原子阶段）。
- **P2 C16/C17**：C16 只接受单帧收敛几何 + 一致 cutoff，只动 H19，键长变化 <5×10⁻⁶ Å，当前 `WAIT_GEOMETRY`；C17 仍 `QM_REFERENCE_PENDING_METHOD`，`collective_coordinate=NOT_ESTABLISHED`。
- **P6/P7**：T1 11 项仍 `PENDING`，未代签；未执行 host/guest/complex QM，无 E_int/BSSE。
- **总门控**：A=`BLOCKED`、B/C/D=`PARTIAL`、E1=`PASS`、E2=`NOT_VERIFIED`、F=`BLOCKED`、G/H=`NO_GO`；总体 `CONDITIONAL_GO`。
- **禁止（Phase 24 追加）**：把 trajectory 当最终结构；把第一帧当最后一帧；让 C16 接受缺失 cutoff；用 `--scope` 声明目标集群；信任存储的 `evaluation.pass`；用组级 promotion 阻断新 cutoff；用 `shell=True` 或 `--wrap` 提交；把 launcher RSS 当 MPI 作业峰值；把 WFN 文件存在当成功读取；把 6 原子 WFN 实验当 UPA 验证；用无正向 SCF 证据的输出续算；把 `READY_FOR_USER_HPC` 写成已提交/已获得结果。

### Phase 23（历史阶段，保留）

- **Phase 23 主报告**：`99_执行报告/Phase23_执行报告.md`；基线见 `00_项目管理/Phase23_基线与Phase22审计.md`；HPC 门控见 `00_项目管理/Phase23_HPC门控与目标集群预检报告.md`；cutoff/受力见 `00_项目管理/Phase23_DFT_cutoff受力比较报告.md`；UPA 筛选续算见 `00_项目管理/Phase23_Neutral_UPA优化器筛选与续算报告.md`；门控见 `00_项目管理/Phase23_计算推进与门控矩阵.md`；判据审计见 `00_项目管理/Phase23_force_comparison_criteria_audit.json`；UPA 见 `03_UPA分子研究/Phase23_UPA_Neutral_DFT优化报告.md`；C16 见 `03_UPA分子研究/Phase23_UPA_C16_improper_QM参考报告.md`；C17 见 `03_UPA分子研究/Phase23_UPA_C17方法学状态报告.md`；主登记表见 `04_MOF_MCOF/Phase23_QM_master_run_summary.csv/json`。
- **P0 基线**：HEAD `4a8504b`=`origin/main`；Phase 22 清单 **124 行** missing/changed/unlisted 0；Phase 15/16/17 为 214/157/167 changed 0；Phase 18 145、Phase 19 193（1 条已登记 changed）、Phase 20 184、Phase 21 268 均 missing 0；Phase 22 bundle 19/19。测试基线 **406** → Phase 23 **509 项（508 通过、1 跳过）**。
- **P1 力比较**：`phase23_force_compare.py` 只允许 MGRID CUTOFF 变化，规范化全文相等；250/300 与 250/350 通过，REL_CUTOFF/XC/D3/basis/box/PSOLVER 变化拒绝。**本地 6 原子 smoke 证明缺少 `&FORCE_EVAL/&PRINT/&FORCES ON` 时 CP2K 2026.2 不打印力表**；Phase 23 输入全部保留该节并列为 INVALID 条件。判据 SHA `cff6a3b0…b64ac` 未改。
- **P2 HPC 门控**：`phase23_hpc_gate/bundle/verify_bundle/submit`；promotion 需 evidence JSON + SHA + 上游 READY；`smoke_qc` 必须 `TARGET_CLUSTER`，本地 `LOCAL_REFERENCE_BUILD` 被拒；提交器读 manifest、默认 dry-run、只认 READY。Phase 23 bundle **2 输入 / 13 静态文件**，独立验证 PASS，**未提交远程作业**。
- **P3 300 Ry**：**仍未运行**（本机 6.6 GB < 11.9 GB；无 allocation/授权），`status=NOT_RUN`；350/400 仅在先前 FAIL 后通过 `--add-force-candidate` 追加。
- **P4 UPA**：cutoff QC 未通过 → 筛选输入**未生成**；续算支持 `s1..s4` 独立 `--max-iter`，校验 SHA/SCF/轨迹/WFN/restart/键长；**UPA WFN 未验证**。
- **P5 C16/C17**：C16 删除 `--geometry-status`，强制 `geometry_evidence`，当前 `WAIT_GEOMETRY`；C17 1° 容差下 K=10/20/50 偏离 7.965/6.274/3.774°，`QM_REFERENCE_PENDING_METHOD`，不生成假曲线。
- **P6/P7**：T1 11 项仍 `PENDING`，未代签；未执行 host/guest/complex QM，无 E_int/BSSE。
- **总门控**：A=`BLOCKED`、B/C/D=`PARTIAL`、E1=`PASS`、E2=`NOT_VERIFIED`、F=`BLOCKED`、G/H=`NO_GO`；总体 `CONDITIONAL_GO`。
- **禁止（Phase 23 追加）**：把 cutoff 差异当方法错误；为 PASS 修改冻结判据；无目标 smoke QC 就提交 46 原子作业；用自由文本 promotion；把 20 步筛选当最终结构；仅凭文件存在续算；把水二聚体 WFN 验证当 UPA 验证；把乙酰胺 K=10/20 当 C17 坐标控制；用未收敛几何做 C16；人工声明 XYZ 收敛；把 C16/C12 结果冒充 C17；把 `LOCAL_REFERENCE_BUILD` smoke 当目标集群验证；把 `READY_FOR_USER_HPC` 写成已提交/已获得结果。

### Phase 22（历史阶段，保留）

- **Phase 22 主报告**：`99_执行报告/Phase22_执行报告.md`；基线见 `00_项目管理/Phase22_基线与Phase21审计.md`；HPC 安全见 `00_项目管理/Phase22_HPC作业包一致性与提交安全报告.md`；cutoff/受力见 `00_项目管理/Phase22_DFT_cutoff与逐原子受力收敛报告.md`；门控见 `00_项目管理/Phase22_计算推进与门控矩阵.md`；UPA QM 见 `03_UPA分子研究/Phase22_UPA_Neutral_QM优化报告.md`；improper 见 `03_UPA分子研究/Phase22_UPA_improper拓扑与扫描坐标审计.md`；C16/C17 见 `03_UPA分子研究/Phase22_C16_C17_QM参考策略报告.md`；restraint 见 `04_MOF_MCOF/Phase22_CP2K受约束几何优化方法验证.md`；主登记表见 `04_MOF_MCOF/Phase22_QM_master_run_summary.csv/json`。
- **P0 基线**：HEAD `15de070`（= `origin/main`，无后续提交）；Phase 14–20 历史清单 missing 0（Phase 19 仅 1 条已登记 changed）；Phase 21 清单 268 行 missing/changed/unlisted 均 0；测试基线 **406 项（405 通过、1 跳过）**。未跟踪的 Zeo++ 源码树与乱码 `05_杞借嵂璁＄畻/` 为历史遗留，未移动。
- **P1 HPC bundle**：Phase 21 bundle 实际 **26** 个 `.inp`，`job_manifest.csv` 只有 **24** 行；orphan 为 `upa_fire.inp`、`upa_fire2.inp`。Phase 22 bundle **19 输入 / 30 静态文件**，manifest 与 SHA 一一对应，独立验证 PASS；`excluded_registry.csv` 覆盖 26 个 Phase 21 输入（13 fused invalid、2 FIRE excluded、1 production held、5 superseded、4 amide duplicates、1 copied）。提交脚本默认 dry-run、显式 `--submit`、只认 manifest `READY`、无 glob、默认最多 1 个作业。**未提交任何远程作业。**
- **P2 cutoff/受力**：250 Ry 参考合法（46 原子、SCF 21 步、exit 0、峰值 8701 MB、输出 SHA `ab932fc8…1548`）；`Phase22_force_criteria.json` 在 300 Ry 运行前冻结（相对 RMS ≤5%、最大分量 ≤1×10⁻⁴ Ha/bohr、相关 ≥0.999），并按真实分布确认 138 个分量中 41 个 `<1e-3`、129 个 `<1e-2`，故近零分量只用绝对误差。**300 Ry 未运行**（本机 6.3 GB < 11.9 GB），`status=NOT_RUN`，无逐原子对照。
- **P3 UPA**：4 个 20 步筛选输入（BFGS default / TR0.10 / TR0.05 / LBFGS），去掉注释/项目/优化器后逐字节相同；资源闸门拒绝（10100+1800 > 6334 MB）。生产续算生成器要求筛选自己的最后一帧 + `-pos-1.xyz` + `-RESTART.wfn` + `-1.restart`，缺失即拒绝；当前 `WAIT_SCREEN`。**仍无收敛 UPA 几何，UPA WFN 未验证。**
- **P4 improper**：按 Amber 规范（第 4 原子为负 = improper，中心 = 第 3 原子）解析真实 prmtop：C16=`24/26/25/46`（K=10.5、phase 180、pn 2，可刚性扫描）、C17=`22/25/26/27`（环闭合）、C12=`20/27/19/18`（环闭合）、酰胺=`5/8/6/7`。Phase 21 的 13 点 fused scan 有 **12 个非零点破坏键长**（+30° 最大 0.458 Å；N6–C10 Δ=0.3868、N6–C12 Δ=0.1138，与任务书一致），全部 `INVALID_GEOMETRY_PENDING_REBUILD`；原始文件未改。
- **P5 C16/C17**：C16 的 13 个修正输入已生成（仅 H19 移动，所有键长变化 <1e-15 Å），但建立在 Phase 20 8 步未收敛几何上，`WAIT_GEOMETRY`；C17 `QM_REFERENCE_PENDING_METHOD`，不生成假数值。未修改任何 Phase 15 frcmod。
- **P6 restraint**：9 原子乙酰胺 K=10/K=20 本机运行（结果见 `04_MOF_MCOF/Phase22_CP2K受约束几何优化方法验证.md`）；K=50 为 Phase 21 冻结参考；**K=200 仍不得用于 UPA**。restraint 能量与 QM 能量分开记录，不把约束扫描写成弛豫势能面。
- **P7 T1**：11 项仍全部 `PENDING`，reviewer/date/signature 全空；**未代签**，A/F `BLOCKED`，未执行任何 host/guest/complex QM，无 E_int/BSSE。
- **总门控**：A T1=`BLOCKED`、B UPA QM=`PARTIAL`、C UPA 力场=`PARTIAL`、D DFT=`PARTIAL`、E 计算基础设施=`PASS`（作业包层；目标集群 smoke 未执行）、F 局部 QM=`BLOCKED`、G 交叉力场=`NO_GO`、H 生产 MD=`NO_GO`；总体 `CONDITIONAL_GO`。
- **禁止（Phase 22 追加）**：把 250 Ry 写成生产 cutoff；300 Ry 未验证就宣布收敛；把 Phase 21 fused-ring 输入当有效 QM 参考；把中心优先列表当 dihedral 顺序；用单原子旋转破坏稠合环；把 C12 冒充 C16/C17；把乙酰胺结果冒充 UPA；仅凭最低能量选结构；仅凭优化完成标记认定收敛；只比总能量不比逐原子力；筛选前跑 200 步 production；把小体系 WFN 验证等同于 UPA WFN 验证；把刚性扫描与弛豫势能面混为一谈；为拟合随意改 GAFF2 K；伪造 T1 签字；T1 未批准就运行 UPA–Zr₆ QM；生成没有三件套和 BSSE 的 E_int；提前启动生产 MD/PMF/GCMC；把 `NOT_RUN`/HPC 包写成已完成。

### Phase 21（历史阶段，保留）

- **Phase 21 主报告**：`99_执行报告/Phase21_执行报告.md`；基线见 `00_项目管理/Phase21_基线与Phase20审计.md`；门控见 `00_项目管理/Phase21_计算推进与门控矩阵.md`；300 Ry/HPC 见 `00_项目管理/Phase21_300Ry精度与HPC资源可行性报告.md`；GEO_OPT 四项审计见 `04_MOF_MCOF/Phase21_CP2K完整几何优化收敛审计.md`；restraint 见 `04_MOF_MCOF/Phase21_CP2K_torsion_restraint验证报告.md`；主登记表见 `04_MOF_MCOF/Phase21_QM_master_run_summary.csv/json`；UPA QM 见 `03_UPA分子研究/Phase21_UPA_QM优化器稳定性与几何优化报告.md`；improper 见 `03_UPA分子研究/Phase21_UPA_improper数据定义与拟合审计.md`；T1 见 `04_MOF_MCOF/Phase21_T1专家审核决策摘要.md`。
- **P0 基线**：HEAD `9fc8b17`（= `origin/main`；Phase 20 的 `812ed5a` 是其执行基线，`9fc8b17` 只是其后的交付物提交，不是冲突）；Phase 14–20 历史清单 missing 0；Phase 19 任务要求修复 `test_phase19_collector.py` 后**恰有 1 条 changed**（旧 `06f0dce1…` → 新 `48ca1b2b…`），清单文件本身未改写；Phase 20 changed 0。Phase 20 主登记表 **51 个输入 / 41 已执行**；门控矩阵写的 47=5+27+15，漏 4 个 Phase 20 UPA 输入，已正式勘误。测试基线 **342 项（341 通过、1 跳过）**。
- **P1 GEO_OPT**：`phase21_collect_cp2k.py` 解析 **MAX_DR/RMS_DR/MAX_FORCE/RMS_FORCE** 四项 + 各自 limit + `is converged YES/NO`；新增 `GEO_OPT_COMPLETION_UNVERIFIED`、`GEO_OPT_OUTPUT_INCONSISTENT`；真实 Phase 20 250 Ry 8 步仍 `GEO_OPT_NOT_CONVERGED`，step 8 四项全部超限。
- **P2 improper**：只允许 `RIGID_SCAN_NO_RELAXATION`；符号统一为 `signed = wrap(achieved − planar)`；Phase 20 原始 CSV 不改；最低点 **signed +5°**，`E(+30)−E(−30)=−3.9889 kcal/mol`（能量值未变）；拟合 `E=c+bθ+aθ²`，`k=2a`；失败 QM/MM 能量不进入 qmin；C16/C17 仍无独立 QM 验证。
- **P3 UPA 优化器**：Phase 20 BFGS 8 步奇偶振荡（trust radius 0.472 Å，step 8 比 step 6 高 0.484 kcal/mol）；生成 5 个 300 Ry 候选 + 1 个生产候选；小体系验证 BFGS/LBFGS/CG；FIRE/FIRE2 被本机二进制拒绝；**UPA 300 Ry 未运行**，无收敛 UPA 几何。
- **P4 300 Ry**：`force300` 与 `force250` 几何逐坐标差 0.0 Å；4 个 improper 锚点输入已生成；但因 300 Ry 历史峰值 10.1 GB + 1.8 GB 安全余量 > 当前 MemFree ≈8.6 GB，**全部 `NOT_RUN`**；**无 250/300 Ry 逐原子力对照**；HPC 包在 `00_项目管理/Phase21_HPC_submission_bundle/`。
- **P5 restraint**：正确 `SUBSYS/COLVAR/TORSION` + `CONSTRAINT/COLLECTIVE/RESTRAINT` 在 9 原子乙酰胺 K=50 上实际生效（30 步，CP2K CV −171.77° vs 目标 −168°，derived restraint 0.217 kcal/mol）；K=200 首步 SCF 不收敛；UPA 弛豫扫描仍 `PENDING`。
- **P6 T1**：11 行仍全部 `PENDING`，reviewer/date/signature 全空；Phase 21 只新增决策摘要，**未代签**；A/F 仍 `BLOCKED`；未执行任何 host/guest/complex QM。
- **总门控**：A T1=`BLOCKED`、B UPA QM=`PARTIAL`、C UPA 力场=`PARTIAL`、D DFT=`PARTIAL`、E 计算基础设施=`PASS`、F 局部 QM=`BLOCKED`、G 交叉力场=`NO_GO`、H 生产 MD=`NO_GO`；总体 `CONDITIONAL_GO`。
- **禁止（Phase 21 追加）**：把 250 Ry 写成生产精度；把 Phase 20 八步预优化写成收敛；仅凭最低能量挑选结构；忽略 RMS force/displacement；把错误扫描 mode 写成弛豫扫描；把请求角冒充实际有符号偏转；把单一 improper 曲率差全部归因于 K；修改 Phase 15 原始 frcmod；把乙酰胺结果冒充 UPA 本体；把未优化 MMFF 起始结构上的扫描写成平衡 QM 势能面；伪造 T1 签字；在 T1 未批准时执行 UPA–Zr₆ QM；生成没有三件套和 BSSE 证据的 E_int；启动生产级 MD/PMF/GCMC；把 `NOT_RUN`/HPC 包写成已执行或已获得结果。

### Phase 20（历史阶段，保留）
- **当前主报告**：`99_执行报告/Phase20_执行报告.md`；基线见 `00_项目管理/Phase20_基线与历史证据审计.md`；运行器与资源见 `00_项目管理/Phase20_CP2K运行器与资源基准报告.md`；门控见 `00_项目管理/Phase20_计算推进与门控矩阵.md`；采集器见 `04_MOF_MCOF/Phase20_CP2K采集器与状态分类审计.md`；主登记表见 `04_MOF_MCOF/Phase20_QM_master_run_summary.csv/json`；UPA QM 见 `03_UPA分子研究/Phase20_UPA_QM几何优化与电子结构报告.md`；improper 见 `03_UPA分子研究/Phase20_UPA局部improper_QM_MM验证报告.md`；T1 只读复核见 `04_MOF_MCOF/Phase20_T1审核复核_只读.json`。
- **P0 基线**：HEAD `812ed5a`（= `origin/main`；Phase 19 报告的 `8fd7b66` 是其后的交付物提交，不是冲突）；Phase 14–18 历史清单 missing 0 / changed 0；Phase 19 清单 193 行，任务要求修复 `test_phase19_collector.py` 乱码路径后**恰有 1 条 changed**（该文件，旧 `06f0dce1…` → 新 `48ca1b2b…`），清单文件本身未改写。测试基线 **265 项（264 通过、1 跳过）**。
- **P1 采集器**：Phase 19 把**中断的 Neutral c1 `GEO_OPT` 标成 `OK_ENERGY`**（SCF 收敛、`geo_opt_completed=false`、无 `exit_code`）。`phase20_collect_cp2k.py` 把 `GEO_OPT` 分支前置并强制“无完成标记即非 OK”，新增 `GEO_OPT_NOT_CONVERGED`、`VIBRATIONAL_INCOMPLETE`；几何步数改用 CP2K 2026.2 真实的 `OPT| Step number` / `OPTIMIZATION STEP:`，最后完成步能量与最后 SCF 能量分开保存。31 项测试。
- **P2 运行器**：Phase 19 未切换工作目录，`*-pos-1.xyz`/`*-1.restart`/`*-BFGS.Hessian` 曾写到项目根。`phase20_run_cp2k.sh` 先解析绝对路径再 `cd` 到输入目录，拒绝覆盖，启动前检查 `pgrep`/内存/磁盘，RSS 不可测时写 `RSS_UNAVAILABLE`（不写 0）。真实水二聚体 smoke 与 46 原子 GEO_OPT 均验证落盘位置。
- **P3 登记**：`Phase20_QM_master_run_summary.csv/json` 覆盖 Phase 18 对照 + Phase 19 全部 27 个输入 + Phase 20 新输入（约 50 个），逐项含输入/输出 SHA、状态、退出码、SCF、GEO_OPT、资源。
- **P4 UPA Neutral c1**：250 Ry `ENERGY_FORCE` 555 s / 8 674 MB；8 步有界优化后 `MAX_ITER` 停止，**`GEO_OPT_NOT_CONVERGED`**，最大力 8.40×10⁻³ Ha/bohr（阈值 4.5×10⁻⁴ 的 18.7 倍）；同几何 250 vs 300 Ry 能量差 **1.718 kcal/mol**、受力差 max 6.3% / RMS 11.6%；**无频率、N9⁺ 未执行**。250 Ry 不是生产精度。
- **P5 improper**：UPA 本体酰胺 `n-ns-c-o` 的 −30…+30° 刚性 QM 曲线 + 同几何 GAFF2；稠合芳环与 N9⁺ 咪唑未扫描；C16/C17 仍 `ATOMTYPE_UNVERIFIED`；原始 Phase 15 frcmod 字节未变。
- **P6 T1**：11 行审核仍全部 `PENDING`，reviewer/date/signature 全空；**未代签**；12 个 fragment 输入 0 个 `.out`；**仍无 E_int、无 BSSE、无吸附自由能**。
- **资源口径**：Phase 19 的 `peak_rss_mb=0` 是 WSL1 读不到 `VmHWM` 的采样失败；10.1 GB 有 `.resources` 证据（`scan_neutral_dev05`），5.6 GB 无文件证据；CP2K 自报 `Estimated peak process memory`（9 687 MiB @300 Ry、7 791 MiB @250 Ry）是估计值，不是 RSS。
- **总门控**：A T1=`BLOCKED`、B UPA QM=`PARTIAL`、C UPA 力场=`PARTIAL`、D DFT=`PARTIAL`、E 计算基础设施=`PASS`、F 局部 QM=`BLOCKED`、G 交叉力场=`NO_GO`、H 生产 MD=`NO_GO`；总体 `CONDITIONAL_GO`。
- **禁止（Phase 20 追加）**：把 `PREOPT_ONLY` 写成已优化结构、把 250 Ry 写成生产精度、由总能量接近推断受力收敛、把刚性扫描写成弛豫势能面、把酰胺一个 improper 写成 UPA 全部 improper 已验证。

### Phase 19（历史阶段，保留）
- **Phase 19 主报告**：`99_执行报告/Phase19_执行报告.md`；门控见 `00_项目管理/Phase19_计算推进与门控矩阵.md`；基线见 `00_项目管理/Phase19_基线与历史证据审计.md`；运行时见 `00_项目管理/Phase19_QM运行时与资源报告.md`；BSSE 解析见 `04_MOF_MCOF/Phase19_CP2K结果解析与BSSE审计.md`；Zr SCF 见 `04_MOF_MCOF/Phase19_Zr体系SCF收敛策略报告.md`；T1 审核包见 `04_MOF_MCOF/Phase19_T1结构化学审核资料包/`；UPA QM 见 `03_UPA分子研究/Phase19_UPA_QM几何优化与构象能报告.md`；improper 见 `03_UPA分子研究/Phase19_UPA_improper_QM扫描与GAFF2比较报告.md`。
- **P0 基线**：HEAD `8fd7b66`（= `origin/main`）；Phase 15 **214/214**、Phase 16 **157 行（3 条 doc 快照）**、Phase 17 **167 行（3 条 doc 快照）**、Phase 18 **145 行** 全部 missing 0 / changed 0。Phase 15/16/17 的 SHA 脚本**没有 `--verify` 模式**，传 `--verify` 会重写清单；本阶段改用只读的 `phase19_verify_manifests.py`。
- **P1 解析器**：Phase 18 采集器把 `[ABORT]` 一律当崩溃、且**完全不支持 `RUN_TYPE BSSE`**（BSSE 输出没有 `ENERGY|` 行，汇总表里的 `CP-corrected Total energy:` 会被误当总能量）。Phase 19 `phase19_collect_cp2k.py` 区分 12 种状态（含 `INPUT_ERROR`/`SCF_NOT_CONVERGED`/`SEGFAULT`/`OK_BSSE`/`OPERATOR_STOP`/`INCOMPLETE`），并从 5 个 `BSSE CALCULATION FRAGMENT CONF/SUBCONF` 子作业反算未修正 E_int、BSSE 校正与 CP 校正 E_int，再与打印表交叉校验（水二聚体：未修正 3.643、校正 +0.107、CP 后 3.750 kcal/mol，与 Phase 18 一致）。
- **P2 Zr SCF**：ZrO₂ 三原子模型上，**默认 Broyden(ALPHA 0.4) 100 步不收敛**，能量等幅振荡 0.11399 Ha（71.5 kcal/mol）；**`ALPHA 0.2` 54 步收敛**（E=−78.891520435529 Ha），`ALPHA 0.1` 67 步收敛（相差 0.008 kcal/mol），证明是同一个解。**84/130 原子片段仍未做 SCF 收敛测试**。`IGNORE_CONVERGENCE_FAILURE` 未使用。
- **P3 UPA 几何优化**：Neutral c1 在 **300 Ry / REL 80 / 30 Å / TZV2P / ANALYTIC / SMEAR OFF** 下执行，步 0 = −255.6329000513 Ha（与 Phase 18 `cutoff_300` 单点差 3×10⁻¹¹ Ha），步 1 = −255.6394388496 Ha（−4.10 kcal/mol），第 3 步 SCF 收敛后因资源停止；**未达 `MAX_FORCE 4.5e-4`，无频率，无构象扩展，N9⁺ 未执行**。状态 `GEO_OPT_PARTIAL`。
- **P4 improper**：建立刚性扫描（`RIGID_SCAN_NO_RELAXATION`）+ 同几何 Amber 26 `sander` 零步单点的比较管线；结果见 improper 报告。C16/C17 仍 `ATOMTYPE_UNVERIFIED`；AM1-BCC 仍 `PARTIAL`。
- **P5/P6**：T1 十项审核仍全部 `PENDING`，**无姓名/日期/签字/模型选择**；Phase 19 只重建资料包，**未代签**；因此**未执行任何 complex/host/guest QM，仍无 E_int、无生产 BSSE**。
- **运行时**：CP2K 2026.2 仅 WSL1 有；**WSL2 `Ubuntu-24.04` 本阶段可启动但没有 CP2K**（安装被禁止）。单作业峰值 RSS：ZrO₂ 4.19 GB、UPA 5.6 GB、geo_opt 估计 9.7 GB；**两个 CP2K 作业并行会进入 swap 并导致 OOM**，必须串行。WAVELET 泊松求解比 ANALYTIC 慢 5–6 倍，已否决。
- **环境**：PATH 上的 `python` 是 **3.8.10**，项目固定包是 3.12；必须 `py -3.12` + 手工 `PYTHONPATH`（`set_workspace_env.ps1` 在 3.8 上会抛错）。
- **总门控**：A T1=`BLOCKED`、B UPA QM=`PARTIAL`、C UPA 力场=`PARTIAL`、D DFT=`PARTIAL`、E CP2K 输入=`PASS`、F 局部 QM=`BLOCKED`、G 交叉力场=`NO_GO`、H 生产 MD=`NO_GO`；总体 `CONDITIONAL_GO`（仅方法学推进）。
- **禁止**：生产级 UPA@MOF-808 MD/PMF/GCMC、把真空 E_int 写成水相吸附自由能、把 MM 对和写成结合能、把 UPA 单点写成几何优化/频率验证、把部分优化的几何写成收敛结构、把未做 BSSE 的结果写成 BSSE-free、把 Neutral 与 N9⁺ 的总能量差写成质子化稳定性、把静态输入验证写成 CP2K 已解析、把文献/模型值写成本项目实测、伪造结构化学签字、Git commit/push。
