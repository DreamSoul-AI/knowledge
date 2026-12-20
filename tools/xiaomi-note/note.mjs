import { createHash } from 'node:crypto';
import { isDeepStrictEqual } from 'node:util';

const dateLine = /^<text(?: [^>]+)?>(\d{2})\/(\d{2})\/(\d{4})<\/text>$/u;
const checkbox = /^(<input\s+[^>]*?)(\s*\/>)(.*)$/u;
const checkedAttr = /(\s+checked=")(true|false)(")/gu;
const digest = value => createHash('sha256').update(value).digest('hex');
const personalHeading = '<text>个人待办（持续）</text>';
const legacyWorkHeading = '<text>工作待办（持续）</text>';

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
    rename(title) {
      const escaped = title.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
      return match[1] + match[2] + escaped;
    },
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
  let personalIndex;
  let rows;
  let personal = false;
  for (let index = 0; index < lines.length; index += 2) {
    const heading = dateLine.exec(lines[index]);
    if (lines[index] === legacyWorkHeading) {
      // Previously synced work sections stay intact and end any preceding editable list.
      rows = undefined;
      continue;
    }
    if (lines[index] === personalHeading || heading) {
      personal = !heading;
      const date = personal ? 'personal' : heading[3] + '-' + heading[1] + '-' + heading[2];
      if (personal) personalIndex = index;
      else headings.push({ date, index });
      rows = personal || date.startsWith(month + '-') ? [] : undefined;
      if (rows) {
        if (!sections.has(date)) sections.set(date, []);
        sections.get(date).push(rows);
      }
      continue;
    }
    if (!rows) continue;
    const row = parseCheckbox(lines[index], xmlToMarkdown);
    if (row) rows.push({ ...row, index });
    else if (personal && lines[index].trim()) rows = undefined;
  }
  return { lines, sections, headings, personalIndex };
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
  const ordered = insertions.sort((first, second) => first.index - second.index ||
    Number(second.date === 'personal') - Number(first.date === 'personal') ||
    first.date.localeCompare(second.date));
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
    if (!parsed.headings.some(({ date }) => date.startsWith(month + '-'))) {
      throw new PageError(502, '找不到月度笔记的日期段，请核对笔记格式。');
    }
    return { note, ...parsed };
  }

  function view({ sections }) {
    const list = (date, parts = []) => {
      const rows = parts.flat();
      const counts = new Map();
      for (const row of rows) counts.set(row.title, (counts.get(row.title) ?? 0) + 1);
      return {
        date,
        ambiguous: parts.length > 1,
        rows: rows.map(({ key, title, checked }) => ({
          key, title, checked, editable: parts.length === 1 && counts.get(title) === 1,
        })),
      };
    };
    const days = [...sections].filter(([date]) => date !== 'personal')
      .sort(([a], [b]) => b.localeCompare(a)).map(([date, parts]) => list(date, parts));
    return { title, month, days, ongoing: [list('personal', sections.get('personal'))], readAt: new Date().toISOString() };
  }

  async function save({ days = [], ongoing = [], orders = [] } = {}) {
    if (!Array.isArray(days) || !Array.isArray(ongoing) || !Array.isArray(orders) || days.length > 31 || ongoing.length > 1 ||
        !days.length && !ongoing.length && !orders.length || ongoing.some(group => group?.date !== 'personal')) {
      throw new PageError(400, '请选择日期和要提交的变更。');
    }
    if (!Array.isArray(orders) || orders.length > 32 || new Set(orders.map(order => order?.date)).size !== orders.length ||
        orders.some(order => !order || order.date !== 'personal' && !validDate(order.date, month) ||
          !Array.isArray(order.before) || !Array.isArray(order.titles) || order.titles.length > 100 ||
          order.before.some(key => typeof key !== 'string' || !/^[a-f0-9]{64}$/u.test(key)) ||
          order.titles.some(title => typeof title !== 'string' || !title.trim()) ||
          new Set(order.before).size !== order.before.length || new Set(order.titles).size !== order.titles.length)) {
      throw new PageError(400, '排序数据格式不正确。');
    }
    if (days.some(day => !validDate(day?.date, month))) throw new PageError(400, '待办日期不正确。');
    const batch = [...days, ...ongoing];
    const moves = [];
    const dates = new Set();
    for (const day of batch) {
      if (dates.has(day.date) || !Array.isArray(day.changes) || !day.changes.length || day.changes.length > 100) {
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
        if (change?.renameTo !== undefined && (typeof change.renameTo !== 'string' ||
            !change.renameTo.trim() || change.renameTo !== change.renameTo.trim() ||
            change.renameTo.length > 200 || /[\u0000-\u001f]/u.test(change.renameTo))) {
          throw new PageError(400, '请填写不超过 200 字的单行标题。');
        }
        const validAction = change?.renameTo !== undefined
          ? change.remove === undefined && change.moveToPersonal === undefined &&
            (change.checked === undefined || typeof change.checked === 'boolean')
          : change?.moveToPersonal === true
          ? day.date !== 'personal' && change.before === false && change.checked === undefined && change.remove === undefined
          : change?.remove === true
          ? change.checked === undefined
          : change?.remove === undefined && typeof change?.checked === 'boolean' && change.before !== change.checked;
        if (!validAction || typeof change.title !== 'string' || !/^[a-f0-9]{64}$/u.test(change.key) ||
            typeof change.before !== 'boolean' || titles.has(change.title)) {
          throw new PageError(400, '待办变更格式不正确。');
        }
        titles.add(change.title);
        if (change.moveToPersonal) moves.push({ date: day.date, change });
      }
    }
    const latest = await read();
    for (const order of orders) {
      const parts = latest.sections.get(order.date) ?? [];
      const rows = parts[0] ?? [];
      if (parts.length > 1 || rows.some(row => rows.filter(other => other.title === row.title).length > 1) ||
          !isDeepStrictEqual(rows.map(row => row.key), order.before) &&
          !isDeepStrictEqual(rows.map(row => row.title), order.titles)) {
        throw new PageError(409, '清单已发生变化，请刷新后重新排序。');
      }
    }
    let changed = 0;
    const insertions = [];
    const personal = batch.find(({ date }) => date === 'personal');
    const personalTitles = new Set(personal?.changes.map(change => change.title));
    const moved = [];
    for (const { date, change } of moves) {
      const source = latest.sections.get(date) ?? [];
      const destination = latest.sections.get('personal') ?? [];
      const matches = source[0]?.filter(row => row.title === change.title) ?? [];
      const existing = destination[0]?.filter(row => row.title === change.title) ?? [];
      const [row] = matches;
      const target = date + ' 的「' + change.title + '」';
      if (source.length !== 1 || destination.length > 1 || personalTitles.has(change.title)) {
        throw new PageError(409, target + ' 无法转入个人待办，请检查重复日期或标题。');
      }
      if (!row && existing.length === 1) continue;
      if (matches.length !== 1 || row.key !== change.key || row.checked || existing.length) {
        throw new PageError(409, target + ' 或目标清单已变化，请刷新后核对。');
      }
      personalTitles.add(change.title);
      moved.push({ add: true, title: change.title, checked: false });
      latest.lines[row.index] = '';
      if (row.index + 1 < latest.lines.length) latest.lines[row.index + 1] = '';
    }
    if (moved.length) {
      if (personal) batch[batch.indexOf(personal)] = { ...personal, changes: [...personal.changes, ...moved] };
      else batch.push({ date: 'personal', changes: moved });
    }
    for (const day of batch) {
      const parts = latest.sections.get(day.date) ?? [];
      if (parts.length > 1 || (!parts.length && day.changes.some(change => !change.add))) {
        throw new PageError(409, day.date + ' 的日期段已变动，请刷新后核对。');
      }
      const currentRows = parts[0] ?? [];
      const additions = [];
      for (const change of day.changes) {
        if (change.moveToPersonal) continue;
        const matches = currentRows.filter(row => row.title === change.title);
        const [row] = matches;
        const target = (day.date === 'personal' ? '个人待办' : day.date) +
          ' 的「' + change.title + '」';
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
        if (change.renameTo !== undefined) {
          if (row.checked !== change.before) throw new PageError(409, target + ' 的状态已变化，请刷新后修改。');
          if (currentRows.some(other => other.key !== row.key && other.title === change.renameTo) ||
              day.changes.some(other => other !== change &&
                (other.renameTo === change.renameTo || other.add && other.title === change.renameTo))) {
            throw new PageError(409, '已有同名事项，请修改标题。');
          }
          let nextLine = row.rename(change.renameTo);
          if (change.checked !== undefined && change.checked !== row.checked) {
            nextLine = row.change(change.checked).slice(0, row.change(change.checked).indexOf('/>') + 2) +
              nextLine.slice(nextLine.indexOf('/>') + 2);
          }
          latest.lines[row.index] = nextLine;
          if (nextLine !== row.rename(row.title) || change.checked !== undefined && change.checked !== row.checked) changed++;
          continue;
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
        if (day.date === 'personal') {
          const headingIndex = latest.personalIndex;
          insertions.push({ date: day.date,
            index: headingIndex === undefined ? latest.headings[0].index : (currentRows.at(-1)?.index ?? headingIndex) + 2,
            rows: headingIndex === undefined ? [personalHeading, ...additions] : additions });
          continue;
        }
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
    let expected = insertNewRows(latest, insertions);
    for (const order of orders) {
      const sorted = parse(expected, month, xmlToMarkdown);
      const parts = sorted.sections.get(order.date) ?? [];
      const rows = parts[0] ?? [];
      const byTitle = new Map(rows.map(row => [row.title, row]));
      if (parts.length > 1 || byTitle.size !== rows.length || rows.length !== order.titles.length ||
          order.titles.some(title => !byTitle.has(title))) {
        throw new PageError(409, '排序条目与最新清单不一致，请刷新核对。');
      }
      const originalLines = order.titles.map(title => sorted.lines[byTitle.get(title).index]);
      rows.forEach((row, index) => { sorted.lines[row.index] = originalLines[index]; });
      expected = sorted.lines.join('');
    }
    if (expected === latest.note.content) return { ...view(latest), outcome: 'already-current' };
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
