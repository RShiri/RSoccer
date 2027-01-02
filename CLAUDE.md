# CLAUDE.md — RSoccer (read this first)

One public site for every competition: https://rshiri.github.io/RSoccer/ (GitHub `RShiri/RSoccer`,
Pages serves `main` root, `.nojekyll`). Plan and reasoning: PLAN.md (Hebrew).

## Layout
```
index.html leagues.js          home page (competition cards); leagues.js written by make_pages.py
site/                          THE ONE COPY of the front-end, written in La Liga's terms
  index/match/team/compare/player_compare .html + .js, *.css, match_export.js
  rsoccer.js                   competition switcher (added to every page)
leagues/<key>/league.json      identity: names (en/he), brand, accent, folders, fotmob id, source, png_base
leagues/<key>/site/            files of its own: portfolio-content.js, winprob_params.js
<key>/                         GENERATED per competition: translated site files + data the pages load
  data/ matches_detail/ team_pages/ player_pages/ player_lab/ database/
team_logos/<key>/              crests (pages use ../team_logos/<key>/)
leagues/<key>/league.json      one per competition; "status": "planned" keeps it off the site and out of the updater
                               "hidden": true keeps a live one out of the switcher and home page (still scraped and built);
                               Serie A was hidden 2026-12-09 and shown again 2026-12-10 once all 2026-27 matches had WhoScored data
tools/                         make_pages, import_league, pack, sync_all, backup_raw, sync_core, compare_repos, new_league
```

## How data gets here
* **Every competition is scraped and built in its own repo** (XLALIGA, XEPL, XUCL, XSERIEA; RSoccer has no
  pipeline of its own since 2026-12-08, when `pipeline/` moved out to RShiri/XSERIEA). `py tools/import_league.py <key>` copies the
  build output from `leagues/<key>/league.json "source"` into `<key>/`. It packs the match files and points
  the matplotlib PNG links at the old site (`png_base`), so RSoccer ships no PNGs.
* **Serie A (2026/27 only)** is built in XSERIEA: `py seriea_update.py` refreshes FotMob fixtures, scrapes
  new WhoScored ids (`seriea/scrape_range.py`) and runs the builders; `seriea/weekly_update.py` adds commit + push.
