import { initializeQuickView } from './quick-view.js';

const element = id => document.getElementById(id);
const draftStorageKey = 'xiaomi-todo-drafts-v1';
const drafts = loadDrafts();
const orderStorageKey = 'xiaomi-todo-orders-v1';
let orderDrafts;
try { orderDrafts = new Map(JSON.parse(sessionStorage.getItem(orderStorageKey) ?? '[]')); }
catch { orderDrafts = new Map(); }
const bindingStorageKey = 'xiaomi-todo-bindings-v1';
const viewOrderStorageKey = 'xiaomi-followup-order-draft-v1';
let bindingDrafts;
try { bindingDrafts = JSON.parse(sessionStorage.getItem(bindingStorageKey) ?? '[]'); }
catch { bindingDrafts = []; }
if (!Array.isArray(bindingDrafts)) bindingDrafts = [];
let followupOrderDirty = false;
let dragging;
const followupOrderStorageKey = 'xiaomi-followup-order-v1';
let followupOrder;
try {
  const saved = JSON.parse(localStorage.getItem(followupOrderStorageKey) ?? '[]');
  followupOrder = Array.isArray(saved) ? saved.filter(title => typeof title === 'string') : [];
} catch { followupOrder = []; }
try {
  const pendingOrder = JSON.parse(sessionStorage.getItem(viewOrderStorageKey) ?? 'null');
  if (Array.isArray(pendingOrder)) { followupOrder = pendingOrder; followupOrderDirty = true; }
} catch { /* Keep existing browser order as an uncommitted migration preview. */ }
const select = element('day');
const newTaskDate = element('new-task-date');
const newTaskTitle = element('new-task-title');
const personalTaskTitle = element('personal-task-title');
const showQuick = initializeQuickView();
let snapshot;
let activeDate = new URLSearchParams(window.location.search).get('date');
let busy = false;
let requiresRefresh = false;
let draftStorageFailed = false;

function loadDrafts() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(draftStorageKey) ?? '[]');
    return new Map(saved.filter(([date]) => date === 'personal' || /^\d{4}-\d{2}-\d{2}$/u.test(date))
      .map(([date, changes]) => [date, new Map(changes.map(change => [change.key, change]))]));
  } catch {
    return new Map();
  }
}

function storeDrafts() {
  try {
    const saved = [...drafts].map(([date, changes]) => [date, [...changes.values()]]);
    sessionStorage.setItem(draftStorageKey, JSON.stringify(saved));
    sessionStorage.setItem(orderStorageKey, JSON.stringify([...orderDrafts]));
    sessionStorage.setItem(bindingStorageKey, JSON.stringify(bindingDrafts));
    if (followupOrderDirty) sessionStorage.setItem(viewOrderStorageKey, JSON.stringify(followupOrder));
    else sessionStorage.removeItem(viewOrderStorageKey);
    draftStorageFailed = false;
  } catch {
    draftStorageFailed = true;
    status('浏览器无法保存暂存记录，请保持这个标签页打开。', true);
  }
}

function currentDay() {
  return snapshot?.days.find(day => day.date === activeDate);
}

function currentList(date) {
  return (date === 'personal' ? snapshot?.ongoing : snapshot?.days)?.find(list => list.date === date);
}

function displayedRows(day, pending) {
  const additions = [...(pending?.values() ?? [])].filter(change => change.add);
  const rows = [...(day?.rows ?? []), ...additions.map(change => ({ ...change, editable: true }))];
  const order = orderDrafts.get(day?.date);
  if (!order) return rows;
  const positions = new Map(order.keys.map((key, index) => [key, index]));
  return rows.sort((a, b) => (positions.get(a.key) ?? Infinity) - (positions.get(b.key) ?? Infinity));
}

function uncheckedRows() {
  const pending = drafts.get(activeDate);
  return (currentDay()?.rows ?? []).filter(row => {
    const change = pending?.get(row.key);
    return row.editable && !change?.remove && !change?.moveToPersonal && !(change?.checked ?? row.checked);
  });
}

function updateDrafts(date, changes) {
  if (changes.size) drafts.set(date, changes);
  else drafts.delete(date);
  storeDrafts();
  render();
}

function stageRemovals(rows, date = activeDate) {
  if (rows.some(row => row.lineage) && !window.confirm('删除只移除所选条目并解除它的关联；其他副本及勾选保留。若删除持续来源，其日期副本以后独立操作。是否暂存删除？')) return;
  const changes = drafts.get(date) ?? new Map();
  for (const { key, title, checked: before } of rows) {
    const checked = changes.get(key)?.checked ?? before;
    changes.set(key, { key, title, before, checked, remove: true });
  }
  updateDrafts(date, changes);
}

function status(message, problem = false) {
  element('status').textContent = message;
  element('status').classList.toggle('problem', problem);
}

