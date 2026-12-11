import http from 'node:http';

function compilePath(pattern) {
  const keys = [];
  const regexStr = '^' + pattern.replace(/:([A-Za-z0-9_]+)/g, (_, k) => {
    keys.push(k);
    return '([^/]+)';
  }) + '$';
  return { pattern, regex: new RegExp(regexStr), keys, isStatic: keys.length === 0 };
}

export default function Fastify() {
  const routes = [];
  const onCloseHooks = [];
  let server = null;

  function addRoute(method, pattern, handler) {
    routes.push({ method, ...compilePath(pattern), handler });
    return app;
  }

  const app = {
    register() { return app; },
    addHook(hookName, fn) {
      if (hookName === 'onClose' && typeof fn === 'function') {
        onCloseHooks.push(fn);
      }
      return app;
    },
    get(pattern, handler) { return addRoute('GET', pattern, handler); },
    post(pattern, handler) { return addRoute('POST', pattern, handler); },
    put(pattern, handler) { return addRoute('PUT', pattern, handler); },
    delete(pattern, handler) { return addRoute('DELETE', pattern, handler); },
    patch(pattern, handler) { return addRoute('PATCH', pattern, handler); },
    async listen({ port = 0, host = '127.0.0.1' } = {}) {
      server = http.createServer(async (req, res) => {
        const url = new URL(req.url, `http://${host}`);
        const method = req.method.toUpperCase();
        const chunks = [];
        for await (const c of req) chunks.push(c);
        const rawBody = Buffer.concat(chunks).toString('utf8');
        let body = {};
        if (rawBody) {
          try { body = JSON.parse(rawBody); } catch { body = {}; }
        }

        let matched = null;
        let params = {};
        const methodRoutes = routes.filter((r) => r.method === method);
        const orderedRoutes = [
          ...methodRoutes.filter((r) => r.isStatic),
          ...methodRoutes.filter((r) => !r.isStatic),
        ];
        for (const r of orderedRoutes) {
          const m = url.pathname.match(r.regex);
          if (m) {
            matched = r;
            r.keys.forEach((k, idx) => { params[k] = decodeURIComponent(m[idx + 1]); });
            break;
          }
        }

        if (!matched) {
          res.writeHead(404, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({ error: 'NOT_FOUND' }));
          return;
        }

        let statusCode = 200;
        let sent = false;
        const headers = { 'content-type': 'application/json' };
        function sendPayload(payload) {
          const ct = String(headers['content-type'] || 'application/json').toLowerCase();
          const isJson = ct.includes('json');
          res.writeHead(statusCode, headers);
          if (isJson) {
            res.end(JSON.stringify(payload));
          } else {
            res.end(Buffer.isBuffer(payload) ? payload : String(payload ?? ''));
          }
        }
        const reply = {
          code(c) { statusCode = c; return reply; },
          header(k, v) {
            if (k !== undefined && v !== undefined) {
              headers[String(k).toLowerCase()] = v;
            }
            return reply;
          },
          type(ct) {
            if (ct !== undefined) {
              headers['content-type'] = String(ct);
            }
            return reply;
          },
          send(payload) {
            sent = true;
            sendPayload(payload);
            return reply;
          }
        };

        try {
          const result = await matched.handler({ params, body, headers: req.headers || {}, query: Object.fromEntries(url.searchParams) }, reply);
          if (!sent && result !== undefined) {
            sendPayload(result);
          } else if (!sent && !res.writableEnded) {
            res.writeHead(statusCode, headers);
            res.end();
          }
        } catch (err) {
          if (!res.headersSent) {
            res.writeHead(500, { 'Content-Type': 'application/json' });
            res.end(JSON.stringify({ error: err.message }));
          }
        }
      });

      await new Promise((resolve) => server.listen(port, host, resolve));
      const addr = server.address();
      return `http://${host}:${addr.port}`;
    },
    async close() {
      if (server) {
        await new Promise((resolve) => server.close(resolve));
      }
      for (const hook of onCloseHooks) {
        try { await hook(app); } catch {}
      }
    }
  };
  return app;
}
