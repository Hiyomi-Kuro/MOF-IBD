#!/usr/bin/env python3
"""Phase 35 P3: V9/V10 geometric-path criterion audit on identical real inputs.

This script does not create a new mobility claim.  It separates five things that
earlier reports sometimes mixed:

1. a static collision-free pose (a sampled placement);
2. a local accessible region (translation-only component under one orientation);
3. a connected pore component (same, but reported as a component, not a crossing);
4. a continuous rigid-body path witness (interpolated translation + rotation);
5. diffusion (not computed here at all).

It re-runs both historical criteria on the same Model I CIF and the same retained
UPA conformer SDF, then adds an interpolation-convergence test that Phase 12B did
not perform: every found V10-style route is re-searched with a finer spatial step
(0.25 A) and a finer angular step (5 deg), and the minimum hard-sphere clearance
along the returned path is measured.

Outputs stay under:
    05_载药计算/Phase35_V9V10几何路径审计/

Run from the project root:
    python 07_科研代码/scripts/phase35_geometry_path_criterion.py
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from collections import defaultdict, deque
from datetime import datetime, timezone
from io import BytesIO
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path[:0] = [str(LOCAL), str(ROOT / "07_科研代码" / "scripts"), str(ROOT / "07_科研代码" / "src")]

import gemmi  # noqa: E402
import numpy as np  # noqa: E402
from rdkit import Chem  # noqa: E402
from scipy.spatial.transform import Rotation  # noqa: E402

from mof_ibd.configuration_space import configuration_space_path  # noqa: E402
from mof_ibd.structure_import import select_coordinate_block  # noqa: E402
from sample_upa_v9_periodic_geometry import (  # noqa: E402
    GUEST_RADII_A,
    HOST_RADII_A,
    HardSphereHost,
    unit_quaternion,
)

MODEL_I_CIF = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源派生结构" / "Yang2021_SI原始CIF" / "SI-structures" / "01 periodic MOF-808 models" / "I.cif"
MODEL_I_SHA = "8b3974a03d975d1b5d6a4f6cd5ac0781e293f3b4e570084e67063bf724c8d933"
SDF_PATH = ROOT / "03_UPA分子研究" / "高级构象分析" / "UPA_3_modeled_protomers_low_energy_MMFF94s.sdf"
SDF_SHA = "875653de774dd4197a71ce0bec7a83b3daade53775285814ead097b60637eb6d"
OUTDIR = ROOT / "05_载药计算" / "Phase35_V9V10几何路径审计"

STATES = ("neutral_free_base", "protonated_N9", "protonated_N17")
BASE_SEED = 2026102501
V10_MODEL_I_SEED = BASE_SEED  # Model I is index 0 in the historical V10 order
TRIALS = 200


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_groups() -> dict[str, list[Chem.Mol]]:
    groups: dict[str, list[Chem.Mol]] = defaultdict(list)
    supplier = Chem.ForwardSDMolSupplier(BytesIO(SDF_PATH.read_bytes()), removeHs=False)
    for record_id, mol in enumerate(m for m in supplier if m is not None):
        state = mol.GetProp("microstate") if mol.HasProp("microstate") else ""
        if state not in STATES:
            raise SystemExit(f"unexpected microstate {state!r}")
        mol.SetProp("_record_id", str(record_id))
        groups[state].append(mol)
    if any(not groups[state] for state in STATES):
        raise SystemExit("retained SDF must contain all three microstates")
    return dict(groups)


def rotation_from_quaternion(q) -> np.ndarray:
    x, y, z, w = q
    return np.asarray([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


def best_static_poses(host: HardSphereHost, groups, seed: int) -> dict:
    """Reproduce the historical V9/V10 one-best-pose-per-state selection."""
    rng = np.random.default_rng(seed)
    out: dict[str, dict] = {}
    for state in STATES:
        counts = {0.90: 0, 1.00: 0, 1.10: 0}
        best = {0.90: None, 1.00: None, 1.10: None}
        for trial in range(TRIALS):
            mol = groups[state][int(rng.integers(0, len(groups[state])))]
            xyz = np.asarray(mol.GetConformer().GetPositions(), dtype=float)
            xyz -= xyz.mean(axis=0)
            radii = np.asarray([GUEST_RADII_A[a.GetSymbol()] for a in mol.GetAtoms()], dtype=float)
            quaternion, rotation = unit_quaternion(rng)
            center_frac = rng.random(3)
            guest = xyz @ rotation.T + host.center_cart(center_frac)
            for scale in (0.90, 1.00, 1.10):
                gap, clear = host.minimum_surface_gap(guest, radii, scale)
                counts[scale] += int(clear)
                if best[scale] is None or gap > best[scale]["clearance_A"]:
                    best[scale] = {
                        "clearance_A": gap,
                        "center_fractional": center_frac.tolist(),
                        "quaternion_xyzw": quaternion.tolist(),
                        "sdf_record_id": int(mol.GetProp("_record_id")),
                        "trial": trial,
                    }
        out[state] = {
            "static_no_clash_counts": {f"{k:.2f}": v for k, v in counts.items()},
            "best_1p00": best[1.00],
        }
    return out


def v9_component_span(host: HardSphereHost, xyz, radii, rotation, grid: int, scale: float) -> dict:
    shape = (grid, grid, grid)
    mask = np.zeros(shape, dtype=bool)
    for i, j, k in product(range(grid), range(grid), range(grid)):
        center = host.center_cart(((i + 0.5) / grid, (j + 0.5) / grid, (k + 0.5) / grid))
        _, clear = host.minimum_surface_gap(xyz @ rotation.T + center, radii, scale)
        mask[i, j, k] = clear
    accessible = int(mask.sum())
    if not accessible:
        return {"accessible_centers": 0, "largest_component": 0, "component_count": 0,
                "span_A": 0.0, "label": "NO_ACCESSIBLE_COMPONENT"}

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
    start = component[0]
    start_frac = np.asarray([(start[a] + 0.5) / grid for a in range(3)], dtype=float)
    best = 0.0
    for index in component:
        target_frac = np.asarray([(index[a] + 0.5) / grid for a in range(3)], dtype=float)
        delta = target_frac - start_frac
        delta -= np.rint(delta)
        pos = host.cell.orthogonalize(gemmi.Fractional(*(float(x) for x in delta)))
        best = max(best, math.sqrt(pos.x ** 2 + pos.y ** 2 + pos.z ** 2))
    return {"accessible_centers": accessible, "largest_component": len(component),
            "component_count": len(components), "span_A": round(best, 4),
            "label": "ACCESSIBLE_COMPONENT_SPAN_GT_2A" if best > 2.0 else "ACCESSIBLE_COMPONENT_SPAN_LE_2A"}


def orientation_sets() -> dict[str, tuple[np.ndarray, list[list[int]]]]:
    base = Rotation.create_group("T")
    identity = int(np.argmin(base.magnitude()))
    order = [identity] + [i for i in range(len(base)) if i != identity]
    rotations = Rotation.from_quat(base.as_quat()[order])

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
    return {
        "T12": (rotations, graph(rotations)),
        "T12_x_C2_24": (doubled, graph(doubled)),
    }


def path_clearance(host: HardSphereHost, xyz, radii, path: list[dict], scale: float) -> dict:
    minimum = float("inf")
    for pose in path:
        rotation = Rotation.from_euler("xyz", pose["orientation_euler_deg"], degrees=True).as_matrix()
        center = host.center_cart(pose["translation_fractional"])
        gap, clear = host.minimum_surface_gap(xyz @ rotation.T + center, radii, scale)
        if not clear:
            return {"min_clearance_A": round(float(gap), 6), "all_nodes_clear": False}
        minimum = min(minimum, float(gap))
    return {
        "min_clearance_A": round(minimum, 6) if math.isfinite(minimum) else None,
        "all_nodes_clear": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", type=Path, default=OUTDIR)
    args = parser.parse_args()
    outdir = args.outdir if args.outdir.is_absolute() else (ROOT / args.outdir)
    if outdir.exists() and any(outdir.iterdir()):
        raise SystemExit(f"refusing to overwrite non-empty output directory: {outdir}")
    outdir.mkdir(parents=True, exist_ok=True)

    if sha256_file(MODEL_I_CIF) != MODEL_I_SHA:
        raise SystemExit("Model I CIF SHA does not match the frozen V9/V10 input")
    if sha256_file(SDF_PATH) != SDF_SHA:
        raise SystemExit("UPA conformer SDF SHA does not match the frozen Phase 12B input")

    doc = gemmi.cif.read_string(MODEL_I_CIF.read_text(encoding="utf-8-sig", errors="replace"))
    block = select_coordinate_block(doc, "mof808")
    small = gemmi.make_small_structure_from_block(block)
    host = HardSphereHost(small)
    host_frac = np.asarray([[s.fract.x, s.fract.y, s.fract.z] for s in small.sites], dtype=float)
    host_radii = np.asarray([HOST_RADII_A[s.element.name] for s in small.sites], dtype=float)
    groups = load_groups()
    orientations = orientation_sets()

    pose_sets = {
        "V9_seed": best_static_poses(host, groups, BASE_SEED),
        "V10_seed": best_static_poses(host, groups, V10_MODEL_I_SEED),
    }

    span_rows: list[dict] = []
    path_rows: list[dict] = []
    convergence_rows: list[dict] = []

    for state in STATES:
        for pose_source, poses in pose_sets.items():
            best = poses[state]["best_1p00"]
            if best is None:
                for grid in (6, 8, 10):
                    span_rows.append({"microstate": state, "pose_source": pose_source, "grid": grid,
                                      "status": "NO_STATIC_POSE", "span_A": "", "accessible_centers": 0})
                continue
            mol = next(m for m in groups[state] if int(m.GetProp("_record_id")) == best["sdf_record_id"])
            xyz = np.asarray(mol.GetConformer().GetPositions(), dtype=float)
            xyz -= xyz.mean(axis=0)
            radii = np.asarray([GUEST_RADII_A[a.GetSymbol()] for a in mol.GetAtoms()], dtype=float)
            rotation = rotation_from_quaternion(best["quaternion_xyzw"])
            for grid in (6, 8, 10):
                span = v9_component_span(host, xyz, radii, rotation, grid, 1.00)
                span_rows.append({"microstate": state, "pose_source": pose_source, "grid": grid,
                                  **span, "note": "span is intra-component extent, not a pore crossing"})

    def build_runner(m_host, m_small, m_host_frac, m_host_radii, m_poses):
        def run_path(model_id: str, state: str, pose_source: str, grid: int, orientation_key: str,
                     spatial_step: float, angular_step: float, tag: str,
                     target_records: list[dict]) -> None:
            best = m_poses[pose_source][state]["best_1p00"]
            if best is None:
                target_records.append({"model": model_id, "microstate": state, "pose_source": pose_source,
                                       "grid": grid, "orientation_set": orientation_key, "tag": tag,
                                       "status": "NO_STATIC_POSE"})
                return
            mol = next(m for m in groups[state] if int(m.GetProp("_record_id")) == best["sdf_record_id"])
            xyz = np.asarray(mol.GetConformer().GetPositions(), dtype=float)
            xyz -= xyz.mean(axis=0)
            radii = np.asarray([GUEST_RADII_A[a.GetSymbol()] for a in mol.GetAtoms()], dtype=float)
            start_fractional = np.asarray(best["center_fractional"], dtype=float)
            target_fractional = [float((start_fractional[0] + 0.5) % 1.0),
                                 float(start_fractional[1]), float(start_fractional[2])]
            base_rotation = Rotation.from_quat(np.asarray(best["quaternion_xyzw"]))
            rot_set, neighbours = orientations[orientation_key]
            path_rotations = base_rotation * rot_set
            eulers = path_rotations.as_euler("xyz", degrees=True)
            base_index = np.floor(start_fractional * grid).astype(int)
            start_candidates = [(((base_index + np.asarray(offset, dtype=int)) % grid + 0.5) / grid).tolist()
                                for offset in product((-1, 0, 1), repeat=3)]
            result = configuration_space_path(
                guest_xyz_A=xyz,
                guest_radii_A=radii,
                host_fractional=m_host_frac,
                host_radii_A=m_host_radii,
                cell=m_small.cell,
                grid_shape=[grid] * 3,
                orientations_euler_deg=eulers.tolist(),
                orientation_neighbors=neighbours,
                start_fractional=start_fractional.tolist(),
                target_fractional=target_fractional,
                start_fractional_candidates=start_candidates,
                spatial_edge_check_step_A=spatial_step,
                angular_edge_check_step_deg=angular_step,
                max_states=(grid ** 3) * len(rot_set),
            )
            record = {
                "model": model_id, "microstate": state, "pose_source": pose_source, "grid": grid,
                "orientation_set": orientation_key, "orientation_count": len(rot_set),
                "spatial_edge_step_A": spatial_step, "angular_edge_step_deg": angular_step,
                "tag": tag, "status": result["status"],
                "path_nodes": len(result.get("path", [])),
                "pose_checks": result.get("pose_checks"),
                "edge_checks": result.get("edge_checks"),
                "start_fractional": [round(float(v), 6) for v in start_fractional],
                "target_fractional": [round(float(v), 6) for v in target_fractional],
            }
            if result["status"] == "PATH_FOUND_GRID_APPROXIMATION":
                record["clearance"] = path_clearance(m_host, xyz, radii, result["path"], 1.00)
                record["orientation_changes"] = sum(
                    1 for a, b in zip(result["path"], result["path"][1:])
                    if a["orientation_euler_deg"] != b["orientation_euler_deg"])
                record["path"] = result["path"]
                record["criterion_level"] = (
                    "CONTINUOUS_RIGID_BODY_PATH_WITNESS" if spatial_step <= 0.25 and angular_step <= 5.0
                    else "GRID_WITNESS_COARSE_INTERPOLATION")
            target_records.append(record)
        return run_path

    run_path = build_runner(host, small, host_frac, host_radii, pose_sets)

    # Baseline V10-style criterion at grid 8, then grid/orientation sensitivity.
    for state in STATES:
        for pose_source in ("V9_seed", "V10_seed"):
            run_path("I", state, pose_source, 8, "T12", 0.50, 15.0, "baseline_grid8_T12", path_rows)
        for grid in (6, 10):
            run_path("I", state, "V10_seed", grid, "T12", 0.50, 15.0, f"grid{grid}_T12", path_rows)
        run_path("I", state, "V10_seed", 8, "T12_x_C2_24", 0.50, 15.0, "grid8_T24", path_rows)

    # Secondary models are positive controls for the strict criterion.  Phase 12B
    # documented found routes for Model V / neutral and Model VIII / N9+ only.
    SECONDARY = [
        ("V", ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源派生结构" / "Yang2021_SI原始CIF" / "SI-structures" / "01 periodic MOF-808 models" / "V.cif", 2026122501),
        ("VIII", ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源派生结构" / "Yang2021_SI原始CIF" / "SI-structures" / "01 periodic MOF-808 models" / "VIII.cif", 2026132501),
    ]
    secondary_meta: list[dict] = []
    for model_id, cif_path, seed in SECONDARY:
        s_doc = gemmi.cif.read_string(cif_path.read_text(encoding="utf-8-sig", errors="replace"))
        s_block = select_coordinate_block(s_doc, None)
        s_small = gemmi.make_small_structure_from_block(s_block)
        s_host = HardSphereHost(s_small)
        s_frac = np.asarray([[s.fract.x, s.fract.y, s.fract.z] for s in s_small.sites], dtype=float)
        s_radii = np.asarray([HOST_RADII_A[s.element.name] for s in s_small.sites], dtype=float)
        s_poses = {"V10_seed": best_static_poses(s_host, groups, seed)}
        s_run = build_runner(s_host, s_small, s_frac, s_radii, s_poses)
        secondary_meta.append({
            "model": model_id,
            "model_cif": str(cif_path.relative_to(ROOT)).replace("\\", "/"),
            "model_cif_sha256": sha256_file(cif_path),
            "host_site_count": len(s_small.sites),
            "seed": seed,
        })
        for state in STATES:
            s_run(model_id, state, "V10_seed", 8, "T12", 0.50, 15.0, "positive_control_grid8", path_rows)
        # Known grid-10 flip in Phase 12B: Model V / N9+.  Run grid 10 for all
        # states as a sensitivity statement rather than a single cherry-picked case.
        for state in STATES:
            s_run(model_id, state, "V10_seed", 10, "T12", 0.50, 15.0, "positive_control_grid10", path_rows)

    # Interpolation convergence: re-run every found route with 0.25 A / 5 deg.
    runners = {"I": build_runner(host, small, host_frac, host_radii, pose_sets)}
    for model_id, cif_path, seed in SECONDARY:
        s_doc = gemmi.cif.read_string(cif_path.read_text(encoding="utf-8-sig", errors="replace"))
        s_small = gemmi.make_small_structure_from_block(select_coordinate_block(s_doc, None))
        s_host = HardSphereHost(s_small)
        s_frac = np.asarray([[s.fract.x, s.fract.y, s.fract.z] for s in s_small.sites], dtype=float)
        s_radii = np.asarray([HOST_RADII_A[s.element.name] for s in s_small.sites], dtype=float)
        runners[model_id] = build_runner(s_host, s_small, s_frac, s_radii,
                                         {"V10_seed": best_static_poses(s_host, groups, seed)})

    for row in path_rows:
        if row["status"] != "PATH_FOUND_GRID_APPROXIMATION":
            continue
        strict: list[dict] = []
        runners[row["model"]](row["model"], row["microstate"], row["pose_source"], row["grid"],
                              row["orientation_set"], 0.25, 5.0, "strict_interpolation", strict)
        strict_row = strict[0]
        convergence_rows.append({
            "model": row["model"], "microstate": row["microstate"], "pose_source": row["pose_source"],
            "grid": row["grid"], "orientation_set": row["orientation_set"],
            "coarse_status": row["status"], "coarse_nodes": row["path_nodes"],
            "strict_status": strict_row["status"], "strict_nodes": strict_row["path_nodes"],
            "coarse_min_clearance_A": row.get("clearance", {}).get("min_clearance_A"),
            "strict_min_clearance_A": strict_row.get("clearance", {}).get("min_clearance_A"),
            "classification": ("CONTINUOUS_WITNESS_CONFIRMED" if strict_row["status"] == "PATH_FOUND_GRID_APPROXIMATION"
                               else "COARSE_WITNESS_ONLY_INTERPOLATION_LIMITED"),
        })

    # Criterion discriminating power: how many of the state x pose combinations
    # pass the V9 span>2 A test at grid 8?
    span_pass = sum(1 for r in span_rows if r.get("label") == "ACCESSIBLE_COMPONENT_SPAN_GT_2A" and r["grid"] == 8)
    span_total = sum(1 for r in span_rows if r["grid"] == 8 and r.get("label") not in (None, "NO_STATIC_POSE"))

    summary = {
        "schema_version": "1.0",
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "MODEL_ONLY_RIGID_BODY_GEOMETRY; no diffusion, no adsorption, no loading, no entry from a crystal surface",
        "inputs": {
            "model": "Yang 2021 MOF-808 Model I periodic theoretical model",
            "model_cif": str(MODEL_I_CIF.relative_to(ROOT)).replace("\\", "/"),
            "model_cif_sha256": MODEL_I_SHA,
            "upa_sdf": str(SDF_PATH.relative_to(ROOT)).replace("\\", "/"),
            "upa_sdf_sha256": SDF_SHA,
            "host_site_count": len(small.sites),
            "host_radii_A": HOST_RADII_A,
            "guest_radii_A": GUEST_RADII_A,
            "static_trials_per_state": TRIALS,
            "base_seed": BASE_SEED,
        },
        "criterion_definitions": {
            "C1_V9_COMPONENT_SPAN": "One fixed best-pose orientation; success if the largest translation-only accessible component spans >2.0 A under minimum image. This measures extent, not crossing.",
            "C2_V10_TARGET_HALF_CELL": "12 tetrahedral orientations with adjacency; success if a collision-free interpolated graph route (0.50 A / 15 deg) reaches the voxel near start + 0.5a.",
            "C3_CONTINUOUS_RIGID_BODY_PATH": "Same as C2 but re-searched at 0.25 A / 5 deg and required to keep a nonnegative hard-sphere clearance at every returned node.",
            "C4_DIFFUSION": "NOT COMPUTED. Requires dynamics, temperature, framework flexibility, solvent and free energy.",
        },
        "static_poses": pose_sets,
        "secondary_positive_control_models": secondary_meta,
        "criterion_discriminating_power": {
            "span_pass_grid8": span_pass, "span_total_grid8": span_total,
            "span_pass_fraction": round(span_pass / span_total, 4) if span_total else None,
            "interpretation": "A criterion that passes almost every state/pose cannot distinguish a pore crossing from a local pocket.",
        },
        "span_rows": span_rows,
        "path_rows": path_rows,
        "interpolation_convergence": convergence_rows,
        "limitations": [
            "Hard-sphere radii and a rigid host; no thermal fluctuation, framework flexibility, solvent, counter-ion or host-guest energy.",
            "NOT_FOUND_UNDER_MODEL_AND_SAMPLING is sampling-limited, not proof that no route exists.",
            "A found route is internal to the periodic cell and is not entry from a crystal surface.",
            "A geometric path witness is not a diffusion coefficient, loading, release rate or adsorption free energy.",
        ],
    }
    (outdir / "phase35_geometry_path_audit.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    with (outdir / "phase35_criterion_summary.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["criterion", "model", "microstate", "pose_source", "grid", "orientation_set",
                         "status", "span_A", "path_nodes", "min_clearance_A", "classification"])
        for r in span_rows:
            writer.writerow(["C1_V9_SPAN", "I", r["microstate"], r["pose_source"], r["grid"],
                             "fixed_pose", r.get("label"), r.get("span_A"), "", "", ""])
        for r in path_rows:
            writer.writerow(["C2_V10_HALF_CELL", r.get("model", "I"), r["microstate"], r["pose_source"], r["grid"],
                             r["orientation_set"], r["status"], "", r.get("path_nodes", ""),
                             r.get("clearance", {}).get("min_clearance_A", ""), r.get("criterion_level", "")])
        for r in convergence_rows:
            writer.writerow(["C3_STRICT_INTERPOLATION", r.get("model", "I"), r["microstate"], r["pose_source"],
                             r["grid"], r["orientation_set"], r["strict_status"], "", r["strict_nodes"],
                             r["strict_min_clearance_A"], r["classification"]])

    print(f"wrote geometry audit to {outdir.relative_to(ROOT)}")
    print(f"C1 span>2A pass: {span_pass}/{span_total} at grid 8")
    for r in path_rows:
        print(f"  model={r.get('model', 'I'):4s} {r['microstate']:18s} {r['pose_source']:9s} grid={r['grid']:2d} "
              f"{r['orientation_set']:11s} {r['status']}")
    print("interpolation convergence:")
    for r in convergence_rows:
        print(f"  model={r.get('model', 'I'):4s} {r['microstate']:18s} {r['pose_source']:9s} grid={r['grid']:2d} "
              f"{r['coarse_status']} -> {r['strict_status']} ({r['classification']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
