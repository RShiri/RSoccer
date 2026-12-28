<a href="https://rshiri.github.io/RSoccer/"><img src="assets/social-preview.png" alt="RSoccer: every shot that became a goal in 2026/27, drawn on one pitch from where it was struck" width="100%"></a>

# RSoccer

Football statistics for seven competitions, match by match, and the pipeline that keeps them up to date. Open any game and see who really had the better chances, how each goal was built, and what every player did. Free, no sign-up, in English and Hebrew, on a computer or a phone.

### [Open the site →](https://rshiri.github.io/RSoccer/)   ·   [Is it up to date?](https://rshiri.github.io/RSoccer/status.html)

I built and run all of it: collecting the data, cleaning it, the xG model, the site and the checks.

| | |
|---|---|
| Matches with every shot and pass | 4,374 |
| Shots | 114,104 |
| Passes | 4.3 million |
| Players | 4,750 |
| Updates | run by scheduled tasks on one computer, published through GitHub |

Counted on 26 December 2026 from the files in this repository.

## How it works

```mermaid
flowchart LR
  subgraph sources[Sources]
    W[WhoScored<br/>events]
    F[FotMob<br/>fixtures, ratings]
    S[Sofascore<br/>Ligat HaAl, saved by hand]
  end
  subgraph repos[One pipeline per competition]
    R[scrape, clean,<br/>xG / xA / xGOT, build]
  end
  subgraph here[This repository]
    I[import and pack]
    V[possession value,<br/>player roles]
    P[make the pages]
  end
  W & F & S --> R
  R -->|XLALIGA, XEPL, XUCL, XSERIEA,<br/>XBUNDESLIGA, XLIGUE1, XLIGAT| I --> V --> P --> G[GitHub Pages]
  P --> H[health.json, run.json] --> C[daily check<br/>opens an issue]
  G --> B[smoke test<br/>in a real browser]
```

* **Pipelines.** Each competition has its own repository with the same shape: fixtures, match events, models, builders. [XLALIGA](https://github.com/RShiri/XLALIGA), [XEPL](https://github.com/RShiri/XEPL), [XUCL](https://github.com/RShiri/XUCL), [XSERIEA](https://github.com/RShiri/XSERIEA), [XBUNDESLIGA](https://github.com/RShiri/XBUNDESLIGA), [XLIGUE1](https://github.com/RShiri/XLIGUE1), [XLIGAT](https://github.com/RShiri/XLIGAT).
* **One updater.** `tools/sync_all.py` finds the matches that are over and not collected yet, runs only those pipelines, and publishes. It has limits it may not pass: 40 matches a day from WhoScored, a day's pause when it is blocked, and a time budget so that what is done always gets published. Until a match's events arrive, it is on the site from FotMob alone and marked as partial.
* **One front end.** The pages are written once, in `site/`. `tools/make_pages.py` gives every competition its own copy with its names, colours and rules. Plain HTML, CSS and JavaScript, with nothing to install.
* **Small files.** Match files are packed to about a third of their size (`tools/pack.py`), so seven competitions fit on GitHub Pages. Unpacking gives back exactly the same data, and that is checked before a file is written.

## How it is checked

* **66 tests** of the updater's limits, the table order, the possession-value model and the tools: `python -m pytest tests`. They run on GitHub on every push to `main` and every pull request.
* **A health check** every morning: a failed update, a match still waiting, a result that never came. It opens an issue and closes it when the problem is gone. Visitors see the same numbers on the [status page](https://rshiri.github.io/RSoccer/status.html).
* **A smoke test** after every publish: the main pages open in a real browser, at computer and phone size, in English and Hebrew. It fails on a script error, a missing file, an empty page or a page wider than the phone.
* **The xG model** against what happened: over 109,805 shots without penalties, 11,018 goals and 11,043 expected.

## What is on the site

| Competition | Seasons | |
|---|---|---|
| La Liga | 2022/23 to 2026/27 | [Table](https://rshiri.github.io/RSoccer/laliga/index.html) · [Clubs compared](https://rshiri.github.io/RSoccer/laliga/compare.html) |
| Premier League | 2022/23 to 2026/27 | [Table](https://rshiri.github.io/RSoccer/epl/index.html) · [Clubs compared](https://rshiri.github.io/RSoccer/epl/compare.html) |
| Champions League | 2022/23 to 2026/27 (the first two seasons: results only) | [Table](https://rshiri.github.io/RSoccer/ucl/index.html) · [Clubs compared](https://rshiri.github.io/RSoccer/ucl/compare.html) |
| Serie A | 2026/27 | [Table](https://rshiri.github.io/RSoccer/seriea/index.html) · [Clubs compared](https://rshiri.github.io/RSoccer/seriea/compare.html) |
| Bundesliga | 2026/27 | [Table](https://rshiri.github.io/RSoccer/bundesliga/index.html) · [Clubs compared](https://rshiri.github.io/RSoccer/bundesliga/compare.html) |
| Ligue 1 | 2026/27 | [Table](https://rshiri.github.io/RSoccer/ligue1/index.html) · [Clubs compared](https://rshiri.github.io/RSoccer/ligue1/compare.html) |
| Ligat HaAl | 2026/27 | [Table](https://rshiri.github.io/RSoccer/ligat/index.html) · [Clubs compared](https://rshiri.github.io/RSoccer/ligat/compare.html) |

### Watch a match again

The Match Centre has a written analysis, the stats, xG and win probability minute by minute, every shot, pass and dribble, average positions, heat maps and line-ups. For La Liga 2026/27 there is also the live pitch: choose a question and a range of minutes, replay any move step by step, and save it as a video.

![The live pitch: Sevilla 4-0 Racing Santander, every shot sized by its expected goals](assets/readme/live-pitch.png)

### Read a season

| | |
|---|---|
| ![The league table with expected and fair points](assets/readme/table.png) | ![A club page: Arsenal](assets/readme/team.png) |
| **The table, and what it should have been.** Expected points and "fair points" beside the real ones, and a projection of the final table. | **A page for every club.** Season story, strengths and weaknesses, probable eleven, where it scores and concedes. |
| ![A match page: Sevilla 4-0 Racing Santander](assets/readme/match.png) | ![Every club ranked on every metric](assets/readme/compare.png) |
| **A page for every match.** Before kick-off, the odds and the form; afterwards, the whole game. | **Clubs side by side.** Rank grid, style map, pass networks, set pieces, home and away. |

The Player Lab does the same for players: a percentile profile against others in the same position, the most similar players, form, maps, and a comparison of any two.

## How the numbers are made

* **Expected goals (xG) and expected assists (xA)** come from the project's own calibrated models.
* **Possession value** credits every pass, carry and defensive action by how much it changed the chance of scoring or conceding.
* **Match odds** use only what was known before kick-off, and the site shows how often they were right.
* **Data:** match events from WhoScored (Opta), Sofascore (Ligat HaAl) and FotMob, with Understat. The analysis, models and charts are this project's.

## Run it on your computer

```
python -m http.server 8795
```

in a clone of this repository, then open `http://localhost:8795/`. How the code is organised: [DEVELOPMENT.md](DEVELOPMENT.md). בעברית: [README_HE.md](README_HE.md).
