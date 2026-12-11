#!/usr/bin/env python
"""Phase 23 cutoff force comparison (250 Ry reference vs one candidate cutoff).

Why Phase 22 could never pass
-----------------------------
``phase22_force_compare.same_method()`` compared a fixed list of keywords that
included ``cutoff_Ry``.  A 250 vs 300 Ry run *must* differ in the cutoff, so a
perfectly valid pair was always rejected with ``METHOD_DIFFERS: cutoff_Ry``.
``test_phase22_force_compare.test_method_difference_detected`` encoded that
behaviour, so the Phase 22 code and its test agreed with each other and
disagreed with the actual cutoff-convergence task.

Phase 23 therefore builds the method check the other way round:

* normalise the whole CP2K input (strip comments, ignore ``PROJECT``, replace the
  ``MGRID`` ``CUTOFF`` value with a placeholder) and require the normalised
  texts to be **identical**;
* require exactly one normalised difference, the cutoff;
* require the reference cutoff to be 250 Ry and the candidate to be one of
  300/350/400 Ry;
* require the geometry (elements + coordinates) to be identical.

That is stricter than a hand-picked keyword list: any other keyword change,
including ones Phase 22 never looked at, breaks the text equality.

Force-table acceptance is likewise complete: header, exactly N atoms, indices
1..N, finite components, ``|f|`` consistent with the vector norm, total force,
total energy, ``ENERGY_FORCE``, normal termination, converged SCF, exit 0 and
input/output SHA records.

The thresholds are read from the frozen Phase 22 file and its SHA-256 is
verified against the Phase 23 audit constant before any comparison runs.  The
numbers are never edited here.

Usage
-----
    python phase23_force_compare.py                  # NOT_RUN while 300 is absent
    python phase23_force_compare.py --candidate 350  # other candidate
    python phase23_force_compare.py --build-candidate 350 --out path/to/x.inp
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
REFERENCE_INP = ROOT / "03_UPA分子研究/Phase20_UPA_QM/forces/upa_neutral_c1_force250.inp"
CANDIDATE_TEMPLATE = ROOT / "03_UPA分子研究/Phase21_UPA_QM/forces/upa_neutral_c1_force300.inp"
BUNDLE_CANDIDATE = (ROOT / "00_项目管理/Phase23_HPC_submission_bundle/inputs/"
                    "force_convergence/upa_neutral_c1_force300.inp")
CRITERIA = ROOT / "00_项目管理/Phase22_force_criteria.json"
OUTDIR = ROOT / "03_UPA分子研究/Phase23_UPA_QM/forces"
AUDIT_JSON = ROOT / "00_项目管理/Phase23_force_comparison_criteria_audit.json"

REFERENCE_CUTOFF = 250.0
ALLOWED_CANDIDATES = (300.0, 350.0, 400.0)
# Frozen Phase 22 criteria file.  Any other bytes mean the thresholds were
# edited and the whole comparison is invalid.
EXPECTED_CRITERIA_SHA = "cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac"
EXPECTED_THRESHOLDS = {
    "rms_component_error_relative_nonzero": {"operator": "<=", "value": 0.05},
    "max_component_error_Ha_bohr": {"operator": "<=", "value": 1.0e-4},
    "force_component_correlation": {"operator": ">=", "value": 0.999},
}
HARTREE_TO_KCAL = 627.5094740631

_FLOAT = r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?"
_FORCE_ANY = re.compile(rf"^\s*FORCES\|\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s*$")
_FORCE_HEADER = re.compile(r"^\s*FORCES\|\s+Atom\s+x\s+y\s+z\s+\|f\|\s*$")

CANDIDATE_RESOURCE_FIELDS = (
    "job_id", "hostname", "cp2k_version", "binary_sha256", "CP2K_DATA_DIR",
    "input_sha256", "output_sha256", "wall_seconds", "peak_rss_mb",
    "peak_rss_source", "allocated_cpus", "allocated_memory",
)
REFERENCE_REQUIRED_RESOURCE_FIELDS = ("input_sha256",)


class CompareError(Exception):
    """Raised for a caller/programming error, never for a scientific result."""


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


# --------------------------------------------------------------------------
# input parsing
# --------------------------------------------------------------------------
def normalise_input_text(text: str) -> str:
    """Canonical method text: comments/PROJECT dropped, MGRID CUTOFF masked.

    The mask is applied only to the ``CUTOFF`` keyword inside ``&MGRID``; a
    ``REL_CUTOFF`` line is a different keyword and stays visible.
    """
    lines, in_mgrid = [], False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        line = " ".join(line.split())
        tokens = line.split()
        upper = line.upper()
        if tokens[0].upper() == "PROJECT":
            continue
        if upper == "&MGRID":
            in_mgrid = True
        elif upper == "&END MGRID":
            in_mgrid = False
        elif in_mgrid and tokens[0].upper() == "CUTOFF" and len(tokens) >= 2:
            line = "CUTOFF <CUTOFF>"
        lines.append(line)
    return "\n".join(lines)


def _setting(text: str, pattern: str, default=None):
    hit = re.search(pattern, text, re.M)
    return hit.group(1) if hit else default


def _block(text: str, start: str, end: str) -> str:
    i = text.find(start)
    if i < 0:
        return ""
    j = text.find(end, i)
    return text[i:j + len(end)] if j >= 0 else text[i:]


def read_input(path: Path) -> dict:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    m = re.search(r"&COORD\n(.*?)&END COORD", text, re.S)
    if not m:
        raise CompareError(f"{path}: no &COORD block")
    atoms = []
    for line in m.group(1).splitlines():
        p = line.split()
        if len(p) >= 4:
            atoms.append((p[0], float(p[1]), float(p[2]), float(p[3])))
    norm = normalise_input_text(text)
    # CUTOFF itself is masked in ``norm``; read the numbers from the raw block.
    mgrid = _block(text, "&MGRID", "&END MGRID")
    mgrid = "\n".join(line.split("#", 1)[0] for line in mgrid.splitlines())
    cutoff_hits = re.findall(r"^\s*CUTOFF\s+(\S+)", mgrid, re.M)
    rel_hits = re.findall(r"^\s*REL_CUTOFF\s+(\S+)", mgrid, re.M)
    return {
        "path": rel(path),
        "sha256": sha(path),
        "text": text,
        "normalised": norm,
        "atoms": atoms,
        "n_atoms": len(atoms),
        "elements": [a[0] for a in atoms],
        "run_type": _setting(norm, r"RUN_TYPE\s+(\S+)"),
        "cutoff_Ry": float(cutoff_hits[0]) if len(cutoff_hits) == 1 else None,
        "cutoff_count": len(cutoff_hits),
        "rel_cutoff_Ry": float(rel_hits[0]) if len(rel_hits) == 1 else None,
        "forces_print": has_forces_print(norm),
        "psolver": _setting(norm, r"PSOLVER\s+(\S+)"),
        "charge": _setting(norm, r"^\s*CHARGE\s+(\S+)", "0"),
        "multiplicity": _setting(norm, r"^\s*MULTIPLICITY\s+(\S+)", "1"),
        "box": _setting(norm, r"^\s*ABC\s+(.+)$"),
        "ngrids": _setting(norm, r"^\s*NGRIDS\s+(\S+)"),
        "basis": re.findall(r"BASIS_SET\s+(\S+)", norm),
        "potential": re.findall(r"^\s*POTENTIAL\s+(\S+)", norm, re.M),
        "xc_block": _block(norm, "&XC_FUNCTIONAL", "&END XC_FUNCTIONAL"),
        "vdw_block": _block(norm, "&VDW_POTENTIAL", "&END VDW_POTENTIAL"),
        "scf_block": _block(norm, "&SCF", "&END SCF"),
        "poisson_block": _block(norm, "&POISSON", "&END POISSON"),
        "cell_block": _block(norm, "&CELL", "&END CELL"),
    }


def geometry_check(a: dict, b: dict, tol: float = 1e-9) -> tuple:
    if a["n_atoms"] != b["n_atoms"]:
        return False, {"reason": "atom_count", "a": a["n_atoms"], "b": b["n_atoms"],
                       "max_delta_A": None}
    if a["elements"] != b["elements"]:
        return False, {"reason": "element_sequence", "a": a["elements"],
                       "b": b["elements"], "max_delta_A": None}
    worst = max(abs(x - y) for pa, pb in zip(a["atoms"], b["atoms"])
                for x, y in zip(pa[1:], pb[1:]))
    return (worst <= tol,
            {"reason": "coordinates" if worst > tol else None, "max_delta_A": worst,
             "tolerance_A": tol})


METHOD_KEYS = ("rel_cutoff_Ry", "psolver", "charge", "multiplicity", "box",
               "ngrids", "basis", "potential", "xc_block", "vdw_block",
               "scf_block", "poisson_block", "cell_block")

# ``&FORCE_EVAL -> &PRINT -> &FORCES ON`` is the only way CP2K 2026.2 prints the
# per-atom force table for ENERGY_FORCE (verified locally on a 6-atom water
# dimer: without this block the run ends normally but prints no FORCES table).
# The Phase 21/22 candidate had removed the block, so even a successful 300 Ry
# run could not have produced the force comparison.  Phase 23 requires the
# block in both inputs and keeps it byte-identical.
FORCES_PRINT_BLOCK = ("&PRINT", "&FORCES ON", "&END FORCES", "&END PRINT")


FORCES_PRINT_TEXT = "  &PRINT\n    &FORCES ON\n    &END FORCES\n  &END PRINT\n"


def has_forces_print(norm_text: str) -> bool:
    lines = norm_text.splitlines()
    n = len(FORCES_PRINT_BLOCK)
    return any(tuple(lines[i:i + n]) == FORCES_PRINT_BLOCK
               for i in range(len(lines) - n + 1))


def ensure_forces_print(text: str) -> str:
    """Add the FORCE_EVAL force-print block once if it is missing."""
    if has_forces_print(normalise_input_text(text)):
        return text
    if "&END FORCE_EVAL" not in text:
        raise CompareError("input has no &END FORCE_EVAL; cannot add the force print block")
    return text.replace("&END FORCE_EVAL", FORCES_PRINT_TEXT + "&END FORCE_EVAL", 1)


def same_method_except_cutoff(a: dict, b: dict) -> dict:
    """Return a structured verdict; normalised text equality is authoritative."""
    diffs = [k for k in METHOD_KEYS if a.get(k) != b.get(k)]
    text_same = a["normalised"] == b["normalised"]
    return {
        "same": bool(text_same and not diffs),
        "normalised_text_identical": text_same,
        "parameter_differences": diffs,
        "forces_print_reference": a.get("forces_print"),
        "forces_print_candidate": b.get("forces_print"),
        "cutoff_reference_Ry": a["cutoff_Ry"],
        "cutoff_candidate_Ry": b["cutoff_Ry"],
        "cutoff_single_occurrence": a["cutoff_count"] == 1 and b["cutoff_count"] == 1,
    }


def cutoff_rule(reference: dict, candidate: dict) -> list:
    problems = []
    if reference["cutoff_Ry"] != REFERENCE_CUTOFF:
        problems.append(f"REFERENCE_CUTOFF={reference['cutoff_Ry']} (must be 250)")
    if candidate["cutoff_Ry"] not in ALLOWED_CANDIDATES:
        problems.append(f"CANDIDATE_CUTOFF={candidate['cutoff_Ry']} "
                        f"(allowed {list(ALLOWED_CANDIDATES)})")
    elif reference["cutoff_Ry"] is not None and candidate["cutoff_Ry"] <= reference["cutoff_Ry"]:
        problems.append("CANDIDATE_CUTOFF_NOT_ABOVE_REFERENCE")
    if reference["cutoff_count"] != 1 or candidate["cutoff_count"] != 1:
        problems.append("CUTOFF_OCCURRENCE_COUNT_NOT_ONE")
    if not reference.get("forces_print"):
        problems.append("REFERENCE_FORCES_PRINT_BLOCK_MISSING")
    if not candidate.get("forces_print"):
        problems.append("CANDIDATE_FORCES_PRINT_BLOCK_MISSING")
    return problems


# --------------------------------------------------------------------------
# output parsing
# --------------------------------------------------------------------------
def parse_forces(path: Path, n_atoms: int | None = None) -> dict:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    marker = "FORCES| Atomic forces"
    positions = [m.start() for m in re.finditer(re.escape(marker), text)]
    if not positions:
        return {"complete": False, "reason": "no FORCES| Atomic forces table",
                "problems": ["FORCE_TABLE_MISSING"], "atoms": []}
    chunk = text[positions[-1]:]
    stop = chunk.find("FORCES| Total atomic force")
    if stop >= 0:
        chunk = chunk[:stop]
    lines = chunk.splitlines()
    header = next((ln for ln in lines if _FORCE_HEADER.match(ln)), None)
    problems = []
    if header is None:
        problems.append("FORCE_HEADER_MISSING")
    atoms = []
    for line in lines:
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
        fx, fy, fz, fnorm = vals
        norm = math.sqrt(fx * fx + fy * fy + fz * fz)
        if abs(norm - fnorm) > max(1e-9, 1e-4 * max(fnorm, 1e-12)):
            problems.append(f"|f| inconsistent with vector norm at atom {idx}")
        atoms.append({"index": idx, "fx": fx, "fy": fy, "fz": fz, "fnorm": fnorm})
    total = re.search(rf"FORCES\|\s*Total atomic force\s+({_FLOAT})", text)
    energy = re.search(
        rf"ENERGY\|\s*Total FORCE_EVAL\s*\(\s*QS\s*\)\s*energy \[hartree\]\s+({_FLOAT})",
        text)
    indices = [a["index"] for a in atoms]
    if n_atoms is not None:
        if len(atoms) != n_atoms:
            problems.append(f"force table has {len(atoms)} atoms, input has {n_atoms}")
        if indices != list(range(1, n_atoms + 1)):
            problems.append("force indices are not exactly 1..N (missing, duplicate or reordered)")
    if total is None:
        problems.append("TOTAL_ATOMIC_FORCE_MISSING")
    if energy is None:
        problems.append("TOTAL_ENERGY_MISSING")
    return {
        "complete": not problems,
        "problems": problems,
        "n_atoms": len(atoms),
        "atoms": atoms,
        "energy_Ha": float(energy.group(1)) if energy else None,
        "total_atomic_force": float(total.group(1)) if total else None,
        "has_header": header is not None,
        "sha256": sha(path),
        "path": rel(path),
    }


def parse_run_output(path: Path) -> dict:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    run_type = re.search(r"GLOBAL\|\s*Run type\s+(\S+)", text)
    ended = "PROGRAM ENDED" in text
    aborted = any(token in text for token in
                  ("[ABORT]", "SIGSEGV", "SEGFAULT", "MPI_ABORT"))
    converged = len(re.findall(r"SCF run converged", text))
    not_converged = len(re.findall(r"SCF run NOT converged", text)) + \
        len(re.findall(r"SCF run failed to converge", text))
    return {
        "run_type": run_type.group(1) if run_type else None,
        "scf_converged": bool(converged and not not_converged),
        "scf_converged_blocks": converged,
        "scf_not_converged_blocks": not_converged,
        "program_ended": ended,
        "aborted": aborted,
        "sha256": sha(path),
    }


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


def check_case(inp: Path, out: Path, *, role: str, criteria: dict | None = None) -> dict:
    """Complete validity gate for one ENERGY_FORCE run.

    ``role`` is ``reference`` (historical Phase 20 record, output SHA may be
    absent from the run record and is cross-checked against the frozen
    criteria) or ``candidate`` (Phase 23 record, output SHA mandatory).
    """
    failures, warnings = [], []
    try:
        input_info = read_input(inp)
    except CompareError as exc:
        return {"valid": False, "failures": [str(exc)], "warnings": [],
                "output_exists": out.exists()}
    slim = {k: v for k, v in input_info.items() if k not in ("text", "normalised")}
    case = {"input": slim, "output_exists": out.exists(), "role": role}
    if not out.exists():
        case.update({"valid": False, "failures": ["OUTPUT_MISSING"], "warnings": []})
        return case
    force = parse_forces(out, input_info["n_atoms"])
    run = parse_run_output(out)
    resources = read_resources(inp.with_suffix(".resources"))
    exit_code = read_exit(inp.with_suffix(".exit_code"))
    case.update({"force": force, "run": run, "exit_code": exit_code,
                 "resources": resources, "output_sha256": sha(out),
                 "n_atoms": force["n_atoms"], "energy_Ha": force["energy_Ha"],
                 "total_atomic_force": force["total_atomic_force"]})

    failures.extend(force["problems"])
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

    required = (CANDIDATE_RESOURCE_FIELDS if role == "candidate"
                else REFERENCE_REQUIRED_RESOURCE_FIELDS)
    missing = [k for k in required if not resources.get(k)]
    if missing:
        failures.append(f"RESOURCE_FIELDS_MISSING:{missing}")

    recorded = resources.get("input_sha256")
    if recorded and recorded != input_info["sha256"]:
        failures.append("INPUT_SHA_MISMATCH")
    out_sha = sha(out)
    if resources.get("output_sha256"):
        if resources["output_sha256"] != out_sha:
            failures.append("OUTPUT_SHA_MISMATCH")
    elif role == "candidate":
        failures.append("OUTPUT_SHA_NOT_RECORDED")
    else:
        warnings.append("OUTPUT_SHA_NOT_RECORDED_IN_HISTORICAL_RUN")
        if criteria:
            expected = (criteria.get("reference") or {}).get("output_sha256")
            if expected and expected != out_sha:
                failures.append("REFERENCE_OUTPUT_SHA_DIFFERS_FROM_FROZEN_CRITERIA")
            if not expected:
                failures.append("REFERENCE_OUTPUT_SHA_NOT_IN_FROZEN_CRITERIA")
            expected_in = (criteria.get("reference") or {}).get("input_sha256")
            if expected_in and expected_in != input_info["sha256"]:
                failures.append("REFERENCE_INPUT_SHA_DIFFERS_FROM_FROZEN_CRITERIA")
    case.update({"valid": not failures, "failures": failures, "warnings": warnings})
    return case


# --------------------------------------------------------------------------
# comparison
# --------------------------------------------------------------------------
def _corr(xs, ys):
    n = len(xs)
    if n < 2:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    vx = sum((x - mx) ** 2 for x in xs)
    vy = sum((y - my) ** 2 for y in ys)
    return cov / math.sqrt(vx * vy) if vx > 0 and vy > 0 else None


def compare_valid(ref: dict, cand: dict) -> dict:
    fa, fb = ref["force"]["atoms"], cand["force"]["atoms"]
    per_atom, comps_a, comps_b = [], [], []
    for ia, ib in zip(fa, fb):
        if ia["index"] != ib["index"]:
            raise CompareError(f"atom index mismatch {ia['index']} vs {ib['index']}")
        d = [ib["fx"] - ia["fx"], ib["fy"] - ia["fy"], ib["fz"] - ia["fz"]]
        comps_a += [ia["fx"], ia["fy"], ia["fz"]]
        comps_b += [ib["fx"], ib["fy"], ib["fz"]]
        per_atom.append({
            "atom_index": ia["index"],
            "element": ref["input"]["elements"][ia["index"] - 1],
            "Fref_x": ia["fx"], "Fref_y": ia["fy"], "Fref_z": ia["fz"],
            "Fcand_x": ib["fx"], "Fcand_y": ib["fy"], "Fcand_z": ib["fz"],
            "dFx": d[0], "dFy": d[1], "dFz": d[2],
            "delta_norm": math.sqrt(sum(x * x for x in d)),
            "Fref_norm": math.sqrt(ia["fx"] ** 2 + ia["fy"] ** 2 + ia["fz"] ** 2),
            "Fcand_norm": math.sqrt(ib["fx"] ** 2 + ib["fy"] ** 2 + ib["fz"] ** 2),
        })
    n = len(comps_a)
    diffs = [b - a for a, b in zip(comps_a, comps_b)]
    rms_diff = math.sqrt(sum(d * d for d in diffs) / n)
    rms_ref = math.sqrt(sum(x * x for x in comps_a) / n)
    mask = [abs(x) >= 1e-3 for x in comps_a]
    n_mask = max(1, sum(mask))
    rms_diff_m = math.sqrt(sum(d * d for d, m in zip(diffs, mask) if m) / n_mask)
    rms_ref_m = math.sqrt(sum(x * x for x, m in zip(comps_a, mask) if m) / n_mask)
    vec = [p["delta_norm"] for p in per_atom]
    max_abs_ref = max(abs(x) for x in comps_a)
    return {
        "n_atoms": len(per_atom),
        "n_components": n,
        "max_component_error_Ha_bohr": max(abs(d) for d in diffs),
        "rms_component_error_Ha_bohr": rms_diff,
        "max_vector_norm_delta_Ha_bohr": max(vec),
        "rms_vector_norm_delta_Ha_bohr": math.sqrt(sum(v * v for v in vec) / len(vec)),
        "force_component_correlation": _corr(comps_a, comps_b),
        "rms_component_error_relative": (rms_diff / rms_ref) if rms_ref else None,
        "rms_component_error_relative_nonzero": (rms_diff_m / rms_ref_m) if rms_ref_m else None,
        "max_component_relative_to_max_ref": (max(abs(d) for d in diffs) / max_abs_ref
                                              if max_abs_ref else None),
        "max_abs_reference_component": max_abs_ref,
        "rms_reference_component": rms_ref,
        "near_zero_components_lt_1e-3": sum(1 for x in comps_a if abs(x) < 1e-3),
        "near_zero_components_lt_1e-2": sum(1 for x in comps_a if abs(x) < 1e-2),
        "reference_energy_Ha": ref["force"]["energy_Ha"],
        "candidate_energy_Ha": cand["force"]["energy_Ha"],
        "energy_delta_kcal": ((cand["force"]["energy_Ha"] - ref["force"]["energy_Ha"])
                              * HARTREE_TO_KCAL
                              if ref["force"]["energy_Ha"] is not None
                              and cand["force"]["energy_Ha"] is not None else None),
        "reference_total_atomic_force": ref["force"]["total_atomic_force"],
        "candidate_total_atomic_force": cand["force"]["total_atomic_force"],
        "reference_wall_seconds": ref["resources"].get("wall_seconds"),
        "candidate_wall_seconds": cand["resources"].get("wall_seconds"),
        "reference_peak_rss_mb": ref["resources"].get("peak_rss_mb"),
        "candidate_peak_rss_mb": cand["resources"].get("peak_rss_mb"),
        "reference_peak_rss_source": ref["resources"].get("peak_rss_source"),
        "candidate_peak_rss_source": cand["resources"].get("peak_rss_source"),
        "per_atom": per_atom,
    }


def evaluate(criteria: dict, comparison: dict) -> dict:
    checks = {}
    for key, rule in criteria["criteria"].items():
        value = comparison.get(key)
        ok = False if value is None else (
            value <= rule["value"] if rule["operator"] == "<=" else value >= rule["value"])
        checks[key] = {"value": value, "pass": bool(ok), "rule": rule}
    return {"checks": checks, "pass": all(x["pass"] for x in checks.values())}


def criteria_audit(criteria_path: Path = CRITERIA, reference_out: Path | None = None) -> dict:
    """Read-only audit of the frozen criteria; never rewrites the file."""
    info = {
        "phase": 23,
        "checked_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "path": rel(criteria_path),
        "sha256": None,
        "expected_sha256": EXPECTED_CRITERIA_SHA,
        "sha_matches_phase23_audit_constant": False,
        "thresholds_unchanged": False,
        "criteria": None,
        "frozen_utc": None,
        "problems": [],
    }
    if not criteria_path.exists():
        info["problems"].append("CRITERIA_FILE_MISSING")
        return info
    data = json.loads(criteria_path.read_text(encoding="utf-8"))
    info["sha256"] = sha(criteria_path)
    info["sha_matches_phase23_audit_constant"] = info["sha256"] == EXPECTED_CRITERIA_SHA
    info["criteria"] = data.get("criteria")
    info["frozen_utc"] = data.get("frozen_utc")
    info["thresholds_unchanged"] = data.get("criteria") == EXPECTED_THRESHOLDS
    if not info["sha_matches_phase23_audit_constant"]:
        info["problems"].append("CRITERIA_SHA_CHANGED_SINCE_PHASE22_FREEZE")
    if not info["thresholds_unchanged"]:
        info["problems"].append("CRITERIA_THRESHOLDS_CHANGED")
    ref = data.get("reference") or {}
    if reference_out is not None and reference_out.exists():
        actual = sha(reference_out)
        info["reference_output_sha256"] = actual
        info["reference_output_sha256_in_criteria"] = ref.get("output_sha256")
        if ref.get("output_sha256") != actual:
            info["problems"].append("REFERENCE_OUTPUT_SHA_DIFFERS_FROM_CRITERIA")
    info["reference_input_sha256_in_criteria"] = ref.get("input_sha256")
    return info


# --------------------------------------------------------------------------
# candidate input generation
# --------------------------------------------------------------------------
def build_candidate_input(cutoff: float, out: Path, reference: Path = REFERENCE_INP) -> dict:
    """Copy the reference input changing only the MGRID CUTOFF value."""
    if cutoff not in ALLOWED_CANDIDATES:
        raise CompareError(f"cutoff {cutoff} not in {ALLOWED_CANDIDATES}")
    text = Path(reference).read_text(encoding="utf-8")
    if len(re.findall(r"^\s*CUTOFF\s+\S+", _block(text, "&MGRID", "&END MGRID"), re.M)) != 1:
        raise CompareError("reference input does not have exactly one MGRID CUTOFF")
    lines, in_mgrid, replaced = [], False, 0
    for raw in text.splitlines():
        stripped = raw.strip()
        upper = stripped.upper()
        if upper == "&MGRID":
            in_mgrid = True
        elif upper == "&END MGRID":
            in_mgrid = False
        elif in_mgrid and upper.startswith("CUTOFF ") and not upper.startswith("REL_CUTOFF"):
            indent = raw[:len(raw) - len(raw.lstrip())]
            raw = f"{indent}CUTOFF {cutoff:g}"
            replaced += 1
        lines.append(raw)
    if replaced != 1:
        raise CompareError(f"expected one cutoff replacement, did {replaced}")
    new_text = "\n".join(lines) + "\n"
    a = read_input(reference)
    new_text = (f"# Phase 23 cutoff candidate: only the MGRID CUTOFF differs "
                f"({cutoff:g} Ry)\n"
                f"# Reference: {rel(reference)} (SHA-256 {a['sha256']})\n"
                + new_text)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(new_text, encoding="utf-8", newline="\n")
    b = read_input(out)
    verdict = same_method_except_cutoff(a, b)
    if not verdict["same"] or b["cutoff_Ry"] != cutoff:
        raise CompareError(f"generated input is not a cutoff-only change: {verdict}")
    return {"out": rel(out), "sha256": sha(out), "cutoff_Ry": cutoff,
            "reference": rel(reference), "reference_sha256": a["sha256"],
            "geometry_identical": geometry_check(a, b)[0],
            "method": verdict}


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def _write_detail(comparison: dict, dest: Path, ref_cutoff, cand_cutoff) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    fields = ["atom_index", "element", "Fref_x", "Fref_y", "Fref_z",
              "Fcand_x", "Fcand_y", "Fcand_z", "dFx", "dFy", "dFz",
              "delta_norm", "Fref_norm", "Fcand_norm",
              "reference_cutoff_Ry", "candidate_cutoff_Ry"]
    with dest.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for row in comparison["per_atom"]:
            w.writerow({**row, "reference_cutoff_Ry": ref_cutoff,
                        "candidate_cutoff_Ry": cand_cutoff})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reference", default=str(REFERENCE_INP.relative_to(ROOT)))
    default_candidate = BUNDLE_CANDIDATE if BUNDLE_CANDIDATE.exists() else CANDIDATE_TEMPLATE
    ap.add_argument("--candidate", default=str(default_candidate.relative_to(ROOT)))
    ap.add_argument("--criteria", default=str(CRITERIA.relative_to(ROOT)))
    ap.add_argument("--json", default=str((OUTDIR / "force_cutoff_comparison.json").relative_to(ROOT)))
    ap.add_argument("--csv", default=str((OUTDIR / "force_cutoff_per_atom.csv").relative_to(ROOT)))
    ap.add_argument("--audit-json", default=str(AUDIT_JSON.relative_to(ROOT)))
    ap.add_argument("--build-candidate", type=float, default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    if args.build_candidate is not None:
        if not args.out:
            raise SystemExit("--build-candidate requires --out")
        info = build_candidate_input(args.build_candidate, ROOT / args.out)
        print(json.dumps(info, indent=2))
        return 0

    reference = ROOT / args.reference
    candidate = ROOT / args.candidate
    criteria_path = ROOT / args.criteria
    audit = criteria_audit(criteria_path, reference.with_suffix(".out"))
    audit["candidate_input"] = rel(candidate)
    audit["candidate_cutoff_Ry"] = None
    if candidate.exists():
        try:
            audit["candidate_cutoff_Ry"] = read_input(candidate)["cutoff_Ry"]
        except CompareError:
            pass
    audit["candidate_output_exists"] = candidate.with_suffix(".out").exists()
    ROOT.joinpath(args.audit_json).parent.mkdir(parents=True, exist_ok=True)
    ROOT.joinpath(args.audit_json).write_text(
        json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if audit["problems"]:
        result = {"phase": 23, "status": "INVALID", "reason": "; ".join(audit["problems"]),
                  "criteria_audit": rel(ROOT / args.audit_json), "comparison": None}
        ROOT.joinpath(args.json).parent.mkdir(parents=True, exist_ok=True)
        ROOT.joinpath(args.json).write_text(
            json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({"status": result["status"], "reason": result["reason"]}, indent=2))
        return 0

    criteria = json.loads(criteria_path.read_text(encoding="utf-8"))
    try:
        ref_in = read_input(reference)
        cand_in = read_input(candidate)
    except CompareError as exc:
        result = {"phase": 23, "status": "INVALID", "reason": str(exc),
                  "criteria_audit": rel(ROOT / args.audit_json), "comparison": None}
        ROOT.joinpath(args.json).parent.mkdir(parents=True, exist_ok=True)
        ROOT.joinpath(args.json).write_text(
            json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({"status": result["status"], "reason": result["reason"]}, indent=2))
        return 0

    same_geom, geom_detail = geometry_check(ref_in, cand_in)
    method = same_method_except_cutoff(ref_in, cand_in)
    cutoff_problems = cutoff_rule(ref_in, cand_in)

    ref_case = check_case(reference, reference.with_suffix(".out"), role="reference",
                          criteria=criteria)
    cand_case = check_case(candidate, candidate.with_suffix(".out"), role="candidate")
    result = {
        "phase": 23,
        "reference_cutoff_Ry": ref_in["cutoff_Ry"],
        "candidate_cutoff_Ry": cand_in["cutoff_Ry"],
        "criteria_file": rel(criteria_path),
        "criteria_sha256": sha(criteria_path),
        "criteria_audit": rel(ROOT / args.audit_json),
        "force_reference": {k: v for k, v in ref_case.items() if k != "force"},
        "force_candidate": {k: v for k, v in cand_case.items() if k != "force"},
        "geometry_identical": same_geom,
        "geometry": geom_detail,
        "same_method_except_cutoff": method["same"],
        "method": method,
        "cutoff_rule_problems": cutoff_problems,
        "status": None,
        "comparison": None,
    }

    blocking = (ref_case["failures"] + cand_case["failures"] + cutoff_problems +
                ([] if same_geom else [f"GEOMETRY_DIFFERS:{geom_detail.get('reason')}"]) +
                ([] if method["same"] else
                 [f"METHOD_DIFFERS_EXCEPT_CUTOFF:{method['parameter_differences']}"]))
    if not candidate.with_suffix(".out").exists():
        result["status"] = "NOT_RUN"
        result["reason"] = ("candidate output absent; the input is a prepared job, not a "
                            "precision check")
    elif blocking:
        result["status"] = "INVALID"
        result["reason"] = "; ".join(dict.fromkeys(blocking))
    else:
        comparison = compare_valid(ref_case, cand_case)
        evaluation = evaluate(criteria, comparison)
        result["comparison"] = {k: v for k, v in comparison.items() if k != "per_atom"}
        result["evaluation"] = evaluation
        result["status"] = "PASS" if evaluation["pass"] else "FAIL"
        _write_detail(comparison, ROOT / args.csv, ref_in["cutoff_Ry"], cand_in["cutoff_Ry"])
        result["per_atom_csv"] = rel(ROOT / args.csv)

    dest = ROOT / args.json
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"],
                      "reference_cutoff_Ry": ref_in["cutoff_Ry"],
                      "candidate_cutoff_Ry": cand_in["cutoff_Ry"],
                      "geometry_identical": same_geom,
                      "same_method_except_cutoff": method["same"],
                      "geometry_detail": geom_detail,
                      "reference_failures": ref_case["failures"],
                      "candidate_failures": cand_case["failures"]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