function updateControls() {
  const pending = drafts.get(activeDate);
  const rows = displayedRows(currentDay(), pending).filter(row =>
    !pending?.get(row.key)?.remove && !pending?.get(row.key)?.moveToPersonal);
  const done = rows.filter(row => pending?.get(row.key)?.checked ?? row.checked).length;
  element('count').textContent = rows.length ? done + ' / ' + rows.length + ' 已完成' : '0 项';
  const unchecked = uncheckedRows().length;
  const bulkRemove = element('remove-unchecked');
  bulkRemove.hidden = !currentDay();
  bulkRemove.textContent = unchecked ? '删除未勾选（' + unchecked + '）' : '删除未勾选';
  bulkRemove.disabled = busy || requiresRefresh || !unchecked;
  element('progress').hidden = !rows.length;
  element('progress').max = rows.length || 1;
  element('progress').value = done;
  const allChanges = [...drafts.values()].flatMap(changes => [...changes.values()]);
  const removals = allChanges.filter(change => change.remove && !change.moveKey).length;
  const additions = allChanges.filter(change => change.add && !change.sourceDate).length;
  const moves = allChanges.filter(change => change.moveToPersonal || change.sourceDate).length;
  const renames = allChanges.filter(change => change.renameTo !== undefined).length;
  const checkmarks = allChanges.filter(change => !change.add && !change.remove && !change.moveToPersonal && change.checked !== undefined).length;
  const staged = [];
  if (additions) staged.push(additions + ' 项待新增');
  if (removals) staged.push(removals + ' 项待删除');
  if (moves) staged.push(moves + ' 项待转为持续跟进');
  if (renames) staged.push(renames + ' 项文字修改');
  if (checkmarks) staged.push(checkmarks + ' 项勾选变更');
  if (bindingDrafts.length) staged.push(bindingDrafts.length + ' 项关联待确认保存');
  if (followupOrderDirty) staged.push('持续跟进视图排序');
  if (orderDrafts.size) staged.push(orderDrafts.size + ' 份清单排序');
  element('pending').textContent = drafts.size || orderDrafts.size || bindingDrafts.length || followupOrderDirty ? '已暂存 · ' + staged.join(' · ') : '改动会自动暂存';
  const conflicts = snapshot ? [...drafts].filter(([date, changes]) => {
    const day = currentList(date);
    return [...changes.values()].some(change => {
      if (change.add) {
        const matches = day?.rows.filter(item => item.title === change.title) ?? [];
        return day?.ambiguous || matches.length > 1 ||
          (matches.length === 1 && matches[0].checked !== change.checked);
      }
      const row = day?.rows.find(item => item.editable && item.key === change.key && item.title === change.title);
      if (change.moveToPersonal) {
        const personal = currentList('personal');
        const existing = personal?.rows.filter(item => item.title === change.title) ?? [];
        return day?.ambiguous || personal?.ambiguous ||
          (row ? row.checked || !!existing.length : existing.length !== 1);
      }
      return !row || (change.remove && row.checked !== change.before);
    });
  }) : [];
  const conflict = element('draft-conflict');
  conflict.hidden = !conflicts.length;
  conflict.textContent = conflicts.length
    ? conflicts.map(([date]) => date === 'personal' ? '持续跟进' : date.slice(5).replace('-', '/')).join('、') +
      ' 有已变动的暂存项。取消失效的选择后再提交。'
    : '';
  element('refresh').disabled = busy;
  element('add-task').disabled = busy || requiresRefresh || !snapshot;
  element('add-personal-task').disabled = busy || requiresRefresh || !snapshot;
  personalTaskTitle.disabled = busy;
  newTaskDate.disabled = newTaskTitle.disabled = busy;
  select.disabled = busy;
  for (const option of select.options) {
    const total = drafts.get(option.value)?.size;
    option.text = total ? option.value + ' · ' + total + ' 项暂存' : option.value;
  }
  for (const control of element('recent').querySelectorAll('button')) {
    control.disabled = busy;
    control.dataset.draft = drafts.has(control.dataset.date);
  }
  for (const row of document.querySelectorAll('#todo-view li[data-key]')) {
    const draft = drafts.get(row.dataset.list)?.get(row.dataset.key);
    const removed = draft?.remove === true;
    const moved = draft?.moveToPersonal === true;
    const input = row.querySelector('input');
    const button = row.querySelector('.remove-task');
    const editButton = row.querySelector('.edit-task');
    if (editButton) editButton.disabled = busy || requiresRefresh || removed || moved;
    const grip = row.querySelector('.drag-handle');
    if (grip) { grip.disabled = busy || requiresRefresh || removed || moved; grip.draggable = false; }
    const moveButton = row.querySelector('.move-task');
    row.classList.toggle('pending-removal', removed || moved);
    input.disabled = busy || requiresRefresh || removed || moved || input.dataset.editable !== 'true';
    if (button) {
      const action = draft?.add ? '撤销新增' : removed ? (draft.moveKey ? '撤销转入' : '撤销删除') : '删除';
      button.textContent = action === '删除' ? '×' : '撤销';
      button.dataset.action = action;
      button.setAttribute('aria-label', action + '：' + row.querySelector('label span').textContent);
      button.disabled = busy || requiresRefresh || moved;
    }
    if (moveButton) {
      const action = moved ? '撤销转入' : '转为持续跟进';
      moveButton.textContent = action;
      moveButton.setAttribute('aria-label', action + '：' + row.querySelector('label span').textContent);
      moveButton.disabled = busy || requiresRefresh || removed || input.checked;
    }
  }
  element('undo').hidden = !pending?.size && !orderDrafts.has(activeDate) && !orderDrafts.has('personal');
  element('undo').disabled = busy;
  element('save').disabled = busy || requiresRefresh || (!drafts.size && !orderDrafts.size && !bindingDrafts.length && !followupOrderDirty) || !!conflicts.length;
  element('update-followups').disabled = busy || requiresRefresh || !snapshot ||
    !!currentDay()?.ambiguous || !!currentList('personal')?.ambiguous;
}

