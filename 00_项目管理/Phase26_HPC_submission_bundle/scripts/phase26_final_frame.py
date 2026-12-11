#!/usr/bin/env python
"""Phase 26 strict trajectory -> single final frame extractor (stdlib only).

The extractor is shipped inside the bundle, so it cannot import the repository
modules.  It reads a CP2K ``-pos-1.xyz`` trajectory, refuses truncation,
non-finite coordinates or a single-frame file, and writes an independent
single-frame XYZ whose coordinates equal the **last** frame within 1e-8 A.

The atom count is measured from the trajectory, never passed on the command
line.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from pathlib import Path

PHASE = 26
TOLERANCE_A = 1.0e-8
COORD_DIGITS = 10
ELEMENTS = {
    "H", "He", "Li", "Be", "B", "C", "N", "O", "F", "Ne", "Na", "Mg", "Al",
    "Si", "P", "S", "Cl", "Ar", "K", "Ca", "Sc", "Ti", "V", "Cr", "Mn", "Fe",
    "Co", "Ni", "Cu", "Zn", "Ga", "Ge", "As", "Se", "Br", "Kr", "Rb", "Sr",
    "Y", "Zr", "Nb", "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd", "In", "Sn",
    "Sb", "Te", "I", "Xe",
}


class FrameError(Exception):
    pass


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_trajectory(path: Path) -> dict:
    path = Path(path)
    if not path.exists():
        raise FrameError(f"trajectory missing: {path}")
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    frames, problems, index = [], [], 0
    while index < len(lines):
        raw = lines[index].strip()
        if not raw:
            index += 1
            continue
        try:
            count = int(raw.split()[0])
        except ValueError:
            problems.append(f"FRAME_HEADER_NOT_INTEGER:line{index + 1}")
            break
        if index + 1 >= len(lines):
            problems.append("FRAME_COMMENT_TRUNCATED")
            break
        comment = lines[index + 1].rstrip("\n")
        atoms, ok = [], True
        for offset in range(count):
            position = index + 2 + offset
            if position >= len(lines):
                problems.append(f"FRAME_TRUNCATED:frame{len(frames)}")
                ok = False
                break
            parts = lines[position].split()
            if len(parts) < 4:
                problems.append(f"ATOM_LINE_MALFORMED:line{position + 1}")
                ok = False
                break
            element = parts[0]
            if element not in ELEMENTS:
                problems.append(f"UNKNOWN_ELEMENT:{element}")
                ok = False
                break
            try:
                xyz = [float(parts[1]), float(parts[2]), float(parts[3])]
            except ValueError:
                problems.append(f"COORDINATE_NOT_FLOAT:line{position + 1}")
                ok = False
                break
            if not all(math.isfinite(v) for v in xyz):
                problems.append(f"NON_FINITE_COORDINATE:line{position + 1}")
                ok = False
                break
            atoms.append((element, *xyz))
        if not ok:
            break
        frames.append({"index": len(frames), "atoms": atoms, "comment": comment})
        index += 2 + count
    if not frames and not problems:
        problems.append("NO_FRAMES")
    if frames:
        counts = {len(frame["atoms"]) for frame in frames}
        if len(counts) != 1:
            problems.append(f"FRAME_ATOM_COUNTS_DIFFER:{sorted(counts)}")
        orders = {tuple(a[0] for a in frame["atoms"]) for frame in frames}
        if len(orders) != 1:
            problems.append("FRAME_ELEMENT_ORDER_DIFFERS")
    return {
        "path": str(path),
        "sha256": sha_file(path),
        "frames": frames,
        "n_frames": len(frames),
        "n_atoms": len(frames[0]["atoms"]) if frames else 0,
        "elements": [a[0] for a in frames[0]["atoms"]] if frames else [],
        "last_frame_index": len(frames) - 1,
        "problems": problems,
        "truncated": any(p.startswith("FRAME_TRUNCATED") for p in problems),
    }


def max_delta(a, b) -> float | None:
    if len(a) != len(b):
        return None
    worst = 0.0
    for left, right in zip(a, b):
        if left[0] != right[0]:
            return None
        for x, y in zip(left[1:], right[1:]):
            worst = max(worst, abs(float(x) - float(y)))
    return worst


def write_single_frame(path: Path, atoms, comment: str) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    lines = [str(len(atoms)), comment]
    for element, x, y, z in atoms:
        lines.append(f"{element:2s} {x:20.10f} {y:20.10f} {z:20.10f}")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, path)
    return path


def read_single_frame(path: Path) -> dict:
    trajectory = read_trajectory(path)
    if trajectory["n_frames"] != 1:
        raise FrameError(f"not a single frame: {trajectory['n_frames']} frames")
    if trajectory["problems"]:
        raise FrameError("; ".join(trajectory["problems"]))
    return {"atoms": trajectory["frames"][0]["atoms"],
            "sha256": trajectory["sha256"]}


def extract(trajectory: Path, dest: Path, *, require_two_frames: bool = True) -> dict:
    traj = read_trajectory(trajectory)
    if traj["problems"]:
        raise FrameError("; ".join(traj["problems"]))
    if require_two_frames and traj["n_frames"] < 2:
        raise FrameError("trajectory has fewer than two frames")
    last = traj["frames"][-1]["atoms"]
    write_single_frame(dest, last,
                       f"Phase 26 final frame extracted from "
                       f"{Path(trajectory).name} (SHA-256 {traj['sha256']})")
    single = read_single_frame(dest)
    delta = max_delta(last, single["atoms"])
    if delta is None or delta > TOLERANCE_A:
        raise FrameError(f"extracted frame differs from the last frame by {delta} A")
    return {
        "kind": "phase26_final_frame",
        "phase": PHASE,
        "trajectory": {"path": str(trajectory), "sha256": traj["sha256"],
                       "n_frames": traj["n_frames"],
                       "last_frame_index": traj["last_frame_index"]},
        "final_xyz": {"path": str(dest), "sha256": single["sha256"],
                      "n_frames": 1, "n_atoms": len(single["atoms"])},
        "final_xyz_n_frames": 1,
        "max_delta_A": delta,
        "tolerance_A": TOLERANCE_A,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--trajectory", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--json", default=None)
    ap.add_argument("--allow-single-frame", action="store_true")
    args = ap.parse_args(argv)
    try:
        info = extract(Path(args.trajectory), Path(args.out),
                       require_two_frames=not args.allow_single_frame)
    except FrameError as exc:
        payload = {"status": "FAIL", "error": str(exc)}
        print(json.dumps(payload, ensure_ascii=True))
        return 1
    payload = {"status": "PASS", "n_frames": info["trajectory"]["n_frames"],
               "n_atoms": info["final_xyz"]["n_atoms"],
               "max_delta_A": info["max_delta_A"],
               "final_xyz_sha256": info["final_xyz"]["sha256"]}
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(info, indent=2, ensure_ascii=True) + "\n",
                                   encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
