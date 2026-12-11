#!/usr/bin/env python
"""Phase 26 staged Neutral UPA continuation builder.

Every stage is an independent job:

* its own run directory and PROJECT;
* its own input basename, deliberately **different** from PROJECT, so the
  PROJECT/basename split is exercised end to end;
* the stage geometry is the single last frame of the selected screen candidate
  (s1) or of the previous stage's validated final XYZ (s2..s4);
* the input WFN is the selected/previous WFN, copied under the new PROJECT name
  and registered in ``wfn_input_allowlist.json``.  The runner only accepts a WFN
  declared in the dynamic manifest; an unlisted historical WFN is refused.

A stage is not built when the previous stage already satisfied the four GEO_OPT
criteria.  The four stages are a ceiling, never a requirement to run 200 steps.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase23_force_compare as base
import phase24_build_upa_inputs as renderer
import phase24_upa_geometry as p24geo
import phase26_final_frame as frame
import phase26_fingerprint as fp
import phase26_project_artifacts as artifacts
import phase26_screen_qc as screen_qc
import phase26_wfn_restart_qc as wfn_qc

ROOT = Path(__file__).resolve().parents[2]
PHASE = 26
OUTDIR = ROOT / "03_UPA分子研究/Phase26_UPA_QM/optimizers"
STAGES = ("s1", "s2", "s3", "s4")
STAGE_MAX_ITER = 50
UPA_ATOMS = 46
ALLOWLIST = "wfn_input_allowlist.json"
STALE = (".out", ".exit_code", ".resources", ".jobmeta.json", "-pos-1.xyz",
         "-1.restart", "-RESTART.wfn", "-RESTART.input.wfn", ".rss_samples",
         ".stderr", "-final.xyz")


class BuildError(Exception):
    pass


def sha(path: Path) -> str:
    return artifacts.sha(path)


def rel(path: Path) -> str:
    return artifacts.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rooted(value) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def _stale(directory: Path) -> list:
    if not directory.exists():
        return []
    return [p.name for p in sorted(directory.iterdir())
            if any(p.name.endswith(s) for s in STALE)]


def _stage_dir(label: str, stage: str, outdir: Path) -> Path:
    return Path(outdir) / "production" / f"{label}_{stage}"


def reference_elements() -> list:
    _, atoms = p24geo.topo.read_xyz(p24geo.REFERENCE_UPA)
    return [a[0] for a in atoms]


def _write_allowlist(path: Path, entry: dict) -> None:
    path = Path(path)
    data = {"kind": "phase26_wfn_input_allowlist", "phase": PHASE,
            "generated_utc": utc_now(), "entries": []}
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
    for existing in data.get("entries") or []:
        if existing.get("project") == entry["project"]:
            if existing.get("wfn_sha256") != entry["wfn_sha256"]:
                raise BuildError("allowlist already has a different WFN for "
                                 f"{entry['project']}")
            return
        if existing.get("wfn_path") == entry["wfn_path"] and \
                existing.get("wfn_sha256") != entry["wfn_sha256"]:
            raise BuildError("allowlist path reused with a different SHA")
    data["entries"].append(entry)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=True) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def build_stage(label: str, stage: str, *, fingerprint_path: Path,
                screen_qc_path: Path | None = None,
                previous_qc_path: Path | None = None,
                previous_geometry_evidence: Path | None = None,
                outdir: Path = OUTDIR, max_iter: int = STAGE_MAX_ITER,
                write_wfn: bool = True) -> dict:
    if stage not in STAGES:
        raise BuildError(f"unknown stage {stage!r}")
    if (stage == "s1") == (previous_qc_path is not None):
        raise BuildError("s1 needs --screen-qc; later stages need --previous-qc")
    fingerprint_path = Path(fingerprint_path)
    fingerprint = fp.load(fingerprint_path)

    if stage == "s1":
        selected = screen_qc.load_validated(Path(screen_qc_path),
                                            fingerprint_path=fingerprint_path)
        source_final = _rooted((selected.get("final_xyz") or {}).get("path", ""))
        source_final_sha = (selected.get("final_xyz") or {}).get("sha256", "")
        source_wfn = _rooted((selected.get("wfn") or {}).get("path", ""))
        source_wfn_sha = (selected.get("wfn") or {}).get("sha256", "")
        source_job = selected.get("job_id", "")
        provenance = {"kind": "screen_qc", "path": rel(Path(screen_qc_path)),
                      "sha256": sha(Path(screen_qc_path)), "job_id": source_job}
        optimizer = selected.get("optimizer", "BFGS")
        trust = selected.get("trust_radius_A")
        cutoff = float(selected.get("cutoff_Ry") or 0)
    else:
        previous = wfn_qc.load_validated(Path(previous_qc_path),
                                         fingerprint_path=fingerprint_path)
        source_final = _rooted((previous.get("stage_final_xyz") or {}).get("path", ""))
        source_final_sha = (previous.get("stage_final_xyz") or {}).get("sha256", "")
        source_wfn = _rooted((previous.get("output_wfn") or {}).get("path", ""))
        source_wfn_sha = (previous.get("output_wfn") or {}).get("sha256", "")
        provenance = {"kind": "previous_stage_qc",
                      "path": rel(Path(previous_qc_path)),
                      "sha256": sha(Path(previous_qc_path)),
                      "job_id": previous.get("stage_job_id", "")}
        optimizer = previous.get("optimizer") or "BFGS"
        trust = previous.get("trust_radius_A")
        cutoff = float(((previous.get("classification") or {}).get("cutoff_Ry"))
                       or 0)
        if cutoff <= 0:
            summary_prev = base.read_input(_rooted(previous["stage_input"]))
            cutoff = float(summary_prev["cutoff_Ry"])
        # A converged previous stage ends the chain.
        if previous_geometry_evidence is None:
            raise BuildError("later stages need --previous-geometry-evidence to "
                             "prove the previous stage did not already converge")
        import phase26_upa_geometry as geometry
        evidence = geometry.validate(Path(previous_geometry_evidence),
                                     fingerprint_path=fingerprint_path,
                                     expected_cutoff=cutoff)
        if not evidence["ok"]:
            raise BuildError("previous geometry evidence rejected: "
                             + "; ".join(evidence["reasons"]))
        if evidence.get("converged"):
            return {"status": "STOPPED_ALREADY_CONVERGED",
                    "stage": stage, "label": label,
                    "evidence": rel(Path(previous_geometry_evidence))}

    if cutoff <= 0:
        raise BuildError("cutoff could not be resolved from validated evidence")
    if not source_final.exists() or sha(source_final) != source_final_sha:
        raise BuildError("source final frame is missing or changed")
    if not source_wfn.exists() or sha(source_wfn) != source_wfn_sha:
        raise BuildError("source WFN is missing or changed")
    single = frame.read_single_frame(source_final)
    if len(single["atoms"]) != UPA_ATOMS:
        raise BuildError("source final frame is not a 46-atom single frame")
    if [a[0] for a in single["atoms"]] != reference_elements():
        raise BuildError("source final frame element order differs")

    job = f"upa_neutral_c1_prod_{label}_{stage}"
    project = f"phase26_{job}"
    run_dir = _stage_dir(label, stage, outdir)
    stale = _stale(run_dir)
    if stale:
        raise BuildError(f"{rel(run_dir)} already has artefacts: {stale}")
    run_dir.mkdir(parents=True, exist_ok=True)
    trust_value = None
    if trust not in (None, "", "default"):
        try:
            trust_value = float(trust)
        except (TypeError, ValueError):
            trust_value = None
    header = (
        f"# Phase 26 Neutral UPA production stage {stage} ({label})\n"
        f"# Geometry: last frame of {provenance['kind']} job "
        f"{provenance['job_id']} ({rel(source_final)}, SHA-256 {source_final_sha})\n"
        f"# WFN: {rel(source_wfn)} (SHA-256 {source_wfn_sha})\n"
        f"# SCF_GUESS RESTART; MAX_ITER {max_iter}; four-criterion convergence.\n"
        "# PROJECT and the input basename deliberately differ.\n")
    text = renderer.render_upa(project, single["atoms"], cutoff=cutoff,
                               optimizer=optimizer, trust_radius=trust_value,
                               max_iter=max_iter, header=header,
                               restart_guess=True)
    # The input basename is the job id (no PROJECT prefix): this is exactly the
    # mismatch Phase 26 must support.
    inp = run_dir / f"{job}.inp"
    inp.write_text(text, encoding="utf-8", newline="\n")
    summary = base.read_input(inp)
    if summary["n_atoms"] != UPA_ATOMS or summary["charge"] != "0" or \
            summary["multiplicity"] != "1":
        raise BuildError("rendered input is not neutral 46-atom UPA")
    delta = frame.max_delta(single["atoms"], summary["atoms"])
    if delta is None or delta > 1e-5:
        raise BuildError(f"rendered coordinates differ from the source frame: {delta}")

    wfn_copy = run_dir / f"{project}-RESTART.wfn"
    if write_wfn:
        wfn_copy.write_bytes(source_wfn.read_bytes())
        if sha(wfn_copy) != source_wfn_sha:
            raise BuildError("copied WFN SHA does not match the source")
    entry = {"project": project, "job_id": job, "stage": stage, "label": label,
             "wfn_path": rel(wfn_copy), "wfn_sha256": source_wfn_sha,
             "source_job_id": provenance.get("job_id", ""),
             "source_wfn": rel(source_wfn),
             "source_final_xyz": rel(source_final),
             "source_final_xyz_sha256": source_final_sha,
             "provenance": provenance, "utc": utc_now()}
    allowlist = Path(outdir) / ALLOWLIST
    _write_allowlist(allowlist, entry)
    row = {
        "label": label, "stage": stage, "job_id": job, "project": project,
        "optimizer": optimizer,
        "trust_radius_A": "" if trust_value is None else f"{trust_value:g}",
        "max_iter": max_iter, "cutoff_Ry": summary["cutoff_Ry"],
        "rel_cutoff_Ry": summary["rel_cutoff_Ry"], "n_atoms": UPA_ATOMS,
        "run_dir": rel(run_dir), "input": rel(inp), "input_sha256": sha(inp),
        "input_wfn": rel(wfn_copy), "input_wfn_sha256": source_wfn_sha,
        "source_final_xyz": rel(source_final),
        "source_final_xyz_sha256": source_final_sha,
        "source_wfn": rel(source_wfn), "source_wfn_sha256": source_wfn_sha,
        "provenance": json.dumps(provenance),
        "evidence_kind": "screen_qc" if stage == "s1" else "geometry_evidence",
        "status": "WAIT_RUN",
    }
    plan = Path(outdir) / "production_plan.csv"
    existing = []
    if plan.exists():
        with plan.open(encoding="utf-8-sig", newline="") as fh:
            existing = list(csv.DictReader(fh))
    existing = [r for r in existing
                if not (r.get("label") == label and r.get("stage") == stage)]
    existing.append(row)
    plan.parent.mkdir(parents=True, exist_ok=True)
    with plan.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(row))
        writer.writeheader()
        writer.writerows(existing)
    return {"status": "BUILT", "row": row, "plan": plan,
            "plan_sha256": sha(plan), "input": inp, "run_dir": run_dir,
            "wfn": wfn_copy, "allowlist": allowlist,
            "allowlist_sha256": sha(allowlist), "cutoff_Ry": cutoff}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p = ap.add_argument_group("stage")
    ap.add_argument("--label", required=True, choices=("A", "B", "C", "D"))
    ap.add_argument("--stage", required=True, choices=STAGES)
    ap.add_argument("--screen-qc", default=None)
    ap.add_argument("--previous-qc", default=None)
    ap.add_argument("--previous-geometry-evidence", default=None)
    ap.add_argument("--fingerprint", required=True)
    ap.add_argument("--max-iter", type=int, default=STAGE_MAX_ITER)
    ap.add_argument("--outdir", default=str(OUTDIR.relative_to(ROOT)))
    ap.add_argument("--no-copy-wfn", action="store_true")
    args = ap.parse_args(argv)
    try:
        info = build_stage(
            args.label, args.stage, fingerprint_path=_rooted(args.fingerprint),
            screen_qc_path=_rooted(args.screen_qc) if args.screen_qc else None,
            previous_qc_path=_rooted(args.previous_qc) if args.previous_qc else None,
            previous_geometry_evidence=_rooted(args.previous_geometry_evidence)
            if args.previous_geometry_evidence else None,
            outdir=_rooted(args.outdir), max_iter=args.max_iter,
            write_wfn=not args.no_copy_wfn)
    except (BuildError, screen_qc.ScreenQcError, wfn_qc.WfnError,
            fp.FingerprintError, p24geo.GeometryError, frame.FrameError) as exc:
        raise SystemExit(str(exc))
    print(json.dumps({k: info[k] for k in ("status",) if k in info} |
                     {"input": rel(info["input"]) if info.get("input") else None,
                      "run_dir": rel(info["run_dir"]) if info.get("run_dir") else None,
                      "wfn": rel(info["wfn"]) if info.get("wfn") else None,
                      "cutoff_Ry": info.get("cutoff_Ry")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
