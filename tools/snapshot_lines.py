#!/usr/bin/env python3
"""Snapshot consensus lines and scores for the AI writers: blog/data/lines.json.

Runs hourly from .github/workflows/blog-lines.yml (GitHub's runners can reach Action Network's public odds feed; the
writers' scheduled run cannot). Book 15 = consensus, book 30 = opening line. Covers yesterday through the next days of
each league, with status and final scores so recaps can be checked too.
"""
import json, os, sys, time, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo('America/New_York')
OUT = sys.argv[1] if len(sys.argv) > 1 else 'blog/data/lines.json'
DAYS = {'nfl': 8, 'ncaaf': 10, 'ncaab': 2, 'ufc': 7}   # days ahead to look


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (aatrain-public blog lines)'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def side(lst, **kw):
    for x in lst or []:
        if all(x.get(k) == v for k, v in kw.items()):
            return x
    return None


def game_row(lg, g):
    teams = {t['id']: (t.get('display_name') or t.get('full_name')) for t in g.get('teams', [])}
    ev = ((g.get('markets') or {}).get('15') or {}).get('event') or {}
    op = ((g.get('markets') or {}).get('30') or {}).get('event') or {}
    a, h = g.get('away_team_id'), g.get('home_team_id')
    sp = side(ev.get('spread'), team_id=h); osp = side(op.get('spread'), team_id=h)
    to = side(ev.get('total'), side='over'); oto = side(op.get('total'), side='over')
    mla = side(ev.get('moneyline'), team_id=a); mlh = side(ev.get('moneyline'), team_id=h)
    box = g.get('boxscore') or {}
    return {
        'id': g.get('id'), 'league': lg, 'start': g.get('start_time'), 'status': g.get('status'),
        'away': teams.get(a), 'home': teams.get(h),
        'home_spread': sp and sp.get('value'), 'home_spread_odds': sp and sp.get('odds'),
        'open_home_spread': osp and osp.get('value'),
        'total': to and to.get('value'), 'open_total': oto and oto.get('value'),
        'ml_away': mla and mla.get('odds'), 'ml_home': mlh and mlh.get('odds'),
        'final': [box.get('total_away_points'), box.get('total_home_points')] if g.get('status') == 'complete' else None,
    }


def fight_row(c):
    comp = {k['id']: ((k.get('player') or {}).get('full_name')) for k in c.get('competitors', [])}
    away = next((k['id'] for k in c.get('competitors', []) if k.get('side') == 'away'), None)
    home = next((k['id'] for k in c.get('competitors', []) if k.get('side') == 'home'), None)
    ev = ((c.get('markets') or {}).get('15') or {}).get('event') or {}
    ml = {x.get('competitor_id'): x.get('odds') for x in ev.get('moneyline') or []}
    tot = side(ev.get('total'), side='over')
    box = c.get('boxscore') or {}
    return {
        'id': c.get('id'), 'league': 'ufc', 'start': c.get('start_time'), 'status': c.get('status'),
        'away': comp.get(away), 'home': comp.get(home), 'ml_away': ml.get(away), 'ml_home': ml.get(home),
        'total_rounds': tot and tot.get('value'), 'event': (c.get('meta') or {}).get('title'),
        'winner': comp.get(c.get('winning_competitor_id')), 'method': box.get('method'),
        'round': box.get('period'), 'clock': box.get('clock'),
    }


def main():
    today = datetime.now(ET).date()
    out = {'updated': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
           'note': 'Consensus (book 15) and opening (book 30) lines from Action Network\'s public feed. Home spread: negative = home favored.',
           'games': []}
    seen = set()
    for lg, ahead in DAYS.items():
        for d in range(-1, ahead + 1):
            ymd = (today + timedelta(days=d)).strftime('%Y%m%d')
            url = (f'https://api.actionnetwork.com/web/v2/scoreboard/{lg}?bookIds=15,30&date={ymd}'
                   + ('' if lg == 'ufc' else '&periods=event') + ('&division=D1' if lg == 'ncaab' else ''))
            try:
                j = get(url)
            except Exception as e:
                print('WARN', lg, ymd, e); continue
            rows = [fight_row(c) for c in j.get('competitions', [])] if lg == 'ufc' else [game_row(lg, g) for g in j.get('games', [])]
            for r in rows:
                k = (lg, r['id'])
                if k in seen: continue
                seen.add(k); out['games'].append(r)
            time.sleep(0.3)
    out['games'].sort(key=lambda r: (r['league'], r['start'] or ''))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=0, ensure_ascii=False)
    print(len(out['games']), 'games written')


main()
