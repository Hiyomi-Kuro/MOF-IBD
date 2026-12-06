#!/usr/bin/env python3
"""Rebuild low-sampling V10 metric columns from Zeo++ raw JSON parser keys.

This preserves the first CSV byte-for-byte as a diagnostic archive, then
corrects only mass-specific ASA/AV and their three-probe sensitivity values.
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_18模型ZeoPP孔隙比较.csv"
RAW_ROOT = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_ZeoPP原始运行"
LOG_PATH = ROOT / "07_科研代码" / "logs" / "V10_ZeoPP_low_csv_parser_key_correction.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def get_run(result: dict, label: str) -> dict:
    return next(run["parsed"] for run in result["runs"] if run["label"] == label)


def main() -> int:
    if not CSV_PATH.is_file():
        raise SystemExit(f"missing low-sampling comparison: {CSV_PATH}")
    backup = CSV_PATH.with_name("V10_MOF808_18模型ZeoPP孔隙比较_原始未修正解析.csv")
    if backup.exists():
        raise SystemExit(f"refusing to replace existing parser diagnostic archive: {backup}")
    original_hash = sha256(CSV_PATH)
    shutil.copy2(CSV_PATH, backup)

    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        rows = list(reader)
        fields = list(reader.fieldnames or [])
    expected = {"model", "calculation_status", "ASA_m2_g", "AV_cm3_g", "sensitivity_1p0_1p2_1p5"}
    if not expected.issubset(fields):
        raise SystemExit(f"comparison schema lacks required columns: {sorted(expected - set(fields))}")

    repaired: list[str] = []
    for row in rows:
        model = row["model"]
        raw = RAW_ROOT / f"YANG2021_MODEL_{model}" / "zeopp_result.json"
        if not raw.is_file():
            if row.get("calculation_status", "").startswith("PASS"):
                raise SystemExit(f"successful model {model} has no Zeo++ result JSON")
            continue
        result = json.loads(raw.read_text(encoding="utf-8"))
        if not result.get("status", "").startswith("PASS"):
            continue
        sa = get_run(result, "sa_1p2_main")
        vol = get_run(result, "vol_1p2_main")
        if sa.get("ASA_m^2/g") is None or vol.get("AV_cm^3/g") is None:
            raise SystemExit(f"expected Zeo++ mass-specific parser keys absent for model {model}")

        sensitivity = {}
        for probe, sa_label, vol_label, chan_label in [
            ("1.0", "sa_1p0_sensitivity", "vol_1p0_sensitivity", "chan_probe_1p0"),
            ("1.2", "sa_1p2_main", "vol_1p2_main", "chan_probe_1p2"),
            ("1.5", "sa_1p5_sensitivity", "vol_1p5_sensitivity", "chan_probe_1p5"),
        ]:
            s1, v1 = get_run(result, sa_label), get_run(result, vol_label)
            ch = get_run(result, chan_label).get("Channels", {})
            sensitivity[probe] = {
                "ASA_m2_g": s1.get("ASA_m^2/g"),
                "AV_cm3_g": v1.get("AV_cm^3/g"),
                "volume_fraction": v1.get("AV_Volume_fraction"),
                "dimensionality": ch.get("Dimensionalities", []),
            }
        row["ASA_m2_g"] = sa["ASA_m^2/g"]
        row["AV_cm3_g"] = vol["AV_cm^3/g"]
        row["sensitivity_1p0_1p2_1p5"] = json.dumps(sensitivity, ensure_ascii=True, sort_keys=True)
        repaired.append(model)

    temp = CSV_PATH.with_suffix(".corrected.tmp.csv")
    with temp.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    if sha256(backup) != original_hash:
        raise SystemExit("diagnostic CSV archive SHA-256 mismatch")
    temp.replace(CSV_PATH)

    log = {
        "timestamp_sg": datetime.now(ZoneInfo("Asia/Singapore")).isoformat(timespec="seconds"),
        "reason": "Corrected parser field-name mismatch: ASA_m^2/g and AV_cm^3/g.",
        "original_unmodified_csv_archive": str(backup.resolve()),
        "original_csv_sha256": original_hash,
        "corrected_csv": str(CSV_PATH.resolve()),
        "corrected_csv_sha256": sha256(CSV_PATH),
        "models_repaired": repaired,
        "repair_count": len(repaired),
    }
    LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(log, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
