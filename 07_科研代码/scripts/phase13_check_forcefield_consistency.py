#!/usr/bin/env python3
"""Phase 13 - cross-check the Pan 2025 SI force-field manifest against the
Paesani-lab LAMMPS coefficient files.

Inputs
  - 04_MOF_MCOF/Phase12B_力场与DFT方法/Phase12B_MOF808_forcefield_manifest.csv
  - author repository files under 01_科研文献/Phase13_公开资料/...
Outputs
  - 04_MOF_MCOF/Phase13_MOF808_力场清单_v2.csv
  - 04_MOF_MCOF/Phase13_MOF808_力场一致性检查.json

Provenance labels follow the Phase 13 specification:
  VERIFIED_FROM_SUPPORTING_INFORMATION, VERIFIED_FROM_AUTHOR_REPOSITORY,
  VERIFIED_FROM_PRIMARY_SOURCE, INFERRED, NOT_VERIFIED.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "04_MOF_MCOF/Phase12B_力场与DFT方法/Phase12B_MOF808_forcefield_manifest.csv"
AUTHOR = ROOT / "01_科研文献/Phase13_公开资料/Paesani_MOF808_DataRepository/MOF-808/updated_parameters_2025"
OUT_CSV = ROOT / "04_MOF_MCOF/Phase13_MOF808_力场清单_v2.csv"
OUT_JSON = ROOT / "04_MOF_MCOF/Phase13_MOF808_力场一致性检查.json"

TYPE_MAP = {"Zr": 1, "c": 2, "c2": 3, "ca": 4, "ha": 5, "ho": 6, "h": 7,
            "o1": 8, "o2": 9, "oh": 10, "o": 11}


def norm(name: str) -> str:
    name = name.replace("Zn", "Zr")
    name = re.sub(r"\s*\[.*?\]", "", name)
    name = re.sub(r"\s+", "-", name.strip())
    name = re.sub(r"-+", "-", name)
    return name


def parse_coeff(path: Path):
    bonds, angles, dihedrals, impropers = {}, {}, {}, {}
    for line in path.read_text(errors="replace").splitlines():
        s = line.strip()
        if not s:
            continue
        m = re.match(r"bond_coeff\s+(\d+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*#\s*(.*)", s)
        if m:
            bonds.setdefault(norm(m.group(4)), []).append((float(m.group(2)), float(m.group(3))))
            continue
        m = re.match(r"angle_coeff\s+(\d+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*#\s*(.*)", s)
        if m:
            angles.setdefault(norm(m.group(4)), []).append((float(m.group(2)), float(m.group(3))))
            continue
        m = re.match(r"dihedral_coeff\s+(\d+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*#\s*(.*)", s)
        if m:
            dihedrals[norm(m.group(5))] = (float(m.group(2)), int(float(m.group(4))))
            continue
        m = re.match(r"improper_coeff\s+(\d+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*#\s*(.*)", s)
        if m:
            ikey = "-".join(sorted(norm(m.group(5)).split("-")))
            impropers[ikey] = (float(m.group(2)), int(float(m.group(4))))
    return bonds, angles, dihedrals, impropers


def parse_pairs(path: Path):
    out = {}
    for line in path.read_text(errors="replace").splitlines():
        s = line.strip()
        if not s.startswith("pair_coeff"):
            continue
        p = s.split()
        if len(p) < 5:
            continue
        i, j = int(p[1]), int(p[2])
        vals = [x for x in p[3:] if not x.startswith("#")]
        if vals and vals[0] == "lj/cut":
            vals = vals[1:]
        out[(i, j)] = (float(vals[0]), float(vals[1]))
        out[(j, i)] = out[(i, j)]
    return out


def data_charges(path: Path):
    lines = path.read_text(errors="replace").splitlines()
    sec = {}
    for i, line in enumerate(lines):
        k = line.strip().split("#")[0].strip()
        if k in ("Atoms", "Bonds"):
            sec.setdefault(k, i)
    s = sec["Atoms"]
    n = min([v for v in sec.values() if v > s], default=len(lines))
    charges = {}
    for line in lines[s + 1:n]:
        p = line.split()
        if len(p) >= 7:
            charges.setdefault(int(p[2]), set()).add(round(float(p[3]), 6))
    return charges


def num(pattern, text, default=None):
    m = re.search(pattern, text)
    return float(m.group(1)) if m else default


def main():
    rows = list(csv.DictReader(open(MANIFEST, encoding="utf-8-sig")))
    bonds, angles, dihedrals, impropers = parse_coeff(AUTHOR / "force_field/coefficients")
    pairs = parse_pairs(AUTHOR / "force_field/PAIR_COEFFICIENTS_EMPTY_MOF")
    charges = data_charges(AUTHOR / "structure/mof808_1040wat.data")

    out_rows = []
    summary = {"total": len(rows), "by_class": {}, "cross_check": {}}
    for r in rows:
        r = dict(r)
        cls = r["parameter_class"]
        summary["by_class"][cls] = summary["by_class"].get(cls, 0) + 1
        prov, check, conv, note = "VERIFIED_FROM_SUPPORTING_INFORMATION", "", "", ""
        name = r["parameter_name"]

        if cls == "nonbonded_charge_LJ":
            kind, _, suffix = name.partition(":")
            base = "ca" if suffix.startswith("ca") else suffix
            t = TYPE_MAP.get(base)
            if kind == "charge" and t in charges:
                vals = charges[t]
                mine = float(r["value"])
                check = "MATCH" if any(abs(v - mine) < 1e-6 for v in vals) else f"DIFF({sorted(vals)})"
            elif kind in ("epsilon", "sigma_half") and t is not None:
                eps, sig = pairs[(t, t)]
                if kind == "epsilon":
                    check = "MATCH" if abs(eps - float(r["value"])) < 1e-6 else f"DIFF({eps})"
                else:
                    check = "MATCH" if abs(2 * float(r["value"]) - sig) < 1e-4 else f"DIFF(2x={2*float(r['value'])}, repo={sig})"
                    conv = "SI sigma/2 multiplied by 2 for LAMMPS sigma"
            else:
                check = "NO_AUTHOR_REFERENCE"

        elif cls == "bond":
            key = norm(r["atom_types"])
            k_si = num(r"K=([-\d.]+)", r["value"])
            r0 = num(r"r0=([-\d.]+)", r["value"])
            if key in bonds and bonds[key] and k_si is not None:
                k_rep, r0_rep = bonds[key].pop(0)
                ok = abs(k_si / 2 - k_rep) <= max(1e-3, 5e-4 * k_rep) and abs(r0 - r0_rep) < 1e-3
                check = "MATCH" if ok else f"DIFF(repo K={k_rep}, r0={r0_rep})"
                conv = "LAMMPS harmonic K = SI K / 2 (E=K(r-r0)^2 convention)"
            else:
                check = "NAME_NOT_FOUND"
                prov = "VERIFIED_FROM_SUPPORTING_INFORMATION"

        elif cls == "angle":
            key = norm(r["atom_types"])
            k_si = num(r"K=([-\d.]+)", r["value"])
            th = num(r"theta0=([-\d.]+)", r["value"])
            if key in angles and angles[key] and k_si is not None:
                k_rep, th_rep = angles[key].pop(0)
                ok = abs(k_si / 2 - k_rep) <= max(1e-3, 1e-3 * k_rep) and abs(th - th_rep) < 0.01
                check = "MATCH" if ok else f"DIFF(repo K={k_rep}, theta0={th_rep})"
                conv = "LAMMPS harmonic K = SI K / 2 (E=K(theta-theta0)^2 convention)"
            else:
                check = "NAME_NOT_FOUND"

        elif cls in ("dihedral", "improper"):
            key = norm(r["atom_types"])
            if cls == "improper":
                key = "-".join(sorted(key.split("-")))
            k_si = num(r"K=([-\d.]+)", r["value"])
            table = dihedrals if cls == "dihedral" else impropers
            if key in table and k_si is not None:
                check = "MATCH" if abs(k_si - table[key][0]) < 1e-4 else f"DIFF({table[key][0]})"
                conv = "No unit conversion (K passed directly)"
            else:
                check = "NAME_NOT_FOUND"

        elif cls == "protocol_setting":
            prov = "VERIFIED_FROM_PRIMARY_SOURCE"
            check = "NOT_APPLICABLE"

        if check.startswith("MATCH"):
            prov = "VERIFIED_FROM_AUTHOR_REPOSITORY" if cls != "protocol_setting" else prov
        summary["cross_check"][check] = summary["cross_check"].get(check, 0) + 1

        r["phase13_provenance"] = prov
        r["phase13_cross_check"] = check
        r["phase13_conversion"] = conv
        r["phase13_note"] = note
        out_rows.append(r)

    fields = list(rows[0].keys()) + ["phase13_provenance", "phase13_cross_check",
                                     "phase13_conversion", "phase13_note"]
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out_rows)

    OUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    bad = [r for r in out_rows if r["phase13_cross_check"] not in ("MATCH", "NOT_APPLICABLE")]
    print("non-matching rows:", len(bad))
    for r in bad[:12]:
        print(" ", r["parameter_name"], "|", r["phase13_cross_check"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
