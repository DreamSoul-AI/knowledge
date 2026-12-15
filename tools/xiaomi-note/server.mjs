import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { PageError } from './note.mjs';

export function startPage({ notebook, quickNotes, port }) {
  const files = {
    '/': ['index.html', 'text/html'],
    '/app.js': ['app.js', 'text/javascript'],
    '/quick-view.js': ['quick-view.js', 'text/javascript'],
    '/style.css': ['style.css', 'text/css'],
  };
  let saving = false;
  const server = createServer(async (request, response) => {
    response.setHeader('Cache-Control', 'no-store');
    response.setHeader('X-Content-Type-Options', 'nosniff');
    response.setHeader('Referrer-Policy', 'no-referrer');
    response.setHeader('Content-Security-Policy',
      "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'");
    const send = (status, body, type = 'application/json') => {
      response.writeHead(status, { 'Content-Type': type + '; charset=utf-8' });
      response.end(type === 'application/json' ? JSON.stringify(body) : body);
    };
    try {
      const host = '127.0.0.1:' + server.address().port;
      if (request.headers.host !== host) throw new PageError(403, '仅接受本机页面请求。');
      const path = request.url.split('?', 1)[0];
      const file = Object.hasOwn(files, path) && files[path];
      if (request.method === 'GET' && file) {
        const body = await readFile(new URL(file[0], import.meta.url), 'utf8');
        return send(200, body, file[1]);
      }
      if (request.url === '/health' && request.method === 'GET') return send(200, { app: 'xiaomi-note' });
      if (request.url !== '/api/todos' && request.url !== '/api/quick-notes') {
        throw new PageError(404, '页面不存在。');
      }
      if (request.headers['x-local-todo'] !== '1' ||
          (request.headers['sec-fetch-site'] && request.headers['sec-fetch-site'] !== 'same-origin')) {
        throw new PageError(403, '仅接受本机页面请求。');
      }
      const target = request.url === '/api/todos' ? notebook : quickNotes;
      if (!target) throw new PageError(503, '请在本机配置里填写 quickNoteId，再重启网页。');
      if (request.method === 'GET') return send(200, await target.load());
      if (request.method !== 'POST' || request.headers.origin !== 'http://' + host ||
          request.headers['content-type'] !== 'application/json') {
        throw new PageError(403, '仅接受本机页面提交。');
      }
      if (saving) throw new PageError(409, '另一笔提交正在进行，请稍后刷新。');
      saving = true;
      try {
        const chunks = [];
        let size = 0;
        const maxBytes = target === quickNotes ? 512 * 1024 : 64 * 1024;
        for await (const chunk of request.iterator({ destroyOnReturn: false })) {
          size += chunk.length;
          if (size > maxBytes) throw new PageError(413, '提交内容过大。');
          chunks.push(chunk);
        }
        let body;
        try {
          body = JSON.parse(Buffer.concat(chunks).toString('utf8'));
        } catch {
          throw new PageError(400, '提交内容无法解析。');
        }
        if (!body || typeof body !== 'object') throw new PageError(400, '提交内容无法解析。');
        return send(200, await target.save(body));
      } finally {
        saving = false;
      }
    } catch (error) {
      return send(error.status ?? 502, {
        error: error instanceof PageError ? error.message : '小米云暂时无法读取，请稍后刷新。',
      });
    }
  });
  server.listen(port, '127.0.0.1');
  return server;
}
