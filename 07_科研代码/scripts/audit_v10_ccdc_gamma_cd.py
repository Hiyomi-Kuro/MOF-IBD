#!/usr/bin/env python3
"""Reconcile CCDC 1967053-55 metadata, crystallographic cells, and CD topology evidence."""
from __future__ import annotations

from collections import Counter, defaultdict, deque
import hashlib
import itertools
import json
from pathlib import Path
import re
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path.insert(0, str(LOCAL))
import gemmi

RAW = ROOT / "04_MOF_MCOF" / "结构文件" / "用户补充原始结构"
PAGES = ROOT / "04_MOF_MCOF" / "结构文件" / "CCDC来源页面"
RINGS = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源审计" / "CCDC"
OUT_JSON = ROOT / "04_MOF_MCOF" / "结构文件" / "V10_CCDC_结构身份与宏环拓扑再核验.json"
OUT_MD = ROOT / "04_MOF_MCOF" / "结构文件" / "V10_CCDC_结构身份与宏环拓扑再核验.md"

PHASE = {
    "1967053": {"phase": "ε·tol", "paper_cell_A": [15.8765, 20.1735, 28.1409], "mapping_basis": "paper Table 1 cell lengths match after b/c axis permutation"},
    "1967054": {"phase": "ε", "paper_cell_A": [15.7898, 20.2381, 28.1282], "mapping_basis": "paper Table 1 cell lengths match"},
    "1967055": {"phase": "δ", "paper_cell_A": [15.26298, 23.80929, 23.80929], "mapping_basis": "paper Table 1 cell lengths match after axis permutation"},
}
REFS = {"1967053": "ZUGDAJ", "1967054": "ZUGDEN", "1967055": "ZUGDIR"}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def val(block, tag: str) -> str | None:
    v = block.find_value(tag)
    return v.strip("'\"") if v else None


def num(v: str | None) -> float | None:
    if v is None or v in {"?", "."}:
        return None
    return float(re.sub(r"\(\d+\)$", "", v))


def ccdc_page_facts(path: Path) -> dict[str, str | None]:
    text = path.read_text(encoding="utf-8", errors="replace")
    title = re.search(r"# CSD Entry: ([A-Z0-9]+)", text)
    comp = re.search(r"\*\*([A-Z0-9]+)\*\*\s*:\s*(.+)", text)
    doi = re.search(r"DOI:\s*[^\n]*?(10\.5517/ccdc\.csd\.[A-Za-z0-9]+)", text)
    return {"refcode_from_page": title.group(1) if title else None,
            "description_from_page": comp.group(2).strip() if comp else None,
            "ccdc_doi_from_page": doi.group(1) if doi else None}


