#!/usr/bin/env python
"""Phase 20 UPA input builder (feasibility + bounded pre-optimisation).

Phase 19 left the neutral UPA c1 geometry at ``GEO_OPT_PARTIAL``: two completed
geometry steps, SCF converged at the third but the geometry update never
finished.  Phase 20 therefore does **not** trust a restart file that carries no
wave function and re-starts from the last *saved* trajectory frame with a new
PROJECT name.

This module only renders text.  It never runs CP2K.

Subcommands
-----------
``feasibility``  ENERGY_FORCE at 250 Ry / 30 A on the saved geometry
``preopt``       bounded GEO_OPT at 250 Ry (PREOPT_ONLY, MAX_FORCE kept strict)

Both write a manifest with the input SHA-256, the source trajectory SHA-256 and
the atom-order audit against the GAFF2 prmtop.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import phase19_cp2k_inputs as core

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TRAJ = ("03_UPA分子研究/Phase19_UPA_QM/geo_opt/"
                "phase19_upa_neutral_c1_geo_opt-pos-1.xyz")
DEFAULT_PRMTOP = "03_UPA分子研究/Phase15_UPA_ForceField/neutral/UPA_neutral.prmtop"
Z_TO_ELEMENT = {1: "H", 6: "C", 7: "N", 8: "O", 9: "F", 40: "Zr"}


def last_frame(path: Path):
    """Return (comment, atoms) of the last XYZ frame in a CP2K trajectory."""
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    frames, i = [], 0
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        try:
            n = int(lines[i].split()[0])
        except ValueError:
            i += 1
            continue
        comment = lines[i + 1] if i + 1 < len(lines) else ""
        atoms = []
        for line in lines[i + 2:i + 2 + n]:
            p = line.split()
            atoms.append((p[0], float(p[1]), float(p[2]), float(p[3])))
        frames.append((comment, atoms))
        i += 2 + n
    if not frames:
        raise ValueError(f"{path}: no XYZ frame")
    return frames[-1]


def prmtop_elements(path: Path):
    import re
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    m = re.search(r"%FLAG ATOMIC_NUMBER\s*\n%FORMAT\([^)]*\)\s*\n(.*?)(?=%FLAG|\Z)",
                  text, re.S)
    if not m:
        raise ValueError(f"{path}: no ATOMIC_NUMBER")
    return [int(v) for v in m.group(1).split()]


def audit_order(atoms, prmtop: Path):
    z = prmtop_elements(prmtop)
    if len(z) != len(atoms):
        raise SystemExit(f"atom count mismatch: xyz {len(atoms)} vs prmtop {len(z)}")
    for i, (el, *_) in enumerate(atoms):
        want = Z_TO_ELEMENT.get(z[i])
        if want and el != want:
            raise SystemExit(f"atom {i + 1}: xyz {el} vs prmtop {want}")
    return True


def parse_restart(path: Path) -> dict:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    import re
    coord = re.search(r"&COORD\n(.*?)&END COORD", text, re.S)
    atoms = []
    if coord:
        for line in coord.group(1).strip().splitlines():
            p = line.split()
            if len(p) >= 4:
                atoms.append((p[0], float(p[1]), float(p[2]), float(p[3])))
    rec = {
        "path": str(path.relative_to(ROOT)).replace("\\", "/"),
        "sha256": core.sha256_text(path.read_text(encoding="utf-8", errors="replace")),
        "bytes": path.stat().st_size,
        "n_atoms": len(atoms),
        "has_wavefunction": ("&WFN" in text or "-RESTART.wfn" in text
                             or "RESTART_FILE_NAME" in text),
        "restart_print_enabled": bool(re.search(r"&RESTART\s*\n\s*(?!OFF)", text)),
        "charge": None, "multiplicity": None, "run_type": None,
        "step_start_val": None, "coords": atoms,
    }
    for key, pat in (("charge", r"^\s*CHARGE\s+(-?\d+)"),
                     ("multiplicity", r"^\s*MULTIPLICITY\s+(\d+)"),
                     ("run_type", r"RUN_TYPE\s+(\S+)"),
                     ("step_start_val", r"STEP_START_VAL\s+(\d+)")):
        m = re.search(pat, text, re.MULTILINE)
        if m:
            rec[key] = m.group(1)
    return rec


def build_common(atoms, box, recenter=True):
    """Optionally centre the geometry in the box.

    ``--no-recenter`` keeps the exact CP2K trajectory coordinates so the 250 Ry
    forces and the Phase 19 300 Ry forces are evaluated on the *same* geometry
    (re-centring would move every atom by ~0.014 A, which is enough to change a
    gradient comparison).
    """
    if not recenter:
        return list(atoms), (0.0, 0.0, 0.0)
    shift = core.translation_to_center(atoms, box)
    return core.shift(atoms, shift), shift


def cmd_feasibility(args):
    comment, atoms = last_frame(ROOT / args.trajectory)
    audit_order(atoms, ROOT / args.prmtop)
    centred, shift = build_common(atoms, args.box, recenter=not args.no_recenter)
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    project = "phase20_upa_neutral_c1_ef250"
    header = (
        "# Phase 20 UPA neutral c1 - 250 Ry ENERGY_FORCE feasibility test\n"
        "# Generator: phase20_build_upa_inputs.py feasibility\n"
        f"# Source trajectory: {args.trajectory}\n"
        f"# Source frame    : last saved frame ({comment.strip()})\n"
        f"# Common translation (Angstrom): {' '.join(f'{v:.6f}' for v in shift)}\n"
        "# Purpose: measure real atomic forces, wall time and peak RSS at 250 Ry\n"
        "#          before spending 300 Ry time again.  NOT a production energy.\n")
    text = core.render(project=project, atoms=centred, charge=0, multiplicity=1,
                       box=args.box, cutoff=250.0, rel_cutoff=80.0,
                       basis_family="TZV2P", run_type="ENERGY_FORCE",
                       psolver="ANALYTIC", header=header)
    name = "upa_neutral_c1_ef250"
    sha = core.write_input(outdir / f"{name}.inp", text)
    row = {
        "case": "feasibility_ef250", "state": "neutral", "charge": 0, "multiplicity": 1,
        "run_type": "ENERGY_FORCE", "cutoff_Ry": 250.0, "box_A": args.box,
        "psolver": "ANALYTIC", "basis": "TZV2P-MOLOPT-GTH", "functional": "PBEsol-D3(BJ)",
        "input": str((outdir / f"{name}.inp").relative_to(ROOT)).replace("\\", "/"),
        "input_sha256": sha,
        "source_trajectory": args.trajectory,
        "source_trajectory_sha256": core.sha256_text(
            (ROOT / args.trajectory).read_text(encoding="utf-8", errors="replace")),
        "n_atoms": len(centred),
        "translation_A": " ".join(f"{v:.6f}" for v in shift),
    }
    with (outdir / "manifest_feasibility.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(row))
        w.writeheader(); w.writerow(row)
    print(json.dumps(row, indent=2, ensure_ascii=False))
    return 0


def cmd_preopt(args):
    comment, atoms = last_frame(ROOT / args.trajectory)
    audit_order(atoms, ROOT / args.prmtop)
    centred, shift = build_common(atoms, args.box, recenter=not args.no_recenter)
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    project = "phase20_upa_neutral_c1_preopt250"
    header = (
        "# Phase 20 UPA neutral c1 - bounded 250 Ry geometry optimisation\n"
        "# Generator: phase20_build_upa_inputs.py preopt\n"
        f"# Source trajectory: {args.trajectory}\n"
        f"# Source frame    : last saved frame ({comment.strip()})\n"
        f"# Common translation (Angstrom): {' '.join(f'{v:.6f}' for v in shift)}\n"
        f"# Scope: PREOPT_ONLY - MAX_ITER {args.max_iter}; reaching MAX_FORCE does not\n"
        "#        by itself establish 300 Ry production accuracy.\n"
        "# Conventions: PBEsol-D3(BJ), TZV2P-MOLOPT-GTH, ANALYTIC, SMEAR OFF.\n")
    text = core.render(project=project, atoms=centred, charge=0, multiplicity=1,
                       box=args.box, cutoff=250.0, rel_cutoff=80.0,
                       basis_family="TZV2P", run_type="GEO_OPT",
                       psolver="ANALYTIC", header=header,
                       geo_max_iter=args.max_iter, geo_max_force=4.5e-4)
    name = "upa_neutral_c1_preopt250"
    sha = core.write_input(outdir / f"{name}.inp", text)
    row = {
        "case": "preopt_250", "state": "neutral", "charge": 0, "multiplicity": 1,
        "run_type": "GEO_OPT", "cutoff_Ry": 250.0, "box_A": args.box,
        "psolver": "ANALYTIC", "basis": "TZV2P-MOLOPT-GTH", "functional": "PBEsol-D3(BJ)",
        "max_iter": args.max_iter, "max_force": 4.5e-4,
        "input": str((outdir / f"{name}.inp").relative_to(ROOT)).replace("\\", "/"),
        "input_sha256": sha,
        "source_trajectory": args.trajectory,
        "source_trajectory_sha256": core.sha256_text(
            (ROOT / args.trajectory).read_text(encoding="utf-8", errors="replace")),
        "n_atoms": len(centred),
        "translation_A": " ".join(f"{v:.6f}" for v in shift),
    }
    with (outdir / "manifest_preopt.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(row))
        w.writeheader(); w.writerow(row)
    print(json.dumps(row, indent=2, ensure_ascii=False))
    return 0


FORCE_PRINT_BLOCK = ("  &PRINT\n"
                     "    &FORCES ON\n"
                     "    &END FORCES\n"
                     "  &END PRINT\n")


def inject_force_print(text: str) -> str:
    """Add FORCE_EVAL%PRINT%FORCES.

    Phase 19's renderer (``phase19_cp2k_inputs.py``) is frozen by its SHA
    manifest, so the block is injected here instead of editing that file.  Verified
    on CP2K 2026.2 by ``.tmp/runs/2026-12-09/phase20/forcetest``.
    """
    if text.count("&END FORCE_EVAL") != 1:
        raise ValueError("unexpected FORCE_EVAL block count")
    return text.replace("&END FORCE_EVAL", FORCE_PRINT_BLOCK + "&END FORCE_EVAL")


def cmd_force_compare(args):
    """Same geometry, two cutoffs, per-atom forces printed for both."""
    comment, atoms = last_frame(ROOT / args.trajectory)
    audit_order(atoms, ROOT / args.prmtop)
    centred, shift = build_common(atoms, args.box, recenter=not args.no_recenter)
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    rows = []
    for cutoff in [float(v) for v in args.cutoffs.split(",")]:
        tag = f"{int(round(cutoff))}"
        name = f"upa_neutral_c1_force{tag}"
        header = (
            "# Phase 20 same-geometry force comparison - generated by "
            "phase20_build_upa_inputs.py force-compare\n"
            f"# Cutoff {cutoff:g} Ry; geometry = Phase 19 trajectory last frame\n"
            f"# Source trajectory: {args.trajectory}\n"
            "# PER_ATOM_FORCES printed via FORCE_EVAL%PRINT%FORCES.\n")
        text = core.render(project=f"phase20_upa_neutral_c1_force{tag}", atoms=centred,
                           charge=0, multiplicity=1, box=args.box, cutoff=cutoff,
                           rel_cutoff=80.0, basis_family="TZV2P",
                           run_type="ENERGY_FORCE", psolver="ANALYTIC", header=header)
        text = inject_force_print(text)
        sha = core.write_input(outdir / f"{name}.inp", text)
        rows.append({
            "case": "force_compare", "state": "neutral", "run_type": "ENERGY_FORCE",
            "cutoff_Ry": cutoff, "box_A": args.box, "psolver": "ANALYTIC",
            "basis": "TZV2P-MOLOPT-GTH", "functional": "PBEsol-D3(BJ)",
            "charge": 0, "multiplicity": 1, "n_atoms": len(centred),
            "input": str((outdir / f"{name}.inp").relative_to(ROOT)).replace("\\", "/"),
            "input_sha256": sha,
            "source_trajectory_sha256": core.sha256_text(
                (ROOT / args.trajectory).read_text(encoding="utf-8", errors="replace")),
            "translation_A": " ".join(f"{v:.6f}" for v in shift),
        })
    with (outdir / "manifest_force_compare.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print(json.dumps(rows, indent=2, ensure_ascii=False))
    return 0


def cmd_restart_audit(args):
    rec = parse_restart(ROOT / args.restart)
    comment, atoms = last_frame(ROOT / args.trajectory)
    same = (len(rec["coords"]) == len(atoms) and all(
        el == a[0] and abs(x - a[1]) < 1e-6 and abs(y - a[2]) < 1e-6 and abs(z - a[3]) < 1e-6
        for (el, x, y, z), a in zip(rec["coords"], atoms)))
    rec["matches_trajectory_last_frame"] = same
    rec["trajectory_last_frame_energy"] = comment.strip()
    hess = ROOT / args.hessian
    rec["hessian"] = {"path": args.hessian, "bytes": hess.stat().st_size if hess.exists() else None}
    rec["usable_for_restart"] = bool(rec["has_wavefunction"] and same)
    rec.pop("coords")
    dest = ROOT / args.json
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(rec, indent=2, ensure_ascii=False))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--trajectory", default=DEFAULT_TRAJ)
        p.add_argument("--prmtop", default=DEFAULT_PRMTOP)
        p.add_argument("--box", type=float, default=30.0)
        p.add_argument("--outdir", required=True)
        p.add_argument("--no-recenter", action="store_true",
                       help="keep exact trajectory coordinates (force comparison)")

    f = sub.add_parser("feasibility"); common(f)
    p = sub.add_parser("preopt"); common(p)
    p.add_argument("--max-iter", type=int, default=8)

    fc = sub.add_parser("force-compare")
    common(fc)
    fc.add_argument("--cutoffs", default="250,300")

    r = sub.add_parser("restart-audit")
    r.add_argument("--restart", required=True)
    r.add_argument("--hessian", required=True)
    r.add_argument("--trajectory", default=DEFAULT_TRAJ)
    r.add_argument("--json", required=True)

    args = ap.parse_args(argv)
    return {"feasibility": cmd_feasibility, "preopt": cmd_preopt,
            "force-compare": cmd_force_compare,
            "restart-audit": cmd_restart_audit}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