function render() {
  const day = currentDay() ?? { date: activeDate, rows: [] };
  const pending = drafts.get(day.date);
  element('day-picker').hidden = false;
  element('actions').hidden = false;
  element('add-task-form').hidden = false;
  element('ongoing').hidden = false;
  element('date-heading').textContent = day.date;
  const [year, month] = snapshot.month.split('-').map(Number);
  const lastDate = new Date(Date.UTC(year, month, 0)).getUTCDate();
  newTaskDate.min = snapshot.month + '-01';
  newTaskDate.max = snapshot.month + '-' + String(lastDate).padStart(2, '0');
  newTaskDate.value = day.date;
  const dates = [...new Set([...snapshot.days.map(({ date }) => date),
    ...[...drafts.keys()].filter(date => date !== 'personal')])].sort().reverse();
  select.replaceChildren(...dates.map(date => new Option(date, date)));
  select.value = activeDate;
  const buttons = dates.slice(0, 7).map(date => {
    const button = document.createElement('button');
    button.type = 'button';
    button.dataset.date = date;
    button.textContent = date.slice(5).replace('-', '/');
    button.setAttribute('aria-pressed', date === activeDate);
    button.addEventListener('click', () => selectDay(date));
    return button;
  });
  element('recent').replaceChildren(...buttons);

  const items = displayedRows(day, pending).map(row => renderTask(row, day));
  element('tasks').replaceChildren(...(items.length ? items : [emptyRow('这一天没有复选框待办。')]));
  renderPersonalTasks();
  updateControls();
}

function emptyRow(message) {
  const item = document.createElement('li');
  item.className = 'empty-list';
  item.textContent = message;
  return item;
}

function renderTask(row, day) {
    const li = document.createElement('li');
    li.dataset.key = row.key;
    li.dataset.list = day.date;
    const label = document.createElement('label');
    const input = document.createElement('input');
    input.type = 'checkbox';
    input.dataset.editable = row.editable;
    const change = drafts.get(day.date)?.get(row.key);
    input.checked = change?.checked ?? row.checked;
    const text = document.createElement('span');
    text.textContent = change?.renameTo ?? row.title;
    const stageCheckmark = () => {
      const link = snapshot.lineage.links.find(item => item.id === row.lineage);
      if (link && !window.confirm('本次勾选将同步：' + link.refs.map(ref => ref.date === 'personal' ? '持续来源' : ref.date).join('、') +
          '。只传播勾选，不修改其他副本文字；是否暂存？')) {
        input.checked = change?.checked ?? row.checked; return;
      }
      const changes = drafts.get(day.date) ?? new Map();
      if (row.add) changes.set(row.key, { ...changes.get(row.key), checked: input.checked });
      else {
        const next = { ...changes.get(row.key), key: row.key, title: row.title, before: row.checked };
        if (input.checked === row.checked) delete next.checked;
        else next.checked = input.checked;
        if (next.renameTo !== undefined || next.checked !== undefined) changes.set(row.key, next);
        else changes.delete(row.key);
      }
      updateDrafts(day.date, changes);
    };
    input.addEventListener('change', stageCheckmark);
    if (row.lineage) {
      const linked = document.createElement('small');
      linked.textContent = ' · 已关联';
      label.title = '提交勾选时同步该持续来源与明确关联的日期副本；改名不改其他副本文字。';
      label.append(linked);
    }
    label.append(input, text);
    if (!row.editable || row.add) {
      const tag = document.createElement('small');
      tag.className = 'task-state';
      tag.textContent = row.add ? '待提交' : day.ambiguous ? '日期重复' : '标题重复';
      label.append(tag);
    }
    li.append(label);
    attachDrag(li, row, day);
    if (row.editable) {
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.className = 'remove-task';
      remove.addEventListener('click', () => {
        if (row.add) {
          const changes = drafts.get(day.date);
          const moved = changes.get(row.key);
          restoreMoveSource(moved);
          changes.delete(row.key);
          updateDrafts(day.date, changes);
          if (activeDate === day.date && !currentDay() && !changes.size) selectDay(snapshot.days[0].date);
          else render();
        } else if (drafts.get(day.date)?.get(row.key)?.moveKey) {
          const targetChanges = drafts.get('personal');
          const key = drafts.get(day.date).get(row.key).moveKey;
          restoreMoveSource(targetChanges?.get(key));
          targetChanges?.delete(key);
          if (!targetChanges?.size) drafts.delete('personal');
          storeDrafts();
          render();
        } else if (drafts.get(day.date)?.get(row.key)?.remove) stageCheckmark();
        else stageRemovals([row], day.date);
      });
      const buttons = document.createElement('div');
      buttons.className = 'task-buttons';
      const edit = document.createElement('button');
      edit.type = 'button';
      edit.className = 'edit-task';
      edit.textContent = '编辑';
      edit.setAttribute('aria-label', '编辑：' + row.title);
      const editor = document.createElement('form');
      editor.className = 'task-editor';
      editor.hidden = true;
      const field = document.createElement('input');
      field.type = 'text';
      field.maxLength = 200;
      field.required = true;
      field.setAttribute('aria-label', '修改待办标题');
      const accept = document.createElement('button');
      accept.type = 'submit';
      accept.textContent = '确定';
      const cancel = document.createElement('button');
      cancel.type = 'button';
      cancel.textContent = '取消';
      const closeEditor = () => { editor.hidden = true; label.hidden = false; buttons.hidden = false; };
      cancel.addEventListener('click', closeEditor);
      field.addEventListener('keydown', event => {
        if (event.key === 'Escape') { event.preventDefault(); closeEditor(); }
      });
      edit.addEventListener('click', () => {
        field.value = drafts.get(day.date)?.get(row.key)?.renameTo ?? row.title;
        label.hidden = true;
        buttons.hidden = true;
        editor.hidden = false;
        field.focus();
        field.select();
      });
      editor.addEventListener('submit', event => {
        event.preventDefault();
        const title = field.value.trim();
        if (!title) return;
        const changes = drafts.get(day.date) ?? new Map();
        const next = { ...changes.get(row.key) };
        if (row.add) next.title = title;
        else {
          Object.assign(next, { key: row.key, title: row.title, before: row.checked });
          if (title === row.title) delete next.renameTo;
          else next.renameTo = title;
        }
        if (next.add || next.renameTo !== undefined || next.checked !== undefined) changes.set(row.key, next);
        else changes.delete(row.key);
        updateDrafts(day.date, changes);
        render();
        status('文字修改已暂存，提交后写入小米。');
      });
      editor.append(field, accept, cancel);
      li.append(editor);
      buttons.append(edit);
      buttons.append(remove);
      li.append(buttons);
    }
    return li;
}

