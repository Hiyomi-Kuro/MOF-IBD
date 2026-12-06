#!/usr/bin/env python3
"""Resolve Phase 11 pivotal-trial titles via Europe PMC and freeze metadata.

Europe PMC is used only for bibliographic resolution (PMID/DOI/title). Every
candidate hit is stored so that the selection step can be audited; the script
does not decide silently which trial is the right one.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = "MOF_IBD-research-fetcher/1.0"

TRIALS = {
    "UPA_UC_Lancet2022": "Upadacitinib as induction and maintenance therapy for moderately to severely active ulcerative colitis",
    "UPA_CD_NEJM2023": "Upadacitinib induction and maintenance therapy for Crohn's disease",
    "TOFA_UC_NEJM2017": "Tofacitinib as induction and maintenance therapy for ulcerative colitis",
    "OZANIMOD_UC_NEJM2021": "Ozanimod as induction and maintenance therapy for ulcerative colitis",
    "ETRASIMOD_UC_Lancet2023": "Etrasimod as induction and maintenance therapy for ulcerative colitis ELEVATE",
    "BUDESONIDE_MMX_UC_CORE1": "Once-daily budesonide MMX extended-release tablets induce remission mild to moderate ulcerative colitis CORE I",
    "BUDESONIDE_MMX_UC_CORE2": "Budesonide MMX induction remission mild to moderate ulcerative colitis CORE II",
    "MESALAMINE_ASCEND": "Delayed-release oral mesalamine 4.8 g/day 800 mg tablets compared with 2.4 g/day moderately active ulcerative colitis ASCEND",
    "BUDESONIDE_CD_NEJM1994": "Oral budesonide for active Crohn's disease Greenberg",
}


def fetch_json(url: str, timeout: int = 120, attempts: int = 3) -> dict:
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read())
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(3.0 * (attempt + 1))
    raise RuntimeError(f"Europe PMC query failed: {url}: {last}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--sleep", type=float, default=0.4)
    args = parser.parse_args()
    raw = args.outdir.resolve() / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    resolution: dict[str, dict] = {}
    for key, title in TRIALS.items():
        url = (
            "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query="
            + urllib.parse.quote(title)
            + "&format=json&pageSize=5&resultType=lite"
        )
        payload = fetch_json(url)
        hits = []
        for result in payload.get("resultList", {}).get("result", []):
            hits.append({
                "pmid": result.get("pmid"),
                "doi": result.get("doi"),
                "title": result.get("title"),
                "journal": (result.get("journalInfo") or {}).get("journal", {}).get("title"),
                "pubYear": result.get("pubYear"),
                "pubType": result.get("pubTypeList", {}).get("pubType"),
            })
        resolution[key] = {"query_title": title, "hits": hits}
        time.sleep(args.sleep)
    (raw / "europepmc_trial_resolution.json").write_text(
        json.dumps(resolution, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for key, item in resolution.items():
        print(f"=== {key}")
        for hit in item["hits"][:3]:
            print(f"  {hit['pmid']} | {hit['pubYear']} | {hit['journal']} | {hit['title']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