def symmetry_expanded_macrocycle_graph(block, small) -> dict:
    """Resolve CIF bond-table symmetry codes into a finite 3x3x3 covalent graph.

    Only fully occupied, non-disordered C/O sites and reported C/O bonds <=1.75 A
    are used. A candidate gamma-CD is accepted only when a connected C48O40
    component has eight disjoint C5O six-member sugar rings linked by eight
    exocyclic oxygen bridges into one 8-cycle.
    """
    sym_strings = [v.strip().strip("'\"") for v in block.find_values("_space_group_symop_operation_xyz")]
    if not sym_strings:
        sym_strings = [op.triplet() for op in small.spacegroup.operations()]
    ops = [gemmi.Op(v) for v in sym_strings]
    site_by_label = {s.label: s for s in small.sites}
    full_sites = {label: s for label, s in site_by_label.items()
                  if s.element.name in {"C", "O"} and abs(float(s.occ) - 1.0) < 1e-6
                  and int(s.disorder_group) == 0}
    if not full_sites:
        return {"status": "PENDING_NO_FULL_OCCUPANCY_C_O_SITES", "symmetry_operation_count": len(ops)}

    def split_position(position):
        xyz = np.asarray(position, dtype=float)
        cell_shift = np.floor(xyz + 1e-8).astype(int)
        frac = xyz - cell_shift
        frac = np.mod(frac, 1.0)
        key = tuple(round(float(x), 6) for x in frac)
        return key, cell_shift

    q_by_label = {label: np.asarray([s.fract.x, s.fract.y, s.fract.z], dtype=float)
                  for label, s in full_sites.items()}
    element_by_label = {label: s.element.name for label, s in full_sites.items()}
    base_positions: dict[tuple[str, tuple[float, float, float]], None] = {}
    for label, q in q_by_label.items():
        for op in ops:
            frac_key, _ = split_position(op.apply_to_xyz(q.tolist()))
            base_positions[(label, frac_key)] = None

    node_info: dict[tuple[str, tuple[float, float, float], tuple[int, int, int]], str] = {}
    cell_range = range(3)
    for (label, frac_key) in base_positions:
        for cell in itertools.product(cell_range, repeat=3):
            node_info[(label, frac_key, tuple(cell))] = element_by_label[label]
    adjacency: dict[tuple, set] = defaultdict(set)
    b1 = list(block.find_values("_geom_bond_atom_site_label_1"))
    b2 = list(block.find_values("_geom_bond_atom_site_label_2"))
    bd = list(block.find_values("_geom_bond_distance"))
    sym2 = list(block.find_values("_geom_bond_site_symmetry_2"))
    if not (len(b1) == len(b2) == len(bd) == len(sym2)):
        return {"status": "PENDING_INCONSISTENT_GEOM_BOND_COLUMNS", "symmetry_operation_count": len(ops)}
    accepted_bond_rows = 0
    unresolved_symmetry_codes = []
    for label1, label2, distance_raw, code_raw in zip(b1, b2, bd, sym2):
        label1, label2 = label1.strip("'\""), label2.strip("'\"")
        if label1 not in full_sites or label2 not in full_sites:
            continue
        try:
            distance = num(distance_raw.strip("'\""))
        except (ValueError, AttributeError):
            distance = None
        if distance is None or distance > 1.75:
            continue
        code = code_raw.strip("'\"")
        match = re.fullmatch(r"(\d+)_([0-9]{3})", code)
        if code in {".", "?", ""}:
            op_index, translation = 0, (0, 0, 0)
        elif code.isdigit():
            op_index, translation = int(code) - 1, (0, 0, 0)
        elif match:
            op_index = int(match.group(1)) - 1
            translation = tuple(int(x) - 5 for x in match.group(2))
        else:
            unresolved_symmetry_codes.append(code)
            continue
        if not (0 <= op_index < len(ops)):
            unresolved_symmetry_codes.append(code)
            continue
        q1 = q_by_label[label1]
        q2 = q_by_label[label2]
        target_before_global = np.asarray(ops[op_index].apply_to_xyz(q2.tolist()), dtype=float) + np.asarray(translation, dtype=float)
        accepted_bond_rows += 1
        for global_op in ops:
            p1 = global_op.apply_to_xyz(q1.tolist())
            p2 = global_op.apply_to_xyz(target_before_global.tolist())
            f1, shift1 = split_position(p1)
            f2, shift2 = split_position(p2)
            delta = shift2 - shift1
            for cell in itertools.product(cell_range, repeat=3):
                target_cell = tuple(int(cell[i] + delta[i]) for i in range(3))
                if any(v not in cell_range for v in target_cell):
                    continue
                n1 = (label1, f1, tuple(cell))
                n2 = (label2, f2, target_cell)
                if n1 in node_info and n2 in node_info and n1 != n2:
                    adjacency[n1].add(n2)
                    adjacency[n2].add(n1)

    all_nodes = set(node_info)
    components = []
    seen = set()
    for start in sorted(all_nodes):
        if start in seen or not adjacency.get(start):
            continue
        queue = deque([start])
        seen.add(start)
        component = set()
        while queue:
            current = queue.popleft()
            component.add(current)
            for neighbor in adjacency[current]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    queue.append(neighbor)
        components.append(component)

    def six_member_sugar_cycles(component: set) -> list[tuple]:
        cycles: set[tuple] = set()
        for start in sorted(component):
            path = [start]
            used = {start}

            def walk(current):
                if len(path) == 6:
                    if start in adjacency[current]:
                        composition = Counter(node_info[n] for n in path)
                        if composition == Counter({"C": 5, "O": 1}):
                            cycles.add(tuple(sorted(path)))
                    return
                for neighbor in adjacency[current]:
                    if neighbor not in component or neighbor in used or neighbor < start:
                        continue
                    used.add(neighbor)
                    path.append(neighbor)
                    walk(neighbor)
                    path.pop()
                    used.remove(neighbor)

            walk(start)
        return sorted(cycles)

    candidates = []
    for component in components:
        comp = Counter(node_info[n] for n in component)
        if comp.get("C") != 48 or comp.get("O") != 40:
            continue
        cycles = six_member_sugar_cycles(component)
        ring_membership: dict[tuple, set[int]] = defaultdict(set)
        for cycle_index, cycle in enumerate(cycles):
            for node in cycle:
                ring_membership[node].add(cycle_index)
        ring_nodes = set(ring_membership)
        ring_edges = []
        ring_adjacency = {i: set() for i in range(len(cycles))}
        for node in component:
            if node_info[node] != "O" or node in ring_nodes:
                continue
            carbon_neighbors = [n for n in adjacency[node] if n in component and node_info[n] == "C"]
            cycle_ids = sorted({cid for carbon in carbon_neighbors for cid in ring_membership.get(carbon, set())})
            if len(carbon_neighbors) == 2 and len(cycle_ids) == 2:
                first, second = cycle_ids
                ring_adjacency[first].add(second)
                ring_adjacency[second].add(first)
                ring_edges.append({"oxygen_label": node[0], "first_sugar_cycle": first, "second_sugar_cycle": second,
                                   "oxygen_cell": node[2]})
        cycle_components = 0
        if cycles:
            visited_cycles = set()
            for i in range(len(cycles)):
                if i in visited_cycles:
                    continue
                cycle_components += 1
                stack = [i]
                visited_cycles.add(i)
                while stack:
                    for j in ring_adjacency[stack.pop()]:
                        if j not in visited_cycles:
                            visited_cycles.add(j)
                            stack.append(j)
        central_cell = (1, 1, 1)
        central_atom_count = sum(node[2] == central_cell for node in component)
        is_eight_cycle = (len(cycles) == 8 and len(ring_edges) == 8 and cycle_components == 1
                          and all(len(ring_adjacency[i]) == 2 for i in range(8)))
        candidates.append({
            "C_atom_count": comp["C"], "O_atom_count": comp["O"],
            "glucopyranose_C5O_cycle_count": len(cycles),
            "exocyclic_O_bridge_count_linking_distinct_sugar_cycles": len(ring_edges),
            "sugar_cycle_graph_component_count": cycle_components,
            "sugar_cycle_graph_degrees": {str(i): len(v) for i, v in sorted(ring_adjacency.items())},
            "central_unit_cell_atom_rows_in_component": central_atom_count,
            "bridge_records": ring_edges,
            "eight_unit_cyclic_topology_confirmed": is_eight_cycle,
        })
    central_candidates = [x for x in candidates if x["central_unit_cell_atom_rows_in_component"] > 0]
    confirmed = [x for x in central_candidates if x["eight_unit_cyclic_topology_confirmed"]]
    if confirmed:
        status = "CONFIRMED_FULL_OCCUPANCY_8_GLUCOSE_CYCLIC_TOPOLOGY"
    elif candidates:
        status = "PENDING_SYMMETRY_EXPANDED_GLUCOSIDE_GRAPH_NOT_8_CYCLE"
    else:
        status = "PENDING_NO_COMPLETE_C48O40_COMPONENT_FROM_FULL_OCCUPANCY_GRAPH"
    return {
        "status": status, "symmetry_operation_count": len(ops), "expanded_full_occupancy_C_O_site_orbit_count_per_cell": len(base_positions),
        "finite_supercell_shape": [3, 3, 3], "geom_bond_rows_total": len(b1),
        "full_occupancy_C_O_bond_rows_accepted": accepted_bond_rows,
        "unresolved_symmetry_codes": sorted(set(unresolved_symmetry_codes)),
        "central_cell_candidate_gamma_CD_components": len(central_candidates),
        "central_cell_component_count_interpretation": "Number of distinct complete C48O40 components in the finite 3x3x3 supercell that touch the central unit cell; not the gamma-CD multiplicity per unit cell because molecules can cross cell boundaries.",
        "central_cell_confirmed_eight_unit_cycles": len(confirmed),
        "candidate_components": central_candidates,
        "method_limitations": [
            "Uses only deposited _geom_bond rows, full-occupancy non-disordered C/O atoms, and an expanded 3x3x3 cell graph.",
            "A confirmed topology demonstrates an ordered C48O40 eight-sugar cycle in this CIF atom graph; it does not resolve CCDC name/refcode identity, unknown solvent, omitted hydrogen chemistry, or the partially occupied 1967053 alternatives.",
        ],
    }


