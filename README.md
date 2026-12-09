# AAtrain Sports · public edition

The public version of [AAtrain Sports](https://23aatrain.github.io/prop-card/): https://23aatrain.github.io/aatrain-public/

- `public.js` (first script on every page): data loads live from prop-card; browser storage is kept apart from the main site's;
  nothing here can write to the owner's sheets, Apps Scripts or GitHub; analyst picks are shown as anonymous counts;
  the Line Shop uses each visitor's own books ("My books"); a 21+ / 1-800-GAMBLER footer on every page.
- `index.html`: the public home page (track record, Start here, sports).
- `tools/build_public.py` copies prop-card's pages and applies the public changes, and writes `public-names.js`
  (analyst names to hide). `.github/workflows/sync.yml` runs it every 3 hours.
- Not copied: prop-card's workflows and scripts, the Maker Lab and the golf tracker.
