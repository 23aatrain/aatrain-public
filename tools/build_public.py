#!/usr/bin/env python3
"""Build the public edition of AAtrain Sports from a prop-card checkout.

    python3 tools/build_public.py <prop-card checkout> <this repo>

Copies prop-card's pages (not its workflows, scripts or the Maker Lab; the golf tracker was added Dec 10 2026), puts public-names.js and public.js
first on every page, and makes the per-page changes below. Run every 3 hours by .github/workflows/sync.yml, so changes made
to the main site carry over. A change that no longer matches the main site's code is reported, not fatal.
"""
import glob, json, os, re, shutil, sys, unicodedata

SRC, OUT = sys.argv[1], sys.argv[2]
# Paper tests stay on the main site only (Aidan, Dec 30 2026: "remove paper tests from my public GitHub site"; this ended the
# Dec 23 2026 exception for the CBB and WCBB ones). Whole pages that are paper tests become a redirect, so old links still work.
PAPER_PAGES = {'wcbb-bets.html': 'wcbb-grades.html', 'nba-props.html': 'nba-bets.html', 'skeptic.html': 'index.html'}
PAPER_SCRIPTS = {'cbb-spreads-v2.js', 'cbb-halves.js', 'nba-v2.js', 'nba-1h.js'}
SKIP_TOP = {'.git', 'x', '.github', 'tools', 'README.md', 'index.html', 'tracker.html', 'blog.html', 'post.html', 'about.html', 'og-card.png', 'blog', 'wrangler.jsonc', 'worker', '.assetsignore', 'maker.html', 'golf-data', 'golfers',   # golf data and photos load live from the main site (public.js)
            *PAPER_PAGES, *PAPER_SCRIPTS, 'experts.json', 'experts.js', 'blog-requests', 'blog-it.js', 'blog-drafts', 'blog-editor.html'}
OWN = {'x', 'public.js', 'public-names.js', 'index.html', 'tracker.html', 'blog.html', 'post.html', 'about.html', 'og-card.png', 'blog', 'wrangler.jsonc', 'worker', '.assetsignore', 'tools', '.github', '.git', 'README.md', '.nojekyll'}   # this repo's own files
SKIP_FILES = ['nfl-data/expert_props_log.csv', 'cbb-data/paper_overs.json', 'cbb-data/paper_totals.json', 'cbb-data/paper_spreads.json', 'nba-data/props']
SITE = 'https://aatrainsports.aatrain.workers.dev/'

