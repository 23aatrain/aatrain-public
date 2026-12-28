#!/usr/bin/env python3
"""Drafts and graphics for the AAtrain Sports X posts that come from the models (Dec 28 2026).

    python3 x/cards.py bracket <prop-card clone> <out dir>      daily bracketology update: today's bracket vs the last earlier day's
    python3 x/cards.py nfl     <prop-card clone> <out dir>      Monday NFL playoff odds: now vs the same time last week

The clone needs history: git clone --shallow-since="10 days ago" (each older version is read with git show).
Prints JSON {"skip": reason} or {"posts": [...], "lengths": [...], "image": path or null, "alt": text, "facts": {...}} and writes
the picture. Every number comes from the model's own files; nothing here posts anything.
Simulated odds wobble a little from run to run, so small moves are left out (MIN_IN, MIN_PO, MIN_SB).
"""
import base64, html, json, os, re, subprocess, sys, unicodedata
from datetime import datetime, timedelta
from io import StringIO
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ET = ZoneInfo('America/New_York')
MIN_IN, MIN_PO, MIN_SB, LIMIT = 6.0, 5.0, 1.5, 270
esc = html.escape
git = lambda repo, *a: subprocess.run(['git', '-C', repo, *a], capture_output=True, text=True, check=True).stdout


def xlen(t):
    """X's count: links 23, emoji and other wide characters 2."""
    t = re.sub(r'https?://\S+', 'x' * 23, unicodedata.normalize('NFC', t))
    return sum(1 if ord(c) <= 0x10FF or 0x2000 <= ord(c) <= 0x200D or 0x2010 <= ord(c) <= 0x201F or 0x2032 <= ord(c) <= 0x2037 else 2 for c in t)


def fit(head, lines, tail=''):
    """Join as many whole lines as fit under the limit."""
    out = head
    for l in lines:
        if xlen(out + '\n' + l + tail) <= LIMIT: out += '\n' + l
    return out + tail


def some(names, n=4):
    return ', '.join(names[:n]) + (f' +{len(names) - n}' if len(names) > n else '')


def versions(repo, path, days=12):
    """(sha, time) of each saved version of a file, newest first."""
    return [(s, datetime.fromisoformat(d)) for s, d in (l.split(' ', 1) for l in
            git(repo, 'log', f'--since={days} days ago', '--format=%H %cI', '--', path).splitlines())]


CSS = '''@font-face{font-family:B;src:url(data:font/woff2;base64,%s)}@font-face{font-family:C;src:url(data:font/woff2;base64,%s)}
*{margin:0;box-sizing:border-box}body{width:1600px;height:%dpx;background:#0c0d1c;color:#f4f6fb;font:700 25px/1 C;padding:34px 44px;position:relative;overflow:hidden}
body:before{content:"";position:absolute;inset:0 0 auto;height:10px;background:#e8212e}
h1{font:400 66px/1 B;letter-spacing:.02em}.s{color:#aab2c8;font-size:25px;margin-top:6px;letter-spacing:.02em}.top{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:20px}.top svg{height:92px;width:auto}
.g{display:grid;gap:20px}.p{background:#1a1b33;border:1px solid #2c2e52;border-radius:14px;padding:14px 18px}.p h2{font:400 36px/1 B;color:#ff8a3d;letter-spacing:.04em;margin-bottom:8px}
.r{display:flex;gap:10px;align-items:center;height:%dpx;border-top:1px solid #262846;white-space:nowrap}.r .n{width:32px;color:#aab2c8;text-align:right;flex:none}.r .t{flex:1;overflow:hidden;text-overflow:ellipsis}
.u{color:#3ddc97}.d{color:#ff7b7b}.w{color:#ffd25a}.f{position:absolute;left:44px;right:44px;bottom:22px;display:flex;justify-content:space-between;color:#aab2c8;font-size:23px}
table{width:100%%;border-collapse:collapse}td,th{text-align:right;padding:0 8px;height:48px;font-size:27px;border-top:1px solid #262846}th{color:#aab2c8;font-size:22px;border:0;height:28px}td:first-child,th:first-child{text-align:left}'''


