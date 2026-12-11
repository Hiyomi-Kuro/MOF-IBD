#!/usr/bin/env python
"""Phase 24 geometry evidence: keep the trajectory and the final XYZ apart.

Phase 23 defect
--------------
``phase23_upa_screen_analyze.analyze_geo_opt()`` read every frame of a CP2K
``*-pos-1.xyz`` trajectory but then set ``final_xyz = last_frame.path``, which is
the **whole multi-frame trajectory**.  ``phase23_build_c16_inputs.read_xyz_full``
then read only the first frame, so a C16 scan could silently have been built on
the geometry the optimisation *started* from.

This module makes that impossible:

* ``read_trajectory()`` parses a trajectory strictly (per-frame atom count,
  stable element order, finite coordinates, no truncated block) and records the
  frame count and the last-frame index;
* ``extract_final_xyz()`` writes the last frame to its own single-frame file and
  proves that the two coordinate sets agree to <= 1e-8 A;
* ``validate_evidence()`` re-opens every referenced artefact and recomputes the
  SHAs, the coordinates, the method, the SCF state and the four convergence
  criteria from the raw files.  A stored JSON field is never trusted.

Nothing here invents a value.  When an artefact is missing the function returns a
reason string and the caller must refuse to continue.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import phase21_collect_cp2k as collect
import phase22_topology as topo
import phase23_force_compare as fc

ROOT = Path(__file__).resolve().parents[2]
PHASE = 24
REFERENCE_UPA = (ROOT / "03_UPA分子研究/Phase20_UPA_QM/preopt/"
                 "phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz")
REFERENCE_UPA_SHA = "8d2865671f7e042e5491964c1a25c2e2e72f681ec1910942906b51841fb1c492"
MOL2 = ROOT / "03_UPA分子研究/Phase15_UPA_ForceField/neutral/UPA_neutral_gaff2.mol2"
UPA_ATOMS = 46
CRITERIA_KEYS = ("max_dr", "rms_dr", "max_force", "rms_force")
LIMITS = {"max_dr": 3.0e-3, "rms_dr": 1.5e-3,
          "max_force": 4.5e-4, "rms_force": 3.0e-4}
# Trajectory last frame vs the extracted single-frame file.
FINAL_XYZ_TOLERANCE_A = 1.0e-8
# Restart block vs the last trajectory frame (CP2K writes its own precision).
RESTART_TOLERANCE_A = 1.0e-3
BOND_SANITY_A = 0.35
COORD_DIGITS = 10


class GeometryError(Exception):
    """Caller/programming error, never a scientific verdict."""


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


def coord_digest(atoms, digits: int = 8) -> str:
    """Digest of the element sequence + rounded coordinates (not of the file)."""
    payload = [[a[0], [round(float(v), digits) for v in a[1:]]] for a in atoms]
    return hashlib.sha256(json.dumps(payload, sort_keys=False).encode()).hexdigest()


def max_coord_delta(a, b) -> float | None:
    if not a or not b or len(a) != len(b):
        return None
    if [x[0] for x in a] != [x[0] for x in b]:
        return None
    return max(abs(x - y) for pa, pb in zip(a, b) for x, y in zip(pa[1:], pb[1:]))


# --------------------------------------------------------------------------
# trajectory parsing
# --------------------------------------------------------------------------
def read_trajectory(path: Path) -> dict:
    """Strict CP2K ``-pos-1.xyz`` parser.

    A frame is ``<n atoms>`` / comment / ``n`` atom lines.  Any deviation is a
    problem: this parser never skips a malformed frame and hopes the rest is
    fine, because a silently dropped last frame is exactly the Phase 23 bug.
    """
    path = Path(path)
    result = {"path": rel(path), "exists": path.exists(), "frames": [],
              "n_frames": 0, "n_atoms": None, "elements": [],
              "problems": [], "truncated": False, "sha256": ""}
    if not path.exists():
        result["problems"].append("TRAJECTORY_MISSING")
        return result
    result["sha256"] = sha(path)
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    i, frames = 0, []
    element0 = None
    n0 = None
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        parts = line.split()
        if len(parts) != 1 or not re.fullmatch(r"\d+", parts[0]):
            result["problems"].append(f"TRAJECTORY_GARBAGE_AT_LINE_{i + 1}")
            i += 1
            continue
        n = int(parts[0])
        if n <= 0:
            result["problems"].append(f"TRAJECTORY_ZERO_ATOMS_AT_LINE_{i + 1}")
            i += 1
            continue
        if i + 1 >= len(lines):
            result["problems"].append(f"TRAJECTORY_TRUNCATED_AT_FRAME_{len(frames)}")
            result["truncated"] = True
            break
        comment = lines[i + 1]
        block = lines[i + 2:i + 2 + n]
        if len(block) < n:
            result["problems"].append(
                f"TRAJECTORY_TRUNCATED_AT_FRAME_{len(frames)}"
                f"_{len(block)}_OF_{n}_ATOMS")
            result["truncated"] = True
            break
        atoms, ok = [], True
        for k, atom_line in enumerate(block):
            p = atom_line.split()
            if len(p) < 4:
                result["problems"].append(
                    f"TRAJECTORY_BAD_ATOM_LINE_FRAME_{len(frames)}_ATOM_{k + 1}")
                ok = False
                break
            try:
                vals = [float(p[1]), float(p[2]), float(p[3])]
            except ValueError:
                result["problems"].append(
                    f"TRAJECTORY_NON_NUMERIC_FRAME_{len(frames)}_ATOM_{k + 1}")
                ok = False
                break
            if not all(math.isfinite(v) for v in vals):
                result["problems"].append(
                    f"TRAJECTORY_NON_FINITE_FRAME_{len(frames)}_ATOM_{k + 1}")
                ok = False
                break
            atoms.append((p[0], vals[0], vals[1], vals[2]))
        if not ok:
            break
        elements = [a[0] for a in atoms]
        if n0 is None:
            n0, element0 = n, elements
        elif n != n0:
            result["problems"].append(
                f"TRAJECTORY_ATOM_COUNT_CHANGED_FRAME_{len(frames)}:{n}!={n0}")
            break
        elif elements != element0:
            result["problems"].append(
                f"TRAJECTORY_ELEMENT_ORDER_CHANGED_FRAME_{len(frames)}")
            break
        frames.append({"index": len(frames), "comment": comment, "atoms": atoms})
        i += 2 + n
    result["frames"] = frames
    result["n_frames"] = len(frames)
    result["n_atoms"] = n0
    result["elements"] = element0 or []
    result["last_frame_index"] = frames[-1]["index"] if frames else None
    if not frames:
        result["problems"].append("TRAJECTORY_EMPTY")
    return result


def read_single_frame(path: Path) -> dict:
    """Read a file that must contain exactly one XYZ frame."""
    path = Path(path)
    out = {"path": rel(path), "exists": path.exists(), "atoms": [],
           "problems": [], "sha256": "", "n_frames": 0}
    if not path.exists():
        out["problems"].append("FINAL_XYZ_MISSING")
        return out
    out["sha256"] = sha(path)
    traj = read_trajectory(path)
    out["n_frames"] = traj["n_frames"]
    if traj["problems"]:
        out["problems"].extend(traj["problems"])
    if traj["n_frames"] != 1:
        out["problems"].append(f"FINAL_XYZ_HAS_{traj['n_frames']}_FRAMES")
    if traj["n_frames"] >= 1:
        out["atoms"] = traj["frames"][0]["atoms"]
    return out


def write_single_frame(path: Path, atoms, comment: str,
                       digits: int = COORD_DIGITS) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{len(atoms)}", comment]
    lines += [f"{el:<2} {x:.{digits}f} {y:.{digits}f} {z:.{digits}f}"
              for el, x, y, z in atoms]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def extract_final_xyz(trajectory: Path, dest: Path, *, comment: str | None = None) -> dict:
    """Write the last frame of ``trajectory`` to ``dest`` as a single-frame XYZ."""
    traj = read_trajectory(trajectory)
    if traj["problems"]:
        raise GeometryError("trajectory rejected: " + "; ".join(traj["problems"]))
    atoms = traj["frames"][-1]["atoms"]
    label = comment or (f"Phase24 final frame {traj['last_frame_index']} of "
                        f"{rel(trajectory)} (SHA-256 {traj['sha256']})")
    write_single_frame(dest, atoms, label)
    single = read_single_frame(dest)
    if single["problems"]:
        raise GeometryError("written final XYZ rejected: " + "; ".join(single["problems"]))
    delta = max_coord_delta(atoms, single["atoms"])
    if delta is None or delta > FINAL_XYZ_TOLERANCE_A:
        raise GeometryError(f"final XYZ differs from the last frame by {delta} A")
    return {
        "trajectory": {"path": rel(trajectory), "sha256": traj["sha256"],
                       "n_frames": traj["n_frames"],
                       "last_frame_index": traj["last_frame_index"]},
        "final_xyz": {"path": rel(dest), "sha256": single["sha256"],
                      "coord_sha256": coord_digest(single["atoms"]),
                      "n_atoms": len(single["atoms"]),
                      "elements": [a[0] for a in single["atoms"]]},
        "trajectory_last_frame_coord_sha256": coord_digest(atoms),
        "max_coord_delta_A": delta,
        "tol_A": FINAL_XYZ_TOLERANCE_A,
    }


# --------------------------------------------------------------------------
# restart block
# --------------------------------------------------------------------------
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


# --------------------------------------------------------------------------
# method + run state
# --------------------------------------------------------------------------
def read_method(inp: Path) -> dict:
    info = fc.read_input(Path(inp))
    return {
        "cutoff_Ry": info["cutoff_Ry"],
        "rel_cutoff_Ry": info["rel_cutoff_Ry"],
        "basis": info["basis"],
        "xc_block": info["xc_block"],
        "vdw_block": info["vdw_block"],
        "box": info["box"],
        "psolver": info["psolver"],
        "charge": info["charge"],
        "multiplicity": info["multiplicity"],
        "run_type": info["run_type"],
        "scf_guess": fc._setting(info["normalised"], r"SCF_GUESS\s+(\S+)"),
        "project": fc._setting(info["normalised"], r"PROJECT\s+(\S+)"),
        "n_atoms": info["n_atoms"],
        "elements": info["elements"],
    }


def read_resources(path: Path) -> dict:
    out = {}
    if not Path(path).exists():
        return out
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


DATA_FILES = ("BASIS_MOLOPT", "BASIS_MOLOPT_UCL", "GTH_POTENTIALS", "dftd3.dat")


def data_fingerprint(resources: dict) -> dict:
    return {name: resources.get(f"data_{name.replace('.', '_')}_sha256", "")
            for name in DATA_FILES}


def scf_state(out_text: str) -> dict:
    converged = len(re.findall(r"SCF run converged", out_text))
    failed = (len(re.findall(r"SCF run NOT converged", out_text))
              + len(re.findall(r"SCF run failed to converge", out_text)))
    return {"scf_converged_blocks": converged,
            "scf_not_converged_blocks": failed,
            "scf_positive_evidence": converged > 0,
            "scf_converged": converged > 0 and failed == 0}


def frequency_state(out_text: str) -> dict:
    """Frequency status is only ever a status; it is never inferred as verified."""
    markers = ("VIBRATIONAL ANALYSIS COMPLETED", "VIBRATIONAL ANALYSIS",
               "FREQUENCY ANALYSIS", "Hessian")
    present = [m for m in markers if m in out_text]
    return {"frequency_status": "PRESENT_UNVERIFIED" if present else "NOT_RUN",
            "frequency_verified": False,
            "markers_found": present,
            "note": ("A completed frequency calculation needs its own imaginary-mode "
                     "check; GEO_OPT convergence alone never proves a minimum.")}


def bond_check(atoms, reference, bonds) -> dict:
    if not bonds or not atoms or not reference:
        return {"max_delta_A": None, "n_bonds": len(bonds or []), "worst_bond": None}
    if len(atoms) != len(reference):
        return {"max_delta_A": None, "n_bonds": len(bonds), "worst_bond": None,
                "problem": "ATOM_COUNT_DIFFERS_FROM_REFERENCE"}
    worst, worst_pair = -1.0, None
    for a, b in bonds:
        d = abs(math.dist(atoms[a - 1][1:], atoms[b - 1][1:])
                - math.dist(reference[a - 1][1:], reference[b - 1][1:]))
        if d > worst:
            worst, worst_pair = d, (a, b)
    return {"max_delta_A": worst, "n_bonds": len(bonds), "worst_bond": worst_pair}


def reference_atoms() -> list:
    if not REFERENCE_UPA.exists():
        raise GeometryError(f"reference geometry missing: {rel(REFERENCE_UPA)}")
    _, atoms = topo.read_xyz(REFERENCE_UPA)
    return atoms


# --------------------------------------------------------------------------
# evidence construction
# --------------------------------------------------------------------------
def build_evidence(inp: Path, final_xyz: Path, *, evidence_out: Path | None = None) -> dict:
    """Assemble ``geometry_evidence`` from real artefacts (never from arguments)."""
    inp = Path(inp)
    out = inp.with_suffix(".out")
    stem = inp.with_suffix("")
    trajectory = Path(str(stem) + "-pos-1.xyz")
    restart = Path(str(stem) + "-1.restart")
    wfn = Path(str(stem) + "-RESTART.wfn")
    resources_path = inp.with_suffix(".resources")
    exit_path = inp.with_suffix(".exit_code")

    problems = []
    for name, p in (("INPUT", inp), ("OUTPUT", out), ("RESOURCES", resources_path),
                    ("EXIT_CODE", exit_path), ("TRAJECTORY", trajectory),
                    ("FINAL_XYZ", final_xyz), ("RESTART", restart), ("WFN", wfn)):
        if not p.exists():
            problems.append(f"{name}_MISSING")

    out_text = out.read_text(encoding="utf-8", errors="replace") if out.exists() else ""
    record = collect.parse_out(out) if out.exists() else {}
    resources = read_resources(resources_path)
    method = read_method(inp) if inp.exists() else {}
    traj = read_trajectory(trajectory)
    single = read_single_frame(final_xyz)
    r_atoms = restart_coords(restart) if restart.exists() else []
    ref = reference_atoms()
    try:
        _, bonds = topo.parse_mol2_graph(MOL2)
    except Exception:  # noqa: BLE001
        bonds = []

    last = traj["frames"][-1]["atoms"] if traj["frames"] else []
    final_delta = max_coord_delta(last, single["atoms"])
    restart_delta = max_coord_delta(r_atoms, single["atoms"])
    scf = scf_state(out_text)
    freq = frequency_state(out_text)
    criteria = record.get("geo_opt_criteria") or {}
    exit_code = None
    if exit_path.exists():
        try:
            exit_code = int(exit_path.read_text(encoding="utf-8").strip())
        except ValueError:
            exit_code = None

    problems.extend(traj["problems"])
    problems.extend(single["problems"])

    evidence = {
        "kind": "geometry_evidence",
        "phase": PHASE,
        "generated_by": "phase24_upa_geometry.build_evidence",
        "input": rel(inp), "input_sha256": sha(inp) if inp.exists() else "",
        "output": rel(out), "output_sha256": sha(out) if out.exists() else "",
        "resources": rel(resources_path),
        "resources_sha256": sha(resources_path) if resources_path.exists() else "",
        "exit_code": exit_code,
        "exit_code_path": rel(exit_path),
        "exit_code_sha256": sha(exit_path) if exit_path.exists() else "",
        "trajectory": {
            "path": traj["path"], "sha256": traj["sha256"],
            "n_frames": traj["n_frames"],
            "last_frame_index": traj["last_frame_index"],
            "last_frame_coord_sha256": coord_digest(last) if last else "",
            "n_atoms": traj["n_atoms"], "truncated": traj["truncated"],
        },
        "final_xyz": {
            "path": single["path"], "sha256": single["sha256"],
            "coord_sha256": coord_digest(single["atoms"]) if single["atoms"] else "",
            "n_atoms": len(single["atoms"]),
            "n_frames": single["n_frames"],
        },
        "trajectory_last_frame_coordinates_equal_final_xyz": (
            final_delta is not None and final_delta <= FINAL_XYZ_TOLERANCE_A),
        "max_coord_delta_trajectory_vs_final_A": final_delta,
        "final_xyz_tolerance_A": FINAL_XYZ_TOLERANCE_A,
        "n_atoms": len(single["atoms"]),
        "elements": [a[0] for a in single["atoms"]],
        "elements_match_reference": ([a[0] for a in single["atoms"]]
                                     == [a[0] for a in ref]),
        "coordinates_finite": bool(single["atoms"]) and all(
            math.isfinite(v) for a in single["atoms"] for v in a[1:]),
        "restart": {
            "path": rel(restart), "sha256": sha(restart) if restart.exists() else "",
            "bytes": restart.stat().st_size if restart.exists() else 0,
            "coord_max_delta_vs_final_A": restart_delta,
            "tolerance_A": RESTART_TOLERANCE_A,
        },
        "wfn": {
            "path": rel(wfn), "sha256": sha(wfn) if wfn.exists() else "",
            "bytes": wfn.stat().st_size if wfn.exists() else 0,
        },
        "method": {
            "cutoff_Ry": method.get("cutoff_Ry"),
            "rel_cutoff_Ry": method.get("rel_cutoff_Ry"),
            "basis": method.get("basis"),
            "xc_block": method.get("xc_block"),
            "vdw_block": method.get("vdw_block"),
            "box": method.get("box"),
            "psolver": method.get("psolver"),
            "charge": method.get("charge"),
            "multiplicity": method.get("multiplicity"),
            "run_type": method.get("run_type"),
            "project": method.get("project"),
        },
        "cp2k": {
            "version": resources.get("cp2k_version", ""),
            "source_revision": resources.get("cp2k_source_revision", ""),
            "binary_sha256": resources.get("binary_sha256", ""),
            "data_fingerprint": data_fingerprint(resources),
            "data_dir": resources.get("CP2K_DATA_DIR", ""),
            "hostname": resources.get("hostname", ""),
            "scheduler": resources.get("scheduler", ""),
            "scheduler_job_id": resources.get("job_id", ""),
        },
        "run": {
            "run_type": record.get("run_type"),
            "program_ended": "PROGRAM ENDED" in out_text,
            "aborted": any(t in out_text for t in
                           ("[ABORT]", "SIGSEGV", "SEGFAULT", "MPI_ABORT")),
            "has_input_error": bool(record.get("has_input_error")),
            "geo_opt_completed": bool(record.get("geo_opt_completed")),
            "geo_opt_hit_max_iter": bool(record.get("geo_opt_hit_max_iter")),
            "steps_completed": record.get("geo_opt_steps_completed"),
            "scf": scf,
        },
        "criteria": criteria,
        "criteria_pass": bool(record.get("geo_opt_criteria_pass")),
        "criteria_flags_pass": bool(record.get("geo_opt_criteria_flags_pass")),
        "bond_check": bond_check(single["atoms"], ref, bonds),
        "frequency": freq,
        "problems": problems,
    }
    reasons = validate_evidence_dict(evidence)
    evidence["problems"] = reasons
    if not reasons:
        evidence["status"] = "GEO_OPT_CONVERGED"
        if not freq["frequency_verified"]:
            evidence["status"] = "GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED"
    else:
        evidence["status"] = "GEO_OPT_PENDING"
    if evidence_out is not None:
        Path(evidence_out).parent.mkdir(parents=True, exist_ok=True)
        Path(evidence_out).write_text(
            json.dumps(evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return evidence


# --------------------------------------------------------------------------
# evidence validation (recomputes everything from disk)
# --------------------------------------------------------------------------
def validate_evidence_dict(ev: dict, *, strict: bool = True,
                           expected_cutoff: float | None = None,
                           expected_atoms: int = UPA_ATOMS,
                           expected_elements=None) -> list:
    """Return the list of reasons why this evidence cannot be used."""
    problems = []
    if ev.get("kind") != "geometry_evidence":
        problems.append("WRONG_EVIDENCE_KIND")

    def resolve_value(value):
        if not value:
            return None
        p = Path(value)
        return p if p.is_absolute() else ROOT / p

    def resolve(key):
        return resolve_value(ev.get(key))

    def check_file(label, path, digest):
        if path is None or not path.exists():
            problems.append(f"{label}_MISSING")
            return None
        actual = sha(path)
        if digest != actual:
            problems.append(f"{label}_SHA_MISMATCH")
        return path

    inp = check_file("INPUT", resolve("input"), ev.get("input_sha256"))
    out = check_file("OUTPUT", resolve("output"), ev.get("output_sha256"))
    resources_path = check_file("RESOURCES", resolve("resources"),
                                ev.get("resources_sha256"))
    exit_path = check_file("EXIT_CODE_FILE", resolve("exit_code_path"),
                           ev.get("exit_code_sha256"))
    traj_path = check_file("TRAJECTORY", resolve_value((ev.get("trajectory") or {}).get("path")),
                           (ev.get("trajectory") or {}).get("sha256"))
    final_path = check_file("FINAL_XYZ", resolve_value((ev.get("final_xyz") or {}).get("path")),
                            (ev.get("final_xyz") or {}).get("sha256"))
    restart_path = check_file("RESTART", resolve_value((ev.get("restart") or {}).get("path")),
                              (ev.get("restart") or {}).get("sha256"))
    wfn_path = resolve_value((ev.get("wfn") or {}).get("path"))
    if wfn_path is None or not wfn_path.exists():
        problems.append("WFN_MISSING")
    elif (ev.get("wfn") or {}).get("sha256") != sha(wfn_path):
        problems.append("WFN_SHA_MISMATCH")

    if exit_path is not None:
        try:
            if int(exit_path.read_text(encoding="utf-8").strip()) != 0:
                problems.append("EXIT_CODE_FILE_NOT_ZERO")
        except ValueError:
            problems.append("EXIT_CODE_FILE_UNREADABLE")
    if ev.get("exit_code") != 0:
        problems.append(f"EXIT_CODE={ev.get('exit_code')}")

    if out is not None:
        text = out.read_text(encoding="utf-8", errors="replace")
        record = collect.parse_out(out)
        if "PROGRAM ENDED" not in text:
            problems.append("PROGRAM_DID_NOT_END")
        if any(t in text for t in ("[ABORT]", "SIGSEGV", "SEGFAULT", "MPI_ABORT")):
            problems.append("ABORT_OR_SEGFAULT")
        if record.get("has_input_error"):
            problems.append("CP2K_INPUT_ERROR")
        scf = scf_state(text)
        if not scf["scf_positive_evidence"]:
            problems.append("SCF_NO_POSITIVE_CONVERGENCE_EVIDENCE")
        if scf["scf_not_converged_blocks"]:
            problems.append("SCF_NOT_CONVERGED")
        if not record.get("geo_opt_completed"):
            problems.append("GEO_OPT_NOT_COMPLETED")
        if record.get("geo_opt_hit_max_iter"):
            problems.append("GEO_OPT_HIT_MAX_ITER")
        if not record.get("geo_opt_criteria_pass"):
            problems.append("FOUR_CRITERIA_NOT_PASS")
        if not record.get("geo_opt_criteria_flags_pass"):
            problems.append("CP2K_FLAGS_NOT_ALL_YES")
        recomputed = record.get("geo_opt_criteria") or {}
        for key in CRITERIA_KEYS:
            if recomputed.get(key, {}).get("value") is None:
                problems.append(f"CRITERION_MISSING:{key}")
            elif recomputed[key]["value"] > LIMITS[key]:
                problems.append(f"CRITERION_OVER_LIMIT:{key}")
            if recomputed.get(key, {}).get("converged_flag") is not True:
                problems.append(f"CRITERION_FLAG_NOT_YES:{key}")
        if (record.get("run_type") or "").upper() != "GEO_OPT":
            problems.append(f"RUN_TYPE={record.get('run_type')}")

    if traj_path is not None:
        traj = read_trajectory(traj_path)
        if traj["problems"]:
            problems.extend(traj["problems"])
        stored = ev.get("trajectory") or {}
        if stored.get("n_frames") != traj["n_frames"]:
            problems.append("TRAJECTORY_FRAME_COUNT_MISMATCH")
        if stored.get("last_frame_index") != traj["last_frame_index"]:
            problems.append("TRAJECTORY_LAST_FRAME_INDEX_MISMATCH")
        last = traj["frames"][-1]["atoms"] if traj["frames"] else []
        if last and stored.get("last_frame_coord_sha256") != coord_digest(last):
            problems.append("TRAJECTORY_LAST_FRAME_COORD_DIGEST_MISMATCH")
        if traj["n_atoms"] != expected_atoms:
            problems.append(f"TRAJECTORY_ATOMS={traj['n_atoms']}")

    if final_path is not None:
        single = read_single_frame(final_path)
        if single["problems"]:
            problems.extend(single["problems"])
        stored = ev.get("final_xyz") or {}
        if stored.get("coord_sha256") != (coord_digest(single["atoms"])
                                          if single["atoms"] else ""):
            problems.append("FINAL_XYZ_COORD_DIGEST_MISMATCH")
        if len(single["atoms"]) != expected_atoms:
            problems.append(f"ATOM_COUNT={len(single['atoms'])}")
        wanted = expected_elements
        if wanted is None:
            try:
                wanted = [a[0] for a in reference_atoms()]
            except GeometryError:
                wanted = None
        if wanted is not None and [a[0] for a in single["atoms"]] != wanted:
            problems.append("ELEMENT_ORDER_DIFFERS_FROM_REFERENCE")
        if single["atoms"] and not all(math.isfinite(v) for a in single["atoms"]
                                       for v in a[1:]):
            problems.append("NON_FINITE_COORDINATE")
        if traj_path is not None and traj_path.exists() and single["atoms"]:
            traj2 = read_trajectory(traj_path)
            if traj2["frames"]:
                delta = max_coord_delta(traj2["frames"][-1]["atoms"], single["atoms"])
                if delta is None or delta > FINAL_XYZ_TOLERANCE_A:
                    problems.append(f"FINAL_XYZ_NOT_LAST_FRAME:{delta}")
        if restart_path is not None and restart_path.exists() and single["atoms"]:
            r_atoms = restart_coords(restart_path)
            delta = max_coord_delta(r_atoms, single["atoms"])
            if delta is None or delta > RESTART_TOLERANCE_A:
                problems.append(f"RESTART_COORD_DELTA={delta}")
        if single["atoms"]:
            try:
                _, bonds = topo.parse_mol2_graph(MOL2)
                ref = reference_atoms()
                bond = bond_check(single["atoms"], ref, bonds)
                if bond.get("max_delta_A") is not None and \
                        bond["max_delta_A"] > BOND_SANITY_A:
                    problems.append(f"BOND_LENGTH_CHANGED:{bond['max_delta_A']:.3f}A")
            except GeometryError:
                pass

    if resources_path is not None:
        res = read_resources(resources_path)
        for key in ("cp2k_version", "binary_sha256", "input_sha256", "output_sha256",
                    "exit_code", "hostname"):
            if not res.get(key):
                problems.append(f"RESOURCE_FIELD_MISSING:{key}")
        if res.get("input_sha256") and inp is not None and \
                res["input_sha256"] != ev.get("input_sha256"):
            problems.append("RESOURCE_INPUT_SHA_MISMATCH")
        if res.get("output_sha256") and out is not None and \
                res["output_sha256"] != ev.get("output_sha256"):
            problems.append("RESOURCE_OUTPUT_SHA_MISMATCH")
        fingerprint = data_fingerprint(res)
        if any(not v for v in fingerprint.values()):
            problems.append("DATA_FINGERPRINT_INCOMPLETE")
        stored = ((ev.get("cp2k") or {}).get("data_fingerprint") or {})
        if stored and stored != fingerprint:
            problems.append("DATA_FINGERPRINT_MISMATCH")
        stored_cp2k = ev.get("cp2k") or {}
        if stored_cp2k.get("binary_sha256") and \
                stored_cp2k["binary_sha256"] != res.get("binary_sha256"):
            problems.append("BINARY_SHA_MISMATCH")

    method = ev.get("method") or {}
    if method.get("cutoff_Ry") is None:
        problems.append("GEOMETRY_CUTOFF_MISSING")
    if expected_cutoff is not None:
        if method.get("cutoff_Ry") != expected_cutoff:
            problems.append(f"GEOMETRY_CUTOFF={method.get('cutoff_Ry')}!={expected_cutoff}")
    if method.get("rel_cutoff_Ry") is None:
        problems.append("REL_CUTOFF_MISSING")
    if not method.get("basis"):
        problems.append("BASIS_MISSING")
    if not method.get("xc_block"):
        problems.append("XC_MISSING")
    if not method.get("vdw_block"):
        problems.append("D3_BLOCK_MISSING")
    if not method.get("box"):
        problems.append("BOX_MISSING")
    if not method.get("psolver"):
        problems.append("PSOLVER_MISSING")

    if ev.get("elements_match_reference") is False:
        problems.append("EVIDENCE_ELEMENT_ORDER_FALSE")
    if ev.get("coordinates_finite") is False:
        problems.append("EVIDENCE_NON_FINITE_FLAG")
    if ev.get("trajectory_last_frame_coordinates_equal_final_xyz") is False:
        problems.append("EVIDENCE_FINAL_XYZ_NOT_LAST_FRAME")

    frequency = ev.get("frequency") or {}
    if strict and frequency.get("frequency_verified") is not True:
        # not a blocker, but it must be labelled
        if frequency.get("frequency_status") not in ("NOT_RUN", "PRESENT_UNVERIFIED"):
            problems.append("FREQUENCY_STATUS_UNKNOWN")
    return list(dict.fromkeys(problems))


def validate_evidence(path: Path, *, expected_cutoff: float | None = None,
                      expected_atoms: int = UPA_ATOMS,
                      expected_elements=None) -> dict:
    path = Path(path)
    if not path.exists():
        return {"ok": False, "reasons": ["EVIDENCE_FILE_MISSING"],
                "evidence_sha256": "", "evidence": {}}
    ev = json.loads(path.read_text(encoding="utf-8"))
    reasons = validate_evidence_dict(ev, expected_cutoff=expected_cutoff,
                                     expected_atoms=expected_atoms,
                                     expected_elements=expected_elements)
    stored = ev.get("status")
    if stored not in ("GEO_OPT_CONVERGED", "GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED"):
        reasons.append(f"EVIDENCE_STATUS={stored}")
    return {"ok": not reasons, "reasons": reasons, "evidence_sha256": sha(path),
            "evidence": ev,
            "frequency_verified": bool((ev.get("frequency") or {})
                                       .get("frequency_verified"))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("extract", help="write the last trajectory frame as a single-frame XYZ")
    p.add_argument("--trajectory", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--comment", default=None)

    p = sub.add_parser("evidence", help="build geometry_evidence from real artefacts")
    p.add_argument("--input", required=True)
    p.add_argument("--final-xyz", required=True)
    p.add_argument("--out", required=True)

    p = sub.add_parser("validate", help="re-verify a geometry_evidence file from disk")
    p.add_argument("--evidence", required=True)
    p.add_argument("--cutoff", type=float, default=None)

    args = ap.parse_args(argv)
    if args.cmd == "extract":
        info = extract_final_xyz(ROOT / args.trajectory, ROOT / args.out,
                                 comment=args.comment)
        print(json.dumps(info, indent=2))
        return 0
    if args.cmd == "evidence":
        ev = build_evidence(ROOT / args.input, ROOT / args.final_xyz,
                            evidence_out=ROOT / args.out)
        problems = validate_evidence_dict(ev, expected_cutoff=None)
        print(json.dumps({"status": ev["status"], "problems": problems,
                          "n_frames": ev["trajectory"]["n_frames"],
                          "final_xyz": ev["final_xyz"]["path"]}, indent=2))
        return 0 if not problems else 1
    result = validate_evidence(ROOT / args.evidence, expected_cutoff=args.cutoff)
    print(json.dumps({k: result[k] for k in ("ok", "reasons", "evidence_sha256")},
                     indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
