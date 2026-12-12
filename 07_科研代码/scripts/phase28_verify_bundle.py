#!/usr/bin/env python
"""Phase 28 independent bundle verifier (shipped inside the bundle).

Runs with nothing but a Python 3 interpreter: it imports the standard library
and the modules shipped beside it.

It checks:

* every required file exists, every static file is listed in ``SHA256SUMS.csv``
  with a matching hash and byte count, and nothing is unlisted;
* **strict publication state**: by default any runtime artefact (``runs/``,
  ``jobs/``, ``qc/``, ``__pycache__/``, a frozen fingerprint, a promotion log)
  is a verification failure.  ``--allow-runtime`` exists only for post-run
  forensic audits and reports the artefacts it tolerated;
* the manifest schema, unique job ids / PROJECTs / run dirs, safe paths, input
  SHAs, the real ``PROJECT`` inside every input, and the 6/46-atom split;
* the prerequisite graph and evidence kinds declared in ``groups.csv``;
* the frozen Phase 22 force-criteria SHA;
* that the two 46-atom inputs share geometry and differ only in ``MGRID
  CUTOFF`` and ``PROJECT`` (a static check; the scientific comparison is done by
  the independent force-comparison QC on real outputs);
* scheduler scripts render deterministically for both Slurm and PBS, with
  absolute paths, no ``--wrap`` and the ``PHASE28_*`` contract;
* the runner's fail-closed preflight and the submitter's argv-only,
  side-effect-free dry-run design.
"""
from __future__ import annotations

import sys

# Never write bytecode caches into a published bundle: the strict verifier
# treats scripts/__pycache__/ as a runtime artefact.
sys.dont_write_bytecode = True

import argparse
import ast
import csv
import hashlib
import json
import re
from pathlib import Path

import phase26_job_manifest as manifest
import phase26_project_artifacts as artifacts
import phase26_resources as resources
import phase28_evidence as evidence_json
import phase28_scheduler as sched

PHASE = 28
BUNDLE_SCHEMA = "phase28-bundle-v1"
DATA_FILES = ("BASIS_MOLOPT", "BASIS_MOLOPT_UCL", "GTH_POTENTIALS", "dftd3.dat")
CRITERIA_SHA = "cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac"
REQUIRED_FILES = (
    "job_manifest.csv", "groups.csv", "SHA256SUMS.csv", "README.md",
    "force_criteria_pointer.json", "target_build_fingerprint.json",
    "scripts/setup_env.sh", "scripts/preflight_phase28.sh",
    "scripts/run_phase28_one.sh", "scripts/submit_phase28.py",
    "scripts/phase28_verify_bundle.py", "scripts/phase28_build_preflight.py",
    "scripts/phase28_scheduler.py", "scripts/phase26_job_manifest.py",
    "scripts/phase26_project_artifacts.py", "scripts/phase26_resources.py",
    "scripts/phase26_final_frame.py", "scripts/phase28_evidence.py",
    "scripts/submit_one_pbs.pbs",
)
RUNTIME_PREFIXES = ("runs/", "jobs/", "qc/", "__pycache__/",
                    "scripts/__pycache__/")
STATIC_ALLOWED_RUNTIME_NAMES = {"target_build_fingerprint.json"}
RUNTIME_NAMES = {"preflight.json", "promotion_log.jsonl", "submitted.jsonl",
                 "registered_jobs.jsonl", "submissions.jsonl"}
EVIDENCE_KINDS = {"", "smoke_qc", "force_run_qc", "cutoff_force_qc", "screen_qc",
                  "wfn_restart_qc", "geometry_evidence"}
ALLOWED_IMPORTS = set(getattr(sys, "stdlib_module_names", ())) | {
    "phase28_scheduler", "phase26_project_artifacts", "phase26_resources",
    "phase26_job_manifest", "phase28_verify_bundle", "phase28_evidence",
    "__future__"}
SHIPPED_MODULES = (
    "submit_phase28.py", "phase28_build_preflight.py",
    "phase28_verify_bundle.py", "phase28_scheduler.py",
    "phase26_project_artifacts.py", "phase26_resources.py",
    "phase26_job_manifest.py", "phase26_final_frame.py",
    "phase28_evidence.py",
)


