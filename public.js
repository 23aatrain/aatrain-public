/* AAtrain Sports, public edition (Dec 9 2026). Loaded first on every page of 23aatrain.github.io/aatrain-public.
   The pages are copies of prop-card (re-synced every 3 hours by .github/workflows/sync.yml); this script changes what they
   receive and show, so visitors get the models and tools without anything that belongs to the main site's owner:
   - Data files (.json / .csv) load live from the main site (/prop-card/), so this site updates whenever that one does.
   - Browser storage is kept apart from the main site's (both sites share one web address), and nothing here can write
     to the owner's Google Sheets, Apps Scripts or GitHub: those requests are refused and their buttons hidden.
   - Analyst picks show anonymously: names, sources, records and write-ups are removed, and lists of analysts become a count.
   - Line Shop: each visitor picks their own sportsbooks ("My books"), kept in their browser.
   - A 21+ / 1-800-GAMBLER line on every page. */
(function () {
  'use strict';
  var BASE = location.pathname.replace(/[^/]*$/, '');      // /aatrain-public/
  var MAIN = '/prop-card/';
  var PAGE = (location.pathname.split('/').pop() || 'index.html').toLowerCase();
  var framed = false; try { framed = window.self !== window.top; } catch (e) { framed = true; }

  // ---------- one-tap "connect this device" links never apply here ----------
  if (/^#connect=/.test(location.hash)) history.replaceState(null, '', location.pathname + location.search);

  // ---------- browser storage: separate from the main site's ----------
  var SHARED = { skipgc: 1 };                               // GoatCounter's "don't count me" stays shared
  var BLOCK = /^(lineshop\.cfb(url|key)|nflgrades\.ghtoken)$|token|secret/i;
  try {
    var S = Storage.prototype, gi = S.getItem, si = S.setItem, ri = S.removeItem;
    var pk = function (st, k) { k = String(k); return st === window.localStorage && !SHARED[k] ? 'pub:' + k : k; };
    S.getItem = function (k) { if (BLOCK.test(String(k))) return null; return gi.call(this, pk(this, k)); };
    S.setItem = function (k, v) { if (BLOCK.test(String(k))) return; return si.call(this, pk(this, k), v); };
    S.removeItem = function (k) { return ri.call(this, pk(this, k)); };
  } catch (e) {}

  // ---------- My books (Line Shop) ----------
  // Action Network book ids (checked Dec 9 2026). 'novig' and 'kalshi' are the two exchanges the Line Shop reads directly.
  var BOOKS = [[68, 'DraftKings'], [69, 'FanDuel'], [75, 'BetMGM'], [49, 'Caesars'], [2988, 'Fanatics'], [79, 'bet365'],
    [71, 'BetRivers'], [4616, 'theScore'], [2724, 'Hard Rock'], ['novig', 'Novig'], ['kalshi', 'Kalshi']];
  var DEFAULT = [68, 69, 75, 49, 2988, 'novig', 'kalshi'];
  function myBooks() {
    var v = null; try { v = JSON.parse(localStorage.getItem('public.books') || 'null'); } catch (e) {}
    if (!Array.isArray(v) || !v.length) v = DEFAULT.slice();
    if (!v.some(function (x) { return typeof x === 'number'; })) v.push(69);   // at least one sportsbook
    return v;
  }
  var hasBook = function (id) { return myBooks().indexOf(id) >= 0; };
  window.publicBooks = function () {
    var o = {}; BOOKS.forEach(function (b) { if (typeof b[0] === 'number' && hasBook(b[0])) o[b[0]] = b[1]; }); return o;
  };
  // UFC: some books post a fight in another state's feed (FanDuel NY; Caesars NJ, NY, NC), as on the main site.
  window.publicUfcFallback = function (books) {
    var F = { 69: [69, 1006], 49: [49, 123, 1005, 3120] }, o = {};
    Object.keys(books).forEach(function (id) { o[id] = F[id] || [+id]; }); return o;
  };

  // ---------- network ----------
  var realFetch = window.fetch.bind(window);
  var refuse = function () { return Promise.resolve(new Response(JSON.stringify({ ok: false, error: 'Not available on the public site' }), { status: 403, headers: { 'content-type': 'application/json' } })); };
  var empty = function () { return Promise.resolve(new Response('', { status: 503 })); };
  window.fetch = function (input, init) {
    var u; try { u = new URL(typeof input === 'string' ? input : input.url, location.href); } catch (e) { return realFetch(input, init); }
    var h = u.hostname, path = u.pathname, method = String((init && init.method) || (input && input.method) || 'GET').toUpperCase();
    if (h === 'script.google.com' || h === 'script.googleusercontent.com') return refuse();                // owner's Apps Scripts
    if (h === 'api.github.com' && method !== 'GET') return refuse();                                       // no commits from here
    if (h === 'discord.com' || h === 'discordapp.com' || h === 'ntfy.sh') return refuse();
    if (PAGE === 'lines.html') {
      if (h === 'docs.google.com') return empty();                                // "already placed" marks: the owner's bets, not yours
      if (h === 'api.novig.us' && !hasBook('novig')) return empty();
      if (/kalshi/i.test(h + path) && !hasBook('kalshi')) return empty();
    }
    if (u.origin === location.origin && BASE !== MAIN && path.indexOf(BASE) === 0 && /\.(json|csv)$/i.test(path)) {
      u.pathname = MAIN + path.slice(BASE.length);
      if (/\.json$/i.test(path)) return realFetch(u.toString(), init).then(function (r) {   // SportsLine's own lines (sl_*): paid data, left out
        return r.ok ? r.text().then(function (s) {
          if (!/"sl_/.test(s)) return new Response(s, { status: 200, headers: { 'content-type': 'application/json' } });
          var strip = function (x) { if (Array.isArray(x)) x.forEach(strip); else if (x && typeof x === 'object') Object.keys(x).forEach(function (k) { if (/^sl_/.test(k)) delete x[k]; else strip(x[k]); }); return x; };
          try { s = JSON.stringify(strip(JSON.parse(s))); } catch (e) {}
          return new Response(s, { status: 200, headers: { 'content-type': 'application/json' } });
        }) : r;
      });
      return realFetch(u.toString(), init);
    }
    return realFetch(input, init);
  };
  // pictures added to the main site after the last copy: load them from there
  document.addEventListener('error', function (e) {
    var el = e.target; if (!el || el.tagName !== 'IMG' || el.dataset.pubRetry) return;
    var u; try { u = new URL(el.getAttribute('src'), location.href); } catch (x) { return; }
    if (u.origin !== location.origin || u.pathname.indexOf(BASE) !== 0 || BASE === MAIN) return;
    el.dataset.pubRetry = '1'; u.pathname = MAIN + u.pathname.slice(BASE.length); el.src = u.toString();
  }, true);

  // ---------- hide anything that writes to the owner's sheets or alerts ----------
  var css = document.createElement('style');
  css.textContent = '#cfbSet,#cfbOn,#alertsBox,.alertbox,.addcfb,.addbet,.addform,button.addcard,button.cancelcard,button.savecard,' +
    '#syncBox,#ghBox,[data-owner-only],section#analysts{display:none!important}' +
    (PAGE === 'ufc-edge.html' ? 'p.sl,.pub-hide{display:none!important}' : '') +
    '.pub-bar{background:#14152b;color:#c9cde0;border-bottom:1px solid #2c2e52;font:500 13px/1.4 "Barlow",system-ui,sans-serif;padding:7px 14px;text-align:center}' +
    '.pub-bar b{color:#ff8a3d}' +
    '.pub-foot{max-width:1100px;margin:28px auto 0;padding:14px 16px 28px;color:#9aa3b8;font:13px/1.5 "Barlow",system-ui,sans-serif;border-top:1px solid #2c2e52}' +
    '.pub-books{margin:12px 0}.pub-books summary{cursor:pointer;font-weight:700}.pub-books .bk{display:flex;flex-wrap:wrap;gap:8px 14px;margin:10px 0}' +
    '.pub-books label{display:flex;align-items:center;gap:6px;font-size:15px}';
  (document.head || document.documentElement).appendChild(css);

  // ---------- analyst picks: anonymous ----------
  var N = window.PUBLIC_NAMES || { multi: [], exact: [] };
  var norm = function (s) { return String(s || '').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]/g, ''); };
  var EXACT = {}; N.exact.concat(N.multi).forEach(function (n) { var k = norm(n); if (k.length > 1) EXACT[k] = 1; });
  var esc = function (s) { return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); };
  var RX = N.multi.length ? new RegExp('(^|[^A-Za-z0-9])(' + N.multi.slice().sort(function (a, b) { return b.length - a.length; }).map(esc).join('|') + ')(?![A-Za-z0-9])', 'g') : null;
  // UFC Edge Sheet: analysts appear by surname and as "AN-Name" record keys
  var SUR = PAGE === 'ufc-edge.html' && (N.surnames || []).length ? new RegExp('(^|[^A-Za-z])(' + N.surnames.map(esc).join('|') + ')(?![A-Za-z])', 'g') : null;
  var SRC = /\s*\((?:Action Network|SportsLine|AN|expert)(?:,[^)]*)?\)/g;
  function fixText(t) {
    var o = t;
    if (EXACT[norm(t)] && t.trim().length < 40) return t.replace(/\S.*\S|\S/, 'Analyst');
    if (RX) t = t.replace(RX, function (m, pre) { return pre + 'Analyst'; });
    if (SUR) t = t.replace(SUR, function (m, pre) { return pre + 'Analyst'; }).replace(/\b(AN|SL|BM)-(?!analyst\b)[A-Za-z][A-Za-z0-9_]*/g, '$1-analyst');
    t = t.replace(SRC, '');
    t = t.replace(/\bAnalyst(?:(?:,|,? and)\s+Analyst)+\b/g, function (m) { return (m.match(/Analyst/g).length) + ' analysts'; });
    t = t.replace(/\s*·\s*no write-up/g, '');
    t = t.replace(/[^.]*\b(SportsLine|write-ups?)\b[^.]*\.\s*/g, '');
    return t === o ? null : t;
  }
  // matching elements inside root, and root itself
  function all(root, sel) { if (!root.querySelectorAll) return []; var a = [].slice.call(root.querySelectorAll(sel)); if (root.matches && root.matches(sel)) a.unshift(root); return a; }
  var SKIP = { SCRIPT: 1, STYLE: 1, TEXTAREA: 1, INPUT: 1, NOSCRIPT: 1 };
  function scrub(root) {
    if (!root || (root.nodeType !== 1 && root.nodeType !== 3)) return;
    if (root.nodeType === 3) { var p = root.parentElement; if (p && !SKIP[p.tagName]) { var v = fixText(root.nodeValue); if (v != null) root.nodeValue = v; } return; }
    if (SKIP[root.tagName]) return;
    // analyst profile links -> plain label
    var links = all(root, 'a[href*="actionnetwork.com/picks/profile"],a[href*="sportsline.com/experts"]');
    for (var i = 0; i < links.length; i++) { var b = document.createElement('b'); b.textContent = 'Analyst'; links[i].replaceWith(b); }
    // write-ups: removed
    var ws = all(root, '.why,.nt,details,div,span');
    for (var j = 0; j < ws.length; j++) {
      var w = ws[j]; if (!w.isConnected) continue;
      var head = (w.tagName === 'DETAILS' ? (w.querySelector('summary') || w) : w).textContent.trim();
      if (/^[^:\n]{1,40}'s analysis\b/.test(head) && w.textContent.length < 6000) w.remove();
      else if (w.classList && w.classList.contains('nt') && w.closest('ul.an')) w.remove();
    }
    var tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), list = [];
    while (tw.nextNode()) list.push(tw.currentNode);
    list.forEach(scrub);
    // sections built on SportsLine's own picks (UFC Edge Sheet "Full card vs SportsLine"): hidden
    if (PAGE === 'ufc-edge.html') all(root, 'section').concat(root.closest && root.closest('section') ? [root.closest('section')] : []).forEach(function (s) {
      var h2 = s.querySelector('h2'); if (h2 && /SportsLine/.test(h2.textContent)) s.classList.add('pub-hide'); });
    // "Experts: Analyst, Analyst" rows -> a count
    var rows = all(root, '.exl');
    for (var k = 0; k < rows.length; k++) {
      var n = rows[k].querySelectorAll('b').length || 1;
      if (!rows[k].dataset.pub) { rows[k].dataset.pub = '1'; rows[k].textContent = n + ' profitable analyst' + (n > 1 ? 's' : '') + ' on it'; }
    }
    // "Expert: ..." chips on bet cards
    var chips = all(root, '.chip');
    for (var c = 0; c < chips.length; c++) {
      var m = /^Experts?:\s*(.*)$/.exec(chips[c].textContent.trim());
      if (m) { var cnt = m[1].split(/,\s*/).filter(Boolean).length; var mm = /^(\d+) analysts$/.exec(m[1]); if (mm) cnt = +mm[1]; chips[c].textContent = cnt + ' analyst' + (cnt > 1 ? 's' : '') + ' agree'; }
    }
  }
  window.publicScrub = scrub;

  // ---------- page furniture ----------
  var CARD_PAGES = /^(nfl|cfb|cbb|ufc|nba|nhl)(-history)?\.html$/;
  function furniture() {
    if (!framed && !document.getElementById('pubFoot')) {
      var f = document.createElement('footer'); f.id = 'pubFoot'; f.className = 'pub-foot';
      f.innerHTML = '<b>21+ only.</b> Gambling problem? Call or text <b>1-800-GAMBLER</b>. For entertainment and information, not betting advice. ' +
        'Bets and records on this site are AAtrain’s own, shown in units. Analyst picks are counted anonymously from public pick trackers. ' +
        '<a href="index.html" style="color:inherit">AAtrain Sports home</a>';
      document.body.appendChild(f);
    }
    if (!framed && CARD_PAGES.test(PAGE) && !document.getElementById('pubBar')) {
      var b = document.createElement('div'); b.id = 'pubBar'; b.className = 'pub-bar';
      b.innerHTML = '<b>AAtrain’s tracked bets.</b> Every bet on this page is one AAtrain placed, sized in units. “Your” below means AAtrain’s card. Follow along, but bet your own way.';
      var nav = document.querySelector('.sn'); if (nav && nav.parentNode) nav.parentNode.insertBefore(b, nav.nextSibling); else document.body.insertBefore(b, document.body.firstChild);
    }
    if (PAGE === 'lines.html' && !document.getElementById('pubBooks')) booksPicker();
  }
  function booksPicker() {
    var head = document.querySelector('.wrap header'); if (!head) return;
    var mine = myBooks(), d = document.createElement('details'); d.id = 'pubBooks'; d.className = 'card pub-books';
    var names = BOOKS.filter(function (b) { return mine.indexOf(b[0]) >= 0; }).map(function (b) { return b[1]; });
    d.innerHTML = '<summary>My books: <span style="font-weight:400">' + names.join(', ') + '</span></summary>' +
      '<p class="hint">Tick the sportsbooks and exchanges you can bet at. The Line Shop compares prices at these only. Saved in this browser.</p><div class="bk">' +
      BOOKS.map(function (b) { return '<label><input type="checkbox" value="' + b[0] + '"' + (mine.indexOf(b[0]) >= 0 ? ' checked' : '') + '> ' + b[1] + '</label>'; }).join('') +
      '</div><button class="primary" type="button" id="pubBooksSave">Save and reload prices</button> <span class="hint" id="pubBooksMsg"></span>';
    head.after(d);
    d.querySelector('#pubBooksSave').addEventListener('click', function () {
      var v = [].map.call(d.querySelectorAll('input:checked'), function (i) { return /^\d+$/.test(i.value) ? +i.value : i.value; });
      if (!v.some(function (x) { return typeof x === 'number'; })) { d.querySelector('#pubBooksMsg').textContent = 'Pick at least one sportsbook.'; return; }
      try { localStorage.setItem('public.books', JSON.stringify(v)); } catch (e) {}
      location.reload();
    });
  }

  var queued = [], timer = 0;
  function flush() { timer = 0; var q = queued; queued = []; q.forEach(function (n) { if (n.isConnected !== false) scrub(n); }); }
  function start() {
    furniture(); scrub(document.body);
    new MutationObserver(function (ms) {
      ms.forEach(function (m) {
        if (m.type === 'characterData') queued.push(m.target);
        else m.addedNodes.forEach(function (n) { if (n.id !== 'pubFoot' && n.id !== 'pubBar') queued.push(n); });
      });
      if (!timer) timer = setTimeout(flush, 0);
      if (!document.getElementById('pubFoot') || (PAGE === 'lines.html' && !document.getElementById('pubBooks'))) furniture();
    }).observe(document.body, { childList: true, subtree: true, characterData: true });
  }
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
