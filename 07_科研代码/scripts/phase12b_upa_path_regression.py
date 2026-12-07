#!/usr/bin/env python3
"""Phase 12B B1 regression: V9 vs V10 path criteria on identical inputs, plus sampling sensitivity.

The V9 code labels success when the largest accessible translation-only component
spans more than 2.0 A under one fixed orientation. The V10 code requires a route to
a target voxel on the opposite half of the periodic cell while allowing reorientation.
This script applies both criteria to the same host CIF, the same retained UPA
conformer SDF and the same random-seed protocol, then sweeps grid density, orientation
count and hard-sphere radius scale.

All outputs remain finite-resolution rigid-body geometry. They are not diffusion,
adsorption, loading or external-surface entry evidence.

Run from the project root:

    python 07_科研代码/scripts/phase12b_upa_path_regression.py \
        --models I V VIII XVI \
        --outdir 05_载药计算/Phase12B_几何算法勘误与收敛性
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
import warnings
from collections import defaultdict, deque
from datetime import datetime, timezone
from itertools import product
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path[:0] = [str(LOCAL), str(ROOT / "07_科研代码" / "scripts"), str(ROOT / "07_科研代码" / "src")]

import gemmi
import numpy as np
from rdkit import Chem
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from deep_cif_audit import audit_cif
from mof_ibd.configuration_space import configuration_space_path
from mof_ibd.structure_import import select_coordinate_block
from sample_upa_v9_periodic_geometry import (
    GUEST_RADII_A,
    HOST_RADII_A,
    HardSphereHost,
    unit_quaternion,
)

AUDIT_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V10_Yang_18模型化学审计"
RECORD_DIR = ROOT / "07_科研代码" / "logs" / "V10_model_records"
SDF_PATH = ROOT / "03_UPA分子研究" / "高级构象分析" / "UPA_3_modeled_protomers_low_energy_MMFF94s.sdf"
STATES = ("neutral_free_base", "protonated_N9", "protonated_N17")
DEFAULT_SEED = 2026102501
V9_TRIALS_PER_STATE = 200
V10_MODEL_ORDER = ("I", "II", "V", "VIII", "XI", "XV", "XVI")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def resolve_stored_path(stored: str) -> Path:
    """Resolve a path stored in a historical JSON without trusting its old drive prefix.

    Historical V10 audit JSONs keep the absolute path from the machine that produced
    them. New code must resolve the same object inside the current project root.
    """
    candidate = Path(stored)
    if candidate.is_file():
        return candidate
    parts = candidate.parts
    for marker in ("MOF_IBD", "MOF_IBD-main"):
        if marker in parts:
            tail = parts[parts.index(marker) + 1:]
            resolved = ROOT.joinpath(*tail)
            if resolved.is_file():
                return resolved
    # Last resort: search the project for the last three path components.
    tail = parts[-3:]
    matches = [p for p in ROOT.rglob(tail[-1]) if p.parts[-3:] == tail]
    if len(matches) == 1:
        return matches[0]
    raise FileNotFoundError(
        f"cannot resolve stored path inside the project root: {stored!r} "
        f"(matches={len(matches)})"
    )


def load_groups() -> dict[str, list[Chem.Mol]]:
    groups: dict[str, list[Chem.Mol]] = defaultdict(list)
    supplier = Chem.ForwardSDMolSupplier(BytesIO(SDF_PATH.read_bytes()), removeHs=False)
    for record_id, mol in enumerate(m for m in supplier if m is not None):
        state = mol.GetProp("microstate") if mol.HasProp("microstate") else ""
        if state not in STATES:
            raise SystemExit(f"unexpected microstate {state!r} in retained SDF")
        mol.SetProp("_phase12b_record_id", str(record_id))
        groups[state].append(mol)
    if any(not groups[state] for state in STATES):
        raise SystemExit("retained SDF must contain all three modeled microstates")
    return dict(groups)


def rotation_from_quaternion(q) -> np.ndarray:
    x, y, z, w = q
    return np.asarray([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


def v9_best_poses(host: HardSphereHost, groups: dict[str, list[Chem.Mol]], seed: int) -> dict[str, dict]:
    """Reproduce the V9 randomized static-pose selection deterministically.

    The loop order (state by state, 200 trials each, shared RNG) mirrors
    sample_upa_v9_periodic_geometry.py so the selected best pose at scale 1.00 is the
    same object V9 retained. Static hit counts are recomputed as a regression check.
    """
    rng = np.random.default_rng(seed)
    out: dict[str, dict] = {}
    for state in STATES:
        counts = {0.90: 0, 1.00: 0, 1.10: 0}
        best = {0.90: None, 1.00: None, 1.10: None}
        for trial in range(V9_TRIALS_PER_STATE):
            mol = groups[state][int(rng.integers(0, len(groups[state])))]
            xyz = np.asarray(mol.GetConformer().GetPositions(), dtype=float)
            xyz -= xyz.mean(axis=0)
            radii = np.asarray([GUEST_RADII_A[a.GetSymbol()] for a in mol.GetAtoms()], dtype=float)
            quaternion, rotation = unit_quaternion(rng)
            center_frac = rng.random(3)
            guest_xyz = xyz @ rotation.T + host.center_cart(center_frac)
            for scale in (0.90, 1.00, 1.10):
                gap, clear = host.minimum_surface_gap(guest_xyz, radii, scale)
                counts[scale] += int(clear)
                if best[scale] is None or gap > best[scale]["clearance_A"]:
                    best[scale] = {
                        "clearance_A": gap,
                        "center_fractional": center_frac.tolist(),
                        "quaternion_xyzw": quaternion.tolist(),
                        "sdf_record_id_zero_based": int(mol.GetProp("_phase12b_record_id")),
                        "trial": trial,
                    }
        out[state] = {"static_no_clash_counts": {f"{k:.2f}": v for k, v in counts.items()}, "best": best}
    return out


def v9_component_span(host: HardSphereHost, xyz: np.ndarray, radii: np.ndarray, rotation: np.ndarray,
                      grid: int, scale: float) -> dict:
    """Largest translation-only accessible-component span for one fixed orientation."""
    shape = (grid, grid, grid)
    mask = np.zeros(shape, dtype=bool)
    for i, j, k in product(range(grid), range(grid), range(grid)):
        center = host.center_cart(((i + 0.5) / grid, (j + 0.5) / grid, (k + 0.5) / grid))
        _, clear = host.minimum_surface_gap(xyz @ rotation.T + center, radii, scale)
        mask[i, j, k] = clear
    accessible = int(mask.sum())
    if not accessible:
        return {"accessible_centers": 0, "largest_component": 0, "span_A": 0.0, "label": "NO_ACCESSIBLE_COMPONENT"}

    def neighbours(index):
        for axis in range(3):
            for delta in (-1, 1):
                target = list(index)
                target[axis] = (target[axis] + delta) % grid
                yield tuple(target)

    seen = set()
    components = []
    for start in zip(*np.where(mask)):
        start = tuple(int(v) for v in start)
        if start in seen:
            continue
        queue = deque([start])
        seen.add(start)
        component = []
        while queue:
            current = queue.popleft()
            component.append(current)
            for target in neighbours(current):
                if mask[target] and target not in seen:
                    seen.add(target)
                    queue.append(target)
        components.append(component)
    components.sort(key=len, reverse=True)
    component = components[0]

    def cart(index):
        frac = np.asarray([(index[a] + 0.5) / grid for a in range(3)])
        pos = host.cell.orthogonalize(gemmi.Fractional(*(float(x) for x in frac)))
        return np.asarray([pos.x, pos.y, pos.z])

    # V9 exact definition: maximum minimum-image distance from the first-visited
    # component centre (component[0]) to any other centre in that component.
    start = component[0]
    start_frac = np.asarray([(start[a] + 0.5) / grid for a in range(3)], dtype=float)
    best = 0.0
    for index in component:
        target_frac = np.asarray([(index[a] + 0.5) / grid for a in range(3)], dtype=float)
        frac_delta = target_frac - start_frac
        frac_delta -= np.rint(frac_delta)
        cart_delta = host.cell.orthogonalize(gemmi.Fractional(*(float(x) for x in frac_delta)))
        distance = math.sqrt(cart_delta.x ** 2 + cart_delta.y ** 2 + cart_delta.z ** 2)
        best = max(best, distance)
    label = "ACCESSIBLE_COMPONENT_SPAN_GT_2A" if best > 2.0 else "ACCESSIBLE_COMPONENT_SPAN_LE_2A"
    return {"accessible_centers": accessible, "largest_component": len(component),
            "component_count": len(components), "span_A": round(best, 4), "label": label}


def orientation_sets() -> dict[str, tuple[np.ndarray, list[list[int]]]]:
    base = Rotation.create_group("T")
    identity = int(np.argmin(base.magnitude()))
    order = [identity] + [i for i in range(len(base)) if i != identity]
    rotations = Rotation.from_quat(base.as_quat()[order])
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Gimbal lock detected.*", category=UserWarning)
        eulers = rotations.as_euler("xyz", degrees=True)

    def graph(rot_set, threshold=120.0001):
        neighbours = []
        for i in range(len(rot_set)):
            row = []
            for j in range(len(rot_set)):
                if i == j:
                    continue
                if (rot_set[i].inv() * rot_set[j]).magnitude() * 180 / math.pi <= threshold:
                    row.append(j)
            neighbours.append(row)
        seen = {0}
        pending = [0]
        while pending:
            for j in neighbours[pending.pop()]:
                if j not in seen:
                    seen.add(j)
                    pending.append(j)
        if len(seen) != len(rot_set):
            raise RuntimeError("orientation neighbour graph is disconnected")
        return neighbours

    turn = Rotation.from_euler("x", 180, degrees=True)
    doubled = Rotation.concatenate([rotations, turn * rotations])
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Gimbal lock detected.*", category=UserWarning)
        doubled_eulers = doubled.as_euler("xyz", degrees=True)
    return {
        "T12": (eulers, graph(rotations)),
        "T12_x_C2_24": (doubled_eulers, graph(doubled)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="+", default=["I", "V", "VIII", "XVI"])
    parser.add_argument("--outdir", type=Path, default=ROOT / "05_载药计算" / "Phase12B_几何算法勘误与收敛性")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()
    outdir = args.outdir if args.outdir.is_absolute() else (ROOT / args.outdir)
    if outdir.exists() and any(outdir.iterdir()):
        raise SystemExit(f"refusing to overwrite non-empty output directory: {outdir}")
    outdir.mkdir(parents=True, exist_ok=True)

    groups = load_groups()
    orientations = orientation_sets()
    sdf_sha = sha256_file(SDF_PATH)
    created = datetime.now(timezone.utc).isoformat(timespec="seconds")

    grid_sweep = [
        # grid, orientation set key, radius scale
        (6, "T12", 1.00),
        (8, "T12", 1.00),
        (10, "T12", 1.00),
        (8, "T12_x_C2_24", 1.00),
        (8, "T12", 0.95),
        (8, "T12", 1.05),
    ]

    scale_rows: list[dict] = []
    path_rows: list[dict] = []
    model_meta: list[dict] = []

    for model_id in args.models:
        audit_path = AUDIT_DIR / f"Model_{model_id}_audit.json"
        if not audit_path.is_file():
            raise SystemExit(f"missing audit file for model {model_id}")
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        if audit.get("status") != "ELIGIBLE_MODEL_POROSITY":
            model_meta.append({"model": model_id, "status": "BLOCKED_BY_V10_CHEMISTRY_GATE",
                               "blocking_reasons": audit.get("blocking_reasons", [])})
            continue
        record = json.loads((RECORD_DIR / f"Model_{model_id}.json").read_text(encoding="utf-8"))
        cif_path = resolve_stored_path(audit["source"]["derived_path"])
        if sha256_file(cif_path) != record.get("source_cif_sha256"):
            raise SystemExit(f"CIF/model-record SHA mismatch for model {model_id}")
        doc = gemmi.cif.read_string(cif_path.read_text(encoding="utf-8-sig", errors="replace"))
        small = gemmi.make_small_structure_from_block(select_coordinate_block(doc, record.get("data_block_name")))
        host = HardSphereHost(small)
        host_frac = np.asarray([[s.fract.x, s.fract.y, s.fract.z] for s in small.sites], dtype=float)
        host_radii = np.asarray([HOST_RADII_A[s.element.name] for s in small.sites], dtype=float)
        if "Zr" not in {s.element.name for s in small.sites}:
            raise SystemExit(f"unexpected non-Zr host for {model_id}")
        cif_audit = audit_cif(cif_path, record.get("data_block_name"))
        model_index = V10_MODEL_ORDER.index(model_id) if model_id in V10_MODEL_ORDER else 0
        v10_model_seed = args.seed + 10_000 * model_index
        pose_sets = {
            "V9_seed": v9_best_poses(host, groups, args.seed),
            "V10_seed": v9_best_poses(host, groups, v10_model_seed),
        }
        model_meta.append({
            "model": model_id, "status": "ANALYSED",
            "source_cif_sha256": record["source_cif_sha256"],
            "data_block_name": record.get("data_block_name"),
            "host_site_count": len(small.sites),
            "host_cell": cif_audit["unit_cell"],
            "v9_pose_seed": args.seed,
            "v10_pose_seed": v10_model_seed,
        })

        def pose_context(best, state):
            if best is not None:
                mol = next(m for m in groups[state]
                           if int(m.GetProp("_phase12b_record_id")) == best["sdf_record_id_zero_based"])
                return mol, np.asarray(best["center_fractional"], dtype=float), Rotation.from_quat(np.asarray(best["quaternion_xyzw"]))
            return groups[state][0], np.asarray([0.5, 0.5, 0.5]), Rotation.identity()

        def run_v10_path(state, best, pose_source, grid, orientation_key, radius_scale):
            eulers, neighbours = orientations[orientation_key]
            mol, start_fractional, base_rotation = pose_context(best, state)
            xyz = np.asarray(mol.GetConformer().GetPositions(), dtype=float)
            xyz -= xyz.mean(axis=0)
            radii = np.asarray([GUEST_RADII_A[a.GetSymbol()] for a in mol.GetAtoms()], dtype=float)
            target_fractional = [float((start_fractional[0] + 0.5) % 1.0),
                                 float(start_fractional[1]), float(start_fractional[2])]
            base_index = np.floor(np.asarray(start_fractional) * grid).astype(int)
            start_candidates = [(((base_index + np.asarray(offset, dtype=int)) % grid + 0.5) / grid).tolist()
                                for offset in product((-1, 0, 1), repeat=3)]
            base_orientations = Rotation.from_euler("xyz", eulers, degrees=True)
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", message="Gimbal lock detected.*", category=UserWarning)
                path_eulers = (base_rotation * base_orientations).as_euler("xyz", degrees=True)
            result = configuration_space_path(
                guest_xyz_A=xyz,
                guest_radii_A=radii * radius_scale,
                host_fractional=host_frac,
                host_radii_A=host_radii * radius_scale,
                cell=small.cell,
                grid_shape=[grid] * 3,
                orientations_euler_deg=path_eulers.tolist(),
                orientation_neighbors=neighbours,
                start_fractional=start_fractional.tolist(),
                target_fractional=target_fractional,
                start_fractional_candidates=start_candidates,
                spatial_edge_check_step_A=0.50,
                angular_edge_check_step_deg=15.0,
                max_states=(grid ** 3) * len(eulers),
            )
            path_rows.append({
                "model": model_id, "microstate": state, "pose_source": pose_source,
                "criterion": "V10_TARGET_HALF_CELL",
                "grid": grid, "orientation_set": orientation_key, "orientation_count": len(eulers),
                "radius_scale": radius_scale, "status": result["status"],
                "path_steps": len(result.get("path", [])),
                "pose_checks": result.get("pose_checks"),
                "edge_checks": result.get("edge_checks"),
                "start_fractional": ";".join(f"{v:.6f}" for v in start_fractional),
                "target_fractional": ";".join(f"{v:.6f}" for v in target_fractional),
            })

        for state in STATES:
            # 2x2 design: two retained start poses x two success criteria.
            for pose_source, pose_set in pose_sets.items():
                best = pose_set[state]["best"][1.00]
                if best is not None and best["clearance_A"] >= 0.0:
                    mol, _, rotation = pose_context(best, state)
                    rotation_matrix = rotation.as_matrix()
                    xyz = np.asarray(mol.GetConformer().GetPositions(), dtype=float)
                    xyz -= xyz.mean(axis=0)
                    radii = np.asarray([GUEST_RADII_A[a.GetSymbol()] for a in mol.GetAtoms()], dtype=float)
                    for grid in (6, 8, 10):
                        span = v9_component_span(host, xyz, radii, rotation_matrix, grid, 1.00)
                        scale_rows.append({
                            "model": model_id, "microstate": state, "pose_source": pose_source,
                            "criterion": "V9_COMPONENT_SPAN",
                            "grid": grid, "orientation_set": "fixed_best_pose", "radius_scale": 1.00,
                            "status": span["label"], "span_A": span["span_A"],
                            "accessible_centers": span["accessible_centers"],
                            "largest_component": span["largest_component"],
                            "component_count": span["component_count"],
                            "note": "span>2A is intra-component connectivity, not pore crossing",
                        })
                else:
                    scale_rows.append({
                        "model": model_id, "microstate": state, "pose_source": pose_source,
                        "criterion": "V9_COMPONENT_SPAN",
                        "grid": 8, "orientation_set": "fixed_best_pose", "radius_scale": 1.00,
                        "status": "NO_STATIC_POSE_AT_1P00", "span_A": "", "accessible_centers": 0,
                        "largest_component": 0, "component_count": 0,
                        "note": "no 1.00-radius static pose under this seed",
                    })
                run_v10_path(state, best, pose_source, 8, "T12", 1.00)

            # Sampling sensitivity on the stricter V10-seeded start pose.
            best_v10 = pose_sets["V10_seed"][state]["best"][1.00]
            for grid, orientation_key, radius_scale in grid_sweep:
                if grid == 8 and orientation_key == "T12" and radius_scale == 1.00:
                    continue  # already present in the 2x2 design
                run_v10_path(state, best_v10, "V10_seed", grid, orientation_key, radius_scale)

    summary = {
        "schema_version": "1.0",
        "created_utc": created,
        "scope": "MODEL_ONLY_GEOMETRY; finite-resolution rigid-body hard-sphere screens",
        "input": {
            "conformer_sdf": SDF_PATH.relative_to(ROOT).as_posix(),
            "conformer_sdf_sha256": sdf_sha,
            "seed": args.seed,
            "v9_trials_per_state": V9_TRIALS_PER_STATE,
            "host_radii_A": HOST_RADII_A,
            "guest_radii_A": GUEST_RADII_A,
            "grid_sweep": [{"grid": g, "orientation_set": o, "radius_scale": s} for g, o, s in grid_sweep],
        },
        "models": model_meta,
        "criteria": {
            "V9_COMPONENT_SPAN": "fixed best-pose orientation; success if the largest translation-only accessible component spans > 2.0 A (minimum-image).",
            "V10_TARGET_HALF_CELL": "12 or 24 orientations; target = start + 0.5 fractional a; success = collision-free graph route to the target voxel.",
        },
        "limitations": [
            "No solvent, counterion, framework flexibility, host-guest energy or free energy is modelled.",
            "A missing route is sampling-limited, not proof that no route exists.",
            "A found route is internal to the periodic cell, not entry from a crystal surface.",
            "Span >2 A in V9 is not passage through a pore window and must not be cited as pore crossing.",
        ],
    }

    (outdir / "phase12b_path_regression.json").write_text(
        json.dumps({**summary, "v9_span_rows": scale_rows, "v10_path_rows": path_rows}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    with (outdir / "phase12b_v9_span_rows.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(scale_rows[0]) if scale_rows else ["model"])
        writer.writeheader()
        writer.writerows(scale_rows)
    with (outdir / "phase12b_v10_path_sensitivity.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(path_rows[0]) if path_rows else ["model"])
        writer.writeheader()
        writer.writerows(path_rows)

    print(json.dumps({
        "models": [m["model"] for m in model_meta if m["status"] == "ANALYSED"],
        "v9_rows": len(scale_rows), "v10_rows": len(path_rows),
        "v10_status_counts": {
            status: sum(row["status"] == status for row in path_rows)
            for status in sorted({row["status"] for row in path_rows})
        },
        "outdir": str(outdir),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
