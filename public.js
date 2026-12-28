/* AAtrain Sports, public edition (Dec 9 2026). Loaded first on every page of 23aatrain.github.io/aatrain-public.
   The pages are copies of prop-card (re-synced every 3 hours by .github/workflows/sync.yml); this script changes what they
   receive and show, so visitors get the models and tools without anything that belongs to the main site's owner:
   - Data files (.json / .csv) load live from the main site (/prop-card/), so this site updates whenever that one does.
   - Browser storage is kept apart from the main site's (both sites share one web address), and nothing here can write
     to the owner's Google Sheets, Apps Scripts or GitHub: those requests are refused and their buttons hidden.
   - Analyst picks show anonymously: names, sources, records and write-ups are removed, and lists of analysts become a count.
   - Line Shop: each visitor picks their own sportsbooks ("My books"), kept in their browser.
   - A short disclaimer footer on every page. */
(function () {
  'use strict';
  var BASE = location.pathname.replace(/[^/]*$/, '');      // /aatrain-public/
  var MAIN = 'https://23aatrain.github.io/prop-card/';   // the main site, by full address so a custom domain works too
  var PAGE = (location.pathname.split('/').pop() || 'index.html').toLowerCase();
  var framed = false; try { framed = window.self !== window.top; } catch (e) { framed = true; }

  // ---------- one-tap "connect this device" links never apply here ----------
  if (/^#connect=/.test(location.hash)) history.replaceState(null, '', location.pathname + location.search);

  // ---------- browser storage: separate from the main site's ----------
  var SHARED = { skipgc: 1 };                               // GoatCounter's "don't count me" stays shared
  var BLOCK = /^(lineshop\.cfb(url|key)|nflgrades\.ghtoken)$|token|secret/i;
  try {
    // the Potential bets pages write the grades page into themselves, so this script runs twice in one window: wrap storage only once,
    // or every key gets a second 'pub:' and the visitor's books are never found
    if (Storage.prototype.pubWrapped) throw 0;
    Object.defineProperty(Storage.prototype, 'pubWrapped', { value: true });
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
  // NFL bet card: same books; Action Network's NFL props feed lists theScore as book 4620
  window.publicBooksNFL = function () {
    var o = window.publicBooks(); if (o[4616]) { delete o[4616]; o[4620] = 'theScore Bet'; } return o;
  };
  // CBB Potential bets: theScore under both of its Action Network ids
  window.publicBooksCBB = function () {
    var o = window.publicBooks(); if (o[4616]) { o[4616] = 'theScore Bet'; o[4620] = 'theScore Bet'; } return o;
  };
  // names the main site's saved prices use for each book, to keep only the visitor's
  var BOOK_NAMES = { 68: ['DraftKings'], 69: ['FanDuel'], 75: ['BetMGM'], 49: ['Caesars'], 2988: ['Fanatics'], 79: ['bet365'], 71: ['BetRivers'],
    4616: ['theScore', 'theScore Bet'], 2724: ['Hard Rock', 'Hard Rock Bet'], novig: ['Novig'], kalshi: ['Kalshi'] };
  function okBook(name) {
    var n = String(name || '').toLowerCase(), mine = myBooks();
    return Object.keys(BOOK_NAMES).some(function (k) { return mine.indexOf(/^\d+$/.test(k) ? +k : k) >= 0 && BOOK_NAMES[k].some(function (x) { return x.toLowerCase() === n; }); });
  }
  // NFL pre-game board (nfl-data/pregame.json): prices saved by the main site's runs, cut down to the visitor's books
  function trimPregame(d) {
    (d.games || []).forEach(function (g) {
      (g.props || []).forEach(function (p) {
        var v = p.venues;
        if (v) {
          ['novig', 'kalshi', 'book'].forEach(function (k) { if (v[k] && !okBook(v[k].book)) delete v[k]; });
          var left = ['book', 'novig', 'kalshi'].map(function (k) { return v[k]; }).filter(Boolean)
            .sort(function (a, b) { return (b.edge == null ? -9 : b.edge) - (a.edge == null ? -9 : a.edge); });
          p.best = left[0] || null;
        } else if (p.best && !okBook(p.best.book)) p.best = null;
        if (!p.best || !(p.best.edge > 0)) { if (p.status === 'bet' || p.status === 'profitable') p.status = 'negative'; if (!p.best) p.price_ok = false; }
      });
    });
    return d;
  }
  // UFC: some books post a fight in another state's feed (FanDuel NY; Caesars NJ, NY, NC), as on the main site.
  window.publicUfcFallback = function (books) {
    var F = { 69: [69, 1006], 49: [49, 123, 1005, 3120], 79: [79, 2161], 71: [71, 972] }, o = {};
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
    if (PAGE === 'lines.html' && h === 'docs.google.com') return empty();         // "already placed" marks: the owner's bets, not yours
    if (h === 'api.novig.us' && !hasBook('novig')) return empty();                 // exchanges the visitor didn't pick under My books
    if (/kalshi/i.test(h + path) && !hasBook('kalshi')) return empty();
    if (u.origin === location.origin && path.indexOf(BASE) === 0 && path.indexOf(BASE + 'blog/') !== 0 && /\.(json|csv)$/i.test(path)) {   // the blog's own files stay here
      u = new URL(MAIN + path.slice(BASE.length) + u.search);
      if (/\.json$/i.test(path)) return realFetch(u.toString(), init).then(function (r) {   // SportsLine's own lines (sl_*): paid data, left out
        return r.ok ? r.text().then(function (s) {
          if (/nfl-data\/pregame\.json$/.test(path)) { try { s = JSON.stringify(trimPregame(JSON.parse(s))); } catch (e) {} }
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
    if (u.origin !== location.origin || u.pathname.indexOf(BASE) !== 0) return;
    el.dataset.pubRetry = '1'; el.src = MAIN + u.pathname.slice(BASE.length);
  }, true);

  // ---------- hide anything that writes to the owner's sheets or alerts ----------
  var css = document.createElement('style');
  css.textContent = '#cfbSet,#cfbOn,#alertsBox,.alertbox,.addcfb,.addbet,.addform,button.addcard,button.cancelcard,button.savecard,' +
    '#syncBox,#ghBox,[data-owner-only],section#analysts,' +
    '#v2t,#injwatch,#papertotals,#paperovers,.pub-paper{display:none!important}' +   // paper tests: main site only (Dec 18 2026), except the CBB spread and half trackers (Aidan, Dec 23 2026)
    (PAGE === 'ufc-edge.html' ? 'p.sl,.pub-hide{display:none!important}' : '') +
    '.pub-bar{background:#14152b;color:#c9cde0;border-bottom:1px solid #2c2e52;font:500 13px/1.4 "Barlow",system-ui,sans-serif;padding:7px 14px;text-align:center}' +
    '.pub-bar b{color:#ff8a3d}' +
    '.pub-foot{max-width:1100px;margin:28px auto 0;padding:14px 16px 28px;color:inherit;opacity:.8;font:13px/1.5 "Barlow",system-ui,sans-serif;border-top:1px solid #2c2e52}' +
    '.pub-books{margin:12px 0}.pub-books summary{cursor:pointer;font-weight:700}.pub-books .bk{display:flex;flex-wrap:wrap;gap:8px 14px;margin:10px 0}' +
    '.pub-books label{display:flex;align-items:center;gap:6px;font-size:15px}' +
    '.pub-blog{max-width:1100px;margin:14px auto;padding:0 14px;font:15px/1.45 "Barlow",system-ui,sans-serif}' +
    '.pub-blog .in{border:1px solid #2c2e52;border-radius:16px;padding:12px 14px;background:rgba(26,27,51,.92);color:#f4f6fb}' +
    '.pub-blog .hd{display:flex;align-items:center;gap:10px;justify-content:space-between;flex-wrap:wrap;margin-bottom:8px}' +
    '.pub-blog .hd b{font:400 24px/1 "Bebas Neue","Barlow Condensed",sans-serif;letter-spacing:.03em}' +
    '.pub-blog .hd a{color:#ff8a3d;font-weight:700;text-decoration:none;font-size:14px}' +
    '.pub-blog .ps{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:10px}' +
    '.pub-blog .p{display:flex;gap:10px;align-items:flex-start;text-decoration:none;color:inherit;border:1px solid #2c2e52;border-radius:12px;padding:10px;background:rgba(12,13,28,.6)}' +
    '.pub-blog .p:hover{border-color:#ff8a3d}' +
    '.pub-blog .p img{width:42px;height:42px;border-radius:50%;flex:none}' +
    '.pub-blog .k{font:700 12px/1.2 "Barlow Condensed",sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#9aa3b8}' +
    '.pub-blog .t{font-weight:700;margin:2px 0}' +
    '.pub-blog .bt{color:#ff8a3d;font-weight:700;font-size:13px;margin-top:3px}' +
    '.pub-blog .ai{font:700 10px/1 "Barlow Condensed",sans-serif;letter-spacing:.1em;border:1px solid #ff8a3d;color:#ff8a3d;border-radius:999px;padding:1px 6px;margin-left:4px;vertical-align:1px}';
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
  // "Why this bet" boxes (Dec 12 2026, AAtrain: "remove analysts from why this bet"): the reasons in his sheet often say who
  // picked a side. The public cards drop every sentence part about analysts and keep the model reasoning.
  var WHY_DROP = /analyst|SportsLine|Action Network|BetMMA|projection|tipster|\bpick(?:s|ed)?\b|\bcalls?\b|\bnobody\b|\bno one\b|\bexperts?\b|\bconsensus\b|\b(?:is|are) (?:all |both |also )?on\b|\bon (?:each|him|her|it|them)\b/i;
  function hasName(s) { return WHY_DROP.test(s) || (RX && new RegExp(RX.source).test(s)) || (SUR && new RegExp(SUR.source).test(s)); }
  function cleanWhyText(txt) {
    var out = [];
    txt.split(/(?<=[.!?])\s+(?=[A-Z(])/).forEach(function (sent) {
      if (!hasName(sent)) { out.push(sent); return; }
      // split into clauses, remembering each clause's separator ("; ", ", so ", ...) so kept neighbours read naturally
      var bits = sent.replace(/[.!?]\s*$/, '').split(/(;\s+|:\s+|,\s+(?:and\s+|but\s+|so\s+)?)/i), s = '', prevKept = false;
      for (var i = 0; i < bits.length; i += 2) {
        var c = bits[i], sep = i ? bits[i - 1] : '';
        if (hasName(c)) { prevKept = false; continue; }
        if (s && prevKept) s += sep; else if (s) s += /;/.test(sep) ? '; ' : ', ';
        s += c; prevKept = true;
      }
      s = s.replace(/^(?:and|but|so)\s+/i, '');
      if (s) out.push(s.charAt(0).toUpperCase() + s.slice(1) + '.');
    });
    return out.join(' ');
  }
  function cleanWhy(root) {
    if (!root || root.nodeType !== 1) return;
    all(root, 'details').forEach(function (d) {
      var sm = d.querySelector('summary'); if (!sm || !/^Why this bet/.test(sm.textContent.trim())) return;
      [].slice.call(d.children).forEach(function (el) {
        if (el === sm || el.dataset.pubwhy) return;
        var c = cleanWhyText(el.textContent.trim());
        if (!c) el.remove(); else { el.textContent = c; el.dataset.pubwhy = '1'; }
      });
      if (d.children.length <= 1) d.remove();
    });
  }
  var scrubBase = scrub;
  scrub = function (root) { scrubBase(root); if (root && root.nodeType === 1) cleanWhy(root); };
  window.publicScrub = scrub;

  // ---------- page furniture ----------
  var CARD_PAGES = /^(nfl|cfb|cbb|ufc|nba|nhl)(-history)?\.html$/;
  function furniture() {
    if (!framed && !document.getElementById('pubFoot')) {
      var f = document.createElement('footer'); f.id = 'pubFoot'; f.className = 'pub-foot';
      f.innerHTML = 'For entertainment and information, not betting advice. ' +
        'Bets and records on this site are AAtrain’s own, shown in units. Analyst picks are counted anonymously from public pick trackers. ' +
        '<br><a href="index.html" style="color:inherit">Home</a> \u00b7 <a href="about.html" style="color:inherit">About</a> \u00b7 ' +
        '<a href="about.html#privacy" style="color:inherit">Privacy</a> \u00b7 <a href="about.html#terms" style="color:inherit">Terms</a> \u00b7 ' +
        '<a href="about.html#help" style="color:inherit">Gambling help</a> \u00b7 ' +
        '<a href="https://x.com/AAtrainSports" target="_blank" rel="noopener" style="color:inherit">@AAtrainSports on X</a>';
      document.body.appendChild(f);
    }
    if (!framed && CARD_PAGES.test(PAGE) && !document.getElementById('pubBar')) {
      var b = document.createElement('div'); b.id = 'pubBar'; b.className = 'pub-bar';
      b.innerHTML = '<b>AAtrain’s tracked bets.</b> Every bet on this page is one AAtrain placed, sized in units. “Your” below means AAtrain’s card. Follow along, but bet your own way.';
      if (PAGE === 'nfl.html') {
        var nm = BOOKS.filter(function (x) { return myBooks().indexOf(x[0]) >= 0; }).map(function (x) { return x[1]; });
        b.innerHTML += '<br>Prices on the pre-game board are from your books only: ' + nm.join(', ') + '. <a href="lines.html" style="color:#ff8a3d">Change them in the Line Shop</a>.';
      }
      var nav = document.querySelector('.sn'); if (nav && nav.parentNode) nav.parentNode.insertBefore(b, nav.nextSibling); else document.body.insertBefore(b, document.body.firstChild);
    }
    if (!framed && /^(nba|nhl)-(grades|bets)\.html$/.test(PAGE) && !document.getElementById('pubBar')) {   // best lines (best-lines.js) come from the visitor's sportsbooks
      var gb = document.createElement('div'); gb.id = 'pubBar'; gb.className = 'pub-bar';
      var pb = window.publicBooks();
      gb.innerHTML = 'Best lines on graded bets are from your sportsbooks only: ' + Object.keys(pb).map(function (k) { return pb[k]; }).join(', ') + '. <a href="lines.html" style="color:#ff8a3d">Change them in the Line Shop</a>.';
      var gn = document.querySelector('.sn'); if (gn && gn.parentNode) gn.parentNode.insertBefore(gb, gn.nextSibling); else document.body.insertBefore(gb, document.body.firstChild);
    }
    if (!framed && SPORT_OF[PAGE] && !document.getElementById('pubBlog')) blogBox();
    if (PAGE === 'lines.html' && !document.getElementById('pubBooks')) booksPicker();
    if (PAGE === 'lines.html') trackButtons();
  }
  // ---------- Line Shop: "Track it" puts a bet in My tracker (tracker.html) at the price the visitor takes ----------
  function trackButtons() {
    [].forEach.call(document.querySelectorAll('#bets article.card.bet'), function (box) {
      var del = box.querySelector('[data-del]'); if (!del || box.querySelector('.pub-trk')) return;
      var b = document.createElement('button'); b.type = 'button'; b.className = 'pub-trk'; b.dataset.i = del.dataset.del;
      b.textContent = 'Track it'; b.title = 'Add this bet to My tracker';
      b.style.cssText = 'margin:8px 0 0;font:inherit;font-weight:700;border-radius:10px;border:1px solid #ff8a3d;background:transparent;color:inherit;padding:6px 12px;cursor:pointer';
      (box.querySelector('.more') || box).before(b);
    });
  }
  function readBets() { try { return JSON.parse(localStorage.getItem('lineshop.bets') || '[]'); } catch (e) { return []; } }
  var tname = function (t) { return t ? (t.display_name || t.full_name || '?') : '?'; };
  function etYMD(d) { var p = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(d);
    var g = function (x) { return p.find(function (y) { return y.type === x; }).value; }; return g('year') + g('month') + g('day'); }
  document.addEventListener('click', function (e) {
    var open = e.target.closest && e.target.closest('.pub-trk'); var go = e.target.closest && e.target.closest('.pub-trk-go'); var x = e.target.closest && e.target.closest('.pub-trk-x');
    if (x) { x.closest('.pub-trk-f').remove(); return; }
    if (open) {
      if (open.nextElementSibling && open.nextElementSibling.classList.contains('pub-trk-f')) return;
      var box = open.closest('article'), best = box.querySelector('tr.top1') || box.querySelector('tbody tr');
      var cell = function (i) { return best && best.cells[i] ? best.cells[i] : null; };
      var book = cell(0) ? (cell(0).firstChild && cell(0).firstChild.nodeType === 3 ? cell(0).firstChild.nodeValue : cell(0).textContent).trim() : '';
      var odds = cell(2) ? parseFloat(cell(2).textContent.replace(/[^\d+\-.]/g, '')) : '';
      var line = cell(1) ? parseFloat(cell(1).textContent.replace(/[^\d+\-.]/g, '')) : NaN;
      var rk = /risk ([\d.]+)u/.exec(box.textContent || ''); var risk = rk ? rk[1] : '1';
      var f = document.createElement('div'); f.className = 'pub-trk-f';
      f.style.cssText = 'display:flex;flex-wrap:wrap;gap:8px;align-items:end;margin:8px 0';
      var inp = 'style="width:110px;font:inherit;padding:6px 8px;border-radius:8px;border:1px solid #2c2e52;background:transparent;color:inherit"';
      f.innerHTML = '<label style="font-size:13px">Book<br><input class="tb" ' + inp + '></label>' +
        '<label style="font-size:13px">Line<br><input class="tl" type="number" step="0.5" ' + inp + '></label>' +
        '<label style="font-size:13px">Odds<br><input class="to" type="number" ' + inp + '></label>' +
        '<label style="font-size:13px">Units risked<br><input class="tr" type="number" step="0.1" min="0" ' + inp + '></label>' +
        '<button type="button" class="pub-trk-go" style="font:inherit;font-weight:700;border-radius:8px;border:0;background:#ff8a3d;color:#1b0d03;padding:7px 12px;cursor:pointer">Add to My tracker</button>' +
        '<button type="button" class="pub-trk-x" style="font:inherit;border-radius:8px;border:1px solid #2c2e52;background:transparent;color:inherit;padding:7px 12px;cursor:pointer">Cancel</button>' +
        '<span class="hint pub-trk-m" style="flex-basis:100%"></span>';
      f.querySelector('.tb').value = book; f.querySelector('.to').value = isNaN(odds) ? '' : odds; f.querySelector('.tr').value = risk;
      if (isNaN(line)) f.querySelector('.tl').closest('label').style.display = 'none'; else f.querySelector('.tl').value = line;
      f.dataset.i = open.dataset.i; open.after(f); return;
    }
    if (!go) return;
    var fm = go.closest('.pub-trk-f'), bet = readBets()[+fm.dataset.i], m = fm.querySelector('.pub-trk-m');
    var odds2 = parseFloat(fm.querySelector('.to').value), risk2 = parseFloat(fm.querySelector('.tr').value), line2 = parseFloat(fm.querySelector('.tl').value);
    if (!odds2 || Math.abs(odds2) < 100 || !(risk2 > 0)) { m.textContent = 'Enter the odds (like -110) and the units you risked.'; return; }
    var art = fm.closest('article'), pick = art.querySelector('.pick'), game = art.querySelector('.game');
    var t = { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 7), created: Date.now(), odds: odds2, risk: risk2,
      book: fm.querySelector('.tb').value.trim(), note: '', result: 'pending', source: 'lineshop', market: 'other',
      desc: (pick ? pick.textContent : '').replace(/\s+/g, ' ').trim() };
    if (bet) {
      t.league = bet.league;
      var g = bet.snap && bet.snap.g;
      if (g) {
        var team = function (id) { return (g.teams || []).find(function (x) { return x.id === id; }); };
        t.gameId = g.id; t.start = g.start_time; t.date = etYMD(new Date(g.start_time));
        t.away = tname(team(g.away_team_id)); t.home = tname(team(g.home_team_id));
        var mk = bet.market;
        if (['spread', 'total', 'moneyline', 'teamtotal', 'method', 'finish', 'distance'].indexOf(mk) >= 0) {
          t.market = mk; t.period = bet.period || '';
          if (mk === 'spread' || mk === 'moneyline' || mk === 'teamtotal' || mk === 'method') { t.sideId = bet.side; t.sideName = tname(team(bet.side)); }
          if (mk === 'total' || mk === 'distance') t.ou = bet.side;
          if (mk === 'teamtotal') t.ou = bet.ou;
          if (mk === 'method' || mk === 'finish') t.kind = bet.kind;
          if (mk === 'spread' || mk === 'total' || mk === 'teamtotal') { t.line = isNaN(line2) ? bet.line : line2; if (t.line == null || isNaN(t.line)) t.market = 'other'; }
          if (t.market !== 'other') delete t.desc;
        }
      }
    } else { t.league = 'other'; if (game) t.desc += ' (' + game.textContent.replace(/\s+/g, ' ').trim() + ')'; }
    try {
      var all = JSON.parse(localStorage.getItem('tracker.bets') || '[]'); all.unshift(t); localStorage.setItem('tracker.bets', JSON.stringify(all));
      fm.innerHTML = '<span class="hint">Added to <a href="tracker.html" style="color:inherit">My tracker</a> ✓</span>';
    } catch (err) { m.textContent = 'Could not save: this browser is blocking storage.'; }
  });
  // ---------- the AI writers' latest posts for this page's sport (blog.html) ----------
  var SPORT_OF = { 'nfl.html': 'nfl', 'nfl-grades.html': 'nfl', 'cfb.html': 'ncaaf', 'cfb-grades.html': 'ncaaf', 'cfb-week.html': 'ncaaf',
    'cbb.html': 'ncaab', 'cbb-grades.html': 'ncaab', 'ufc.html': 'ufc' };
  var blogLoading = false;
  function blogBox() {
    if (blogLoading) return; blogLoading = true;
    var sport = SPORT_OF[PAGE], e = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
    Promise.all([realFetch(BASE + 'blog/index.json', { cache: 'no-cache' }).then(function (r) { return r.json(); }),
      realFetch(BASE + 'blog/writers.json', { cache: 'no-cache' }).then(function (r) { return r.json(); })]).then(function (res) {
      var W = {}; (res[1].writers || []).forEach(function (w) { W[w.id] = w; });
      var posts = (res[0].posts || []).filter(function (p) { return p.sport === sport || p.sport === 'all'; })
        .sort(function (a, b) { return String(b.published || b.date).localeCompare(String(a.published || a.date)); }).slice(0, 3);
      var writer = (res[1].writers || []).find(function (w) { return w.sport === sport; });
      if (!posts.length || document.getElementById('pubBlog')) return;
      var KIND = { preview: 'Preview', recap: 'Recap', edges: 'Weekly edges' };
      var d = document.createElement('section'); d.id = 'pubBlog'; d.className = 'pub-blog';
      d.innerHTML = '<div class="in"><div class="hd"><b>' + (writer ? e(writer.icon) + ' ' + e(writer.name) + '<span class="ai">AI</span> on the blog' : 'From the AI writers') + '</b>' +
        '<a href="blog.html' + (writer ? '?w=' + e(writer.id) : '') + '">All posts \u2192</a></div><div class="ps">' +
        posts.map(function (p) {
          var w = W[p.writer] || {}, day = p.date ? new Date(p.date + 'T12:00:00').toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }) : '';
          return '<a class="p" href="blog.html?p=' + encodeURIComponent(p.slug) + '">' + (w.avatar ? '<img src="' + e(w.avatar) + '" alt="">' : '') +
            '<div><div class="k">' + e(KIND[p.kind] || p.kind) + ' \u00b7 ' + e(day) + '</div><div class="t">' + e(p.title) + '</div>' +
            ((p.aatrain_bets || []).length ? '<div class="bt">\ud83c\udfaf AAtrain\u2019s bets: ' + p.aatrain_bets.map(e).join(' \u00b7 ') + '</div>' : '') + '</div></a>';
        }).join('') + '</div></div>';
      var after = document.getElementById('pubBar') || document.querySelector('.sn');
      if (after && after.parentNode) after.parentNode.insertBefore(d, after.nextSibling); else document.body.insertBefore(d, document.body.firstChild);
    }).catch(function () { blogLoading = false; });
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

  // ---------- paper tests stay on the main site (Dec 18 2026) ----------
  // NHL grades: the "Paper test" heading and everything after it in that block; Arb finder: the Paper test card
  function dropPaper() {
    [].forEach.call(document.querySelectorAll('h2'), function (h) {
      if (!/^\s*Paper tests?\b/i.test(h.textContent || '') || h.classList.contains('pub-paper')) return;
      var sec = h.closest('section.card');
      if (sec && sec.querySelector('h2') === h) { sec.classList.add('pub-paper'); return; }
      for (var n = h; n; n = n.nextElementSibling) n.classList.add('pub-paper');
    });
  }
  var queued = [], timer = 0;
  function flush() { timer = 0; var q = queued; queued = []; q.forEach(function (n) { if (n.isConnected !== false) scrub(n); }); dropPaper(); }
  function start() {
    furniture(); scrub(document.body); dropPaper();
    new MutationObserver(function (ms) {
      ms.forEach(function (m) {
        if (m.type === 'characterData') queued.push(m.target);
        else m.addedNodes.forEach(function (n) { if (n.id !== 'pubFoot' && n.id !== 'pubBar' && n.id !== 'pubBlog') queued.push(n); });
      });
      if (!timer) timer = setTimeout(flush, 0);
      if (!document.getElementById('pubFoot') || PAGE === 'lines.html') furniture();
    }).observe(document.body, { childList: true, subtree: true, characterData: true });
  }
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
