# 科研程序与复现入口（当前研究基线 V10）

> 本页保留 V4—V7 的历史说明与参数；V10 的实际研究状态、完整命令和哈希，请优先核对 [V10 研究执行报告](../99_执行报告/第十阶段MOF808多配位模型孔道与UPA几何计算报告.md) 与 [V10 执行命令与结果 SHA-256 清单](logs/V10_执行命令与结果SHA256清单.md)。V10 测试历史记录为 92 项（91 通过、1 跳过）；本页后文出现“Current V7”相关表述为当时版本历史，不是当前研究结论。

## Ubuntu/Linux environment (2027-01-01)

Windows 11 copies continue to use the preserved `python-3.12.10-site-packages` snapshot and `zeopp-lsmo-cygwin/runtime/network.exe`. On Ubuntu/Linux, run `bash 07_科研代码/scripts/setup_linux_env.sh` from the project root to create `.venv` from `python-science-requirements.txt` and build native Zeo++ from the pinned upstream commit (the build product stays under the ignored `02_GitHub工具/third_party/zeopp-lsmo/source/` tree, not in the Windows runtime). Then use `. 07_科研代码/scripts/set_workspace_env.sh`, `python 07_科研代码/scripts/check_portability.py`, and the full unittest command above. `07_科研代码/src/mof_ibd/zeopp_runtime.py` resolves the platform binary; `MOF_IBD_ZEOOP_BINARY` can override it. Details are in [跨电脑复制与环境重建说明](../00_项目管理/跨电脑复制与环境重建说明.md) §11.

The supported runtime is preserved under `07_科研代码/environments/`: Zeo++-LSMO and its Cygwin DLLs live in `zeopp-lsmo-cygwin/runtime/`; Gemmi, NumPy, SciPy, RDKit, openpyxl, matplotlib and PyMuPDF live in `python-3.12.10-site-packages/`. The separate pinned compiler installation is in `environments/legacy-cygwin-runtime/`, and the upstream source checkout is in `02_GitHub工具/third_party/zeopp-lsmo/source/`. On 2026-10-27 these formal dependencies and the historical run records were moved out of `90_临时文件`; old paths in this page's dated reproduction notes remain historical pointers and resolve through the migration index.

From the workspace root in PowerShell:

```powershell
. .\07_科研代码\scripts\set_workspace_env.ps1
python -m unittest discover -s '.\07_科研代码\tests' -p 'test_*.py' -v
python '.\07_科研代码\scripts\verify_zeopp_reference.py' --binary '.\07_科研代码\environments\zeopp-lsmo-cygwin\runtime\network.exe' --cygwin-bin '.\07_科研代码\environments\zeopp-lsmo-cygwin\runtime' --tests-dir '.\07_科研代码\tests\fixtures\zeopp_edi' --workdir '.\07_科研代码\logs\V7_EDI_regression_NEW_RUN'
python '.\07_科研代码\scripts\import_user_structures.py' --run-zeopp
python '.\07_科研代码\scripts\ingest_experiment_bundle.py' --bundle '<real-data-bundle.json>' --outdir '<new-output-directory>'
```

`set_workspace_env.ps1` derives every path from its own location, so the same commands work after the project is copied to another drive or computer. `python .\07_科研代码\scripts\check_portability.py` verifies the copy; see [跨电脑复制与环境重建说明](../00_项目管理/跨电脑复制与环境重建说明.md).

The structure command scans `04_MOF_MCOF/结构文件/用户补充原始结构/`. Its default action is intake plus gating; `--run-zeopp` only executes models whose source identity, CIF screen, and separately documented chemistry review all pass. A model-level pore result never establishes a material-batch match. The experiment command accepts only `REAL_EXPERIMENTAL_DATA`; all test fixtures remain explicitly `SYNTHETIC_TEST_ONLY` and the CLI refuses them.

