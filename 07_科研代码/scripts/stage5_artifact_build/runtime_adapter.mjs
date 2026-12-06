import fs from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';

const moduleDir = path.dirname(fileURLToPath(import.meta.url));
const packageRoot = process.env.MOF_IBD_ARTIFACT_TOOL_PACKAGE_ROOT
  ? path.resolve(process.env.MOF_IBD_ARTIFACT_TOOL_PACKAGE_ROOT)
  : path.join(moduleDir, 'node_modules', '@oai', 'artifact-tool');
const packageJson = JSON.parse(await fs.readFile(path.join(packageRoot, 'package.json'), 'utf8'));

export const ARTIFACT_TOOL_VERSION = packageJson.version;
export const { FileBlob, SpreadsheetFile, Workbook } = await import(pathToFileURL(path.join(packageRoot, 'dist', 'artifact_tool.mjs')).href);
