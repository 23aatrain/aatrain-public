# AAtrain Sports on X: how the daily posts work

Set up Dec 14 2026. Aidan asked for an AAtrain Sports X (Twitter) account with a daily post and a short write-up, approved in
Discord before anything goes out. Two drafts a day:

- **Morning recap** (scheduled run about 9:30 AM ET): yesterday's results for AAtrain's bets plus a teaser for the newest blog post.
- **Late-afternoon play** (scheduled run about 4:20 PM ET): AAtrain's play of the day with a short write-up on why.

## Flow

1. A scheduled Claude run writes a draft and adds it to the top of `x/queue.json`, then pushes to `main`.
2. `.github/workflows/x-drafts.yml` sends the draft to Aidan's Discord X drafts channel with a signed review link (36 hours).
3. The drafting run also sends Aidan a push notification with the draft and stops. **Nothing posts until he replies in that run's
   chat** ("post", or edits then "post"). Ignoring it skips that day's post.
4. On his reply, the run posts it in his own Chrome with Claude in Chrome (he is signed in to X there): the first post, then each
   later post as a reply under it (the write-up thread). Since Dec 14 2026 Aidan chose browser posting over the X API; the
   API posting code in `worker/x.js` (`/x/post`) is unused and the review page is only a preview.

Secrets (never in this repo): GitHub `DISCORD_X_WEBHOOK`, `X_APPROVE_KEY`; Cloudflare worker `X_APPROVE_KEY` (same value),
`X_API_KEY`, `X_API_SECRET`, `X_ACCESS_TOKEN`, `X_ACCESS_SECRET` (the X app's OAuth 1.0a keys with Read and Write).
(Posting is from Chrome, so links cost nothing.)

## `x/queue.json`

`{"note": ..., "drafts": [...]}`, newest first, keep the 30 newest. Each draft:

```
{"id": "2026-12-15-am" | "2026-12-15-pm", "kind": "recap" | "play", "title": "short label for Discord",
 "created": ISO UTC, "posts": ["main post", "reply 1 (write-up)", "reply 2 (optional)"], "bets": ["Howard ML +111", ...]}
```

Never change or remove a draft that is already in the file (Aidan may be reviewing it). A rerun on the same day uses the id
with `-2` added. If there is nothing worth posting (no graded bets yesterday and no blog post; no bet on today's card), add no
draft.

## Writing rules

- **Every post at most 270 characters** by X's count (links 23, emoji 2). Check with a script before saving. 2 or 3 posts per
  draft: the main post plus one or two write-up replies.
- **Units only, never dollars.** The feeds' `note` columns can carry dollar amounts ("To win $47.74 on $20"): never use them.
- **Only AAtrain's real bets**, exactly as on his card (team or player and team, line, odds, book optional). Never invent a bet,
  never tout a bet that isn't on his card, and only bets his card already lists (he only bets what the model calls +EV).
- **Honest results.** Report losses and losing records plainly, with the real numbers (records from `x/records.py`). No
  "lock", "guaranteed", "free money", "can't lose", no hype about returns.
- **No analyst or tout names** (the public site keeps analysts anonymous). Model reasoning is fine.
- Voice: confident, plain, a bit of personality, like a sharp friend. 1-2 emoji at most, 2-3 hashtags at most (e.g. #CBB
  #GamblingX). Player bets name the player and his team.
- **Every main post links back to the site** (Aidan, Dec 28 2026: "on the posts give a link back to my page"; this replaces the
  old no-links rule). One link per post, in the main post, counted as 23, after a short label. Use the page that matches:
  NFL bet `nfl.html`, college football `cfb.html`, college basketball `cbb.html`, UFC `ufc.html`, blog teaser
  `blog.html?p=<slug>`, records or a mixed recap the home page, bracket `cbb-bracket.html`, player grades `<sport>-players.html#<position>`, NFL sim `nfl-sim.html`, You're the Ref
  `games.html`, all under https://aatrainsports.aatrain.workers.dev/ . Never write "link in bio".
- No "21+" or "bet what you can afford" line (Aidan, Dec 14 2026: not needed).
- Write it in your own words; never paste a blog paragraph.

## Records (Aidan, Dec 28 2026)

Only give records from when he started betting that sport with the AI models and the site: NFL Nov 19, CFB Week 11, CBB Dec 1,
UFC Nov 14. `python3 x/records.py` works them out and prints a ready line for each. **Always say the start** ("since Week 11");
never call one of these "season", "season so far", "all-time" or "every bet", and never use cfb.csv's rec_* columns (they count
bets from before the models). Losing records since the start are still reported plainly. If someone asks on X, the answer is
that earlier bets were before the models and aren't in the record.

## Data

- Bets and records (no dollar columns): `https://raw.githubusercontent.com/23aatrain/prop-card/bet-feeds-data/<file>?t=<unix>`
  (nfl.csv, cfb.csv, cbb.csv, ufc.csv; check `status.json` first). Record columns (`rec_w`, `rec_l`, `rec_p`, `rec_units`)
  are on the first data row of each file, but **take records only from `python3 x/records.py`** (see Records). The site's home page track record is at https://aatrainsports.aatrain.workers.dev/.
- Blog posts: `blog/index.json` in this repo (newest first; `summary`, `aatrain_bets`, `writer`); post text in `blog/posts/`.

## Model posts: bracketology (daily) and NFL playoff odds (Mondays), Dec 28 2026

Aidan asked for a daily March Madness bracket post showing what changed, and an NFL playoff sim post every Monday.
`x/cards.py` works out the changes from the model's saved versions in prop-card, writes the posts and draws the picture:

```
git clone --filter=blob:none --no-checkout --shallow-since="10 days ago" https://github.com/23aatrain/prop-card pc
cd pc && git sparse-checkout set --no-cone /cbb-data/bracket.json /nfl-sim.html && git checkout main && cd ..
python3 x/cards.py bracket pc out      # or: nfl
```

Draft ids are `<date>-bracket` and `<date>-nflsim`, kinds `bracket` and `nflsim`. The picture goes on the first post. It says
`skip` when nothing changed. These are model projections, not bets: never turn one into betting advice.

## Player grades (daily, a different sport and position each day), Dec 28 2026

Aidan asked for "a daily post about player grades, rotating each day". `python3 x/cards.py players pc out` picks the sport and
position from the date (`ROTATION`: 14 days through NBA, men's and women's college hoops G/F/C and NHL C/LW/RW/D/G; a sport out of
season is passed over) and makes the top 5 post plus a top 10 picture. Same pc clone as the model posts, with these files:
`git sparse-checkout set --no-cone '/*-data/player_grades.json' '/*-data/profiles.json' '/*-data/grades.json' /cbb-data/rotations.json`.
Draft id `<date>-players`, kind `players`. It ranks exactly as the site's player grade pages do. NBA and NHL pictures use the
team's letters until logos are saved as `logos/nba/<team>.png` and `logos/nhl/<team>.png` (the script picks them up by itself).
Never use player photos.

## Typing into X's composer (learned Dec 28 2026)

X's editor drops or scrambles text when an emoji is typed in the same call as the rest: a first line went missing, and arrow
lines came out with the wrong team next to each percentage. For any post with emoji or ⬆ ⬇: type the text up to the emoji, type
the emoji in a call of its own, wait 1 second, press ctrl+End, then type the rest of that line. **Read the whole composer back
and compare every line and number with the draft before clicking Post.** If it is wrong: ctrl+a, Delete, and type it again.
Type every multi-line post **one line at a time, with Enter as its own key press**; a whole block typed in one call loses lines.
What worked (Dec 28 2026): when the first line has an emoji in it, words typed before the emoji vanish, so type the emoji first, then
the rest, and add the opening words last with ctrl+Home. In a list with ⬆ ⬇, type each line's text first, then press Home and add the arrow.
Wait 1 second around every emoji.
A thread can be written in one go: "Add post" for each reply, then "Post all".

## You're the Ref poll (daily), Dec 28 2026

Aidan asked for a daily You're the Ref post: the play as a poll, the ruling the next day as a reply to it. `x/ref.py poll <games clone>`
lists today's plays, `x/ref.py ruling <games clone> <day> <play id>` gives the ruling (clone 23aatrain/atrains-games). Choices are
at most 25 characters; shorten one only without changing its meaning. Draft id `<date>-ref`, kind `ref`, plus a `ref` object
`{"day", "id", "choices"}`; when there is a ruling to post it is the draft's last item, prefixed "RULING FOR <play id>: " (not posted text).
After posting, record it in `x/ref-posted.json` (newest first, keep 30): `{"day", "id", "sport", "url", "posted", "ruled": false}`;
set `ruled` true once its ruling is up. Never give away the answer in the poll post.

## Pictures (Dec 28 2026)

X's feed shows a 680 px JPEG, so small type turns to mush. Every picture is square (1200 px drawn at 2x), with nothing under 30 px
and only the headline facts; the detail lives on the linked page. Upload the PNG itself, never a screenshot of it.

## Posting (every draft)

Only after Aidan's clear yes in that run's chat. Post from the built-in browser (the Claude desktop app's browser pane), not
Claude in Chrome (Aidan, Dec 30 2026). Load its tools in one ToolSearch (query `mcp__remote-devices__Claude_Browser__`, max_results
64; if only `enable__mcp__remote-devices__Claude_Browser` is there, call it first) and the anthropic-skills:built-in-browser skill.
If it can't be reached, stop and tell him; don't switch to Chrome. Open https://x.com/home in a new tab (preview_start) and check
the account is @AAtrainSports **before typing anything**; if it is signed out or another account, stop and tell him (never type a
password or code). At https://x.com/compose/post type post 1 as in "Typing into X's composer", use "Add post" for each reply, read
everything back against the draft, then click "Post all" once ("Post" for a single post). Check the profile shows it once; never
post twice. If a step fails twice, stop and say what posted. End with the link to post 1 and close the tab.

Pictures: the built-in browser had no file upload tool on Dec 30 2026. If a draft has a picture and there is still none, stop before
posting and ask him whether to post it without the picture.
