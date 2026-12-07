# V9 command and regression log
All paths are relative to `D:\Download\Codex\MOF_IBD`. Logs and raw tool outputs are retained under the listed paths.
## Source and structure audits
- `python .\07_科研代码\scripts\run_v9_source_audit.py` — exit 0; 27 CIF members (18 pristine, 9 sulfated); CRC/path/symlink/encryption checks passed. See `07_科研代码/logs/V9_source_audit_cli_2026-10-25.log` and source audit JSON.
- `python .\07_科研代码\scripts\audit_v9_cyclodextrin_rings.py --cif .\04_MOF_MCOF\结构文件\用户补充原始结构\1967053.cif --out .\04_MOF_MCOF\结构文件\V9_来源审计\CCDC\1967053_sugar_ring_audit.json` — exit 0; identified 3 full-occupancy C5O six-member cycles in the listed asymmetric-unit bond graph; not a complete macrocycle assignment.
- `python .\07_科研代码\scripts\audit_v9_cyclodextrin_rings.py --cif .\04_MOF_MCOF\结构文件\用户补充原始结构\1967054.cif --out .\04_MOF_MCOF\结构文件\V9_来源审计\CCDC\1967054_sugar_ring_audit.json` — exit 0; identified 4 full-occupancy C5O six-member cycles in the listed asymmetric-unit bond graph; not a complete macrocycle assignment.
- `python .\07_科研代码\scripts\audit_v9_cyclodextrin_rings.py --cif .\04_MOF_MCOF\结构文件\用户补充原始结构\1967055.cif --out .\04_MOF_MCOF\结构文件\V9_来源审计\CCDC\1967055_sugar_ring_audit.json` — exit 0; identified 4 full-occupancy C5O six-member cycles in the listed asymmetric-unit bond graph; not a complete macrocycle assignment.
- Structure import CLI — exit `0`; exact argv in `04_MOF_MCOF/结构文件/V9_导入运行/20261025T113500SG/execution.json`. Event `NEW_OR_CHANGED_SOURCE_EVENT`, 30 CIFs, 0 rejected, 0 strict-gate Zeo++ calls.

## Geometry runs
- Zeo++ command: `python 07_科研代码\scripts\run_zeopp_open_framework.py --cif '04_MOF_MCOF\结构文件\V9_来源派生结构\Yang2021_SI原始CIF\SI-structures\01 periodic MOF-808 models\I.cif' --model-record 07_科研代码\logs\V9_Yang2021_MOF808_ModelI_model_record.json --outdir 04_MOF_MCOF\孔道分析\V9_ZeoPP原始运行\YANG2021_MOF808_MODEL_I --prefix YANG2021_MODEL_I --provisional-model-only --area-samples 100000 --volume-samples 200000 --psd-samples 20000`.
  Status `PASS_REAL_OPEN_FRAMEWORK_MODEL_METHOD_VALIDATION_WITH_CELL_COMPOSITION_NORMALIZATION` / `PASS_MODEL_POROSITY_PROVISIONAL`; 11 subcommands all exit 0. Each argv, stdout, stderr, raw output hash and parsed result are retained in `04_MOF_MCOF\孔道分析\V9_ZeoPP原始运行\YANG2021_MOF808_MODEL_I` and `zeopp_result.json`.
- UPA geometry command: `python 07_科研代码\scripts\sample_upa_v9_periodic_geometry.py --cif '04_MOF_MCOF\结构文件\V9_来源派生结构\Yang2021_SI原始CIF\SI-structures\01 periodic MOF-808 models\I.cif' --model-record 07_科研代码\logs\V9_Yang2021_MOF808_ModelI_model_record.json --conformers-sdf 03_UPA分子研究\高级构象分析\UPA_3_modeled_protomers_low_energy_MMFF94s.sdf --outdir 05_载药计算\V9_ModelI_UPA_geometry_run01 --trials-per-state 200 --seed 2026102501` — exit 0; summary and poses retained under `05_载药计算/V9_ModelI_UPA_geometry_run01/`.
- Report and CSV builders: `build_v9_written_reports.py` and `build_v9_pore_results.py` — exit 0; output hashes are in the final V9 manifest.

## Code checks
- `python -m py_compile` on all V9-modified/new Python modules — exit 0; `07_科研代码/logs/V9_py_compile_2026-10-25.log`.
- `python -m unittest discover -s '07_科研代码\tests' -p 'test_*.py' -v` — exit 0; 79 tests, 1 expected skip; log `07_科研代码/logs/V9_full_tests_2026-10-25.log`.
