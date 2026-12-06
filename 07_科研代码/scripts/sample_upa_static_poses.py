#!/usr/bin/env python3
"""Randomized hard-sphere static UPA pose screen in a gated orthorhombic CIF.

This is a geometry demonstration only. It does not estimate adsorption,
diffusion, loading, or free energy. The present V6 run is restricted to the
independent MOF-5 model and must not be interpreted as a project-candidate result.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from collections import defaultdict
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
if LOCAL.exists():
    sys.path.insert(0, str(LOCAL))
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))

import gemmi
import numpy as np
from rdkit import Chem, rdBase

from deep_cif_audit import audit_cif
from mof_ibd.crystal_geometry import pore_model_gate


RADII_CCDC_A = {"H": 1.09, "C": 1.70, "N": 1.55, "O": 1.52, "F": 1.47, "Zn": 1.39}
SCALE_FACTORS = (0.90, 1.00, 1.10)
DEFAULT_SEED = 2026102301


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def unit_quaternion(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Uniform random quaternion (x,y,z,w) and its rotation matrix."""
    u1, u2, u3 = rng.random(3)
    q = np.asarray([
        math.sqrt(1 - u1) * math.sin(2 * math.pi * u2),
        math.sqrt(1 - u1) * math.cos(2 * math.pi * u2),
        math.sqrt(u1) * math.sin(2 * math.pi * u3),
        math.sqrt(u1) * math.cos(2 * math.pi * u3),
    ])
    x, y, z, w = q
    matrix = np.asarray([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])
    return q, matrix


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cif", type=Path, required=True)
    parser.add_argument("--model-record", type=Path, required=True)
    parser.add_argument("--conformers-sdf", type=Path, required=True)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--trials-per-state", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()

    cif_path, record_path, sdf_path = args.cif.resolve(), args.model_record.resolve(), args.conformers_sdf.resolve()
    outdir = args.outdir.resolve()
    if args.trials_per_state < 1:
        raise SystemExit("--trials-per-state must be positive")
    if outdir.exists() and any(outdir.iterdir()):
        raise SystemExit(f"refusing to overwrite a non-empty output directory: {outdir}")

    model = json.loads(record_path.read_text(encoding="utf-8"))
    audit = audit_cif(cif_path)
    if sha256(cif_path) != model.get("source_cif_sha256"):
        raise SystemExit("model record CIF hash does not match the supplied CIF")
    if not audit["pore_calculation_readiness"]["eligible"]:
        raise SystemExit("CIF occupancy/disorder gate rejected this input")
    gate = pore_model_gate(model, [float(s.occ) for s in gemmi.make_small_structure_from_block(
        gemmi.cif.read_file(str(cif_path)).sole_block()).sites],
        [str(s.disorder_group) for s in gemmi.make_small_structure_from_block(
            gemmi.cif.read_file(str(cif_path)).sole_block()).sites])
    if not gate.eligible:
        raise SystemExit("model provenance/guest gate rejected this input: " + "; ".join(gate.reasons))
    if str(model.get("chemistry_connectivity_review", {}).get("status", "")).upper() != "PASS":
        raise SystemExit("independent chemistry/connectivity review must PASS")

    document = gemmi.cif.read_file(str(cif_path))
    structure = gemmi.make_small_structure_from_block(document.sole_block())
    cell = structure.cell
    if any(abs(angle - 90.0) > 1e-5 for angle in (cell.alpha, cell.beta, cell.gamma)):
        raise SystemExit("this placement sampler currently supports orthogonal unit cells only")
    sites = list(structure.get_all_unit_cell_sites())
    host_frac = np.asarray([[s.fract.x, s.fract.y, s.fract.z] for s in sites], dtype=float)
    host_elements = [s.element.name for s in sites]
    unknown_host = sorted(set(host_elements) - RADII_CCDC_A.keys())
    if unknown_host:
        raise SystemExit("missing host CCDC radii: " + ", ".join(unknown_host))
    host_radii = np.asarray([RADII_CCDC_A[s] for s in host_elements], dtype=float)
    basis = np.diag([cell.a, cell.b, cell.c])
    lengths = np.asarray([cell.a, cell.b, cell.c], dtype=float)

    # Read bytes into RDKit to avoid narrow-path issues on Windows for Unicode paths.
    supplier = Chem.ForwardSDMolSupplier(BytesIO(sdf_path.read_bytes()), removeHs=False)
    conformers = [mol for mol in supplier if mol is not None]
    grouped: dict[str, list[Chem.Mol]] = defaultdict(list)
    for sdf_record_id, mol in enumerate(conformers):
        state = mol.GetProp("microstate") if mol.HasProp("microstate") else ""
        if state not in {"neutral_free_base", "protonated_N9", "protonated_N17"}:
            raise SystemExit(f"unexpected or missing UPA microstate in SDF: {state!r}")
        mol.SetProp("_V6_sdf_record_id", str(sdf_record_id))
        grouped[state].append(mol)
    expected_states = ("neutral_free_base", "protonated_N9", "protonated_N17")
    if any(not grouped[state] for state in expected_states):
        raise SystemExit("SDF must include retained conformers for all three modeled states")

    rng = np.random.default_rng(args.seed)
    trial_rows: list[dict[str, object]] = []
    summary: dict[str, dict] = {}
    for state in expected_states:
        accepted = {scale: 0 for scale in SCALE_FACTORS}
        best_clearance = {scale: -float("inf") for scale in SCALE_FACTORS}
        best_pose: dict[float, dict] = {}
        state_conformers = grouped[state]
        for trial in range(args.trials_per_state):
            mol = state_conformers[int(rng.integers(0, len(state_conformers)))]
            conf = mol.GetConformer()
            xyz = np.asarray(conf.GetPositions(), dtype=float)
            xyz -= xyz.mean(axis=0)
            symbols = [atom.GetSymbol() for atom in mol.GetAtoms()]
            missing_guest = sorted(set(symbols) - RADII_CCDC_A.keys())
            if missing_guest:
                raise SystemExit("missing guest CCDC radii: " + ", ".join(missing_guest))
            guest_radii = np.asarray([RADII_CCDC_A[s] for s in symbols], dtype=float)
            q, rotation = unit_quaternion(rng)
            rotated = xyz @ rotation.T
            center_frac = rng.random(3)
            center_cart = center_frac * lengths

            # For a cubic/orthogonal cell, nearest-image fractional deltas are exact.
            host_delta_frac = host_frac - center_frac[None, :]
            host_delta_frac -= np.rint(host_delta_frac)
            host_delta_cart = host_delta_frac @ basis.T
            cutoff = float(np.max(np.linalg.norm(rotated, axis=1)) + np.max(host_radii) + np.max(guest_radii) * 1.10)
            nearby = np.linalg.norm(host_delta_cart, axis=1) <= cutoff
            hd = host_delta_cart[nearby]
            hr = host_radii[nearby]
            distances = np.linalg.norm(rotated[:, None, :] - hd[None, :, :], axis=2)
            radius_sums = guest_radii[:, None] + hr[None, :]
            clearances = {
                scale: float(np.min(distances - scale * radius_sums)) for scale in SCALE_FACTORS
            }
            row: dict[str, object] = {
                "trial_id": f"{state}_{trial:05d}",
                "microstate": state,
                "sdf_record_id_zero_based": mol.GetProp("_V6_sdf_record_id"),
                "delta_energy_kcal_mol_within_state": mol.GetProp("delta_energy_kcal_mol_within_state") if mol.HasProp("delta_energy_kcal_mol_within_state") else "",
                "center_fractional_x": float(center_frac[0]),
                "center_fractional_y": float(center_frac[1]),
                "center_fractional_z": float(center_frac[2]),
                "orientation_quaternion_xyzw": ";".join(f"{v:.10g}" for v in q),
                "seed": args.seed,
            }
            for scale in SCALE_FACTORS:
                key = f"vdw_scale_{scale:.2f}"
                row[f"{key}_minimum_clearance_A"] = clearances[scale]
                row[f"{key}_static_pose_no_clash"] = clearances[scale] >= 0.0
                if clearances[scale] >= 0.0:
                    accepted[scale] += 1
                if clearances[scale] > best_clearance[scale]:
                    best_clearance[scale] = clearances[scale]
                    best_pose[scale] = {
                        "trial_id": row["trial_id"],
                        "minimum_clearance_A": clearances[scale],
                        "center_fractional": center_frac.tolist(),
                        "orientation_quaternion_xyzw": q.tolist(),
                        "sdf_record_id_zero_based": row["sdf_record_id_zero_based"],
                    }
            trial_rows.append(row)
        summary[state] = {
            "available_conformers_from_retained_SDF": len(state_conformers),
            "random_pose_trials": args.trials_per_state,
            "static_pose_hits": {
                f"vdw_scale_{scale:.2f}": accepted[scale] for scale in SCALE_FACTORS
            },
            "hit_fraction_descriptive_only": {
                f"vdw_scale_{scale:.2f}": accepted[scale] / args.trials_per_state for scale in SCALE_FACTORS
            },
            "maximum_clearance_pose": {
                f"vdw_scale_{scale:.2f}": best_pose[scale] for scale in SCALE_FACTORS
            },
            "interpretation": "A clash-free randomized pose is only a static hard-sphere placement in the as-deposited host model; it is not evidence of a connected path, equilibrium occupancy, adsorption, or uptake. No hit is not proof of impossibility because random sampling is finite.",
        }

    outdir.mkdir(parents=True, exist_ok=True)
    with (outdir / "upa_static_pose_trials.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(trial_rows[0]))
        writer.writeheader()
        writer.writerows(trial_rows)
    record = {
        "status": "PASS_GEOMETRY_METHOD_DEMONSTRATION_ONLY",
        "evidence_label": "MODEL_GEOMETRY_ONLY_NOT_PROJECT_CANDIDATE",
        "framework_material": model["material"],
        "model_id": model["model_id"],
        "source_cif": str(cif_path),
        "source_cif_sha256": sha256(cif_path),
        "conformers_sdf": str(sdf_path),
        "conformers_sdf_sha256": sha256(sdf_path),
        "seed": args.seed,
        "trials_per_microstate": args.trials_per_state,
        "host_unit_cell": {"a_A": cell.a, "b_A": cell.b, "c_A": cell.c, "angles_deg": [cell.alpha, cell.beta, cell.gamma]},
        "host_atom_count_in_conventional_cell": len(sites),
        "host_and_guest_vdw_radii_A": RADII_CCDC_A,
        "vdw_uniform_scale_sensitivity": list(SCALE_FACTORS),
        "sampling_method": "uniform random cell-center translation; uniform quaternion orientation; conformer chosen uniformly from the retained within-state 10 kcal/mol SDF set; orthogonal-cell nearest-image hard-sphere clash screening",
        "rdkit_version": rdBase.rdkitVersion,
        "states": summary,
        "limitations": [
            "MOF-5 is an independent software/model-validation framework, not a current TOP3 project candidate.",
            "Conformers are isolated-gas MMFF94s minima; solvent, counterions, protonation equilibria, MOF flexibility, and host-guest interactions are absent.",
            "Randomized poses test static placement only. This script does not compute periodic pathway connectivity or diffusion.",
            "A hit fraction is a sampler statistic, not an adsorption probability, loading, or thermodynamic population.",
            "No results transfer to gamma-CD-K, MOF-808, SBA-15, or any project material batch.",
        ],
    }
    (outdir / "upa_static_pose_summary.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
