#!/usr/bin/env python
"""Phase 26 resource-record parser and integrity validator.

Phase 25's runner wrote this line:

    echo "scheduler_accounting_sha256=$accounting_sha"  echo "OMP_NUM_THREADS=$omp"

which is a *single* ``echo`` with an extra argument, so the resource file ended
up with ``scheduler_accounting_sha256=<sha> echo OMP_NUM_THREADS=1`` and no
``OMP_NUM_THREADS`` key at all.  Every downstream reader then silently lost the
thread count and accepted a corrupted SHA.

Phase 26 rules:

* one ``key=value`` per line, key unique, key non-empty;
* every SHA-256 field is exactly 64 lowercase hex characters;
* numeric fields parse as numbers;
* the scheduler accounting file, when named, must exist and match its SHA;
* a record that violates any rule is ``RESOURCE_EVIDENCE_INVALID`` and can never
  become a scientific PASS.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PHASE = 26
KEY_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
MEM_RE = re.compile(r"^[0-9]+[MG]$")
ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

DATA_FILES = ("BASIS_MOLOPT", "BASIS_MOLOPT_UCL", "GTH_POTENTIALS", "dftd3.dat")
DATA_KEY = {name: f"data_{name.replace('.', '_')}_sha256" for name in DATA_FILES}

SHA_FIELDS = (
    "binary_sha256", "input_sha256", "output_sha256", "preflight_sha256",
    "output_wfn_sha256", "restart_sha256", "trajectory_sha256",
    "final_xyz_sha256", "scheduler_accounting_sha256",
) + tuple(DATA_KEY.values())
# Values that may legitimately be ``NONE`` when the artefact does not exist.
NULLABLE_SHA = {"trajectory_sha256", "final_xyz_sha256",
                "scheduler_accounting_sha256", "output_wfn_sha256",
                "restart_sha256"}
INT_FIELDS = (
    "wall_seconds", "OMP_NUM_THREADS", "allocated_cpus", "scf_converged_blocks",
    "scf_not_converged_blocks", "exit_code",
)
REQUIRED = (
    "runner", "phase", "job_id", "phase26_job_id", "job_group", "project",
    "run_dir", "hostname", "cluster_identity", "scheduler", "cp2k_version",
    "cp2k_source_revision", "binary_path", "binary_sha256", "CP2K_DATA_DIR",
    "preflight_path", "preflight_sha256", "input_file", "input_sha256",
    "output_file", "output_sha256", "started_utc", "finished_utc",
    "wall_seconds", "peak_rss_mb", "peak_rss_source", "launcher_rss_mb",
    "OMP_NUM_THREADS", "allocated_cpus", "allocated_memory", "walltime_limit",
    "scf_converged_blocks", "scf_not_converged_blocks", "exit_code",
    "scheduler_state", "scientific_state", "wfn_restart_fell_back_to_atomic",
    "input_wfn_path", "input_wfn_sha256", "output_wfn_path",
    "output_wfn_sha256", "restart_sha256", "trajectory_path",
    "trajectory_sha256", "final_xyz_path", "final_xyz_sha256",
    "scheduler_accounting_path", "scheduler_accounting_sha256",
) + tuple(DATA_KEY.values())
RSS_SOURCES = {"SLURM_SACCT_MAXRSS", "PBS_QSTAT_MEMORY", "CGROUP_MEMORY_PEAK",
               "PROCESS_GROUP_VMHWM_SUM_UPPER_BOUND", "RSS_UNAVAILABLE",
               "EXTERNAL_ACCOUNTING"}


class ResourceError(Exception):
    """Caller error; never a scientific verdict."""


def sha(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_text(text: str) -> dict:
    """Strictly parse ``key=value`` lines.  Returns fields + parse problems."""
    fields, problems, keys = {}, [], []
    for number, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.count("=") != 1:
            problems.append(f"RESOURCE_LINE_MALFORMED:{number}:{raw!r}")
            continue
        key, value = raw.split("=", 1)
        if not KEY_RE.match(key):
            problems.append(f"RESOURCE_KEY_INVALID:{number}:{key!r}")
            continue
        if key in fields:
            problems.append(f"RESOURCE_KEY_DUPLICATE:{key}")
            continue
        if value != value.strip() or "\t" in value or "\n" in value:
            problems.append(f"RESOURCE_VALUE_WHITESPACE:{key}")
            continue
        fields[key] = value
        keys.append(key)
    return {"fields": fields, "problems": problems, "keys": keys}


def _numeric(key: str, value: str, problems: list) -> None:
    if key in INT_FIELDS:
        try:
            int(value)
        except (TypeError, ValueError):
            problems.append(f"RESOURCE_NUMERIC_INVALID:{key}={value!r}")
    if key == "peak_rss_mb":
        if value not in ("RSS_UNAVAILABLE",) and not value.isdigit():
            problems.append(f"RESOURCE_NUMERIC_INVALID:{key}={value!r}")
    if key == "allocated_memory":
        if not (MEM_RE.match(value) or value.isdigit()):
            problems.append(f"RESOURCE_MEMORY_INVALID:{key}={value!r}")


def _sha_fields(fields: dict, problems: list) -> None:
    for key in SHA_FIELDS:
        value = fields.get(key, "")
        if key in NULLABLE_SHA and value == "NONE":
            continue
        if not SHA_RE.match(value or ""):
            problems.append(f"RESOURCE_SHA_INVALID:{key}={value!r}")
    for key in ("input_wfn_sha256",):
        value = fields.get(key, "")
        if value == "NONE":
            continue
        if not SHA_RE.match(value or ""):
            problems.append(f"RESOURCE_SHA_INVALID:{key}={value!r}")


def _accounting(fields: dict, problems: list, *, run_dir: Path | None) -> dict:
    path_s = fields.get("scheduler_accounting_path", "NONE")
    sha_s = fields.get("scheduler_accounting_sha256", "NONE")
    if path_s == "NONE":
        if sha_s != "NONE":
            problems.append("RESOURCE_ACCOUNTING_SHA_WITHOUT_PATH")
        return {"path": None, "sha256": None, "verified": False,
                "note": "SCHEDULER_ACCOUNTING_NOT_RECORDED"}
    path = Path(path_s)
    if not path.is_absolute() and run_dir is not None:
        path = Path(run_dir) / path
    if not path.exists():
        problems.append("RESOURCE_ACCOUNTING_FILE_MISSING")
        return {"path": str(path), "sha256": sha_s, "verified": False,
                "note": "SCHEDULER_ACCOUNTING_FILE_MISSING"}
    actual = sha(path)
    if sha_s != actual:
        problems.append("RESOURCE_ACCOUNTING_SHA_MISMATCH")
        return {"path": str(path), "sha256": sha_s, "actual": actual,
                "verified": False, "note": "SCHEDULER_ACCOUNTING_SHA_MISMATCH"}
    return {"path": str(path), "sha256": sha_s, "verified": True,
            "note": "SCHEDULER_ACCOUNTING_VERIFIED"}


def validate(path: Path, *, require=REQUIRED, run_dir: Path | None = None,
             expected: dict | None = None,
             verify_accounting: bool = True) -> dict:
    path = Path(path)
    problems = []
    if not path.exists():
        return {"ok": False, "status": "RESOURCE_EVIDENCE_INVALID",
                "problems": ["RESOURCES_MISSING"], "fields": {},
                "sha256": "", "accounting": {}}
    parsed = parse_text(path.read_text(encoding="utf-8", errors="replace"))
    fields = parsed["fields"]
    problems.extend(parsed["problems"])
    for key in require:
        if key not in fields or fields[key] == "":
            problems.append(f"RESOURCE_FIELD_MISSING:{key}")
    for key in fields:
        if key in SHA_FIELDS or key in INT_FIELDS or key in ("peak_rss_mb",
                                                            "allocated_memory"):
            _numeric(key, fields[key], problems)
    _sha_fields(fields, problems)
    if fields.get("scheduler") not in ("slurm", "pbs"):
        problems.append(f"RESOURCE_SCHEDULER={fields.get('scheduler')!r}")
    if fields.get("peak_rss_source") and fields["peak_rss_source"] not in RSS_SOURCES:
        problems.append(f"RESOURCE_RSS_SOURCE={fields['peak_rss_source']!r}")
    if fields.get("wfn_restart_fell_back_to_atomic") not in ("YES", "NO"):
        problems.append("RESOURCE_WFN_FALLBACK_FLAG_INVALID")
    for key in ("started_utc", "finished_utc"):
        if fields.get(key) and not ISO_RE.match(fields[key]):
            problems.append(f"RESOURCE_TIMESTAMP_INVALID:{key}")
    try:
        if int(fields.get("OMP_NUM_THREADS", "0")) <= 0:
            problems.append("RESOURCE_OMP_THREADS_NOT_POSITIVE")
        if int(fields.get("allocated_cpus", "0")) <= 0:
            problems.append("RESOURCE_ALLOCATED_CPUS_NOT_POSITIVE")
    except ValueError:
        pass
    for name in DATA_FILES:
        if DATA_KEY[name] not in fields:
            problems.append(f"RESOURCE_DATA_SHA_MISSING:{name}")
    if expected:
        for key, value in expected.items():
            if value not in (None, "") and fields.get(key) != str(value):
                problems.append(f"RESOURCE_EXPECTED_MISMATCH:{key}")
    accounting = _accounting(fields, problems, run_dir=run_dir) \
        if verify_accounting else {}
    return {
        "ok": not problems,
        "status": "VALID" if not problems else "RESOURCE_EVIDENCE_INVALID",
        "problems": list(dict.fromkeys(problems)),
        "fields": fields,
        "sha256": sha(path),
        "accounting": accounting,
        "n_keys": len(fields),
    }


def write_atomic(path: Path, fields: dict) -> Path:
    """Write a validated record atomically (used by tests and repair tools)."""
    problems = []
    if len(fields) != len(set(fields)):
        problems.append("RESOURCE_KEY_DUPLICATE")
    for key, value in fields.items():
        if not KEY_RE.match(key):
            problems.append(f"RESOURCE_KEY_INVALID:{key}")
        if "\n" in str(value) or "=" in str(value):
            problems.append(f"RESOURCE_VALUE_INVALID:{key}")
    if problems:
        raise ResourceError("; ".join(problems))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("".join(f"{k}={v}\n" for k, v in fields.items()),
                   encoding="utf-8", newline="\n")
    check = validate(tmp, require=())
    if check["problems"]:
        tmp.unlink(missing_ok=True)
        raise ResourceError("; ".join(check["problems"]))
    tmp.replace(path)
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check")
    p.add_argument("--file", required=True)
    p.add_argument("--run-dir", default=None)
    p.add_argument("--minimal", action="store_true",
                   help="structural checks only (no required-field set)")
    p = sub.add_parser("show")
    p.add_argument("--file", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "show":
        parsed = parse_text(Path(args.file).read_text(encoding="utf-8",
                                                      errors="replace"))
        print(json.dumps(parsed, indent=2, ensure_ascii=True))
        return 0 if not parsed["problems"] else 1
    result = validate(Path(args.file),
                      require=() if args.minimal else REQUIRED,
                      run_dir=Path(args.run_dir) if args.run_dir else None)
    print(json.dumps({k: result[k] for k in ("ok", "status", "problems")},
                     indent=2, ensure_ascii=True))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
