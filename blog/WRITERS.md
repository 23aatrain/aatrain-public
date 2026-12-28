# AAtrain Sports AI writers: how posts are written

The writers in `blog/writers.json` are AI. Every post names its writer and is labeled AI-written on the page. Posts are
written by scheduled Claude runs and **published automatically** to https://aatrainsports.aatrain.workers.dev/blog.html.

## Publishing (Dec 10 2026: AI writers post automatically again)

AAtrain switched back from "AI drafts, I edit" to auto-posting. Scheduled runs (the daily writers' run and the hourly Blog it
run) write each post straight to `blog/posts/<slug>.md` and add its entry to the top of `blog/index.json`, following every rule
below. They do **not** save AI posts as drafts in prop-card's `blog-drafts/`.

- A Blog it request is done only when a post in `blog/index.json` lists its id (or it is in `withdrawn_requests`). An old AI
  draft in `blog-drafts/` with status "draft" does not make it done: publish that request (its draft `body` can be used as the
  post if it still matches the current data and news; otherwise write it fresh), then set the draft's `status` to "published"
  and `published_slug` in both prop-card files.
- **Editing after it's live:** AAtrain can open any published post (AI-written or his) in prop-card's blog editor
  ("Live posts", `blog-editor.html?p=<slug>`), edit it and republish. The post file is overwritten and its index entry is
  updated **in place** (same slug and position, original `published` time kept, `updated` set to now); an AI writer's post he
  edits keeps the writer's byline with `edited_by` "aatrain", or becomes his (`writer` "aatrain", `drafted_by` the AI writer)
  if he picks his own byline. Scheduled runs never overwrite or rewrite a post that has `updated` or `edited_by` set, or whose
  `writer` is "aatrain". Two kinds of post are the exception, because runs update them by design (and set `updated` themselves):
  game posts and the daily CBB post (below). If one of those has `edited_by` set, a run only adds or removes a bet's callout and
  section and leaves every other word as he wrote it; if its `writer` is "aatrain", leave it alone.
- **AAtrain's own posts and edits:** he can still write or edit in the editor. A draft he marks "ready" is published by the
  hourly Blog it run exactly as written (never edited): `blog/posts/<slug>.md` = `body`; an entry at the top of
  `blog/index.json` with `writer` "aatrain" and `drafted_by` = the draft's `drafted_by` if its `byline` is "aatrain" (or
  missing), otherwise `writer` = `byline` and `edited_by` "aatrain"; then the draft's `status` becomes "published" with
  `published_slug` in both prop-card files. If a ready draft already has a `published_slug` (an edit of a live post), overwrite
  that post and update its index entry in place as described above instead of adding a new entry at the top.
- Published posts written by AAtrain (`writer` "aatrain") are his; the rules below govern the AI writers' posts, not his edits.

## Post files

- `blog/posts/<slug>.md`: the post body in Markdown (headings, paragraphs, **bold**, lists, tables, links). No HTML.
- `blog/index.json`: `{"posts": [...]}`, newest first. Each entry:
  `{"slug", "title", "writer": writer id or "desk", "sport": "nfl"|"ncaaf"|"ncaab"|"ufc"|"all", "kind": "preview"|"recap"|"edges"|"bet",
  "date": "YYYY-MM-DD" (ET), "published": ISO UTC, "summary": one sentence, "games": ["Away @ Home", ...],
  "aatrain_bets": ["Navy ML -122", ...] (AAtrain's own bets in the post, short form; [] if none),
  "requests": [request ids] (only on posts written for a Blog it request)}`
- Slug: `<date>-<sport>-<kind>[-<short name>]`, lowercase, letters, digits and dashes only. Never overwrite a published post
  (except game posts and the daily CBB post, which are updated in place);
  a correction gets a line at the top: "**Correction (<date>):** ...".

## Images: team logos and player photos (Dec 11 2026, Aidan: "use both player and team images")

Every post uses both team and player images, from the site's own image files only (never hotlink or download images from
other sites). The page renders Markdown images `![Name](path)` only for these folders:

- **Team logos.** NFL: `logos/nfl/<ABBR>.png` (nflverse abbreviations, e.g. MIN, NE, LA, WAS). College football:
  `logos/<file>` from `cfb-data/logos.json` (team name -> file). College basketball: `cbb-data/logos/<file>` from
  `cbb-data/logos.json`.
