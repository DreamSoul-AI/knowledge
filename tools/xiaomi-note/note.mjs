import { createHash } from 'node:crypto';
import { isDeepStrictEqual } from 'node:util';

const dateLine = /^<text(?: [^>]+)?>(\d{2})\/(\d{2})\/(\d{4})<\/text>$/u;
const checkbox = /^(<input\s+[^>]*?)(\s*\/>)(.*)$/u;
const checkedAttr = /(\s+checked=")(true|false)(")/gu;
const digest = value => createHash('sha256').update(value).digest('hex');

export class PageError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function parseCheckbox(line, xmlToMarkdown) {
  const match = checkbox.exec(line);
  if (!match || !/(?:^|\s)type="checkbox"(?=\s|$)/u.test(match[1])) return null;
  const attributes = [...match[1].matchAll(checkedAttr)];
  if (attributes.length > 1 || (/\schecked\s*=/u.test(match[1]) && !attributes.length)) return null;
  const title = xmlToMarkdown(line).match(/^[ \t]*- \[[ x]\][ \t]+([^\r\n]+)$/u)?.[1];
  if (!title) return null;
  return {
    title,
    checked: attributes[0]?.[2] === 'true',
    key: digest(match[1].replace(checkedAttr, '') + match[2] + match[3]),
    change(checked) {
      const opening = attributes.length
        ? match[1].replace(checkedAttr, (_, start, __, end) => start + String(checked) + end)
        : match[1] + ' checked="true"';
      return opening + match[2] + match[3];
    },
  };
}

function parse(content, month, xmlToMarkdown) {
  // Capturing the separators preserves every existing line ending on writeback.
  const lines = content.split(/(\r\n|\n|\r)/u);
  const sections = new Map();
  const headings = [];
  let rows;
  for (let index = 0; index < lines.length; index += 2) {
    const heading = dateLine.exec(lines[index]);
    if (heading) {
      const date = heading[3] + '-' + heading[1] + '-' + heading[2];
      headings.push({ date, index });
      rows = date.startsWith(month + '-') ? [] : undefined;
      if (rows) {
        if (!sections.has(date)) sections.set(date, []);
        sections.get(date).push(rows);
      }
      continue;
    }
    if (!rows) continue;
    const row = parseCheckbox(lines[index], xmlToMarkdown);
    if (row) rows.push({ ...row, index });
  }
  return { lines, sections, headings };
}

function validDate(value, month) {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/u.test(value) || !value.startsWith(month + '-')) return false;
  const date = new Date(value + 'T00:00:00Z');
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
}

function newCheckbox({ title, checked }) {
  const escaped = title.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
  return '<input type="checkbox" indent="0" level="3"' + (checked ? ' checked="true"' : '') + ' />' + escaped;
}

function insertNewRows(latest, insertions) {
  const { lines } = latest;
  const eol = latest.note.content.match(/\r\n|\r|\n/u)?.[0] ?? '\n';
  let result = '';
  let offset = 0;
  const ordered = insertions.sort((first, second) => first.index - second.index || first.date.localeCompare(second.date));
  for (const { index, rows } of ordered) {
    result += lines.slice(offset, index).join('');
    if (result && !/[\r\n]$/u.test(result)) result += eol;
    result += rows.join(eol);
    if (index < lines.length) result += eol;
    offset = index;
  }
  return result + lines.slice(offset).join('');
}