function stageOrder(date, sourceKey, targetKey, after = false) {
  const list = currentList(date);
  const keys = displayedRows(list, drafts.get(date)).map(row => row.key);
  if (!keys.includes(sourceKey) || !keys.includes(targetKey) || sourceKey === targetKey) return;
  keys.splice(keys.indexOf(sourceKey), 1);
  keys.splice(keys.indexOf(targetKey) + Number(after), 0, sourceKey);
  orderDrafts.set(date, { before: orderDrafts.get(date)?.before ?? (list?.rows ?? []).map(row => row.key), keys });
  storeDrafts();
  render();
  status('顺序已暂存，提交后同步到小米。');
}

function reorderFollowups(source, target, after = false) {
  const titles = [...element('personal-tasks').children].map(item => item.dataset.title);
  if (!titles.includes(source) || !titles.includes(target) || source === target) return;
  titles.splice(titles.indexOf(source), 1);
  titles.splice(titles.indexOf(target) + Number(after), 0, source);
  followupOrder = [...titles, ...followupOrder.filter(title => !titles.includes(title))];
  followupOrderDirty = true;
  storeDrafts();
  render();
  status('视图顺序已暂存，提交后存入同一云笔记；其他Web客户端刷新后读取。手机原生列表不受此视图排序控制。');
}

