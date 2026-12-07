# Upadacitinib（UPA）完整分子分析

## 1. 分子身份与固态形式

本项目分析对象为upadacitinib中性母体游离碱，PubChem CID 58557659，异构SMILES：

`CC[C@@H]1CN(C[C@@H]1C2=CN=C3N2C4=C(NC=C4)N=C3)C(=O)NCC(F)(F)F`

母体分子式 C17H19F3N6O；RDKit平均分子量380.374 g/mol，精确质量380.157244 Da。标签中的药用原料为半水合物 C17H19F3N6O·0.5H2O，分子量389.38。二者用于计算、称量和定量时必须区分；处方称量按药品实际水合形态/含量校正，分子孔道尺寸按母体结构讨论。立体化学标示为(3S,4R)。

![UPA二维结构](/D:/Download/Codex/MOF_IBD/03_UPA分子研究/UPA_2D.png)

## 2. 理化描述符

| 描述符 | 数值 | 性质/来源 |
|---|---:|---|
| HBD | 2 | RDKit/PubChem |
| HBA | RDKit Lipinski 3；PubChem Cactvs 6 | 算法定义不同，保留来源，不强行统一 |
| 可旋转键 | 3 | RDKit/PubChem |
| TPSA | 78.32 Å² | 计算描述符 |
| cLogP | RDKit 2.908；PubChem XLogP3-AA 2.7 | 计算算法值，不等于实测分配系数 |
| pKa | 约4.7 | FDA临床药理审评资料，弱碱 |
| pH 7.4分配/partition报告值 | 约2.5 | FDA审评报告的pH相关值；与XLogP不是同一参数 |
| 水溶解度 | 受pH影响显著 | FDA标签报告在37°C、pH2–9范围约38至低于0.2 mg/mL |

以pKa=4.7的单碱Henderson–Hasselbalch模型计算，UPA质子化比例约为：pH1.2时99.997%、pH3时98.0%、pH4.7时50%、pH6.8时0.79%、pH7.4时0.20%。这是理想稀溶液中的计算估计，不是测量值；局部离子强度、溶剂、盐型、固态溶出和活度系数均会影响实际行为。

## 3. 构象与尺寸

使用RDKit ETKDGv3生成并以MMFF94s优化88个中性游离碱构象。最低能构象的范德华包围盒约16.44 × 8.944 × 6.905 Å；构象集合的长轴约13.239–16.75 Å，短轴维度范围约5.769–8.906 Å。该几何仅描述真空构象外形，不是动力学直径，也不包含晶格柔性、溶剂化壳层、质子化、孔窗涨落或吸附能。用于孔道匹配时只作“窗口是否可能进入”的筛选，不能换算成载药率。

## 4. 对材料设计的含义

- 在低pH环境下UPA预计主要质子化，水相溶解度、表面静电和框架/配体相互作用可能改变；进入较高pH区后中性比例升高，可能改变沉淀与解吸。
- 中性母体的TPSA和氢键位点可参与氢键/偶极相互作用；多氮芳杂环、酰胺和CF3基团可能改变局部疏水/极性匹配。该机制属于假设，应以吸附等温线和完整药物回收验证。
- MOF-808名义窗口约14 Å，相比UPA最小截面有几何余量，但最长尺寸接近主笼，不能由孔径推算可装载量。γ-CD-K MOF孔窗约4–8 Å，处在边界；需要验证湿态通道能否进入完整分子。
- MOF的金属、配体及缺陷会影响浸出和药物稳定。Fe/Ce/Cu材料需额外进行金属离子浸出、氧化应激/UPA完整性检查。

## 5. 当前可交付计算

RDKit计算脚本：`07_科研代码/scripts/upa_rdkit_descriptors.py`。分子描述符JSON/CSV、构象尺寸CSV、最低能构象SDF和2D结构PNG均位于 `03_UPA分子研究/`。全部数值带有来源类型；没有实施量子化学、蛋白靶点对接、MOF吸附模拟、MD或装载量回归。

## 主要来源

- [PubChem UPA CID 58557659](https://pubchem.ncbi.nlm.nih.gov/compound/58557659)
- FDA clinical pharmacology review，2019，项目文件 `UPA/pdf/211675Orig1s000ClinPharmR.pdf`
- [FDA 2025标签](https://www.accessdata.fda.gov/drugsatfda_docs/label/2025/211675Orig1s028%2C218347Orig1s005lbl.pdf)
- RDKit ETKDGv3/MMFF94s本地计算结果，见上述JSON/CSV。
