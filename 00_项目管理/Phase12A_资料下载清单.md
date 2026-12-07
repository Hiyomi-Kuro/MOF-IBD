# Phase 12A 资料下载清单（2026-12-07）

> 本清单只登记“下一步真正需要的外部资料”，不按主题相关性凑数。完整 18 字段逐项登记见同目录 `Phase12A_资料下载清单.csv`；本 Markdown 对 P0/P1 逐项展开，P2 用汇总表，CSV 为准。

## 0. 先看结论

- 项目已有：20 篇 IBD 论文 PDF+MD、UPA 文献索引 17 PDF + 18 MD（35/37 ledger 项 SHA 匹配）、FDA ClinPharm 审评、Ohshima 2026（PDF+MD）、Pan 2025（PDF+SI+MD）、Yang 2021 主文+SI+CIF ZIP、Hsieh 2026 主文+15 页 SI、Bůžek 2024、Si 2025、Liang 2026、Zhao 2025、3 份 CCDC CIF、7 份 FDA 标签、2 份 ACG 摘要、4 篇 PMC 全文、13 个 PubChem JSON。**这些不要重复下载。**
- UPA 语料已重定位到 `01_科研文献/UPA文献索引/`：17/19 PDF、18/18 MD，SHA 全匹配；FDA ClinPharm 已补到 `Phase12_补充资料/PBPK_UPA/web_pages/`；只剩 `PSG_211675.pdf`（可选）。**不恢复旧 `UPA/pdf`/`UPA/md` 目录。**
- P0 5 项已全部在库（FDA ClinPharm、Yang 2021、Hsieh 2026、Ohshima 2026、Pan 2025）；**实际待下载 0 项**。
- P1 20 项、P2 13 项（含已定位、无需下载的 UPA/PBPK 文献；实际待取以 CSV 的 `status` 为准）。P1 中以 UPA PBPK/制剂、MOF-808 水/节点 DFT、鞣花酸 UC/MOF 为主；P2 为扩展与数据库元数据。
- 不下载：完整 QMOF/ARC-MOF/CoRE/CSD 数据库、原始 FASTQ、Hsieh 原始数据（作者明确不共享）。

## 1. 保存目录规划

```text
01_科研文献/Phase12_补充资料/
  PBPK_UPA/papers/pdf/            UPA PBPK、PK/暴露-反应、监管审评
  UPA_制剂与分析/papers/pdf/       UPA 制剂、递送、稳定性指示分析
  DFT/papers/pdf/                 Zr-MOF 节点/周期 DFT、簇模型
  MD/papers/pdf/                  MOF-808 力场、水/离子、PMF
  MonteCarlo/papers/pdf/          液相 MC、GCMC/CMC-GCMC
  MOF_稳定性/papers/pdf/          MOF-808 水相/缓冲液稳定性
  鞣花酸_IBD/papers/pdf/          鞣花酸 UC/CD 人体/动物证据
  鞣花酸_MOF/papers/pdf/          鞣花酸作为配体/客体的 MOF
  IBD_生物信息学/web_pages/md/     数据集元数据与访问说明
  MOF_数据库/web_pages/md/         数据库版本/许可/字段说明
02_GitHub工具/Phase12_工具文档/    软件官方文档与版本页
11_公共组学数据/Phase12/<dataset>/ 仅 processed matrix + metadata
```

文件命名：`FirstAuthor_Year_ShortTitle_DOI.pdf`；网页 Markdown 必须保留原始 URL、标题、访问日期、来源机构。

## 2. P0 逐项

### P0-1｜U02｜Clinical Pharmacology and Biopharmaceutics Review(s), NDA 211675 (upadacitinib)

- **第一作者/年份：** US FDA 2019
- **DOI/PMID/官方编号：** NDA 211675
- **原始来源：** https://www.accessdata.fda.gov/drugsatfda_docs/nda/2019/211675Orig1s000ClinPharmR.pdf
- **全文开放：** OFFICIAL_PUBLIC；**Supporting Information：** NO
- **本地副本：** ALREADY_LOCAL (01_科研文献/Phase12_补充资料/PBPK_UPA/web_pages/)；**当前缺少：** None; local PDF SHA-256 9511058a...e24 matches the 2026 ledger
- **为什么必须：** Primary source for UPA pKa 4.7, solubility, and the applicant PBPK model; currently only secondary citations remain
- **优先级/机构权限：** P0 / NO
- **建议文件名/格式：** `FDA_2019_211675_ClinPharmR.pdf` / pdf
- **项目保存路径：** `01_科研文献/Phase12_补充资料/PBPK_UPA/web_pages/FDA_2019_211675_ClinPharmR.pdf`
- **下载后核验：** No download; page 8 Table 1 confirms pKa 4.7, 0.2 mg/mL water solubility, hemihydrate MW 389.38
- **状态：** `ALREADY_AVAILABLE`

### P0-2｜M01｜Monte Carlo Approach for Liquid-Phase Adsorption of Drugs in Metal-Organic Frameworks

