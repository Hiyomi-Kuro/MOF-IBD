#!/usr/bin/env python
"""Phase 25 independent bundle verifier (self-contained, stdlib only).

Phase 24's submitter executed ``import phase24_verify_bundle`` but that module
was **not inside the submission bundle**, so ``--submit`` could never run on the
cluster (``ModuleNotFoundError``).  Phase 25 ships this verifier in the bundle
and refuses to submit unless:

* every required file exists, including the verifier itself;
* ``SHA256SUMS.csv`` covers every static file and every hash matches;
* the manifest is internally consistent (unique jobs, safe relative paths,
  matching input SHA-256, valid resources);
* the 250 Ry reference and the 300 Ry candidate are method-identical apart from
  the MGRID ``CUTOFF``;
* the submitter imports only the standard library plus modules that are present
  in this bundle;
* a scheduler script can be rendered for every job with absolute paths and no
  ``--wrap``.

Usage:
    python phase25_verify_bundle.py --bundle .
    python phase25_verify_bundle.py --bundle . --json result.json
"""
from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

import phase25_scheduler as sched

PHASE = 25
DATA_FILES = ("BASIS_MOLOPT", "BASIS_MOLOPT_UCL", "GTH_POTENTIALS", "dftd3.dat")
REQUIRED_FILES = (
    "job_manifest.csv",
    "groups.csv",
    "SHA256SUMS.csv",
    "README.md",
    "force_criteria_pointer.json",
    "scripts/setup_env.sh",
    "scripts/preflight_phase25.sh",
    "scripts/run_phase25_one.sh",
    "scripts/submit_phase25.py",
    "scripts/phase25_verify_bundle.py",
    "scripts/phase25_build_preflight.py",
    "scripts/phase25_scheduler.py",
    "scripts/phase25_final_frame.py",
    "scripts/submit_one_pbs.pbs",
)
RUNTIME_PREFIXES = ("runs/", "jobs/", "qc/", "__pycache__/", "scripts/__pycache__/")
RUNTIME_NAMES = {"preflight.json", "target_build_fingerprint.json",
                 "promotion_log.jsonl", "submitted.jsonl"}
REQUIRED_COLUMNS = (
    "job_id", "job_group", "project", "run_dir", "input", "input_sha256",
    "n_atoms", "cutoff_Ry", "run_type", "charge", "multiplicity",
    "omp_threads", "mem_request", "max_walltime", "prerequisite", "status",
)
ALLOWED_IMPORTS = set(getattr(sys, "stdlib_module_names", ())) | {
    "phase25_scheduler", "phase25_verify_bundle", "__future__"}
FORCE_TABLE_HEADER = "FORCES| Atom"

try:
    _REPO_SCRIPTS = Path(__file__).resolve().parent
except OSError:  # pragma: no cover
    _REPO_SCRIPTS = Path(".")


class VerifyError(Exception):
    pass


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_rel(bundle: Path, relpath: str) -> Path:
    if not relpath:
        raise VerifyError("empty path")
    pure = Path(relpath)
    if pure.is_absolute() or relpath.startswith(("/", "\\")):
        raise VerifyError(f"absolute path refused: {relpath}")
    if any(part in ("..", ".") for part in pure.parts):
        raise VerifyError(f"path traversal refused: {relpath}")
    candidate = Path(bundle) / pure
    resolved = candidate.resolve()
    try:
        resolved.relative_to(Path(bundle).resolve())
    except ValueError:
        raise VerifyError(f"path escapes the bundle: {relpath}")
    return candidate


# --------------------------------------------------------------------------
# CP2K input audit
# --------------------------------------------------------------------------
def normalise(text: str) -> str:
    lines, in_mgrid = [], False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        line = " ".join(line.split())
        tokens = line.split()
        if tokens[0].upper() == "PROJECT":
            continue
        if line.upper() == "&MGRID":
            in_mgrid = True
        elif line.upper() == "&END MGRID":
            in_mgrid = False
        elif in_mgrid and tokens[0].upper() == "CUTOFF" and len(tokens) >= 2:
            line = "CUTOFF <CUTOFF>"
        lines.append(line)
    return "\n".join(lines)


def _block(text: str, start: str, end: str) -> str:
    i = text.find(start)
    if i < 0:
        return ""
    j = text.find(end, i)
    return text[i:j + len(end)] if j >= 0 else text[i:]