class VerifyError(Exception):
    pass


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe(bundle: Path, relpath: str) -> Path:
    if not relpath:
        raise VerifyError("empty path")
    pure = Path(relpath)
    if pure.is_absolute() or relpath.startswith(("/", "\\")):
        raise VerifyError(f"absolute path refused: {relpath}")
    if any(part in ("..", ".") for part in pure.parts):
        raise VerifyError(f"path traversal refused: {relpath}")
    candidate = Path(bundle) / pure
    try:
        candidate.resolve().relative_to(Path(bundle).resolve())
    except ValueError:
        raise VerifyError(f"path escapes the bundle: {relpath}")
    return candidate


def load_sums(bundle: Path) -> dict:
    path = Path(bundle) / "SHA256SUMS.csv"
    if not path.exists():
        raise VerifyError("SHA256SUMS.csv missing")
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return {row["relative_path"]: row for row in csv.DictReader(fh)}


def file_audit(bundle: Path, *, allow_runtime: bool) -> tuple:
    problems, tolerated = [], []
    for relpath in REQUIRED_FILES:
        if not (Path(bundle) / relpath).exists():
            problems.append(f"REQUIRED_FILE_MISSING:{relpath}")
    sums = load_sums(bundle)
    for relpath in REQUIRED_FILES:
        if relpath != "SHA256SUMS.csv" and \
                relpath not in STATIC_ALLOWED_RUNTIME_NAMES and \
                relpath not in sums:
            problems.append(f"NOT_IN_SHA256SUMS:{relpath}")
    for relpath, record in sums.items():
        try:
            target = _safe(bundle, relpath)
        except VerifyError as exc:
            problems.append(f"SUMS_UNSAFE:{relpath}:{exc}")
            continue
        if not target.exists():
            problems.append(f"SUMS_FILE_MISSING:{relpath}")
            continue
        if sha256_file(target) != record.get("sha256"):
            problems.append(f"SHA_MISMATCH:{relpath}")
        try:
            if int(record.get("bytes", "")) != target.stat().st_size:
                problems.append(f"BYTES_MISMATCH:{relpath}")
        except ValueError:
            problems.append(f"BYTES_INVALID:{relpath}")
    listed = set(sums)
    for path in sorted(Path(bundle).rglob("*")):
        rel = path.relative_to(bundle).as_posix()
        runtime = rel.startswith(RUNTIME_PREFIXES) or rel in RUNTIME_NAMES
        if path.is_dir():
            if runtime:
                if allow_runtime:
                    tolerated.append(rel + "/")
                else:
                    problems.append(f"RUNTIME_ARTIFACT:{rel}/")
            continue
        if rel == "SHA256SUMS.csv":
            continue
        if rel in listed:
            continue
        if rel in STATIC_ALLOWED_RUNTIME_NAMES:
            continue
        if runtime and allow_runtime:
            tolerated.append(rel)
            continue
        problems.append(f"{'RUNTIME_ARTIFACT' if runtime else 'UNLISTED_FILE'}:{rel}")
    return problems, sums, tolerated


def manifest_audit(bundle: Path) -> tuple:
    problems = []
    rows = manifest.load(bundle)
    problems.extend(manifest.validate_rows(bundle, rows))
    seen_wfn = set()
    for row in rows:
        job = row.get("job_id", "")
        try:
            input_path = _safe(bundle, row["input"])
            project = artifacts.parse_project(input_path)
        except (VerifyError, KeyError, artifacts.ProjectError):
            problems.append(f"PROJECT_UNREADABLE:{job}")
            continue
        if row.get("project") != project:
            problems.append(f"PROJECT_DIFFERS_FROM_INPUT:{job}")
        if not _safe_ok(bundle, row.get("run_dir", "")):
            continue
        expected = artifacts.artifact_paths(
            Path(bundle) / row["run_dir"], project,
            artifacts.input_basename(input_path))
        if Path(expected["input"]).name != input_path.name:
            problems.append(f"RUNNER_BASENAME_MISMATCH:{job}")
        if not row.get("evidence_kind") and row.get("job_group") not in (
                "smoke_test", "force_reference"):
            problems.append(f"EVIDENCE_KIND_MISSING:{job}")
        if row.get("evidence_kind") not in EVIDENCE_KINDS:
            problems.append(f"EVIDENCE_KIND_INVALID:{job}")
        wfn = row.get("input_wfn") or ""
        if wfn:
            try:
                wfn_path = _safe(bundle, wfn)
            except VerifyError as exc:
                problems.append(f"INPUT_WFN_UNSAFE:{job}:{exc}")
                continue
            if not wfn_path.exists():
                problems.append(f"INPUT_WFN_MISSING:{job}")
            elif sha256_file(wfn_path) != row.get("input_wfn_sha256"):
                problems.append(f"INPUT_WFN_SHA_MISMATCH:{job}")
            if Path(wfn_path).name != f"{project}-RESTART.wfn":
                problems.append(f"INPUT_WFN_NAME_MISMATCH:{job}")
            if wfn in seen_wfn:
                problems.append(f"INPUT_WFN_REUSED:{job}")
            seen_wfn.add(wfn)
        if int(row.get("n_atoms", 0)) >= 46:
            mem = row.get("mem_request", "")
            if mem.endswith("G") and int(mem[:-1]) < 20:
                problems.append(f"MEM_TOO_SMALL_FOR_46_ATOMS:{job}")
            if int(row.get("omp_threads", 0)) > 16:
                problems.append(f"OMP_THREADS_IMPLAUSIBLE:{job}")
        res_path = _safe(bundle, row["run_dir"]) / "preflight.json" if _safe_ok(
            bundle, row.get("run_dir", "")) else None
        if res_path is not None and res_path.exists():
            problems.append(f"RUN_DIR_NOT_FRESH:{job}")
    return problems, rows


