import { handleX } from './x.js';   // AAtrain Sports on X: /x/review and /x/post (see x.js)

// Runs only when no file matches the request (files are served first). "/" and folder paths get their index.html;
// a page asked for without ".html" (an old link) is sent to the .html address; everything else is a plain 404.
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname.startsWith('/x/')) { const r = await handleX(request, env, url); if (r) return r; }
    if (url.pathname.endsWith('/')) {
      const r = await env.ASSETS.fetch(new Request(new URL(url.pathname + 'index.html' + url.search, url), request));
      if (r.status !== 404) return r;
    } else if (!/\.[a-z0-9]+$/i.test(url.pathname)) {
      const probe = await env.ASSETS.fetch(new Request(new URL(url.pathname + '.html', url), { method: 'HEAD' }));
      if (probe.ok) return Response.redirect(new URL(url.pathname + '.html' + url.search, url).toString(), 301);
    }
    return new Response('Page not found', { status: 404, headers: { 'content-type': 'text/plain; charset=utf-8' } });
  }
};
