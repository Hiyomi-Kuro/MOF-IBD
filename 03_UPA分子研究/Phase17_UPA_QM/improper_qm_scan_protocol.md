# Phase 17｜UPA improper / 平面性 QM 验证协议（未执行）

**状态：** `QM_REFERENCE_PENDING` / `NOT_EXECUTED`
**原因：** 本机当前没有可运行的 QM 程序（见 `software_probe.json`：CP2K 仅在 WSL 中，WSL 启动失败；无 xtb/ORCA/Psi4/sqm）。

## 1. 目标

用 QM 约束扫描给出以下自由度的参考势能曲线，再与 GAFF2 improper 的 MM 势能曲线比较：

1. 酰胺 C5 的 `X–X–c–o`（中心 C5，匹配 N1/O1/N2）；
2. 稠合芳环 `X–X–cc–X` / `X–X–cd–X`（中心 C10/C11/C12/C14/C17 等）；
3. N9⁺ 的咪唑 N–H 平面（中心 N3，K=1.1）；
4. N17⁺ 的吡嗪 N–H 平面（中心 N4，探索性）。

## 2. 方法

- 泛函：PBEsol-D3(BJ)，与主 DFT 方法一致；
- 基组：TZV2P-MOLOPT-GTH；GTH-PBE 赝势；
- CUTOFF 250 Ry（先用 200/250/300 Ry 做小分子收敛）；
- 盒子 30 Å，`PERIODIC NONE`，`PSOLVER ANALYTIC`；
- SCF 1e-6，MAX_SCF 100；先比较 smearing ON/OFF 与 HOMO-LUMO gap；
- 约束：固定被扫描的 out-of-plane 坐标（或二面角），其余原子优化；
- 扫描范围：0–30°，步长 5°；必要时 ±40°；
- 每个点记录：总能量、SCF 收敛、约束值、残余力、Mulliken 电荷。

## 3. 与 GAFF2 比较

- 从 `frcmod` 读取 K、phase、pn，按 GAFF2 improper 函数计算同一坐标下的 MM 能量；
- 比较曲线形状、曲率、零点位置；**不得**只比较一个点的能量；
- 若通用 improper 不能重现 QM 趋势，记录具体项，建立独立候选参数（新文件、新 SHA），不覆盖原 frcmod；
- 不得为了“更好看的平面结构”任意提高 K。

## 4. 输出（未来）

- `improper_QM_<state>_<term>.csv`：扫描坐标、QM 能量、MM 能量；
- 拟合报告与候选参数（若需要），标注 `CANDIDATE_PARAMETER`；
- 结论只能写“在该 QM 方法/模型下”，不能写成生产级力场验证。

**本阶段没有运行任何 QM 扫描。**
