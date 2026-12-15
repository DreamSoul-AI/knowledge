import { readFile } from 'node:fs/promises';
import { PageError } from './note.mjs';

export async function openCloud(packageDir) {
  const { version } = JSON.parse(await readFile(new URL('package.json', packageDir), 'utf8'));
  if (version !== '0.5.1') throw new Error('需要固定版本 micloud-cli 0.5.1');
  const [{ peekOrRefreshAuth }, { MiNoteClient }, converter] = await Promise.all([
    import(new URL('dist/core/auth.js', packageDir)),
    import(new URL('dist/note/client.js', packageDir)),
    import(new URL('dist/note/converter.js', packageDir)),
  ]);

  async function client() {
    const auth = await peekOrRefreshAuth();
    if (!auth) throw new PageError(503, '当前无法验证小米云登录。请检查网络及本机小米云登录。');
    return new MiNoteClient(auth);
  }

  function preserved(note) {
    const { status, createDate, colorId, setting, folderId, alertDate, extraInfo, subject, files } = note;
    return { status, createDate, colorId, setting, folderId, alertDate, extraInfo, subject, files };
  }

  function noteFor(id, title) {
    const connections = new WeakMap();
    return {
      preserved,
      async read() {
        const connection = await client();
        const note = await connection.getNote(id);
        if (String(note.id) !== id || converter.deriveRawTitle(note) !== title ||
            !note.tag || typeof note.content !== 'string') {
          throw new PageError(409, '「' + title + '」的身份或格式已变化，无法继续。');
        }
        connections.set(note, connection);
        return note;
      },
      async write(note, content) {
        const entry = {
          ...preserved(note),
          id,
          tag: note.tag,
          modifyDate: Date.now(),
          content,
          snippet: converter.extractSnippet(content),
        };
        const response = await connections.get(note).http.postForm('/note/note/' + id, {
          entry: JSON.stringify(entry),
        });
        return response.result === 'ok' && !response.data?.conflict;
      },
    };
  }

  return {
    xmlToMarkdown: converter.xmlToMarkdown,
    noteFor,
  };
}