def _safe_ok(bundle: Path, relpath: str) -> bool:
    try:
        _safe(bundle, relpath)
        return True
    except VerifyError:
        return False


def _coord_block(text: str) -> list:
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.strip().upper().startswith("&COORD"):
            block = []
            for inner in lines[index + 1:]:
                if inner.strip().startswith("&END"):
                    break
                if inner.strip():
                    block.append(" ".join(inner.split()))
            return block
    return []


def input_pair_audit(bundle: Path, rows: list) -> list:
    problems = []
    by_group = {r.get("job_group"): r for r in rows}
    reference = by_group.get("force_reference")
    candidate = by_group.get("force_convergence")
    if not reference or not candidate:
        return ["FORCE_PAIR_NOT_REGISTERED"]
    try:
        ref_text = _safe(bundle, reference["input"]).read_text(encoding="utf-8")
        cand_text = _safe(bundle, candidate["input"]).read_text(encoding="utf-8")
    except (VerifyError, OSError) as exc:
        return [f"FORCE_PAIR_UNREADABLE:{exc}"]
    ref_block = _coord_block(ref_text)
    cand_block = _coord_block(cand_text)
    if len(ref_block) != 46 or len(cand_block) != 46:
        problems.append(f"FORCE_PAIR_ATOMS:{len(ref_block)}/{len(cand_block)}")
    if ref_block != cand_block:
        problems.append("FORCE_PAIR_GEOMETRY_DIFFERS")
    def method_lines(text: str) -> list:
        kept = []
        for raw in text.splitlines():
            line = raw.split("#", 1)[0].rstrip()
            if not line.strip():
                continue
            if line.strip().upper().startswith("PROJECT"):
                kept.append("PROJECT <project>")
                continue
            kept.append(re.sub(r"(CUTOFF\s+)\d+", r"\1<cutoff>", line))
        return kept

    if method_lines(ref_text) != method_lines(cand_text):
        problems.append("FORCE_PAIR_DIFFERS_BEYOND_CUTOFF")
    if float(reference.get("cutoff_Ry") or 0) != 250.0:
        problems.append(f"REFERENCE_CUTOFF={reference.get('cutoff_Ry')}")
    if float(candidate.get("cutoff_Ry") or 0) not in (300.0, 350.0, 400.0):
        problems.append(f"CANDIDATE_CUTOFF={candidate.get('cutoff_Ry')}")
    for label, row, text in (("REFERENCE", reference, ref_text),
                             ("CANDIDATE", candidate, cand_text)):
        if not re.search(r"&FORCE_EVAL.*?&PRINT\s*\n(?:.*\n)*?\s*&FORCES\s+ON",
                         text, flags=re.DOTALL | re.IGNORECASE):
            problems.append(f"{label}_FORCES_PRINT_MISSING")
        if re.search(r"SCF_GUESS\s+RESTART", text, flags=re.IGNORECASE):
            problems.append(f"{label}_UNEXPECTED_SCF_RESTART")
    return problems


