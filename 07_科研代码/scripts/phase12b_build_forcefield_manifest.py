#!/usr/bin/env python3
"""Phase 12B B4: build an auditable MOF-808 force-field manifest from Pan et al. 2025.

Every numeric parameter is transcribed from the local supporting-information PDF
(Tables S1-S5) and then re-checked against the extracted PDF text. The manifest
separates "value is present in the local SI" from "provenance of that value is
verified"; the latter is NOT fully true for the partial charges and for the Zr LJ
attribution, because Pan 2025 points to its previous work (Frank & Paesani 2024) for
the force-field construction, and that full text is not in the workspace.

Run from the project root.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path.insert(0, str(LOCAL))

SI_PDF = ROOT / "01_科研文献" / "Phase12_补充资料" / "MD" / "supporting_information" / \
    "Pan_2025_MOF808_ion_uptake_SI_10.1039-d5sc01596k.pdf"
OUTDIR = ROOT / "04_MOF_MCOF" / "Phase12B_力场与DFT方法"

# Table S1: atom name, atom type, charge (e), epsilon (kcal/mol), sigma/2 (A)
NONBONDED = [
    ("Zr", "Zr", 1.565694, 0.069000, 1.391500),
    ("c", "c", 0.143236, 0.086000, 1.700000),
    ("c2", "c2", 0.262510, 0.086000, 1.700000),
    ("ca1", "ca", -0.066223, 0.086000, 1.700000),
    ("ca2", "ca", -0.127265, 0.086000, 1.700000),
    ("ha", "ha", 0.061341, 0.015000, 1.300000),
    ("ho", "ho", 0.335613, 0.000000, 0.000000),
    ("h", "h", 0.247635, 0.015000, 1.210700),
    ("o1", "o1", -0.389495, 0.210000, 1.480000),
    ("o2", "o2", -0.260281, 0.210000, 1.480000),
    ("oh", "oh", -0.703638, 0.210000, 1.480000),
    ("o", "o", -0.813039, 0.210000, 1.480000),
]

# Table S2: bond type, K (kcal/mol/A^2), r0 (A)
BONDS = [
    ("Zr-o1", 151.029, 2.428), ("Zr-o2", 151.029, 2.428),
    ("Zr-oh", 150.014, 2.328), ("Zr-o", 152.172, 2.328),
    ("oh-ho", 742.800, 0.973), ("c-ca", 691.800, 1.491),
    ("c2-h", 639.400, 1.105), ("c-o1", 1275.000, 1.218),
    ("c2-o2", 1275.000, 1.218), ("ca-ca", 922.200, 1.398),
    ("ca-ha", 691.600, 1.086),
]

# Table S3: angle type, K (kcal/mol/rad^2), theta0 (deg). Multi-range entries are
# kept as distinct rows exactly as printed in the SI.
ANGLES = [
    ("Zr-o1-c", 101.29, 123.42), ("Zr-o2-c2", 101.29, 123.42),
    ("Zr-oh-ho", 127.70, 95.23), ("Zr-oh-Zr", 112.70, 109.52),
    ("Zr-o-Zr", 103.20, 93.90), ("o1-Zr-o1", 104.81, 67.06),
    ("o2-Zr-o2", 104.81, 67.06),
    ("o1-Zn-o2 [60<theta<85]", 104.81, 67.06),
    ("o1-Zn-o2 [105<theta<125]", 107.85, 115.33),
    ("o1-Zr-o [67<theta<95]", 106.53, 67.29),
    ("o1-Zr-o [130<theta<155]", 103.32, 134.72),
    ("o2-Zr-o [67<theta<95]", 106.53, 67.29),
    ("o2-Zr-o [130<theta<155]", 103.32, 134.72),
    ("o1-Zr-oh [67<theta<95]", 101.25, 74.98),
    ("o1-Zr-oh [130<theta<155]", 100.20, 130.04),
    ("o2-Zr-oh [67<theta<95]", 101.25, 74.98),
    ("o2-Zr-oh [130<theta<155]", 100.20, 130.04),
    ("o-Zr-oh", 100.17, 57.33), ("oh-Zr-oh", 100.82, 92.91),
    ("o-Zr-o", 103.18, 102.02), ("c-ca-ca", 128.60, 120.30),
    ("ca-c-o1", 137.40, 122.60), ("h-c2-o2", 107.40, 123.65),
    ("ca-ca-ca", 133.20, 120.00), ("ca-ca-ha", 96.40, 119.90),
    ("o1-c-o1", 155.80, 130.20), ("o2-c2-o2", 155.80, 130.25),
]

# Table S4: dihedral type, K (kcal/mol), chi (deg), N
DIHEDRALS = [
    ("Zr-o2-c2-h", 0.0000, 0.00, 2), ("Zr-o1-c-ca", 0.0000, 0.00, 2),
    ("Zr-o1-c-o1", 0.0000, 0.00, 2), ("Zr-o2-c2-o2", 0.0000, 0.00, 2),
    ("Zr-o-Zr-oh", 0.0000, 0.00, 2), ("Zr-o-Zr-o", 0.0000, 0.00, 2),
    ("Zr-oh-Zr-o", 0.0000, 0.00, 2), ("Zr-oh-Zr-oh", 0.0000, 0.00, 2),
    ("o1-Zr-o1-c", 0.0000, 0.00, 2), ("o1-Zr-o2-c2", 0.0000, 0.00, 2),
    ("o1-Zr-oh-ho", 0.0000, 0.00, 2), ("o2-Zr-o2-c2", 0.0000, 0.00, 2),
    ("o2-Zr-o1-c", 0.0000, 0.00, 2), ("o2-Zr-oh-ho", 0.0000, 0.00, 2),
    ("o1-Zr-o-Zr", 0.0000, 0.00, 2), ("o2-Zr-o-Zr", 0.0000, 0.00, 2),
    ("o1-Zr-oh-Zr", 0.0000, 0.00, 2), ("o2-Zr-oh-Zr", 0.0000, 0.00, 2),
    ("o-Zr-oh-ho", 0.0000, 0.00, 2), ("oh-Zr-oh-ho", 0.0000, 0.00, 2),
    ("o-Zr-o1-c", 0.0000, 0.00, 2), ("o-Zr-o2-c2", 0.0000, 0.00, 2),
    ("oh-Zr-o1-c", 0.0000, 0.00, 2), ("oh-Zr-o2-c2", 0.0000, 0.00, 2),
    ("c-ca-ca-ca", 3.6250, 180.00, 2), ("c-ca-ca-ha", 3.6250, 180.00, 2),
    ("ca-ca-ca-ca", 3.6250, 180.00, 2), ("ca-ca-ca-ha", 3.6250, 180.00, 2),
    ("o1-c-ca-ca", 1.0000, 180.00, 2),
]

# Table S5: improper type, K (kcal/mol), chi (deg), N
IMPROPERS = [
    ("c-ca-o1-o1", 1.1000, 180.00, 2),
    ("ca-c-ca-ca", 1.1000, 180.00, 2),
    ("ca-ca-ca-ha", 1.1000, 180.00, 2),
]

SETTINGS = [
    ("framework_flexibility", "flexible", "", "all", "SI §1.1", "Pan 2025 SI",
     "explicit statement", "VERIFIED_LOCAL", "NOT_APPLICABLE",
     "Flexible MOF-808 force field; bonded terms retained."),
    ("bonded_fitting_method", "genetic algorithm (GA) re-fitting", "", "SBU O-Zr-O",
     "SI §1.1, refs 2-3", "Pan 2025 SI", "explicit statement", "VERIFIED_LOCAL", "NO",
     "Multiple O-Zr-O reference angles included; no independent re-fit performed here."),
    ("partial_charge_method", "NOT STATED in Pan 2025 main/SI", "e", "all framework atoms",
     "not found in local SI", "Pan 2025 SI", "not documented locally", "NOT_VERIFIED_LOCAL", "NO",
     "Phase 12A annotated 'CM5'; this Phase 12B check could not find CM5 in the local Pan 2025 files. Provenance is likely in Frank & Paesani 2024 (SI ref 1), which is not in the workspace."),
    ("charge_sum_check", "NOT COMPUTED", "e", "all framework atoms", "Tables S1", "Pan 2025 SI",
     "not stated", "NOT_VERIFIED_LOCAL", "NO",
     "Net framework charge must be checked against the chosen node termination before any electrostatics run."),
    ("electronic_structure_level_for_fit", "NOT STATED in local SI", "", "SBU/BTC",
     "not found in local SI", "Pan 2025 SI", "not documented locally", "NOT_VERIFIED_LOCAL", "NO",
     "Phase 12A annotated omega B97X-D/def2-TZVP; not verifiable from the local Pan 2025 files."),
    ("Zr_LJ_parameter_origin", "value from Table S1; UFF attribution NOT STATED locally", "", "Zr",
     "Table S1", "Pan 2025 SI", "value transcribed", "VALUE_LOCAL_ONLY", "NO",
     "epsilon=0.069 kcal/mol, sigma/2=1.3915 A. Phase 12A annotated UFF; not verifiable locally."),
    ("water_model", "TIP4P-Ew", "", "water", "SI §1.2, ref 4", "Pan 2025 SI",
     "explicit statement", "VERIFIED_LOCAL", "LITERATURE",
     "Four-site rigid water model."),
    ("alkali_ion_LJ", "Joung & Cheatham 2008 parameters for TIP4P-Ew", "", "Li, Na, K",
     "SI §1.2, ref 5", "Pan 2025 SI", "explicit statement", "VERIFIED_LOCAL", "LITERATURE",
     "Ion parameters taken from the cited validated set."),
    ("cross_LJ_rule", "Lorentz-Berthelot", "", "host-guest and guest-guest",
     "SI §1.2, ref 6", "Pan 2025 SI", "explicit statement", "VERIFIED_LOCAL", "NO",
     "Mixing rule explicit; no project-specific cross-term refit."),
    ("guest_MOF_cross_terms_for_drugs", "NOT PROVIDED", "", "UPA/budesonide/ellagic acid",
     "not in Pan 2025", "Pan 2025 SI", "not applicable", "MISSING", "NO",
     "Pan 2025 provides no drug parameters or drug-MOF cross terms."),
    ("md_software", "LAMMPS (with MBX C++ library for MB-pol/MB-nrg)", "", "system",
     "SI §1.3, ref 22", "Pan 2025 SI", "explicit statement", "VERIFIED_LOCAL", "NO",
     "MBX only needed for the MB-pol/MB-nrg comparison branch."),
    ("supercell", "1 x 1 x 1 unit cell", "", "framework", "SI §1.3", "Pan 2025 SI",
     "explicit statement", "VERIFIED_LOCAL", "NO", ""),
    ("lattice_a_100K", "35.0803 +/- 0.0001 (simulation); 35.0764(10) (experiment)", "A", "cell",
     "SI Table S6", "Pan 2025 SI", "value transcribed", "VERIFIED_LOCAL", "NO",
     "NPT at 100.15 K for the lattice comparison."),
    ("ensemble", "NPT", "", "system", "SI §1.3", "Pan 2025 SI", "explicit statement",
     "VERIFIED_LOCAL", "NO", ""),
    ("temperature", "298", "K", "system", "SI §1.3", "Pan 2025 SI", "explicit statement",
     "VERIFIED_LOCAL", "NO", ""),
    ("pressure", "1", "atm", "system", "SI §1.3", "Pan 2025 SI", "explicit statement",
     "VERIFIED_LOCAL", "NO", ""),
    ("thermostat", "Nose-Hoover chain length 4, tau=0.1 ps", "", "system", "SI §1.3",
     "Pan 2025 SI", "explicit statement", "VERIFIED_LOCAL", "NO", ""),
    ("barostat", "Nose-Hoover chain length 3, tau=1 ps", "", "system", "SI §1.3",
     "Pan 2025 SI", "explicit statement", "VERIFIED_LOCAL", "NO", ""),
    ("integrator", "velocity-Verlet", "", "system", "SI §1.3", "Pan 2025 SI",
     "explicit statement", "VERIFIED_LOCAL", "NO", ""),
    ("timestep", "1", "fs", "system", "SI §1.3", "Pan 2025 SI", "explicit statement",
     "VERIFIED_LOCAL", "NO", ""),
    ("LJ_cutoff_TIP4P-Ew", "12", "A", "nonbonded", "SI §1.3", "Pan 2025 SI",
     "explicit statement", "VERIFIED_LOCAL", "NO", ""),
    ("Coulomb_cutoff_TIP4P-Ew", "10", "A", "nonbonded", "SI §1.3", "Pan 2025 SI",
     "explicit statement", "VERIFIED_LOCAL", "NO", ""),
    ("long_range_electrostatics", "PPPM (LAMMPS)", "", "nonbonded", "SI §1.3, ref 26",
     "Pan 2025 SI", "explicit statement", "VERIFIED_LOCAL", "NO", ""),
    ("MBpol_MBnrg_cutoff", "9", "A", "nonbonded", "SI §1.3", "Pan 2025 SI",
     "explicit statement", "VERIFIED_LOCAL", "NO", "Both LJ and Coulomb; PME via MBX."),
    ("water_accessible_volume", "31110.21", "A^3", "pore", "SI §1.3", "Pan 2025 SI",
     "value transcribed", "VERIFIED_LOCAL", "NO", "Materials Studio estimate."),
    ("water_molecules_per_cell", "~2040", "molecules", "pore", "SI §1.3", "Pan 2025 SI",
     "derived from bulk density 0.997 g/cm3", "VERIFIED_LOCAL", "NO", "Approximate."),
    ("initial_configuration", "PACKMOL", "", "guests", "SI §1.3, refs 30-31", "Pan 2025 SI",
     "explicit statement", "VERIFIED_LOCAL", "NO", ""),
    ("annealing_protocol", "NPT 1000 K 20 ps; 500 K 20 ps; 298 K 100 ps", "", "system",
     "SI §1.3", "Pan 2025 SI", "explicit statement", "VERIFIED_LOCAL", "NO", ""),
    ("PMF_sampling", "1-2 ns NPT per window; length chosen for convergence", "", "PMF",
     "SI §1.3", "Pan 2025 SI", "explicit statement", "VERIFIED_LOCAL", "NO",
     "No project PMF was run; this is a literature protocol."),
    ("hydration_free_energy_method", "FDTI/FEP in LAMMPS patched with PLUMED; delta=0.002",
     "", "ions", "SI §2, refs 32-36", "Pan 2025 SI", "explicit statement",
     "VERIFIED_LOCAL", "NO", "11 lambda points vdW, 6 lambda points recharge, softcore."),
    ("error_estimate", "95% confidence intervals reported for free energies", "", "all",
     "SI Tables S7 etc.", "Pan 2025 SI", "explicit statement", "VERIFIED_LOCAL", "NO",
     "Statistical error only; force-field model error not included."),
    ("data_availability", "trajectories available from authors upon request", "", "all",
     "main text", "Pan 2025", "explicit statement", "VERIFIED_LOCAL", "NO",
     "No local trajectory or input deck; exact reproduction needs author files."),
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def si_text() -> str:
    import pymupdf
    document = pymupdf.open(SI_PDF)
    return "\n".join(page.get_text() for page in document)


def main() -> int:
    if not SI_PDF.is_file():
        raise SystemExit(f"missing Pan 2025 SI: {SI_PDF}")
    text = si_text()
    text_normalized = text.replace("\u2212", "-").replace("−", "-")

    rows: list[dict] = []
    transcription_failures: list[str] = []

    def add(kind, name, value, unit, atom_types, source, acquisition, verification, note,
            extra="") -> None:
        rows.append({
            "parameter_name": name, "parameter_class": kind, "value": value, "unit": unit,
            "atom_types": atom_types, "source_location": source,
            "source_document": "Pan et al. 2025 Chem. Sci. 16, 12129 (DOI 10.1039/d5sc01596k), SI",
            "acquisition_method": acquisition,
            "value_present_in_local_source": verification,
            "independently_validated_by_project": "NO",
            "notes": note, "extra": extra,
        })

    for name, atom_type, charge, epsilon, sigma in NONBONDED:
        present = all(str(v) in text_normalized for v in (f"{charge:.6f}" if isinstance(charge, float) else str(charge),
                                                          f"{epsilon:.6f}", f"{sigma:.6f}"))
        if not present:
            transcription_failures.append(f"S1:{name}")
        add("nonbonded_charge_LJ", f"charge:{name}", charge, "e", atom_type, "SI Table S1",
            "transcribed from published table", "YES" if present else "NO",
            "Charge provenance method is not stated in the local SI.", f"epsilon={epsilon} kcal/mol; sigma/2={sigma} A")
        add("nonbonded_charge_LJ", f"epsilon:{name}", epsilon, "kcal/mol", atom_type, "SI Table S1",
            "transcribed from published table", "YES" if present else "NO", "")
        add("nonbonded_charge_LJ", f"sigma_half:{name}", sigma, "A", atom_type, "SI Table S1",
            "transcribed from published table", "YES" if present else "NO",
            "SI column header is sigma/2 (LJ radius), not sigma.")

    for name, k, r0 in BONDS:
        present = f"{k:.3f}" in text_normalized and f"{r0:.3f}" in text_normalized
        if not present:
            transcription_failures.append(f"S2:{name}")
        add("bond", name, f"K={k}; r0={r0}", "kcal/mol/A^2; A", name, "SI Table S2",
            "transcribed from published table", "YES" if present else "NO", "")

    for name, k, theta in ANGLES:
        present = f"{k:.2f}" in text_normalized and f"{theta:.2f}" in text_normalized
        if not present:
            transcription_failures.append(f"S3:{name}")
        note = "SI prints 'o1-Zn-o2'; Zn is treated as an SI typo for Zr." if "Zn" in name else ""
        add("angle", name, f"K={k}; theta0={theta}", "kcal/mol/rad^2; deg", name, "SI Table S3",
            "transcribed from published table", "YES" if present else "NO", note)

    for name, k, chi, n in DIHEDRALS:
        present = f"{k:.4f}" in text_normalized and f"{chi:.2f}" in text_normalized
        if not present:
            transcription_failures.append(f"S4:{name}")
        add("dihedral", name, f"K={k}; chi={chi}; N={n}", "kcal/mol; deg; -", name, "SI Table S4",
            "transcribed from published table", "YES" if present else "NO", "")

    for name, k, chi, n in IMPROPERS:
        present = f"{k:.4f}" in text_normalized and f"{chi:.2f}" in text_normalized
        if not present:
            transcription_failures.append(f"S5:{name}")
        add("improper", name, f"K={k}; chi={chi}; N={n}", "kcal/mol; deg; -", name, "SI Table S5",
            "transcribed from published table", "YES" if present else "NO", "")

    for name, value, unit, atoms, source, document, acquisition, verification, validation, note in SETTINGS:
        add("protocol_setting", name, value, unit, atoms, source, acquisition, verification, note,
            extra=f"independent_validation={validation}; document={document}")

    OUTDIR.mkdir(parents=True, exist_ok=True)
    out_csv = OUTDIR / "Phase12B_MOF808_forcefield_manifest.csv"
    with out_csv.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    manifest = {
        "schema_version": "1.0",
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_pdf": SI_PDF.relative_to(ROOT).as_posix(),
        "source_pdf_sha256": sha256(SI_PDF),
        "row_counts": {
            "nonbonded_rows": len(NONBONDED) * 3,
            "bond_rows": len(BONDS),
            "angle_rows": len(ANGLES),
            "dihedral_rows": len(DIHEDRALS),
            "improper_rows": len(IMPROPERS),
            "protocol_rows": len(SETTINGS),
            "total": len(rows),
        },
        "transcription_failures": transcription_failures,
        "provenance_gaps": [
            "Partial-charge derivation method (e.g. CM5) is NOT stated in the local Pan 2025 main text or SI.",
            "Electronic-structure level used for the GA bonded-parameter fit is NOT stated in the local files.",
            "The UFF attribution for the Zr LJ parameters is NOT stated in the local files.",
            "Pan 2025 SI §1.1 states the force field is based on Frank & Paesani 2024 (SI ref 1); that full text is not in the workspace.",
            "No drug parameters and no drug-MOF cross terms are provided; production drug MD/PMF remains blocked.",
        ],
        "validation_status": {
            "framework_water_ion_parameters": "TRANSCRIBED_AND_TEXT_VERIFIED_LOCAL",
            "project_reproduction_of_Pan_2025": "NOT_RUN_SOFTWARE_AND_FULL_METHOD_PROVENANCE_MISSING",
            "independent_validation": "NO",
        },
    }
    (OUTDIR / "Phase12B_MOF808_forcefield_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({"rows": len(rows), "transcription_failures": transcription_failures,
                      "out": str(out_csv)}, ensure_ascii=False, indent=2))
    return 0 if not transcription_failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
