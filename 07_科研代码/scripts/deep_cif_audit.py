#!/usr/bin/env python3
"""Deep, reproducible diagnostic audit of a CIF using Gemmi.

This audits crystallographic records and symmetry expansion. It intentionally
does not resolve disorder, repair chemistry, or report pore metrics.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import re
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "07_科研代码" / "src"
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path.insert(0, str(SRC))
if LOCAL.exists():
    sys.path.insert(0, str(LOCAL))

import gemmi
import numpy as np

from mof_ibd.crystal_geometry import pore_input_gate
from mof_ibd.structure_import import select_coordinate_block


def cif_number(value: str | None) -> float | None:
    if value is None or value.strip() in ("", ".", "?"):
        return None
    match = re.fullmatch(r"\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?)(?:\(\d+\))?\s*", value)
    return float(match.group(1)) if match else None


def _column(block, tag: str) -> list[str]:
    values = block.find_values(tag)
    return list(values) if values else []


def _first(block, tags: list[str]) -> str | None:
    for tag in tags:
        value = block.find_value(tag)
        if value is not None:
            return value.strip("'\"")
    return None


def audit_cif(path: Path, data_block_name: str | None = None) -> dict:
    raw = path.read_bytes()
    doc = gemmi.cif.read_string(raw.decode("utf-8", "replace"))
    block = select_coordinate_block(doc, data_block_name)
    structure = gemmi.make_small_structure_from_block(block)
    sites = list(structure.sites)
    expanded = list(structure.get_all_unit_cell_sites())
    if not sites or not expanded:
        raise ValueError("CIF has no parsed atom sites or no symmetry-expanded sites")

    labels = [s.label for s in sites]
    by_label = {s.label: s for s in sites}
    expanded_counts = collections.Counter(s.element.name for s in expanded)
    weighted_counts = collections.defaultdict(float)
    disorder_counts = collections.Counter()
    for s in expanded:
        weighted_counts[s.element.name] += float(s.occ)
        disorder_counts[str(s.disorder_group)] += 1

    all_occ = [float(s.occ) for s in sites]
    expanded_occ = [float(s.occ) for s in expanded]
    group_labels = sorted({str(s.disorder_group) for s in sites if int(s.disorder_group) != 0})
    gate = pore_input_gate(all_occ, [str(s.disorder_group) for s in sites])
    fractional_outliers = []
    for s in sites:
        f = s.fract
        xyz = [float(f.x), float(f.y), float(f.z)]
        if any(x < -1e-6 or x >= 1.0 + 1e-6 for x in xyz):
            fractional_outliers.append({"label": s.label, "fractional_xyz_as_reported": xyz})

    # Published _geom_bond records provide observed bond lengths. Keep the
    # source rows and occupancy visible; no inferred bond cutoff is substituted.
    b1 = _column(block, "_geom_bond_atom_site_label_1")
    b2 = _column(block, "_geom_bond_atom_site_label_2")
    bd = _column(block, "_geom_bond_distance")
    zro = []
    for a, b, d in zip(b1, b2, bd):
        sa, sb = by_label.get(a), by_label.get(b)
        if sa is None or sb is None:
            continue
        if {sa.element.name, sb.element.name} == {"Zr", "O"}:
            zro.append({
                "label_1": a,
                "label_2": b,
                "distance_A_as_reported": d,
                "occupancy_1": float(sa.occ),
                "occupancy_2": float(sb.occ),
                "disorder_group_1": int(sa.disorder_group),
                "disorder_group_2": int(sb.disorder_group),
            })

    # Geometric nearest-Zr/O distances are diagnostic only: partial occupancy
    # and alternatives mean they are not a validated coordination model.
    zr_sites = [s for s in expanded if s.element.name == "Zr"]
    o_sites = [s for s in expanded if s.element.name == "O"]
    basis = np.column_stack([
        [p.x, p.y, p.z] for p in (
            structure.cell.orthogonalize(gemmi.Fractional(1, 0, 0)),
            structure.cell.orthogonalize(gemmi.Fractional(0, 1, 0)),
            structure.cell.orthogonalize(gemmi.Fractional(0, 0, 1)),
        )
    ])
    offsets = np.asarray(list(product((-1, 0, 1), repeat=3)), dtype=float)
    oxy_frac = np.asarray([[s.fract.x, s.fract.y, s.fract.z] for s in o_sites], dtype=float)
    nearest_zro = []
    for zr in zr_sites:
        delta = oxy_frac - np.asarray([zr.fract.x, zr.fract.y, zr.fract.z], dtype=float)
        nearest = np.rint(delta)
        frac_images = delta[None, :, :] - nearest[None, :, :] - offsets[:, None, :]
        cart_images = frac_images @ basis.T
        nearest_zro.append(float(np.min(np.linalg.norm(cart_images, axis=2))))

    cell = structure.cell
    volume = float(cell.volume)
    formula = _first(block, ["_chemical_formula_sum", "_chemical_formula_moiety"])
    charge_tags_present = bool(_column(block, "_atom_site_charge"))
    bond_tag_present = bool(b1 and b2 and bd)
    return {
        "input": {
            "file": str(path.resolve()),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "bytes": len(raw),
            "data_block": block.name,
            "source_doi": _first(block, ["_journal_paper_doi"]),
        },
        "software": {"gemmi": gemmi.__version__, "python": sys.version.split()[0]},
        "reported_composition": formula,
        "unit_cell": {
            "a_A": cell.a, "b_A": cell.b, "c_A": cell.c,
            "alpha_deg": cell.alpha, "beta_deg": cell.beta, "gamma_deg": cell.gamma,
            "volume_A3_calculated_from_cell": volume,
            "reported_volume_A3": cif_number(_first(block, ["_cell_volume"])),
            "space_group_hm": _first(block, ["_space_group_name_H-M_alt", "_symmetry_space_group_name_H-M"]),
            "space_group_number": _first(block, ["_space_group_IT_number"]),
        },
        "asymmetric_unit": {
            "site_rows": len(sites),
            "element_row_counts": dict(collections.Counter(s.element.name for s in sites)),
            "partial_occupancy_rows": sum(abs(x - 1.0) > 1e-6 for x in all_occ),
            "occupancy_min": min(all_occ), "occupancy_max": max(all_occ),
            "disorder_group_labels": group_labels,
            "fractional_coordinate_rows_outside_unit_interval": fractional_outliers,
        },
        "symmetry_expansion": {
            "site_count_including_disorder_alternatives": len(expanded),
            "element_site_counts_including_alternatives": dict(expanded_counts),
            "expanded_disorder_group_site_counts": dict(disorder_counts),
            "occupancy_weighted_atoms_per_conventional_cell": {
                e: round(v, 6) for e, v in sorted(weighted_counts.items())
            },
            "warning": "Symmetry expansion replicates listed alternatives; occupancy weighting does not create a unique ordered framework model.",
        },
        "coordination_diagnostics": {
            "reported_geom_bond_table_present": bond_tag_present,
            "reported_Zr_O_bond_records": zro,
            "reported_Zr_O_distance_range_A": (
                [min(cif_number(x["distance_A_as_reported"]) for x in zro),
                 max(cif_number(x["distance_A_as_reported"]) for x in zro)] if zro else None
            ),
            "nearest_expanded_Zr_to_O_distance_range_A_diagnostic_only": [
                min(nearest_zro), max(nearest_zro)
            ] if nearest_zro else None,
            "formal_atom_charge_tags_present": charge_tags_present,
            "formal_charge_and_node_capping_validated": False,
            "framework_periodic_connectivity_validated": False,
        },
        "guest_solvent_assessment": {
            "explicit_guest_or_solvent_component_assignment_found": False,
            "status": "unresolved",
            "reason": "The CIF contains highly partial O/C sites and disorder, but this audit did not infer solvent identities from positions alone.",
        },
        "pore_calculation_readiness": {
            "eligible": gate.eligible,
            "reasons": list(gate.reasons),
            "final_decision": "REJECT_FOR_PLd_LCD_UNTIL_CHEMICALLY_RESOLVED_ORDERED_MODEL_IS_VALIDATED" if not gate.eligible else "ELIGIBLE_FOR_TOOL_BENCHMARK",
        },
        "scope": "Reproducible crystallographic diagnostic audit; not an ordered structure repair, bond-graph validation, charge validation, solvent assignment, or PLD/LCD calculation.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("cif", type=Path)
    parser.add_argument("--json", type=Path, required=True)
    parser.add_argument("--data-block", help="select a coordinate-bearing CIF data block when several are present")
    args = parser.parse_args()
    report = audit_cif(args.cif, args.data_block)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