def picture(body, out, height, row=33):
    from playwright.sync_api import sync_playwright
    b = lambda n: base64.b64encode(open(os.path.join(HERE, 'fonts', n), 'rb').read()).decode()
    css = CSS % (b('bebas-neue-latin-400-normal.woff2'), b('barlow-condensed-latin-700-normal.woff2'), height, row)
    logo = open(os.path.join(HERE, '..', 'aatrain-sports-logo.svg'), encoding='utf-8').read()
    with sync_playwright() as p:
        exe = next((e for e in ('/usr/bin/google-chrome', '/usr/bin/chromium') if os.path.exists(e)), None)
        br = p.chromium.launch(executable_path=exe, args=['--no-sandbox'])
        g = br.new_page(viewport={'width': 1600, 'height': height})
        g.set_content(f'<!doctype html><meta charset="utf-8"><style>{css}</style>' + body.replace('{LOGO}', logo)); g.wait_for_timeout(500)
        g.screenshot(path=out); br.close()


def finish(posts, facts, body, out, height, alt, row=33):
    img = None
    try: picture(body, out, height, row); img = out
    except Exception as e: facts['image_error'] = str(e)[:300]
    print(json.dumps({'posts': posts, 'lengths': [xlen(p) for p in posts], 'image': img, 'alt': alt, 'facts': facts}, ensure_ascii=False, indent=1))


# ---------- bracketology ----------
def teams_of(b):
    """team -> info, for everyone the file lists; seed is set only for teams in the bracket."""
    T = {}
    for k in ('odds', 'autos'):
        for t in b[k]: T.setdefault(t['team'], dict(t, seed=None))
    for v in b['bubble'].values():
        for t in v: T.setdefault(t['team'], dict(t, seed=None))
    for r in b['regions']:
        for s in r['slots']:
            for t in (s['ff'] if 'ff' in s else [s]): T[t['team']] = dict(t, seed=s['seed'])
    return T


