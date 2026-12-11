"""Synthetic fixtures for the Phase 24 tests.

Every generated file starts with ``SYNTHETIC_TEST_ONLY``.  Nothing here is a QM
result and nothing may be registered in the Phase 24 master summary.

The geometry fixtures reuse the *real* 46-atom element order (read-only) so the
reference-order checks are exercised, but the coordinates are synthetic and are
never written into the project tree.
"""
from __future__ import annotations

import json
from pathlib import Path

import phase19_cp2k_inputs as core
import phase22_topology as topo
import phase24_upa_geometry as geo

SYNTHETIC = "SYNTHETIC_TEST_ONLY"
REFERENCE = geo.REFERENCE_UPA
DATA_FILES = ("BASIS_MOLOPT", "BASIS_MOLOPT_UCL", "GTH_POTENTIALS", "dftd3.dat")
BINARY_SHA = "a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4"
DATA_SHAS = {
    "BASIS_MOLOPT": "686dd72e7601ee41d4a173e4c7c3946f1e750f03095090f44d3821c180a81a61",
    "BASIS_MOLOPT_UCL": "71789c403362b4072f47e7ebb8cbc89e215a3eda5d54059ead597cebf965e413",
    "GTH_POTENTIALS": "5a9bfbc3b37a55917ade4fb704b80546d210d843759b94e3915e74acfc3fafb2",
    "dftd3.dat": "4aa1e246a1661bb875590a67229cbc0747e9ad5e11ec1b8e47bce30db866dd1d",
}


def reference_atoms() -> list:
    _, atoms = topo.read_xyz(REFERENCE)
    return atoms


def atoms46(shift_last: float = 0.0, swap: tuple | None = None,
            delta: float = 0.0) -> list:
    atoms = [(el, x, y, z) for el, x, y, z in reference_atoms()]
    out = [(el, x + delta, y, z) for el, x, y, z in atoms]
    if shift_last:
        el, x, y, z = out[-1]
        out[-1] = (el, x + shift_last, y, z)
    if swap:
        a, b = swap
        out[a], out[b] = out[b], out[a]
    return out


def write_trajectory(path: Path, frames: list, comment: str | None = None) -> None:
    lines = []
    for idx, atoms in enumerate(frames):
        lines.append(str(len(atoms)))
        lines.append(comment or f"{SYNTHETIC} frame {idx}")
        lines += [f"{el:<2} {x:.10f} {y:.10f} {z:.10f}" for el, x, y, z in atoms]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def write_input(path: Path, atoms=None, *, cutoff: float = 300.0,
                run_type: str = "GEO_OPT", scf_guess: str = "ATOMIC",
                project: str = "phase24_synthetic", forces: bool = False,
                max_iter: int = 5, optimizer: str = "BFGS") -> Path:
    atoms = atoms or atoms46()
    header = (f"# {SYNTHETIC} synthetic CP2K input for unit tests\n"
              "# not a scientific input\n")
    text = core.render(project=project, atoms=atoms, charge=0, multiplicity=1,
                       box=30.0, cutoff=cutoff, rel_cutoff=80.0,
                       basis_family="TZV2P", run_type=run_type,
                       psolver="ANALYTIC", header=header,
                       geo_max_iter=max_iter, geo_max_force=4.5e-4,
                       geo_max_dr=3.0e-3, optimizer=optimizer)
    if scf_guess.upper() == "RESTART":
        text = text.replace("SCF_GUESS ATOMIC", "SCF_GUESS RESTART")
    if forces:
        text = text.replace("&END FORCE_EVAL",
                            "  &PRINT\n    &FORCES ON\n    &END FORCES\n"
                            "  &END PRINT\n&END FORCE_EVAL")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf-8", newline="\n")
    return Path(path)