Current result boundaries: the 65-test V7 suite passes (full output in `logs/V7_full_tests_2026-10-23.log`). V7 scan found no new user CIF/SI files; there is no qualified γ-CD-K or MOF-808 candidate CIF, so candidate pore metrics and UPA paths are blank/blocked. The rigid-body configuration-space routine is verified only on synthetic open and sealed reference cells. The lab interface status is `PASS_PIPELINE_ONLY`; no analytical-method validation or UPA loading result exists. Full status, exact hashes and manual handoff are in [`第七阶段真实候选结构推进与实验交接报告`](../99_执行报告/第七阶段真实候选结构推进与实验交接报告.md).

## Phase 21 QM tooling (2026-12-09)

Phase 21 adds the following maintained scripts and tests. They are read-only with respect to
Phase 20 inputs/outputs; the Phase 21 registry/report files are new.

- `scripts/phase21_collect_cp2k.py` - four-criterion GEO_OPT parser (`MAX_DR`, `RMS_DR`,
  `MAX_FORCE`, `RMS_FORCE`) with `GEO_OPT_COMPLETION_UNVERIFIED` /
  `GEO_OPT_OUTPUT_INCONSISTENT`.
- `scripts/phase21_build_master_summary.py` - coverage-aware registry with required/optional
  roots, duplicate/omission/out-of-scope checks.
- `scripts/phase21_improper_scan.py` / `phase21_improper_analysis.py` - signed-deviation
  improper scan and `E=c+b*theta+a*theta^2` fit; only `RIGID_SCAN_NO_RELAXATION` is enabled.
- `scripts/phase21_resource_gate.py` / `phase21_run_cp2k.sh` - task-specific RSS budget,
  conservative WSL1 `MemFree` gate, serial CP2K, no zero-RSS fallback.
- `scripts/phase21_build_inputs.py` / `phase21_hpc_bundle.py` - formal inputs and the
  self-contained HPC bundle.
- `scripts/phase21_optimizer_diagnose.py` / `phase21_summarize_small_validation.py` -
  Phase 20 history and 9-atom optimizer checks.
- `scripts/phase21_torsion_restraint.py` - COLVAR/TORSION + RESTRAINT analysis.
- `scripts/phase21_force_compare.py` - per-atom 250/300 Ry force comparison (currently
  `NOT_RUN` because the 300 Ry output does not exist).
- `tests/test_phase21_collector.py`, `test_phase21_registry.py`, `test_phase21_improper.py`,
  `test_phase21_guards.py` - 77 Phase 21 tests.

Run the Phase 21 suite with the project Python environment:

```powershell
$env:PYTHONPATH="$PWD\07_科研代码\environments\python-3.12.10-site-packages;$PWD\07_科研代码\src;$PWD\07_科研代码\scripts"
py -3.12 -m unittest discover -s .\07_科研代码\tests -p 'test_phase21_*.py' -v
```


The remaining sections preserve earlier phase notes as historical scope records. Their statements about what was available at a dated phase are not current environment instructions.

## Historical Phase 4 code and reproduction notes

## Scope and result classes

The project retains its original screening scripts. Their outputs must be read according to how they are made:

- `upa_rdkit_descriptors.py` performs RDKit descriptor and ETKDG conformer calculations; its bounding boxes are isolated-molecule geometry, not pore accessibility.
- `cif_structure_audit.py` parses CIF metadata and basic sites. It does not establish a chemically complete periodic framework.
- `pore_match_screen.py` compares manually entered literature windows with UPA dimensions. This is an explicitly heuristic baseline, not a pore calculation.
- `candidate_score_sensitivity.py` analyzes manually entered ordinal scores under alternate weights. It is not a probability model or a material-property prediction.
- `prepare_screens.py` writes screening inputs from fixed assumptions; it does not measure or simulate loading.
- `build_literature_data.py` and `build_literature_workbook.mjs` build a curated literature workbook from manually reviewed source records.
- `deep_cif_audit.py` is a reproducible Gemmi/NumPy structure diagnostic. It expands crystallographic symmetry and checks occupancy, cell composition, and reported Zr–O geometry; it does not resolve disorder or certify bond connectivity.
- `upa_advanced_conformers.py` runs deterministic RDKit ETKDGv3/MMFF94s conformer sampling for the modeled neutral and singly protonated states. Energies are compared only within a protomer; idealized pH fractions use one macroscopic pKa.
- `src/mof_ibd/crystal_geometry.py` contains periodic coordinate, hard-sphere clash, pore-input-gate, and Zeo++ result-parsing utilities. Hard-sphere checks do not calculate binding energy, free energy, or diffusion.
- `scripts/build_upa_mof_doe.mjs` writes the planned, randomized DOE workbook. It contains no measured response values.

