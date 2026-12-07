# V9｜候选结构证据升级与GO/NO-GO

## 当前阶段判断

| 体系/模型 | V9状态 | 依据 | 尚未通过的证据门 |
|---|---|---|---|
| γ-CD-K CCDC 1967053 | `EXPERIMENTAL_PHASE_MATCH_PENDING`; `NO_GO_FOR_PORE_METRICS` | CIF可读，晶胞/组成与论文ε·tol候选相相符；来源登记含原件与审计JSON | 部分占位、甲苯/未解析溶剂；CCDC refcode/“α-cyclodextrin”标签冲突；非本项目实批次；不做去客体假设 |
| γ-CD-K CCDC 1967054/55 | `EXPERIMENTAL_PHASE_MATCH_PENDING`; `NO_GO_FOR_PORE_METRICS` | 结构位点有序，分别像ε/δ相 | SQUEEZE未知客体导致质量/孔容归一不可靠；未匹配实批次 |
| Yang 2021 MOF-808 Model I | `STRUCTURE_MODEL_READY` / `MODEL_GEOMETRIC_POROSITY`; 专家审查与批次匹配待定 | 具来源的周期DFT CIF、312位点、完整占位；模型I来源支持的节点/端基；Zr–O邻接几何合理；Zeo++原始输出留档 | 理论模型而非单晶/项目批次；Model I节点端基与实际批次未核；`EXPERT_APPROVAL_PENDING`, `BATCH_MATCH_PENDING` |
| UPA@Model I几何 | `UPA_GEOMETRY_ONLY` | 三个微观态多姿态刚性无碰撞放置；各有`GEOMETRIC_PATH_IN_MODEL`周期内路径 | 有限晶面、孔口进入、旋转自由度、能量/溶剂/柔性未模拟；不等于扩散或装载 |
| 项目UPA装载/释放 | `UPA_LOADING_NOT_MEASURED` | 没有实验室原料、仪器数据或制剂记录 | Stage 0 CoA/分析验证、实批次身份与完整质量平衡均待做 |
| SBA-15 | `EXPERIMENTAL_BATCH_PENDING` | 仅作非MOF对照 | 无本地实批次孔结构、Si浸出和UPA数据 |
| UPA/alginate无MOF | `STAGE_2_NOT_STARTED` | 保留为后续简化对照 | Stage 0/1未通过 |

## GO/NO-GO门

| Gate | V9决策 |
|---|---|
| 真实来源文件/自动技术解析 | `GO`：4个新来源原件事件已独立建V9 ledger；ZIP预检、27个CIF成员清单和原件/衍生哈希可追踪；三份CCDC选取含原子坐标块而非首数据块。 |
| γ-CD-K候选孔隙模型 | `NO-GO`：1967053未解占位/客体/身份冲突，1967054/55含未知SQUEEZE溶剂。 |
| MOF-808周期理论模型 | `GO_MODEL_ONLY`：仅允许Yang Model I做来源明确、端基模型有论文支持的几何孔隙计算；不转化为实批次结论。 |
| UPA宿主内部几何 | `GO_MODEL_ONLY`：Model I静态pose与周期路径测试已完成；只表示刚性周期模型中找到几何构型/路由。 |
| 跨材料UPA载量排序 | `NO-GO`：没有任何项目UPA装载实测且模型与批次未匹配。 |
| 细胞/动物PK/DSS/TNBS | `NO-GO`：材料、方法、真实装载及安全门未通过。 |

## 排序结论

不更改V8的条件性对照顺序，不宣布新的TOP1。γ-CD-K有真实CCDC来源，但恰处于非目标溶剂转化相且有未解客体；MOF-808 Model I打通了一个理论模型孔隙与UPA几何流程，但尚无实际材料匹配。两者的证据类型不同，不能用模型计算完成程度替代药效/制剂性能。下一步需要结构研究者签核Model I端基并与批次PXRD/活化记录匹配，同时由实验室先做UPA CoA、分析验证和无材料完整回收/空白相稳定性。
