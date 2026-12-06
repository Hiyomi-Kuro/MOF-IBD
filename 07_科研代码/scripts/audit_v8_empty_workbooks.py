#!/usr/bin/env python3
"""Read-only XLSX integrity and blank-template audit without artifact-tool/WASM."""
from __future__ import annotations

import hashlib
import json
import platform
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[2]
WORKBOOKS = {
    "UPA": {
        "path": ROOT / "08_实验研究设计" / "UPA质量平衡空白工作簿.xlsx",
        "expected_sha256": "3b48c99d49f03c88fec746f4ca0dd698904513336fe45e45a39aa88cdeae87ba",
        "sheets": ["样本清单", "分相汇总", "样本结果", "原始进样", "标准曲线"],
        "formulas": 3800,
        "validations": 11,
        "tables": 5,
    },
    "GI": {
        "path": ROOT / "08_实验研究设计" / "胃肠释放与浸出矩阵.xlsx",
        "expected_sha256": "69bf4f333a3179a922e70d9c8bb3d9d6c8c62928ea54918084246b01300b6b87",
        "sheets": ["释放矩阵", "浸出矩阵", "条件冻结"],
        "formulas": 0,
        "validations": 0,
        "tables": 3,
    },
}

BLANK_INPUT_RANGES = {
    "样本清单": (2, 101, 1, 16),
    "分相汇总": (2, 501, 1, 19),
    "原始进样": (2, 201, 1, 21),
    "标准曲线": (2, 101, 1, 6),
}

