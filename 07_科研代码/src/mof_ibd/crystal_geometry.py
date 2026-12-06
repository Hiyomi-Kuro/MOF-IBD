"""Small, auditable crystallographic helpers used by Phase 4.

These helpers do not repair partial occupancy or crystallographic disorder.
They deliberately reject such inputs for pore metrics until a chemically
validated ordered model is supplied.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from math import sqrt
from typing import Iterable, Sequence

import numpy as np


def wrap_fractional(frac: Sequence[float]) -> np.ndarray:
    """Wrap fractional coordinates into [0, 1), without changing periodicity."""
    value = np.asarray(frac, dtype=float)
    if value.shape != (3,) or not np.all(np.isfinite(value)):
        raise ValueError("fractional coordinate must be three finite numbers")
    return value - np.floor(value)


def minimum_image_distance(frac_a: Sequence[float], frac_b: Sequence[float], cell) -> float:
    """Return the shortest periodic distance in Å for an arbitrary Gemmi cell."""
    a = np.asarray(frac_a, dtype=float)
    b = np.asarray(frac_b, dtype=float)
    if a.shape != (3,) or b.shape != (3,):
        raise ValueError("fractional coordinates must each have three components")
    delta = b - a
    nearest = np.rint(delta)
    best = float("inf")
    for offset in product((-1, 0, 1), repeat=3):
        image = delta - (nearest + np.asarray(offset, dtype=float))
        import gemmi

        cart = cell.orthogonalize(gemmi.Fractional(float(image[0]), float(image[1]), float(image[2])))
        distance = sqrt(cart.x * cart.x + cart.y * cart.y + cart.z * cart.z)
        best = min(best, distance)
    return best


def pairwise_clashes(
    xyz_a: Sequence[Sequence[float]],
    xyz_b: Sequence[Sequence[float]],
    radii_a: Sequence[float],
    radii_b: Sequence[float],
    *,
    tolerance: float = 0.0,
) -> list[tuple[int, int, float, float]]:
    """List sphere overlaps: (index_a, index_b, distance, allowed_distance).

    Coordinates are Cartesian Å and radii are explicitly supplied Å. This is
    a geometry utility, not a force field or adsorption-energy calculation.
    """
    a = np.asarray(xyz_a, dtype=float)
    b = np.asarray(xyz_b, dtype=float)
    ra = np.asarray(radii_a, dtype=float)
    rb = np.asarray(radii_b, dtype=float)
    if a.ndim != 2 or a.shape[1:] != (3,) or b.ndim != 2 or b.shape[1:] != (3,):
        raise ValueError("coordinate arrays must have shape (n, 3)")
    if len(a) != len(ra) or len(b) != len(rb):
        raise ValueError("each coordinate requires one radius")
    if not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):
        raise ValueError("coordinates must be finite")
    if np.any(ra <= 0) or np.any(rb <= 0) or tolerance < 0:
        raise ValueError("radii must be positive and tolerance nonnegative")
    delta = a[:, None, :] - b[None, :, :]
    distances = np.linalg.norm(delta, axis=2)
    allowed = ra[:, None] + rb[None, :] - tolerance
    ii, jj = np.where(distances < allowed)
    return [(int(i), int(j), float(distances[i, j]), float(allowed[i, j])) for i, j in zip(ii, jj)]


def periodic_pairwise_clashes(
    host_fractional: Sequence[Sequence[float]],
    host_radii: Sequence[float],
    guest_cartesian: Sequence[Sequence[float]],
    guest_radii: Sequence[float],
    cell,
    *,
    tolerance: float = 0.0,
) -> list[tuple[int, int, float, float]]:
    """Return host/guest sphere overlaps including 26 periodic images.

    Host coordinates are fractional; guest coordinates are Cartesian Å in the
    same unit cell. Radii are user supplied Å. This is a hard-sphere geometry
    screen, not an adsorption model. All host sites are assumed fully occupied;
    callers must apply ``pore_input_gate`` before using a real crystal.
    """
    import gemmi

    host = np.asarray(host_fractional, dtype=float)
    hr = np.asarray(host_radii, dtype=float)
    guest = np.asarray(guest_cartesian, dtype=float)
    gr = np.asarray(guest_radii, dtype=float)
    if host.ndim != 2 or host.shape[1:] != (3,) or guest.ndim != 2 or guest.shape[1:] != (3,):
        raise ValueError("host and guest coordinates must have shape (n, 3)")
    if len(host) != len(hr) or len(guest) != len(gr):
        raise ValueError("each atom coordinate requires one radius")
    if not np.all(np.isfinite(host)) or not np.all(np.isfinite(guest)):
        raise ValueError("coordinates must be finite")
    if np.any(hr <= 0) or np.any(gr <= 0) or tolerance < 0:
        raise ValueError("radii must be positive and tolerance nonnegative")
    image_coords = []
    image_parent = []
    for i, frac in enumerate(host):
        for offset in product((-1, 0, 1), repeat=3):
            f = frac + np.asarray(offset, dtype=float)
            p = cell.orthogonalize(gemmi.Fractional(float(f[0]), float(f[1]), float(f[2])))
            image_coords.append((p.x, p.y, p.z))
            image_parent.append(i)
    xyz = np.asarray(image_coords, dtype=float)
    distances = np.linalg.norm(xyz[:, None, :] - guest[None, :, :], axis=2)
    allowed = hr[np.asarray(image_parent), None] + gr[None, :] - tolerance
    ii, jj = np.where(distances < allowed)
    # A pair may clash through multiple periodic images. Keep only its closest.
    closest: dict[tuple[int, int], tuple[float, float]] = {}
    for image_i, guest_i in zip(ii, jj):
        parent = image_parent[int(image_i)]
        key = (parent, int(guest_i))
        pair = (float(distances[image_i, guest_i]), float(allowed[image_i, guest_i]))
        if key not in closest or pair[0] < closest[key][0]:
            closest[key] = pair
    return [(i, j, d, limit) for (i, j), (d, limit) in sorted(closest.items())]


def zeo_res_record(line: str) -> dict[str, float | str]:
    """Parse Zeo++ .res order: Di, Df, Dif (diameters in Å).

    Di is the largest included sphere (LCD); Df is the largest free sphere
    and the geometric path bottleneck used here as PLD; Dif is the largest
    included sphere along the free-sphere path. Keep all three raw metrics.
    """
    parts = line.split()
    if len(parts) != 4:
        raise ValueError("expected a Zeo++ .res row: filename Di Df Dif")
    try:
        di, df, dif = (float(x) for x in parts[1:])
    except ValueError as exc:
        raise ValueError("Zeo++ pore diameters must be numeric Å values") from exc
    if min(di, df, dif) < 0 or not np.all(np.isfinite([di, df, dif])):
        raise ValueError("Zeo++ pore diameters must be finite and nonnegative")
    return {
        "structure": parts[0],
        "lcd_A": di,
        "largest_free_sphere_A": df,
        "pld_A": df,
        "Di_largest_included_sphere_A": di,
        "Df_largest_free_sphere_A": df,
        "Dif_included_sphere_on_free_path_A": dif,
    }


@dataclass(frozen=True)
class PoreInputGate:
    eligible: bool
    reasons: tuple[str, ...]


def pore_input_gate(occupancies: Iterable[float], disorder_groups: Iterable[str | int]) -> PoreInputGate:
    """Reject partially occupied or explicitly disordered CIF models."""
    occ = [float(x) for x in occupancies]
    groups = [str(x).strip() for x in disorder_groups]
    reasons: list[str] = []
    if not occ:
        reasons.append("no atom sites")
    if any(x <= 0 or x > 1 for x in occ):
        reasons.append("invalid site occupancy")
    if any(abs(x - 1.0) > 1e-6 for x in occ):
        reasons.append("partial occupancy requires an explicit disorder model")
    if any(x not in ("", ".", "?", "0") for x in groups):
        reasons.append("explicit disorder groups require a chemically resolved model")
    return PoreInputGate(not reasons, tuple(reasons))


def pore_model_gate(
    model_record: dict[str, object], occupancies: Iterable[float], disorder_groups: Iterable[str | int]
) -> PoreInputGate:
    """Gate a model's site geometry together with phase, guest, and source identity.

    A removed guest is acceptable only when the source-supported treatment is
    recorded. This metadata gate does not validate chemistry or resolve disorder.
    """
    reasons = list(pore_input_gate(occupancies, disorder_groups).reasons)
    for field in ("model_id", "phase_id", "source_phase_id", "source_url", "source_cif_sha256"):
        if not str(model_record.get(field, "")).strip():
            reasons.append(f"{field} is required to identify the source model")
    phase_id = str(model_record.get("phase_id", "")).strip()
    source_phase_id = str(model_record.get("source_phase_id", "")).strip()
    if phase_id and source_phase_id and phase_id != source_phase_id:
        reasons.append("phase_id does not match the source-deposited phase")
    file_hash = str(model_record.get("source_cif_sha256", "")).strip().lower()
    if file_hash and (len(file_hash) != 64 or any(ch not in "0123456789abcdef" for ch in file_hash)):
        reasons.append("source_cif_sha256 must be a 64-character SHA-256 hex digest")
    guest_state = str(model_record.get("guest_state", "")).strip().lower()
    if guest_state not in {"retained", "none_reported", "removed_with_evidence"}:
        reasons.append("guest_state must distinguish retained, source-reported absent, or evidence-supported removal")
    if guest_state == "retained" and not str(model_record.get("guest_identity", "")).strip():
        reasons.append("retained guests require a guest_identity")
    if guest_state == "none_reported" and not str(model_record.get("guest_state_evidence", "")).strip():
        reasons.append("source evidence is required to record no guests")
    if guest_state == "removed_with_evidence" and not str(model_record.get("guest_treatment_evidence", "")).strip():
        reasons.append("guest removal requires source-supported guest_treatment_evidence")
    return PoreInputGate(not reasons, tuple(dict.fromkeys(reasons)))


def pore_result_gate(
    result_record: dict[str, object], *, aggregated_model_ids: Iterable[str] = ()
) -> PoreInputGate:
    """Reject a scientific PASS lacking reproducible inputs or mixing models."""
    reasons: list[str] = []
    for field in (
        "material", "model_id", "phase_id", "source_url", "source_cif_sha256",
        "program_commit", "atom_radii_definition", "occupancy_gate_status", "guest_state",
    ):
        if not str(result_record.get(field, "")).strip():
            reasons.append(f"{field} is required before scientific pore-result PASS")
    file_hash = str(result_record.get("source_cif_sha256", "")).strip().lower()
    if file_hash and (len(file_hash) != 64 or any(ch not in "0123456789abcdef" for ch in file_hash)):
        reasons.append("source_cif_sha256 must be a 64-character SHA-256 hex digest")
    try:
        probe = float(result_record.get("probe_radius_A", ""))
        if not np.isfinite(probe) or probe <= 0:
            raise ValueError
    except (TypeError, ValueError):
        reasons.append("probe_radius_A must be a positive finite value")
    if str(result_record.get("occupancy_gate_status", "")).upper() != "PASS":
        reasons.append("occupancy/disorder gate must PASS")
    status = str(result_record.get("status", "")).upper()
    if status != "PASS":
        reasons.append("result status is not PASS")
    model_id = str(result_record.get("model_id", "")).strip()
    merged = {str(value).strip() for value in aggregated_model_ids if str(value).strip()}
    if len(merged) > 1:
        reasons.append("distinct structural model IDs cannot be merged into one reported result")
    if merged and model_id and merged != {model_id}:
        reasons.append("reported structural model ID does not match the model group")
    phase_id = str(result_record.get("phase_id", "")).strip()
    source_phase_id = str(result_record.get("source_phase_id", phase_id)).strip()
    if phase_id and source_phase_id and phase_id != source_phase_id:
        reasons.append("reported phase ID does not match the source phase")
    return PoreInputGate(not reasons, tuple(dict.fromkeys(reasons)))

