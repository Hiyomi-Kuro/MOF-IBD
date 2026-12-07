# Phase 12B 执行命令与结果 SHA-256 清单

**执行日期：** 2026-12-07（Asia/Shanghai）
**Python：** `C:/Users/Helioscope/AppData/Local/Python/pythoncore-3.12-64/python.exe`（3.12.10 x64）
**运行时包：** `07_科研代码/environments/python-3.12.10-site-packages/`
**RDKit：** 2026.09.1
**Zeo++：** commit `e4bb4db054bd3a8b11f1075e4bc48ae73bc22ba9`；binary SHA-256 `1d07f47fe0dafbe0ed936d2b8526d4f7adcb64ccb689a7aab9d0c51d67769663`

> 本清单是 2026-12-07 当时的字节快照。重跑会改变输出 SHA；不得用它覆盖 V6—V10 历史清单。

---

## 1. 命令

```powershell
. .\07_科研代码\scripts\set_workspace_env.ps1

python .\07_科研代码\scripts\phase12b_verify_inputs_and_software.py `
  --out .\00_项目管理\Phase12B_资料与软件状态.csv

python .\07_科研代码\scripts\phase12b_upa_path_regression.py `
  --models I V VIII XVI `
  --outdir .\05_载药计算\Phase12B_几何算法勘误与收敛性

python .\07_科研代码\scripts\phase12b_zeopp_convergence.py `
  --models I II V VIII XVI `
  --outdir .\04_MOF_MCOF\孔道分析\Phase12B_ZeoPP收敛性复核_run01

python .\07_科研代码\scripts\phase12b_molecular_identity.py

python .\07_科研代码\scripts\phase12b_build_forcefield_manifest.py

python .\07_科研代码\scripts\phase12b_build_pbpk_audit.py

