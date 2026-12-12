#!/usr/bin/env python
"""Phase 26 canonical CP2K artefact naming.

Phase 25 assumed ``PROJECT == input basename`` in several places.  CP2K does
not require that: ``PROJECT`` names the trajectory, restart and WFN, while the
runner names its own files after the input basename.  Mixing the two made a
screen analyser look for ``phase25_upa_neutral_c1_screen_A-pos-1.xyz`` when the
file on disk was named after the input stem, and vice versa.

Phase 26 resolves every artefact through **one** parser:

* runner files (``.inp``, ``.out``, ``.resources``, ``.exit_code``,
  ``.jobmeta.json``, ``.stderr``, scheduler logs) use the input basename;
* CP2K files (``-pos-1.xyz``, ``-1.restart``, ``-RESTART.wfn``,
  ``-RESTART.input.wfn``, the extracted single final frame) use ``PROJECT``.

``PROJECT`` is read from the real input text.  A missing, malformed or
duplicated ``PROJECT`` is an error: the caller must stop, never guess.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PHASE = 26
PROJECT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")

# Runner-side suffixes (input basename).
RUNNER_SUFFIXES = {
    "input": ".inp",
    "output": ".out",
    "resources": ".resources",
    "exit_code": ".exit_code",
    "jobmeta": ".jobmeta.json",
    "stderr": ".stderr",
    "sacct": ".sacct.txt",
    "qstat": ".qstat.txt",
    "failure": ".operational_failure.json",
    "final_frame_json": ".final_frame.json",
}
# CP2K-side suffixes (PROJECT).
PROJECT_SUFFIXES = {
    "trajectory": "-pos-1.xyz",
    "restart": "-1.restart",
    "wfn": "-RESTART.wfn",
    "input_wfn_archive": "-RESTART.input.wfn",
    "final_xyz": "-final.xyz",
}


class ProjectError(Exception):
    """Caller error; never a scientific verdict."""


def sha(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(path: Path) -> str:
    path = Path(path)
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def parse_project_text(text: str, *, source: str = "<memory>") -> str:
    hits = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        tokens = line.split()
        if tokens[0].upper() == "PROJECT":
            if len(tokens) != 2:
                raise ProjectError(f"PROJECT_LINE_MALFORMED:{source}")
            hits.append(tokens[1])
    if not hits:
        raise ProjectError(f"PROJECT_MISSING:{source}")
    if len(hits) > 1:
        raise ProjectError(f"PROJECT_DUPLICATE:{source}:{hits}")
    project = hits[0]
    if not PROJECT_RE.match(project):
        raise ProjectError(f"PROJECT_NAME_INVALID:{project}")
    return project


def parse_project(path: Path) -> str:
    path = Path(path)
    if not path.exists():
        raise ProjectError(f"INPUT_MISSING:{path}")
    return parse_project_text(path.read_text(encoding="utf-8", errors="replace"),
                              source=str(path))


def input_basename(input_path: Path) -> str:
    """Runner basename: the input file stem (``.inp`` removed)."""
    name = Path(input_path).name
    if not name.endswith(".inp"):
        raise ProjectError(f"INPUT_NOT_INP:{name}")
    base = name[:-4]
    if not base or base in (".", "..") or any(ch in base for ch in ("/", "\\")):
        raise ProjectError(f"INPUT_BASENAME_INVALID:{name}")
    return base


def artifact_paths(run_dir: Path, project: str, base: str) -> dict:
    run_dir = Path(run_dir)
    if not PROJECT_RE.match(project or ""):
        raise ProjectError(f"PROJECT_NAME_INVALID:{project!r}")
    if not base or any(ch in base for ch in ("/", "\\")):
        raise ProjectError(f"INPUT_BASENAME_INVALID:{base!r}")
    paths = {"run_dir": str(run_dir), "project": project, "basename": base}
    for key, suffix in RUNNER_SUFFIXES.items():
        paths[key] = str(run_dir / f"{base}{suffix}")
    for key, suffix in PROJECT_SUFFIXES.items():
        paths[key] = str(run_dir / f"{project}{suffix}")
    paths["preflight"] = str(run_dir / "preflight.json")
    paths["preflight_log"] = str(run_dir / "preflight.log")
    return paths


def resolve(run_dir: Path, input_path: Path) -> dict:
    """Resolve every artefact for an input copied into ``run_dir``."""
    run_dir = Path(run_dir)
    input_path = Path(input_path)
    base = input_basename(input_path)
    project = parse_project(input_path)
    return artifact_paths(run_dir, project, base)


def resolve_from_run_dir(run_dir: Path, *, expected_project: str | None = None) -> dict:
    """Find the single ``*.inp`` in a run directory and resolve its artefacts.

    Used by analysers that receive only a run directory.  More than one input is
    ambiguous and refused.
    """
    run_dir = Path(run_dir)
    inputs = sorted(run_dir.glob("*.inp"))
    if not inputs:
        raise ProjectError(f"RUN_INPUT_MISSING:{run_dir}")
    if len(inputs) > 1:
        raise ProjectError(f"RUN_INPUT_AMBIGUOUS:{run_dir}:{[p.name for p in inputs]}")
    project = parse_project(inputs[0])
    if expected_project and project != expected_project:
        raise ProjectError(f"PROJECT_MISMATCH:{project}!={expected_project}")
    return artifact_paths(run_dir, project, input_basename(inputs[0]))


def stale_artifacts(paths: dict, *, allowed: tuple = ()) -> list:
    """Existing runner/CP2K artefacts that would block a fresh run."""
    found = []
    for key, value in paths.items():
        if key in ("run_dir", "project", "basename") or key in allowed:
            continue
        if Path(value).exists():
            found.append(Path(value).name)
    return sorted(set(found))


def manifest_consistency(paths: dict, row: dict) -> list:
    """Compare a resolved map with a manifest row."""
    problems = []
    if row.get("project") and row["project"] != paths["project"]:
        problems.append(f"PROJECT_MISMATCH:{row['project']}!={paths['project']}")
    if row.get("run_dir"):
        expected = Path(row["run_dir"])
        actual = Path(paths["run_dir"])
        if expected.resolve() != actual.resolve():
            problems.append(f"RUN_DIR_MISMATCH:{expected}!={actual}")
    if row.get("input") and Path(row["input"]).name != Path(paths["input"]).name:
        problems.append(f"INPUT_NAME_MISMATCH:{row['input']}!={paths['input']}")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("resolve")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--input", required=True)
    p = sub.add_parser("project")
    p.add_argument("--input", required=True)
    p = sub.add_parser("resolve-dir")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--expected-project", default=None)
    args = ap.parse_args(argv)
    try:
        if args.cmd == "project":
            print(parse_project(Path(args.input)))
            return 0
        if args.cmd == "resolve":
            payload = resolve(Path(args.run_dir), Path(args.input))
        else:
            payload = resolve_from_run_dir(
                Path(args.run_dir), expected_project=args.expected_project)
    except ProjectError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=True))
        return 1
    print(json.dumps(payload, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
