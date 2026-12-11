"""Synthetic Phase 26 fixtures.

Every generated file starts with ``SYNTHETIC_TEST_ONLY``.  Nothing here is a QM
result, a target-cluster record or a scientific input.  The 46-atom element
order is read from the real reference geometry; coordinates and forces are
synthetic.

The fixtures deliberately use ``PROJECT != input basename`` for every run.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import phase24_fixtures as p24fx
import phase24_upa_geometry as p24geo
import phase26_final_frame as frame
import phase26_fingerprint as fp
import phase26_project_artifacts as artifacts

SYNTHETIC = "SYNTHETIC_TEST_ONLY"
BINARY_SHA = p24fx.BINARY_SHA
DATA_SHAS = p24fx.DATA_SHAS
CLUSTER = "slurm:synthetic-cluster"
VERSION = "2026.2"
REVISION = "7bdc449"
JOB_ID = "424242"


def write_json(path: Path, payload: dict) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
                    encoding="utf-8")
    return path


def preflight(path: Path, *, job_id: str = JOB_ID, scheduler: str = "slurm",
              cluster: str = CLUSTER, status: str = "PASS",
              job_bound: bool = True, version: str = VERSION,
              binary_sha: str = BINARY_SHA, data_shas: dict | None = None) -> Path:
    payload = {
        "kind": "phase26_preflight", "phase": 26,
        "schema_version": "phase26-preflight-v1",
        "generated_utc": "2026-12-11T00:00:00Z",
        "collector_sha256": "c" * 64,
        "hostname": "compute-01", "workdir": str(Path(path).parent),
        "scheduler": scheduler if job_bound else "",
        "scheduler_job_id": job_id if job_bound else "",
        "cluster_identity": cluster if job_bound else "",
        "account": "synthetic", "partition": "debug",
        "allocated_cpus": "8", "allocated_memory": "24000",
        "walltime": "48:00:00", "omp_threads": "8", "cpu_count": 8,
        "binary_path": "/opt/cp2k.psmp", "binary_sha256": binary_sha,
        "cp2k_version": version, "source_revision": REVISION,
        "cp2kflags": "-D__parallel", "data_dir": "/opt/data",
        "data_files": dict(data_shas or DATA_SHAS),
        "job_bound": job_bound,
        "trust": "SCHEDULER_JOB_BOUND" if job_bound else "UNBOUND_LOCAL_RECORD",
        "status": status if job_bound else "FAIL",
        "scope": "TARGET_CLUSTER" if status == "PASS" and job_bound else "UNVERIFIED",
        "reasons": [] if status == "PASS" and job_bound else ["SYNTHETIC_UNBOUND"],
        "evidence_level": ("SCHEDULER_JOB_BOUND_BUILD_RECORD" if job_bound
                           else "INCOMPLETE_PREFLIGHT"),
    }
    return write_json(path, payload)


def fingerprint(path: Path, *, job_id: str = JOB_ID, status: str = "FROZEN",
                **target_overrides) -> Path:
    target = {
        "cluster_identity": CLUSTER, "scheduler": "slurm", "partition": "debug",
        "account": "synthetic", "cp2k_version": VERSION,
        "source_revision": REVISION, "cp2kflags": "-D__parallel",
        "binary_path": "/opt/cp2k.psmp", "binary_sha256": BINARY_SHA,
        "data_dir": "/opt/data", "data_files": dict(DATA_SHAS),
        "smoke_job_id": job_id, "smoke_preflight_job_id": job_id,
        "preflight_sha256": "a" * 64, "smoke_hostname": "compute-01",
    }
    target.update(target_overrides)
    payload = {
        "kind": fp.KIND, "phase": 26, "schema_version": fp.SCHEMA,
        "generated_utc": "2026-12-11T00:00:00Z", "status": status,
        "problems": [] if status == "FROZEN" else ["SYNTHETIC"],
        "target": target, "smoke_qc_sha256": "b" * 64, "local_reference": {},
    }
    return write_json(path, payload)


def resources(path: Path, *, run_dir: Path, project: str, inp: Path, out: Path,
              job_id: str = JOB_ID, preflight_path: Path | None = None,
              scheduler: str = "slurm", cluster: str = CLUSTER,
              version: str = VERSION, revision: str = REVISION,
              binary_sha: str = BINARY_SHA, data_shas: dict | None = None,
              exit_code: int = 0, trajectory: str = "NONE",
              wfn: str = "NONE", restart: str = "NONE",
              final_xyz: str = "NONE", input_wfn: str = "NONE",
              output_wfn: str = "NONE", wfn_fallback: str = "NO",
              accounting: bool = True) -> Path:
    data_shas = data_shas or DATA_SHAS

    def fsha(value: str) -> str:
        if value == "NONE":
            return "NONE"
        path_obj = Path(value)
        return p24geo.sha(path_obj) if path_obj.exists() else "NONE"

    run_dir = Path(run_dir)
    base = Path(inp).stem
    accounting_path = "NONE"
    accounting_sha = "NONE"
    if accounting:
        acct = run_dir / f"{base}.sacct.txt"
        acct.write_text(f"{SYNTHETIC} sacct MaxRSS Elapsed State\n"
                        "424242|1200M|01:00:00|COMPLETED\n", encoding="utf-8")
        accounting_path = str(acct)
        accounting_sha = p24geo.sha(acct)
    fields = {
        "runner": "phase26_run_one.sh", "phase": "26", "job_id": job_id,
        "phase26_job_id": f"job_{project}", "job_group": "synthetic",
        "project": project, "run_dir": str(run_dir),
        "hostname": "compute-01", "cluster_identity": cluster,
        "scheduler": scheduler,
        "preflight_path": str(preflight_path) if preflight_path else "NONE",
        "preflight_sha256": (p24geo.sha(preflight_path) if preflight_path
                             and Path(preflight_path).exists() else "NONE"),
        "cp2k_version": version, "cp2k_source_revision": revision,
        "cp2kflags": "-D__parallel", "binary_path": "/opt/cp2k.psmp",
        "binary_sha256": binary_sha, "CP2K_DATA_DIR": "/opt/data",
        "input_file": f"{base}.inp", "input_sha256": p24geo.sha(inp),
        "output_file": f"{base}.out", "output_sha256": p24geo.sha(out),
        "stderr_file": f"{base}.stderr", "stderr_sha256": "NONE",
        "started_utc": "2026-12-11T00:00:00Z",
        "finished_utc": "2026-12-11T01:00:00Z", "wall_seconds": "3600",
        "peak_rss_mb": "1200", "peak_rss_source": "SLURM_SACCT_MAXRSS",
        "peak_rss_upper_bound_mb": "RSS_UNAVAILABLE", "launcher_rss_mb": "40",
        "scheduler_accounting_path": accounting_path,
        "scheduler_accounting_sha256": accounting_sha,
        "OMP_NUM_THREADS": "8", "allocated_tasks": "1", "cpus_per_task": "8",
        "allocated_cpus": "8", "total_allocated_cpus": "8",
        "allocated_memory": "24G", "walltime_limit": "48:00:00",
        "scf_converged_blocks": "3", "scf_not_converged_blocks": "0",
        "exit_code": str(exit_code), "scheduler_state": "PROCESS_COMPLETED",
        "scientific_state": "GEO_OPT_COMPLETED",
        "wfn_restart_fell_back_to_atomic": wfn_fallback,
        "input_wfn_path": input_wfn, "input_wfn_sha256": fsha(input_wfn),
        "output_wfn_path": output_wfn, "output_wfn_sha256": fsha(output_wfn),
        "restart_sha256": fsha(restart), "trajectory_path": trajectory,
        "trajectory_sha256": fsha(trajectory),
        "final_xyz_path": final_xyz, "final_xyz_sha256": fsha(final_xyz),
        "final_xyz_n_frames": "1", "final_xyz_max_delta_A": "0",
    }
    for name in DATA_SHAS:
        fields[f"data_{name.replace('.', '_')}_sha256"] = data_shas.get(name, "")
    Path(path).write_text("".join(f"{k}={v}\n" for k, v in fields.items()),
                          encoding="utf-8", newline="\n")
    return Path(path)


def run_dir_for(root: Path, name: str, project: str, basename: str) -> tuple:
    run_dir = Path(root) / name
    run_dir.mkdir(parents=True, exist_ok=True)
    base = artifacts.input_basename(Path(basename))
    paths = artifacts.artifact_paths(run_dir, project, base)
    return run_dir, paths


def smoke_run(root: Path, *, project: str = "phase26_smoke_water_dimer",
              basename: str = "smoke_water_dimer_energy_force.inp",
              job_id: str = JOB_ID) -> dict:
    run_dir, paths = run_dir_for(root, "smoke", project, basename)
    atoms = list(p24fx.WATER_DIMER)
    inp = p24fx.write_input(Path(paths["input"]), atoms, run_type="ENERGY_FORCE",
                            project=project, forces=True)
    out = Path(paths["output"])
    out.write_text(p24fx.energy_force_out(atoms), encoding="utf-8", newline="\n")
    Path(paths["exit_code"]).write_text("0\n", encoding="utf-8")
    pf = preflight(run_dir / "preflight.json", job_id=job_id)
    resources(Path(paths["resources"]), run_dir=run_dir, project=project, inp=inp,
              out=out, job_id=job_id, preflight_path=pf)
    return {"dir": run_dir, "input": inp, "output": out, "preflight": pf,
            "resources": Path(paths["resources"]),
            "exit_code": Path(paths["exit_code"]), "paths": paths,
            "project": project}


def force_run(root: Path, *, project: str, basename: str, cutoff: float,
              job_id: str, forces=None) -> dict:
    run_dir, paths = run_dir_for(root, f"force{int(cutoff)}", project, basename)
    atoms = p24fx.atoms46()
    inp = p24fx.write_input(Path(paths["input"]), atoms, cutoff=cutoff,
                            run_type="ENERGY_FORCE", project=project, forces=True)
    if forces is None:
        forces = [(2e-5 * (i + 1), -3e-5 * (i + 1), 5e-6 * (i + 1))
                  for i in range(len(atoms))]
    out = Path(paths["output"])
    out.write_text(p24fx.energy_force_out(atoms, forces=forces),
                   encoding="utf-8", newline="\n")
    Path(paths["exit_code"]).write_text("0\n", encoding="utf-8")
    pf = preflight(run_dir / "preflight.json", job_id=job_id)
    resources(Path(paths["resources"]), run_dir=run_dir, project=project, inp=inp,
              out=out, job_id=job_id, preflight_path=pf)
    return {"dir": run_dir, "input": inp, "output": out, "preflight": pf,
            "resources": Path(paths["resources"]), "paths": paths,
            "project": project, "cutoff": cutoff, "job_ids": job_id}


def screen_run(root: Path, *, label: str, project: str, basename: str,
               cutoff: float, reduction: float, job_id: str) -> dict:
    run_dir, paths = run_dir_for(root, f"screen_{label}", project, basename)
    atoms = p24fx.atoms46()
    inp = p24fx.write_input(Path(paths["input"]), atoms, cutoff=cutoff,
                            run_type="GEO_OPT", project=project, max_iter=20,
                            optimizer="BFGS")
    out = Path(paths["output"])
    lines = []
    for step, factor in enumerate((1.0, 0.9, 0.8, 1.0 - reduction)):
        lines.append(f" OPT| Step number {step}")
        lines.append(f" OPT| Total energy [hartree] {-255.6 - step * 1e-4:.10f}")
        lines += p24fx._crit_lines(0.02, 0.01, 0.01 * factor, 0.006 * factor, True)
        lines.append("")
    lines += [" *** SCF run converged in     3 steps ***",
              " MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED", " PROGRAM ENDED AT"]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    frames = [p24fx.atoms46(delta=0.001 * k) for k in range(4)]
    p24fx.write_trajectory(Path(paths["trajectory"]), frames)
    p24fx.write_restart(Path(paths["restart"]), frames[-1])
    Path(paths["wfn"]).write_bytes(
        f"{SYNTHETIC} {label} wfn\n".encode())
    Path(paths["exit_code"]).write_text("0\n", encoding="utf-8")
    final = Path(paths["final_xyz"])
    frame.extract(Path(paths["trajectory"]), final)
    pf = preflight(run_dir / "preflight.json", job_id=job_id)
    resources(Path(paths["resources"]), run_dir=run_dir, project=project, inp=inp,
              out=out, job_id=job_id, preflight_path=pf,
              trajectory=paths["trajectory"], wfn=paths["wfn"],
              restart=paths["restart"], final_xyz=paths["final_xyz"],
              output_wfn=paths["wfn"])
    return {"label": label, "job_id": job_id, "project": project,
            "run_dir": run_dir, "input": inp, "output": out, "paths": paths,
            "resources": Path(paths["resources"]), "preflight": pf,
            "final_xyz": final, "wfn": Path(paths["wfn"]),
            "trajectory": Path(paths["trajectory"])}


def screen_scene(root: Path, *, reductions=None) -> dict:
    """Four synthetic screen runs -> analysis -> phase26_screen_qc."""
    import json as _json

    import phase26_screen_qc as screen_qc
    import phase26_upa_screen_analyze as analyzer

    root = Path(root)
    reductions = reductions or {"A": 0.40, "B": 0.20, "C": 0.10, "D": 0.05}
    fpp = fingerprint(root / "fingerprint.json")
    runs = []
    for label in ("A", "B", "C", "D"):
        job = f"upa_neutral_c1_screen_{label}"
        runs.append(screen_run(
            root, label=label, project=f"phase26_{job}",
            basename=f"{job}.inp", cutoff=300.0,
            reduction=reductions[label], job_id=f"7100{ord(label)}"))
    plan = screen_plan(root, runs)
    fingerprint_payload = fp.load(fpp)
    analysis = analyzer.analyze_plan(plan,
                                     target_fingerprint=fingerprint_payload,
                                     write_final=True)
    analysis["fingerprint"] = {"path": artifacts.rel(fpp),
                               "sha256": p24geo.sha(fpp),
                               "flat": fp.flat(fingerprint_payload)}
    analysis_path = root / "optimizer_screen_analysis.json"
    analysis_path.write_text(_json.dumps(analysis, indent=2, ensure_ascii=True)
                             + "\n", encoding="utf-8")
    qc_path = root / "screen_qc.json"
    qc = screen_qc.build(analysis_path, fingerprint_path=fpp, out=qc_path)
    return {"root": root, "fingerprint": fpp, "runs": runs, "plan": plan,
            "analysis": analysis, "analysis_path": analysis_path,
            "qc": qc, "qc_path": qc_path}


def screen_plan(root: Path, runs: list, *, cutoff: float = 300.0) -> Path:
    rows = []
    for run in runs:
        rows.append({
            "job_id": f"upa_neutral_c1_screen_{run['label']}",
            "label": run["label"],
            "optimizer": "BFGS" if run["label"] != "D" else "LBFGS",
            "trust_radius_A": {"A": "", "B": "0.1", "C": "0.05", "D": ""}[run["label"]],
            "max_iter": 20, "cutoff_Ry": cutoff, "rel_cutoff_Ry": 80,
            "box_A": 30, "charge": 0, "multiplicity": 1, "n_atoms": 46,
            "project": run["project"], "run_dir": artifacts.rel(run["run_dir"]),
            "input": artifacts.rel(run["input"]),
            "input_sha256": p24geo.sha(run["input"]),
            "status": "WAIT_SCREEN_RUN",
        })
    path = Path(root) / "screening_plan.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return path


def wfn_scene(root: Path, *, selected: dict, next_project: str,
              next_basename: str, fallback: bool = False,
              converged: bool = True, exit_code: int = 0,
              job_id: str = "500001") -> dict:
    stage_dir, paths = run_dir_for(root, "stage", next_project, next_basename,
                                   )
    atoms = frame.read_single_frame(Path(selected["final_xyz"]["path"]))["atoms"]
    inp = p24fx.write_input(Path(paths["input"]), atoms, cutoff=300.0,
                            run_type="GEO_OPT", project=next_project,
                            scf_guess="RESTART", max_iter=5)
    out = Path(paths["output"])
    banner = "ATOMIC" if fallback else "RESTART"
    lines = [f"# {SYNTHETIC} stage output",
             f" SCF PARAMETERS         Density guess:                                   {banner}"]
    if fallback:
        lines += [" *** WARNING: User requested to restart the calculation ***",
                  " Calculation continues using ATOMIC GUESS"]
    lines.append(" *** SCF run converged in     1 steps ***" if converged
                 else " *** SCF run NOT converged ***")
    lines.append(" PROGRAM ENDED AT")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    Path(paths["exit_code"]).write_text(f"{exit_code}\n", encoding="utf-8")
    output_wfn = Path(paths["wfn"])
    output_wfn.write_bytes(f"{SYNTHETIC} updated output wfn\n".encode())
    input_archive = Path(paths["input_wfn_archive"])
    input_archive.write_bytes(Path(selected["wfn"]["path"]).read_bytes())
    p24fx.write_trajectory(Path(paths["trajectory"]),
                           [atoms, p24fx.atoms46(delta=0.0001)])
    p24fx.write_restart(Path(paths["restart"]), atoms)
    final = Path(paths["final_xyz"])
    frame.extract(Path(paths["trajectory"]), final)
    pf = preflight(stage_dir / "preflight.json", job_id=job_id)
    resources(Path(paths["resources"]), run_dir=stage_dir, project=next_project,
              inp=inp, out=out, job_id=job_id, preflight_path=pf,
              input_wfn=str(input_archive), output_wfn=str(output_wfn),
              trajectory=paths["trajectory"], wfn=paths["wfn"],
              restart=paths["restart"], final_xyz=paths["final_xyz"],
              exit_code=exit_code,
              wfn_fallback="YES" if fallback else "NO")
    copied = input_archive
    return {"dir": stage_dir, "paths": paths, "input": inp, "output": out,
            "resources": Path(paths["resources"]), "preflight": pf,
            "exit_code": Path(paths["exit_code"]),
            "source_wfn": Path(selected["wfn"]["path"]),
            "copied_wfn": copied, "output_wfn": output_wfn,
            "final_xyz": final, "next_project": next_project,
            "job_id": job_id}