- **第一作者/年份：** Ohshima 2026
- **DOI/PMID/官方编号：** DOI 10.1021/acsomega.5c12120; PMID 42004324; PMC13084436
- **原始来源：** https://doi.org/10.1021/acsomega.5c12120
- **全文开放：** YES；**Supporting Information：** YES
- **本地副本：** ALREADY_LOCAL (PDF + MD in MonteCarlo/papers/{pdf,md}/)；**当前缺少：** None; PDF + PMC Markdown both present
- **为什么必须：** The core reference for liquid-phase MC; shows conventional 1-bar GCMC fails and solvent must be included
- **优先级/机构权限：** P0 / NO
- **建议文件名/格式：** `Ohshima_2026_Liquid_phase_MC_drug_MOF_10.1021-acsomega.5c12120.pdf` / pdf
- **项目保存路径：** `01_科研文献/Phase12_补充资料/MonteCarlo/papers/pdf/Ohshima_2026_Liquid_phase_MC_drug_MOF_10.1021-acsomega.5c12120.pdf`
- **下载后核验：** No download; verify PDF/MD SHA in Phase12A_新增资料迁移账本_2026-12-07.csv
- **状态：** `ALREADY_AVAILABLE`

### P0-3｜M02｜Thermodynamics of alkali metal ion uptake from aqueous solution in MOF-808

- **第一作者/年份：** Pan 2025
- **DOI/PMID/官方编号：** DOI 10.1039/d5sc01596k; PMID 40486735; PMC12143298
- **原始来源：** https://doi.org/10.1039/d5sc01596k
- **全文开放：** YES；**Supporting Information：** YES
- **本地副本：** ALREADY_LOCAL (PDF + SI + MD in MD/papers/{pdf,md}/ and MD/supporting_information/)；**当前缺少：** None; PDF + 36-page SI + PMC Markdown all present
- **为什么必须：** The only credible MOF-808 flexible force field + aqueous ion free-energy study identified; starting point for MD feasibility
- **优先级/机构权限：** P0 / NO
- **建议文件名/格式：** `Pan_2025_MOF808_ion_uptake_force_field_10.1039-d5sc01596k.pdf` / pdf
- **项目保存路径：** `01_科研文献/Phase12_补充资料/MD/papers/pdf/Pan_2025_MOF808_ion_uptake_force_field_10.1039-d5sc01596k.pdf`
- **下载后核验：** No download; verify PDF/SI/MD SHA in Phase12A_新增资料迁移账本_2026-12-07.csv
- **状态：** `ALREADY_AVAILABLE`

### P0-4｜M05｜Yang 2021 MOF-808 periodic and cluster DFT (main + SI + CIF ZIP)

- **第一作者/年份：** Yang 2021
- **DOI/PMID/官方编号：** DOI 10.1039/D1MA00330E
- **原始来源：** https://doi.org/10.1039/D1MA00330E
- **全文开放：** YES；**Supporting Information：** YES
- **本地副本：** ALREADY_LOCAL；**当前缺少：** Nothing for the paper; raw QM inputs/outputs may not be shared
- **为什么必须：** Already the source of the 18 pristine models; no duplicate download
- **优先级/机构权限：** P0 / NO
- **建议文件名/格式：** `Yang_2021_MOF808_DFT_10.1039-D1MA00330E.pdf` / pdf
- **项目保存路径：** `already at 01_科研文献/新增候选材料证据/SI/ and 04_MOF_MCOF/结构文件/`
- **下载后核验：** No download. Verify local SHA only if re-used.
- **状态：** `ALREADY_AVAILABLE`

### P0-5｜M06｜Stability of a Zirconium-Based Metal-Organic Framework, MOF-808, in Common Aqueous Electrolytes and Buffer Solutions (main + SI)

- **第一作者/年份：** Hsieh 2026
- **DOI/PMID/官方编号：** DOI 10.1002/ijch.70030
- **原始来源：** https://doi.org/10.1002/ijch.70030
- **全文开放：** YES；**Supporting Information：** YES
- **本地副本：** ALREADY_LOCAL；**当前缺少：** Raw data are not shared by the authors ('Research data are not shared')
- **为什么必须：** Primary source for PBS/carbonate/borate damage and electrolyte tolerance; no duplicate download
- **优先级/机构权限：** P0 / NO
- **建议文件名/格式：** `Hsieh_2026_MOF808_stability_10.1002-ijch.70030.pdf` / pdf
- **项目保存路径：** `already at 01_科研文献/新增候选材料证据/SI/`
- **下载后核验：** No download. Extract primary BET/PXRD values and conditions for Phase 12B text
- **状态：** `ALREADY_AVAILABLE`

## 3. P1 逐项

### P1-1｜U03｜Development of a mechanistic in vitro-in vivo correlation for upadacitinib using physiologically-based pharmacokinetic modeling