EDITS = {
    'site-nav.js': [
        (re.compile(r",?\s*\{ href: 'blog-editor\.html'[^}]*\}"), ''),   # private blog editor (Dec 9 2026)
        (re.compile(r",?\s*\{ href: 'maker\.html'[^}]*\}"), ''),
        ("desc: 'Future edges, totals and injury plays'", "desc: 'Upcoming games with model lines, total edges and the backtest'"),
        (re.compile(r"\n\s*\{ href: 'wcbb-bets\.html'[^}]*\},"), ''),   # paper tests
        (re.compile(r",\s*\{ href: 'nba-props\.html'[^}]*\}"), ''),
        (re.compile(r"\n  // Skeptic check: a paper test.*?\}\); \}\);", re.S), ''),
        ("desc: 'Best price across your books, Novig and Kalshi'", "desc: 'Best price across the books you pick, Novig and Kalshi'"),
        ("desc: 'Your graded NFL bets by week'", "desc: \"AAtrain's graded NFL bets by week\""),
        ("desc: 'Your graded CFB bets by week'", "desc: \"AAtrain's graded CFB bets by week\""),
        ("desc: 'Your graded CBB bets by day'", "desc: \"AAtrain's graded CBB bets by day\""),
        ("'propcard:last'", "'aapublic:last'"),
        ("    { id: 'tools', label: 'Tools',", "    { id: 'blog', label: 'Blog', icon: '\\ud83d\\udcf0', pages: [\n      { href: 'blog.html', label: 'AI writers', desc: 'Previews, recaps and weekly edges from the models' } ] },\n    { id: 'tools', label: 'Tools',"),
        ("desc: 'Best price across the books you pick, Novig and Kalshi' }", "desc: 'Best price across the books you pick, Novig and Kalshi' },\n      { href: 'tracker.html', label: 'My tracker', desc: 'Track your own bets: record, units, ROI and CLV' }"),
    ],
    'lines.html': [
        # patterns, not exact text: the main site's book list changes (Dec 12 2026 it grew to 8 and the visitors' picks silently stopped applying)
        (re.compile(r"const AN_BOOKS = (\{69:'FanDuel'[^}]*\});"), r"const AN_BOOKS = window.publicBooks ? window.publicBooks() : \1;   // public edition: the visitor's own books (public.js)"),
        ("const PER_BOOKS = Object.assign({}, AN_BOOKS, {4616:'theScore'});", "const PER_BOOKS = Object.assign({}, AN_BOOKS);"),
        (re.compile(r"const UFC_FALLBACK = (\{ 69: \[69[^}]*\});"), r"const UFC_FALLBACK = window.publicUfcFallback ? window.publicUfcFallback(AN_BOOKS) : \1;"),
        ("sl: tx(a.querySelector('.sl')).replace(/^SportsLine:\\s*/, '')", "sl: ''"),
        (re.compile(r"FanDuel, [A-Za-z0-9, ]+ and [A-Za-z ]+ \(from Action Network's public odds\)"), "the sportsbooks you pick under My books (from Action Network's public odds)"),
    ],
}
EDITS['lines.html'].append(('<p class="hint">No bets yet. Add some above.</p>',
    '<p class="hint">No bets yet. Type one above, like <b>Duke -12.5</b>, and tap Add bets. Or open Upcoming games and tap a game to see every line.</p>'))
