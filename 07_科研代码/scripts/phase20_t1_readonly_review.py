#!/usr/bin/env python
"""Phase 20 P6: read-only re-check of the T1 structural-chemistry packet.

It does not create a new review form, does not approve anything, and refuses to
invent a reviewer.  It records:

* whether every decision is still ``PENDING``;
* whether reviewer / date / signature are still empty;
* how many complex/host/guest QM outputs exist (must be 0);
* the SHA-256 of the review form and of the geometry audit it refers to.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKET = ROOT / "04_MOF_MCOF" / "Phase19_T1结构化学审核资料包"
FORM = PACKET / "T1_review_form_phase19.csv"
AUDIT = PACKET / "T1_geometry_audit_phase19.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(argv=None) -> int:
    with FORM.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    decisions = {r["decision"] for r in rows}
    blank = all(r["reviewer"] == "" and r["date"] == "" and r["signature"] == ""
                for r in rows)

    fragments = sorted((ROOT / "04_MOF_MCOF").rglob("fragments/*/*.inp"))
    executed = [str(p.relative_to(ROOT)).replace("\\", "/")
                for p in fragments if p.with_suffix(".out").exists()]
    interaction_reports = [
        str(p.relative_to(ROOT)).replace("\\", "/")
        for p in (ROOT / "05_载药计算").rglob("*")
        if p.is_file() and ("Phase19" in p.name or "Phase20" in p.name)]

    rec = {
        "phase": 20,
        "review": "READ_ONLY_RECHECK",
        "form": {
            "path": str(FORM.relative_to(ROOT)).replace("\\", "/"),
            "sha256": sha(FORM),
            "n_items": len(rows),
            "decisions": sorted(decisions),
            "reviewer_date_signature_all_blank": blank,
        },
        "geometry_audit": {
            "path": str(AUDIT.relative_to(ROOT)).replace("\\", "/"),
            "exists": AUDIT.exists(),
            "sha256": sha(AUDIT) if AUDIT.exists() else None,
        },
        "fragment_inputs": len(fragments),
        "fragment_outputs": executed,
        "interaction_reports": interaction_reports,
        "status": ("STRUCTURE_CHEMISTRY_REVIEW_PENDING" if decisions == {"PENDING"}
                   else "DECISION_PRESENT_REQUIRES_HUMAN_CONFIRMATION"),
        "gate_A": "BLOCKED" if decisions == {"PENDING"} else "REVIEW_RECORDED",
        "gate_F": "BLOCKED" if not executed else "UNEXPECTED_FRAGMENT_RUN",
        "signed_off_by_phase20": False,
    }
    if decisions != {"PENDING"} or not blank:
        rec["warning"] = ("the form changed since Phase 19; a human decision is present "
                          "and must be verified by the named reviewer")

    dest = ROOT / "04_MOF_MCOF" / "Phase20_T1审核复核_只读.json"
    dest.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(rec, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
