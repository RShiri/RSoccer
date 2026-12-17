"""Add FotMob's team stats (xG, shots, possession...) to raw match files that were saved without them.

    py tools/backfill_fotmob_stats.py <key> [--season 2026-27] [--limit N]

Matches scraped while FotMob's API answered 401/403 were saved from WhoScored alone, so their
`stats_by_source` has no "fotmob" entry and the Match Centre's xG source comparison is empty
(Serie A: 0 of 150 in Dec 2026). This reads each such file in <repo>/<pkg>/matches/<season>/,
fetches the match through that repo's own scraper (public match page, no browser, no WhoScored)
and writes stats_by_source["fotmob"] back. Nothing else in the file changes. Then rebuild the
league (<pkg>_dashboard/build_site.py) and publish.
"""
import argparse
import glob
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sync_all as S  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("key")
    ap.add_argument("--season")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--pause", type=float, default=2.0, help="seconds between FotMob pages")
    a = ap.parse_args()
    lg = [l for l in S.leagues() if l["key"] == a.key][0]
    repo, pkg = S.pipeline(lg)
    season = a.season or S.newest_season(pkg)
    sys.path.insert(0, pkg)
    os.chdir(pkg)
    import scraper  # that league's own scraper.py
    files = sorted(glob.glob(os.path.join(pkg, "matches", season, "*.json")))
    todo = []
    for f in files:
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        x = ((d.get("stats_by_source") or {}).get("fotmob") or {}).get("xg") or {}
        if x.get("home") is None:
            todo.append(f)
    if a.limit:
        todo = todo[:a.limit]
    print(f"{a.key} {season}: {len(todo)} of {len(files)} files have no FotMob stats")
    ok = 0
    for i, f in enumerate(todo, 1):
        mid = int(os.path.splitext(os.path.basename(f))[0])
        try:
            fm = scraper.fotmob_fetch_match_details(mid)
            st = {} if fm.get("_fotmob_unavailable") else scraper._parse_fotmob_stats(fm)
        except Exception as e:      # one match failing never stops the rest
            print(f"  {mid}: {type(e).__name__}: {e}")
            st = {}
        if (st.get("xg") or {}).get("home") is not None:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
            d.setdefault("stats_by_source", {})["fotmob"] = st
            tmp = f + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(d, fh, indent=2)
            os.replace(tmp, f)
            ok += 1
            print(f"  [{i}/{len(todo)}] {mid}: xG {st['xg']['home']}-{st['xg']['away']}")
        else:
            print(f"  [{i}/{len(todo)}] {mid}: no FotMob xG")
        time.sleep(a.pause)
    print(f"done: {ok} of {len(todo)} filled")


if __name__ == "__main__":
    main()
