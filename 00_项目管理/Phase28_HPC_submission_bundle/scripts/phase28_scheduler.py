#!/usr/bin/env python
"""Phase 26 scheduler renderer, state classifier and accounting reader.

The renderer stays argv-only: the submitter never builds a shell command from
manifest text.  ``#SBATCH`` / ``#PBS`` directive paths cannot be quoted by the
scheduler, so a bundle path containing whitespace is **refused** instead of
being silently mis-parsed.

State handling is deliberately conservative:

* every documented Slurm and PBS state is mapped explicitly;
* an unrecognised state is ``SCHEDULER_STATE_UNKNOWN`` and is never counted as
  inactive;
* a job that vanished from the active queue is not assumed to have failed: the
  accounting/history query decides between ``COMPLETED``, ``FAILED`` and
  ``UNKNOWN``.
"""
from __future__ import annotations

import hashlib
import re
import shlex
from pathlib import Path

PHASE = 28
JOB_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
GROUP_RE = re.compile(r"^[A-Za-z0-9_]+$")
MEM_RE = re.compile(r"^\d+[MG]$")
WALL_RE = re.compile(r"^\d{1,3}:\d{2}:\d{2}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
RUNNER_REL = "scripts/run_phase28_one.sh"
STALE_SUFFIXES = (".out", ".exit_code", ".resources", ".jobmeta.json",
                  "-pos-1.xyz", "-1.restart", "-RESTART.wfn", ".rss_samples",
                  ".rss_launcher", ".rss_group", ".stderr", ".time", ".log",
                  ".err", ".sacct.txt", ".qstat.txt", "-final.xyz",
                  ".operational_failure.json", ".final_frame.json")

# Slurm job states (squeue %T and sacct State without the ``CANCELLED by`` tail).
SLURM_ACTIVE = {"PENDING", "RUNNING", "COMPLETING", "CONFIGURING", "SUSPENDED",
                "REQUEUED", "RESIZING", "REQUEUED_HELD", "STAGE_OUT", "SIGNALING"}
SLURM_FINISHED = {"COMPLETED", "FAILED", "CANCELLED", "TIMEOUT", "OUT_OF_MEMORY",
                  "NODE_FAIL", "PREEMPTED", "BOOT_FAIL", "DEADLINE",
                  "SPECIAL_EXIT", "REVOKED"}
# PBS (OpenPBS / PBS Professional / Torque) single-letter states.
PBS_ACTIVE = {"Q", "R", "H", "W", "T", "S", "M", "B", "E", "U"}
PBS_FINISHED = {"C", "F", "X"}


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


def _require_absolute(path: Path, label: str, *, require_exists: bool = False) -> str:
    path = Path(path)
    if not path.is_absolute():
        raise ScriptError(f"{label} must be absolute: {path}")
    text = str(path)
    if any(ch in text for ch in ("\n", "\r", "\t")):
        raise ScriptError(f"{label} contains control characters")
    if require_exists and not path.exists():
        raise ScriptError(f"{label} does not exist: {path}")
    return text


def _require_no_space(path_text: str, label: str) -> None:
    if " " in path_text:
        raise ScriptError(f"{label} contains a space; scheduler directive paths "
                          f"cannot be quoted: {path_text}")


def _env_line(key: str, value: str) -> str:
    return f"export {key}={shlex.quote(str(value))}\n"


def render_slurm_script(row: dict, *, bundle: Path, runner: Path,
                        run_dir: Path, input_path: Path) -> str:
    bundle = Path(bundle).resolve()
    runner_s = _require_absolute(runner, "runner")
    run_dir_s = _require_absolute(run_dir, "run_dir")
    input_s = _require_absolute(input_path, "input")
    for label, value in (("runner", runner_s), ("run_dir", run_dir_s),
                         ("input", input_s)):
        _require_no_space(value, label)
    if not str(Path(run_dir_s)).startswith(str(bundle)):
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
        + _env_line("PHASE28_JOB_ID", row["job_id"])
        + _env_line("PHASE28_JOB_GROUP", row["job_group"])
        + _env_line("PHASE28_SCHEDULER", "slurm")
        + _env_line("PHASE28_RUN_DIR", run_dir_s)
        + _env_line("PHASE28_INPUT", input_s)
        + _env_line("PHASE28_INPUT_SHA", row["input_sha256"])
        + _env_line("PHASE28_OMP_THREADS", int(row["omp_threads"]))
        + _env_line("PHASE28_INPUT_WFN", row.get("input_wfn", "") or "")
        + _env_line("PHASE28_INPUT_WFN_SHA", row.get("input_wfn_sha256", "") or "")
        + f"exec bash {shlex.quote(runner_s)} \"$PHASE28_JOB_ID\" "
          "\"$PHASE28_INPUT\" \"$PHASE28_INPUT_SHA\" \"$PHASE28_OMP_THREADS\"\n"
    )
    return script


