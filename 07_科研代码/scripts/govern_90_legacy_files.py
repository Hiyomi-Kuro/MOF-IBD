#!/usr/bin/env python3
"""Inventory and safely relocate the legacy 90_临时文件 tree.

The default behavior is read-only.  `inventory` hashes each regular file but
does not follow symlinks or Windows junctions.  `build-plan` expands reviewed
path rules into a per-file CSV.  `apply --apply` performs same-volume moves
only after checking the complete source set, hashes, and target collisions.
Every move is reversible through the JSONL ledger and `rollback --apply`.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import stat
import sys
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Iterable


ROOT = Path(__file__).resolve().parents[2]
ROOT_RESOLVED = ROOT.resolve()
LEGACY = ROOT / "90_临时文件"
INVENTORY_FIELDS = [
    "source_relpath", "size_bytes", "sha256", "modified_utc", "kind",
    "link_target", "timestamp_utc",
]
PLAN_FIELDS = [
    "source_relpath", "target_relpath", "size_bytes", "sha256_before",
    "sha256_after", "category", "scientific_role", "referenced_by",
    "reason", "risk", "action", "status", "link_target", "transaction_source",
    "transaction_target", "run_id", "timestamp_utc",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


@lru_cache(maxsize=None)
def resolved_path_is_in_project(value: str) -> bool:
    return Path(value).resolve(strict=False).is_relative_to(ROOT_RESOLVED)


def nearest_existing_path(candidate: Path) -> Path:
    probe = candidate
    while not os.path.lexists(probe) and probe != ROOT:
        probe = probe.parent
    return probe


def safe_project_path(value: str) -> Path:
    """Resolve a project-relative path and reject traversal/absolute paths."""
    normalized = value.replace("\\", "/")
    pure = PurePosixPath(normalized)
    windows = PureWindowsPath(normalized)
    if pure.is_absolute() or windows.drive or windows.is_absolute() or any(part in ("", ".", "..") for part in pure.parts):
        raise ValueError(f"unsafe project-relative path: {value!r}")
    candidate = ROOT.joinpath(*pure.parts)
    if not resolved_path_is_in_project(str(nearest_existing_path(candidate))):
        raise ValueError(f"path escapes project root: {value!r}")
    return candidate


def safe_project_link_path(value: str) -> Path:
    """Validate a path lexically without resolving its final reparse point."""
    normalized = value.replace("\\", "/")
    pure = PurePosixPath(normalized)
    windows = PureWindowsPath(normalized)
    if pure.is_absolute() or windows.drive or windows.is_absolute() or any(part in ("", ".", "..") for part in pure.parts):
        raise ValueError(f"unsafe project-relative path: {value!r}")
    candidate = ROOT.joinpath(*pure.parts)
    if not resolved_path_is_in_project(str(nearest_existing_path(candidate.parent))):
        raise ValueError(f"link parent escapes project root: {value!r}")
    return candidate


def is_reparse(st: os.stat_result) -> bool:
    attrs = getattr(st, "st_file_attributes", 0)
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return bool(attrs & reparse_flag)


def walk_tree(source_root: Path) -> tuple[list[dict[str, str]], list[str]]:
    if not source_root.is_dir():
        raise FileNotFoundError(source_root)
    rows: list[dict[str, str]] = []
    errors: list[str] = []
    now = utc_now()
    for current, dirs, files in os.walk(source_root, topdown=True, followlinks=False):
        current_path = Path(current)
        kept_dirs: list[str] = []
        for name in dirs:
            path = current_path / name
            try:
                info = path.lstat()
                if path.is_symlink() or is_reparse(info):
                    try:
                        target = os.readlink(path)
                    except OSError as exc:
                        target = f"<unreadable: {exc}>"
                    rows.append({
                        "source_relpath": rel(path), "size_bytes": "0", "sha256": "",
                        "modified_utc": datetime.fromtimestamp(info.st_mtime, timezone.utc).isoformat(),
                        "kind": "REPARSE_DIRECTORY", "link_target": target,
                        "timestamp_utc": now,
                    })
                else:
                    kept_dirs.append(name)
            except OSError as exc:
                errors.append(f"{rel(path)}: {type(exc).__name__}: {exc}")
        dirs[:] = kept_dirs
        for name in files:
            path = current_path / name
            try:
                info = path.lstat()
                if path.is_symlink() or is_reparse(info):
                    try:
                        target = os.readlink(path)
                    except OSError as exc:
                        target = f"<unreadable: {exc}>"
                    rows.append({
                        "source_relpath": rel(path), "size_bytes": str(info.st_size), "sha256": "",
                        "modified_utc": datetime.fromtimestamp(info.st_mtime, timezone.utc).isoformat(),
                        "kind": "REPARSE_FILE", "link_target": target,
                        "timestamp_utc": now,
                    })
                    continue
                if not stat.S_ISREG(info.st_mode):
                    rows.append({
                        "source_relpath": rel(path), "size_bytes": str(info.st_size), "sha256": "",
                        "modified_utc": datetime.fromtimestamp(info.st_mtime, timezone.utc).isoformat(),
                        "kind": "NON_REGULAR", "link_target": "",
                        "timestamp_utc": now,
                    })
                    continue
                rows.append({
                    "source_relpath": rel(path), "size_bytes": str(info.st_size),
                    "sha256": sha256(path),
                    "modified_utc": datetime.fromtimestamp(info.st_mtime, timezone.utc).isoformat(),
                    "kind": "FILE", "link_target": "", "timestamp_utc": now,
                })
            except (OSError, PermissionError) as exc:
                errors.append(f"{rel(path)}: {type(exc).__name__}: {exc}")
    rows.sort(key=lambda row: row["source_relpath"].casefold())
    return rows, errors


def write_csv(path: Path, fields: list[str], rows: Iterable[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_jsonl(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def inventory_command(args: argparse.Namespace) -> int:
    output = safe_project_path(args.out)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite inventory: {output}")
    source_root = safe_project_path(args.root) if args.root else LEGACY
    rows, errors = walk_tree(source_root)
    write_csv(output, INVENTORY_FIELDS, rows)
    regular = [row for row in rows if row["kind"] == "FILE"]
    print(json.dumps({
        "inventory": rel(output), "file_count": len(regular),
        "source_root": rel(source_root),
        "regular_bytes": sum(int(row["size_bytes"]) for row in regular),
        "reparse_or_other_count": len(rows) - len(regular),
        "walk_errors": errors,
    }, ensure_ascii=False, indent=2))
    return 2 if errors else 0


def build_plan_command(args: argparse.Namespace) -> int:
    inventory_path = safe_project_path(args.inventory)
    rules_path = safe_project_path(args.rules)
    output = safe_project_path(args.out)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite plan: {output}")
    rules = read_csv(rules_path)
    for rule in rules:
        rule["source_prefix"] = rule["source_prefix"].strip("/").replace("\\", "/")
        if rule["action"] not in {"MOVE", "MOVE_REPARSE", "RETAIN", "RETAIN_BLOCKED"}:
            raise ValueError(f"unsupported rule action: {rule['action']}")
    now = utc_now()
    run_id = args.run_id
    plan: list[dict[str, str]] = []
    for item in read_csv(inventory_path):
        source = item["source_relpath"]
        matches = [
            rule for rule in rules
            if source == rule["source_prefix"]
            or source.startswith(rule["source_prefix"] + "/")
        ]
        if matches:
            specificity = max(len(rule["source_prefix"]) for rule in matches)
            matches = [rule for rule in matches if len(rule["source_prefix"]) == specificity]
        if item["kind"] != "FILE":
            if (item["kind"] == "REPARSE_DIRECTORY" and len(matches) == 1
                    and matches[0]["action"] == "MOVE_REPARSE"):
                rule = matches[0]
                action, category, role = rule["action"], rule["category"], rule["scientific_role"]
                reference, reason, risk = rule["referenced_by"], rule["reason"], rule["risk"]
            else:
                rule = None
                action, category, role, reference, reason, risk = (
                    "RETAIN_BLOCKED", "F", "junction or non-regular filesystem entry",
                    "not-followed by inventory scanner", "Reparse point requires target and lifecycle review",
                    "high",
                )
        elif len(matches) > 1:
            raise ValueError(f"overlapping rules for {source}: {[r['source_prefix'] for r in matches]}")
        elif matches:
            rule = matches[0]
            action, category, role = rule["action"], rule["category"], rule["scientific_role"]
            reference, reason, risk = rule["referenced_by"], rule["reason"], rule["risk"]
        else:
            rule = None
            action, category, role, reference, reason, risk = (
                "RETAIN_BLOCKED", "F", "unclassified legacy object", "none confirmed",
                "No reviewed per-path rule; keep original path until evidence-based classification",
                "medium",
            )
        target = ""
        tx_source = ""
        tx_target = ""
        status = {"RETAIN": "RETAINED", "RETAIN_BLOCKED": "RETAINED_BLOCKED",
                  "MOVE_REPARSE": "PLANNED_REPARSE"}.get(action, "PLANNED")
        link_target = item["link_target"] if item["kind"] != "FILE" else ""
        if action == "MOVE" and rule:
            suffix = source[len(rule["source_prefix"]):].lstrip("/")
            target_prefix = rule["target_prefix"].strip("/").replace("\\", "/")
            target = "/".join(part for part in (target_prefix, suffix) if part)
            safe_project_path(target)
            if target.startswith("90_临时文件/"):
                raise ValueError(f"new target may not remain under 90_临时文件: {target}")
            tx_source = rule.get("transaction_source", "").strip("/")
            tx_target = rule.get("transaction_target", "").strip("/")
            if tx_source:
                safe_project_path(tx_source)
                safe_project_path(tx_target)
        if action == "MOVE_REPARSE" and rule:
            target = rule["target_prefix"].strip("/").replace("\\", "/")
            safe_project_path(target)
        plan.append({
            "source_relpath": source, "target_relpath": target,
            "size_bytes": item["size_bytes"], "sha256_before": item["sha256"],
            "sha256_after": "", "category": category, "scientific_role": role,
            "referenced_by": reference, "reason": reason, "risk": risk,
            "action": action, "status": status, "link_target": link_target,
            "transaction_source": tx_source,
            "transaction_target": tx_target, "run_id": run_id, "timestamp_utc": now,
        })
    # Reject destination collisions before any mutation.
    destinations: dict[str, str] = {}
    for row in plan:
        if row["action"] not in {"MOVE", "MOVE_REPARSE"}:
            continue
        key = row["target_relpath"].casefold()
        if key in destinations:
            raise ValueError(f"case-insensitive target collision: {destinations[key]} / {row['target_relpath']}")
        destinations[key] = row["source_relpath"]
        target_path = safe_project_path(row["target_relpath"])
        if target_path.exists():
            raise FileExistsError(f"target already exists: {row['target_relpath']}")
    write_csv(output, PLAN_FIELDS, plan)
    print(json.dumps({
        "plan": rel(output), "entries": len(plan),
        "planned_moves": sum(row["action"] in {"MOVE", "MOVE_REPARSE"} for row in plan),
        "retained_blocked": sum(row["action"] == "RETAIN_BLOCKED" for row in plan),
        "move_bytes": sum(int(row["size_bytes"] or 0) for row in plan if row["action"] == "MOVE"),
    }, ensure_ascii=False, indent=2))
    return 0


def current_inventory_for_transaction(source_root: Path) -> dict[str, tuple[int, str]]:
    result: dict[str, tuple[int, str]] = {}
    for current, dirs, files in os.walk(source_root, topdown=True, followlinks=False):
        base = Path(current)
        kept: list[str] = []
        for name in dirs:
            child = base / name
            info = child.lstat()
            if child.is_symlink() or is_reparse(info):
                raise RuntimeError(f"transaction contains reparse directory: {child}")
            kept.append(name)
        dirs[:] = kept
        for name in files:
            path = base / name
            info = path.lstat()
            if path.is_symlink() or is_reparse(info) or not stat.S_ISREG(info.st_mode):
                raise RuntimeError(f"transaction contains non-regular file: {path}")
            result[path.relative_to(source_root).as_posix()] = (info.st_size, sha256(path))
    return result


def transaction_groups(rows: list[dict[str, str]]) -> list[list[dict[str, str]]]:
    groups: dict[str, list[dict[str, str]]] = {}
    for index, row in enumerate(rows):
        if row["action"] != "MOVE" or row["status"] != "PLANNED":
            continue
        key = row["transaction_source"] or f"@file:{index}"
        groups.setdefault(key, []).append(row)
    return list(groups.values())


def expected_transaction_files(group: list[dict[str, str]]) -> dict[str, tuple[int, str]]:
    first = group[0]
    root = first["transaction_source"]
    return {
        row["source_relpath"][len(root):].lstrip("/"):
        (int(row["size_bytes"]), row["sha256_before"])
        for row in group
    }


def mark_group_moved(group: list[dict[str, str]], ledger_path: Path, event: str) -> None:
    for row in group:
        row["sha256_after"] = row["sha256_before"]
        row["status"] = "MOVED_SHA256_VERIFIED"
        row["timestamp_utc"] = utc_now()
        write_jsonl(ledger_path, {
            "event": event, "timestamp_utc": row["timestamp_utc"],
            "source": row["source_relpath"], "target": row["target_relpath"],
            "bytes": int(row["size_bytes"]), "sha256": row["sha256_after"],
            "category": row["category"], "run_id": row["run_id"],
        })


def recover_interrupted_moves(plan_path: Path, rows: list[dict[str, str]], ledger_path: Path) -> None:
    """Reconcile a rename completed just before an interrupted plan write."""
    changed = False
    for group in transaction_groups(rows):
        first = group[0]
        if first["transaction_source"]:
            source_root = safe_project_path(first["transaction_source"])
            target_root = safe_project_path(first["transaction_target"])
            source_exists, target_exists = source_root.exists(), target_root.exists()
            if source_exists and not target_exists:
                continue
            if source_exists or not target_exists:
                raise RuntimeError(f"cannot resume move with conflicting source/target state: {source_root} -> {target_root}")
            if current_inventory_for_transaction(target_root) != expected_transaction_files(group):
                raise RuntimeError(f"interrupted move destination does not match plan: {target_root}")
            mark_group_moved(group, ledger_path, "MOVE_RECOVERED_AFTER_INTERRUPTION")
            changed = True
        else:
            if len(group) != 1:
                raise ValueError("file transaction has multiple rows")
            row = group[0]
            source = safe_project_path(row["source_relpath"])
            target = safe_project_path(row["target_relpath"])
            source_exists, target_exists = source.exists(), target.exists()
            if source_exists and not target_exists:
                continue
            if source_exists or not target_exists:
                raise RuntimeError(f"cannot resume file move with conflicting source/target state: {source} -> {target}")
            if (not target.is_file() or target.is_symlink()
                    or target.stat().st_size != int(row["size_bytes"])
                    or sha256(target) != row["sha256_before"]):
                raise RuntimeError(f"interrupted move destination hash mismatch: {target}")
            mark_group_moved(group, ledger_path, "MOVE_RECOVERED_AFTER_INTERRUPTION")
            changed = True
    for row in rows:
        if row["action"] != "MOVE_REPARSE" or row["status"] != "PLANNED_REPARSE":
            continue
        source = safe_project_link_path(row["source_relpath"])
        target = safe_project_link_path(row["target_relpath"])
        source_exists, target_exists = os.path.lexists(source), os.path.lexists(target)
        if source_exists and not target_exists:
            continue
        if source_exists or not target_exists:
            raise RuntimeError(f"cannot resume junction move with conflicting source/target state: {source} -> {target}")
        if not is_reparse(target.lstat()) or os.readlink(target) != row["link_target"]:
            raise RuntimeError(f"interrupted junction destination mismatch: {target}")
        row["status"] = "MOVED_REPARSE_TARGET_VERIFIED"
        row["timestamp_utc"] = utc_now()
        write_jsonl(ledger_path, {
            "event": "JUNCTION_MOVE_RECOVERED_AFTER_INTERRUPTION",
            "timestamp_utc": row["timestamp_utc"], "source": row["source_relpath"],
            "target": row["target_relpath"], "link_target": row["link_target"],
            "run_id": row["run_id"],
        })
        changed = True
    if changed:
        write_csv(plan_path, PLAN_FIELDS, rows)


def apply_command(args: argparse.Namespace) -> int:
    if not args.apply:
        raise ValueError("apply requires explicit --apply; use dry-run first")
    plan_path = safe_project_path(args.plan)
    ledger_path = safe_project_path(args.ledger)
    rows = read_csv(plan_path)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    recover_interrupted_moves(plan_path, rows, ledger_path)
    transactions = transaction_groups(rows)
    reparse_moves = [r for r in rows if r["action"] == "MOVE_REPARSE" and r["status"] == "PLANNED_REPARSE"]
    # Preflight every transaction before beginning the first mutation.
    for group in transactions:
        first = group[0]
        if first["transaction_source"]:
            source_root = safe_project_path(first["transaction_source"])
            target_root = safe_project_path(first["transaction_target"])
            if any(r["transaction_source"] != first["transaction_source"] for r in group):
                raise ValueError("mixed transaction roots")
            expected = expected_transaction_files(group)
            if not source_root.is_dir() or target_root.exists():
                raise RuntimeError(f"source missing or target exists: {source_root} -> {target_root}")
            actual = current_inventory_for_transaction(source_root)
            if actual != expected:
                raise RuntimeError(f"source inventory/hash changed before move: {source_root}")
            if source_root.stat().st_dev != target_root.parent.stat().st_dev if target_root.parent.exists() else False:
                raise RuntimeError(f"cross-volume moves are not supported: {source_root} -> {target_root}")
        else:
            if len(group) != 1:
                raise ValueError("file transaction has multiple rows")
            row = first
            source = safe_project_path(row["source_relpath"])
            target = safe_project_path(row["target_relpath"])
            if not source.is_file() or source.is_symlink() or target.exists():
                raise RuntimeError(f"source missing/unsafe or target exists: {source} -> {target}")
            if source.stat().st_size != int(row["size_bytes"]) or sha256(source) != row["sha256_before"]:
                raise RuntimeError(f"source hash changed before move: {source}")
    for row in reparse_moves:
        source = safe_project_link_path(row["source_relpath"])
        target = safe_project_path(row["target_relpath"])
        if not is_reparse(source.lstat()) or os.readlink(source) != row["link_target"]:
            raise RuntimeError(f"junction target changed since inventory: {source}")
        if target.exists():
            raise FileExistsError(f"junction destination already exists: {target}")
    if not transactions and not reparse_moves:
        print("No planned moves.")
        return 0
    for group in transactions:
        first = group[0]
        transaction_source = first["transaction_source"]
        if transaction_source:
            source = safe_project_path(transaction_source)
            target = safe_project_path(first["transaction_target"])
        else:
            source = safe_project_path(first["source_relpath"])
            target = safe_project_path(first["target_relpath"])
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            raise FileExistsError(target)
        write_jsonl(ledger_path, {
            "event": "MOVE_START", "timestamp_utc": utc_now(),
            "source": rel(source), "target": rel(target),
            "file_count": len(group), "bytes": sum(int(r["size_bytes"]) for r in group),
        })
        try:
            os.rename(source, target)
            for row in group:
                actual_target = safe_project_path(row["target_relpath"])
                actual_hash = sha256(actual_target)
                if actual_hash != row["sha256_before"] or actual_target.stat().st_size != int(row["size_bytes"]):
                    raise RuntimeError(f"post-move SHA/size mismatch: {actual_target}")
            mark_group_moved(group, ledger_path, "FILE_MOVED_SHA256_VERIFIED")
            write_csv(plan_path, PLAN_FIELDS, rows)
        except Exception as exc:
            # Revert only if the destination is intact enough to restore and the
            # original path is still absent; otherwise stop for manual review.
            if target.exists() and not source.exists():
                os.rename(target, source)
                write_jsonl(ledger_path, {
                    "event": "AUTO_ROLLBACK_AFTER_FAILURE", "timestamp_utc": utc_now(),
                    "source": rel(source), "target": rel(target),
                    "reason": f"{type(exc).__name__}: {exc}", "status": "RESTORED_TO_SOURCE",
                })
            else:
                write_jsonl(ledger_path, {
                    "event": "FAILED_NEEDS_REVIEW", "timestamp_utc": utc_now(),
                    "source": rel(source), "target": rel(target),
                    "reason": f"{type(exc).__name__}: {exc}",
                })
            raise
    for row in reparse_moves:
        source = safe_project_link_path(row["source_relpath"])
        target = safe_project_path(row["target_relpath"])
        target.parent.mkdir(parents=True, exist_ok=True)
        write_jsonl(ledger_path, {
            "event": "JUNCTION_MOVE_START", "timestamp_utc": utc_now(),
            "source": rel(source), "target": rel(target),
            "link_target": row["link_target"], "run_id": row["run_id"],
        })
        os.rename(source, target)
        if not is_reparse(target.lstat()) or os.readlink(target) != row["link_target"]:
            if not source.exists():
                os.rename(target, source)
            raise RuntimeError(f"junction target changed during move: {target}")
        row["status"] = "MOVED_REPARSE_TARGET_VERIFIED"
        row["timestamp_utc"] = utc_now()
        write_jsonl(ledger_path, {
            "event": "JUNCTION_MOVED_TARGET_VERIFIED", "timestamp_utc": row["timestamp_utc"],
            "source": row["source_relpath"], "target": row["target_relpath"],
            "link_target": row["link_target"], "run_id": row["run_id"],
        })
        write_csv(plan_path, PLAN_FIELDS, rows)
    return verify_rows(rows, ledger_path)


def verify_rows(rows: list[dict[str, str]], ledger_path: Path | None = None) -> int:
    results: list[dict[str, str]] = []
    for row in rows:
        if row["status"] in {"MOVED_REPARSE_TARGET_VERIFIED", "ROLLED_BACK_REPARSE_TARGET_VERIFIED"}:
            moved = row["status"] == "MOVED_REPARSE_TARGET_VERIFIED"
            link_path = safe_project_link_path(row["target_relpath"] if moved else row["source_relpath"])
            other_path = safe_project_link_path(row["source_relpath"] if moved else row["target_relpath"])
            okay = (link_path.exists() and is_reparse(link_path.lstat())
                    and os.readlink(link_path) == row["link_target"] and not other_path.exists())
            if not okay:
                results.append({"source": row["source_relpath"], "status": "REPARSE_VERIFY_FAILED"})
            continue
        source = safe_project_path(row["source_relpath"])
        if row["status"] == "MOVED_SHA256_VERIFIED":
            target = safe_project_path(row["target_relpath"])
            okay = (not source.exists() and target.is_file()
                    and target.stat().st_size == int(row["size_bytes"])
                    and sha256(target) == row["sha256_before"])
            if not okay:
                results.append({"source": row["source_relpath"], "status": "VERIFY_FAILED"})
        elif row["status"] == "RETAINED_BLOCKED":
            # Reparse paths are intentionally left for manual inspection.
            if not source.exists():
                results.append({"source": row["source_relpath"], "status": "BLOCKED_SOURCE_MISSING"})
        elif row["status"] == "RETAINED":
            if not source.exists():
                results.append({"source": row["source_relpath"], "status": "RETAINED_SOURCE_MISSING"})
        elif row["status"] == "MOVED_REPARSE_TARGET_VERIFIED":
            target = safe_project_path(row["target_relpath"])
            okay = (not source.exists() and target.exists() and is_reparse(target.lstat())
                    and os.readlink(target) == row["link_target"])
            if not okay:
                results.append({"source": row["source_relpath"], "status": "REPARSE_VERIFY_FAILED"})
        elif row["status"] == "ROLLED_BACK_SHA256_VERIFIED":
            okay = source.is_file() and source.stat().st_size == int(row["size_bytes"]) and sha256(source) == row["sha256_before"]
            if not okay:
                results.append({"source": row["source_relpath"], "status": "ROLLBACK_VERIFY_FAILED"})
    summary = {
        "entries": len(rows),
        "moved_verified": sum(row["status"] in {"MOVED_SHA256_VERIFIED", "MOVED_REPARSE_TARGET_VERIFIED"} for row in rows),
        "retained_blocked": sum(row["status"] == "RETAINED_BLOCKED" for row in rows),
        "planned": sum(row["status"] == "PLANNED" for row in rows),
        "errors": results,
    }
    if ledger_path:
        write_jsonl(ledger_path, {"event": "VERIFY", "timestamp_utc": utc_now(), **summary})
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if results else 0


def dry_run_command(args: argparse.Namespace) -> int:
    rows = read_csv(safe_project_path(args.plan))
    collisions: list[str] = []
    for row in rows:
        if row["action"] in {"MOVE", "MOVE_REPARSE"} and row["status"] in {"PLANNED", "PLANNED_REPARSE"}:
            target = safe_project_path(row["target_relpath"])
            if target.exists():
                collisions.append(row["target_relpath"])
    print(json.dumps({
        "read_only": True, "entries": len(rows),
        "moves": sum(r["action"] in {"MOVE", "MOVE_REPARSE"} for r in rows),
        "blocked": sum(r["action"] == "RETAIN_BLOCKED" for r in rows),
        "retained": sum(r["action"] == "RETAIN" for r in rows),
        "move_bytes": sum(int(r["size_bytes"] or 0) for r in rows if r["action"] == "MOVE"),
        "existing_targets": collisions,
    }, ensure_ascii=False, indent=2))
    return 1 if collisions else 0


def verify_command(args: argparse.Namespace) -> int:
    rows = read_csv(safe_project_path(args.plan))
    ledger = safe_project_path(args.ledger) if args.ledger else None
    return verify_rows(rows, ledger)


def mark_group_rolled_back(group: list[dict[str, str]], ledger_path: Path, event: str) -> None:
    for row in group:
        row["status"] = "ROLLED_BACK_SHA256_VERIFIED"
        row["timestamp_utc"] = utc_now()
        write_jsonl(ledger_path, {
            "event": event, "timestamp_utc": row["timestamp_utc"],
            "source": row["target_relpath"], "restored_to": row["source_relpath"],
            "sha256": row["sha256_before"], "run_id": row["run_id"],
        })


def recover_interrupted_rollbacks(plan_path: Path, rows: list[dict[str, str]], ledger_path: Path) -> None:
    """Recognize a verified restore completed before its plan status was saved."""
    changed = False
    for row in rows:
        if row["status"] != "MOVED_REPARSE_TARGET_VERIFIED":
            continue
        moved = safe_project_link_path(row["target_relpath"])
        original = safe_project_link_path(row["source_relpath"])
        moved_exists, original_exists = os.path.lexists(moved), os.path.lexists(original)
        if moved_exists and not original_exists:
            continue
        if moved_exists or not original_exists or not is_reparse(original.lstat()) or os.readlink(original) != row["link_target"]:
            raise RuntimeError(f"cannot resume junction rollback: {moved} -> {original}")
        row["status"] = "ROLLED_BACK_REPARSE_TARGET_VERIFIED"
        row["timestamp_utc"] = utc_now()
        write_jsonl(ledger_path, {
            "event": "JUNCTION_ROLLBACK_RECOVERED_AFTER_INTERRUPTION",
            "timestamp_utc": row["timestamp_utc"], "source": row["target_relpath"],
            "restored_to": row["source_relpath"], "link_target": row["link_target"],
            "run_id": row["run_id"],
        })
        changed = True

    groups: dict[str, list[dict[str, str]]] = {}
    for index, row in enumerate(rows):
        if row["status"] == "MOVED_SHA256_VERIFIED":
            groups.setdefault(row["transaction_target"] or f"@file:{index}", []).append(row)
    for group in groups.values():
        first = group[0]
        if first["transaction_target"]:
            moved_root = safe_project_path(first["transaction_target"])
            original_root = safe_project_path(first["transaction_source"])
            moved_exists, original_exists = moved_root.exists(), original_root.exists()
            if moved_exists and not original_exists:
                continue
            if moved_exists or not original_exists:
                raise RuntimeError(f"cannot resume directory rollback: {moved_root} -> {original_root}")
            if current_inventory_for_transaction(original_root) != expected_transaction_files(group):
                raise RuntimeError(f"restored directory does not match plan: {original_root}")
        else:
            row = first
            moved = safe_project_path(row["target_relpath"])
            original = safe_project_path(row["source_relpath"])
            moved_exists, original_exists = moved.exists(), original.exists()
            if moved_exists and not original_exists:
                continue
            if moved_exists or not original_exists or not original.is_file() or original.is_symlink():
                raise RuntimeError(f"cannot resume file rollback: {moved} -> {original}")
            if original.stat().st_size != int(row["size_bytes"]) or sha256(original) != row["sha256_before"]:
                raise RuntimeError(f"restored file does not match plan: {original}")
        mark_group_rolled_back(group, ledger_path, "ROLLBACK_RECOVERED_AFTER_INTERRUPTION")
        changed = True
    if changed:
        write_csv(plan_path, PLAN_FIELDS, rows)


def rollback_command(args: argparse.Namespace) -> int:
    if not args.apply:
        raise ValueError("rollback requires explicit --apply; use dry-run first")
    plan_path = safe_project_path(args.plan)
    ledger_path = safe_project_path(args.ledger)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    rows = read_csv(plan_path)
    recover_interrupted_rollbacks(plan_path, rows, ledger_path)

    # Preflight every pending rollback before restoring the first object.
    reparses = [r for r in rows if r["status"] == "MOVED_REPARSE_TARGET_VERIFIED"]
    groups: dict[str, list[dict[str, str]]] = {}
    for index, row in enumerate(rows):
        if row["status"] == "MOVED_SHA256_VERIFIED":
            groups.setdefault(row["transaction_target"] or f"@file:{index}", []).append(row)
    for row in reparses:
        moved = safe_project_link_path(row["target_relpath"])
        original = safe_project_link_path(row["source_relpath"])
        if (os.path.lexists(original) or not os.path.lexists(moved)
                or not is_reparse(moved.lstat()) or os.readlink(moved) != row["link_target"]):
            raise RuntimeError(f"junction rollback conflict or target mismatch: {moved} -> {original}")
    for group in groups.values():
        first = group[0]
        if first["transaction_target"]:
            moved_root = safe_project_path(first["transaction_target"])
            original_root = safe_project_path(first["transaction_source"])
            if original_root.exists() or not moved_root.is_dir():
                raise RuntimeError(f"rollback conflict or missing directory: {moved_root} -> {original_root}")
            if current_inventory_for_transaction(moved_root) != expected_transaction_files(group):
                raise RuntimeError(f"archive inventory/hash mismatch; refusing rollback: {moved_root}")
        else:
            row = first
            moved = safe_project_path(row["target_relpath"])
            original = safe_project_path(row["source_relpath"])
            if original.exists() or not moved.is_file() or moved.is_symlink():
                raise RuntimeError(f"rollback conflict or missing file: {moved} -> {original}")
            if moved.stat().st_size != int(row["size_bytes"]) or sha256(moved) != row["sha256_before"]:
                raise RuntimeError(f"archive hash mismatch; refusing rollback: {moved}")

    for row in reparses:
        moved = safe_project_link_path(row["target_relpath"])
        original = safe_project_link_path(row["source_relpath"])
        original.parent.mkdir(parents=True, exist_ok=True)
        os.rename(moved, original)
        row["status"] = "ROLLED_BACK_REPARSE_TARGET_VERIFIED"
        row["timestamp_utc"] = utc_now()
        write_jsonl(ledger_path, {
            "event": "JUNCTION_ROLLBACK_TARGET_VERIFIED", "timestamp_utc": row["timestamp_utc"],
            "source": row["target_relpath"], "restored_to": row["source_relpath"],
            "link_target": row["link_target"], "run_id": row["run_id"],
        })
        write_csv(plan_path, PLAN_FIELDS, rows)
    for group in groups.values():
        first = group[0]
        if first["transaction_target"]:
            moved_root = safe_project_path(first["transaction_target"])
            original_root = safe_project_path(first["transaction_source"])
            original_root.parent.mkdir(parents=True, exist_ok=True)
            os.rename(moved_root, original_root)
            for row in group:
                original = safe_project_path(row["source_relpath"])
                if original.stat().st_size != int(row["size_bytes"]) or sha256(original) != row["sha256_before"]:
                    raise RuntimeError(f"restored source hash mismatch: {original}")
        else:
            row = first
            moved = safe_project_path(row["target_relpath"])
            original = safe_project_path(row["source_relpath"])
            original.parent.mkdir(parents=True, exist_ok=True)
            os.rename(moved, original)
            if original.stat().st_size != int(row["size_bytes"]) or sha256(original) != row["sha256_before"]:
                raise RuntimeError(f"restored source hash mismatch: {original}")
        mark_group_rolled_back(group, ledger_path, "ROLLBACK_SHA256_VERIFIED")
        write_csv(plan_path, PLAN_FIELDS, rows)
    return verify_rows(rows, ledger_path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    inventory = subparsers.add_parser("inventory")
    inventory.add_argument("--out", required=True)
    inventory.add_argument("--root", help="project-relative directory to inventory; defaults to 90_临时文件")
    inventory.set_defaults(func=inventory_command)
    build_plan = subparsers.add_parser("build-plan")
    build_plan.add_argument("--inventory", required=True)
    build_plan.add_argument("--rules", required=True)
    build_plan.add_argument("--out", required=True)
    build_plan.add_argument("--run-id", required=True)
    build_plan.set_defaults(func=build_plan_command)
    dry = subparsers.add_parser("dry-run")
    dry.add_argument("--plan", required=True)
    dry.set_defaults(func=dry_run_command)
    apply = subparsers.add_parser("apply")
    apply.add_argument("--plan", required=True)
    apply.add_argument("--ledger", required=True)
    apply.add_argument("--apply", action="store_true")
    apply.set_defaults(func=apply_command)
    verify = subparsers.add_parser("verify")
    verify.add_argument("--plan", required=True)
    verify.add_argument("--ledger")
    verify.set_defaults(func=verify_command)
    rollback = subparsers.add_parser("rollback")
    rollback.add_argument("--plan", required=True)
    rollback.add_argument("--ledger", required=True)
    rollback.add_argument("--apply", action="store_true")
    rollback.set_defaults(func=rollback_command)
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
