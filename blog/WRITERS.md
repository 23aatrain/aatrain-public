# AAtrain Sports AI writers: how posts are written

The writers in `blog/writers.json` are AI. Every post names its writer and is labeled AI-written on the page. Posts are
written by a scheduled Claude run and published to https://23aatrain.github.io/aatrain-public/blog.html.

## Post files

- `blog/posts/<slug>.md`: the post body in Markdown (headings, paragraphs, **bold**, lists, tables, links). No HTML.
- `blog/index.json`: `{"posts": [...]}`, newest first. Each entry:
  `{"slug", "title", "writer": writer id or "desk", "sport": "nfl"|"ncaaf"|"ncaab"|"ufc"|"all", "kind": "preview"|"recap"|"edges",
  "date": "YYYY-MM-DD" (ET), "published": ISO UTC, "summary": one sentence, "games": ["Away @ Home", ...],
  "aatrain_bets": ["Navy ML -122", ...] (AAtrain's own bets in the post, short form; [] if none)}`
- Slug: `<date>-<sport>-<kind>[-<short name>]`, lowercase, letters, digits and dashes only. Never overwrite a published post;
  a correction gets a line at the top: "**Correction (<date>):** ...".

## AAtrain's bets come first (highlighted)

AAtrain's own bets are the headline of every post. Each post opens (after a one-paragraph intro at most) with
`## AAtrain's bets`, and each of AAtrain's bets for that slate is its own highlighted callout, one per line with a blank
line between them, exactly in this form (the page turns it into a highlighted box):

    > **AAtrain's bet:** **Navy ML -122** (Novig) · Navy vs Army, Sat Dec 12, 3:00 PM ET

In a recap, put the result first: `> **AAtrain's bet:** **Navy ML -122** · **WIN +0.82u** · Navy 24, Army 17`.
If AAtrain has no bets on the slate yet, say so in one sentence under that heading. List them in `aatrain_bets` too.
AAtrain's bets are the ones in the sport's bet feed (the sheet the sport's bet card reads); nothing else gets the callout.

## Kinds

- **Preview** (one per sport per slate): every game the model covers on the slate, by the sport's writer, in their voice.
  For each game: the market line and total, the model's line and total, the gap and grade, the key inputs the data shows
  (injuries / QB out / opt-outs / weather / projected score), then a verdict.
- **Recap** (the morning after AAtrain had graded bets): AAtrain's bets that settled, each with result and units,
  the updated record in units, and one honest line on what the model got right or wrong. No excuses, no gloating.
- **Edges** (weekly, Thursday): "The week's edges", writer "desk", one section per sport in season, each in that
  sport's writer's voice: the biggest model gaps on the coming slate and AAtrain's open plays.

## Rules (every post)

1. **Only the site's own data.** Use the public data files and pages of 23aatrain/prop-card (model files, grades,
   the Line Shop's public odds, AAtrain's bet feeds). Every number in a post must come from those files at the time of
   writing. Never invent stats, quotes, injuries or trends. If a number isn't in the data, leave it out.
2. **No paid or third-party picks.** Never name an analyst or a pick service, never repeat SportsLine or Action Network
   picks, write-ups or projections (ignore every `sl_*` field), never quote another site's article.
3. **Plays vs leans.** Call something a **play** only if it is on AAtrain's bet card (the sport's bet feed) or flagged
   profitable on the site ("Profitable only" on a pre-game board). Everything else is a **model lean** or **pass**,
   and says so. AAtrain doesn't bet NFL game totals or team totals: never call those plays.
4. **Units only.** Never mention dollars. Prices in American odds.
5. **Honest and plain.** No guarantees, "locks", "free money" or urgency. Say when there's no edge. Recaps report
   losses as plainly as wins.
6. **No real-person impersonation.** The writers are invented AI personas; never present them as people, and never
   write as or quote real people. Players, coaches and fighters may be named only as the data names them.
7. **Footer** (added by the page, not in the post): 21+, 1-800-GAMBLER, AI-written from AAtrain's models.