def group_audit(bundle: Path, rows: list) -> list:
    problems = []
    groups = {g.get("job_group"): g for g in manifest.describe_groups(bundle)}
    for required in ("smoke_test", "force_reference", "force_convergence"):
        if required not in groups:
            problems.append(f"GROUP_NOT_REGISTERED:{required}")
    for row in rows:
        group = row.get("job_group")
        if group not in groups:
            problems.append(f"GROUP_NOT_DECLARED:{group}")
            continue
        declared = (groups[group].get("evidence_kind") or "").strip()
        if declared and declared != (row.get("evidence_kind") or "").strip():
            problems.append(f"EVIDENCE_KIND_DIFFERS_FROM_GROUP:{row['job_id']}")
    for row in rows:
        for prereq in (row.get("prerequisite") or "").split(","):
            prereq = prereq.strip()
            if prereq and prereq != "NONE" and manifest.find(rows, prereq) is None:
                problems.append(f"PREREQUISITE_UNKNOWN:{row['job_id']}:{prereq}")
    return problems


def import_audit(bundle: Path) -> tuple:
    problems, imports = [], {}
    for name in SHIPPED_MODULES:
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
    return problems, imports


def runner_audit(bundle: Path) -> list:
    path = Path(bundle) / "scripts" / "run_phase28_one.sh"
    if not path.exists():
        return ["RUNNER_MISSING"]
    text = path.read_text(encoding="utf-8", errors="replace")
    problems = []
    for token in ("setup_env.sh", "phase28_build_preflight.py",
                  "phase26_project_artifacts.py", "phase26_resources.py",
                  "phase26_final_frame.py", "PHASE28_RUN_DIR", "PHASE28_INPUT",
                  "PHASE28_INPUT_SHA", "PHASE28_OMP_THREADS", "PHASE28_INPUT_WFN",
                  "input_wfn_sha256", "output_wfn_sha256",
                  "scheduler_accounting_sha256", "RESOURCE_EVIDENCE_INVALID",
                  "PREFLIGHT_FAILED", "rss_launcher", "rss_group",
                  "phase28_job_id"):
        if token not in text:
            problems.append(f"RUNNER_MISSING_TOKEN:{token}")
    head = text.split("phase28_build_preflight.py", 1)[-1].split("\n", 2)[0]
    if "|| true" in head:
        problems.append("RUNNER_PREFLIGHT_FAIL_OPEN")
    if 'scheduler_accounting_sha256=$accounting_sha"  echo' in text:
        problems.append("RUNNER_RESOURCE_FIELD_CONCATENATION")
    for token in ('"$run_dir/$project$suffix"', '"$project-RESTART.wfn"',
                  '"$project-RESTART.input.wfn"'):
        if token not in text:
            problems.append(f"RUNNER_MISSING_PROJECT_PREFIX:{token}")
    return problems


def script_audit(bundle: Path, rows: list) -> tuple:
    problems, shas = [], {}
    runner = Path(bundle) / "scripts" / "run_phase28_one.sh"
    for row in rows:
        if row.get("status") in ("COMPLETED",):
            continue
        run_dir = Path(bundle) / row["run_dir"]
        input_path = Path(bundle) / row["input"]
        enriched = dict(row, phase_job=f"ph28_{row['job_id']}")
        for scheduler in ("slurm", "pbs"):
            try:
                if scheduler == "slurm":
                    first = sched.render_slurm_script(
                        enriched, bundle=bundle, runner=runner, run_dir=run_dir,
                        input_path=input_path)
                    second = sched.render_slurm_script(
                        enriched, bundle=bundle, runner=runner, run_dir=run_dir,
                        input_path=input_path)
                else:
                    first = sched.render_pbs_script(
                        enriched, bundle=bundle, runner=runner, run_dir=run_dir,
                        input_path=input_path)
                    second = sched.render_pbs_script(
                        enriched, bundle=bundle, runner=runner, run_dir=run_dir,
                        input_path=input_path)
            except sched.ScriptError as exc:
                problems.append(f"SCRIPT_RENDER_FAILED:{row['job_id']}:"
                                f"{scheduler}:{exc}")
                continue
            if first != second:
                problems.append(f"SCRIPT_NOT_DETERMINISTIC:{row['job_id']}:"
                                f"{scheduler}")
            if "--wrap" in first:
                problems.append(f"SCRIPT_USES_WRAP:{row['job_id']}")
            for key in ("PHASE28_JOB_ID", "PHASE28_JOB_GROUP",
                        "PHASE28_SCHEDULER", "PHASE28_RUN_DIR", "PHASE28_INPUT",
                        "PHASE28_INPUT_SHA", "PHASE28_OMP_THREADS"):
                if key not in first:
                    problems.append(f"SCRIPT_ENV_MISSING:{row['job_id']}:{key}")
            shas[f"{row['job_id']}:{scheduler}"] = {
                "sha256": sched.sha256_text(first),
                "bytes": len(first.encode("utf-8"))}
    return problems, shas