- **第一作者/年份：** Riad 2026
- **DOI/PMID/官方编号：** DOI 10.1016/j.xphs.2026.104185; PMID 41621713
- **原始来源：** https://doi.org/10.1016/j.xphs.2026.104185
- **全文开放：** NO；**Supporting Information：** UNKNOWN
- **本地副本：** ALREADY_LOCAL (01_科研文献/UPA文献索引/pdf/)；**当前缺少：** None; local PDF verified against the 2026 ledger SHA-256
- **为什么必须：** Only 2026 UPA PBPK/IVIVC paper identified; needed to judge whether a colon-targeted formulation can reuse any parameter
- **优先级/机构权限：** P1 / YES
- **建议文件名/格式：** `Riad_2026_Upadacitinib_PBPK_IVIVC_10.1016-j.xphs.2026.104185.pdf` / pdf
- **项目保存路径：** `already at 01_科研文献/UPA文献索引/pdf/ (do not duplicate)`
- **下载后核验：** No download; verify local SHA against Phase12A_UPA文献索引核对.csv
- **状态：** `ALREADY_AVAILABLE`

### P1-2｜U04｜Can in vitro/in silico tools improve colonic concentration estimations for oral extended-release formulations? A case study with upadacitinib

- **第一作者/年份：** Favaron 2024
- **DOI/PMID/官方编号：** DOI 10.1016/j.jconrel.2024.04.024; PMID 38641022
- **原始来源：** https://doi.org/10.1016/j.jconrel.2024.04.024
- **全文开放：** NO；**Supporting Information：** UNKNOWN
- **本地副本：** MISSING；**当前缺少：** Full text and colonic concentration model
- **为什么必须：** Directly addresses colonic exposure for oral UPA ER; central to any local-delivery PBPK claim
- **优先级/机构权限：** P1 / YES
- **建议文件名/格式：** `Favaron_2024_Upadacitinib_colonic_concentration_PBPK_10.1016-j.jconrel.2024.04.024.pdf` / pdf
- **项目保存路径：** `01_科研文献/Phase12_补充资料/PBPK_UPA/papers/pdf/`
- **下载后核验：** Verify title/DOI/PMID; extract colonic vs systemic exposure assumptions and parameter sources
- **状态：** `PAYWALL_USER_ACCESS_REQUIRED`

### P1-3｜U05｜Pharmacokinetics and Exposure-Response Analyses to Support Dose Selection of Upadacitinib in Crohn's Disease

- **第一作者/年份：** Bhatnagar 2024
- **DOI/PMID/官方编号：** DOI 10.1002/cpt.3359; PMID 38982567
- **原始来源：** https://doi.org/10.1002/cpt.3359
- **全文开放：** NO；**Supporting Information：** UNKNOWN
- **本地副本：** ALREADY_LOCAL (01_科研文献/UPA文献索引/pdf/)；**当前缺少：** None; local PDF verified against the 2026 ledger SHA-256
- **为什么必须：** Supports CD dose selection and exposure-response; needed to avoid misusing UC doses for CD
- **优先级/机构权限：** P1 / YES
- **建议文件名/格式：** `Bhatnagar_2024_Upadacitinib_PK_exposure_response_CD_10.1002-cpt.3359.pdf` / pdf
- **项目保存路径：** `already at 01_科研文献/UPA文献索引/pdf/ (do not duplicate)`
- **下载后核验：** No download; verify local SHA against Phase12A_UPA文献索引核对.csv
- **状态：** `ALREADY_AVAILABLE`

### P1-4｜U07｜Development and validation of a green stability-indicating RP-HPLC method for upadacitinib: a selective Janus kinase (JAK) inhibitor

- **第一作者/年份：** Kashid 2025
- **DOI/PMID/官方编号：** DOI 10.1007/s44371-025-00310-z
- **原始来源：** https://doi.org/10.1007/s44371-025-00310-z
- **全文开放：** YES；**Supporting Information：** NO
- **本地副本：** ALREADY_LOCAL (01_科研文献/UPA文献索引/pdf/)；**当前缺少：** None; local PDF verified against the 2026 ledger SHA-256
- **为什么必须：** The only identified UPA stability-indicating HPLC method; starting point for project method development
- **优先级/机构权限：** P1 / NO
- **建议文件名/格式：** `Kashid_2025_UPA_stability_RP-HPLC_10.1007-s44371-025-00310-z.pdf` / pdf
- **项目保存路径：** `already at 01_科研文献/UPA文献索引/pdf/ (do not duplicate)`
- **下载后核验：** No download; verify local SHA against Phase12A_UPA文献索引核对.csv
- **状态：** `ALREADY_AVAILABLE`

### P1-5｜U08｜Oral Colon-Targeted Lipid Nanoparticles Enhance Upadacitinib Delivery and Efficacy in a Murine Model of Ulcerative Colitis

