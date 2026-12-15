#!/usr/bin/env python3
"""Build the public edition of AAtrain Sports from a prop-card checkout.

    python3 tools/build_public.py <prop-card checkout> <this repo>

Copies prop-card's pages (not its workflows, scripts or the Maker Lab; the golf tracker was added Dec 10 2026), puts public-names.js and public.js
first on every page, and makes the per-page changes below. Run every 3 hours by .github/workflows/sync.yml, so changes made
to the main site carry over. A change that no longer matches the main site's code is reported, not fatal.
"""
import glob, json, os, re, shutil, sys, unicodedata

SRC, OUT = sys.argv[1], sys.argv[2]
SKIP_TOP = {'.git', 'x', '.github', 'tools', 'README.md', 'index.html', 'tracker.html', 'blog.html', 'post.html', 'blog', 'wrangler.jsonc', 'worker', '.assetsignore', 'maker.html', 'golf-data', 'golfers',   # golf data and photos load live from the main site (public.js)
            'experts.json', 'experts.js', 'blog-requests', 'blog-it.js', 'blog-drafts', 'blog-editor.html'}
# Dec 14 2026 (AAtrain): the public site shows what can be bet, not AAtrain's own bets. His bet cards and bet history pages
# are not copied; each old address forwards to that sport's model page so old links still work.
BET_PAGES = {'cfb.html': 'cfb-week.html', 'cbb.html': 'cbb-bets.html', 'nba.html': 'nba-bets.html', 'nhl.html': 'nhl-bets.html',
             'ufc.html': 'ufc-edge.html', 'nfl-history.html': 'model-history.html#nfl', 'cfb-history.html': 'model-history.html#cfb', 'cbb-history.html': 'model-history.html#cbb'}
SKIP_TOP |= set(BET_PAGES) | {'model-history.html'}   # model-history.html: this repo's own page (the models' graded picks)
OWN = {'x', 'model-history.html', 'public.js', 'public-names.js', 'index.html', 'tracker.html', 'blog.html', 'post.html', 'blog', 'wrangler.jsonc', 'worker', '.assetsignore', 'tools', '.github', '.git', 'README.md', '.nojekyll'}   # this repo's own files
SKIP_FILES = ['nfl-data/expert_props_log.csv']
SITE = 'https://aatrainsports.aatrain.workers.dev/'