def pbs_variables(row: dict) -> str:
    fields = {
        "PHASE28_JOB_ID": row["job_id"],
        "PHASE28_JOB_GROUP": row["job_group"],
        "PHASE28_SCHEDULER": "pbs",
        "PHASE28_INPUT_SHA": row["input_sha256"],
        "PHASE28_OMP_THREADS": str(int(row["omp_threads"])),
    }
    for key, value in fields.items():
        if not value or any(ch in value for ch in (",", " ", "\t", "\n")):
            raise ScriptError(f"PBS -v value is not a safe scalar: {key}={value!r}")
    return ",".join(f"{key}={value}" for key, value in fields.items())


def render_pbs_script(row: dict, *, bundle: Path, runner: Path,
                      run_dir: Path, input_path: Path) -> str:
    bundle = Path(bundle).resolve()
    runner_s = _require_absolute(runner, "runner")
    run_dir_s = _require_absolute(run_dir, "run_dir")
    input_s = _require_absolute(input_path, "input")
    for label, value in (("runner", runner_s), ("run_dir", run_dir_s),
                         ("input", input_s)):
        _require_no_space(value, label)
    if not str(Path(run_dir_s)).startswith(str(bundle)):
        raise ScriptError(f"run_dir escapes the bundle: {run_dir_s}")
    pbs_variables(row)
    return (
        "#!/usr/bin/env bash\n"
        f"#PBS -N {row['phase_job']}\n"
        "#PBS -j oe\n"
        f"#PBS -o {run_dir_s}/pbs.log\n"
        f"#PBS -l nodes=1:ppn={int(row['omp_threads'])}\n"
        f"#PBS -l mem={row['mem_request']}\n"
        f"#PBS -l walltime={row['max_walltime']}\n"
        "set -uo pipefail\n"
        "# PBS_O_WORKDIR is validated but never relied on for the run directory.\n"
        "if [ -n \"${PBS_O_WORKDIR:-}\" ] && [ ! -d \"$PBS_O_WORKDIR\" ]; then\n"
        "  echo \"PBS_O_WORKDIR does not exist: $PBS_O_WORKDIR\" >&2; exit 2\n"
        "fi\n"
        f"cd {shlex.quote(run_dir_s)}\n"
        + _env_line("PHASE28_JOB_ID", row["job_id"])
        + _env_line("PHASE28_JOB_GROUP", row["job_group"])
        + _env_line("PHASE28_SCHEDULER", "pbs")
        + _env_line("PHASE28_RUN_DIR", run_dir_s)
        + _env_line("PHASE28_INPUT", input_s)
        + _env_line("PHASE28_INPUT_SHA", row["input_sha256"])
        + _env_line("PHASE28_OMP_THREADS", int(row["omp_threads"]))
        + _env_line("PHASE28_INPUT_WFN", row.get("input_wfn", "") or "")
        + _env_line("PHASE28_INPUT_WFN_SHA", row.get("input_wfn_sha256", "") or "")
        + f"exec bash {shlex.quote(runner_s)} \"$PHASE28_JOB_ID\" "
          "\"$PHASE28_INPUT\" \"$PHASE28_INPUT_SHA\" \"$PHASE28_OMP_THREADS\"\n"
    )


def slurm_argv(script: Path) -> list:
    return ["sbatch", "--parsable", str(Path(script))]


def pbs_argv(row: dict, script: Path, run_dir: Path) -> list:
    return ["qsub", "-N", row["phase_job"], "-d", str(Path(run_dir)),
            "-l", f"nodes=1:ppn={int(row['omp_threads'])}",
            "-l", f"mem={row['mem_request']}",
            "-l", f"walltime={row['max_walltime']}",
            "-v", pbs_variables(row), str(Path(script))]


def parse_job_id(scheduler: str, stdout: str) -> str:
    lines = [line for line in (stdout or "").splitlines() if line.strip()]
    if not lines:
        raise ScriptError("scheduler returned no job id")
    token = lines[-1].strip()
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


# --------------------------------------------------------------------------
# state classification
# --------------------------------------------------------------------------
def classify_slurm(state: str) -> str:
    value = (state or "").strip().upper()
    value = value.split()[0] if value else ""
    if value in SLURM_ACTIVE:
        return "ACTIVE"
    if value in SLURM_FINISHED:
        return "COMPLETED" if value == "COMPLETED" else "FINISHED"
    return "UNKNOWN"


def classify_pbs(state: str) -> str:
    value = (state or "").strip().upper()
    if value.startswith("C"):
        value = "C"
    if value in PBS_ACTIVE:
        return "ACTIVE"
    if value in PBS_FINISHED:
        return "COMPLETED" if value == "C" else "FINISHED"
    return "UNKNOWN"


def classify(scheduler: str, state: str) -> str:
    if scheduler == "slurm":
        return classify_slurm(state)
    if scheduler == "pbs":
        return classify_pbs(state)
    return "UNKNOWN"


def parse_squeue(text: str) -> list:
    jobs = []
    for line in (text or "").splitlines():
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 3 and parts[0]:
            jobs.append({"id": parts[0], "name": parts[1], "state": parts[2],
                         "class": classify_slurm(parts[2])})
    return jobs