* **New competitions: `py tools/new_league.py <key>`** (presets bundesliga, ligue1) writes `leagues/<key>/league.json`
  as "planned" and a local repo `Desktop\X<KEY>` translated from XSERIEA (FotMob id / names / country code, WhoScored
  region + tournament + slug, paths, env prefix); `--github` creates the public repo. XBUNDESLIGA and XLIGUE1 exist
  (public repos RShiri/XBUNDESLIGA, RShiri/XLIGUE1): both went live 2026-12-21 from pages saved by hand (MD1-14). Going live: schedule, WhoScored data
  (scrape_range or saved pages), club-name aliases in `<pkg>/scrape_whoscored.py` (new repos start with Serie A's: PSG, Bayern Munich, RBL...), crests
  (`<pkg>/download_crests.py`), builders, `leagues/<key>/site/portfolio-content.js`, Hebrew names in `leagues/teams_he.json`, then "status": "live".
* **Pages saved by hand** (every `X<KEY>` repo): open a match's Match Centre on WhoScored, Ctrl+S "HTML only" or "Single File" into one folder, then
  `py <pkg>/import_saved_pages.py --season 2026-27 --dir <folder> [--dry-run]`; pages of other leagues are skipped. No WhoScored request is made.
* **Incremental build** (2026-12-21, `<pkg>_dashboard/build_cache.py` in every source repo): `build_site.py` rebuilds only the matches whose raw file, club
  names, extras or builder code changed, and keeps unchanged seasons' player rows (cache in `<pkg>/matches/.build_cache.json`, git-ignored). La Liga 29 -> 6 min.
  Any change to a dashboard .py, xg_core* or xgot_core rebuilds everything; `<PKG>_FULL_BUILD=1` forces it.
* `py tools/make_pages.py` then writes every `<key>/` page from `site/`, translating names, brand and
  accent (tools/sync_core.py pairs) and versioning assets (`?v=` content hash).
* `py tools/sync_all.py` does all of it, then commits and pushes through `gh` (no credential window).
  `publish()` takes a lock (`rsoccer_publish.lock`), refuses while `.git/MERGE_HEAD` exists or while hand-edited files
  (`site/`, `tools/`, `home.*`, `leagues/*/league.json`, docs) have uncommitted changes, aborts a conflicted merge, and
  `import_league.py` refuses to delete a folder's files when its source is missing or would lose >20%. Commit your edits first.
* **ONE scheduled process for every league: `\RSoccer\RSoccer_Update`** (every 15 min, `pythonw tools\sync_all.py --auto`,
  registered by `tools/register_update_task.ps1`). Each tick lists, per competition, matches that are over and have no raw
  scrape; a competition with something due runs its own pipeline (`<repo>/<pkg>/weekly_update.py` in XLALIGA/XEPL/XUCL/XSERIEA) one at a time, never two Chromes at once, then everything is imported and pushed.
  Quiet competitions still run every 3 days (fixture changes); a run that leaves the same due list backs off 30 min → 24 h;
  any held `<pkg>_scrape.lock` (a scrape started by hand) skips the tick. `--check` shows what is due. State + log:
  `%LOCALAPPDATA%\RSoccer\update_state.json`, `update.log`. The per-site tasks (LaLiga_AutoUpdate, LaLiga_WeeklyUpdate,
  UCL_AutoUpdate, EPL_WeeklyUpdate, RSoccer_Sync) are disabled; don't re-enable them, or two scrapes collide.
* **FotMob-only fixtures: `\RSoccer\RSoccer_Fixtures`** (every 3 h, time limit 3 h since 2026-12-22, `pythonw tools\fixtures_update.py`, registered by
  `tools/register_fixtures_task.ps1`, 2026-12-15 with the user's OK). Per competition: `build_schedule.py` (no browser), and only
  if the schedule changed (ignoring `generated_utc`) `build_site.py`, commit + push in the source repo, then `sync_all.publish()`.
  RSoccer_Update (the scraping updater) is disabled by the user's choice since 2026-12-13: ask before enabling it.
* **The weekend's scrape: `\RSoccer\RSoccer_Monday`** (Mondays 07:00, hourly for 12 h, `pythonw tools\sync_all.py --auto`,
  registered by `tools/register_monday_task.ps1`, 2026-12-17 with the user's OK). `due_matches()` also counts matches saved
  from FotMob alone in the last 21 days, unless `~/.rsoccer/ws_block.json` says WhoScored is cooling down.
* **Daily catch-up: `\RSoccer\RSoccer_Catchup`** (09:00, or when the computer is next on; `pythonw tools\sync_all.py --catchup`,
  registered by `tools/register_catchup_task.ps1`, 2026-12-19 at the user's request, copied from the World Cup's WC2026_Catchup,
  which is now disabled). Nothing missing = it ends in seconds; otherwise only the competitions with a missing match run.
  Scraping runs hold `rsoccer_update.lock` and wait for `rsoccer_fixtures.lock`; the fixtures task skips while one is going.
  A failed rebuild/push/publish is retried next run (`%LOCALAPPDATA%\RSoccer\fixtures_state.json`); schedules are compared with the committed copy.
* **Ligat HaAl: its own updater `\RSoccer\RSoccer_Ligat`** (2026-12-22, the user's choice; daily 10:00, `pythonw XLIGAT\ligat\round_update.py`, registered by
  `tools/register_ligat_task.ps1`). Once per round, two days after its last match: imports the Sofascore round file the user saves by hand
  (`XLIGAT/ligat/sofascore_saver.js` -> Downloads), builds, `sync_all.publish()` (highlights via videos.py); no file = the round's FotMob results are published once, and `py -3.12 XLIGAT/ligat/rounds_due.py` (read-only) lists the rounds to save, asked on demand: no reminder of any kind (no toast, issue or Claude task: the user's choice). league.json `"scrape": "manual"` keeps it
  out of sync_all's scraping, fixtures_update and the health alert; `"cross": false` out of the cross views; `events_source: sofascore` -> `data-untimed="1"`
  hides the views that need the order of play (`.needs-time`, `D.untimed`). Never WhoScored.
* **Health alert** (2026-12-17, the user's request): every run that scraped writes `run.json` (rc per competition) and then
  zips the raw scrapes (`backup_raw.py`, ~45 s). `.github/workflows/health.yml` runs `tools/health_check.py` daily at 05:00 UTC
  and opens one `site-health` issue (GitHub app notification) when an update failed, a match played before the latest
  Monday is still unanalysed, 3+ matches have no result, or nothing was committed for 4 days; it closes the issue when clear.
  Manual run with `test` ticked opens a test issue. Splitting the season file was measured and dropped: 0.12 MB gzipped.

* **`status.html`** (2026-12-26, linked from the home page's footer): the same `health.json` and `run.json` for a visitor, per competition, English and Hebrew.
  Hand-edited at the root, reads both files in the browser, writes nothing. Ligat HaAl is in its `BY_HAND` list: all its matches are "partial" by design.
* **Unit tests on GitHub** (2026-12-26, `.github/workflows/tests.yml`): `pytest tests` on every push to main and pull request, on Linux with a sparse checkout (add a
  folder there when a test starts to read it). `tests/conftest.py` stands in for `msvcrt` and `taskkill`, which only Windows has.

## Skills: which one for which work (reviewed 2026-12-21, all already installed)
* **Changing how a page looks or works: `impeccable`** (`audit` / `critique` / `polish` / `harden`). Keep the site's own look (the tokens at the top
  of `site/styles.css`: Barlow Condensed, one lime signal colour, cut corners); don't let a skill replace it. Its launcher downloads a program on
  first run and its `hooks on` runs after every edit: neither is approved, so read its reference files directly.
* **Any chart or pitch map: `dataviz`**: run its colour check on the two club colours, label marks directly, keep a table view.
* **Before publishing a front-end change: `web-design-guidelines`**; phone feel `mobile-native`; long names, Hebrew, empty data `break-ui`; Hebrew
  text and RTL `hebrew-toolkit`. Load one or two per task, not all.
* **Football chart rules** (after Nutmeg's chart canon, github.com/withqwerty/nutmeg; the plugin is not installed: hooks in every session + an MCP
  server): one question per view, and the headline counts the same events the marks show; circle AREA = xG; xG over time is a step line; flat pitch for
  reading, 3D only for a replay the reader controls; one team at a time for passes; say so when the sample is small.
* **Rejected, don't install:** Football Match Report (scrapes WhoScored itself, past our daily limit), sports-skills football-data (ESPN / Understat, not
  our sources; market values are already on FotMob's match page), Set Piece Strategy (coaching advice), Superdesign (needs an account, runs `npx ...@latest`), UI/UX Pro Max (10 MB, generic),
  Frontend Design (invents a new identity; `impeccable` covers it).

## Gotchas
- **One player page: the Player Lab tab.** The old comparison page lives inside it: `player_compare.js` runs in an
  embedded mode when `#view-playerlab` exists, loaded by `app.js pcShow()` the first time the tab renders and driven by
  `window.LL_PC.show(season, mainKey, compareKey)`. Clicks inside it on another player come back through
  `window.LL_PC_onSelect` → `app.js openPlayer`. Player links everywhere are `index.html#<season>/playerlab/<Team @@ Player>`
  (a `hashchange` handler opens them); `player_compare.html` is only a redirect for old links.- **No stored match images, no links to the old sites.** `import_league.py` sets `png`/`png_dark` to null; every Match
  Centre draws its image in the browser (`match_export.js`, "Download image").
- **The World Cup is not part of RSoccer** (the user's call, 2026-12-08): it stays its own site on XWORLDCUPTWIT. Only
  the live leagues are here, and the home page's counts cover only them.
- **One top bar on every page** (`site/rsoccer.js`, also written to the site root for the home page): it takes over
  brand.js's portfolio bar (`.rs-bar`, which carries the language and design buttons), hides the portfolio links and
  shows RSoccer + the competitions. Pinned on the home page only; the competition pages pin their own header.
* **Edit the front-end in `site/` only.** `<key>/*.html|js|css` are regenerated (and stale ones removed).
  Write chart colours as La Liga's literals (`#d7ff3a` lime, etc.); make_pages swaps the accent per league.
* **Packed match files** (`tools/pack.py`): a list of records becomes `{_k, _v}`, player names index `_n`,
  booleans 0/1 for the keys in `_b`. `site/match.js unpack()` restores the exact object (checked on all
  1,671 La Liga files). This is about 3× smaller, so four leagues fit Pages' 1 GB. UCL is packed too since 2026-12-17.
  Player Lab files are packed too (`pack.pack_lab`: each row's opponent → index into `_o`; `app.js plUnpack()`).
* **Files make_pages writes into `<key>/data/`**: priors.js, h2h.js, stars_<season>.js (each match's best-rated player, for
  the round-up), and for UCL domestic.js (its clubs' domestic league games: the odds use them, see match_preview.js domPrior).
  crests.js where a club's crest is not in team_logos/<key>/ (a FotMob link, another league's file, or "" = none): match.js crestSrc().
  `import_league.py` leaves them alone (MADE_HERE). Old seasons' stars files are written once.
* **UCL uses `site/` too** (since 2026-12-17): `league.json "format": "cup"` makes make_pages write
  `<html data-format="cup">`; the JS reads it (`CUP` in app/team/compare/player_compare.js) for the league-phase and old
  group tables, the knockout bracket, round keys (md1..md8 + stage names), the 8/24 projection cut-offs and cup wording.
  Cup-only / league-only HTML uses the classes `cup-only` / `league-only` (styles.css hides the other). The front-end
  copies in `XUCL/ucl_dashboard/` are no longer used here.
  `own_files` (league.json) are a league's portfolio files only: `portfolio-content.js` (+ UCL's `winprob_params.js`);
  every `import_league.py` copies them from the source repo over `leagues/<key>/site/`, so change them there first
  (`XLALIGA/laliga_dashboard/`, `XEPL/epl_dashboard/`, `XUCL/ucl_dashboard/`); Serie A's lives only here.
* **WhoScored's fixtures calendar is 403 to headless Chrome** (Dec 2026). Season match ids come in one
  block, about 2.2 ids per match in matchday order (other competitions interleave), so Serie A scrapes an id
  RANGE: `py seriea/scrape_range.py` (in XSERIEA) ` 2026-27 <lo> <hi>`. It records each id in `ws_range_<season>.json`
  (saved / other / nodata) and uses a fresh Chrome per 25 ids, because Chrome dies every 20–40 loads.
  2026/27: season 11126, stage 25518; MD14 ≈ 1980951.
* **`<pkg>/ws_session.py` (polite shared WhoScored session) is NOT used by the live scrapers** (XLALIGA, XEPL, XUCL, XSERIEA open their own Chrome per match); the
  user chose to leave it so (2026-12-20). Only the XBUNDESLIGA / XLIGUE1 scrapers call it. Don't connect it without asking.
* **Scrape limits live in `tools/sync_all.py`** (2026-12-20, the user's choice): 40 matches a day from WhoScored for all leagues together;
  a block (two Cloudflare pages in a row, or three matches in a row without WhoScored) stops asking it for 24 h, and until then new matches are saved from
  FotMob alone and completed later; no league starts after 100 min, scraping stops at 115, a league run is ended at 145, so the publish fits the task's 3 h.
  Passed to each `<pkg>/backfill.py` as `RSOCCER_MAX_MATCHES` / `RSOCCER_STOP_AT` / `RSOCCER_FOTMOB_ONLY`; it answers through `RSOCCER_REPORT`.
  `--check` shows today's count and the pause. State: `_ws_day`, `_ws_pause_until` in `update_state.json`. Tests: `tests/test_sync_limits.py`.
* **A build cut off by a shutdown** leaves `<pkg>/matches/.rebuild_pending`: the next scraping or fixtures run finishes it, and `publish()` keeps the
  competition's last good copy until then.
* **Club names change accents between seasons** ("Deportivo Alaves" → "Alavés"): look clubs up through `RS_U.fold` (JS) / `fold()` (make_pages).
  Names and seasons from a URL: `RS_U.dec` + `RS_U.bare` tables. Hebrew: brand.js sets `dir="auto"`, portfolio-theme.css forces it to right-to-left.
* **FotMob's JSON API is 401 without x-mas** since 30 Nov 2026: `seriea/fotmob_pages.py` (every pipeline has a copy) reads the
  public page's `__NEXT_DATA__` instead (season fixtures and match details).
* Raw scrapes are git-ignored in each source repo (`<pkg>/matches/`). Backup: `py tools/backup_raw.py` writes one zip per
  competition-season to `C:\Users\<you>\RSoccer_backup` (outside OneDrive) with SHA256SUMS; `--verify` checks them.
* Pushes: never force. If rejected: `git pull --no-rebase`, resolve, push. Commit trailer per the user's rules.
* **Past seasons are frozen** (the user's rule, 2026-12-22): routine runs (sync_all, fixtures_update, import_league, make_pages, possession_value,
  roles, build_cross) write only each competition's newest season; a past season's files (data/<s>.js, team/player pages, player_lab/<s>/, its match
  files, stars, m/ stubs, pv/roles/cross files) are neither rewritten nor removed, and data/index.js / players_all.js / player_lab/_index.js keep
  their past entries. Only `--past-seasons` (or `RSOCCER_PAST_SEASONS=1`, inherited by children) changes them, logged loudly. `rs_common.frozen()`.
* **Publish commits only generated paths** (2026-12-22, `sync_all.generated_paths()`: `<key>/`, team_logos, pv, roles, cross, run/health/hub/search/leagues/rsoccer.js,
  sitemap, index.html's versions); `HAND_EDITED` (also .github, assets, 404.html, status.html, roles/player_photos.json) blocks it, re-checked after make_pages; a stale
  `.git/index.lock` (30 min+, no git running) is removed. Children run with `PYTHONUTF8=1` (`rs_common.child_env`). `tools/rs_common.py`: one league filter
  (`leagues("site"|"updating"|"live")`) and one name fold (`ascii_name`: ø→o before NFKD). `run.json` keeps each competition's latest `{rc, note, time}`;
  a fixtures rebuild that works clears an earlier failure. health.json has `partial` / `oldest_partial` (alert past 21 days).
  possession_value caches its two models (`%LOCALAPPDATA%\RSoccer\pv_models`, `--refit`),
  import_league skips unchanged match files (`import_stamps`, `--no-stamps`). Every page's rs-meta block sets `window.RS_SEARCH_V` (search.js's hash).
* **Per-competition table zones**: league.json `"zones"` (list of `{cls, from, to, en, he}`, negative places count from the
  bottom; classes z-ucl, z-uclq, z-uel, z-uecl, z-po, z-rel) is written into app.js (`/*ZONES*/`) by make_pages; without it
  La Liga's are used. The projection's "relegated" column uses the z-rel places.
* **Search in Hebrew**: `leagues/teams_he.json` (club → Hebrew name or list of names). make_pages prints any club missing from it.
* **Clubs level on points** (2026-12-20): league.json `"tiebreak": "h2h"` (La Liga, Serie A) puts `data-tiebreak="h2h"` on `<html>`; `RS_U.rank()`
  (site/util.js: projection, position race, round-up) then uses the games between them once all are played. The table itself is ordered by
  `rank_rows()` in `XLALIGA` / `XSERIEA` `build_data.py`: keep both the same. `tests/test_rank.py`. new_league.py copies XSERIEA: take
  `rank_rows()` out of a league that uses goal difference (Germany, England). Texts: classes `tb-h2h` / `tb-gd`.
* **xPts and Fair Pts** (2026-12-21): the table's two optional columns (buttons above it, kept in `ll-table-cols`; a phone starts with Fair Pts only).
  Fair Pts = `RS_U.fairResult()` (util.js): xG 0.4+ apart = a win, closer = a draw, unless one side has 1.8x the other in 3 of shots / on target / big chances /
  box entries. 0.4 gives 25% draws over 3,782 league games (really 24.5%). The Match Centre's "Fair result" line uses it too. `tests/test_fair_result.py`.
* **Players are drawn, not photographed** (2027-01-02, the user's choice): every picture comes from `RS_ART.src(photo, club, {num, season})` (`site/art.js`): a portrait from
  `art/<FotMob id>-<club>.webp`, or a shirt in the club's colours with the number for a player who has not been drawn. The data's `photo` only gives the player's id; no photo is loaded.
  `art/data.js` (`tools/art.py`, run by make_pages) lists the portraits, club colours and last shirt numbers. **Everyone with a photo is drawn** (2,947 players
  on 2027-01-02). One player = one line of `tools/portraits/players.txt` (`<FotMob id> <style> <colour> <beard> [marks]`, codes in hair.py `CODES`) and his proportions in
  `measures.json` (head shape, eyes, nose, mouth, skin, measured on a front photo with mediapipe; heads.py turns them into the shape and adds one of eight kinds of head, `TYPES`; `form=square` or `low=1.05` in a line overrides it; never change `norm.json`). `first=pedri` keeps the hair, skin and beard of the first drawing (Barcelona's eleven; `exact` = its head too): the user chose them, don't redraw them from the photo. **Calm on purpose** (the user's choice, 2027-01-02): nobody smiles, and head shapes differ only mildly (`CALM` in heads.py).
  A new player: add both, then `py tools/portraits/render.py <id>` (needs `resvg-py pillow`) and make_pages. A player who changes club only needs the render.
  face.py draws, player.py joins the parts; people / first / xi.py hold the first hair shapes; posts.py gives the same drawings to the LinkedIn and X posts.
  Beards are read from an enlarged mouth-and-jaw crop of the photo, never from a small sheet: `M` / `B` only when hair covers the skin, a shadow is `t` (Cancelo was drawn with a full beard by mistake). Never guess how a player looks: describe him from a photo, and never publish the photo. `tests/test_art.py`.
* **Player ids from FotMob**: the builders match FotMob ids by name; `leagues/player_photos.json` (WhoScored id -> FotMob id) fills the rest in `import_league.py`,
  also in the line-ups. A new league needs `<pkg>/backfill_fotmob_player_ids.py` once (FotMob only), then a rebuild.
* **xG calibration checked 2026-12-21**: 109,805 non-penalty shots, 11,018 goals v 11,043 xG. Refitting on 2022-26 (Platt, isotonic, big chance / header terms) made
  2026-27 worse, so the model stays. The Premier League's 2026-27 shortfall (0.89 goals per xG) is finishing: FotMob's xG says the same.
* **Shots on target, blocked shots, saves: `<pkg>/shot_rules.py`** in every source repo (2026-12-21). WhoScored has no BlockedShot event: a blocked shot is a `SavedShot` with
  the qualifier `Blocked`, and the block is a `Save` with `OutfielderBlock`. Cleared off the goal line (`SavedOffline`) = on target; `FromShotOffTarget` is not a save. Equal to FotMob
  in 1,114 of 1,114 team-matches. Never test the event type alone. An own goal is a `Goal` event of the side that conceded it and is not a shot (`is_shot()`; total shots are counted again too). Raw files keep the old counts in `match_stats`; `build_data.py` counts again from the events. The xGOT model was trained
  with blocked shots, so `xg_model.py` recalibrates it (`_XGOT_CAL`): remove that if the model is retrained. Tests: `tests/test_shot_rules.py`.
* **Projection** (app.js `runProjection`): 60% xG + 40% goals, the same blend in make_pages `strengths()` (priors.js). The odds come from 3,000 plain
  simulations; the "Likely range" from 2,000 more with 12% noise on each strength (backtest, six seasons: holds 79%; the noise made the odds worse).
  Under the table `projCharts()` draws the points ranges and, for leagues, the chance of every finishing place (`at`, from the 3,000 runs, so it agrees with the odds).
* **Club scatters** (app.js `teamScatter`): `cfg.fit` fits the axes to the clubs (`"same"` = one scale for both); under 620px the chart is drawn at the phone's width.
* **Long pages on a phone** (2026-12-21, util.js): `RS_U.folds()` folds compare.html's sections and the xG tab's charts under their headings at 640px and under (the choice is kept in
  `ll-folds-<page>`); `RS_U.more()` shows the first few and a "Show all" button. A new section on either page folds by itself. Above 640px nothing folds.
* **Two clubs, one hue**: match.js `teamColours()` and match_preview.js `CC.pair()` move the away side to its second colour when the hues are within 28°, not only when the shades are close.
* **Match links**: make_pages `stubs()` writes `<key>/m/<id>.html` (own title + summary for link previews, then opens match.html); the Share / Copy link
  button gives it. `sitemap()` writes `sitemap.xml` (only on a full run). Data credit: class `src-credit` on every competition page and the Data tab.
* **Link previews, icon, phone manifest**: make_pages puts one `<!--rs-meta-->` block into every page's head (description,
  og:*, icons, manifest); they are in `assets/`: icons by `py tools/make_icons.py`, the link picture `og.png` by `py tools/make_social.py`.
* **Smoke test** (`.github/workflows/smoke.yml`, `tools/smoke_test.py`, 2026-12-17): after every Pages build and daily
  05:30 UTC it opens each live competition's main tabs, latest match, a team page and the comparison in Chromium (desktop +
  phone) and opens one `site-smoke` issue on a JS error, a 404/5xx, an empty page or a page wider than a phone; closes it when clear.
  Five pages per league are also opened in Hebrew and switched to English (`check_lang`): Hebrew left on screen fails (labels drawn in JS must redraw on
  `data-site-lang`, with a MutationObserver as in team.js).
  `py tools/smoke_test.py http://localhost:8795/` checks a local copy.
* **Shared helpers: `site/util.js`** (`window.RS_U`: esc, he, xg rounding, share) loads before the page scripts on index / match /
  team / compare. `tools/build_hub.js` loads it before match_preview.js. rsoccer.js keeps its own copies (the home page has no util.js).
* **Service worker: `sw.js`** at the site root (hand-edited, registered by rsoccer.js): HTML network-first, every other file served
  from the phone and refreshed in the background. To retire it, replace it with one that calls `self.registration.unregister()`.
* **Missing Hebrew:** make_pages runs `tools/i18n_check.py` (it mirrors brand.js: data-he, data-he-html, RS_I18N keys, whole-paragraph keys)
  and prints the static page texts with no translation. Site size is printed too; past 750 MB see ARCHIVE_PLAN.md.
* **Player roles** (2026-12-22, `tools/roles.py`, run by sync_all after possession_value): `leagues/roles.json` defines four position groups (mid / wing / st / cb), three roles each and their metrics; a role score = mean percentile of its metrics among the same group in the same competition + season (floor = 45% of the top minutes, 135-600). Output `roles/defs.js` + `roles/<key>_<season>.js` (`LL_ROLES`, `RS_U.roles` in util.js). Standouts: card "Player types" (role Venn + table view, line 75-95), role scores in the Stat list (`r_<group>_<role>`), four "Roles" scatter presets with the line drawn, and a role card under the Player radar. Hebrew is inline (`rT()`), not RS_I18N. `tests/test_roles.py`.
* **Possession value + how chances are made: `tools/possession_value.py`** (run by sync_all on every import). It reads the match
  files AND the raw WhoScored files (`<repo>/<pkg>/matches/`, cached per match in `%LOCALAPPDATA%\RSoccer\pv_raw`) for the
  defending: tackles, interceptions, recoveries, blocks, clearances, aerials, keeper actions (VAEP values). `pv/<key>_<season>.js`
  rows: `[mins, pv_moves, pv_all, n, pv_def, n_def, 24 zones moves, 24 zones defending]` (6 along x 4 across, thousandths):
  Player Lab "Def PV/90" + "Where he adds value", Standouts board. `pv/chances_<key>_<season>.js` (`LL_CH`, `chance_class()`):
  compare.html section 15 and the team page; classes and colours in `RS_U.CHANCE` (util.js). `--report` prints AUC, repeatability.
  Also `pv/chains/<key>/<id>.js` (`LL_CHAIN`, `chain_of()`): the move before each goal / 0.1+ xG chance, valued action by action, for
  the Match Centre block "The move before the shot" (match.js `buildChain`); the chances file's `w` (12x8 ball wins per club, `op`
  opponent passes, `wx` mean height) feeds the team page "Where they win the ball". Player Lab "Against his position" = `plStrips()`.
* **The goalkeeper's passing** (2026-12-29, the user's request): `tools/keeper_play.py` (run by sync_all after possession_value) reads the raw WhoScored files and writes `pv/keeper_<key>.js`
  (`LL_KP`, season -> club; newest season only, `{}` for Ligat HaAl): each keeper pass is one of to a defender / short / short lost / long into an aerial duel / long without one, plus
  duels won, who had the ball next and who goes up. Team page section "What the goalkeeper does with the ball" (`renderKeeper`, hidden for a season without data). `tests/test_keeper_play.py`.
* **The team page has two views** (2026-12-29, the user's request: the club report is part of the team page): **Overview** (short) and **Tactical analysis**
  (`#<season>/<club>/tactics`; team.js `setView`, new sections drawn by `site/team_tactics.js`, folded on a phone). `tools/tactics.py` (run by sync_all, only leagues whose matches or texts
  changed; `--force`, `--facts <club>`) runs `tools/club_report/` (load, analyze once per league; club, deep, extra, goals, facts, say per club) and writes `pv/tactics/<key>/<season>/<club>.js`
  + the list `pv/tactics/<key>.js` (every competition; `{}` for UCL and Ligat HaAl, which show the older sections only). Newest season only. **The numbers change every round, the tactical points
  stay** (the user's rule): a point already made is dropped only when its rank has clearly left the band (`HOLD`, kept in the file's `sel`). Sentences are rules in `say.py` (English + Hebrew
  pairs, never a typed number: facts by name, `check()` refuses the rest); `text/<key>-<club>.json` holds text written for one club (Arsenal, Barcelona), stamped with `--stamp`, and a slot whose rank moved 5+
  places goes back to the rule. `"goals"` in the same file corrects one goal's type / side / note. `tests/test_tactics.py`.
* **Official highlights** (2026-12-22, the user's choice: La Liga 2026-27, Real Madrid and Barcelona only): `tools/videos.py` (sync_all runs it after live_extra) reads
  FotMob's match page field `content.matchFacts.highlights` (a YouTube link), keeps it only if YouTube's oEmbed answers and the channel is in league.json
  `"videos": {"teams": {season: [clubs]}, "channels": ["@LaLiga"]}`, and writes `pv/video/<key>.js` (`LL_VID`, match id -> `{y, ch}`; every competition gets one,
  `{}` when empty). A missing video is asked again until 7 days after the match (`--all` for older ones). match.js `wireVideo()`: a "Match highlights" link next to
  "Download image" and one line in Goal replays, both opening YouTube in a new tab. No player in the page: LaLiga blocks its videos on other sites. No clip per goal exists. Research:
  most leagues have one (EPL: club channels, some not embeddable); UCL none. Ligat HaAl (every match, @Ipflofficial): FotMob links few, so its uploads are
  also matched by title (round, clubs, score; TITLED in videos.py) from the channel's RSS feed each run and from its Videos page saved by hand
  (`py tools/videos.py --import-saved <file.mhtml|.html>`; never read the channel by script). Seen uploads: `%LOCALAPPDATA%\RSoccer\video_uploads.json`. `tests/test_videos.py`. Ask before adding clubs or leagues. Never download or re-upload video.
* Matches saved from FotMob alone (`sources` without "whoscored") show a "Partial data · FotMob" tag (Matches tab, home cards via hub.js `fo`).
* New UI text needs English and Hebrew (portfolio-content.js RS_I18N or data-he-html). Demos in English.
* **Hebrew = right to left** (2026-12-22): the head script of every page and `rsoccer.js applyLang()` set `<html lang="he" dir="rtl">` (and a Hebrew tab
  title) while Hebrew is on. Text the scripts draw: `RS_U.bi(en, he)` / `RS_U.biH(enHtml, heHtml)` (util.js, data-he / data-he-html, brand.js swaps them
  both ways), or a key in `site/i18n_he.js` (RS_I18N exact text, RS_I18N_RX [regex, replacement] for texts with numbers; La Liga's terms, make_pages
  renames them). In Hebrew, rsoccer.js also writes dates the Hebrew way and wraps signed numbers, scores, ranges and minutes in invisible LTR isolates
  (U+2066..2069), so never parse numbers back out of the DOM text. svg / canvas / range inputs stay left to right (charts and pitches never mirror), and the
  head-to-head rows (scoreboard, match cards, stat bars: styles.css) keep home on the left like the pitches. The smoke test fails when a page has more
  English left in Hebrew than its allowance (`EN_ALLOW` in smoke_test.py).
* **Live pitch** (2026-12-21, `site/live_pitch.js`, SVG): an optional view of the Match Centre ("Classic view | Live pitch", kept in `ll-match-view`, `?view=live` opens it),
  only for the seasons in league.json `"live_pitch"` (the user's choice: La Liga 2026-27 only; ask before adding more). One question at a time (chances, attacks, passes,
  dribbles, shape, control, defence, players) over a range of minutes, 3D on request, step-by-step replays, video / image saving; `?lv=passes&lt=15-60` opens a question and minutes.
  It follows the design the visitor chose (tokens in the `.lp` block of match.css) and the clubs' colours; `match.js wireLive()` loads it on demand and hides the sections it stands in for (`LIVE_DUP`).
  Its extra data is `pv/live/<key>/<id>.js`, written by `tools/live_extra.py` (sync_all runs it): defending from the raw files, FotMob's momentum, market values and formations
  (read once per match from its public page). "Match story" (`tell()`) plays the goals, penalties, red cards and biggest chances in order and can be saved as a video; `ev` (cards, substitutions) feeds the
  buttons under the chart; Players has a card with a comparison (`card()`), the other questions their own numbers (`numbers()`). Without that file the Defence question and Momentum are simply not offered; a match with no passes shows Chances only.
* **Match page sections merged** (2026-12-21): "Team shape and pass network" (`buildShape`) replaced the pass network and the average positions; "Goal replays" replaced the all-goals map.
  Shot map: circle area = xG, names only on goals and xG 0.30+. The analysis and the stats use two even columns from 900px (`.mv-story`, `.stat-cols`).
* **Three designs** (top bar C / A / D): C and A are brand.js's (`site/portfolio-theme.css`, **D is the default since 2026-12-29**, the user's choice; a reader's own choice is kept); **D "Daylight"** (2026-12-21) is this site's own: `site/daylight.css`
  (loaded last on every competition page) + the last part of `home.css`. brand.js doesn't know it, so a small script in each page's head sets it from `rsoccer-style` in localStorage (or `?style=d`).
  In D the page is white and pitches are green "islands" with the dark tokens. A colour literal written by a script needs a rule in section 7 of daylight.css; club colours go through
  `RS_U.onPage()` (lines and bars on white) and `RS_U.onGrass()` (marks on a pitch). D's own colour is soft sage `#d5e3a1`, not lime (2026-12-23, the user's choice, also on the portfolio and RSFootEconomy); lime stays for marks on a pitch and in C / A. Lime on grass is written `#d7ff3b` so make_pages doesn't swap it. A new competition needs its `--band` / `--deep` / `--tint` there, and its `--acc` line in home.css.
* **Home page menu** (2026-12-22, `cross.js` at the root, hand-edited): the same eleven tabs as a competition page, each across every competition:
  Overview (home.js) | Standings | Matches | Players | Standouts | Teams | Team Lab | Player Lab | xG Analysis | Data | Projection. Addresses `#standings`,
  `#players/<ALL|GK|DEF|MID|FWD>`, `#playerlab/<k>~<Team @@ Player>/<k>~<...>`, `#teamlab`, ... (old `#clubs` / `#tables` still open). Data: `cross/<season>.js`
  (each club's table row + compare.html's metrics, each player's season totals + PV per 90) and `cross/<season>_m.js` (every match, and for a season in
  progress the projection: 3,000 seeded runs per competition, app.js's model), with `cross_index.js`, all written by `tools/build_cross.js` (make_pages
  runs it); loaded only when a tab opens. Per 90, percentiles within the position, minimum 40% of the club's minutes; UCL rows are off by default where
  they would count the same clubs twice; the page says leagues differ in strength. xPts in the xG tab: Poisson from each match's xG. Data's CSVs are made in
  the browser. Smoke test opens the ten tabs (desktop + phone).
* The repository's front page is README.md (pictures in `assets/readme/`, social preview `assets/social-preview.png`, drawn from the season's goals by `py tools/make_social.py`; uploaded by hand); notes for developers are in DEVELOPMENT.md.
