# PROGRESS — XSERIEA

Running log of the Serie A pipeline: every scrape, every platform change, and the
lessons behind both. Newest entries first in each section. Rows under **Scrape log** are
appended automatically by `seriea/progress_log.py` (called from `run_match.py`,
`scrape_whoscored.py`, `backfill.py` and the dashboard's Scraper button) — write the
Platform and Lessons sections by hand, or with:

```
py seriea/progress_log.py platform "what changed"
py seriea/progress_log.py lesson --worked "what to keep doing"
py seriea/progress_log.py lesson --failed "what not to repeat"
```

## Platform updates & changes

<!-- progress:platform -->

## Lessons — what worked / what didn't

<!-- progress:lessons -->

## Scrape log

<!-- progress:scrapes -->
| When | Season | Trigger | Target | Result | Took | Notes |
|---|---|---|---|---|---|---|
| 2026-12-08 18:51 | 2026-27 | scrape_whoscored.py | WhoScored ids 1980951,1980953,1980700 | ⚠️ 1 saved, 2 failed | 57s | — |