- **第一作者/年份：** Mow 2026
- **DOI/PMID/官方编号：** DOI 10.3390/ijms27093758; PMID 42123342; PMC13164188
- **原始来源：** https://doi.org/10.3390/ijms27093758
- **全文开放：** YES；**Supporting Information：** YES
- **本地副本：** ALREADY_LOCAL (01_科研文献/UPA文献索引/pdf/)；**当前缺少：** None; local PDF verified against the 2026 ledger SHA-256
- **为什么必须：** Direct oral UPA/UC delivery precedent (non-MOF); needed for comparator and mass-balance design
- **优先级/机构权限：** P1 / NO
- **建议文件名/格式：** `Mow_2026_UPA_oral_colon_LNP_10.3390-ijms27093758.pdf` / pdf
- **项目保存路径：** `already at 01_科研文献/UPA文献索引/pdf/ (do not duplicate)`
- **下载后核验：** No download; verify local SHA against Phase12A_UPA文献索引核对.csv
- **状态：** `ALREADY_AVAILABLE`

### P1-6｜U09｜Layer-by-layer engineered outer membrane vesicles enable oral upadacitinib delivery for inflammation control and fibrosis attenuation in ulcerative colitis

- **第一作者/年份：** Dai 2026
- **DOI/PMID/官方编号：** DOI 10.1186/s12951-026-04421-2; PMID 42032630; PMC13255370
- **原始来源：** https://doi.org/10.1186/s12951-026-04421-2
- **全文开放：** YES；**Supporting Information：** YES
- **本地副本：** ALREADY_LOCAL (01_科研文献/UPA文献索引/pdf/)；**当前缺少：** None; local PDF verified against the 2026 ledger SHA-256
- **为什么必须：** Second direct oral UPA/UC delivery precedent; supports the no-carrier and physical-mix controls
- **优先级/机构权限：** P1 / NO
- **建议文件名/格式：** `Dai_2026_UPA_oral_OMV_10.1186-s12951-026-04421-2.pdf` / pdf
- **项目保存路径：** `already at 01_科研文献/UPA文献索引/pdf/ (do not duplicate)`
- **下载后核验：** No download; verify local SHA against Phase12A_UPA文献索引核对.csv
- **状态：** `ALREADY_AVAILABLE`

### P1-7｜U10｜A Double-Layer Microneedle Patch Containing Methylprednisolone and Upadacitinib-Loaded Mesoporous Silica Nanocomposites for Psoriasis Treatment

- **第一作者/年份：** Li 2026
- **DOI/PMID/官方编号：** DOI 10.1002/mabi.202500530; PMID 41243171
- **原始来源：** https://doi.org/10.1002/mabi.202500530
- **全文开放：** NO；**Supporting Information：** UNKNOWN
- **本地副本：** ALREADY_LOCAL (01_科研文献/UPA文献索引/pdf/)；**当前缺少：** None; local PDF verified against the 2026 ledger SHA-256
- **为什么必须：** The only UPA-SBA-15 contact precedent; already cited in V8 and Phase 11 but the PDF is missing
- **优先级/机构权限：** P1 / YES
- **建议文件名/格式：** `Li_2026_UPA_SBA15_microneedle_10.1002-mabi.202500530.pdf` / pdf
- **项目保存路径：** `already at 01_科研文献/UPA文献索引/pdf/ (do not duplicate)`
- **下载后核验：** No download; verify local SHA against Phase12A_UPA文献索引核对.csv
- **状态：** `ALREADY_AVAILABLE`

### P1-8｜M03｜Molecular driving forces for water adsorption in MOF-808: A comparative analysis with UiO-66

- **第一作者/年份：** Frank 2024
- **DOI/PMID/官方编号：** DOI 10.1063/5.0189569; PMID 38426523
- **原始来源：** https://doi.org/10.1063/5.0189569
- **全文开放：** NO；**Supporting Information：** UNKNOWN
- **本地副本：** MISSING；**当前缺少：** Full text
- **为什么必须：** Water-MOF-808 interaction and force-field validation; needed before adding drugs or ions
- **优先级/机构权限：** P1 / YES
- **建议文件名/格式：** `Frank_2024_Water_adsorption_MOF808_10.1063-5.0189569.pdf` / pdf
- **项目保存路径：** `01_科研文献/Phase12_补充资料/MD/papers/pdf/`
- **下载后核验：** Verify DOI/PMID; extract water model, FF, and validation against experiment
- **状态：** `PAYWALL_USER_ACCESS_REQUIRED`

### P1-9｜M04｜Mechanism of the highly effective peptide bond hydrolysis by MOF-808 catalyst under biologically relevant conditions

- **第一作者/年份：** Conic 2020
- **DOI/PMID/官方编号：** DOI 10.1039/D0CP04775A; PMID 33118561
- **原始来源：** https://doi.org/10.1039/D0CP04775A
- **全文开放：** NO；**Supporting Information：** YES
- **本地副本：** MISSING；**当前缺少：** Full text and SI (cluster construction, node speciation, energies)
- **为什么必须：** Best-documented Zr6 cluster termination and aqueous node speciation for MOF-808; needed to define a defensible DFT cluster
- **优先级/机构权限：** P1 / YES
- **建议文件名/格式：** `Conic_2020_MOF808_node_speciation_DFT_10.1039-D0CP04775A.pdf` / pdf
- **项目保存路径：** `01_科研文献/Phase12_补充资料/DFT/papers/pdf/`
- **下载后核验：** Verify DOI/PMID; extract cluster cut, caps, charge, functional/basis, and solvation
- **状态：** `PAYWALL_USER_ACCESS_REQUIRED`

