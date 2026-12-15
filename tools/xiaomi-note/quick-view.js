const element = id => document.getElementById(id);
const draftKey = 'xiaomi-quick-note-draft-v1';
const editKey = 'xiaomi-quick-note-edit-v1';

export function initializeQuickView() {
  const input = element('quick-input');
  const editor = element('quick-text');
  const save = element('quick-save');
  const saveEdit = element('quick-save-edit');
  const undo = element('quick-undo-edit');
  const refresh = element('quick-refresh');
  const source = element('quick-source');
  const status = element('quick-status');
  const editStatus = element('quick-edit-status');
  let snapshot;
  let editDraft;
  let busy = false;
  let requiresRefresh = false;

  try {
    input.value = sessionStorage.getItem(draftKey) ?? '';
    const previous = JSON.parse(sessionStorage.getItem(editKey) ?? 'null');
    if (typeof previous?.text === 'string' && typeof previous.revision === 'string') editDraft = previous;
  } catch {
    // The editors still work if browser storage is unavailable.
  }

  function feedback(target, message, problem = false) {
    target.textContent = message;
    target.classList.toggle('problem', problem);
  }

  function saveDraft(key, value, target) {
    try {
      if (value) sessionStorage.setItem(key, value);
      else sessionStorage.removeItem(key);
    } catch {
      if (value) feedback(target, '浏览器无法保存草稿，请保持页面打开。', true);
    }
  }

  function updateControls() {
    const conflict = !!(editDraft && snapshot && editDraft.revision !== snapshot.revision);
    const latest = element('quick-latest');
    latest.hidden = !conflict;
    if (conflict) element('quick-latest-text').textContent = snapshot.text;
    else latest.open = false;

    save.disabled = busy || requiresRefresh || !snapshot || !!editDraft || !input.value.trim();
    saveEdit.disabled = busy || requiresRefresh || !snapshot?.editable || !editDraft || conflict;
    refresh.disabled = busy;
    undo.hidden = !editDraft;
    undo.disabled = busy;
    input.readOnly = busy;
    editor.readOnly = busy || !snapshot?.editable;
  }

  async function sync(mode) {
    if (busy) return;
    busy = true;
    const target = mode === 'replace' ? editStatus : status;
    const submit = !!mode;
    feedback(target, submit ? '正在保存并回读…' : '正在读取小米笔记…');
    updateControls();
    try {
      const options = { headers: { 'X-Local-Todo': '1' }, cache: 'no-store' };
      if (submit) {
        options.method = 'POST';
        options.headers['Content-Type'] = 'application/json';
        options.body = JSON.stringify(mode === 'replace'
          ? { mode, text: editDraft.text, revision: editDraft.revision }
          : { mode, text: input.value, revision: snapshot.revision });
      }
      const response = await fetch('/api/quick-notes', options);
      const result = await response.json();
      if (!response.ok) throw new Error(result.error);

      snapshot = result;
      requiresRefresh = false;
      source.textContent = '小米笔记 · 回读于 ' + new Date(result.readAt).toLocaleTimeString('zh-CN', { hour12: false });
      if (mode === 'append') {
        input.value = '';
        saveDraft(draftKey, '', status);
      }
      if (mode === 'replace' || editDraft?.text === snapshot.text) {
        editDraft = null;
        saveDraft(editKey, '', editStatus);
      }
      editor.value = editDraft?.text ?? snapshot.text;
      feedback(target, submit ? '已保存到小米，并回读确认。' : '');
      if (editDraft && editDraft.revision !== snapshot.revision) {
        feedback(editStatus, '小米正文已有更新。当前修改仍在草稿中，可先查看最新正文。', true);
      } else if (!snapshot.editable) {
        feedback(editStatus, '有附件或特殊格式，可在小米笔记中修改正文。');
      }
    } catch (error) {
      requiresRefresh = true;
      if (!snapshot) source.textContent = '暂时无法读取小米笔记';
      feedback(target, error.message || '请先刷新核对。', true);
    } finally {
      busy = false;
      updateControls();
    }
  }

  input.addEventListener('input', () => {
    saveDraft(draftKey, input.value, status);
    updateControls();
  });
  editor.addEventListener('input', () => {
    if (editor.value === snapshot.text) editDraft = null;
    else editDraft = { text: editor.value, revision: editDraft?.revision ?? snapshot.revision };
    if (!editDraft || editDraft.revision === snapshot.revision) feedback(editStatus, '');
    saveDraft(editKey, editDraft && JSON.stringify(editDraft), editStatus);
    updateControls();
  });
  undo.addEventListener('click', () => {
    editDraft = null;
    editor.value = snapshot?.text ?? '';
    feedback(editStatus, '');
    saveDraft(editKey, '', editStatus);
    updateControls();
  });
  save.addEventListener('click', () => {
    if (!save.disabled) void sync('append');
  });
  saveEdit.addEventListener('click', () => {
    if (!saveEdit.disabled) void sync('replace');
  });
  refresh.addEventListener('click', () => { void sync(); });
  updateControls();

  return () => {
    if (!snapshot) void sync();
  };
}
