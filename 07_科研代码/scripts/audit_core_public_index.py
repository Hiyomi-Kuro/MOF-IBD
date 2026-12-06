#!/usr/bin/env python3
"""Search only downloaded lightweight CoRE public CSV indexes; never fetch CIFs."""
from __future__ import annotations

import argparse
import csv
import hashlib
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
INDEX_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V7_外部索引_CoRE"
RELEASES = {
    "2019_ASR_public": ("2019-11-01-ASR-public_12020.csv", "10.5281/zenodo.7691378", "1.1.4", "ASR"),
    "2019_FSR_public": ("2019-11-01-FSR-public_7061.csv", "10.5281/zenodo.7691378", "1.1.4", "FSR"),
    "2024_ASR_public": ("ASR_20241119.csv", "10.5281/zenodo.14184621", "2.0.1", "ASR"),
    "2024_FSR_public": ("FSR_20241119.csv", "10.5281/zenodo.14184621", "2.0.1", "FSR"),
}
NAME_PATTERNS = {
    "MOF-808": re.compile(r"mof[-_ ]?808", re.I),
    "UiO-66": re.compile(r"uio[-_ ]?66", re.I),
    "MIL-101": re.compile(r"mil[-_ ]?101", re.I),
    "MIL-53": re.compile(r"mil[-_ ]?53", re.I),
    "Fe-BDC": re.compile(r"fe[-_ ]?bdc|iron[-_ ]?terephthal", re.I),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "04_MOF_MCOF" / "结构文件" / "V7_CoRE_index_search.csv")
    args = parser.parse_args(argv)
    output: list[dict[str, str]] = []
    release_stats: dict[str, dict[str, object]] = {}
    matches_by_release: dict[str, list[dict[str, str]]] = {}
    for release, (filename, doi, version, variant) in RELEASES.items():
        path = INDEX_DIR / filename
        if not path.is_file():
            raise SystemExit(f"required lightweight index is missing: {path}")
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        content_hash = sha256(path)
        release_stats[release] = {"rows": len(rows), "sha256": content_hash, "doi": doi, "version": version, "variant": variant}
        named = [row for row in rows if any(pattern.search(str(row.get("filename", ""))) for pattern in NAME_PATTERNS.values())]
        matches_by_release[release] = named
        fe_count = sum(1 for row in rows if str(row.get("All_Metals", "")).strip() == "Fe")
        for row in named:
            filename_value = str(row.get("filename", ""))
            metal_set = str(row.get("All_Metals", "")).strip()
            if re.search(r"UiO[-_ ]?66.*Ce2Zr4", filename_value, re.I):
                status = "REJECT_SCIENTIFIC_IDENTITY_MISMATCH_UiO66_Ce_Zr_NOT_UiO66_NH2"
            elif re.search(r"MIL[-_ ]?53.*Al", filename_value, re.I) or metal_set == "Al":
                status = "REJECT_SCIENTIFIC_IDENTITY_MISMATCH_Al_NOT_Fe"
            else:
                status = "INDEX_NAME_MATCH_REQUIRES_SOURCE_CIF_AND_CHEMISTRY_REVIEW"
            output.append({
                "row_type": "INDEX_NAME_MATCH", "query": "matched one or more name terms", "release": release,
                "version": version, "source_doi": doi, "index_file": filename, "index_sha256": content_hash,
                "index_record_id": filename_value, "all_metals": metal_set,
                "reported_source_doi": str(row.get("DOI_public", "")).strip(),
                "source_note": str(row.get("Note", "")).strip(), "selection_status": status,
                "source_cif_downloaded": "NO", "license": "CC-BY-4.0",
            })
        for query, pattern in NAME_PATTERNS.items():
            count = sum(1 for row in rows if pattern.search(str(row.get("filename", ""))))
            output.append({
                "row_type": "QUERY_AUDIT", "query": query, "release": release,
                "version": version, "source_doi": doi, "index_file": filename, "index_sha256": content_hash,
                "index_record_id": "", "all_metals": "", "reported_source_doi": "",
                "source_note": f"filename_keyword_match_count={count}; Fe_record_count_by_All_Metals={fe_count}; index_schema_does_not_store_full_formula_or_linker_identity",
                "selection_status": "NO_NAME_MATCH_NOT_EVIDENCE_OF_ABSENCE" if count == 0 else "NAME_MATCHES_LISTED_ABOVE; NO_CIF_SELECTED",
                "source_cif_downloaded": "NO", "license": "CC-BY-4.0",
            })
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fields = ("row_type", "query", "release", "version", "source_doi", "index_file", "index_sha256", "index_record_id", "all_metals", "reported_source_doi", "source_note", "selection_status", "source_cif_downloaded", "license")
    with args.out.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(output)
    for release, stats in release_stats.items():
        print(f"{release}: rows={stats['rows']} sha256={stats['sha256']} doi={stats['doi']} version={stats['version']}")
    print(f"wrote {len(output)} bounded index/query rows to {args.out.resolve()}; no CIF archives downloaded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