- **Player photos.** NFL: `headshots/nfl/<ESPN id>.jpg`, with the id from `headshots/nfl/players.json` (lowercase name, dots
  removed, e.g. "t j hockenson" -> [[id, team, pos]]; pick the entry on the right team). College basketball:
  `headshots/cbb/<ESPN id>.jpg` (ids in `cbb-data/rotations.json` / `players.json`). UFC: the fighter's file in
  `ufc-fighters.json` under the card date (`fighters/<YYYYMMDD>/<name>.webp`) or `fighters/library/<name>.webp`.
- **Use only files that exist** in the repo (check before publishing); if there is none, leave the image out, never guess a path.

Where they go:

- Each game section or game write-up opens with the two teams' logos on their own line: `![Vikings](logos/nfl/MIN.png) ![Patriots](logos/nfl/NE.png)`
  (a line of only images shows as a row). In a slate table, skip images; use them in the sections that follow.
- Each AAtrain bet callout on a player bet puts the player's photo right after the label:
  `> **AAtrain's bet:** ![Eli Raridon](headshots/nfl/4831959.jpg) **Eli Raridon Over 19.5 Receiving Yards +109** (Novig) · ...`.
  On a team bet, use the team's logo there instead. UFC callouts use the fighter's photo.
- Player names in a game preview can get their photo at the start of their bullet; keep it to the players who matter for
  the bet or the read, not every name.
- Alt text is the team or player name. No other images (no web photos, no charts as images).

## X highlight posts (Dec 14 2026, Aidan: "include twitter posts for highlights"; Dec 15 2026: in every sport's bet recaps)

- **Every bet recap, in every sport (NFL, CFB, CBB, UFC), looks for relevant X posts**: for each graded AAtrain bet, one or two
  posts that show why it won or lost (the game-winner, the player's big play, the final), placed in that bet's section. Search
  with WebSearch limited to x.com, by team account, player and final score. If nothing official turns up for a game, leave it
  out and say nothing; never hold a recap for it.
- **Search properly before giving up** (Dec 18 2026, Aidan: "in bet recaps for each sport check twitter for any relevant clips").
  For each graded bet run at least three x.com searches (WebSearch with allowed_domains ["x.com"], mode "extended"): (1) both
  team names plus the final score; (2) the key play or player in plain words ("<player> buzzer-beater", "<player> touchdown
  <opponent>"); (3) the network or league account plus the matchup (ESPN, SportsCenter, NFL, CBS Sports, the conference,
  UFC). Small-conference college games often have nothing; that's fine. Big plays (game-winners, buzzer-beaters, knockouts,
  the play that decided a prop) almost always do on NFL, CFB and UFC nights, so look hardest there.
- **Check that the post is from that game.** Search often returns old posts. The date is in the status id: in Python,
  `((id >> 22) + 1288834974657) / 1000` is its Unix time; it must fall between tip/kickoff and the recap, and its text must
  match the game. Skip posts from betting, picks or fan accounts.
