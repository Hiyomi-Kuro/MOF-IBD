#!/usr/bin/env python3
"""Phase 13 - build and validate LAMMPS inputs for the MOF-808 water benchmark.

This script does NOT run MD. It reads the author-distributed MOF-808 files,
checks their internal consistency against Pan et al. 2025 SI values, and writes
plain-LAMMPS input decks for the TIP4P-Ew branch of that paper (the
MB-pol/MBX branch cannot be run with the stock LAMMPS build).

All generated files are MODEL_ONLY. Nothing here is experimental data.

Usage (from project root, project Python):
    python 07_科研代码/scripts/phase13_prepare_md_inputs.py
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from collections import defaultdict
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase13_fix_small_molecule_images import fix_images

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "01_科研文献" / "Phase13_公开资料" / "Paesani_MOF808_DataRepository" / "MOF-808" / "updated_parameters_2025"
OUT = ROOT / "05_载药计算" / "Phase13_Pan2025_MD基准复现" / "00_inputs"

# Pan et al. 2025, SI Table S1 (primary source transcribed in Phase 12B).
SI_CHARGES = {
    1: 1.565694, 2: 0.143236, 3: 0.262510, 4: -0.066223, 5: 0.061341,
    6: 0.335613, 7: 0.247635, 8: -0.389495, 9: -0.260281, 10: -0.703638,
    11: -0.813039,
}
SI_CA_CHARGES = {-0.066223, -0.127265}
# TIP4P-Ew (Horn et al., J. Chem. Phys. 120, 9665 (2004)).
TIP4P_EW = {"qH": 0.52422, "qM": -1.04844, "sigma": 3.16435, "epsilon": 0.16275,
            "rOH": 0.9572, "theta": 104.52, "qdist": 0.1250}
N_WATER = 1040
COMMIT = "43f941392532668f8a7dbe3c4629bfb16f161f05"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_sections(path: Path):
    lines = path.read_text(errors="replace").splitlines()
    sec = {}
    for i, line in enumerate(lines):
        key = line.strip().split("#")[0].strip()
        if key in ("Masses", "Atoms", "Bonds", "Angles", "Dihedrals", "Impropers", "Velocities"):
            sec.setdefault(key, i)
    return lines, sec


def section_rows(lines, sec, name):
    start = sec[name]
    nxt = min([v for v in sec.values() if v > start], default=len(lines))
    rows = []
    for line in lines[start + 1:nxt]:
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        rows.append(s.split())
    return rows


def parse_data(path: Path):
    lines, sec = read_sections(path)
    atoms = [(int(r[0]), int(r[1]), int(r[2]), float(r[3])) for r in section_rows(lines, sec, "Atoms") if len(r) >= 7]
    bonds = [(int(r[0]), int(r[1]), int(r[2]), int(r[3])) for r in section_rows(lines, sec, "Bonds") if len(r) >= 4]
    angles = [(int(r[0]), int(r[1]), int(r[2]), int(r[3]), int(r[4])) for r in section_rows(lines, sec, "Angles") if len(r) >= 5]
    coords = {}
    for r in section_rows(lines, sec, "Atoms"):
        if len(r) >= 7:
            coords[int(r[0])] = (float(r[4]), float(r[5]), float(r[6]))
    box = None
    for line in lines[:40]:
        if "xlo xhi" in line:
            parts = line.split()
            box = float(parts[1]) - float(parts[0])
            break
    return {"path": path, "atoms": atoms, "bonds": bonds, "angles": angles,
            "coords": coords, "box": box, "lines": lines}


def parse_pair_coefficients(path: Path):
    out = {}
    for line in path.read_text(errors="replace").splitlines():
        s = line.strip()
        if not s.startswith("pair_coeff"):
            continue
        parts = s.split()
        if len(parts) < 5:
            continue
        i, j = int(parts[1]), int(parts[2])
        vals = [p for p in parts[3:] if not p.startswith("#")]
        if vals and vals[0] == "lj/cut":
            vals = vals[1:]
        out[(i, j)] = (float(vals[0]), float(vals[1]))
        out[(j, i)] = out[(i, j)]
    return out


def validate(empty, hydrated, pairs):
    checks = []
    q_empty = sum(a[3] for a in empty["atoms"])
    q_hyd = sum(a[3] for a in hydrated["atoms"])
    checks.append({"check": "empty_atom_count", "expected": 1248, "actual": len(empty["atoms"]),
                   "status": "PASS" if len(empty["atoms"]) == 1248 else "FAIL"})
    checks.append({"check": "hydrated_atom_count", "expected": 1248 + 3 * N_WATER,
                   "actual": len(hydrated["atoms"]),
                   "status": "PASS" if len(hydrated["atoms"]) == 1248 + 3 * N_WATER else "FAIL"})
    water_o = sum(1 for a in hydrated["atoms"] if a[2] == 12)
    checks.append({"check": "water_oxygen_count", "expected": N_WATER, "actual": water_o,
                   "status": "PASS" if water_o == N_WATER else "FAIL"})
    checks.append({"check": "empty_total_charge", "expected": 0.0, "actual": round(q_empty, 6),
                   "status": "PASS" if abs(q_empty) < 1e-3 else "KNOWN_SOURCE_DEFECT"})
    checks.append({"check": "hydrated_total_charge", "expected": 0.0, "actual": round(q_hyd, 6),
                   "status": "PASS" if abs(q_hyd) < 1e-3 else "FAIL"})

    by_type = defaultdict(list)
    for a in hydrated["atoms"]:
        by_type[a[2]].append(a[3])
    si_sets = {t: {q} for t, q in SI_CHARGES.items()}
    si_sets[4] = SI_CA_CHARGES
    deltas = {}
    for t, allowed in si_sets.items():
        vals = by_type.get(t, [])
        if vals:
            deltas[t] = round(max(min(abs(v - a) for a in allowed) for v in vals), 6)
    worst = max(abs(v) for v in deltas.values()) if deltas else None
    checks.append({"check": "hydrated_vs_SI_max_charge_delta", "expected": "<= 1e-6",
                   "actual": worst, "status": "PASS" if worst is not None and worst <= 1e-6 else "FAIL"})

    oh = []
    for _, btype, a1, a2 in hydrated["bonds"]:
        if btype == 12:
            d = math.dist(hydrated["coords"][a1], hydrated["coords"][a2])
            if d < 1.2:  # ignore periodic-image artefacts in the raw dump
                oh.append(d)
    oh_mean = sum(oh) / len(oh) if oh else None
    checks.append({"check": "water_OH_length_A", "expected": TIP4P_EW["rOH"],
                   "actual": round(oh_mean, 5) if oh_mean else None,
                   "status": "PASS" if oh_mean and abs(oh_mean - TIP4P_EW["rOH"]) < 1e-3 else "FAIL"})

    missing = [t for t in range(1, 12) if (t, t) not in pairs]
    checks.append({"check": "MOF_LJ_like_pairs_present", "expected": 11, "actual": 11 - len(missing),
                   "status": "PASS" if not missing else "FAIL"})
    return {"checks": checks, "empty_total_charge": q_empty,
            "hydrated_total_charge": q_hyd, "charge_delta_vs_SI": deltas,
            "water_oh_mean_A": oh_mean, "box_hydrated_A": hydrated["box"]}


def write_clean_pair_file(pairs, path: Path, water_cross: bool):
    lines = ["# Generated by phase13_prepare_md_inputs.py",
             "# Plain-LAMMPS pair coefficients (no hybrid sub-style token).",
             "# Units: epsilon kcal/mol, sigma Angstrom."]
    for (i, j), (eps, sig) in sorted(pairs.items()):
        if i > j:
            continue
        if i <= 11 and j <= 11:
            lines.append("pair_coeff %2d %2d %.6f %.6f" % (i, j, eps, sig))
    if water_cross:
        for t in range(1, 12):
            eps, sig = pairs[(t, t)]
            e_mix = math.sqrt(max(eps, 0.0) * TIP4P_EW["epsilon"])
            s_mix = 0.5 * (sig + TIP4P_EW["sigma"])
            lines.append("pair_coeff %2d 12 %.9f %.6f" % (t, e_mix, s_mix))
            lines.append("pair_coeff %2d 13 0.000000000 0.000000" % t)
        lines.append("pair_coeff 12 12 %.5f %.5f" % (TIP4P_EW["epsilon"], TIP4P_EW["sigma"]))
        lines.append("pair_coeff 12 13 0.000000000 0.000000")
        lines.append("pair_coeff 13 13 0.000000000 0.000000")
    else:
        # derived empty framework keeps 13 declared types; zero the unused water types
        for t in range(1, 12):
            lines.append("pair_coeff %2d 12 0.000000000 0.000000" % t)
            lines.append("pair_coeff %2d 13 0.000000000 0.000000" % t)
        lines.append("pair_coeff 12 12 0.000000000 0.000000")
        lines.append("pair_coeff 12 13 0.000000000 0.000000")
        lines.append("pair_coeff 13 13 0.000000000 0.000000")
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


EMPTY_DECK = """# Phase 13 - MOF-808 empty framework, TIP4P-Ew-era nonbonded settings
# Pan et al. 2025 Chem. Sci.: NPT 298 K / 1 atm, 1 fs, LJ 12 A, Coulomb 10 A, PPPM.
# MODEL_ONLY. Source: author repository commit __COMMIT__.
units           real
atom_style      full
boundary        p p p

