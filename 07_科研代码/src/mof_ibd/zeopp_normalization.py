"""Composition-based normalization for Zeo++ unit-cell outputs."""
from __future__ import annotations

from collections.abc import Mapping

AVOGADRO = 6.02214076e23
ANGSTROM3_TO_CM3 = 1e-24
ANGSTROM2_TO_M2 = 1e-20
ANGSTROM3_G_MOL_TO_G_CM3 = 1.66053906660
ELEMENT_MASSES_G_MOL = {
    "H": 1.008,
    "C": 12.011,
    "N": 14.007,
    "O": 15.999,
    "F": 18.998403163,
    "Na": 22.98976928,
    "Mg": 24.305,
    "Al": 26.9815385,
    "Si": 28.085,
    "P": 30.973761998,
    "S": 32.06,
    "Cl": 35.45,
    "K": 39.0983,
    "Ca": 40.078,
    "Cr": 51.9961,
    "Mn": 54.938044,
    "Fe": 55.845,
    "Co": 58.933194,
    "Ni": 58.6934,
    "Cu": 63.546,
    "Zn": 65.38,
    "Zr": 91.224,
    "Mo": 95.95,
    "Ag": 107.8682,
    "Cd": 112.414,
    "W": 183.84,
    "Hg": 200.592,
    "Pb": 207.2,
}


def cell_molar_mass_g_mol(atom_counts: Mapping[str, float]) -> float:
    """Return formula mass for the occupancy-weighted conventional unit cell."""
    if not atom_counts:
        raise ValueError("unit-cell atom counts are empty")
    total = 0.0
    for element, count in atom_counts.items():
        if element not in ELEMENT_MASSES_G_MOL:
            raise ValueError(f"no atomic mass configured for element {element!r}")
        if count < 0:
            raise ValueError(f"negative occupancy-weighted count for {element!r}")
        total += ELEMENT_MASSES_G_MOL[element] * float(count)
    return total


def composition_density_g_cm3(cell_molar_mass: float, cell_volume_A3: float) -> float:
    if cell_molar_mass <= 0 or cell_volume_A3 <= 0:
        raise ValueError("cell molar mass and volume must be positive")
    return cell_molar_mass * ANGSTROM3_G_MOL_TO_G_CM3 / cell_volume_A3


def composition_normalized_metrics(
    kind: str,
    parsed: Mapping[str, object],
    *,
    cell_molar_mass: float,
    cell_volume_A3: float,
) -> dict[str, float | None]:
    """Recompute mass-specific metrics from per-cell geometry and audited chemistry.

    Raw Zeo++ fields remain in the caller's record. This result is separate so
    its provenance and normalization basis are explicit.
    """
    density = composition_density_g_cm3(cell_molar_mass, cell_volume_A3)
    values: dict[str, float | None] = {
        "density_g_cm3_from_expanded_cell_composition": density,
        "zeopp_reported_density_g_cm3": _optional_float(parsed.get("Density")),
    }
    if kind == "sa":
        for source, target in (
            ("ASA_A^2", "ASA_m2_g_from_expanded_cell_composition"),
            ("NASA_A^2", "NASA_m2_g_from_expanded_cell_composition"),
        ):
            area_A2 = _optional_float(parsed.get(source))
            values[target] = None if area_A2 is None else area_A2 * ANGSTROM2_TO_M2 * AVOGADRO / cell_molar_mass
    elif kind == "vol":
        accessible_A3 = _optional_float(parsed.get("AV_A^3"))
        nonaccessible_A3 = _optional_float(parsed.get("NAV_A^3"))
        values["AV_cm3_g_from_expanded_cell_composition"] = (
            None if accessible_A3 is None else accessible_A3 * ANGSTROM3_TO_CM3 * AVOGADRO / cell_molar_mass
        )
        values["NAV_cm3_g_from_expanded_cell_composition"] = (
            None if nonaccessible_A3 is None else nonaccessible_A3 * ANGSTROM3_TO_CM3 * AVOGADRO / cell_molar_mass
        )
        values["AV_volume_fraction_from_cell_volume"] = (
            None if accessible_A3 is None else accessible_A3 / cell_volume_A3
        )
    else:
        raise ValueError(f"unsupported Zeo++ parser result kind: {kind!r}")
    return values


def _optional_float(value: object) -> float | None:
    if value is None:
        return None
    return float(value)
