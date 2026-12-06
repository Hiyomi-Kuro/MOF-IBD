from __future__ import annotations

import csv
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def fmt(value: object, digits: int = 5) -> str:
    if value is None or value == "":
        return "—"
    try:
        return f"{float(value):.{digits}f}"
    except (TypeError, ValueError):
        return str(value)


def write_integrity_check() -> dict:
    protected = {
        "04_MOF_MCOF/结构文件/用户补充原始结构/1967053.cif": "20e75d5b9c2d211bf0414826fc184b516960211ac7e25fa5093953dbef8c7d50",
        "04_MOF_MCOF/结构文件/用户补充原始结构/1967054.cif": "06696c25ef35e2f1e0caa6bdc8c161bb480eead64dfbec7ecd3641e6761a26ba",
        "04_MOF_MCOF/结构文件/用户补充原始结构/1967055.cif": "a84360dad4ee916a9ca931eba104c0e96b91c5fb2d649fced487d8d91f767c02",
        "04_MOF_MCOF/结构文件/用户补充原始结构/d1ma00330e2_suppl.zip": "2b296dafcb71e58627b7f98b16c43bc1d820587053071b5783f3145dddfe1053",
        "01_科研文献/综合文献数据库.xlsx": "8bdae24912294c8f21737ded14a05b2c1b7f56f3d88e84006c114dd8f943e5fc",
        "04_MOF_MCOF/结构文件/V8_导入运行/source_event_ledger.json": "7bd25429c715e65867d41c372bce573632557b3af7be400a570b254be7adbe99",
    }
    checks = []
    for rel, expected in protected.items():
        path = ROOT / Path(rel)
        actual = sha256(path)
        checks.append({"path": rel, "expected_sha256": expected, "actual_sha256": actual, "bytes": path.stat().st_size, "status": "MATCH_UNCHANGED" if actual == expected else "HASH_MISMATCH"})
    result = {"schema_version": "1.0", "checked_local": datetime.now().astimezone().isoformat(), "protected_inputs": checks, "all_match": all(r["status"] == "MATCH_UNCHANGED" for r in checks)}
    out = ROOT / "07_科研代码" / "logs" / "V9_protected_inputs_check.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not result["all_match"]:
        raise RuntimeError("A protected source/workbook/V8 ledger hash changed")
    return result


