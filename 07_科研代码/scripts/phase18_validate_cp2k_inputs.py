#!/usr/bin/env python
"""Phase 18 CP2K input validator.

Static, independent verification of the generated inputs.  It re-parses the
``.inp`` text and compares it with the *original* XYZ, not with the builder's
own manifest, so a builder bug cannot validate itself.

Checks
------
1. every element in ``&COORD`` has a ``&KIND``;
2. every KIND uses a verified basis/potential pair (Zr included);
3. coordinates equal the original XYZ plus the recorded common translation;
4. host and guest are the exact, order-preserving partition of the complex;
5. atom counts, formulas, charges and multiplicity;
6. identical box, CUTOFF, REL_CUTOFF, XC, D3, SCF and smearing across the set;
7. input SHA-256 still matches the manifest;
8. CP2K data-file entries exist (when a probe/manifest says so);
9. no input claims an executed energy.

Exit code 0 = all checked sets pass, 1 = at least one failure.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

REFERENCE = {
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
REQUIRED_SETTINGS = ("cutoff", "rel_cutoff", "basis_family",
                     "xc", "vdw", "scf_eps", "max_scf", "smear", "box", "periodic",
                     "poisson", "run_type")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_xyz(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append((p[0], float(p[1]), float(p[2]), float(p[3])))
    return atoms


def parse_input(path: Path) -> dict:
    """Small, strict parser for the subset of CP2K syntax we generate."""
    text = path.read_text(encoding="utf-8")
    data = {"coords": [], "kinds": {}, "basis_files": [], "raw": text,
            "sections": []}
    stack = []
    section = None
    kind = None
    in_coord = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("&END"):
            name = line[4:].strip().upper()
            if name == "COORD":
                in_coord = False
            if kind and name == "KIND":
                kind = None
            if stack and stack[-1] == name:
                stack.pop()
            section = stack[-1] if stack else None
            continue
        if line.startswith("&"):
            parts = line[1:].split()
            name = parts[0].upper()
            section = name
            stack.append(name)
            data["sections"].append(name)
            if name == "COORD":
                in_coord = True
            if name == "KIND" and len(parts) > 1:
                kind = parts[1]
                data["kinds"].setdefault(kind, {})
            continue
        if in_coord:
            p = line.split()
            if len(p) >= 4:
                data["coords"].append((p[0], float(p[1]), float(p[2]), float(p[3])))
            continue
        if kind:
            key, _, value = line.partition(" ")
            data["kinds"][kind][key.upper()] = value.strip()
            continue
        key, _, value = line.partition(" ")
        key, value = key.upper(), value.strip()
        if key == "BASIS_SET_FILE_NAME":
            data["basis_files"].append(value)
        elif section:
            data[section.lower() + "__" + key.lower()] = value
            data.setdefault(section.lower(), {})[key] = value
    return data


def as_float(value, default=None):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def settings_of(parsed: dict) -> dict:
    dft = parsed.get("dft", {})
    mgrid = parsed.get("mgrid", {})
    scf = parsed.get("scf", {})
    pbe = parsed.get("pbe", {})
    pair = parsed.get("pair_potential", {})
    cell = parsed.get("cell", {})
    poisson = parsed.get("poisson", {})
    glob = parsed.get("global", {})
    basis = "UNKNOWN"
    basis_values = {v.get("BASIS_SET", "") for v in parsed["kinds"].values()}
    if any("TZV2P" in b for b in basis_values):
        basis = "TZV2P"
    elif any("TZVP" in b for b in basis_values):
        basis = "TZVP"
    smear = parsed.get("smear", {}).get("METHOD")
    return {
        "charge": dft.get("CHARGE"),
        "multiplicity": dft.get("MULTIPLICITY"),
        "cutoff": mgrid.get("CUTOFF"),
        "rel_cutoff": mgrid.get("REL_CUTOFF"),
        "basis_family": basis,
        "xc": "PBEsol" if pbe.get("PARAMETRIZATION") == "PBEsol" else pbe.get("PARAMETRIZATION"),
        "vdw": pair.get("TYPE"),
        "reference_functional": pair.get("REFERENCE_FUNCTIONAL"),
        "scf_eps": scf.get("EPS_SCF"),
        "max_scf": scf.get("MAX_SCF"),
        "smear": "on" if smear else "off",
        "box": cell.get("ABC"),
        "periodic": cell.get("PERIODIC"),
        "poisson": poisson.get("PERIODIC"),
        "poisson_solver": poisson.get("PSOLVER"),
        "run_type": glob.get("RUN_TYPE"),
    }


def check_kinds(parsed, family, fails):
    elements = {el for el, *_ in parsed["coords"]}
    kinds = set(parsed["kinds"])
    missing = elements - kinds
    if missing:
        fails.append(f"elements without KIND: {sorted(missing)}")
    extra = kinds - elements
    if extra:
        fails.append(f"KINDs without atoms: {sorted(extra)}")
    model = REFERENCE[family]
    for el, kind in sorted(parsed["kinds"].items()):
        basis = kind.get("BASIS_SET")
        potential = kind.get("POTENTIAL")
        if el not in model:
            fails.append(f"KIND {el}: element not in reference table")
            continue
        if (basis, potential) != model[el]:
            fails.append(f"KIND {el}: {basis}/{potential} != {model[el][0]}/{model[el][1]}")


def check_coords_against_source(parsed, source_atoms, translation, label, fails):
    tol = 2e-5
    if len(parsed["coords"]) != len(source_atoms):
        fails.append(f"{label}: {len(parsed['coords'])} atoms != source {len(source_atoms)}")
        return
    for i, ((e1, x1, y1, z1), (e2, x2, y2, z2)) in enumerate(
            zip(parsed["coords"], source_atoms)):
        if e1 != e2:
            fails.append(f"{label}: atom {i + 1} element {e1} != source {e2}")
            return
        for k, (a, b) in enumerate(((x1, x2), (y1, y2), (z1, z2))):
            if abs(a - (b + translation[k])) > tol:
                fails.append(f"{label}: atom {i + 1} coord[{k}] {a} != source+t {b + translation[k]}")
                return


def check_data_files(parsed, probe, fails, notes):
    if not probe:
        note = "CP2K data-file check: NO PROBE (not verified in this run)"
        if note not in notes:
            notes.append(note)
        return
    entries = probe.get("data_entries", {})
    for kind, spec in parsed["kinds"].items():
        basis, potential = spec.get("BASIS_SET"), spec.get("POTENTIAL")
        key = f"{kind} {basis}"
        if key not in entries.get("basis", {}):
            fails.append(f"basis entry absent in verified data files: {key}")
        if f"{kind} {potential}" not in entries.get("potential", {}):
            fails.append(f"potential entry absent in verified data files: {kind} {potential}")


def validate_fragment_set(path: Path, probe) -> dict:
    fails, notes = [], []
    man = json.loads((path / "fragment_manifest.json").read_text(encoding="utf-8"))
    parsed = {tag: parse_input(path / f"{tag}.inp") for tag in ("complex", "host", "guest")}

    for tag, p in parsed.items():
        expected = man["files"][tag]["sha256"]
        actual = sha256_file(path / f"{tag}.inp")
        if expected != actual:
            fails.append(f"{tag}.inp SHA-256 changed since manifest")

    settings = {tag: settings_of(p) for tag, p in parsed.items()}
    base = {k: settings["complex"][k] for k in REQUIRED_SETTINGS}
    for tag in ("host", "guest"):
        for key in REQUIRED_SETTINGS:
            if settings[tag][key] != base[key]:
                fails.append(f"setting {key} differs between complex and {tag}: "
                             f"{base[key]!r} vs {settings[tag][key]!r}")

    family = base["basis_family"]
    for tag, p in parsed.items():
        check_kinds(p, family, fails)
        if p["kinds"].get("Zr") and family == "TZV2P":
            if p["kinds"]["Zr"].get("BASIS_SET") != "TZV2P-MOLOPT-SR-GTH":
                fails.append(f"{tag}: Zr basis is not TZV2P-MOLOPT-SR-GTH")
            if p["kinds"]["Zr"].get("POTENTIAL") != "GTH-PBE-q12":
                fails.append(f"{tag}: Zr potential is not GTH-PBE-q12")
        check_data_files(p, probe, fails, notes)
        if "E_int" in p["raw"] or "Eint" in p["raw"]:
            fails.append(f"{tag}: input text mentions E_int")

    expected_charge = {"complex": man["charge_complex"], "host": 0,
                       "guest": man["charge_guest"]}
    for tag in ("complex", "host", "guest"):
        got = settings[tag]["charge"]
        if got is None or int(got) != expected_charge[tag]:
            fails.append(f"{tag}: CHARGE {got} != expected {expected_charge[tag]}")
        if str(settings[tag]["multiplicity"]) != "1":
            fails.append(f"{tag}: MULTIPLICITY {settings[tag]['multiplicity']} != 1")
        if settings[tag]["run_type"] != "ENERGY":
            fails.append(f"{tag}: RUN_TYPE {settings[tag]['run_type']} != ENERGY")
        if settings[tag]["periodic"] != "NONE" or settings[tag]["poisson"] != "NONE":
            fails.append(f"{tag}: PERIODIC/POISSON is not NONE")
        if settings[tag]["vdw"] != "DFTD3(BJ)":
            fails.append(f"{tag}: vdW type {settings[tag]['vdw']} != DFTD3(BJ)")
        if settings[tag]["smear"] != "off":
            fails.append(f"{tag}: smearing is not OFF")

    if not man["charge_bookkeeping_ok"]:
        fails.append("manifest charge bookkeeping not ok")
    if man["charge_complex"] != man["charge_host"] + man["charge_guest"]:
        fails.append("complex charge != host + guest")

    source = ROOT / man["source_pose"]
    if not source.exists():
        fails.append(f"source pose missing: {man['source_pose']}")
        source_atoms = []
    else:
        if sha256_file(source) != man["source_xyz_sha256"]:
            fails.append("source XYZ SHA-256 changed since manifest")
        source_atoms = read_xyz(source)

    translation = tuple(man["translation_A"])
    if source_atoms:
        check_coords_against_source(parsed["complex"], source_atoms, translation, "complex", fails)
        check_coords_against_source(parsed["host"], source_atoms[:man["host_atoms"]],
                                    translation, "host", fails)
        check_coords_against_source(parsed["guest"], source_atoms[man["host_atoms"]:],
                                    translation, "guest", fails)
        if len(source_atoms) != man["complex_atoms"]:
            fails.append("manifest complex_atoms != source XYZ atom count")
        if tuple(parsed["host"]["coords"]) + tuple(parsed["guest"]["coords"]) != \
                tuple(parsed["complex"]["coords"]):
            fails.append("host + guest coordinates are not the complex coordinates in order")

    map_path = path / man["atom_map"]["path"]
    if map_path.exists():
        with map_path.open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        host_rows = [r for r in rows if r["fragment"] == "host"]
        guest_rows = [r for r in rows if r["fragment"] == "guest"]
        if [int(r["complex_index_1based"]) for r in host_rows] != list(range(1, man["host_atoms"] + 1)):
            fails.append("atom_map host indices are not 1..host_atoms")
        if [int(r["complex_index_1based"]) for r in guest_rows] != \
                list(range(man["host_atoms"] + 1, man["complex_atoms"] + 1)):
            fails.append("atom_map guest indices are not host_atoms+1..complex_atoms")
        if sha256_file(map_path) != man["atom_map"]["sha256"]:
            fails.append("atom_map.csv SHA-256 changed since manifest")
    else:
        fails.append("atom_map.csv missing")

    return {
        "kind": "fragment_set", "path": str(path.relative_to(ROOT)).replace("\\", "/"),
        "name": man["name"], "ok": not fails, "fails": fails, "notes": notes,
        "complex_atoms": man["complex_atoms"], "host_atoms": man["host_atoms"],
        "guest_atoms": man["guest_atoms"], "charges": expected_charge,
        "settings": settings["complex"], "execution": man.get("execution", "UNKNOWN"),
    }


def validate_upa_dir(path: Path, probe) -> dict:
    fails, notes = [], []
    summary = json.loads((path / "upa_qm_input_summary.json").read_text(encoding="utf-8"))
    with (path / "conformer_manifest_phase18.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        p = parse_input(ROOT / row["path"])
        label = Path(row["path"]).name
        s = settings_of(p)
        family = row.get("basis") or "TZV2P"
        if s["basis_family"] != family:
            fails.append(f"{label}: basis family {s['basis_family']} != {family}")
        check_kinds(p, family, fails)
        check_data_files(p, probe, fails, notes)
        if int(s["charge"]) != int(row["charge"]):
            fails.append(f"{label}: CHARGE {s['charge']} != {row['charge']}")
        if str(s["multiplicity"]) != "1":
            fails.append(f"{label}: MULTIPLICITY != 1")
        if s["smear"] != "off":
            fails.append(f"{label}: smearing is not OFF")
        if s["vdw"] != "DFTD3(BJ)":
            fails.append(f"{label}: vdW != DFTD3(BJ)")
        if len(p["coords"]) != int(row["n_atoms"]):
            fails.append(f"{label}: {len(p['coords'])} atoms != {row['n_atoms']}")
        if sha256_file(ROOT / row["path"]) != row["input_sha256"]:
            fails.append(f"{label}: input SHA-256 changed since manifest")
        src = ROOT / row["source_xyz"]
        if not src.exists():
            fails.append(f"{label}: source XYZ missing")
            continue
        if sha256_file(src) != row["source_xyz_sha256"]:
            fails.append(f"{label}: source XYZ SHA-256 changed")
        src_atoms = read_xyz(src)
        # Translation was recorded only in the comment; recover it from atom 1.
        if not p["coords"]:
            fails.append(f"{label}: empty coordinates")
            continue
        e0, x0, y0, z0 = p["coords"][0]
        trans = (x0 - src_atoms[0][1], y0 - src_atoms[0][2], z0 - src_atoms[0][3])
        check_coords_against_source(p, src_atoms, trans, label, fails)
    return {
        "kind": "upa_inputs", "path": str(path.relative_to(ROOT)).replace("\\", "/"),
        "ok": not fails, "fails": fails, "notes": notes, "n_inputs": len(rows),
        "execution": summary.get("execution", "UNKNOWN"),
    }


def load_probe(path: Path | None):
    if path and path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fragments", default="04_MOF_MCOF/Phase18_DFT/fragments")
    ap.add_argument("--upa", default="03_UPA分子研究/Phase18_UPA_QM")
    ap.add_argument("--probe",
                    default="00_项目管理/Phase18_CP2K运行时探测.json")
    ap.add_argument("--json", default="04_MOF_MCOF/Phase18_DFT/input_validation.json")
    args = ap.parse_args(argv)

    probe = load_probe(ROOT / args.probe)
    results = []
    frag_dir = ROOT / args.fragments
    if frag_dir.exists():
        for d in sorted(p for p in frag_dir.iterdir() if p.is_dir()):
            if (d / "fragment_manifest.json").exists():
                results.append(validate_fragment_set(d, probe))
    upa_dir = ROOT / args.upa
    if upa_dir.exists():
        for summary_path in sorted(upa_dir.rglob("upa_qm_input_summary.json")):
            results.append(validate_upa_dir(summary_path.parent, probe))

    ok = all(r["ok"] for r in results) and bool(results)
    dest = ROOT / args.json
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"phase": 18, "ok": ok, "n_sets": len(results),
                                "probe_used": bool(probe), "results": results},
                               indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for r in results:
        print(f"[{'PASS' if r['ok'] else 'FAIL'}] {r['kind']}: {r['path']}")
        for f in r["fails"]:
            print(f"    - {f}")
        for n in r["notes"]:
            print(f"    note: {n}")
    print(f"overall: {'PASS' if ok else 'FAIL'} ({len(results)} sets)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