## V6 updates (2026-10-23)

- The Zeo++-LSMO executable is now preserved under `environments/zeopp-lsmo-cygwin/runtime/` with its direct Cygwin DLL dependencies, licenses, build snapshot, pinned source commit, and SHA-256 manifest. The checkout commit is `e4bb4db054bd3a8b11f1075e4bc48ae73bc22ba9`; runtime instructions are in that environment's README. The official EDI suite passed 5/5 software reference checks; this does not validate a candidate material.
- `scripts/run_zeopp_open_framework.py` gates a CIF/model record, retains each raw Zeo++ file and command log, parses `.res/.chan/.sa/.vol/.psd`, and recomputes mass-specific SA/volume from symmetry-expanded cell composition. It never repairs partial occupancies. Scientific PASS also requires a separate `chemistry_connectivity_review.status=PASS`.
- MOF-5 COD 1516287 is a separate fully occupied, source-deposited framework used to validate the real-CIF pipeline. It is not a TOP3 candidate. EHU-30 was downgraded after discovering missing hydroxyl hydrogen coordinates; ZIF-8 was rejected for partial occupancies. MOF-808 and γ-CD-K remain blocked at their respective structural gates.
- `scripts/sample_upa_static_poses.py` samples randomized periodic hard-sphere poses against a gated orthogonal framework. The saved MOF-5 run is a geometry method demonstration only: it does not calculate path connectivity, adsorption, diffusion, uptake, or loading and does not transfer to the project candidates.
- `scripts/run_v6_synthetic_pipeline.py` runs the `SYNTHETIC_TEST_ONLY` calibration, unit conversion, parent-UPA mass-balance, direct EE/DL, censored results, serial-sampling correction, QC and report fixture. Its independent Decimal benchmarks and outputs are isolated under `tests/fixtures/v6_synthetic_e2e/`; real templates and DOE responses remain blank.
- `quality_balance.py` now distinguishes units, LOD/LOQ, reported zero, missing, and not measured; `serial_sampling.py` handles units, limits, and replacement concentration while refusing a changed series ID. ICP metal data are not accepted as UPA mass-balance fractions.
- The artifact-tool renderer failure is correlated with render calls in the installed runtime; the exact native component remains unknown. The safe no-render builder exits 0 and preserves workbook content. OpenPyXL re-export is a separate recovery path; it preserves formulas and requests recalculation but does not calculate formula caches. See `第六阶段工作簿导出异常定位与修复.md` and its logs.

### Reproduction commands

From the workspace root in PowerShell:

```powershell
python .\07_科研代码\scripts\run_v6_synthetic_pipeline.py `
  --outdir .\07_科研代码\tests\fixtures\v6_synthetic_e2e\generated `
  --overwrite

python .\07_科研代码\scripts\run_zeopp_open_framework.py `
  --cif .\04_MOF_MCOF\结构文件\新获原始文献结构\MOF-5_COD-1516287_280K_original.cif `
  --model-record .\04_MOF_MCOF\结构文件\新获原始文献结构\MOF-5_COD-1516287_model_record.json `
  --outdir .\04_MOF_MCOF\孔道分析\MOF5_reproduction_run `
  --prefix MOF5_280K `
  --radius-file .\04_MOF_MCOF\孔道分析\MOF5_CCDC_radii.rad `
  --radius-description "Pinned Zeo++ CCDC table: H 1.09, C 1.70, O 1.52, Zn 1.39 A" `
  --area-samples 200000 --volume-samples 500000 --psd-samples 50000
