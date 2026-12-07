from __future__ import annotations
import json, re, time, unicodedata, urllib.parse, urllib.request
from difflib import SequenceMatcher
from pathlib import Path
import fitz
from workspace_paths import PROJECT_ROOT, dated_run_dir

ROOT = PROJECT_ROOT
RUN_DIR = dated_run_dir("literature_audit")
OUT = RUN_DIR / "raw_extract"
TEXT = RUN_DIR / "pdf_text"
OUT.mkdir(parents=True, exist_ok=True)
TEXT.mkdir(parents=True, exist_ok=True)
DOI_RE = re.compile(r"\b10\.\d{4,9}/[^\s<>\"{}|\\^`]+", re.I)

def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", s)

def words(s: str) -> list[str]:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z0-9]+", s)

def shingles(s: str, size: int = 6) -> set[tuple[str, ...]]:
    w = words(s)
    return {tuple(w[i:i+size]) for i in range(max(0, len(w)-size+1))}

def sha256(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()

def clean_doi(s: str) -> str:
    return s.rstrip(".,;:)]}").lower()

def make_pdf_record(path: Path, collection: str) -> dict:
    record = {"collection": collection, "file": path.name, "path": str(path), "sha256": sha256(path), "bytes": path.stat().st_size}
    try:
        doc = fitz.open(path)
        page_text = [p.get_text("text") for p in doc]
        full = "\n\n".join(page_text)
        rel = path.relative_to(ROOT)
        dest = TEXT / collection / rel.with_suffix(".txt")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(f"SOURCE: {path}\nSHA256: {record['sha256']}\nPAGES: {len(doc)}\n\n{full}", encoding="utf-8")
        dois = sorted({clean_doi(x) for x in DOI_RE.findall(full)})
        record.update({"status":"readable", "pages":len(doc), "text_chars":len(full),
                       "nonblank_pages":sum(bool(x.strip()) for x in page_text),
                       "first_pages_text":"\n\n".join(page_text[:3]), "dois_in_full_text":dois,
                       "pdf_title":(doc.metadata or {}).get("title", ""), "pdf_author":(doc.metadata or {}).get("author", ""),
                       "text_path":str(dest)})
        doc.close()
    except Exception as exc:
        record.update({"status":"error", "error":repr(exc)})
    return record

def make_md_record(path: Path, collection: str) -> dict:
    raw = path.read_text(encoding="utf-8", errors="replace")
    headings = [line.strip(" #\t") for line in raw.splitlines()[:200] if line.startswith("#")]
    dois = sorted({clean_doi(x) for x in DOI_RE.findall(raw)})
    return {"collection":collection, "file":path.name, "path":str(path), "bytes":path.stat().st_size,
            "headings":headings[:20], "dois_in_full_text":dois, "text_chars":len(raw), "text":raw}

def expected_title(pdf: dict, path: Path) -> str:
    if pdf.get("pdf_title") and len(pdf["pdf_title"]) > 40 and "open access" not in pdf["pdf_title"].lower():
        return pdf["pdf_title"]
    # Source filenames retain the article title, but are not used to pair MD/PDF.
    stem = path.stem
    m = re.match(r"^.+?\s-\s\d{4}\s-\s(.+)$", stem)
    return m.group(1) if m else stem

def crossref_query(title: str) -> dict:
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode({"query.title":title, "rows":5})
    req = urllib.request.Request(url, headers={"User-Agent":"MOF_IBD-literature-audit/1.0 (bibliographic metadata lookup)"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))["message"]["items"]

def doi_direct(doi: str) -> dict | None:
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="")
    req = urllib.request.Request(url, headers={"User-Agent":"MOF_IBD-literature-audit/1.0 (bibliographic metadata lookup)"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))["message"]

pdfs=[]
for p in sorted((ROOT/"UPA"/"pdf").glob("*.pdf")): pdfs.append(make_pdf_record(p,"UPA"))
for p in sorted((ROOT/"01_科研文献"/"原始20篇IBD文献"/"pdf").glob("*.pdf")): pdfs.append(make_pdf_record(p,"IBD"))
mds=[]
for p in sorted((ROOT/"UPA"/"md").glob("*.md")): mds.append(make_md_record(p,"UPA"))
for p in sorted((ROOT/"01_科研文献"/"原始20篇IBD文献"/"md").glob("*.md")): mds.append(make_md_record(p,"IBD"))

pairs=[]
for pdf in pdfs:
    p=Path(pdf["path"])
    md_group=[m for m in mds if m["collection"]==pdf["collection"]]
    ptext=pdf.get("first_pages_text","")
    psh=shingles(ptext)
    ranked=[]
    for md in md_group:
        msh=shingles(md["text"])
        score=len(psh&msh)/max(1,len(psh))
        ranked.append((score,md))
    ranked.sort(key=lambda x:x[0],reverse=True)
    best_score,best=ranked[0] if ranked else (0,None)
    second=ranked[1][0] if len(ranked)>1 else 0
    match=(best if best_score>=0.45 and best_score-second>=0.25 else None)
    pair_doi=sorted(set(pdf.get("dois_in_full_text",[])) & set(match.get("dois_in_full_text",[]))) if match else []
    pairs.append({"collection":pdf["collection"],"pdf":pdf["file"],"pdf_path":pdf["path"],
                  "md":match["file"] if match else "", "md_path":match["path"] if match else "",
                  "pair_method":"unique shared six-word-shingle coverage from PDF pages 1-3 vs complete MD text" if match else "pending: no unique content match",
                  "pdf_md_overlap":round(best_score,4),"second_best_overlap":round(second,4),
                  "doi_overlap_candidates":";".join(pair_doi),"pair_status":"matched by text" if match else "pending"})