def submit_guard_audit(bundle: Path) -> list:
    path = Path(bundle) / "scripts" / "submit_phase28.py"
    if not path.exists():
        return ["SUBMITTER_MISSING"]
    text = path.read_text(encoding="utf-8", errors="replace")
    problems = []
    for token in ('"--submit"', "phase28_verify_bundle", "dry_run",
                  "query_scheduler", "accounting_argv", "--emit-plan",
                  "create_run_dirs", "bundle was not modified"):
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


def verify(bundle: Path, *, allow_runtime: bool = False) -> dict:
    bundle = Path(bundle).resolve()
    problems = []
    if not (bundle / "job_manifest.csv").exists():
        return {"kind": "phase28_bundle_verification", "phase": PHASE,
                "bundle": str(bundle), "ok": False,
                "problems": ["NOT_A_PHASE28_BUNDLE"]}
    file_problems, sums, tolerated = file_audit(bundle, allow_runtime=allow_runtime)
    problems.extend(file_problems)
    try:
        rows = manifest.load(bundle)
    except (VerifyError, ValueError, FileNotFoundError) as exc:
        return {"kind": "phase28_bundle_verification", "phase": PHASE,
                "bundle": str(bundle), "ok": False,
                "problems": problems + [str(exc)]}
    man_problems, rows = manifest_audit(bundle)
    problems.extend(man_problems)
    problems.extend(group_audit(bundle, rows))
    problems.extend(input_pair_audit(bundle, rows))
    import_problems, imports = import_audit(bundle)
    problems.extend(import_problems)
    problems.extend(runner_audit(bundle))
    script_problems, script_shas = script_audit(bundle, rows)
    problems.extend(script_problems)
    problems.extend(submit_guard_audit(bundle))
    pointer = bundle / "force_criteria_pointer.json"
    criteria = {}
    if pointer.exists():
        try:
            data = evidence_json.load(pointer, label="force_criteria_pointer")
        except evidence_json.EvidenceError as exc:
            problems.append(f"FORCE_CRITERIA_POINTER_INVALID:{exc}")
            data = {}
        criteria = {"sha256": data.get("sha256"),
                    "matches_phase22": data.get("sha256") == CRITERIA_SHA}
        if data and not criteria["matches_phase22"]:
            problems.append("FORCE_CRITERIA_POINTER_NOT_PHASE22_FROZEN")
    else:
        problems.append("FORCE_CRITERIA_POINTER_MISSING")
    return {
        "kind": "phase28_bundle_verification",
        "phase": PHASE,
        "bundle_schema": BUNDLE_SCHEMA,
        "bundle": str(bundle),
        "ok": not problems,
        "problems": list(dict.fromkeys(problems)),
        "n_files": len(sums),
        "static_files": sorted(sums),
        "runtime_artifacts_tolerated": sorted(tolerated),
        "strict_publication_state": not allow_runtime,
        "manifest_sha256": sha256_file(bundle / "job_manifest.csv"),
        "n_jobs": len(rows),
        "jobs": [r.get("job_id") for r in rows],
        "groups": sorted({r.get("job_group") for r in rows}),
        "declared_groups": sorted({g.get("job_group") for g in
                                   manifest.describe_groups(bundle)}),
        "imports": imports,
        "scripts": script_shas,
        "criteria": criteria,
        "generated_script_sha256": {k: v["sha256"]
                                    for k, v in script_shas.items()},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bundle",
                    default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--json", default=None)
    ap.add_argument("--allow-runtime", action="store_true",
                    help="post-run audit only: tolerate known runtime artefacts")
    args = ap.parse_args(argv)
    result = verify(Path(args.bundle), allow_runtime=args.allow_runtime)
    text = json.dumps(result, indent=2, ensure_ascii=True)
    if args.json:
        dest = Path(args.json)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
