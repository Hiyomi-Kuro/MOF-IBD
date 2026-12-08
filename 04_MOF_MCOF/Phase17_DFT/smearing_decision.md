# Phase 17｜有限簇 smearing 决策（未执行）

Phase 16 模板使用 `&SMEAR ON` + `FERMI_DIRAC` 300 K + `ADDED_MOS 20`。本阶段无法运行
SCF，因此不能声称该设置合适。

## 决策顺序

1. 先用 `SMEAR OFF` 跑 T1 / UPA / complex；记录 SCF 步数、是否收敛、HOMO-LUMO gap；
2. 若 OFF 收敛且占据为整数（0/1），这是首选；
3. 若 OFF 不收敛，再开 `SMEAR ON`，但必须报告：
   - 每个自旋通道的占据数；
   - 电子熵项（`-TS`）与总能量；
   - 是否出现 0.01–0.99 的分数占据；
   - host / guest / complex 是否使用完全相同的 smearing 设置；
4. 不得为了让 SCF 收敛而默认保留 smearing；
5. 若使用 smearing，E_int 必须用同一 smearing 的 E_complex/E_host/E_guest，不能混用。

**本阶段没有运行任何 SCF，因此 smearing 仍是 `UNVERIFIED`。**
