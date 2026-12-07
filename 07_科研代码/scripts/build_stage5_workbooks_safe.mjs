import fs from 'node:fs/promises';
import path from 'node:path';
import { SpreadsheetFile, Workbook, ARTIFACT_TOOL_VERSION } from './stage5_artifact_build/runtime_adapter.mjs';
import { PROJECT_ROOT, createDatedRunDir } from './workspace_paths.mjs';

const root = PROJECT_ROOT.replaceAll('\\', '/');
const runDir = await createDatedRunDir('stage5_safe_workbook_builder');
const inputDir = `${root}/08_实验研究设计`;
const outputIndex = process.argv.indexOf('--output-dir');
if (outputIndex >= 0 && !process.argv[outputIndex + 1]) throw new Error('--output-dir requires a directory');
const requestedOutputDir = outputIndex >= 0 ? process.argv[outputIndex + 1] : null;
const outputDir = outputIndex >= 0
  ? path.resolve(path.isAbsolute(requestedOutputDir) ? requestedOutputDir : path.join(PROJECT_ROOT, requestedOutputDir)).replaceAll('\\', '/')
  : `${runDir}/output`;
const tempDir = `${runDir}/diagnostics`;
const expectedArtifactToolVersion = '2.8.106';
if (ARTIFACT_TOOL_VERSION !== expectedArtifactToolVersion) {
  throw new Error(`expected @oai/artifact-tool ${expectedArtifactToolVersion}, resolved ${ARTIFACT_TOOL_VERSION}`);
}

function colLetter(n) {
  let s = '';
  while (n > 0) {
    const r = (n - 1) % 26;
    s = String.fromCharCode(65 + r) + s;
    n = Math.floor((n - 1) / 26);
  }
  return s;
}

function formatSheet(sheet, headerRange, usedRange, widths, {freezeRows = 1, freezeColumns = 0} = {}) {
  const body = sheet.getRange(usedRange);
  body.format.font = { name: 'Aptos', size: 9, color: '#263445' };
  body.format.verticalAlignment = 'center';
  sheet.getRange(headerRange).format = {
    fill: '#17365D',
    font: { name: 'Aptos', size: 9, bold: true, color: '#FFFFFF' },
    wrapText: true,
    verticalAlignment: 'center',
    horizontalAlignment: 'center',
  };
  sheet.getRange(headerRange).format.rowHeight = 38;
  sheet.getRange(usedRange).format.borders = {
    insideHorizontal: { style: 'thin', color: '#D7E0EA' },
    bottom: { style: 'thin', color: '#B7C8D8' },
  };
  widths.forEach((w, i) => { sheet.getRange(`${colLetter(i + 1)}:${colLetter(i + 1)}`).format.columnWidth = w; });
  sheet.freezePanes.freezeRows(freezeRows);
  if (freezeColumns) sheet.freezePanes.freezeColumns(freezeColumns);
  sheet.showGridLines = false;
}

function addTableIfPossible(sheet, address, name) {
  sheet.tables.add(address, true, name);
}

async function fromCsv(file, sheetName) {
  const csvText = await fs.readFile(file, 'utf8');
  const parsed = await Workbook.fromCSV(csvText, { sheetName });
  return parsed.worksheets.getItem(sheetName).getUsedRange().values;
}

function makeBlankRows(count, columns) {
  return Array.from({ length: count }, () => Array(columns).fill(null));
}

