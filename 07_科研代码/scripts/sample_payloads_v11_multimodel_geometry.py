#!/usr/bin/env python3
"""V11 multi-payload hard-sphere placement and orientation-aware path screen.

Extends the V10 UPA screen to the Phase 11 candidate payload states. The host
models are the same Yang 2021 pristine MOF-808 periodic models that passed the
V10 chemistry gate. Results are finite-resolution rigid geometry only: no
adsorption energy, no diffusion, no loading, no external-surface entry.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
import warnings
from datetime import datetime
from io import BytesIO
from itertools import product
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path[:0] = [str(LOCAL), str(ROOT / "07_科研代码" / "scripts"), str(ROOT / "07_科研代码" / "src")]

import gemmi
import numpy as np
from rdkit import Chem, rdBase
from scipy.spatial.transform import Rotation

from deep_cif_audit import audit_cif
from mof_ibd.configuration_space import configuration_space_path
from mof_ibd.structure_import import select_coordinate_block
from sample_upa_v9_periodic_geometry import (
    GUEST_RADII_A, HOST_RADII_A, HardSphereHost, sha256, unit_quaternion,
)

AUDIT_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V10_Yang_18模型化学审计"
RECORD_DIR = ROOT / "07_科研代码" / "logs" / "V10_model_records"
PAYLOAD_DIR = ROOT / "03_UPA分子研究" / "候选活性小分子库" / "SDF"
DEFAULT_MODELS = ("I", "II", "V", "VIII", "XI", "XV", "XVI")
DEFAULT_SEED = 20261124
RADIUS_SCALES = (0.90, 1.00, 1.10)

SELECTION_REASONS = {
    "I": "mu2-formate baseline with no pore-water guest",
    "II": "mixed Table S1 formate/end-group class",
    "V": "mu2-formate with terminal aqua/hydroxo chemistry and no pore-water guest",
    "VIII": "kappa2-formate class and highest high-sampling Df among eligible models",
    "XI": "mu2-formate with retained pore-water guest",
    "XV": "kappa1-formate plus terminal aqua chemistry",
    "XVI": "aqua/hydroxo plus retained pore-water class and lowest high-sampling AV among eligible models",
}


def now_sg() -> str:
    return datetime.now(ZoneInfo("Asia/Singapore")).isoformat(timespec="seconds")


def load_orientations() -> tuple[np.ndarray, list[list[int]], dict]:
    source_rotations = Rotation.create_group("T")
    identity_index = int(np.argmin(source_rotations.magnitude()))
    order = [identity_index] + [i for i in range(len(source_rotations)) if i != identity_index]
    rotations = Rotation.from_quat(source_rotations.as_quat()[order])
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Gimbal lock detected.*", category=UserWarning)
        eulers = rotations.as_euler("xyz", degrees=True)
    neighbors: list[list[int]] = []
    for i in range(len(rotations)):
        row = []
        for j in range(len(rotations)):
            if i == j:
                continue
            angle = (rotations[i].inv() * rotations[j]).magnitude() * 180 / math.pi
            if angle <= 120.0001:
                row.append(j)
        neighbors.append(row)
    seen = {0}
    pending = [0]
    while pending:
        for j in neighbors[pending.pop()]:
            if j not in seen:
                seen.add(j)
                pending.append(j)
    if len(seen) != len(rotations):
        raise RuntimeError("orientation neighbor graph is disconnected")
    return eulers, neighbors, {"group": "tetrahedral proper rotations", "count": len(rotations),
                               "max_declared_neighbor_angle_deg": 120.0}


def read_payload_states(sdf_paths: list[Path]) -> dict[tuple[str, str], list[Chem.Mol]]:
    groups: dict[tuple[str, str], list[Chem.Mol]] = {}
    for path in sdf_paths:
        supplier = Chem.ForwardSDMolSupplier(BytesIO(path.read_bytes()), removeHs=False)
        for record_id, mol in enumerate(m for m in supplier if m is not None):
            payload_id = mol.GetProp("payload_id")
            state = mol.GetProp("microstate")
            if sum(atom.GetAtomicNum() == 1 for atom in mol.GetAtoms()) == 0:
                raise ValueError(f"{path.name} record {record_id} has no explicit hydrogens")
            converged = mol.GetProp("minimization_converged") if mol.HasProp("minimization_converged") else "false"
            if converged.lower() != "true":
                raise ValueError(f"{path.name} record {record_id} is not a converged MMFF94s minimum")
            mol.SetProp("_record_id", f"{payload_id}|{state}|{record_id}")
            groups.setdefault((payload_id, state), []).append(mol)
    return groups


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="+", default=list(DEFAULT_MODELS))
    parser.add_argument("--trials-per-state", type=int, default=150)
    parser.add_argument("--grid", type=int, default=8)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--sdf", nargs="+", default=[
        "mesalamine_neutral_acid_conformers.sdf", "mesalamine_carboxylate_anion_conformers.sdf",
        "budesonide_neutral_conformers.sdf", "curcumin_neutral_conformers.sdf",
        "berberine_quaternary_cation_conformers.sdf", "quercetin_neutral_conformers.sdf",
        "quercetin_7_phenolate_anion_conformers.sdf", "resveratrol_neutral_conformers.sdf",
    ])
    parser.add_argument("--outdir", type=Path,
                        default=ROOT / "05_载药计算" / "多候选载荷筛选" / "V11_MOF808多载荷几何_run01")
    args = parser.parse_args()
    if args.trials_per_state < 1 or args.grid < 4:
        raise SystemExit("--trials-per-state must be positive and --grid at least 4")
    outdir = args.outdir.resolve()
    if outdir.exists() and any(outdir.iterdir()):
        raise SystemExit(f"refusing to overwrite non-empty output directory: {outdir}")
    outdir.mkdir(parents=True, exist_ok=True)

    sdf_paths = [PAYLOAD_DIR / name for name in args.sdf]
    missing = [str(p) for p in sdf_paths if not p.exists()]
    if missing:
        raise FileNotFoundError(f"missing payload SDF(s): {missing}")
    groups = read_payload_states(sdf_paths)
    orientations, orientation_neighbors, orientation_meta = load_orientations()
    payload_order = sorted(groups)

    trial_rows: list[dict] = []
    path_records: list[dict] = []
    model_records: list[dict] = []
    pose_index: list[dict] = []

    for model_index, model_id in enumerate(args.models):
        audit_path = AUDIT_DIR / f"Model_{model_id}_audit.json"
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        if audit.get("status") != "ELIGIBLE_MODEL_POROSITY":
            model_records.append({"model": model_id, "status": "BLOCKED_BY_YANG_V10_CHEMISTRY_GATE",
                                  "blocking_reasons": audit.get("blocking_reasons", [])})
            continue
        record_path = RECORD_DIR / f"Model_{model_id}.json"
        model = json.loads(record_path.read_text(encoding="utf-8"))
        cif_path = Path(audit["source"]["derived_path"])
        if sha256(cif_path.read_bytes()) != model.get("source_cif_sha256"):
            raise ValueError(f"host CIF checksum mismatch for {model_id}")
        doc = gemmi.cif.read_string(cif_path.read_text(encoding="utf-8-sig", errors="replace"))
        block = select_coordinate_block(doc, model.get("data_block_name"))
        small = gemmi.make_small_structure_from_block(block)
        host_sites = list(small.sites)
        host = HardSphereHost(small)
        host_frac = np.asarray([[site.fract.x, site.fract.y, site.fract.z] for site in host_sites], dtype=float)
        host_radii = np.asarray([HOST_RADII_A[site.element.name] for site in host_sites], dtype=float)
        cif_audit = audit_cif(cif_path, model.get("data_block_name"))
        model_seed = int(args.seed + 10_000 * model_index)
        state_summaries: dict[str, dict] = {}
        best_by_state: dict[str, dict] = {}

        for payload_state_index, (payload_id, state) in enumerate(payload_order):
            conformers = groups[(payload_id, state)]
            rng = np.random.default_rng(model_seed + 100 * payload_state_index)
            counts = {scale: 0 for scale in RADIUS_SCALES}
            best = {scale: None for scale in RADIUS_SCALES}
            for trial in range(args.trials_per_state):
                mol = conformers[int(rng.integers(0, len(conformers)))]
                xyz = np.asarray(mol.GetConformer().GetPositions(), dtype=float)
                xyz_centered = xyz - xyz.mean(axis=0)
                elements = [atom.GetSymbol() for atom in mol.GetAtoms()]
                unknown = sorted(set(elements) - GUEST_RADII_A.keys())
                if unknown:
                    raise ValueError(f"guest radii missing for {payload_id}/{state}: {unknown}")
                guest_radii = np.asarray([GUEST_RADII_A[e] for e in elements], dtype=float)
                quaternion, rotation = unit_quaternion(rng)
                center_frac = rng.random(3)
                center = host.center_cart(center_frac)
                guest_xyz = xyz_centered @ rotation.T + center
                row = {"model": model_id, "payload_id": payload_id, "microstate": state,
                       "trial_id": f"{model_id}_{payload_id}_{state}_{trial:05d}",
                       "sdf_record_id": mol.GetProp("_record_id"),
                       "center_fractional_x": float(center_frac[0]),
                       "center_fractional_y": float(center_frac[1]),
                       "center_fractional_z": float(center_frac[2]),
                       "orientation_quaternion_xyzw": ";".join(f"{x:.10g}" for x in quaternion),
                       "seed": model_seed + 100 * payload_state_index}
                for scale in RADIUS_SCALES:
                    gap, clear = host.minimum_surface_gap(guest_xyz, guest_radii, scale)
                    counts[scale] += int(clear)
                    row[f"vdw_scale_{scale:.2f}_no_clash"] = clear
                    row[f"vdw_scale_{scale:.2f}_minimum_surface_gap_A"] = gap
                    candidate = {"clearance_A": gap, "center_fractional": center_frac.tolist(),
                                 "orientation_quaternion_xyzw": quaternion.tolist(),
                                 "rotation_matrix": rotation.tolist(),
                                 "sdf_record_id": mol.GetProp("_record_id"),
                                 "trial_id": row["trial_id"], "no_clash": bool(clear)}
                    if best[scale] is None or gap > best[scale]["clearance_A"]:
                        best[scale] = candidate
                trial_rows.append(row)

            best_scale1 = best[1.0]
            state_summaries[f"{payload_id}|{state}"] = {
                "payload_id": payload_id, "microstate": state,
                "conformer_count_from_SDF": len(conformers),
                "random_pose_trials": args.trials_per_state,
                "no_clash_counts": {f"vdw_scale_{s:.2f}": counts[s] for s in RADIUS_SCALES},
                "sampler_hit_fraction_not_probability": {f"vdw_scale_{s:.2f}": counts[s] / args.trials_per_state for s in RADIUS_SCALES},
                "best_sampled_pose_by_radius_scale": {f"vdw_scale_{s:.2f}": best[s] for s in RADIUS_SCALES},
                "path_results": {},
            }
            best_by_state[f"{payload_id}|{state}"] = best_scale1

            if best_scale1 and best_scale1["no_clash"]:
                selected = next(m for m in conformers if m.GetProp("_record_id") == best_scale1["sdf_record_id"])
                pose_mol = Chem.Mol(selected)
                pose_xyz = np.asarray(pose_mol.GetConformer().GetPositions(), dtype=float)
                pose_xyz -= pose_xyz.mean(axis=0)
                pose_xyz = pose_xyz @ np.asarray(best_scale1["rotation_matrix"]).T + host.center_cart(best_scale1["center_fractional"])
                conformer = pose_mol.GetConformer()
                for atom_i, point in enumerate(pose_xyz):
                    conformer.SetAtomPosition(atom_i, tuple(float(v) for v in point))
                pose_name = f"best_pose_Model_{model_id}_{payload_id}_{state}_scale1p00.sdf"
                pose_mol.SetProp("V11_host_model_id", f"YANG2021_MOF808_PRISTINE_{model_id}")
                pose_mol.SetProp("V11_payload_id", payload_id)
                pose_mol.SetProp("V11_microstate", state)
                pose_mol.SetProp("V11_geometry_status", "STATIC_NO_CLASH_IN_PERIODIC_MODEL")
                (outdir / pose_name).write_text(Chem.MolToMolBlock(pose_mol) + "$$$$\n", encoding="utf-8")
                pose_index.append({"model": model_id, "payload_id": payload_id, "microstate": state,
                                   "path": pose_name, "sha256": sha256((outdir / pose_name).read_bytes())})

        # Periodic internal path checks at scale 1.00 for every payload state.
        for payload_state_index, (payload_id, state) in enumerate(payload_order):
            best = best_by_state[f"{payload_id}|{state}"]
            trial_mol = next(m for m in groups[(payload_id, state)] if m.GetProp("_record_id") == best["sdf_record_id"]) if best else groups[(payload_id, state)][0]
            xyz = np.asarray(trial_mol.GetConformer().GetPositions(), dtype=float)
            xyz -= xyz.mean(axis=0)
            symbols = [atom.GetSymbol() for atom in trial_mol.GetAtoms()]
            guest_radii = np.asarray([GUEST_RADII_A[s] for s in symbols], dtype=float)
            start_fractional = best["center_fractional"] if best else [0.5, 0.5, 0.5]
            target_fractional = [float((start_fractional[0] + 0.5) % 1.0),
                                 float(start_fractional[1]), float(start_fractional[2])]
            if best:
                base_index = np.floor(np.asarray(start_fractional) * args.grid).astype(int)
                start_candidates = []
                for offset in product((-1, 0, 1), repeat=3):
                    index = (base_index + np.asarray(offset, dtype=int)) % args.grid
                    start_candidates.append(((index + 0.5) / args.grid).tolist())
                base_rotation = Rotation.from_matrix(np.asarray(best["rotation_matrix"], dtype=float))
            else:
                start_candidates = [list(start_fractional)]
                base_rotation = Rotation.identity()
            base_orientation_rotations = Rotation.from_euler("xyz", orientations, degrees=True)
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", message="Gimbal lock detected.*", category=UserWarning)
                path_orientation_eulers = (base_rotation * base_orientation_rotations).as_euler("xyz", degrees=True)
            path_result = configuration_space_path(
                guest_xyz_A=xyz,
                guest_radii_A=guest_radii,
                host_fractional=host_frac,
                host_radii_A=host_radii,
                cell=small.cell,
                grid_shape=[args.grid] * 3,
                orientations_euler_deg=path_orientation_eulers.tolist(),
                orientation_neighbors=orientation_neighbors,
                start_fractional=start_fractional,
                target_fractional=target_fractional,
                start_fractional_candidates=start_candidates,
                spatial_edge_check_step_A=0.50,
                angular_edge_check_step_deg=15.0,
                max_states=(args.grid ** 3) * len(orientations),
            )
            record = {"model": model_id, "payload_id": payload_id, "microstate": state,
                      "radius_scale": 1.00, "start_fractional": start_fractional,
                      "target_fractional": target_fractional,
                      "local_start_candidate_count": len(start_candidates),
                      "status": path_result["status"], "pose_checks": path_result.get("pose_checks"),
                      "edge_checks": path_result.get("edge_checks"), "grid_shape": path_result.get("grid_shape"),
                      "orientation_count": path_result.get("orientation_count"),
                      "path_step_count": len(path_result.get("path", [])),
                      "sampling_limitations": path_result.get("sampling_limitations", "")}
            path_records.append(record)
            state_summaries[f"{payload_id}|{state}"]["path_results"]["radius_scale_1.00"] = {
                "status": record["status"], "path_step_count": record["path_step_count"],
                "pose_checks": record["pose_checks"], "edge_checks": record["edge_checks"],
            }

        model_records.append({
            "model": model_id, "status": "MODEL_ONLY_GEOMETRY_COMPLETE",
            "representative_selection_reason": SELECTION_REASONS.get(model_id, "chemistry-stratified coverage"),
            "source_cif_sha256": model["source_cif_sha256"], "data_block_name": cif_audit["input"]["data_block"],
            "source_formula": audit["composition"]["actual_atom_counts"],
            "pore_water_count_retained": audit["node_chemistry"]["unbound_H2O_guest_count_diagnostic"],
            "endpoint_model_from_Table_S1": model["node_terminal_groups"],
            "host_site_count": len(host_sites), "host_cell": cif_audit["unit_cell"],
            "seed": model_seed, "states": state_summaries,
            "external_surface_entry_tested": False, "sample_level_evidence": "NO",
        })

    trial_csv = outdir / "V11_payload_static_pose_trials.csv"
    if trial_rows:
        with trial_csv.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(trial_rows[0]))
            writer.writeheader()
            writer.writerows(trial_rows)
    summary = {
        "schema_version": "1.0", "created_at_sg": now_sg(),
        "status": "PASS_MODEL_GEOMETRY_ONLY" if model_records else "NO_ELIGIBLE_MODEL_RUN",
        "models_requested": list(args.models),
        "payload_states": [f"{p}|{s}" for p, s in payload_order],
        "payload_SDF": [{"file": p.name, "sha256": sha256(p.read_bytes()), "bytes": p.stat().st_size} for p in sdf_paths],
        "host_radii_A": HOST_RADII_A, "guest_radii_A": GUEST_RADII_A,
        "static_sampling": {"trials_per_payload_state_per_model": args.trials_per_state,
                            "pose_and_conformer_selection": "uniform random from retained SDF conformers and random unit quaternion; no Boltzmann weighting",
                            "radius_scales": list(RADIUS_SCALES), "periodic_host_image_shell": [-1, 0, 1]},
        "path_sampling": {"grid_shape": [args.grid] * 3, "orientation_sampling": orientation_meta,
                          "spatial_edge_check_step_A": 0.50, "angular_edge_check_step_deg": 15.0,
                          "radius_scale": 1.00,
                          "target_definition": "periodic internal half-cell translation along fractional a from the best sampled pocket center; not surface entry"},
        "models": model_records, "path_records": path_records, "saved_best_pose_files": pose_index,
        "trial_csv": trial_csv.name if trial_csv.exists() else None,
        "rdkit_version": rdBase.rdkitVersion,
        "limitations": [
            "Payload conformers are isolated-molecule MMFF94s minima; no host-guest force field, charge model, or binding energy is computed.",
            "Random pose hit fractions depend on the sampler and are not loading or entry probabilities.",
            "The periodic path is a finite-resolution hard-sphere route inside a source cell; a missing route is sampling-limited.",
            "No finite crystal face, external solution, solvent, framework relaxation, or node/ligand motion is modelled.",
            "Microstate labels are structural hypotheses, not measured solution speciation.",
            "Sample-level evidence remains NO; no actual loading, release, stability, safety, or in-vivo result is inferred.",
        ],
    }
    (outdir / "V11_multi_payload_geometry.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": summary["status"], "models": [m["model"] for m in model_records],
                      "payload_states": len(payload_order), "paths": len(path_records),
                      "path_status_counts": {s: sum(p["status"] == s for p in path_records)
                                             for s in sorted({p["status"] for p in path_records})}},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