export function createNotebook({ cloud, month, title, xmlToMarkdown }) {
  async function read() {
    const note = await cloud.read();
    const parsed = parse(note.content, month, xmlToMarkdown);
    if (!parsed.sections.size) throw new PageError(502, '找不到月度笔记的日期段，请核对笔记格式。');
    return { note, ...parsed };
  }

  function view({ sections }) {
    const days = [...sections].sort(([a], [b]) => b.localeCompare(a)).map(([date, parts]) => {
      const rows = parts.flat();
      const counts = new Map();
      for (const row of rows) counts.set(row.title, (counts.get(row.title) ?? 0) + 1);
      return {
        date,
        ambiguous: parts.length !== 1,
        rows: rows.map(({ key, title, checked }) => ({
          key, title, checked, editable: parts.length === 1 && counts.get(title) === 1,
        })),
      };
    });
    return { title, month, days, readAt: new Date().toISOString() };
  }

  async function save({ days: batch } = {}) {
    if (!Array.isArray(batch) || !batch.length || batch.length > 31) {
      throw new PageError(400, '请选择日期和要提交的变更。');
    }
    const dates = new Set();
    for (const day of batch) {
      if (!validDate(day?.date, month) ||
          dates.has(day.date) || !Array.isArray(day.changes) || !day.changes.length || day.changes.length > 100) {
        throw new PageError(400, '待办日期或变更数量不正确。');
      }
      dates.add(day.date);
      const titles = new Set();
      for (const change of day.changes) {
        if (change?.add === true) {
          if (typeof change.title !== 'string' || !change.title || change.title.length > 200 ||
              change.title !== change.title.trim() || /[\u0000-\u001f]/u.test(change.title) ||
              typeof change.checked !== 'boolean' || change.remove !== undefined || titles.has(change.title)) {
            throw new PageError(400, '请填写不超过 200 字的单行待办，且当天标题不可重复。');
          }
          titles.add(change.title);
          continue;
        }
        const validAction = change?.remove === true
          ? change.checked === undefined
          : change?.remove === undefined && typeof change?.checked === 'boolean' && change.before !== change.checked;
        if (!validAction || typeof change.title !== 'string' || !/^[a-f0-9]{64}$/u.test(change.key) ||
            typeof change.before !== 'boolean' || titles.has(change.title)) {
          throw new PageError(400, '待办变更格式不正确。');
        }
        titles.add(change.title);
      }
    }
    const latest = await read();
    let changed = 0;
    const insertions = [];
    for (const day of batch) {
      const parts = latest.sections.get(day.date) ?? [];
      if (parts.length > 1 || (!parts.length && day.changes.some(change => !change.add))) {
        throw new PageError(409, day.date + ' 的日期段已变动，请刷新后核对。');
      }
      const currentRows = parts[0] ?? [];
      const additions = [];
      for (const change of day.changes) {
        const matches = currentRows.filter(row => row.title === change.title);
        const [row] = matches;
        const target = day.date + ' 的「' + change.title + '」';
        if (change.add) {
          if (matches.length === 1 && row.checked === change.checked) continue;
          if (matches.length) throw new PageError(409, target + ' 已存在，请刷新后核对。');
          additions.push(newCheckbox(change));
          changed++;
          continue;
        }
        if (matches.length !== 1 || row.key !== change.key) {
          throw new PageError(409, target + ' 已改动或出现重名，请刷新后核对。');
        }
        if (!change.remove && row.checked === change.checked) continue;
        if (row.checked !== change.before) throw new PageError(409, target + ' 的勾选状态已变化，请刷新后核对。');
        if (change.remove) {
          latest.lines[row.index] = '';
          if (row.index + 1 < latest.lines.length) latest.lines[row.index + 1] = '';
        } else {
          latest.lines[row.index] = row.change(change.checked);
        }
        changed++;
      }
      if (additions.length) {
        const heading = latest.headings.find(item => item.date === day.date);
        if (heading) {
          insertions.push({ date: day.date, index: (currentRows.at(-1)?.index ?? heading.index) + 2, rows: additions });
        } else {
          const next = latest.headings.find(item => item.date > day.date);
          const last = latest.headings.at(-1);
          const lastTask = latest.sections.get(last.date)?.at(-1)?.at(-1);
          const [year, monthOfDate, dateOfMonth] = day.date.split('-');
          const headingText = '<text>' + monthOfDate + '/' + dateOfMonth + '/' + year + '</text>';
          insertions.push({ date: day.date, index: next?.index ?? (lastTask?.index ?? last.index) + 2,
            rows: [headingText, ...additions] });
        }
      }
    }
    if (!changed) return { ...view(latest), outcome: 'already-current' };
    const expected = insertNewRows(latest, insertions);
    // One attempt. After a transport error, the readback is the authoritative result.
    let acknowledged = false;
    let actual;
    try {
      acknowledged = await cloud.write(latest.note, expected);
    } catch {
      // The server may have received the request even when its response was lost.
    }
    try {
      actual = await read();
    } catch {
      throw new PageError(502, '提交结果暂无法回读。请先刷新核对，避免重复提交。');
    }
    if (actual.note.content !== expected || !isDeepStrictEqual(cloud.preserved(actual.note), cloud.preserved(latest.note))) {
      throw new PageError(409, acknowledged
        ? '小米已响应，但回读与提交内容不一致。请刷新核对当前状态。'
        : '未能确认写入结果。请刷新核对当前状态。');
    }
    return { ...view(actual), outcome: 'verified' };
  }

  return { load: async () => view(await read()), save };
}
