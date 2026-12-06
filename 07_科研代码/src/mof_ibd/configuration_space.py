"""Finite-resolution rigid-host/rigid-guest configuration-space path search.

The routine is a geometric graph search over translation and Euler-angle samples.
It checks interpolated edges, but finite spatial/angular resolution can still miss
routes or narrow collisions. It is not an adsorption, diffusion, or free-energy model.
"""
from __future__ import annotations

import math
from collections import deque
from typing import Sequence

import numpy as np


def _rotation_xyz(angles_deg: Sequence[float]) -> np.ndarray:
    ax, ay, az = (math.radians(float(value)) for value in angles_deg)
    cx, sx = math.cos(ax), math.sin(ax)
    cy, sy = math.cos(ay), math.sin(ay)
    cz, sz = math.cos(az), math.sin(az)
    rx = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]])
    ry = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]])
    rz = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]])
    return rz @ ry @ rx


def _wrap_fractional(value: Sequence[float]) -> np.ndarray:
    array = np.asarray(value, dtype=float)
    return array - np.floor(array)


def _grid_fraction(index: tuple[int, int, int], shape: tuple[int, int, int]) -> np.ndarray:
    return np.asarray([(i + 0.5) / n for i, n in zip(index, shape)], dtype=float)


def _nearest_index(fractional: Sequence[float], shape: tuple[int, int, int]) -> tuple[int, int, int]:
    point = _wrap_fractional(fractional)
    return tuple(int(math.floor(float(x) * n)) % n for x, n in zip(point, shape))  # type: ignore[return-value]


def _pose_clashes(
    translation_frac: Sequence[float], orientation_index: int,
    *, guest_xyz: np.ndarray, guest_radii: np.ndarray, host_index,
    host_image_xyz: np.ndarray, host_image_radii: np.ndarray,
    host_max_radius: float, cell, orientations: list[np.ndarray],
    collision_tolerance_A: float,
) -> bool:
    import gemmi

    center = cell.orthogonalize(gemmi.Fractional(*(float(x) for x in translation_frac)))
    center_xyz = np.asarray([center.x, center.y, center.z], dtype=float)
    rotated = guest_xyz @ orientations[orientation_index].T + center_xyz
    if not len(host_image_xyz):
        return False
    query_radii = guest_radii + host_max_radius - collision_tolerance_A
    candidate_lists = host_index.query_ball_point(rotated, query_radii)
    for guest_point, guest_radius, candidates in zip(rotated, guest_radii, candidate_lists):
        if candidates:
            candidate_indices = np.asarray(candidates, dtype=int)
            distances = np.linalg.norm(host_image_xyz[candidate_indices] - guest_point, axis=1)
            allowed = guest_radius + host_image_radii[candidate_indices] - collision_tolerance_A
            if np.any(distances < allowed):
                return True
    return False


