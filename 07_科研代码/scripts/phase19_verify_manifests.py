#!/usr/bin/env python
"""Read-only SHA-256 verifier for the project's phase manifests.

Why: ``phase15_*``/``phase16_*``/``phase17_*_build_sha_manifest.py`` have no
``--verify`` mode - passing ``--verify`` to them *rewrites* the manifest, which
would silently replace a frozen historical snapshot.  This helper only reads.

Usage:
    python phase19_verify_manifests.py \
        --manifest 00_项目管理/Phase15_输入与输出SHA256.csv \
        --manifest 00_项目管理/Phase16_新增文件SHA256.csv ...

The ``relative_path`` column may be called ``relative_path`` or ``相对路径``.
Documents listed as historical snapshots (README/AGENTS/navigation) are reported
separately so a legitimate later edit is not mistaken for data loss.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOC_SNAPSHOT = ("README.md", "AGENTS.md", "研究资料导航_2026-10-27.md")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(manifest: Path) -> dict:
    with manifest.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    key = "relative_path" if rows and "relative_path" in rows[0] else "相对路径"
    out = {"manifest": str(manifest.relative_to(ROOT)).replace("\\", "/"),
           "rows": len(rows), "missing": [], "changed": [], "changed_doc_snapshot": []}
    for r in rows:
        rel = (r.get(key) or "").strip()
        if not rel:
            continue
        path = ROOT / rel
        if not path.exists():
            out["missing"].append(rel)
            continue
        if sha(path) != (r.get("sha256") or r.get("SHA256") or "").strip().lower():
            if any(rel.endswith(d) for d in DOC_SNAPSHOT):
                out["changed_doc_snapshot"].append(rel)
            else:
                out["changed"].append(rel)
    out["ok"] = not out["missing"] and not out["changed"]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", action="append", required=True)
    ap.add_argument("--json", default=None)
    args = ap.parse_args(argv)
    results = [verify(Path(m) if Path(m).is_absolute() else ROOT / m)
               for m in args.manifest]
    for r in results:
        print(f"{r['manifest']}: rows={r['rows']} missing={len(r['missing'])} "
              f"changed={len(r['changed'])} changed_doc_snapshot={len(r['changed_doc_snapshot'])}"
              f" -> {'OK' if r['ok'] else 'FAIL'}")
        for m in r["missing"][:10]:
            print(f"   MISSING {m}")
        for m in r["changed"][:10]:
            print(f"   CHANGED {m}")
        for m in r["changed_doc_snapshot"][:10]:
            print(f"   CHANGED(doc snapshot, expected) {m}")
    if args.json:
        dest = ROOT / args.json
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps({"manifests": results}, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
