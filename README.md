# RSoccer

Football analytics for several competitions in one site: https://rshiri.github.io/RSoccer/

* `site/` holds the one shared copy of the front-end code. `tools/make_pages.py` writes each competition's pages from it into `<key>/`.
* `leagues/<key>/` holds each competition's identity (`league.json`) and any files of its own.
* `<key>/data`, `matches_detail`, `team_pages`, `player_pages` and `player_lab` hold the data the site loads. `tools/import_league.py` writes them from the league's build. Match files are packed (`tools/pack.py`), and `site/match.js` unpacks them.

See PLAN.md for the full plan.
