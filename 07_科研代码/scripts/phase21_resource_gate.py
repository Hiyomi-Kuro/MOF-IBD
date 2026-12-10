#!/usr/bin/env python
"""Phase 21 resource gate: task-specific RSS budget, conservative WSL1 memory.

Phase 20 used a single 6000 MB default for every job and, on WSL1 (no
``MemAvailable``), derived free memory as ``MemFree + Buffers + Cached``.  That
can overstate what a new process can actually allocate.  Phase 21 instead:

* requires an explicit per-task estimate (no global default);
* requires the estimate to cover the historical measured peak for that task;
* reserves 1.5-2 GB (default 1800 MB) for the operating system;
* on WSL1, uses ``MemFree`` (conservative), never the derived value;
* refuses when another CP2K process is running;
* refuses when the estimate is missing or below the task's historical peak.

The gate is a pure function so it can be unit-tested without running CP2K.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

DEFAULT_MIN_FREE_MB = 1800


def gate(est_rss_mb, mem_free_mb, mem_available_mb=None, swap_free_mb=None,
         cp2k_running=False, min_free_mb=DEFAULT_MIN_FREE_MB,
         historical_peak_mb=None) -> dict:
    reasons = []
    if est_rss_mb is None:
        reasons.append("NO_TASK_ESTIMATE")
        est_rss_mb = 0
    if historical_peak_mb is not None and est_rss_mb < historical_peak_mb:
        reasons.append(
            f"ESTIMATE_BELOW_HISTORICAL_PEAK ({est_rss_mb} < {historical_peak_mb} MB)")
    if cp2k_running:
        reasons.append("ANOTHER_CP2K_PROCESS_RUNNING")
    if mem_available_mb is not None:
        mem_basis = "MemAvailable"
        free = mem_available_mb
    else:
        mem_basis = "MemFree_CONSERVATIVE"
        free = mem_free_mb
    need = est_rss_mb + min_free_mb
    if free is None:
        reasons.append("NO_FREE_MEMORY_READING")
    elif free < need:
        reasons.append(f"INSUFFICIENT_MEMORY ({free} MB free < {need} MB needed)")
    if swap_free_mb is not None and swap_free_mb < 0:
        reasons.append("NEGATIVE_SWAP_FREE")
    return {
        "allowed": not reasons,
        "reasons": reasons,
        "est_rss_mb": est_rss_mb,
        "historical_peak_mb": historical_peak_mb,
        "min_free_mb": min_free_mb,
        "required_mb": need,
        "free_mb": free,
        "mem_basis": mem_basis,
        "swap_free_mb": swap_free_mb,
        "cp2k_running": cp2k_running,
        "policy": "task-specific estimate; conservative MemFree on WSL1; "
                  "at least one CP2K job; refuse rather than swap",
    }


def parse_meminfo(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        token = v.strip().split()
        if token:
            try:
                out[k.strip()] = int(token[0]) // 1024   # kB -> MB
            except ValueError:
                pass
    return out


def probe_wsl(distro="phase13-ubuntu") -> dict:
    p = subprocess.run(
        ["wsl", "-d", distro, "--", "bash", "-lc",
         "cat /proc/meminfo; echo __PGREP__; pgrep -af cp2k.psmp || true"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    text = p.stdout
    mem_text, _, proc_text = text.partition("__PGREP__")
    info = parse_meminfo(mem_text)
    running = any("cp2k.psmp" in line and "pgrep" not in line
                  for line in proc_text.splitlines())
    return {"returncode": p.returncode, "meminfo_mb": info,
            "mem_free_mb": info.get("MemFree"),
            "mem_available_mb": info.get("MemAvailable"),
            "swap_free_mb": info.get("SwapFree"),
            "cp2k_running": running,
            "stderr": p.stderr.strip()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--est-rss-mb", type=int, required=True)
    ap.add_argument("--min-free-mb", type=int, default=DEFAULT_MIN_FREE_MB)
    ap.add_argument("--historical-peak-mb", type=int, default=None)
    ap.add_argument("--mem-free-mb", type=int, default=None)
    ap.add_argument("--mem-available-mb", type=int, default=None)
    ap.add_argument("--swap-free-mb", type=int, default=None)
    ap.add_argument("--cp2k-running", action="store_true")
    ap.add_argument("--probe-wsl", action="store_true")
    args = ap.parse_args(argv)

    if args.probe_wsl:
        probe = probe_wsl()
        args.mem_free_mb = probe["mem_free_mb"]
        args.mem_available_mb = probe["mem_available_mb"]
        args.swap_free_mb = probe["swap_free_mb"]
        args.cp2k_running = probe["cp2k_running"]
        probe_note = probe
    else:
        probe_note = None

    verdict = gate(args.est_rss_mb, args.mem_free_mb, args.mem_available_mb,
                  args.swap_free_mb, args.cp2k_running, args.min_free_mb,
                  args.historical_peak_mb)
    if probe_note:
        verdict["probe"] = probe_note
    print(json.dumps(verdict, indent=2, ensure_ascii=False))
    return 0 if verdict["allowed"] else 1


if __name__ == "__main__":
    sys.exit(main())