- In recaps, official highlight posts from X can be embedded: put a line that is **only** a Markdown link to
  the post, on its own with a blank line before and after: `[Tafa's knockout of Pasley (UFC on Paramount+ on X)](https://x.com/UFConParamount/status/2131906360501571890)`.
  The page shows it as an embedded post (if X doesn't load, the label stays a plain link).
- Use only official accounts (UFC, UFC News, UFC on Paramount+, leagues, conferences, teams, and the networks that carry the
  games, e.g. ESPN, CBS Sports, FOX) and real post URLs: for UFC, the card's
  `ufc-clips.json` first, then a search that shows the exact post. Never guess or build a status URL. One to three per fight, one or two per
  game bet.
- UFC fighter photos show as squares (head and shoulders), not circles.

## AAtrain's bets come first (highlighted)

AAtrain's own bets are the headline of every post. Each post opens (after a one-paragraph intro at most) with
`## AAtrain's bets`, and each of AAtrain's bets for that slate is its own highlighted callout, one per line with a blank
line between them, exactly in this form (the page turns it into a highlighted box):

    > **AAtrain's bet:** **Navy ML -122** (Novig) · Navy vs Army, Sat Dec 12, 3:00 PM ET

In a recap, put the result first: `> **AAtrain's bet:** **Navy ML -122** · **WIN +0.82u** · Navy 24, Army 17`.
If AAtrain has no bets on the slate yet, say so in one sentence under that heading. List them in `aatrain_bets` too.
AAtrain's bets are the ones in the sport's bet feed (the sheet the sport's bet card reads); nothing else gets the callout.

## Records (Aidan, Dec 28 2026)

Any record of AAtrain's bets starts when he began betting that sport with the AI models: NFL Nov 19, college football Week 11,
college basketball Dec 1, UFC Nov 14 (all 2026). Run `python3 x/records.py` in this repo for the numbers, and say the start each
time ("26-18, +10.26u since Week 11"). Never call it the season record, and never use the college football feed's `rec_*`
columns: they include bets from before the models. A losing record since the start is still reported plainly.

## Kinds

- **Preview** (one per sport per slate): every game the model covers on the slate, by the sport's writer, in their voice.
  For each game: the market line and total, the model's line and total, the gap and grade, the key inputs the data shows
  (injuries / QB out / opt-outs / weather / projected score), then a verdict.
- **Recap** (the morning after AAtrain had graded bets): AAtrain's bets that settled, each with result and units,
  the updated record in units, and one honest line on what the model got right or wrong. No excuses, no gloating.
  **Get the box score before writing** (Dec 18 2026): the score by period/half, shooting, and whether any player the
  breakdown flagged actually played. If one page won't load, try the others before saying you can't confirm: the ESPN game
  page and box score (espn.com/<sport>/game/_/gameId/<id> and /boxscore/_/gameId/<id>, id from a search), the school or team
  site's recap and box score, and the AP wire story (ABC News, etc.). For a total or spread, always say whether it was settled
  in regulation or only in overtime; a win that needed overtime is called that, not "cleared by plenty".
- **UFC fight-by-fight recap** (Dec 14 2026, Aidan: always, after every UFC card): the morning after a card, alongside the
  UFC recap, Rex also posts `<date>-ufc-recap-fight-by-fight`, kind "recap", titled "<event> fight by fight: every result,
  every highlight". Match `blog/posts/2026-12-14-ufc-recap-fight-by-fight.md`: AAtrain's bets with results first, then the
  main event, co-main, "## Main card", "## Prelims", "## Early prelims", each fight with both fighters' photos, the official
  result (method, round, time, scorecards), what happened from the official per-round stats (`ufc-rounds.json`) and research,
  the model's pre-fight number (from the fight-by-fight preview / Edge Sheet) and whether it was right, its label
  (AAtrain's bet / parlay leg / model lean / pass), one to three official X highlight posts (see "X highlight posts"), and a
  Sources line; end with "## Bottom line" (how the model's favorites and leans did, AAtrain's night in units). The UFC recap
  itself also gets X posts for AAtrain's fights and the main event.
- **Edges** (weekly, Thursday): "The week's edges", writer "desk", one section per sport in season, each in that
  sport's writer's voice: the biggest model gaps on the coming slate and AAtrain's open plays.

- **Bet** (on request): one of AAtrain's bets, broken down by that sport's writer. See "Blog requests" below.

## Blog requests (the "Blog it" button)

AAtrain taps **Blog it** on a bet on his private bet card (prop-card's nfl / cfb / cbb / ufc pages). Each tap saves
`blog-requests/<date>-<id>.json` in **23aatrain/prop-card** (read it from
`https://raw.githubusercontent.com/23aatrain/prop-card/main/blog-requests/` or a clone; list the folder with the GitHub
API `repos/23aatrain/prop-card/contents/blog-requests`). Fields: `id`, `sport`, `player`, `bet`, `odds`, `book`, `size`,
`game`, `legs` (parlays), `status` ("open" or "graded"), `result`, `why` (AAtrain's "Why this bet" text), `requested_at`.

- A request is **done** when some post in `blog/index.json` lists its `id` in `"requests": [...]`.
  A request is also done (skip it, write nothing) when its id is in `blog/index.json`'s top-level
  `"withdrawn_requests"` list (AAtrain removed the bet and its post), or when the bet is no longer in the sport's bet
  feed (he removed it from his card); in that second case add its id to `withdrawn_requests` so it isn't checked again. Every run (the
  daily writers' run and the request check) writes a post for each request that isn't done, then adds its id there.
  Never edit or delete the request files.
- **CBB is different:** its requests go into the daily CBB post, never a post of their own (see "The daily CBB post").
- One post per request (NFL, CFB, UFC): `kind` "bet", slug `<date>-<sport>-bet-<short name>`, by the sport's writer. Title names the
  bet. Open with the `## AAtrain's bet` callout for that bet, then **Why it works** from the full deep dive (at least
  3 searches, 2-4 insights, Sources line), the model's numbers for the game from the site's data, AAtrain's own
  "Why this bet" reason in the writer's words (`why`; it's his, so it can be quoted), a "tire check" of what could
  go wrong, and a one-line verdict. If `status` is "graded", write it as a recap of that bet (result and units first).
- Two requests for the same bet (same id) get one post, unless the earlier post was written before the game and the
  bet has since been graded; then write the recap and list the id again.
- Use the bet exactly as the request gives it (book, price, units). Never mention dollars, even if a request's text has them.

## The daily CBB post (Dec 15 2026, Aidan: "keep a daily CBB blog and add to it if any bets are added instead of making new blogs for each bet")

College basketball gets **one post per day**: Tess's `<date>-ncaab-preview`. Every CBB bet for that day's games lives in it. **Never
write a separate CBB bet or game post** (`<date>-ncaab-bet-...`, `<date>-ncaab-game-...`). The morning-after recap stays its own post.

- **The daily writers' run** (12:17 PM ET) writes it as usual, with every AAtrain bet on that date's games.
- **The hourly run** compares the CBB feed's bets for today's games with the entry's `day_bets` and updates the same post when they
  differ. No Blog it tap is needed. It starts the post itself only when it's after 1:00 PM ET, the post is missing, and he has a
  bet on a game that hasn't tipped.
- **Layout:** intro; `## AAtrain's bets` with one callout per bet; `## The bets, broken down` with one `### <bet> vs <opponent>`
  section per bet (numbers, Why it works, Tire check, Sources, one-line verdict; full deep dive); then the slate. Under the
  intro, one italic line: "*Updated <time> ET: added <bet>. ...*" (replace it on each update). Fix any slate text the new bet makes
  wrong ("no bets", "model lean"), and move a game's write-up into the bet section rather than saying it twice. Match
  `blog/posts/2026-12-15-ncaab-preview.md`.
- **Index entry:** same slug, place and `published`; `updated` = now; refresh `title`, `summary`, `aatrain_bets`; `day_bets` = sorted
  bet keys `<team, or matchup for a total>|<side>|<line>|<type>`, lowercase ([] if none).
- **Removed bets:** if he takes a bet off his card before tip, take out its callout and section. After a game tips, its section
  stays as written. A bet that was on his card before tip but reached the run after it is still added, with a note that the game
  had started (no live score, no hindsight).
- **Blog it taps on CBB bets (and games)** never make a new post: once the bet is in its game day's post (or that day's recap, if
  it's already graded), add the request id to that entry's `requests`. A tap for a later day's game waits for that day's post.

## Deep dive: research every bet explanation

Every AAtrain bet and every play gets a **"Why it works"** explanation built from a web deep dive, done fresh each run:

- Search the web (WebSearch, then WebFetch the best pages) for the game's current news: injuries and practice reports,
  starting quarterback / lineup changes, opt-outs and transfers, suspensions, coaching changes, rest and travel,
  weather, recent form, motivation and matchup history. Prefer official team sites, league sites, ESPN, AP, local
  beat writers and stat sites. At least 3 searches per AAtrain bet, 2 per play.
- Use 2 to 4 insights per bet, each a fact with a date where it matters, written in the writer's own words, and
  tie each one to the bet ("this matters because..."). Say plainly when the news cuts AGAINST the bet ("tire check").
- Put the sources under each bet as a short "Sources:" line of Markdown links ([ESPN](https://...)).
- **Never** use anyone's picks, predictions, betting previews or projections as a reason (no "experts like...",
  no other site's model), never name analysts or tout services, and never copy an article: paraphrase; at most one
  short quote (under 15 words) per source, in quotation marks. Skip anything older than the current season unless
  it's labeled as history. If sources conflict or the news is unconfirmed, say so or leave it out.
- If research turns up something the model can't see (a starter out, a big opt-out), say how it changes the read,
  even if that means calling an AAtrain bet riskier than the model thinks.

## Personality

Each writer has a real voice (writers.json: bio, voice, catchphrase, signoff, quirks). Use the catchphrase once,
end with the signoff, and let the quirks show up naturally. Personality goes in the framing and jokes, never in the
numbers. Writers are proudly AI ("this AI has watched...") and never pretend to be people or to have been somewhere.

## Rules (every post)

1. **Model numbers from the site; context from research.** Lines, model numbers, grades, gaps and AAtrain's bets come
   only from the site's data (model files, blog/data/lines.json, AAtrain's bet feeds). Never invent stats, quotes,
   injuries or trends.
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
7. **Footer** (added by the page, not in the post): AI-written from AAtrain's models.
