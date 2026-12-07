#!/usr/bin/env python3
"""Recreate reviewer-assigned ordinal candidate score sensitivity table."""
import csv
from pathlib import Path
criteria=['Pore fit','Direct IBD/oral evidence','Safety/stability plausibility','UPA chemistry compatibility','Experimental feasibility','Novelty']
weights={'balanced':[.30,.20,.20,.15,.10,.05],'evidence_safety':[.15,.25,.25,.15,.15,.05],'geometry':[.50,.10,.10,.10,.10,.10]}
scores={'MOF-808':[4,3,3,4,4,3],'gamma-CD-K MOF':[2,5,3,3,4,3],'MIL-101(Fe)':[5,2,2,2,3,3],'Cu-DT MCOF':[5,1,1,2,2,5],'UiO-66-NH2':[2,3,4,3,3,3],'MIL-100(Fe)':[3,2,2,2,3,2],'ZIF-8':[1,3,2,2,3,2]}
out=Path('09_候选材料筛选/candidate_score_sensitivity.csv')
with out.open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['candidate',*criteria,*weights.keys()])
 for n,s in scores.items():w.writerow([n,*s,*[round(sum(a*b for a,b in zip(s,wt)),2) for wt in weights.values()]])
