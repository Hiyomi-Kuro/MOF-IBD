#!/usr/bin/env python3
"""Assemble Phase 11 candidate-payload tables from frozen sources.

Outputs (all under 05_载药计算/多候选载荷筛选/):
  candidate_payload_master.csv
  candidate_evidence_matrix.csv
  clinical_trial_extraction.csv
  molecular_properties.csv
  mof_payload_compatibility.csv
  source_registry.csv

The script never invents a measured value. Unavailable fields are marked
NOT_REPORTED / NOT_VERIFIED / NOT_ACCESSED, and every substantive row links to
a source id that resolves in source_registry.csv.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ACCESS_DATE = date(2026, 11, 24).isoformat()

LABELS = {
    "mesalamine_lialda": {
        "agency": "US FDA (DailyMed SPL)",
        "product": "LIALDA (mesalamine) delayed-release tablets",
        "setid": "3098a080-be86-4265-9818-7fc4beab77b7",
        "effective": "2026-10-26",
        "published": "2026-10-28",
        "indication": "Induction and maintenance of remission in adult patients with mildly to moderately active ulcerative colitis; treatment of mildly to moderately active UC in pediatric patients weighing at least 24 kg.",
        "url": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3098a080-be86-4265-9818-7fc4beab77b7",
        "local": "01_科研文献/候选载荷证据库/监管标签/dailymed_spl_mesalamine_lialda.xml",
    },
    "budesonide_uceris_tablet": {
        "agency": "US FDA (DailyMed SPL)",
        "product": "UCERIS (budesonide) extended-release tablets",
        "setid": "92cbb190-8851-46ed-bfe0-166ca62ef2e9",
        "effective": "2024-10-21",
        "published": "2024-10-23",
        "indication": "Induction of remission in patients with active, mild to moderate ulcerative colitis.",
        "url": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=92cbb190-8851-46ed-bfe0-166ca62ef2e9",
        "local": "01_科研文献/候选载荷证据库/监管标签/dailymed_spl_budesonide_uceris_tablet.xml",
    },
    "budesonide_dr_capsule": {
        "agency": "US FDA (DailyMed SPL)",
        "product": "Budesonide delayed-release capsules",
        "setid": "3a18d5a7-04c5-4137-8155-70a8adc0a48b",
        "effective": "2025-04-30",
        "published": "2026-11-23",
        "indication": "Treatment of mild to moderate active Crohn's disease involving the ileum and/or the ascending colon in patients 8 years and older; maintenance of clinical remission of mild to moderate Crohn's disease involving the ileum and/or the ascending colon for up to 3 months in adults.",
        "url": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3a18d5a7-04c5-4137-8155-70a8adc0a48b",
        "local": "01_科研文献/候选载荷证据库/监管标签/dailymed_spl_budesonide_dr_capsule.xml",
    },
    "upadacitinib_rinvoq": {
        "agency": "US FDA (DailyMed SPL)",
        "product": "RINVOQ / RINVOQ LQ (upadacitinib)",
        "setid": "2966aec7-2ef0-923c-d8ff-fe1a957bf095",
        "effective": "2026-06-30",
        "published": "2026-07-15",
        "indication": "Adults with moderately to severely active ulcerative colitis who had an inadequate response or intolerance to one or more TNF blockers (or in whom TNF blockers are clinically inadvisable after at least one approved systemic therapy); adults with moderately to severely active Crohn's disease under the same TNF-blocker limitation. Boxed warning for serious infections, mortality, malignancy, MACE and thrombosis.",
        "url": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2966aec7-2ef0-923c-d8ff-fe1a957bf095",
        "local": "01_科研文献/候选载荷证据库/监管标签/dailymed_spl_upadacitinib_rinvoq.xml",
    },
    "tofacitinib_xeljanz": {
        "agency": "US FDA (DailyMed SPL)",
        "product": "XELJANZ / XELJANZ XR (tofacitinib)",
        "setid": "cf74ba2f-afc5-4baa-8594-979c889a5831",
        "effective": "2026-11-10",
        "published": "2026-11-13",
        "indication": "Adults with moderately to severely active ulcerative colitis who had an inadequate response or intolerance to one or more TNF blockers. No Crohn's disease indication. Boxed warning for serious infections, mortality, malignancy, MACE and thrombosis.",
        "url": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=cf74ba2f-afc5-4baa-8594-979c889a5831",
        "local": "01_科研文献/候选载荷证据库/监管标签/dailymed_spl_tofacitinib_xeljanz.xml",
    },
    "ozanimod_zeposia": {
        "agency": "US FDA (DailyMed SPL)",
        "product": "ZEPOSIA (ozanimod) capsules",
        "setid": "93ce2fab-edfb-4804-8074-963071de51e4",
        "effective": "2026-04-16",
        "published": "2026-04-17",
        "indication": "Adults with moderately to severely active ulcerative colitis; also relapsing forms of multiple sclerosis. No Crohn's disease indication.",
        "url": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=93ce2fab-edfb-4804-8074-963071de51e4",
        "local": "01_科研文献/候选载荷证据库/监管标签/dailymed_spl_ozanimod_zeposia.xml",
    },
    "etrasimod_velsipity": {
        "agency": "US FDA (DailyMed SPL)",
        "product": "VELSIPITY (etrasimod) tablets",
        "setid": "65171e4a-d136-4abc-b08c-c40c1b486ff6",
        "effective": "2025-08-18",
        "published": "2025-08-21",
        "indication": "Adults with moderately to severely active ulcerative colitis. No Crohn's disease indication.",
        "url": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=65171e4a-d136-4abc-b08c-c40c1b486ff6",
        "local": "01_科研文献/候选载荷证据库/监管标签/dailymed_spl_etrasimod_velsipity.xml",
    },
}

GUIDELINES = {
    "ACG2025_UC": {
        "citation": "Rubin DT, Ananthakrishnan AN, Siegel CA, Barnes EL, Long MD. ACG Clinical Guideline Update: Ulcerative Colitis in Adults. Am J Gastroenterol. 2025;120(6):1187-1224.",
        "doi": "10.14309/ajg.0000000000003463",
        "url": "https://gi.org/journals-publications/ebgi/alkazzi_aug2025/",
        "local": "01_科研文献/候选载荷证据库/指南/acg2025_uc.html",
        "date": "2025-08-19",
    },
    "ACG2025_CD": {
        "citation": "Lichtenstein GR, Loftus EV Jr, Isaacs KL, et al. ACG Clinical Guideline: Management of Crohn's Disease in Adults. Am J Gastroenterol. 2025;120(6):1225-1264.",
        "doi": "10.14309/ajg.0000000000003465",
        "url": "https://gi.org/journals-publications/ebgi/zhai_dalal_sep2025/",
        "local": "01_科研文献/候选载荷证据库/指南/acg2025_cd.html",
        "date": "2025-09-17",
    },
}

TRIALS = [
    {
        "trial_id": "MES_ASCEND_II", "payload_id": "mesalamine", "trial_name": "ASCEND II",
        "pmid": "16279903", "doi": "10.1111/j.1572-0241.2005.00248.x", "registry": "NOT_REPORTED_IN_ABSTRACT",
        "design": "randomised, double-blind, controlled trial", "randomisation": "yes", "blinding": "double-blind",
        "n_randomised": "386 (primary efficacy population 268 with moderately active UC)",
        "population": "adults with mildly to moderately active UC", "disease": "UC",
        "severity": "mild to moderate; primary efficacy population moderate",
        "background": "NOT_REPORTED_IN_ABSTRACT", "drug": "mesalamine (Asacol delayed-release)",
        "dose": "4.8 g/day vs 2.4 g/day", "formulation": "800 mg vs 400 mg delayed-release tablets",
        "route": "oral", "duration": "6 weeks", "comparator": "mesalamine 2.4 g/day (active comparator, no placebo)",
        "primary_endpoint": "treatment success (complete remission or clinical response) at week 6",
        "clinical_remission": "treatment success 72% (89/124) vs 59% (77/130), p=0.036; remission component not separately extracted",
        "clinical_remission_pp": "NOT_REPORTED_IN_ABSTRACT", "endoscopic_remission": "NOT_REPORTED_IN_ABSTRACT",
        "calprotectin": "NOT_REPORTED_IN_ABSTRACT", "crp": "NOT_REPORTED_IN_ABSTRACT", "histology": "NOT_REPORTED_IN_ABSTRACT",
        "safety": "both regimens well tolerated; adverse events and laboratory changes similar",
        "discontinuation": "NOT_REPORTED_IN_ABSTRACT", "risk_of_bias": "NOT_ASSESSED_FULLTEXT",
        "source_status": "ABSTRACT_ONLY", "source_id": "PMID_16279903",
    },
    {
        "trial_id": "BUD_MMX_CORE_I", "payload_id": "budesonide", "trial_name": "CORE I",
        "pmid": "22892337", "doi": "10.1053/j.gastro.2012.08.003", "registry": "NOT_REPORTED_IN_ABSTRACT",
        "design": "randomised, double-blind, double-dummy, placebo-controlled trial", "randomisation": "yes", "blinding": "double-blind, double-dummy",
        "n_randomised": "509", "population": "patients with active mild to moderate UC", "disease": "UC",
        "severity": "mild to moderate", "background": "NOT_REPORTED_IN_ABSTRACT",
        "drug": "budesonide MMX", "dose": "9 mg or 6 mg once daily; mesalamine 2.4 g reference",
        "formulation": "MMX extended-release tablet", "route": "oral", "duration": "8 weeks",
        "comparator": "placebo and mesalamine 2.4 g/day reference",
        "primary_endpoint": "remission at week 8",
        "clinical_remission": "17.9% (9 mg) vs 13.2% (6 mg) vs 12.1% (mesalamine) vs 7.4% (placebo); p=0.0143 for 9 mg vs placebo",
        "clinical_remission_pp": "NOT_REPORTED_IN_ABSTRACT", "endoscopic_remission": "endoscopic improvement 41.5% (9 mg) vs 33.1% (placebo)",
        "calprotectin": "NOT_REPORTED_IN_ABSTRACT", "crp": "NOT_REPORTED_IN_ABSTRACT", "histology": "NOT_REPORTED_IN_ABSTRACT",
        "safety": "adverse events similar across groups", "discontinuation": "NOT_REPORTED_IN_ABSTRACT",
        "risk_of_bias": "NOT_ASSESSED_FULLTEXT", "source_status": "ABSTRACT_ONLY", "source_id": "PMID_22892337",
    },
    {
        "trial_id": "BUD_MMX_POOLED", "payload_id": "budesonide", "trial_name": "CORE I + CORE II pooled analysis",
        "pmid": "25588902", "doi": "10.1111/apt.13076", "registry": "NOT_REPORTED_IN_ABSTRACT",
        "design": "pooled analysis of two randomised, double-blind, placebo-controlled 8-week studies", "randomisation": "yes", "blinding": "double-blind",
        "n_randomised": "modified ITT 672 (232 / 230 / 210)", "population": "patients with mild to moderate active UC", "disease": "UC",
        "severity": "mild to moderate", "background": "NOT_REPORTED_IN_ABSTRACT", "drug": "budesonide MMX",
        "dose": "9 mg or 6 mg once daily", "formulation": "MMX extended-release tablet", "route": "oral", "duration": "8 weeks",
        "comparator": "placebo", "primary_endpoint": "combined clinical and colonoscopic remission",
        "clinical_remission": "combined remission 17.7% (9 mg) vs 10.9% (6 mg) vs 6.2% (placebo); p=0.0002 for 9 mg",
        "clinical_remission_pp": "NOT_REPORTED_IN_ABSTRACT", "endoscopic_remission": "included in combined primary endpoint",
        "calprotectin": "NOT_REPORTED_IN_ABSTRACT", "crp": "NOT_REPORTED_IN_ABSTRACT", "histology": "baseline inflammation required",
        "safety": "safe and well tolerated", "discontinuation": "NOT_REPORTED_IN_ABSTRACT",
        "risk_of_bias": "NOT_ASSESSED_FULLTEXT", "source_status": "ABSTRACT_ONLY", "source_id": "PMID_25588902",
    },
    {
        "trial_id": "BUD_CD_1994", "payload_id": "budesonide", "trial_name": "Canadian IBD Study Group controlled-ileal-release trial",
        "pmid": "8078529", "doi": "10.1056/NEJM199409293311303", "registry": "NOT_REPORTED_IN_ABSTRACT",
        "design": "double-blind, multicentre, randomised, placebo-controlled dose-ranging trial", "randomisation": "yes", "blinding": "double-blind",
        "n_randomised": "258", "population": "patients with active CD involving ileum or ileum and proximal colon", "disease": "CD",
        "severity": "active (CDAI-based)", "background": "NOT_REPORTED_IN_ABSTRACT", "drug": "budesonide controlled-ileal-release",
        "dose": "3, 9 or 15 mg daily", "formulation": "oral controlled-ileal-release capsule", "route": "oral", "duration": "8 weeks",
        "comparator": "placebo", "primary_endpoint": "clinical remission (CDAI <=150)",
        "clinical_remission": "51% (9 mg) vs 43% (15 mg) vs 33% (3 mg) vs 20% (placebo); p<0.001 for 9 mg",
        "clinical_remission_pp": "NOT_REPORTED_IN_ABSTRACT", "endoscopic_remission": "NOT_REPORTED_IN_ABSTRACT",
        "calprotectin": "NOT_REPORTED_IN_ABSTRACT", "crp": "NOT_REPORTED_IN_ABSTRACT", "histology": "NOT_REPORTED_IN_ABSTRACT",
        "safety": "well tolerated; 46% withdrawn before trial end, mostly insufficient effect", "discontinuation": "119/258 (46%) withdrawn; 96 insufficient effect, 13 adverse reaction",
        "risk_of_bias": "NOT_ASSESSED_FULLTEXT", "source_status": "ABSTRACT_ONLY", "source_id": "PMID_8078529",
    },
    {
        "trial_id": "UPA_UC_PHASE3", "payload_id": "upadacitinib", "trial_name": "U-ACHIEVE induction, U-ACCOMPLISH, U-ACHIEVE maintenance",
        "pmid": "35644166", "doi": "10.1016/S0140-6736(22)00581-5", "registry": "NOT_REPORTED_IN_ABSTRACT",
        "design": "three phase 3, multicentre, randomised, double-blind, placebo-controlled trials", "randomisation": "2:1 induction; 1:1:1 maintenance", "blinding": "double-blind",
        "n_randomised": "UC1 474; UC2 522; UC3 451", "population": "patients aged 16-75 with moderately to severely active UC", "disease": "UC",
        "severity": "moderately to severely active (Adapted Mayo 5-9; endoscopic subscore 2-3)", "background": "prior conventional/advanced therapy per trial",
        "drug": "upadacitinib", "dose": "45 mg induction; 15 or 30 mg maintenance", "formulation": "extended-release tablet", "route": "oral",
        "duration": "8-week induction; 52-week maintenance", "comparator": "placebo",
        "primary_endpoint": "clinical remission",
        "clinical_remission": "induction 26% (UC1) and 34% (UC2) vs 5% and 4% placebo (p<0.0001); maintenance 15/30 mg superior to placebo",
        "clinical_remission_pp": "NOT_REPORTED_IN_ABSTRACT", "endoscopic_remission": "key secondary endoscopic endpoints reported as improved",
        "calprotectin": "NOT_REPORTED_IN_ABSTRACT", "crp": "NOT_REPORTED_IN_ABSTRACT", "histology": "NOT_REPORTED_IN_ABSTRACT",
        "safety": "positive efficacy and safety profile per authors; full safety tables not extracted from abstract", "discontinuation": "NOT_REPORTED_IN_ABSTRACT",
        "risk_of_bias": "NOT_ASSESSED_FULLTEXT", "source_status": "ABSTRACT_ONLY", "source_id": "PMID_35644166",
    },
    {
        "trial_id": "UPA_CD_PHASE3", "payload_id": "upadacitinib", "trial_name": "U-EXCEL, U-EXCEED, U-ENDURE",
        "pmid": "37224198", "doi": "10.1056/NEJMoa2212728", "registry": "NCT03345849; NCT03345836; NCT03345823",
        "design": "two phase 3 induction trials and one maintenance trial", "randomisation": "2:1 induction; 1:1:1 maintenance", "blinding": "double-blind",
        "n_randomised": "U-EXCEL 526; U-EXCEED 495; U-ENDURE 502", "population": "patients with moderate-to-severe CD", "disease": "CD",
        "severity": "moderate to severe", "background": "NOT_REPORTED_IN_ABSTRACT", "drug": "upadacitinib",
        "dose": "45 mg induction; 15 or 30 mg maintenance", "formulation": "extended-release tablet", "route": "oral",
        "duration": "12-week induction; 52-week maintenance", "comparator": "placebo",
        "primary_endpoint": "clinical remission (CDAI <150) and endoscopic response (SES-CD reduction >50%)",
        "clinical_remission": "U-EXCEL 49.5% vs 29.1%; U-EXCEED 38.9% vs 21.1%; U-ENDURE 37.3% (15 mg) and 47.6% (30 mg) vs 15.1%",
        "clinical_remission_pp": "NOT_REPORTED_IN_ABSTRACT", "endoscopic_remission": "U-EXCEL 45.5% vs 13.1%; U-EXCEED 34.6% vs 3.5%; U-ENDURE 27.6%/40.1% vs 7.3%",
        "calprotectin": "NOT_REPORTED_IN_ABSTRACT", "crp": "NOT_REPORTED_IN_ABSTRACT", "histology": "NOT_REPORTED_IN_ABSTRACT",
        "safety": "herpes zoster more frequent at 45 mg and 30 mg; hepatic disorders reported", "discontinuation": "NOT_REPORTED_IN_ABSTRACT",
        "risk_of_bias": "NOT_ASSESSED_FULLTEXT", "source_status": "ABSTRACT_ONLY", "source_id": "PMID_37224198",
    },
    {
        "trial_id": "TOFA_UC_OCTAVE", "payload_id": "tofacitinib", "trial_name": "OCTAVE Induction 1/2, OCTAVE Sustain",
        "pmid": "28467869", "doi": "10.1056/NEJMoa1606910", "registry": "NCT01465763; NCT01458951; NCT01458574",
        "design": "three phase 3, randomised, double-blind, placebo-controlled trials", "randomisation": "yes", "blinding": "double-blind",
        "n_randomised": "598 (Induction 1); 541 (Induction 2); 593 (Sustain)", "population": "adults with moderately to severely active UC despite conventional therapy or TNF antagonist", "disease": "UC",
        "severity": "moderately to severely active", "background": "conventional therapy or TNF antagonist", "drug": "tofacitinib",
        "dose": "10 mg twice daily induction; 5 or 10 mg twice daily maintenance", "formulation": "tablet", "route": "oral",
        "duration": "8-week induction; 52-week maintenance", "comparator": "placebo", "primary_endpoint": "remission at 8 weeks and 52 weeks",
        "clinical_remission": "induction 18.5% vs 8.2% and 16.6% vs 3.6%; maintenance 34.3% (5 mg) and 40.6% (10 mg) vs 11.1%",
        "clinical_remission_pp": "NOT_REPORTED_IN_ABSTRACT", "endoscopic_remission": "NOT_REPORTED_IN_ABSTRACT",
        "calprotectin": "NOT_REPORTED_IN_ABSTRACT", "crp": "NOT_REPORTED_IN_ABSTRACT", "histology": "NOT_REPORTED_IN_ABSTRACT",
        "safety": "higher overall and serious infection during induction; higher overall infection and herpes zoster during maintenance; nonmelanoma skin cancer adjudicated",
        "discontinuation": "NOT_REPORTED_IN_ABSTRACT", "risk_of_bias": "NOT_ASSESSED_FULLTEXT",
        "source_status": "ABSTRACT_ONLY", "source_id": "PMID_28467869",
    },
    {
        "trial_id": "OZANIMOD_UC_TRUE_NORTH", "payload_id": "ozanimod", "trial_name": "True North",
        "pmid": "34587385", "doi": "10.1056/NEJMoa2033617", "registry": "NCT02435992",
        "design": "phase 3, multicentre, randomised, double-blind, placebo-controlled trial", "randomisation": "yes", "blinding": "double-blind (cohort 2 open-label induction)",
        "n_randomised": "cohort 1 645; cohort 2 367; maintenance 457", "population": "patients with moderately to severely active UC", "disease": "UC",
        "severity": "moderately to severely active", "background": "NOT_REPORTED_IN_ABSTRACT", "drug": "ozanimod hydrochloride",
        "dose": "1 mg (0.92 mg ozanimod) once daily", "formulation": "capsule", "route": "oral", "duration": "10-week induction; 52-week maintenance",
        "comparator": "placebo", "primary_endpoint": "clinical remission (three-component Mayo score)",
        "clinical_remission": "induction 18.4% vs 6.0%; maintenance 37.0% vs 18.5%",
        "clinical_remission_pp": "NOT_REPORTED_IN_ABSTRACT", "endoscopic_remission": "key secondary endoscopic endpoints significantly improved",
        "calprotectin": "NOT_REPORTED_IN_ABSTRACT", "crp": "NOT_REPORTED_IN_ABSTRACT", "histology": "key secondary histologic endpoints significantly improved",
        "safety": "infection incidence similar during induction and higher during maintenance; serious infections reported", "discontinuation": "NOT_REPORTED_IN_ABSTRACT",
        "risk_of_bias": "NOT_ASSESSED_FULLTEXT", "source_status": "ABSTRACT_ONLY", "source_id": "PMID_34587385",
    },
    {
        "trial_id": "ETRASIMOD_UC_ELEVATE", "payload_id": "etrasimod", "trial_name": "ELEVATE UC 52 and ELEVATE UC 12",
        "pmid": "36871574", "doi": "10.1016/S0140-6736(23)00061-2", "registry": "NOT_REPORTED_IN_ABSTRACT",
        "design": "two independent randomised, multicentre, double-blind, placebo-controlled phase 3 trials", "randomisation": "2:1", "blinding": "double-blind",
        "n_randomised": "ELEVATE UC 52: 433; ELEVATE UC 12: 354", "population": "adults with active moderate-to-severe UC and inadequate/loss of response or intolerance to at least one approved UC therapy", "disease": "UC",
        "severity": "moderate to severe (modified Mayo 4-9)", "background": "prior approved UC therapy required", "drug": "etrasimod",
        "dose": "2 mg once daily", "formulation": "film-coated tablet", "route": "oral", "duration": "12-week induction; 40-week maintenance (52 weeks)",
        "comparator": "placebo", "primary_endpoint": "clinical remission",
        "clinical_remission": "UC 52: 27% vs 7% at week 12 and 32% vs 7% at week 52; UC 12: 25% vs 6% (abstract truncated, confirm full text)",
        "clinical_remission_pp": "NOT_REPORTED_IN_ABSTRACT", "endoscopic_remission": "NOT_REPORTED_IN_ABSTRACT",
        "calprotectin": "NOT_REPORTED_IN_ABSTRACT", "crp": "NOT_REPORTED_IN_ABSTRACT", "histology": "NOT_REPORTED_IN_ABSTRACT",
        "safety": "effective and well tolerated per authors", "discontinuation": "NOT_REPORTED_IN_ABSTRACT",
        "risk_of_bias": "NOT_ASSESSED_FULLTEXT", "source_status": "ABSTRACT_ONLY", "source_id": "PMID_36871574",
    },
    {
        "trial_id": "CURCUMIN_UC_2015", "payload_id": "curcumin", "trial_name": "Curcumin + mesalamine RCT",
        "pmid": "25724700", "doi": "10.1016/j.cgh.2015.02.019", "registry": "NCT01320436",
        "design": "multicentre randomised, placebo-controlled, double-blind study", "randomisation": "yes", "blinding": "double-blind",
        "n_randomised": "50", "population": "mesalamine-treated patients with active mild-to-moderate UC not responding to 2 additional weeks of maximum oral and topical mesalamine", "disease": "UC",
        "severity": "mild to moderate (SCCAI)", "background": "continued maximum-dose mesalamine oral and topical", "drug": "curcumin capsules",
        "dose": "3 g/day", "formulation": "capsule", "route": "oral", "duration": "1 month", "comparator": "identical placebo + mesalamine",
        "primary_endpoint": "clinical remission (SCCAI <=2) at week 4",
        "clinical_remission": "ITT 53.8% (14/26) vs 0% (0/24), p=0.01; OR 42 (95% CI 2.3-760)",
        "clinical_remission_pp": "NOT_REPORTED_IN_ABSTRACT", "endoscopic_remission": "partial Mayo <=1 in 38% (8/22) vs 0% (0/16), p=0.043",
        "calprotectin": "NOT_REPORTED_IN_ABSTRACT", "crp": "NOT_REPORTED_IN_ABSTRACT", "histology": "NOT_REPORTED_IN_ABSTRACT",
        "safety": "adverse events rare and comparable", "discontinuation": "NOT_REPORTED_IN_ABSTRACT",
        "risk_of_bias": "NOT_ASSESSED_FULLTEXT (small single trial; author-reported)", "source_status": "ABSTRACT_ONLY", "source_id": "PMID_25724700",
    },
    {
        "trial_id": "CURCUMIN_UC_2026", "payload_id": "curcumin", "trial_name": "2026 randomised controlled trial (Kurdistan)",
        "pmid": "42889712", "doi": "10.5114/pg.2026.165031", "registry": "NOT_REPORTED_IN_ABSTRACT",
        "design": "randomised controlled trial", "randomisation": "yes", "blinding": "NOT_REPORTED_IN_ABSTRACT",
        "n_randomised": "60 (30/30)", "population": "patients with mild-to-moderate UC", "disease": "UC",
        "severity": "mild to moderate", "background": "standard treatment in both groups", "drug": "curcumin capsules",
        "dose": "2 g/day", "formulation": "capsule", "route": "oral", "duration": "2 months", "comparator": "standard treatment without curcumin",
        "primary_endpoint": "clinical remission and disease activity (SCCAI)",
        "clinical_remission": "no significant difference in remission rates; per-protocol SCCAI change -2.76 vs -0.87 (p=0.0004); curcumin group 6.29 to 5.13, control 5.13 to 3.65",
        "clinical_remission_pp": "no significant remission-rate difference", "endoscopic_remission": "NOT_REPORTED_IN_ABSTRACT",
        "calprotectin": "NOT_REPORTED_IN_ABSTRACT", "crp": "NOT_REPORTED_IN_ABSTRACT", "histology": "NOT_REPORTED_IN_ABSTRACT",
        "safety": "NOT_REPORTED_IN_ABSTRACT", "discontinuation": "NOT_REPORTED_IN_ABSTRACT",
        "risk_of_bias": "NOT_ASSESSED_FULLTEXT", "source_status": "FULL_TEXT_OPEN_ACCESS (PMC13670087)", "source_id": "PMID_42889712",
    },
    {
        "trial_id": "RESVERATROL_UC_2015", "payload_id": "resveratrol", "trial_name": "Resveratrol pilot RCT",
        "pmid": "26002728", "doi": "10.1016/j.arcmed.2015.05.005", "registry": "NOT_REPORTED_IN_ABSTRACT",
        "design": "randomised, double-blind, placebo-controlled pilot study", "randomisation": "yes", "blinding": "double-blind",
        "n_randomised": "50", "population": "patients with active mild to moderate UC", "disease": "UC",
        "severity": "mild to moderate", "background": "NOT_REPORTED_IN_ABSTRACT", "drug": "resveratrol",
        "dose": "500 mg/day", "formulation": "capsule", "route": "oral", "duration": "6 weeks", "comparator": "placebo",
        "primary_endpoint": "inflammatory markers, NF-kB activity, quality of life, clinical colitis activity index",
        "clinical_remission": "clinical colitis activity index changed from 32.72 to 47.64 vs 35.54 to 41.08; the abstract says 'decreased' but the printed values increase, so direction is not interpreted; remission was not the primary endpoint",
        "clinical_remission_pp": "NOT_REPORTED_IN_ABSTRACT", "endoscopic_remission": "NOT_REPORTED_IN_ABSTRACT",
        "calprotectin": "NOT_REPORTED_IN_ABSTRACT", "crp": "hs-CRP decreased 4764.25 to 2584.50 ng/mL vs no significant change in placebo",
        "histology": "NOT_REPORTED_IN_ABSTRACT", "safety": "NOT_REPORTED_IN_ABSTRACT", "discontinuation": "NOT_REPORTED_IN_ABSTRACT",
        "risk_of_bias": "NOT_ASSESSED_FULLTEXT (small pilot)", "source_status": "ABSTRACT_ONLY", "source_id": "PMID_26002728",
    },
    {
        "trial_id": "CURCUMIN_META_2025", "payload_id": "curcumin", "trial_name": "Curcumin UC systematic review/meta-analysis",
        "pmid": "39612780", "doi": "10.1016/j.explore.2024.103083", "registry": "PROSPERO_NOT_REPORTED_IN_ABSTRACT",
        "design": "systematic review and meta-analysis of RCTs (search to 18 Aug 2023)", "randomisation": "N/A", "blinding": "N/A",
        "n_randomised": "8 RCTs, 482 patients", "population": "patients with UC", "disease": "UC", "severity": "mixed",
        "background": "adjunctive to standard therapy", "drug": "curcumin", "dose": "variable", "formulation": "variable", "route": "oral",
        "duration": "variable", "comparator": "placebo/standard therapy", "primary_endpoint": "clinical remission",
        "clinical_remission": "RR 2.33 (95% CI 1.25-4.34; p=0.008; I2=80%)",
        "clinical_remission_pp": "N/A", "endoscopic_remission": "RR 4.17 (95% CI 0.63-27.71; p=0.14; I2=80%), not significant",
        "calprotectin": "NOT_REPORTED_IN_ABSTRACT", "crp": "NOT_REPORTED_IN_ABSTRACT", "histology": "NOT_REPORTED_IN_ABSTRACT",
        "safety": "no serious adverse events reported", "discontinuation": "NOT_REPORTED_IN_ABSTRACT",
        "risk_of_bias": "AUTHORS_REPORT_SUBSTANTIAL_HETEROGENEITY_AND_LIMITED_STUDIES", "source_status": "ABSTRACT_ONLY", "source_id": "PMID_39612780",
    },
    {
        "trial_id": "BERBERINE_META_2024", "payload_id": "berberine", "trial_name": "Berberine + 5-ASA UC systematic review/meta-analysis",
        "pmid": "39241013", "doi": "10.1371/journal.pone.0309144", "registry": "PROSPERO_NOT_REPORTED_IN_ABSTRACT",
        "design": "systematic review and meta-analysis of RCTs (search through Jan 2024)", "randomisation": "N/A", "blinding": "N/A",
        "n_randomised": "10 RCTs, 952 patients", "population": "patients with UC", "disease": "UC", "severity": "mixed",
        "background": "5-ASA standard therapy", "drug": "berberine", "dose": "variable", "formulation": "variable", "route": "oral",
        "duration": "variable", "comparator": "5-ASA alone", "primary_endpoint": "clinical efficacy rate",
        "clinical_remission": "clinical efficacy RR 1.22 (95% CI 1.15-1.30; p<0.00001)",
        "clinical_remission_pp": "N/A", "endoscopic_remission": "Baron score SMD -1.72 (95% CI -2.30 to -1.13)",
        "calprotectin": "NOT_REPORTED_IN_ABSTRACT", "crp": "inflammatory markers improved per abstract (SMD -1.59)",
        "histology": "NOT_REPORTED_IN_ABSTRACT", "safety": "adverse reactions RR 0.75 (95% CI 0.42-1.33), not significant",
        "discontinuation": "NOT_REPORTED_IN_ABSTRACT",
        "risk_of_bias": "AUTHORS_CALL_FOR_LOW_BIAS_RCTS; trials include Chinese-language literature; domain-level RoB not fully extracted",
        "source_status": "FULL_TEXT_OPEN_ACCESS (PMC11379390)", "source_id": "PMID_39241013",
    },
    {
        "trial_id": "POLYPHENOL_META_2026", "payload_id": "curcumin;berberine;resveratrol;quercetin", "trial_name": "Dietary polyphenols IBD meta-analysis",
        "pmid": "42942906", "doi": "10.3390/nu18203335", "registry": "PROSPERO CRD420261451126",
        "design": "systematic review and meta-analysis of RCTs (search to 20 Aug 2026)", "randomisation": "N/A", "blinding": "N/A",
        "n_randomised": "21 reports, 19 RCTs, 1048 participants", "population": "patients with IBD", "disease": "UC and CD separately",
        "severity": "mixed", "background": "adjunctive therapy", "drug": "dietary polyphenols", "dose": "variable", "formulation": "variable",
        "route": "oral", "duration": "variable", "comparator": "placebo/standard therapy",
        "primary_endpoint": "SCCAI, CRP, IBDQ-9, clinical response/remission, endoscopic remission",
        "clinical_remission": "UC clinical remission OR 5.98 (95% CI 3.08-11.59; I2=22.6%); clinical response OR 4.90 (3.04-7.89)",
        "clinical_remission_pp": "N/A", "endoscopic_remission": "OR 10.81 (95% CI 1.67-69.93; I2=69.4%), imprecise",
        "calprotectin": "NOT_REPORTED_IN_ABSTRACT", "crp": "no clear pooled CRP effect (SMD 0.29; 95% CI -0.32 to 0.90; I2=83.7%)",
        "histology": "NOT_REPORTED_IN_ABSTRACT", "safety": "heterogeneous and sparse reporting; no consistent harm signal",
        "discontinuation": "NOT_REPORTED_IN_ABSTRACT",
        "risk_of_bias": "RoB 2 used; some estimates sensitive to study-level risk of bias",
        "source_status": "FULL_TEXT_OPEN_ACCESS (PMC13708110)", "source_id": "PMID_42942906",
    },
]

# Payload-level curated fields.
PAYLOAD_META = {
    "mesalamine": dict(
        name_zh="美沙拉秦（5-氨基水杨酸）", category="Approved IBD small molecule",
        mechanism="Anti-inflammatory aminosalicylate; multiple proposed mechanisms (PPAR-gamma, NF-kB, eicosanoid).",
        fda_status="FDA-approved for UC (Lialda: induction/maintenance, adult mild-moderate; pediatric >=24 kg). No CD indication.",
        ema_status="NOT_VERIFIED_THIS_PHASE", nmpa_status="NOT_VERIFIED_THIS_PHASE",
        grade_uc="A", grade_cd="E", grade_basis="UC: approved indication plus RCT/guideline support. CD: no approval and 2025 ACG strongly discourages mesalamine for luminal CD.",
        carrier="gamma-CD-MOF/alginate 5-ASA oral UC delivery reported (Si 2025); payload is a guest, not a framework linker.",
        carrier_class="GUEST_IN_CD_MOF_WITH_ALGINATE",
        decision="INCLUDE", decision_reason="Approved UC benchmark and the only candidate with a direct CD-MOF oral UC carrier precedent. High clinical dose (2-4.8 g/day) makes loading-capacity economics the main liability.",
        uncertainty="MOF loading capacity needed for gram-scale dosing is not established; no UPA-like project data.",
    ),
    "budesonide": dict(
        name_zh="布地奈德", category="Approved IBD small molecule",
        mechanism="Locally acting glucocorticoid with high first-pass metabolism.",
        fda_status="FDA-approved for UC induction (Uceris MMX, mild-moderate) and for ileal/ascending CD (delayed-release capsules, mild-moderate, >=8 years; maintenance up to 3 months in adults).",
        ema_status="NOT_VERIFIED_THIS_PHASE", nmpa_status="NOT_VERIFIED_THIS_PHASE",
        grade_uc="A", grade_cd="A", grade_basis="Approved, formulation-specific indications supported by RCTs. ACG 2025 recommends against budesonide MMX for UC maintenance; CD label allows up to 3 months maintenance while ACG recommends against maintenance.",
        carrier="No MOF/CD-MOF loading paper retrieved; conventional MMX and controlled-ileal-release products only.",
        carrier_class="NO_MOF_CARRIER_PRECEDENT",
        decision="INCLUDE", decision_reason="Potent, low daily dose (9 mg), approved for both UC and CD subsets, and a local-acting drug for which a carrier could plausibly matter. Best therapeutic-window-to-dose profile among approved candidates.",
        uncertainty="No MOF precedent; high first-pass metabolism means systemic exposure is already low; carrier benefit must be shown, not assumed.",
    ),
    "upadacitinib": dict(
        name_zh="乌帕替尼", category="Project baseline / approved IBD small molecule",
        mechanism="Selective JAK1 inhibitor.",
        fda_status="FDA-approved for moderately to severely active UC and CD in adults after TNF-blocker failure/intolerance (or TNF inadvisable plus >=1 systemic therapy). Boxed warning.",
        ema_status="NOT_VERIFIED_THIS_PHASE", nmpa_status="NOT_VERIFIED_THIS_PHASE",
        grade_uc="A", grade_cd="A", grade_basis="Approved UC and CD indications with phase 3 RCT support.",
        carrier="No UPA-MOF loading study. Direct oral UPA delivery precedents are lipid nanoparticles and outer-membrane vesicles; SBA-15 composite is a topical microneedle study, not oral IBD.",
        carrier_class="NO_MOF_CARRIER_PRECEDENT",
        decision="INCLUDE", decision_reason="Existing project molecular/geometry baseline and approved UC/CD drug. Retained as the internal comparator; carrier work must not be framed as reducing systemic exposure without PK evidence.",
        uncertainty="Boxed safety warnings; no evidence that MOF delivery lowers systemic exposure; V10 geometry is model-only.",
    ),
    "tofacitinib": dict(
        name_zh="托法替布", category="Approved IBD small molecule",
        mechanism="Pan-JAK inhibitor.",
        fda_status="FDA-approved for moderately to severely active UC after TNF-blocker failure/intolerance. No CD indication.",
        ema_status="NOT_VERIFIED_THIS_PHASE", nmpa_status="NOT_VERIFIED_THIS_PHASE",
        grade_uc="A", grade_cd="E", grade_basis="UC: approved with phase 3 RCTs. CD: no approval.",
        carrier="No carrier precedent retrieved.",
        carrier_class="NO_CARRIER_PRECEDENT",
        decision="EXCLUDE", decision_reason="Mechanistic duplicate of UPA with a broader JAK profile and UC-only label; adding it would duplicate the JAK arm without adding a distinct carrier question.",
        uncertainty="Clinical value in UC is real; exclusion is a portfolio decision, not a efficacy denial.",
    ),
    "ozanimod": dict(
        name_zh="奥扎尼莫德", category="Approved IBD small molecule",
        mechanism="S1P1/S1P5 receptor modulator.",
        fda_status="FDA-approved for moderately to severely active UC in adults; also multiple sclerosis. No CD indication.",
        ema_status="NOT_VERIFIED_THIS_PHASE", nmpa_status="NOT_VERIFIED_THIS_PHASE",
        grade_uc="A", grade_cd="E", grade_basis="UC: approved with phase 3 RCT support. CD: no approval.",
        carrier="No carrier precedent retrieved.",
        carrier_class="NO_CARRIER_PRECEDENT",
        decision="EXCLUDE", decision_reason="Large flexible molecule (max vdW extent about 21.6 A) with no carrier precedent and UC-only label; geometry and first-dose cardiac monitoring make it a poor first MOF payload.",
        uncertainty="Low daily dose (0.92 mg) is attractive in principle; exclusion is driven by size and absence of carrier evidence.",
    ),
    "etrasimod": dict(
        name_zh="依曲莫德", category="Approved IBD small molecule",
        mechanism="S1P1/S1P4/S1P5 receptor modulator.",
        fda_status="FDA-approved for moderately to severely active UC in adults; supplied as etrasimod arginine. No CD indication.",
        ema_status="NOT_VERIFIED_THIS_PHASE", nmpa_status="NOT_VERIFIED_THIS_PHASE",
        grade_uc="A", grade_cd="E", grade_basis="UC: approved with two phase 3 RCTs. CD: no approval.",
        carrier="No carrier precedent retrieved.",
        carrier_class="NO_CARRIER_PRECEDENT",
        decision="HOLD", decision_reason="Very low dose (2 mg/day) and approved UC efficacy are attractive, but the molecule is large/flexible (about 22 A), has a carboxylate, and has no carrier precedent. Revisit only if a UC-only carrier question becomes central.",
        uncertainty="Salt is etrasimod arginine; free-base geometry used here. First-dose cardiac monitoring applies.",
    ),
    "curcumin": dict(
        name_zh="姜黄素", category="Natural pure molecule",
        mechanism="Polyphenol with antioxidant, NF-kB and Nrf2-related activity; also a metal-chelating beta-diketone.",
        fda_status="No FDA/EMA/NMPA IBD approval identified in this phase. Sold as a dietary supplement; not an approved IBD drug.",
        ema_status="NOT_VERIFIED_THIS_PHASE", nmpa_status="NOT_VERIFIED_THIS_PHASE",
        grade_uc="C", grade_cd="E", grade_basis="Multiple UC RCTs and a 2025 meta-analysis, but heterogeneity is high (I2=80%) and a 2026 RCT found no significant remission-rate difference. No CD RCT evidence.",
        carrier="Dual precedent: (i) CUR-Zn-MOF in which curcumin is the framework linker (Liang 2026); (ii) curcumin guest in CD-MOF (secondary references). These architectures must not be conflated.",
        carrier_class="FRAMEWORK_LINKER_AND_GUEST_PRECEDENTS",
        decision="INCLUDE", decision_reason="Extensive UC adjunctive evidence and a real carrier literature, but curcumin's instability and metal chelation mean the material architecture must be chosen explicitly (linker vs guest).",
        uncertainty="Clinical results inconsistent; commercial products vary in formulation; potent metal chelation can disrupt Zr/Zn nodes.",
    ),
    "berberine": dict(
        name_zh="小檗碱", category="Natural pure molecule",
        mechanism="Isoquinoline alkaloid; AMPK, gut microbiota and anti-inflammatory effects proposed.",
        fda_status="No FDA/EMA/NMPA IBD approval identified in this phase.",
        ema_status="NOT_VERIFIED_THIS_PHASE", nmpa_status="NOT_VERIFIED_THIS_PHASE",
        grade_uc="C", grade_cd="E", grade_basis="Meta-analysis of 10 RCTs (952 patients) with 5-ASA, but trials are heterogeneous, include Chinese-language literature, and the authors call for low-bias RCTs. No CD evidence.",
        carrier="Berberine/curcumin prebiotic microcapsules (2026) are a non-MOF carrier precedent.",
        carrier_class="NON_MOF_MICROCAPSULE_PRECEDENT",
        decision="HOLD", decision_reason="Permanent quaternary cation and poor bioavailability make it an interesting electrostatic case, but clinical evidence quality and the absence of a MOF precedent keep it out of the first carrier batch.",
        uncertainty="Purity/salt form (berberine chloride vs berberine) and regional trial quality; cation-framework interactions unmeasured.",
    ),
    "quercetin": dict(
        name_zh="槲皮素", category="Natural pure molecule",
        mechanism="Flavonoid antioxidant/anti-inflammatory; catechol and 3-hydroxy-4-keto metal-chelating sites.",
        fda_status="No FDA/EMA/NMPA IBD approval identified in this phase.",
        ema_status="NOT_VERIFIED_THIS_PHASE", nmpa_status="NOT_VERIFIED_THIS_PHASE",
        grade_uc="D", grade_cd="D", grade_basis="Preclinical colitis studies only; the local MOF paper is a DSS-mouse study. No human IBD trial identified.",
        carrier="Quercetin-TPP conjugate loaded into cross-linked CD-MOF nanocubes with chitosan/HA shell (Zhao 2025); the payload is a guest, and the TPP conjugate is a different chemical entity from quercetin.",
        carrier_class="GUEST_IN_CD_MOF_AS_TPP_CONJUGATE",
        decision="INCLUDE", decision_reason="Strong carrier precedent and a clear preclinical hypothesis; retained as the preclinical probe for polyphenol-MOF compatibility, explicitly not as a human-efficacy candidate.",
        uncertainty="No human IBD data; catechol/metal chelation is a major node-compatibility risk; the TPP conjugate is not quercetin.",
    ),
    "resveratrol": dict(
        name_zh="白藜芦醇", category="Natural pure molecule",
        mechanism="Stilbene polyphenol; SIRT1/NF-kB/antioxidant hypotheses.",
        fda_status="No FDA/EMA/NMPA IBD approval identified in this phase.",
        ema_status="NOT_VERIFIED_THIS_PHASE", nmpa_status="NOT_VERIFIED_THIS_PHASE",
        grade_uc="C", grade_cd="E", grade_basis="One small 6-week randomised, double-blind, placebo-controlled pilot (n=50) with biomarker and symptom-score changes; remission was not the primary endpoint. No CD evidence.",
        carrier="Resveratrol-loaded CD-MOF oral UC study is cited in the local literature but the full text is not in the local library (secondary reference only).",
        carrier_class="SECONDARY_CD_MOF_REFERENCE_ONLY",
        decision="HOLD", decision_reason="Low molecular weight and good geometry, but only a single small pilot and no locally verifiable carrier full text. Keep as reserve pending a verified CD-MOF dataset.",
        uncertainty="Isomerisation/oxidation; human evidence is a biomarker pilot, not a remission trial.",
    ),
    "egcg": dict(
        name_zh="表没食子儿茶素没食子酸酯", category="Natural pure molecule",
        mechanism="Green-tea catechin; antioxidant and anti-inflammatory; strong metal chelator and oxidisable polyphenol.",
        fda_status="No FDA/EMA/NMPA IBD approval identified in this phase.",
        ema_status="NOT_VERIFIED_THIS_PHASE", nmpa_status="NOT_VERIFIED_THIS_PHASE",
        grade_uc="E", grade_cd="E", grade_basis="No direct human IBD trial or verified IBD-specific preclinical source was retrieved in this phase; only general antioxidant/anti-inflammatory or other-disease literature. Treated as E, not D, until a direct colitis study is registered.",
        carrier="No MOF carrier precedent retrieved.",
        carrier_class="NO_CARRIER_PRECEDENT",
        decision="EXCLUDE", decision_reason="Very high HBD/HBA count, low QED, oxidation-prone catechins and no verified human IBD evidence; poor analytical and formulation robustness for a first carrier batch.",
        uncertainty="Potential local antioxidant benefit cannot offset stability/analytics risk at this stage.",
    ),
    "sulforaphane": dict(
        name_zh="萝卜硫素", category="Natural pure molecule",
        mechanism="Isothiocyanate Nrf2 activator; reactive toward thiols/amines.",
        fda_status="No FDA/EMA/NMPA IBD approval identified in this phase.",
        ema_status="NOT_VERIFIED_THIS_PHASE", nmpa_status="NOT_VERIFIED_THIS_PHASE",
        grade_uc="E", grade_cd="E", grade_basis="No direct human IBD trial or verified IBD-specific preclinical source was retrieved in this phase; chemical reactivity and volatility dominate the risk profile.",
        carrier="No carrier precedent retrieved.",
        carrier_class="NO_CARRIER_PRECEDENT",
        decision="EXCLUDE", decision_reason="Chemically reactive isothiocyanate, volatile/unstable, and no human IBD evidence; unsuitable as a first MOF payload.",
        uncertainty="Reactivity with nucleophiles and likely degradation during loading/analysis.",
    ),
    "urolithin_a": dict(
        name_zh="尿石素A", category="Natural pure molecule (gut-microbial metabolite)",
        mechanism="Ellagitannin-derived metabolite; mitophagy/anti-inflammatory hypotheses.",
        fda_status="No FDA/EMA/NMPA IBD approval identified in this phase.",
        ema_status="NOT_VERIFIED_THIS_PHASE", nmpa_status="NOT_VERIFIED_THIS_PHASE",
        grade_uc="E", grade_cd="E", grade_basis="No direct human IBD trial or verified IBD-specific preclinical source was retrieved in this phase; small, geometry-friendly metabolite but no IBD evidence registered.",
        carrier="No carrier precedent retrieved.",
        carrier_class="NO_CARRIER_PRECEDENT",
        decision="EXCLUDE", decision_reason="Small, geometry-friendly, but no human IBD evidence and no carrier precedent; low current priority.",
        uncertainty="As a microbial metabolite, delivered dose and inter-individual conversion are unresolved.",
    ),
}

SOURCE_ROWS = []


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def add_source(row: dict) -> None:
    SOURCE_ROWS.append(row)


def build_sources(trial_rows: list[dict]) -> None:
    for key, label in LABELS.items():
        local = ROOT / label["local"]
        add_source({
            "source_id": f"FDA_{key.upper()}", "source_type": "REGULATORY_LABEL",
            "citation": label["product"], "agency_or_journal": label["agency"],
            "pmid": "", "doi": "", "registry_id": "", "publication_date": label["effective"],
            "accessed_date": ACCESS_DATE, "url": label["url"],
            "local_path": label["local"], "sha256": sha256(local),
            "fulltext_status": "FULL_TEXT_SPL_XML", "notes": f"SPL setid {label['setid']}; DailyMed published {label['published']}.",
        })
    for key, guide in GUIDELINES.items():
        local = ROOT / guide["local"]
        add_source({
            "source_id": key, "source_type": "CLINICAL_GUIDELINE",
            "citation": guide["citation"], "agency_or_journal": "American College of Gastroenterology / Am J Gastroenterol",
            "pmid": "", "doi": guide["doi"], "registry_id": "", "publication_date": guide["date"],
            "accessed_date": ACCESS_DATE, "url": guide["url"], "local_path": guide["local"],
            "sha256": sha256(local), "fulltext_status": "FULL_TEXT_EBGI_SUMMARY_HTML",
            "notes": "EBGI structured summary of the ACG guideline; primary journal text may be paywalled.",
        })
    for trial in trial_rows:
        if trial["trial_id"] in {"CURCUMIN_META_2025", "BERBERINE_META_2024", "POLYPHENOL_META_2026"}:
            source_type = "SYSTEMATIC_REVIEW_META_ANALYSIS"
        else:
            source_type = "HUMAN_CLINICAL_TRIAL"
        local = "01_科研文献/候选载荷证据库/外部元数据/pubmed_abstracts.json"
        sha = sha256(ROOT / local)
        if trial["pmid"] == "42889712":
            local = "01_科研文献/候选载荷证据库/临床研究/PMC13670087_curcumin_UC_RCT_2026.fulltext.xml"
            sha = sha256(ROOT / local)
        elif trial["pmid"] == "39241013":
            local = "01_科研文献/候选载荷证据库/临床研究/PMC11379390_berberine_5ASA_UC_meta.fulltext.xml"
            sha = sha256(ROOT / local)
        elif trial["pmid"] == "42942906":
            local = "01_科研文献/候选载荷证据库/临床研究/PMC13708110_dietary_polyphenol_IBD_meta_2026.fulltext.xml"
            sha = sha256(ROOT / local)
        add_source({
            "source_id": trial["source_id"], "source_type": source_type,
            "citation": f"{trial['trial_name']}; PMID {trial['pmid']}",
            "agency_or_journal": "PubMed record", "pmid": trial["pmid"], "doi": trial["doi"],
            "registry_id": trial["registry"],
            "publication_date": ABSTRACTS.get(trial["pmid"], {}).get("year") or "NOT_REPORTED",
            "accessed_date": ACCESS_DATE,
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{trial['pmid']}/",
            "local_path": local, "sha256": sha,
            "fulltext_status": trial["source_status"],
            "notes": "Abstract-level extraction unless an open-access full text is registered.",
        })
    for row in [
        ("CARRIER_SI_2025", "PRIMARY_CARRIER_STUDY", "Si et al. 2025, CD-MOF pH/ROS-sensitive 5-ASA delivery for UC", "10.1002/adhm.202501160",
         "01_科研文献/原始20篇IBD文献/pdf/Si 等 - 2025 - CD‐MOF Based pHROS Sensitive 5‐ASA Delivery System for Ulcerative Colitis Therapy.pdf",
         "FULL_TEXT_PDF_LOCAL", "5-ASA guest in gamma-CD-MOF/alginate; not UPA and not MOF-808."),
        ("CARRIER_LIANG_2026", "PRIMARY_CARRIER_STUDY", "Liang et al. 2026, engineered curcumin-Zn MOF for oral UC therapy", "10.1016/j.cej.2026.175527",
         "01_科研文献/原始20篇IBD文献/pdf/Liang 等 - 2026 - Engineered curcumin–zinc metal–organic frameworks for oral therapy of ulcerative colitis via dual mo.pdf",
         "FULL_TEXT_PDF_LOCAL", "Curcumin is the framework linker (CUR-MOF, CCDC 1039284), not a pore guest."),
        ("CARRIER_ZHAO_2025", "PRIMARY_CARRIER_STUDY", "Zhao et al. 2025, oral MOF nanocubes for sequence-targeted quercetin delivery in colitis", "10.1016/j.cej.2025.160373",
         "01_科研文献/原始20篇IBD文献/pdf/Zhao 等 - 2025 - Orally administered metal–organic framework nanocubes for sequence-targeted quercetin delivery in co.pdf",
         "FULL_TEXT_PDF_LOCAL", "Quercetin is delivered as a TPP conjugate guest in cross-linked CD-MOF; not free quercetin."),
        ("CARRIER_LI_2026", "PRIMARY_CARRIER_STUDY", "Li et al. 2026, UPA-loaded mesoporous silica in a double-layer microneedle patch", "10.1002/mabi.202500530",
         "UPA/pdf/Li 等 - 2026 - A Double‐Layer Microneedle Patch Containing Methylprednisolone and Upadacitinib‐Loaded Mesoporous Si.pdf",
         "FULL_TEXT_PDF_LOCAL", "Topical psoriasis microneedle, not oral IBD; a direct UPA-SBA-15 contact precedent only."),
        ("CARRIER_BUZEK_2024", "PRIMARY_STABILITY_STUDY", "Buzek et al. 2024, Zr-MOF linker connectivity and aqueous stability", "10.1039/d4qi01366b",
         "01_科研文献/新增候选材料证据/SI/Bůžek 等 - 2024 - Zirconium-based metal–organic frameworks the relation between linker connectivity, structure stabil.pdf",
         "FULL_TEXT_PDF_LOCAL", "MOF-808 linker release as a function of pH/time; not a drug-loading study."),
        ("CARRIER_HSIEH_2026", "PRIMARY_STABILITY_STUDY", "Hsieh et al. 2026, MOF-808 stability in aqueous electrolytes and buffers", "10.1002/ijch.70030",
         "01_科研文献/新增候选材料证据/SI/Hsieh 等 - 2026 - Stability of a Zirconium‐Based Metal–Organic Framework, MOF‐808, in Common Aqueous Electrolytes and.pdf",
         "FULL_TEXT_PDF_LOCAL", "Buffer-specific MOF-808 degradation; requires project-batch blank challenge."),
    ]:
        source_id, source_type, citation, doi, local, status, notes = row
        add_source({
            "source_id": source_id, "source_type": source_type, "citation": citation,
            "agency_or_journal": "Peer-reviewed article", "pmid": "", "doi": doi, "registry_id": "",
            "publication_date": "FROM_ARTICLE", "accessed_date": ACCESS_DATE,
            "url": f"https://doi.org/{doi}" if doi else "",
            "local_path": local, "sha256": sha256(ROOT / local) if (ROOT / local).exists() else "",
            "fulltext_status": status, "notes": notes,
        })
    add_source({
        "source_id": "SEARCH_PHASE11_NO_DIRECT_IBD", "source_type": "NEGATIVE_SEARCH_RECORD",
        "citation": "Phase 11 PubMed/Europe PMC search for human IBD trials of EGCG, sulforaphane, urolithin A and quercetin",
        "agency_or_journal": "Project search record", "pmid": "", "doi": "", "registry_id": "",
        "publication_date": "", "accessed_date": ACCESS_DATE,
        "url": "https://pubmed.ncbi.nlm.nih.gov/", "local_path": "", "sha256": "",
        "fulltext_status": "NEGATIVE_SEARCH_NOT_PROOF_OF_ABSENCE",
        "notes": "No human IBD trial was identified for these molecules within this phase's search scope. Absence of a record is not proof that no trial exists.",
    })
    add_source({
        "source_id": "PMID_41585440", "source_type": "PRECLINICAL_ANIMAL_STUDY",
        "citation": "Engineered prebiotic microcapsules co-encapsulating berberine and curcumin for ulcerative colitis (2026); PMID 41585440",
        "agency_or_journal": "Materials Today Bio", "pmid": "41585440", "doi": "10.1016/j.mtbio.2026.102778",
        "registry_id": "", "publication_date": "2026-04", "accessed_date": ACCESS_DATE,
        "url": "https://pubmed.ncbi.nlm.nih.gov/41585440/",
        "local_path": "01_科研文献/候选载荷证据库/临床研究/PMC12828602_berberine_curcumin_microcapsule_2026.fulltext.xml",
        "sha256": sha256(ROOT / "01_科研文献/候选载荷证据库/临床研究/PMC12828602_berberine_curcumin_microcapsule_2026.fulltext.xml"),
        "fulltext_status": "FULL_TEXT_OPEN_ACCESS (PMC12828602)",
        "notes": "Non-MOF microcapsule carrier; DSS mouse model only.",
    })
    add_source({
        "source_id": "EMA_SEARCH", "source_type": "REGULATORY_AGENCY_SEARCH",
        "citation": "EMA human medicines database search for the six approved molecules",
        "agency_or_journal": "European Medicines Agency", "pmid": "", "doi": "", "registry_id": "",
        "publication_date": "", "accessed_date": ACCESS_DATE,
        "url": "https://www.ema.europa.eu/en/medicines", "local_path": "", "sha256": "",
        "fulltext_status": "NOT_ACCESSED_THIS_PHASE",
        "notes": "EU indications are NOT substituted by the US FDA label. Not verified in this phase.",
    })
    add_source({
        "source_id": "NMPA_SEARCH", "source_type": "REGULATORY_AGENCY_SEARCH",
        "citation": "NMPA drug database search for the six approved molecules",
        "agency_or_journal": "National Medical Products Administration (China)", "pmid": "", "doi": "", "registry_id": "",
        "publication_date": "", "accessed_date": ACCESS_DATE,
        "url": "https://www.nmpa.gov.cn/", "local_path": "", "sha256": "",
        "fulltext_status": "NOT_ACCESSED_THIS_PHASE",
        "notes": "Chinese approval status and labels were not verified. Not substituted by FDA status.",
    })
    for payload_id, meta in PAYLOAD_META.items():
        cid = PUBCHEM[PUBNAME[payload_id]]["CID"]
        add_source({
            "source_id": f"PUBCHEM_{cid}", "source_type": "DATABASE_RECORD",
            "citation": f"PubChem CID {cid}: {meta['name_zh']}",
            "agency_or_journal": "NCBI PubChem", "pmid": "", "doi": "", "registry_id": "",
            "publication_date": "", "accessed_date": ACCESS_DATE,
            "url": f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}",
            "local_path": f"01_科研文献/候选载荷证据库/外部元数据/pubchem_properties_{PUBNAME[payload_id].replace(' ', '_')}.json",
            "sha256": sha256(ROOT / f"01_科研文献/候选载荷证据库/外部元数据/pubchem_properties_{PUBNAME[payload_id].replace(' ', '_')}.json"),
            "fulltext_status": "STRUCTURED_PROPERTY_RECORD",
            "notes": "Identity/descriptor record; not a measured solubility or pKa source.",
        })


ALIASES = {
    "mesalamine": "5-ASA; mesalazine; 5-aminosalicylic acid",
    "budesonide": "BUD; (22R/22S)-budesonide",
    "upadacitinib": "UPA; ABT-494; RINVOQ",
    "tofacitinib": "CP-690550; XELJANZ",
    "ozanimod": "RPC1063; ZEPOSIA",
    "etrasimod": "APD334; VELSIPITY",
    "curcumin": "diferuloylmethane; turmeric yellow",
    "berberine": "natural yellow 18; umbellatine",
    "quercetin": "3,3',4',5,7-pentahydroxyflavone",
    "resveratrol": "3,5,4'-trihydroxystilbene",
    "egcg": "epigallocatechin-3-gallate; EGCG",
    "sulforaphane": "4-methylsulfinylbutyl isothiocyanate; SFN",
    "urolithin_a": "3,8-dihydroxy-6H-dibenzo[b,d]pyran-6-one",
}
STEREO = {
    "mesalamine": "achiral",
    "budesonide": "marketed as a 22R/22S epimeric mixture; PubChem record represents one epimer, so confirm isomeric composition of the API",
    "upadacitinib": "(3S,4R) per label/project record",
    "tofacitinib": "(3R,4R) per product chemistry",
    "ozanimod": "(S) per product chemistry",
    "etrasimod": "(R) per product chemistry",
    "curcumin": "achiral; (1E,6E) dienone geometry",
    "berberine": "achiral quaternary isoquinoline",
    "quercetin": "achiral flavonol",
    "resveratrol": "trans-(E) isomer; cis isomerisation is a stability concern",
    "egcg": "multiple stereocentres (2R,3R catechin core)",
    "sulforaphane": "chiral sulfoxide; racemic material commonly used",
    "urolithin_a": "achiral",
}
PRODRUG = {
    "mesalamine": "No (active parent). Sulfasalazine is a prodrug of 5-ASA but is not this payload.",
    "budesonide": "No (active parent)",
    "upadacitinib": "No (active parent)",
    "tofacitinib": "No (active parent)",
    "ozanimod": "No (active parent)",
    "etrasimod": "No (active parent)",
    "curcumin": "No (active parent)",
    "berberine": "No (active parent)",
    "quercetin": "No (active parent; conjugated metabolites occur in vivo)",
    "resveratrol": "No (active parent; sulfate/glucuronide metabolites occur in vivo)",
    "egcg": "No (active parent)",
    "sulforaphane": "No (active parent; glutathione conjugates occur in vivo)",
    "urolithin_a": "No (gut-microbial metabolite, not a prodrug)",
}
PUBCHEM = json.loads((ROOT / "01_科研文献/候选载荷证据库/外部元数据/pubchem_resolved_summary.json").read_text(encoding="utf-8"))
ABSTRACTS = json.loads((ROOT / "01_科研文献/候选载荷证据库/外部元数据/pubmed_abstracts.json").read_text(encoding="utf-8"))
PUBNAME = {pid: meta["pubname"] for pid, meta in {
    "mesalamine": {"pubname": "mesalamine"}, "budesonide": {"pubname": "budesonide"},
    "upadacitinib": {"pubname": "upadacitinib"}, "tofacitinib": {"pubname": "tofacitinib"},
    "ozanimod": {"pubname": "ozanimod"}, "etrasimod": {"pubname": "etrasimod"},
    "curcumin": {"pubname": "curcumin"}, "berberine": {"pubname": "berberine"},
    "quercetin": {"pubname": "quercetin"}, "resveratrol": {"pubname": "resveratrol"},
    "egcg": {"pubname": "epigallocatechin gallate"}, "sulforaphane": {"pubname": "sulforaphane"},
    "urolithin_a": {"pubname": "urolithin A"},
}.items()}


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", type=Path, default=ROOT / "05_载药计算" / "多候选载荷筛选")
    parser.add_argument("--geometry", type=Path,
                        default=ROOT / "05_载药计算" / "多候选载荷筛选" / "V11_MOF808多载荷几何_run01" / "V11_multi_payload_geometry.json")
    args = parser.parse_args()
    outdir = args.outdir.resolve()
    outdir.mkdir(parents=True, exist_ok=True)

    # Molecular properties from the built library.
    descriptor_csv = ROOT / "03_UPA分子研究" / "候选活性小分子库" / "分子描述符.csv"
    identity_csv = ROOT / "03_UPA分子研究" / "候选活性小分子库" / "化学身份.csv"
    conformer_csv = ROOT / "03_UPA分子研究" / "候选活性小分子库" / "构象与微观态" / "候选分子构象与方向尺寸.csv"
    descriptors = {row["payload_id"]: row for row in csv.DictReader(descriptor_csv.open(encoding="utf-8-sig"))}
    identities = {row["payload_id"]: row for row in csv.DictReader(identity_csv.open(encoding="utf-8-sig"))}
    conformers = list(csv.DictReader(conformer_csv.open(encoding="utf-8-sig")))

    # Add UPA descriptors from the retained baseline records if not in the new library.
    if "upadacitinib" not in descriptors:
        descriptors["upadacitinib"] = {
            "payload_id": "upadacitinib", "pubchem_molecular_weight": "380.4", "pubchem_exact_mass": "380.157244",
            "pubchem_xlogp3": "2.7", "pubchem_tpsa": "78.3", "pubchem_hbd": "2", "pubchem_hba": "6",
            "pubchem_rotatable_bonds": "3", "pubchem_heavy_atoms": "27", "rdkit_molwt": "380.374",
            "rdkit_exact_molwt": "380.157244", "rdkit_clogp": "2.908", "rdkit_tpsa": "78.32",
            "rdkit_hbd_lipinski": "2", "rdkit_hba_lipinski": "3", "rdkit_rotatable_bonds": "3",
            "rdkit_ring_count": "5", "rdkit_aromatic_rings": "3", "rdkit_fraction_csp3": "0.2941",
            "rdkit_qed": "0.7334", "rdkit_formal_charge": "0",
            "descriptor_note": "Taken from the retained V8/V10 UPA records, not regenerated.",
        }
    if "upadacitinib" not in identities:
        identities["upadacitinib"] = {
            "payload_id": "upadacitinib", "name_en": "Upadacitinib", "name_zh": "乌帕替尼",
            "category": "project_baseline_approved_small_molecule", "pubchem_cid": "58557659",
            "cas_from_pubchem_synonyms": "1310726-60-3", "molecular_formula": "C17H19F3N6O",
            "isomeric_smiles": "CC[C@@H]1CN(C(=O)NCC(F)(F)F)C[C@@H]1c1cnc2cnc3[nH]ccc3n12",
            "canonical_smiles": "CCC1CN(C(=O)NCC(F)(F)F)CC1c1cnc2cnc3[nH]ccc3n12",
            "inchi_key": "WYQFJHHDOKWSHR-MNOVXSKESA-N", "iupac_name": "FROM_RETAINED_PROJECT_RECORD",
            "formal_charge_parent": "0", "pubchem_source_url": "https://pubchem.ncbi.nlm.nih.gov/compound/58557659",
            "identity_note": "Reuses the retained project UPA identity.",
        }

    # Molecular properties table.
    pka = {
        "upadacitinib": ("4.7", "FDA clinical pharmacology review (local UPA/pdf/211675Orig1s000ClinPharmR.pdf); weak base", "NOT_APPLICABLE"),
        "budesonide": ("NOT_VERIFIED_THIS_PHASE", "No ionisable group in the physiological range (neutral)", "NOT_APPLICABLE"),
        "mesalamine": ("NOT_VERIFIED_THIS_PHASE", "Carboxylic acid plus aniline; pH-dependent ionisation expected", "NOT_APPLICABLE"),
        "curcumin": ("NOT_VERIFIED_THIS_PHASE", "Weak acid beta-diketone/enol; pKa commonly reported near 8 but not independently verified here", "NOT_APPLICABLE"),
        "quercetin": ("NOT_VERIFIED_THIS_PHASE", "Multiple phenolic pKa values reported; not independently verified here", "NOT_APPLICABLE"),
        "resveratrol": ("NOT_VERIFIED_THIS_PHASE", "Phenolic weak acid; pKa commonly reported near 9 but not independently verified here", "NOT_APPLICABLE"),
        "berberine": ("NOT_APPLICABLE", "Permanent quaternary cation (no neutral free base)", "NOT_APPLICABLE"),
    }
    solubility = {
        "upadacitinib": ("0.2 mg/mL in water at 37 C (free base); FDA label reports pH 2-9 range from about 38 to below 0.2 mg/mL", "FDA clinical pharmacology review / 2025 label"),
        "budesonide": ("Practically insoluble in water; sparingly soluble in ethanol; freely soluble in chloroform", "FDA Uceris/budesonide label DESCRIPTION section"),
        "etrasimod": ("Etrasimod arginine salt: slightly soluble in water", "FDA VELSIPITY label DESCRIPTION section"),
        "ozanimod": ("Ozanimod hydrochloride salt: freely soluble in water and alcohol", "FDA ZEPOSIA label DESCRIPTION section"),
        "curcumin": ("Practically insoluble in water (literature statement; not a project measurement)", "Local Liang 2026 full text"),
        "quercetin": ("Poorly soluble in water (literature statement; not a project measurement)", "Local Zhao 2025 full text"),
        "resveratrol": ("Low aqueous solubility (literature statement; not a project measurement)", "Secondary reference only"),
    }
    mol_rows = []
    for payload_id, meta in PAYLOAD_META.items():
        desc = descriptors[payload_id]
        ident = identities[payload_id]
        pka_value, pka_note, _ = pka.get(payload_id, ("NOT_VERIFIED_THIS_PHASE", "Not extracted in this phase", "NOT_APPLICABLE"))
        sol_value, sol_source = solubility.get(payload_id, ("NOT_VERIFIED_THIS_PHASE", "NOT_VERIFIED_THIS_PHASE"))
        microstates = sorted({row["microstate"] for row in conformers if row["payload_id"] == payload_id})
        if payload_id == "upadacitinib":
            microstates = ["neutral_free_base", "protonated_N9", "protonated_N17"]
        elif not microstates:
            microstates = ["NOT_MODELLED_THIS_PHASE"]
        mol_rows.append({
            "payload_id": payload_id,
            "name_en": ident["name_en"], "name_zh": meta["name_zh"],
            "molecular_formula": ident["molecular_formula"],
            "pubchem_cid": ident["pubchem_cid"], "cas": ident["cas_from_pubchem_synonyms"],
            "inchi_key": ident["inchi_key"],
            "molecular_weight": desc["pubchem_molecular_weight"],
            "exact_mass": desc["pubchem_exact_mass"],
            "xlogp3_pubchem": desc["pubchem_xlogp3"],
            "clogp_rdkit": desc["rdkit_clogp"],
            "tpsa_pubchem": desc["pubchem_tpsa"],
            "hbd_pubchem": desc["pubchem_hbd"], "hba_pubchem": desc["pubchem_hba"],
            "hbd_lipinski_rdkit": desc["rdkit_hbd_lipinski"], "hba_lipinski_rdkit": desc["rdkit_hba_lipinski"],
            "rotatable_bonds": desc["pubchem_rotatable_bonds"],
            "ring_count_rdkit": desc["rdkit_ring_count"], "aromatic_rings_rdkit": desc["rdkit_aromatic_rings"],
            "heavy_atoms": desc["pubchem_heavy_atoms"], "fraction_csp3_rdkit": desc["rdkit_fraction_csp3"],
            "qed_rdkit": desc["rdkit_qed"],
            "pka_experimental": pka_value, "pka_note": pka_note, "pka_predicted": "NOT_CALCULATED",
            "ionisation_class": {
                "mesalamine": "acid (carboxylate) + aromatic amine",
                "budesonide": "neutral",
                "upadacitinib": "weak base",
                "tofacitinib": "weak base (amide/heteroaromatic; pKa not verified)",
                "ozanimod": "weak base (secondary amine; pKa not verified)",
                "etrasimod": "acid (carboxylate)",
                "curcumin": "weak acid (beta-diketone/enol)",
                "berberine": "permanent quaternary cation",
                "quercetin": "polyprotic phenol",
                "resveratrol": "phenolic weak acid",
                "egcg": "polyphenol weak acid",
                "sulforaphane": "neutral",
                "urolithin_a": "phenolic weak acid",
            }[payload_id],
            "microstates_modelled": ";".join(microstates),
            "charge_state_pH1_2": "STRUCTURAL_EXPECTATION_NOT_MEASURED",
            "charge_state_pH6_8": "STRUCTURAL_EXPECTATION_NOT_MEASURED",
            "charge_state_pH7_4": "STRUCTURAL_EXPECTATION_NOT_MEASURED",
            "aqueous_solubility_reported": sol_value, "solubility_source": sol_source,
            "logd_reported": "NOT_VERIFIED_THIS_PHASE",
            "salt_hydrate_form": {
                "mesalamine": "free acid (product label)",
                "budesonide": "free alcohol (product label)",
                "upadacitinib": "hemihydrate API; RINVOQ LQ states 1 mg free base = 1.02 mg hemihydrate",
                "tofacitinib": "tofacitinib citrate (product label)",
                "ozanimod": "ozanimod hydrochloride (product label)",
                "etrasimod": "etrasimod arginine (product label)",
                "curcumin": "free polyphenol (research grade)",
                "berberine": "chloride salt commonly used; salt form of research material NOT_VERIFIED",
                "quercetin": "free flavonoid (research grade)",
                "resveratrol": "free stilbene (research grade)",
                "egcg": "free catechin (research grade)",
                "sulforaphane": "free isothiocyanate (research grade)",
                "urolithin_a": "free aglycone (research grade)",
            }[payload_id],
            "stability_notes": {
                "curcumin": "Light/heat sensitive; degradation and metal chelation are primary risks.",
                "quercetin": "Oxidation-prone polyphenol; metal chelation via catechol/3-OH-4-keto.",
                "resveratrol": "Isomerisation/oxidation reported; not project-measured.",
                "egcg": "Oxidation-prone; many catechol groups.",
                "sulforaphane": "Reactive isothiocyanate; volatile.",
                "upadacitinib": "Project forced-stress HPLC data exist; LC-MS degradation identification not done.",
            }.get(payload_id, "NOT_VERIFIED_THIS_PHASE"),
            "data_status": "MIXED_PUBLIC_METADATA_AND_COMPUTED_DESCRIPTORS",
        })
    write_csv(outdir / "molecular_properties.csv", mol_rows)

    # Candidate master.
    master_rows = []
    for payload_id, meta in PAYLOAD_META.items():
        ident = identities[payload_id]
        label_source_ids = {
            "mesalamine": "FDA_MESALAMINE_LIALDA", "budesonide": "FDA_BUDESONIDE_UCERIS_TABLET;FDA_BUDESONIDE_DR_CAPSULE",
            "upadacitinib": "FDA_UPADACITINIB_RINVOQ", "tofacitinib": "FDA_TOFACITINIB_XELJANZ",
            "ozanimod": "FDA_OZANIMOD_ZEPOSIA", "etrasimod": "FDA_ETRASIMOD_VELSIPITY",
        }.get(payload_id, "NONE")
        master_rows.append({
            "payload_id": payload_id, "name_en": ident["name_en"], "name_zh": meta["name_zh"],
            "aliases": ALIASES[payload_id],
            "category": meta["category"], "mechanism_class": meta["mechanism"],
            "pubchem_cid": ident["pubchem_cid"], "cas": ident["cas_from_pubchem_synonyms"],
            "chembl_id": "NOT_RETRIEVED_THIS_PHASE",
            "molecular_formula": ident["molecular_formula"], "inchi_key": ident["inchi_key"],
            "stereochemistry_note": STEREO[payload_id],
            "prodrug_status": PRODRUG[payload_id],
            "fda_ibd_status": meta["fda_status"],
            "fda_label_source_id": label_source_ids if payload_id in {
                "mesalamine", "budesonide", "upadacitinib", "tofacitinib", "ozanimod", "etrasimod"
            } else "NONE",
            "ema_status": meta["ema_status"], "nmpa_status": meta["nmpa_status"],
            "evidence_grade_uc": meta["grade_uc"], "evidence_grade_cd": meta["grade_cd"],
            "evidence_grade_basis": meta["grade_basis"],
            "carrier_precedent": meta["carrier"], "carrier_evidence_class": meta["carrier_class"],
            "decision": meta["decision"], "decision_reason": meta["decision_reason"],
            "key_uncertainty": meta["uncertainty"],
            "geometry_states_modelled": ";".join(sorted({row["microstate"] for row in conformers if row["payload_id"] == payload_id})) or ("neutral_free_base;protonated_N9;protonated_N17" if payload_id == "upadacitinib" else "NOT_MODELLED"),
            "data_status": "EVIDENCE_CURATED_PUBLIC_SOURCES_PLUS_COMPUTED_GEOMETRY",
        })
    write_csv(outdir / "candidate_payload_master.csv", master_rows)

    # Clinical trial extraction.
    write_csv(outdir / "clinical_trial_extraction.csv", TRIALS)

    # Evidence matrix.
    evidence_rows = []
    label_evidence = {
        "mesalamine": [("FDA_MESALAMINE_LIALDA", "A", "FDA label: induction/maintenance of adult mild-to-moderate UC; pediatric >=24 kg. No CD indication.")],
        "budesonide": [
            ("FDA_BUDESONIDE_UCERIS_TABLET", "A", "FDA label: induction of remission in active mild-to-moderate UC (MMX tablet)."),
            ("FDA_BUDESONIDE_DR_CAPSULE", "A", "FDA label: mild-to-moderate active CD involving ileum/ascending colon, >=8 years; maintenance up to 3 months in adults."),
        ],
        "upadacitinib": [("FDA_UPADACITINIB_RINVOQ", "A", "FDA label: moderately to severely active UC and CD after TNF-blocker failure/intolerance. Boxed warning.")],
        "tofacitinib": [("FDA_TOFACITINIB_XELJANZ", "A", "FDA label: moderately to severely active UC after TNF-blocker failure/intolerance; no CD indication. Boxed warning.")],
        "ozanimod": [("FDA_OZANIMOD_ZEPOSIA", "A", "FDA label: moderately to severely active UC; no CD indication.")],
        "etrasimod": [("FDA_ETRASIMOD_VELSIPITY", "A", "FDA label: moderately to severely active UC; no CD indication.")],
    }
    for payload_id, items in label_evidence.items():
        for index, (source_id, grade, finding) in enumerate(items):
            evidence_rows.append({
                "evidence_id": f"EV_{payload_id.upper()}_FDA_{index + 1}", "payload_id": payload_id,
                "source_id": source_id, "source_type": "REGULATORY_LABEL",
                "evidence_domain": "regulatory_indication", "evidence_grade": grade,
                "finding": finding, "limitations": "US label only; EMA/NMPA status not verified in this phase.",
            })
    carrier_map = {
        "mesalamine": "CARRIER_SI_2025", "curcumin": "CARRIER_LIANG_2026",
        "quercetin": "CARRIER_ZHAO_2025", "upadacitinib": "CARRIER_LI_2026",
    }
    for payload_id, meta in PAYLOAD_META.items():
        for trial in TRIALS:
            if payload_id in [x.strip() for x in trial["payload_id"].split(";")]:
                if trial["trial_id"] == "POLYPHENOL_META_2026" and payload_id != "curcumin":
                    continue
                if trial["disease"] == "CD":
                    grade = meta["grade_cd"]
                else:
                    grade = meta["grade_uc"]
                evidence_rows.append({
                    "evidence_id": f"EV_{payload_id.upper()}_{trial['trial_id']}", "payload_id": payload_id,
                    "source_id": trial["source_id"],
                    "source_type": "HUMAN_CLINICAL_TRIAL" if "META" not in trial["trial_id"] else "SYSTEMATIC_REVIEW_META_ANALYSIS",
                    "evidence_domain": "clinical_outcome", "evidence_grade": grade,
                    "finding": trial["clinical_remission"],
                    "limitations": f"Source status: {trial['source_status']}; risk of bias: {trial['risk_of_bias']}.",
                })
        if payload_id in carrier_map:
            evidence_rows.append({
                "evidence_id": f"EV_{payload_id.upper()}_CARRIER", "payload_id": payload_id,
                "source_id": carrier_map[payload_id],
                "source_type": "CARRIER_PRECLINICAL_STUDY",
                "evidence_domain": "carrier_precedent", "evidence_grade": "CARRIER_ONLY",
                "finding": meta["carrier"],
                "limitations": "Carrier evidence is not clinical evidence for the payload and does not establish pore inclusion or loading.",
            })
        if payload_id in {"egcg", "sulforaphane", "urolithin_a", "quercetin"}:
            evidence_rows.append({
                "evidence_id": f"EV_{payload_id.upper()}_NO_DIRECT_IBD", "payload_id": payload_id,
                "source_id": "SEARCH_PHASE11_NO_DIRECT_IBD", "source_type": "NEGATIVE_SEARCH_RECORD",
                "evidence_domain": "clinical_evidence_search", "evidence_grade": meta["grade_uc"],
                "finding": "No human IBD trial record for this molecule was identified in this phase's PubMed/Europe PMC search.",
                "limitations": "Negative search result only; not proof of absence. A formal systematic search is still required.",
            })
    for payload_id in ("curcumin", "berberine"):
        evidence_rows.append({
            "evidence_id": f"EV_{payload_id.upper()}_BBR_CUR_MC", "payload_id": payload_id,
            "source_id": "PMID_41585440", "source_type": "PRECLINICAL_ANIMAL_STUDY",
            "evidence_domain": "carrier_and_efficacy_preclinical", "evidence_grade": "D",
            "finding": "Berberine/curcumin co-encapsulated prebiotic microcapsules improved DSS colitis in mice; non-MOF carrier.",
            "limitations": "Animal study only; no human IBD data; not a MOF and not a purity-controlled single-agent clinical product.",
        })
    write_csv(outdir / "candidate_evidence_matrix.csv", evidence_rows)

    # MOF compatibility matrix.
    geometry = json.loads(args.geometry.read_text(encoding="utf-8"))
    geometry_by_state: dict[tuple[str, str], list[dict]] = {}
    for model in geometry["models"]:
        for key, state in model["states"].items():
            payload_id, microstate = key.split("|")
            geometry_by_state.setdefault((payload_id, microstate), []).append({"model": model["model"], **state})
    dims = {}
    for row in conformers:
        dims.setdefault((row["payload_id"], row["microstate"]), []).append(row)
    compat_rows = []
    for (payload_id, microstate), rows in sorted(dims.items()):
        if payload_id not in {"mesalamine", "budesonide", "curcumin", "berberine", "quercetin", "resveratrol"}:
            continue
        max_extent = sum(float(r["max_directional_extent_A"]) for r in rows) / len(rows)
        min_cross = sum(float(r["cross_section_min_perpendicular_to_max_A"]) for r in rows) / len(rows)
        model_states = geometry_by_state.get((payload_id, microstate), [])
        hits = sum(state["no_clash_counts"]["vdw_scale_1.00"] for state in model_states)
        models_with_hits = ",".join(state["model"] for state in model_states if state["no_clash_counts"]["vdw_scale_1.00"] > 0)
        path_models = ",".join(state["model"] for state in model_states if state["path_results"]["radius_scale_1.00"]["status"].startswith("PATH_FOUND")) or "NONE"
        compat_rows.append({
            "payload_id": payload_id, "microstate": microstate,
            "max_vdw_extent_A": round(max_extent, 3), "min_cross_section_A": round(min_cross, 3),
            "mof808_Df_window_range_A": "11.472-13.343", "mof808_Di_cavity_range_A": "16.799-18.700",
            "min_cross_over_Df_min": round(min_cross / 11.472, 3),
            "max_extent_over_Di_max": round(max_extent / 18.700, 3),
            "size_envelope_call": (
                "MIN_CROSS_SMALLER_THAN_DF_AND_LONG_AXIS_WITHIN_CAVITY" if min_cross < 11.472 and max_extent < 16.799 else
                "MIN_CROSS_SMALLER_THAN_DF_BUT_LONG_AXIS_NEAR_OR_ABOVE_CAVITY" if min_cross < 11.472 else
                "MIN_CROSS_EXCEEDS_DF_WINDOW"
            ),
            "static_no_clash_hits_scale1_across_7_models": hits,
            "models_with_any_no_clash_scale1": models_with_hits,
            "models_with_internal_path": path_models,
            "mof808_geometry_note": "Hard-sphere model geometry only; hits are sampler counts, not probabilities; paths are periodic-internal finite-grid witnesses, not surface entry.",
            "gamma_cdk_note": "CCDC structures unresolved for quantitative porosity; reported window about 4-8 A means only the smallest cross-sections are plausible; no ranking allowed.",
            "sba15_note": "Mesoporous silica; all listed molecules fit nominal mesopores, but project batch pore data are absent.",
            "metal_coordination_risk": {
                "mesalamine": "MEDIUM_HIGH (carboxylate/phenol/aniline)", "budesonide": "LOW_MEDIUM (acetal/hydroxyl)",
                "curcumin": "HIGH (beta-diketone/enol chelator; known Zn-MOF linker)",
                "berberine": "LOW (permanent cation, no chelating pocket)",
                "quercetin": "HIGH (catechol + 3-OH-4-keto chelation)",
                "resveratrol": "MEDIUM (phenols; low chelation)",
            }[payload_id],
            "interaction_flags": {
                "mesalamine": "H-bond donor/acceptor; electrostatic; possible Zr carboxylate coordination",
                "budesonide": "H-bond acceptor; hydrophobic/acetal; no strong metal site",
                "curcumin": "H-bond; pi; strong metal chelation; linker-displacement risk",
                "berberine": "cation-pi/electrostatic; hydrophobic; no metal chelation",
                "quercetin": "H-bond; pi; strong metal chelation; oxidation",
                "resveratrol": "H-bond; pi; hydrophobic",
            }[payload_id],
            "carrier_evidence_class": PAYLOAD_META[payload_id]["carrier_class"],
            "release_control_evidence": "HYPOTHESIS_ONLY" if payload_id in {"budesonide", "upadacitinib"} else "PRECLINICAL_CARRIER_DATA_ONLY",
            "analytics_feasibility": {
                "mesalamine": "HPLC/LC-MS feasible; UV 300-330 nm", "budesonide": "LC-MS/MS preferred; UV weak",
                "curcumin": "HPLC/LC-MS feasible but degradation products interfere", "berberine": "HPLC/LC-MS feasible; UV 345 nm",
                "quercetin": "HPLC/LC-MS feasible; oxidation products", "resveratrol": "HPLC/LC-MS feasible; isomerisation",
            }[payload_id],
            "decision": PAYLOAD_META[payload_id]["decision"],
            "decision_reason": PAYLOAD_META[payload_id]["decision_reason"],
        })
    write_csv(outdir / "mof_payload_compatibility.csv", compat_rows)

    # Source registry last (depends on trial rows).
    build_sources(TRIALS)
    unique_sources = {row["source_id"]: row for row in SOURCE_ROWS}
    write_csv(outdir / "source_registry.csv", list(unique_sources.values()))

    print(json.dumps({
        "status": "TABLES_COMPLETE",
        "master_rows": len(master_rows), "evidence_rows": len(evidence_rows),
        "trial_rows": len(TRIALS), "molecular_rows": len(mol_rows),
        "compatibility_rows": len(compat_rows), "source_rows": len(unique_sources),
        "outdir": str(outdir),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
