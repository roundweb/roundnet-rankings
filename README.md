# Roundnet Ranking Report

Fantasy football rankings, trades and league views built on Sleeper. A static site, no server:
`index.html` (the whole app), `manifest.webmanifest` + `sw.js` + `icon-*.png` (Add to Home Screen, offline
page). Hosted with GitHub Pages from `main`.

Each visitor types their own Sleeper username. Rankings, settings and history are saved in that browser
(localStorage, keys starting `fhq.`), so everyone who opens the page gets their own. Settings has a backup
download and an optional sync link.

## Things to know
- **Sync link:** stored on jsonblob.com, a free public service. Anyone with the link can read and change that
  data. The page keeps `?sync=` out of the address bar so copying the page address never shares it.
  On iPhone, a home-screen app has its own storage: paste the sync link into Settings there once.
- **After changing `index.html`**, bump `CACHE` in `sw.js` (roundnet-v1 -> v2) so installed copies drop the old one.
  (It fetches the network first anyway; the cache is only for offline.)

## Ideas for later
1. **Trade values go stale.** The DynastyProcess values (FantasyPros consensus) are baked into `index.html`
   (`<script id="dpnow">` current values, `<script id="dphist">` 53 weekly snapshots, last 2026-12-18).
   Nothing refreshes them. A weekly GitHub Action could pull DynastyProcess's public data from their GitHub
   repo, map player ids to Sleeper ids, and rewrite those blocks (or see 2).
2. **One 700 KB file.** About 300 KB is that value history. Moving it to a separate `values.json` that the page
   fetches would keep `index.html` small and make the weekly refresh a data-only commit.
