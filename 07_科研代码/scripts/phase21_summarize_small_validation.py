#!/usr/bin/env python
"""Summarize the Phase 21 9-atom optimizer validation runs."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import phase21_collect_cp2k as collector
import phase21_optimizer_diagnose as diag

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DIR = ROOT / "03_UPA分子研究/Phase21_UPA_QM/optimizer_validation"


def summarize(path: Path) -> dict:
    if not path.exists():
        return {"input": path.with_suffix(".inp").relative_to(ROOT).as_posix(),
                "status": "NOT_RUN"}
    rec = collector.parse_out(path)
    code = None
    code_file = path.with_suffix(".exit_code")
    if code_file.exists():
        try:
            code = int(code_file.read_text().strip())
        except ValueError:
            code = None
    status, note = collector.classify(rec, code)
    rows = diag.step_table(path)
    usable = [r for r in rows if r["energy_Ha"] is not None]
    return {
        "input": path.with_suffix(".inp").relative_to(ROOT).as_posix(),
        "output": path.relative_to(ROOT).as_posix(),
        "status": status,
        "status_note": note,
        "exit_code": code,
        "n_steps": len(usable),
        "steps": rows,
        "first_energy_Ha": usable[0]["energy_Ha"] if usable else None,
        "last_energy_Ha": usable[-1]["energy_Ha"] if usable else None,
        "energy_span_kcal": ((usable[-1]["energy_Ha"] - usable[0]["energy_Ha"]) * 627.5094740631
                             if len(usable) >= 2 else None),
        "first_max_force": next((r["max_force"] for r in usable if r["max_force"] is not None), None),
        "last_max_force": next((r["max_force"] for r in reversed(usable)
                                if r["max_force"] is not None), None),
        "first_rms_force": next((r["rms_force"] for r in usable if r["rms_force"] is not None), None),
        "last_rms_force": next((r["rms_force"] for r in reversed(usable)
                                if r["rms_force"] is not None), None),
        "monotonic_energy": (all(usable[i]["energy_Ha"] <= usable[i - 1]["energy_Ha"]
                                 for i in range(1, len(usable))) if len(usable) >= 2 else None),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dir", default=str(DEFAULT_DIR))
    ap.add_argument("--json", default="03_UPA分子研究/Phase21_UPA_QM/optimizer_validation_summary.json")
    args = ap.parse_args(argv)
    d = Path(args.dir)
    rows = [summarize(p) for p in sorted(d.glob("*.out"))]
    meta = {"directory": str(d.relative_to(ROOT)).replace("\\", "/"),
            "n_runs": len(rows), "runs": rows,
            "note": "9-atom acetamide only; MAX_ITER 3; not UPA and not converged."}
    dest = ROOT / args.json
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps([{k: r.get(k) for k in ("input", "status", "n_steps",
                                             "energy_span_kcal", "last_max_force")}
                      for r in rows], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
