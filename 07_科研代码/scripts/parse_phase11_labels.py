#!/usr/bin/env python3
"""Parse frozen DailyMed SPL XML labels into a structured Phase 11 JSON.

Only public label text is read. The output keeps the label section boundaries so
that every extracted indication can be traced back to the SPL section and the
frozen XML SHA-256.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

NS = {"v": "urn:hl7-org:v3"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text_of(element) -> str:
    raw = " ".join(" ".join(element.itertext()).split())
    return raw


def section_rows(root) -> list[dict]:
    rows = []
    for section in root.iter("{urn:hl7-org:v3}section"):
        title_element = section.find("v:title", NS)
        code_element = section.find("v:code", NS)
        if title_element is None:
            continue
        title = text_of(title_element)
        code = code_element.get("code") if code_element is not None else None
        direct_text = " ".join(
            text_of(child) for child in section
            if child.tag == "{urn:hl7-org:v3}text"
        )
        rows.append({"title": title, "code": code, "text": direct_text or text_of(section)})
    return rows


def find_section(rows: list[dict], pattern: str, *, exclude: str | None = None) -> dict | None:
    for row in rows:
        if re.search(pattern, row["title"], re.IGNORECASE) and not (
            exclude and re.search(exclude, row["title"], re.IGNORECASE)
        ):
            return row
    return None


def parse_label(path: Path) -> dict:
    root = ET.parse(path).getroot()
    effective = root.find(".//v:effectiveTime", NS)
    effective_value = effective.get("value") if effective is not None else None
    title_element = root.find(".//v:title", NS)
    rows = section_rows(root)
    boxed = find_section(rows, r"WARNING:.*(SERIOUS|MORTALITY|MALIGNANCY)", exclude="PRECAUTIONS")
    indications = find_section(rows, r"^\s*1\s+INDICATIONS AND USAGE")
    dosage = find_section(rows, r"^\s*2\s+DOSAGE AND ADMINISTRATION")
    # Indication subsections (1.x) are separate SPL sections.
    indication_subsections = [
        row for row in rows
        if re.match(r"^1\.\d+\s", row["title"])
    ]
    dosage_subsections = [
        row for row in rows
        if re.match(r"^2\.\d+\s", row["title"])
    ]
    return {
        "source_xml": path.name,
        "source_sha256": sha256(path),
        "effective_time": effective_value,
        "title": text_of(title_element) if title_element is not None else None,
        "boxed_warning": boxed["text"] if boxed else None,
        "indications_full": indications["text"] if indications else None,
        "dosage_full": dosage["text"] if dosage else None,
        "indication_subsections": indication_subsections,
        "dosage_subsections": dosage_subsections,
        "all_section_titles": [row["title"] for row in rows],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rawdir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = {}
    for path in sorted(args.rawdir.glob("dailymed_spl_*.xml")):
        result[path.stem.replace("dailymed_spl_", "")] = parse_label(path)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for key, value in result.items():
        print(f"{key}: effective={value['effective_time']} indications_chars={len(value['indications_full'] or '')} boxed_chars={len(value['boxed_warning'] or '')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