### P1-10｜D01｜Official documentation: ORCA, CP2K, xTB, CREST, Multiwfn, ASE

- **第一作者/年份：** software docs
- **DOI/PMID/官方编号：** various
- **原始来源：** https://www.orcasoftware.de/ ; https://www.cp2k.org/ ; https://xtb-docs.readthedocs.io/ ; https://crest-lab.github.io/crest-docs/ ; http://sobereva.com/multiwfn/ ; https://ase-lib.org/
- **全文开放：** YES；**Supporting Information：** NO
- **本地副本：** MISSING；**当前缺少：** Version pages, input templates, license terms, benchmark examples
- **为什么必须：** Pinning versions and documenting capabilities is required before any DFT run
- **优先级/机构权限：** P1 / NO
- **建议文件名/格式：** `ORCA_CP2K_xTB_CREST_Multiwfn_ASE_docs_2026-12-07.md` / md
- **项目保存路径：** `02_GitHub工具/Phase12_工具文档/`
- **下载后核验：** Record URL, page title, access date, version; do not install in Phase 12A
- **状态：** `NEED_OFFICIAL_DOCUMENTATION`

### P1-11｜D02｜Official documentation: GROMACS, LAMMPS, OpenMM, PLUMED

- **第一作者/年份：** software docs
- **DOI/PMID/官方编号：** various
- **原始来源：** https://www.gromacs.org/ ; https://docs.lammps.org/ ; https://openmm.org/ ; https://www.plumed.org/doc
- **全文开放：** YES；**Supporting Information：** NO
- **本地副本：** MISSING；**当前缺少：** Version pages, force-field/plugin docs, enhanced-sampling examples
- **为什么必须：** Needed to choose an implementation for the MOF-808 force field and PMF work
- **优先级/机构权限：** P1 / NO
- **建议文件名/格式：** `GROMACS_LAMMPS_OpenMM_PLUMED_docs_2026-12-07.md` / md
- **项目保存路径：** `02_GitHub工具/Phase12_工具文档/`
- **下载后核验：** Record URL/version/access date; check MOF/PLUMED interfaces
- **状态：** `NEED_OFFICIAL_DOCUMENTATION`

### P1-12｜D03｜Official documentation: RASPA3 and FEniCSx

- **第一作者/年份：** software docs
- **DOI/PMID/官方编号：** various
- **原始来源：** https://github.com/iRASPA/RASPA3 ; https://docs.fenicsproject.org/dolfinx/
- **全文开放：** YES；**Supporting Information：** NO
- **本地副本：** MISSING；**当前缺少：** Input formats, Ewald/charge handling, continuum diffusion examples
- **为什么必须：** Needed for liquid-phase MC and alginate continuum modeling respectively
- **优先级/机构权限：** P1 / NO
- **建议文件名/格式：** `RASPA3_FEniCSx_docs_2026-12-07.md` / md
- **项目保存路径：** `02_GitHub工具/Phase12_工具文档/`
- **下载后核验：** Record URL/version/license/access date
- **状态：** `NEED_OFFICIAL_DOCUMENTATION`

### P1-13｜E01｜Ellagic acid alleviates ulcerative colitis in a GPR35-dependent manner associated with SDH restoration

- **第一作者/年份：** Xiang 2026
- **DOI/PMID/官方编号：** DOI 10.1016/j.phymed.2026.158130; PMID 41936171
- **原始来源：** https://doi.org/10.1016/j.phymed.2026.158130
- **全文开放：** NO；**Supporting Information：** UNKNOWN
- **本地副本：** MISSING；**当前缺少：** Full text and SI
- **为什么必须：** Most recent mechanistic UC study of ellagic acid; needed to define the animal-evidence level
- **优先级/机构权限：** P1 / YES
- **建议文件名/格式：** `Xiang_2026_Ellagic_acid_GPR35_UC_10.1016-j.phymed.2026.158130.pdf` / pdf
- **项目保存路径：** `01_科研文献/Phase12_补充资料/鞣花酸_IBD/papers/pdf/`
- **下载后核验：** Verify DOI/PMID; extract dose, model, endpoints, and whether it is EA or an ellagitannin
- **状态：** `PAYWALL_USER_ACCESS_REQUIRED`

### P1-14｜E02｜Identification of Ellagic Acid as a Natural GPR35 Agonist for Ulcerative Colitis Therapy

