import fs from 'node:fs/promises';
import { SpreadsheetFile, Workbook } from './stage5_artifact_build/runtime_adapter.mjs';
import { PROJECT_ROOT, createDatedRunDir } from './workspace_paths.mjs';

const root = PROJECT_ROOT.replaceAll('\\', '/');
const runDir = await createDatedRunDir('upa_mof_doe_builder');
const out = `${root}/08_实验研究设计/UPA_MOF载药优化实验设计.xlsx`;
const seed = 20261023;

function seededRandom(seedValue) {
  let state = seedValue >>> 0;
  return () => {
    state = (state + 0x6D2B79F5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function shuffle(items, random) {
  const result = [...items];
  for (let i = result.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [result[i], result[j]] = [result[j], result[i]];
  }
  return result;
}

const bbd = [
  [-1, -1, 0], [-1, 1, 0], [1, -1, 0], [1, 1, 0],
  [-1, 0, -1], [-1, 0, 1], [1, 0, -1], [1, 0, 1],
  [0, -1, -1], [0, -1, 1], [0, 1, -1], [0, 1, 1],
  [0, 0, 0], [0, 0, 0], [0, 0, 0],
];
const randomOrder = shuffle(bbd.map((codes, index) => ({ codes, standard: index + 1 })), seededRandom(seed));
const levels = {
  A: { [-1]: 0.10, [0]: 0.30, [1]: 0.50 },
  B: { [-1]: 10, [0]: 30, [1]: 50 },
  C: { [-1]: 1, [0]: 3, [1]: 5 },
};

const doeHeaders = [
  '运行序号', '标准序号', '区组', 'A编码', 'B编码', 'C编码',
  'UPA:MOF投料质量比 (g/g)', '乙醇体积分数 (%)', '接触时间 (h)',
  'UPA投料量 (mg, 实际记录)', 'MOF质量 (mg, 实际记录)', '起始/终止pH (实际记录)',
  '完整UPA载药量 (mg/g)', '包封率 EE (%)', '完整UPA质量回收 (%)',
  '载药中完整UPA比例 (%)', '备注/偏差',
];
const doeRows = randomOrder.map(({ codes, standard }, i) => {
  const [a, b, c] = codes;
  return [i + 1, standard, '主DOE', a, b, c,
    levels.A[a], levels.B[b], levels.C[c], null, null, null, null, null, null, null, null];
});

const factorRows = [
  ['因子', '名称', '低水平 (-1)', '中心 (0)', '高水平 (+1)', '定义/控制说明'],
  ['A', 'UPA:MOF投料质量比 (g/g)', 0.10, 0.30, 0.50, '投料UPA游离碱当量质量 / 干燥MOF质量；不等于实测载药量。建议固定每批MOF质量并记录实际称量。'],
  ['B', '乙醇体积分数 (%)', 10, 30, 50, '乙醇/水混合溶剂中的乙醇体积分数；溶剂总量、温度和搅拌需在DOE前定为常数并记录。'],
  ['C', '接触时间 (h)', 1, 3, 5, '从UPA溶液与MOF开始接触起计；固定温度、避光条件和混合方式。'],
  ['设计', 'Box–Behnken，3因子', 12, 3, 15, '12个边点组合 + 3个中心点重复；顺序按记录的固定种子随机化。不是预测模型，也没有填入响应值。'],
  ['响应1', '完整UPA载药量 (mg/g)', null, null, null, '推荐主响应：经验证提取/LC-MS(/MS)定量的完整UPA质量 / 干MOF质量。'],
  ['响应2', '包封率 EE (%)', null, null, null, '按实际完整UPA投入量与完整UPA载入量定义；需说明洗液、沉淀和器壁/滤膜吸附的归属。'],
  ['响应3', '完整UPA质量回收 (%)', null, null, null, '回收完整UPA总量 / 初始完整UPA投料量；在未建立方法学接受标准前，不设置虚构阈值。'],
  ['响应4', '载药中完整UPA比例 (%)', null, null, null, '完整UPA / (完整UPA + 经验证可定量的降解物)；没有降解物标准品时先报告限定结果。'],
  ['先决检查', '溶解度/相容性预筛', null, null, null, '先验证各溶剂水平中UPA是否可稳定配制、是否析出以及滤膜/容器回收；若范围不适用，先调整水平并记录版本，再执行DOE。'],
];

const controlHeaders = ['控制编号', '控制类型', '设计条件/操作', '回答的问题', '必须收集的分样', '响应记录', '状态/偏差'];
const controlRows = [
  ['C01', 'MOF过程空白', '不加UPA；经历相同溶剂、时间、洗涤和干燥流程。', '材料背景、过程污染和后续表征基线。', '空白MOF、各洗液、提取液；PXRD/ICP等按方案。', null, null],
  ['C02', 'UPA无MOF过程对照', '选中心溶剂和时间；UPA投料与中心点一致，不加MOF，经过同样搅拌、过滤、转移和干燥。', '溶剂/时间导致的降解、析出、器壁或滤膜损失。', '初始液、终点液、沉淀、滤膜/容器冲洗液。', null, null],
  ['C03', '物理混合对照', '中心质量比；干态UPA与MOF轻柔混匀，不进行溶液吸附步骤。', '区分简单物理混合与处理后载入，并核对提取回收。', '混合物、标准化洗涤液、材料提取液。', null, null],
  ['C04', '基质加标回收', '在空白MOF提取液/模拟释放基质中加入已知UPA标准，走完整分析流程。', '基质效应、提取损失、定量准确度和分析回收。', '加标前后样本、校准/质控样本。', null, null],
  ['C05', '重复性确认', '中心配方独立制备批次；建议在DOE之外按批次安排，不把技术重复当独立样本。', '中心条件下的批间变异，用于评估后续优化可信度。', '独立制备批次全部质量平衡分样。', null, null],
];

const wb = Workbook.create();

function setBaseStyle(sheet, endCol, endRow, widths) {
  const range = sheet.getRange(`A1:${endCol}${endRow}`);
  range.format.wrapText = true;
  range.format.verticalAlignment = 'top';
  range.format.font = { name: 'Aptos', size: 9, color: '#263445' };
  sheet.getRange(`A1:${endCol}1`).format.fill = '#17365D';
  sheet.getRange(`A1:${endCol}1`).format.font = { name: 'Aptos Display', size: 10, bold: true, color: '#FFFFFF' };
  sheet.getRange(`A1:${endCol}1`).format.verticalAlignment = 'center';
  sheet.getRange(`A1:${endCol}1`).format.rowHeight = 34;
  if (endRow > 1) {
    sheet.getRange(`A2:${endCol}${endRow}`).format.rowHeight = 34;
    range.format.borders = { insideHorizontal: { style: 'thin', color: '#D7E0EA' }, bottom: { style: 'thin', color: '#B7C8D8' } };
  }
  widths.forEach((width, i) => {
    const letter = String.fromCharCode(65 + i);
    sheet.getRange(`${letter}:${letter}`).format.columnWidth = width;
  });
  sheet.freezePanes.freezeRows(1);
  sheet.showGridLines = false;
}

const doe = wb.worksheets.add('DOE矩阵');
doe.getRange(`A1:Q${doeRows.length + 1}`).values = [doeHeaders, ...doeRows];
setBaseStyle(doe, 'Q', doeRows.length + 1, [10, 10, 11, 9, 9, 9, 22, 18, 15, 20, 20, 22, 23, 16, 23, 23, 30]);
doe.getRange('M2:Q16').format.fill = '#FFF9E8';
doe.getRange('A1:Q1').format.rowHeight = 45;
doe.tabColor = '#2F75B5';

const factors = wb.worksheets.add('因子与响应定义');
factors.getRange(`A1:F${factorRows.length}`).values = factorRows;
setBaseStyle(factors, 'F', factorRows.length, [14, 26, 17, 17, 17, 76]);
factors.getRange('A2:F4').format.fill = '#EAF2F8';
factors.tabColor = '#70AD47';

const controls = wb.worksheets.add('分析控制');
controls.getRange(`A1:G${controlRows.length + 1}`).values = [controlHeaders, ...controlRows];
setBaseStyle(controls, 'G', controlRows.length + 1, [12, 24, 55, 45, 50, 28, 24]);
controls.getRange('F2:G6').format.fill = '#FFF9E8';
controls.tabColor = '#ED7D31';

wb.recalculate();
const inspect = await wb.inspect({ kind: 'workbook,sheet,table', maxChars: 12000, tableMaxRows: 5, tableMaxCols: 8, tableMaxCellChars: 100 });
await fs.writeFile(`${runDir}/upa_mof_doe_inspect.ndjson`, inspect.ndjson || JSON.stringify(inspect, null, 2), 'utf8');
for (const [sheetName, range] of [['DOE矩阵', 'A1:J8'], ['DOE矩阵', 'K1:Q8'], ['因子与响应定义', 'A1:F10'], ['分析控制', 'A1:G6']]) {
  const safe = range.replaceAll(':', '_');
  const preview = await wb.render({ sheetName, range, scale: 1, format: 'png' });
  await fs.writeFile(`${runDir}/upa_mof_doe_${sheetName}_${safe}.png`, new Uint8Array(await preview.arrayBuffer()));
}
const file = await SpreadsheetFile.exportXlsx(wb);
await file.save(out);

console.log(JSON.stringify({ output: out, sheets: ['DOE矩阵', '因子与响应定义', '分析控制'], mainRuns: doeRows.length, controls: controlRows.length, seed, responseValuesFilled: false }));