def read_input_summary(path: Path) -> dict:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    coord = re.search(r"&COORD\n(.*?)&END COORD", text, re.S)
    atoms = []
    if coord:
        for line in coord.group(1).splitlines():
            parts = line.split()
            if len(parts) >= 4:
                atoms.append((parts[0], float(parts[1]), float(parts[2]),
                              float(parts[3])))
    mgrid = "\n".join(line.split("#", 1)[0]
                      for line in _block(text, "&MGRID", "&END MGRID").splitlines())
    cutoffs = re.findall(r"^\s*CUTOFF\s+(\S+)", mgrid, re.M)
    rel = re.findall(r"^\s*REL_CUTOFF\s+(\S+)", mgrid, re.M)
    norm = normalise(text)
    return {
        "path": str(path),
        "sha256": sha256_file(path),
        "n_atoms": len(atoms),
        "elements": [a[0] for a in atoms],
        "coords": [a[1:] for a in atoms],
        "cutoff_Ry": float(cutoffs[0]) if len(cutoffs) == 1 else None,
        "cutoff_count": len(cutoffs),
        "rel_cutoff_Ry": float(rel[0]) if len(rel) == 1 else None,
        "normalised": norm,
        "run_type": (re.search(r"RUN_TYPE\s+(\S+)", norm).group(1)
                     if re.search(r"RUN_TYPE\s+(\S+)", norm) else ""),
        "charge": (re.search(r"^\s*CHARGE\s+(\S+)", norm, re.M).group(1)
                   if re.search(r"^\s*CHARGE\s+(\S+)", norm, re.M) else "0"),
        "multiplicity": (re.search(r"^\s*MULTIPLICITY\s+(\S+)", norm, re.M).group(1)
                         if re.search(r"^\s*MULTIPLICITY\s+(\S+)", norm, re.M) else "1"),
        "forces_print": bool(re.search(r"&FORCES\s+ON", norm)),
        "has_forces_block": bool(re.search(r"&FORCES\s+ON", norm)),
    }


def input_pair_audit(bundle: Path, rows: list) -> dict:
    problems = []
    ref_rows = [r for r in rows if r.get("job_group") == "force_reference"]
    cand_rows = [r for r in rows if r.get("job_group") == "force_convergence"]
    if len(ref_rows) != 1:
        problems.append(f"FORCE_REFERENCE_ROWS={len(ref_rows)}")
    if len(cand_rows) != 1:
        problems.append(f"FORCE_CANDIDATE_ROWS={len(cand_rows)}")
    detail = {"reference": None, "candidate": None, "identical_except_cutoff": False}
    if problems:
        return {"problems": problems, "detail": detail}
    ref = read_input_summary(bundle / ref_rows[0]["input"])
    cand = read_input_summary(bundle / cand_rows[0]["input"])
    detail = {"reference": {k: v for k, v in ref.items() if k not in ("coords", "normalised")},
              "candidate": {k: v for k, v in cand.items() if k not in ("coords", "normalised")}}
    for label, summary, row in (("reference", ref, ref_rows[0]),
                                ("candidate", cand, cand_rows[0])):
        if summary["n_atoms"] != 46:
            problems.append(f"{label.upper()}_ATOMS={summary['n_atoms']}")
        if summary["run_type"].upper() != "ENERGY_FORCE":
            problems.append(f"{label.upper()}_RUN_TYPE={summary['run_type']}")
        if not summary["has_forces_block"]:
            problems.append(f"{label.upper()}_FORCES_PRINT_MISSING")
        if summary["charge"] != "0":
            problems.append(f"{label.upper()}_CHARGE={summary['charge']}")
        if summary["multiplicity"] != "1":
            problems.append(f"{label.upper()}_MULTIPLICITY={summary['multiplicity']}")
        if summary["sha256"] != row.get("input_sha256"):
            problems.append(f"{label.upper()}_SHA_DIFFERS_FROM_MANIFEST")
        if summary["cutoff_Ry"] is None:
            problems.append(f"{label.upper()}_CUTOFF_NOT_UNIQUE")
    if ref["cutoff_Ry"] != 250.0:
        problems.append(f"REFERENCE_CUTOFF={ref['cutoff_Ry']}")
    if cand["cutoff_Ry"] not in (300.0, 350.0, 400.0):
        problems.append(f"CANDIDATE_CUTOFF={cand['cutoff_Ry']}")
    if (ref["elements"] != cand["elements"] or
            ref["coords"] != cand["coords"]):
        problems.append("GEOMETRY_DIFFERS_BETWEEN_REFERENCE_AND_CANDIDATE")
    if ref["normalised"] != cand["normalised"]:
        problems.append("METHOD_DIFFERS_BEYOND_CUTOFF")
    detail["identical_except_cutoff"] = (
        ref["normalised"] == cand["normalised"] and
        ref["elements"] == cand["elements"] and
        ref["coords"] == cand["coords"])
    return {"problems": problems, "detail": detail}