- **第一作者/年份：** Liu 2026
- **DOI/PMID/官方编号：** DOI 10.3390/biom16030434; PMID 41897369; PMC13024377
- **原始来源：** https://doi.org/10.3390/biom16030434
- **全文开放：** YES；**Supporting Information：** YES
- **本地副本：** MISSING；**当前缺少：** Full text and SI
- **为什么必须：** Open-access mechanism paper; supports target hypothesis without claiming human efficacy
- **优先级/机构权限：** P1 / NO
- **建议文件名/格式：** `Liu_2026_Ellagic_acid_GPR35_agonist_10.3390-biom16030434.pdf` / pdf
- **项目保存路径：** `01_科研文献/Phase12_补充资料/鞣花酸_IBD/papers/pdf/`
- **下载后核验：** Verify DOI/PMC; extract assay types and concentrations
- **状态：** `NEED_FULLTEXT`

### P1-15｜E03｜Development of ellagic acid-derived bismuth MOF for targeted therapy in colitis

- **第一作者/年份：** Wang 2026
- **DOI/PMID/官方编号：** DOI 10.1016/j.bioadv.2025.214646; PMID 41365274
- **原始来源：** https://doi.org/10.1016/j.bioadv.2025.214646
- **全文开放：** NO；**Supporting Information：** UNKNOWN
- **本地副本：** MISSING；**当前缺少：** Full text and SI
- **为什么必须：** Direct colitis study of an ellagate MOF (SU-101); critical to distinguish linker vs guest architecture
- **优先级/机构权限：** P1 / YES
- **建议文件名/格式：** `Wang_2026_Ellagic_acid_Bi_MOF_colitis_10.1016-j.bioadv.2025.214646.pdf` / pdf
- **项目保存路径：** `01_科研文献/Phase12_补充资料/鞣花酸_MOF/papers/pdf/`
- **下载后核验：** Verify DOI/PMID; extract synthesis, loading (if any), dose, and controls; confirm EA is the linker
- **状态：** `PAYWALL_USER_ACCESS_REQUIRED`

### P1-16｜E04｜A Robust and Biocompatible Bismuth Ellagate MOF Synthesized Under Green Ambient Conditions (SU-101)

- **第一作者/年份：** Grape 2020
- **DOI/PMID/官方编号：** DOI 10.1021/jacs.0c07525; PMID 32894014; PMC7586326
- **原始来源：** https://doi.org/10.1021/jacs.0c07525
- **全文开放：** YES；**Supporting Information：** YES
- **本地副本：** MISSING；**当前缺少：** Full text and SI
- **为什么必须：** Original SU-101 structure/stability paper; needed to understand ellagate coordination
- **优先级/机构权限：** P1 / NO
- **建议文件名/格式：** `Grape_2020_Bi_ellagate_SU101_10.1021-jacs.0c07525.pdf` / pdf
- **项目保存路径：** `01_科研文献/Phase12_补充资料/鞣花酸_MOF/papers/pdf/`
- **下载后核验：** Verify DOI/PMC; extract coordination mode, stability, and porosity
- **状态：** `NEED_FULLTEXT`

### P1-17｜E09｜Analytical methods for assay of ellagic acid and its solubility studies

- **第一作者/年份：** Bala 2006
- **DOI/PMID/官方编号：** DOI 10.1016/j.jpba.2005.07.006; PMID 16111850
- **原始来源：** https://doi.org/10.1016/j.jpba.2005.07.006
- **全文开放：** NO；**Supporting Information：** UNKNOWN
- **本地副本：** MISSING；**当前缺少：** Full text
- **为什么必须：** Primary solubility values: 9.7 ug/mL water, 33.1 ug/mL pH 7.4, 671 ug/mL methanol
- **优先级/机构权限：** P1 / YES
- **建议文件名/格式：** `Bala_2006_Ellagic_acid_solubility_10.1016-j.jpba.2005.07.006.pdf` / pdf
- **项目保存路径：** `01_科研文献/Phase12_补充资料/鞣花酸_IBD/papers/pdf/`
- **下载后核验：** Verify DOI/PMID and the three solubility values/conditions
- **状态：** `PAYWALL_USER_ACCESS_REQUIRED`

### P1-18｜E10｜PubChem CID 5281855 (ellagic acid) property record

- **第一作者/年份：** PubChem 2026
- **DOI/PMID/官方编号：** CID 5281855
- **原始来源：** https://pubchem.ncbi.nlm.nih.gov/compound/5281855
- **全文开放：** OFFICIAL_PUBLIC；**Supporting Information：** NO
- **本地副本：** MISSING (metadata not yet saved)；**当前缺少：** Identity/descriptor JSON
- **为什么必须：** Canonical identity for EA: C14H6O8, InChIKey AFSDNFLWKVMVRB-UHFFFAOYSA-N, XLogP 1.1, TPSA 134, HBD 4, HBA 8
- **优先级/机构权限：** P1 / NO
- **建议文件名/格式：** `pubchem_properties_ellagic_acid.json` / json
- **项目保存路径：** `01_科研文献/Phase12_补充资料/鞣花酸_IBD/web_pages/`
- **下载后核验：** Re-query the same CID; record access date and property fields
- **状态：** `NEED_OFFICIAL_DOCUMENTATION`