read_data       mof808_empty_derived.data
bond_style      harmonic
angle_style     harmonic
dihedral_style  harmonic
improper_style  cvff
include         coefficients_mof
bond_coeff      12 0.0 0.0
angle_coeff     28 0.0 0.0

# mof808_empty_derived.data is produced by in.make_empty from the author's
# 1040-water file: same SI charges, periodic image flags present, 1248 atoms.
# The author's standalone empty_mof.data is NOT used because it lacks image
# flags and carries legacy c2/h charges (net +0.991936 e).
# special_bonds amber is required: the author's MBX coul/exclude style applies
# AMBER 1-4 scaling internally.  Plain LAMMPS defaults (0 0 0) give a hugely
# positive Coulomb energy and +5e4 atm pressure for this model.
special_bonds   amber

pair_style      lj/cut/coul/long 12.0 10.0
include         pair_coeff_empty_tip4pew.dat
kspace_style    pppm 1.0e-5
pair_modify     tail no

neighbor        2.0 bin
neigh_modify    every 1 delay 0 check yes
timestep        1.0

thermo          100
thermo_style    custom step time temp press vol density pe ke etotal
thermo_modify   flush yes

variable        seed index 20261207
variable        nvt_steps index 5000
variable        npt_steps index 5000
velocity        all create 300.0 ${seed} rot yes dist gaussian
fix             nvt all nvt temp 300.0 300.0 100.0 tchain 4
run             ${nvt_steps}
unfix           nvt