```

The MOF-5 source is copied into the run directory before execution. Choose a new empty output directory for each run; the runner refuses to overwrite existing run data.

For the synthetic end-to-end evidence and data meanings, see `端到端UPA质量平衡数据验收说明.md`. For the V6 test results, see `logs/v6_full_tests_2026-10-23.log`.

Evidence labels follow the project convention: A = checked primary-source evidence; B = completed calculation; C = explicit model result; D = hypothesis; E = demonstration fixture. Synthetic geometry fixtures are tests only. The local MOF-808 CIF fails the pore-input gate, so no MOF-808 PLD/LCD, accessible volume, or UPA pose is reported.

## Environment used

- Windows PowerShell; Python 3.12.10 x64, NumPy 2.5.4, SciPy 1.18.1, Gemmi 0.7.5, RDKit 2026.09.1, openpyxl 3.1.5, matplotlib 3.11.1, PyMuPDF 1.28.2 (all preserved in `environments/python-3.12.10-site-packages/`).
- Node.js v24.18.0 and `@oai/artifact-tool` 2.8.58 from the Codex workspace runtime dependency junction. This Node stack is **not** part of the portable copy and is only needed to rebuild historical workbooks; the Python pipeline does not use it.
- At the Phase 4 snapshot, no Zeo++, PoreBlazer, WSL, `cl`, `g++`, or `make` executable was available, and the official MOF-808 SI returned HTTP 403. The Zeo++/Cygwin environment was subsequently built in Phase 5 and retained under `environments/zeopp-lsmo-cygwin/` in Phase 6. Do not infer candidate pore results from the earlier software blockage or from EDI regression values.

## Reproduction (PowerShell)

```powershell
. .\07_科研代码\scripts\set_workspace_env.ps1
python '07_科研代码\scripts\deep_cif_audit.py'
python '07_科研代码\scripts\upa_advanced_conformers.py' --n-confs 100 --energy-window 10 --seed 20261023
python -m unittest discover -s '07_科研代码\tests' -p 'test_phase4_core.py' -v
node '07_科研代码\scripts\build_upa_mof_doe.mjs'
```

The `node` builder requires the Codex-provided `@oai/artifact-tool` package and is optional; the Python commands work on a copied project with 64-bit Python 3.12 only.

The historical Phase 4 test log was moved to `logs/baselines/phase4_unit_tests_2026-10-23.log`. The current V7 test log is `logs/V7_full_tests_2026-10-23.log`; maintained runs are kept under the formal `07_科研代码/logs/` and analysis directories.

## Input and output traceability

- MOF-808 source CIF: `04_MOF_MCOF/结构文件/CIF/MOF-808_COD-4121463.cif`; source-copy SHA-256 and crystallographic gate are recorded in `04_MOF_MCOF/结构文件/结构来源登记表.csv` and the deep-audit JSON.
- UPA input is the retained PubChem CID 58557659 isomeric SMILES embedded in the existing project script; it represents neutral free base for conformer generation. Experimental material may be hemihydrate and must be weighed by assayed free-base equivalent.
- Conformer outputs: `03_UPA分子研究/高级构象分析/UPA_3_modeled_protomers_conformer_results.csv`, `UPA_3_modeled_protomers_low_energy_MMFF94s.sdf`, and `UPA_advanced_conformer_results.json`.
- DOE builder output: `08_实验研究设计/UPA_MOF载药优化实验设计.xlsx`; fixed shuffle seed 20261023. Factor ranges are investigator-selected pilot levels and require solubility/recovery feasibility checks before experiments.
- The candidate composition correction from UiO-66-NH₂/BPDC to UiO-66-NH₂/NH₂-BDC is documented in `04_MOF_MCOF/材料组成修订记录.md`; historical ordinal scores were not silently edited.
- Structure-source registry records exact local hashes where files exist and marks missing CIFs and unresolved states; `scripts/build_structure_source_registry.py` regenerates the Phase 4 registry.

## Validation status

Automated tests cover periodic minimum-image geometry, synthetic periodic clash detection, clash boundaries, disorder gating, Zeo++ result units, the MOF-808 source hash and expansion counts, UPA formula/stereochemistry/protonation, conformer-seed determinism, pH scenario calculations, and audit-output integrity. They do not replace a Zeo++ benchmark, CIF chemical validation, real host–guest calculation, or laboratory experiment.

## UPA process quality balance

`src/mof_ibd/quality_balance.py` and `scripts/upa_quality_balance.py` provide a standard-library CSV import, calibration, mass-balance, direct solid-extract EE/DL, and batch-statistics workflow. Empty measurements are refused; below-LOQ streams are reported as intervals. Blank CSVs are in `08_实验研究设计`. See `UPA质量平衡程序说明.md` for the data dictionary, equations, formula basis, and run commands. Synthetic arithmetic fixtures are in `tests/test_quality_balance.py` and are not experimental evidence.

## Phase 5 update (historical snapshot, 2026-10-23)

- Zeo++-LSMO was first compiled in the temporary workspace-local Cygwin environment recorded in `environments/zeopp-cygwin-dependencies.txt`; the runtime package was later preserved in `environments/zeopp-lsmo-cygwin/`. The official EDI source fixture passed exact `.res`/`.chan`, official surface/volume tolerances, and PSD comparisons; this validates the software workflow only.
- `src/mof_ibd/crystal_geometry.py:zeo_res_record` now preserves Zeo++ `Di`, `Df`, and `Dif` separately. The `pld_A` alias is `Df` (largest free sphere, the project's explicit path-bottleneck convention); `lcd_A` is `Di`; `Dif` no longer populates PLD.
- The existing COD-4121463 MOF-808 CIF remains rejected for pore computation because its partial occupancy/disorder has no chemically resolved ordered model. RSC and CCDC external structure retrieval attempts did not yield CIF files. No candidate-material pore metric or UPA accessibility score is reported.
- `src/mof_ibd/doe_analysis.py` validates the seeded 15-run Box–Behnken matrix and fits a full quadratic model only when all 15 values for the chosen response are present. Current template responses are all blank and regression is refused.
- `src/mof_ibd/quality_balance.py` was unit-tested using explicitly synthetic fixtures; those values are not project data. Real experiment templates and empty workbook outputs are in `08_实验研究设计`.

## Stage 5 run evidence

- Re-run the combined test suite from this directory with `$env:PYTHONPATH = 'src'; python -m unittest discover -s tests -v`. The final run is 26/26 passing; see `logs/all_unit_tests_final_2026-10-23.log`.
- Input/output SHA-256, commands, exit codes, and evidence log paths are indexed in `logs/第五阶段运行与SHA256清单.csv`; regenerate the index from the project root with `python '07_科研代码/scripts/build_stage5_run_manifest.py'`.
- The project-local Zeo++ Cygwin dependency snapshot is `environments/zeopp-cygwin-dependencies.txt`; tool acquisition, failed Conda attempts, build, and public EDI regression logs are in `02_GitHub工具/工具评估/logs/`.
- `src/mof_ibd/serial_sampling.py` and `scripts/correct_serial_sampling.py` apply prior aliquot and replacement-medium corrections to a continuous, well-mixed release series; quantified and below-LOQ values remain distinct, and missing values are refused. The blank input is `08_实验研究设计/胃肠释放取样补液修正模板.csv`.
- UPA accessibility remains structurally blocked and is documented in `05_载药计算/第五阶段UPA可达性分析.md`; no candidate-material pore metric is inferred from the EDI software fixture.
- Reproduction logs from Stage 5 are stored under `logs/` and `02_GitHub工具/工具评估/logs/`. No animal experiment was performed.

## V9 update (2026-10-25): source CIFs, model-only MOF-808 and UPA geometry

V9 creates a separate event ledger and does not rewrite V7/V8 history. Four new source artifacts are indexed in `04_MOF_MCOF/结构文件/V9_四个新原件来源与SHA256登记.csv`; Yang 2021 archive members are safety-checked and grouped in `V9_Yang2021_MOF808周期模型清单.csv`. The three CCDC entries remain ineligible for quantitative porosity because they contain unresolved partial occupancy or SQUEEZE guests and/or a pending phase/refcode identity conflict. Yang 2021 periodic Model I has a provisional source-backed chemistry gate and was used for a model-only Zeo++ run; expert review and project-batch matching remain pending. Its UPA pose/path results are rigid periodic geometry only.

## V10: Yang Table S1, 18 pristine models, and UPA geometry

V10 adds a Table S1 transcription and independent triclinic CIF audit for Yang et al. 2021. It gates the pristine models individually, preserves the source and normalized CIF hashes, and runs Zeo++ only for models that pass the explicit composition, periodic formate-connectivity, pore-water, occupancy, and Zr–O-shell checks. It does not infer formal oxidation states from CIF partial charges. The Table S1 pore-water multiplicity used for models IX–XIV and XVI is recorded as a two-cage inference because the table does not state that multiplier.

```powershell
. .\07_科研代码\scripts\set_workspace_env.ps1
python '.\07_科研代码\scripts\run_v10_yang_audit.py'
python '.\07_科研代码\scripts\run_v10_yang_zeopp_batch.py'
python '.\07_科研代码\scripts\rebuild_v10_yang_zeopp_comparison.py'
python '.\07_科研代码\scripts\run_v10_yang_zeopp_high_batch.py'
python '.\07_科研代码\scripts\rebuild_v10_yang_zeopp_high_comparison.py'
python '.\07_科研代码\scripts\audit_v10_ccdc_gamma_cd.py'
python '.\07_科研代码\scripts\sample_upa_v10_multimodel_geometry.py' --models I II V VIII XI XV XVI
python '.\07_科研代码\scripts\generate_v10_reports.py'
```

The low-sampling Zeo++ run is retained as a screening/sensitivity tier. The separate V10 high-sampling primary comparison uses the V9 Model I settings at 1.2 Å (100,000 area points/atom, 200,000 volume points/cell, 20,000 PSD points/cell); 1.0/1.5 Å probe sensitivities use 10,000/20,000. Both tiers retain `.res`, `.chan`, `.sa`, `.vol`, `.psd_histo`, exact commands, per-command exit codes, and SHA-256 values. Sampling variation is not reported as a confidence interval. The UPA screen reuses the supplied neutral/N9+/N17+ MMFF94s conformer SDF, tests periodic static poses at three uniform radius scales, and uses the orientation-aware finite-resolution configuration-space graph in `src/mof_ibd/configuration_space.py`. Its geometric paths are internal to the periodic cell and do not model external crystal-surface entry, adsorption, diffusion, or loading.

The V10 checks are in `tests/test_v10_yang_models.py`; run them with `python -m unittest 07_科研代码.tests.test_v10_yang_models -v`. Official Zeo++ EDI checks remain software regressions and are run with `scripts/verify_zeopp_reference.py`; their results do not validate a candidate MOF structure.

Reproduce the V9 source audit, import event and reports from PowerShell at the repository root:

```powershell
. .\07_科研代码\scripts\set_workspace_env.ps1
python .\07_科研代码\scripts\run_v9_source_audit.py
python .\07_科研代码\scripts\audit_v9_cyclodextrin_rings.py `
  --cif .\04_MOF_MCOF\结构文件\用户补充原始结构\1967053.cif `
  --out .\04_MOF_MCOF\结构文件\V9_来源审计\CCDC\1967053_sugar_ring_audit.json
