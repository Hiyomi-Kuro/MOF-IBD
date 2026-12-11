#!/usr/bin/env python
"""Independent verifier for the Phase 23 HPC bundle.

Separate from the builder so a builder bug cannot certify itself.  It checks:

1. manifest is the only registry; no orphan ``.inp``;
2. every input exists with the recorded SHA and appears in ``SHA256SUMS.csv``;
3. static files are all hashed and unchanged;
4. status vocabulary and the initial state of every group match the Phase 23
   chain (duplicated here on purpose);
5. a non-initial ``READY`` needs a promotion entry whose evidence file still
   exists with the recorded SHA and whose own status fields agree;
6. scheduler resource columns are valid and come from the manifest;
7. the submitter defaults to dry-run, reads CSV, filters READY and never globs;
8. the runner refuses overwrite, verifies the input SHA and records the output
   SHA, WFN/restart/trajectory SHAs and ``RSS_UNAVAILABLE``;
9. the force input is a cutoff-only derivative of the 250 Ry reference;
10. no production/FIRE/fused-ring input is present.

Runtime files (``.out``, ``.resources``, ``qc/``, logs, trajectories) are
ignored by the static hash check but validated through the promotion log.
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
DEFAULT = ROOT / "00_项目管理/Phase23_HPC_submission_bundle"

# Duplicated from the builder on purpose: the verifier must not trust it.
INITIAL = {
    "smoke_test": ("READY", "NONE", None),
    "force_convergence": ("WAIT_SMOKE_QC", "smoke_test", "smoke_qc"),
    "optimizer_screen": ("WAIT_FORCE_QC", "force_convergence", "cutoff_force_qc"),
    "optimizer_continuation": ("WAIT_SCREEN_QC", "optimizer_screen", "screen_qc"),
    "improper_C16": ("WAIT_GEOMETRY", "converged_upa_geometry", "geometry_evidence"),
    "improper_C17": ("WAIT_METHOD_VALIDATION", "c17_method_validation",
                     "c17_method_validation"),
}
VALID_STATUS = {v[0] for v in INITIAL.values()} | {"READY", "HELD"}
EVIDENCE_CLASS = {
    "smoke_qc": {"kind": "smoke_qc", "status": "PASS", "scope": "TARGET_CLUSTER"},
    "cutoff_force_qc": {"kind": "cutoff_force_qc", "status": "PASS"},
    "screen_qc": {"kind": "screen_qc", "status": "PASS"},
    "geometry_evidence": {"kind": "geometry_evidence", "status": "GEO_OPT_CONVERGED"},
    "c17_method_validation": {"kind": "c17_method_validation",
                              "status": "METHOD_VALIDATED"},
}
RUNTIME_SUFFIXES = (".out", ".exit_code", ".resources", ".jobmeta.json", ".time",
                    ".log", ".wfn", ".restart", "-pos-1.xyz", ".rss_samples",
                    ".restart.bak")
RUNTIME_NAMES = {"preflight.json", "promotion_log.jsonl"}
RUNTIME_DIRS = ("qc",)
FORBIDDEN = ("upa_fire.inp", "upa_fire2.inp")

REQUIRED_FILES = ("job_manifest.csv", "groups.csv", "excluded_registry.csv",
                  "SHA256SUMS.csv", "README.md", "preflight_notes.md",
                  "force_criteria_pointer.json")
REQUIRED_SCRIPTS = ("setup_env.sh", "preflight_phase23.sh", "run_phase23_one.sh",
                    "submit_phase23.py", "submit_one_pbs.pbs")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def is_runtime(path: Path, bundle: Path) -> bool:
    rel = path.relative_to(bundle)
    if rel.parts and rel.parts[0] in RUNTIME_DIRS:
        return True
    return path.name in RUNTIME_NAMES or any(path.name.endswith(s) for s in RUNTIME_SUFFIXES)


def verify(bundle: Path = DEFAULT) -> dict:
    bundle = Path(bundle)
    problems, warnings = [], []

    def need(rel):
        p = bundle / rel
        if not p.exists():
            problems.append(f"MISSING:{rel}")
        return p

    for rel in REQUIRED_FILES:
        need(rel)
    for name in REQUIRED_SCRIPTS:
        need(f"scripts/{name}")
    if problems:
        return {"ok": False, "problems": problems, "warnings": warnings,
                "n_inputs": 0, "n_files": 0, "groups": {}}

    with (bundle / "job_manifest.csv").open(encoding="utf-8-sig", newline="") as fh:
        manifest = list(csv.DictReader(fh))
    with (bundle / "groups.csv").open(encoding="utf-8-sig", newline="") as fh:
        groups = {r["job_group"]: r for r in csv.DictReader(fh)}
    with (bundle / "SHA256SUMS.csv").open(encoding="utf-8-sig", newline="") as fh:
        sums = {r["relative_path"]: r for r in csv.DictReader(fh)}
    with (bundle / "excluded_registry.csv").open(encoding="utf-8-sig", newline="") as fh:
        excluded = list(csv.DictReader(fh))
    promotions = []
    log_path = bundle / "promotion_log.jsonl"
    if log_path.exists():
        promotions = [json.loads(line) for line in
                      log_path.read_text(encoding="utf-8").splitlines() if line.strip()]

    # --- manifest -------------------------------------------------------
    ids, inputs, shas = set(), set(), set()
    for row in manifest:
        jid, rel, group = row.get("job_id", ""), row.get("input", ""), row.get("job_group", "")
        if not jid or not rel:
            problems.append(f"MANIFEST_ROW_INCOMPLETE:{row}")
            continue
        if jid in ids:
            problems.append(f"DUPLICATE_JOB_ID:{jid}")
        ids.add(jid)
        if rel in inputs:
            problems.append(f"DUPLICATE_INPUT_PATH:{rel}")
        inputs.add(rel)
        if row.get("input_sha256") in shas:
            problems.append(f"DUPLICATE_INPUT_SHA:{jid}")
        shas.add(row.get("input_sha256"))
        if group not in INITIAL:
            problems.append(f"UNKNOWN_GROUP:{jid}:{group}")
            continue
        if row.get("status") not in VALID_STATUS:
            problems.append(f"INVALID_STATUS:{jid}:{row.get('status')}")
        if row.get("prerequisite") != INITIAL[group][1]:
            problems.append(f"PREREQUISITE_MISMATCH:{jid}")
        if row.get("run_type") not in ("ENERGY_FORCE", "ENERGY", "GEO_OPT"):
            problems.append(f"BAD_RUN_TYPE:{jid}:{row.get('run_type')}")
        if not re.match(r"^[0-9a-f]{64}$", row.get("input_sha256", "")):
            problems.append(f"INPUT_SHA_INVALID:{jid}")
        try:
            if int(row.get("omp_threads", "")) <= 0:
                problems.append(f"OMP_THREADS_NOT_POSITIVE:{jid}")
        except ValueError:
            problems.append(f"OMP_THREADS_NOT_INTEGER:{jid}")
        if not re.match(r"^\d+[MG]$", row.get("mem_request", "")):
            problems.append(f"MEM_REQUEST_INVALID:{jid}")
        if not re.match(r"^\d{1,3}:\d{2}:\d{2}$", row.get("max_walltime", "")):
            problems.append(f"MAX_WALLTIME_INVALID:{jid}")
        if Path(rel).name in FORBIDDEN or "fused_" in Path(rel).name:
            problems.append(f"FORBIDDEN_INPUT:{jid}")
        if "production" in jid.lower():
            problems.append(f"PRODUCTION_IN_MANIFEST:{jid}")
        if not rel.endswith(".inp"):
            problems.append(f"INPUT_NOT_INP:{jid}:{rel}")
        p = bundle / rel
        if not p.exists():
            problems.append(f"MANIFEST_INPUT_MISSING:{rel}")
            continue
        actual = sha(p)
        if actual != row.get("input_sha256"):
            problems.append(f"INPUT_SHA_MISMATCH:{rel}")
        if row.get("source_sha256") and row["source_sha256"] != actual:
            problems.append(f"SOURCE_SHA_MISMATCH:{rel}")
        if rel not in sums:
            problems.append(f"INPUT_NOT_IN_SHA256SUMS:{rel}")
        elif sums[rel]["sha256"] != actual:
            problems.append(f"SHA256SUMS_INPUT_MISMATCH:{rel}")

    # --- orphans / hashes ------------------------------------------------
    on_disk = {p.relative_to(bundle).as_posix()
               for p in (bundle / "inputs").rglob("*.inp")} if (bundle / "inputs").exists() else set()
    for rel in sorted(on_disk - inputs):
        problems.append(f"ORPHAN_INPUT:{rel}")
    for rel in sorted(inputs - on_disk):
        problems.append(f"MANIFEST_ENTRY_WITHOUT_FILE:{rel}")
    static_files = {p.relative_to(bundle).as_posix() for p in bundle.rglob("*")
                    if p.is_file() and p.name != "SHA256SUMS.csv" and not is_runtime(p, bundle)}
    for rel in sorted(static_files - set(sums)):
        problems.append(f"STATIC_FILE_NOT_IN_SHA256SUMS:{rel}")
    for rel in sorted(set(sums) - static_files):
        if not (bundle / rel).exists():
            problems.append(f"SHA256SUMS_ENTRY_WITHOUT_FILE:{rel}")
        else:
            warnings.append(f"SHA256SUMS_ENTRY_NOT_STATIC:{rel}")
    for rel, row in sums.items():
        p = bundle / rel
        if p.exists() and sha(p) != row.get("sha256"):
            problems.append(f"SHA256SUMS_MISMATCH:{rel}")

    # --- groups ----------------------------------------------------------
    if set(groups) != set(INITIAL):
        problems.append(f"GROUP_SET_MISMATCH:{sorted(set(groups) ^ set(INITIAL))}")
    for name, (initial, prereq, kind) in INITIAL.items():
        g = groups.get(name)
        if not g:
            continue
        if g.get("initial_status") != initial:
            problems.append(f"GROUP_INITIAL_STATUS_MISMATCH:{name}")
        if g.get("prerequisite") != prereq:
            problems.append(f"GROUP_PREREQUISITE_MISMATCH:{name}")
        if (g.get("evidence_kind") or None) != kind:
            problems.append(f"GROUP_EVIDENCE_KIND_MISMATCH:{name}")

    # --- promotion chain ------------------------------------------------
    by_group = {}
    for entry in promotions:
        by_group.setdefault(entry.get("group"), []).append(entry)
    for row in manifest:
        group = row.get("job_group")
        if row.get("status") != "READY":
            continue
        initial = INITIAL[group][0]
        if initial == "READY":
            continue
        entry = by_group.get(group)
        if not entry:
            problems.append(f"READY_WITHOUT_PROMOTION:{row.get('job_id')}")
            continue
        latest = entry[-1]
        if latest.get("expected_state") != "READY":
            problems.append(f"PROMOTION_STATE_NOT_READY:{group}")
        if latest.get("evidence_kind") != INITIAL[group][2]:
            problems.append(f"PROMOTION_WRONG_EVIDENCE_KIND:{group}")
        ev = ROOT / latest.get("evidence_path", "")
        if not ev.exists():
            problems.append(f"PROMOTION_EVIDENCE_MISSING:{group}")
            continue
        if sha(ev) != latest.get("evidence_sha256"):
            problems.append(f"PROMOTION_EVIDENCE_SHA_CHANGED:{group}")
            continue
        try:
            data = json.loads(ev.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            problems.append(f"PROMOTION_EVIDENCE_NOT_JSON:{group}")
            continue
        expected = EVIDENCE_CLASS.get(INITIAL[group][2], {})
        for key, value in expected.items():
            if data.get(key) != value:
                problems.append(f"PROMOTION_EVIDENCE_{key.upper()}_MISMATCH:{group}")
        if data.get("kind") == "smoke_qc":
            bound = next((r for r in manifest if r["job_id"] == data.get("job_id")), None)
            if bound is None:
                problems.append("PROMOTION_SMOKE_JOB_NOT_IN_MANIFEST")
            elif bound.get("input_sha256") != data.get("input_sha256"):
                problems.append("PROMOTION_SMOKE_INPUT_SHA_MISMATCH")
        if data.get("kind") == "cutoff_force_qc":
            try:
                import phase23_force_compare as fc
                if data.get("criteria_sha256") != fc.EXPECTED_CRITERIA_SHA:
                    problems.append("PROMOTION_CRITERIA_SHA_NOT_FROZEN")
                if data.get("candidate_cutoff_Ry") not in fc.ALLOWED_CANDIDATES:
                    problems.append("PROMOTION_CUTOFF_NOT_ALLOWED")
            except ImportError:  # pragma: no cover - verifier can run standalone
                warnings.append("FORCE_COMPARE_MODULE_NOT_IMPORTABLE")

    # --- exclusion registry ---------------------------------------------
    phase22 = ROOT / "00_项目管理/Phase22_HPC_submission_bundle/inputs"
    if phase22.exists():
        phase22_inputs = {p.name for p in phase22.rglob("*.inp")}
        listed = {r["file"] for r in excluded}
        for name in sorted(phase22_inputs - listed):
            problems.append(f"PHASE22_INPUT_NOT_DISPOSITIONED:{name}")
        if len([r for r in excluded if r["file"].startswith("c16_")]) != 13:
            problems.append("C16_DISPOSITION_COUNT_NOT_13")

    # --- scripts ---------------------------------------------------------
    submit = (bundle / "scripts/submit_phase23.py").read_text(encoding="utf-8")
    for token, label in (("--submit", "NOT_GATED"), ("csv", "NO_CSV_PARSER"),
                         ("READY", "NO_READY_FILTER"), ("glob", None)):
        if token == "glob":
            continue
        if token not in submit:
            problems.append(f"SUBMITTER_{label}")
    if re.search(r"inputs[/\\*]+.*\*\.inp", submit):
        problems.append("SUBMITTER_GLOBS_INPUTS")
    if "subprocess.run" not in submit:
        problems.append("SUBMITTER_DOES_NOT_CALL_SCHEDULER_AT_ALL")
    for token, label in (("dry-run", "NO_DRY_RUN"),
                         ("max_concurrent", "NO_CONCURRENCY_LIMIT"),
                         ("mem_request", "MEM_NOT_FROM_MANIFEST"),
                         ("max_walltime", "WALLTIME_NOT_FROM_MANIFEST"),
                         ("omp_threads", "THREADS_NOT_FROM_MANIFEST")):
        if token not in submit:
            problems.append(f"SUBMITTER_{label}")
    runner = (bundle / "scripts/run_phase23_one.sh").read_text(encoding="utf-8")
    for token, label in (("refusing to overwrite", "RUNNER_OVERWRITES"),
                         ("input SHA mismatch", "RUNNER_NO_SHA_CHECK"),
                         ("output_sha256", "RUNNER_NO_OUTPUT_SHA"),
                         ("RSS_UNAVAILABLE", "RUNNER_FAKES_RSS"),
                         ("wfn_sha256", "RUNNER_NO_WFN_SHA"),
                         ("restart_sha256", "RUNNER_NO_RESTART_SHA"),
                         ("scientific_state", "RUNNER_NO_SCIENTIFIC_STATE")):
        if token not in runner:
            problems.append(f"RUNNER_{label}")
    preflight = (bundle / "scripts/preflight_phase23.sh").read_text(encoding="utf-8")
    for token, label in (("preflight.json", "PREFLIGHT_NO_OUTPUT"),
                         ("binary_sha256", "PREFLIGHT_NO_BINARY_SHA"),
                         ("cp2kflags", "PREFLIGHT_NO_FLAGS"),
                         ("data_files", "PREFLIGHT_NO_DATA_FINGERPRINT"),
                         ("TARGET_BUILD_UNVERIFIED", "PREFLIGHT_NO_VERSION_FLAG")):
        if token not in preflight:
            problems.append(f"PREFLIGHT_{label}")

    # --- force input is a cutoff-only derivative -------------------------
    try:
        import phase23_force_compare as fc
        force_rows = [r for r in manifest if r["job_group"] == "force_convergence"]
        for row in force_rows:
            if int(row["cutoff_Ry"]) not in [int(c) for c in fc.ALLOWED_CANDIDATES]:
                problems.append(f"FORCE_CUTOFF_NOT_ALLOWED:{row['cutoff_Ry']}")
            try:
                a = fc.read_input(fc.REFERENCE_INP)
                b = fc.read_input(bundle / row["input"])
            except Exception as exc:  # noqa: BLE001
                problems.append(f"FORCE_INPUT_UNREADABLE:{exc}")
                continue
            geom_ok, detail = fc.geometry_check(a, b)
            if not geom_ok:
                problems.append(f"FORCE_GEOMETRY_NOT_250_RY:{detail}")
            method = fc.same_method_except_cutoff(a, b)
            if not method["same"]:
                problems.append(f"FORCE_METHOD_NOT_CUTOFF_ONLY:{method['parameter_differences']}")
            if b["cutoff_Ry"] != float(row["cutoff_Ry"]):
                problems.append("FORCE_MANIFEST_CUTOFF_DIFFERS_FROM_INPUT")
    except ImportError:  # pragma: no cover
        warnings.append("FORCE_COMPARE_MODULE_NOT_IMPORTABLE")

    return {"ok": not problems, "problems": problems, "warnings": warnings,
            "n_inputs": len(manifest), "n_files": len(static_files),
            "groups": {k: sum(1 for r in manifest if r["job_group"] == k) for k in INITIAL}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bundle", default=str(DEFAULT.relative_to(ROOT)))
    ap.add_argument("--json", default=None)
    args = ap.parse_args(argv)
    path = Path(args.bundle)
    result = verify(path if path.is_absolute() else ROOT / path)
    if args.json:
        dest = ROOT / args.json
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