### P1-19｜B01｜SCP259: Intra- and inter-cellular rewiring of the human colon during ulcerative colitis (processed matrix + metadata)

- **第一作者/年份：** Smillie 2019
- **DOI/PMID/官方编号：** DOI 10.1016/j.cell.2019.06.029; PMID 31348891; SCP259
- **原始来源：** https://singlecell.broadinstitute.org/single_cell/study/SCP259
- **全文开放：** YES；**Supporting Information：** NO
- **本地副本：** MISSING；**当前缺少：** Processed count matrix and metadata (raw data are controlled-access via Broad DUOS)
- **为什么必须：** Best-characterized UC epithelial/stromal/immune atlas; supports barrier, macrophage, neutrophil, JAK-STAT, ROS, MMP signatures
- **优先级/机构权限：** P1 / NO
- **建议文件名/格式：** `SCP259_processed_matrix_and_metadata` / tar/tsv
- **项目保存路径：** `11_公共组学数据/Phase12/SCP259/`
- **下载后核验：** Record SCP version/access date; verify 366,650 cells and 18 UC/12 healthy; do not download raw FASTQ
- **状态：** `NEED_DATASET`

### P1-20｜B02｜GSE134809: Single-cell analysis of Crohn's disease lesions identifies a pathogenic cellular module associated with resistance to anti-TNF therapy (processed matrix)

- **第一作者/年份：** Martin 2019
- **DOI/PMID/官方编号：** DOI 10.1016/j.cell.2019.08.008; PMID 31474370; GSE134809
- **原始来源：** https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE134809
- **全文开放：** YES；**Supporting Information：** NO
- **本地副本：** MISSING；**当前缺少：** Processed matrix and sample metadata
- **为什么必须：** CD ileal lesions, anti-TNF resistance module; complements the UC atlas
- **优先级/机构权限：** P1 / NO
- **建议文件名/格式：** `GSE134809_processed_matrix_and_metadata` / tar/tsv
- **项目保存路径：** `11_公共组学数据/Phase12/GSE134809/`
- **下载后核验：** Record GEO accession/version; use processed matrix; no raw FASTQ
- **状态：** `NEED_DATASET`

## 4. P2 汇总表（完整字段见 CSV）

| ID | 标题 | 第一作者/年份 | DOI/PMID/编号 | 状态 | 保存路径 |
|---|---|---|---|---|---|
| U01 | UPA-specific PDF and Markdown corpus (about 19 PDF + 18 MD; includes FDA ClinPharm review, Kashid, Mow, Dai, Li, Xiong, Bhatnagar) | various | see 00_项目管理/文件清单.csv | `ALREADY_AVAILABLE` | `01_科研文献/UPA文献索引/ (already relocated; do not duplicate)` |
| U06 | Model-Informed Paradigm in Drug Development - An End-To-End Case Study From Upadacitinib Development | Bhatnagar 2025 | DOI 10.1111/cts.70295; PMID 40763919; PMC12324812 | `NEED_FULLTEXT` | `01_科研文献/Phase12_补充资料/PBPK_UPA/papers/pdf/` |
| U11 | Preparation and Evaluation of Upadacitinib-Loaded Binary Ethosomal Hydrogel: A Topical Delivery System with Enhanced Stratum Corneum Permeability for Improved Anti-Inflammatory Therapy in Psoriasis | Xiong 2025 | DOI 10.1021/acs.molpharmaceut.5c00647; PMID 40889341 | `ALREADY_AVAILABLE` | `already at 01_科研文献/UPA文献索引/pdf/ (do not duplicate)` |
| E05 | Guest-directed synthesis reveals vast family of robust polyphenolic metal-organic frameworks (Zr-ellagates SU-102 to SU-112) | Inge group 2024/2025 | DOI 10.26434/chemrxiv-2024-n90rn-v2 | `OPTIONAL` | `01_科研文献/Phase12_补充资料/鞣花酸_MOF/papers/pdf/` |
| E06 | Intestinal anti-inflammatory activity of ellagic acid in the acute and chronic dextrane sulfate sodium models of mice colitis | Marin 2013 | DOI 10.1016/j.jep.2013.09.030; PMID 24140585 | `PAYWALL_USER_ACCESS_REQUIRED` | `01_科研文献/Phase12_补充资料/鞣花酸_IBD/papers/pdf/` |
| E07 | Ellagic acid alleviates DSS-induced ulcerative colitis by inhibiting ROS/NLRP3 pathway activation and modulating gut microbiota in mice | Xiong 2025 | DOI 10.1007/s00394-024-03577-7; PMID 39775279 | `PAYWALL_USER_ACCESS_REQUIRED` | `01_科研文献/Phase12_补充资料/鞣花酸_IBD/papers/pdf/` |
| E08 | Evidence for a Modulatory Effect of a 12-Week Pomegranate Juice Intervention on the Transcriptional Response in IBD Patients Reducing Fecal Calprotectin Levels | Minato 2025 | DOI 10.1002/mnfr.70067; PMID 40255128; PMC12319513 | `NEED_FULLTEXT` | `01_科研文献/Phase12_补充资料/鞣花酸_IBD/papers/pdf/` |
| B03 | E-MTAB-9543: Cells of the human intestinal tract mapped across space and time (adult gut) | Elmentaite 2021 | DOI 10.1038/s41586-021-03852-1; PMID 34497389; E-MTAB-9543 | `NEED_DATASET` | `11_公共组学数据/Phase12/E-MTAB-9543/` |
| B04 | QMOF database documentation (v14/v18, 20,375/20,372 structures, CC BY 4.0) | Rosen 2021/2026 | DOI 10.1016/j.matt.2021.02.015; GitHub | `NEED_OFFICIAL_DOCUMENTATION` | `01_科研文献/Phase12_补充资料/MOF_数据库/web_pages/md/` |
| B05 | ARC-MOF database documentation (~280,000 structures; DFT REPEAT charges) | Burner 2023 | DOI 10.1021/acs.chemmater.2c02485 | `NEED_OFFICIAL_DOCUMENTATION` | `01_科研文献/Phase12_补充资料/MOF_数据库/web_pages/md/` |
| B06 | CoRE MOF 2019/2024 ASR/FSR index and MOFid documentation | CoRE/MOFid | DOI 10.5281/zenodo.7691378; 10.5281/zenodo.14184621; MOFid 10.1021/acs.cgd.9b01050 | `NEED_OFFICIAL_DOCUMENTATION` | `01_科研文献/Phase12_补充资料/MOF_数据库/web_pages/md/` |
| B07 | CCDC/CSD access terms and version | CCDC 2026 | n/a | `OPTIONAL` | `01_科研文献/Phase12_补充资料/MOF_数据库/web_pages/md/` |
| S01 | Hsieh 2026 raw data | Hsieh 2026 | DOI 10.1002/ijch.70030 | `NOT_FOUND_OR_UNVERIFIED` | `n/a` |