EDITS = {
    'site-nav.js': [
        (re.compile(r",?\s*\{ href: 'blog-editor\.html'[^}]*\}"), ''),   # private blog editor (Dec 9 2026)
        (re.compile(r",?\s*\{ href: 'maker\.html'[^}]*\}"), ''),
        ("desc: 'Best price across your books, Novig and Kalshi'", "desc: 'Best price across the books you pick, Novig and Kalshi'"),
        ("desc: 'Your graded NFL bets by week'", "desc: \"AAtrain's graded NFL bets by week\""),
        ("desc: 'Your graded CFB bets by week'", "desc: \"AAtrain's graded CFB bets by week\""),
        ("desc: 'Your graded CBB bets by day'", "desc: \"AAtrain's graded CBB bets by day\""),
        ("'propcard:last'", "'aapublic:last'"),
        # no bet cards or bet history: each sport lists only what can be bet (Dec 14 2026)
        (re.compile(r",?\s*\{ href: '(?:cfb|cbb|nba|nhl|ufc)\.html(?:#[a-z]*)?'[^}]*\}"), ''),
        (re.compile(r",?\s*\{ href: '(?:nfl|cfb|cbb)-history\.html'[^}]*\}"), ''),
        (re.compile(r"pages: \[\s*,"), 'pages: ['),   # a list whose first page was removed
        (re.compile(r"\{ href: 'nfl\.html', label: 'Bet card', desc: '[^']*' \}"), "{ href: 'nfl.html', label: 'Pre-game board', desc: \"This week's player props and game lines the model rates, priced at your books\" }"),
        (re.compile(r"(\{ id: 'ufc', label: 'UFC', icon: '[^']*', pages: \[)"), "\\1\n      { href: 'ufc-edge.html', label: 'Edge sheet', desc: 'Fight-by-fight model odds, the plays and backtested angles' }"),
        ("    { id: 'tools', label: 'Tools',", "    { id: 'record', label: 'Model record', icon: '\\ud83d\\udcc8', pages: [\n      { href: 'model-history.html', label: 'Model record', desc: 'Every pick the models logged before the game, graded' } ] },\n    { id: 'blog', label: 'Blog', icon: '\\ud83d\\udcf0', pages: [\n      { href: 'blog.html', label: 'AI writers', desc: 'Previews, recaps and weekly edges from the models' } ] },\n    { id: 'tools', label: 'Tools',"),
        ("desc: 'Best price across the books you pick, Novig and Kalshi' }", "desc: 'Best price across the books you pick, Novig and Kalshi' },\n      { href: 'tracker.html', label: 'My tracker', desc: 'Track your own bets: record, units, ROI and CLV' }"),
    ],
    'lines.html': [
        ("const AN_BOOKS = {69:'FanDuel', 75:'BetMGM', 49:'Caesars', 2988:'Fanatics'};", "const AN_BOOKS = window.publicBooks ? window.publicBooks() : {69:'FanDuel', 75:'BetMGM', 49:'Caesars', 2988:'Fanatics'};   // public edition: the visitor's own books (public.js)"),
        ("const PER_BOOKS = Object.assign({}, AN_BOOKS, {4616:'theScore'});", "const PER_BOOKS = Object.assign({}, AN_BOOKS);"),
        ("const UFC_FALLBACK = { 69: [69, 1006], 75: [75], 49: [49, 123, 1005, 3120], 2988: [2988], 4616: [4616] };", "const UFC_FALLBACK = window.publicUfcFallback ? window.publicUfcFallback(AN_BOOKS) : { 69: [69, 1006], 75: [75], 49: [49, 123, 1005, 3120], 2988: [2988] };"),
        ("'69,75,49,2988,4616'", "Object.keys(AN_BOOKS).join(',')"),
        ("sl: tx(a.querySelector('.sl')).replace(/^SportsLine:\\s*/, '')", "sl: ''"),
        ("FanDuel, BetMGM, Caesars and Fanatics (from Action Network's public odds)", "the sportsbooks you pick under My books (from Action Network's public odds)"),
    ],
}
SL_COLS = re.compile(r"\n[ \t]*\{k:'sl(?:_s)?',h:'SportsLine',[^\n]*\},[ \t]*(?=\n)")   # SportsLine's own lines: paid data, not shown here
for f in ('cfb-week.html', 'cfb-grades.html'):
    EDITS.setdefault(f, []).append((SL_COLS, ''))
