#!/usr/bin/env python3
"""Static UPA pose and fixed-orientation translation-path screen in triclinic CIF.

Results are hard-sphere geometry only. This is not diffusion, adsorption,
loading, free energy, or an external crystal-surface entry simulation.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from collections import defaultdict, deque
from itertools import product
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path.insert(0, str(LOCAL))
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))

import gemmi
import numpy as np
from rdkit import Chem, rdBase
from scipy.spatial import cKDTree

from deep_cif_audit import audit_cif
from mof_ibd.crystal_geometry import pore_model_gate
from mof_ibd.structure_import import select_coordinate_block

HOST_RADII_A = {"H": 1.09, "C": 1.70, "O": 1.52, "Zr": 2.00}
GUEST_RADII_A = {"H": 1.09, "C": 1.70, "N": 1.55, "O": 1.52, "F": 1.47}
SCALE_FACTORS = (0.90, 1.00, 1.10)
NEIGHBOR_SEARCH_A = 5.0
GRID_SHAPE = (8, 8, 8)
DEFAULT_SEED = 2026102501


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def unit_quaternion(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    u1, u2, u3 = rng.random(3)
    q = np.asarray([
        math.sqrt(1 - u1) * math.sin(2 * math.pi * u2),
        math.sqrt(1 - u1) * math.cos(2 * math.pi * u2),
        math.sqrt(u1) * math.sin(2 * math.pi * u3),
        math.sqrt(u1) * math.cos(2 * math.pi * u3),
    ])
    x, y, z, w = q
    rotation = np.asarray([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])
    return q, rotation


class HardSphereHost:
    def __init__(self, small_structure):
        self.cell = small_structure.cell
        sites = list(small_structure.get_all_unit_cell_sites())
        unknown = sorted({site.element.name for site in sites} - HOST_RADII_A.keys())
        if unknown:
            raise ValueError(f"host radii missing for elements: {unknown}")
        points = []
        radii = []
        source_labels = []
        for site in sites:
            f = site.fract
            for offset in product((-1, 0, 1), repeat=3):
                frac = gemmi.Fractional(float(f.x + offset[0]), float(f.y + offset[1]), float(f.z + offset[2]))
                cart = self.cell.orthogonalize(frac)
                points.append((cart.x, cart.y, cart.z))
                radii.append(HOST_RADII_A[site.element.name])
                source_labels.append(site.label)
        self.xyz = np.asarray(points, dtype=float)
        self.radii = np.asarray(radii, dtype=float)
        self.labels = source_labels
        self.tree = cKDTree(self.xyz)
        self.max_host_radius = float(np.max(self.radii))

    def center_cart(self, fractional) -> np.ndarray:
        pos = self.cell.orthogonalize(gemmi.Fractional(*(float(x) for x in fractional)))
        return np.asarray([pos.x, pos.y, pos.z], dtype=float)

    def minimum_surface_gap(self, guest_xyz: np.ndarray, guest_radii: np.ndarray, scale: float) -> tuple[float, bool]:
        candidates = self.tree.query_ball_point(guest_xyz, r=NEIGHBOR_SEARCH_A)
        minimum = float("inf")
        any_candidate = False
        for guest_i, host_indices in enumerate(candidates):
            if not host_indices:
                continue
            any_candidate = True
            points = self.xyz[np.asarray(host_indices, dtype=int)]
            distances = np.linalg.norm(points - guest_xyz[guest_i], axis=1)
            gaps = distances - scale * (self.radii[np.asarray(host_indices, dtype=int)] + guest_radii[guest_i])
            minimum = min(minimum, float(np.min(gaps)))
        if not any_candidate:
            # Any omitted pair is farther than 5 A; largest possible radius sum is known.
            minimum = NEIGHBOR_SEARCH_A - scale * (self.max_host_radius + float(np.max(guest_radii)))
        return minimum, minimum >= 0.0


def path_for_state(host: HardSphereHost, base_xyz: np.ndarray, guest_radii: np.ndarray, rotation: np.ndarray, scale: float) -> dict:
    nx, ny, nz = GRID_SHAPE
    mask = np.zeros(GRID_SHAPE, dtype=bool)
    pose_count = 0
    for i, j, k in product(range(nx), range(ny), range(nz)):
        frac = np.asarray([(i + 0.5) / nx, (j + 0.5) / ny, (k + 0.5) / nz])
        center = host.center_cart(frac)
        guest = base_xyz @ rotation.T + center
        _, clear = host.minimum_surface_gap(guest, guest_radii, scale)
        mask[i, j, k] = clear
        pose_count += 1
    accessible_count = int(mask.sum())
    if not accessible_count:
        return {"status": "NOT_FOUND_UNDER_MODEL_AND_SAMPLING", "grid_shape": list(GRID_SHAPE), "accessible_grid_centers": 0, "pose_checks": pose_count, "path": []}

    def neighbors(index):
        for axis, size in enumerate(GRID_SHAPE):
            for delta in (-1, 1):
                target = list(index)
                target[axis] = (target[axis] + delta) % size
                yield tuple(target), axis, delta

    seen = set()
    components = []
    for start in zip(*np.where(mask)):
        start = tuple(int(x) for x in start)
        if start in seen:
            continue
        queue = deque([start])
        seen.add(start)
        component = []
        while queue:
            current = queue.popleft()
            component.append(current)
            for target, _, _ in neighbors(current):
                if mask[target] and target not in seen:
                    seen.add(target)
                    queue.append(target)
        components.append(component)
    components.sort(key=len, reverse=True)
    component = components[0]
    start = component[0]
    previous = {start: None}
    queue = deque([start])
    edge_checks = 0
    best_target = start
    best_distance = 0.0
    while queue:
        current = queue.popleft()
        current_frac = np.asarray([(current[axis] + 0.5) / GRID_SHAPE[axis] for axis in range(3)])
        for target, axis, direction in neighbors(current):
            if not mask[target] or target in previous:
                continue
            delta = np.zeros(3)
            delta[axis] = direction / GRID_SHAPE[axis]
            cart_vector = host.cell.orthogonalize(gemmi.Fractional(*(float(x) for x in delta)))
            length = math.sqrt(cart_vector.x**2 + cart_vector.y**2 + cart_vector.z**2)
            steps = max(2, int(math.ceil(length / 0.50)))
            clear_edge = True
            for step in range(1, steps):
                frac = current_frac + delta * (step / steps)
                frac -= np.floor(frac)
                center = host.center_cart(frac)
                guest = base_xyz @ rotation.T + center
                _, clear = host.minimum_surface_gap(guest, guest_radii, scale)
                pose_count += 1
                if not clear:
                    clear_edge = False
                    break
            edge_checks += 1
            if not clear_edge:
                continue
            previous[target] = current
            queue.append(target)
            target_frac = np.asarray([(target[a] + 0.5) / GRID_SHAPE[a] for a in range(3)])
            frac_delta = target_frac - np.asarray([(start[a] + 0.5) / GRID_SHAPE[a] for a in range(3)])
            frac_delta -= np.rint(frac_delta)
            cart_delta = host.cell.orthogonalize(gemmi.Fractional(*(float(x) for x in frac_delta)))
            distance = math.sqrt(cart_delta.x**2 + cart_delta.y**2 + cart_delta.z**2)
            if distance > best_distance:
                best_distance = distance
                best_target = target
    path = []
    cursor = best_target
    while cursor is not None:
        frac = [(cursor[a] + 0.5) / GRID_SHAPE[a] for a in range(3)]
        path.append({"grid_index": list(cursor), "fractional_center": frac})
        cursor = previous[cursor]
    path.reverse()
    return {
        "status": "GEOMETRIC_PATH_IN_MODEL" if best_distance > 2.0 else "NOT_FOUND_UNDER_MODEL_AND_SAMPLING",
        "grid_shape": list(GRID_SHAPE), "grid_spacing_fractional": [1.0 / n for n in GRID_SHAPE],
        "accessible_grid_centers": accessible_count, "largest_periodic_component_centers": len(component),
        "largest_component_count": len(components), "pose_checks_including_interpolation": pose_count,
        "edge_checks": edge_checks, "interpolation_max_step_A": 0.50,
        "fixed_orientation_only": True, "rotation_during_path_sampled": False,
        "path_endpoint_separation_A_minimum_image": round(best_distance, 4), "path": path,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cif", type=Path, required=True)
    parser.add_argument("--model-record", type=Path, required=True)
    parser.add_argument("--conformers-sdf", type=Path, required=True)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--trials-per-state", type=int, default=200)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()
    cif_path, record_path, sdf_path = args.cif.resolve(), args.model_record.resolve(), args.conformers_sdf.resolve()
    outdir = args.outdir.resolve()
    if args.trials_per_state < 1:
        raise SystemExit("--trials-per-state must be positive")
    if outdir.exists() and any(outdir.iterdir()):
        raise SystemExit(f"refusing to overwrite non-empty output directory: {outdir}")
    outdir.mkdir(parents=True, exist_ok=True)
    model = json.loads(record_path.read_text(encoding="utf-8"))
    cif_raw = cif_path.read_bytes()
    cif_hash = sha256(cif_raw)
    if cif_hash != model.get("source_cif_sha256"):
        raise SystemExit("model-record source hash does not match the UPA host CIF")
    audit = audit_cif(cif_path, model.get("data_block_name"))
    document = gemmi.cif.read_string(cif_raw.decode("utf-8-sig", "replace"))
    small = gemmi.make_small_structure_from_block(select_coordinate_block(document, model.get("data_block_name")))
    chemistry = model.get("chemistry_connectivity_review", {})
    provisional = str(chemistry.get("status", "")).upper() == "PROVISIONAL_MODEL_CHEMISTRY"
    if not audit["pore_calculation_readiness"]["eligible"]:
        raise SystemExit("CIF occupancy/disorder gate rejected the host model")
    if provisional:
        required = model.get("expert_approval_pending") is True and model.get("batch_match_status") == "PENDING_BATCH_MATCH" and model.get("candidate_association") == "NOT_ESTABLISHED" and bool(chemistry.get("evidence"))
        if not required:
            raise SystemExit("provisional host model is missing a pending-approval or evidence gate")
    elif str(chemistry.get("status", "")).upper() != "PASS" or not chemistry.get("reviewer"):
        raise SystemExit("host chemistry must PASS with a named reviewer or use the documented provisional model route")
    gate = pore_model_gate(model, [float(site.occ) for site in small.sites], [str(site.disorder_group) for site in small.sites])
    if not gate.eligible:
        raise SystemExit("host model provenance/guest gate rejected input: " + "; ".join(gate.reasons))
    host = HardSphereHost(small)

    supplier = Chem.ForwardSDMolSupplier(BytesIO(sdf_path.read_bytes()), removeHs=False)
    groups: dict[str, list[Chem.Mol]] = defaultdict(list)
    for record_id, mol in enumerate(m for m in supplier if m is not None):
        state = mol.GetProp("microstate") if mol.HasProp("microstate") else ""
        if state not in {"neutral_free_base", "protonated_N9", "protonated_N17"}:
            raise SystemExit(f"unexpected UPA microstate: {state!r}")
        mol.SetProp("_V9_sdf_record_id", str(record_id))
        groups[state].append(mol)
    states = ("neutral_free_base", "protonated_N9", "protonated_N17")
    if any(not groups[state] for state in states):
        raise SystemExit("UPA SDF must contain neutral, N9, and N17 microstates")

    rng = np.random.default_rng(args.seed)
    rows = []
    state_results = {}
    best_pose_by_state = {}
    for state in states:
        counts = {scale: 0 for scale in SCALE_FACTORS}
        best = {scale: None for scale in SCALE_FACTORS}
        state_conformers = groups[state]
        for trial in range(args.trials_per_state):
            mol = state_conformers[int(rng.integers(0, len(state_conformers)))]
            xyz = np.asarray(mol.GetConformer().GetPositions(), dtype=float)
            xyz -= xyz.mean(axis=0)
            symbols = [atom.GetSymbol() for atom in mol.GetAtoms()]
            missing = sorted(set(symbols) - GUEST_RADII_A.keys())
            if missing:
                raise SystemExit(f"guest radii missing for {missing}")
            guest_radii = np.asarray([GUEST_RADII_A[symbol] for symbol in symbols])
            quaternion, rotation = unit_quaternion(rng)
            center_frac = rng.random(3)
            guest_xyz = xyz @ rotation.T + host.center_cart(center_frac)
            row = {
                "trial_id": f"{state}_{trial:05d}", "microstate": state,
                "sdf_record_id_zero_based": mol.GetProp("_V9_sdf_record_id"),
                "delta_energy_within_microstate_kcal_mol": mol.GetProp("delta_energy_kcal_mol_within_state") if mol.HasProp("delta_energy_kcal_mol_within_state") else "",
                "center_fractional_x": float(center_frac[0]), "center_fractional_y": float(center_frac[1]), "center_fractional_z": float(center_frac[2]),
                "orientation_quaternion_xyzw": ";".join(f"{x:.10g}" for x in quaternion),
                "seed": args.seed,
            }
            for scale in SCALE_FACTORS:
                gap, clear = host.minimum_surface_gap(guest_xyz, guest_radii, scale)
                counts[scale] += int(clear)
                row[f"vdw_scale_{scale:.2f}_static_pose_no_clash"] = clear
                row[f"vdw_scale_{scale:.2f}_minimum_surface_gap_A"] = gap
                candidate = {
                    "clearance_A": gap, "center_fractional": center_frac.tolist(),
                    "orientation_quaternion_xyzw": quaternion.tolist(),
                    "sdf_record_id_zero_based": int(mol.GetProp("_V9_sdf_record_id")),
                    "trial_id": row["trial_id"], "no_clash": clear,
                }
                if best[scale] is None or gap > best[scale]["clearance_A"]:
                    best[scale] = candidate
            rows.append(row)
        state_results[state] = {
            "retained_conformers": len(state_conformers), "random_static_poses": args.trials_per_state,
            "no_clash_counts": {f"vdw_scale_{s:.2f}": counts[s] for s in SCALE_FACTORS},
            "sampling_fraction_only_not_probability": {f"vdw_scale_{s:.2f}": counts[s] / args.trials_per_state for s in SCALE_FACTORS},
            "best_sampled_pose_by_radius_scale": {f"vdw_scale_{s:.2f}": best[s] for s in SCALE_FACTORS},
            "path_test_at_scale_1p00": None,
        }
        best_pose_by_state[state] = best[1.0]

    # Fixed-orientation translation graph; a periodic path cannot establish entry from an external crystal surface.
    for state in states:
        best = best_pose_by_state[state]
        if not best["no_clash"]:
            path_result = {"status": "NOT_FOUND_UNDER_MODEL_AND_SAMPLING", "reason": "no static 1.00-radius pose in the randomized placement sample", "path": []}
        else:
            mol = next(m for m in groups[state] if m.GetProp("_V9_sdf_record_id") == str(best["sdf_record_id_zero_based"]))
            xyz = np.asarray(mol.GetConformer().GetPositions(), dtype=float)
            xyz -= xyz.mean(axis=0)
            symbols = [atom.GetSymbol() for atom in mol.GetAtoms()]
            radii = np.asarray([GUEST_RADII_A[symbol] for symbol in symbols])
            q = np.asarray(best["orientation_quaternion_xyzw"], dtype=float)
            x, y, z, w = q
            rotation = np.asarray([
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
            ])
            path_result = path_for_state(host, xyz, radii, rotation, 1.0)
        state_results[state]["path_test_at_scale_1p00"] = path_result
        best = best_pose_by_state[state]
        if best["no_clash"]:
            mol_pose = Chem.Mol(next(m for m in groups[state] if m.GetProp("_V9_sdf_record_id") == str(best["sdf_record_id_zero_based"])) )
            xyz = np.asarray(mol_pose.GetConformer().GetPositions(), dtype=float)
            xyz -= xyz.mean(axis=0)
            q = np.asarray(best["orientation_quaternion_xyzw"], dtype=float)
            x, y, z, w = q
            rotation = np.asarray([
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
            ])
            guest_xyz = xyz @ rotation.T + host.center_cart(best["center_fractional"])
            conformer = mol_pose.GetConformer()
            for atom_index, pos in enumerate(guest_xyz):
                conformer.SetAtomPosition(atom_index, tuple(float(v) for v in pos))
            mol_pose.SetProp("V9_host_model_id", model["model_id"])
            mol_pose.SetProp("V9_microstate", state)
            mol_pose.SetProp("V9_pose_status", "STATIC_NO_CLASH_IN_PERIODIC_MODEL")
            mol_pose.SetProp("V9_radius_scale", "1.00")
            mol_pose.SetProp("V9_center_fractional", ";".join(f"{v:.8f}" for v in best["center_fractional"]))
            mol_pose.SetProp("V9_seed", str(args.seed))
            pose_path = outdir / f"best_pose_{state}.sdf"
            pose_path.write_text(Chem.MolToMolBlock(mol_pose) + "$$$$\n", encoding="utf-8")

    outdir.mkdir(parents=True, exist_ok=True)
    with (outdir / "upa_v9_static_pose_trials.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "schema_version": "1.0", "status": "PASS_ALGORITHM_ONLY_PROVISIONAL_HOST_MODEL",
        "model_scope": "MODEL_GEOMETRY_ONLY; periodic framework internal geometry; no external crystal surface model",
        "host_model_id": model["model_id"], "host_cif_sha256": cif_hash,
        "host_source_doi": model["source_doi"], "host_cif_data_block": audit["input"]["data_block"],
        "approval_state": {"chemistry": chemistry.get("status"), "expert": "PENDING" if provisional else "RECORDED", "batch_match": model.get("batch_match_status", "PENDING_BATCH_MATCH"), "candidate_association": model.get("candidate_association", "NOT_ESTABLISHED")},
        "host_cell": audit["unit_cell"], "host_atom_count_conventional_cell": len(small.get_all_unit_cell_sites()),
        "host_radii_A": HOST_RADII_A, "guest_radii_A": GUEST_RADII_A,
        "guest_sdf_path": str(sdf_path), "guest_sdf_sha256": sha256(sdf_path.read_bytes()),
        "random_seed": args.seed, "random_trials_per_microstate": args.trials_per_state,
        "vdw_uniform_radius_sensitivity": list(SCALE_FACTORS), "periodic_image_shell": [-1, 0, 1],
        "triclinic_handling": "Gemmi cell orthogonalize/fractionalize and Cartesian nearest image via a 27-image host shell",
        "path_search": {"grid_shape": list(GRID_SHAPE), "translation_edge_interpolation_max_step_A": 0.5, "orientation": "fixed at the sampled best static-pose orientation; no rotation along path"},
        "rdkit_version": rdBase.rdkitVersion,
        "states": state_results,
        "limitations": [
            "Conformers are existing isolated-molecule MMFF94s minima; solvent, counterions, host flexibility, and host-guest energy are absent.",
            "No comparison of absolute vacuum MMFF energies across microstates is made.",
            "Static pose counts are finite sampler counts, not adsorption or entry probabilities.",
            "A periodic path only tests an internal route in this periodic model; no finite crystal face or external pore-mouth entry was modeled.",
            "A found path is GEOMETRIC_PATH_IN_MODEL only; a missing path is NOT_FOUND_UNDER_MODEL_AND_SAMPLING.",
            "No project material batch, real loading, diffusion coefficient, release rate, safety, or in-vivo behavior is inferred.",
        ],
    }
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "upa_v9_geometry_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": summary["status"], "host_model_id": model["model_id"], "states": {s: {"hits": state_results[s]["no_clash_counts"], "path_status": state_results[s]["path_test_at_scale_1p00"]["status"]} for s in states}}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
