import { initializeQuickView } from './quick-view.js';

const element = id => document.getElementById(id);
const draftStorageKey = 'xiaomi-todo-drafts-v1';
const drafts = loadDrafts();
const select = element('day');
const newTaskDate = element('new-task-date');
const newTaskTitle = element('new-task-title');
const showQuick = initializeQuickView();
let snapshot;
let activeDate = new URLSearchParams(window.location.search).get('date');
let busy = false;
let requiresRefresh = false;

function loadDrafts() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(draftStorageKey) ?? '[]');
    return new Map(saved.map(([date, changes]) => [date, new Map(changes.map(change => [change.key, change]))]));
  } catch {
    return new Map();
  }
}

function storeDrafts() {
  try {
    const saved = [...drafts].map(([date, changes]) => [date, [...changes.values()]]);
    sessionStorage.setItem(draftStorageKey, JSON.stringify(saved));
  } catch {
    status('浏览器无法保存暂存记录，请保持这个标签页打开。', true);
  }
}

function currentDay() {
  return snapshot?.days.find(day => day.date === activeDate);
}

function displayedRows(day, pending) {
  const additions = [...(pending?.values() ?? [])].filter(change => change.add);
  return [...(day?.rows ?? []), ...additions.map(change => ({ ...change, editable: true }))];
}

function uncheckedRows() {
  const pending = drafts.get(activeDate);
  return (currentDay()?.rows ?? []).filter(row => {
    const change = pending?.get(row.key);
    return row.editable && !change?.remove && !(change?.checked ?? row.checked);
  });
}

function updateDrafts(date, changes) {
  if (changes.size) drafts.set(date, changes);
  else drafts.delete(date);
  storeDrafts();
  updateControls();
}

function stageRemovals(rows) {
  const changes = drafts.get(activeDate) ?? new Map();
  for (const { key, title, checked: before } of rows) {
    const checked = changes.get(key)?.checked ?? before;
    changes.set(key, { key, title, before, checked, remove: true });
  }
  updateDrafts(activeDate, changes);
}

function status(message, problem = false) {
  element('status').textContent = message;
  element('status').classList.toggle('problem', problem);
}

function updateControls() {
  const pending = drafts.get(activeDate);
  const rows = displayedRows(currentDay(), pending).filter(row => !pending?.get(row.key)?.remove);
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
  const removals = allChanges.filter(change => change.remove).length;
  const additions = allChanges.filter(change => change.add).length;
  const checkmarks = allChanges.length - removals - additions;
  const staged = [];
  if (additions) staged.push(additions + ' 项待新增');
  if (removals) staged.push(removals + ' 项待删除');
  if (checkmarks) staged.push(checkmarks + ' 项勾选变更');
  element('pending').textContent = drafts.size
    ? '已暂存 ' + drafts.size + ' 天：' + staged.join(' · ')
    : '各日期的改动会自动暂存';
  const conflicts = snapshot ? [...drafts].filter(([date, changes]) => {
    const day = snapshot.days.find(item => item.date === date);
    return [...changes.values()].some(change => {
      if (change.add) {
        const matches = day?.rows.filter(item => item.title === change.title) ?? [];
        return day?.ambiguous || matches.length > 1 ||
          (matches.length === 1 && matches[0].checked !== change.checked);
      }
      const row = day?.rows.find(item => item.editable && item.key === change.key && item.title === change.title);
      return !row || (change.remove && row.checked !== change.before);
    });
  }) : [];
  const conflict = element('draft-conflict');
  conflict.hidden = !conflicts.length;
  conflict.textContent = conflicts.length
    ? conflicts.map(([date]) => date.slice(5).replace('-', '/')).join('、') +
      ' 的暂存与小米最新状态冲突。切到对应日期，撤销失效变更后重新选择。'
    : '';
  element('refresh').disabled = busy;
  element('add-task').disabled = busy || requiresRefresh || !snapshot;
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
  for (const row of element('tasks').querySelectorAll('li[data-key]')) {
    const draft = pending?.get(row.dataset.key);
    const removed = draft?.remove === true;
    const input = row.querySelector('input');
    const button = row.querySelector('button');
    row.classList.toggle('pending-removal', removed);
    input.disabled = busy || requiresRefresh || removed || input.dataset.editable !== 'true';
    if (button) {
      const action = draft?.add ? '撤销新增' : removed ? '撤销删除' : '删除';
      button.textContent = action;
      button.setAttribute('aria-label', action + '：' + row.querySelector('label span').textContent);
      button.disabled = busy || requiresRefresh;
    }
  }
  element('undo').hidden = !pending?.size;
  element('undo').disabled = busy;
  element('save').disabled = busy || requiresRefresh || !drafts.size || !!conflicts.length;
}

