"""Run and compare the official Zeo++ EDI software regression fixtures.

The input is copied into a new output directory. Results are software tests on
the EDI reference crystal and are not project-material measurements.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def compare_mapping(actual: dict, reference: dict, relative_tolerance: float) -> None:
    if actual.keys() != reference.keys():
        raise AssertionError(f"keys differ: actual={sorted(actual)} reference={sorted(reference)}")
    for key in actual:
        if isinstance(actual[key], (int, float)) and isinstance(reference[key], (int, float)):
            matches = math.isclose(actual[key], reference[key], rel_tol=relative_tolerance, abs_tol=1e-12)
        else:
            matches = actual[key] == reference[key]
        if not matches:
            raise AssertionError(f"{key} differs: actual={actual[key]} reference={reference[key]}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", required=True, type=Path)
    parser.add_argument("--cygwin-bin", type=Path, help="directory containing cygwin1.dll and the compiler/toolchain runtime")
    parser.add_argument("--tests-dir", required=True, type=Path)
    parser.add_argument("--workdir", required=True, type=Path)
    args = parser.parse_args()
    args.binary = args.binary.resolve()
    args.tests_dir = args.tests_dir.resolve()
    args.workdir = args.workdir.resolve()
    if args.cygwin_bin is not None:
        args.cygwin_bin = args.cygwin_bin.resolve()
    if not args.binary.is_file():
        raise SystemExit(f"Zeo++ binary does not exist: {args.binary}")
    if not args.tests_dir.is_dir():
        raise SystemExit(f"Zeo++ tests directory does not exist: {args.tests_dir}")
    args.workdir.mkdir(parents=True, exist_ok=False)

    sys.path.insert(0, str(args.tests_dir.resolve()))
    from parsers import AVolumeParser, ChannelParser, PoresSizeDistParser, ResParser, SurfaceAreaParser

    fixtures = [
        "EDI.cssr", "EDI_ref.res", "EDI_ref.chan", "EDI_ref.sa", "EDI_ref.vol", "EDI_ref.psd_histo",
    ]
    for filename in fixtures:
        shutil.copy2(args.tests_dir / filename, args.workdir / filename)

    env = os.environ.copy()
    if args.cygwin_bin:
        env["PATH"] = str(args.cygwin_bin.resolve()) + os.pathsep + env.get("PATH", "")
    tests = [
        (["-ha", "-res", "-allowAdjustCoordsAndCell", "EDI.cssr"], "EDI.res", "EDI_ref.res", ResParser, "exact"),
        (["-ha", "-chan", "1.5", "EDI.cssr"], "EDI.chan", "EDI_ref.chan", ChannelParser, "exact"),
        (["-ha", "-sa", "1.2", "1.2", "2000", "EDI.cssr"], "EDI.sa", "EDI_ref.sa", SurfaceAreaParser, 0.06),
        (["-ha", "-vol", "1.2", "1.2", "50000", "EDI.cssr"], "EDI.vol", "EDI_ref.vol", AVolumeParser, 0.06),
    ]
    summary: list[dict] = []
    for arguments, output_name, reference_name, result_parser, tolerance in tests:
        completed = subprocess.run(
            [str(args.binary), *arguments], cwd=args.workdir, env=env,
            capture_output=True, text=True, errors="replace", check=False,
        )
        if completed.returncode != 0:
            raise RuntimeError(
                f"command failed ({completed.returncode}): {args.binary} {' '.join(arguments)}\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        actual_path = args.workdir / output_name
        reference_path = args.workdir / reference_name
        if not actual_path.is_file():
            raise FileNotFoundError(f"expected output missing: {actual_path}")
        actual = result_parser.parse(actual_path.read_text(encoding="utf-8", errors="replace"))
        reference = result_parser.parse(reference_path.read_text(encoding="utf-8", errors="replace"))
        if tolerance == "exact":
            if actual != reference:
                raise AssertionError(f"{output_name} differs from reference: {actual!r} != {reference!r}")
        else:
            compare_mapping(actual, reference, tolerance)
        summary.append({
            "command": [str(args.binary), *arguments],
            "exit_code": completed.returncode,
            "result": actual,
            "reference": reference_name,
            "tolerance": tolerance,
            "output_bytes": actual_path.stat().st_size,
            "output_sha256": sha256(actual_path),
            "comparison": "PASS",
        })

    psd_command = ["-ha", "-psd", "1.2", "1.2", "50000", "EDI.cssr"]
    completed = subprocess.run(
        [str(args.binary), *psd_command], cwd=args.workdir, env=env,
        capture_output=True, text=True, errors="replace", check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(f"PSD command failed ({completed.returncode}): {completed.stderr}")
    psd_path = args.workdir / "EDI.psd_histo"
    psd_ref_path = args.workdir / "EDI_ref.psd_histo"
    if not psd_path.is_file():
        raise FileNotFoundError(f"expected output missing: {psd_path}")
    psd = PoresSizeDistParser.parse(psd_path.read_text(encoding="utf-8", errors="replace"))["psd"]
    psd_ref = PoresSizeDistParser.parse(psd_ref_path.read_text(encoding="utf-8", errors="replace"))["psd"]
    if psd["bins"] != psd_ref["bins"]:
        raise AssertionError("PSD bins differ from official reference")
    if len(psd["counts"]) != len(psd_ref["counts"]):
        raise AssertionError("PSD count array lengths differ from official reference")
    if any(abs(a - b) > 1 for a, b in zip(psd["counts"], psd_ref["counts"])):
        raise AssertionError("PSD counts exceed official tolerance of ±1")
    summary.append({
        "command": [str(args.binary), *psd_command],
        "exit_code": completed.returncode,
        "result_bins": len(psd["bins"]),
        "comparison": "PASS",
        "tolerance": "exact bins; counts within ±1, matching the official source test",
        "output_bytes": psd_path.stat().st_size,
        "output_sha256": sha256(psd_path),
        "reference": "EDI_ref.psd_histo",
    })
    result = {
        "status": "PASS",
        "scope": "official Zeo++ EDI source regression fixtures; software verification only, not project-material pore evidence",
        "binary": str(args.binary.resolve()),
        "input_fixture": "EDI.cssr",
        "input_sha256": sha256(args.workdir / "EDI.cssr"),
        "tests": summary,
    }
    (args.workdir / "zeopp_benchmark_report.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