function stageFollowupsForSelectedDate() {
  if (element('update-followups').disabled) return;
  const changes = drafts.get(activeDate) ?? new Map();
  const known = new Set(displayedRows(currentList(activeDate), changes).flatMap(row =>
    [row.title, changes.get(row.key)?.renameTo].filter(Boolean)));
  // Keep explicit deletions and renames respected on repeat clicks.
  for (const change of changes.values()) {
    known.add(change.title);
    if (change.renameTo) known.add(change.renameTo);
  }
  const recurring = new Set(['开会', 'Email', '家居用具']);
  const candidates = [...recurring].map(title => ({ title }));
  for (const list of [snapshot.days[0], currentList('personal')]) {
    const pending = drafts.get(list?.date);
    for (const row of displayedRows(list, pending)) {
      const change = pending?.get(row.key);
      if (change?.remove || change?.moveToPersonal || (change?.checked ?? row.checked)) continue;
      candidates.push({ title: change?.renameTo ?? row.title });
    }
  }
  const positions = new Map([...element('personal-tasks').children].map((item, index) => [item.dataset.title, index]));
  candidates.sort((a, b) => (positions.get(a.title) ?? Infinity) - (positions.get(b.title) ?? Infinity));
  let added = 0;
  for (const { title } of candidates) {
    if (known.has(title)) continue;
    const key = 'add:' + title;
    changes.set(key, { key, title, add: true, checked: false });
    known.add(title);
    added++;
  }
  // Existing same-title entries are suggestions only. Identity is established by explicit confirmation.
  const suggestions = [];
  const personal = currentList('personal');
  for (const source of personal?.rows ?? []) {
    if (!source.editable || drafts.get('personal')?.has(source.key)) continue;
    const targets = currentList(activeDate)?.rows.filter(row => row.title === source.title) ?? [];
    const addition = [...changes.values()].find(change => change.add && change.title === source.title);
    if (targets.length > 1 || targets.some(row => !row.editable)) {
      status('同名副本有歧义，保留原勾选和文字，请先核对重复项。', true); continue;
    }
    const target = targets[0];
    if (target && changes.has(target.key) || !target && !addition) continue;
    if (target?.lineage && target.lineage === source.lineage) continue;
    const binding = {
      source: { date: 'personal', key: source.key, before: source.checked },
      target: target ? { date: activeDate, key: target.key, before: target.checked }
        : { date: activeDate, title: addition.title, add: true },
    };
    if (bindingDrafts.some(item => item.source.key === source.key && item.target.date === activeDate)) continue;
    suggestions.push({ binding, title: source.title, source, target });
  }
  if (suggestions.length && window.confirm('确认关联以下持续来源与所选日期副本？同名仅作候选，确认表示同一事项。\n' +
      suggestions.map(item => item.title + '：持续' + (item.source.checked ? '已完成' : '未完成') +
        ' / 副本' + (item.target ? item.target.checked ? '已完成' : '未完成' : '新增未完成')).join('\n') +
      '\n本次只保存关系，不改现有勾选；以后勾选任一关联项将同步其持续来源及所有明确关联的日期副本。')) {
    bindingDrafts.push(...suggestions.map(item => item.binding));
  }
  if (changes.size) drafts.set(activeDate, changes);
  const list = currentList(activeDate) ?? { date: activeDate, rows: [] };
  const orderedRows = displayedRows(list, changes).slice().sort((a, b) =>
    (positions.get(changes.get(a.key)?.renameTo ?? a.title) ?? Infinity) -
    (positions.get(changes.get(b.key)?.renameTo ?? b.title) ?? Infinity));
  orderDrafts.set(activeDate, { before: orderDrafts.get(activeDate)?.before ?? list.rows.map(row => row.key), keys: orderedRows.map(row => row.key) });
  storeDrafts();
  render();
  status(added ? '已为 ' + activeDate + ' 暂存 ' + added + ' 项缺项及所选日顺序，点“提交全部到小米”保存。'
    : '所选日期没有缺项；已按持续区顺序暂存，点“提交全部到小米”保存。');
}

function restoreMoveSource(change) {
  if (!change?.sourceDate) return;
  const changes = drafts.get(change.sourceDate) ?? new Map();
  if (change.sourceDraft) changes.set(change.sourceKey, change.sourceDraft);
  else changes.delete(change.sourceKey);
  if (changes.size) drafts.set(change.sourceDate, changes);
  else drafts.delete(change.sourceDate);
}

function isLinkedSource(date, key) {
  return snapshot?.lineage?.links.some(link => link.refs.some(ref => ref.date === date && ref.key === key)) ?? false;
}

function stagePersonalMove(source) {
  const list = currentList(source.date);
  const sourceChanges = drafts.get(source.date) ?? new Map();
  const row = displayedRows(list, sourceChanges).find(row => row.key === source.key);
  if (!row?.editable) return;
  if (isLinkedSource(source.date, row.key)) {
    status('该副本已关联持续来源，请直接编辑持续来源；移除日期副本可用删除，不重复转入。现有草稿和关联保持。', true);
    return;
  }
  const change = sourceChanges.get(row.key);
  const title = change?.renameTo ?? row.title;
  if (['开会', 'Email', '家居用具'].includes(title)) {
    element('ongoing').querySelector('.followup-details').open = true;
    element('personal-tasks').querySelectorAll('li').forEach(item => {
      item.classList.toggle('routine-highlight', item.dataset.title === title);
    });
    status('“' + title + '”已是每日例行，当天记录保留，次日自动重新待勾选。');
    return;
  }
  const target = currentList('personal');
  const targetChanges = drafts.get('personal') ?? new Map();
  if (target.ambiguous || displayedRows(target, targetChanges).some(item => (targetChanges.get(item.key)?.renameTo ?? item.title) === title)) {
    status('持续跟进中已有同名事项，请先核对。', true);
    return;
  }
  const checked = change?.checked ?? row.checked;
  const key = 'add:' + title;
  if (row.add) sourceChanges.delete(row.key);
  else sourceChanges.set(row.key, { key: row.key, title: row.title, before: row.checked, remove: true, moveKey: key });
  targetChanges.set(key, { key, title, add: true, checked, sourceDate: source.date, sourceKey: row.key, sourceDraft: change });
  if (sourceChanges.size) drafts.set(source.date, sourceChanges);
  else drafts.delete(source.date);
  drafts.set('personal', targetChanges);
  storeDrafts();
  render();
  element('ongoing').querySelector('.followup-details').open = true;
  status('已暂存到持续跟进，提交后同步。');
}

