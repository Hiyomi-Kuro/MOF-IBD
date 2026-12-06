"""Safely re-serialize completed stage-5 workbooks with pinned openpyxl.

This recovery path starts from a fully written XLSX. It never edits the input
workbooks, writes into the output directory, validates the temporary file, and
publishes it with an atomic same-volume rename.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl import load_workbook
from openpyxl.workbook.properties import CalcProperties


ROOT = Path(__file__).resolve().parents[2]
from workspace_paths import dated_run_dir
WORKBOOK_NAMES = (
    "UPA质量平衡空白工作簿.xlsx",
    "胃肠释放与浸出矩阵.xlsx",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_xlsx_package(path: Path) -> dict[str, Any]:
    """Check the ZIP container and parse each XML/relationship member."""
    try:
        with zipfile.ZipFile(path) as archive:
            bad_member = archive.testzip()
            if bad_member:
                raise ValueError(f"corrupt XLSX ZIP member {bad_member!r}: {path}")
            xml_members = [name for name in archive.namelist() if name.endswith((".xml", ".rels"))]
            for name in xml_members:
                try:
                    ET.fromstring(archive.read(name))
                except ET.ParseError as exc:
                    raise ValueError(f"invalid XML in XLSX member {name!r}: {exc}") from exc
    except zipfile.BadZipFile as exc:
        raise ValueError(f"invalid XLSX ZIP container: {path}") from exc
    return {"status": "PASS", "xml_relationship_member_count": len(xml_members)}


def workbook_snapshot(path: Path) -> dict[str, Any]:
    wb = load_workbook(path, data_only=False, read_only=False)
    sheets: list[dict[str, Any]] = []
    formula_count = 0
    for ws in wb.worksheets:
        values: list[tuple[str, str, Any]] = []
        formulas = 0
        for row in ws.iter_rows():
            for cell in row:
                if cell.value is not None:
                    values.append((cell.coordinate, cell.data_type, cell.value))
                if cell.data_type == "f":
                    formulas += 1
        formula_count += formulas
        tables = sorted(
            (name, table.ref if hasattr(table, "ref") else str(table))
            for name, table in ws.tables.items()
        )
        validations = sorted(
            (
                validation.type,
                validation.formula1,
                validation.formula2,
                str(validation.sqref),
                validation.allow_blank,
            )
            for validation in ws.data_validations.dataValidation
        )
        columns = sorted(
            (
                key,
                dimension.width,
                dimension.hidden,
                dimension.min,
                dimension.max,
            )
            for key, dimension in ws.column_dimensions.items()
        )
        rows = sorted(
            (key, dimension.height, dimension.hidden)
            for key, dimension in ws.row_dimensions.items()
            if dimension.height is not None or dimension.hidden
        )
        sheets.append(
            {
                "name": ws.title,
                "dimensions": ws.calculate_dimension(),
                "values": values,
                "formula_count": formulas,
                "tables": tables,
                "validations": validations,
                "merged_ranges": sorted(str(item) for item in ws.merged_cells.ranges),
                "freeze_panes": str(ws.freeze_panes) if ws.freeze_panes else None,
                "show_grid_lines": ws.sheet_view.showGridLines,
                "auto_filter": ws.auto_filter.ref,
                "columns": columns,
                "rows": rows,
            }
        )
    result = {
        "sheetnames": wb.sheetnames,
        "sheets": sheets,
        "formula_count": formula_count,
    }
    wb.close()
    return result


def blank_result_evidence(path: Path) -> dict[str, Any]:
    formulas_wb = load_workbook(path, data_only=False, read_only=False)
    cached_wb = load_workbook(path, data_only=True, read_only=False)
    evidence: dict[str, Any] = {"formula_caches_blank": True}
    if "样本清单" in formulas_wb.sheetnames:
        checks = {
            "样本清单!A2:P101": ("样本清单", 2, 101, 1, 16),
            "分相汇总!A2:S501": ("分相汇总", 2, 501, 1, 19),
            "原始进样!A2:U201": ("原始进样", 2, 201, 1, 21),
            "标准曲线!A2:F101": ("标准曲线", 2, 101, 1, 6),
        }
        for label, (sheet, row1, row2, col1, col2) in checks.items():
            ws = formulas_wb[sheet]
            nonblank = [
                ws.cell(row, col).coordinate
                for row in range(row1, row2 + 1)
                for col in range(col1, col2 + 1)
                if ws.cell(row, col).value is not None
            ]
            evidence[label] = {"blank": not nonblank, "nonblank_count": len(nonblank)}
            if nonblank:
                evidence[label]["first_nonblank"] = nonblank[:10]
        formula_cache_cells = []
        for ws in formulas_wb.worksheets:
            cached_ws = cached_wb[ws.title]
            for row in ws.iter_rows():
                for cell in row:
                    if cell.data_type == "f":
                        cached_value = cached_ws[cell.coordinate].value
                        if cached_value not in (None, ""):
                            formula_cache_cells.append((ws.title, cell.coordinate, cached_value))
        evidence["formula_caches_blank"] = not formula_cache_cells
        evidence["nonblank_formula_cache_count"] = len(formula_cache_cells)
        if formula_cache_cells:
            evidence["first_nonblank_formula_caches"] = formula_cache_cells[:10]
    formulas_wb.close()
    cached_wb.close()
    return evidence


def reexport_one(source: Path, destination: Path) -> dict[str, Any]:
    if not source.is_file():
        raise FileNotFoundError(f"input workbook not found: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    source_hash = sha256(source)
    source_snapshot = workbook_snapshot(source)

    fd, temp_name = tempfile.mkstemp(
        prefix=f".{destination.stem}.", suffix=".pending.xlsx", dir=destination.parent
    )
    os.close(fd)
    temporary = Path(temp_name)
    try:
        wb = load_workbook(source, data_only=False, read_only=False)
        wb.calculation = CalcProperties(
            calcMode="auto", fullCalcOnLoad=True, forceFullCalc=True
        )
        wb.save(temporary)
        wb.close()
        with temporary.open("r+b") as stream:
            stream.flush()
            os.fsync(stream.fileno())

        temporary_package_integrity = validate_xlsx_package(temporary)
        temporary_snapshot = workbook_snapshot(temporary)
        if temporary_snapshot != source_snapshot:
            raise ValueError(f"re-export changed workbook structure or cell content: {source.name}")
        temporary_blank_evidence = blank_result_evidence(temporary)
        if not temporary_blank_evidence.get("formula_caches_blank", True):
            raise ValueError(f"formula cached results are unexpectedly populated: {source.name}")
        for label, details in temporary_blank_evidence.items():
            if isinstance(details, dict) and details.get("blank") is False:
                raise ValueError(f"measured input range is not blank: {source.name} {label}")

        os.replace(temporary, destination)
        final_package_integrity = validate_xlsx_package(destination)
        final_snapshot = workbook_snapshot(destination)
        if final_snapshot != source_snapshot:
            raise ValueError(f"published workbook failed independent re-import comparison: {destination}")
        after_source_hash = sha256(source)
        if after_source_hash != source_hash:
            raise RuntimeError(f"input workbook changed during re-export: {source}")
        return {
            "source": str(source),
            "source_sha256": source_hash,
            "output": str(destination),
            "output_sha256": sha256(destination),
            "output_bytes": destination.stat().st_size,
            "sheetnames": final_snapshot["sheetnames"],
            "sheet_count": len(final_snapshot["sheetnames"]),
            "formula_count": final_snapshot["formula_count"],
            "formula_values_and_workbook_structure_match_source": True,
            "zip_xml_integrity": {
                "temporary_file": temporary_package_integrity,
                "published_file": final_package_integrity,
            },
            "blank_result_evidence": temporary_blank_evidence,
            "openpyxl_version": openpyxl.__version__,
            "formula_recalculation": "not performed by openpyxl; workbook set to recalculate on open",
        }
    finally:
        if temporary.exists():
            temporary.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=ROOT / "08_实验研究设计",
        help="directory containing the two completed XLSX files",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="new output directory (defaults to a unique .tmp/runs directory)",
    )
    args = parser.parse_args()
    if args.output_dir is None:
        args.output_dir = dated_run_dir("workbook_export_openpyxl")
    results = [
        reexport_one(args.input_dir / name, args.output_dir / name)
        for name in WORKBOOK_NAMES
    ]
    manifest = {
        "status": "PASS_OPENPYXL_REEXPORT_ONLY",
        "input_workbooks_unchanged": True,
        "limitations": [
            "This is a re-export of an already completed XLSX, not a replacement for building from CSV/data definitions.",
            "openpyxl preserves formula text but does not calculate formulas or write formula cached results.",
            "The exported workbook requests recalculation when opened by a spreadsheet application.",
        ],
        "workbooks": results,
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = args.output_dir / "reexport_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
