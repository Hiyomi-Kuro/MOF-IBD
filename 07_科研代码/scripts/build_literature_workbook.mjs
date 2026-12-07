import fs from 'node:fs/promises';
import { SpreadsheetFile, Workbook } from './stage5_artifact_build/runtime_adapter.mjs';
import { PROJECT_ROOT, createDatedRunDir } from './workspace_paths.mjs';
const root = PROJECT_ROOT.replaceAll('\\', '/');
const runDir = await createDatedRunDir('literature_workbook');
const data = JSON.parse(await fs.readFile(`${root}/01_科研文献/审计与加工/literature_workbook_data.json`, 'utf8'));
const wb = Workbook.create();
const order = ['文献基本信息','UPA理化性质','材料信息','载药信息','水凝胶信息','疾病模型','研究创新性','原始证据'];
const widths = {
 '文献基本信息':[9,25,13,46,34,10,28,12,52,48,15,26,25,30,55,52,16,38],
 'UPA理化性质':[26,40,42,24,22,44,55],
 '材料信息':[11,12,24,30,34,20,48,48,40,18,52,55],
 '载药信息':[12,30,20,24,36,40,34,34,18,42],
 '水凝胶信息':[12,32,32,60,40,42,40,55,42],
 '疾病模型':[12,27,54,40,38,20,58],
 '研究创新性':[12,28,54,34,55,58,18],
 '原始证据':[12,26,60,35,70,28,20,58]
};
function col(n){ let s=''; while(n){let r=(n-1)%26;s=String.fromCharCode(65+r)+s;n=Math.floor((n-1)/26);}return s; }
for (const name of order) {
  const sh = wb.worksheets.add(name);
  const {headers,rows} = data[name];
  const matrix = [headers, ...rows];
  const end = `${col(headers.length)}${matrix.length}`;
  const all = sh.getRange(`A1:${end}`);
  all.values = matrix;
  all.format.wrapText = true;
  all.format.verticalAlignment = 'top';
  all.format.font = { name: 'Aptos', size: 9, color: '#263445' };
  sh.getRange(`A1:${col(headers.length)}1`).format.fill = '#17365D';
  sh.getRange(`A1:${col(headers.length)}1`).format.font = { name: 'Aptos Display', size: 10, bold: true, color: '#FFFFFF' };
  sh.getRange(`A1:${col(headers.length)}1`).format.verticalAlignment = 'center';
  sh.getRange(`A1:${col(headers.length)}1`).format.rowHeight = 34;
  if (matrix.length > 1) {
    sh.getRange(`A2:${end}`).format.rowHeight = 42;
    sh.getRange(`A1:${end}`).format.borders = { insideHorizontal: { style: 'thin', color: '#D7E0EA' }, bottom: { style: 'thin', color: '#B7C8D8' } };
  }
  const ws = widths[name];
  for (let i=0;i<headers.length;i++) sh.getRange(`${col(i+1)}:${col(i+1)}`).format.columnWidth = ws[i] || 24;
  sh.freezePanes.freezeRows(1);
  sh.showGridLines = false;
  sh.tabColor = name === '文献基本信息' ? '#17365D' : '#4F81BD';
}
wb.recalculate();
const audit = await wb.inspect({kind:'workbook,sheet,table',maxChars:9000,tableMaxRows:3,tableMaxCols:5,tableMaxCellChars:80});
await fs.writeFile(`${runDir}/literature_workbook_inspect.txt`, audit.ndjson || JSON.stringify(audit,null,2), 'utf8');
const preview = await wb.render({sheetName:'文献基本信息',range:'A1:H10',scale:1,format:'png'});
await fs.writeFile(`${runDir}/literature_workbook_preview.png`,new Uint8Array(await preview.arrayBuffer()));
const file = await SpreadsheetFile.exportXlsx(wb);
await file.save(`${root}/01_科研文献/综合文献数据库.xlsx`);
console.log(JSON.stringify({sheets:order,records:data['文献基本信息'].rows.length,output:`${root}/01_科研文献/综合文献数据库.xlsx`,inspect:(audit.ndjson||'').slice(0,1000)}));