EDITS.setdefault('cfb-history.html', []).append(("From your CFB Bets 2026 sheet, Week 11 on.", "These bets start at Week 11 of 2026, when AAtrain began using the AI models for college football. Earlier bets aren’t included."))
EDITS['best-lines.js'] = [   # NBA and NHL potential bets: best line only at the visitor's books (Dec 16 2026)
    (re.compile(r"const BOOKS = (\{69:'FanDuel'[^}]*\});"), r"const BOOKS = window.publicBooks ? window.publicBooks() : \1;"),
    ("No book is at a playable price right now", "None of your books is at a playable price right now"),
    ("no sportsbook price posted yet", "no price posted at your books yet"),
]
SL_COLS = re.compile(r"\n[ \t]*\{k:'sl(?:_s)?',h:'SportsLine',[^\n]*\},[ \t]*(?=\n)")   # SportsLine's own lines: paid data, not shown here
for f in ('cfb-week.html', 'cfb-history.html', 'cfb-grades.html'):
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
# Paper tests are not shown on the public site (see PAPER_PAGES). Sections other code still writes to are hidden with .pub-paper
# (public.js), which also hides the rest by id in case the main site's markup changes and a pattern here stops matching.
EDITS['arb.html'] = [
    ("Everything on this page, the paper test included, uses", "Everything on this page uses"),
    ('<section class="card"><h2>Paper test</h2>', '<section class="card pub-paper"><h2>Log</h2>'),
]
EDITS['nba-grades.html'] = [
    (re.compile(r'<!-- Paper tests[^>]*-->\s*<section class="band" id="v2t"[^>]*></section>\s*'), ''),
    (re.compile(r'<script src="nba-(?:v2|1h)\.js"></script>\s*'), ''),
]
EDITS['nhl-grades.html'] = [
    (re.compile(r'<div data-pfold="b2b"><h2([^>]*)>Paper test: [^<]*</h2>'), r'<div class="pub-paper"><h2\1>Back-to-backs</h2>'),
    (re.compile(r'(<div class="mut" id="b2bnote"[^>]*>).*?</div>', re.S), r'\1</div>'),
]
EDITS['cbb-grades.html'] += [
    (" The live record is under Tracked totals below.", ""),
    ("<div><h2>Future edges</h2>", '<div class="pub-paper"><h2>Model picks</h2>'),
    (re.compile(r'<div id="injwatch"[^>]*></div>'), ''),
    (re.compile(r'<div id="h1unders">.*?<div id="papertotals"[^>]*></div>', re.S), ''),
    (re.compile(r'<p class="mut" id="units-note">.*?</p>', re.S), ''),
    (re.compile(r"<span>; a Future edges pick needs[^<]*</span>"), ''),
    (re.compile(r'<script src="cbb-(?:spreads-v2|halves)\.js"></script>\s*'), ''),
    (", and the paper-overs tracker still uses them", ""),
    ("connect this device in the Line Shop to add</span>", "–</span>"),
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
def ufc_units(t):
    """UFC Edge Sheet, "My bet history": units instead of dollars on the public site (Aidan, Dec 28 2026). 1 unit = $100 on the main site.
    Runs on every sync, so the weekly rebuilds of the page stay in units here. The last table keeps its columns (P/L is only hidden,
    since it would repeat Units), because the home page and x/records.py read Result and Units by position."""
    m = re.search(r'<!--BET-HISTORY-->.*?<!--/BET-HISTORY-->', t, re.S)
    if not m: return t
    b = m.group(0)
    b = b.replace(' 1 unit = $100.', '')
    b = re.sub(r'(<div class="muted">)[+\-\u2212][\d.]+u · (ROI )', r'\1\2', b)      # the units now stand in the big number
    b = re.sub(r'\$([\d,]+(?:\.\d+)?)', lambda x: f"{float(x[1].replace(',', '')) / 100:.2f}u", b)
    def last(x):
        head, rows = x[1], x[2]
        head = head.replace('<th class="num">P/L</th>', '<th class="num" hidden>P/L</th>')
        def row(r):
            c = re.findall(r'<td[^>]*>.*?</td>', r[0], re.S)
            return r[0].replace(c[4] + c[5], c[4].replace('<td', '<td hidden', 1) + c[5]) if len(c) == 6 else r[0]
        return head + re.sub(r'<tr>.*?</tr>', row, rows, flags=re.S)
    b = re.sub(r'(<summary>Every bet \(\d+\)</summary>.*?</thead>)(.*?</table>)', last, b, flags=re.S)
    return t[:m.start()] + b + t[m.end():]
PUBLIC_RX = None

# Search titles and descriptions (Dec 28 2026). Pages listed here also get a canonical address and go in sitemap.xml;
# a copied page that isn't listed (tests, pages shown inside another page) is marked noindex.
META = {
    'nfl.html': ('NFL Player Prop Bets and Live Bet Card', "AAtrain's NFL player props and bets tracked live in units, plus a pre-game board of model-checked plays at your sportsbooks."),
    'nfl-grades.html': ('NFL Team Grades, Model Spreads and Totals', 'Every NFL team graded 1-100 by a model, with injuries, projected point spreads and this week\'s lines compared with the market.'),
    'nfl-sim.html': ('NFL Playoff Simulator and Odds', 'NFL playoff odds from model team grades: seeds, bracket and Super Bowl chances.'),
    'nfl-history.html': ('NFL Betting Record and Bet History', "AAtrain's graded NFL bets by week, with record, units and ROI."),
    'draft.html': ('2027 NFL Mock Draft', 'A first-round 2027 NFL mock draft with a short write-up on each pick, updated weekly.'),
    'cfb.html': ('College Football Bets, Live Bet Card', "AAtrain's college football bets tracked live in units, with scores and results."),
    'cfb-week.html': ('College Football Lines and Model Spreads This Week', 'This week\'s college football spreads and over/unders compared with model projections.'),
    'cfb-grades.html': ('College Football Team Grades and Power Ratings', 'All FBS teams graded 1-100 by a model, with projected spreads and home field.'),
    'cfp-sim.html': ('College Football Playoff Simulator and Odds', 'College Football Playoff bracket odds simulated from model team grades.'),
    'cfb-history.html': ('College Football Betting Record', "AAtrain's graded college football bets from Week 11 of 2026 on, with record, units and ROI."),
    'cbb.html': ('College Basketball Bets, Live Bet Card', "AAtrain's college basketball bets tracked live in units, with scores and results."),
    'cbb-bets.html': ('College Basketball Model Lines and Total Edges', 'Upcoming college basketball games with model spreads and totals compared with the market.'),
    'cbb-grades.html': ('College Basketball Team Grades and Model Lines', 'Every Division I men\'s team graded by a model, with upcoming games, projected lines and team profiles.'),
    'cbb-players.html': ('College Basketball Player Grades', 'Division I men\'s basketball players ranked at their position.'),
    'cbb-bracket.html': ('Bracketology: Projected NCAA Tournament Field', 'A model-projected NCAA tournament field, updated every morning.'),
    'cbb-history.html': ('College Basketball Betting Record', "AAtrain's graded college basketball bets, with record, units, ROI and closing line value."),
    'wcbb-grades.html': ("Women's College Basketball Team Grades", "Every Division I women's basketball team graded by a model, with team profiles."),
    'wcbb-players.html': ("Women's College Basketball Player Grades", "Division I women's basketball players ranked at their position."),
    'nba-bets.html': ('NBA Potential Bets and Model Lines', 'Upcoming NBA games with model lines against the market, the backtest and how it works.'),
    'nba-grades.html': ('NBA Team Grades and Model Spreads', 'NBA teams graded by a model, with upcoming games, projected spreads and team profiles.'),
    'nba-players.html': ('NBA Player Grades', 'NBA rotation players ranked at their position.'),
    'nba-sim.html': ('NBA Playoff Simulator and Title Odds', 'NBA seeds, play-in and title odds simulated from model team grades.'),
    'nhl-bets.html': ('NHL Potential Bets and Model Lines', 'Upcoming NHL games with model lines against the market, the backtest and how it works.'),
    'nhl-grades.html': ('NHL Team Grades, Goalies and Model Lines', 'NHL teams and goalies graded by a model, with upcoming games and team profiles.'),
    'nhl-players.html': ('NHL Player Grades', 'NHL skaters and goalies ranked at their position.'),
    'nhl-sim.html': ('NHL Playoff Simulator and Stanley Cup Odds', 'NHL division seeds, wild cards and Stanley Cup odds simulated from model team grades.'),
    'ufc.html': ('UFC Bets, Live Fight Card and Edge Sheet', "AAtrain's UFC bets tracked live in units, plus backtested angles for the next card."),
    'golf-live.html': ('PGA Tour Live Tracker', 'Live PGA Tour hole-by-hole scoring, with a view to follow one group.'),
    'lines.html': ('Line Shop: Best Betting Lines and Odds Comparison', 'Type a bet and compare lines and prices across the sportsbooks and exchanges you use. NFL, college, NBA, NHL and UFC.'),
    'arb.html': ('Arbitrage Bet Finder', 'Two-book betting pairs that profit either way after fees.'),
    'games.html': ("Atrain's Games: You're the Ref and Call the Play", "Free daily sports games: make the ruling in You're the Ref, then make the coach's decision in Call the Play."),
}


def set_meta(f, t, warn):
    """Search title, description and canonical address for one copied page."""
    import html as _h
    if f not in META: return t, '<meta name="robots" content="noindex">'
    title, desc = META[f]
    t, n = re.subn(r'<title>.*?</title>', lambda m: '<title>' + _h.escape(title, quote=False) + ' · AAtrain Sports</title>', t, count=1, flags=re.S)
    if not n: warn.append(f'{f}: no <title>')
    t = re.sub(r'<meta name="description"[^>]*>\n?', '', t)
    return t, f'<meta name="description" content="{_h.escape(desc)}"><link rel="canonical" href="{SITE}{f}"><meta property="og:url" content="{SITE}{f}">'


def write_sitemap():
    from urllib.parse import quote
    urls = [SITE] + [SITE + f for f in ('tracker.html', 'blog.html', 'about.html')] + [SITE + f for f in META if os.path.exists(os.path.join(OUT, f))]
    try: posts = json.load(open(os.path.join(OUT, 'blog', 'index.json'), encoding='utf-8')).get('posts', [])
    except (OSError, ValueError): posts = []
    urls += [SITE + 'blog.html?p=' + quote(p['slug']) for p in posts if p.get('slug')]
    with open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8') as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n')
    with open(os.path.join(OUT, 'robots.txt'), 'w', encoding='utf-8') as fh:
        fh.write(f'User-agent: *\nAllow: /\nDisallow: /x/\n\nSitemap: {SITE}sitemap.xml\n')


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
        p = os.path.join(OUT, f)
        if os.path.isdir(p): shutil.rmtree(p)
        elif os.path.exists(p): os.remove(p)
    for f, to in PAPER_PAGES.items():
        with open(os.path.join(OUT, f), 'w', encoding='utf-8') as fh:
            fh.write(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>AAtrain Sports</title><meta name="robots" content="noindex">'
                     f'<meta http-equiv="refresh" content="0;url={to}"></head><body><a href="{to}">This page has moved</a></body></html>\n')
    open(os.path.join(OUT, '.nojekyll'), 'w').close()
    with open(os.path.join(OUT, 'public-names.js'), 'w', encoding='utf-8') as fh:
        fh.write('// Generated by tools/build_public.py: analyst names the pages may show, so public.js can hide them.\n')
        fh.write('window.PUBLIC_NAMES = ' + json.dumps(names(SRC), ensure_ascii=False) + ';\n')
    global PUBLIC_RX
    _n = names(SRC); _all = [x for k in ('multi', 'exact', 'surnames') for x in _n.get(k, []) if len(x) > 2]
    PUBLIC_RX = re.compile(r'(?<![A-Za-z])(' + '|'.join(map(re.escape, sorted(_all, key=len, reverse=True))) + r')(?![A-Za-z])') if _all else None
    _pe = os.path.join(OUT, 'ufc-edge.html')
    if os.path.exists(_pe):
        _t = open(_pe, encoding='utf-8').read(); open(_pe, 'w', encoding='utf-8').write(ufc_units(public_howgo(_t)))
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
        if not (f.endswith('.html') or f.endswith('.js')) or f in OWN or f in PAPER_PAGES or f == 'public-names.js': continue
        p = os.path.join(OUT, f); t = open(p, encoding='utf-8').read()
        t = strip_owner_comments(t)
        t = re.sub(r"\bAidan's\b", "AAtrain's", t)
        if f.endswith('.html'):
            t, head = set_meta(f, t, warn)
            desc = re.search(r'name="description" content="([^"]*)"', head)
            desc = desc[1] if desc else 'Free betting models, team grades and a line shop, plus AAtrain\'s own bets tracked in units.'
            title = (re.search(r'<title>(.*?)</title>', t, re.S) or [None, 'AAtrain Sports'])[1].strip()
            og = ('<script src="public-names.js"></script><script src="public.js"></script>'
                  f'<meta property="og:title" content="{title}"><meta property="og:site_name" content="AAtrain Sports">'
                  f'{head}<meta property="og:description" content="{desc}">'
                  f'<meta property="og:image" content="{SITE}og-card.png"><meta name="twitter:card" content="summary_large_image">')
            t, n = re.subn(r'(<head[^>]*>)', lambda m: m.group(1) + '\n' + og, t, count=1, flags=re.I)
            if not n: warn.append(f'{f}: no <head>')
            # analyst lists change weekly: always the main site's copy
            t = t.replace('<script src="experts.js"></script>', '<script src="https://23aatrain.github.io/prop-card/experts.js"></script>')
        open(p, 'w', encoding='utf-8').write(t)
    write_sitemap()
    print('\n'.join(['WARN ' + w for w in warn]) or 'all edits applied')


main()