def configuration_space_path(
    *,
    guest_xyz_A: Sequence[Sequence[float]],
    guest_radii_A: Sequence[float],
    host_fractional: Sequence[Sequence[float]],
    host_radii_A: Sequence[float],
    cell,
    grid_shape: Sequence[int],
    orientations_euler_deg: Sequence[Sequence[float]],
    orientation_neighbors: Sequence[Sequence[int]],
    start_fractional: Sequence[float],
    target_fractional: Sequence[float],
    start_fractional_candidates: Sequence[Sequence[float]] | None = None,
    start_orientation_indices: Sequence[int] | None = None,
    spatial_edge_check_step_A: float = 0.25,
    angular_edge_check_step_deg: float = 10.0,
    collision_tolerance_A: float = 0.0,
    max_states: int = 250_000,
) -> dict:
    """Find a sampled rigid-body route between two host-cell regions.

    All guest atoms and radii are Cartesian Å; host atom positions are fractional
    cell coordinates and radii are Å. Start/target are fractional cell coordinates.
    State transitions move one translation voxel or one declared orientation edge.
    The returned path is a geometry witness under these explicit discretization
    and hard-sphere assumptions, not evidence of solution-phase pore entry.
    """
    try:
        import gemmi
    except ImportError as exc:  # pragma: no cover - local package setup
        raise ValueError("Gemmi 0.7.5 is required for periodic geometry") from exc

    guest = np.asarray(guest_xyz_A, dtype=float)
    guest_radii = np.asarray(guest_radii_A, dtype=float)
    host = np.asarray(host_fractional, dtype=float)
    host_radii = np.asarray(host_radii_A, dtype=float)
    shape = tuple(int(x) for x in grid_shape)
    orientations_raw = np.asarray(orientations_euler_deg, dtype=float)
    if guest.ndim != 2 or guest.shape[1:] != (3,) or guest.size == 0:
        raise ValueError("guest_xyz_A must have shape (n_atoms, 3)")
    if guest_radii.shape != (len(guest),) or np.any(guest_radii <= 0) or not np.all(np.isfinite(guest_radii)):
        raise ValueError("one positive finite guest radius is required for every guest atom")
    if host.ndim != 2 or host.shape[1:] != (3,) or not np.all(np.isfinite(host)):
        raise ValueError("host_fractional must have shape (n_host_atoms, 3) and finite coordinates")
    if host_radii.shape != (len(host),) or np.any(host_radii <= 0) or not np.all(np.isfinite(host_radii)):
        if len(host) or len(host_radii):
            raise ValueError("one positive finite host radius is required for every host atom")
    if len(shape) != 3 or any(x < 2 for x in shape):
        raise ValueError("grid_shape must contain three integer dimensions, each at least 2")
    if orientations_raw.ndim != 2 or orientations_raw.shape[1:] != (3,) or orientations_raw.size == 0:
        raise ValueError("orientations_euler_deg must have shape (n_orientations, 3)")
    if len(orientation_neighbors) != len(orientations_raw):
        raise ValueError("orientation_neighbors must provide one adjacency list per orientation")
    if spatial_edge_check_step_A <= 0 or angular_edge_check_step_deg <= 0:
        raise ValueError("edge-check steps must be positive")
    if collision_tolerance_A < 0:
        raise ValueError("collision_tolerance_A must be nonnegative")
    state_count = math.prod(shape) * len(orientations_raw)
    if state_count > max_states:
        raise ValueError(f"configuration grid has {state_count} states; limit is {max_states}")
    for i, neighbors in enumerate(orientation_neighbors):
        if any(int(j) < 0 or int(j) >= len(orientations_raw) or int(j) == i for j in neighbors):
            raise ValueError(f"orientation_neighbors[{i}] contains an invalid edge")

    orientations = [_rotation_xyz(row) for row in orientations_raw]
    guest_centered = guest - guest.mean(axis=0)
    # Index all 27 neighboring periodic images once. This keeps the same
    # Cartesian hard-sphere criterion while avoiding an all-pairs Gemmi loop at
    # every translation/orientation state.
    from itertools import product
    from scipy.spatial import cKDTree

    host_image_xyz_rows: list[tuple[float, float, float]] = []
    host_image_radii_rows: list[float] = []
    for host_point, host_radius in zip(host, host_radii):
        for offset in product((-1, 0, 1), repeat=3):
            image_frac = host_point + np.asarray(offset, dtype=float)
            image_xyz = cell.orthogonalize(gemmi.Fractional(*(float(x) for x in image_frac)))
            host_image_xyz_rows.append((image_xyz.x, image_xyz.y, image_xyz.z))
            host_image_radii_rows.append(float(host_radius))
    host_image_xyz = np.asarray(host_image_xyz_rows, dtype=float).reshape((-1, 3))
    host_image_radii = np.asarray(host_image_radii_rows, dtype=float)
    host_index = cKDTree(host_image_xyz) if len(host_image_xyz) else None
    host_max_radius = float(np.max(host_radii)) if len(host_radii) else 0.0
    target = _nearest_index(target_fractional, shape)
    starts = list(start_orientation_indices if start_orientation_indices is not None else range(len(orientations)))
    if not starts or any(int(x) < 0 or int(x) >= len(orientations) for x in starts):
        raise ValueError("start_orientation_indices must contain valid orientation indices")
    start_points = [start_fractional]
    if start_fractional_candidates is not None:
        start_points.extend(start_fractional_candidates)
    start_cells = list(dict.fromkeys(_nearest_index(point, shape) for point in start_points))

    pose_cache: dict[tuple[tuple[int, int, int], int], bool] = {}
    pose_checks = 0

    def blocked(index: tuple[int, int, int], orientation: int) -> bool:
        nonlocal pose_checks
        key = (index, orientation)
        if key not in pose_cache:
            pose_checks += 1
            pose_cache[key] = _pose_clashes(
                _grid_fraction(index, shape), orientation, guest_xyz=guest_centered,
                guest_radii=guest_radii, host_index=host_index,
                host_image_xyz=host_image_xyz, host_image_radii=host_image_radii,
                host_max_radius=host_max_radius,
                cell=cell, orientations=orientations, collision_tolerance_A=collision_tolerance_A,
            )
        return pose_cache[key]

    edge_checks = 0

    def clear_translation_edge(a: tuple[int, int, int], b: tuple[int, int, int], orientation: int, axis: int, step: int) -> bool:
        nonlocal edge_checks
        edge_checks += 1
        import gemmi

        origin = _grid_fraction(a, shape)
        delta = np.zeros(3, dtype=float)
        delta[axis] = step / shape[axis]
        vector = cell.orthogonalize(gemmi.Fractional(*(float(x) for x in delta)))
        length_A = math.sqrt(vector.x * vector.x + vector.y * vector.y + vector.z * vector.z)
        steps = max(2, int(math.ceil(length_A / spatial_edge_check_step_A)))
        for point_index in range(1, steps):
            point = _wrap_fractional(origin + delta * point_index / steps)
            if _pose_clashes(point, orientation, guest_xyz=guest_centered, guest_radii=guest_radii,
                             host_index=host_index, host_image_xyz=host_image_xyz,
                             host_image_radii=host_image_radii, host_max_radius=host_max_radius,
                             cell=cell, orientations=orientations,
                             collision_tolerance_A=collision_tolerance_A):
                return False
        return True

    def clear_rotation_edge(index: tuple[int, int, int], first: int, second: int) -> bool:
        nonlocal edge_checks
        edge_checks += 1
        from scipy.spatial.transform import Rotation, Slerp

        endpoint_rotations = Rotation.from_euler("xyz", orientations_raw[[first, second]], degrees=True)
        angle_deg = float((endpoint_rotations[0].inv() * endpoint_rotations[1]).magnitude() * 180.0 / math.pi)
        steps = max(2, int(math.ceil(angle_deg / angular_edge_check_step_deg)))
        interpolation = Slerp([0.0, 1.0], endpoint_rotations)
        position = _grid_fraction(index, shape)
        for point_index in range(1, steps):
            rotation = interpolation(point_index / steps).as_matrix()
            if _pose_clashes(position, -1, guest_xyz=guest_centered, guest_radii=guest_radii,
                             host_index=host_index, host_image_xyz=host_image_xyz,
                             host_image_radii=host_image_radii, host_max_radius=host_max_radius,
                             cell=cell, orientations=[rotation], collision_tolerance_A=collision_tolerance_A):
                return False
        return True

    queue = deque()
    previous: dict[tuple[tuple[int, int, int], int], tuple[tuple[int, int, int], int] | None] = {}
    for start_cell in start_cells:
        for orientation in starts:
            state = (start_cell, int(orientation))
            if state not in previous and not blocked(*state):
                queue.append(state)
                previous[state] = None
    if not queue:
        return {"status": "START_POSE_BLOCKED", "path": [], "pose_checks": pose_checks, "edge_checks": 0, "grid_shape": list(shape), "orientation_count": len(orientations), "start_cell_candidates": len(start_cells)}

    found: tuple[tuple[int, int, int], int] | None = None
    moves = [(-1, 0), (1, 0), (-1, 1), (1, 1), (-1, 2), (1, 2)]
    while queue:
        current = queue.popleft()
        if current[0] == target:
            found = current
            break
        index, orientation = current
        for signed_step, axis in moves:
            next_index = list(index)
            next_index[axis] = (next_index[axis] + signed_step) % shape[axis]
            neighbor = (tuple(next_index), orientation)
            if neighbor in previous or blocked(*neighbor):
                continue
            if not clear_translation_edge(index, neighbor[0], orientation, axis, signed_step):
                continue
            previous[neighbor] = current
            queue.append(neighbor)
        for next_orientation in orientation_neighbors[orientation]:
            neighbor = (index, int(next_orientation))
            if neighbor in previous or blocked(*neighbor):
                continue
            if not clear_rotation_edge(index, orientation, int(next_orientation)):
                continue
            previous[neighbor] = current
            queue.append(neighbor)

    if found is None:
        return {
            "status": "NOT_FOUND_UNDER_MODEL_AND_SAMPLING", "path": [],
            "pose_checks": pose_checks, "edge_checks": edge_checks,
            "grid_shape": list(shape), "orientation_count": len(orientations), "start_cell_candidates": len(start_cells),
            "sampling_limitations": "No route was found in the finite rigid-body graph; finer spatial/angular sampling or a different model may change the result.",
        }
    states = []
    state = found
    while state is not None:
        states.append(state)
        state = previous[state]
    states.reverse()
    path = [
        {"translation_fractional": [float(x) for x in _grid_fraction(index, shape)], "orientation_euler_deg": [float(x) for x in orientations_raw[orientation]]}
        for index, orientation in states
    ]
    return {
        "status": "PATH_FOUND_GRID_APPROXIMATION", "path": path,
        "pose_checks": pose_checks, "edge_checks": edge_checks,
        "grid_shape": list(shape), "orientation_count": len(orientations), "start_cell_candidates": len(start_cells),
        "sampling_limitations": "A collision-free interpolated path was found under this periodic hard-sphere model and edge sampling; it is not a thermodynamic or experimental transport result.",
    }