python -m unittest discover -s .\07_科研代码\tests -p "test_*.py" -v
```

---

## 2. 退出码

| 命令 | 退出码 |
|---|---:|
| phase12b_verify_inputs_and_software.py | 0 |
| phase12b_upa_path_regression.py | 0 |
| phase12b_zeopp_convergence.py（45 次 Zeo++ 调用，全部 rc=0） | 0 |
| phase12b_molecular_identity.py | 0 |
| phase12b_build_forcefield_manifest.py | 0（transcription_failures=[]） |
| phase12b_build_pbpk_audit.py | 0 |
| unittest discover（98 项） | 0 |

---

## 3. 输出 SHA-256

| SHA-256 | bytes | 路径 |
|---|---:|---|
| `e538f15d76bef9cd876d181c37cd13954efd610a46a0d1b7208b6c1c250194c9` | 23027 | `00_项目管理/Phase12B_资料与软件状态.csv` |
| `0aa8314521f2cb5e6c4feef3c9c9a2afc51d94b45253c234526d87ac35759ec2` | 1020 | `00_项目管理/Phase12B_资料与软件状态.json` |
| `3a1263c98f4203e46c344ebadcd48da4f2b6700cd93e3d7e339b1c092505e7b0` | 5055 | `00_项目管理/Phase12B_外部资料缺口更新.csv` |
| `b37da574268104e9cb65a73ca54eed9df99a68c11a4225ee69811a891c65e62b` | 7316 | `00_项目管理/Phase12B_UPA_PBPK_parameter_audit.csv` |
| `d724cb6fd49685791db54f4a9f7973d6285b986a6c69174a5600fa6f290df0e7` | 83255 | `05_载药计算/Phase12B_几何算法勘误与收敛性/phase12b_path_regression.json` |
| `352d81097c82a12f160a39054c1b98982abaad267a1ff75815e7f8401e57f516` | 12899 | `05_载药计算/Phase12B_几何算法勘误与收敛性/phase12b_v9_span_rows.csv` |
| `8a6dc31aac9b129586ec6eef0752011901f21d9d959a306929dc6b5322d20710` | 13904 | `05_载药计算/Phase12B_几何算法勘误与收敛性/phase12b_v10_path_sensitivity.csv` |
| `3940ad7be5f9d2c38d6b8c3bdfdf75c9040fb4e9a1e85782aa8f1486ffc418fc` | 42494 | `04_MOF_MCOF/孔道分析/Phase12B_ZeoPP收敛性复核_run01/phase12b_zeopp_convergence_summary.json` |
| `b46dbd6e7dc4a41c412706cbd0e920bf1c1cf35f41f7ab6c5947049647d3b8d6` | 1656 | `04_MOF_MCOF/孔道分析/Phase12B_ZeoPP收敛性复核_run01/phase12b_zeopp_convergence_comparison.csv` |
| `4abe713e656c48b0ecf332fe49c82964faaaac345ef93116fab89ad0590d6bb3` | 1773 | `03_UPA分子研究/Phase12B_分子身份与微观态核验/phase12b_molecular_identity.json` |
| `a1bd0b2f86d370ae2ad065f0c4839ee1162e1a8430040b5e5f1f9d8df48c5aed` | 4193 | `03_UPA分子研究/Phase12B_分子身份与微观态核验/Phase12B_分子身份核验表.csv` |
| `9e7daedfe17f0a4c459fbe009ad8f07b280a2c11f20f08eae70e8909c8def1d6` | 4234 | `03_UPA分子研究/Phase12B_分子身份与微观态核验/Phase12B_建模微观态核验表.csv` |
| `1a378fcde50e422a61008fbb460a102bb6d3f88e1384cef31796d8647ef00f6b` | 1341 | `03_UPA分子研究/Phase12B_分子身份与微观态核验/ellagic_acid_microstates.csv` |
| `fa3458918284f524dd98cb949634c0d32264046cd43fd606fb98025993fda386` | 20215 | `03_UPA分子研究/Phase12B_分子身份与微观态核验/ellagic_acid_microstates.sdf` |
| `dbf16ae90d64bf24b094f55e2f23142300baf14f573715608d41d23eda362a83` | 30460 | `04_MOF_MCOF/Phase12B_力场与DFT方法/Phase12B_MOF808_forcefield_manifest.csv` |
| `62629e650135f4b5c6e515d8c42f52c2c18cd1e64e184f61d0489dbc6cf9970f` | 1345 | `04_MOF_MCOF/Phase12B_力场与DFT方法/Phase12B_MOF808_forcefield_manifest.json` |

---

## 4. Zeo++ 原始输出

`04_MOF_MCOF/孔道分析/Phase12B_ZeoPP收敛性复核_run01/YANG2021_MODEL_<ID>/`：

- `res`、`sa_area10k/50k/100k`、`vol_vol20k/100k/200k`、`sa_area50k_repeat`、`vol_vol100k_repeat`
- 每个输出的 `.stdout.txt`、`.stderr.txt`
- `source_model.cif`、`model_record.json`、`framework_CCDC_radii.rad`

每个输出文件的 SHA-256 与退出码均记录在 `phase12b_zeopp_convergence_summary.json` 的 `models[].runs[]` 中。

---

## 5. 测试

```
Ran 98 tests in 12.167s
OK (skipped=1)
```

- 原 92 项 + 新增 6 项 `test_phase12b_contracts.py`。
- 97 通过、1 跳过；无 cleanup error。
- 可移植性 `PASS=11 WARN=0 FAIL=0`；导航 210 链接 0 issue（6 条历史 archive warning）。

---

## 6. 临时文件

本轮中间物：`.tmp/runs/2026-12-07/phase12b/`

- `text/`：FDA/Riad/Yang/Pan 的 PDF 文本抽取。
- `prototype/`：正式运行之前的试跑。
- `superseded_path_regression_run01/`：路径回归早期版本（已被正式运行取代）。
- `zeopp_partial_run01/`：Zeo++ 早期部分运行（已恢复并重跑）。
- `pycache_archived/`：项目目录内 `__pycache__` 的可恢复归档。
- 运行日志：`full_unittest.log`、`navigation_final.log`、`zeopp_convergence_console.log`、`phase12b_contracts_test.log`。

未删除、未覆盖同名档案。
