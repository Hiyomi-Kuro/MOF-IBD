"""Auditable transcription and chemistry checks for Yang 2021 Table S1.

The published topology is kept separate from CIF-derived diagnostics.  The
module never treats atom-site partial charges as formal oxidation states.
"""
from __future__ import annotations

from collections import Counter
from itertools import product
from pathlib import Path
import hashlib
import math
import re

import gemmi
import numpy as np


MODELS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII"]
EDGES = [(1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 1)]
PDF_LATTICE_A = {
    "I": 35.282, "II": 35.131, "III": 35.000, "IV": 35.270,
    "V": 35.391, "VI": 35.411, "VII": 34.947, "VIII": 35.362,
    "IX": 35.278, "X": 35.274, "XI": 35.253, "XII": 35.222,
    "XIII": 35.186, "XIV": 35.132, "XV": 35.529, "XVI": 35.298,
    "XVII": 35.331, "XVIII": 35.409,
}
PORE_WATER = {m: 0 for m in MODELS}
PORE_WATER.update({m: i for i, m in enumerate(["IX", "X", "XI", "XII", "XIII", "XIV"], start=1)})
PORE_WATER["XVI"] = 5


def _bridge() -> tuple[str, str, str]:
    return ("μ2-formate [table text spans α/β]", "TABLE_SPAN_TO_EDGE", "μ2-formate")


def _single(kind: str, beta: str = "—") -> tuple[str, str, str]:
    return (kind, beta, "")


def _pair(a: str, b: str) -> tuple[str, str, str]:
    return (a, b, "")


def _row(*groups: tuple[str, str, str]) -> list[dict[str, str]]:
    if len(groups) != 6:
        raise ValueError("a Zr6 node row must contain six Zr-Zr edge groups")
    return [{"zr_i": str(i), "zr_j": str(j), "alpha_printed": a, "beta_printed": b, "edge_bridge_printed": bridge}
            for (i, j), (a, b, bridge) in zip(EDGES, groups)]


# Manual visual transcription from the Table S1 image on printed page S2.
# A spanning μ2-formate glyph is recorded once in edge_bridge_printed; the
# alpha/beta cells explicitly record that the printed glyph spans both slots.
TABLE_S1 = {
    "I": _row(*([_bridge()] * 6)),
    "II": _row(_bridge(), _single("κ1-formate"), _bridge(), _single("κ1-formate"), _bridge(), _single("κ1-formate")),
    "III": _row(_bridge(), _single("κ1-formate"), _single("κ1-formate"), _single("κ1-formate"), _single("κ1-formate"), _single("κ1-formate")),
    "IV": _row(*([_bridge()] * 5), _single("hydroxo")),
    "V": _row(*([_bridge()] * 5), _pair("hydroxo", "aqua")),
    "VI": _row(*([_bridge()] * 5), _pair("aqua", "aqua")),
    "VII": _row(*([_single("κ1-formate")] * 6)),
    "VIII": _row(*([_single("κ2-formate")] * 6)),
    **{m: _row(*([_bridge()] * 6)) for m in ["IX", "X", "XI", "XII", "XIII", "XIV"]},
    "XV": _row(*([_pair("κ1-formate", "aqua")] * 6)),
    "XVI": _row(*([_pair("κ1-formate", "aqua")] * 6)),
    "XVII": _row(_pair("κ1-formate", "aqua"), _bridge(), _pair("κ1-formate", "aqua"), _bridge(), _pair("κ1-formate", "aqua"), _bridge()),
    "XVIII": _row(*([_pair("aqua", "hydroxo")] * 6)),
}


def table_counts(model: str) -> Counter[str]:
    """Return per-Zr6-node ligand counts from Table S1 topology."""
    if model not in TABLE_S1:
        raise KeyError(model)
    c: Counter[str] = Counter()
    for edge in TABLE_S1[model]:
        if edge["edge_bridge_printed"]:
            c["μ2-formate"] += 1
            continue
        for slot in (edge["alpha_printed"], edge["beta_printed"]):
            if slot == "—" or slot == "TABLE_SPAN_TO_EDGE":
                continue
            c[slot] += 1
    return c


