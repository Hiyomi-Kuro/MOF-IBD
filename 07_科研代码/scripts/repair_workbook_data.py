import json,csv
from pathlib import Path
from workspace_paths import PROJECT_ROOT
root=PROJECT_ROOT; raw=root/'01_科研文献'/'审计与加工'
meta=json.loads((raw/'crossref_metadata.json').read_text(encoding='utf-8'))
pdf_by_doi={str(x.get('doi','')).lower():x.get('file','') for x in meta if x.get('doi')}
data=json.loads((raw/'literature_workbook_data.json').read_text(encoding='utf-8'))
rows=data['原始证据']['rows']
mapdois={'E005':'10.1007/s44371-025-00310-z','E006':'10.3390/ijms27093758','E007':'10.3390/ijms27093758','E008':'10.1186/s12951-026-04421-2','E009':'10.1002/adhm.202501160','E010':'10.1002/adhm.202501160'}
for row in rows:
    doi=mapdois.get(row[0]);
    if doi and doi in pdf_by_doi:
        pdf=pdf_by_doi[doi]
        row[4]=str((root/('UPA' if doi not in {'10.1002/adhm.202501160'} else '01_科研文献/原始20篇IBD文献')/'pdf'/pdf))
for row in data['材料信息']['rows']:
    if row[0]=='MAT-03': row[10]='https://www.sciencedirect.com/science/article/abs/pii/S0021979726001451'
    if row[0]=='MAT-01':
        row[9]='Conditional challenger (Phase 4 experiment priority 2)'
        row[11]='No UPA adsorption/loading measurement; disordered CIF is not pore-ready'
    if row[0]=='MAT-02':
        row[9]='First comparative small-test priority (Phase 4)'
        row[11]='5-ASA evidence only; tight access; no UPA pore-entry evidence'
    if row[0]=='MAT-04':
        row[3]='Cu(II)-coordinated DHBD/TFP keto-enamine COF; coordination gives enol-imine character'
        row[4]='N2 sorption PSD centered ~3.69 nm; BET 23.56 m²/g after Cu coordination'
        row[5]='Gas-sorption-derived pore-size distribution'
        row[6]='Nominal mesopore value does not establish a UPA pathway or accessible aperture'
        row[7]='Cu(II) leaching/oral safety and UPA oxidation compatibility are unreported'
        row[11]='Battery-anode study; EDS/XPS support Cu coordination but quantitative Cu loading and GI/biological safety not verified; SI download returned 403'
(raw/'literature_workbook_data.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
# Rebuild candidate CSV with corrected primary source link.
p=root/'04_MOF_MCOF'/'candidate_materials.csv'
with p.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.reader(f))
for r in rows[1:]:
    if r and r[0]=='MAT-03': r[10]='https://www.sciencedirect.com/science/article/abs/pii/S0021979726001451'
    if r and r[0]=='MAT-01':
        r[9]='Conditional challenger (Phase 4 experiment priority 2)'
        r[11]='No UPA adsorption/loading measurement; disordered CIF is not pore-ready'
    if r and r[0]=='MAT-02':
        r[9]='First comparative small-test priority (Phase 4)'
        r[11]='5-ASA evidence only; tight access; no UPA pore-entry evidence'
    if r and r[0]=='MAT-04':
        r[3]='Cu(II)-coordinated DHBD/TFP keto-enamine COF; coordination gives enol-imine character'
        r[4]='N2 sorption PSD centered ~3.69 nm; BET 23.56 m²/g after Cu coordination'
        r[5]='Gas-sorption-derived pore-size distribution'
        r[6]='Nominal mesopore value does not establish a UPA pathway or accessible aperture'
        r[7]='Cu(II) leaching/oral safety and UPA oxidation compatibility are unreported'
        r[11]='Battery-anode study; EDS/XPS support Cu coordination but quantitative Cu loading and GI/biological safety not verified; SI download returned 403'
with p.open('w',encoding='utf-8-sig',newline='') as f: csv.writer(f).writerows(rows)
print('Evidence paths and Phase 4 candidate priorities synchronized; ordinal scores unchanged.')