def bracket(repo, outdir):
    path, now = 'cbb-data/bracket.json', datetime.now(ET)
    new = json.load(open(os.path.join(repo, path), encoding='utf-8'))
    if new['date'] != now.strftime('%Y-%m-%d'): return print(json.dumps({'skip': f"today's bracket isn't out yet (newest is {new['date']})"}))
    old = None
    for sha, _ in versions(repo, path):
        o = json.loads(git(repo, 'show', f'{sha}:{path}'))
        if o['date'] < new['date']: old = o; break
    if not old: return print(json.dumps({'skip': 'no earlier bracket to compare with'}))
    A, B = teams_of(old), teams_of(new)
    fa, fb = {t for t in A if A[t]['seed']}, {t for t in B if B[t]['seed']}
    big = lambda t: -(B.get(t) or A[t])['net']
    ins, outs = sorted(fb - fa, key=big), sorted(fa - fb, key=big)
    def res(t):
        if t not in A or t not in B: return ''
        w, l = B[t]['w'] - A[t]['w'], B[t]['l'] - A[t]['l']
        return 'won' if w and not l else 'lost' if l and not w else f'{w}-{l}' if w and l else ''
    mv = {t: A[t]['seed'] - B[t]['seed'] for t in fa & fb if A[t]['seed'] != B[t]['seed']}
    order = lambda s: sorted((t for t in mv if mv[t] * s > 0), key=lambda t: (-abs(mv[t]), B[t]['seed'], big(t)))
    up, dn = order(1), order(-1)
    odds = sorted(((t, A[t]['p_in'], B[t]['p_in']) for t in A if t in B and abs(B[t]['p_in'] - A[t]['p_in']) >= MIN_IN), key=lambda x: -abs(x[2] - x[1]))
    ones = [s['team'] for r in new['regions'] for s in r['slots'] if s['seed'] == 1 and 'team' in s]
    ones1 = {t for t in fa if A[t]['seed'] == 1}
    if not (ins or outs or mv or odds): return print(json.dumps({'skip': f"nothing changed since {old['date']}"}))
    day = now.strftime('%b ') + str(now.day)
    ago = datetime.fromisoformat(old['date']); since = 'yesterday' if (now.date() - ago.date()).days == 1 else ago.strftime('%b ') + str(ago.day)
    seedmv = lambda t: f"{t} {A[t]['seed']}→{B[t]['seed']}"
    lines = ['1 seeds: ' + ', '.join(ones) + (' (no change)' if set(ones) == ones1 else '')]
    if ins: lines.append('In: ' + some(ins))
    if outs: lines.append('Out: ' + some(outs))
    if up: lines.append('⬆ ' + ', '.join(map(seedmv, up[:3])))
    if dn: lines.append('⬇ ' + ', '.join(map(seedmv, dn[:3])))
    p1 = fit(f'Bracketology, {day} 🏀 What changed since {since}:\n', lines, '\n\n#MarchMadness #CBB')
    bb = lambda k: ', '.join(t['team'] for t in new['bubble'][k])
    l2 = ['Last four in: ' + bb('last_four_in'), 'First four out: ' + bb('first_four_out')]
    if odds: l2 += ['', 'Tournament odds:'] + [f'{t} {a:.0f}% → {b:.0f}%' + (f' ({res(t)})' if res(t) else '') for t, a, b in odds[:4]]
    p2 = fit('The bubble:\n', l2)
    def tag(t):
        if t in ins: return '<span class="w">NEW</span>'
        m = mv.get(t, 0); return f'<span class="{"u" if m > 0 else "d"}">{"▲" if m > 0 else "▼"}{abs(m)}</span>' if m else ''
    cols = ''
    for r in new['regions']:
        rows = ''
        for s in sorted(r['slots'], key=lambda s: s['seed']):
            ts = [t['team'] for t in s['ff']] if 'ff' in s else [s['team']]
            size = ' style="font-size:19px"' if len(ts) > 1 else ''
            rows += f'<div class="r"><span class="n">{s["seed"]}</span><span class="t"{size}>' + ' / '.join(esc(t) + (' ' + tag(t) if len(ts) > 1 else '') for t in ts) + '</span>' + (tag(ts[0]) if len(ts) == 1 else '') + '</div>'
        cols += f'<div class="p"><h2>{esc(r["name"])}</h2>{rows}</div>'
    names = lambda k: ', '.join(esc(t['team']) for t in new['bubble'][k])
    body = (f'<div class="top"><div><h1>Projected NCAA tournament</h1><div class="s">AAtrain model bracketology · {day} · {new["field"]} teams · ▲▼ seed change since {since}</div></div>{{LOGO}}</div>'
            f'<div class="g" style="grid-template-columns:repeat(4,1fr)">{cols}</div>'
            f'<div class="g" style="grid-template-columns:repeat(3,1fr);margin-top:20px;font-size:23px;line-height:1.3">'
            + ''.join(f'<div class="p"><h2 style="font-size:28px;margin-bottom:4px">{h}</h2>{v}</div>' for h, v in (('Last four in', names('last_four_in')), ('First four out', names('first_four_out')), ('Dropped out', ', '.join(map(esc, outs)) or 'Nobody')))
            + f'</div><div class="f"><span>{new["sims"]:,} simulated seasons. A projection of Selection Sunday, not today\'s standings.</span><span>@AAtrainSports</span></div>')
    facts = {'today': new['updated'], 'compared_with': old['updated'], 'in': ins, 'out': outs, 'seed_moves': {t: [A[t]['seed'], B[t]['seed'], res(t)] for t in up + dn},
             'odds_moves': [[t, a, b, res(t)] for t, a, b in odds], 'one_seeds': ones, 'title_odds_top5': [[t['team'], t['champ']] for t in sorted(new['odds'], key=lambda t: -t['champ'])[:5]], 'bids': new['multi_bid'][:7]}
    finish([p1, p2], facts, body, os.path.join(outdir, 'bracket.png'), 930, f'Projected {new["field"]}-team NCAA tournament bracket by region, {day}. One seeds: ' + ', '.join(ones) + '.')


# ---------- NFL playoff odds ----------
def sim_table(page):
    import pandas as pd
    out = {}
    for d in pd.read_html(StringIO(page)):
        if not {'Team', 'Record', 'Playoffs', 'Champ'} <= set(d.columns): continue
        conf = 'NFC' if any(v['conf'] == 'AFC' for v in out.values()) else 'AFC'
        num = lambda v: float(m[0]) if (m := re.search(r'[\d.]+', str(v))) else 0.0
        for _, r in d.iterrows():
            out[r['Team']] = {'conf': conf, 'rec': str(r['Record']), 'po': num(r['Playoffs']), 'div': num(r.get('Win div.')), 'one': num(r.get('No. 1 seed')), 'sb': num(r.get('Super B.')), 'ch': num(r['Champ'])}
    return out


