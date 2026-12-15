import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { readFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { openCloud } from './cloud.mjs';
import { createNotebook } from './note.mjs';
import { createQuickNotes, quickNoteTitle } from './quick-notes.mjs';
import { startPage } from './server.mjs';

const packageDir = new URL('node_modules/micloud-cli/', import.meta.url);
const cliMode = process.argv[2] === '--micloud';
const configFile = process.env.XIAOMI_NOTES_CONFIG
  ? pathToFileURL(resolve(process.env.XIAOMI_NOTES_CONFIG))
  : new URL('config.local.json', import.meta.url);
const noteId = value => typeof value === 'string' && /^\d+$/u.test(value);

async function loadConfig() {
  try {
    const config = JSON.parse(await readFile(configFile, 'utf8'));
    if (!config || typeof config !== 'object' || Array.isArray(config)) throw new Error('配置必须是 JSON 对象。');
    return config;
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
    if (cliMode) return {};
    throw new Error('请从 config.example.json 复制 config.local.json，并填入你的小米笔记 ID。');
  }
}

try {
  const config = await loadConfig();
  if (config.cacheDir) {
    process.env.MICLOUD_CACHE_DIR = resolve(dirname(fileURLToPath(configFile)), config.cacheDir);
  }

  const { xmlToMarkdown, noteFor } = await openCloud(packageDir);
  if (cliMode) {
    const cli = fileURLToPath(new URL('dist/cli.js', packageDir));
    const child = spawn(process.execPath, [cli, ...process.argv.slice(3)], { stdio: 'inherit' });
    const [exitCode] = await once(child, 'exit');
    process.exitCode = exitCode ?? 1;
  } else {
    const { schedule = {}, quickNoteId, port = 43163 } = config;
    if (!schedule || !noteId(schedule.id) || typeof schedule.title !== 'string' ||
        !schedule.title.trim() || !/^\d{4}-(?:0[1-9]|1[0-2])$/u.test(schedule.month)) {
      throw new Error('请核对 schedule.id、schedule.title 和 YYYY-MM 格式的 schedule.month。');
    }
    if (quickNoteId !== undefined && quickNoteId !== '' &&
        (!noteId(quickNoteId) || quickNoteId === schedule.id)) {
      throw new Error('quickNoteId 应为独立「随手记」笔记的 ID。');
    }
    if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error('port 应为 1 到 65535 的整数。');

    const notebook = createNotebook({
      cloud: noteFor(schedule.id, schedule.title),
      xmlToMarkdown,
      month: schedule.month,
      title: schedule.title,
    });
    const quickNotes = quickNoteId
      ? createQuickNotes({ cloud: noteFor(quickNoteId, quickNoteTitle), xmlToMarkdown })
      : null;

    const server = startPage({ notebook, quickNotes, port });
    await once(server, 'listening');
    console.log('小米 Note 已启动 http://127.0.0.1:' + port + '/');
  }
} catch (error) {
  if (error.code === 'ERR_MODULE_NOT_FOUND' || error.code === 'ENOENT') {
    console.error('启动失败。请在工具目录执行 npm ci 后重试。');
  } else if (error.code === 'EADDRINUSE') {
    console.error('本机端口正在使用。请调整配置中的 port，或打开已经启动的网页。');
  } else {
    console.error(error.message);
  }
  process.exitCode = 1;
}