async function buildQualityBalance() {
  const wb = Workbook.create();
  const samples = wb.worksheets.add('样本清单');
  const fractions = wb.worksheets.add('分相汇总');
  const results = wb.worksheets.add('样本结果');
  const injections = wb.worksheets.add('原始进样');
  const calibration = wb.worksheets.add('标准曲线');

  const sampleHeaders = [
    'sample_id', 'batch_id', 'material', 'process_replicate', 'initial_mass_mg',
    'drug_form', 'assay_fraction', 'assay_basis', 'initial_mass_sd_mg',
    'assay_fraction_sd', 'carrier_mass_mg', 'carrier_mass_sd_mg', 'curve_id',
    'expected_fraction_ids', 'expected_analytes', 'scope_review_status',
    'initial_upa_free_base_equivalent_mg', 'initial_upa_equivalent_sd_mg',
  ];
  const sampleRows = 100;
  samples.getRange(`A1:R${sampleRows + 1}`).values = [sampleHeaders, ...makeBlankRows(sampleRows, sampleHeaders.length)];
  samples.getRange('Q2').formulas = [[
    '=IF(A2="","",IF(OR(E2="",F2="",G2="",H2=""),"",IF(H2="free_base_equivalent",E2*G2,IF(AND(H2="drug_form",F2="hemihydrate"),E2*G2*380.38/389.38,IF(AND(H2="drug_form",F2="free_base"),E2*G2,"")))))',
  ]];
  samples.getRange(`Q2:Q${sampleRows + 1}`).fillDown();
  samples.getRange('R2').formulas = [[
    '=IF(OR(A2="",Q2="",I2="",J2="",E2="",G2=""),"",Q2*SQRT((I2/E2)^2+(J2/G2)^2))',
  ]];
  samples.getRange(`R2:R${sampleRows + 1}`).fillDown();
  samples.getRange(`F2:F${sampleRows + 1}`).dataValidation = { rule: { type: 'list', values: ['free_base', 'hemihydrate'] } };
  samples.getRange(`H2:H${sampleRows + 1}`).dataValidation = { rule: { type: 'list', values: ['drug_form', 'free_base_equivalent'] } };
  samples.getRange(`P2:P${sampleRows + 1}`).dataValidation = { rule: { type: 'list', values: ['未核验', '完整', '不完整'] } };
  formatSheet(samples, 'A1:R1', `A1:R${sampleRows + 1}`, [16, 14, 18, 16, 16, 16, 15, 22, 18, 18, 16, 18, 16, 35, 24, 16, 28, 22]);
  samples.getRange(`A2:P${sampleRows + 1}`).format.fill = '#FFF4D6';
  samples.getRange(`Q2:R${sampleRows + 1}`).format.fill = '#EAF2F8';
  samples.getRange(`E2:E${sampleRows + 1}`).format.numberFormat = '0.000';
  samples.getRange(`G2:G${sampleRows + 1}`).format.numberFormat = '0.0000';
  samples.getRange(`I2:L${sampleRows + 1}`).format.numberFormat = '0.0000';
  samples.getRange(`Q2:R${sampleRows + 1}`).format.numberFormat = '0.0000';
  samples.tabColor = '#70AD47';
  addTableIfPossible(samples, `A1:R${sampleRows + 1}`, 'SamplesTable');

  const fractionHeaders = [
    'sample_id', 'fraction_id', 'fraction_class', 'analyte', 'analyte_role',
    'measurement_status', 'quantitation_basis', 'technical_replicates_n',
    'mean_concentration_value', 'concentration_unit', 'concentration_sd',
    'dilution_factor', 'dilution_factor_sd', 'fraction_volume_ml',
    'fraction_volume_sd_ml', 'loq_value', 'loq_unit', 'upa_equivalent_factor',
    'quality_note', 'analyte_mass_lower_mg', 'analyte_mass_upper_mg',
    'upa_equivalent_lower_mg', 'upa_equivalent_upper_mg',
  ];
  const fractionRows = 500;
  fractions.getRange(`A1:W${fractionRows + 1}`).values = [fractionHeaders, ...makeBlankRows(fractionRows, fractionHeaders.length)];
  fractions.getRange('T2').formulas = [[
    '=IF(A2="","",IF(F2="below_loq",0,IF(AND(F2="measured",ISNUMBER(I2),ISNUMBER(L2),ISNUMBER(N2),ISNUMBER(P2),OR(J2="mg/mL",J2="mg/ml",J2="ug/mL",J2="µg/mL",J2="mcg/mL"),OR(Q2="mg/mL",Q2="mg/ml",Q2="ug/mL",Q2="µg/mL",Q2="mcg/mL"),I2*IF(OR(J2="mg/mL",J2="mg/ml"),1,0.001)>=P2*IF(OR(Q2="mg/mL",Q2="mg/ml"),1,0.001)),I2*IF(OR(J2="mg/mL",J2="mg/ml"),1,0.001)*L2*N2,"")))',
  ]];
  fractions.getRange(`T2:T${fractionRows + 1}`).fillDown();
  fractions.getRange('U2').formulas = [[
    '=IF(A2="","",IF(F2="measured",T2,IF(AND(F2="below_loq",ISNUMBER(P2),ISNUMBER(L2),ISNUMBER(N2),OR(Q2="mg/mL",Q2="mg/ml",Q2="ug/mL",Q2="µg/mL",Q2="mcg/mL")),P2*IF(OR(Q2="mg/mL",Q2="mg/ml"),1,0.001)*L2*N2,"")))',
  ]];
  fractions.getRange(`U2:U${fractionRows + 1}`).fillDown();
  fractions.getRange('V2').formulas = [['=IF(OR(A2="",T2="",R2=""),"",T2*R2)']];
  fractions.getRange(`V2:V${fractionRows + 1}`).fillDown();
  fractions.getRange('W2').formulas = [['=IF(OR(A2="",U2="",R2=""),"",U2*R2)']];
  fractions.getRange(`W2:W${fractionRows + 1}`).fillDown();
  fractions.getRange(`C2:C${fractionRows + 1}`).dataValidation = { rule: { type: 'list', values: ['bound_solid', 'supernatant', 'wash', 'precipitate', 'filter_rinse', 'vessel_rinse', 'other'] } };
  fractions.getRange(`E2:E${fractionRows + 1}`).dataValidation = { rule: { type: 'list', values: ['parent', 'degradant'] } };
  fractions.getRange(`F2:F${fractionRows + 1}`).dataValidation = { rule: { type: 'list', values: ['measured', 'below_loq'] } };
  fractions.getRange(`G2:G${fractionRows + 1}`).dataValidation = { rule: { type: 'list', values: ['concentration', 'peak_area'] } };
  formatSheet(fractions, 'A1:W1', `A1:W${fractionRows + 1}`, [16, 18, 18, 18, 16, 18, 20, 18, 22, 18, 16, 15, 18, 18, 20, 14, 16, 20, 34, 18, 18, 20, 20], {freezeColumns: 4});
  fractions.getRange(`A2:S${fractionRows + 1}`).format.fill = '#FFF4D6';
  fractions.getRange(`T2:W${fractionRows + 1}`).format.fill = '#EAF2F8';
  fractions.getRange(`H2:H${fractionRows + 1}`).format.numberFormat = '0';
  fractions.getRange(`I2:I${fractionRows + 1}`).format.numberFormat = '0.0000';
  fractions.getRange(`K2:N${fractionRows + 1}`).format.numberFormat = '0.0000';
  fractions.getRange(`P2:P${fractionRows + 1}`).format.numberFormat = '0.0000';
  fractions.getRange(`R2:W${fractionRows + 1}`).format.numberFormat = '0.0000';
  fractions.tabColor = '#70AD47';
  addTableIfPossible(fractions, `A1:W${fractionRows + 1}`, 'FractionSummaryTable');

  const resultHeaders = [
    'sample_id', 'scope_review_status', 'initial_upa_equivalent_mg',
    'recovered_upa_equivalent_lower_mg', 'recovered_upa_equivalent_upper_mg',
    'mass_recovery_lower_pct', 'mass_recovery_upper_pct',
    'parent_upa_lower_mg', 'parent_upa_upper_mg',
    'bound_solid_parent_lower_mg', 'bound_solid_parent_upper_mg',
    'direct_extract_EE_lower_pct', 'direct_extract_EE_upper_pct',
    'DL_lower_pct', 'DL_upper_pct', 'status',
  ];
  const resultRows = 100;
  results.getRange('A1:P1').values = [['UPA 质量平衡汇总', null, null, null, null, null, null, null, null, null, null, null, null, null, null, null]];
  results.mergeCells('A1:P1');
  results.getRange('A2:P2').merge();
  results.getRange('A2').values = [['输入真实样本与分相汇总后计算。先完成样本预期分相/分析物覆盖核验；低于LOQ只给区间。原始技术进样与曲线拟合由配套Python程序处理。']];
  results.getRange(`A4:P${resultRows + 4}`).values = [resultHeaders, ...makeBlankRows(resultRows, resultHeaders.length)];
  results.getRange('A5').formulas = [["=IF('样本清单'!A2=\"\",\"\",'样本清单'!A2)"]];
  results.getRange(`A5:A${resultRows + 4}`).fillDown();
  results.getRange('B5').formulas = [["=IF($A5=\"\",\"\",'样本清单'!P2)"]];
  results.getRange(`B5:B${resultRows + 4}`).fillDown();
  results.getRange('C5').formulas = [["=IF($A5=\"\",\"\",'样本清单'!Q2)"]];
  results.getRange(`C5:C${resultRows + 4}`).fillDown();
  const allFractionRows = `COUNTIFS('分相汇总'!$A$2:$A$501,$A5)`;
  const measuredRows = `COUNTIFS('分相汇总'!$A$2:$A$501,$A5,'分相汇总'!$F$2:$F$501,\"measured\")`;
  const belowLoqRows = `COUNTIFS('分相汇总'!$A$2:$A$501,$A5,'分相汇总'!$F$2:$F$501,\"below_loq\")`;
  const validStatusRows = `${measuredRows}+${belowLoqRows}`;
  const measuredAmounts = `COUNTIFS('分相汇总'!$A$2:$A$501,$A5,'分相汇总'!$F$2:$F$501,\"measured\",'分相汇总'!$T$2:$T$501,\">=0\")`;
  const belowLoqAmounts = `COUNTIFS('分相汇总'!$A$2:$A$501,$A5,'分相汇总'!$F$2:$F$501,\"below_loq\",'分相汇总'!$U$2:$U$501,\">=0\")`;
  const measuredEquivalentAmounts = `COUNTIFS('分相汇总'!$A$2:$A$501,$A5,'分相汇总'!$F$2:$F$501,\"measured\",'分相汇总'!$V$2:$V$501,\">=0\")`;
  const belowLoqEquivalentAmounts = `COUNTIFS('分相汇总'!$A$2:$A$501,$A5,'分相汇总'!$F$2:$F$501,\"below_loq\",'分相汇总'!$W$2:$W$501,\">=0\")`;
  const quantitationComplete = `${measuredRows}=${measuredAmounts},${belowLoqRows}=${belowLoqAmounts},${measuredRows}=${measuredEquivalentAmounts},${belowLoqRows}=${belowLoqEquivalentAmounts}`;
  const gate = `AND($A5<>\"\",$B5=\"完整\",ISNUMBER($C5),${allFractionRows}>0,${validStatusRows}=${allFractionRows},${quantitationComplete})`;
  const formulas = {
    D: `=IF(${gate},SUMIFS('分相汇总'!$V$2:$V$501,'分相汇总'!$A$2:$A$501,$A5),\"\")`,
    E: `=IF(${gate},SUMIFS('分相汇总'!$W$2:$W$501,'分相汇总'!$A$2:$A$501,$A5),\"\")`,
    F: '=IF(OR(D5="",C5=""),"",D5/C5*100)',
    G: '=IF(OR(E5="",C5=""),"",E5/C5*100)',
    H: `=IF(${gate},SUMIFS('分相汇总'!$T$2:$T$501,'分相汇总'!$A$2:$A$501,$A5,'分相汇总'!$E$2:$E$501,"parent"),\"\")`,
    I: `=IF(${gate},SUMIFS('分相汇总'!$U$2:$U$501,'分相汇总'!$A$2:$A$501,$A5,'分相汇总'!$E$2:$E$501,"parent"),\"\")`,
    J: `=IF(AND(${gate},COUNTIFS('分相汇总'!$A$2:$A$501,$A5,'分相汇总'!$C$2:$C$501,"bound_solid",'分相汇总'!$E$2:$E$501,"parent")>0),SUMIFS('分相汇总'!$T$2:$T$501,'分相汇总'!$A$2:$A$501,$A5,'分相汇总'!$C$2:$C$501,"bound_solid",'分相汇总'!$E$2:$E$501,"parent"),\"\")`,
    K: `=IF(AND(${gate},COUNTIFS('分相汇总'!$A$2:$A$501,$A5,'分相汇总'!$C$2:$C$501,"bound_solid",'分相汇总'!$E$2:$E$501,"parent")>0),SUMIFS('分相汇总'!$U$2:$U$501,'分相汇总'!$A$2:$A$501,$A5,'分相汇总'!$C$2:$C$501,"bound_solid",'分相汇总'!$E$2:$E$501,"parent"),\"\")`,
    L: '=IF(OR(J5="",C5=""),"",J5/C5*100)',
    M: '=IF(OR(K5="",C5=""),"",K5/C5*100)',
    N: `=IF(OR(J5=\"\",COUNTIFS('样本清单'!$A$2:$A$101,$A5,'样本清单'!$K$2:$K$101,\">0\")=0),\"\",J5/(SUMIFS('样本清单'!$K$2:$K$101,'样本清单'!$A$2:$A$101,$A5)+J5)*100)`,
    O: `=IF(OR(K5=\"\",COUNTIFS('样本清单'!$A$2:$A$101,$A5,'样本清单'!$K$2:$K$101,\">0\")=0),\"\",K5/(SUMIFS('样本清单'!$K$2:$K$101,'样本清单'!$A$2:$A$101,$A5)+K5)*100)`,
    P: '=IF($A5="","",IF($B5<>"完整","需核验预期分相/分析物覆盖",IF(D5="","未测或数据未完整","已核算；请同时读上下限")))',
  };
  for (const [col, formula] of Object.entries(formulas)) {
    results.getRange(`${col}5`).formulas = [[formula]];
    results.getRange(`${col}5:${col}${resultRows + 4}`).fillDown();
  }
  formatSheet(results, 'A4:P4', `A1:P${resultRows + 4}`, [16, 20, 22, 28, 28, 20, 20, 18, 18, 24, 24, 24, 24, 16, 16, 32], {freezeRows: 4});
  results.getRange('A1:P1').format = { font: { name: 'Aptos Display', size: 14, bold: true, color: '#17365D' }, rowHeight: 28 };
  results.getRange('A2:P2').format = { font: { name: 'Aptos', size: 9, italic: true, color: '#526171' }, wrapText: true, rowHeight: 34 };
  results.getRange(`A5:P${resultRows + 4}`).format.rowHeight = 22;
  results.getRange(`C5:E${resultRows + 4}`).format.numberFormat = '0.0000';
  results.getRange(`F5:G${resultRows + 4}`).format.numberFormat = '0.0';
  results.getRange(`H5:K${resultRows + 4}`).format.numberFormat = '0.0000';
  results.getRange(`L5:O${resultRows + 4}`).format.numberFormat = '0.0';
  results.tabColor = '#17365D';
  addTableIfPossible(results, `A4:P${resultRows + 4}`, 'QualityBalanceResultsTable');

  const injectionHeaders = [
    'sample_id', 'fraction_id', 'fraction_class', 'analyte', 'analyte_role',
    'quantitation_basis', 'measurement_status', 'technical_replicate_id',
    'concentration_value', 'concentration_unit', 'concentration_sd', 'peak_area',
    'area_sd', 'dilution_factor', 'dilution_factor_sd', 'fraction_volume_ml',
    'fraction_volume_sd_ml', 'loq_value', 'loq_unit', 'upa_equivalent_factor', 'quality_note',
  ];
  injections.getRange('A1:U201').values = [injectionHeaders, ...makeBlankRows(200, injectionHeaders.length)];
  formatSheet(injections, 'A1:U1', 'A1:U201', [16, 18, 18, 18, 15, 19, 18, 22, 18, 18, 16, 16, 14, 16, 18, 18, 20, 14, 16, 20, 34], {freezeColumns: 4});
  injections.getRange('A2:U201').format.fill = '#FFF4D6';
  injections.getRange('C2:C201').dataValidation = { rule: { type: 'list', values: ['bound_solid', 'supernatant', 'wash', 'precipitate', 'filter_rinse', 'vessel_rinse', 'other'] } };
  injections.getRange('E2:E201').dataValidation = { rule: { type: 'list', values: ['parent', 'degradant'] } };
  injections.getRange('F2:F201').dataValidation = { rule: { type: 'list', values: ['concentration', 'peak_area'] } };
  injections.getRange('G2:G201').dataValidation = { rule: { type: 'list', values: ['measured', 'below_loq'] } };
  injections.tabColor = '#A5A5A5';
  addTableIfPossible(injections, 'A1:U201', 'TechnicalInjectionTable');

  const calibrationHeaders = ['curve_id', 'analyte', 'concentration_value', 'concentration_unit', 'peak_area', 'standard_replicate_id'];
  calibration.getRange('A1:F101').values = [calibrationHeaders, ...makeBlankRows(100, calibrationHeaders.length)];
  formatSheet(calibration, 'A1:F1', 'A1:F101', [18, 18, 24, 22, 20, 24]);
  calibration.getRange('A2:F101').format.fill = '#FFF4D6';
  calibration.getRange('C2:C101').format.numberFormat = '0.0000';
  calibration.getRange('E2:E101').format.numberFormat = '0.000';
  calibration.tabColor = '#A5A5A5';
  addTableIfPossible(calibration, 'A1:F101', 'CalibrationStandardsTable');

  wb.recalculate();
  const syntheticSample = [
    'SYNTHETIC_QA_ONLY', 'BATCH_QA', 'MOF808', '1', 10, 'free_base', 1,
    'drug_form', 0.1, 0.01, 100, 1, '', 'solid;wash', 'UPA', '完整',
  ];
  const syntheticFractions = [
    ['SYNTHETIC_QA_ONLY', 'solid', 'bound_solid', 'UPA', 'parent', 'measured', 'concentration', 2, 2, 'mg/mL', 0.01, 1, 0, 1, 0, 0.1, 'mg/mL', 1, 'SYNTHETIC_QA_ONLY'],
    ['SYNTHETIC_QA_ONLY', 'wash', 'wash', 'UPA', 'parent', 'below_loq', 'concentration', 2, null, 'mg/mL', null, 1, 0, 1, 0, 0.05, 'mg/mL', 1, 'SYNTHETIC_QA_ONLY'],
  ];
  samples.getRange('A2:P2').values = [syntheticSample];
  fractions.getRange('A2:S3').values = syntheticFractions;
  wb.recalculate();
  const syntheticSummary = results.getRange('A5:P5').values[0];
  const nearly = (actual, expected, tolerance = 1e-8) => typeof actual === 'number' && Math.abs(actual - expected) <= tolerance;
  if (!nearly(samples.getRange('Q2').values[0][0], 10) ||
      !nearly(syntheticSummary[3], 2) || !nearly(syntheticSummary[4], 2.05) ||
      !nearly(syntheticSummary[5], 20) || !nearly(syntheticSummary[6], 20.5) ||
      !nearly(syntheticSummary[11], 20) || syntheticSummary[15] !== '已核算；请同时读上下限') {
    throw new Error(`synthetic workbook formula QA failed: ${JSON.stringify({ initial: samples.getRange('Q2').values, summary: syntheticSummary })}`);
  }
  samples.getRange('E2:F2').values = [[389.38, 'hemihydrate']];
  wb.recalculate();
  const hemihydrateInitialEquivalent = samples.getRange('Q2').values[0][0];
  if (!nearly(hemihydrateInitialEquivalent, 380.38, 1e-7)) throw new Error('hemihydrate equivalent formula QA failed');
  samples.getRange('E2:F2').values = [[10, 'free_base']];
  fractions.getRange('A4:S4').values = [[
    'SYNTHETIC_QA_ONLY', 'below_loq_as_measured', 'wash', 'UPA', 'parent', 'measured',
    'concentration', 1, 0.005, 'mg/mL', null, 1, 0, 1, 0, 0.1, 'mg/mL', 1, 'SYNTHETIC_QA_ONLY',
  ]];
  wb.recalculate();
  const belowLoqMeasuredAmount = fractions.getRange('T4:U4').values[0];
  if (belowLoqMeasuredAmount[0] !== '' || belowLoqMeasuredAmount[1] !== '') throw new Error('below-LOQ measured result was not refused');
  samples.getRange('A2:P2').clear({ applyTo: 'contents' });
  fractions.getRange('A2:S4').clear({ applyTo: 'contents' });
  wb.recalculate();
  const syntheticFormulaChecks = {
    status: 'PASS_SYNTHETIC_QA_FIXTURE_ONLY_NOT_PROJECT_DATA',
    checks: [
      'mass balance lower/upper interval from below-LOQ fraction',
      'hemihydrate to free-base equivalent conversion',
      'measured concentration below its LOQ remains unavailable',
      'synthetic inputs cleared before export',
    ],
    expected_summary: { initial_upa_equivalent_mg: 10, recovered_lower_mg: 2, recovered_upper_mg: 2.05, recovery_lower_pct: 20, recovery_upper_pct: 20.5, direct_EE_lower_pct: 20 },
    hemihydrate_upa_equivalent_mg: hemihydrateInitialEquivalent,
    below_loq_measured_fraction_output: belowLoqMeasuredAmount,
    cleared_sample_id: samples.getRange('A2').values[0][0],
  };
  const ranges = [
    ['样本结果', 'A1:P16'], ['样本清单', 'A1:R12'], ['分相汇总', 'A1:W10'],
    ['原始进样', 'A1:K10'], ['标准曲线', 'A1:F10'],
  ];
  const inspectText = [];
  for (const [sheetName, range] of ranges) {
    const inspection = await wb.inspect({ kind: 'table', sheetId: sheetName, range, include: 'values,formulas', maxChars: 5500, tableMaxRows: 14, tableMaxCols: 24 });
    inspectText.push(`### ${sheetName} ${range}\n${inspection.ndjson || ''}`);
    // Rendering omitted for the stable export route.
    
  }
  const errors = await wb.inspect({
    kind: 'match', searchTerm: '#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',
    options: { useRegex: true, maxResults: 200 }, summary: 'formula error scan UPA workbook',
  });
  const formulaAudit = await wb.inspect({ kind: 'formula', sheetId: '样本清单', range: 'Q2:R3', maxChars: 2500, options: { maxResults: 10 } });
  const formulaAuditResults = await wb.inspect({ kind: 'formula', sheetId: '样本结果', range: 'A5:P6', maxChars: 4500, options: { maxResults: 20 } });
  await fs.writeFile(`${tempDir}/upa_workbook_inspect.ndjson`, inspectText.join('\n\n'), 'utf8');
  await fs.writeFile(`${tempDir}/upa_workbook_errors.ndjson`, errors.ndjson || '', 'utf8');
  await fs.writeFile(`${tempDir}/upa_workbook_formula_audit.ndjson`, `${formulaAudit.ndjson || ''}\n${formulaAuditResults.ndjson || ''}`, 'utf8');
  const xlsx = await SpreadsheetFile.exportXlsx(wb);
  const out = `${outputDir}/UPA质量平衡空白工作簿.xlsx`;
  const pendingOut = `${tempDir}/${path.basename(out)}.${process.pid}.pending.xlsx`;
  await fs.mkdir(path.dirname(out), { recursive: true });
  await xlsx.save(pendingOut);
  await fs.rename(pendingOut, out);
  return { out, sheets: 5, formulaErrors: errors.ndjson || '', syntheticFormulaChecks, formulaAudit: formulaAudit.ndjson || '' };
}

