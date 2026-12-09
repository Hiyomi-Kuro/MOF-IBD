#!/usr/bin/env python
"""Collect Phase 18 CP2K outputs into an auditable run summary.

Reads ``.out`` files produced next to Phase 18 ``.inp`` files and records only
what the output actually contains.  It never invents an interaction energy and
marks missing/failed runs explicitly.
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


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_out(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    rec = {
        "output": str(path.relative_to(ROOT)).replace("\\", "/"),
        "output_sha256": sha256(path),
        "output_bytes": path.stat().st_size,
        "cp2k_version": None,
        "started_at": None,
        "host": None,
        "scf_converged": False,
        "scf_steps": None,
        "energy_Ha": None,
        "dispersion_Ha": None,
        "homo_Ha": None,
        "lumo_Ha": None,
        "homo_lumo_gap_Ha": None,
        "geo_opt_completed": False,
        "geo_opt_steps": None,
        "aborted": False,
        "error": None,
    }
    m = re.search(r"CP2K\| version string:\s+CP2K version\s+(\S+)", text)
    if m:
        rec["cp2k_version"] = m.group(1)
    m = re.search(r"PROGRAM STARTED AT\s+(\S+ \S+)", text)
    if m:
        rec["started_at"] = m.group(1)
    m = re.search(r"PROGRAM STARTED ON\s+(\S+)", text)
    if m:
        rec["host"] = m.group(1)
    m = re.search(r"SCF run converged in\s+(\d+) steps", text)
    if m:
        rec["scf_converged"] = True
        rec["scf_steps"] = int(m.group(1))
    elif "SCF run NOT converged" in text:
        rec["scf_converged"] = False
    energies = re.findall(r"ENERGY\| Total FORCE_EVAL \( QS \) energy \[hartree\]\s+(-?\d+\.\d+)", text)
    if energies:
        rec["energy_Ha"] = float(energies[-1])
    else:
        m = re.search(r"Total energy:\s+(-?\d+\.\d+)", text)
        if m:
            rec["energy_Ha"] = float(m.group(1))
    m = re.findall(r"Dispersion energy:\s+(-?\d+\.\d+)", text)
    if m:
        rec["dispersion_Ha"] = float(m[-1])
    m = re.search(r"HOMO\s+energy:\s+(-?\d+\.\d+)", text)
    if m:
        rec["homo_Ha"] = float(m.group(1))
    m = re.search(r"LUMO\s+energy:\s+(-?\d+\.\d+)", text)
    if m:
        rec["lumo_Ha"] = float(m.group(1))
    m = re.search(r"HOMO - LUMO gap:\s+(-?\d+\.\d+)", text)
    if m:
        rec["homo_lumo_gap_Ha"] = float(m.group(1))
    if "GEOMETRY OPTIMIZATION COMPLETED" in text:
        rec["geo_opt_completed"] = True
    m = re.findall(r"Information: Optimization step\s+(\d+)", text)
    if m:
        rec["geo_opt_steps"] = int(m[-1])
    if re.search(r"\[ABORT\]|application called MPI_Abort|SIGSEGV|segmentation fault", text):
        rec["aborted"] = True
        m = re.search(r"found an unknown keyword.*", text)
        rec["error"] = m.group(0) if m else "ABORT/segfault in output"
    return rec


def collect(dirs):
    rows = []
    for d in dirs:
        d = ROOT / d if not Path(d).is_absolute() else Path(d)
        if not d.exists():
            continue
        for inp in sorted(d.rglob("*.inp")):
            out = inp.with_suffix(".out")
            rec = {"input": str(inp.relative_to(ROOT)).replace("\\", "/"),
                   "input_sha256": sha256(inp),
                   "status": "NOT_RUN", "exit_code": None}
            code_file = inp.with_suffix(".exit_code")
            if code_file.exists():
                try:
                    rec["exit_code"] = int(code_file.read_text().strip())
                except ValueError:
                    rec["exit_code"] = None
            if out.exists():
                rec.update(parse_out(out))
                if rec["aborted"] or (rec["exit_code"] not in (None, 0)):
                    rec["status"] = "FAILED"
                elif rec["geo_opt_completed"]:
                    rec["status"] = "OK_GEO_OPT"
                elif rec["scf_converged"]:
                    rec["status"] = "OK_ENERGY"
                else:
                    rec["status"] = "UNCONVERGED"
            rows.append(rec)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dirs", nargs="+", default=[
        "04_MOF_MCOF/Phase18_DFT/method_validation",
        "04_MOF_MCOF/Phase18_DFT/fragments",
        "03_UPA分子研究/Phase18_UPA_QM",
    ])
    ap.add_argument("--csv", default="04_MOF_MCOF/Phase18_DFT/cp2k_run_summary.csv")
    ap.add_argument("--json", default="04_MOF_MCOF/Phase18_DFT/cp2k_run_summary.json")
    args = ap.parse_args(argv)
    rows = collect(args.dirs)
    fields = ["input", "status", "exit_code", "cp2k_version", "scf_converged",
              "scf_steps", "energy_Ha", "dispersion_Ha", "homo_Ha", "lumo_Ha",
              "homo_lumo_gap_Ha", "geo_opt_completed", "geo_opt_steps",
              "aborted", "error", "started_at", "host", "input_sha256",
              "output", "output_sha256", "output_bytes"]
    dest = ROOT / args.csv
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    (ROOT / args.json).write_text(
        json.dumps({"phase": 18, "n_runs": len(rows),
                    "n_executed": sum(1 for r in rows if r["status"] != "NOT_RUN"),
                    "runs": rows}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    for r in rows:
        if r["status"] != "NOT_RUN":
            print(f"[{r['status']}] {Path(r['input']).name} "
                  f"E={r.get('energy_Ha')} scf={r.get('scf_steps')} "
                  f"disp={r.get('dispersion_Ha')}")
    print(f"runs={len(rows)} executed={sum(1 for r in rows if r['status'] != 'NOT_RUN')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
