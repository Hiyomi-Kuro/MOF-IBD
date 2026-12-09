#!/usr/bin/env python
"""Phase 19 GAFF2 reference energies for the improper scan (Amber sander).

The QM scan and the MM evaluation must use *the same geometry and the same atom
order*.  This module therefore

* checks the XYZ element sequence against the prmtop ``ATOMIC_NUMBER`` array
  before writing anything,
* writes an Amber ``inpcrd`` in prmtop order,
* runs a zero-step ``sander`` single point (``nstlim=0``, ``ntb=0``) so the
  geometry is never moved, and
* optionally evaluates one GAFF2 improper term from the frcmod parameters
  ``PK*(1 + cos(PN*phi - PHASE))`` for diagnostic decomposition.

Amber's DIHED component includes impropers; the single-term number computed here
is a *diagnostic* and is always reported as such, never as "the MM energy".
"""
from __future__ import annotations

import math
import re
import subprocess
from pathlib import Path

Z_TO_ELEMENT = {1: "H", 6: "C", 7: "N", 8: "O", 9: "F", 40: "Zr"}


def read_xyz(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append((p[0], float(p[1]), float(p[2]), float(p[3])))
    return atoms


def prmtop_atomic_numbers(path: Path):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    m = re.search(r"%FLAG ATOMIC_NUMBER\s*\n%FORMAT\([^)]*\)\s*\n(.*?)(?=%FLAG|\Z)",
                  text, re.S)
    if not m:
        raise ValueError(f"{path}: no ATOMIC_NUMBER")
    return [int(v) for v in m.group(1).split()]


def check_order(atoms, prmtop: Path):
    """Raise if the XYZ element sequence differs from the prmtop order."""
    z = prmtop_atomic_numbers(prmtop)
    if len(z) != len(atoms):
        raise ValueError(f"atom count mismatch: xyz {len(atoms)} vs prmtop {len(z)}")
    for i, (el, *_) in enumerate(atoms):
        want = Z_TO_ELEMENT.get(z[i])
        if want is not None and el != want:
            raise ValueError(
                f"atom {i + 1}: xyz says {el!r} but prmtop ATOMIC_NUMBER {z[i]} "
                f"implies {want!r}; refusing to mix geometries")
    return True


def write_inpcrd(atoms, path: Path, title: str = "phase19 single point"):
    lines = [title, f"{len(atoms):5d}{0.0:12.7f}"]
    row = []
    for _, x, y, z in atoms:
        row.extend((x, y, z))
        if len(row) == 6:
            lines.append("".join(f"{v:12.7f}" for v in row))
            row = []
    if row:
        lines.append("".join(f"{v:12.7f}" for v in row))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


def write_sander_input(path: Path, cut: float = 999.0):
    text = ("phase19 GAFF2 single point (geometry fixed, nstlim=0, no PBC)\n"
            "&cntrl\n"
            "  imin=0, ntx=1, irest=0, nstlim=0, dt=0.001,\n"
            "  ntb=0, ntc=1, ntf=1, ntpr=1, ntwx=0, ntwr=0,\n"
            f"  cut={cut:g}, igb=0,\n"
            "/\n")
    path.write_text(text, encoding="ascii")
    return path


def run_sander(inpcrd: Path, prmtop: Path, out: Path, workdir: Path,
               sander: str = "/opt/phase15_ambertools/bin/sander",
               distro: str = "phase13-ubuntu", timeout: int = 600):
    """Run sander inside WSL on files that must already be visible to WSL."""
    def wslp(p: Path) -> str:
        p = Path(p).resolve()
        drive = p.drive.rstrip(":").lower()
        return f"/mnt/{drive}/{p.relative_to(p.anchor).as_posix()}"

    mdin = out.with_suffix(".in")
    write_sander_input(mdin)
    cmd = ["wsl", "-d", distro, "--", "bash", "-lc",
           f"cd '{wslp(workdir)}' && {sander} -O -i {mdin.name} -p {wslp(prmtop)} "
           f"-c {wslp(inpcrd)} -o {out.name} 2>&1 | tail -3"]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)
    return {"returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr,
            "out": out}


COMPONENTS = ("NSTEP", "Etot", "EPtot", "BOND", "ANGLE", "DIHED", "1-4 NB",
              "1-4 EEL", "VDWAALS", "EELEC", "EHBOND", "RESTRAINT")


def parse_sander(out: Path) -> dict:
    text = out.read_text(encoding="utf-8", errors="replace")
    rec = {"energy_components_kcal": {}, "nstep": None, "temp_K": None}
    for name in COMPONENTS:
        m = re.search(re.escape(name) + r"\s*=\s*(-?\d+\.\d+)", text)
        if m:
            rec["energy_components_kcal"][name] = float(m.group(1))
    m = re.search(r"NSTEP\s*=\s*(\d+)\s+TIME\(PS\)\s*=\s*(-?\d+\.\d+)", text)
    if m:
        rec["nstep"] = int(m.group(1))
    if "Exiting" in text or "PROGRAM STOPPED" in text:
        rec["completed"] = True
    else:
        rec["completed"] = "EPtot" in rec["energy_components_kcal"]
    rec["eptot_kcal"] = rec["energy_components_kcal"].get("EPtot")
    return rec


def read_frcmod_impropers(path: Path):
    """Parse the IMPROPER section into [(types, PK, PHASE, PN), ...]."""
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    out, in_section = [], False
    for line in lines:
        s = line.strip()
        if s.upper().startswith("IMPROPER"):
            in_section = True
            continue
        if in_section and s.upper().startswith(("DIHE", "NONBON", "BOND", "ANGLE",
                                                "MASS", "END")):
            break
        if not in_section or not s or s.startswith("#"):
            continue
        # Amber frcmod pads the type tokens ("n -ns-c -o") and separates the
        # fields with two or more spaces, so a plain split() mangles the types.
        parts = re.split(r"\s{2,}", s)
        if len(parts) < 4:
            continue
        types = [t.strip() for t in parts[0].replace(" ", "").split("-")]
        if len(types) != 4 or not all(types):
            continue
        try:
            pk, phase, pn = float(parts[1]), float(parts[2]), float(parts[3])
        except ValueError:
            continue
        out.append({"types": types, "PK": pk, "PHASE": phase, "PN": pn,
                    "comment": " ".join(parts[4:])})
    return out


def improper_term_kcal(pk: float, phase_deg: float, pn: float, phi_deg: float) -> float:
    """Amber/GAFF improper: E = PK * (1 + cos(PN*phi - PHASE)), phi in radians."""
    return pk * (1.0 + math.cos(math.radians(pn * phi_deg - phase_deg)))