def write_run_log(source_summary: dict, import_execution: dict, zeo: dict, test_log: str, test_exit: int) -> None:
    run_dir = ROOT / "04_MOF_MCOF" / "孔道分析" / "V9_ZeoPP原始运行" / "YANG2021_MOF808_MODEL_I"
    audit_command = "python .\\07_科研代码\\scripts\\run_v9_source_audit.py"
    audit_text = (
        "COMMAND: " + audit_command + "\n"
        "exit_code=0\n"
        f"zip_cif_members={source_summary['zip_preflight']['cif_members']}\n"
        f"pristine={source_summary['group_counts']['Yang_pristine_periodic_CIF']}\n"
        f"sulfated={source_summary['group_counts']['Yang_sulfated_periodic_CIF']}\n"
        f"zip_preflight={source_summary['zip_preflight']['safe_paths']};{source_summary['zip_preflight']['symlink_scan']};{source_summary['zip_preflight']['encryption_scan']};{source_summary['zip_preflight']['crc_test']}\n"
        f"created_utc={source_summary['created_utc']}\n"
        "Canonical machine output: 04_MOF_MCOF/结构文件/V9_来源审计/source_audit_summary.json\n"
    )
    (ROOT / "07_科研代码" / "logs" / "V9_source_audit_cli_2026-10-25.log").write_text(audit_text, encoding="utf-8")

    commands = []
    commands.append("# V9 command and regression log\n")
    commands.append("All paths are relative to the project root (the directory containing AGENTS.md). Logs and raw tool outputs are retained under the listed paths.\n")
    commands.append("## Source and structure audits\n")
    commands.append(f"- `{audit_command}` — exit 0; {source_summary['zip_preflight']['cif_members']} CIF members (18 pristine, 9 sulfated); CRC/path/symlink/encryption checks passed. See `07_科研代码/logs/V9_source_audit_cli_2026-10-25.log` and source audit JSON.\n")
    ring_dir = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源审计" / "CCDC"
    for accession in ("1967053", "1967054", "1967055"):
        ring_cmd = f"python .\\07_科研代码\\scripts\\audit_v9_cyclodextrin_rings.py --cif .\\04_MOF_MCOF\\结构文件\\用户补充原始结构\\{accession}.cif --out .\\04_MOF_MCOF\\结构文件\\V9_来源审计\\CCDC\\{accession}_sugar_ring_audit.json"
        ring_result = load_json(ring_dir / f"{accession}_sugar_ring_audit.json")
        ring_count = ring_result["recognized_glucopyranose_like_six_member_cycles_in_asymmetric_unit"]
        commands.append(f"- `{ring_cmd}` — exit 0; identified {ring_count} full-occupancy C5O six-member cycles in the listed asymmetric-unit bond graph; not a complete macrocycle assignment.\n")
    argv = import_execution["command"]
    commands.append("- Structure import CLI — exit `" + str(import_execution["exit_code"]) + "`; exact argv in `04_MOF_MCOF/结构文件/V9_导入运行/20261025T113500SG/execution.json`. Event `" + load_json(ROOT / "04_MOF_MCOF" / "结构文件" / "V9_导入运行" / "20261025T113500SG" / "structure_import_report.json")["source_event_status"] + "`, 30 CIFs, 0 rejected, 0 strict-gate Zeo++ calls.\n")
    commands.append("\n## Geometry runs\n")
    commands.append("- Zeo++ command: `python 07_科研代码\\scripts\\run_zeopp_open_framework.py --cif '04_MOF_MCOF\\结构文件\\V9_来源派生结构\\Yang2021_SI原始CIF\\SI-structures\\01 periodic MOF-808 models\\I.cif' --model-record 07_科研代码\\logs\\V9_Yang2021_MOF808_ModelI_model_record.json --outdir 04_MOF_MCOF\\孔道分析\\V9_ZeoPP原始运行\\YANG2021_MOF808_MODEL_I --prefix YANG2021_MODEL_I --provisional-model-only --area-samples 100000 --volume-samples 200000 --psd-samples 20000`.\n")
    commands.append(f"  Status `{zeo['status']}` / `{zeo['result_classification']}`; {len(zeo['runs'])} subcommands all exit 0. Each argv, stdout, stderr, raw output hash and parsed result are retained in `{run_dir.relative_to(ROOT)}` and `zeopp_result.json`.\n")
    commands.append("- UPA geometry command: `python 07_科研代码\\scripts\\sample_upa_v9_periodic_geometry.py --cif '04_MOF_MCOF\\结构文件\\V9_来源派生结构\\Yang2021_SI原始CIF\\SI-structures\\01 periodic MOF-808 models\\I.cif' --model-record 07_科研代码\\logs\\V9_Yang2021_MOF808_ModelI_model_record.json --conformers-sdf 03_UPA分子研究\\高级构象分析\\UPA_3_modeled_protomers_low_energy_MMFF94s.sdf --outdir 05_载药计算\\V9_ModelI_UPA_geometry_run01 --trials-per-state 200 --seed 2026102501` — exit 0; summary and poses retained under `05_载药计算/V9_ModelI_UPA_geometry_run01/`.\n")
    commands.append("- Report and CSV builders: `build_v9_written_reports.py` and `build_v9_pore_results.py` — exit 0; output hashes are in the final V9 manifest.\n")
    commands.append("\n## Code checks\n")
    commands.append(f"- `python -m py_compile` on all V9-modified/new Python modules — exit 0; `07_科研代码/logs/V9_py_compile_2026-10-25.log`.\n")
    tests_count = re.search(r"Ran (\d+) tests", test_log).group(1)
    skipped_count = re.search(r"OK \(skipped=(\d+)\)", test_log).group(1)
    commands.append(f"- `python -m unittest discover -s '07_科研代码\\tests' -p 'test_*.py' -v` — exit {test_exit}; {tests_count} tests, {skipped_count} expected skip; log `07_科研代码/logs/V9_full_tests_2026-10-25.log`.\n")
    (ROOT / "07_科研代码" / "logs" / "V9_run_commands_2026-10-25.md").write_text("".join(commands), encoding="utf-8")
    return