fix             npt all npt temp 298.15 298.15 100.0 iso 1.0 1.0 1000.0 tchain 4 pchain 3
run             ${npt_steps}

write_data      final_empty_mof.data nocoeff
write_restart   restart_empty_mof.bin
"""

WATER_DECK = """# Phase 13 - bulk TIP4P-Ew water benchmark
# 512 molecules, NPT 298.15 K / 1 atm, 1 fs, LJ 12 A, Coulomb 10 A, PPPM.
# MODEL_ONLY; this is a water-model implementation check, not project data.
units           real
atom_style      full
boundary        p p p

read_data       water_box_512.data
bond_style      harmonic
angle_style     harmonic
bond_coeff      1 0.0 0.9572
angle_coeff     1 0.0 104.52
special_bonds   amber

pair_style      lj/cut/tip4p/long 1 2 1 1 0.1250 12.0 10.0
pair_coeff      1 1 0.16275 3.16435
pair_coeff      1 2 0.0 0.0
pair_coeff      2 2 0.0 0.0
kspace_style    pppm/tip4p 1.0e-5

fix             sh all shake 1.0e-4 20 0 b 1 a 1
neighbor        2.0 bin
neigh_modify    every 1 delay 0 check yes
timestep        1.0

thermo          200
thermo_style    custom step time temp press vol density pe ke etotal
thermo_modify   flush yes