def _crit_lines(max_dr, rms_dr, max_f, rms_f, flags_yes=True) -> list:
    yes = "YES" if flags_yes else "NO"
    return [
        f" OPT| Maximum step size {max_dr:.6f}",
        " OPT| Convergence limit for maximum step size 0.003000",
        f" OPT| Maximum step size is converged {yes}",
        f" OPT| RMS step size {rms_dr:.6f}",
        " OPT| Convergence limit for RMS step size 0.001500",
        f" OPT| RMS step size is converged {yes}",
        f" OPT| Maximum gradient {max_f:.6f}",
        " OPT| Convergence limit for maximum gradient 0.000450",
        f" OPT| Maximum gradient is converged {yes}",
        f" OPT| RMS gradient {rms_f:.6f}",
        " OPT| Convergence limit for RMS gradient 0.000300",
        f" OPT| RMS gradient is converged {yes}",
    ]


def geo_opt_out(*, steps: int = 3, converged: bool = True, scf: bool = True,
                ended: bool = True, hit_max: bool = False,
                flags_yes: bool = True, criteria_ok: bool = True,
                run_type: str = "GEO_OPT") -> str:
    lines = [f"# {SYNTHETIC} synthetic CP2K output", "",
             " GLOBAL| Run type                                        " + run_type,
             " GLOBAL| Project name                                    phase24_synthetic", ""]
    for step in range(steps + 1):
        max_dr = 0.001 if criteria_ok else 0.05
        rms_dr = 0.0004 if criteria_ok else 0.02
        max_f = 0.0002 if criteria_ok else 0.01
        rms_f = 0.0001 if criteria_ok else 0.005
        lines.append(f" OPT| Step number {step}")
        lines.append(f" OPT| Total energy [hartree] {-255.6 - step * 1e-4:.10f}")
        lines += _crit_lines(max_dr, rms_dr, max_f, rms_f, flags_yes)
        lines.append("")
    if scf:
        lines.append(" *** SCF run converged in     3 steps ***")
    else:
        lines.append(" *** SCF run NOT converged ***")
    if converged:
        lines.append(" GEOMETRY OPTIMIZATION COMPLETED")
    if hit_max:
        lines.append(" MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED")
    if ended:
        lines.append(" PROGRAM ENDED AT")
    return "\n".join(lines) + "\n"


def energy_force_out(atoms, *, forces=None, scf: bool = True,
                     ended: bool = True) -> str:
    atoms = atoms or atoms46()
    forces = forces or [(1e-4 * (i + 1), -2e-4 * (i + 1), 5e-5 * (i + 1))
                        for i in range(len(atoms))]
    lines = [f"# {SYNTHETIC} synthetic ENERGY_FORCE output",
             " GLOBAL| Run type                                        ENERGY_FORCE",
             " SCF PARAMETERS         Density guess:                                   ATOMIC",
             " FORCES| Atomic forces",
             " FORCES| Atom     x                 y                 z                 |f|"]
    for idx, ((el, *_), (fx, fy, fz)) in enumerate(zip(atoms, forces), start=1):
        norm = (fx * fx + fy * fy + fz * fz) ** 0.5
        lines.append(f" FORCES| {idx:5d} {fx: .8f} {fy: .8f} {fz: .8f} {norm: .8f}")
    lines.append(" FORCES| Total atomic force                 0.00123456")
    lines.append(" ENERGY| Total FORCE_EVAL ( QS ) energy [hartree]   -255.6000000000")
    lines.append(" *** SCF run converged in    11 steps ***" if scf
                 else " *** SCF run NOT converged ***")
    if ended:
        lines.append(" PROGRAM ENDED AT")
    return "\n".join(lines) + "\n"


