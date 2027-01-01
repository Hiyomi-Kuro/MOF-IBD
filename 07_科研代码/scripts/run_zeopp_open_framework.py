#!/usr/bin/env python3
"""Run gated Zeo++ geometry calculations on one source-deposited CIF model.

This runner records the exact input/model provenance, Zeo++ commands, raw
outputs, stdout/stderr, exit codes, parsed values, and file hashes. Its model
metadata gate does not replace the required crystallographic/chemical review.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
if LOCAL.exists():
    sys.path.insert(0, str(LOCAL))
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))
sys.path.insert(0, str(ROOT / "07_科研代码" / "tests" / "fixtures" / "zeopp_edi"))
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))

import gemmi
from deep_cif_audit import audit_cif
from mof_ibd.crystal_geometry import pore_model_gate, pore_result_gate, zeo_res_record
from mof_ibd.structure_import import select_coordinate_block
from mof_ibd.zeopp_normalization import (
    cell_molar_mass_g_mol,
    composition_density_g_cm3,
    composition_normalized_metrics,
)
from parsers import AVolumeParser, ChannelParser, PoresSizeDistParser, SurfaceAreaParser
from mof_ibd.zeopp_runtime import default_binary


RADIUS_FILE = "framework_CCDC_radii.rad"
RADIUS_TEXT = "H 1.09\nC 1.70\nO 1.52\nZr 2.00\n"
RADIUS_DEFINITION = (
    "Explicit Zeo++ built-in CCDC-table values from pinned source networkinfo.cc: "
    "H 1.09, C 1.70, O 1.52, Zr 2.00 Å; copied to a .rad file and passed with -r."
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def parse_atom_sites(cif_path: Path, data_block_name: str | None = None) -> tuple[list[float], list[str]]:
    document = gemmi.cif.read_file(str(cif_path))
    block = select_coordinate_block(document, data_block_name)
    structure = gemmi.make_small_structure_from_block(block)
    return [float(site.occ) for site in structure.sites], [str(site.disorder_group) for site in structure.sites]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--binary", type=Path, default=None,
                    help="Zeo++ executable (default: platform runtime or MOF_IBD_ZEOOP_BINARY)")
    ap.add_argument("--cygwin-bin", type=Path, default=None,
                    help="optional Windows Cygwin runtime directory to prepend to PATH")
    ap.add_argument("--cif", type=Path, required=True)
    ap.add_argument("--model-record", type=Path, required=True, help="JSON provenance and guest-treatment record")
    ap.add_argument("--outdir", type=Path, required=True)
    ap.add_argument("--prefix", default=None, help="short output-name prefix; defaults to model_record.output_prefix")
    ap.add_argument("--radius-file", type=Path, default=None, help="explicit Zeo++ radius file; defaults to the EHU-30 set")
    ap.add_argument("--radius-description", default=None, help="source and values for the explicit radius set")
    ap.add_argument("--area-samples", type=int, default=200_000, help="Monte Carlo points per atom")
    ap.add_argument("--volume-samples", type=int, default=500_000, help="Monte Carlo points per unit cell")
    ap.add_argument("--psd-samples", type=int, default=50_000, help="Monte Carlo points per unit cell")
    ap.add_argument("--sensitivity-area-samples", type=int, default=100_000, help="Monte Carlo points per atom at 1.0/1.5 A sensitivity probes")
    ap.add_argument("--sensitivity-volume-samples", type=int, default=100_000, help="Monte Carlo points per unit cell at 1.0/1.5 A sensitivity probes")
    ap.add_argument(
        "--provisional-model-only", action="store_true",
        help="allow a documented PERIODIC_DFT model to run with expert approval and batch match still pending",
    )
    args = ap.parse_args()

    source_cif = args.cif.resolve()
    binary = (args.binary if args.binary is not None else default_binary(ROOT)).resolve()
    outdir = args.outdir.resolve()
    model_record = json.loads(args.model_record.read_text(encoding="utf-8"))
    if not source_cif.is_file() or not binary.is_file():
        raise SystemExit(f"CIF or Zeo++ executable is missing: {binary}")
    if outdir.exists() and any(outdir.iterdir()):
        raise SystemExit(f"refusing to overwrite a non-empty run directory: {outdir}")
    if min(args.area_samples, args.volume_samples, args.psd_samples,
           args.sensitivity_area_samples, args.sensitivity_volume_samples) <= 0:
        raise SystemExit("all Monte Carlo sample counts must be positive")

    raw_hash = sha256(source_cif)
    if model_record.get("source_cif_sha256", "").lower() != raw_hash:
        raise SystemExit("model-record source_cif_sha256 does not match the input CIF")
    data_block_name = model_record.get("data_block_name")
    audit = audit_cif(source_cif, data_block_name)
    occupancies, disorder_groups = parse_atom_sites(source_cif, data_block_name)
    model_gate = pore_model_gate(model_record, occupancies, disorder_groups)
    if not audit["pore_calculation_readiness"]["eligible"] or not model_gate.eligible:
        raise SystemExit("CIF/model gate rejected input: " + "; ".join(model_gate.reasons))
    chemistry_review = model_record.get("chemistry_connectivity_review", {})
    review_status = str(chemistry_review.get("status", "")).upper()
    if args.provisional_model_only:
        provisional_requirements = {
            "model_type": str(model_record.get("model_type", "")).upper() == "PERIODIC_DFT",
            "chemistry_status": review_status == "PROVISIONAL_MODEL_CHEMISTRY",
            "documented_evidence": bool(str(chemistry_review.get("evidence", "")).strip()),
            "expert_approval_pending": model_record.get("expert_approval_pending") is True,
            "batch_match_pending": model_record.get("batch_match_status") == "PENDING_BATCH_MATCH",
            "candidate_not_associated": model_record.get("candidate_association", "NOT_ESTABLISHED") == "NOT_ESTABLISHED",
        }
        failed = [name for name, passed in provisional_requirements.items() if not passed]
        if failed:
            raise SystemExit("provisional model-only gate rejected input: " + ", ".join(failed))
    elif review_status != "PASS" or not str(chemistry_review.get("reviewer", "")).strip():
        raise SystemExit("independent chemistry/connectivity review must PASS with a named reviewer before strict pore metrics")

    cell_counts = audit["symmetry_expansion"]["occupancy_weighted_atoms_per_conventional_cell"]
    cell_mass = cell_molar_mass_g_mol(cell_counts)
    cell_volume_A3 = float(audit["unit_cell"]["volume_A3_calculated_from_cell"])
    composition_density = composition_density_g_cm3(cell_mass, cell_volume_A3)

    outdir.mkdir(parents=True, exist_ok=True)
    prefix = args.prefix or model_record.get("output_prefix") or "framework"
    if not prefix.replace("_", "").replace("-", "").isalnum():
        raise SystemExit("output prefix may contain only letters, digits, hyphens, and underscores")
    input_copy = outdir / "source_model.cif"
    shutil.copy2(source_cif, input_copy)
    if sha256(input_copy) != raw_hash:
        raise SystemExit("copied CIF hash mismatch")
    if args.radius_file:
        radius_source = args.radius_file.resolve()
        if not radius_source.is_file():
            raise SystemExit(f"radius file is missing: {radius_source}")
        radius_path = outdir / radius_source.name
        shutil.copy2(radius_source, radius_path)
        radius_file = radius_path.name
    else:
        radius_file = RADIUS_FILE
        (outdir / radius_file).write_text(RADIUS_TEXT, encoding="ascii", newline="\n")
    radius_description = args.radius_description or model_record.get("atom_radii_definition") or RADIUS_DEFINITION
    model_path = outdir / "model_record.json"
    model_path.write_text(json.dumps(model_record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (outdir / "cif_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    env = os.environ.copy()
    runtime_dirs = [str(binary.parent)]
    if args.cygwin_bin is not None:
        runtime_dirs.insert(0, str(args.cygwin_bin.resolve()))
    env["PATH"] = os.pathsep.join(runtime_dirs + [env.get("PATH", "")])
    commands = [
        ("res", ["-res", f"{prefix}.res"], f"{prefix}.res", "res"),
        ("chan_probe_1p0", ["-chan", "1.0", f"{prefix}_chan_1p0.chan"], f"{prefix}_chan_1p0.chan", "chan"),
        ("chan_probe_1p2", ["-chan", "1.2", f"{prefix}_chan_1p2.chan"], f"{prefix}_chan_1p2.chan", "chan"),
        ("chan_probe_1p5", ["-chan", "1.5", f"{prefix}_chan_1p5.chan"], f"{prefix}_chan_1p5.chan", "chan"),
        ("sa_1p0_sensitivity", ["-sa", "1.0", "1.0", str(args.sensitivity_area_samples), f"{prefix}_sa_1p0.sa"], f"{prefix}_sa_1p0.sa", "sa"),
        ("sa_1p2_main", ["-sa", "1.2", "1.2", str(args.area_samples), f"{prefix}_sa_1p2.sa"], f"{prefix}_sa_1p2.sa", "sa"),
        ("sa_1p5_sensitivity", ["-sa", "1.5", "1.5", str(args.sensitivity_area_samples), f"{prefix}_sa_1p5.sa"], f"{prefix}_sa_1p5.sa", "sa"),
        ("vol_1p0_sensitivity", ["-vol", "1.0", "1.0", str(args.sensitivity_volume_samples), f"{prefix}_vol_1p0.vol"], f"{prefix}_vol_1p0.vol", "vol"),
        ("vol_1p2_main", ["-vol", "1.2", "1.2", str(args.volume_samples), f"{prefix}_vol_1p2.vol"], f"{prefix}_vol_1p2.vol", "vol"),
        ("vol_1p5_sensitivity", ["-vol", "1.5", "1.5", str(args.sensitivity_volume_samples), f"{prefix}_vol_1p5.vol"], f"{prefix}_vol_1p5.vol", "vol"),
        ("psd_1p2_main", ["-psd", "1.2", "1.2", str(args.psd_samples), f"{prefix}_psd_1p2.psd_histo"], f"{prefix}_psd_1p2.psd_histo", "psd"),
    ]
    records: list[dict] = []
    for label, option_args, output_name, parser_kind in commands:
        argv = [str(binary), "-ha", "-r", radius_file, *option_args, "source_model.cif"]
        completed = subprocess.run(
            argv, cwd=outdir, env=env, capture_output=True, text=True, errors="replace", timeout=900, check=False,
        )
        (outdir / f"{label}.stdout.txt").write_text(completed.stdout, encoding="utf-8")
        (outdir / f"{label}.stderr.txt").write_text(completed.stderr, encoding="utf-8")
        if completed.returncode != 0:
            raise RuntimeError(
                f"{label} failed with exit code {completed.returncode}; "
                f"see {label}.stdout.txt and {label}.stderr.txt"
            )
        output = outdir / output_name
        if not output.is_file() or output.stat().st_size == 0:
            raise RuntimeError(f"{label} exited zero but output file is missing/empty: {output}")
        contents = output.read_text(encoding="utf-8", errors="replace")
        if parser_kind == "res":
            parsed = zeo_res_record(contents.strip())
        elif parser_kind == "chan":
            parsed = ChannelParser.parse(contents)
        elif parser_kind == "sa":
            parsed = SurfaceAreaParser.parse(contents)
        elif parser_kind == "vol":
            parsed = AVolumeParser.parse(contents)
        else:
            parsed = PoresSizeDistParser.parse(contents)
        records.append({
            "label": label,
            "parser_kind": parser_kind,
            "command": argv,
            "exit_code": completed.returncode,
            "output": output.name,
            "output_bytes": output.stat().st_size,
            "output_sha256": sha256(output),
            "parsed": parsed,
            "composition_normalized": (
                composition_normalized_metrics(
                    parser_kind, parsed, cell_molar_mass=cell_mass, cell_volume_A3=cell_volume_A3,
                )
                if parser_kind in {"sa", "vol"} else None
            ),
            "comparison": "not_performed_no_independent_same_settings_reference",
        })

    result = {
        "status": "PASS_REAL_OPEN_FRAMEWORK_MODEL_METHOD_VALIDATION_WITH_CELL_COMPOSITION_NORMALIZATION",
        "result_classification": "PASS_MODEL_POROSITY_PROVISIONAL" if args.provisional_model_only else "PASS_MODEL_POROSITY_EXPERT_REVIEWED",
        "scope": f"source-deposited {model_record['material']} crystal model; independent open-framework method validation, not a project-candidate or sample-specific pore measurement",
        "model": model_record,
        "input": {
            "path": str(source_cif), "copied_input": input_copy.name, "bytes": input_copy.stat().st_size,
            "sha256": raw_hash, "block": audit["input"]["data_block"],
            "formula": audit["reported_composition"], "unit_cell": audit["unit_cell"],
            "asymmetric_unit": audit["asymmetric_unit"],
        },
        "normalization": {
            "basis": "occupancy-weighted conventional-cell atom counts from the CIF symmetry audit",
            "atom_counts": cell_counts,
            "unit_cell_molar_mass_g_mol": cell_mass,
            "unit_cell_volume_A3": cell_volume_A3,
            "density_g_cm3_from_expanded_cell_composition": composition_density,
            "raw_zeopp_density_g_cm3": next(
                run["parsed"].get("Density") for run in records if run["parser_kind"] == "sa"
            ),
            "raw_density_interpretation": (
                "Zeo++ mass-specific fields are retained verbatim under parsed. Density and mass-specific ASA/AV "
                "are separately recomputed in composition_normalized from the audited full symmetry-expanded "
                "conventional-cell atom counts; raw m^2/g and cm^3/g values are not used as the accepted values."
            ),
        },
        "software": {
            "binary": str(binary), "binary_sha256": sha256(binary),
            "source_commit": "e4bb4db054bd3a8b11f1075e4bc48ae73bc22ba9",
            "high_accuracy_flag": "-ha", "guest_state": model_record["guest_state"],
            "atom_radii": radius_description, "radii_file": radius_file,
            "pore_diameter_definition": "Zeo++ .res: Di=largest included sphere, Df=largest free sphere, Dif=largest included sphere along free-sphere path; PLD alias uses Df and LCD alias uses Di.",
            "sampler_seed": "Zeo++ source default randSeed=994879221 from voronoicell.h for area/volume/PSD sampling; no CLI seed option is used by these operations.",
        },
        "analysis_settings": {
            "baseline_probe_and_channel_radius_A": 1.2,
            "accessible_surface_samples_per_atom": args.area_samples,
            "accessible_volume_samples_per_cell": args.volume_samples,
            "psd_samples_per_cell": args.psd_samples,
            "sensitivity_area_samples_per_atom": args.sensitivity_area_samples,
            "sensitivity_volume_samples_per_cell": args.sensitivity_volume_samples,
            "sensitivity_radii_A": [1.0, 1.2, 1.5],
        },
        "gate": {"cif_occupancy_disorder": audit["pore_calculation_readiness"], "model_provenance_guest_gate": model_gate.__dict__},
        "approval_state": {
            "chemistry_state": review_status,
            "expert_approval": "PENDING" if args.provisional_model_only else "RECORDED",
            "batch_match": model_record.get("batch_match_status", "PENDING_BATCH_MATCH"),
            "candidate_association": model_record.get("candidate_association", "NOT_ESTABLISHED"),
            "provisional_only": bool(args.provisional_model_only),
        },
        "runs": records,
    }
    scientific_gate = pore_result_gate({
        "status": "PASS", "material": model_record["material"], "model_id": model_record["model_id"],
        "phase_id": model_record["phase_id"], "source_phase_id": model_record["source_phase_id"],
        "source_url": model_record["source_url"], "source_cif_sha256": raw_hash,
        "program_commit": result["software"]["source_commit"], "atom_radii_definition": radius_description,
        "occupancy_gate_status": "PASS", "guest_state": model_record["guest_state"],
        "probe_radius_A": 1.2,
    }, aggregated_model_ids=[model_record["model_id"]])
    result["scientific_result_gate"] = scientific_gate.__dict__
    if not scientific_gate.eligible:
        raise RuntimeError("scientific result provenance gate rejected the result: " + "; ".join(scientific_gate.reasons))
    (outdir / "zeopp_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