EDITS['nfl.html'] = [   # the NFL bet card prices only at the visitor's books (Line Shop "My books")
    ("const MKT_BOOKS = { 69: 'FanDuel', 75: 'BetMGM', 49: 'Caesars', 2988: 'Fanatics', 4620: 'theScore Bet' }", "const MKT_BOOKS = window.publicBooksNFL ? window.publicBooksNFL() : { 69: 'FanDuel', 75: 'BetMGM', 49: 'Caesars', 2988: 'Fanatics', 4620: 'theScore Bet' }"),
    ("const MYB = { 69: 'FanDuel', 75: 'BetMGM', 49: 'Caesars', 2988: 'Fanatics', 4620: 'theScore Bet' }", "const MYB = window.publicBooksNFL ? window.publicBooksNFL() : { 69: 'FanDuel', 75: 'BetMGM', 49: 'Caesars', 2988: 'Fanatics', 4620: 'theScore Bet' }"),
]
EDITS['cbb-grades.html'] = [   # Potential bets: prices only at the visitor's books
    ("const BOOKN={69:'FanDuel',75:'BetMGM',49:'Caesars',2988:'Fanatics',4616:'theScore Bet',4620:'theScore Bet'};", "const BOOKN=window.publicBooksCBB?window.publicBooksCBB():{69:'FanDuel',75:'BetMGM',49:'Caesars',2988:'Fanatics',4616:'theScore Bet',4620:'theScore Bet'};"),
    ("bookIds=15,30,69,75,49,2988,4616,4620&", "bookIds=15,30,'+Object.keys(BOOKN).join(',')+'&"),
]
EDITS['cfb-week.html'] += [
    ("const AN_BOOKS = [69, 75, 49, 2988];", "const AN_BOOKS = window.publicBooks ? Object.keys(window.publicBooks()).map(Number) : [69, 75, 49, 2988];   // the visitor's books"),
    ("the most common line at FanDuel, BetMGM, Caesars and Fanatics, the same one the Line Shop shows", "the most common line at the books you picked in the Line Shop"),
]
# NFL: only the pre-game board (what the model rates this week); AAtrain's own slips and graded bets are hidden (public.js)
EDITS['nfl.html'] += [
    ('<h1 id="title">This week\'s card</h1>', '<h1 id="title">Pre-game board</h1>'),
    ("bet: ['bet', 'The bet']", "bet: ['bet', 'Top play']"),
]
# UFC Edge Sheet: AAtrain's own bets (with dollar amounts) and bet history are left out
EDITS['ufc-edge.html'] = [
    (re.compile(r'<section id="my-bets">.*?</section>\s*', re.S), ''),
    (re.compile(r'<!--BET-HISTORY-->.*?<!--/BET-HISTORY-->\s*', re.S), ''),
]
# CBB Potential bets: no "On card" (AAtrain's card) notes or Add buttons
EDITS['cbb-grades.html'] += [
    ("const onCard=done.length?", "const onCard=false&&done.length?"),
    ("'<span class=\"mut\" style=\"font-size:12px\">connect this device in the Line Shop to add</span>'", "''"),
    ("<th>Analysts with it</th><th>Card</th>", "<th>Analysts with it</th><th></th>"),
    ("On card (no edge at today’s line)", "No edge at today’s line"),
]
EDITS['cfb-week.html'] += [
    (", <b>SportsLine</b> theirs (green when they agree)", ''),
    (" SportsLine is green when it agrees.", ''),
]


def names(src):
    """Analyst names the pages can show: from the main site's analyst lists and records."""
    out = set()
    try:
        raw = json.load(open(os.path.join(src, 'tools', 'experts_raw.json'), encoding='utf-8'))
        for n, u, *_ in raw.get('an', []): out.update([n, u])
        out.update(raw.get('sl', {}).keys())
    except Exception as e:
        print('WARN experts_raw.json:', e)
    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ('an', 'sl') and isinstance(v, dict):
                    out.update(n for n in v if isinstance(n, str) and not re.fullmatch(r'[\d.\-]+', n))
                walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    for f in glob.glob(os.path.join(src, 'tools', '*records*.json')):
        try: walk(json.load(open(f, encoding='utf-8')))
        except Exception as e: print('WARN', f, e)
    clean = set()
    for n in out:
        n = ''.join(c for c in n if unicodedata.category(c)[0] in 'LNZP' or c in "'.&-").strip(' .')
        if len(n) > 1: clean.add(n)
    # a name that is also a player or fighter on the site is only replaced when it is a whole label, never inside a sentence
    people = set()
    for f in glob.glob(os.path.join(src, 'headshots', '**', '*.json'), recursive=True) + [os.path.join(src, 'ufc-fighters.json')]:
        try: people.update(re.findall(r'"([A-Z][A-Za-z.\'\-]+(?: [A-Z][A-Za-z.\'\-]+)+)"', open(f, encoding='utf-8').read()))
        except Exception: pass
    multi = sorted(n for n in clean if ' ' in n and n not in people)
    exact = sorted(n for n in clean if ' ' not in n or n in people)
    clash = sorted(n for n in clean if n in people)
    if clash: print('names also used by players (whole-label only):', ', '.join(clash))
    # surnames alone, for the UFC Edge Sheet only (it names analysts by surname); never a fighter's surname
    fighters = set()
    try: fighters = {w for n in re.findall(r'"([A-Z][^"]{2,40})"', open(os.path.join(src, 'ufc-fighters.json'), encoding='utf-8').read()) for w in n.split()}
    except Exception: pass
    generic = {'Analytics', 'Bets', 'Bomb', 'Cash', 'Community', 'Dream', 'Express', 'Five', 'Friend', 'Gear', 'Insider', 'Island',
               'Labs', 'Lunch', 'Pack', 'Show', 'Podcast', 'Props', 'Picks', 'Office', 'Owner', 'Rankings', 'Trends', 'Weave', 'Science',
               'Savant', 'Guy', 'Pro', 'Don', 'Propfessor', 'Degenerate', 'Degenerates', 'Refund', 'Wins', 'Live', 'Elite', 'Goodell', 'Network'}
    person = re.compile(r"^[A-Z][a-z]+\.? (?:Mc|Mac|Di|De|La )?[A-Z][A-Za-z']+$")
    sur = sorted({n.split()[-1] for n in multi if person.match(n) and len(n.split()[-1]) > 3} - fighters - generic)
    return {'multi': multi, 'exact': exact, 'surnames': sur}