variable        seed index 20261207
variable        steps index 5000
velocity        all create 298.15 ${seed} rot yes dist gaussian
fix             npt all npt temp 298.15 298.15 100.0 iso 1.0 1.0 1000.0 tchain 4 pchain 3
run             ${steps}

write_data      final_water_box.data nocoeff
"""

HYDRATED_DECK = """# Phase 13 - MOF-808 + 1040 H2O, TIP4P-Ew branch of Pan et al. 2025
# NPT 298.15 K / 1 atm, 1 fs, LJ 12 A, Coulomb 10 A, PPPM, SHAKE on water.
# MODEL_ONLY. Source: author repository commit __COMMIT__.
units           real
atom_style      full
boundary        p p p

read_data       mof808_1040wat_fixed.data
bond_style      harmonic
angle_style     harmonic
dihedral_style  harmonic
improper_style  cvff
include         coefficients_mof
bond_coeff      12 0.0 0.9572
angle_coeff     28 0.0 104.52

group           water type 12 13
group           mof   type 1 2 3 4 5 6 7 8 9 10 11
# AMBER 1-4 scaling as used by the author's coul/exclude pair style.
special_bonds   amber

pair_style      lj/cut/tip4p/long 12 13 12 28 0.1250 12.0 10.0
include         pair_coeff_hydrated_tip4pew.dat
kspace_style    pppm/tip4p 1.0e-5

neighbor        2.0 bin
neigh_modify    every 1 delay 0 check yes
timestep        1.0

compute         rdf_oo   water rdf 200 12 12
compute         rdf_oh   water rdf 200 12 13
compute         rdf_ozr  all   rdf 200 12 1
compute         rdf_omof all   rdf 200 12 10 12 11 12 8 12 9
fix             rdfout all ave/time 500 1 500 c_rdf_oo[*] c_rdf_oh[*] c_rdf_ozr[*] c_rdf_omof[*] &
                file rdf_water_mof.dat mode vector

thermo          100
thermo_style    custom step time temp press vol density pe ke etotal
thermo_modify   flush yes

variable        seed index 20261207
variable        steps index 2000
velocity        all create 298.15 ${seed} rot yes dist gaussian
fix             sh water shake 1.0e-4 20 0 b 12 a 28
fix             npt all npt temp 298.15 298.15 100.0 iso 1.0 1.0 1000.0 tchain 4 pchain 3
run             ${steps}