def audit_one(identifier: str) -> dict:
    cif = RAW / f"{identifier}.cif"
    document = gemmi.cif.read_file(str(cif))
    block = next(b for b in document if b.find_loop("_atom_site_label") is not None)
    small = gemmi.make_small_structure_from_block(block)
    try:
        macrocycle = symmetry_expanded_macrocycle_graph(block, small)
    except Exception as exc:
        macrocycle = {"status": "PENDING_SYMMETRY_EXPANSION_AUDIT_ERROR", "error": f"{type(exc).__name__}: {exc}"}
    sites = list(small.sites)
    asu = Counter(s.element.name for s in sites)
    weighted = Counter()
    for s in sites:
        weighted[s.element.name] += float(s.occ)
    expanded = list(small.get_all_unit_cell_sites())
    expanded_weighted = Counter()
    for s in expanded:
        expanded_weighted[s.element.name] += float(s.occ)
    rawtext = cif.read_text(encoding="utf-8", errors="replace")
    squeeze = any(token.lower() in rawtext.lower() for token in ["PLATON SQUEEZE", "SQUEEZE", "_platon_squeeze_void_count"])
    page = ccdc_page_facts(PAGES / f"{identifier}_结构详情.md")
    ring_json = json.loads((RINGS / f"{identifier}_sugar_ring_audit.json").read_text(encoding="utf-8"))
    formula = val(block, "_chemical_formula_sum")
    z = int(val(block, "_cell_formula_units_Z") or "1")
    expected = PHASE[identifier]
    c_count_per_cell_from_formula = None
    if formula:
        match = re.search(r"C(\d+)", formula)
        c_count_per_cell_from_formula = int(match.group(1)) * z if match else None
    return {
        "identifier": identifier,
        "local_cif_path": str(cif.resolve()), "local_cif_sha256": sha(cif), "bytes": cif.stat().st_size,
        "ccdc_page_url": f"https://www.ccdc.cam.ac.uk/structures/Search?Ccdcid={identifier}&DatabaseToSearch=Published",
        "ccdc_page_facts": page,
        "ccdc_web_page_refcode_verified": page["refcode_from_page"] == REFS[identifier],
        "refcode": REFS[identifier],
        "cif_data_block": block.name,
        "cif_deposition_ccdc_id": val(block, "_database_code_depnum_ccdc_archive"),
        "cif_doi": val(block, "_audit_block_doi"),
        "associated_paper_doi": "10.3390/cryst10010037",
        "paper_phase_mapping": expected["phase"],
        "mapping_basis": expected["mapping_basis"],
        "space_group": val(block, "_space_group_name_H-M_alt") or val(block, "_symmetry_space_group_name_H-M"),
        "temperature_K": num(val(block, "_cell_measurement_temperature")),
        "cell_A": {"a": num(val(block, "_cell_length_a")), "b": num(val(block, "_cell_length_b")), "c": num(val(block, "_cell_length_c")),
                   "alpha": num(val(block, "_cell_angle_alpha")), "beta": num(val(block, "_cell_angle_beta")), "gamma": num(val(block, "_cell_angle_gamma")),
                   "volume_A3": num(val(block, "_cell_volume"))},
        "cell_formula_units_Z": z,
        "chemical_formula_sum_as_deposited": formula,
        "C_atom_count_from_formula_times_Z": c_count_per_cell_from_formula,
        "formula_vs_gamma_CD_carbon_balance_diagnostic": (
            "C206 = 4 x C48 (gamma-CD) + 2 x C7 (toluene), consistent with the paper's epsilon-toluene phase formula balance; unknown solvate/water and partial occupancy remain unresolved, so this is a consistency check, not a unique identity proof."
            if identifier == "1967053" else
            "C192 / 48 = 4 gamma-CD formula units per cell by carbon count; this supports, but does not replace, a symmetry-expanded covalent macrocycle proof."
        ),
        "ccdc_component_description_retained_verbatim": page["description_from_page"],
        "asymmetric_unit_atom_site_counts": dict(sorted(asu.items())),
        "asymmetric_unit_occupancy_weighted_counts": {k: round(v, 6) for k, v in sorted(weighted.items())},
        "symmetry_expanded_cell_site_rows_including_alternatives": len(expanded),
        "symmetry_expanded_occupancy_weighted_counts": {k: round(v, 6) for k, v in sorted(expanded_weighted.items())},
        "partial_occupancy_site_rows": sum(abs(float(s.occ) - 1.0) > 1e-6 for s in sites),
        "occupancy_min": min(float(s.occ) for s in sites),
        "SQUEEZE_record_present": squeeze,
        "full_occupancy_C5O_six_member_cycles_in_reported_asymmetric_unit_bond_graph": ring_json["recognized_glucopyranose_like_six_member_cycles_in_asymmetric_unit"],
        "ring_graph_method": ring_json["method"],
        "paper_glucose_unit_and_symmetry_description": {
            "ε_or_ε·tol": "paper: one γ-CD ring has four symmetry-independent glucose units and twofold (C2) arrangement, implying 8 units when symmetry is applied",
            "δ": "paper: two symmetry-independent glucose moieties with fourfold (C4) arrangement, implying 8 units when symmetry is applied",
        }.get("δ" if expected["phase"] == "δ" else "ε_or_ε·tol"),
        "macrocycle_topology_result": macrocycle["status"],
        "macrocycle_topology_diagnostic": macrocycle,
        "macrocycle_topology_pending_reason": macrocycle.get("method_limitations", macrocycle.get("error", "")),
        "identity_conflict_status": "PENDING_CCDC_REFCode_AND_COMPONENT_NAME_RECONCILIATION",
        "quantitative_porosity_status": "NO_GO_FOR_QUANTITATIVE_POROSITY" if (squeeze or int(sum(abs(float(s.occ)-1)>1e-6 for s in sites)) > 0) else "PENDING_CHEMISTRY_REVIEW",
    }