def write_resources(path: Path, *, inp: Path, out: Path, exit_code: int = 0,
                    scheduler: str = "slurm", job_id: str = "424242",
                    version: str = "2026.2", revision: str = "7bdc449",
                    binary_sha: str = BINARY_SHA, data_shas: dict | None = None,
                    hostname: str = "synthetic-cluster",
                    wfn: Path | None = None, restart: Path | None = None,
                    trajectory: Path | None = None, project: str | None = None,
                    peak_rss: str = "1200", rss_source: str = "SLURM_SACCT_MAXRSS") -> Path:
    data_shas = data_shas or DATA_SHAS

    def fsha(p):
        return geo.sha(p) if p is not None and p.exists() else "NONE"

    fields = {
        "runner": "phase24_run_one.sh", "job_id": job_id,
        "phase24_job_id": f"phase24_{project or 'synthetic'}",
        "job_group": "synthetic", "project": project or "phase24_synthetic",
        "hostname": hostname, "scheduler": scheduler,
        "cp2k_version": version, "cp2k_source_revision": revision,
        "binary_path": "/opt/synthetic/cp2k.psmp", "binary_sha256": binary_sha,
        "CP2K_DATA_DIR": "/opt/synthetic/data",
        "input_sha256": geo.sha(inp), "output_sha256": geo.sha(out),
        "started_utc": "2026-12-11T00:00:00Z", "finished_utc": "2026-12-11T01:00:00Z",
        "wall_seconds": "3600", "peak_rss_mb": peak_rss,
        "peak_rss_source": rss_source, "launcher_rss_mb": "40",
        "OMP_NUM_THREADS": "8", "allocated_tasks": "1", "cpus_per_task": "8",
        "allocated_cpus": "8", "total_allocated_cpus": "8", "allocated_memory": "64G",
        "walltime_limit": "48:00:00", "scf_converged_blocks": "3",
        "scf_not_converged_blocks": "0", "exit_code": str(exit_code),
        "scheduler_state": "PROCESS_COMPLETED", "scientific_state": "GEO_OPT_COMPLETED",
        "wfn_restart_fell_back_to_atomic": "NO",
        "wfn_sha256": fsha(wfn), "restart_sha256": fsha(restart),
        "trajectory_sha256": fsha(trajectory),
        "final_xyz_sha256": fsha(trajectory),
    }
    for name in DATA_FILES:
        fields[f"data_{name.replace('.', '_')}_sha256"] = data_shas.get(name, "")
    Path(path).write_text("".join(f"{k}={v}\n" for k, v in fields.items()),
                          encoding="utf-8", newline="\n")
    return Path(path)


def write_restart(path: Path, atoms) -> Path:
    lines = [f"# {SYNTHETIC} restart", "&COORD"]
    lines += [f"  {el} {x:.10f} {y:.10f} {z:.10f}" for el, x, y, z in atoms]
    lines.append("&END COORD")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return Path(path)


