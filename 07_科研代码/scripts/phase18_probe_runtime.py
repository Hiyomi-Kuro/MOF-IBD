#!/usr/bin/env python
"""Phase 18 runtime probe: Windows host + WSL + CP2K data files.

Writes ``00_项目管理/Phase18_CP2K运行时探测.json`` with raw evidence only.
It never installs, resets or modifies WSL/CP2K; it only reads.

The CP2K data files live inside the WSL1 distribution, so they are inspected
through ``wsl -d <distro> -- bash -lc ...``.  Every command and its return code
is recorded so a reader can reproduce the check.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ELEMENTS = ("H", "C", "N", "O", "F", "Zr")
BASES = {
    "H": ["TZV2P-MOLOPT-GTH", "TZVP-MOLOPT-GTH"],
    "C": ["TZV2P-MOLOPT-GTH", "TZVP-MOLOPT-GTH"],
    "N": ["TZV2P-MOLOPT-GTH", "TZVP-MOLOPT-GTH"],
    "O": ["TZV2P-MOLOPT-GTH", "TZVP-MOLOPT-GTH"],
    "F": ["TZV2P-MOLOPT-GTH", "TZVP-MOLOPT-GTH"],
    "Zr": ["TZV2P-MOLOPT-SR-GTH", "TZVP-MOLOPT-SR-GTH"],
}
POTENTIALS = {"H": "GTH-PBE-q1", "C": "GTH-PBE-q4", "N": "GTH-PBE-q5",
              "O": "GTH-PBE-q6", "F": "GTH-PBE-q7", "Zr": "GTH-PBE-q12"}


def windows_memory_gb():
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

    st = MEMORYSTATUSEX()
    st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return {"total_phys_gb": round(st.ullTotalPhys / 2**30, 2),
            "avail_phys_gb": round(st.ullAvailPhys / 2**30, 2),
            "total_pagefile_gb": round(st.ullTotalPageFile / 2**30, 2),
            "avail_commit_gb": round(st.ullAvailPageFile / 2**30, 2),
            "memory_load_pct": st.dwMemoryLoad}


def run(cmd, timeout=300):
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout)
        return {"cmd": cmd, "returncode": p.returncode, "seconds": round(time.time() - t0, 1),
                "stdout": p.stdout.strip(), "stderr": p.stderr.strip()}
    except Exception as exc:  # noqa: BLE001
        return {"cmd": cmd, "returncode": None, "seconds": round(time.time() - t0, 1),
                "stdout": "", "stderr": f"{type(exc).__name__}: {exc}"}


def wsl(distro, script, timeout=300):
    return run(["wsl", "-d", distro, "--", "bash", "-lc", script], timeout=timeout)


def parse_entries(text):
    """Parse 'FILE:line: EL NAME REST' lines into {el NAME: rest}."""
    out = {}
    for line in text.splitlines():
        m = re.match(r"^[^:]+:\d+:\s*([A-Z][a-z]?)\s+(\S+)(?:\s+(.*))?$", line.strip())
        if m:
            out[f"{m.group(1)} {m.group(2)}"] = (m.group(3) or "").strip()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--distro", default="phase13-ubuntu")
    ap.add_argument("--cp2k-bin", default="/opt/micromamba/envs/cp2k/bin/cp2k.psmp")
    ap.add_argument("--data-dir", default="/opt/micromamba/envs/cp2k/share/cp2k/data")
    ap.add_argument("--d3-out", default="04_MOF_MCOF/Phase18_DFT/method_validation/water_dimer_d3bj.out")
    ap.add_argument("--json", default="00_项目管理/Phase18_CP2K运行时探测.json")
    args = ap.parse_args(argv)

    probe = {
        "phase": 18,
        "probed_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "host": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "cpu_count": os.cpu_count(),
            "memory": windows_memory_gb(),
            "disk_free_gb": {d: round(shutil.disk_usage(d).free / 2**30, 2)
                             for d in (Path(ROOT).anchor,) if Path(d).exists()},
        },
        "wsl": {},
        "cp2k": {},
        "data_entries": {"basis": {}, "potential": {}},
        "d3": {},
        "commands": [],
    }

    probe["commands"].append(run(["wsl", "-l", "-v"], timeout=120))
    distro_cmd = wsl(args.distro, "uname -a && nproc && free -g")
    probe["commands"].append(distro_cmd)
    probe["wsl"] = {"distro": args.distro,
                    "reachable": distro_cmd["returncode"] == 0,
                    "probe": distro_cmd["stdout"]}

    version = wsl(args.distro, f"'{args.cp2k_bin}' --version 2>&1 | head -8")
    probe["commands"].append(version)
    sha = wsl(args.distro, f"sha256sum '{args.cp2k_bin}'")
    probe["commands"].append(sha)
    data_sha = wsl(args.distro,
                   f"cd '{args.data_dir}' && sha256sum BASIS_MOLOPT BASIS_MOLOPT_UCL "
                   "GTH_POTENTIALS dftd3.dat")
    probe["commands"].append(data_sha)

    version_match = re.search(r"CP2K version\s+(\S+)", version["stdout"])
    probe["cp2k"] = {
        "binary": args.cp2k_bin,
        "launches": version["returncode"] == 0 and version_match is not None,
        "version_string": version_match.group(0) if version_match else None,
        "version_output": version["stdout"],
        "binary_sha256": (sha["stdout"].split()[0] if sha["stdout"].split() else None),
        "data_dir": args.data_dir,
        "data_sha256": {},
    }
    for line in data_sha["stdout"].splitlines():
        parts = line.split()
        if len(parts) == 2:
            probe["cp2k"]["data_sha256"][parts[1]] = parts[0]

    basis_cmd = wsl(args.distro,
                    f"cd '{args.data_dir}' && grep -HnE '^[[:space:]]*(H|C|N|O|F|Zr)[[:space:]]+' "
                    "BASIS_MOLOPT BASIS_MOLOPT_UCL")
    probe["commands"].append(basis_cmd)
    basis_entries = parse_entries(basis_cmd["stdout"])
    probe["data_entries"]["basis"] = basis_entries

    pot_cmd = wsl(args.distro,
                  f"cd '{args.data_dir}' && grep -HnE '^[[:space:]]*(H|C|N|O|F|Zr)[[:space:]]+GTH-PBE-q' "
                  "GTH_POTENTIALS")
    probe["commands"].append(pot_cmd)
    pot_entries = parse_entries(pot_cmd["stdout"])
    probe["data_entries"]["potential"] = pot_entries

    missing = []
    for el, names in BASES.items():
        for name in names:
            if f"{el} {name}" not in basis_entries:
                missing.append(f"basis {el} {name}")
        if f"{el} {POTENTIALS[el]}" not in pot_entries:
            missing.append(f"potential {el} {POTENTIALS[el]}")
    probe["data_entries"]["required_missing"] = missing

    dftd3_text = wsl(args.distro,
                     f"grep -icE '^[[:space:]]*[A-Za-z]' '{args.data_dir}/dftd3.dat'")
    probe["commands"].append(dftd3_text)
    probe["d3"]["dftd3_dat_functional_name_lines"] = (
        int(dftd3_text["stdout"] or 0) if dftd3_text["stdout"].strip().isdigit() else None)
    probe["d3"]["note"] = ("CP2K 2026.2 reads the D3 dispersion parameters at runtime; the "
                           "authoritative check is an executed run, recorded below.")

    d3_out = ROOT / args.d3_out
    if d3_out.exists():
        text = d3_out.read_text(encoding="utf-8", errors="replace")
        def grab(pattern):
            m = re.search(pattern, text)
            return float(m.group(1)) if m else None
        probe["d3"]["executed_validation"] = {
            "output": args.d3_out,
            "output_sha256": __import__("hashlib").sha256(d3_out.read_bytes()).hexdigest(),
            "s6": grab(r"s6 Scaling Factor:\s+([0-9.]+)"),
            "a1": grab(r"a1 Damping Factor:\s+([0-9.]+)"),
            "s8": grab(r"s8 Scaling Factor:\s+([0-9.]+)"),
            "a2": grab(r"a2 Damping Factor:\s+([0-9.]+)"),
            "dispersion_energy_Ha": grab(r"Dispersion energy:\s+(-?[0-9.eE+-]+)"),
            "scf_converged_steps": (lambda m: int(m.group(1)) if m else None)(
                re.search(r"SCF run converged in\s+(\d+) steps", text)),
        }
        ev = probe["d3"]["executed_validation"]
        probe["d3"]["pbesol_bj_parameters_verified"] = (
            ev.get("a1") == 0.4466 and ev.get("s8") == 2.9491 and ev.get("a2") == 6.1742)
    else:
        probe["d3"]["executed_validation"] = None
        probe["d3"]["pbesol_bj_parameters_verified"] = False

    dest = ROOT / args.json
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(probe, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "wsl_reachable": probe["wsl"]["reachable"],
        "cp2k_launches": probe["cp2k"]["launches"],
        "version": probe["cp2k"].get("version_string"),
        "required_missing": missing,
        "d3_pbesol_bj_verified": probe["d3"].get("pbesol_bj_parameters_verified"),
        "json": str(dest),
    }, indent=2))
    return 0 if probe["cp2k"]["launches"] and not missing else 1


if __name__ == "__main__":
    sys.exit(main())
