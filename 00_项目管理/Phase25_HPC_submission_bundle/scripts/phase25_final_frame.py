#!/usr/bin/env python
"""Phase 25 single-frame extractor shipped inside the HPC bundle (stdlib only).

The runner never records a trajectory SHA as ``final_xyz_sha256``.  After CP2K
finishes it calls this module to write the **last** frame to its own
``*_final_converged.xyz`` and records that file's SHA, frame count and the
maximum coordinate delta against the last trajectory frame.

The parser is strict: per-frame atom count, element symbols, finite numbers,
frame count at least two, and the last-frame extraction is re-read and compared.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

ELEMENTS = {"H", "C", "N", "O", "F", "P", "S", "Cl", "Br", "I", "Na", "K",
            "Mg", "Ca", "Zn", "Zr", "Si", "B"}
TOLERANCE_A = 1.0e-8


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_trajectory(path: Path) -> dict:
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    frames, problems, index = [], [], 0
    while index < len(lines):
        raw = lines[index].strip()
        if not raw:
            index += 1
            continue
        try:
            count = int(raw)
        except ValueError:
            problems.append(f"BAD_ATOM_COUNT_AT_LINE:{index + 1}")
            break
        if index + 1 >= len(lines):
            problems.append("TRUNCATED_COMMENT")
            break
        comment = lines[index + 1]
        atoms = []
        for offset in range(count):
            line_index = index + 2 + offset
            if line_index >= len(lines):
                problems.append("TRUNCATED_FRAME")
                break
            parts = lines[line_index].split()
            if len(parts) < 4:
                problems.append(f"BAD_ATOM_LINE:{line_index + 1}")
                break
            element = parts[0]
            if element not in ELEMENTS:
                problems.append(f"UNKNOWN_ELEMENT:{element}")
                break
            try:
                xyz = tuple(float(v) for v in parts[1:4])
            except ValueError:
                problems.append(f"NON_NUMERIC_COORD:{line_index + 1}")
                break
            if not all(math.isfinite(v) for v in xyz):
                problems.append(f"NON_FINITE_COORD:{line_index + 1}")
                break
            atoms.append((element, *xyz))
        if problems:
            break
        frames.append({"index": len(frames), "comment": comment, "atoms": atoms})
        index += 2 + count
    if len(frames) < 2:
        problems.append(f"FRAME_COUNT={len(frames)}")
    if frames and len({len(f["atoms"]) for f in frames}) != 1:
        problems.append("INCONSISTENT_FRAME_ATOM_COUNTS")
    return {"frames": frames, "n_frames": len(frames), "problems": problems,
            "sha256": sha256_file(path),
            "n_atoms": len(frames[0]["atoms"]) if frames else 0}


def write_frame(path: Path, atoms: list, comment: str) -> None:
    lines = [str(len(atoms)), comment]
    lines += [f"{el:<2} {x:.10f} {y:.10f} {z:.10f}" for el, x, y, z in atoms]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def max_delta(a: list, b: list) -> float | None:
    if len(a) != len(b):
        return None
    return max((abs(x - y) for pa, pb in zip(a, b)
                for x, y in zip(pa[1:], pb[1:])), default=0.0)


def extract(trajectory: Path, out: Path, *, expected_atoms: int | None = None) -> dict:
    traj = read_trajectory(trajectory)
    if traj["problems"]:
        raise SystemExit("trajectory rejected: " + "; ".join(traj["problems"]))
    if expected_atoms is not None and traj["n_atoms"] != expected_atoms:
        raise SystemExit(f"trajectory has {traj['n_atoms']} atoms, expected "
                         f"{expected_atoms}")
    last = traj["frames"][-1]["atoms"]
    write_frame(out, last, f"Phase 25 final frame from {trajectory} "
                           f"(trajectory SHA-256 {traj['sha256']})")
    reread = read_trajectory(out)
    if reread["n_frames"] != 1:
        raise SystemExit(f"extracted file has {reread['n_frames']} frames")
    delta = max_delta(last, reread["frames"][0]["atoms"])
    if delta is None or delta > TOLERANCE_A:
        raise SystemExit(f"extracted frame differs from the last frame by {delta} A")
    return {"kind": "phase25_final_frame",
            "trajectory": str(trajectory), "trajectory_sha256": traj["sha256"],
            "n_frames": traj["n_frames"],
            "last_frame_index": traj["frames"][-1]["index"],
            "final_xyz": str(out), "final_xyz_sha256": sha256_file(out),
            "final_xyz_n_frames": reread["n_frames"],
            "n_atoms": len(last), "max_delta_A": delta,
            "tolerance_A": TOLERANCE_A}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--trajectory", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--expected-atoms", type=int, default=None)
    ap.add_argument("--json", default=None)
    args = ap.parse_args(argv)
    info = extract(Path(args.trajectory), Path(args.out),
                   expected_atoms=args.expected_atoms)
    text = json.dumps(info, indent=2)
    if args.json:
        Path(args.json).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
