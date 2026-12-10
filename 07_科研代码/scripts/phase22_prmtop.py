#!/usr/bin/env python
"""Read-only Amber prmtop parser used by the Phase 22 improper audit.

The Amber topology format stores bond/angle/dihedral atom numbers as
coordinate-array indexes: ``atom = abs(value) // 3 + 1``.  The sign flags on a
dihedral are **not** interchangeable (Amber file-format specification,
https://ambermd.org/FileFormats.php):

* ``L < 0``  -> the torsion is an **improper**; the central atom is the third
  atom (``K``).
* ``K < 0``  -> the 1-4 non-bonded interaction of this torsion is **not**
  calculated (``ignore_end``); this is normal for impropers, ring torsions and
  multi-term dihedrals.
* ``J < 0``  -> reserved / not used by this project's topologies.

Phase 16 stored the central atom first, which is *not* the order Amber
evaluates.  This parser returns the order actually stored in the prmtop and the
parameter index used for it, so the two can be cross-checked.

Nothing here writes to the topology.  A malformed section raises instead of
being guessed.
"""
from __future__ import annotations

from pathlib import Path

DIHEDRAL_SECTIONS = ("DIHEDRALS_INC_HYDROGEN", "DIHEDRALS_WITHOUT_HYDROGEN")
PARAMETER_SECTIONS = {
    "K": "DIHEDRAL_FORCE_CONSTANT",
    "phase_deg": "DIHEDRAL_PHASE",
    "pn": "DIHEDRAL_PERIODICITY",
    "scee": "SCEE_SCALE_FACTOR",
    "scnb": "SCNB_SCALE_FACTOR",
}


def read_sections(path: Path) -> dict:
    """Return ``{FLAG_NAME: [tokens...]}`` for every ``%FLAG`` block."""
    sections: dict[str, list[str]] = {}
    current = None
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("%FLAG"):
            current = line.strip().split(None, 1)[1].strip()
            sections[current] = []
            continue
        if current is None:
            continue
        stripped = line.strip()
        if not stripped or stripped.startswith("%FORMAT"):
            continue
        if stripped.startswith("%VERSION"):
            continue
        sections[current].extend(stripped.split())
    return sections


def _ints(tokens, where: str) -> list:
    try:
        return [int(t) for t in tokens]
    except ValueError as exc:  # pragma: no cover - defensive
        raise ValueError(f"{where}: expected integers, got {tokens[:5]!r}") from exc


def _floats(tokens, where: str) -> list:
    try:
        return [float(t) for t in tokens]
    except ValueError as exc:  # pragma: no cover - defensive
        raise ValueError(f"{where}: expected floats, got {tokens[:5]!r}") from exc


def atom_number(raw: int) -> int:
    """Convert a prmtop coordinate-array index to a 1-based atom number."""
    value = abs(int(raw))
    if value % 3 != 0:
        raise ValueError(f"prmtop atom index {raw} is not a multiple of 3")
    return value // 3 + 1


class Prmtop:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.sections = read_sections(self.path)
        self.atom_names = self.sections.get("ATOM_NAME", [])
        self.atom_types = self.sections.get("AMBER_ATOM_TYPE", [])
        self.atomic_numbers = _ints(self.sections.get("ATOMIC_NUMBER", []), "ATOMIC_NUMBER")
        if not self.atom_names:
            raise ValueError(f"{self.path}: no ATOM_NAME section")
        if len(self.atom_types) != len(self.atom_names):
            raise ValueError(f"{self.path}: ATOM_NAME / AMBER_ATOM_TYPE length mismatch")
        self.n_atoms = len(self.atom_names)
        # Dihedral parameter arrays all share one index space.
        self.param_arrays = {}
        n_param = len(self.sections.get("DIHEDRAL_FORCE_CONSTANT", []))
        for key, flag in PARAMETER_SECTIONS.items():
            values = _floats(self.sections.get(flag, []), flag)
            if len(values) != n_param:
                raise ValueError(f"{self.path}: {flag} has {len(values)} values, "
                                 f"expected {n_param}")
            if key == "phase_deg":
                values = [v * 180.0 / 3.141592653589793 for v in values]
            self.param_arrays[key] = values
        self._param_dicts = [
            {key: self.param_arrays[key][i] for key in PARAMETER_SECTIONS}
            for i in range(n_param)
        ]

    def atom(self, one_based: int) -> dict:
        if not 1 <= one_based <= self.n_atoms:
            raise IndexError(f"atom {one_based} outside 1..{self.n_atoms}")
        return {"index": one_based,
                "name": self.atom_names[one_based - 1],
                "type": self.atom_types[one_based - 1],
                "atomic_number": (self.atomic_numbers[one_based - 1]
                                  if self.atomic_numbers else None)}

    def dihedrals(self) -> list:
        """All dihedral entries, with the Amber sign semantics resolved."""
        out = []
        for flag in DIHEDRAL_SECTIONS:
            tokens = _ints(self.sections.get(flag, []), flag)
            if len(tokens) % 5:
                raise ValueError(f"{self.path}: {flag} has {len(tokens)} integers, "
                                 "not a multiple of 5")
            for start in range(0, len(tokens), 5):
                i, j, k, l, m = tokens[start:start + 5]
                atoms = [atom_number(i), atom_number(j), atom_number(k), atom_number(l)]
                if not all(1 <= a <= self.n_atoms for a in atoms):
                    raise ValueError(f"{self.path}: dihedral atom out of range: {atoms}")
                if not 1 <= m <= len(self._param_dicts):
                    raise ValueError(f"{self.path}: dihedral parameter index {m} out of range")
                out.append({
                    "section": flag,
                    "atoms": atoms,
                    "improper": l < 0,
                    "ignore_end": k < 0,
                    "parameter_index": m,
                    "parameter": dict(self._param_dicts[m - 1]),
                })
        return out

    def impropers(self) -> list:
        return [d for d in self.dihedrals() if d["improper"]]

    def bond_pairs(self) -> set:
        """Undirected bonded atom pairs, from BONDS_*_HYDROGEN sections."""
        pairs = set()
        for flag in ("BONDS_INC_HYDROGEN", "BONDS_WITHOUT_HYDROGEN"):
            tokens = _ints(self.sections.get(flag, []), flag)
            if len(tokens) % 3:
                raise ValueError(f"{self.path}: {flag} has {len(tokens)} integers, "
                                 "not a multiple of 3")
            for start in range(0, len(tokens), 3):
                a = atom_number(tokens[start])
                b = atom_number(tokens[start + 1])
                pairs.add(tuple(sorted((a, b))))
        return pairs


def load(path: Path) -> Prmtop:
    return Prmtop(path)