function render() {
  const day = currentDay() ?? { date: activeDate, rows: [] };
  const pending = drafts.get(day.date);
  element('day-picker').hidden = false;
  element('actions').hidden = false;
  element('add-task-form').hidden = false;
  element('date-heading').textContent = day.date;
  const [year, month] = snapshot.month.split('-').map(Number);
  const lastDate = new Date(Date.UTC(year, month, 0)).getUTCDate();
  newTaskDate.min = snapshot.month + '-01';
  newTaskDate.max = snapshot.month + '-' + String(lastDate).padStart(2, '0');
  newTaskDate.value = day.date;
  const dates = [...new Set([...snapshot.days.map(({ date }) => date), ...drafts.keys()])].sort().reverse();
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

  const items = displayedRows(day, pending).map(row => {
    const li = document.createElement('li');
    li.dataset.key = row.key;
    const label = document.createElement('label');
    const input = document.createElement('input');
    input.type = 'checkbox';
    input.dataset.editable = row.editable;
    const change = pending?.get(row.key);
    input.checked = change?.checked ?? row.checked;
    const text = document.createElement('span');
    text.textContent = row.title;
    const stageCheckmark = () => {
      const changes = drafts.get(day.date) ?? new Map();
      if (row.add) changes.set(row.key, { ...changes.get(row.key), checked: input.checked });
      else if (input.checked === row.checked) changes.delete(row.key);
      else changes.set(row.key, { key: row.key, title: row.title, before: row.checked, checked: input.checked });
      updateDrafts(day.date, changes);
    };
    input.addEventListener('change', stageCheckmark);
    label.append(input, text);
    if (!row.editable || row.add) {
      const tag = document.createElement('small');
      tag.textContent = row.add ? '待新增' : day.ambiguous ? '日期重复' : '标题重复';
      label.append(tag);
    }
    li.append(label);
    if (row.editable) {
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.className = 'remove-task';
      remove.addEventListener('click', () => {
        if (row.add) {
          const changes = drafts.get(day.date);
          changes.delete(row.key);
          updateDrafts(day.date, changes);
          if (!currentDay() && !changes.size) selectDay(snapshot.days[0].date);
          else render();
        } else if (drafts.get(day.date)?.get(row.key)?.remove) stageCheckmark();
        else stageRemovals([row]);
      });
      li.append(remove);
    }
    return li;
  });
  if (!items.length) {
    const empty = document.createElement('li');
    empty.textContent = '这一天没有复选框待办。';
    items.push(empty);
  }
  element('tasks').replaceChildren(...items);
  updateControls();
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
    options.body = JSON.stringify({ days: batch });
  }
  const result = await fetch('/api/todos', options);
  const body = await result.json();
  if (!result.ok) throw new Error(body.error);
  return body;
}

async function synchronize(batch) {
  busy = true;
  status(batch ? '正在核对并提交所有暂存日期…' : '正在读取小米笔记…');
  updateControls();
  try {
    snapshot = await request(batch);
    requiresRefresh = false;
    if (batch) {
      drafts.clear();
      storeDrafts();
    }
    if (!currentDay() && !drafts.has(activeDate)) activeDate = snapshot.days[0].date;
    const time = new Date(snapshot.readAt).toLocaleTimeString('zh-CN', { hour12: false });
    element('source').textContent = snapshot.title + ' · 回读于 ' + time;
    render();
    status(batch ? (snapshot.outcome === 'verified' ? '已提交 ' + batch.length + ' 天的变更，并从小米回读确认。' : '小米已经是所选状态。') : '');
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
element('remove-unchecked').addEventListener('click', () => {
  if (!element('remove-unchecked').disabled) stageRemovals(uncheckedRows());
});
element('refresh').addEventListener('click', () => { void synchronize(); });
element('undo').addEventListener('click', () => {
  drafts.delete(activeDate);
  storeDrafts();
  if (currentDay()) render();
  else selectDay(snapshot.days[0].date);
});
element('save').addEventListener('click', () => {
  if (element('save').disabled) return;
  const batch = [...drafts].map(([date, changes]) => ({
    date,
    changes: [...changes.values()].map(({ key, title, before, add, remove, checked }) => {
      if (add) return { title, add, checked };
      return remove ? { key, title, before, remove } : { key, title, before, checked };
    }),
  }));
  void synchronize(batch);
});
window.addEventListener('beforeunload', event => {
  if (!drafts.size) return;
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
