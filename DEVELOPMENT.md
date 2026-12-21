# Developing RSoccer

What the front page of the repository used to say, for whoever works on the code. The full notes are in
[CLAUDE.md](CLAUDE.md), the plan and its reasoning in [PLAN.md](PLAN.md) (Hebrew), and how everything works, in Hebrew, in
[README_HE.md](README_HE.md).

* `site/` holds the one shared copy of the front-end code. `tools/make_pages.py` writes each competition's pages from it into `<key>/`.
* `leagues/<key>/` holds each competition's identity (`league.json`) and any files of its own.
* `<key>/data`, `matches_detail`, `team_pages`, `player_pages` and `player_lab` hold the data the site loads.
  `tools/import_league.py` writes them from the league's build. Match files are packed (`tools/pack.py`), and `site/match.js` unpacks them.
* The site has three designs, chosen in the top bar: C (HUD) and A (Matchday) come from the shared brand kit and
  `site/portfolio-theme.css`; D (Daylight) is `site/daylight.css` plus the last part of `home.css`.
* `assets/social-preview.png` is the picture for the repository's settings (Settings, General, Social preview). `py tools/make_social.py` draws it from the season's goals.
  The pictures in `assets/readme/` are screenshots of the site in design D.
