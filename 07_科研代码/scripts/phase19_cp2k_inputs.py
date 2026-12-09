#!/usr/bin/env python
"""Phase 19 CP2K input renderer (UPA molecule + ZrO2 SCF diagnostics).

Why a new renderer
------------------
Phase 18's ``phase18_build_upa_inputs.render_input`` hard-codes
``PSOLVER ANALYTIC`` and only supports ENERGY / GEO_OPT.  Phase 19 needs

* a Poisson-solver switch (ANALYTIC vs WAVELET) so the Phase 18 box
  sensitivity can be attributed to a solver artefact rather than to the box;
* ENERGY_FORCE (force convergence, not only total energy);
* VIBRATIONAL_ANALYSIS (Hessian);
* a fixed-value collective-variable constraint for the improper scan.

Nothing is executed here: this module only writes text.  Every keyword used
below is taken from the CP2K 2026.2 input reference; the ones that could not be
confirmed from a real run of this binary are exercised by a dedicated smoke test
(``phase19_cp2k_smoke.sh``) before any production scan is launched.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

# Verified against BASIS_MOLOPT / BASIS_MOLOPT_UCL / GTH_POTENTIALS of the CP2K
# 2026.2 installation (see 00_项目管理/Phase18_CP2K运行时探测.json).
BASIS_FAMILIES = {
    "TZV2P": {
        "H": ("TZV2P-MOLOPT-GTH", "GTH-PBE-q1"),
        "C": ("TZV2P-MOLOPT-GTH", "GTH-PBE-q4"),
        "N": ("TZV2P-MOLOPT-GTH", "GTH-PBE-q5"),
        "O": ("TZV2P-MOLOPT-GTH", "GTH-PBE-q6"),
        "F": ("TZV2P-MOLOPT-GTH", "GTH-PBE-q7"),
        "Zr": ("TZV2P-MOLOPT-SR-GTH", "GTH-PBE-q12"),
    },
    "TZVP": {
        "H": ("TZVP-MOLOPT-GTH", "GTH-PBE-q1"),
        "C": ("TZVP-MOLOPT-GTH", "GTH-PBE-q4"),
        "N": ("TZVP-MOLOPT-GTH", "GTH-PBE-q5"),
        "O": ("TZVP-MOLOPT-GTH", "GTH-PBE-q6"),
        "F": ("TZVP-MOLOPT-GTH", "GTH-PBE-q7"),
        "Zr": ("TZVP-MOLOPT-SR-GTH", "GTH-PBE-q12"),
    },
}
ELEMENT_ORDER = ("H", "C", "N", "O", "F", "Zr")
POISSON_SOLVERS = ("ANALYTIC", "WAVELET")
RUN_TYPES = ("ENERGY", "ENERGY_FORCE", "GEO_OPT", "VIBRATIONAL_ANALYSIS")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_xyz(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append((p[0], float(p[1]), float(p[2]), float(p[3])))
    return (lines[1] if len(lines) > 1 else ""), atoms


def shift(atoms, vec):
    dx, dy, dz = vec
    return [(el, x + dx, y + dy, z + dz) for el, x, y, z in atoms]


def translation_to_center(atoms, box: float):
    center = tuple((max(a[i] for a in atoms) + min(a[i] for a in atoms)) / 2
                   for i in (1, 2, 3))
    return tuple(box / 2.0 - c for c in center)


def formula(atoms) -> str:
    counts = {}
    for el, *_ in atoms:
        counts[el] = counts.get(el, 0) + 1
    order = [e for e in ELEMENT_ORDER if e in counts]
    order += sorted(e for e in counts if e not in order)
    return "".join(f"{e}{counts[e]}" for e in order)


def _scf_block(*, eps_scf: float, max_scf: int, outer_scf: int, ot: bool,
               alpha: float | None, mixing_method: str | None,
               added_mos: int | None, smear: str, electronic_temperature: float):
    if ot:
        # OT needs a wave-function restart/atomic guess and no ADDED_MOS.
        lines = ["    &SCF", "      SCF_GUESS ATOMIC", f"      EPS_SCF {eps_scf:g}",
                 f"      MAX_SCF {max_scf}", "      &OT ON",
                 "        MINIMIZER DIIS", "        PRECONDITIONER FULL_SINGLE_INVERSE",
                 "      &END OT"]
    else:
        lines = ["    &SCF", "      SCF_GUESS ATOMIC", f"      EPS_SCF {eps_scf:g}",
                 f"      MAX_SCF {max_scf}"]
        if alpha is not None or mixing_method is not None:
            lines.append("      &MIXING")
            if mixing_method:
                lines.append(f"        METHOD {mixing_method}")
            if alpha is not None:
                lines.append(f"        ALPHA {alpha:g}")
            lines.append("      &END MIXING")
        if smear == "on":
            lines += [f"      ADDED_MOS {added_mos or 20}", "      &SMEAR ON",
                      "        METHOD FERMI_DIRAC",
                      f"        ELECTRONIC_TEMPERATURE {electronic_temperature:g}",
                      "      &END SMEAR"]
    lines += [f"      &OUTER_SCF", f"        EPS_SCF {eps_scf:g}",
              f"        MAX_SCF {outer_scf}", "      &END OUTER_SCF",
              "      &PRINT", "        &RESTART OFF", "        &END RESTART",
              "      &END PRINT", "    &END SCF"]
    return "\n".join(lines)


def _kinds(atoms, basis_family: str) -> str:
    model = BASIS_FAMILIES[basis_family]
    present = []
    for el, *_ in atoms:
        if el not in model:
            raise ValueError(f"no verified {basis_family} basis for element {el!r}")
        if el not in present:
            present.append(el)
    present = [e for e in ELEMENT_ORDER if e in present]
    return "\n".join(
        f"    &KIND {el}\n      BASIS_SET {model[el][0]}\n      POTENTIAL {model[el][1]}\n"
        "    &END KIND" for el in present)


def _constraint_block(constraint) -> str:
    """Fixed-value collective-variable constraint (improper/dihedral scan).

    ``constraint`` = {"atoms": [i, j, k, l], "target_deg": 12.0,
                      "kind": "IMPROPER" | "DIHEDRAL"}
    1-based atom indices in the CP2K &COORD order.
    """
    if not constraint:
        return ""
    a = " ".join(str(i) for i in constraint["atoms"])
    return (
        "  &CONSTRAINT\n"
        "    &COLLECTIVE_VARIABLES\n"
        "      &COLVAR\n"
        "        COLVAR 1\n"
        f"        ATOMS {a}\n"
        "      &END COLVAR\n"
        "    &END COLLECTIVE_VARIABLES\n"
        "    &COLLECTIVE\n"
        "      COLVAR 1\n"
        f"      TARGET [deg] {constraint['target_deg']:.4f}\n"
        "    &END COLLECTIVE\n"
        "  &END CONSTRAINT\n")


def render(*, project: str, atoms, charge: int, multiplicity: int, box: float,
           cutoff: float, rel_cutoff: float, basis_family: str, run_type: str,
           psolver: str = "ANALYTIC", header: str = "", scf_eps: float = 1.0e-6,
           max_scf: int = 100, outer_scf: int = 10, ot: bool = False,
           alpha: float | None = None, mixing_method: str | None = None,
           smear: str = "off", added_mos: int | None = None,
           electronic_temperature: float = 300.0,
           constraint=None, geo_max_iter: int = 200, geo_max_force: float = 4.5e-4,
           geo_max_dr: float | None = None, optimizer: str = "BFGS",
           trajectory: bool = True) -> str:
    if basis_family not in BASIS_FAMILIES:
        raise ValueError(f"unknown basis family {basis_family!r}")
    if psolver not in POISSON_SOLVERS:
        raise ValueError(f"unknown Poisson solver {psolver!r}")
    if run_type not in RUN_TYPES:
        raise ValueError(f"unknown run type {run_type!r}")

    coord = "\n".join(f"      {el:<2} {x:14.6f} {y:14.6f} {z:14.6f}"
                      for el, x, y, z in atoms)
    scf = _scf_block(eps_scf=scf_eps, max_scf=max_scf, outer_scf=outer_scf, ot=ot,
                     alpha=alpha, mixing_method=mixing_method, added_mos=added_mos,
                     smear=smear, electronic_temperature=electronic_temperature)

    # NOTE (verified on CP2K 2026.2): `&FORCES` is NOT a subsection of
    # DFT%PRINT in this build ("unknown subsection FORCES of section PRINT").
    # The ATOMIC FORCES block is printed by default at PRINT_LEVEL MEDIUM, so no
    # print section is emitted here.
    motion = ""
    if run_type in ("GEO_OPT", "VIBRATIONAL_ANALYSIS"):
        motion = "&MOTION\n  &GEO_OPT\n"
        if run_type == "VIBRATIONAL_ANALYSIS":
            motion += f"    OPTIMIZER {optimizer}\n    MAX_ITER 1\n"
        else:
            motion += f"    OPTIMIZER {optimizer}\n    MAX_ITER {geo_max_iter}\n"
            motion += f"    MAX_FORCE {geo_max_force:g}\n"
            if geo_max_dr is not None:
                motion += f"    MAX_DR {geo_max_dr:g}\n"
        motion += "  &END GEO_OPT\n"
        if trajectory:
            motion += ("  &PRINT\n    &TRAJECTORY\n      &EACH\n"
                       "        GEO_OPT 1\n      &END EACH\n    &END TRAJECTORY\n"
                       "  &END PRINT\n")
        motion += _constraint_block(constraint)
        if run_type == "VIBRATIONAL_ANALYSIS":
            motion += "  &VIBRATIONAL_ANALYSIS\n    FULLY_PERIODIC F\n  &END VIBRATIONAL_ANALYSIS\n"
        motion += "&END MOTION\n"
    elif constraint:
        raise ValueError("constraints are only rendered for GEO_OPT runs")

    return (
        f"{header}"
        "&GLOBAL\n"
        f"  PROJECT {project}\n"
        f"  RUN_TYPE {run_type}\n"
        "  PRINT_LEVEL MEDIUM\n"
        "&END GLOBAL\n"
        "&FORCE_EVAL\n"
        "  METHOD Quickstep\n"
        "  &DFT\n"
        "    BASIS_SET_FILE_NAME BASIS_MOLOPT\n"
        "    BASIS_SET_FILE_NAME BASIS_MOLOPT_UCL\n"
        "    POTENTIAL_FILE_NAME GTH_POTENTIALS\n"
        f"    CHARGE {charge}\n"
        f"    MULTIPLICITY {multiplicity}\n"
        "    &MGRID\n"
        f"      CUTOFF {cutoff:g}\n"
        f"      REL_CUTOFF {rel_cutoff:g}\n"
        "      NGRIDS 4\n"
        "    &END MGRID\n"
        f"{scf}\n"
        "    &XC\n"
        "      &XC_FUNCTIONAL\n"
        "        &PBE\n"
        "          PARAMETRIZATION PBEsol\n"
        "        &END PBE\n"
        "      &END XC_FUNCTIONAL\n"
        "      &VDW_POTENTIAL\n"
        "        POTENTIAL_TYPE PAIR_POTENTIAL\n"
        "        &PAIR_POTENTIAL\n"
        "          TYPE DFTD3(BJ)\n"
        "          PARAMETER_FILE_NAME dftd3.dat\n"
        "          REFERENCE_FUNCTIONAL PBEsol\n"
        "        &END PAIR_POTENTIAL\n"
        "      &END VDW_POTENTIAL\n"
        "    &END XC\n"
        "    &POISSON\n"
        "      PERIODIC NONE\n"
        f"      PSOLVER {psolver}\n"
        "    &END POISSON\n"
        "  &END DFT\n"
        "  &SUBSYS\n"
        "    &CELL\n"
        f"      ABC {box:g} {box:g} {box:g}\n"
        "      PERIODIC NONE\n"
        "    &END CELL\n"
        "    &COORD\n"
        f"{coord}\n"
        "    &END COORD\n"
        f"{_kinds(atoms, basis_family)}\n"
        "  &END SUBSYS\n"
        "&END FORCE_EVAL\n"
        f"{motion}")


def write_input(path: Path, text: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return sha256_text(text)
