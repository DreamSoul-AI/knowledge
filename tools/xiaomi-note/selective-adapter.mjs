import { randomUUID } from 'node:crypto';
import { inspectSchedule } from './note.mjs';
import { findLink, writeState } from './lineage.mjs';
const canonical = title => title.normalize('NFKC').trim().replace(/\s+/gu, ' ').toLowerCase();
const fail = message => { throw new Error(message); };
const iso = date => date.slice(-4) + '-' + date.slice(0, 2) + '-' + date.slice(3, 5);
// This augments the existing selective executor; its lock, pending recovery, before/readback checks remain its owner.
export function prepareWithOngoing({ content, input, record, prepare, xmlToMarkdown, autoOngoing = false }) {
  if (!input || typeof input.today !== 'string' || !/^\d{2}\/\d{2}\/\d{4}$/u.test(input.today) ||
      !Array.isArray(input.items) || !Array.isArray(input.complete)) fail('需要原有 today/items/complete 计划合同。');
  if (typeof autoOngoing !== 'boolean') fail('持续来源策略必须明确为布尔值。');
  const month = iso(input.today).slice(0, 7), before = inspectSchedule(content, month, xmlToMarkdown);
  const sourceParts = before.sections.get('personal') ?? [];
  if (sourceParts.length > 1) fail('持续来源分区重复，未生成写入。');
  const sources = sourceParts[0] ?? [];
  const unique = row => sources.filter(item => item.title === row.title).length === 1;
  const sourceRead = sources.map(row => ({ key: row.key, title: row.title, checked: row.checked, editable: unique(row) }));
  const selected = input.ongoingSelections === undefined ? [] : input.ongoingSelections;
  if (!Array.isArray(selected) || selected.length > 100 || new Set(selected.map(item => item?.key)).size !== selected.length)
    fail('持续来源选择无效或重复。');
  const completions = new Set();
  for (const item of input.complete ?? []) {
    const parts = before.sections.get(iso(item.date)) ?? [];
    const rows = parts.flat().filter(row => canonical(row.title) === canonical(item.title));
    if (parts.length > 1 || rows.length > 1) fail('完成来源不唯一。');
    const link = rows[0] && findLink(before.state, iso(item.date), rows[0].key);
    if (link) completions.add(link.id);
  }
  const requested = [...selected];
  if (autoOngoing) for (const row of sources) {
    const link = findLink(before.state, 'personal', row.key);
    if (!row.checked && !completions.has(link?.id) && !requested.some(item => item.key === row.key))
      requested.push({ key: row.key, before: row.checked });
  }
  const augmented = structuredClone(input); augmented.items = [...input.items];
  const selectedRows = [];
  for (const request of requested) {
    const matches = sources.filter(row => row.key === request?.key);
    if (matches.length !== 1 || !unique(matches[0]) || typeof request.before !== 'boolean' || matches[0].checked !== request.before)
      fail('持续来源已变化或不唯一，请重新读取来源。');
    const row = matches[0];
    const link = findLink(before.state, 'personal', row.key);
    if (row.checked || completions.has(link?.id)) continue;
    const key = 'ongoing:' + (link?.id ?? row.key);
    const existing = augmented.items.filter(item => canonical(item.title) === canonical(row.title));
    if (existing.length && (existing.length !== 1 || existing[0].key !== key || existing[0].kind !== 'personal'))
      fail('显式计划与持续来源同名但身份未确认：' + row.title);
    if (!existing.length) augmented.items.push({ kind: 'personal', title: row.title, key,
      evidence: '本轮完整读取独立持续分区；明确接续策略/来源选择，原始行身份=' + row.key + '，before=false' });
    selectedRows.push(row);
  }
  // Existing policy remains authoritative: work/reading routing, daily routines, complete evidence and no resurrection record.
  const result = prepare(content, augmented, record);
  let after = inspectSchedule(result.body, month, xmlToMarkdown);
  const state = structuredClone(before.state), bindingCandidates = [];
  for (const id of completions) {
    const link = state.links.find(item => item.id === id);
    for (const ref of link.refs) {
      const parts = after.sections.get(ref.date) ?? [];
      const rows = parts.flat().filter(row => row.key === ref.key);
      if (parts.length !== 1 || rows.length !== 1 || parts[0].filter(row => row.title === rows[0].title).length !== 1)
        fail('已关联完成事项已改名、删除或存在歧义，请核对后再生成计划。');
      if (!rows[0].checked) after.lines[rows[0].index] = rows[0].change(true);
    }
  }
  result.body = after.lines.join('');
  after = inspectSchedule(result.body, month, xmlToMarkdown);
  for (const source of selectedRows) {
    const parts = after.sections.get(iso(input.today)) ?? [];
    const targets = parts.flat().filter(row => row.title === source.title);
    if (parts.length > 1 || targets.length > 1) fail('目标日期副本不唯一。');
    if (!targets.length) continue; // Existing record intentionally suppresses resurrecting a deleted/renamed item.
    const target = targets[0], sourceRef = { date: 'personal', key: source.key }, targetRef = { date: iso(input.today), key: target.key };
    let link = findLink(state, 'personal', source.key);
    const occupied = findLink(state, targetRef.date, targetRef.key);
    if (!result.added.includes(source.title)) {
      if (!link || occupied !== link) bindingCandidates.push({ source: { ...sourceRef, before: source.checked },
        target: { ...targetRef, before: target.checked }, title: source.title });
      continue;
    }
    if (occupied && occupied !== link) fail('目标副本已关联其他来源。');
    if (!link) { link = { id: randomUUID(), refs: [sourceRef] }; state.links.push(link); }
    if (!link.refs.some(ref => ref.date === targetRef.date && ref.key === targetRef.key)) {
      if (link.refs.some(ref => ref.date === targetRef.date)) fail('当前日期已关联其他副本，请先确认。');
      link.refs.push(targetRef);
    }
    // The newly established stable lineage also guards later same-day source renames against resurrection.
    const stableKey = 'ongoing:' + link.id;
    if (!result.record.keys.includes(stableKey)) result.record.keys.push(stableKey);
  }
  if (JSON.stringify(state) !== JSON.stringify(before.state)) result.body = writeState(result.body, state);
  return { ...result, ongoingSources: sourceRead, bindingCandidates,
    ongoingPolicy: autoOngoing ? 'configured-auto-unfinished' : 'explicit-selections-only' };
}
