"""Synthetic Phase 25 fixtures.

Every generated file starts with ``SYNTHETIC_TEST_ONLY``.  Nothing here is a QM
result, a target-cluster record or a scientific input.  The 46-atom element order
is copied read-only from the real reference geometry; coordinates are synthetic.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import phase24_fixtures as p24fx
import phase24_upa_geometry as p24geo

SYNTHETIC = "SYNTHETIC_TEST_ONLY"
BINARY_SHA = p24fx.BINARY_SHA
DATA_SHAS = p24fx.DATA_SHAS
CLUSTER = "slurm:synthetic-cluster"
VERSION = "2026.2"
REVISION = "7bdc449"


def write_json(path: Path, payload: dict) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return path


def fingerprint(**overrides) -> dict:
    target = {
        "cluster_identity": CLUSTER, "scheduler": "slurm",
        "partition": "synthetic", "account": "test",
        "cp2k_version": VERSION, "source_revision": REVISION,
        "cp2kflags": "-D__parallel", "binary_path": "/opt/cp2k.psmp",
        "binary_sha256": BINARY_SHA, "data_dir": "/opt/data",
        "data_files": dict(DATA_SHAS), "smoke_job_id": "424242",
        "smoke_preflight_job_id": "424242",
        "preflight_sha256": "a" * 64, "smoke_hostname": "login-or-compute",
    }
    target.update(overrides.pop("target", {}))
    payload = {
        "kind": "phase25_target_build_fingerprint", "phase": 25,
        "schema_version": "phase25-fingerprint-v1",
        "status": "FROZEN", "problems": [], "target": target,
        "smoke_qc_sha256": "b" * 64, "local_reference": {},
    }
    payload.update(overrides)
    return payload


def preflight(path: Path, *, job_id: str = "424242",
              hostname: str = "compute-01", cluster: str = CLUSTER,
              status: str = "PASS", job_bound: bool = True,
              version: str = VERSION, binary_sha: str = BINARY_SHA,
              data_shas: dict | None = None) -> Path:
    payload = {
        "kind": "phase25_preflight", "phase": 25,
        "schema_version": "phase25-preflight-v1",
        "generated_utc": "2026-12-11T00:00:00Z",
        "collector_sha256": "c" * 64,
        "hostname": hostname, "workdir": "/scratch/run",
        "scheduler": "slurm" if job_bound else "",
        "scheduler_job_id": job_id if job_bound else "",
        "cluster_identity": cluster if job_bound else "",
        "account": "test", "partition": "synthetic",
        "allocated_cpus": "8", "allocated_memory": "24000",
        "omp_threads": "8", "cpu_count": 8,
        "binary_path": "/opt/cp2k.psmp", "binary_sha256": binary_sha,
        "cp2k_version": version, "source_revision": REVISION,
        "cp2kflags": "-D__parallel", "data_dir": "/opt/data",
        "data_files": dict(data_shas or DATA_SHAS),
        "job_bound": job_bound,
        "trust": "SCHEDULER_RECORDED" if job_bound else "UNBOUND_LOGIN_NODE",
        "status": status if job_bound else "UNBOUND",
        "scope": "TARGET_CLUSTER" if job_bound else "LOGIN_NODE",
        "reasons": [],
        "evidence_level": ("SCHEDULER_JOB_BOUND_BUILD_RECORD" if job_bound
                           else "UNBOUND_LOCAL_RECORD"),
    }
    return write_json(path, payload)


def write_resources25(path: Path, *, inp: Path, out: Path, job_id: str = "424242",
                      project: str | None = None, preflight_path: Path | None = None,
                      cluster: str = CLUSTER, hostname: str = "compute-01",
                      scheduler: str = "slurm", version: str = VERSION,
                      revision: str = REVISION, binary_sha: str = BINARY_SHA,
                      data_shas: dict | None = None, wfn: Path | None = None,
                      restart: Path | None = None, trajectory: Path | None = None,
                      exit_code: int = 0,
                      input_wfn: Path | None = None,
                      output_wfn: Path | None = None) -> Path:
    data_shas = data_shas or DATA_SHAS

    def fsha(p):
        return p24geo.sha(p) if p is not None and Path(p).exists() else "NONE"

    fields = {
        "runner": "phase25_run_one.sh", "phase": "25", "job_id": job_id,
        "phase25_job_id": f"phase25_{project or 'synthetic'}",
        "job_group": "synthetic", "project": project or "phase25_synthetic",
        "run_dir": str(Path(path).parent), "hostname": hostname,
        "cluster_identity": cluster, "scheduler": scheduler,
        "cp2k_version": version, "cp2k_source_revision": revision,
        "cp2kflags": "-D__parallel", "binary_path": "/opt/cp2k.psmp",
        "binary_sha256": binary_sha, "CP2K_DATA_DIR": "/opt/data",
        "preflight_path": str(preflight_path) if preflight_path else "NONE",
        "preflight_sha256": (p24geo.sha(preflight_path) if preflight_path
                             and Path(preflight_path).exists() else "NONE"),
        "input_sha256": p24geo.sha(inp), "output_sha256": fsha(out),
        "started_utc": "2026-12-11T00:00:00Z",
        "finished_utc": "2026-12-11T01:00:00Z", "wall_seconds": "3600",
        "peak_rss_mb": "1200", "peak_rss_source": "SLURM_SACCT_MAXRSS",
        "peak_rss_upper_bound_mb": "RSS_UNAVAILABLE", "launcher_rss_mb": "40",
        "OMP_NUM_THREADS": "8", "allocated_tasks": "1", "cpus_per_task": "8",
        "allocated_cpus": "8", "total_allocated_cpus": "8",
        "allocated_memory": "24G", "walltime_limit": "48:00:00",
        "scf_converged_blocks": "3", "scf_not_converged_blocks": "0",
        "exit_code": str(exit_code), "scheduler_state": "PROCESS_COMPLETED",
        "scientific_state": "GEO_OPT_COMPLETED",
        "wfn_restart_fell_back_to_atomic": "NO",
        "wfn_sha256": fsha(wfn or output_wfn),
        "restart_sha256": fsha(restart), "trajectory_sha256": fsha(trajectory),
        "final_xyz_sha256": "NONE_NOT_EXTRACTED",
        "input_wfn_path": str(input_wfn) if input_wfn else "NONE",
        "input_wfn_sha256": fsha(input_wfn),
        "output_wfn_path": str(output_wfn) if output_wfn else "NONE",
        "output_wfn_sha256": fsha(output_wfn),
    }
    for name in DATA_SHAS:
        fields[f"data_{name.replace('.', '_')}_sha256"] = data_shas.get(name, "")
    Path(path).write_text("".join(f"{k}={v}\n" for k, v in fields.items()),
                          encoding="utf-8", newline="\n")
    return Path(path)


def smoke_scenario(directory: Path, *, job_id: str = "424242",
                   preflight_host: str = "compute-01",
                   resource_host: str = "compute-01",
                   version: str = VERSION, binary_sha: str = BINARY_SHA,
                   data_shas: dict | None = None,
                   write_preflight: bool = True, unbound: bool = False) -> dict:
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    atoms = list(p24fx.WATER_DIMER)
    inp = p24fx.write_input(directory / "smoke_water_dimer_energy_force.inp",
                            atoms, run_type="ENERGY_FORCE",
                            project="phase25_smoke_water_dimer", forces=True)
    out = inp.with_suffix(".out")
    out.write_text(p24fx.energy_force_out(atoms), encoding="utf-8", newline="\n")
    inp.with_suffix(".exit_code").write_text("0\n", encoding="utf-8")
    pf = preflight(directory / "preflight.json", job_id=job_id,
                   hostname=preflight_host,
                   status="UNBOUND" if unbound else "PASS",
                   job_bound=not unbound, version=version,
                   binary_sha=binary_sha, data_shas=data_shas)
    if not write_preflight:
        pf.unlink()
    write_resources25(inp.with_suffix(".resources"), inp=inp, out=out,
                      job_id=job_id, project="phase25_smoke_water_dimer",
                      preflight_path=pf if write_preflight else None,
                      hostname=resource_host, version=version,
                      binary_sha=binary_sha, data_shas=data_shas)
    return {"dir": directory, "input": inp, "output": out,
            "resources": inp.with_suffix(".resources"),
            "exit_code": inp.with_suffix(".exit_code"), "preflight": pf}


def force_scenario(directory: Path, *, cutoff: float = 300.0,
                   scale: float = 1.02, ref_cutoff: float = 250.0,
                   env_equal: bool = True, ref_job: str = "250001",
                   cand_job: str = "300001", missing_candidate_output: bool = False,
                   exit_code: int = 0) -> dict:
    """Synthetic 250 Ry re-run vs candidate pair on one fingerprint."""
    import phase23_force_compare as base
    import phase25_force_compare as fc

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    atoms = p24fx.atoms46()
    ref_dir = directory / "force250"
    cand_dir = directory / "force300"
    ref_dir.mkdir(exist_ok=True)
    cand_dir.mkdir(exist_ok=True)
    ref_inp = p24fx.write_input(ref_dir / "upa_neutral_c1_force250.inp", atoms,
                                cutoff=ref_cutoff, run_type="ENERGY_FORCE",
                                project="phase25_force250", forces=True)
    cand_inp = cand_dir / f"upa_neutral_c1_force{int(cutoff)}.inp"
    base.build_candidate_input(cutoff, cand_inp, reference=ref_inp)
    ref_forces = [(2e-5 * (i + 1), -3e-5 * (i + 1), 5e-6 * (i + 1))
                  for i in range(len(atoms))]
    ref_out = ref_inp.with_suffix(".out")
    ref_out.write_text(p24fx.energy_force_out(atoms, forces=ref_forces),
                       encoding="utf-8", newline="\n")
    ref_inp.with_suffix(".exit_code").write_text("0\n", encoding="utf-8")
    write_resources25(ref_inp.with_suffix(".resources"), inp=ref_inp, out=ref_out,
                      job_id=ref_job, project="phase25_force250")
    cand_forces = [(x * scale, y * scale, z * scale) for x, y, z in ref_forces]
    cand_out = cand_inp.with_suffix(".out")
    if not missing_candidate_output:
        cand_out.write_text(p24fx.energy_force_out(atoms, forces=cand_forces),
                            encoding="utf-8", newline="\n")
    cand_inp.with_suffix(".exit_code").write_text(f"{exit_code}\n",
                                                  encoding="utf-8")
    data_shas = dict(DATA_SHAS)
    if not env_equal:
        data_shas["dftd3.dat"] = "0" * 64
    write_resources25(cand_inp.with_suffix(".resources"), inp=cand_inp,
                      out=cand_out, job_id=cand_job,
                      project=f"phase25_force{int(cutoff)}",
                      data_shas=data_shas, exit_code=exit_code)
    fp_path = write_json(directory / "fingerprint.json", fingerprint())
    result = fc.compare(ref_inp, cand_inp, fingerprint_path=fp_path)
    comp = directory / "force_cutoff_comparison.json"
    write_json(comp, result)
    detail = directory / "force_cutoff_per_atom.csv"
    if result.get("comparison"):
        fc.write_detail(result, detail)
    return {"dir": directory, "reference": ref_inp, "candidate": cand_inp,
            "reference_output": ref_out, "candidate_output": cand_out,
            "fingerprint": fp_path, "comparison": comp, "detail": detail,
            "result": result}


def geometry_scenario(directory: Path, *, frames: int = 3,
                      shift_last: float = 0.02, converged: bool = True,
                      flags_yes: bool = True, criteria_ok: bool = True,
                      project: str = "phase25_geo",
                      fingerprint_path: Path | None = None) -> dict:
    scene = p24fx.geometry_scenario(directory, frames=frames,
                                    shift_last=shift_last, converged=converged,
                                    flags_yes=flags_yes, criteria_ok=criteria_ok,
                                    project=project)
    # Rewrite the resources with Phase 25 fields (preflight, cluster identity).
    pf = preflight(Path(directory) / "preflight.json")
    write_resources25(scene["resources"], inp=scene["input"], out=scene["output"],
                      project=project, preflight_path=pf, hostname="compute-01",
                      wfn=scene["wfn"], restart=scene["restart"],
                      trajectory=scene["trajectory"])
    scene["preflight"] = pf
    return scene


def screen_scenario(directory: Path, *, cutoff: float = 300.0,
                    force_qc: Path | None = None,
                    margins=(0.40, 0.20, 0.10, 0.05)) -> dict:
    """Four synthetic screen candidates with distinct force reductions."""
    import csv
    import phase24_fixtures as fx
    import phase24_upa_geometry as geo

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    rows = []
    optimizers = [("A", "BFGS", ""), ("B", "BFGS", "0.1"),
                  ("C", "BFGS", "0.05"), ("D", "LBFGS", "")]
    for (label, optimizer, trust), reduction in zip(optimizers, margins):
        run_dir = directory / "screen" / label
        run_dir.mkdir(parents=True, exist_ok=True)
        job = f"upa_neutral_c1_screen_{label}"
        project = f"phase25_{job}"
        inp = fx.write_input(run_dir / f"{job}.inp", fx.atoms46(),
                             cutoff=cutoff, run_type="GEO_OPT", project=project,
                             max_iter=20, optimizer=optimizer)
        out = inp.with_suffix(".out")
        lines = []
        for step, factor in enumerate((1.0, 0.9, 0.8, 1.0 - reduction)):
            lines.append(f" OPT| Step number {step}")
            lines.append(f" OPT| Total energy [hartree] {-255.6 - step * 1e-4:.10f}")
            lines += fx._crit_lines(0.02, 0.01, 0.01 * factor, 0.006 * factor, True)
            lines.append("")
        lines += [" *** SCF run converged in     3 steps ***",
                  " MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED",
                  " PROGRAM ENDED AT"]
        out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        frames = [fx.atoms46(delta=0.001 * k) for k in range(4)]
        traj = Path(str(inp.with_suffix("")) + "-pos-1.xyz")
        fx.write_trajectory(traj, frames)
        final = Path(str(inp.with_suffix("")) + "_final_last_frame.xyz")
        p24geo.write_single_frame(final, frames[-1], f"{SYNTHETIC} screen final")
        restart = Path(str(inp.with_suffix("")) + "-1.restart")
        fx.write_restart(restart, frames[-1])
        wfn = Path(str(inp.with_suffix("")) + "-RESTART.wfn")
        wfn.write_bytes(b"SYNTHETIC_TEST_ONLY screen wfn\n")
        inp.with_suffix(".exit_code").write_text("0\n", encoding="utf-8")
        write_resources25(inp.with_suffix(".resources"), inp=inp, out=out,
                          project=project, wfn=wfn, restart=restart,
                          trajectory=traj)
        rows.append({
            "job_id": job, "label": label, "optimizer": optimizer,
            "trust_radius_A": trust, "max_iter": 20, "cutoff_Ry": cutoff,
            "rel_cutoff_Ry": 80, "box_A": 30, "charge": 0, "multiplicity": 1,
            "n_atoms": 46, "geometry": geo.rel(p24geo.REFERENCE_UPA),
            "geometry_sha256": p24geo.REFERENCE_UPA_SHA, "project": project,
            "run_dir": geo.rel(run_dir), "input": geo.rel(inp),
            "input_sha256": p24geo.sha(inp), "write_wfn": True,
            "scf_guess": "ATOMIC", "status": "WAIT_SCREEN_RUN",
        })
    plan = directory / "screening_plan.csv"
    with plan.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return {"dir": directory, "plan": plan, "rows": rows,
            "force_qc": force_qc}


def wfn_scenario(directory: Path, *, atoms: int = 46,
                 fallback: bool = False, converged: bool = True,
                 exit_code: int = 0, source_job: str = "screen_A",
                 wrong_source: bool = False) -> dict:
    """A selected-screen WFN plus a stage run that either reads it or falls back."""
    import phase22_topology as topo
    import phase24_fixtures as fx

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    source_atoms = (fx.atoms46() if atoms == 46 else list(fx.WATER_DIMER))
    final = directory / "screen_final.xyz"
    p24geo.write_single_frame(final, source_atoms, f"{SYNTHETIC} screen final")
    source_wfn = directory / "screen-RESTART.wfn"
    source_wfn.write_bytes(b"SYNTHETIC_TEST_ONLY source wfn\n")
    selected = {
        "job_id": source_job, "label": "A", "optimizer": "BFGS",
        "trust_radius_A": "", "n_atoms": len(source_atoms),
        "status": "VALID",
        "wfn": {"path": p24geo.rel(source_wfn),
                "sha256": p24geo.sha(source_wfn)},
        "final_xyz": {"path": p24geo.rel(final),
                      "sha256": p24geo.sha(final)},
        "trajectory": {"path": p24geo.rel(final),
                       "sha256": p24geo.sha(final), "n_frames": 1},
    }
    screen_qc = write_json(directory / "screen_qc.json", {
        "kind": "phase25_screen_qc", "phase": 25, "status": "PASS",
        "selected": "A", "selected_job_id": source_job,
        "selected_candidate": selected,
        "analysis": "SYNTHETIC", "analysis_sha256": "d" * 64,
    })
    stage_dir = directory / "stage"
    stage_dir.mkdir(exist_ok=True)
    project = "phase25_upa_neutral_c1_prod_A_s1"
    inp = fx.write_input(stage_dir / f"{project}.inp", source_atoms,
                         cutoff=300.0, run_type="GEO_OPT", project=project,
                         scf_guess="RESTART", max_iter=5)
    out = inp.with_suffix(".out")
    banner = "ATOMIC" if fallback else "RESTART"
    lines = [f"# {SYNTHETIC} stage output",
             f" SCF PARAMETERS         Density guess:                                   {banner}"]
    if fallback:
        lines.append(" *** WARNING: User requested to restart the calculation ***")
        lines.append(" Calculation continues using ATOMIC GUESS")
    if converged:
        lines.append(" *** SCF run converged in     1 steps ***")
    else:
        lines.append(" *** SCF run NOT converged ***")
    lines.append(" PROGRAM ENDED AT")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    inp.with_suffix(".exit_code").write_text(f"{exit_code}\n", encoding="utf-8")
    output_wfn = stage_dir / f"{project}-RESTART.wfn"
    output_wfn.write_bytes(b"SYNTHETIC_TEST_ONLY output wfn updated\n")
    input_copy = stage_dir / f"{project}-RESTART.input.wfn"
    input_copy.write_bytes(source_wfn.read_bytes())
    resources = write_resources25(
        inp.with_suffix(".resources"), inp=inp, out=out, project=project,
        wfn=output_wfn, input_wfn=input_copy, output_wfn=output_wfn,
        exit_code=exit_code)
    copied = stage_dir / "phase25_next-RESTART.wfn"
    copied.write_bytes(source_wfn.read_bytes() if not wrong_source else b"WRONG")
    return {"dir": directory, "screen_qc": screen_qc, "selected": selected,
            "input": inp, "output": out, "resources": resources,
            "exit_code": inp.with_suffix(".exit_code"),
            "source_wfn": source_wfn, "copied_wfn": copied,
            "output_wfn": output_wfn, "final_xyz": final,
            "next_project": "phase25_next"}