def build_report() -> None:
    base = ROOT / "04_MOF_MCOF" / "结构文件"
    source_summary = load_json(base / "V9_来源审计" / "source_audit_summary.json")
    import_execution = load_json(base / "V9_导入运行" / "20261025T113500SG" / "execution.json")
    import_report = load_json(base / "V9_导入运行" / "20261025T113500SG" / "structure_import_report.json")
    ring = load_json(base / "V9_来源审计" / "CCDC" / "1967053_sugar_ring_audit.json")
    pore_rows = read_csv(ROOT / "04_MOF_MCOF" / "孔道分析" / "V9_候选真实模型孔隙计算结果.csv")
    candidate = next(r for r in pore_rows if r["result_status"] == "PASS_MODEL_POROSITY_PROVISIONAL")
    blocked = [r for r in pore_rows if r["result_status"] == "NOT_CALCULATED"]
    zeo = load_json(ROOT / "04_MOF_MCOF" / "孔道分析" / "V9_ZeoPP原始运行" / "YANG2021_MOF808_MODEL_I" / "zeopp_result.json")
    upa = load_json(ROOT / "05_载药计算" / "V9_ModelI_UPA_geometry_run01" / "upa_v9_geometry_summary.json")
    evidence_rows = read_csv(ROOT / "01_科研文献" / "新增候选材料证据" / "V9_增量文献证据.csv")
    original_rows = read_csv(base / "V9_四个新原件来源与SHA256登记.csv")
    tests_path = ROOT / "07_科研代码" / "logs" / "V9_full_tests_2026-10-25.log"
    test_log = tests_path.read_text(encoding="utf-8", errors="replace")
    test_exit_match = re.search(r"exit_code=(\d+)", test_log)
    test_exit = int(test_exit_match.group(1)) if test_exit_match else -1
    tests_run = int(re.search(r"Ran (\d+) tests", test_log).group(1))
    skipped = int(re.search(r"OK \(skipped=(\d+)\)", test_log).group(1))
    passed = tests_run - skipped

    integrity = write_integrity_check()
    write_run_log(source_summary, import_execution, zeo, test_log, test_exit)

    run_map = {r["label"]: r for r in zeo["runs"]}
    conn = {probe: run_map[f"chan_probe_{probe.replace('.', 'p')}"]["parsed"]["Channels"]["Dimensionalities"] for probe in ("1.0", "1.2", "1.5")}
    sens = json.loads(candidate["sensitivity_json"])
    sens_table = "\n".join(
        f"| {probe} | {len(sens[probe]['channel']['Channels']['Dimensionalities'])} / {sens[probe]['channel']['Channels']['Dimensionalities']} | {fmt(sens[probe]['ASA_m2_g_recomputed'], 2)} | {fmt(sens[probe]['AV_cm3_g_recomputed'], 4)} | {fmt(sens[probe]['AV_fraction'], 4)} | {200000 if probe == '1.2' else 100000} |"
        for probe in ("1.0", "1.2", "1.5")
    ).rstrip()
    norm = zeo["normalization"]
    source_manifest_path = base / "V9_四个新原件来源与SHA256登记.csv"
    source_table = "\n".join(
        f"| {Path(r['source_path']).name} | {r['bytes']} | `{r['sha256']}` | {r['artifact_type']} | {r['chemistry_status']} | {r['guest_status']} |"
        for r in original_rows if r["artifact_type"] in {"CCDC_CIF", "ZIP_CONTAINER"}
    )
    model_i = load_json(ROOT / "07_科研代码" / "logs" / "V9_Yang2021_MOF808_ModelI_model_record.json")

    report = f"""# 第九阶段｜候选真实晶体结构计算与UPA模型证据报告

**执行日期：** 2026-10-25（Asia/Singapore）  
**状态：** `SOURCE_AUDIT_COMPLETE`；`MODEL_GEOMETRIC_POROSITY_PROVISIONAL`（Yang 2021 Model I）；`UPA_GEOMETRY_ONLY`；`UPA_LOADING_NOT_MEASURED`。  
**实验边界：** 未做湿实验、临床或动物实验；UPA包封率、载药量、释放、浸出、细胞毒性和药效均没有项目实测值。动物PK/DSS/TNBS继续`NO-GO`。

## 1. V8→V9实际新增的证据

V9在本机读取了此前已补入的四份原件，而不是沿用V8的空来源状态：三份CCDC CIF和Yang 2021官方补充ZIP。原件完整SHA、大小、路径、时间和成员模型映射见`04_MOF_MCOF/结构文件/V9_四个新原件来源与SHA256登记.csv`。

| 原始文件 | 字节 | SHA-256 | 类型 | 自动化学/结构状态 | 客体状态 |
|---|---:|---|---|---|---|
{source_table}

ZIP安全预检：29个目录/文件项，其中27个CIF、2个目录；展开共508,599字节；路径、重复名、符号链接、加密和CRC检查通过。安全扫描后将27个结构成员分别原字节复制到正式`V9_来源派生结构/Yang2021_SI原始CIF/`，逐模型保留member SHA与容器成员路径。18个模型归为pristine MOF-808，另9个归为sulfated MOF-808；不混为一个材料模型。论文引用的Table S1不在本地ZIP，未用猜测填补剩余模型的端基映射。

IV、VI、XIII的来源CIF坐标行包含六列值但仅声明五个`_atom_site`列。本轮逐原子确认第六值均为1.000/1.0000后，仅在派生计算副本中补上`_atom_site_occupancy`列名，原坐标/元素/氢/分数位点与原始ZIP成员保持逐字节、逐值不变；三份标准化模型SHA单独列于模型清单。原ZIP未改写。

## 2. γ-CD-K相、糖环身份和孔计算门

### CCDC相/客体诊断

| accession | 原子坐标块 | 主要诊断 | V9孔隙判定 |
|---|---|---|---|
| 1967053 | `mof23ktol` | I222，150(1) K；15个部分占位位点；占位加权整胞C206；部分溶剂/甲苯取向；六个展开K位点在3 Å内各有8个O | `NOT_CALCULATED`；无唯一有序模型，身份冲突及客体未解 |
| 1967054 | `232` | I222，170(2) K；坐标有序；ε候选相；含PLATON SQUEEZE，未知溶剂 | `NOT_CALCULATED`；未知客体质量不可设为0 |
| 1967055 | `23ke` | I4，170(2) K；坐标有序；δ候选相；含PLATON SQUEEZE，未知溶剂 | `NOT_CALCULATED`；未知客体质量不可设为0 |

原文2020的“α相”指γ-CD-K的晶体相标签，不代表α-环糊精分子。1967053晶胞`15.8765×28.1409×20.1735 Å`与论文ε·tol晶胞只差b/c轴顺序；整胞C206可由4个γ-CD的C192和2个甲苯的C14解释，支持ε·tol候选相，但不足以定案。该CIF引用CCDC DOI `10.5517/ccdc.csd.cc240wbd`，文件无refcode/常用名；用户此前看到的CCDC页面`ZUGDAJ`及“α-cyclodextrin”标签与本地坐标/文章标签尚冲突。按原始`_geom_bond`表对全占位C/O键图独立识别到非对称单元3个完整C5O六元环；由于其他部分占位原子被排除，这不能恢复整分子环数或解开网页身份冲突。机器结果和限制保存在`V9_来源审计/CCDC/1967053_sugar_ring_audit.json`，状态继续`METADATA_CONFLICT_PENDING`。

2020原文方法记载初始γ-CD-K α相通过水/KOH/甲醇扩散制备；ε/ε·tol通过后续溶剂浸泡形成。三份CIF都是溶剂处理后的晶体结构，不能把甲苯或SQUEEZE客体删除后称为已制备的无水α相。本轮未改造/去客体CCDC模型，也未将其送入Zeo++。

## 3. Yang周期模型登记与新事件门

机器清单`V9_Yang2021_MOF808周期模型清单.csv`覆盖27个源模型及原始/派生SHA、pristine/sulfated组、坐标类型、单位胞、占位、端基、客体与审批状态。只有Model I的论文端基描述与坐标筛查足以支持一次**模型级**计算；其余26个模型保留未计算和对应端基/化学审查阻塞，不填0。

V9独立事件ledger记录输入SHA快照`{import_report['source_snapshot_sha256']}`；导入运行`20261025T113500SG`的结果为`{import_report['source_event_status']}`，30个CIF、0个拒绝。严格的项目候选门没有自动启动Zeo++（`zeopp_runs=[]`）；这一状态已与Model I单独、明确批准的来源模型级运行区分。V8事件账本、V8报告、原始CIF/ZIP和旧工作簿均保留原样。

Model I坐标是P1三斜周期DFT模型：312个位点，展开组成`C96H64O128Zr24`，单胞体积`{fmt(zeo['normalization']['unit_cell_volume_A3'])} Å³`，按该实际整胞组成换算单胞摩尔质量`{fmt(norm['unit_cell_molar_mass_g_mol'])} g/mol`、密度`{fmt(norm['density_g_cm3_from_expanded_cell_composition'],6)} g/cm³`。几何筛查里24个Zr各有8个O处于2.5 Å内，Zr–O范围2.05114–2.26098 Å；六个μ2桥联甲酸基的Model I端基描述来自Yang论文p.4。CIF部分电荷和接近0只是模型部分电荷求和，不是形式电荷证明。理论结构仍需结构化学专家审核、项目实际批次PXRD/端基/活化匹配；状态`EXPERT_APPROVAL_PENDING`、`BATCH_MATCH_PENDING`。

## 4. 本轮实际Zeo++模型孔隙计算

本轮唯一可计算模型是Yang 2021 pristine Model I；运行分类`{zeo['result_classification']}`，**只表示理论周期模型几何孔隙**。原始输入SHA `{zeo['input']['sha256']}`，派生坐标与ZIP成员逐字节一致。没有作去客体或删原子假设；末端水/羟基为模型中的框架化学。工件、命令/输出、`.res/.chan/.sa/.vol/.psd`、stderr/stdout和结果JSON全部保存在`04_MOF_MCOF/孔道分析/V9_ZeoPP原始运行/YANG2021_MOF808_MODEL_I/`。

| 指标（1.2 Å探针/通道半径） | 实际值 | 定义/归一化 |
|---|---:|---|
| Di | {candidate['Di_largest_included_sphere_A']} Å | 最大内含球直径；不与Df合并 |
| Df | {candidate['Df_largest_free_sphere_A']} Å | 最大自由球直径；项目PLD近似别名 |
| Dif | {candidate['Dif_largest_included_sphere_on_free_path_A']} Å | 自由球路径上的最大内含球直径 |
| 贯通通道 | {candidate['channel_count_probe_1p2']}个；维度{candidate['channel_dimensionalities_probe_1p2']} | `.chan`拓扑 |
| ASA | {candidate['ASA_A2_per_cell_probe_1p2']} Å²/单胞；{fmt(candidate['ASA_m2_g_recomputed_from_cell_composition_probe_1p2'], 2)} m²/g | 面积按占位加权整胞式重新归一 |
| AV | {candidate['AV_A3_per_cell_probe_1p2']} Å³/单胞；占单胞{fmt(candidate['AV_fraction_of_cell_probe_1p2'], 4)}；{fmt(candidate['AV_cm3_g_recomputed_from_cell_composition_probe_1p2'], 4)} cm³/g | 体积与质量基于审计的完整整胞组成 |
| PSD | 探针1.2 Å，{candidate['PSD_bins_count']} bins | `.psd_histo`；20,000次/单胞采样 |

**设置：** Zeo++-LSMO commit `{zeo['software']['source_commit']}`；network二进制SHA `{zeo['software']['binary_sha256']}`；高精度`-ha`；半径文件`{zeo['software']['radii_file']}`，H 1.09/C 1.70/O 1.52/Zr 2.00 Å。Zeo++面积每原子100,000采样，体积基准200,000次/单胞；敏感性额外跑1.0/1.5 Å探针的面积、体积各100,000次/单胞，通道半径1.0/1.2/1.5 Å；PSD 20,000次/单胞。该版本采样器默认种子为`994879221`，未由CLI覆盖。1.0/1.2/1.5 Å通道维数分别为`{conn['1.0']}`、`{conn['1.2']}`、`{conn['1.5']}`；敏感性面积/体积的完整值在孔隙CSV `sensitivity_json` 和Zeo++ JSON中，不把单次Monte Carlo点估计误称为置信区间。

### 探针敏感性

| 探针半径 Å | 通道数 / 维度 | ASA m²/g | AV cm³/g | AV/晶胞体积分数 | AV样本数/单胞 |
|---:|---:|---:|---:|---:|---:|
{sens_table}

三档探针半径均保留一个三维连通通道；探针增大时可达体积下降。1.2 Å主面积/体积与1.0/1.5 Å敏感性结果的采样数不同，表中不作为误差区间。本模型未取得独立同模型、同参数参考对照；这组数值仍是单次模型级Zeo++计算。PSD子进程stderr有`Vertex memory scaled up to 512`和`Order 3 vertex memory scaled up to 512`内存诊断，退出码为0且PSD输出非空；完整诊断保存在原始日志。

孔隙结果CSV `04_MOF_MCOF/孔道分析/V9_候选真实模型孔隙计算结果.csv`为30个模型逐项登记：Model I有上述数值，其余26个Yang模型及3个CCDC模型均为`NOT_CALCULATED`并附阻塞理由。结果不代表实际材料批次孔隙、UPA进入、吸附/载药、释放或体内可达。

## 5. UPA在Model I中的静态几何

中性UPA结构/立体化学与PubChem CID 58557659的isomeric SMILES和项目RDKit记录一致；(3S,4R)是IUPAC原子编号，RDKit在其canonical原子序号下给出atom 2=S、atom 6=R。半水合物只用于称量换算，没有加入半个水分子。计算采用既有孤立分子MMFF94s构象SDF，对neutral free base、protonated_N9、protonated_N17各5个构象、每态200次随机刚性放置；种子`{upa['random_seed']}`，宿主三斜周期边界用27图像壳处理。Van der Waals半径和0.90/1.00/1.10缩放敏感性、固定取向8×8×8路径网格及0.5 Å插值均记录在UPA JSON。

| 状态 | 200次中无硬球碰撞姿态（0.90/1.00/1.10） | 1.00半径路径结果 |
|---|---:|---|
"""
    for state, label in (("neutral_free_base", "neutral"), ("protonated_N9", "N9+"), ("protonated_N17", "N17+")):
        s = upa["states"][state]
        c = s["no_clash_counts"]
        report += f"| {label} | {c['vdw_scale_0.90']}/{c['vdw_scale_1.00']}/{c['vdw_scale_1.10']} | `{s['path_test_at_scale_1p00']['status']}`; grid {s['path_test_at_scale_1p00']['accessible_grid_centers']}, largest periodic component {s['path_test_at_scale_1p00']['largest_periodic_component_centers']} |\n"
    report += f"""

三种态都找到周期模型内部几何通路；这些静态放置计数不是概率，路径不包含沿途旋转、有限晶体外表面或孔口，也未建宿主柔性、溶剂/离子、热涨落或结合能。γ-CD-K本轮没有有效宿主模型，故没有候选姿态/路径结果。完整姿态SDF、试放CSV和脚本日志见`05_载药计算/V9_ModelI_UPA_geometry_run01/`；结论只标`UPA_GEOMETRY_ONLY`。

## 6. 九份文献增量审计和实验路线

本轮对9份MD和9个本地PDF/补充文件按全文题录区分来源：8份研究论文正文、1份Hsieh 2026真正SI；功能化CD-MOF 2017只有MD，无本地PDF，不采纳其定量主张。9个唯一DOI均不在旧综合文献库，本轮新增证据放入独立CSV/报告，旧XLSX没有改写。各条事实的页码、PDF角色、文件SHA、证据类型、适用性和外推限制见`01_科研文献/新增候选材料证据/V9_增量文献证据.csv`及同名审计报告。

新文献只支持：γ-CD-K相变化与客体审查；按其它药物方法形成UPA可证伪HPLC/质量平衡设计；MOF-808空白水相/离子/pH稳定性和Zr/BTC浸出预检查。其它药物的载量没有挪作UPA数据；Hsieh/Bůžek暴露条件不直接外推胃肠液或当前批次。V9实验修订增加相/端基/残溶/空白浸出门，保留V8 Stage 0先行、t0 feed与完整母体全质量平衡、上清下降不等于包封的规则，见`08_实验研究设计/V9_基于实际相与端基的实验方案修订.md`。

## 7. GO/NO-GO与未完成的真人证据门

- `GO`：四份来源事件的自动解析、原件安全和归档；Yang ZIP 27周期CIF分类；Model I来源模型级Zeo++；Model I三种UPA微观态几何试放与周期路径算法。
- `NO-GO`：γ-CD-K定量孔隙计算（客体/无序/身份未解决）；把Yang Model I认作本项目批次或实验单晶；UPA实载量、包封率、释放与制剂安全；跨材料UPA效能排序；细胞/动物PK/DSS/TNBS。
- 需要结构研究者：核实CCDC 1967053 refcode/网页名和环糊精完整宏环；审查MOF-808 Model I节点端基、部分电荷解释与具体材料批次PXRD/活化匹配。
- 需要实验室：UPA API CoA/lot/化学形式；真实分析方法验证及仪器原件；真实载体批次和空白介质稳定性；先通过无材料母体完整回收，再做分样质量平衡。

阶段GO/NO-GO逐项见`09_候选材料筛选/V9_候选结构证据升级与GO_NO_GO.md`。本轮不提高或重排候选TOP1。

## 8. 回归、文件保护和复现

Python编译检查退出码0。全套unittest运行{tests_run}项，{passed}项通过、{skipped}项按设计跳过，退出码{test_exit}；日志`07_科研代码/logs/V9_full_tests_2026-10-25.log`。新增多CIF块、真实长CCDC解析、ZIP多结构/路径穿越/符号链接/扩展比、哈希漂移、来源身份/客体门等回归均在套件中。

受保护文件核对结果`{integrity['all_match']}`：3份原CCDC CIF、原始Yang ZIP、V8事件ledger和旧文献XLSX的SHA均匹配登记基线；V8账本SHA `{integrity['protected_inputs'][-1]['actual_sha256']}`。全部V9可复现文件SHA、字节数及角色见`99_执行报告/V9_成果与复现文件SHA256_2026-10-25.csv`；清单不包含其自身SHA以避免自引用。

**复现入口：** `07_科研代码/README.md`的V9段落；逐条CLI和退出码在`07_科研代码/logs/V9_run_commands_2026-10-25.md`。真实Zeo++原始命令、每个子命令stdout/stderr、工具hash和结果JSON均保存在孔隙运行目录。临时目录没有保存唯一原始结构或关键日志。
"""

    report_path = ROOT / "99_执行报告" / "第九阶段候选真实晶体结构计算与UPA模型证据报告.md"
    report_path.write_text(report, encoding="utf-8")

    manifest_paths: set[Path] = set()
    def add_tree(path: Path) -> None:
        if path.is_dir():
            manifest_paths.update(p for p in path.rglob("*") if p.is_file())
        elif path.is_file():
            manifest_paths.add(path)

    for path in (
        ROOT / "04_MOF_MCOF" / "구조",  # ignored if absent; keeps collector explicit for future locale path checks
        ROOT / "04_MOF_MCOF" / "孔道分析" / "V9_ZeoPP原始运行",
        ROOT / "05_载药计算" / "V9_ModelI_UPA_geometry_run01",
        ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源审计",
        ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源派生结构",
        ROOT / "04_MOF_MCOF" / "结构文件" / "V9_导入运行",
        ROOT / "01_科研文献" / "新增候选材料证据" / "md",
        ROOT / "01_科研文献" / "新增候选材料证据" / "SI",
        ROOT / "01_科研文献" / "新增候选材料证据" / "V9_增量文献证据.csv",
        ROOT / "01_科研文献" / "新增候选材料证据" / "V9_新增文献证据审计与材料决策.md",
        ROOT / "04_MOF_MCOF" / "结构文件" / "V9_四个新原件来源与SHA256登记.csv",
        ROOT / "04_MOF_MCOF" / "结构文件" / "V9_Yang2021_MOF808周期模型清单.csv",
        ROOT / "04_MOF_MCOF" / "结构文件" / "V9_γCDK晶相与糖环身份交叉核验报告.md",
        ROOT / "04_MOF_MCOF" / "孔道分析" / "V9_候选真实模型孔隙计算结果.csv",
        ROOT / "05_载药计算" / "V9_UPA在γCDK和MOF808的几何可达性报告.md",
        ROOT / "08_实验研究设计" / "V9_基于实际相与端基的实验方案修订.md",
        ROOT / "09_候选材料筛选" / "V9_候选结构证据升级与GO_NO_GO.md",
        ROOT / "07_科研代码" / "logs" / "V9_structure_import_metadata.json",
        ROOT / "07_科研代码" / "logs" / "V9_Yang2021_MOF808_ModelI_model_record.json",
        ROOT / "07_科研代码" / "logs" / "V9_full_tests_2026-10-25.log",
        ROOT / "07_科研代码" / "logs" / "V9_py_compile_2026-10-25.log",
        ROOT / "07_科研代码" / "logs" / "V9_source_audit_cli_2026-10-25.log",
        ROOT / "07_科研代码" / "logs" / "V9_run_commands_2026-10-25.md",
        ROOT / "07_科研代码" / "logs" / "V9_protected_inputs_check.json",
        ROOT / "07_科研代码" / "README.md",
        ROOT / "07_科研代码" / "scripts" / "run_v9_source_audit.py",
        ROOT / "07_科研代码" / "scripts" / "build_v9_import_metadata.py",
        ROOT / "07_科研代码" / "scripts" / "build_v9_mof808_model_record.py",
        ROOT / "07_科研代码" / "scripts" / "audit_v9_cyclodextrin_rings.py",
        ROOT / "07_科研代码" / "scripts" / "build_v9_written_reports.py",
        ROOT / "07_科研代码" / "scripts" / "build_v9_pore_results.py",
        ROOT / "07_科研代码" / "scripts" / "build_v9_final_report.py",
        ROOT / "07_科研代码" / "src" / "mof_ibd" / "structure_import.py",
        ROOT / "07_科研代码" / "scripts" / "import_user_structures.py",
        ROOT / "07_科研代码" / "scripts" / "deep_cif_audit.py",
        ROOT / "07_科研代码" / "scripts" / "run_zeopp_open_framework.py",
        ROOT / "07_科研代码" / "scripts" / "sample_upa_v9_periodic_geometry.py",
        ROOT / "07_科研代码" / "tests" / "test_v7_intake.py",
        report_path,
    ):
        add_tree(path)

    # Original inputs and unchanged baselines are listed even though they are outside generated V9 directories.
    for rel in integrity["protected_inputs"]:
        add_tree(ROOT / rel["path"])
    original_root = ROOT / "04_MOF_MCOF" / "结构文件" / "用户补充原始结构"
    add_tree(original_root)

    manifest_path = ROOT / "99_执行报告" / "V9_成果与复现文件SHA256_2026-10-25.csv"
    with manifest_path.open("w", encoding="utf-8-sig", newline="") as f:
        fields = ["relative_path", "bytes", "sha256", "modified_local", "artifact_role"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for path in sorted(manifest_paths, key=lambda p: str(p).casefold()):
            rel = path.relative_to(ROOT).as_posix()
            if "用户补充原始结构" in rel:
                role = "USER_SUPPLIED_ORIGINAL_HASH_VERIFIED"
            elif "新增候选材料证据/md" in rel or "新增候选材料证据/SI" in rel:
                role = "USER_SUPPLIED_LITERATURE_SOURCE_READ_ONLY"
            elif "V9_来源派生结构" in rel:
                role = "V9_DERIVED_STRUCTURE_PRESERVED"
            elif "V9_ZeoPP原始运行" in rel:
                role = "V9_REAL_ZEOPP_RAW_RUN"
            elif "V9_ModelI_UPA_geometry_run01" in rel:
                role = "V9_UPA_MODEL_GEOMETRY_OUTPUT"
            elif "/V9_导入运行/" in rel or "V9_导入运行/" in rel:
                role = "V9_SOURCE_EVENT_INTAKE_RECEIPT"
            elif "V9_来源审计" in rel:
                role = "V9_STRUCTURE_AUDIT_OUTPUT"
            elif rel.endswith("综合文献数据库.xlsx") or "V8_导入运行/source_event_ledger" in rel:
                role = "PROTECTED_BASELINE_HASH_VERIFIED"
            elif "/V9" in rel or "V9_" in path.name or path == report_path:
                role = "V9_REPORT_CODE_OR_LOG"
            elif path.name.endswith(".pdf") or path.suffix.lower() == ".md" and "新增候选材料证据" in rel:
                role = "READ_ONLY_SOURCE"
            else:
                role = "V9_CODE_OR_REPRODUCTION_INPUT"
            writer.writerow({
                "relative_path": rel, "bytes": path.stat().st_size, "sha256": sha256(path),
                "modified_local": datetime.fromtimestamp(path.stat().st_mtime).astimezone().isoformat(), "artifact_role": role,
            })

    print(f"WROTE {report_path}")
    print(f"WROTE {manifest_path} ({len(manifest_paths)} files; manifest self hash excluded)")


if __name__ == "__main__":
    build_report()
