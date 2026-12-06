"""Recheck the preserved V7 SHA-256 manifest after documented V8 edits."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path


EXPECTED_V8_CHANGES = {
    "07_科研代码/scripts/import_user_structures.py",
    "07_科研代码/scripts/ingest_experiment_bundle.py",
    "07_科研代码/scripts/reexport_validated_workbooks.py",
    "07_科研代码/src/mof_ibd/experiment_bundle.py",
    "07_科研代码/src/mof_ibd/quality_balance.py",
    "07_科研代码/src/mof_ibd/structure_import.py",
    "07_科研代码/tests/test_v7_intake.py",
    "07_科研代码/tests/test_workbook_reexport.py",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit(project_root: Path, manifest: Path) -> dict[str, object]:
    rows: list[dict[str, object]] = []
    with manifest.open(encoding="utf-8-sig", newline="") as handle:
        for entry in csv.DictReader(handle):
            relative = entry["path"].replace("/", "\\")
            path = project_root / Path(relative)
            exists = path.is_file()
            actual = sha256_file(path) if exists else None
            recorded = entry["sha256"].strip()
            rows.append(
                {
                    "scope": entry["scope"],
                    "path": entry["path"],
                    "manifest_verification": entry["verification"],
                    "exists": exists,
                    "recorded_v7_sha256": recorded,
                    "current_sha256": actual,
                    "matches_v7_manifest": bool(exists and actual == recorded),
                }
            )

    categories = Counter(str(row["manifest_verification"]) for row in rows)
    missing = [row for row in rows if not row["exists"]]
    changed = [row for row in rows if row["exists"] and not row["matches_v7_manifest"]]
    changed_paths = {str(row["path"]) for row in changed}
    unexpected = sorted(changed_paths - EXPECTED_V8_CHANGES)
    expected_not_observed = sorted(EXPECTED_V8_CHANGES - changed_paths)
    status = (
        "PASS_EXPECTED_V8_DELTA"
        if not missing and not unexpected and not expected_not_observed
        else "FAIL_UNEXPECTED_V7_DELTA"
    )
    summary = {
        "status": status,
        "manifest": str(manifest),
        "row_count": len(rows),
        "recorded_v7_categories": dict(categories),
        "missing_current_paths": len(missing),
        "unchanged_current_hashes": len(rows) - len(missing) - len(changed),
        "changed_vs_v7_count": len(changed),
        "expected_v8_changed_paths": sorted(EXPECTED_V8_CHANGES),
        "unexpected_changes": unexpected,
        "expected_changes_not_observed": expected_not_observed,
    }
    return {"summary": summary, "changed_entries": changed, "missing_entries": missing}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("99_执行报告/V7_成果与复现文件SHA256_2026-10-23.csv"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("07_科研代码/logs/V8_v7_manifest_audit.json"),
    )
    args = parser.parse_args()
    project_root = args.project_root.resolve()
    manifest = args.manifest if args.manifest.is_absolute() else project_root / args.manifest
    output = args.output if args.output.is_absolute() else project_root / args.output
    result = audit(project_root, manifest)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    return 0 if result["summary"]["status"] == "PASS_EXPECTED_V8_DELTA" else 1


if __name__ == "__main__":
    raise SystemExit(main())