def strip_owner_comments(t):
    """Drop code / HTML comments that quote the main site's owner (they're notes for him, not visitors)."""
    t = re.sub(r'<!--(?:(?!-->).)*?\bAidan\b.*?-->', '', t, flags=re.S)
    t = t.replace('<script src="blog-it.js" defer></script>\n', '')   # the Blog it button is only on the private site
    t = re.sub(r'(?m)^[ \t]*/\*(?:(?!\*/).)*?\bAidan\b.*?\*/[ \t]*\n', '', t, flags=re.S)
    t = re.sub(r'(?m)^[ \t]*//[^\n]*\bAidan\b[^\n]*\n', '', t)
    t = re.sub(r'(?m)(?<=[;{},)\]])[ \t]+//[^\n\'"`]*\bAidan\b[^\n\'"`]*$', '', t)
    return t


# "How it plays out" boxes on the UFC Edge Sheet (Dec 12 2026) are written from the analysts' picks. The public copy keeps
# only the fight flow and the model's numbers: sentences about who picked whom, and source tags in the headline, are dropped.
HOWGO_DROP = re.compile(r"analyst|SportsLine|Action Network|BetMMA|projection|tipster|\bpicks?\b|\bpicked\b|\(\d+(?:\.\d+)?u\)|"
                        r"\b(?:is|are) (?:all |both )?on\b|\btakes?\b|\bnobody\b|\bdissent|\blong shot\b", re.I)
def public_howgo(t):
    import html as _h
    def fix(m):
        head, para = m.group(1), m.group(2)
        head = re.sub(r"\s*\((?:SportsLine|Action Network|analysts?|BetMMA|Marley|Ward|lean from the analysts)[^)]*\)", "", head)
        head = re.sub(r"\s*\(analysts\)", "", head)
        sents = re.split(r"(?<=[.!?])\s+(?=[A-Z])", para)
        keep = [s for s in sents if not HOWGO_DROP.search(s) and not (PUBLIC_RX and PUBLIC_RX.search(s))]
        return '<div class="howgo"><b>How it plays out: ' + head + '</b><p>' + ' '.join(keep) + '</p></div>'
    return re.sub(r'<div class="howgo"><b>How it plays out: (.*?)</b><p>(.*?)</p></div>', fix, t, flags=re.S)
PUBLIC_RX = None

