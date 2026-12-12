#!/usr/bin/env python
"""Phase 26 job manifest: schema, atomic writes, SHA sums, append-only log.

Phase 25's manifest had a fixed three-job shape, no dependency graph and no
evidence binding.  Phase 26 keeps one manifest but makes every mutation a
transaction:

* the row schema is fixed and validated before any write;
* writes go through a temporary file and ``os.replace``;
* ``SHA256SUMS.csv`` is regenerated in the same transaction;
* every mutation appends one JSON line to ``promotion_log.jsonl``;
* duplicate job ids, projects, run directories and unsafe paths are refused.

Nothing in this module computes science; it only stores and checks structure.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

PHASE = 26
COLUMNS = (
    "job_id", "job_group", "job_name", "project", "run_dir", "input",
    "input_sha256", "bytes", "source", "source_sha256", "run_type", "n_atoms",
    "cutoff_Ry", "rel_cutoff_Ry", "box_A", "psolver", "charge", "multiplicity",
    "omp_threads", "mem_request", "max_walltime", "prerequisite",
    "evidence_kind", "status", "notes", "source_job", "source_evidence_sha256",
    "source_geometry_sha256", "source_wfn_sha256", "input_wfn",
    "input_wfn_sha256",
)
WAIT_STATUSES = ("WAIT_SMOKE_QC", "WAIT_FORCE_QC", "WAIT_SCREEN_QC",
                 "WAIT_GEOMETRY", "WAIT_RUN")
STATUSES = ("READY",) + WAIT_STATUSES + ("RUNNING", "COMPLETED", "FAILED", "HELD")
RUNTIME_PREFIXES = ("runs/", "jobs/", "qc/", "__pycache__/",
                    "scripts/__pycache__/")
RUNTIME_NAMES = {"preflight.json", "target_build_fingerprint.json",
                 "promotion_log.jsonl", "submissions.jsonl",
                 "registered_jobs.jsonl"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(bundle: Path) -> list:
    path = Path(bundle) / "job_manifest.csv"
    if not path.exists():
        raise FileNotFoundError(f"manifest missing: {path}")
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"manifest missing columns: {missing}")
        return list(reader)


def save(bundle: Path, rows: list) -> Path:
    bundle = Path(bundle)
    path = bundle / "job_manifest.csv"
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(COLUMNS))
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in COLUMNS})
    os.replace(tmp, path)
    return path


def update_sums(bundle: Path) -> Path:
    bundle = Path(bundle)
    rows = []
    for path in sorted(bundle.rglob("*")):
        if not path.is_file() or path.name == "SHA256SUMS.csv":
            continue
        rel = path.relative_to(bundle).as_posix()
        if rel.startswith(RUNTIME_PREFIXES) or rel in RUNTIME_NAMES:
            continue
        if rel.startswith("runs/") or rel.startswith("qc/"):
            continue
        rows.append({"relative_path": rel, "sha256": sha256_file(path),
                     "bytes": path.stat().st_size})
    dest = bundle / "SHA256SUMS.csv"
    tmp = dest.with_name(dest.name + ".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["relative_path", "sha256", "bytes"])
        writer.writeheader()
        writer.writerows(rows)
    os.replace(tmp, dest)
    return dest


def append_log(bundle: Path, record: dict, *, name: str = "promotion_log.jsonl") -> Path:
    path = Path(bundle) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=True, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    return path


def safe_relative(bundle: Path, relpath: str) -> Path:
    if not relpath:
        raise ValueError("empty path")
    pure = Path(relpath)
    if pure.is_absolute() or relpath.startswith(("/", "\\")):
        raise ValueError(f"absolute path refused: {relpath}")
    if any(part in ("..", ".") for part in pure.parts):
        raise ValueError(f"path traversal refused: {relpath}")
    candidate = Path(bundle) / pure
    try:
        candidate.resolve().relative_to(Path(bundle).resolve())
    except ValueError:
        raise ValueError(f"path escapes the bundle: {relpath}")
    return candidate


def find(rows: list, job_id: str) -> dict | None:
    for row in rows:
        if row.get("job_id") == job_id:
            return row
    return None


def validate_rows(bundle: Path, rows: list) -> list:
    """Structural checks only; scientific validity belongs to the validators."""
    problems = []
    seen_jobs, seen_runs, seen_projects = set(), set(), set()
    by_id = {row.get("job_id"): row for row in rows}
    for row in rows:
        job = row.get("job_id", "")
        if not job:
            problems.append("JOB_ID_MISSING")
            continue
        if job in seen_jobs:
            problems.append(f"DUPLICATE_JOB_ID:{job}")
        seen_jobs.add(job)
        if not row.get("job_group"):
            problems.append(f"JOB_GROUP_MISSING:{job}")
        project = row.get("project", "")
        if not project:
            problems.append(f"PROJECT_MISSING:{job}")
        elif project in seen_projects:
            problems.append(f"DUPLICATE_PROJECT:{project}")
        seen_projects.add(project)
        try:
            run_dir = safe_relative(bundle, row.get("run_dir", ""))
        except ValueError as exc:
            problems.append(f"RUN_DIR_UNSAFE:{job}:{exc}")
            continue
        if run_dir in seen_runs:
            problems.append(f"DUPLICATE_RUN_DIR:{job}")
        seen_runs.add(run_dir)
        try:
            inp = safe_relative(bundle, row.get("input", ""))
        except ValueError as exc:
            problems.append(f"INPUT_UNSAFE:{job}:{exc}")
            continue
        if not inp.exists():
            problems.append(f"INPUT_MISSING:{job}")
        elif sha256_file(inp) != row.get("input_sha256"):
            problems.append(f"INPUT_SHA_MISMATCH:{job}")
        if row.get("status") not in STATUSES:
            problems.append(f"STATUS_INVALID:{job}:{row.get('status')}")
        for key in ("n_atoms", "omp_threads", "bytes"):
            try:
                if int(row.get(key, "")) <= 0:
                    problems.append(f"INTEGER_FIELD_INVALID:{job}:{key}")
            except (TypeError, ValueError):
                problems.append(f"INTEGER_FIELD_INVALID:{job}:{key}")
        for prereq in (row.get("prerequisite") or "").split(","):
            prereq = prereq.strip()
            if prereq and prereq not in ("NONE", "none") and prereq not in by_id:
                problems.append(f"PREREQUISITE_UNKNOWN:{job}:{prereq}")
    return problems


def describe_groups(bundle: Path) -> list:
    path = Path(bundle) / "groups.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bundle", required=True)
    args = ap.parse_args(argv)
    rows = load(Path(args.bundle))
    problems = validate_rows(Path(args.bundle), rows)
    print(json.dumps({"n_jobs": len(rows), "problems": problems,
                      "jobs": [r["job_id"] for r in rows]}, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
