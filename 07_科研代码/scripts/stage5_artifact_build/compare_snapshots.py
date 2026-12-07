import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from workspace_paths import PROJECT_ROOT
from reexport_validated_workbooks import WORKBOOK_NAMES, workbook_snapshot
ROOT = PROJECT_ROOT
base = ROOT / '08_实验研究设计'
fresh = ROOT / '.tmp' / '清理归档_2026-10-27' / '90_临时文件' / 'stage5_artifact_repro_2026-10-23' / 'attempt4' / 'output'
results = []
for name in WORKBOOK_NAMES:
    a = workbook_snapshot(base / name)
    b = workbook_snapshot(fresh / name)
    results.append({'workbook_index': len(results) + 1, 'identical_snapshot': a == b, 'current_sheetnames': a['sheetnames'], 'fresh_sheetnames': b['sheetnames'], 'current_dimensions': [s['dimensions'] for s in a['sheets']], 'fresh_dimensions': [s['dimensions'] for s in b['sheets']], 'current_formula_count': a['formula_count'], 'fresh_formula_count': b['formula_count'], 'per_sheet_same': [x == y for x, y in zip(a['sheets'], b['sheets'])]})
print(json.dumps(results, ensure_ascii=True, indent=2))
