#!/usr/bin/env python
"""Phase 23 Neutral UPA optimizer-screen and GEO_OPT evidence analyzer.

Two jobs:

1. ``--plan``: parse the four 20-step screen candidates and rank them on force
   reduction, four-criterion trends, trust radius, energy oscillation, SCF
   stability, geometry sanity and resource use.  A lowest total energy is not
   used as a selection criterion, and no winner is forced when the evidence is
   weak.
2. ``--geo-opt``: validate one GEO_OPT run and write the ``geometry_evidence``
   JSON that the C16 builder and the HPC gate require.  A converged status
   needs the four criteria and the four CP2K flags, not just a completion
   marker.

Nothing is computed here; the module reads real CP2K artefacts and refuses to
invent values when they are absent.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import phase21_collect_cp2k as collect
import phase22_topology as topo

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "03_UPA分子研究/Phase23_UPA_QM/optimizers/screening_plan.csv"
ANALYSIS = ROOT / "03_UPA分子研究/Phase23_UPA_QM/optimizer_screen_analysis.json"
CSV_OUT = ROOT / "03_UPA分子研究/Phase23_UPA_QM/optimizer_screen_analysis.csv"
REFERENCE_GEOM = ROOT / "03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz"
MOL2 = ROOT / "03_UPA分子研究/Phase15_UPA_ForceField/neutral/UPA_neutral_gaff2.mol2"
CRITERIA = ("MAX_DR", "RMS_DR", "MAX_FORCE", "RMS_FORCE")
LIMITS = {"max_dr": 0.003, "rms_dr": 0.0015, "max_force": 0.00045, "rms_force": 0.0003}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(path: Path) -> str:
    p = Path(path).resolve()
    try:
        return p.relative_to(ROOT).as_posix()
    except ValueError:
        return p.as_posix()


def read_resources(path: Path) -> dict:
    out = {}
    if not Path(path).exists():
        return out
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def read_frames(path: Path) -> list:
    """All frames of a CP2K ``-pos-1.xyz`` trajectory."""
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    frames, i = [], 0
    while i < len(lines):
        parts = lines[i].split()
        if len(parts) != 1:
            i += 1
            continue
        try:
            n = int(parts[0])
        except ValueError:
            i += 1
            continue
        comment = lines[i + 1] if i + 1 < len(lines) else ""
        atoms = []
        ok = True
        for line in lines[i + 2:i + 2 + n]:
            p = line.split()
            if len(p) < 4:
                ok = False
                break
            try:
                atoms.append((p[0], float(p[1]), float(p[2]), float(p[3])))
            except ValueError:
                ok = False
                break
        if ok and len(atoms) == n:
            frames.append({"comment": comment, "atoms": atoms})
            i += 2 + n
        else:
            i += 1
    return frames


def restart_coords(path: Path) -> list:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    m = re.search(r"&COORD(.*?)&END COORD", text, re.S)
    if not m:
        return []
    atoms = []
    for line in m.group(1).splitlines():
        p = line.split("#", 1)[0].split()
        if len(p) >= 4:
            try:
                atoms.append((p[0], float(p[1]), float(p[2]), float(p[3])))
            except ValueError:
                continue
    return atoms


def max_coord_delta(a, b) -> float | None:
    if not a or not b or len(a) != len(b):
        return None
    return max(abs(x - y) for pa, pb in zip(a, b) for x, y in zip(pa[1:], pb[1:]))


def bond_deviation(atoms, reference, bonds) -> dict:
    if not bonds:
        return {"max_delta_A": None, "n_bonds": 0, "worst": None}
    worst, worst_pair = -1.0, None
    for a, b in bonds:
        i, j = a - 1, b - 1
        d = abs(math.dist(atoms[i][1:], atoms[j][1:]) -
                math.dist(reference[i][1:], reference[j][1:]))
        if d > worst:
            worst, worst_pair = d, (a, b)
    return {"max_delta_A": worst, "n_bonds": len(bonds), "worst_bond": worst_pair}


def _oligomer_energy(blocks):
    return [b["energy_Ha"] for b in blocks if b.get("energy_Ha") is not None]


def _oscillation(energies) -> float:
    if len(energies) < 3:
        return 0.0
    ups = sum(1 for a, b in zip(energies, energies[1:]) if b - a > 1e-6)
    return ups / (len(energies) - 1)


def output_flags(out: Path, record: dict | None = None) -> dict:
    """Normalise the end-marker / abort / SCF flags for both collectors."""
    text = Path(out).read_text(encoding="utf-8", errors="replace") if Path(out).exists() else ""
    record = record or {}
    scf_not = bool(record.get("scf_not_converged")) or "SCF run NOT converged" in text
    return {
        "program_ended": "PROGRAM ENDED" in text,
        "aborted": any(token in text for token in
                       ("[ABORT]", "SIGSEGV", "SEGFAULT", "MPI_ABORT")),
        "scf_not_converged": scf_not,
        "scf_converged": bool(record.get("scf_converged")) and not scf_not,
        "has_input_error": bool(record.get("has_input_error")),
    }


def analyze_geo_opt(inp: Path, *, reference_atoms=None, bonds=None) -> dict:
    inp = Path(inp)
    out = inp.with_suffix(".out")
    stem = inp.with_suffix("")
    pos = Path(str(stem) + "-pos-1.xyz")
    restart = Path(str(stem) + "-1.restart")
    wfn = Path(str(stem) + "-RESTART.wfn")
    res = read_resources(inp.with_suffix(".resources"))
    record = collect.parse_out(out) if out.exists() else {}
    flags = output_flags(out, record)
    exit_code = None
    if inp.with_suffix(".exit_code").exists():
        try:
            exit_code = int(inp.with_suffix(".exit_code").read_text().strip())
        except ValueError:
            exit_code = None
    frames = read_frames(pos) if pos.exists() else []
    last = frames[-1]["atoms"] if frames else []
    last_sha = sha(pos) if pos.exists() else ""
    r_atoms = restart_coords(restart) if restart.exists() else []
    ref = reference_atoms
    if ref is None and REFERENCE_GEOM.exists():
        _, ref = topo.read_xyz(REFERENCE_GEOM)
    if bonds is None:
        try:
            _, bonds = topo.parse_mol2_graph(MOL2)
        except Exception:  # noqa: BLE001
            bonds = None
    bond = bond_deviation(last, ref, bonds) if last and ref else {"max_delta_A": None}

    criteria = record.get("geo_opt_criteria") or {}
    criteria_pass = bool(record.get("geo_opt_criteria_pass"))
    flags_pass = bool(record.get("geo_opt_criteria_flags_pass"))
    steps = record.get("geo_opt_steps_completed")
    return {
        "input": rel(inp), "input_sha256": sha(inp),
        "output": rel(out), "output_sha256": sha(out) if out.exists() else "",
        "exit_code": exit_code,
        "program_ended": flags["program_ended"],
        "aborted": flags["aborted"],
        "scf_converged": flags["scf_converged"],
        "scf_not_converged_blocks": 1 if flags["scf_not_converged"] else 0,
        "has_input_error": flags["has_input_error"],
        "run_type": record.get("run_type"),
        "geo_opt_completed": bool(record.get("geo_opt_completed")),
        "geo_opt_hit_max_iter": bool(record.get("geo_opt_hit_max_iter")),
        "steps_completed": steps,
        "criteria": criteria,
        "criteria_pass": criteria_pass,
        "criteria_flags_pass": flags_pass,
        "geo_opt_converged": bool(record.get("geo_opt_converged")),
        "n_atoms": len(last),
        "elements": [a[0] for a in last],
        "reference_elements": [a[0] for a in ref] if ref else [],
        "elements_match_reference": bool(ref and last and
                                         [a[0] for a in last] == [a[0] for a in ref]),
        "trajectory": {"path": rel(pos), "sha256": last_sha, "n_frames": len(frames)},
        "last_frame": {"path": rel(pos), "sha256": last_sha, "n_atoms": len(last)},
        "restart": {"path": rel(restart), "sha256": sha(restart) if restart.exists() else "",
                    "bytes": restart.stat().st_size if restart.exists() else 0,
                    "coord_max_delta_vs_last_frame_A": max_coord_delta(r_atoms, last)},
        "wfn": {"path": rel(wfn), "sha256": sha(wfn) if wfn.exists() else "",
                "bytes": wfn.stat().st_size if wfn.exists() else 0},
        "bond_check": bond,
        "energy_series_Ha": _oligomer_energy(record.get("opt_blocks") or []),
        "resources": res,
    }


def validate_geo_evidence(ev: dict) -> list:
    """Reasons why a geometry-evidence record cannot be used for C16."""
    problems = []
    if not ev.get("output_sha256"):
        problems.append("OUTPUT_MISSING")
    if ev.get("exit_code") != 0:
        problems.append(f"EXIT_CODE={ev.get('exit_code')}")
    if not ev.get("program_ended"):
        problems.append("PROGRAM_DID_NOT_END")
    if ev.get("aborted"):
        problems.append("ABORTED")
    if not ev.get("scf_converged") or ev.get("scf_not_converged_blocks"):
        problems.append("SCF_NOT_CONVERGED")
    if not ev.get("geo_opt_completed"):
        problems.append("GEO_OPT_NOT_COMPLETED")
    if ev.get("geo_opt_hit_max_iter"):
        problems.append("GEO_OPT_HIT_MAX_ITER")
    if not ev.get("criteria_pass"):
        problems.append("FOUR_CRITERIA_NOT_PASS")
    if not ev.get("criteria_flags_pass"):
        problems.append("CP2K_FLAGS_NOT_ALL_YES")
    if ev.get("n_atoms") != 46:
        problems.append(f"ATOM_COUNT={ev.get('n_atoms')}")
    if not ev.get("elements_match_reference"):
        problems.append("ELEMENT_ORDER_DIFFERS")
    if not ev.get("trajectory", {}).get("sha256"):
        problems.append("TRAJECTORY_MISSING")
    if not ev.get("restart", {}).get("sha256"):
        problems.append("RESTART_MISSING")
    delta = ev.get("restart", {}).get("coord_max_delta_vs_last_frame_A")
    if delta is None or delta > 1e-3:
        problems.append(f"RESTART_COORD_DELTA={delta}")
    return problems


def geo_evidence(ev: dict) -> dict:
    problems = validate_geo_evidence(ev)
    return {
        "kind": "geometry_evidence",
        "phase": 23,
        "status": "GEO_OPT_CONVERGED" if not problems else "GEO_OPT_NOT_CONVERGED",
        "reasons": problems,
        "input": ev["input"], "input_sha256": ev["input_sha256"],
        "output": ev["output"], "output_sha256": ev["output_sha256"],
        "exit_code": ev["exit_code"],
        "program_ended": ev["program_ended"],
        "scf_converged": ev["scf_converged"],
        "geo_opt_completed": ev["geo_opt_completed"],
        "criteria": ev["criteria"], "criteria_pass": ev["criteria_pass"],
        "criteria_flags_pass": ev["criteria_flags_pass"],
        "n_atoms": ev["n_atoms"], "elements": ev["elements"],
        "final_xyz": ev["last_frame"]["path"],
        "final_xyz_sha256": ev["last_frame"]["sha256"],
        "last_frame_sha256": ev["trajectory"]["sha256"],
        "trajectory": ev["trajectory"], "restart": ev["restart"], "wfn": ev["wfn"],
        "bond_check": ev["bond_check"],
        "frequency_verified": False,
        "note": ("GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED: convergence of the four "
                 "gradients/displacements does not prove a local minimum without a "
                 "Hessian."),
    }


def analyze_candidate(row: dict, *, reference_atoms, bonds, root: Path = ROOT) -> dict:
    inp = Path(root) / row["input"]
    out = inp.with_suffix(".out")
    stem = inp.with_suffix("")
    pos = Path(str(stem) + "-pos-1.xyz")
    wfn = Path(str(stem) + "-RESTART.wfn")
    restart = Path(str(stem) + "-1.restart")
    res_path = inp.with_suffix(".resources")
    res = {}
    if res_path.exists():
        for line in res_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                res[k.strip()] = v.strip()
    base = {
        "label": row["label"], "job_id": row["job_id"],
        "project": f"phase23_{row['job_id']}",
        "optimizer": row["optimizer"],
        "trust_radius_A": row.get("trust_radius_A") or None,
        "max_iter": int(row["max_iter"]), "cutoff_Ry": row["cutoff_Ry"],
        "input": rel(inp), "input_sha256": row["input_sha256"],
        "output_present": out.exists(),
        "wfn_nonempty": bool(wfn.exists() and wfn.stat().st_size > 0),
        "restart_nonempty": bool(restart.exists() and restart.stat().st_size > 0),
        "trajectory_complete": False,
        "output_valid": False,
    }
    if not out.exists():
        base.update({"status": "WAIT_SCREEN_OUTPUT", "reasons": ["OUTPUT_MISSING"]})
        return base
    analyzed = analyze_geo_opt(inp, reference_atoms=reference_atoms, bonds=bonds)
    frames = read_frames(pos) if pos.exists() else []
    last = frames[-1]["atoms"] if frames else []
    steps = analyzed.get("steps_completed") or 0
    base["trajectory_complete"] = bool(frames and len(last) == 46 and len(frames) >= steps)
    base["wfn"] = analyzed["wfn"]
    base["restart"] = analyzed["restart"]
    base["last_frame"] = analyzed["last_frame"]
    base["steps_completed"] = steps
    base["n_frames"] = len(frames)
    base["output_sha256"] = analyzed["output_sha256"]
    base["exit_code"] = analyzed["exit_code"]
    base["scf_failures"] = analyzed.get("scf_not_converged_blocks") or 0
    base["program_ended"] = analyzed["program_ended"]
    base["bond_check"] = analyzed["bond_check"]
    blocks = collect.parse_opt_blocks(out.read_text(encoding="utf-8", errors="replace"))
    series = {
        "energy_Ha": [b.get("energy_Ha") for b in blocks],
        "max_force": [b.get("max_force") for b in blocks],
        "rms_force": [b.get("rms_force") for b in blocks],
        "max_dr": [b.get("max_dr") for b in blocks],
        "rms_dr": [b.get("rms_dr") for b in blocks],
        "trust_radius": [b.get("trust_radius") for b in blocks],
        "step_size": [b.get("step_size") for b in blocks],
    }
    base["series"] = series
    reasons = []
    if analyzed["exit_code"] != 0:
        reasons.append(f"EXIT_CODE={analyzed['exit_code']}")
    if analyzed["aborted"]:
        reasons.append("ABORTED")
    if not analyzed["program_ended"]:
        reasons.append("PROGRAM_DID_NOT_END")
    if base["scf_failures"]:
        reasons.append("SCF_FAILURE")
    if not base["trajectory_complete"]:
        reasons.append("TRAJECTORY_INCOMPLETE")
    if not base["wfn_nonempty"]:
        reasons.append("WFN_MISSING_OR_EMPTY")
    if not base["restart_nonempty"]:
        reasons.append("RESTART_MISSING_OR_EMPTY")
    if not analyzed["elements_match_reference"]:
        reasons.append("ELEMENT_ORDER_DIFFERS")
    bond_delta = (analyzed.get("bond_check") or {}).get("max_delta_A")
    if bond_delta is not None and bond_delta > 0.35:
        reasons.append(f"BOND_LENGTH_CHANGED:{bond_delta:.3f}A")
    if res.get("output_sha256") and res["output_sha256"] != analyzed["output_sha256"]:
        reasons.append("OUTPUT_SHA_MISMATCH")
    if not res.get("output_sha256"):
        reasons.append("OUTPUT_SHA_NOT_RECORDED")
    if res.get("input_sha256") and res["input_sha256"] != row["input_sha256"]:
        reasons.append("INPUT_SHA_MISMATCH")
    base.update({
        "output_valid": not reasons,
        "reasons": reasons,
        "status": ("SCREEN_CANDIDATE_VALID" if not reasons else "SCREEN_CANDIDATE_INVALID"),
        "wall_seconds": res.get("wall_seconds"),
        "peak_rss_mb": res.get("peak_rss_mb"),
        "peak_rss_source": res.get("peak_rss_source"),
        "metrics": _metrics(series, analyzed, base),
    })
    return base


def _first_last(values):
    vals = [v for v in values if v is not None]
    return (vals[0], vals[-1]) if vals else (None, None)


def _metrics(series, analyzed, base) -> dict:
    out = {}
    for key in ("max_force", "rms_force", "max_dr", "rms_dr"):
        first, last = _first_last(series.get(key) or [])
        out[f"{key}_first"] = first
        out[f"{key}_last"] = last
        out[f"{key}_relative_reduction"] = ((first - last) / first
                                            if first and first > 0 and last is not None else None)
    energies = [e for e in series.get("energy_Ha") or [] if e is not None]
    out["energy_first_Ha"] = energies[0] if energies else None
    out["energy_last_Ha"] = energies[-1] if energies else None
    out["energy_range_Ha"] = (max(energies) - min(energies)) if energies else None
    out["energy_oscillation_fraction"] = _oscillation(energies)
    trusts = [t for t in series.get("trust_radius") or [] if t is not None]
    out["trust_radius_max_A"] = max(trusts) if trusts else None
    out["trust_radius_final_A"] = trusts[-1] if trusts else None
    out["bond_max_delta_A"] = (analyzed.get("bond_check") or {}).get("max_delta_A")
    out["scf_failures"] = base.get("scf_failures") or 0
    return out


def _score(c: dict, wall_max: float) -> float:
    m = c.get("metrics") or {}
    rf = m.get("max_force_relative_reduction")
    rr = m.get("rms_force_relative_reduction")
    rd = m.get("max_dr_relative_reduction")
    if rf is None or rr is None or rd is None:
        return 0.0
    osc = m.get("energy_oscillation_fraction") or 0.0
    scf = 0.0 if c.get("scf_failures") else 1.0
    bond = m.get("bond_max_delta_A")
    geom = 1.0 if bond is not None and bond <= 0.2 else 0.0
    try:
        wall = float(c.get("wall_seconds") or 0.0)
    except (TypeError, ValueError):
        wall = 0.0
    res = 1.0 - (wall / wall_max) if wall_max > 0 else 0.5
    return round(0.35 * max(0.0, min(1.0, rf))
                 + 0.20 * max(0.0, min(1.0, rr))
                 + 0.15 * max(0.0, min(1.0, rd))
                 + 0.10 * (1.0 - min(1.0, osc))
                 + 0.10 * scf + 0.05 * geom + 0.05 * max(0.0, res), 6)


def analyze_plan(plan_path: Path = PLAN, root: Path = ROOT) -> dict:
    if not Path(plan_path).exists():
        return {
            "phase": 23, "plan": rel(plan_path), "plan_sha256": "",
            "status": "WAIT_SCREEN_INPUT", "selected": None,
            "no_winner_reason": ("no screening plan exists; the cutoff force QC must "
                                 "pass before screen inputs are built"),
            "selection_rule": {}, "candidates": [],
        }
    with Path(plan_path).open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    _, reference = topo.read_xyz(REFERENCE_GEOM)
    _, bonds = topo.parse_mol2_graph(MOL2)
    candidates = [analyze_candidate(r, reference_atoms=reference, bonds=bonds, root=root)
                  for r in rows]
    walls = []
    for c in candidates:
        try:
            walls.append(float(c.get("wall_seconds") or 0))
        except (TypeError, ValueError):
            pass
    wall_max = max(walls) if walls else 0.0
    for c in candidates:
        c["score"] = _score(c, wall_max) if c.get("output_valid") else 0.0
    valid = sorted([c for c in candidates if c.get("output_valid")],
                   key=lambda c: c["score"], reverse=True)
    selected, reason = None, None
    if not any(c.get("output_present") for c in candidates):
        status = "WAIT_SCREEN_OUTPUT"
        reason = "no screen output exists"
    elif not valid:
        status = "SCREEN_FAILED"
        reason = "no candidate produced a valid screen output"
    else:
        status = "SCREEN_COMPLETE"
        best = valid[0]
        second = valid[1]["score"] if len(valid) > 1 else None
        rf = (best.get("metrics") or {}).get("max_force_relative_reduction") or 0.0
        margin_ok = second is None or (best["score"] - second) >= 0.02
        if rf >= 0.05 and margin_ok:
            selected = best["label"]
        else:
            reason = ("no candidate shows both a >=5% MAX_FORCE reduction and a "
                      ">=0.02 score margin; no winner is forced")
    report = {
        "phase": 23,
        "plan": rel(plan_path),
        "plan_sha256": sha(plan_path),
        "status": status,
        "selected": selected,
        "no_winner_reason": reason,
        "selection_rule": {
            "score": ("0.35*MAX_FORCE reduction + 0.20*RMS_FORCE reduction + "
                      "0.15*MAX_DR reduction + 0.10*(1-energy oscillation) + "
                      "0.10*SCF stability + 0.05*geometry sanity + "
                      "0.05*resource efficiency"),
            "minimum_max_force_reduction": 0.05,
            "minimum_score_margin_over_second": 0.02,
            "note": "total energy alone is never the selection criterion",
        },
        "candidates": candidates,
    }
    return report


def write_csv(report: dict, dest: Path) -> None:
    fields = ["label", "job_id", "optimizer", "trust_radius_A", "status", "score",
              "output_valid", "steps_completed", "n_frames", "wfn_nonempty",
              "restart_nonempty", "trajectory_complete", "max_force_first",
              "max_force_last", "max_force_relative_reduction",
              "rms_force_relative_reduction", "max_dr_relative_reduction",
              "energy_oscillation_fraction", "trust_radius_max_A",
              "bond_max_delta_A", "wall_seconds", "peak_rss_mb", "reasons"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for c in report["candidates"]:
            m = c.get("metrics") or {}
            row = {k: c.get(k) for k in fields}
            for key in ("max_force_first", "max_force_last", "max_force_relative_reduction",
                        "rms_force_relative_reduction", "max_dr_relative_reduction",
                        "energy_oscillation_fraction", "trust_radius_max_A",
                        "bond_max_delta_A"):
                row[key] = m.get(key)
            row["reasons"] = ";".join(c.get("reasons") or [])
            w.writerow(row)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--plan", default=str(PLAN.relative_to(ROOT)))
    ap.add_argument("--json", default=str(ANALYSIS.relative_to(ROOT)))
    ap.add_argument("--csv", default=str(CSV_OUT.relative_to(ROOT)))
    ap.add_argument("--geo-opt", default=None,
                    help="validate one GEO_OPT input and write geometry evidence")
    ap.add_argument("--evidence", default=None)
    args = ap.parse_args(argv)
    if args.geo_opt:
        if not args.evidence:
            raise SystemExit("--geo-opt requires --evidence")
        ev = geo_evidence(analyze_geo_opt(ROOT / args.geo_opt))
        dest = ROOT / args.evidence
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(ev, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({"status": ev["status"], "reasons": ev["reasons"]}, indent=2))
        return 0
    report = analyze_plan(ROOT / args.plan)
    dest = ROOT / args.json
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if (ROOT / args.plan).exists():
        write_csv(report, ROOT / args.csv)
    print(json.dumps({"status": report["status"], "selected": report["selected"],
                      "no_winner_reason": report["no_winner_reason"],
                      "candidates": len(report["candidates"])}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
