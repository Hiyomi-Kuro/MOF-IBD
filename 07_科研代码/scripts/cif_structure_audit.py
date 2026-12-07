#!/usr/bin/env python3
"""Minimal CIF metadata/site audit using Gemmi; not a pore-size calculation."""
from __future__ import annotations
import argparse, collections, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PKG=ROOT/'07_科研代码'/'environments'/'python-3.12.10-site-packages'
if PKG.exists(): sys.path.insert(0,str(PKG))
import gemmi

def get(block,tag):
    col=block.find_values(tag)
    return list(col) if col else []

def num(val):
    if val in ('?','.',''): return None
    # CIF numbers may include standard uncertainty such as 35.0764(10)
    import re
    m=re.fullmatch(r'([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?)(?:\(\d+\))?',str(val))
    return float(m.group(1)) if m else None

def audit(path:Path):
    raw=path.read_bytes(); doc=gemmi.cif.read_string(raw.decode('utf-8','replace'))
    out=[]
    for b in doc:
        tags={}
        for tag in ['_chemical_formula_sum','_cell_length_a','_cell_length_b','_cell_length_c',
                    '_cell_angle_alpha','_cell_angle_beta','_cell_angle_gamma',
                    '_cell_volume','_space_group_name_H-M_alt','_space_group_IT_number',
                    '_symmetry_space_group_name_H-M','_journal_paper_doi','_audit_creation_date']:
            v=b.find_value(tag)
            if v is not None: tags[tag]=v
        labels=get(b,'_atom_site_label'); types=get(b,'_atom_site_type_symbol')
        occ=get(b,'_atom_site_occupancy'); disorder=get(b,'_atom_site_disorder_group')
        xs,ys,zs=[get(b,'_atom_site_fract_'+axis) for axis in 'xyz']
        if not(len(labels)==len(types)==len(occ)==len(xs)==len(ys)==len(zs)):
            raise ValueError('atom-site columns have inconsistent row counts')
        occupancy=[num(x) for x in occ]
        elems=collections.Counter(types)
        issues=[]
        if not labels: issues.append('No atom-site rows parsed')
        if len(labels)!=len(set(labels)): issues.append('Duplicate atom labels')
        if any(x is None or x<=0 or x>1 for x in occupancy): issues.append('Invalid occupancy values')
        cell=[num(tags.get(k,'')) for k in ['_cell_length_a','_cell_length_b','_cell_length_c']]
        if any(x is None or x<=0 for x in cell): issues.append('Invalid unit-cell lengths')
        disorder_groups=sorted(set(disorder)-{'.','?'}) if disorder else []
        out.append({'data_block':b.name,'metadata':tags,'atom_site_rows_in_asymmetric_unit':len(labels),
                    'element_site_row_counts':dict(elems),'partial_occupancy_site_rows':sum(x is not None and x<0.999999 for x in occupancy),
                    'disorder_group_labels':disorder_groups,'fractional_coordinate_rows':len(xs),
                    'basic_integrity_checks':'PASS' if not issues else 'REVIEW', 'issues':issues,
                    'scope_note':'Metadata, cell, symmetry and atom-site sanity checks only. Does not expand symmetry, detect framework bonds, validate disorder chemically, or compute PLD/LCD/accessible surface area.'})
    return {'file':str(path.resolve()),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),
            'gemmi_version':gemmi.__version__,'data_blocks':out}

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('cif',type=Path); ap.add_argument('--out',type=Path)
    a=ap.parse_args(); result=audit(a.cif)
    s=json.dumps(result,ensure_ascii=False,indent=2)
    if a.out: a.out.write_text(s,encoding='utf-8')
    print(s)
