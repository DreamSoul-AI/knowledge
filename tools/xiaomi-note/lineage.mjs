// Metadata stays in the same cloud note; unknown versions never silently reset.
const prefix = '<!-- xiaomi-note-state:';
const marker = /<!-- xiaomi-note-state:([^]*?)-->/gu;
export const emptyState = () => ({ version: 1, links: [], order: [] });
const fail = message => { throw Object.assign(new Error(message), { status: 409 }); };
const key = value => typeof value === 'string' && /^[a-f0-9]{64}$/u.test(value);
export function readState(content) {
  const matches = [...content.matchAll(marker)];
  if (!content.includes(prefix)) return emptyState();
  if (matches.length !== 1 || content.split(prefix).length !== 2) fail('关联元数据重复或损坏，请先核对原笔记。');
  let state;
  try { state = JSON.parse(Buffer.from(matches[0][1].trim(), 'base64').toString('utf8')); }
  catch { fail('关联元数据无法解析，请先核对原笔记。'); }
  if (!state || state.version !== 1 || !Array.isArray(state.links) || state.links.length > 1000 ||
      !Array.isArray(state.order) || state.order.length > 500 ||
      state.order.some(title => typeof title !== 'string' || !title.trim() || title.length > 200 || /[\u0000-\u001f]/u.test(title)) ||
      new Set(state.order).size !== state.order.length) fail('关联元数据版本或格式不支持。');
  const ids = new Set(), refs = new Set();
  for (const link of state.links) {
    if (!link || typeof link.id !== 'string' || !/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/u.test(link.id) || ids.has(link.id) ||
        !Array.isArray(link.refs) || link.refs.length < 2 || link.refs.length > 32 ||
        link.refs.filter(ref => ref?.date === 'personal').length !== 1) fail('关联身份无效。');
    ids.add(link.id);
    const dates = new Set();
    for (const ref of link.refs) {
      if (!ref || !key(ref.key) || typeof ref.date !== 'string' ||
          ref.date !== 'personal' && !/^\d{4}-\d{2}-\d{2}$/u.test(ref.date) || dates.has(ref.date) ||
          refs.has(ref.date + ':' + ref.key)) fail('关联身份重复或格式错误。');
      dates.add(ref.date); refs.add(ref.date + ':' + ref.key);
    }
  }
  return state;
}
export function writeState(content, state) {
  // Validate the serialized form through the same strict reader used on cloud readback.
  const comment = prefix + Buffer.from(JSON.stringify(state)).toString('base64') + ' -->';
  readState(comment);
  if (content.includes(prefix)) return content.replace(marker, comment);
  return content + (/\r?\n$/u.test(content) ? '' : (content.match(/\r\n|\r|\n/u)?.[0] ?? '\n')) + comment;
}
export function findLink(state, date, key) {
  return state.links.find(link => link.refs.some(ref => ref.date === date && ref.key === key));
}
