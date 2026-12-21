<a href="https://rshiri.github.io/RSoccer/"><img src="assets/social-preview.png" alt="RSoccer: every shot that became a goal in 2026/27, drawn on one pitch from where it was struck" width="100%"></a>

# RSoccer

Football statistics for six competitions, match by match. Open any game and see who really had the better chances, how each goal was built, and what every player did. Free, no sign-up, in English and Hebrew, on a computer or a phone.

### [Open the site →](https://rshiri.github.io/RSoccer/)

| Competition | Seasons on the site | |
|---|---|---|
| La Liga | 2022/23 to 2026/27 | [Table](https://rshiri.github.io/RSoccer/laliga/index.html) · [Clubs compared](https://rshiri.github.io/RSoccer/laliga/compare.html) |
| Premier League | 2022/23 to 2026/27 | [Table](https://rshiri.github.io/RSoccer/epl/index.html) · [Clubs compared](https://rshiri.github.io/RSoccer/epl/compare.html) |
| Champions League | 2022/23 to 2026/27 | [Table](https://rshiri.github.io/RSoccer/ucl/index.html) · [Clubs compared](https://rshiri.github.io/RSoccer/ucl/compare.html) |
| Serie A | 2026/27 | [Table](https://rshiri.github.io/RSoccer/seriea/index.html) · [Clubs compared](https://rshiri.github.io/RSoccer/seriea/compare.html) |
| Bundesliga | 2026/27 | [Table](https://rshiri.github.io/RSoccer/bundesliga/index.html) · [Clubs compared](https://rshiri.github.io/RSoccer/bundesliga/compare.html) |
| Ligue 1 | 2026/27 | [Table](https://rshiri.github.io/RSoccer/ligue1/index.html) · [Clubs compared](https://rshiri.github.io/RSoccer/ligue1/compare.html) |

## Watch a match again

The Match Centre has a written analysis, the stats, xG and win probability minute by minute, every shot, pass and dribble, average positions, heat maps and line-ups. For La Liga 2026/27 there is also the live pitch: choose a question and a range of minutes, replay any move step by step, and save it as a video.

![The live pitch: Sevilla 4-0 Racing Santander, every shot sized by its expected goals](assets/readme/live-pitch.png)

## Read a season

| | |
|---|---|
| ![The league table with expected and fair points](assets/readme/table.png) | ![A club page: Arsenal](assets/readme/team.png) |
| **The table, and what it should have been.** Expected points and "fair points" beside the real ones, and a projection of the final table. | **A page for every club.** Season story, strengths and weaknesses, probable eleven, where it scores and concedes. |
| ![A match page: Sevilla 4-0 Racing Santander](assets/readme/match.png) | ![Every club ranked on every metric](assets/readme/compare.png) |
| **A page for every match.** Before kick-off, the odds and the form; afterwards, the whole game. | **Clubs side by side.** Rank grid, style map, pass networks, set pieces, home and away. |

The Player Lab does the same for players: a percentile profile against others in the same position, the most similar players, form, maps, and a comparison of any two.

## How the numbers are made

* **Expected goals (xG) and expected assists (xA)** come from the project's own calibrated models. Checked against more than 100,000 shots: 11,018 goals scored, 11,043 expected.
* **Possession value** credits every pass, carry and defensive action by how much it changed the chance of scoring or conceding.
* **Match odds** use only what was known before kick-off, and the site shows how often they were right.
* **Data:** match events from WhoScored (Opta) and FotMob, with Understat. The analysis, models and charts are this project's.

## Run it on your computer

The site is plain HTML, CSS and JavaScript, with nothing to build. Clone it, then:

```
python -m http.server 8795
```

and open `http://localhost:8795/`. How the code is organised: [DEVELOPMENT.md](DEVELOPMENT.md). בעברית: [README_HE.md](README_HE.md).
