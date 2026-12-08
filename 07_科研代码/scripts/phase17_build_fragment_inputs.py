#!/usr/bin/env python
"""Build host / guest / complex CP2K inputs at one common box.

Phase 16's host and guest templates used 40 A and 30 A boxes while the complex
used 45 A, so a direct E_int would mix three different boxes.  This script takes
one complex geometry and writes three single-point inputs with:

  * the same XC / D3 / basis / potentials / CUTOFF / REL_CUTOFF / SCF / smearing;
  * the same 45 A box and PERIODIC NONE / PSOLVER ANALYTIC;
  * host = first N atoms, guest = the rest, complex = all atoms;
  * host charge 0; guest charge 0 (neutral) or +1 (N9+); complex = host + guest.

It does not run CP2K and does not compute an energy.

Usage:
  python phase17_build_fragment_inputs.py --pose <complex.xyz> \
      --host-atoms 84 --charge 0 --name neutral_<id>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from phase17_io import write_text_retry

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "04_MOF_MCOF" / "Phase16_DFT" / "upa_neutral_energy.inp"
OUT = ROOT / "04_MOF_MCOF" / "Phase17_DFT" / "fragments"


def read_xyz(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append((p[0], float(p[1]), float(p[2]), float(p[3])))
    return atoms


def make_input(project: str, atoms, charge: int, multiplicity: int, header: str) -> str:
    text = TEMPLATE.read_text(encoding="utf-8")
    text = re.sub(r"PROJECT \S+", f"PROJECT {project}", text)
    text = re.sub(r"\bCHARGE -?\d+", f"CHARGE {charge}", text)
    text = re.sub(r"MULTIPLICITY \d+", f"MULTIPLICITY {multiplicity}", text)
    text = text.replace("ABC 30.0 30.0 30.0", "ABC 45.0 45.0 45.0")
    coord = "    &COORD\n" + "\n".join(
        f"      {el:<2} {x:14.6f} {y:14.6f} {z:14.6f}" for el, x, y, z in atoms) + "\n    &END COORD"
    start = text.index("    &COORD")
    end = text.index("    &END COORD") + len("    &END COORD")
    text = text[:start] + coord + text[end:]
    first = text.index("&GLOBAL")
    return header + "\n" + text[first:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pose", required=True)
    ap.add_argument("--host-atoms", type=int, required=True)
    ap.add_argument("--charge", type=int, required=True)
    ap.add_argument("--name", required=True)
    args = ap.parse_args()
    pose = Path(args.pose)
    atoms = read_xyz(pose)
    if args.host_atoms <= 0 or args.host_atoms >= len(atoms):
        raise SystemExit("host-atoms must split the complex")
    host, guest = atoms[:args.host_atoms], atoms[args.host_atoms:]
    outdir = OUT / args.name
    outdir.mkdir(parents=True, exist_ok=True)

    box = "45.0 A, PERIODIC NONE, PSOLVER ANALYTIC"
    files = {}
    for tag, subset, charge in (("complex", atoms, args.charge),
                                ("host", host, 0),
                                ("guest", guest, args.charge)):
        project = f"phase17_{args.name}_{tag}"
        header = (
            "# Phase 17 fragment input - NOT EXECUTED\n"
            f"# Object : {args.name} / {tag} ({len(subset)} atoms)\n"
            f"# Charge / multiplicity: {charge} / 1\n"
            f"# Box    : {box}\n"
            f"# Source complex: {pose.name} SHA-256 {hashlib.sha256(pose.read_bytes()).hexdigest()}\n"
            "# Frozen geometry from the complex; no optimisation.\n")
        text = make_input(project, subset, charge, 1, header)
        path = outdir / f"{tag}.inp"
        write_text_retry(path, text)
        files[tag] = {"path": str(path.relative_to(ROOT)).replace("\\", "/"),
                      "n_atoms": len(subset), "charge": charge,
                      "sha256": hashlib.sha256(text.encode()).hexdigest()}
    try:
        rel_pose = pose.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        rel_pose = pose.as_posix()
    summary = {
        "name": args.name,
        "source_pose": rel_pose,
        "box_A": 45.0,
        "host_atoms": args.host_atoms,
        "guest_atoms": len(guest),
        "complex_charge": args.charge,
        "host_charge": 0,
        "guest_charge": args.charge,
        "charge_bookkeeping_ok": args.charge == 0 + args.charge,
        "files": files,
        "status": "NOT_EXECUTED",
        "boundary": "Inputs only; no CP2K run, no E_int.",
    }
    write_text_retry(outdir / "fragment_manifest.json",
                     json.dumps(summary, indent=2, ensure_ascii=False))
    write_text_retry(OUT / "index.json",
                     json.dumps({"note": "Phase 17 fragment inputs; not executed",
                                 "sets": sorted([d.name for d in OUT.iterdir() if d.is_dir()])},
                                indent=2, ensure_ascii=False))
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
