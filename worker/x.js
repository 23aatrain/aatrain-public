// AAtrain Sports on X (Dec 14 2026, Aidan: daily X posts with a short write-up, approved in Discord first).
// Scheduled Claude runs write drafts to x/queue.json in this repo; the "X drafts to Discord" workflow sends each new draft to
// Discord with a signed link to /x/review. GET /x/review shows the draft (editable) with a Post button; nothing posts until
// Aidan presses it (Discord's link previews only GET, so they can't post). POST /x/post sends the thread to X.
// Worker secrets (Cloudflare > aatrainsports > Settings > Variables and Secrets): X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN,
// X_ACCESS_SECRET (the X app's OAuth 1.0a keys, Read and Write) and X_APPROVE_KEY (same value as the GitHub secret).

const QUEUE_URLS = [
  'https://api.github.com/repos/23aatrain/aatrain-public/contents/x/queue.json?ref=main',
  'https://raw.githubusercontent.com/23aatrain/aatrain-public/main/x/queue.json'
];

const enc = new TextEncoder();
const pct = s => encodeURIComponent(s).replace(/[!'()*]/g, c => '%' + c.charCodeAt(0).toString(16).toUpperCase());
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const b64 = buf => btoa(String.fromCharCode(...new Uint8Array(buf)));
const hex = buf => [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');

async function hmac(alg, key, msg) {
  const k = await crypto.subtle.importKey('raw', enc.encode(key), { name: 'HMAC', hash: alg }, false, ['sign']);
  return crypto.subtle.sign('HMAC', k, enc.encode(msg));
}

// Link signature: first 32 hex chars of HMAC-SHA256(X_APPROVE_KEY, "<id>|<exp>"); exp is a unix time (links last 36 hours).
async function checkSig(env, id, exp, sig) {
  if (!env.X_APPROVE_KEY || !id || !exp || !sig) return 'Link is missing its signature.';
  if (Number(exp) < Date.now() / 1000) return 'This review link has expired.';
  const want = hex(await hmac('SHA-256', env.X_APPROVE_KEY, id + '|' + exp)).slice(0, 32);
  let diff = want.length ^ sig.length;
  for (let i = 0; i < want.length; i++) diff |= want.charCodeAt(i) ^ (sig.charCodeAt(i) || 0);
  return diff === 0 ? '' : 'Link signature does not match.';
}

async function loadDraft(id) {
  for (const u of QUEUE_URLS) {
    try {
      const r = await fetch(u + (u.includes('?') ? '&' : '?') + 't=' + Date.now(), {
        headers: { 'User-Agent': 'aatrainsports-worker', Accept: 'application/vnd.github.raw+json' }, cf: { cacheTtl: 0 }
      });
      if (!r.ok) continue;
      const q = await r.json();
      const d = (q.drafts || []).find(x => x.id === id);
      if (d) return d;
    } catch (e) { /* try the next source */ }
  }
  return null;
}

// X counts characters by weight: most letters 1, emoji and CJK 2, any link 23.
function xLength(t) {
  let n = 0;
  const noUrls = t.replace(/https?:\/\/\S+/g, () => { n += 23; return ''; });
  for (const ch of noUrls) {
    const c = ch.codePointAt(0);
    n += (c <= 0x10FF || (c >= 0x2000 && c <= 0x200D) || (c >= 0x2010 && c <= 0x201F) || (c >= 0x2032 && c <= 0x2037)) ? 1 : 2;
  }
  return n;
}

async function postTweet(env, text, replyTo) {
  const url = 'https://api.x.com/2/tweets';
  const o = {
    oauth_consumer_key: env.X_API_KEY, oauth_nonce: crypto.randomUUID().replace(/-/g, ''),
    oauth_signature_method: 'HMAC-SHA1', oauth_timestamp: String(Math.floor(Date.now() / 1000)),
    oauth_token: env.X_ACCESS_TOKEN, oauth_version: '1.0'
  };
  const params = Object.keys(o).sort().map(k => pct(k) + '=' + pct(o[k])).join('&');
  const base = 'POST&' + pct(url) + '&' + pct(params);
  o.oauth_signature = b64(await hmac('SHA-1', pct(env.X_API_SECRET) + '&' + pct(env.X_ACCESS_SECRET), base));
  const auth = 'OAuth ' + Object.keys(o).sort().map(k => pct(k) + '="' + pct(o[k]) + '"').join(', ');
  const body = { text };
  if (replyTo) body.reply = { in_reply_to_tweet_id: replyTo };
  const r = await fetch(url, { method: 'POST', headers: { Authorization: auth, 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok || !j.data) throw new Error('X said ' + r.status + ': ' + (j.detail || j.title || JSON.stringify(j).slice(0, 300)));
  return j.data.id;
}

function page(title, inner) {
  return new Response(`<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>${esc(title)}</title><style>
body{font:16px/1.45 system-ui,sans-serif;background:#0f1419;color:#e7e9ea;margin:0;padding:16px;max-width:640px;margin:auto}
h1{font-size:20px;margin:4px 0 2px}.sub{color:#8b98a5;font-size:14px;margin-bottom:14px}
textarea{width:100%;box-sizing:border-box;min-height:130px;background:#16202a;color:#e7e9ea;border:1px solid #2f3b47;border-radius:12px;padding:12px;font:inherit}
.n{font-size:13px;color:#8b98a5;text-align:right;margin:2px 0 14px}.n.bad{color:#f4212e;font-weight:700}
button{width:100%;padding:14px;border:0;border-radius:999px;background:#1d9bf0;color:#fff;font-size:17px;font-weight:700}
button:disabled{opacity:.5}.ok{background:#00ba7c22;border:1px solid #00ba7c;padding:12px;border-radius:12px}
.err{background:#f4212e22;border:1px solid #f4212e;padding:12px;border-radius:12px}a{color:#1d9bf0}</style></head>
<body>${inner}</body></html>`, { headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'x-robots-tag': 'noindex' } });
}

async function review(url, env) {
  const id = url.searchParams.get('id'), exp = url.searchParams.get('exp'), sig = url.searchParams.get('sig');
  const bad = await checkSig(env, id, exp, sig);
  if (bad) return page('Review', `<div class="err">${esc(bad)}</div>`);
  const d = await loadDraft(id);
  if (!d) return page('Review', `<div class="err">Draft ${esc(id)} isn't in x/queue.json yet. Try again in a minute.</div>`);
  const boxes = (d.posts || []).map((t, i) => `<label class="sub">${i === 0 ? 'Post' : 'Reply ' + i}</label>
<textarea name="p${i}" oninput="cnt(this)">${esc(t)}</textarea><div class="n" id="n${i}"></div>`).join('');
  return page('Review X post', `<h1>${esc(d.title || 'AAtrain Sports on X')}</h1>
<div class="sub">${esc(d.id)} · edit anything, then post. Nothing goes out until you press the button.</div>
<form method="post" action="/x/post" onsubmit="b.disabled=true;b.textContent='Posting...'">
<input type="hidden" name="id" value="${esc(id)}"><input type="hidden" name="exp" value="${esc(exp)}"><input type="hidden" name="sig" value="${esc(sig)}">
${boxes}<button id="b">Post to X (${(d.posts || []).length} post${(d.posts || []).length === 1 ? '' : 's'})</button></form>
<script>
function w(t){let n=0;t=t.replace(/https?:\\/\\/\\S+/g,()=>{n+=23;return''});for(const ch of t){const c=ch.codePointAt(0);n+=(c<=0x10FF||(c>=0x2000&&c<=0x200D)||(c>=0x2010&&c<=0x201F)||(c>=0x2032&&c<=0x2037))?1:2}return n}
function cnt(el){const i=el.name.slice(1),n=w(el.value),o=document.getElementById('n'+i);o.textContent=n+' / 280';o.className='n'+(n>280?' bad':'')}
document.querySelectorAll('textarea').forEach(cnt);
</script>`);
}

async function post(request, env) {
  const f = await request.formData();
  const id = f.get('id'), exp = f.get('exp'), sig = f.get('sig');
  const bad = await checkSig(env, id, exp, sig);
  if (bad) return page('Post', `<div class="err">${esc(bad)}</div>`);
  if (!env.X_API_KEY || !env.X_API_SECRET || !env.X_ACCESS_TOKEN || !env.X_ACCESS_SECRET)
    return page('Post', '<div class="err">The X keys aren\'t set on the worker yet (X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET).</div>');
  const posts = [];
  for (let i = 0; f.has('p' + i); i++) { const t = String(f.get('p' + i)).trim(); if (t) posts.push(t); }
  if (!posts.length) return page('Post', '<div class="err">Nothing to post.</div>');
  const long = posts.findIndex(t => xLength(t) > 280);
  if (long >= 0) return page('Post', `<div class="err">${long === 0 ? 'The post' : 'Reply ' + long} is over 280 characters. Go back and trim it.</div>`);
  // Guard against a double tap: one post per draft id per hour (per Cloudflare location). X also refuses exact duplicates.
  const cache = caches.default, key = new Request('https://x-posted.invalid/' + encodeURIComponent(id));
  const prior = await cache.match(key);
  if (prior) return page('Already posted', `<div class="ok">Already posted: <a href="${esc(await prior.text())}">open on X</a></div>`);
  const ids = [];
  try {
    for (const t of posts) ids.push(await postTweet(env, t, ids[ids.length - 1]));
  } catch (e) {
    const done = ids.length ? ` ${ids.length} of ${posts.length} went out: <a href="https://x.com/i/status/${ids[0]}">open on X</a>.` : '';
    return page('Post failed', `<div class="err">${esc(e.message)}.${done}</div>`);
  }
  const link = 'https://x.com/i/status/' + ids[0];
  await cache.put(key, new Response(link, { headers: { 'cache-control': 'max-age=3600' } }));
  return page('Posted', `<div class="ok">Posted to X (${ids.length} post${ids.length === 1 ? '' : 's'}). <a href="${link}">Open it</a></div>`);
}

export async function handleX(request, env, url) {
  if (url.pathname === '/x/review' && request.method === 'GET') return review(url, env);
  if (url.pathname === '/x/post' && request.method === 'POST') return post(request, env);
  return null;
}