def geometry_scenario(directory: Path, *, frames: int = 3, shift_last: float = 0.02,
                      swap=None, converged: bool = True, scf: bool = True,
                      ended: bool = True, flags_yes: bool = True,
                      criteria_ok: bool = True, cutoff: float = 300.0,
                      project: str = "phase24_synthetic_geo",
                      hit_max: bool = False,
                      write_final: bool = True) -> dict:
    """A fully synthetic GEO_OPT run with a multi-frame trajectory."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    base = atoms46(swap=swap)
    traj_frames = [base]
    for k in range(1, frames):
        traj_frames.append(atoms46(delta=0.001 * k))
    # last frame intentionally differs from the first frame
    traj_frames[-1] = atoms46(delta=0.001 * frames, shift_last=shift_last, swap=swap)
    inp = write_input(directory / f"{project}.inp", base, cutoff=cutoff,
                      run_type="GEO_OPT", project=project, max_iter=frames + 2)
    out = directory / f"{project}.out"
    out.write_text(geo_opt_out(steps=frames, converged=converged, scf=scf,
                               ended=ended, flags_yes=flags_yes,
                               criteria_ok=criteria_ok, hit_max=hit_max),
                   encoding="utf-8", newline="\n")
    exit_path = directory / f"{project}.exit_code"
    exit_path.write_text("0\n" if converged or not ended else "2\n", encoding="utf-8")
    traj = directory / f"{project}-pos-1.xyz"
    write_trajectory(traj, traj_frames)
    final = directory / f"{project}_final_last_frame.xyz"
    if write_final:
        geo.write_single_frame(final, traj_frames[-1], f"{SYNTHETIC} final frame")
    restart = write_restart(directory / f"{project}-1.restart", traj_frames[-1])
    wfn = directory / f"{project}-RESTART.wfn"
    wfn.write_bytes(b"SYNTHETIC_TEST_ONLY wfn payload\n")
    resources = write_resources(directory / f"{project}.resources", inp=inp,
                                out=out, project=project, wfn=wfn,
                                restart=restart, trajectory=traj)
    return {"dir": directory, "input": inp, "output": out, "exit_code": exit_path,
            "trajectory": traj, "final_xyz": final, "restart": restart,
            "wfn": wfn, "resources": resources, "frames": traj_frames}


def evidence_scenario(directory: Path, **kwargs) -> dict:
    scene = geometry_scenario(directory, **kwargs)
    ev_path = Path(directory) / "geometry_evidence.json"
    ev = geo.build_evidence(scene["input"], scene["final_xyz"], evidence_out=ev_path)
    scene["evidence"] = ev_path
    scene["evidence_data"] = ev
    return scene


def force_scenario(directory: Path, *, ref_cutoff: float = 250.0,
                   cand_cutoff: float = 300.0, forces_scale: float = 1.02,
                   env_equal: bool = True, ref_scheduler: str = "slurm",
                   cand_scheduler: str = "slurm") -> dict:
    """Synthetic 250 vs candidate cutoff pair with real method/geometry equality."""
    import phase23_force_compare as base
    import phase24_force_compare as fc24
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    atoms = atoms46()
    ref_inp = write_input(directory / "upa_neutral_c1_force250.inp", atoms,
                          cutoff=ref_cutoff, run_type="ENERGY_FORCE",
                          project="phase24_syn_force250", forces=True)
    cand_inp = directory / f"upa_neutral_c1_force{int(cand_cutoff)}.inp"
    base.build_candidate_input(cand_cutoff, cand_inp, reference=ref_inp)
    base_forces = [(2e-5 * (i + 1), -3e-5 * (i + 1), 5e-6 * (i + 1))
                   for i in range(len(atoms))]
    ref_out = ref_inp.with_suffix(".out")
    ref_out.write_text(energy_force_out(atoms, forces=base_forces),
                       encoding="utf-8", newline="\n")
    ref_exit = ref_inp.with_suffix(".exit_code")
    ref_exit.write_text("0\n", encoding="utf-8")
    write_resources(ref_inp.with_suffix(".resources"), inp=ref_inp, out=ref_out,
                    scheduler=ref_scheduler, job_id="250000",
                    project="phase24_syn_force250")

    # A Phase 24 250 Ry re-run on the same build: same method, new PROJECT.
    rerun_dir = directory / "rerun"
    rerun_dir.mkdir(parents=True, exist_ok=True)
    rerun_inp = rerun_dir / "upa_neutral_c1_force250_rerun.inp"
    rerun_inp.write_text(ref_inp.read_text(encoding="utf-8").replace(
        "PROJECT phase24_syn_force250", "PROJECT phase24_syn_force250_rerun"),
        encoding="utf-8", newline="\n")
    rerun_out = rerun_inp.with_suffix(".out")
    rerun_out.write_text(energy_force_out(atoms, forces=base_forces),
                         encoding="utf-8", newline="\n")
    rerun_inp.with_suffix(".exit_code").write_text("0\n", encoding="utf-8")
    write_resources(rerun_inp.with_suffix(".resources"), inp=rerun_inp,
                    out=rerun_out, scheduler=ref_scheduler, job_id="250001",
                    project="phase24_syn_force250_rerun")

    cand_forces = [(fx * forces_scale, fy * forces_scale, fz * forces_scale)
                   for fx, fy, fz in base_forces]
    cand_out = cand_inp.with_suffix(".out")
    cand_out.write_text(energy_force_out(atoms, forces=cand_forces),
                        encoding="utf-8", newline="\n")
    cand_exit = cand_inp.with_suffix(".exit_code")
    cand_exit.write_text("0\n", encoding="utf-8")
    data_shas = dict(DATA_SHAS)
    if not env_equal:
        data_shas["dftd3.dat"] = "0" * 64
    write_resources(cand_inp.with_suffix(".resources"), inp=cand_inp, out=cand_out,
                    scheduler=cand_scheduler, job_id="300000",
                    data_shas=data_shas, project="phase24_syn_force300")
    result = fc24.compare(ref_inp, cand_inp, reference_rerun=rerun_inp)
    comp = directory / "force_cutoff_comparison.json"
    comp.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    qc = directory / "cutoff_force_qc.json"
    verdict = fc24.validate_cutoff_qc(comp, expected_cutoff=cand_cutoff)
    qc.write_text(json.dumps({
        "kind": "cutoff_force_qc", "phase": 24,
        "comparison": geo.rel(comp),
        "comparison_sha256": geo.sha(comp),
        "status": "PASS" if verdict["ok"] else "FAIL",
        "reasons": verdict["reasons"],
        "candidate_cutoff_Ry": cand_cutoff,
        "criteria_sha256": fc24.EXPECTED_CRITERIA_SHA,
    }, indent=2) + "\n", encoding="utf-8")
    return {"dir": directory, "reference": ref_inp, "rerun": rerun_inp,
            "candidate": cand_inp, "comparison": comp, "qc": qc,
            "result": result, "qc_ok": verdict["ok"],
            "qc_reasons": verdict["reasons"],
            "reference_output": ref_out, "candidate_output": cand_out,
            "rerun_output": rerun_out}


WATER_DIMER = [("O", 10.0, 10.0, 10.0), ("H", 10.757, 10.586, 10.0),
               ("H", 9.243, 10.586, 10.0), ("O", 10.0, 10.0, 12.9),
               ("H", 10.757, 10.586, 12.9), ("H", 9.243, 10.586, 12.9)]


def smoke_scenario(directory: Path, *, scheduler: str = "slurm",
                   job_id: str = "424242", version: str = "2026.2",
                   revision: str = "7bdc449", binary_sha: str = BINARY_SHA,
                   data_shas: dict | None = None,
                   hostname: str = "synthetic-cluster",
                   write_preflight: bool = True) -> dict:
    """6-atom smoke run plus a preflight file recording the same build."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    atoms = list(WATER_DIMER)
    inp = write_input(directory / "smoke_water_dimer_energy_force.inp", atoms,
                      run_type="ENERGY_FORCE", project="phase24_smoke_water_dimer",
                      forces=True)
    out = inp.with_suffix(".out")
    out.write_text(energy_force_out(atoms), encoding="utf-8", newline="\n")
    inp.with_suffix(".exit_code").write_text("0\n", encoding="utf-8")
    data_shas = data_shas or DATA_SHAS
    write_resources(inp.with_suffix(".resources"), inp=inp, out=out,
                    scheduler=scheduler, job_id=job_id, version=version,
                    revision=revision, binary_sha=binary_sha,
                    data_shas=data_shas, hostname=hostname,
                    project="phase24_smoke_water_dimer")
    preflight = directory / "preflight.json"
    if write_preflight:
        status = "PASS" if version == "2026.2" else "TARGET_BUILD_UNVERIFIED"
        payload = {
            "phase": 24, "scope": "TARGET_CLUSTER", "hostname": hostname,
            "ok": True, "reasons": [],
            "cp2k_version": version, "source_revision": revision,
            "binary_sha256": binary_sha,
            "data_files": dict(data_shas),
            "scheduler": scheduler if scheduler in ("slurm", "pbs") else "none",
            "cpu_count": 8, "memory_mb": 64000,
            "status": status,
        }
        preflight.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return {"dir": directory, "input": inp, "output": out,
            "resources": inp.with_suffix(".resources"),
            "exit_code": inp.with_suffix(".exit_code"),
            "preflight": preflight if write_preflight else None}