write_data      final_hydrated_mof.data nocoeff
write_restart   restart_hydrated_mof.bin
"""


def build_water_box(path: Path, n_per_side: int = 8, spacing: float = 3.10, seed: int = 20261207):
    rng = random.Random(seed)
    theta = math.radians(TIP4P_EW["theta"])
    h1 = (TIP4P_EW["rOH"], 0.0, 0.0)
    h2 = (TIP4P_EW["rOH"] * math.cos(theta), TIP4P_EW["rOH"] * math.sin(theta), 0.0)
    L = n_per_side * spacing
    atoms, bonds, angles = [], [], []
    aid = 0
    for ix in range(n_per_side):
        for iy in range(n_per_side):
            for iz in range(n_per_side):
                a, b, c = (rng.uniform(0, 2 * math.pi) for _ in range(3))
                ca, sa = math.cos(a), math.sin(a)
                cb, sb = math.cos(b), math.sin(b)
                cc, sc = math.cos(c), math.sin(c)
                R = [
                    [ca * cb, ca * sb * sc - sa * cc, ca * sb * cc + sa * sc],
                    [sa * cb, sa * sb * sc + ca * cc, sa * sb * cc - ca * sc],
                    [-sb, cb * sc, cb * cc],
                ]
                origin = (ix * spacing, iy * spacing, iz * spacing)

                def rot(v):
                    return tuple(sum(R[i][k] * v[k] for k in range(3)) + origin[i] for i in range(3))

                o = rot((0.0, 0.0, 0.0))
                p1 = rot(h1)
                p2 = rot(h2)
                atoms.append((aid + 1, 1, 1, TIP4P_EW["qM"], o))
                atoms.append((aid + 2, 1, 2, TIP4P_EW["qH"], p1))
                atoms.append((aid + 3, 1, 2, TIP4P_EW["qH"], p2))
                bonds.append((len(bonds) + 1, 1, aid + 1, aid + 2))
                bonds.append((len(bonds) + 1, 1, aid + 1, aid + 3))
                angles.append((len(angles) + 1, 1, aid + 2, aid + 1, aid + 3))
                aid += 3
    lines = ["Phase13 bulk TIP4P-Ew water box (MODEL_ONLY)", "",
             "%d atoms" % len(atoms), "%d bonds" % len(bonds), "%d angles" % len(angles), "",
             "2 atom types", "1 bond types", "1 angle types", "",
             "0.0 %.6f xlo xhi" % L, "0.0 %.6f ylo yhi" % L, "0.0 %.6f zlo zhi" % L, "",
             "Masses", "", "1 15.9994", "2 1.008", "", "Atoms # full", ""]
    for i, m, t, q, xyz in atoms:
        lines.append("%d %d %d %.5f %.6f %.6f %.6f" % (i, m, t, q, xyz[0], xyz[1], xyz[2]))
    lines += ["", "Bonds", ""]
    for b in bonds:
        lines.append("%d %d %d %d" % b)
    lines += ["", "Angles", ""]
    for a in angles:
        lines.append("%d %d %d %d %d" % a)
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return {"molecules": len(atoms) // 3, "box_A": L,
            "density_g_cm3": 18.01528 * (len(atoms) / 3) / (L ** 3) * 1.66054}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    empty_path = SRC / "structure" / "mof808_empty.data"
    hyd_path = SRC / "structure" / "mof808_1040wat.data"
    empty = parse_data(empty_path)
    hydrated = parse_data(hyd_path)
    pairs = parse_pair_coefficients(SRC / "force_field" / "PAIR_COEFFICIENTS_EMPTY_MOF")
    report = validate(empty, hydrated, pairs)

    for name, src in {
        "mof808_empty.data": empty_path,
        "mof808_1040wat.data": hyd_path,
        "coefficients_mof": SRC / "force_field" / "coefficients",
    }.items():
        (OUT / name).write_bytes(src.read_bytes())

    fixed_path = OUT / "mof808_1040wat_fixed.data"
    image_info = fix_images(hyd_path, fixed_path)
    write_clean_pair_file(pairs, OUT / "pair_coeff_empty_tip4pew.dat", water_cross=False)
    write_clean_pair_file(pairs, OUT / "pair_coeff_hydrated_tip4pew.dat", water_cross=True)
    water_info = build_water_box(OUT / "water_box_512.data")

    (OUT / "in.empty_mof_nvt").write_text(EMPTY_DECK.replace("__COMMIT__", COMMIT), encoding="ascii")
    (OUT / "in.bulk_water_tip4pew").write_text(WATER_DECK, encoding="ascii")
    (OUT / "in.mof808_1040wat_tip4pew").write_text(HYDRATED_DECK.replace("__COMMIT__", COMMIT), encoding="ascii")

    files = {p.name: {"bytes": p.stat().st_size, "sha256": sha256(p)}
             for p in sorted(OUT.iterdir()) if p.is_file()}
    report["source_sha256"] = {
        "mof808_empty.data": sha256(empty_path),
        "mof808_1040wat.data": sha256(hyd_path),
        "coefficients": sha256(SRC / "force_field" / "coefficients"),
        "PAIR_COEFFICIENTS_EMPTY_MOF": sha256(SRC / "force_field" / "PAIR_COEFFICIENTS_EMPTY_MOF"),
    }
    report["water_box"] = water_info
    report["water_image_fix"] = image_info
    report["generated_files"] = files
    report["tip4p_ew"] = TIP4P_EW
    (OUT / "phase13_md_input_validation.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    failed = [c for c in report["checks"] if c["status"] not in ("PASS", "KNOWN_SOURCE_DEFECT")]
    print(json.dumps({"failed": failed,
                      "known_source_defects": [c for c in report["checks"] if c["status"] == "KNOWN_SOURCE_DEFECT"],
                      "n_checks": len(report["checks"]), "water_box": water_info}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
