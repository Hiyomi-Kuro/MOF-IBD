#!/usr/bin/env python3
"""V10 multi-model UPA hard-sphere placement and orientation-aware path screen.

All results are finite-resolution rigid geometry in source periodic cells. They
are not adsorption probabilities, free energies, diffusion, or crystal-surface
entry predictions.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
import warnings
from collections import defaultdict
from datetime import datetime
from itertools import product
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path[:0] = [str(LOCAL), str(ROOT / "07_科研代码" / "scripts"), str(ROOT / "07_科研代码" / "src")]

import gemmi
import numpy as np
from rdkit import Chem, rdBase
from rdkit.Chem import rdMolDescriptors
from scipy.spatial.transform import Rotation

from deep_cif_audit import audit_cif
from mof_ibd.configuration_space import configuration_space_path
from mof_ibd.structure_import import select_coordinate_block
from sample_upa_v9_periodic_geometry import (
    GUEST_RADII_A, HOST_RADII_A, HardSphereHost, sha256, unit_quaternion,
)

AUDIT_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V10_Yang_18模型化学审计"
RECORD_DIR = ROOT / "07_科研代码" / "logs" / "V10_model_records"
SDF_PATH = ROOT / "03_UPA分子研究" / "高级构象分析" / "UPA_3_modeled_protomers_low_energy_MMFF94s.sdf"
SDF_META_PATH = ROOT / "03_UPA分子研究" / "高级构象分析" / "UPA_advanced_conformer_results.json"
STATES = ("neutral_free_base", "protonated_N9", "protonated_N17")
RADIUS_SCALES = (0.90, 1.00, 1.10)
PATH_SCALES = (0.90, 1.00, 1.10)
DEFAULT_MODELS = ("I", "II", "V", "VIII", "XI", "XV", "XVI")
DEFAULT_SEED = 2026102501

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
    """Use the 12 proper tetrahedral rotations, connected by <=120 degree steps."""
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
    # Verify the saved graph is connected so the search has a valid rotational route.
    seen = {0}
    pending = [0]
    while pending:
        for j in neighbors[pending.pop()]:
            if j not in seen:
                seen.add(j)
                pending.append(j)
    if len(seen) != len(rotations):
        raise RuntimeError("orientation neighbor graph is disconnected")
    metadata = {"group": "tetrahedral proper rotations", "count": len(rotations),
                "orientation_edges": sum(map(len, neighbors)) // 2,
                "max_declared_neighbor_angle_deg": 120.0,
                "euler_convention": "xyz; converted by scipy Rotation and evaluated by configuration_space.py Rz Ry Rx"}
    return eulers, neighbors, metadata


def sdf_groups(path: Path) -> tuple[dict[str, list[Chem.Mol]], list[dict]]:
    groups: dict[str, list[Chem.Mol]] = defaultdict(list)
    source_metadata = json.loads(SDF_META_PATH.read_text(encoding="utf-8"))
    expected_states = {item["microstate"]: item for item in source_metadata["state_results"]}
    expected_site_indices = {item["name"]: item["atom_index_zero_based"]
                             for item in source_metadata["method"]["protonation_microstates"]}
    supplier = Chem.ForwardSDMolSupplier(BytesIO(path.read_bytes()), removeHs=False)
    record_meta = []
    for record_id, mol in enumerate(m for m in supplier if m is not None):
        state = mol.GetProp("microstate") if mol.HasProp("microstate") else ""
        if state not in STATES:
            raise ValueError(f"unexpected UPA microstate in SDF record {record_id}: {state!r}")
        expected = expected_states[state]
        actual_formula = rdMolDescriptors.CalcMolFormula(mol)
        actual_charge = sum(a.GetFormalCharge() for a in mol.GetAtoms())
        actual_smiles = Chem.MolToSmiles(Chem.RemoveHs(mol), isomericSmiles=True)
        actual_stereo = [(int(idx), str(label)) for idx, label in Chem.FindMolChiralCenters(mol, includeUnassigned=True)]
        expected_stereo = [(int(idx), str(label)) for idx, label in expected["stereocenters"]]
        explicit_h_count = sum(atom.GetAtomicNum() == 1 for atom in mol.GetAtoms())
        if not explicit_h_count:
            raise ValueError(f"UPA SDF record {record_id} has no explicit hydrogen atoms")
        if actual_formula != expected["formula"] or actual_charge != int(expected["formal_charge"]):
            raise ValueError(f"UPA SDF composition/charge mismatch for {state}: {actual_formula}, {actual_charge}")
        if actual_smiles != expected["canonical_isomeric_smiles"] or actual_stereo != expected_stereo:
            raise ValueError(f"UPA stereochemistry mismatch for {state}: {actual_stereo}")
        site_property = mol.GetProp("microstate_N_index_zero_based") if mol.HasProp("microstate_N_index_zero_based") else ""
        expected_site = expected_site_indices[state]
        if site_property != ("" if expected_site is None else str(expected_site)):
            raise ValueError(f"UPA protonation-site index mismatch for {state}: {site_property!r}")
        converged = mol.GetProp("minimization_converged") if mol.HasProp("minimization_converged") else ""
        if converged.lower() != "true":
            raise ValueError(f"UPA conformer did not carry a converged MMFF94s minimization flag: record {record_id}")
        mol.SetProp("_V10_sdf_record_id", str(record_id))
        groups[state].append(mol)
        record_meta.append({
            "record_id_zero_based": record_id, "microstate": state,
            "atom_count_including_h": mol.GetNumAtoms(),
            "explicit_hydrogen_atom_count": explicit_h_count,
            "formal_charge": actual_charge, "formula": actual_formula,
            "isomeric_smiles_without_explicit_H": actual_smiles, "stereocenters_CIP": actual_stereo,
            "protonation_site_atom_index_zero_based": None if site_property == "" else int(site_property),
            "delta_energy_kcal_mol_within_state": mol.GetProp("delta_energy_kcal_mol_within_state") if mol.HasProp("delta_energy_kcal_mol_within_state") else None,
            "MMFF94s_minimization_converged": converged,
            "source_energy_field": "within-state MMFF94s SDF property; not compared across microstates",
        })
    if any(not groups[s] for s in STATES):
        raise ValueError(f"SDF must contain all states {STATES}; observed {sorted(groups)}")
    return groups, record_meta


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="+", default=list(DEFAULT_MODELS), help="Eligible Yang pristine model IDs")
    parser.add_argument("--trials-per-state", type=int, default=200)
    parser.add_argument("--grid", type=int, default=8, help="Equal spatial grid dimensions; 8 matches V9 spatial resolution")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--outdir", type=Path, default=ROOT / "05_载药计算" / "V10_UPA_多模型几何路径")
    args = parser.parse_args()
    if args.trials_per_state < 1 or args.grid < 4:
        raise SystemExit("--trials-per-state must be positive and --grid at least 4")
    outdir = args.outdir.resolve()
    if outdir.exists() and any(outdir.iterdir()):
        raise SystemExit(f"refusing to overwrite non-empty output directory: {outdir}")
    outdir.mkdir(parents=True, exist_ok=True)
    sdf_path = SDF_PATH.resolve()
    source_metadata = json.loads(SDF_META_PATH.read_text(encoding="utf-8"))
    groups, sdf_records = sdf_groups(sdf_path)
    sdf_hash = sha256(sdf_path.read_bytes())
    orientations, orientation_neighbors, orientation_meta = load_orientations()
    state_rows: list[dict] = []
    path_records: list[dict] = []
    model_records: list[dict] = []
    pose_file_index: list[dict] = []

    for model_index, model_id in enumerate(args.models):
        audit_path = AUDIT_DIR / f"Model_{model_id}_audit.json"
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        if audit.get("status") != "ELIGIBLE_MODEL_POROSITY":
            model_records.append({"model": model_id, "status": "BLOCKED_BY_YANG_V10_CHEMISTRY_GATE",
                                  "blocking_reasons": audit.get("blocking_reasons", [])})
            continue
        record_path = RECORD_DIR / f"Model_{model_id}.json"
        if not record_path.exists():
            raise FileNotFoundError(f"Zeo++ model record not yet created for {model_id}: {record_path}")
        model = json.loads(record_path.read_text(encoding="utf-8"))
        cif_path = Path(audit["source"]["derived_path"])
        if sha256(cif_path.read_bytes()) != model.get("source_cif_sha256"):
            raise ValueError(f"host CIF checksum mismatch for {model_id}")
        doc = gemmi.cif.read_string(cif_path.read_text(encoding="utf-8-sig", errors="replace"))
        block = select_coordinate_block(doc, model.get("data_block_name"))
        small = gemmi.make_small_structure_from_block(block)
        host_sites = list(small.sites)
        host_elements = [site.element.name for site in host_sites]
        missing = sorted(set(host_elements) - HOST_RADII_A.keys())
        if missing:
            raise ValueError(f"host radii missing for {model_id}: {missing}")
        host = HardSphereHost(small)
        host_frac = np.asarray([[site.fract.x, site.fract.y, site.fract.z] for site in host_sites], dtype=float)
        host_radii = np.asarray([HOST_RADII_A[site.element.name] for site in host_sites], dtype=float)
        cif_audit = audit_cif(cif_path, model.get("data_block_name"))
        model_seed = int(args.seed + 10_000 * model_index)
        rng = np.random.default_rng(model_seed)
        model_state_summaries: dict[str, dict] = {}
        selected_best: dict[str, dict] = {}

        for state_index, state in enumerate(STATES):
            conformers = groups[state]
            counts = {scale: 0 for scale in RADIUS_SCALES}
            best = {scale: None for scale in RADIUS_SCALES}
            ntrials = args.trials_per_state
            for trial in range(ntrials):
                mol = conformers[int(rng.integers(0, len(conformers)))]
                conformer_id = int(mol.GetProp("_V10_sdf_record_id"))
                xyz = np.asarray(mol.GetConformer().GetPositions(), dtype=float)
                xyz_centered = xyz - xyz.mean(axis=0)
                elements = [a.GetSymbol() for a in mol.GetAtoms()]
                unknown = sorted(set(elements) - GUEST_RADII_A.keys())
                if unknown:
                    raise ValueError(f"UPA radii missing for {state}: {unknown}")
                guest_radii = np.asarray([GUEST_RADII_A[e] for e in elements], dtype=float)
                quaternion, rotation = unit_quaternion(rng)
                center_frac = rng.random(3)
                center = host.center_cart(center_frac)
                guest_xyz = xyz_centered @ rotation.T + center
                row = {
                    "model": model_id, "microstate": state, "trial_id": f"{model_id}_{state}_{trial:05d}",
                    "sdf_record_id_zero_based": conformer_id, "conformer_delta_energy_within_state_kcal_mol": mol.GetProp("delta_energy_kcal_mol_within_state") if mol.HasProp("delta_energy_kcal_mol_within_state") else "",
                    "center_fractional_x": float(center_frac[0]), "center_fractional_y": float(center_frac[1]), "center_fractional_z": float(center_frac[2]),
                    "orientation_quaternion_xyzw": ";".join(f"{x:.10g}" for x in quaternion), "seed": model_seed,
                }
                for scale in RADIUS_SCALES:
                    gap, clear = host.minimum_surface_gap(guest_xyz, guest_radii, scale)
                    counts[scale] += int(clear)
                    row[f"vdw_scale_{scale:.2f}_static_pose_no_clash"] = clear
                    row[f"vdw_scale_{scale:.2f}_minimum_surface_gap_A"] = gap
                    candidate = {"clearance_A": gap, "center_fractional": center_frac.tolist(),
                                 "orientation_quaternion_xyzw": quaternion.tolist(), "rotation_matrix": rotation.tolist(),
                                 "sdf_record_id_zero_based": conformer_id, "trial_id": row["trial_id"], "no_clash": bool(clear)}
                    if best[scale] is None or gap > best[scale]["clearance_A"]:
                        best[scale] = candidate
                state_rows.append(row)

            best_scale1 = best[1.0]
            model_state_summaries[state] = {
                "conformer_count_from_existing_SDF": len(conformers), "random_pose_trials": ntrials,
                "sampler_seed": model_seed, "no_clash_counts": {f"vdw_scale_{s:.2f}": counts[s] for s in RADIUS_SCALES},
                "sampler_hit_fraction_not_probability": {f"vdw_scale_{s:.2f}": counts[s] / ntrials for s in RADIUS_SCALES},
                "best_sampled_pose_by_radius_scale": {f"vdw_scale_{s:.2f}": best[s] for s in RADIUS_SCALES},
                "path_results": {},
            }
            selected_best[state] = best_scale1

            # Preserve one representative best sampled pose at scale 1.00.
            if best_scale1 and best_scale1["no_clash"]:
                selected = next(m for m in conformers if int(m.GetProp("_V10_sdf_record_id")) == best_scale1["sdf_record_id_zero_based"])
                pose_mol = Chem.Mol(selected)
                pose_xyz = np.asarray(pose_mol.GetConformer().GetPositions(), dtype=float)
                pose_xyz -= pose_xyz.mean(axis=0)
                pose_xyz = pose_xyz @ np.asarray(best_scale1["rotation_matrix"]).T + host.center_cart(best_scale1["center_fractional"])
                conformer = pose_mol.GetConformer()
                for atom_i, point in enumerate(pose_xyz):
                    conformer.SetAtomPosition(atom_i, tuple(float(v) for v in point))
                pose_mol.SetProp("V10_host_model_id", f"YANG2021_MOF808_PRISTINE_{model_id}")
                pose_mol.SetProp("V10_microstate", state)
                pose_mol.SetProp("V10_geometry_status", "STATIC_NO_CLASH_IN_PERIODIC_MODEL")
                pose_mol.SetProp("V10_radius_scale", "1.00")
                pose_mol.SetProp("V10_sdf_record_id_zero_based", str(best_scale1["sdf_record_id_zero_based"]))
                pose_mol.SetProp("V10_seed", str(model_seed))
                pose_mol.SetProp("V10_center_fractional", ";".join(f"{v:.8f}" for v in best_scale1["center_fractional"]))
                pose_name = f"best_pose_Model_{model_id}_{state}_scale1p00.sdf"
                property_names = ("V10_host_model_id", "V10_microstate", "V10_geometry_status",
                                  "V10_radius_scale", "V10_sdf_record_id_zero_based",
                                  "V10_seed", "V10_center_fractional")
                property_lines = []
                for name in property_names:
                    property_lines.extend([f">  <{name}>", pose_mol.GetProp(name), ""])
                sdf_record = Chem.MolToMolBlock(pose_mol) + "\n".join(property_lines) + "$$$$\n"
                (outdir / pose_name).write_text(sdf_record, encoding="utf-8")
                pose_file_index.append({"model": model_id, "microstate": state, "path": pose_name,
                                        "sha256": sha256((outdir / pose_name).read_bytes()),
                                        "source_sdf_record_id_zero_based": best_scale1["sdf_record_id_zero_based"]})

        # Orientation-aware periodic internal path checks. All states at 1.00;
        # 0.90 and 1.10 are repeated for the neutral and N17+ states as threshold probes.
        for state_index, state in enumerate(STATES):
            best = selected_best[state]
            trial_mol = next(m for m in groups[state] if int(m.GetProp("_V10_sdf_record_id")) == best["sdf_record_id_zero_based"]) if best else conformers[0]
            xyz = np.asarray(trial_mol.GetConformer().GetPositions(), dtype=float)
            xyz -= xyz.mean(axis=0)
            symbols = [atom.GetSymbol() for atom in trial_mol.GetAtoms()]
            guest_radii = np.asarray([GUEST_RADII_A[s] for s in symbols], dtype=float)
            start_fractional = best["center_fractional"] if best else [0.5, 0.5, 0.5]
            target_fractional = [float((start_fractional[0] + 0.5) % 1.0), float(start_fractional[1]), float(start_fractional[2])]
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
            scales = [1.0] + ([0.90, 1.10] if state in {"neutral_free_base", "protonated_N17"} else [])
            for scale in scales:
                path_result = configuration_space_path(
                    guest_xyz_A=xyz,
                    guest_radii_A=guest_radii * scale,
                    host_fractional=host_frac,
                    host_radii_A=host_radii * scale,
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
                path_record = {"model": model_id, "microstate": state, "radius_scale": scale,
                               "seed_for_conformer_selection": model_seed, "sdf_record_id_zero_based": best["sdf_record_id_zero_based"] if best else int(trial_mol.GetProp("_V10_sdf_record_id")),
                               "start_fractional": start_fractional, "target_fractional": target_fractional,
                               "local_start_candidate_count": len(start_candidates),
                               "path_orientations_euler_xyz_deg": path_orientation_eulers.tolist(),
                               "status": path_result["status"], "pose_checks": path_result.get("pose_checks"),
                               "edge_checks": path_result.get("edge_checks"), "grid_shape": path_result.get("grid_shape"),
                               "orientation_count": path_result.get("orientation_count"), "path": path_result.get("path", []),
                               "sampling_limitations": path_result.get("sampling_limitations", "No static collision-free sampled start pose was available; see status.")}
                path_records.append(path_record)
                model_state_summaries[state]["path_results"][f"radius_scale_{scale:.2f}"] = {
                    "status": path_record["status"], "path_step_count": len(path_record["path"]),
                    "pose_checks": path_record["pose_checks"], "edge_checks": path_record["edge_checks"],
                }

        model_records.append({
            "model": model_id, "status": "MODEL_ONLY_GEOMETRY_COMPLETE",
            "representative_selection_reason": SELECTION_REASONS.get(model_id, "chemistry-stratified geometry range coverage"),
            "source_cif_sha256": model["source_cif_sha256"], "data_block_name": cif_audit["input"]["data_block"],
            "source_formula": audit["composition"]["actual_atom_counts"],
            "pore_water_count_retained": audit["node_chemistry"]["unbound_H2O_guest_count_diagnostic"],
            "endpoint_model_from_Table_S1": model["node_terminal_groups"],
            "host_site_count": len(host_sites), "host_cell": cif_audit["unit_cell"],
            "seed": model_seed, "states": model_state_summaries,
            "external_surface_entry_tested": False, "sample_level_evidence": "NO",
        })

    trial_csv = outdir / "UPA_v10_static_pose_trials.csv"
    if state_rows:
        with trial_csv.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(state_rows[0]))
            writer.writeheader()
            writer.writerows(state_rows)
    summary = {
        "schema_version": "1.0", "created_at_sg": now_sg(),
        "status": "PASS_MODEL_GEOMETRY_ONLY" if model_records else "NO_ELIGIBLE_MODEL_RUN",
        "models_requested": list(args.models),
        "selection_criteria": "Chemistry-stratified representatives selected after the common high-sampling 1.2 A comparison; includes mixed, kappa1, kappa2, mu2 baseline/guest, bound aqua/hydroxo and the high-tier Df/AV range extremes. Not selected only for largest pore size.",
        "models": model_records,
        "UPA_source_SDF": str(sdf_path), "UPA_source_SDF_sha256": sdf_hash,
        "UPA_source_conformer_generation": {
            "metadata_path": str(SDF_META_PATH.resolve()), "metadata_sha256": sha256(SDF_META_PATH.read_bytes()),
            "embedding": source_metadata["method"]["embedding"],
            "optimization": source_metadata["method"]["optimization"],
            "requested_conformers_per_state": source_metadata["method"]["requested_conformers_per_state"],
            "within_state_energy_window_kcal_mol": source_metadata["method"]["within_state_energy_window_kcal_mol"],
            "random_seed_base": source_metadata["method"]["random_seed_base"],
            "protonation_microstates": source_metadata["method"]["protonation_microstates"],
            "structural_validation": "SDF formula, formal charge, explicit H count, CIP stereocenters, protonation atom index and MMFF94s convergence property were checked against the retained source metadata before sampling.",
        },
        "UPA_source_record_summary": sdf_records,
        "host_radii_A": HOST_RADII_A, "guest_radii_A": GUEST_RADII_A,
        "static_sampling": {"trials_per_state_per_model": args.trials_per_state,
                             "pose_and_conformer_selection": "uniform random from retained SDF conformers and random unit quaternion; no Boltzmann weighting",
                             "radius_scales": list(RADIUS_SCALES), "periodic_host_image_shell": [-1, 0, 1]},
        "path_sampling": {"grid_shape": [args.grid] * 3, "orientation_sampling": orientation_meta,
                          "orientations_euler_xyz_deg": orientations.tolist(), "orientation_neighbors": orientation_neighbors,
                          "orientation_anchor": "For each selected conformer, the identity orientation is the sampled best static-pose rotation; remaining orientations are composed with the tetrahedral rotation group.",
                          "spatial_edge_check_step_A": 0.50, "angular_edge_check_step_deg": 15.0,
                          "scales_tested_for_all_states": [1.0], "additional_scales_tested_for_neutral_and_N17": [0.90, 1.10],
                          "target_definition": "Periodic internal half-cell translation along fractional a from selected sampled pocket center; not a surface-entry geometry."},
        "path_records": path_records, "saved_best_pose_files": pose_file_index,
        "trial_csv": trial_csv.name if trial_csv.exists() else None,
        "rdkit_version": rdBase.rdkitVersion,
        "limitations": [
            "UPA conformers are pre-existing isolated-molecule MMFF94s minima from the supplied SDF; no host–guest force field or binding energy is computed.",
            "Random pose hit fractions depend on the chosen sampler and are not loading or entry probabilities.",
            "The orientation-aware path is a finite-resolution hard-sphere route through a periodic source cell; a missing route is sampling-limited.",
            "No finite crystal face, external solution, solvent, framework relaxation, or node/ligand motion was modeled.",
            "UPA microstate labels are structural hypotheses; no pKa or biological-medium population is inferred.",
            "Absolute MMFF energies are not compared between charge microstates.",
            "Sample-level evidence remains NO; no actual loading, release, stability, safety, or in-vivo result is inferred.",
        ],
    }
    (outdir / "UPA_v10_multimodel_geometry.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (outdir / "UPA_v10_periodic_paths.json").open("w", encoding="utf-8") as stream:
        json.dump({"schema_version": "1.0", "path_records": path_records}, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({"status": summary["status"], "models": [m["model"] for m in model_records],
                      "paths": len(path_records), "path_status_counts": {
                          status: sum(p["status"] == status for p in path_records)
                          for status in sorted({p["status"] for p in path_records})}}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
