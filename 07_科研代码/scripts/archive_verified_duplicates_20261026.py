#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MOF_IBD conservative duplicate archiver. Default: READ-ONLY dry run.
Explicit --apply moves only SHA-verified redundant copies to the user's .tmp.
No files are deleted irreversibly; live Python source references veto archival.
"""
from __future__ import annotations
import argparse
import csv
import datetime as dt
import hashlib
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
TMP = ROOT / ".tmp" / "待清理归档_2026-10-26"
LOG = ROOT / "00_项目管理" / "归档重复文件_操作账本_2026-10-26.csv"
CANDIDATES = (
    (
        "08_实验研究设计/UPA三材料最小判别实验包.md",
        "08_实验研究设计/最小可判别UPA载药小试执行包.md",
        "6b3079984a9525949bf5161a405c1fd9c23457eea8ab12b2b0e61af7b8a84e65",
    ),
    (
        "04_MOF_MCOF/孔道分析/第五阶段UPA可达性分析.md",
        "05_载药计算/第五阶段UPA可达性分析.md",
        "1de4dca941fbbd24afff283d4b1e96a2d9dc85bd76bc04ea3636f6c184de805c",
    ),
    (
        "03_UPA分子研究/高级构象分析/UPA_4_microstates_conformer_results.csv",
        "03_UPA分子研究/高级构象分析/UPA_3_modeled_protomers_conformer_results.csv",
        "f432f80e8b99109682f3c3e8b308e2a0b71c686f00fdc481ba9d8e01e76e05e7",
    ),
    (
        "03_UPA分子研究/高级构象分析/UPA_4_microstates_low_energy_MMFF94s.sdf",
        "03_UPA分子研究/高级构象分析/UPA_3_modeled_protomers_low_energy_MMFF94s.sdf",
        "875653de774dd4197a71ce0bec7a83b3daade53775285814ead097b60637eb6d",
    ),
)
CODE_DIRS = ("07_科研代码/src", "07_科研代码/scripts",
             "07_科研代码/tests", "07_科研代码/configs")
CODE_EXTS = {".py", ".js", ".mjs", ".ts", ".json", ".toml", ".yaml", ".yml", ".sh", ".ps1"}
LOG_FIELDS = ("timestamp_utc", "source", "retained_copy", "destination", "sha256",
              "bytes", "status", "note")

def digest(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def safe_relative(text: str) -> Path:
    p = Path(text.replace("/", os.sep))
    if p.is_absolute() or ".." in p.parts or "." in p.parts:
        raise ValueError("unsafe path: " + text)
    return p

def active_code_references(name: str) -> list[str]:
    hits = []
    for sub in CODE_DIRS:
        directory = ROOT / safe_relative(sub)
        if not directory.exists():
            continue
        for p in directory.rglob("*"):
            if not p.is_file() or p.is_symlink() or p.suffix.lower() not in CODE_EXTS:
                continue
            if p.stat().st_size > 1_000_000 or p.name == Path(__file__).name:
                continue
            try:
                if name in p.read_text(encoding="utf-8-sig"):
                    hits.append(str(p.relative_to(ROOT)))
            except (OSError, UnicodeError):
                continue
    return hits

def record(source: str, kept: str, dest: Path, sha: str, size: int,
           status: str, note: str) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8-sig", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=LOG_FIELDS)
        if out.tell() == 0:
            writer.writeheader()
        writer.writerow({
            "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": source, "retained_copy": kept,
            "destination": str(dest.relative_to(ROOT)).replace(os.sep, "/"),
            "sha256": sha, "bytes": size, "status": status, "note": note})
        out.flush()
        os.fsync(out.fileno())

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true",
                        help="explicitly archive safe verified duplicate files")
    opts = parser.parse_args()
    print("MODE:", "APPLY (real move)" if opts.apply else "DRY RUN (no writes)")
    print("ROOT:", ROOT)
    planned, skipped, moved = 0, 0, 0
    for rel, keep_rel, expected in CANDIDATES:
        source = ROOT / safe_relative(rel)
        keep = ROOT / safe_relative(keep_rel)
        dest = TMP / safe_relative(rel)
        why = None
        if source.is_symlink() or keep.is_symlink() or dest.is_symlink():
            why = "symlinks are not eligible"
        elif not source.is_file():
            if dest.is_file() and digest(dest) == expected and keep.is_file() and digest(keep) == expected:
                print("ALREADY ARCHIVED:", rel)
                continue
            why = "source missing"
        elif not keep.is_file():
            why = "retained original missing"
        elif digest(source) != expected or digest(keep) != expected:
            why = "SHA-256 mismatch (source or retained copy)"
        elif dest.exists():
            why = "destination already exists; refusing overwrite"
        else:
            refs = active_code_references(source.name)
            if refs:
                why = "current code references obsolete filename: " + "; ".join(refs[:8])
        if why:
            print("SKIP:", rel, "=>", why)
            skipped += 1
            continue
        size = source.stat().st_size
        print("ELIGIBLE:", rel, "=>", str(dest.relative_to(ROOT)))
        planned += 1
        if not opts.apply:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        # Same project filesystem expected. Fail closed if the destination
        # already exists or any hash changed since eligibility screening.
        if dest.exists() or digest(source) != expected or digest(keep) != expected:
            print("SKIP AFTER RECHECK:", rel)
            skipped += 1
            continue
        # Copy+verify before original removal, to avoid data loss.
        try:
            with source.open("rb") as inp, dest.open("xb") as out:
                shutil.copyfileobj(inp, out, 1024 * 1024)
                out.flush()
                os.fsync(out.fileno())
            if digest(dest) != expected or digest(source) != expected:
                raise RuntimeError("post-copy SHA mismatch")
            record(rel, keep_rel, dest, expected, size, "PREPARED", "copy verified")
            source.unlink()  # only SHA verified redundant source, retained copy stays
            record(rel, keep_rel, dest, expected, size, "ARCHIVED", "source removed after verified archive copy")
            moved += 1
        except Exception as exc:
            print("ERROR:", rel, type(exc).__name__, str(exc))
            # Never delete the archived copy on partial failure.
            if dest.is_file() and digest(dest) == expected:
                print("RECOVERY: verified archive retained:", dest)
            skipped += 1
    print(f"SUMMARY: eligible={planned}, archived={moved}, skipped={skipped}")
    print("Historical SHA lists and scientific source files were not modified.")
    return 0 if skipped == 0 else 2

if __name__ == "__main__":
    sys.exit(main())
