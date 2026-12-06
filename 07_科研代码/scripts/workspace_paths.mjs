import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const PROJECT_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');

export async function createDatedRunDir(taskName) {
  if (!taskName || taskName.includes('..') || path.isAbsolute(taskName) || taskName.includes('/') || taskName.includes('\\')) {
    throw new Error('taskName must be one safe path segment');
  }
  const now = new Date();
  const day = [now.getFullYear(), String(now.getMonth() + 1).padStart(2, '0'), String(now.getDate()).padStart(2, '0')].join('-');
  const stamp = [now.getHours(), now.getMinutes(), now.getSeconds(), now.getMilliseconds()]
    .map((value, index) => String(value).padStart(index === 3 ? 3 : 2, '0')).join('');
  const output = path.join(PROJECT_ROOT, '.tmp', 'runs', day, `${taskName}_${stamp}`);
  await fs.mkdir(path.dirname(output), { recursive: true });
  await fs.mkdir(output, { recursive: false });
  return output.replaceAll('\\', '/');
}
