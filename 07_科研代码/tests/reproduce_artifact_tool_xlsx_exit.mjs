import fs from 'node:fs/promises';
import path from 'node:path';
import { FileBlob, SpreadsheetFile, Workbook } from '@oai/artifact-tool';

const scenario = process.argv[2];
const output = process.argv[3];
if (!scenario || !output) {
  console.error('usage: node --expose-gc reproduce_artifact_tool_xlsx_exit.mjs <empty|single|formula|multi|actual-size|render-only|render-export|render-multi> <output.xlsx>');
  process.exit(2);
}

async function buildAndExport() {
  let workbook = Workbook.create();
  const sheetNames = [];

  if (scenario === 'single' || scenario === 'formula') {
    const sheet = workbook.worksheets.add('Data');
    sheetNames.push('Data');
    if (scenario === 'single') sheet.getRange('A1').values = [['single-sheet']];
    if (scenario === 'formula') {
      sheet.getRange('A1:A2').values = [[2], [3]];
      sheet.getRange('A3').formulas = [['=SUM(A1:A2)']];
      workbook.recalculate();
      if (sheet.getRange('A3').values[0][0] !== 5) throw new Error('in-memory formula check failed');
    }
  } else if (scenario === 'multi') {
    for (let i = 1; i <= 5; i++) {
      const sheet = workbook.worksheets.add(`Sheet${i}`);
      sheetNames.push(`Sheet${i}`);
      sheet.getRange('A1:B3').values = [['id', 'value'], [i, i * 2], [i + 1, i * 2 + 2]];
      sheet.getRange('C2').formulas = [['=SUM(B2:B3)']];
    }
    workbook.recalculate();
  } else if (scenario === 'actual-size') {
    const shapes = [
      ['样本清单', 101, 18], ['分相汇总', 501, 23], ['样本结果', 104, 16],
      ['原始进样', 201, 21], ['标准曲线', 101, 6],
    ];
    for (const [name, rows, columns] of shapes) {
      const sheet = workbook.worksheets.add(name);
      sheetNames.push(name);
      const header = Array.from({ length: columns }, (_, index) => `field_${index + 1}`);
      sheet.getRange(`A1:${columnName(columns)}${rows}`).values = [
        header,
        ...Array.from({ length: rows - 1 }, () => Array(columns).fill(null)),
      ];
    }
    workbook.worksheets.getItem('样本清单').getRange('Q2').formulas = [['=IF(A2="","",E2*G2)']];
    workbook.worksheets.getItem('样本清单').getRange('Q2:Q101').fillDown();
    workbook.worksheets.getItem('分相汇总').getRange('T2').formulas = [['=IF(A2="","",I2*L2*N2)']];
    workbook.worksheets.getItem('分相汇总').getRange('T2:T501').fillDown();
    workbook.recalculate();
  } else if (scenario === 'render-only' || scenario === 'render-export') {
    const sheet = workbook.worksheets.add('Render');
    sheetNames.push('Render');
    sheet.getRange('A1:D10').values = [
      ['field', 'value', 'status', 'note'],
      ...Array.from({ length: 9 }, (_, i) => [`row_${i + 1}`, i + 1, 'blank', 'render probe']),
    ];
    const preview = await workbook.render({ sheetName: 'Render', range: 'A1:D10', scale: 1, format: 'png' });
    await fs.writeFile(`${output}.png`, new Uint8Array(await preview.arrayBuffer()));
    console.log(JSON.stringify({ event: 'render_complete', scenario }));
    if (scenario === 'render-only') return { scenario, rendered: true };
  } else if (scenario === 'render-multi') {
    for (let i = 1; i <= 5; i++) {
      const sheet = workbook.worksheets.add(`Render${i}`);
      sheetNames.push(`Render${i}`);
      sheet.getRange('A1:D16').values = [
        ['field', 'value', 'status', 'note'],
        ...Array.from({ length: 15 }, (_, j) => [`row_${j + 1}`, j + 1, 'blank', 'render probe']),
      ];
      const preview = await workbook.render({ sheetName: `Render${i}`, range: 'A1:D16', scale: 1, format: 'png' });
      await fs.writeFile(`${output}.${i}.png`, new Uint8Array(await preview.arrayBuffer()));
    }
    console.log(JSON.stringify({ event: 'render_complete', scenario }));
  } else if (scenario !== 'empty') {
    throw new Error(`unknown scenario: ${scenario}`);
  }

  console.log(JSON.stringify({ event: 'build_complete', scenario, sheetNames }));
  const file = await SpreadsheetFile.exportXlsx(workbook);
  await fs.mkdir(path.dirname(output), { recursive: true });
  await file.save(output);
  console.log(JSON.stringify({ event: 'save_complete', output }));

  const imported = await SpreadsheetFile.importXlsx(await FileBlob.load(output));
  const structure = await imported.inspect({ kind: 'workbook,sheet', maxChars: 3000 });
  console.log(JSON.stringify({ event: 'reimport_complete', structure: (structure.ndjson || '').slice(0, 2500) }));

  workbook = null;
  if (global.gc) global.gc();
  return { output, scenario, sheetNames };
}

function columnName(index) {
  let n = index;
  let name = '';
  while (n > 0) {
    const remainder = (n - 1) % 26;
    name = String.fromCharCode(65 + remainder) + name;
    n = Math.floor((n - 1) / 26);
  }
  return name;
}

await buildAndExport();