python .\07_科研代码\scripts\audit_v9_cyclodextrin_rings.py `
  --cif .\04_MOF_MCOF\结构文件\用户补充原始结构\1967054.cif `
  --out .\04_MOF_MCOF\结构文件\V9_来源审计\CCDC\1967054_sugar_ring_audit.json
python .\07_科研代码\scripts\audit_v9_cyclodextrin_rings.py `
  --cif .\04_MOF_MCOF\结构文件\用户补充原始结构\1967055.cif `
  --out .\04_MOF_MCOF\结构文件\V9_来源审计\CCDC\1967055_sugar_ring_audit.json
python .\07_科研代码\scripts\import_user_structures.py `
  --input-dir .\04_MOF_MCOF\结构文件\用户补充原始结构 `
  --metadata .\07_科研代码\logs\V9_structure_import_metadata.json `
  --event-ledger .\04_MOF_MCOF\结构文件\V9_导入运行\source_event_ledger.json `
  --outdir .\04_MOF_MCOF\结构文件\V9_导入运行\<new-run-id> `
  --run-zeopp
python .\07_科研代码\scripts\run_zeopp_open_framework.py `
  --cif '.\04_MOF_MCOF\结构文件\V9_来源派生结构\Yang2021_SI原始CIF\SI-structures\01 periodic MOF-808 models\I.cif' `
  --model-record .\07_科研代码\logs\V9_Yang2021_MOF808_ModelI_model_record.json `
  --outdir .\04_MOF_MCOF\孔道分析\V9_ZeoPP原始运行\YANG2021_MODEL_I_reproduction `
  --prefix YANG2021_MODEL_I `
  --provisional-model-only --area-samples 100000 --volume-samples 200000 --psd-samples 20000