## 5. 已在库、无需下载（核对用）

| 资料 | 本地位置 | 状态 |
|---|---|---|
| UPA 文献索引 17 PDF + 18 MD | `01_科研文献/UPA文献索引/` | ALREADY_AVAILABLE；35/37 ledger 项 SHA 匹配；缺 PSG（可选） |
| FDA NDA 211675 ClinPharm 审评 | `01_科研文献/Phase12_补充资料/PBPK_UPA/web_pages/FDA_2019_211675_ClinPharmR.pdf` | ALREADY_AVAILABLE；p.8 Table 1 已核 pKa 4.7 / 0.2 mg/mL |
| Ohshima 2026 液相 MC | `.../MonteCarlo/papers/pdf/` + `papers/md/` | ALREADY_AVAILABLE；PDF+MD |
| Pan 2025 MOF-808 力场 | `.../MD/papers/pdf/` + `supporting_information/` + `papers/md/` | ALREADY_AVAILABLE；PDF+36 页 SI+MD |
| Yang 2021 主文 + SI PDF + 27 CIF ZIP | `01_科研文献/新增候选材料证据/SI/`、`04_MOF_MCOF/结构文件/用户补充原始结构/d1ma00330e2_suppl.zip` | ALREADY_AVAILABLE |
| Hsieh 2026 主文 + 15 页 SI | `01_科研文献/新增候选材料证据/SI/` | ALREADY_AVAILABLE；原始数据 NOT_SHARED |
| Bůžek 2024 | `01_科研文献/新增候选材料证据/SI/` | ALREADY_AVAILABLE |
| Si 2025 / Liang 2026 / Zhao 2025 | `01_科研文献/原始20篇IBD文献/` | ALREADY_AVAILABLE |
| Krūkle-Bērziņa 2020 + CCDC 1967053/54/55 | `01_科研文献/新增候选材料证据/SI/`、`04_MOF_MCOF/结构文件/用户补充原始结构/` | ALREADY_AVAILABLE |
| 7 份 FDA/DailyMed 标签、2 份 ACG 摘要、4 篇 PMC 全文、13 个 PubChem JSON | `01_科研文献/候选载荷证据库/` | ALREADY_AVAILABLE |
| 20 篇 IBD PDF + 20 份 MD | `01_科研文献/原始20篇IBD文献/` | ALREADY_AVAILABLE |

## 6. 明确不要做的事

- 不要因为“主题相关”就批量下载 PDF；先按 P0/P1 补齐，P2 留到 Phase 12B 需要时再取。
- 不要下载完整 QMOF/ARC-MOF/CoRE/CSD 数据库；Phase 12A 只登记版本、许可、字段和访问方式。
- 不要下载 GEO/SRA 原始 FASTQ；只取 processed count matrix + metadata。
- 不要重复下载已在库的 UPA 文献索引、Yang 2021、Hsieh 2026、Si 2025、Liang 2026、Zhao 2025、Bůžek 2024。
- 不要编造 DOI、PMID、CCDC 编号或附件文件名；以出版社/数据库页面实际显示为准。
