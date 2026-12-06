import fs from 'node:fs/promises';
import { FileBlob, SpreadsheetFile } from './stage5_artifact_build/runtime_adapter.mjs';
import { PROJECT_ROOT } from './workspace_paths.mjs';

const root = PROJECT_ROOT.replaceAll('\\', '/');
const source = `${root}/08_实验研究设计/UPA_MOF载药优化实验设计.xlsx`;
const destination = `${root}/08_实验研究设计/DOE第二版分析输入模板.csv`;
const headers = [
  'run_order', 'standard_order', 'block', 'A_coded', 'B_coded', 'C_coded',
  'upa_mof_ratio_g_g', 'ethanol_vol_pct', 'contact_time_h',
  'upa_input_actual_mg', 'mof_mass_actual_mg', 'ph_start_end_actual',
  'complete_upa_loading_mg_g', 'ee_percent',
  'complete_upa_mass_recovery_percent', 'loading_intact_upa_percent', 'notes',
];
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const matrix = wb.worksheets.getItem('DOE矩阵').getUsedRange().values;
const rows = matrix.slice(1).map((row) => [
  row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8],
  row[9], row[10], row[11], row[12], row[13], row[14], row[15], row[16],
]);
const quote = (value) => {
  const text = value === null || value === undefined ? '' : String(value);
  return `"${text.replaceAll('"', '""')}"`;
};
const csv = [headers, ...rows].map((row) => row.map(quote).join(',')).join('\r\n') + '\r\n';
await fs.writeFile(destination, csv, 'utf8');
console.log(JSON.stringify({ source, destination, rows: rows.length, responseCellsFilled: rows.some((row) => row.slice(12, 16).some((value) => value !== null && value !== '')) }));
