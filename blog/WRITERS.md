# AAtrain Sports AI writers: how posts are written

The writers in `blog/writers.json` are AI. Every post names its writer and is labeled AI-written on the page. Since Dec 9 2026
the AI writers **draft** and AAtrain edits and publishes (see "Drafts" below); nothing an AI writes goes on
https://aatrainsports.aatrain.workers.dev/blog.html until he publishes it.

## Drafts (Dec 9 2026: "AI drafts, I edit")

Scheduled runs never write to `blog/posts/` or `blog/index.json` here (one exception: "ready" drafts, below). Every post they
would have published is saved as a draft in **23aatrain/prop-card** instead:

- `blog-drafts/<slug>.json` (indent 1) with: `slug`, `title`, `summary`, `writer` (writer id), `drafted_by` (same writer id),
  `sport`, `kind`, `date` (ET), `games`, `aatrain_bets`, `requests` ([] if none), `status` "draft", `created` (ISO UTC), and:
  - `body`: the full post in Markdown, written exactly as these rules say for a published post.
  - `facts`: the **framework** AAtrain writes from, in Markdown: each AAtrain bet as its callout; market line and total now and at the
    open, and the move; the model's numbers and gap (with the information-only note for bowls/CFP); opt-outs and injuries with dates,
    marking anything already priced (out before the last game, or reported before the line opened); then "### News links": 3 to 6
    dated, current-season links, one line each: `- Dec 8: what it says, in a few words [Source](url)`. Facts only, no opinions.
  - `tweet`: a suggested X post, 280 characters or fewer counting the link as 23: lead with the one number that stands out (model vs
    market), then the bet, then `https://aatrainsports.aatrain.workers.dev/blog.html?p=<slug>`. Units only, no "lock", no hype,
    at most one hashtag.
  - `card`: numbers for the share image: `{"bet": "<bet> <odds>", "market": "<line>", "model": "<line>", "gap": "<+x.x>"}`
    (strings; null for any the data doesn't have).
- Add the same summary fields (`slug`, `title`, `summary`, `sport`, `kind`, `date`, `status`, `requests`, `created`) to the TOP
  of `blog-drafts/index.json` (`{"note", "drafts": [...]}`), keeping valid JSON.
- A draft slug follows the post slug rules and must not match an existing draft or published post (add -2).
- Already drafted counts as done: skip a slate/kind or a request that already has a draft of any status.
- **Ready drafts:** AAtrain can mark a draft "ready" in the editor when his token can't publish. The hourly Blog it run publishes
  each ready draft exactly as written (never edits it): `blog/posts/<slug>.md` = `body`; an entry at the top of `blog/index.json`
  with `writer` "aatrain" and `drafted_by` = the draft's `drafted_by` if its `byline` is "aatrain" (or missing), otherwise
  `writer` = `byline` and `edited_by` "aatrain"; then sets the draft's `status` to "published" and `published_slug` in both
  prop-card files.
- Published posts written by AAtrain (`writer` "aatrain") are his; the rules below govern the AI's drafts, not his edits.

## Post files

- `blog/posts/<slug>.md`: the post body in Markdown (headings, paragraphs, **bold**, lists, tables, links). No HTML.
- `blog/index.json`: `{"posts": [...]}`, newest first. Each entry:
  `{"slug", "title", "writer": writer id or "desk", "sport": "nfl"|"ncaaf"|"ncaab"|"ufc"|"all", "kind": "preview"|"recap"|"edges"|"bet",
  "date": "YYYY-MM-DD" (ET), "published": ISO UTC, "summary": one sentence, "games": ["Away @ Home", ...],
  "aatrain_bets": ["Navy ML -122", ...] (AAtrain's own bets in the post, short form; [] if none),
  "requests": [request ids] (only on posts written for a Blog it request)}`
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
- One post per request: `kind` "bet", slug `<date>-<sport>-bet-<short name>`, by the sport's writer. Title names the
  bet. Open with the `## AAtrain's bet` callout for that bet, then **Why it works** from the full deep dive (at least
  3 searches, 2-4 insights, Sources line), the model's numbers for the game from the site's data, AAtrain's own
  "Why this bet" reason in the writer's words (`why`; it's his, so it can be quoted), a "tire check" of what could
  go wrong, and a one-line verdict. If `status` is "graded", write it as a recap of that bet (result and units first).
- Two requests for the same bet (same id) get one post, unless the earlier post was written before the game and the
  bet has since been graded; then write the recap and list the id again.
- Use the bet exactly as the request gives it (book, price, units). Never mention dollars, even if a request's text has them.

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
7. **Footer** (added by the page, not in the post): 21+, 1-800-GAMBLER, AI-written from AAtrain's models.