async function buildGiMatrix() {
  const wb = Workbook.create();
  const release = wb.worksheets.add('释放矩阵');
  const leaching = wb.worksheets.add('浸出矩阵');
  const freeze = wb.worksheets.add('条件冻结');

  const releaseSource = await fromCsv(`${inputDir}/胃肠分段释放原始CSV模板.csv`, 'CSV');
  const leachingSource = await fromCsv(`${inputDir}/金属配体浸出原始CSV模板.csv`, 'CSV');
  const releaseEndCol = colLetter(releaseSource[0].length);
  const leachEndCol = colLetter(leachingSource[0].length);
  const releaseRows = 200;
  const leachRows = 300;
  release.getRange(`A1:${releaseEndCol}${releaseRows + 1}`).values = [
    ...releaseSource,
    ...makeBlankRows(releaseRows + 1 - releaseSource.length, releaseSource[0].length),
  ];
  leaching.getRange(`A1:${leachEndCol}${leachRows + 1}`).values = [
    ...leachingSource,
    ...makeBlankRows(leachRows + 1 - leachingSource.length, leachingSource[0].length),
  ];
  const releaseWidths = releaseSource[0].map((header, index) => {
    const first = String(header);
    return index < 8 ? (index === 0 ? 25 : 18) : Math.min(26, Math.max(14, first.length + 2));
  });
  const leachWidths = leachingSource[0].map((header, index) => {
    const first = String(header);
    return index < 8 ? (index === 0 ? 25 : 18) : Math.min(26, Math.max(14, first.length + 2));
  });
  formatSheet(release, `A1:${releaseEndCol}1`, `A1:${releaseEndCol}${releaseRows + 1}`, releaseWidths, {freezeColumns: 6});
  formatSheet(leaching, `A1:${leachEndCol}1`, `A1:${leachEndCol}${leachRows + 1}`, leachWidths, {freezeColumns: 6});
  release.getRange(`A2:${releaseEndCol}${releaseRows + 1}`).format.fill = '#F5F7FA';
  leaching.getRange(`A2:${leachEndCol}${leachRows + 1}`).format.fill = '#F5F7FA';
  for (let column = 0; column < releaseSource[0].length; column++) {
    const hasPlannedValue = releaseSource.slice(1).some((row) => row[column] !== null && row[column] !== '');
    if (!hasPlannedValue) release.getRange(`${colLetter(column + 1)}2:${colLetter(column + 1)}${releaseRows + 1}`).format.fill = '#FFF4D6';
  }
  for (let column = 0; column < leachingSource[0].length; column++) {
    const hasPlannedValue = leachingSource.slice(1).some((row) => row[column] !== null && row[column] !== '');
    if (!hasPlannedValue) leaching.getRange(`${colLetter(column + 1)}2:${colLetter(column + 1)}${leachRows + 1}`).format.fill = '#FFF4D6';
  }
  release.tabColor = '#17365D';
  leaching.tabColor = '#70AD47';
  addTableIfPossible(release, `A1:${releaseEndCol}${releaseRows + 1}`, 'GIReleaseMatrixTable');
  addTableIfPossible(leaching, `A1:${leachEndCol}${leachRows + 1}`, 'LeachingMatrixTable');

  const freezeRowsData = [
    ['领域', '需预试并冻结的项目', '参数/单位', '冻结值或文件ID', '状态', '记录/验收依据'],
    ['UPA定量', 'UPA化学形态、批号、含量校正基准', '', '', '待预试/未冻结', '标签/CoA；以游离碱当量记录'],
    ['载药', '共同或材料适配的UPA:载体质量比', 'g/g', '', '待预试/未冻结', '先验证溶解度、析出和回收'],
    ['载药', '溶剂组成、总量、浓度与pH', '', '', '待预试/未冻结', '所有材料共同条件可行性待确认'],
    ['载药', '温度、避光、搅拌方式/转速与接触时间', '', '', '待预试/未冻结', '批次间一致；保留实际值'],
    ['载药', '洗涤次数/体积、干燥方法与终点', '', '', '待预试/未冻结', '固相载量以配对样直接提取定量'],
    ['介质', '胃、小肠、结肠相关阶段的配方来源/版本', '', '', '待预试/未冻结', '记录每种组分、批号、配制与实测pH'],
    ['介质', '各阶段pH目标、缓冲种类/浓度、盐/胆盐/酶', '', '', '待预试/未冻结', '当前表格不预填生理参数'],
    ['暴露', '阶段时长、液量、固液比、温度与混合', '', '', '待预试/未冻结', '预试后冻结；不得直接沿用旧DOE水平'],
    ['采样', '独立牺牲瓶或连续取样、时间点/体积/补液规则', '', '', '待预试/未冻结', '同一研究运行只采用一种采样策略'],
    ['分析', 'UPA母体/降解物、K/Zr/Si、GCD/BTC分析方法', '', '', '待方法验证', '空白、基质加标、LOQ、滤膜/器皿回收'],
    ['判据', '质量回收、浸出和结构变化的接受/停止标准', '', '', '待风险评估', '基于验证方法与剂量风险确定，不预设通用阈值'],
    ['对照', '载体空白、游离UPA、介质空白、方法空白与加标', '', '', '待预试/未冻结', 'SBA-15不设有机MOF配体；Si为溶出标志'],
    ['版本', '方案冻结编号、责任人、冻结日期', '', '', '待填写', '参数或采样方式变更须升级版本并记录偏差'],
  ];
  freeze.getRange(`A1:F${freezeRowsData.length}`).values = freezeRowsData;
  formatSheet(freeze, 'A1:F1', `A1:F${freezeRowsData.length}`, [16, 48, 22, 26, 20, 58]);
  freeze.getRange(`D2:D${freezeRowsData.length}`).format.fill = '#FFF4D6';
  freeze.getRange(`E2:E${freezeRowsData.length}`).format.fill = '#FCE4D6';
  freeze.getRange(`A2:F${freezeRowsData.length}`).format.rowHeight = 30;
  freeze.getRange(`B2:F${freezeRowsData.length}`).format.wrapText = true;
  freeze.tabColor = '#ED7D31';
  addTableIfPossible(freeze, `A1:F${freezeRowsData.length}`, 'FreezeParametersTable');

  wb.recalculate();
  const ranges = [
    ['释放矩阵', `A1:L10`], ['浸出矩阵', `A1:L10`], ['条件冻结', `A1:F${freezeRowsData.length}`],
  ];
  const inspectText = [];
  for (const [sheetName, range] of ranges) {
    const inspection = await wb.inspect({ kind: 'table', sheetId: sheetName, range, include: 'values,formulas', maxChars: 4500, tableMaxRows: 12, tableMaxCols: 12 });
    inspectText.push(`### ${sheetName} ${range}\n${inspection.ndjson || ''}`);
    // Rendering omitted for the stable export route.
    
  }
  await fs.writeFile(`${tempDir}/gi_workbook_inspect.ndjson`, inspectText.join('\n\n'), 'utf8');
  const xlsx = await SpreadsheetFile.exportXlsx(wb);
  const out = `${outputDir}/胃肠释放与浸出矩阵.xlsx`;
  const pendingOut = `${tempDir}/${path.basename(out)}.${process.pid}.pending.xlsx`;
  await fs.mkdir(path.dirname(out), { recursive: true });
  await xlsx.save(pendingOut);
  await fs.rename(pendingOut, out);
  return { out, sheets: 3, sourceRows: [releaseSource.length - 1, leachingSource.length - 1] };
}

await fs.mkdir(tempDir, { recursive: true });
await fs.mkdir(outputDir, { recursive: true });
const qualityBalance = await buildQualityBalance();
if (global.gc) global.gc();
const giMatrix = await buildGiMatrix();
const outputs = [qualityBalance, giMatrix];
await fs.writeFile(`${tempDir}/workbook_build_summary.json`, JSON.stringify(outputs, null, 2), 'utf8');
console.log(JSON.stringify(outputs, null, 2));
