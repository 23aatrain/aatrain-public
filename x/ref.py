#!/usr/bin/env python3
"""You're the Ref on X (Dec 28 2026): one play from today's slate as a poll, and the ruling the next day.

    python3 x/ref.py poll   <atrains-games clone> [last sport]     today's plays as poll drafts, best first
    python3 x/ref.py ruling <atrains-games clone> <day> <play id>  the ruling for a play already posted
Prints JSON. Everything comes from the slate, whose rulings were checked against the rulebooks. Needs node.
X polls: 2 to 4 choices, 25 characters each, and no picture on the same post.
"""
import json, os, subprocess, sys
from datetime import date, datetime
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cards import LIMIT, xlen

TAG = {'nfl': '🏈 #NFL', 'nba': '🏀 #NBA', 'nhl': '🏒 #NHL', 'mlb': '⚾ #MLB', 'pga': '⛳ #PGATour', 'lax': '🥍 #Lacrosse'}
SEASON = {'nfl': (9, 10, 11, 12, 1, 2), 'nba': (10, 11, 12, 1, 2, 3, 4, 5, 6), 'nhl': (10, 11, 12, 1, 2, 3, 4, 5, 6), 'mlb': (3, 4, 5, 6, 7, 8, 9, 10), 'pga': (1, 2, 3, 4, 5, 6, 7, 8), 'lax': (2, 3, 4, 5, 6, 7, 8)}
GAME = 'https://aatrainsports.aatrain.workers.dev/games.html'
RANK = ['nfl', 'nba', 'nhl', 'mlb', 'pga', 'lax']


def plays(repo, n):
    js = "global.window=global;require(require('path').resolve(process.argv[1]));const k=Object.keys(global).filter(k=>/SLATES$/.test(k))[0];console.log(JSON.stringify(global[k][process.argv[2]]))"
    f = os.path.join(repo, 'youre-the-ref', 'slates', f'day-{n}.js')
    s = json.loads(subprocess.run(['node', '-e', js, f, str(n)], capture_output=True, text=True, check=True).stdout)
    return s if isinstance(s, list) else s.get('plays') or next(v for v in s.values() if isinstance(v, list))


def poll(repo, last=''):
    now = datetime.now(ZoneInfo('America/New_York')); n = (now.date() - date(2026, 11, 19)).days + 2   # day 2 = Nov 19 2026
    if not os.path.exists(os.path.join(repo, 'youre-the-ref', 'slates', f'day-{n}.js')): return {'skip': f'day {n} has no slate'}
    out = []
    for p in plays(repo, n):
        text = f"You're the Ref {TAG[p['sport']]}\n\n{p['setup']}\n\n{p['after']}"
        long = [o for o in p['options'] if xlen(o) > 25]
        out.append({'day': n, 'id': p['id'], 'sport': p['sport'], 'post': text, 'length': xlen(text), 'choices': p['options'], 'choices_too_long': long, 'post_too_long': xlen(text) > LIMIT, 'captions': [c[2] for c in p.get('caps', [])]})
    for d in out:   # link to the game when it fits; the ruling always carries it
        linked = d['post'] + f'\n\nToday\'s other five: {GAME}'
        if xlen(linked) <= LIMIT: d['post'], d['length'] = linked, xlen(linked)
    out.sort(key=lambda d: (d['sport'] == last, now.month not in SEASON[d['sport']], bool(d['choices_too_long']) + d['post_too_long'], RANK.index(d['sport'])))
    return {'day': n, 'plays': out}


def ruling(repo, n, pid):
    p = next(x for x in plays(repo, n) if x['id'] == pid)
    ans = p['options'][p['answer']]
    base = f"The ruling: {ans} ✅\n\n{p['why']}"
    link = f'\n\nPlay today\'s: {GAME}'
    text = base + f"\n\n{p['law']}" + link
    if xlen(text) > LIMIT: text = base + link
    return {'day': int(n), 'id': pid, 'answer': ans, 'post': text, 'length': xlen(text), 'too_long': xlen(text) > LIMIT, 'why': p['why'], 'law': p['law'], 'twist': p.get('twist')}


if __name__ == '__main__':
    print(json.dumps({'poll': poll, 'ruling': ruling}[sys.argv[1]](*sys.argv[2:]), ensure_ascii=False, indent=1))