python .\07_科研代码\scripts\build_v9_pore_results.py `
  --run-dir .\04_MOF_MCOF\孔道分析\V9_ZeoPP原始运行\YANG2021_MODEL_I_reproduction `
  --out .\04_MOF_MCOF\孔道分析\V9_候选真实模型孔隙计算结果_reproduction.csv
python .\07_科研代码\scripts\sample_upa_v9_periodic_geometry.py `
  --cif '.\04_MOF_MCOF\结构文件\V9_来源派生结构\Yang2021_SI原始CIF\SI-structures\01 periodic MOF-808 models\I.cif' `
  --model-record .\07_科研代码\logs\V9_Yang2021_MOF808_ModelI_model_record.json `
  --conformers-sdf .\03_UPA分子研究\高级构象分析\UPA_3_modeled_protomers_low_energy_MMFF94s.sdf `
  --outdir .\05_载药计算\V9_ModelI_UPA_geometry_reproduction --trials-per-state 200 --seed 2026102501
python .\07_科研代码\scripts\build_v9_written_reports.py
python .\07_科研代码\scripts\build_v9_final_report.py
```

For calculations, use a new empty run directory; the original completed run is preserved at `04_MOF_MCOF/孔道分析/V9_ZeoPP原始运行/YANG2021_MOF808_MODEL_I/`. Its invocation and exact sampling are recorded with the raw tool outputs and final CSV. The UPA geometry command is retained in the V9 run log; the existing conformer SDF is an input and remains unchanged. To run regression tests after code changes:

```powershell
python -m py_compile .\07_科研代码\src\mof_ibd\structure_import.py .\07_科研代码\scripts\import_user_structures.py .\07_科研代码\scripts\deep_cif_audit.py .\07_科研代码\scripts\run_zeopp_open_framework.py .\07_科研代码\scripts\run_v9_source_audit.py .\07_科研代码\scripts\build_v9_import_metadata.py .\07_科研代码\scripts\build_v9_mof808_model_record.py .\07_科研代码\scripts\sample_upa_v9_periodic_geometry.py .\07_科研代码\scripts\audit_v9_cyclodextrin_rings.py .\07_科研代码\scripts\build_v9_pore_results.py .\07_科研代码\scripts\build_v9_written_reports.py .\07_科研代码\scripts\build_v9_final_report.py
python -m unittest discover -s .\07_科研代码\tests -p 'test_*.py' -v
```

V9 does not provide UPA loading, release, safety or in-vivo data, and does not promote a theoretical model to an experimental candidate.

## Phase 12B scripts (2026-12-07)

New maintained scripts; all resolve the project root from `__file__` and write only to
explicit output paths.

| Script | Purpose | Output |
|---|---|---|
| `phase12b_verify_inputs_and_software.py` | Re-verify P0 source SHA-256 and inventory software | `00_项目管理/Phase12B_资料与软件状态.csv` + `.json` |
| `phase12b_upa_path_regression.py` | Same-input V9/V10 criterion regression + grid/orientation/radius sensitivity | `05_载药计算/Phase12B_几何算法勘误与收敛性/` |
| `phase12b_zeopp_convergence.py` | Zeo++ sampling-convergence re-check on models I/II/V/VIII/XVI | `04_MOF_MCOF/孔道分析/Phase12B_ZeoPP收敛性复核_run01/` |
| `phase12b_molecular_identity.py` | RDKit identity / microstate verification and ellagic-acid microstates | `03_UPA分子研究/Phase12B_分子身份与微观态核验/` |
| `phase12b_build_forcefield_manifest.py` | Transcribe and text-verify the Pan 2025 MOF-808 force field | `04_MOF_MCOF/Phase12B_力场与DFT方法/` |
| `phase12b_build_pbpk_audit.py` | Build the UPA PBPK parameter audit | `00_项目管理/Phase12B_UPA_PBPK_parameter_audit.csv` |

```powershell
. .\07_科研代码\scripts\set_workspace_env.ps1
python .\07_科研代码\scripts\phase12b_verify_inputs_and_software.py
python .\07_科研代码\scripts\phase12b_upa_path_regression.py --models I V VIII XVI
python .\07_科研代码\scripts\phase12b_zeopp_convergence.py --models I II V VIII XVI
python .\07_科研代码\scripts\phase12b_molecular_identity.py
python .\07_科研代码\scripts\phase12b_build_forcefield_manifest.py
python .\07_科研代码\scripts\phase12b_build_pbpk_audit.py
```

Tests: `tests/test_phase12b_contracts.py` validates the generated artifacts, not the
scientific interpretation. DFT/MD/MC production runs remain blocked (no software).

## Phase 35 non-wet-lab audit tooling (2026-12-14)

Phase 35 adds two standalone audit scripts. They do not modify the maintained
`mof_ibd` library and therefore do not change the 996-test baseline.

| Script | Purpose | Output |
|---|---|---|
| `scripts/phase35_structure_identity_audit.py` | Re-read 18 Yang 2021 model CIFs, 3 gamma-CD-K CCDC CIFs and 2 experimental MOF-808 CIFs; recompute composition, occupancy, Zr-O/K-O coordination, formate/BTC carbon classes and water/hydroxo oxygen classes; compare with the V10 ledger | `04_MOF_MCOF/Phase35_结构身份审计/` |
| `scripts/phase35_geometry_path_criterion.py` | Reproduce the V9 `span>2 A` and V10 half-cell path criteria on identical inputs; add Model V/VIII positive controls and a 0.25 A / 5 deg interpolation-convergence test with path clearance | `05_载药计算/Phase35_V9V10几何路径审计/` |

```powershell
. .\07_科研代码\scripts\set_workspace_env.ps1
python .\07_科研代码\scripts\phase35_structure_identity_audit.py
python .\07_科研代码\scripts\phase35_geometry_path_criterion.py
```

Boundary: structure audit output is a diagnostic layer (no disorder resolution,
no activated model); geometry output is `MODEL_ONLY` (no diffusion, loading,
release or external-surface entry).
