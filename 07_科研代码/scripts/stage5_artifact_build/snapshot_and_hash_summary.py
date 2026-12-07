import csv, hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from workspace_paths import PROJECT_ROOT
from reexport_validated_workbooks import WORKBOOK_NAMES, workbook_snapshot
ROOT = PROJECT_ROOT
base = ROOT / '08_实验研究设计'
generated = ROOT / '.tmp' / '清理归档_2026-10-27' / '90_临时文件' / 'stage5_artifact_repro_2026-10-23' / 'safe_build' / 'output'
manifest = ROOT / '00_项目管理' / '第五阶段基线文件哈希.csv'
rows = list(csv.reader(manifest.open(encoding='utf-8-sig', newline='')))
expected = {row[0].split('\\')[-1]: row[2] for row in rows if row and row[0].endswith('.xlsx')}
checks = []
for i, name in enumerate(WORKBOOK_NAMES, 1):
    old = workbook_snapshot(base / name); new = workbook_snapshot(generated / name)
    checks.append({'index':i,'file':name,'snapshot_matches_existing':old==new,'current_sha256':hashlib.sha256((base/name).read_bytes()).hexdigest(),'baseline_sha256':expected.get(name),'generated_sha256':hashlib.sha256((generated/name).read_bytes()).hexdigest(),'generated_bytes':(generated/name).stat().st_size,'sheets':[{'name':s['name'],'dimension':s['dimensions'],'formulas':s['formula_count'],'tables':s['tables'],'validation_count':len(s['validations'])} for s in new['sheets']],'total_formula_count':new['formula_count']})
print(json.dumps(checks, ensure_ascii=True, indent=2))
