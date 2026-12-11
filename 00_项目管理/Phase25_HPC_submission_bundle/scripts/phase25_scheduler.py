#!/usr/bin/env python
"""Phase 25 scheduler script renderer (self-contained, stdlib only).

Both the submitter and the independent bundle verifier import this module, so
the script that is verified is byte-identical to the script that is submitted.

Every path is absolute.  The runner, input, run directory and log paths are
embedded with ``shlex.quote``; manifest text is never concatenated into a shell
command.  The generated scripts are also refused if they contain a path that
does not exist yet (the submitter creates the run directory first).
"""
from __future__ import annotations

import hashlib
import re
import shlex
from pathlib import Path

PHASE = 25
JOB_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
GROUP_RE = re.compile(r"^[A-Za-z0-9_]+$")
MEM_RE = re.compile(r"^\d+[MG]$")
WALL_RE = re.compile(r"^\d{1,3}:\d{2}:\d{2}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
RUNNER_REL = "scripts/run_phase25_one.sh"
STALE_SUFFIXES = (".out", ".exit_code", ".resources", ".jobmeta.json",
                  "-pos-1.xyz", "-1.restart", "-RESTART.wfn", ".rss_samples",
                  ".stderr", ".time", ".log", ".err")


class ScriptError(Exception):
    """Caller error; never a scientific verdict."""


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def stale_artifacts(run_dir: Path, project: str) -> list:
    """Every artefact the runner would produce, matched by the real PROJECT."""
    run_dir = Path(run_dir)
    if not run_dir.exists():
        return []
    found = []
    for suffix in STALE_SUFFIXES:
        candidate = run_dir / f"{project}{suffix}"
        if candidate.exists():
            found.append(candidate.name)
    for pattern in (f"{project}-*.restart*", f"{project}-*.wfn*",
                    f"{project}-*.bak*"):
        for candidate in sorted(run_dir.glob(pattern)):
            if candidate.name not in found:
                found.append(candidate.name)
    return found


def _require_absolute(path: Path, label: str,
                      require_exists: bool = False) -> str:
    path = Path(path)
    if not path.is_absolute():
        raise ScriptError(f"{label} must be absolute: {path}")
    if require_exists and not path.exists():
        raise ScriptError(f"{label} does not exist: {path}")
    return str(path)


def _env_line(key: str, value: str) -> str:
    return f"export {key}={shlex.quote(str(value))}\n"


def render_slurm_script(row: dict, *, bundle: Path, runner: Path,
                        run_dir: Path, input_path: Path) -> str:
    bundle = Path(bundle)
    runner_s = _require_absolute(runner, "runner")
    run_dir_s = _require_absolute(run_dir, "run_dir")
    input_s = _require_absolute(input_path, "input")
    if not str(Path(run_dir_s)).startswith(str(bundle.resolve())):
        raise ScriptError(f"run_dir escapes the bundle: {run_dir_s}")
    script = (
        "#!/usr/bin/env bash\n"
        f"#SBATCH --job-name={row['phase_job']}\n"
        "#SBATCH --nodes=1\n"
        "#SBATCH --ntasks=1\n"
        f"#SBATCH --cpus-per-task={int(row['omp_threads'])}\n"
        f"#SBATCH --mem={row['mem_request']}\n"
        f"#SBATCH --time={row['max_walltime']}\n"
        f"#SBATCH --chdir={run_dir_s}\n"
        f"#SBATCH --output={run_dir_s}/slurm-%j.log\n"
        f"#SBATCH --error={run_dir_s}/slurm-%j.err\n"
        "set -uo pipefail\n"
        + _env_line("PHASE25_JOB_ID", row["job_id"])
        + _env_line("PHASE25_JOB_GROUP", row["job_group"])
        + _env_line("PHASE25_SCHEDULER", "slurm")
        + _env_line("PHASE25_RUN_DIR", run_dir_s)
        + _env_line("PHASE25_INPUT", input_s)
        + _env_line("PHASE25_INPUT_SHA", row["input_sha256"])
        + _env_line("PHASE25_OMP_THREADS", int(row["omp_threads"]))
        + f"exec bash {shlex.quote(runner_s)} \"$PHASE25_JOB_ID\" "
          "\"$PHASE25_INPUT\" \"$PHASE25_INPUT_SHA\" \"$PHASE25_OMP_THREADS\"\n"
    )
    return script


def pbs_variables(row: dict) -> str:
    """``qsub -v`` payload: scalar values only, never a path with spaces."""
    fields = {
        "PHASE25_JOB_ID": row["job_id"],
        "PHASE25_JOB_GROUP": row["job_group"],
        "PHASE25_SCHEDULER": "pbs",
        "PHASE25_INPUT_SHA": row["input_sha256"],
        "PHASE25_OMP_THREADS": str(int(row["omp_threads"])),
    }
    for key, value in fields.items():
        if not value or any(ch in value for ch in (",", " ", "\t", "\n")):
            raise ScriptError(f"PBS -v value is not a safe scalar: {key}={value!r}")
    return ",".join(f"{key}={value}" for key, value in fields.items())


def render_pbs_script(row: dict, *, bundle: Path, runner: Path,
                      run_dir: Path, input_path: Path) -> str:
    bundle = Path(bundle)
    runner_s = _require_absolute(runner, "runner")
    run_dir_s = _require_absolute(run_dir, "run_dir")
    input_s = _require_absolute(input_path, "input")
    if not str(Path(run_dir_s)).startswith(str(bundle.resolve())):
        raise ScriptError(f"run_dir escapes the bundle: {run_dir_s}")
    pbs_variables(row)  # validate before writing the script
    return (
        "#!/usr/bin/env bash\n"
        f"#PBS -N {row['phase_job']}\n"
        "#PBS -j oe\n"
        f"#PBS -o {run_dir_s}/pbs.log\n"
        f"#PBS -l nodes=1:ppn={int(row['omp_threads'])}\n"
        f"#PBS -l mem={row['mem_request']}\n"
        f"#PBS -l walltime={row['max_walltime']}\n"
        "set -uo pipefail\n"
        f"# PBS_O_WORKDIR is validated but never relied on for the run directory.\n"
        "if [ -n \"${PBS_O_WORKDIR:-}\" ] && [ ! -d \"$PBS_O_WORKDIR\" ]; then\n"
        "  echo \"PBS_O_WORKDIR does not exist: $PBS_O_WORKDIR\" >&2; exit 2\n"
        "fi\n"
        f"cd {shlex.quote(run_dir_s)}\n"
        + _env_line("PHASE25_JOB_ID", row["job_id"])
        + _env_line("PHASE25_JOB_GROUP", row["job_group"])
        + _env_line("PHASE25_SCHEDULER", "pbs")
        + _env_line("PHASE25_RUN_DIR", run_dir_s)
        + _env_line("PHASE25_INPUT", input_s)
        + _env_line("PHASE25_INPUT_SHA", row["input_sha256"])
        + _env_line("PHASE25_OMP_THREADS", int(row["omp_threads"]))
        + f"exec bash {shlex.quote(runner_s)} \"$PHASE25_JOB_ID\" "
          "\"$PHASE25_INPUT\" \"$PHASE25_INPUT_SHA\" \"$PHASE25_OMP_THREADS\"\n"
    )


def slurm_argv(script: Path) -> list:
    return ["sbatch", "--parsable", str(Path(script))]


def pbs_argv(row: dict, script: Path, run_dir: Path) -> list:
    return ["qsub", "-N", row["phase_job"], "-d", str(Path(run_dir)),
            "-l", f"nodes=1:ppn={int(row['omp_threads'])}",
            "-l", f"mem={row['mem_request']}",
            "-l", f"walltime={row['max_walltime']}",
            "-v", pbs_variables(row), str(Path(script))]


def render(row: dict, scheduler: str, *, bundle: Path, runner: Path,
           run_dir: Path, input_path: Path) -> tuple:
    if scheduler == "slurm":
        return render_slurm_script(row, bundle=bundle, runner=runner,
                                   run_dir=run_dir, input_path=input_path), \
            slurm_argv(Path(row["_script_path"]))
    if scheduler == "pbs":
        return render_pbs_script(row, bundle=bundle, runner=runner,
                                 run_dir=run_dir, input_path=input_path), \
            pbs_argv(row, Path(row["_script_path"]), run_dir)
    raise ScriptError(f"unknown scheduler {scheduler!r}")


def parse_job_id(scheduler: str, stdout: str) -> str:
    text = (stdout or "").strip().splitlines()
    if not text:
        raise ScriptError("scheduler returned no job id")
    token = text[-1].strip()
    if scheduler == "slurm":
        value = token.split(";")[0].strip()
        if not value.isdigit():
            raise ScriptError(f"unexpected sbatch output: {token!r}")
        return value
    if scheduler == "pbs":
        value = token.split()[0].strip()
        if not re.match(r"^\d+(?:[._][A-Za-z0-9_.-]+)?$", value):
            raise ScriptError(f"unexpected qsub output: {token!r}")
        return value
    raise ScriptError(f"unknown scheduler {scheduler!r}")


def script_self_check(script: str, *, bundle: Path, runner: Path,
                      input_path: Path, run_dir: Path) -> list:
    """Static assertions on a rendered script before it may be submitted."""
    problems = []
    bundle_s = str(Path(bundle).resolve())
    for label, value in (("runner", str(Path(runner).resolve())),
                         ("input", str(Path(input_path).resolve())),
                         ("run_dir", str(Path(run_dir).resolve()))):
        if value not in script:
            problems.append(f"SCRIPT_MISSING_ABSOLUTE_{label.upper()}")
    if not str(Path(run_dir).resolve()).startswith(bundle_s):
        problems.append("SCRIPT_RUN_DIR_ESCAPES_BUNDLE")
    if "--wrap" in script:
        problems.append("SCRIPT_USES_WRAP")
    for key in ("PHASE25_JOB_ID", "PHASE25_JOB_GROUP", "PHASE25_SCHEDULER",
                "PHASE25_RUN_DIR", "PHASE25_INPUT", "PHASE25_INPUT_SHA",
                "PHASE25_OMP_THREADS"):
        if key not in script:
            problems.append(f"SCRIPT_ENV_MISSING:{key}")
    if not Path(runner).exists():
        problems.append("RUNNER_MISSING")
    if not Path(input_path).exists():
        problems.append("INPUT_MISSING")
    if not Path(run_dir).exists():
        problems.append("RUN_DIR_MISSING")
    return problems
