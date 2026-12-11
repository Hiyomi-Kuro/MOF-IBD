# Phase 25 Neutral UPA 优化器筛选与续算报告

**日期：** 2026-12-11
**状态：** `WAIT_FORCE_QC`
**一句话：** 四种优化器方案与续算生成器已完成并可测试；因为没有通过 QC 的 cutoff，**正式筛选输入一个也没有生成，筛选与续算均未运行**。

---

## 1. 停点链

```
cutoff_force_qc = NOT_RUN（无 250/300 真实数据）
        ↓（未满足）
optimizer_screen = WAIT_FORCE_QC（输入未生成）
        ↓
screen_qc        = 未生成
        ↓
s1..s4           = 未生成
        ↓
geometry_evidence = 不存在
```

## 2. 筛选设计（结果产生前已冻结）

| 方案 | 优化器 | Trust radius |
|---|---|---|
| A | BFGS | default |
| B | BFGS | 0.10 Å |
| C | BFGS | 0.05 Å |
| D | LBFGS | default |

共同条件：Neutral UPA、46 原子、charge 0、multiplicity 1、通过 QC 的 cutoff、PBEsol-D3(BJ)、TZV2P-MOLOPT-GTH、REL_CUTOFF 80 Ry、30 Å box、ANALYTIC、SMEAR OFF、MAX_ITER 20。

生成器 `phase25_upa_screen.build_inputs()`：

- 先调用 `phase25_force_compare.validate_qc()`；QC 不通过直接 `ScreenError`，不写任何输入；
- 校验参考几何 SHA（`8d286567…fb1c492`）；
- 四个输入去掉 `PROJECT`/注释/优化器行后逐字符相同，否则拒绝；
- 每个候选独立目录、独立 input SHA。

## 3. 选择规则（未修改）

`SELECTION_RULE` 版本 `phase24-screen-rule-v1`，SHA-256
`869bd05368c539cbe69d30ba8e0d0fa5bc92d59c73e4012bef9cb0e4432c6f9c`。

- MAX_FORCE 相对下降 ≥ 5%；
- 第一名与第二名 score 差 ≥ 0.02；
- 不以总能量最低为标准。

Phase 25 增加一条更严格的验收：**少于两个有效候选时 `selected=null`**，因为无法证明 0.02 的差距。规则字典与 SHA 未改。

## 4. 真实筛选验收（尚未发生）

每个候选必须具备：input/output、exit code、resources、jobmeta、SCF 正向收敛、无 SCF failure、完整 trajectory、独立最后一帧、WFN、restart、全部 SHA、target build fingerprint、几何合理性。

MAX_ITER 达到 20 不等于几何收敛；若没有候选满足规则，`selected=null`，不得强行选择。

## 5. 续算（未发生）

`phase25_build_upa_inputs.py`：

- s1…s4，每阶段默认 MAX_ITER 50；
- 每阶段独立 PROJECT/目录/input/output/resources/WFN/restart/trajectory/final XYZ；
- 下一阶段几何只取上一阶段 trajectory 最后一帧；禁止第 0 帧；
- 上一阶段 WFN QC 必须 `wfn_upa_verified=true` 才能复制 WFN；
- 输入坐标与源最后一帧差 ≤1×10⁻⁸ Å，否则拒绝；
- s1 已达到四项收敛即停止，不机械跑满 200 步。

## 6. 测试

`test_phase25_upa_screen.py` 8 项：

- 无 cutoff QC → 拒绝；
- 错误 cutoff → 拒绝；
- 四个输入仅优化器不同；
- 规则 SHA 冻结；
- 有第二名的胜出；
- 单一有效候选不能胜出；
- 无输出不能胜出；
- 规则 SHA 篡改被拒绝。

## 7. 不能得出的结论

- 没有任何真实筛选结果，不能声称某个优化器更好。
- 不能把 20 步筛选当作收敛几何。
- 不能在看结果后修改规则；如规则本身有科学问题，需独立方法审计并取得用户确认。