# --------------------------------------------------------------------------
# manifest
# --------------------------------------------------------------------------
def load_manifest(bundle: Path) -> list:
    path = Path(bundle) / "job_manifest.csv"
    if not path.exists():
        raise VerifyError(f"manifest missing: {path}")
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise VerifyError(f"manifest missing columns: {missing}")
        return list(reader)


def validate_rows(bundle: Path, rows: list) -> list:
    problems = []
    seen_jobs, seen_runs, seen_projects = set(), set(), set()
    for row in rows:
        job = row.get("job_id", "")
        if not sched.JOB_ID_RE.match(job):
            problems.append(f"JOB_ID_INVALID:{job}")
        if job in seen_jobs:
            problems.append(f"DUPLICATE_JOB_ID:{job}")
        seen_jobs.add(job)
        if not sched.GROUP_RE.match(row.get("job_group", "")):
            problems.append(f"JOB_GROUP_INVALID:{job}")
        if not row.get("project"):
            problems.append(f"PROJECT_MISSING:{job}")
        project = row.get("project", "")
        if project in seen_projects:
            problems.append(f"DUPLICATE_PROJECT:{project}")
        seen_projects.add(project)
        try:
            run_dir = _safe_rel(bundle, row.get("run_dir", ""))
        except VerifyError as exc:
            problems.append(f"RUN_DIR_UNSAFE:{job}:{exc}")
            continue
        if run_dir in seen_runs:
            problems.append(f"DUPLICATE_RUN_DIR:{job}")
        seen_runs.add(run_dir)
        try:
            inp = _safe_rel(bundle, row.get("input", ""))
        except VerifyError as exc:
            problems.append(f"INPUT_UNSAFE:{job}:{exc}")
            continue
        if not inp.exists():
            problems.append(f"INPUT_MISSING:{job}")
            continue
        if sha256_file(inp) != row.get("input_sha256"):
            problems.append(f"INPUT_SHA_MISMATCH:{job}")
        if not sched.SHA_RE.match(row.get("input_sha256", "")):
            problems.append(f"INPUT_SHA_INVALID:{job}")
        if not row.get("input", "").endswith(".inp"):
            problems.append(f"INPUT_NOT_INP:{job}")
        try:
            if int(row.get("n_atoms", "")) <= 0:
                problems.append(f"N_ATOMS_INVALID:{job}")
        except ValueError:
            problems.append(f"N_ATOMS_INVALID:{job}")
        if not sched.MEM_RE.match(row.get("mem_request", "")):
            problems.append(f"MEM_INVALID:{job}")
        if not sched.WALL_RE.match(row.get("max_walltime", "")):
            problems.append(f"WALLTIME_INVALID:{job}")
        try:
            if int(row.get("omp_threads", "")) <= 0:
                problems.append(f"OMP_THREADS_INVALID:{job}")
        except ValueError:
            problems.append(f"OMP_THREADS_INVALID:{job}")
        if row.get("status") not in ("READY", "WAIT_SMOKE_QC", "WAIT_FORCE_QC",
                                     "WAIT_SCREEN_QC", "WAIT_GEOMETRY", "HELD"):
            problems.append(f"STATUS_INVALID:{job}:{row.get('status')}")
        stale = sched.stale_artifacts(run_dir, project)
        if stale:
            problems.append(f"STALE_ARTEFACT:{job}:{stale}")
    if "smoke_water_dimer" not in seen_jobs:
        problems.append("SMOKE_JOB_MISSING")
    return problems


def group_audit(bundle: Path, rows: list) -> list:
    problems = []
    path = Path(bundle) / "groups.csv"
    if not path.exists():
        return ["GROUPS_FILE_MISSING"]
    with path.open(encoding="utf-8-sig", newline="") as fh:
        groups = {r.get("job_group") for r in csv.DictReader(fh)}
    manifest_groups = {r.get("job_group") for r in rows}
    for name in manifest_groups - groups:
        problems.append(f"GROUP_NOT_DECLARED:{name}")
    for required in ("smoke_test", "force_reference", "force_convergence"):
        if required not in groups:
            problems.append(f"GROUP_NOT_REGISTERED:{required}")
    return problems


# --------------------------------------------------------------------------
# SHA sums
# --------------------------------------------------------------------------
def load_sums(bundle: Path) -> dict:
    path = Path(bundle) / "SHA256SUMS.csv"
    if not path.exists():
        raise VerifyError("SHA256SUMS.csv missing")
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    return {r.get("relative_path", ""): r for r in rows}