function attachDrag(item, row, day) {
  if (!row.editable || day.ambiguous) return;
  item.dataset.dragKey = row.key;
  item.dataset.dragList = day.date;
  const grip = document.createElement('button');
  grip.type = 'button';
  grip.className = 'drag-handle';
  grip.textContent = '⠿';
  grip.title = '拖动排序，或拖入持续跟进；也可用上下方向键排序';
  grip.setAttribute('aria-label', '拖动排序：' + row.title);
  grip.draggable = false;
  item.prepend(grip);
  let origin;
  const clear = () => {
    origin = undefined;
    dragging = undefined;
    document.querySelectorAll('.dragging, .drop-before, .drop-after, .drop-active').forEach(node =>
      node.classList.remove('dragging', 'drop-before', 'drop-after', 'drop-active'));
  };
  grip.addEventListener('dragstart', event => event.preventDefault());
  grip.addEventListener('pointerdown', event => {
    if (event.button !== 0 || busy || requiresRefresh || drafts.get(day.date)?.get(row.key)?.remove) return;
    origin = { x: event.clientX, y: event.clientY };
    grip.setPointerCapture(event.pointerId);
  });
  grip.addEventListener('pointermove', event => {
    if (!origin || Math.hypot(event.clientX - origin.x, event.clientY - origin.y) < 5) return;
    dragging = { date: day.date, key: row.key, followup: item.parentElement?.id === 'personal-tasks', title: item.dataset.title };
    document.querySelectorAll('.drop-before, .drop-after, .drop-active').forEach(node =>
      node.classList.remove('drop-before', 'drop-after', 'drop-active'));
    item.classList.add('dragging');
    const hit = document.elementFromPoint(event.clientX, event.clientY);
    const zone = hit?.closest('#ongoing');
    if (dragging.followup) {
      const target = hit?.closest('#personal-tasks > li');
      if (target && target !== item) {
        const bounds = target.getBoundingClientRect();
        target.classList.add(event.clientY > bounds.top + bounds.height / 2 ? 'drop-after' : 'drop-before');
      }
    }
    else if (zone && day.date !== 'personal') zone.classList.add('drop-active');
    else {
      const target = hit?.closest('[data-drag-key]');
      if (target && target.dataset.dragList === day.date && target !== item) {
        const bounds = target.getBoundingClientRect();
        target.classList.add(event.clientY > bounds.top + bounds.height / 2 ? 'drop-after' : 'drop-before');
      }
    }
    if (event.clientY < 60) window.scrollBy(0, -20);
    else if (event.clientY > window.innerHeight - 60) window.scrollBy(0, 20);
  });
  grip.addEventListener('pointerup', event => {
    const source = dragging;
    const hit = document.elementFromPoint(event.clientX, event.clientY);
    clear();
    if (!source) return;
    if (source.followup) {
      const target = hit?.closest('#personal-tasks > li');
      if (target) {
        const bounds = target.getBoundingClientRect();
        reorderFollowups(source.title, target.dataset.title, event.clientY > bounds.top + bounds.height / 2);
      }
    }
    else if (hit?.closest('#ongoing') && source.date !== 'personal') stagePersonalMove(source);
    else {
      const target = hit?.closest('[data-drag-key]');
      if (target && target.dataset.dragList === source.date) {
        const bounds = target.getBoundingClientRect();
        stageOrder(source.date, source.key, target.dataset.dragKey, event.clientY > bounds.top + bounds.height / 2);
      }
    }
  });
  grip.addEventListener('pointercancel', clear);
  grip.addEventListener('keydown', event => {
    if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return;
    event.preventDefault();
    if (item.parentElement?.id === 'personal-tasks') {
      const siblings = [...item.parentElement.children];
      const next = siblings[siblings.indexOf(item) + (event.key === 'ArrowUp' ? -1 : 1)];
      if (next) reorderFollowups(item.dataset.title, next.dataset.title, event.key === 'ArrowDown');
      element('personal-tasks').querySelectorAll('li').forEach(node => {
        if (node.dataset.title === item.dataset.title) node.querySelector('.drag-handle')?.focus();
      });
      return;
    }
    const rows = displayedRows(currentList(day.date), drafts.get(day.date));
    const next = rows[rows.findIndex(item => item.key === row.key) + (event.key === 'ArrowUp' ? -1 : 1)];
    if (next) {
      stageOrder(day.date, row.key, next.key, event.key === 'ArrowDown');
      document.querySelectorAll('.drag-handle').forEach(node => {
        if (node.getAttribute('aria-label') === '拖动排序：' + row.title) node.focus();
      });
    }
  });
}


