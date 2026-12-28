#!/usr/bin/env python3
"""AAtrain's public records, each from when he started betting that sport with the AI models (his choice, Dec 28 2026).

    python3 x/records.py        prints JSON: record, units, start label and a ready-to-post line per sport
The same numbers as the home page's Track record cards. Units only.
"""
import csv, io, json, re, time, urllib.request

RAW = 'https://raw.githubusercontent.com/23aatrain/prop-card/'
SINCE = {'NFL': 'Nov 19', 'CFB': 'Week 11', 'CBB': 'Dec 1', 'UFC': 'Nov 14'}


def rows(path):
    with urllib.request.urlopen(f'{RAW}{path}?t={int(time.time())}', timeout=30) as r:
        return list(csv.DictReader(io.StringIO(r.read().decode('utf-8'))))


def tally(rs, units):
    c = {k: sum(1 for r in rs if r['result'].strip().lower() == k) for k in ('win', 'loss', 'push')}
    return c['win'], c['loss'], c['push'], round(sum(units(r) for r in rs if r['result'].strip()), 2)


def ufc():
    """From the Edge Sheet's bet history (every real bet since Nov 14, one table row each), as the home page does."""
    with urllib.request.urlopen(f'{RAW}main/ufc-edge.html?t={int(time.time())}', timeout=60) as r:
        page = r.read().decode('utf-8')
    tbl = re.search(r'<summary>Every bet \((\d+)\)</summary>(.*?)</details>', page, re.S)
    got = []
    for tr in re.findall(r'<tr>(.*?)</tr>', tbl[2], re.S)[1:]:
        td = [re.sub(r'<[^>]+>', '', c).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)]
        got.append({'result': td[3], 'units': re.sub(r'[^\d.\-]', '', td[5].replace('\u2212', '-'))})
    if len(got) != int(tbl[1]): raise SystemExit(f'UFC table changed: read {len(got)} of {tbl[1]} bets')
    return tally(got, lambda r: float(r['units'] or 0))


def main():
    out = {}
    for lg, f in (('NFL', 'nfl.csv'), ('CBB', 'cbb.csv')):          # these feeds began with the models: their record is the whole one
        m = rows('bet-feeds-data/' + f)[0]
        out[lg] = (int(m['rec_w']), int(m['rec_l']), int(m['rec_p'] or 0), float(m['rec_units']))
    out['CFB'] = tally(rows('main/cfb-data/my_bets.csv'), lambda r: float(r['pl'] or 0) / 50)      # Week 11 on; never the feed's rec_* columns
    out['UFC'] = ufc()
    res = {}
    for lg in ('NFL', 'CFB', 'CBB', 'UFC'):
        w, l, p, u = out[lg]
        rec = f'{w}-{l}' + (f'-{p}' if p else '')
        res[lg] = {'record': rec, 'units': f'{u:+.2f}u', 'since': SINCE[lg], 'line': f'{lg} {rec}, {u:+.2f}u (since {SINCE[lg]})'}
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
