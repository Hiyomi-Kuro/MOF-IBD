#!/usr/bin/env python3
"""Heuristic UPA conformer-bbox vs literature pore-window screen."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from workspace_paths import PROJECT_ROOT


def classify(window: float | None, short_cross_section: float) -> str:
    if window is None:
        return "unreported"
    if window < 0.75 * short_cross_section:
        return "unlikely intact access"
    if window < 1.15 * short_cross_section:
        return "marginal/conditional"
    return "nominal window fit; validate experimentally"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input", type=Path,
        default=PROJECT_ROOT / "05_载药计算" / "来源输入" / "pore_match_inputs.json",
    )
    parser.add_argument(
        "--output", type=Path,
        default=PROJECT_ROOT / "05_载药计算" / "pore_match_screen.csv",
    )
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    short = data["upa_cross_section_min_A"]
    rows = [{
        "material": candidate["name"], "window_A": candidate["window_A"],
        "cage_A": candidate["cage_A"],
        "upa_bbox_A": " x ".join(map(str, data["upa_best_bbox_A"])),
        "short_cross_section_A": short,
        "screen": classify(candidate["window_A"], short),
        "source": candidate["url"], "reason": candidate["note"],
        "limitation": data["caveat"],
    } for candidate in data["candidates"]]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