function renderPersonalTasks() {
  const latest = snapshot.days[0];
  const pending = drafts.get(latest?.date);
  const recurring = new Set(['开会', 'Email', '家居用具']);
  const selected = currentDay();
  const list = currentList('personal');
  const personalPending = drafts.get('personal');
  const personalRows = displayedRows(list, personalPending).filter(row => !personalPending?.get(row.key)?.remove);
  const ongoingTitles = new Set(personalRows.map(row => personalPending?.get(row.key)?.renameTo ?? row.title));
  const createRow = (row, source, badge) => {
    const item = renderTask(row, source);
    item.dataset.title = drafts.get(source.date)?.get(row.key)?.renameTo ?? row.title;
    const grip = item.querySelector('.drag-handle');
    if (grip) grip.title = '拖动调整持续跟进顺序，或用上下方向键；顺序先在本机暂存，提交后保存到云笔记';
    return item;
  };
  const routines = [...recurring].flatMap(title => {
    const row = selected?.rows.find(row => row.title === title);
    return row && !drafts.get(selected.date)?.get(row.key)?.remove
      ? [createRow(row, selected, '每日 · ' + selected.date.slice(5).replace('-', '/'))] : [];
  });
  element('routine-followups').replaceChildren();
  const followups = displayedRows(latest, pending).filter(row => {
    const change = pending?.get(row.key);
    return !(change?.checked ?? row.checked) && !change?.remove && !change?.moveToPersonal &&
      !recurring.has(row.title) && !ongoingTitles.has(change?.renameTo ?? row.title);
  }).map(row => createRow(row, latest, latest.date.slice(5).replace('-', '/')));
  element('auto-followups').replaceChildren();
  const open = personalRows.filter(row => !(personalPending?.get(row.key)?.checked ?? row.checked) || row.add)
    .map(row => createRow(row, list, row.add ? '待提交' : '持续'));
  const completed = personalRows.filter(row => (personalPending?.get(row.key)?.checked ?? row.checked) && !row.add)
    .map(row => createRow(row, list, '持续'));
  const routineTitles = new Set(routines.map(item => item.dataset.title));
  const all = [...routines, ...followups, ...open.filter(item => !routineTitles.has(item.dataset.title))];
  element('followup-count').textContent = all.length + ' 项';
  const positions = new Map(followupOrder.map((title, index) => [title, index]));
  all.sort((a, b) => (positions.get(a.dataset.title) ?? Infinity) - (positions.get(b.dataset.title) ?? Infinity));
  element('personal-tasks').replaceChildren(...all);
  element('personal-completed').hidden = !completed.length;
  element('personal-completed').querySelector('summary').textContent = '已完成（' + completed.length + '）';
  element('personal-completed-tasks').replaceChildren(...completed);
  element('update-followups').textContent = '补齐所选日期（' + activeDate.slice(5).replace('-', '/') + '）';
}

function selectDay(date) {
  if (date === activeDate) return;
  activeDate = date;
  const url = new URL(window.location.href);
  url.searchParams.set('date', date);
  window.history.replaceState(null, '', url);
  render();
}

function showView() {
  const query = new URLSearchParams(window.location.search);
  const quick = query.get('view') === 'quick-notes';
  const current = element(quick ? 'quick-link' : 'todos-link');
  const other = element(quick ? 'todos-link' : 'quick-link');
  current.setAttribute('aria-current', 'page');
  other.removeAttribute('aria-current');
  element('todo-view').hidden = quick;
  element('quick-view').hidden = !quick;
  if (quick) {
    showQuick();
  } else if (!busy && !snapshot) {
    activeDate = query.get('date');
    void synchronize();
  } else if (snapshot && query.has('date') && query.get('date') !== activeDate) {
    const selected = query.get('date');
    if (snapshot.days.some(day => day.date === selected) || drafts.has(selected)) {
      activeDate = selected;
      render();
    }
  }
}

async function request(batch) {
  const headers = { 'X-Local-Todo': '1' };
  const options = { headers, cache: 'no-store' };
  if (batch) {
    headers['Content-Type'] = 'application/json';
    options.method = 'POST';
    options.body = JSON.stringify(batch);
  }
  const result = await fetch('/api/todos', options);
  const body = await result.json();
  if (!result.ok) throw new Error(body.error);
  return body;
}

async function synchronize(batch) {
  busy = true;
  status(batch ? '正在核对并提交所有暂存改动…' : '正在读取小米笔记…');
  updateControls();
  try {
    snapshot = await request(batch);
    requiresRefresh = false;
    if (batch) {
      drafts.clear();
      orderDrafts.clear();
      bindingDrafts = [];
      followupOrderDirty = false;
      storeDrafts();
    }
    if (!followupOrderDirty) {
      if (snapshot.stateStored) followupOrder = [...snapshot.lineage.order];
      else if (followupOrder.length) { followupOrderDirty = true; storeDrafts(); }
    }
    if (!currentDay() && !drafts.has(activeDate)) activeDate = snapshot.days[0].date;
    const time = new Date(snapshot.readAt).toLocaleTimeString('zh-CN', { hour12: false });
    element('source').textContent = snapshot.title + ' · 回读于 ' + time;
    render();
    status(batch ? (snapshot.outcome === 'verified' ? '已提交全部暂存改动，并从小米回读确认。' : '小米已经是所选状态。') : '');
  } catch (error) {
    requiresRefresh = true;
    if (!snapshot) element('source').textContent = '月度笔记暂未读到';
    status((error.message || '连接失败。') + (batch ? ' 暂存仍在。' : ''), true);
  } finally {
    busy = false;
    updateControls();
  }
}

