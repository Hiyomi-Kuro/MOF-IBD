#!/usr/bin/env python
"""Phase 18 CP2K fragment input builder (complex / host / guest).

Why this exists
---------------
Phase 17's ``phase17_build_fragment_inputs.py`` copied the Phase 16 UPA
template.  That template only defines C/F/H/N/O KINDs, while the host and the
complex contain six Zr atoms.  Every Phase 17 host/complex input therefore
lists ``Zr`` coordinates with no ``&KIND Zr`` block and cannot run.  This
builder defines a KIND for *every element actually present* in each fragment,
using the verified MOLOPT basis / GTH-PBE potential table.

Guarantees
----------
* host and guest are exact, order-preserving subsets of the complex;
* one single translation vector is applied to complex, host and guest;
* the three inputs use identical XC / D3 / basis / potential / CUTOFF /
  REL_CUTOFF / SCF / smearing / box / Poisson settings;
* charge bookkeeping is host(0) + guest(q) = complex(q);
* no CP2K run is launched and no energy is produced.

Usage
-----
  python phase18_build_fragment_inputs.py \\
      --pose 05_载药计算/Phase17_UPA_Zr6_chemical_pose_set/poses/neutral_A_carbonyl_to_mu3OH_c1_h6_r210.xyz \\
      --host-atoms 84 --charge 0 --name neutral_A_carbonyl_c1_h6_r210

The output defaults to ``04_MOF_MCOF/Phase18_DFT/fragments/<name>/``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Verified against BASIS_MOLOPT / BASIS_MOLOPT_UCL / GTH_POTENTIALS in the
# CP2K 2026.2 data directory (see Phase18_CP2K运行时探测.json).
BASIS_FAMILIES = {
    "TZV2P": {
        "H": ("TZV2P-MOLOPT-GTH", "GTH-PBE-q1"),
        "C": ("TZV2P-MOLOPT-GTH", "GTH-PBE-q4"),
        "N": ("TZV2P-MOLOPT-GTH", "GTH-PBE-q5"),
        "O": ("TZV2P-MOLOPT-GTH", "GTH-PBE-q6"),
        "F": ("TZV2P-MOLOPT-GTH", "GTH-PBE-q7"),
        "Zr": ("TZV2P-MOLOPT-SR-GTH", "GTH-PBE-q12"),
    },
    "TZVP": {
        "H": ("TZVP-MOLOPT-GTH", "GTH-PBE-q1"),
        "C": ("TZVP-MOLOPT-GTH", "GTH-PBE-q4"),
        "N": ("TZVP-MOLOPT-GTH", "GTH-PBE-q5"),
        "O": ("TZVP-MOLOPT-GTH", "GTH-PBE-q6"),
        "F": ("TZVP-MOLOPT-GTH", "GTH-PBE-q7"),
        "Zr": ("TZVP-MOLOPT-SR-GTH", "GTH-PBE-q12"),
    },
}
DEFAULT_ELEMENT_ORDER = ("H", "C", "N", "O", "F", "Zr")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def read_xyz(path: Path):
    """Return (comment, [(element, x, y, z), ...]) preserving file order."""
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    if len(lines) < 2 + n:
        raise ValueError(f"{path}: declared {n} atoms but only {len(lines) - 2} present")
    atoms = []
    for line in lines[2:2 + n]:
        parts = line.split()
        if len(parts) < 4:
            raise ValueError(f"{path}: malformed coordinate line: {line!r}")
        atoms.append((parts[0], float(parts[1]), float(parts[2]), float(parts[3])))
    comment = lines[1] if len(lines) > 1 else ""
    return comment, atoms


def formula(atoms) -> str:
    counts = {}
    for el, *_ in atoms:
        counts[el] = counts.get(el, 0) + 1
    order = [e for e in DEFAULT_ELEMENT_ORDER if e in counts]
    order += sorted(e for e in counts if e not in order)
    return "".join(f"{e}{counts[e]}" for e in order)


def translation_to_center(atoms, box: float):
    xs = [a[1] for a in atoms]
    ys = [a[2] for a in atoms]
    zs = [a[3] for a in atoms]
    center = ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, (max(zs) + min(zs)) / 2)
    return tuple(box / 2.0 - c for c in center)


def shift(atoms, vec):
    dx, dy, dz = vec
    return [(el, x + dx, y + dy, z + dz) for el, x, y, z in atoms]


def bbox_margin(atoms, box: float) -> float:
    coords = [c for _, x, y, z in atoms for c in (x, y, z)]
    return min(min(coords), box - max(coords))


def kind_block(element: str, basis: str, potential: str) -> str:
    return (f"    &KIND {element}\n"
            f"      BASIS_SET {basis}\n"
            f"      POTENTIAL {potential}\n"
            f"    &END KIND")


def render_input(*, project: str, atoms, charge: int, multiplicity: int, box: float,
                 cutoff: float, rel_cutoff: float, basis_family: str, smear: str,
                 run_type: str, header: str, max_iter: int = 200,
                 print_mo: bool = False) -> str:
    if basis_family not in BASIS_FAMILIES:
        raise ValueError(f"unknown basis family {basis_family!r}")
    model = BASIS_FAMILIES[basis_family]
    elements = []
    for el, *_ in atoms:
        if el not in model:
            raise ValueError(f"element {el!r} has no verified {basis_family} basis/potential")
        if el not in elements:
            elements.append(el)
    elements = [e for e in DEFAULT_ELEMENT_ORDER if e in elements] + \
               [e for e in elements if e not in DEFAULT_ELEMENT_ORDER]

    scf = ["    &SCF", "      SCF_GUESS ATOMIC", "      EPS_SCF 1.0E-6",
           "      MAX_SCF 100"]
    if smear == "on":
        scf += ["      ADDED_MOS 20", "      &SMEAR ON",
                "        METHOD FERMI_DIRAC", "        ELECTRONIC_TEMPERATURE 300",
                "      &END SMEAR"]
    scf += ["      &OUTER_SCF", "        EPS_SCF 1.0E-6", "        MAX_SCF 10",
            "      &END OUTER_SCF",
            "      &PRINT",
            "        &RESTART OFF",
            "        &END RESTART",
            "      &END PRINT",
            "    &END SCF"]

    coord = "\n".join(f"      {el:<2} {x:14.6f} {y:14.6f} {z:14.6f}"
                      for el, x, y, z in atoms)
    kinds = "\n".join(kind_block(el, *model[el]) for el in elements)

    dft_print = ""
    if print_mo:
        dft_print = (
            "    &PRINT\n"
            "      &MO ON\n"
            "        ENERGIES T\n"
            "        OCCUPATION_NUMBERS T\n"
            "        MO_INDEX_RANGE 65 80\n"
            "        &EACH\n"
            "          QS_SCF 1\n"
            "        &END EACH\n"
            "      &END MO\n"
            "      &MULLIKEN ON\n"
            "      &END MULLIKEN\n"
            "      &LOWDIN ON\n"
            "      &END LOWDIN\n"
            "    &END PRINT\n")

    motion = ""
    if run_type == "GEO_OPT":
        motion = (
            "&MOTION\n"
            "  &GEO_OPT\n"
            "    OPTIMIZER BFGS\n"
            f"    MAX_ITER {max_iter}\n"
            "    MAX_FORCE 4.5E-4\n"
            "  &END GEO_OPT\n"
            "  &PRINT\n"
            "    &TRAJECTORY\n"
            "      &EACH\n"
            "        GEO_OPT 1\n"
            "      &END EACH\n"
            "    &END TRAJECTORY\n"
            "  &END PRINT\n"
            "&END MOTION\n")

    return (
        f"{header}\n"
        "&GLOBAL\n"
        f"  PROJECT {project}\n"
        f"  RUN_TYPE {run_type}\n"
        "  PRINT_LEVEL MEDIUM\n"
        "&END GLOBAL\n"
        "&FORCE_EVAL\n"
        "  METHOD Quickstep\n"
        "  &DFT\n"
        "    BASIS_SET_FILE_NAME BASIS_MOLOPT\n"
        "    BASIS_SET_FILE_NAME BASIS_MOLOPT_UCL\n"
        "    POTENTIAL_FILE_NAME GTH_POTENTIALS\n"
        f"    CHARGE {charge}\n"
        f"    MULTIPLICITY {multiplicity}\n"
        "    &MGRID\n"
        f"      CUTOFF {cutoff:g}\n"
        f"      REL_CUTOFF {rel_cutoff:g}\n"
        "      NGRIDS 4\n"
        "    &END MGRID\n"
        f"{chr(10).join(scf)}\n"
        f"{dft_print}"
        "    &XC\n"
        "      &XC_FUNCTIONAL\n"
        "        &PBE\n"
        "          PARAMETRIZATION PBEsol\n"
        "        &END PBE\n"
        "      &END XC_FUNCTIONAL\n"
        "      &VDW_POTENTIAL\n"
        "        POTENTIAL_TYPE PAIR_POTENTIAL\n"
        "        &PAIR_POTENTIAL\n"
        "          TYPE DFTD3(BJ)\n"
        "          PARAMETER_FILE_NAME dftd3.dat\n"
        "          REFERENCE_FUNCTIONAL PBEsol\n"
        "        &END PAIR_POTENTIAL\n"
        "      &END VDW_POTENTIAL\n"
        "    &END XC\n"
        "    &POISSON\n"
        "      PERIODIC NONE\n"
        "      PSOLVER ANALYTIC\n"
        "    &END POISSON\n"
        "  &END DFT\n"
        "  &SUBSYS\n"
        "    &CELL\n"
        f"      ABC {box:g} {box:g} {box:g}\n"
        "      PERIODIC NONE\n"
        "    &END CELL\n"
        "    &COORD\n"
        f"{coord}\n"
        "    &END COORD\n"
        f"{kinds}\n"
        "  &END SUBSYS\n"
        "&END FORCE_EVAL\n"
        f"{motion}")


def fragment_atoms(atoms, start: int, end: int):
    """Exact slice of the complex; never rebuild coordinates."""
    return atoms[start:end]


def build(pose: Path, host_atoms: int, charge: int, name: str, outdir: Path,
          box: float, cutoff: float, rel_cutoff: float, basis_family: str,
          smear: str, run_type: str, center: bool = True) -> dict:
    comment, atoms = read_xyz(pose)
    if not (0 < host_atoms < len(atoms)):
        raise SystemExit(f"--host-atoms must split the complex (got {host_atoms} of {len(atoms)})")
    if center:
        tvec = translation_to_center(atoms, box)
    else:
        tvec = (0.0, 0.0, 0.0)
    atoms = shift(atoms, tvec)
    margin = bbox_margin(atoms, box)
    if margin < 0.0:
        raise SystemExit(f"translated complex does not fit in the {box:g} A box (margin {margin:.3f})")

    host = fragment_atoms(atoms, 0, host_atoms)
    guest = fragment_atoms(atoms, host_atoms, len(atoms))
    if tuple(host) + tuple(guest) != tuple(atoms):
        raise AssertionError("host/guest split is not an exact partition of the complex")

    outdir.mkdir(parents=True, exist_ok=True)
    source_sha = sha256_file(pose)
    settings = {
        "xc": "PBEsol", "vdw": "DFTD3(BJ)", "reference_functional": "PBEsol",
        "basis_family": basis_family, "cutoff_Ry": cutoff, "rel_cutoff_Ry": rel_cutoff,
        "scf_eps": 1.0e-6, "max_scf": 100, "smear": smear,
        "box_A": box, "periodic": "NONE", "poisson": "ANALYTIC", "run_type": run_type,
    }
    settings_hash = sha256_bytes(json.dumps(settings, sort_keys=True).encode())

    files = {}
    map_rows = []
    for tag, subset, frag_charge in (("complex", atoms, charge),
                                     ("host", host, 0),
                                     ("guest", guest, charge)):
        project = f"phase18_{name}_{tag}"
        header = (
            "# Phase 18 CP2K input - generated by phase18_build_fragment_inputs.py\n"
            f"# Object : {name} / {tag} ({len(subset)} atoms, {formula(subset)})\n"
            f"# Charge / multiplicity: {frag_charge} / 1\n"
            f"# Box    : {box:g} A, PERIODIC NONE, PSOLVER ANALYTIC\n"
            f"# Method : PBEsol-D3(BJ), {basis_family}, CUTOFF {cutoff:g} Ry, "
            f"REL_CUTOFF {rel_cutoff:g} Ry, SMEAR {smear.upper()}\n"
            f"# Source complex: {pose.name} SHA-256 {source_sha}\n"
            f"# Common translation (Angstrom): {tvec[0]:.6f} {tvec[1]:.6f} {tvec[2]:.6f}\n"
            "# Frozen geometry from the complex; single point, no optimisation.\n"
            "# Execution status is recorded in fragment_manifest.json, not here.\n")
        text = render_input(project=project, atoms=subset, charge=frag_charge,
                            multiplicity=1, box=box, cutoff=cutoff, rel_cutoff=rel_cutoff,
                            basis_family=basis_family, smear=smear, run_type=run_type,
                            header=header)
        path = outdir / f"{tag}.inp"
        path.write_text(text, encoding="utf-8", newline="\n")
        files[tag] = {"path": path.name, "n_atoms": len(subset), "formula": formula(subset),
                      "charge": frag_charge, "multiplicity": 1,
                      "sha256": sha256_bytes(text.encode())}
        base = 0 if tag != "guest" else host_atoms
        for local_i, (el, x, y, z) in enumerate(subset):
            map_rows.append({
                "complex_index_1based": (base + local_i + 1) if tag != "complex" else local_i + 1,
                "element": el, "fragment": tag, "fragment_index_1based": local_i + 1,
                "x": f"{x:.6f}", "y": f"{y:.6f}", "z": f"{z:.6f}",
            })

    map_path = outdir / "atom_map.csv"
    with map_path.open("w", encoding="utf-8", newline="") as fh:
        fields = ["complex_index_1based", "element", "fragment",
                  "fragment_index_1based", "x", "y", "z"]
        fh.write(",".join(fields) + "\n")
        for row in map_rows:
            fh.write(",".join(str(row[k]) for k in fields) + "\n")

    manifest = {
        "phase": 18,
        "name": name,
        "source_pose": str(pose.relative_to(ROOT)).replace("\\", "/")
        if pose.is_relative_to(ROOT) else str(pose),
        "source_xyz_sha256": source_sha,
        "source_comment": comment,
        "host_atoms": len(host),
        "guest_atoms": len(guest),
        "complex_atoms": len(atoms),
        "complex_formula": formula(atoms),
        "host_formula": formula(host),
        "guest_formula": formula(guest),
        "translation_A": [round(v, 6) for v in tvec],
        "box_margin_A": round(margin, 6),
        "charge_complex": charge,
        "charge_host": 0,
        "charge_guest": charge,
        "charge_bookkeeping_ok": charge == 0 + charge,
        "multiplicity": 1,
        "settings": settings,
        "settings_sha256": settings_hash,
        "files": files,
        "atom_map": {"path": "atom_map.csv", "sha256": sha256_file(map_path)},
        "execution": "NOT_EXECUTED",
        "boundary": "Inputs only; no CP2K run, no E_int, no deformation energy.",
    }
    (outdir / "fragment_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pose", required=True, help="complex XYZ (relative to project root or absolute)")
    ap.add_argument("--host-atoms", type=int, required=True)
    ap.add_argument("--charge", type=int, required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--outdir", default="04_MOF_MCOF/Phase18_DFT/fragments")
    ap.add_argument("--box", type=float, default=45.0)
    ap.add_argument("--cutoff", type=float, default=250.0)
    ap.add_argument("--rel-cutoff", type=float, default=80.0)
    ap.add_argument("--basis", choices=sorted(BASIS_FAMILIES), default="TZV2P")
    ap.add_argument("--smear", choices=("off", "on"), default="off")
    ap.add_argument("--run-type", choices=("ENERGY", "GEO_OPT"), default="ENERGY")
    ap.add_argument("--no-center", action="store_true")
    args = ap.parse_args(argv)

    pose = Path(args.pose)
    if not pose.is_absolute():
        pose = ROOT / pose
    outdir = Path(args.outdir)
    if not outdir.is_absolute():
        outdir = ROOT / outdir
    manifest = build(pose=pose, host_atoms=args.host_atoms, charge=args.charge,
                     name=args.name, outdir=outdir / args.name, box=args.box,
                     cutoff=args.cutoff, rel_cutoff=args.rel_cutoff,
                     basis_family=args.basis, smear=args.smear,
                     run_type=args.run_type, center=not args.no_center)
    print(json.dumps({k: manifest[k] for k in
                      ("name", "complex_atoms", "host_atoms", "guest_atoms",
                       "charge_complex", "source_xyz_sha256", "settings_sha256")},
                     indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
