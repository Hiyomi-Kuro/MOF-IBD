#!/usr/bin/env python
"""Phase 22 250 vs 300 Ry per-atom force comparison with strict validity.

Phase 21 considered a force table "complete" as soon as it parsed at least one
atom (``bool(atoms)``).  That would have accepted a truncated table, a table
with duplicated indices, or a non-finite force.  This module requires all of:

1. force-table atom count equals the input atom count;
2. indices are exactly 1..N, no gaps and no duplicates;
3. every component is finite;
4. the two inputs have the same element sequence and the same coordinates;
5. both runs ended normally (``PROGRAM ENDED``, no abort/segfault);
6. SCF converged;
7. exit code is 0;
8. run type is ``ENERGY_FORCE``;
9. the input SHA matches the run record;
10. the two geometries are identical (<= 1e-9 A);
11. inputs declare the same method (cutoff, basis, XC, Poisson, box);
12. the 250 Ry reference is itself valid.

The acceptance thresholds are frozen *before* a 300 Ry result exists
(``--freeze-criteria``).  They are never edited after seeing 300 Ry numbers.

Usage:
    python phase22_force_compare.py --freeze-criteria
    python phase22_force_compare.py            # writes NOT_RUN while 300 is absent
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
F250_INP = ROOT / "03_UPA分子研究/Phase20_UPA_QM/forces/upa_neutral_c1_force250.inp"
F300_INP = ROOT / "03_UPA分子研究/Phase21_UPA_QM/forces/upa_neutral_c1_force300.inp"
CRITERIA = ROOT / "00_项目管理/Phase22_force_criteria.json"
OUTDIR = ROOT / "03_UPA分子研究/Phase22_UPA_QM/forces"
DETAIL_CSV = OUTDIR / "force250_300_per_atom.csv"
SUMMARY_JSON = OUTDIR / "force250_300_comparison.json"

_FLOAT = r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?"
_FORCE_RE = re.compile(rf"^\s*FORCES\|\s+(\d+)\s+({_FLOAT})\s+({_FLOAT})\s+({_FLOAT})\s+({_FLOAT})\s*$")
_FORCE_ANY = re.compile(r"^\s*FORCES\|\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s*$")


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rel(path: Path) -> str:
    p = Path(path).resolve()
    try:
        return p.relative_to(ROOT).as_posix()
    except ValueError:
        return p.as_posix()


def read_input(path: Path) -> dict:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    m = re.search(r"&COORD\n(.*?)&END COORD", text, re.S)
    if not m:
        raise ValueError(f"{path}: no &COORD block")
    atoms = []
    for line in m.group(1).splitlines():
        p = line.split()
        if len(p) >= 4:
            atoms.append((p[0], float(p[1]), float(p[2]), float(p[3])))

    def setting(pattern, default=None):
        hit = re.search(pattern, text)
        return hit.group(1) if hit else default

    run_type = setting(r"RUN_TYPE\s+(\S+)")
    return {
        "path": rel(path),
        "sha256": sha(path),
        "atoms": atoms,
        "n_atoms": len(atoms),
        "elements": [a[0] for a in atoms],
        "run_type": run_type,
        "cutoff_Ry": setting(r"CUTOFF\s+(\S+)"),
        "rel_cutoff_Ry": setting(r"REL_CUTOFF\s+(\S+)"),
        "psolver": setting(r"PSOLVER\s+(\S+)"),
        "charge": setting(r"CHARGE\s+(\S+)", "0"),
        "multiplicity": setting(r"MULTIPLICITY\s+(\S+)", "1"),
        "box": setting(r"ABC\s+(.+)"),
        "basis": re.findall(r"BASIS_SET\s+(\S+)", text),
        "potential": re.findall(r"POTENTIAL\s+(\S+)", text),
        "pbesol": "PBEsol" in text,
        "d3bj": "DFTD3(BJ)" in text,
    }


def parse_forces(path: Path, n_atoms: int | None = None) -> dict:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    marker = "FORCES| Atomic forces"
    positions = [m.start() for m in re.finditer(re.escape(marker), text)]
    if not positions:
        return {"complete": False, "reason": "no FORCES| Atomic forces table", "atoms": []}
    chunk = text[positions[-1]:]
    stop = chunk.find("FORCES| Total atomic force")
    if stop >= 0:
        chunk = chunk[:stop]
    atoms, problems = [], []
    for line in chunk.splitlines():
        m = _FORCE_ANY.match(line)
        if not m:
            continue
        idx = int(m.group(1))
        try:
            vals = [float(m.group(i)) for i in (2, 3, 4, 5)]
        except ValueError:
            problems.append(f"unparseable force at atom {idx}")
            continue
        if not all(math.isfinite(v) for v in vals):
            problems.append(f"non-finite force at atom {idx}")
            continue
        atoms.append({"index": idx, "fx": vals[0], "fy": vals[1], "fz": vals[2],
                      "fnorm": vals[3]})
    total = re.search(rf"FORCES\|\s*Total atomic force\s+({_FLOAT})", text)
    energy = re.search(rf"ENERGY\| Total FORCE_EVAL \( QS \) energy \[hartree\]\s+({_FLOAT})", text)
    indices = [a["index"] for a in atoms]
    if n_atoms is not None:
        if len(atoms) != n_atoms:
            problems.append(f"force table has {len(atoms)} atoms, input has {n_atoms}")
        if indices != list(range(1, n_atoms + 1)):
            problems.append("force indices are not exactly 1..N (missing, duplicate or reordered)")
    complete = not problems
    return {
        "complete": complete,
        "problems": problems,
        "n_atoms": len(atoms),
        "atoms": atoms,
        "energy_Ha": float(energy.group(1)) if energy else None,
        "total_atomic_force": float(total.group(1)) if total else None,
        "sha256": sha(path),
        "path": rel(path),
    }


def parse_run_output(path: Path) -> dict:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    run_type = re.search(r"GLOBAL\| Run type\s+(\S+)", text)
    scf_ok = ("SCF run converged" in text)
    scf_bad = ("SCF run NOT converged" in text or "SCF run failed to converge" in text)
    ended = "PROGRAM ENDED" in text
    aborted = any(token in text for token in ("[ABORT]", "SIGSEGV", "SEGFAULT",
                                              "MPI_ABORT"))
    return {"run_type": run_type.group(1) if run_type else None,
            "scf_converged": bool(scf_ok and not scf_bad),
            "scf_not_converged": scf_bad,
            "program_ended": ended,
            "aborted": aborted,
            "sha256": sha(path)}


def read_exit(path: Path):
    if not path.exists():
        return None
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except ValueError:
        return None


def read_resources(path: Path) -> dict:
    out = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            out[key.strip()] = value.strip()
    return out


def check_case(inp: Path, out: Path) -> dict:
    """Validity gate for one ENERGY_FORCE run."""
    failures, warnings = [], []
    input_info = read_input(inp)
    output_exists = out.exists()
    case = {"input": input_info, "output_exists": output_exists}
    if not output_exists:
        case.update({"valid": False, "failures": ["OUTPUT_MISSING"], "warnings": []})
        return case
    force = parse_forces(out, input_info["n_atoms"])
    run = parse_run_output(out)
    exit_code = read_exit(inp.with_suffix(".exit_code"))
    resources = read_resources(inp.with_suffix(".resources"))
    case.update({"force": force, "run": run, "exit_code": exit_code,
                 "resources": resources})

    if not force["complete"]:
        failures.extend(force["problems"] or ["FORCE_TABLE_INCOMPLETE"])
    if input_info["run_type"] != "ENERGY_FORCE":
        failures.append(f"INPUT_RUN_TYPE={input_info['run_type']}")
    if run["run_type"] != "ENERGY_FORCE":
        failures.append(f"OUTPUT_RUN_TYPE={run['run_type']}")
    if not run["program_ended"]:
        failures.append("PROGRAM_DID_NOT_END")
    if run["aborted"]:
        failures.append("ABORT_OR_SEGFAULT")
    if not run["scf_converged"]:
        failures.append("SCF_NOT_CONVERGED")
    if exit_code != 0:
        failures.append(f"EXIT_CODE={exit_code}")
    recorded = resources.get("input_sha256")
    if not recorded:
        failures.append("INPUT_SHA_NOT_IN_RUN_RECORD")
    elif recorded != input_info["sha256"]:
        failures.append("INPUT_SHA_MISMATCH")
    out_sha = sha(out)
    case["output_sha256"] = out_sha
    if resources.get("output_sha256") and resources["output_sha256"] != out_sha:
        failures.append("OUTPUT_SHA_MISMATCH")
    elif not resources.get("output_sha256"):
        warnings.append("OUTPUT_SHA_NOT_RECORDED_IN_RUN")
    case.update({"valid": not failures, "failures": failures, "warnings": warnings})
    return case


def same_geometry(a: dict, b: dict, tol: float = 1e-9) -> tuple:
    if a["n_atoms"] != b["n_atoms"]:
        return False, f"atom count {a['n_atoms']} vs {b['n_atoms']}"
    if a["elements"] != b["elements"]:
        return False, "element sequence differs"
    worst = max(abs(x - y) for pa, pb in zip(a["atoms"], b["atoms"])
                for x, y in zip(pa[1:], pb[1:]))
    return worst <= tol, worst


def same_method(a: dict, b: dict) -> tuple:
    keys = ("cutoff_Ry", "rel_cutoff_Ry", "psolver", "charge", "multiplicity", "box")
    diffs = [k for k in keys if str(a.get(k)) != str(b.get(k))]
    if a["basis"] != b["basis"]:
        diffs.append("basis")
    if a["potential"] != b["potential"]:
        diffs.append("potential")
    if a["pbesol"] != b["pbesol"]:
        diffs.append("pbesol")
    if a["d3bj"] != b["d3bj"]:
        diffs.append("d3bj")
    return not diffs, diffs


def _corr(xs, ys):
    n = len(xs)
    if n < 2:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    vx = sum((x - mx) ** 2 for x in xs)
    vy = sum((y - my) ** 2 for y in ys)
    return cov / math.sqrt(vx * vy) if vx > 0 and vy > 0 else None


def compare_valid(a: dict, b: dict) -> dict:
    fa, fb = a["force"]["atoms"], b["force"]["atoms"]
    per_atom, comps_a, comps_b = [], [], []
    for ia, ib in zip(fa, fb):
        if ia["index"] != ib["index"]:
            raise ValueError(f"atom index mismatch {ia['index']} vs {ib['index']}")
        d = [ib["fx"] - ia["fx"], ib["fy"] - ia["fy"], ib["fz"] - ia["fz"]]
        comps_a += [ia["fx"], ia["fy"], ia["fz"]]
        comps_b += [ib["fx"], ib["fy"], ib["fz"]]
        per_atom.append({
            "atom_index": ia["index"],
            "element": a["input"]["elements"][ia["index"] - 1],
            "F250x": ia["fx"], "F250y": ia["fy"], "F250z": ia["fz"],
            "F300x": ib["fx"], "F300y": ib["fy"], "F300z": ib["fz"],
            "dFx": d[0], "dFy": d[1], "dFz": d[2],
            "delta_norm": math.sqrt(sum(x * x for x in d)),
            "F250_norm": math.sqrt(ia["fx"] ** 2 + ia["fy"] ** 2 + ia["fz"] ** 2),
            "F300_norm": math.sqrt(ib["fx"] ** 2 + ib["fy"] ** 2 + ib["fz"] ** 2),
        })
    n = len(comps_a)
    diffs = [b - a for a, b in zip(comps_a, comps_b)]
    rms_diff = math.sqrt(sum(d * d for d in diffs) / n)
    rms_ref = math.sqrt(sum(x * x for x in comps_a) / n)
    mask = [abs(x) >= 1e-3 for x in comps_a]
    rms_diff_m = math.sqrt(sum(d * d for d, m in zip(diffs, mask) if m) /
                           max(1, sum(mask)))
    rms_ref_m = math.sqrt(sum(x * x for x, m in zip(comps_a, mask) if m) /
                          max(1, sum(mask)))
    vec = [p["delta_norm"] for p in per_atom]
    return {
        "n_atoms": len(per_atom),
        "max_component_error_Ha_bohr": max(abs(d) for d in diffs),
        "rms_component_error_Ha_bohr": rms_diff,
        "max_vector_norm_delta_Ha_bohr": max(vec),
        "rms_vector_norm_delta_Ha_bohr": math.sqrt(sum(v * v for v in vec) / len(vec)),
        "force_component_correlation": _corr(comps_a, comps_b),
        "rms_component_error_relative": (rms_diff / rms_ref) if rms_ref else None,
        "rms_component_error_relative_nonzero": (rms_diff_m / rms_ref_m) if rms_ref_m else None,
        "max_component_relative_to_max_F250": (max(abs(d) for d in diffs) /
                                              max(abs(x) for x in comps_a)
                                              if max(abs(x) for x in comps_a) else None),
        "max_abs_F250_component": max(abs(x) for x in comps_a),
        "rms_F250_component": rms_ref,
        "near_zero_components_lt_1e-3": sum(1 for x in comps_a if abs(x) < 1e-3),
        "near_zero_components_lt_1e-2": sum(1 for x in comps_a if abs(x) < 1e-2),
        "energy_250_Ha": a["force"]["energy_Ha"],
        "energy_300_Ha": b["force"]["energy_Ha"],
        "energy_delta_kcal": ((b["force"]["energy_Ha"] - a["force"]["energy_Ha"]) * 627.5094740631
                              if a["force"]["energy_Ha"] is not None
                              and b["force"]["energy_Ha"] is not None else None),
        "max_total_force_250": a["force"]["total_atomic_force"],
        "max_total_force_300": b["force"]["total_atomic_force"],
        "wall_seconds_250": a["resources"].get("wall_seconds"),
        "wall_seconds_300": b["resources"].get("wall_seconds"),
        "peak_rss_mb_250": a["resources"].get("peak_rss_mb"),
        "peak_rss_mb_300": b["resources"].get("peak_rss_mb"),
        "peak_rss_source_250": a["resources"].get("peak_rss_source"),
        "peak_rss_source_300": b["resources"].get("peak_rss_source"),
        "per_atom": per_atom,
    }


def freeze_criteria(force250: dict, path: Path = CRITERIA) -> dict:
    if path.exists():
        raise SystemExit(f"criteria already frozen: {path}; refusing to overwrite")
    comps = [c for atom in force250["atoms"] for c in (atom["fx"], atom["fy"], atom["fz"])]
    rms = math.sqrt(sum(x * x for x in comps) / len(comps))
    criteria = {
        "phase": 22,
        "frozen_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "reference": {
            "input": F250_INP.relative_to(ROOT).as_posix(),
            "input_sha256": sha(F250_INP),
            "output_sha256": force250["sha256"],
            "n_atoms": force250["n_atoms"],
            "max_abs_component_Ha_bohr": max(abs(x) for x in comps),
            "rms_component_Ha_bohr": rms,
            "near_zero_components_lt_1e-3": sum(1 for x in comps if abs(x) < 1e-3),
            "near_zero_components_lt_1e-2": sum(1 for x in comps if abs(x) < 1e-2),
        },
        "criteria": {
            "rms_component_error_relative_nonzero": {"operator": "<=", "value": 0.05},
            "max_component_error_Ha_bohr": {"operator": "<=", "value": 1.0e-4},
            "force_component_correlation": {"operator": ">=", "value": 0.999},
        },
        "definitions": {
            "rms_component_error_relative_nonzero": (
                "RMS(F300-F250) / RMS(F250) over Cartesian components with |F250| >= 1e-3 "
                "Ha/bohr; components below that are judged by absolute error only"),
            "max_component_error_Ha_bohr": "max |F300_c - F250_c| over all 3N components",
            "force_component_correlation": "Pearson r over all 3N components",
        },
        "applicability_note": (
            "250 Ry is a reference geometry/level, not a production cutoff. Passing these "
            "criteria validates cutoff force convergence only; it is not a basis-set "
            "convergence claim."),
        "immutable_after": "no edit after a 300 Ry comparison exists",
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(criteria, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return criteria


def evaluate(criteria: dict, comparison: dict) -> dict:
    c = criteria["criteria"]
    checks = {}
    for key, rule in c.items():
        value = comparison.get(key)
        if value is None:
            checks[key] = {"value": None, "pass": False, "rule": rule}
            continue
        ok = value <= rule["value"] if rule["operator"] == "<=" else value >= rule["value"]
        checks[key] = {"value": value, "pass": bool(ok), "rule": rule}
    return {"checks": checks, "pass": all(x["pass"] for x in checks.values())}


def write_detail(comparison: dict, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    fields = list(comparison["per_atom"][0])
    with dest.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(comparison["per_atom"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force250", default=F250_INP.relative_to(ROOT).as_posix())
    ap.add_argument("--force300", default=F300_INP.relative_to(ROOT).as_posix())
    ap.add_argument("--criteria", default=CRITERIA.relative_to(ROOT).as_posix())
    ap.add_argument("--freeze-criteria", action="store_true")
    ap.add_argument("--json", default=SUMMARY_JSON.relative_to(ROOT).as_posix())
    ap.add_argument("--csv", default=DETAIL_CSV.relative_to(ROOT).as_posix())
    args = ap.parse_args(argv)

    f250 = ROOT / args.force250
    f300 = ROOT / args.force300
    criteria_path = ROOT / args.criteria

    if args.freeze_criteria:
        criteria = freeze_criteria(parse_forces(f250.with_suffix(".out"), 46), criteria_path)
        print(json.dumps({"frozen": str(criteria_path), "criteria": criteria["criteria"]},
                         indent=2))
        return 0

    if not criteria_path.exists():
        raise SystemExit(f"criteria not frozen: {criteria_path} (run --freeze-criteria first)")

    case250 = check_case(f250, f250.with_suffix(".out"))
    case300 = check_case(f300, f300.with_suffix(".out"))
    same_geom, geom_detail = same_geometry(case250["input"], case300["input"])
    same_meth, method_diffs = same_method(case250["input"], case300["input"])

    result = {
        "phase": 22,
        "criteria_file": criteria_path.relative_to(ROOT).as_posix(),
        "criteria_sha256": sha(criteria_path),
        "force250": {k: v for k, v in case250.items() if k != "force"},
        "force300": {k: v for k, v in case300.items() if k != "force"},
        "geometry_identical": same_geom,
        "geometry_detail_A": geom_detail,
        "same_method": same_meth,
        "method_differences": method_diffs,
        "status": None,
        "comparison": None,
    }
    if case250.get("force"):
        result["force250"]["force_table"] = {
            "complete": case250["force"]["complete"],
            "n_atoms": case250["force"]["n_atoms"],
            "problems": case250["force"]["problems"]}
    if case300.get("force"):
        result["force300"]["force_table"] = {
            "complete": case300["force"]["complete"],
            "n_atoms": case300["force"]["n_atoms"],
            "problems": case300["force"]["problems"]}

    blocking = (case250["failures"] + case300["failures"] +
                ([] if same_geom else [f"GEOMETRY_DIFFERS:{geom_detail}"]) +
                ([] if same_meth else [f"METHOD_DIFFERS:{method_diffs}"]))
    if not (f300.with_suffix(".out")).exists():
        result["status"] = "NOT_RUN"
        result["reason"] = ("300 Ry output absent. The local resource gate refuses the job; "
                            "the input is a prepared HPC job, not a precision check.")
    elif blocking:
        result["status"] = "INVALID"
        result["reason"] = "; ".join(blocking)
    else:
        comparison = compare_valid(case250, case300)
        evaluation = evaluate(json.loads(criteria_path.read_text(encoding="utf-8")), comparison)
        result["comparison"] = {k: v for k, v in comparison.items() if k != "per_atom"}
        result["evaluation"] = evaluation
        result["status"] = "PASS" if evaluation["pass"] else "FAIL"
        write_detail(comparison, ROOT / args.csv)

    dest = ROOT / args.json
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"],
                      "geometry_identical": same_geom,
                      "case250_failures": case250["failures"],
                      "case300_failures": case300["failures"],
                      "criteria_file": result["criteria_file"]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
