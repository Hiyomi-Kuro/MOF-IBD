# UPA 在多个 MOF-808 周期模型中的几何容纳与路径筛选（V10）

本报告只描述周期模型中的硬球几何筛选。UPA 中性、N9+、N17+ 是建模微观态；各态由已有 MMFF94s 最低能构象 SDF 提供，不据此推断介质中比例，也不跨电荷态比较真空 MMFF 绝对能。

输入核验：原 SDF 共 15 条（neutral/N9+/N17+ 分别 5/5/5 条），逐条核对分子式、形式电荷、显式氢、CIP 立体中心、质子化 N 位点和收敛标志。SDF 上游采用 ETKDGv3, one thread per state, deterministic state-specific seeds，MMFF94s, gas phase, up to 1000 iterations；随机种子基值 20261023，各状态在基值上递增 997；每态请求 100 个构象，按态内最低能 ±10.0 kcal/mol 保留，输出供筛选的低能 SDF 构象。

静态姿态采样：每模型/微观态 200 次，均匀抽取现有 SDF 构象并随机单位四元数，半径比例 0.90/1.00/1.10。命中比例是采样器命中率，不是装载概率。路径采用 8×8×8 空间网格、12 个四面体旋转方向、15° 方向边插值和 0.50 Å 平移边插值。

周期内部路径从最佳采样姿态附近 27 个网格中心与旋转自由度检查；目标为沿 a 方向半个周期的另一侧。没有构建有限晶面、孔口或外部溶液，因此不能推出外表面进入。

|模型|Table S1 端基组|保留孔内水/胞|微观态|无碰撞数/200（半径 0.9/1.0/1.1）|路径 1.0|路径 0.9/1.1（只对 neutral/N17+）|
|---|---|---:|---|---|---|---|
|I|μ2-formate 基线|0|neutral_free_base|12 / 6 / 4|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|I|μ2-formate 基线|0|protonated_N9|11 / 9 / 7|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|未测 / 未测|
|I|μ2-formate 基线|0|protonated_N17|11 / 10 / 5|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|II|混合端基|0|neutral_free_base|15 / 9 / 5|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|II|混合端基|0|protonated_N9|12 / 7 / 6|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|未测 / 未测|
|II|混合端基|0|protonated_N17|10 / 7 / 5|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|V|μ2-formate + hydroxo/aqua|0|neutral_free_base|15 / 10 / 7|PATH_FOUND_GRID_APPROXIMATION|PATH_FOUND_GRID_APPROXIMATION / PATH_FOUND_GRID_APPROXIMATION|
|V|μ2-formate + hydroxo/aqua|0|protonated_N9|17 / 13 / 10|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|未测 / 未测|
|V|μ2-formate + hydroxo/aqua|0|protonated_N17|10 / 8 / 6|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|VIII|κ2-formate|0|neutral_free_base|20 / 14 / 11|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|VIII|κ2-formate|0|protonated_N9|13 / 11 / 9|PATH_FOUND_GRID_APPROXIMATION|未测 / 未测|
|VIII|κ2-formate|0|protonated_N17|16 / 12 / 9|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|XI|μ2-formate + 保留孔水|6|neutral_free_base|19 / 15 / 8|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|XI|μ2-formate + 保留孔水|6|protonated_N9|17 / 13 / 10|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|未测 / 未测|
|XI|μ2-formate + 保留孔水|6|protonated_N17|22 / 17 / 9|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|XV|κ1-formate + aqua|0|neutral_free_base|13 / 10 / 6|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|XV|κ1-formate + aqua|0|protonated_N9|12 / 9 / 6|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|未测 / 未测|
|XV|κ1-formate + aqua|0|protonated_N17|12 / 10 / 6|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|XVI|hydroxo/aqua + 保留孔水（高采样 AV 极低端）|10|neutral_free_base|13 / 12 / 6|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|
|XVI|hydroxo/aqua + 保留孔水（高采样 AV 极低端）|10|protonated_N9|12 / 8 / 5|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|未测 / 未测|
|XVI|hydroxo/aqua + 保留孔水（高采样 AV 极低端）|10|protonated_N17|9 / 6 / 5|NOT_FOUND_UNDER_MODEL_AND_SAMPLING|NOT_FOUND_UNDER_MODEL_AND_SAMPLING / NOT_FOUND_UNDER_MODEL_AND_SAMPLING|

## 方法和文件

逐试探姿态保存在 `V10_UPA_多模型几何路径/UPA_v10_static_pose_trials.csv`；在 scale 1.0 下有非重叠构型时，保存其带元数据 SDF。逐条路径含网格点序列、姿态、试探计数和状态，见 `UPA_v10_periodic_paths.json`。

主筛选模型在高采样孔隙结果后按化学类别分层：I（μ2-formate 基线）、II（混合端基）、V（μ2 + hydroxo/aqua）、VIII（κ2-formate 且高 Df）、XI（μ2 + 保留孔水）、XV（κ1 + aqua）和 XVI（aqua/hydroxo + 保留孔水，AV 低端）；并未只按最大孔径选样。

## 结论边界

- PATH_FOUND_GRID_APPROXIMATION 只是一条在给定硬球半径、周期晶胞和有限网格上的几何见证；NOT_FOUND_UNDER_MODEL_AND_SAMPLING 不是证明不存在通路。
- 结果未包含主客体能量、溶剂、对离子、框架柔性、配体/水移动或扩散动力学。没有经过验证的 Zr6–BTC–端基–UPA 统一参数和参考实验，本阶段不计算吸附能或 MD。
- 项目实际批次证据固定为 NO；不推断载药量、释放率、安全性或体内行为。