def file_audit(bundle: Path) -> tuple:
    problems = []
    for relpath in REQUIRED_FILES:
        if not (Path(bundle) / relpath).exists():
            problems.append(f"REQUIRED_FILE_MISSING:{relpath}")
    sums = load_sums(bundle)
    listed = set(sums)
    for relpath in REQUIRED_FILES:
        if relpath == "SHA256SUMS.csv":
            continue
        if relpath not in listed:
            problems.append(f"NOT_IN_SHA256SUMS:{relpath}")
    for relpath, record in sums.items():
        try:
            target = _safe_rel(bundle, relpath)
        except VerifyError as exc:
            problems.append(f"SUMS_UNSAFE:{relpath}:{exc}")
            continue
        if not target.exists():
            problems.append(f"SUMS_FILE_MISSING:{relpath}")
            continue
        actual = sha256_file(target)
        if actual != record.get("sha256"):
            problems.append(f"SHA_MISMATCH:{relpath}")
        try:
            if int(record.get("bytes", "")) != target.stat().st_size:
                problems.append(f"BYTES_MISMATCH:{relpath}")
        except ValueError:
            problems.append(f"BYTES_INVALID:{relpath}")
    for path in sorted(Path(bundle).rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(bundle).as_posix()
        if rel == "SHA256SUMS.csv" or rel in listed:
            continue
        if rel.startswith(RUNTIME_PREFIXES) or rel in RUNTIME_NAMES:
            continue
        problems.append(f"UNLISTED_FILE:{rel}")
    return problems, sums


# --------------------------------------------------------------------------
# self-containment
# --------------------------------------------------------------------------
def import_audit(bundle: Path) -> tuple:
    problems, imports = [], {}
    for name in ("submit_phase25.py", "phase25_build_preflight.py",
                 "phase25_verify_bundle.py", "phase25_scheduler.py"):
        path = Path(bundle) / "scripts" / name
        if not path.exists():
            problems.append(f"MODULE_MISSING:{name}")
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            problems.append(f"MODULE_SYNTAX_ERROR:{name}:{exc}")
            continue
        found = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                found.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                found.add(node.module.split(".")[0])
        imports[name] = sorted(found)
        for module in sorted(found):
            if module not in ALLOWED_IMPORTS:
                problems.append(f"EXTERNAL_IMPORT:{name}:{module}")
            elif module.startswith("phase25_") and module not in \
                    ("phase25_scheduler", "phase25_verify_bundle"):
                problems.append(f"IMPORT_NOT_IN_BUNDLE:{name}:{module}")
    return problems, imports


def runner_audit(bundle: Path, rows: list) -> list:
    problems = []
    path = Path(bundle) / "scripts" / "run_phase25_one.sh"
    if not path.exists():
        return ["RUNNER_MISSING"]
    text = path.read_text(encoding="utf-8", errors="replace")
    for token in ("setup_env.sh", "phase25_build_preflight.py",
                  "PHASE25_RUN_DIR", "PHASE25_INPUT", "PHASE25_INPUT_SHA",
                  "PHASE25_OMP_THREADS", "phase25_final_frame",
                  "input_wfn_sha256", "output_wfn_sha256"):
        if token not in text:
            problems.append(f"RUNNER_MISSING_TOKEN:{token}")
    if "sha256sum" not in text:
        problems.append("RUNNER_MISSING_SHA256SUM")
    for token in ('"$run_dir/$project$suffix"', '"$project-RESTART.input.wfn"',
                  '"$project-RESTART.wfn"'):
        if token not in text:
            problems.append(f"RUNNER_MISSING_PROJECT_PREFIX:{token}")
    return problems


def script_audit(bundle: Path, rows: list, scheduler: str = "slurm") -> tuple:
    problems, shas = [], {}
    runner = Path(bundle) / "scripts" / "run_phase25_one.sh"
    for row in rows:
        run_dir = Path(bundle) / row["run_dir"]
        input_path = Path(bundle) / row["input"]
        enriched = dict(row, phase_job=f"ph25_{row['job_id']}")
        try:
            if scheduler == "slurm":
                script = sched.render_slurm_script(
                    enriched, bundle=bundle, runner=runner, run_dir=run_dir,
                    input_path=input_path)
            else:
                script = sched.render_pbs_script(
                    enriched, bundle=bundle, runner=runner, run_dir=run_dir,
                    input_path=input_path)
        except sched.ScriptError as exc:
            problems.append(f"SCRIPT_RENDER_FAILED:{row['job_id']}:{exc}")
            continue
        if "--wrap" in script:
            problems.append(f"SCRIPT_USES_WRAP:{row['job_id']}")
        for key in ("PHASE25_JOB_ID", "PHASE25_JOB_GROUP", "PHASE25_SCHEDULER",
                    "PHASE25_RUN_DIR", "PHASE25_INPUT", "PHASE25_INPUT_SHA",
                    "PHASE25_OMP_THREADS"):
            if key not in script:
                problems.append(f"SCRIPT_ENV_MISSING:{row['job_id']}:{key}")
        if not str(run_dir.resolve()).startswith(str(bundle.resolve())):
            problems.append(f"SCRIPT_RUN_DIR_ESCAPES:{row['job_id']}")
        shas[row["job_id"]] = {"scheduler": scheduler,
                               "sha256": sched.sha256_text(script),
                               "bytes": len(script.encode("utf-8"))}
    return problems, shas


def submit_guard_audit(bundle: Path) -> list:
    path = Path(bundle) / "scripts" / "submit_phase25.py"
    if not path.exists():
        return ["SUBMITTER_MISSING"]
    text = path.read_text(encoding="utf-8", errors="replace")
    problems = []
    for token in ('"--submit"', "phase25_verify_bundle", "dry_run",
                  "query_scheduler"):
        if token not in text:
            problems.append(f"SUBMITTER_MISSING_TOKEN:{token}")
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return [f"SUBMITTER_SYNTAX_ERROR:{exc}"]
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and any(
                kw.arg == "shell" and isinstance(kw.value, ast.Constant)
                and kw.value.value is True for kw in node.keywords):
            problems.append("SUBMITTER_UNSAFE_SHELL")
        if isinstance(node, ast.Constant) and node.value == "--wrap":
            problems.append("SUBMITTER_USES_WRAP")
    return problems


# --------------------------------------------------------------------------
# public API
# --------------------------------------------------------------------------
def verify(bundle: Path, *, scheduler: str = "slurm") -> dict:
    bundle = Path(bundle).resolve()
    problems = []
    if not (bundle / "job_manifest.csv").exists():
        return {"ok": False, "problems": ["NOT_A_PHASE25_BUNDLE"],
                "bundle": str(bundle)}
    file_problems, sums = file_audit(bundle)
    problems.extend(file_problems)
    try:
        rows = load_manifest(bundle)
    except VerifyError as exc:
        return {"ok": False, "problems": problems + [str(exc)],
                "bundle": str(bundle)}
    problems.extend(validate_rows(bundle, rows))
    problems.extend(group_audit(bundle, rows))
    pair = input_pair_audit(bundle, rows)
    problems.extend(pair["problems"])
    import_problems, imports = import_audit(bundle)
    problems.extend(import_problems)
    problems.extend(runner_audit(bundle, rows))
    script_problems, script_shas = script_audit(bundle, rows, scheduler)
    problems.extend(script_problems)
    problems.extend(submit_guard_audit(bundle))
    pointer = Path(bundle) / "force_criteria_pointer.json"
    criteria_info = {}
    if pointer.exists():
        data = json.loads(pointer.read_text(encoding="utf-8"))
        criteria_info = {"pointer": data.get("relative_path") or data.get("path"),
                         "sha256": data.get("sha256"),
                         "matches_phase22": data.get("sha256") ==
                         "cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac"}
        if not criteria_info["matches_phase22"]:
            problems.append("FORCE_CRITERIA_POINTER_NOT_PHASE22_FROZEN")
    else:
        problems.append("FORCE_CRITERIA_POINTER_MISSING")
    return {
        "kind": "phase25_bundle_verification",
        "phase": PHASE,
        "bundle": str(bundle),
        "ok": not problems,
        "problems": list(dict.fromkeys(problems)),
        "n_files": len(sums),
        "manifest_sha256": sha256_file(bundle / "job_manifest.csv"),
        "n_jobs": len(rows),
        "jobs": [r.get("job_id") for r in rows],
        "input_pair": pair["detail"],
        "imports": imports,
        "scripts": script_shas,
        "criteria": criteria_info,
        "generated_script_sha256": {k: v["sha256"] for k, v in script_shas.items()},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bundle", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--scheduler", choices=("slurm", "pbs"), default="slurm")
    ap.add_argument("--json", default=None)
    args = ap.parse_args(argv)
    result = verify(Path(args.bundle), scheduler=args.scheduler)
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.json:
        dest = Path(args.json)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
