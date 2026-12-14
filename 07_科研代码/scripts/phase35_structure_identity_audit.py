#!/usr/bin/env python3
"""Phase 35 P4: independent structure-identity and chemistry audit.

This script re-reads the original CIF bytes and recomputes, without trusting any
stored audit JSON:

* cell / space group / reported formula;
* asymmetric-unit site rows, partial occupancies and disorder groups;
* occupancy-weighted cell composition;
* Zr-O coordination number under an explicit distance screen;
* formate vs trimesate (BTC) carbon classification under an explicit bond screen;
* aqua / hydroxo / carboxylate oxygen classification;
* a declared-valence charge bookkeeping number (assumption-dependent).

It then compares the recomputed values with the historical Phase 10/14 V10 audit
records where those exist.  Differences are reported, never "fixed" silently.

Nothing here resolves disorder, deletes atoms, changes occupancies or creates an
"activated" model.  The output is a diagnostic layer, not a validated batch
structure.

Run from the project root:

    python 07_科研代码/scripts/phase35_structure_identity_audit.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path[:0] = [str(LOCAL), str(ROOT / "07_科研代码" / "src")]

import gemmi  # noqa: E402
import numpy as np  # noqa: E402

OUTDIR = ROOT / "04_MOF_MCOF" / "Phase35_结构身份审计"
YANG_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源派生结构" / "Yang2021_SI原始CIF" / "SI-structures" / "01 periodic MOF-808 models"


def find_derived_repair_dir() -> Path | None:
    """Locate the documented add-occupancy-tag derivative without trusting its
    (historically mojibake) directory name.  A candidate must contain a CIF that
    Gemmi can parse where the raw SI copy cannot."""
    base = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源派生结构"
    for candidate in base.iterdir():
        folder = candidate / "SI-structures" / "01 periodic MOF-808 models"
        probe = folder / "IV.cif"
        if not probe.is_file():
            continue
        try:
            gemmi.cif.read_string(probe.read_text(encoding="utf-8-sig", errors="replace"))
        except ValueError:
            continue
        if folder != YANG_DIR:
            return folder
    return None


CCDC_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "用户补充原始结构"
EXP_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "CIF"
V10_AUDIT_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V10_Yang_18模型化学审计"

YANG_MODELS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
               "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII"]

# Formal valences used only for a declared book-keeping check.  Organic carbon is
# not assigned a single integer oxidation state; the check below therefore uses
# fragment-level reference states (BTC3-, formate1-, neutral gamma-CD) instead of
# pretending that every C atom has one valence.
VALENCE = {"Zr": 4, "K": 1, "O": -2, "H": 1}

BOND_C_O = 1.75
BOND_C_C = 1.75
BOND_O_H = 1.25
ZR_O_SCREEN = 2.50
K_O_SCREEN = 3.20


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pick_block(doc: gemmi.cif.Document, preferred: str | None = None):
    if preferred:
        for block in doc:
            if block.name == preferred:
                return block
    for block in doc:
        if block.find_value("_atom_site_label") is not None or block.find_loop("_atom_site_label"):
            return block
    raise ValueError("no block with _atom_site_label")


def site_rows(block) -> list[dict]:
    """Read atom sites through Gemmi's SmallStructure reader.

    Some Yang 2021 SI CIFs omit optional columns (for example occupancy or
    disorder group) in the atom loop.  A strict fixed-column ``block.find`` call
    fails on those files, so the parser uses Gemmi's schema-aware reader and
    reads the optional disorder-group column only when it is present.
    """
    small = gemmi.make_small_structure_from_block(block)
    disorder = []
    loop = block.find_loop("_atom_site_disorder_group")
    if loop is not None:
        disorder = [str(v) for v in loop]
    rows = []
    for i, site in enumerate(small.sites):
        rows.append({
            "label": site.label,
            "element": site.element.name,
            "fract": (site.fract.x, site.fract.y, site.fract.z),
            "occupancy": float(site.occ if site.occ is not None else 1.0),
            "disorder_group": disorder[i] if i < len(disorder) else "",
        })
    return rows


def min_image_delta(cell: gemmi.UnitCell, frac_a: np.ndarray, frac_b: np.ndarray) -> np.ndarray:
    delta = np.asarray(frac_b) - np.asarray(frac_a)
    delta -= np.rint(delta)
    pos = cell.orthogonalize(gemmi.Fractional(float(delta[0]), float(delta[1]), float(delta[2])))
    return np.asarray([pos.x, pos.y, pos.z], dtype=float)


def distance_matrix(cell: gemmi.UnitCell, frac: np.ndarray) -> np.ndarray:
    n = len(frac)
    out = np.zeros((n, n), dtype=float)
    for i in range(n):
        for j in range(i + 1, n):
            d = float(np.linalg.norm(min_image_delta(cell, frac[i], frac[j])))
            out[i, j] = out[j, i] = d
    return out


def classify_chemistry(cell, sites: list[dict]) -> dict:
    elements = [s["element"] for s in sites]
    frac = np.asarray([s["fract"] for s in sites], dtype=float)
    dist = distance_matrix(cell, frac) if len(sites) else np.zeros((0, 0))
    index_of = {e: [i for i, x in enumerate(elements) if x == e] for e in set(elements)}

    zr_idx = index_of.get("Zr", [])
    o_idx = index_of.get("O", [])
    c_idx = index_of.get("C", [])
    h_idx = index_of.get("H", [])

    zr_cn: dict[str, int] = {}
    zr_o_distances: list[float] = []
    for zr in zr_idx:
        neighbours = [o for o in o_idx if dist[zr, o] > 0 and dist[zr, o] <= ZR_O_SCREEN]
        zr_cn[str(len(neighbours))] = zr_cn.get(str(len(neighbours)), 0) + 1
        zr_o_distances.extend(dist[zr, o] for o in neighbours if dist[zr, o] > 0)

    k_idx = index_of.get("K", [])
    k_cn: dict[str, int] = {}
    k_o_distances: list[float] = []
    for k in k_idx:
        neighbours = [o for o in o_idx if dist[k, o] > 0 and dist[k, o] <= K_O_SCREEN]
        k_cn[str(len(neighbours))] = k_cn.get(str(len(neighbours)), 0) + 1
        k_o_distances.extend(dist[k, o] for o in neighbours if dist[k, o] > 0)

    # Carbon classification: carboxyl carbon has O neighbours; formate has no C-C
    # neighbour, BTC/aromatic carbon has at least one C-C neighbour.
    formate_carbons = 0
    carboxyl_carbons = 0
    aromatic_carbons = 0
    for c in c_idx:
        o_neighbours = [o for o in o_idx if 0 < dist[c, o] <= BOND_C_O]
        c_neighbours = [cc for cc in c_idx if cc != c and dist[c, cc] <= BOND_C_C]
        if len(o_neighbours) == 2 and len(c_neighbours) == 0:
            formate_carbons += 1
        elif len(o_neighbours) == 2 and len(c_neighbours) >= 1:
            carboxyl_carbons += 1
        elif len(c_neighbours) >= 2:
            aromatic_carbons += 1

    water_oxygen = 0
    hydroxo_oxygen = 0
    carboxylate_oxygen = 0
    for o in o_idx:
        h_neighbours = [h for h in h_idx if 0 < dist[o, h] <= BOND_O_H]
        c_neighbours = [c for c in c_idx if 0 < dist[o, c] <= BOND_C_O]
        zr_neighbours = [z for z in zr_idx if 0 < dist[o, z] <= ZR_O_SCREEN]
        if len(h_neighbours) == 2:
            water_oxygen += 1
        elif len(c_neighbours) >= 1:
            carboxylate_oxygen += 1
        elif len(h_neighbours) == 1 and zr_neighbours:
            hydroxo_oxygen += 1

    return {
        "coordination_basis": "ASYMMETRIC_UNIT_ONLY; not symmetry-expanded; historical expanded-cell values are cited separately where needed",
        "zr_atom_count": len(zr_idx),
        "k_atom_count": len(k_idx),
        "k_o_coordination_histogram_lt_3p20A": k_cn,
        "k_o_distance_range_lt_3p20A_A": [round(min(k_o_distances), 4), round(max(k_o_distances), 4)]
        if k_o_distances else None,
        "zr_o_coordination_histogram_lt_2p50A": zr_cn,
        "zr_o_distance_range_lt_2p50A_A": [round(min(zr_o_distances), 4), round(max(zr_o_distances), 4)]
        if zr_o_distances else None,
        "carbon_classification": {
            "formate_carbons_no_C_C": formate_carbons,
            "carboxyl_carbons_with_C_C": carboxyl_carbons,
            "aromatic_carbons": aromatic_carbons,
            "rule": "C-O<=1.75 A; C-C<=1.75 A; formate = 2 O neighbours and 0 C neighbours",
        },
        "oxygen_classification": {
            "water_two_H": water_oxygen,
            "hydroxo_one_H_and_Zr": hydroxo_oxygen,
            "carboxylate_C_bound": carboxylate_oxygen,
            "rule": "O-H<=1.25 A; O-C<=1.75 A; Zr-O<=2.50 A; categories are exclusive in this order",
        },
    }


def audit_structure(path: Path, structure_id: str, source_class: str, preferred_block: str | None = None) -> dict:
    data = path.read_bytes()
    doc = gemmi.cif.read_string(data.decode("utf-8-sig", errors="replace"))
    block = pick_block(doc, preferred_block)
    sites = site_rows(block)

    def cell_value(tag: str) -> float:
        raw = block.find_value(tag)
        if raw is None:
            raise ValueError(f"missing {tag}")
        return float(str(raw).split("(")[0])

    cell = gemmi.UnitCell(*[cell_value(tag) for tag in
                            ("_cell_length_a", "_cell_length_b", "_cell_length_c",
                             "_cell_angle_alpha", "_cell_angle_beta", "_cell_angle_gamma")])
    element_counts: dict[str, int] = {}
    weighted: dict[str, float] = {}
    for s in sites:
        element_counts[s["element"]] = element_counts.get(s["element"], 0) + 1
        weighted[s["element"]] = weighted.get(s["element"], 0.0) + s["occupancy"]
    partial = [s for s in sites if s["occupancy"] < 0.999]
    disorder_groups = sorted({s["disorder_group"] for s in sites
                              if s["disorder_group"] not in ("", ".", "?", "0")})
    chemistry = classify_chemistry(cell, sites) if sites else {}

    formula_sum = block.find_value("_chemical_formula_sum")
    record = {
        "structure_id": structure_id,
        "source_class": source_class,
        "source_path": str(path.relative_to(ROOT)).replace("\\", "/"),
        "source_sha256": hashlib.sha256(data).hexdigest(),
        "source_bytes": len(data),
        "data_block": block.name,
        "reported_formula_sum": formula_sum,
        "reported_space_group": block.find_value("_symmetry_space_group_name_H-M"),
        "cell": {
            "a_A": round(cell.a, 6), "b_A": round(cell.b, 6), "c_A": round(cell.c, 6),
            "alpha_deg": round(cell.alpha, 4), "beta_deg": round(cell.beta, 4),
            "gamma_deg": round(cell.gamma, 4), "volume_A3": round(cell.volume, 4),
        },
        "asymmetric_unit": {
            "site_rows": len(sites),
            "element_counts": element_counts,
            "occupancy_weighted_counts": {k: round(v, 4) for k, v in sorted(weighted.items())},
            "partial_occupancy_rows": len(partial),
            "occupancy_min": round(min((s["occupancy"] for s in sites), default=1.0), 4),
            "disorder_group_labels": disorder_groups,
        },
        "chemistry": chemistry,
        "squeeze_or_disorder_flags": {
            "has_partial_occupancy": bool(partial),
            "has_disorder_groups": bool(disorder_groups),
            "notes": [],
        },
    }

    # Fragment-level charge bookkeeping.  Only meaningful when the CIF is a
    # complete, ordered framework; flagged as assumption-dependent otherwise.
    zr = weighted.get("Zr", 0.0)
    k = weighted.get("K", 0.0)
    o = weighted.get("O", 0.0)
    h = weighted.get("H", 0.0)
    c = weighted.get("C", 0.0)
    formate = chemistry.get("carbon_classification", {}).get("formate_carbons_no_C_C", 0)
    btc_carbons = chemistry.get("carbon_classification", {}).get("aromatic_carbons", 0)
    book = {
        "declared_valences": VALENCE,
        "organic_fragment_reference": "BTC3- per 3 carboxylate C with aromatic ring; formate1-; neutral gamma-CD",
        "zr4plus_term": round(zr * 4, 4),
        "k_plus_term": round(k, 4),
        "oxide_term_assumes_all_O_minus2": round(o * -2, 4),
        "proton_term": round(h, 4),
        "formate_count": formate,
        "aromatic_carbon_count": btc_carbons,
        "net_charge_if_all_O_minus2": round(zr * 4 + k - 2 * o + h, 4),
        "interpretation": "diagnostic only; O/H speciation and disorder make a single net charge non-unique",
    }
    record["charge_bookkeeping"] = book

    return record


def compare_to_v10(record: dict) -> dict | None:
    model = record["structure_id"].replace("YANG2021_MODEL_", "")
    path = V10_AUDIT_DIR / f"Model_{model}_audit.json"
    if not path.is_file():
        return None
    stored = json.loads(path.read_text(encoding="utf-8"))
    stored_counts = stored.get("composition", {}).get("actual_atom_counts", {})
    recomputed = record["asymmetric_unit"]["element_counts"]
    # The stored audit reports periodic-cell counts; compare only when the CIF is
    # already the periodic model used there (Yang models are).
    return {
        "stored_status": stored.get("status"),
        "stored_periodic_counts": stored_counts,
        "recomputed_asymmetric_counts": recomputed,
        "stored_source_sha256": stored.get("source", {}).get("sha256"),
        "sha_matches": stored.get("source", {}).get("sha256") == record["source_sha256"],
        "stored_zr_cn": stored.get("node_chemistry", {}).get("Zr_O_neighbors_lt_2p50A_per_Zr"),
        "recomputed_zr_cn": record["chemistry"].get("zr_o_coordination_histogram_lt_2p50A"),
        "stored_formate_counts": stored.get("node_chemistry", {}).get("observed_formate_coordination_counts"),
        "recomputed_formate_carbons": record["chemistry"].get("carbon_classification", {}).get("formate_carbons_no_C_C"),
    }


def main() -> int:
    if OUTDIR.exists() and any(OUTDIR.iterdir()):
        raise SystemExit(f"refusing to overwrite non-empty output directory: {OUTDIR}")
    OUTDIR.mkdir(parents=True, exist_ok=True)

    records: list[dict] = []
    repair_dir = find_derived_repair_dir()

    for model in YANG_MODELS:
        path = YANG_DIR / f"{model}.cif"
        if not path.is_file():
            raise SystemExit(f"missing Yang model CIF: {path}")
        try:
            record = audit_structure(path, f"YANG2021_MODEL_{model}",
                                     "LITERATURE_THEORETICAL_PERIODIC_MODEL", preferred_block=None)
        except ValueError as exc:
            # Three SI CIFs declare five _atom_site_* tags but print six values per
            # row (an occupancy column without a tag).  The raw file cannot be
            # parsed; a documented derived copy that only adds the missing tag is
            # audited separately and the raw defect is recorded, never hidden.
            repair = repair_dir / f"{model}.cif" if repair_dir else None
            record = {
                "structure_id": f"YANG2021_MODEL_{model}",
                "source_class": "LITERATURE_THEORETICAL_PERIODIC_MODEL",
                "source_path": str(path.relative_to(ROOT)).replace("\\", "/"),
                "source_sha256": sha256_file(path),
                "source_bytes": path.stat().st_size,
                "raw_parse_status": "PARSE_FAILED_LOOP_ARITY",
                "raw_parse_error": str(exc),
                "derived_format_repair": None,
            }
            if repair is not None and repair.is_file():
                repaired = audit_structure(repair, f"YANG2021_MODEL_{model}_DERIVED_OCCUPANCY_TAG",
                                           "DERIVED_FORMAT_REPAIR_ADD_OCCUPANCY_TAG_ONLY",
                                           preferred_block=None)
                record["derived_format_repair"] = {
                    "path": str(repair.relative_to(ROOT)).replace("\\", "/"),
                    "sha256": repaired["source_sha256"],
                    "repair_scope": "ADD_MISSING_OCCUPANCY_TAG_ONLY; coordinates unchanged as stored",
                    "audited_record": repaired,
                }
            record["v10_comparison"] = None
            records.append(record)
            continue
        record["v10_comparison"] = compare_to_v10(record)
        records.append(record)

    for accession in ("1967053", "1967054", "1967055"):
        path = CCDC_DIR / f"{accession}.cif"
        record = audit_structure(path, f"CCDC_{accession}", "EXPERIMENTAL_SINGLE_CRYSTAL_CIF")
        record["v10_comparison"] = None
        records.append(record)

    experimental = [
        (EXP_DIR / "MOF-808_COD-4121463.cif", "MOF808_COD_4121463", "EXPERIMENTAL_SINGLE_CRYSTAL_CIF"),
        (EXP_DIR / "external_raw" / "MOF-808_CCDC-1871192_Nature-2019_original.cif",
         "MOF808_CCDC_1871192", "EXPERIMENTAL_SINGLE_CRYSTAL_CIF"),
    ]
    for path, sid, cls in experimental:
        record = audit_structure(path, sid, cls)
        record["v10_comparison"] = None
        records.append(record)

    summary = {
        "schema_version": "1.0",
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "STRUCTURE_IDENTITY_AUDIT_ONLY; no disorder resolution, no pore calculation, no batch claim",
        "software": {"gemmi": gemmi.__version__, "numpy": np.__version__, "python": sys.version.split()[0]},
        "screens_A": {"Zr_O": ZR_O_SCREEN, "K_O": K_O_SCREEN, "C_O": BOND_C_O, "C_C": BOND_C_C, "O_H": BOND_O_H},
        "record_count": len(records),
        "records": records,
        "limitations": [
            "Minimum-image distance uses fractional wrapping; adequate for the near-cubic primitive cells here but not a general triclinic proof.",
            "Carbon and oxygen classifications are distance screens, not a chemical bond-order assignment.",
            "Net charge from all-O(-2) is diagnostic only and does not resolve water/hydroxo/oxo speciation or disorder.",
            "No occupancy is changed, no atom is deleted and no activated model is produced.",
        ],
    }
    (OUTDIR / "phase35_structure_identity_audit.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    columns = [
        "structure_id", "source_class", "data_block", "reported_formula_sum",
        "space_group", "a_A", "b_A", "c_A", "site_rows", "partial_occupancy_rows",
        "disorder_groups", "element_counts", "occupancy_weighted_counts",
        "zr_atom_count", "zr_o_cn_histogram", "formate_carbons", "aromatic_carbons",
        "water_O", "hydroxo_O", "raw_parse_status", "source_sha256",
    ]
    with (OUTDIR / "phase35_structure_identity_summary.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(columns)
        for r in records:
            audited = r.get("derived_format_repair", {}).get("audited_record", r) if isinstance(r.get("derived_format_repair"), dict) else r
            au = audited.get("asymmetric_unit", {})
            chem = audited.get("chemistry", {})
            cell = audited.get("cell", {})
            writer.writerow([
                r["structure_id"], r["source_class"], audited.get("data_block", ""),
                audited.get("reported_formula_sum", ""), audited.get("reported_space_group", ""),
                cell.get("a_A", ""), cell.get("b_A", ""), cell.get("c_A", ""),
                au.get("site_rows", ""), au.get("partial_occupancy_rows", ""),
                ";".join(au.get("disorder_group_labels", [])),
                json.dumps(au.get("element_counts", {}), ensure_ascii=False),
                json.dumps(au.get("occupancy_weighted_counts", {}), ensure_ascii=False),
                chem.get("zr_atom_count", ""),
                json.dumps(chem.get("zr_o_coordination_histogram_lt_2p50A"), ensure_ascii=False),
                chem.get("carbon_classification", {}).get("formate_carbons_no_C_C", ""),
                chem.get("carbon_classification", {}).get("aromatic_carbons", ""),
                chem.get("oxygen_classification", {}).get("water_two_H", ""),
                chem.get("oxygen_classification", {}).get("hydroxo_one_H_and_Zr", ""),
                r.get("raw_parse_status", "PARSED"),
                r["source_sha256"],
            ])

    print(f"wrote {len(records)} structure records to {OUTDIR.relative_to(ROOT)}")
    for r in records:
        audited = r.get("derived_format_repair", {}).get("audited_record", r) if isinstance(r.get("derived_format_repair"), dict) else r
        print(f"  {r['structure_id']}: "
              f"status={r.get('raw_parse_status', 'PARSED')} "
              f"sites={audited.get('asymmetric_unit', {}).get('site_rows')} "
              f"partial={audited.get('asymmetric_unit', {}).get('partial_occupancy_rows')} "
              f"ZrCN={audited.get('chemistry', {}).get('zr_o_coordination_histogram_lt_2p50A')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