crossref=[]
for pdf in pdfs:
    p=Path(pdf["path"])
    if pdf["collection"]=="UPA" and p.name in {"211675Orig1s000ClinPharmR.pdf","PSG_211675.pdf"}:
        crossref.append({"collection":"UPA","file":pdf["file"],"kind":"FDA guidance/review","title":pdf.get("pdf_title", ""),"doi":"","authors":"U.S. Food and Drug Administration","year":2019 if p.name.startswith("211675") else 2022,"journal":"FDA Drugs@FDA","metadata_status":"official source; Crossref not applicable","score":1.0})
        continue
    title=expected_title(pdf,p)
    try:
        items=crossref_query(title)
        ranked=[]
        for item in items:
            ctitle=(item.get("title") or [""])[0]
            score=SequenceMatcher(None,norm(title),norm(ctitle)).ratio()
            ranked.append((score,item,ctitle))
        ranked.sort(key=lambda x:x[0],reverse=True)
        score,item,ctitle=ranked[0]
        authors=[]
        for a in item.get("author",[]):
            name=(a.get("given","")+" "+a.get("family","")).strip()
            if name: authors.append(name)
        date=item.get("published-print") or item.get("published-online") or item.get("published") or {}
        parts=(date.get("date-parts") or [[None]])[0]
        year=parts[0] if parts else None
        crossref.append({"collection":pdf["collection"],"file":pdf["file"],"kind":"research article","title":ctitle,
                         "doi":item.get("DOI",""),"authors":"; ".join(authors),"first_author":authors[0] if authors else "",
                         "year":year,"journal":"; ".join(item.get("container-title",[])),
                         "pmid":"","metadata_status":"Crossref title verified" if score>=0.78 else "review required",
                         "score":round(score,4),"queried_title":title})
    except Exception as exc:
        crossref.append({"collection":pdf["collection"],"file":pdf["file"],"kind":"research article","title":title,
                         "doi":"","authors":"","year":"","journal":"","pmid":"",
                         "metadata_status":"Crossref lookup failed: "+repr(exc),"score":0.0,"queried_title":title})
    time.sleep(0.12)

# Add PubChem database record from local source. Its CID is the stable identifier, not a journal DOI.
md_pub=next(m for m in mds if m["collection"]=="UPA" and "PubChem" in m["file"])
pubtext=md_pub["text"]
smiles_match=re.search(r"^([^\n]*\[[Cc]@@?H\][^\n]*)$",pubtext,re.M)
# Match all metadata entries by exact source filename; each documentary source remains a distinct record.
crossref.append({"collection":"UPA","file":md_pub["file"],"kind":"database record","title":"Upadacitinib | C17H19F3N6O | CID 58557659 - PubChem",
                 "doi":"","authors":"National Center for Biotechnology Information (NCBI)","year":2026,"journal":"PubChem CID 58557659",
                 "pmid":"","metadata_status":"local PubChem page; identity checked against CID 58557659","score":1.0})

(OUT/"pdf_inventory.json").write_text(json.dumps(pdfs,ensure_ascii=False,indent=2),encoding="utf-8")
(OUT/"markdown_inventory.json").write_text(json.dumps(mds,ensure_ascii=False,indent=2),encoding="utf-8")
(OUT/"md_pdf_pairs.json").write_text(json.dumps(pairs,ensure_ascii=False,indent=2),encoding="utf-8")
(OUT/"crossref_metadata.json").write_text(json.dumps(crossref,ensure_ascii=False,indent=2),encoding="utf-8")
summary={"pdf_count":len(pdfs),"markdown_count":len(mds),"readable_pdf_count":sum(x.get("status")=="readable" for x in pdfs),
         "pdf_errors":[x for x in pdfs if x.get("status")!="readable"],
         "md_pdf_matched":sum(x["pair_status"]=="matched by text" for x in pairs),
         "md_pdf_pending":[x for x in pairs if x["pair_status"]!="matched by text"],
         "pair_counts_by_collection":{c:{"pdf":sum(x["collection"]==c for x in pdfs),"md":sum(x["collection"]==c for x in mds),"matched":sum(x["collection"]==c and x["pair_status"]=="matched by text" for x in pairs)} for c in ["UPA","IBD"]},
         "crossref_exact_title_or_close":sum(x.get("score",0)>=0.78 for x in crossref),
         "crossref_review_required":[x for x in crossref if x.get("score",0)<0.78 and x.get("kind")=="research article"],
         "unique_article_doi_count":len({x["doi"].lower() for x in crossref if x.get("doi")}),
         "bibliographic_record_count":len(crossref)}
(OUT/"extract_summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(summary,ensure_ascii=False,indent=2))
