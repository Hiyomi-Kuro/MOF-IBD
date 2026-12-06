#!/usr/bin/env python3
"""Validate a measured DOE CSV and optionally fit one full quadratic response."""
from __future__ import annotations

import argparse
import json
import sys

from mof_ibd.doe_analysis import DoeInputError, RESPONSE_COLUMNS, analyze_doe_csv


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="CSV exported from the registered 15-run DOE matrix")
    parser.add_argument("--response", choices=RESPONSE_COLUMNS, help="fit only after all 15 real response values are entered")
    parser.add_argument("--seed", type=int, default=20261023)
    parser.add_argument("--out", help="optional JSON output path; a failed fit writes no output file")
    args = parser.parse_args()
    try:
        result = analyze_doe_csv(args.input, args.response, args.seed)
    except (DoeInputError, OSError) as exc:
        print(json.dumps({"status": "REFUSED", "reason": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 2
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        from pathlib import Path
        Path(args.out).write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
