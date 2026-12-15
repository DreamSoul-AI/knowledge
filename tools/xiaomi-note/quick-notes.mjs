import { createHash } from 'node:crypto';
import { isDeepStrictEqual } from 'node:util';
import { PageError } from './note.mjs';

export const quickNoteTitle = '随手记';
const revisionOf = content => createHash('sha256').update(content).digest('hex');
const paragraph = /^<text(?: [^>]+)?>(.*)<\/text>$/u;
const media = /<(?:img|sound|video|audio|file|attachment)\b/iu;
const lineBreak = /\r\n|\r|\n/u;
const xmlEntities = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: '\u00a0' };
const timeFormat = new Intl.DateTimeFormat('sv-SE', {
  timeZone: 'Asia/Shanghai',
  year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit',
});

function textElement(line) {
  const escaped = line.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
  return '<text>' + escaped + '</text>';
}

function editableRows(note) {
  if (note.setting?.data?.length || note.files?.length || media.test(note.content)) return null;
  const rows = [];
  for (const raw of note.content.split(lineBreak)) {
    const match = paragraph.exec(raw);
    if (raw && !match) return null;
    const plain = (match?.[1] ?? '').replace(/<[^>]*>/gu, '').replace(
      /&(amp|lt|gt|quot|apos|nbsp|#x[\da-fA-F]+|#\d+);/gu,
      (entity, name) => {
        if (name[0] !== '#') return xmlEntities[name];
        const value = name[1] === 'x' ? Number.parseInt(name.slice(2), 16) : Number(name.slice(1));
        return value <= 0x10ffff ? String.fromCodePoint(value) : entity;
      },
    );
    if (lineBreak.test(plain)) return null;
    rows.push({ plain, raw });
  }
  return rows;
}

function replaceText(text, rows, eol) {
  // Reuse the original markup for matching lines, including recurring blank or identical lines.
  const originals = new Map();
  for (const { plain, raw } of [...rows].reverse()) {
    const alternatives = originals.get(plain) ?? [];
    alternatives.push(raw);
    originals.set(plain, alternatives);
  }
  return text.split('\n').map(line => originals.get(line)?.pop() ?? textElement(line)).join(eol);
}

export function createQuickNotes({ cloud, xmlToMarkdown, now = () => new Date() }) {
  function view(note) {
    const editable = editableRows(note);
    return {
      title: quickNoteTitle,
      text: editable ? editable.map(row => row.plain).join('\n') : xmlToMarkdown(note.content),
      editable: editable !== null,
      revision: revisionOf(note.content),
      readAt: new Date().toISOString(),
    };
  }

  return {
    async load() {
      return view(await cloud.read());
    },
    async save({ text, revision, mode = 'append' } = {}) {
      if (typeof text !== 'string' ||
          /[\u0000-\u0008\u000b\u000c\u000e-\u001f]/u.test(text) ||
          !/^[a-f0-9]{64}$/u.test(revision)) {
        throw new PageError(400, '随手记正文或版本格式不正确。');
      }
      if (mode !== 'replace' && mode !== 'append') throw new PageError(400, '随手记操作不正确。');
      if (mode === 'append' && (!text.trim() || text.length > 8000)) {
        throw new PageError(400, '请填写 1 到 8000 字的随手记。');
      }
      const latest = await cloud.read();
      if (revisionOf(latest.content) !== revision) {
        throw new PageError(409, '小米上的随手记已有更新。草稿仍在，请先刷新核对。');
      }
      const eol = latest.content.match(/\r\n|\r|\n/u)?.[0] ?? '\n';
      let expected;
      if (mode === 'replace') {
        const rows = editableRows(latest);
        if (!rows) throw new PageError(409, '这份随手记有附件或特殊格式，请在小米笔记中修改正文。');
        const replacement = text.replace(/\r\n|\r/gu, '\n');
        if (replacement === rows.map(row => row.plain).join('\n')) return view(latest);
        expected = replaceText(replacement, rows, eol);
      } else {
        const prefix = latest.content
          ? latest.content + (latest.content.endsWith(eol) ? '' : eol) + '<text></text>' + eol
          : '';
        const addition = [timeFormat.format(now()), ...text.trim().split(lineBreak)].map(textElement).join(eol);
        expected = prefix + addition;
      }

      try {
        await cloud.write(latest, expected);
      } catch {
        // A failed response can follow a successful upload. Read before permitting any retry.
      }
      let actual;
      try {
        actual = await cloud.read();
      } catch {
        throw new PageError(502, '暂时无法回读。请先刷新核对，再决定是否重试。');
      }
      if (actual.content !== expected || !isDeepStrictEqual(cloud.preserved(actual), cloud.preserved(latest))) {
        throw new PageError(409, '保存结果与预期不同。草稿仍在，请先刷新核对。');
      }
      return view(actual);
    },
  };
}