def expected_composition(model: str) -> dict[str, int]:
    """Derive per-cell atom counts from Table S1, with four Zr6 nodes/cell.

    Model I is the reference cell composition independently counted from its
    explicit atom sites.  Table-listed pore water is added once per primitive
    CIF cell, as verified by IX-XIV and XVI against their coordinate counts.
    """
    counts = table_counts(model)
    # Model I: C96 H64 O128 Zr24; six formates/node and four nodes/cell.
    atom = {"C": 96, "H": 64, "O": 128, "Zr": 24}
    reference = Counter({"μ2-formate": 6})
    ligand_atoms = {
        "μ2-formate": Counter({"C": 1, "H": 1, "O": 2}),
        "κ1-formate": Counter({"C": 1, "H": 1, "O": 2}),
        "κ2-formate": Counter({"C": 1, "H": 1, "O": 2}),
        "aqua": Counter({"H": 2, "O": 1}),
        "hydroxo": Counter({"H": 1, "O": 1}),
    }
    delta = Counter()
    for label in set(reference) | set(counts):
        n = counts[label] - reference[label]
        for e, amount in ligand_atoms[label].items():
            delta[e] += 4 * n * amount
    # CIF coordinates contain two tetrahedral pore cages per primitive cell
    # for the I-derived water series (IX-XIV) and XVI.  The Table S1 count is
    # therefore interpreted per pore cage; the factor of two is a structural
    # multiplicity inference from the explicit CIF guest counts, not wording
    # printed in the table.
    water = PORE_WATER[model] * (2 if model in {"IX", "X", "XI", "XII", "XIII", "XIV", "XVI"} else 1)
    delta["H"] += 2 * water
    delta["O"] += water
    return {e: atom.get(e, 0) + delta[e] for e in ["C", "H", "O", "Zr"]}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _cell_basis(cell: gemmi.UnitCell) -> np.ndarray:
    vectors = [cell.orthogonalize(gemmi.Fractional(*v)) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    return np.asarray([[v.x for v in vectors], [v.y for v in vectors], [v.z for v in vectors]], dtype=float)


def periodic_distances(frac: np.ndarray, cell: gemmi.UnitCell) -> tuple[np.ndarray, np.ndarray]:
    """All-site minimum periodic distances and image shifts for triclinic cells."""
    delta = frac[None, :, :] - frac[:, None, :]
    n = len(frac)
    best = np.full((n, n), np.inf, dtype=float)
    shifts = np.zeros((n, n, 3), dtype=np.int16)
    basis = _cell_basis(cell)
    for off in product((-1, 0, 1), repeat=3):
        cart = (delta - np.asarray(off, dtype=float)) @ basis.T
        d2 = np.einsum("ijk,ijk->ij", cart, cart)
        take = d2 < best
        best[take] = d2[take]
        # The image of atom j is frac[j] - off.
        shifts[take] = -np.asarray(off, dtype=np.int16)
    return np.sqrt(best), shifts


def _site_to_row(site) -> dict[str, object]:
    return {"label": site.label, "element": site.element.name,
            "fractional_xyz": [float(site.fract.x), float(site.fract.y), float(site.fract.z)],
            "occupancy": float(site.occ), "disorder_group": int(site.disorder_group)}


def audit_model(model: str, cif_path: Path, source_path: Path, *, patch_verified: bool = False) -> dict[str, object]:
    doc = gemmi.cif.read_file(str(cif_path))
    block = doc.sole_block()
    small = gemmi.make_small_structure_from_block(block)
    sites = list(small.sites)
    elements = [s.element.name for s in sites]
    comp = dict(sorted(Counter(elements).items()))
    frac = np.asarray([[s.fract.x, s.fract.y, s.fract.z] for s in sites], dtype=float)
    distances, image_shifts = periodic_distances(frac, small.cell)
    labels = [s.label for s in sites]
    zrs = [i for i, e in enumerate(elements) if e == "Zr"]
    oxy = [i for i, e in enumerate(elements) if e == "O"]
    carbons = [i for i, e in enumerate(elements) if e == "C"]
    hydrogens = [i for i, e in enumerate(elements) if e == "H"]

    zro_counts = [sum(distances[z, o] < 2.5 for o in oxy) for z in zrs]
    zro_values = [float(distances[z, o]) for z in zrs for o in oxy if distances[z, o] < 2.5]
    h_by_o = {o: [h for h in hydrogens if distances[o, h] < 1.25] for o in oxy}
    z_by_o = {o: [z for z in zrs if distances[o, z] < 2.5] for o in oxy}
    o_h_zr_patterns = Counter((len(h_by_o[o]), len(z_by_o[o])) for o in oxy if h_by_o[o])
    pore_water = sum(len(h_by_o[o]) == 2 and len(z_by_o[o]) == 0 for o in oxy)
    terminal_aqua = sum(len(h_by_o[o]) == 2 and len(z_by_o[o]) == 1 for o in oxy)
    terminal_hydroxo = sum(len(h_by_o[o]) == 1 and len(z_by_o[o]) == 1 for o in oxy)

    formates: list[dict[str, object]] = []
    for c in carbons:
        c_oxygen = sorted((float(distances[c, o]), o) for o in oxy)
        c_hydrogen = sorted((float(distances[c, h]), h) for h in hydrogens)
        if len(c_oxygen) < 2 or c_oxygen[1][0] >= 1.50 or not c_hydrogen or c_hydrogen[0][0] >= 1.25:
            continue
        o1, o2 = c_oxygen[0][1], c_oxygen[1][1]
        contacts = []
        for o in (o1, o2):
            contacts.append([(z, tuple(int(x) for x in image_shifts[o, z]), float(distances[o, z]))
                             for z in zrs if distances[o, z] < 2.50])
        unique = { (z, shift) for group in contacts for z, shift, _ in group }
        if len(contacts[0]) == 0 and len(contacts[1]) == 0:
            mode = "unbound_or_unresolved"
        elif len(contacts[0]) == 0 or len(contacts[1]) == 0:
            mode = "κ1-formate"
        elif len(unique) == 1:
            mode = "κ2-formate"
        elif len(unique) == 2 and len(contacts[0]) == len(contacts[1]) == 1:
            mode = "μ2-formate"
        else:
            mode = "complex_Zr_contact_pattern"
        formates.append({
            "carbon_label": labels[c], "oxygen_labels": [labels[o1], labels[o2]],
            "hydrogen_label": labels[c_hydrogen[0][1]], "coordination_class_diagnostic": mode,
            "oxygen_to_zr_contacts_A_lt_2p50": [
                [{"zr_label": labels[z], "image_shift_xyz": list(shift), "distance_A": round(d, 5)} for z, shift, d in group]
                for group in contacts
            ],
        })

    observed_formates = Counter(x["coordination_class_diagnostic"] for x in formates)
    expected = expected_composition(model)
    composition_match = all(comp.get(e, 0) == expected[e] for e in ["C", "H", "O", "Zr"])
    listed = table_counts(model)
    expected_formates = Counter({
        "μ2-formate": 4 * listed["μ2-formate"],
        "κ1-formate": 4 * listed["κ1-formate"],
        "κ2-formate": 4 * listed["κ2-formate"],
    })
    observed_formate_match = all(observed_formates[k] == expected_formates[k] for k in expected_formates)
    expected_pore_water = PORE_WATER[model] * (2 if model in {"IX", "X", "XI", "XII", "XIII", "XIV", "XVI"} else 1)
    pore_water_match = pore_water == expected_pore_water
    cations_present = bool(block.find_values("_atom_site_charge"))
    charge_vals = []
    if cations_present:
        for v in block.find_values("_atom_site_charge"):
            try:
                charge_vals.append(float(re.sub(r"\(\d+\)$", "", v)))
            except ValueError:
                pass
    charged_sum = sum(charge_vals) if charge_vals else None
    plausible_zr_shell = len(zrs) == 24 and bool(zro_counts) and min(zro_counts) >= 7 and max(zro_counts) <= 9
    valid_source_format = patch_verified or cif_path == source_path
    chemistry_pass = (composition_match and observed_formate_match and pore_water_match
                      and plausible_zr_shell
                      and all(abs(float(s.occ) - 1.0) < 1e-6 and int(s.disorder_group) == 0 for s in sites)
                      and valid_source_format)
    reasons = []
    if not composition_match:
        reasons.append("TABLE_S1_DERIVED_ATOM_COUNTS_MISMATCH")
    if not observed_formate_match:
        reasons.append("PERIODIC_FORMATE_CONNECTIVITY_COUNTS_MISMATCH")
    if not pore_water_match:
        reasons.append("TABLE_S1_PORE_WATER_COUNT_MISMATCH")
    if not plausible_zr_shell:
        reasons.append("Zr_O_COORDINATION_SHELL_OUTSIDE_7_TO_9_AT_2P50A")
    if any(abs(float(s.occ) - 1.0) >= 1e-6 or int(s.disorder_group) != 0 for s in sites):
        reasons.append("PARTIAL_OCCUPANCY_OR_DISORDER")
    if not patch_verified and cif_path != source_path:
        reasons.append("DERIVED_CIF_PATCH_NOT_VERIFIED")
    return {
        "model": model,
        "status": "ELIGIBLE_MODEL_POROSITY" if chemistry_pass else "BLOCKED_REASON",
        "blocking_reasons": reasons,
        "source": {"path": str(source_path.resolve()), "sha256": sha256_file(source_path), "bytes": source_path.stat().st_size,
                   "derived_path": str(cif_path.resolve()), "derived_sha256": sha256_file(cif_path), "derived_bytes": cif_path.stat().st_size,
                   "format_repair_verified_add_occupancy_only": bool(patch_verified)},
        "cell": {"data_block_name": block.name,
                 "a_A": small.cell.a, "b_A": small.cell.b, "c_A": small.cell.c,
                 "alpha_deg": small.cell.alpha, "beta_deg": small.cell.beta, "gamma_deg": small.cell.gamma,
                 "volume_A3": small.cell.volume,
                 "cubic_equivalent_a_A_from_4x_primitive_volume": (4 * small.cell.volume) ** (1 / 3),
                 "Table_S1_a_eq_b_eq_c_A": PDF_LATTICE_A[model],
                 "cubic_equivalent_minus_Table_S1_A": (4 * small.cell.volume) ** (1 / 3) - PDF_LATTICE_A[model]},
        "composition": {"actual_atom_counts": comp, "expected_from_Table_S1": expected,
                        "actual_site_rows": len(sites), "expected_atom_count_from_Table_S1": sum(expected.values()),
                        "actual_atom_count": len(sites), "counts_match": composition_match},
        "node_chemistry": {
            "Zr_atom_count": len(zrs), "Zr_O_neighbors_lt_2p50A_per_Zr": {str(k): int(v) for k, v in Counter(zro_counts).items()},
            "Zr_O_distance_range_lt_2p50A": [min(zro_values), max(zro_values)] if zro_values else None,
            "expected_formates_per_Zr6_node_from_Table_S1": dict(listed),
            "expected_periodic_cell_formate_counts_from_Table_S1": dict(expected_formates),
            "observed_formate_coordination_counts": dict(observed_formates),
            "formate_count_match": observed_formate_match,
            "explicit_O_H_Zr_coordination_patterns": {f"H{h}_Zr{z}": n for (h, z), n in sorted(o_h_zr_patterns.items())},
            "terminal_aqua_O_count": int(terminal_aqua), "terminal_hydroxo_O_count": int(terminal_hydroxo),
            "unbound_H2O_guest_count_diagnostic": int(pore_water),
            "table_H2O_in_pore_count_as_printed": PORE_WATER[model],
            "expected_H2O_in_pore_from_Table_S1_per_CIF_cell_under_two_cage_inference": expected_pore_water,
            "pore_water_multiplicity_interpretation": "Two explicit tetrahedral pore cages per primitive CIF cell inferred for models IX-XIV and XVI; Table S1 does not state this multiplicity explicitly." if model in {"IX", "X", "XI", "XII", "XIII", "XIV", "XVI"} else "No Table S1 pore-water guest listed.",
            "pore_water_match": pore_water_match,
            "formate_site_diagnostics": formates,
            "partial_charge_column_present": cations_present,
            "sum_of_atom_site_charge_values_if_present": charged_sum,
            "charge_interpretation": "CIF atom-site charges, if present, are partial/model charges and are not formal oxidation states or a proof of neutral framework stoichiometry.",
            "formal_oxidation_states_or_framework_formal_charge_from_CIF": "NOT_ESTABLISHED",
            "periodic_connectivity_scope": "Distance-graph diagnostic with triclinic minimum images; 7-9 O contacts per Zr at 2.50 A are retained as model-dependent diagnostics, not a formal coordination-number assignment or independent human approval.",
        },
    }


def verify_occupancy_only_patch(source: Path, derived: Path) -> dict[str, object]:
    """Independently verify source rows gain only an occupancy header/value."""
    raw_lines = source.read_text(encoding="utf-8", errors="replace").splitlines()
    new_lines = derived.read_text(encoding="utf-8", errors="replace").splitlines()
    def atom_rows(lines: list[str]) -> tuple[list[list[str]], list[str]]:
        inside = False
        rows: list[list[str]] = []
        headers: list[str] = []
        for line in lines:
            s = line.strip()
            if s.lower() == "loop_":
                inside = False
            if s.lower() == "_atom_site_label":
                inside = True
                headers = [s]
                continue
            if inside and s.lower().startswith("_atom_site_"):
                headers.append(s)
                continue
            if inside and s.startswith("_"):
                inside = False
                continue
            if inside and s and not s.startswith("#") and not s.startswith("data_"):
                toks = s.split()
                if toks and toks[0] not in {"loop_"}:
                    rows.append(toks)
        return rows, headers
    old, old_headers = atom_rows(raw_lines)
    new, new_headers = atom_rows(new_lines)
    source_missing_only_occupancy_header = "_atom_site_occupancy" not in old_headers and "_atom_site_occupancy" in new_headers and [h for h in new_headers if h != "_atom_site_occupancy"] == old_headers
    rows_identical = len(old) == len(new) and all(a == b for a, b in zip(old, new))
    occupancies_all_one = all(len(row) == 6 and row[-1] in {"1.0000", "1"} for row in new)
    valid = source_missing_only_occupancy_header and rows_identical and occupancies_all_one
    return {"source_atom_rows": len(old), "derived_atom_rows": len(new),
            "source_atom_site_headers": old_headers, "derived_atom_site_headers": new_headers,
            "only_occupancy_column_name_added": source_missing_only_occupancy_header,
            "all_atom_data_rows_byte_tokens_unchanged": rows_identical,
            "coordinates_atom_categories_hydrogen_and_occupancy_values_unchanged": rows_identical,
            "derived_occupancies_all_one": occupancies_all_one, "only_occupancy_column_added": valid}