select.addEventListener('change', () => selectDay(select.value));
element('cancel-bindings').addEventListener('click', () => { bindingDrafts = []; storeDrafts(); render(); status('已取消待保存的关联，勾选和文字未变。'); });
element('update-followups').addEventListener('click', stageFollowupsForSelectedDate);
element('add-task-form').addEventListener('submit', event => {
  event.preventDefault();
  if (element('add-task').disabled) return;
  const date = newTaskDate.value;
  const title = newTaskTitle.value.trim();
  if (!title) {
    status('请填写待办标题。', true);
    return;
  }
  const sameDay = snapshot.days.find(day => day.date === date);
  const changes = drafts.get(date) ?? new Map();
  if (sameDay?.ambiguous || sameDay?.rows.some(row => row.title === title) ||
      [...changes.values()].some(change => change.title === title)) {
    status('当天已有同名待办，或日期段重复。请先核对。', true);
    return;
  }
  const key = 'add:' + title;
  changes.set(key, { key, title, add: true, checked: false });
  updateDrafts(date, changes);
  newTaskTitle.value = '';
  if (activeDate === date) render();
  else selectDay(date);
  status('已暂存新增待办。');
  newTaskTitle.focus();
});
element('personal-task-form').addEventListener('submit', event => {
  event.preventDefault();
  if (element('add-personal-task').disabled) return;
  const title = personalTaskTitle.value.trim();
  if (!title) return;
  const list = currentList('personal');
  const changes = drafts.get('personal') ?? new Map();
  const key = 'add:' + title;
  if (list.ambiguous || list.rows.some(row => row.title === title) || changes.has(key)) {
    status('已有同名持续跟进，或小米上的个人清单重复。请先核对。', true);
    return;
  }
  changes.set(key, { key, title, add: true, checked: false });
  updateDrafts('personal', changes);
  personalTaskTitle.value = '';
  renderPersonalTasks();
  updateControls();
  status('已暂存持续跟进。');
  personalTaskTitle.focus();
});
element('remove-unchecked').addEventListener('click', () => {
  if (!element('remove-unchecked').disabled) stageRemovals(uncheckedRows());
});
element('refresh').addEventListener('click', () => {
  storeDrafts();
  window.location.reload();
});
element('undo').addEventListener('click', () => {
  const personalChanges = drafts.get('personal');
  for (const [key, change] of personalChanges ?? []) {
    if (change.sourceDate === activeDate) personalChanges.delete(key);
  }
  if (!personalChanges?.size) drafts.delete('personal');
  drafts.delete(activeDate);
  orderDrafts.delete(activeDate);
  orderDrafts.delete('personal');
  storeDrafts();
  if (currentDay()) render();
  else selectDay(snapshot.days[0].date);
});
element('save').addEventListener('click', () => {
  if (element('save').disabled) return;
  // Restored session drafts can predate a new link. Reject the original UI remove+add transfer before serialization.
  if ([...drafts.values()].some(changes => [...changes.values()].some(change => change.add && change.sourceDate &&
      isLinkedSource(change.sourceDate, change.sourceKey)))) {
    status('暂存的转入操作已涉及关联副本，请撤销该转入后核对持续来源。草稿和关联保持，未提交。', true);
    return;
  }
  const batch = [...drafts].map(([date, changes]) => ({
    date,
    changes: [...changes.values()].map(({ key, title, before, add, remove, checked, moveToPersonal, renameTo }) => {
      if (add) return { title, add, checked };
      if (moveToPersonal) return { key, title, before, moveToPersonal };
      if (renameTo !== undefined) return { key, title, before, renameTo, checked };
      return remove ? { key, title, before, remove } : { key, title, before, checked };
    }),
  }));
  const orders = [...orderDrafts].map(([date, order]) => ({
    date, before: order.before,
    titles: displayedRows(currentList(date) ?? { date, rows: [] }, drafts.get(date))
      .filter(row => !drafts.get(date)?.get(row.key)?.remove && !drafts.get(date)?.get(row.key)?.moveToPersonal)
      .map(row => drafts.get(date)?.get(row.key)?.renameTo ?? row.title),
  }));
  void synchronize({ days: batch.filter(item => item.date !== 'personal'),
    ongoing: batch.filter(item => item.date === 'personal'), orders,
    bindings: bindingDrafts, lineageBefore: snapshot.lineage,
    linkedBefore: [...snapshot.days, ...snapshot.ongoing].flatMap(group => group.rows.map(row =>
      ({ date: group.date, key: row.key, checked: row.checked }))),
    ...(followupOrderDirty ? { followupOrder } : {}) });
});
window.addEventListener('beforeunload', event => {
  if (!draftStorageFailed || !drafts.size && !orderDrafts.size && !bindingDrafts.length && !followupOrderDirty) return;
  event.preventDefault();
  event.returnValue = '';
});
for (const [id, view] of [['todos-link', null], ['quick-link', 'quick-notes']]) {
  element(id).addEventListener('click', event => {
    if (event.button || event.ctrlKey || event.altKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    const url = new URL(window.location.href);
    if (view) url.searchParams.set('view', view);
    else url.searchParams.delete('view');
    if (url.href !== window.location.href) window.history.pushState(null, '', url);
    showView();
  });
}
window.addEventListener('popstate', showView);
showView();
