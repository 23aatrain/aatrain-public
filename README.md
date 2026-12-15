# AAtrain Sports · public edition

The public version of [AAtrain Sports](https://23aatrain.github.io/prop-card/): https://23aatrain.github.io/aatrain-public/

- `public.js` (first script on every page): data loads live from prop-card; browser storage is kept apart from the main site's;
  nothing here can write to the owner's sheets, Apps Scripts or GitHub; analyst picks are shown as anonymous counts;
  the Line Shop uses each visitor's own books ("My books"); a short disclaimer footer on every page.
- `index.html`: the public home page (track record, Start here, sports).
- `tracker.html`: My tracker, each visitor's own bet tracker (saved in their browser; grades spreads, totals, moneylines and
  team totals from Action Network final scores; CLV against the consensus close; backup/restore; copy AAtrain's open plays).
  The Line Shop's "Track it" button (public.js) adds bets to it.
- `tools/build_public.py` copies prop-card's pages and applies the public changes, and writes `public-names.js`
  (analyst names to hide). `.github/workflows/sync.yml` runs it every 3 hours.
- Not copied: prop-card's workflows and scripts and the Maker Lab. The golf live tracker (`golf-live.html`) is copied; its data and photos load live from prop-card.
- `x/` + `worker/x.js` + `.github/workflows/x-drafts.yml`: AAtrain Sports on X (daily drafts approved in Discord, then posted
  from the review page). See `x/README.md`.
