# 第十阶段｜MOF-808 多配位模型孔道与 UPA 几何计算报告

执行日期：2026-10-25（Asia/Singapore）。本阶段按来源 CIF 的实际结构门控，18 个 pristine 周期模型中 15 个完成统一 Zeo++ 横向运行，3 个保持阻断/失败空值。

## 新增且由真实模型支持的结果

- 视觉核对 Yang SI Table S1 印刷页 S2，生成 18 模型逐 Zr 位点/桥连配体 CSV/JSON；将表格行与原 ZIP 中周期 CIF、原子组成、甲酸根连接、孔水、Zr–O 距离和晶胞体积互核。三斜原胞与表内立方晶胞以四倍体积关系比较。
- Zeo++ 共同参数横向主比较：15 个模型；各自组成/每胞质量归一，分别保存 Di/Df/Dif、ASA、AV、通道维数、PSD 和敏感性输出。模型分组图为真实批次运行生成。
- Model I 高采样回归对照：PASS；对 V9 的 Di/Df/Dif、ASA、AV 和维数逐项匹配。官方 Zeo++ EDI 回归 5/5 通过。
- UPA 多模型硬球静态/取向路径筛选：7 个分层代表模型；保留姿态试探、代表姿态 SDF 和周期路径网格。状态表见 UPA 报告。
- UPA 周期内部路径网格共 49 条记录：4 条有限网格几何见证，45 条在本次模型/采样下未找到。
- 全套回归：Ran 92 tests in 7.241s; OK (skipped=1); process exit 0；完整逐项输出保存在 `07_科研代码/logs/V10_full_tests_2026-10-25.log`。
- γ-CD-K CCDC 结构身份和溶剂/晶相交叉核验更新，但 CCDC component-name/refcode 与 γ-CD-MOF 文献关系仍未解决；未知/部分占位客体阻断定量孔隙分析。

## 结构门控

|模型|状态|主要原因|
|---|---|---|
|I|PASS_MODEL_POROSITY_PROVISIONAL|通过模型级门控|
|II|PASS_MODEL_POROSITY_PROVISIONAL|通过模型级门控|
|III|PASS_MODEL_POROSITY_PROVISIONAL|通过模型级门控|
|IV|PASS_MODEL_POROSITY_PROVISIONAL|通过模型级门控|
|V|PASS_MODEL_POROSITY_PROVISIONAL|通过模型级门控|
|VI|BLOCKED_BEFORE_ZEOPP|TABLE_S1_DERIVED_ATOM_COUNTS_MISMATCH|
|VII|BLOCKED_BEFORE_ZEOPP|PERIODIC_FORMATE_CONNECTIVITY_COUNTS_MISMATCH|
|VIII|PASS_MODEL_POROSITY_PROVISIONAL|通过模型级门控|
|IX|PASS_MODEL_POROSITY_PROVISIONAL|通过模型级门控|
|X|PASS_MODEL_POROSITY_PROVISIONAL|通过模型级门控|
|XI|PASS_MODEL_POROSITY_PROVISIONAL|通过模型级门控|
|XII|PASS_MODEL_POROSITY_PROVISIONAL|通过模型级门控|
|XIII|PASS_MODEL_POROSITY_PROVISIONAL|通过模型级门控|
|XIV|PASS_MODEL_POROSITY_PROVISIONAL|通过模型级门控|
|XV|PASS_MODEL_POROSITY_PROVISIONAL|通过模型级门控|
|XVI|PASS_MODEL_POROSITY_PROVISIONAL|通过模型级门控|
|XVII|PASS_MODEL_POROSITY_PROVISIONAL|通过模型级门控|
|XVIII|BLOCKED_BEFORE_ZEOPP|TABLE_S1_DERIVED_ATOM_COUNTS_MISMATCH;TABLE_S1_PORE_WATER_COUNT_MISMATCH|

Model VI 的 Table S1 期望式比 CIF 多 4 个 H；VII 的表列 κ1-formate 与 CIF 几何诊断 22 κ1 + 1 κ2 + 1 μ2 不一致；XVIII 的表列无孔水而 CIF 有 10 个 unbound H₂O，且组成与表格差异相符。三者未通过，不补氢、不删水、不猜测修复。模型 IX–XIV/XVI 的 Table S1 孔水按两 tetrahedral pore/cell 的解释换算，原文未明确倍数，已作为推断标出；所有已报道孔水原样保留。

## 适用边界与未成立结论

所有 MOF-808 结果均为文献理论周期 CIF 几何，不等于专家节点化学批准或本项目实际合成批次。孔内水质量纳入每胞归一；aqua/hydroxo 节点端基不作自由水删除。 Monte Carlo 单次估计不是置信区间，Zeo++ 此 CLI 的种子不可设。
UPA 筛选未计算吸附/结合能、溶剂化、热力学概率、扩散系数或外表面进入；几何路径是周期模型内有限分辨率硬球见证。路径未发现不证明不存在通道。微观态比例、实际装载率和释放率均未建立。
未做本项目湿实验、UPA 含量测定、PXRD/BET/ICP、细胞或动物实验。MOF-808 模型几何不构成药物适配/稳定性因果结论；γ-CD-K 不因不可定量而判定无效。动物 PK/DSS/TNBS 保持 NO-GO。

## 下一阶段最重要的证据

先确认真实批次与端基/调节剂/活化状态，再做空白水相及拟用介质稳定性（PXRD/BET、Zr 与 BTC 浸出）；验证 UPA 母体分析、无材料回收、直接固体提取和分相质量平衡后再研究装载/释放。具体证据层级见候选筛选报告。

## 复现入口

- `07_科研代码/scripts/run_v10_yang_audit.py`：Table S1 与 CIF 化学结构门控。
- `07_科研代码/scripts/run_v10_yang_zeopp_batch.py`：15 个过门模型共同参数主比较和 raw outputs。
- `07_科研代码/scripts/sample_upa_v10_multimodel_geometry.py`：多模型 UPA 硬球筛选与取向路径。
- `07_科研代码/scripts/audit_v10_ccdc_gamma_cd.py`、`generate_v10_reports.py`：CCDC 交叉核验和报告/图自动生成。
- 命令退出码、测试输出与 SHA-256 清单见 `07_科研代码/logs/V10_执行命令与结果SHA256清单.md` 与 `99_执行报告/V10_成果SHA256_2026-10-25.csv`。
