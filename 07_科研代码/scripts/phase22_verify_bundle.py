#!/usr/bin/env python
"""Independent consistency verifier for the Phase 22 HPC bundle.

It is intentionally separate from the builder so a builder bug cannot certify
itself.  The checks are the ten Phase 22 rules:

1. ``job_manifest.csv`` is the only registry of inputs;
2. ``SHA256SUMS.csv`` matches every static file and the manifest;
3. no orphan ``.inp`` exists;
4. every manifest input exists and is a real file;
5. every ``job_id`` and input path/SHA is unique;
6. excluded inputs (FIRE/FIRE2, 13 fused scans, production) are absent;
7. invalid/excluded inputs never carry ``READY``;
8. a non-READY group cannot be READY without a promotion log entry;
9. the submit scripts default to dry-run and never glob ``.inp``;
10. groups/status vocabulary is consistent.

Runtime artifacts produced on the cluster (outputs, resource files, logs,
``preflight.json``, the promotion log) are ignored by the "no extra file"
check; the static bundle is what SHA256SUMS certifies.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / "00_项目管理/Phase22_HPC_submission_bundle"

VALID_STATUS = {"READY", "WAIT_FORCE_QC", "WAIT_SCREEN", "WAIT_GEOMETRY",
                "WAIT_METHOD_VALIDATION", "HELD", "NOT_RUN"}
RUNTIME_SUFFIXES = (".out", ".exit_code", ".resources", ".jobmeta.json",
                    ".time", ".log", ".wfn", ".restart", "-pos-1.xyz")
RUNTIME_NAMES = {"preflight.json", "promotion_log.jsonl"}
EXCLUDED_NAMES = {"upa_fire.inp", "upa_fire2.inp",
                  "upa_bfgs_tr010_production.inp"}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def is_runtime(path: Path) -> bool:
    name = path.name
    return name in RUNTIME_NAMES or any(name.endswith(s) for s in RUNTIME_SUFFIXES)


def verify(bundle: Path = DEFAULT) -> dict:
    problems, warnings = [], []
    bundle = Path(bundle)

    def need(rel):
        p = bundle / rel
        if not p.exists():
            problems.append(f"MISSING:{rel}")
        return p

    manifest_path = need("job_manifest.csv")
    sums_path = need("SHA256SUMS.csv")
    groups_path = need("groups.csv")
    excluded_path = need("excluded_registry.csv")
    if problems:
        return {"ok": False, "problems": problems, "warnings": warnings,
                "n_inputs": 0, "n_files": 0}

    with manifest_path.open(encoding="utf-8-sig", newline="") as fh:
        manifest = list(csv.DictReader(fh))
    with groups_path.open(encoding="utf-8-sig", newline="") as fh:
        groups = {r["job_group"]: r for r in csv.DictReader(fh)}
    with sums_path.open(encoding="utf-8-sig", newline="") as fh:
        sums = {r["relative_path"]: r for r in csv.DictReader(fh)}
    with excluded_path.open(encoding="utf-8-sig", newline="") as fh:
        excluded = list(csv.DictReader(fh))
    promotions = []
    if (bundle / "promotion_log.jsonl").exists():
        promotions = [json.loads(line) for line in
                      (bundle / "promotion_log.jsonl").read_text(encoding="utf-8").splitlines()
                      if line.strip()]

    # --- manifest uniqueness and existence ------------------------------
    ids, inputs, shas = set(), set(), set()
    for row in manifest:
        jid = row.get("job_id", "")
        rel = row.get("input", "")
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
            problems.append(f"DUPLICATE_INPUT_SHA:{row.get('input_sha256')}")
        shas.add(row.get("input_sha256"))
        if row.get("job_group") not in groups:
            problems.append(f"UNKNOWN_GROUP:{jid}:{row.get('job_group')}")
        if row.get("status") not in VALID_STATUS:
            problems.append(f"INVALID_STATUS:{jid}:{row.get('status')}")
        if Path(rel).name in EXCLUDED_NAMES:
            problems.append(f"EXCLUDED_INPUT_IN_MANIFEST:{jid}:{Path(rel).name}")
        if not rel.endswith(".inp"):
            problems.append(f"INPUT_NOT_INP:{jid}:{rel}")
        p = bundle / rel
        if not p.exists():
            problems.append(f"MANIFEST_INPUT_MISSING:{rel}")
            continue
        actual = sha(p)
        if actual != row.get("input_sha256"):
            problems.append(f"INPUT_SHA_MISMATCH:{rel}")
        if row.get("source_sha256") and row.get("source_sha256") != actual:
            problems.append(f"SOURCE_SHA_MISMATCH:{rel}")
        if rel not in sums:
            problems.append(f"INPUT_NOT_IN_SHA256SUMS:{rel}")
        elif sums[rel]["sha256"] != actual:
            problems.append(f"SHA256SUMS_INPUT_MISMATCH:{rel}")

    # --- no orphan inputs ------------------------------------------------
    on_disk = {p.relative_to(bundle).as_posix()
               for p in (bundle / "inputs").rglob("*.inp")} if (bundle / "inputs").exists() else set()
    for rel in sorted(on_disk - inputs):
        problems.append(f"ORPHAN_INPUT:{rel}")
    for rel in sorted(inputs - on_disk):
        problems.append(f"MANIFEST_ENTRY_WITHOUT_FILE:{rel}")

    # --- SHA256SUMS is complete for static files -------------------------
    static_files = {p.relative_to(bundle).as_posix() for p in bundle.rglob("*")
                    if p.is_file() and p.name != "SHA256SUMS.csv" and not is_runtime(p)}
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

    # --- exclusion registry ---------------------------------------------
    by_file = {r["file"]: r for r in excluded}
    for name in ("upa_fire.inp", "upa_fire2.inp"):
        if name in by_file:
            if by_file[name]["disposition"] != "EXCLUDED_INPUT_ERROR":
                problems.append(f"FIRE_NOT_EXCLUDED:{name}")
        else:
            problems.append(f"FIRE_NOT_AUDITED:{name}")
    fused = [r for r in excluded if r["file"].startswith("fused_")]
    if len(fused) != 13:
        problems.append(f"FUSED_SCAN_COUNT:{len(fused)}")
    for r in fused:
        if r["disposition"] != "INVALID_GEOMETRY_PENDING_REBUILD":
            problems.append(f"FUSED_SCAN_NOT_INVALID:{r['file']}")
    if by_file.get("upa_bfgs_tr010_production.inp", {}).get("disposition") != "HELD_UNTIL_SCREEN":
        problems.append("PRODUCTION_NOT_HELD")
    for row in manifest:
        if "production" in row.get("job_id", "").lower():
            problems.append(f"PRODUCTION_IN_MANIFEST:{row['job_id']}")

    # --- READY gating ----------------------------------------------------
    promoted_groups = {p["group"] for p in promotions}
    for row in manifest:
        if row.get("status") != "READY":
            continue
        group = groups.get(row.get("job_group"), {})
        if group.get("initial_status") != "READY" and row["job_group"] not in promoted_groups:
            problems.append(f"READY_WITHOUT_PROMOTION:{row['job_id']}")

    # --- scripts ---------------------------------------------------------
    for name in ("run_phase22_one.sh", "submit_phase22_slurm.sh",
                 "submit_phase22_pbs.sh", "preflight_phase22.sh", "setup_env.sh"):
        p = bundle / "scripts" / name
        if not p.exists():
            problems.append(f"MISSING_SCRIPT:{name}")
    for name in ("submit_phase22_slurm.sh", "submit_phase22_pbs.sh"):
        p = bundle / "scripts" / name
        if p.exists():
            text = p.read_text(encoding="utf-8", errors="replace")
            if "--submit" not in text:
                problems.append(f"SCRIPT_NOT_GATED:{name}")
            if "inputs/*/*.inp" in text or "inputs/**/*.inp" in text:
                problems.append(f"SCRIPT_GLOBS_INPUTS:{name}")
            if "READY" not in text:
                problems.append(f"SCRIPT_DOES_NOT_FILTER_READY:{name}")

    return {"ok": not problems, "problems": problems, "warnings": warnings,
            "n_inputs": len(manifest), "n_files": len(static_files),
            "groups": {k: sum(1 for r in manifest if r["job_group"] == k) for k in groups}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bundle", default=str(DEFAULT.relative_to(ROOT)))
    ap.add_argument("--json", default=None)
    args = ap.parse_args(argv)
    result = verify(Path(args.bundle) if Path(args.bundle).is_absolute() else ROOT / args.bundle)
    if args.json:
        dest = ROOT / args.json
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
