#!/usr/bin/env python3
"""Correct serial release sampling CSVs for aliquot removal and replenishment."""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from mof_ibd.serial_sampling import SerialSamplingError, correct_serial_sampling


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="serial sampling CSV; one or more series_id groups")
    parser.add_argument("--out", required=True, help="new corrected CSV path")
    parser.add_argument("--overwrite", action="store_true", help="replace an existing output deliberately")
    args = parser.parse_args()
    source = Path(args.input)
    target = Path(args.out)
    if source.resolve() == target.resolve():
        print("REFUSED: output must be a new path; preserve the raw input CSV", file=sys.stderr)
        return 2
    if target.exists() and not args.overwrite:
        print(f"REFUSED: output exists: {target} (use --overwrite only for a deliberate replacement)", file=sys.stderr)
        return 2

    try:
        with source.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if not reader.fieldnames:
                raise SerialSamplingError("input CSV has no header")
            original_rows = list(reader)
        if not original_rows:
            raise SerialSamplingError("input CSV has no measurement rows; template data are not results")

        grouped: dict[str, list[tuple[int, dict[str, str]]]] = {}
        for index, row in enumerate(original_rows):
            series = (row.get("series_id") or "").strip()
            if not series:
                raise SerialSamplingError(f"CSV row {index + 2}: series_id is required")
            grouped.setdefault(series, []).append((index, row))

        output_rows: list[dict[str, object] | None] = [None] * len(original_rows)
        for series, indexed in grouped.items():
            try:
                results = correct_serial_sampling([row for _, row in indexed])
            except SerialSamplingError as exc:
                raise SerialSamplingError(f"series {series}: {exc}") from exc
            for (original_index, _), result in zip(indexed, results, strict=True):
                output_rows[original_index] = result

        completed = [row for row in output_rows if row is not None]
        output_fields = list(reader.fieldnames) + [
            "current_liquid_upa_lower_mg", "current_liquid_upa_upper_mg",
            "prior_sampled_upa_lower_mg", "prior_sampled_upa_upper_mg",
            "prior_replacement_upa_lower_mg", "prior_replacement_upa_upper_mg",
            "expected_vessel_volume_before_sample_ml", "volume_balance_delta_ml",
            "cumulative_net_released_upa_lower_mg", "cumulative_net_released_upa_upper_mg",
            "correction_assumption",
        ]
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=output_fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(completed)
    except (OSError, SerialSamplingError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2

    print(f"SERIAL_SAMPLING_CORRECTED rows={len(completed)} series={len(grouped)} output={target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