def nfl(repo, outdir):
    path, now = 'nfl-sim.html', datetime.now(ET)
    page = open(os.path.join(repo, path), encoding='utf-8').read()
    vs = versions(repo, path)
    if not vs or now - vs[0][1] > timedelta(days=3): return print(json.dumps({'skip': 'the playoff sim has not been updated in 3 days'}))
    cut = now - timedelta(days=7)
    prev = next(((s, d) for s, d in vs if d <= cut), None)
    B = sim_table(page)
    if len(B) < 32: return print(json.dumps({'skip': f'could not read the sim tables ({len(B)} teams)'}))
    A = sim_table(git(repo, 'show', f'{prev[0]}:{path}')) if prev else {}
    if len(A) < 32: A = {}
    left = re.search(r'the (\d+) regular-season games? left', page); left = int(left[1]) if left else 0
    dl = lambda t, k: B[t][k] - A[t][k] if t in A else 0.0
    fav = sorted(B, key=lambda t: -B[t]['ch'])
    po = sorted((t for t in B if abs(dl(t, 'po')) >= MIN_PO), key=lambda t: -abs(dl(t, 'po')))
    ch = sorted((t for t in B if abs(dl(t, 'ch')) >= MIN_SB), key=lambda t: -abs(dl(t, 'ch')))
    day = now.strftime('%b ') + str(now.day)
    sg = lambda v: ('+' if v > 0 else '-') + f'{abs(v):.0f}'
    p1 = fit(f'NFL playoff sim, {day} 🏈 Title odds after 20,000 runs:\n', [f"{i}. {t} {B[t]['ch']:.0f}%" + (f" ({sg(dl(t, 'ch'))})" if t in A and abs(dl(t, 'ch')) >= 1 else '') for i, t in enumerate(fav[:6], 1)],
             ('\n\n(change from last Monday)' if A else '') + '\n#NFL #NFLPlayoffs')
    posts = [p1]
    if left and po:
        posts.append(fit('Biggest moves in playoff odds this week:\n', [f"{'⬆' if dl(t, 'po') > 0 else '⬇'} {t} {A[t]['po']:.0f}% → {B[t]['po']:.0f}% ({B[t]['rec']})" for t in po[:6]]))
    def tbl(c):
        ts = sorted((t for t in B if B[t]['conf'] == c), key=lambda t: (-B[t]['po'], -B[t]['ch']))[:10]
        r = ''
        for t in ts:
            d = dl(t, 'po'); k = f'<td class="{"u" if d > 0 else "d"}">{"▲" if d > 0 else "▼"}{abs(d):.0f}</td>' if abs(d) >= 1 else '<td></td>'
            pc = lambda v: '100%' if v >= 99.95 else '&gt;99%' if v >= 99.5 else '0%' if v < .05 else '&lt;1%' if v < .5 else f'{v:.0f}%'
            r += f'<tr><td>{esc(t)}</td><td>{esc(B[t]["rec"])}</td><td>{pc(B[t]["po"])}</td>{k}<td>{pc(B[t]["one"])}</td><td>{pc(B[t]["sb"])}</td><td class="w">{pc(B[t]["ch"])}</td></tr>'
        return f'<div class="p"><h2>{c}</h2><table><tr><th>Team</th><th>Record</th><th>Playoffs</th><th>Week</th><th>1 seed</th><th>Super Bowl</th><th>Champ</th></tr>{r}</table></div>'
    body = (f'<div class="top"><div><h1>NFL playoff odds</h1><div class="s">AAtrain model · {day}' + (f' · {left} regular-season games left' if left else '') + (' · Week = change in playoff odds since last Monday' if A else '') + '</div></div>{LOGO}</div>'
            f'<div class="g" style="grid-template-columns:1fr 1fr">{tbl("AFC")}{tbl("NFC")}</div><div class="f"><span>20,000 simulated seasons from the model\'s team grades.</span><span>@AAtrainSports</span></div>')
    facts = {'sim_saved': vs[0][1].astimezone(ET).strftime('%a %b %d %I:%M %p ET'), 'compared_with': prev[1].astimezone(ET).strftime('%a %b %d %I:%M %p ET') if A else None, 'games_left': left,
             'title_odds': [[t, B[t]['ch'], round(dl(t, 'ch'), 1)] for t in fav[:10]], 'playoff_moves': [[t, A[t]['po'], B[t]['po'], B[t]['rec']] for t in po], 'title_moves': [[t, A[t]['ch'], B[t]['ch']] for t in ch]}
    finish(posts, facts, body, os.path.join(outdir, 'nfl-playoff-odds.png'), 800, f'NFL playoff odds by team, {day}. Title favorite: {fav[0]} at {B[fav[0]]["ch"]:.0f}%.')


if __name__ == '__main__':
    kind, repo, out = sys.argv[1:4]
    os.makedirs(out, exist_ok=True)
    {'bracket': bracket, 'nfl': nfl}[kind](repo, out)
