import fs from 'node:fs/promises';
import { FileBlob, SpreadsheetFile } from './runtime_adapter.mjs';
import { PROJECT_ROOT, createDatedRunDir } from '../workspace_paths.mjs';

const root = PROJECT_ROOT.replaceAll('\\', '/');
const tempDir = await createDatedRunDir('stage5_workbook_verify');
const errorPattern = '#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!';

async function scanErrors(workbook, label) {
  const result = await workbook.inspect({
    kind: 'match', searchTerm: errorPattern,
    options: { useRegex: true, maxResults: 200 }, summary: `${label} final formula error scan`,
  });
  const text = result.ndjson || '';
  if (!text.includes('matched 0 entries')) throw new Error(`${label}: formula error scan failed: ${text}`);
  return text;
}

const qualityFile = `${root}/08_实验研究设计/UPA质量平衡空白工作簿.xlsx`;
let quality = await SpreadsheetFile.importXlsx(await FileBlob.load(qualityFile));
const qualitySheets = await quality.inspect({ kind: 'sheet', include: 'id,name', maxChars: 3000 });
const formulaSamples = quality.worksheets.getItem('样本清单').getRange('Q2:R3').formulas;
const formulaSummary = quality.worksheets.getItem('样本结果').getRange('A5:P6').formulas;
const formulaFraction = quality.worksheets.getItem('分相汇总').getRange('T2:W3').formulas;
if (!formulaSamples[0][0] || !formulaSummary[0][0] || !formulaFraction[0][0]) {
  throw new Error('UPA workbook formulas did not survive XLSX export/import');
}
const qualityErrors = await scanErrors(quality, 'UPA workbook');
const qualityCheck = {
  path: qualityFile,
  sheets: qualitySheets.ndjson,
  formulasSurviveExportImport: true,
  formulaErrors: qualityErrors,
  resultTemplateValuesBlank: quality.worksheets.getItem('样本结果').getRange('A5:P10').values.every((row) => row.every((value) => value === null || value === '')),
};
if (!qualityCheck.resultTemplateValuesBlank) throw new Error('UPA workbook contains nonblank sample results after export/import');
quality = null;
if (global.gc) global.gc();

const giFile = `${root}/08_实验研究设计/胃肠释放与浸出矩阵.xlsx`;
const gi = await SpreadsheetFile.importXlsx(await FileBlob.load(giFile));
const releaseRows = gi.worksheets.getItem('释放矩阵').getUsedRange().values;
const leachRows = gi.worksheets.getItem('浸出矩阵').getUsedRange().values;
const releaseHeaders = releaseRows[0].map(String);
const leachHeaders = leachRows[0].map(String);
const releasePlannedRecords = 25;
const leachPlannedRecords = 67;
const releaseStatusesOnlyPlanned = releaseRows.slice(1, releasePlannedRecords + 1).length === releasePlannedRecords &&
  releaseRows.slice(1, releasePlannedRecords + 1).every((row) => row[0] === 'PLANNED_TEMPLATE_ONLY');
const leachStatusesOnlyPlanned = leachRows.slice(1, leachPlannedRecords + 1).length === leachPlannedRecords &&
  leachRows.slice(1, leachPlannedRecords + 1).every((row) => row[0] === 'PLANNED_TEMPLATE_ONLY');
const releaseTimeIndex = releaseHeaders.indexOf('Actual_Time_min');
const releaseResponseIndex = releaseHeaders.indexOf('Raw_Response');
const releaseMeasurementsBlank = releaseRows.slice(1).every((row) =>
  row[releaseTimeIndex] === null && row[releaseResponseIndex] === null,
);
const leachSignalIndex = leachHeaders.indexOf('Raw_Signal');
const leachValueIndex = leachHeaders.indexOf('Raw_Concentration');
const leachMeasurementsBlank = leachRows.slice(1).every((row) =>
  row[leachSignalIndex] === null && row[leachValueIndex] === null,
);
const giErrors = await scanErrors(gi, 'GI matrix workbook');
if (!releaseStatusesOnlyPlanned || !leachStatusesOnlyPlanned || !releaseMeasurementsBlank || !leachMeasurementsBlank) {
  throw new Error(`GI workbook contains non-template or nonblank result data: ${JSON.stringify({
    releaseStatusesOnlyPlanned, leachStatusesOnlyPlanned, releaseMeasurementsBlank, leachMeasurementsBlank,
    releasePlannedRecords, leachPlannedRecords, releaseWorkbookRows: releaseRows.length, leachWorkbookRows: leachRows.length,
    releaseCheckCells: [releaseRows[0][releaseTimeIndex], releaseRows[1][releaseTimeIndex], releaseRows[0][releaseResponseIndex], releaseRows[1][releaseResponseIndex]],
    leachCheckCells: [leachRows[0][leachSignalIndex], leachRows[1][leachSignalIndex], leachRows[0][leachValueIndex], leachRows[1][leachValueIndex]],
  })}`);
}
const giCheck = {
  path: giFile,
  sheetNames: ['释放矩阵', '浸出矩阵', '条件冻结'],
  releaseRows: releasePlannedRecords,
  leachingRows: leachPlannedRecords,
  plannedOnly: true,
  rawResultsBlank: true,
  formulaErrors: giErrors,
};
const summary = [qualityCheck, giCheck];
await fs.writeFile(`${tempDir}/workbook_saved_file_verification.json`, JSON.stringify(summary, null, 2), 'utf8');
console.log(JSON.stringify(summary, null, 2));
