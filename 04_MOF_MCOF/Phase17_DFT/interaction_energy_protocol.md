# Phase 17｜UPA–Zr6 局部相互作用能协议（未执行）

**状态：** `NOT_EXECUTED`；`BLOCKED_BY_T1_CHEMISTRY_REVIEW` + `BLOCKED_BY_DFT_CONVERGENCE`

## 1. 定义

对每个构型，使用**同一冻结几何**计算三个单点：

```
E_int = E_complex - E_host(R_complex) - E_guest(R_complex)
ΔE_def = [E_host(R_complex) - E_host(R0)] + [E_guest(R_complex) - E_guest(R0)]
E_int_corrected = E_int + BSSE
```

- Host 与 guest 的坐标必须从复合物中直接提取，不能各自重新优化；
- 三者的 XC、D3、基组、赝势、CUTOFF、REL_CUTOFF、EPS_SCF、smearing、盒子、Poisson 必须完全一致；
- 净电荷：Neutral complex 0 = host 0 + guest 0；N9⁺ complex +1 = host 0 + guest +1；
- 有限簇不为了“电中性”而随意加反离子。

## 2. 收敛判据

- 200/250/300 Ry 的 E_int 变化 ≤0.5–1.0 kcal/mol；
- REL_CUTOFF 60/80/100 与盒子 35/40/45 Å 的 E_int 变化同量级；
- 基组 TZVP/TZV2P 的 E_int 变化必须报告；
- SCF 1e-6，必要时 1e-7；三者的 SCF 收敛与电子占据必须一致；
- 不满足则标记 `NOT_CONVERGED`，不得输出正式 E_int。

## 3. BSSE

- 优先：ghost-basis counterpoise（同一坐标、同一基组）；
- 若 CP2K 2026.2 不能可靠实施：做 TZVP/TZV2P 敏感性，并明确写“未做 BSSE 修正”；
- 不把未修正结果称为 BSSE-free。

## 4. 多构型

- 至少比较多个化学靶向姿态；
- 单个构型的 E_int 不是热力学平均；
- Neutral 与 N9⁺ 的差值不能解释为生理 pH 下的相对稳定性。

## 5. 解释边界

真空局部 E_int ≠ 水相吸附自由能 ≠ 周期材料吸附能 ≠ 载药量 ≠ 释放速率。