def parse_sacct(text: str) -> list:
    jobs = []
    for line in (text or "").splitlines():
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 2 or not parts[0]:
            continue
        job_id = parts[0].split(".")[0].split("+")[0]
        raw = parts[1] if len(parts) > 1 else ""
        state = raw.split()[0] if raw else ""
        if not state:
            continue
        jobs.append({"id": job_id, "state": state,
                     "class": classify_slurm(state),
                     "raw": "|".join(parts)})
    return jobs


def parse_qstat(text: str) -> list:
    """Parse both PBS list output and ``qstat -f`` blocks.

    List output (Torque/OpenPBS/PBS Pro)::

        jobid  user  queue  name  state  ...

    ``-f`` blocks contain ``Job Id:`` and ``job_state = X`` lines.
    """
    jobs, current = [], None
    for line in (text or "").splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("job id:") and "=" in stripped:
            if current:
                jobs.append(current)
            current = {"id": stripped.split(":", 1)[1].strip().split(".")[0],
                       "state": "", "raw": stripped}
            continue
        if current is not None and "=" in stripped:
            key, value = [p.strip() for p in stripped.split("=", 1)]
            if key.lower() in ("job_state", "job state"):
                current["state"] = value
            current["raw"] += " " + stripped
            continue
        parts = stripped.split()
        if len(parts) >= 5 and re.match(r"^\d+", parts[0]):
            state = parts[4]
            jobs.append({"id": parts[0].split(".")[0].split("[")[0],
                         "name": parts[3] if len(parts) > 3 else "",
                         "state": state, "class": classify_pbs(state),
                         "raw": stripped})
    if current:
        jobs.append(current)
    for job in jobs:
        job.setdefault("class", classify_pbs(job.get("state", "")))
    return jobs


def parse_qstat_accounting(text: str) -> dict:
    """Extract exit status and final state from ``qstat -x -f``."""
    fields = {}
    for line in (text or "").splitlines():
        if "=" in line:
            key, value = [p.strip() for p in line.split("=", 1)]
            fields[key.lower()] = value
    state = fields.get("job_state", "")
    exit_status = fields.get("exit_status", "")
    return {"job_state": state, "exit_status": exit_status,
            "class": classify_pbs(state) if state else "UNKNOWN",
            "resources_used_mem": fields.get("resources_used.mem", ""),
            "resources_used_walltime": fields.get("resources_used.walltime", "")}


def query_argv(scheduler: str, *, user: str | None = None) -> list:
    if scheduler == "slurm":
        return ["squeue", "--noheader", "--format=%i|%j|%T"] + (
            ["-u", user] if user else [])
    if scheduler == "pbs":
        return ["qstat"] + (["-u", user] if user else [])
    raise ScriptError(f"unknown scheduler {scheduler!r}")


def accounting_argv(scheduler: str, job_id: str) -> list:
    if scheduler == "slurm":
        return ["sacct", "-j", str(job_id), "--format=JobID,State,ExitCode,MaxRSS",
                "-P", "-n"]
    if scheduler == "pbs":
        return ["qstat", "-x", "-f", str(job_id)]
    raise ScriptError(f"unknown scheduler {scheduler!r}")


def states_from(text: str, scheduler: str) -> list:
    return parse_squeue(text) if scheduler == "slurm" else parse_qstat(text)


def active_count(jobs: list) -> int:
    return sum(1 for job in jobs if job.get("class") == "ACTIVE")


def unknown_jobs(jobs: list) -> list:
    return [job for job in jobs if job.get("class") == "UNKNOWN"]


def script_self_check(script: str, *, bundle: Path, runner: Path,
                      input_path: Path, run_dir: Path,
                      require_run_dir: bool = True) -> list:
    problems = []
    bundle_s = str(Path(bundle).resolve())
    for label, value in (("runner", str(Path(runner).resolve())),
                         ("input", str(Path(input_path).resolve())),
                         ("run_dir", str(Path(run_dir).resolve()))):
        if value not in script:
            problems.append(f"SCRIPT_MISSING_ABSOLUTE_{label.upper()}")
        if " " in value:
            problems.append(f"SCRIPT_PATH_HAS_SPACE_{label.upper()}")
    if not str(Path(run_dir).resolve()).startswith(bundle_s):
        problems.append("SCRIPT_RUN_DIR_ESCAPES_BUNDLE")
    if "--wrap" in script:
        problems.append("SCRIPT_USES_WRAP")
    for key in ("PHASE28_JOB_ID", "PHASE28_JOB_GROUP", "PHASE28_SCHEDULER",
                "PHASE28_RUN_DIR", "PHASE28_INPUT", "PHASE28_INPUT_SHA",
                "PHASE28_OMP_THREADS"):
        if key not in script:
            problems.append(f"SCRIPT_ENV_MISSING:{key}")
    if not Path(runner).exists():
        problems.append("RUNNER_MISSING")
    if not Path(input_path).exists():
        problems.append("INPUT_MISSING")
    if require_run_dir and not Path(run_dir).exists():
        problems.append("RUN_DIR_MISSING")
    return problems