def screen_plan(directory: Path, *, cutoff: float = 300.0, labels=("A", "B", "C", "D")) -> Path:
    import csv
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    rows = []
    optimizers = {"A": ("BFGS", ""), "B": ("BFGS", "0.1"),
                  "C": ("BFGS", "0.05"), "D": ("LBFGS", "")}
    for label in labels:
        optimizer, tr = optimizers[label]
        run_dir = directory / "screen" / label
        run_dir.mkdir(parents=True, exist_ok=True)
        job = f"upa_neutral_c1_screen_{label}"
        project = f"phase24_{job}"
        inp = write_input(run_dir / f"{job}.inp", atoms46(), cutoff=cutoff,
                          run_type="GEO_OPT", project=project, max_iter=20)
        rows.append({
            "job_id": job, "label": label, "optimizer": optimizer,
            "trust_radius_A": tr, "max_iter": 20, "cutoff_Ry": cutoff,
            "rel_cutoff_Ry": 80, "box_A": 30, "charge": 0, "multiplicity": 1,
            "n_atoms": 46, "geometry": geo.rel(REFERENCE),
            "geometry_sha256": geo.sha(REFERENCE), "project": project,
            "run_dir": geo.rel(run_dir), "input": geo.rel(inp),
            "input_sha256": geo.sha(inp), "write_wfn": True,
            "scf_guess": "ATOMIC", "status": "WAIT_SCREEN_RUN",
        })
    path = directory / "screening_plan.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return path