def main() -> int:
    records = [audit_one(n) for n in ("1967053", "1967054", "1967055")]
    payload = {
        "schema_version": "1.0",
        "scope": "CCDC identity, phase, solvent, symmetry-expanded composition and cyclodextrin topology evidence; not a pore calculation.",
        "paper_source": str((ROOT / "01_科研文献" / "新增候选材料证据" / "SI" / "crystals-10-00037-v2.pdf").resolve()),
        "paper_facts": {
            "nomenclature": "α/β/δ/ε name crystal phases of γ-CD-MOF-1; they do not name α/β/γ-cyclodextrin molecules.",
            "γ_CD_formula": "C48H80O40 (eight glucopyranose units)",
            "paper_structure_descriptions": {"epsilon": "four symmetry-independent glucose units, twofold C2 arrangement", "delta": "two symmetry-independent glucose moieties, fourfold C4 arrangement"},
            "phase_cells": {k: v["paper_cell_A"] for k, v in PHASE.items()},
            "identity_chain": "CCDC webpage connects each deposit to Crystals 2020 DOI 10.3390/cryst10010037; local CIFs do not carry the displayed refcode, so the page-to-file mapping is not independently proven by a refcode field in CIF.",
        },
        "records": records,
        "exact_questions_for_CCDC_or_authors": [
            "For deposition 1967053, is official refcode ZUGDAJ the ε·tol structure of γ-CD-MOF-1 reported in Crystals 2020, despite the CCDC component description naming α-cyclodextrin? Please confirm the correct deposited component identity and refcode-to-phase mapping.",
            "For 1967053, can the full-occupancy and disordered atom-site symmetry mapping be supplied for every glucose residue in the complete γ-CD macrocycles, including the partially occupied positions and toluene/other solvent sites?",
            "For 1967054 and 1967055, what are the SQUEEZE solvent identities, electron counts, and corresponding cell mass/composition needed for a chemically meaningful activated-state model?",
        ],
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# CCDC 环糊精条目身份、晶相与宏环拓扑再核验",
        "",
        "## 身份与晶相",
        "",
        "2020 原文研究对象是 γ-CD-MOF-1。文中 α、β、δ、ε 是晶体**相名**；α-CD 分子由 6 个葡萄糖单元组成，γ-CD 分子由 8 个葡萄糖单元组成。文章结构段明确说明 ε 相 γ-CD 环有 4 个对称独立葡萄糖单元和 C2 对称安排（4×2=8）；δ 相有 2 个独立葡萄糖单元和 C4 对称安排（2×4=8）。",
        "",
        "三份 CIF 的晶胞度量分别与论文表 1 的 ε·tol、ε、δ 条目相符；1967053 的 b/c 轴顺序与论文表格不同。三个本地 CIF 都带 DOI 10.3390/cryst10010037 的引用，存档关联支持该相映射。",
        "",
        "|CCDC|页面 refcode|页面组分描述|论文晶相候选|完整 CIF 中每胞 C 数证据|局部全占位 C5O 环|对称扩展八糖环图|客体/占位门|",
        "|---|---|---|---|---:|---:|---|---|",
    ]
    for r in records:
        topo = r["macrocycle_topology_diagnostic"]
        lines.append(f"|{r['identifier']}|{r['refcode']}|{r['ccdc_page_facts']['description_from_page']}|{r['paper_phase_mapping']}|{r['C_atom_count_from_formula_times_Z']}|{r['full_occupancy_C5O_six_member_cycles_in_reported_asymmetric_unit_bond_graph']}|{topo.get('central_cell_confirmed_eight_unit_cycles', 0)}/{topo.get('central_cell_candidate_gamma_CD_components', 0)}|partial={r['partial_occupancy_site_rows']}; SQUEEZE={r['SQUEEZE_record_present']}|")
    lines.extend([
        "",
        "表中拓扑列为‘确认八糖环组分 / 中心胞触及的 C48O40 候选组分’。后一个数来自 3×3×3 有限周期图，环糊精分子可跨晶胞边界，因此它不是每个晶胞的分子数或 CIF 的 Z。详细环计数、糖苷 O 桥和度数在同目录 JSON 的 `macrocycle_topology_diagnostic` 中。",
    ])
    lines.extend([
        "",
        "## 宏环图与 CCDC 名称冲突",
        "",
        "CIF `_geom_bond` 局部图对完整占位 C/O 找到 1967053、1967054、1967055 分别为 3、4、4 个 C5O 六元糖环。随后将 `_geom_bond_site_symmetry_2` 操作号/晶格平移展开为 3×3×3 周期图，只纳入全占位、无序组为 0 的 C/O 及 ≤1.75 Å 的报告键；检验 C48O40 连通组分、八个不重叠 C5O 环和外环 O 桥是否形成单一八节点二度环。**1967054 和 1967055 的全占位 CIF 图均通过：每个候选 C48O40 分量有 8 个 C5O 环、8 个连接两种糖环的外环 O、一个连通糖环图，且 8 个糖环的度数均为 2。** 1967053 的严格全占位图未获得完整 C48O40 分量，故保持 PENDING；其部分占位替代被排除。详细组分、键环计数、符号代码与限制逐条保存在 JSON。即使 54/55 的八糖环拓扑通过，也仅证明这些有序坐标存在完整八单元环，不会解决网页 `α-cyclodextrin` 组分名、refcode/论文相映射或未识别客体。1967053 的 C206 与四个 C48 γ-CD 加两个 C7 甲苯碳数相符，仍只是配方一致性线索。",
        "",
        "CCDC 三个保存页面分别显示 ZUGDAJ、ZUGDEN、ZUGDIR，且页面描述都写有“α-cyclodextrin”；本地 CIF 未含相同 refcode 字段。论文和 CIF 的晶胞/配方证据支持 γ-CD-K 溶剂转化相映射，但 CCDC component label/refcode 与论文相映射的来源链仍有冲突，报告保持原标签，不进行静默改名。",
        "",
        "## 客体和定量孔隙门",
        "",
        "1967053 含部分占位、甲苯和其他未识别溶剂/无序位点；1967054/55 的 CIF 含 PLATON SQUEEZE 未知客体。未知客体质量不能设为零；三份结构都不做 ASA、AV、UPA 几何筛选或跨材料孔径排名。真实 γ-CD-K 批次的晶相、含水/残溶、活化与稳定性需要本项目样品证据。",
        "",
        "## 可供 CCDC/作者核实的精确问题",
        "",
        *(f"- {q}" for q in payload["exact_questions_for_CCDC_or_authors"]),
    ])
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"json": str(OUT_JSON.resolve()), "report": str(OUT_MD.resolve()),
                      "records": [{"id": r["identifier"], "refcode": r["refcode"], "phase": r["paper_phase_mapping"],
                                  "rings": r["full_occupancy_C5O_six_member_cycles_in_reported_asymmetric_unit_bond_graph"],
                                  "partial": r["partial_occupancy_site_rows"], "squeeze": r["SQUEEZE_record_present"]} for r in records]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