def main():
    os.makedirs(OUT, exist_ok=True)
    for name in os.listdir(OUT):          # clear the last copy (keep this repo's own files)
        if name in OWN: continue
        p = os.path.join(OUT, name)
        shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
    for name in os.listdir(SRC):
        if name in SKIP_TOP: continue
        s, d = os.path.join(SRC, name), os.path.join(OUT, name)
        shutil.copytree(s, d, symlinks=True) if os.path.isdir(s) else shutil.copy2(s, d)
    for f in SKIP_FILES:                  # data that names analysts: pages read it live from the main site anyway
        if os.path.exists(os.path.join(OUT, f)): os.remove(os.path.join(OUT, f))
    open(os.path.join(OUT, '.nojekyll'), 'w').close()
    for old, to in BET_PAGES.items():    # retired bet pages: forward to the sport's model page
        open(os.path.join(OUT, old), 'w', encoding='utf-8').write(
            f'<!doctype html><meta charset="utf-8"><title>AAtrain Sports</title><meta http-equiv="refresh" content="0; url={to}">'
            f'<link rel="canonical" href="{to}"><script>location.replace("{to}"+("{to}".indexOf("#")<0?location.hash:""))</script><p><a href="{to}">Continue</a></p>\n')
    with open(os.path.join(OUT, 'public-names.js'), 'w', encoding='utf-8') as fh:
        fh.write('// Generated by tools/build_public.py: analyst names the pages may show, so public.js can hide them.\n')
        fh.write('window.PUBLIC_NAMES = ' + json.dumps(names(SRC), ensure_ascii=False) + ';\n')
    global PUBLIC_RX
    _n = names(SRC); _all = [x for k in ('multi', 'exact', 'surnames') for x in _n.get(k, []) if len(x) > 2]
    PUBLIC_RX = re.compile(r'(?<![A-Za-z])(' + '|'.join(map(re.escape, sorted(_all, key=len, reverse=True))) + r')(?![A-Za-z])') if _all else None
    _pe = os.path.join(OUT, 'ufc-edge.html')
    if os.path.exists(_pe):
        _t = open(_pe, encoding='utf-8').read(); open(_pe, 'w', encoding='utf-8').write(public_howgo(_t))
    warn = []
    for f, edits in EDITS.items():
        p = os.path.join(OUT, f)
        if not os.path.exists(p): warn.append(f'{f}: missing'); continue
        t = open(p, encoding='utf-8').read()
        for old, new in edits:
            if isinstance(old, re.Pattern): t, n = old.subn(new, t)
            else: n = t.count(old); t = t.replace(old, new)
            if not n: warn.append(f'{f}: no match for {str(getattr(old, "pattern", old))[:70]!r}')
        open(p, 'w', encoding='utf-8').write(t)
    for f in os.listdir(OUT):
        if not (f.endswith('.html') or f.endswith('.js')) or f in OWN or f in BET_PAGES or f == 'public-names.js': continue
        p = os.path.join(OUT, f); t = open(p, encoding='utf-8').read()
        t = strip_owner_comments(t)
        t = re.sub(r"\bAidan's\b", "AAtrain's", t)
        if f.endswith('.html'):
            title = (re.search(r'<title>(.*?)</title>', t, re.S) or [None, 'AAtrain Sports'])[1].strip()
            og = ('<script src="public-names.js"></script><script src="public.js"></script>'
                  f'<meta property="og:title" content="{title}"><meta property="og:site_name" content="AAtrain Sports">'
                  '<meta property="og:description" content="Free betting models, team grades, playoff sims and a line shop: what the models say is worth betting.">'
                  f'<meta property="og:image" content="{SITE}aatrain-sports-logo.png"><meta name="twitter:card" content="summary">')
            t, n = re.subn(r'(<head[^>]*>)', lambda m: m.group(1) + '\n' + og, t, count=1, flags=re.I)
            if not n: warn.append(f'{f}: no <head>')
            # analyst lists change weekly: always the main site's copy
            t = t.replace('<script src="experts.js"></script>', '<script src="https://23aatrain.github.io/prop-card/experts.js"></script>')
        open(p, 'w', encoding='utf-8').write(t)
    print('\n'.join(['WARN ' + w for w in warn]) or 'all edits applied')


main()