def complete_screen_run(row: dict, *, force_reduction: float = 0.2,
                        scf_positive: bool = True, frame_count: int = 4) -> dict:
    """Materialise the artefacts a screen row claims, for the analyser test."""
    inp = geo.ROOT / row["input"]
    project = row["project"]
    stem = inp.with_suffix("")
    out = inp.with_suffix(".out")
    base = atoms46()
    del base
    lines = []
    for step, factor in enumerate((1.0, 0.9, 0.8, 1.0 - force_reduction)):
        lines.append(f" OPT| Step number {step}")
        lines.append(f" OPT| Total energy [hartree] {-255.6 - step * 1e-4:.10f}")
        lines += _crit_lines(0.02, 0.01, 0.01 * factor, 0.006 * factor, True)
        lines.append("")
    lines.append(" *** SCF run converged in     3 steps ***" if scf_positive
                 else " *** SCF run NOT converged ***")
    lines.append(" MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED")
    lines.append(" PROGRAM ENDED AT")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    frames = [atoms46(delta=0.001 * k) for k in range(frame_count)]
    traj = Path(str(stem) + "-pos-1.xyz")
    write_trajectory(traj, frames)
    final = Path(str(stem) + "_final_last_frame.xyz")
    geo.write_single_frame(final, frames[-1], f"{SYNTHETIC} screen last frame")
    restart = write_restart(Path(str(stem) + "-1.restart"), frames[-1])
    wfn = Path(str(stem) + "-RESTART.wfn")
    wfn.write_bytes(b"SYNTHETIC_TEST_ONLY screen wfn\n")
    exit_path = inp.with_suffix(".exit_code")
    exit_path.write_text("0\n", encoding="utf-8")
    resources = write_resources(inp.with_suffix(".resources"), inp=inp, out=out,
                                project=project, wfn=wfn, restart=restart,
                                trajectory=traj)
    return {"input": inp, "output": out, "trajectory": traj, "wfn": wfn,
            "restart": restart, "resources": resources, "final_xyz": final}
