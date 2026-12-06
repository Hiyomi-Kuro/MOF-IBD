from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import gemmi


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def rows(block: gemmi.cif.Block, tag: str) -> tuple[list[str], list[list[str]]]:
    column = block.find_loop(tag)
    if column is None:
        raise ValueError(f"Missing CIF loop containing {tag}")
    loop = column.get_loop()
    width = len(loop.tags)
    flat = list(loop.values)
    if width == 0 or len(flat) % width:
        raise ValueError(f"Malformed loop for {tag}")
    return list(loop.tags), [flat[i:i + width] for i in range(0, len(flat), width)]


def number(value: str) -> float:
    return float(re.sub(r"\([^)]*\)$", "", value))


def find_six_member_pyranose_cycles(graph: dict[str, set[str]], elements: dict[str, str]) -> list[list[str]]:
    cycles: dict[frozenset[str], list[str]] = {}
    for start in sorted(graph):
        def visit(path: list[str]) -> None:
            current = path[-1]
            if len(path) == 6:
                if start in graph[current] and sum(elements[n] == "O" for n in path) == 1 and sum(elements[n] == "C" for n in path) == 5:
                    key = frozenset(path)
                    cycles.setdefault(key, path.copy())
                return
            for nxt in sorted(graph[current]):
                if nxt == start or nxt in path or nxt < start:
                    continue
                visit(path + [nxt])
        visit([start])
    return list(cycles.values())


def audit(source: Path, requested_block: str | None = None) -> dict:
    doc = gemmi.cif.read_file(str(source))
    coordinate_blocks = [b for b in doc if b.find_loop("_atom_site_label") is not None]
    if requested_block:
        block = doc.find_block(requested_block)
        if block is None or block not in coordinate_blocks:
            raise ValueError(f"Requested atom-coordinate data block was not found: {requested_block}")
    elif len(coordinate_blocks) == 1:
        block = coordinate_blocks[0]
    else:
        raise ValueError(f"Expected one atom-coordinate data block or --data-block; found {[b.name for b in coordinate_blocks]}")

    atom_tags, atom_rows = rows(block, "_atom_site_label")
    atom_col = {tag: i for i, tag in enumerate(atom_tags)}
    elements: dict[str, str] = {}
    occupancies: dict[str, float] = {}
    for row in atom_rows:
        label = row[atom_col["_atom_site_label"]]
        elements[label] = row[atom_col["_atom_site_type_symbol"]].capitalize()
        occ_tag = atom_col.get("_atom_site_occupancy")
        occupancies[label] = number(row[occ_tag]) if occ_tag is not None else 1.0

    bond_tags, bond_rows = rows(block, "_geom_bond_atom_site_label_1")
    bond_col = {tag: i for i, tag in enumerate(bond_tags)}
    graph = {label: set() for label, element in elements.items() if element in {"C", "O"} and occupancies[label] >= 0.99}
    accepted_bonds = 0
    for row in bond_rows:
        a = row[bond_col["_geom_bond_atom_site_label_1"]]
        b = row[bond_col["_geom_bond_atom_site_label_2"]]
        sym_tag = bond_col.get("_geom_bond_site_symmetry_2")
        sym = row[sym_tag] if sym_tag is not None else "."
        if sym not in {".", "?", "1_555"} or a not in graph or b not in graph:
            continue
        if elements[a] not in {"C", "O"} or elements[b] not in {"C", "O"}:
            continue
        dist = number(row[bond_col["_geom_bond_distance"]])
        if not 1.15 <= dist <= 1.85:
            continue
        graph[a].add(b)
        graph[b].add(a)
        accepted_bonds += 1

    cycles = find_six_member_pyranose_cycles(graph, elements)
    return {
        "source_path": str(source.resolve()),
        "source_sha256": sha256(source),
        "data_block": block.name,
        "method": "CIF _geom_bond intramolecular identity-symmetry rows; full-occupancy C/O covalent graph; enumerate six-atom simple cycles containing five C and one O",
        "gemmi_version": gemmi.__version__,
        "atom_site_rows": len(atom_rows),
        "bond_table_rows": len(bond_rows),
        "accepted_full_occupancy_intramolecular_CO_bonds": accepted_bonds,
        "recognized_glucopyranose_like_six_member_cycles_in_asymmetric_unit": len(cycles),
        "cycle_atom_labels": [sorted(cycle) for cycle in cycles],
        "limitations": [
            "The result counts only six-member C5O cycles in the reported intramolecular bond table and does not by itself identify a unique complete cyclodextrin molecule.",
            "Disordered/partial-occupancy sites are excluded; symmetry-expanded full-cell ring count is not inferred by multiplying without site-symmetry analysis.",
            "Human chemical review is still required to connect the individual glucose residues into the complete macrocycle and resolve the CCDC refcode/name conflict.",
        ],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Count CIF-listed full-occupancy C5O six-member rings in a CCDC gamma-CD structure.")
    ap.add_argument("--cif", type=Path, required=True)
    ap.add_argument("--data-block", help="Select an atom-coordinate data block when the CIF contains more than one.")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    result = audit(args.cif, args.data_block)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
