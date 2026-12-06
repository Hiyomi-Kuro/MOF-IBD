#!/usr/bin/env python3
"""Fetch and freeze Phase 11 external source metadata (PubMed, PubChem, DailyMed).

This script only downloads public metadata / labels. It does not interpret them
as project measurements. Every response is stored byte-for-byte with a SHA-256
receipt so that later tables can be regenerated from frozen inputs.

Usage (from the repository root):
  python 07_科研代码/scripts/fetch_phase11_external_sources.py --outdir .tmp/runs/<date>/phase11_candidate_payload_screening
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

PUBMED_IDS = [
    "25724700",  # curcumin + mesalamine UC RCT
    "39612780",  # curcumin UC systematic review / meta-analysis
    "42889712",  # 2026 curcumin UC RCT
    "39241013",  # berberine + 5-ASA UC meta-analysis
    "41585440",  # curcumin-berberine microcapsule 2026
    "26002728",  # resveratrol UC randomised pilot
    "42942906",  # 2026 dietary polyphenol IBD RCT meta-analysis
]
PUBMED_QUERIES = [
    "Upadacitinib induction maintenance moderately to severely active ulcerative colitis Danese",
    "Upadacitinib induction maintenance Crohn's disease Loftus",
    "Tofacitinib octave ulcerative colitis phase 3",
    "Ozanimod True North ulcerative colitis",
    "Etrasimod ELEVATE ulcerative colitis phase 3",
    "Budesonide MMX ulcerative colitis phase 3",
    "Mesalamine delayed release ulcerative colitis randomised",
]

PUBCHEM_NAMES = [
    "mesalamine",
    "budesonide",
    "upadacitinib",
    "tofacitinib",
    "ozanimod",
    "etrasimod",
    "curcumin",
    "berberine",
    "quercetin",
    "resveratrol",
    "epigallocatechin gallate",
    "sulforaphane",
    "urolithin A",
]
PUBMED_PROPS = (
    "MolecularFormula,MolecularWeight,ExactMass,CanonicalSMILES,IsomericSMILES,"
    "InChIKey,IUPACName,XLogP,TPSA,HBondDonorCount,HBondAcceptorCount,"
    "RotatableBondCount,HeavyAtomCount,Complexity"
)

DAILYMED_DRUGS = {
    "mesalamine_lialda": "lialda",
    "budesonide_uceris": "uceris",
    "upadacitinib_rinvoq": "rinvoq",
    "tofacitinib_xeljanz": "xeljanz",
    "ozanimod_zeposia": "zeposia",
    "etrasimod_velsipity": "velsipity",
}

UA = "MOF_IBD-research-fetcher/1.0 (non-commercial academic metadata retrieval)"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(url: str, *, timeout: int = 60, attempts: int = 4) -> tuple[bytes, dict]:
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = response.read()
                return data, {
                    "url": url,
                    "requested_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "http_status": response.status,
                    "content_type": response.headers.get("content-type"),
                    "bytes": len(data),
                    "sha256": sha256_bytes(data),
                }
        except Exception as exc:  # noqa: BLE001 - network retry with recorded failure
            last_error = exc
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"fetch failed after {attempts} attempts: {url}: {last_error}")


def save(path: Path, data: bytes, receipt: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        old = path.read_bytes()
        if sha256_bytes(old) != receipt["sha256"]:
            raise SystemExit(f"refusing to overwrite changed frozen file: {path}")
        return
    path.write_bytes(data)


def pubmed_esummary(ids: list[str], outdir: Path, name: str) -> dict:
    joined = ",".join(ids)
    url = (
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
        f"?db=pubmed&id={joined}&retmode=json"
    )
    data, receipt = fetch(url)
    save(outdir / f"pubmed_esummary_{name}.json", data, receipt)
    return json.loads(data)


def pubmed_efetch(ids: list[str], outdir: Path, tags: str) -> dict:
    joined = ",".join(ids)
    url = (
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
        f"?db=pubmed&id={joined}&retmode=xml&rettype=abstract"
    )
    data, receipt = fetch(url)
    name = "pubmed_efetch_" + "_".join(tags) + ".xml"
    save(outdir / name, data, receipt)
    return receipt


def pubmed_search(query: str, outdir: Path, tag: str) -> dict:
    url = (
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
        f"?db=pubmed&term={urllib.parse.quote(query)}&retmode=json&retmax=5"
    )
    data, receipt = fetch(url)
    save(outdir / f"pubmed_esearch_{tag}.json", data, receipt)
    return json.loads(data)


def pubchem_fetch(name: str, outdir: Path) -> dict:
    encoded = urllib.parse.quote(name)
    url = (
        f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{encoded}/property/"
        f"{PUBMED_PROPS}/JSON"
    )
    data, receipt = fetch(url)
    save(outdir / f"pubchem_properties_{name.replace(' ', '_')}.json", data, receipt)
    return json.loads(data)


def pubchem_cidsynonyms(cid: int, outdir: Path) -> dict:
    url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/synonyms/JSON"
    data, receipt = fetch(url)
    save(outdir / f"pubchem_synonyms_{cid}.json", data, receipt)
    return json.loads(data)


def dailymed_list(brand: str, outdir: Path, tag: str) -> dict:
    url = (
        "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls.json"
        f"?drug_name={urllib.parse.quote(brand)}&pagesize=50"
    )
    data, receipt = fetch(url)
    save(outdir / f"dailymed_spls_{tag}.json", data, receipt)
    return json.loads(data)


def dailymed_spl(setid: str, outdir: Path, tag: str) -> tuple[bytes, dict]:
    url = f"https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/{setid}.xml"
    data, receipt = fetch(url)
    save(outdir / f"dailymed_spl_{tag}.xml", data, receipt)
    return data, receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--skip-dailymed", action="store_true")
    parser.add_argument("--skip-pubchem", action="store_true")
    args = parser.parse_args()
    outdir = args.outdir.resolve()
    raw = outdir / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    receipts: list[dict] = []

    pubmed = pubmed_esummary(PUBMED_IDS, raw, "core")
    receipts.append({"kind": "pubmed_esummary", "ids": PUBMED_IDS})
    pubmed_efetch(PUBMED_IDS, raw, ["curcumin", "berberine", "resveratrol", "polyphenol"])
    receipts.append({"kind": "pubmed_efetch", "ids": PUBMED_IDS})

    resolved: dict[str, list[str]] = {}
    for index, query in enumerate(PUBMED_QUERIES):
        tag = f"q{index:02d}"
        payload = pubmed_search(query, raw, tag)
        ids = payload.get("esearchresult", {}).get("idlist", [])
        resolved[query] = ids
        if ids:
            pubmed_esummary(ids, raw, tag)
            pubmed_efetch(ids, raw, [tag])
        time.sleep(0.4)
    (raw / "pubmed_query_resolution.json").write_text(
        json.dumps(resolved, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    if not args.skip_pubchem:
        pubchem: dict[str, dict] = {}
        for name in PUBCHEM_NAMES:
            payload = pubchem_fetch(name, raw)
            props = payload.get("PropertyTable", {}).get("Properties", [{}])[0]
            pubchem[name] = props
            cid = props.get("CID")
            if cid:
                try:
                    pubchem_cidsynonyms(int(cid), raw)
                except Exception as exc:  # noqa: BLE001 - recorded, not hidden
                    pubchem[name]["synonym_error"] = str(exc)
            time.sleep(0.25)
        (raw / "pubchem_resolved_summary.json").write_text(
            json.dumps(pubchem, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    if not args.skip_dailymed:
        label_index: dict[str, dict] = {}
        for tag, brand in DAILYMED_DRUGS.items():
            payload = dailymed_list(brand, raw, tag)
            entries = payload.get("data", [])
            chosen = None
            for entry in entries:
                title = (entry.get("title") or "").upper()
                if brand.upper() in title:
                    chosen = entry
                    break
            if chosen is None and entries:
                chosen = entries[0]
            if chosen is None:
                label_index[tag] = {"brand": brand, "status": "NO_LABEL_FOUND"}
                continue
            setid = chosen.get("setid")
            spl, receipt = dailymed_spl(setid, raw, tag)
            label_index[tag] = {
                "brand": brand,
                "query": brand,
                "setid": setid,
                "title": chosen.get("title"),
                "published_date": chosen.get("published_date"),
                "spl_xml": f"dailymed_spl_{tag}.xml",
                "spl_sha256": receipt["sha256"],
                "spl_bytes": receipt["bytes"],
                "spl_url": receipt["url"],
                "candidate_count_for_query": len(entries),
            }
            time.sleep(0.4)
        (raw / "dailymed_label_index.json").write_text(
            json.dumps(label_index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    (raw / "fetch_receipts.json").write_text(
        json.dumps(receipts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"outdir": str(outdir), "status": "FETCH_COMPLETE",
                      "pubmed_ids": PUBMED_IDS,
                      "resolved_queries": {k: v for k, v in resolved.items()}},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
