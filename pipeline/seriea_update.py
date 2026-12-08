"""Serie A update: fixtures from FotMob, new played matches from WhoScored, then the dashboard build.

    py pipeline/seriea_update.py              # everything
    py pipeline/seriea_update.py --no-scrape  # fixtures + rebuild only

WhoScored's fixtures calendar can't be paged by a headless browser any more (its AJAX answers 403),
but a season's match ids are one block handed out matchday by matchday, about 2.2 ids per match
(other competitions' ids interleave). So new matches sit just above the highest id already saved:
each run tries the ids from the lowest still-unresolved one up to that highest + 60, through
seriea/scrape_range.py (which records each id as saved / other competition / no data yet).
tools/sync_all.py calls update() before importing the result into RSoccer/seriea/.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEASON = "2026-27"
BUILD = ["build_match_details", "build_players", "build_shots", "build_data", "build_player_lab",
         "build_team_pages", "build_player_pages", "build_database", "build_split"]


def _run(args):
    r = subprocess.run([sys.executable, "-u", *args], cwd=HERE, text=True, encoding="utf-8", errors="replace",
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print("\n".join(r.stdout.strip().splitlines()[-4:]), flush=True)
    return r.returncode


def _scan_window():
    p = os.path.join(HERE, "seriea", f"ws_range_{SEASON}.json")
    st = json.load(open(p)) if os.path.exists(p) else {}
    saved = [int(k) for k, v in st.items() if v in ("saved", "done")]
    if not saved:
        return None
    top = max(saved)
    open_ids = [int(k) for k, v in st.items() if v in ("nodata", "crash") and int(k) > top - 120]
    return min(open_ids + [top + 1]), top + 60


def update(scrape=True):
    notes = []
    rc = _run(["seriea/build_schedule.py", "--season", SEASON])
    notes.append(f"schedule rc={rc}")
    if scrape:
        w = _scan_window()
        if w:
            rc = _run(["seriea/scrape_range.py", SEASON, str(w[0]), str(w[1])])
            notes.append(f"scrape {w[0]}-{w[1]} rc={rc}")
    for b in BUILD:
        rc = _run([os.path.join("seriea_dashboard", b + ".py")])
        if rc:
            notes.append(f"{b} rc={rc}")
            raise RuntimeError(f"{b} failed (rc={rc})")
    n = len(os.listdir(os.path.join(HERE, "seriea", "matches", SEASON)))
    notes.append(f"{n} matches scraped")
    return ", ".join(notes)


if __name__ == "__main__":
    print(update(scrape="--no-scrape" not in sys.argv))
