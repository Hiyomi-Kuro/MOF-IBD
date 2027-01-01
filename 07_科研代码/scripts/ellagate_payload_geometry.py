#!/usr/bin/env python3
"""Screen isolated payload conformers for approximate cylindrical envelopes.

This is a fixed-axis projection screen. It does not model a MOF, hydration,
diffusion, adsorption, or drug loading. Existing source SDFs are read only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码/environments/python-3.12.10-site-packages"))

import numpy as np
from rdkit import Chem, rdBase
from scipy.optimize import minimize
import scipy

RADII = {"H": 1.20, "C": 1.70, "N": 1.55, "O": 1.52, "F": 1.47,
         "S": 1.80, "Cl": 1.75}
SOURCE_DIR = ROOT / "03_UPA分子研究/候选活性小分子库/SDF"
INPUTS = (
    "mesalamine_neutral_acid_conformers.sdf",
    "mesalamine_carboxylate_anion_conformers.sdf",
    "budesonide_neutral_conformers.sdf",
    "berberine_quaternary_cation_conformers.sdf",
    "quercetin_neutral_conformers.sdf",
    "quercetin_7_phenolate_anion_conformers.sdf",
    "curcumin_neutral_conformers.sdf",
    "resveratrol_neutral_conformers.sdf",
)
DEFAULT_OUT = ROOT / "05_载药计算/鞣花酸MOF_载荷几何初筛"


def enclosing_disk(points: np.ndarray, radii: np.ndarray) -> float:
    """Radius of the smallest disk containing the supplied atom disks."""
    center = points.mean(axis=0)
    radius = float(np.max(np.linalg.norm(points - center, axis=1) + radii))

    def constraints(x: np.ndarray) -> np.ndarray:
        return x[2] - np.linalg.norm(points - x[:2], axis=1) - radii

    def jacobian(x: np.ndarray) -> np.ndarray:
        delta = points - x[:2]
        norm = np.linalg.norm(delta, axis=1)
        unit = delta / np.maximum(norm[:, None], 1e-14)
        return np.column_stack((unit, np.ones(len(points))))

    result = minimize(lambda x: x[2], [*center, radius],
                      jac=lambda x: np.array([0.0, 0.0, 1.0]),
                      constraints={"type": "ineq", "fun": constraints, "jac": jacobian},
                      bounds=[(None, None), (None, None), (0, None)],
                      method="SLSQP", options={"ftol": 1e-10, "maxiter": 300})
    if not result.success or np.min(constraints(result.x)) < -1e-7:
        raise ValueError(f"Enclosing disk optimization failed: {result.message}")
    return float(result.x[2])


def envelope(mol: Chem.Mol) -> tuple[float, float]:
    """Return axial extent and projected disk diameter for the heavy-atom PCA axis."""
    xyz = np.asarray(mol.GetConformer().GetPositions(), dtype=float)
    atoms = list(mol.GetAtoms())
    radii = np.array([RADII[atom.GetSymbol()] for atom in atoms])
    heavy = np.array([atom.GetAtomicNum() > 1 for atom in atoms])
    if heavy.sum() < 3:
        raise ValueError("At least three heavy atoms are required")
    xyz = xyz - xyz[heavy].mean(axis=0)
    _, _, axes = np.linalg.svd(xyz[heavy], full_matrices=False)
    along = xyz @ axes[0]
    length = float(np.max(along + radii) - np.min(along - radii))
    diameter = 2.0 * enclosing_disk(xyz @ axes[1:].T, radii)
    return length, diameter


def collect() -> tuple[list[dict], list[dict]]:
    rows, sources = [], []
    for name in INPUTS:
        path = SOURCE_DIR / name
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        sources.append({"path": path.relative_to(ROOT).as_posix(), "sha256": digest})
        supplier = Chem.ForwardSDMolSupplier(BytesIO(raw), removeHs=False)
        count = 0
        for index, mol in enumerate(supplier):
            if mol is None or not mol.GetNumConformers():
                raise ValueError(f"Invalid 3D record {index} in {name}")
            if not all(atom.GetSymbol() in RADII for atom in mol.GetAtoms()):
                raise ValueError(f"Unspecified atomic radius in {name}")
            length, diameter = envelope(mol)
            rows.append({"payload_id": mol.GetProp("payload_id"),
                         "microstate": mol.GetProp("microstate"),
                         "formal_charge": Chem.GetFormalCharge(mol),
                         "record_index": index,
                         "pca_axial_extent_A": round(length, 4),
                         "pca_projected_circle_diameter_A": round(diameter, 4),
                         "source_sha256": digest})
            count += 1
        if not count:
            raise ValueError(f"Empty SDF: {name}")
    return rows, sources


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    if args.outdir.exists():
        parser.error("Output directory already exists; choose a new run directory")
    rows, sources = collect()
    args.outdir.mkdir(parents=True, exist_ok=False)
    with (args.outdir / "conformer_envelopes.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    metadata = {
        "evidence_type": "MODEL_ONLY", "rdkit": rdBase.rdkitVersion,
        "numpy": np.__version__, "scipy": scipy.__version__, "sources": sources,
        "radii_A": RADII, "method": "Heavy-atom PCA major axis; all-atom vdW disks projected onto its normal plane; SLSQP minimum enclosing circle",
        "limitations": ["Fixed PCA axis, not globally optimized over orientations",
                        "No host structure, solvent, motion, loading or release modeled"],
    }
    (args.outdir / "method_and_sources.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(rows)} conformer records to {args.outdir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
