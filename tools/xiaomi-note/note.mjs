import { readState, writeState, findLink } from './lineage.mjs';
import { randomUUID, createHash } from 'node:crypto';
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

// Synchronous inspection for the existing external daily executor adapter. No cloud access or selection.
export function inspectSchedule(content, month, xmlToMarkdown) {
  const parsed = parse(content, month, xmlToMarkdown);
  return { ...parsed, state: readState(content) };
}

export function createNotebook({ cloud, month, title, xmlToMarkdown }) {
  async function read() {
    const note = await cloud.read();
    const parsed = parse(note.content, month, xmlToMarkdown);
    if (!parsed.headings.some(({ date }) => date.startsWith(month + '-'))) {
      throw new PageError(502, '找不到月度笔记的日期段，请核对笔记格式。');
    }
    let state;
    try { state = readState(note.content); }
    catch (error) { throw new PageError(409, error.message); }
    return { note, ...parsed, state };
  }

  function view({ sections, state, note }) {
    const list = (date, parts = []) => {
      const rows = parts.flat();
      const counts = new Map();
      for (const row of rows) counts.set(row.title, (counts.get(row.title) ?? 0) + 1);
      return {
        date,
        ambiguous: parts.length > 1,
        rows: rows.map(({ key, title, checked }) => ({
          key, title, checked, lineage: findLink(state, date, key)?.id, editable: parts.length === 1 && counts.get(title) === 1,
        })),
      };
    };
    const days = [...sections].filter(([date]) => date !== 'personal')
      .sort(([a], [b]) => b.localeCompare(a)).map(([date, parts]) => list(date, parts));
    return { title, month, stateStored: note.content.includes('<!-- xiaomi-note-state:'), lineage: state, days, ongoing: [list('personal', sections.get('personal'))], readAt: new Date().toISOString() };
  }

  async function save({ days = [], ongoing = [], orders = [], bindings = [], lineageBefore, linkedBefore = [], sourceGuards = [], followupOrder } = {}) {
    // Never mutate caller drafts while expanding a linked transaction.
    days = structuredClone(days); ongoing = structuredClone(ongoing);
    if (!Array.isArray(sourceGuards) || sourceGuards.length > 200 || !Array.isArray(bindings) || bindings.length > 100 || !Array.isArray(linkedBefore) || linkedBefore.length > 3200 ||
        followupOrder !== undefined && (!Array.isArray(followupOrder) || followupOrder.length > 500 ||
          new Set(followupOrder).size !== followupOrder.length ||
          followupOrder.some(title => typeof title !== 'string' || !title.trim() || title.length > 200 || /[\u0000-\u001f]/u.test(title)))) {
      throw new PageError(400, '关联或视图排序格式不正确。');
    }
    if (!Array.isArray(days) || !Array.isArray(ongoing) || !Array.isArray(orders) || days.length > 31 || ongoing.length > 1 ||
        !days.length && !ongoing.length && !orders.length && !bindings.length && followupOrder === undefined || ongoing.some(group => group?.date !== 'personal')) {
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
    const state = structuredClone(latest.state);
    const stateWrite = bindings.length || followupOrder !== undefined;
    const resolve = ref => {
      if (!ref || typeof ref.key !== 'string' || typeof ref.date !== 'string') throw new PageError(400, '关联引用不正确。');
      const parts = latest.sections.get(ref.date) ?? [];
      const matches = parts.flat().filter(row => row.key === ref.key);
      if (parts.length !== 1 || matches.length !== 1 || parts[0].filter(row => row.title === matches[0].title).length !== 1)
        throw new PageError(409, '关联事项已改名、删除或存在歧义，请重新确认关联。');
      return matches[0];
    };
    for (const guard of sourceGuards) {
      if (typeof guard?.before !== 'boolean' || resolve(guard).checked !== guard.before)
        throw new PageError(409, '延续来源状态已变化，请重新生成预览。');
    }
    for (const group of batch) for (const change of group.changes) {
      if (change.moveToPersonal && findLink(state, group.date, change.key))
        throw new PageError(409, '该副本已关联持续来源，请直接编辑持续来源；移除日期副本可用删除，不重复转入。');
    }
    const linkedActions = batch.flatMap(group => group.changes.map(change => ({ date: group.date, change })))
      .filter(({ date, change }) => !change.add && change.checked !== undefined && !change.remove &&
        findLink(state, date, change.key));
    if ((lineageBefore !== undefined || stateWrite || linkedActions.length) && !isDeepStrictEqual(lineageBefore, latest.state))
      throw new PageError(409, '关联或排序已在其他客户端变化，请刷新。');
    const desired = new Map();
    for (const { date, change } of linkedActions) {
      const link = findLink(state, date, change.key);
      if (desired.has(link.id) && desired.get(link.id) !== change.checked)
        throw new PageError(409, '同一关联事项的勾选决定相互冲突。');
      desired.set(link.id, change.checked);
      for (const ref of link.refs) {
        const row = resolve(ref);
        const before = linkedBefore.filter(item => item?.date === ref.date && item.key === ref.key);
        if (before.length !== 1 || before[0].checked !== row.checked)
          throw new PageError(409, '关联事项状态已变化，请刷新后重试。');
        let group = batch.find(item => item.date === ref.date);
        const existing = group?.changes.find(item => item.key === ref.key);
        if (existing && (existing.remove || existing.moveToPersonal ||
            existing.checked !== undefined && existing.checked !== change.checked))
          throw new PageError(409, '关联变更与当前暂存操作冲突。');
        if (existing) existing.checked = change.checked;
        else if (row.checked !== change.checked) {
          if (!group) { group = { date: ref.date, changes: [] }; batch.push(group); }
          group.changes.push({ key: row.key, title: row.title, before: row.checked, checked: change.checked });
        }
      }
    }
    // Confirm existing identities before any XML edit. An add target is resolved only after this transaction.
    for (const binding of bindings) {
      if (binding?.source?.date !== 'personal' || !validDate(binding?.target?.date, month) ||
          binding.target.date === binding.source.date) throw new PageError(400, '仅可关联持续来源与本月指定日期。');
      const source = resolve(binding.source);
      if (source.checked !== binding.source.before) throw new PageError(409, '持续来源状态已变化。');
      if (binding.target.add === true) {
        const additions = batch.find(group => group.date === binding.target.date)?.changes
          .filter(change => change.add && change.title === binding.target.title) ?? [];
        if (additions.length !== 1 || (latest.sections.get(binding.target.date) ?? []).flat()
          .some(row => row.title === binding.target.title)) throw new PageError(409, '待关联新副本已变化。');
      } else if (resolve(binding.target).checked !== binding.target.before) throw new PageError(409, '日期副本状态已变化。');
    }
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
    // Retarget only explicit renames/removals; never infer identity from a changed external title.
    const after = parse(expected, month, xmlToMarkdown);
    for (const group of batch) for (const change of group.changes) {
      const link = findLink(state, group.date, change.key);
      if (!link) continue;
      if (change.remove || change.moveToPersonal) {
        link.refs = link.refs.filter(ref => !(ref.date === group.date && ref.key === change.key));
      } else if (change.renameTo !== undefined) {
        const rows = (after.sections.get(group.date) ?? []).flat().filter(row => row.title === change.renameTo);
        if (rows.length !== 1) throw new PageError(409, '无法确认改名后的关联身份。');
        link.refs.find(ref => ref.date === group.date && ref.key === change.key).key = rows[0].key;
      }
    }
    state.links = state.links.filter(link => link.refs.length > 1 && link.refs.some(ref => ref.date === 'personal'));
    for (const binding of bindings) {
      const sourceChange = batch.find(group => group.date === 'personal')?.changes.find(change => change.key === binding.source.key);
      if (sourceChange?.remove || sourceChange?.moveToPersonal) throw new PageError(409, '来源正在移除，不能同时关联。');
      const sourceRows = (after.sections.get('personal') ?? []).flat().filter(row =>
        sourceChange?.renameTo !== undefined ? row.title === sourceChange.renameTo : row.key === binding.source.key);
      const targetChange = batch.find(group => group.date === binding.target.date)?.changes.find(change => change.key === binding.target.key);
      const targetRows = (after.sections.get(binding.target.date) ?? []).flat().filter(row => binding.target.add
        ? row.title === binding.target.title : targetChange?.renameTo !== undefined
          ? row.title === targetChange.renameTo : row.key === binding.target.key);
      if (sourceRows.length !== 1 || targetRows.length !== 1) throw new PageError(409, '关联对象不唯一或已删除。');
      const source = { date: 'personal', key: sourceRows[0].key };
      const target = { date: binding.target.date, key: targetRows[0].key };
      let link = findLink(state, source.date, source.key);
      const occupied = findLink(state, target.date, target.key);
      if (occupied && occupied !== link) throw new PageError(409, '副本已关联其他来源。');
      if (!link) { link = { id: randomUUID(), refs: [source] }; state.links.push(link); }
      if (!link.refs.some(ref => ref.date === target.date && ref.key === target.key)) {
        if (link.refs.some(ref => ref.date === target.date)) throw new PageError(409, '同一天已有关联副本。');
        link.refs.push(target);
      }
    }
    if (followupOrder !== undefined) state.order = followupOrder;
    if (!isDeepStrictEqual(state, latest.state)) expected = writeState(expected, state);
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