BLANK_OUTPUT_CONSTANT_RANGES = {
    "样本结果": (5, 104, 1, 16),
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_zip_xml(path: Path) -> dict[str, Any]:
    with zipfile.ZipFile(path) as archive:
        bad_member = archive.testzip()
        xml_members = [name for name in archive.namelist() if name.endswith((".xml", ".rels"))]
        parse_errors = []
        for name in xml_members:
            try:
                ET.fromstring(archive.read(name))
            except ET.ParseError as exc:
                parse_errors.append({"member": name, "error": str(exc)})
    return {"zip_test_error": bad_member, "xml_member_count": len(xml_members), "xml_parse_errors": parse_errors}


def _cell_range_blank(ws: Any, bounds: tuple[int, int, int, int]) -> dict[str, Any]:
    min_row, max_row, min_col, max_col = bounds
    nonempty = []
    for row in ws.iter_rows(min_row=min_row, max_row=max_row, min_col=min_col, max_col=max_col):
        for cell in row:
            if cell.value not in (None, ""):
                nonempty.append({"cell": cell.coordinate, "value": str(cell.value)[:120]})
    return {
        "range": f"{ws.cell(min_row, min_col).coordinate}:{ws.cell(max_row, max_col).coordinate}",
        "nonempty_count": len(nonempty), "nonempty_examples": nonempty[:10],
    }


def _formula_output_constants_blank(ws: Any, bounds: tuple[int, int, int, int]) -> dict[str, Any]:
    min_row, max_row, min_col, max_col = bounds
    nonempty = []
    for row in ws.iter_rows(min_row=min_row, max_row=max_row, min_col=min_col, max_col=max_col):
        for cell in row:
            is_formula = isinstance(cell.value, str) and cell.value.startswith("=")
            if not is_formula and cell.value not in (None, ""):
                nonempty.append({"cell": cell.coordinate, "value": str(cell.value)[:120]})
    return {
        "range": f"{ws.cell(min_row, min_col).coordinate}:{ws.cell(max_row, max_col).coordinate}",
        "nonformula_constant_count": len(nonempty), "nonempty_examples": nonempty[:10],
    }


def _sheet_snapshot(ws: Any, cached_ws: Any) -> dict[str, Any]:
    formulas = []
    cached_formula_values = []
    for row in ws.iter_rows():
        for cell in row:
            if isinstance(cell.value, str) and cell.value.startswith("="):
                formulas.append(f"{ws.title}!{cell.coordinate}={cell.value}")
                cached = cached_ws[cell.coordinate].value
                if cached not in (None, ""):
                    cached_formula_values.append({"cell": cell.coordinate, "cached": str(cached)[:120]})
    formula_blob = "\n".join(formulas).encode("utf-8")
    validations = []
    if ws.data_validations:
        for item in ws.data_validations.dataValidation:
            validations.append({
                "type": item.type, "operator": item.operator,
                "formula1": item.formula1, "formula2": item.formula2,
                "sqref": str(item.sqref), "allow_blank": item.allow_blank,
            })
    table_details = []
    for name in ws.tables:
        table = ws.tables[name]
        table_details.append({"name": name, "ref": table.ref, "auto_filter_ref": table.autoFilter.ref if table.autoFilter else None})
    headers = [ws.cell(1, col).value for col in range(1, ws.max_column + 1)]
    return {
        "sheet": ws.title,
        "dimension": ws.calculate_dimension(),
        "max_row": ws.max_row,
        "max_column": ws.max_column,
        "headers_row_1": headers,
        "formula_count": len(formulas),
        "formula_text_sha256": hashlib.sha256(formula_blob).hexdigest(),
        "formula_examples": formulas[:8],
        "nonempty_formula_caches": cached_formula_values[:10],
        "data_validation_count": len(validations),
        "data_validations": validations,
        "auto_filter_ref": ws.auto_filter.ref,
        "tables": table_details,
        "freeze_panes": ws.freeze_panes,
        "blank_input_ranges": [
            _cell_range_blank(ws, bounds)
            for sheet_name, bounds in BLANK_INPUT_RANGES.items() if ws.title == sheet_name
        ],
        "blank_formula_output_ranges": [
            _formula_output_constants_blank(ws, bounds)
            for sheet_name, bounds in BLANK_OUTPUT_CONSTANT_RANGES.items() if ws.title == sheet_name
        ],
    }


def audit() -> dict[str, Any]:
    results = {}
    errors = []
    for key, spec in WORKBOOKS.items():
        path: Path = spec["path"]
        if not path.is_file():
            errors.append(f"missing workbook: {path}")
            continue
        digest = sha256_file(path)
        zip_status = _validate_zip_xml(path)
        if digest.lower() != spec["expected_sha256"].lower():
            errors.append(f"source SHA-256 changed for {path.name}")
        if zip_status["zip_test_error"] or zip_status["xml_parse_errors"]:
            errors.append(f"ZIP/XML validation failed for {path.name}")
        try:
            workbook = load_workbook(path, read_only=False, data_only=False, keep_links=True)
            cached_workbook = load_workbook(path, read_only=False, data_only=True, keep_links=True)
        except Exception as exc:
            errors.append(f"openpyxl load failed for {path.name}: {type(exc).__name__}: {exc}")
            continue
        if workbook.sheetnames != spec["sheets"]:
            errors.append(f"sheet names/order differ for {path.name}: {workbook.sheetnames!r}")
        sheet_rows = [_sheet_snapshot(ws, cached_workbook[ws.title]) for ws in workbook.worksheets]
        formula_count = sum(item["formula_count"] for item in sheet_rows)
        validation_count = sum(item["data_validation_count"] for item in sheet_rows)
        table_count = sum(len(item["tables"]) for item in sheet_rows)
        if formula_count != spec["formulas"]:
            errors.append(f"formula count differs for {path.name}: {formula_count} != {spec['formulas']}")
        if validation_count != spec["validations"]:
            errors.append(f"data validation count differs for {path.name}: {validation_count} != {spec['validations']}")
        if table_count != spec["tables"]:
            errors.append(f"table count differs for {path.name}: {table_count} != {spec['tables']}")
        if any(item["nonempty_formula_caches"] for item in sheet_rows):
            errors.append(f"unexpected populated formula cache found in {path.name}")
        for sheet in sheet_rows:
            for blank_range in sheet["blank_input_ranges"]:
                if blank_range["nonempty_count"]:
                    errors.append(f"unexpected nonblank input cells in {path.name} {sheet['sheet']} {blank_range['range']}")
            for output_range in sheet["blank_formula_output_ranges"]:
                if output_range["nonformula_constant_count"]:
                    errors.append(f"unexpected nonformula result cells in {path.name} {sheet['sheet']} {output_range['range']}")
        results[key] = {
            "path": str(path.resolve()), "bytes": path.stat().st_size,
            "sha256": digest, "expected_v6_sha256": spec["expected_sha256"],
            "zip_xml": zip_status, "sheet_names": workbook.sheetnames,
            "formula_count": formula_count, "sheets": sheet_rows,
            "validation_count": validation_count, "table_count": table_count,
        }
        workbook.close()
        cached_workbook.close()
    return {
        "status": "PASS_READ_ONLY" if not errors else "FAIL_READ_ONLY_AUDIT",
        "python": platform.python_version(), "openpyxl": __import__("openpyxl").__version__,
        "artifact_tool_status": "BLOCKED_RUNTIME_PREVIOUSLY_RECORDED; no repair/rebuild attempted",
        "new_xlsx_export": "NOT_RUN; source templates are blank and no new workbook is required",
        "spreadsheet_engine_recalculation": "NOT_RUN; openpyxl preserves formula text but does not calculate Excel formulas",
        "errors": errors, "workbooks": results,
    }


def main() -> int:
    report = audit()
    output = ROOT / "07_科研代码" / "logs" / "V8_workbook_read_only_audit.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "errors": report["errors"], "output": str(output.resolve())}, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS_READ_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
