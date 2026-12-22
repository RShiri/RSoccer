#!/usr/bin/env python3
"""Official highlights videos for the Match Centre: pv/video/<key>.js (window.LL_VID = {match id: {y, ch}}).

    py tools/videos.py              # run by sync_all.publish(), after live_extra
    py tools/videos.py --offline    # write the files from what is already here, never ask FotMob or YouTube
    py tools/videos.py --all        # also matches older than 7 days (first fill, or a club added to the list)

Which matches: league.json "videos" = {"teams": {"<season>": [club, ...] or "all"}, "channels": ["@LaLiga", ...]}
(the user's choices, 2026-12-22: La Liga 2026-27 Real Madrid and Barcelona only; Ligat HaAl 2026-27 every match). Only each competition's newest
season is looked at (past seasons are frozen); entries already in the file are kept.

Where the video comes from: FotMob's public match page (the same page live_extra reads), field
content.matchFacts.highlights.url, a YouTube link FotMob picks per match. It is kept only if YouTube's oEmbed answers
(public) and the video's channel is in "channels". The page links to YouTube; it does not play the video itself. No video is downloaded or stored: only its id.
A match with no video yet is asked again on later runs, until 7 days after it was played.
Every competition on the site gets a file (an empty {} where there is nothing), so the page never asks for a missing one."""
import datetime
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rs_common  # noqa: E402

ROOT = rs_common.ROOT
OUT = os.path.join(ROOT, "pv", "video")
RETRY_DAYS = 7           # look for a match's video until this many days after it
MAX_PAGES = 120          # FotMob pages in one run
STOP_AFTER = 4           # misses in a row: FotMob is not answering, leave the rest for the next run
ID = re.compile(r"youtube\.com/watch\?v=([\w-]{11})")


def read(path):
    try:
        with open(path, encoding="utf-8") as fh:
            t = fh.read()
        return json.loads(t[t.index("=") + 1:].strip().rstrip(";"))
    except (OSError, ValueError):
        return {}


def season_matches(key, season):
    """The season's played matches from <key>/data/<season>.js: [{id, date, home, away}]."""
    path = os.path.join(ROOT, key, "data", season + ".js")
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                m = re.match(r'window\.LL_DATA\.seasons\["([^"]+)"\]=(\{.*\});?\s*$', line)
                if m and m.group(1) == season:
                    return [r for r in json.loads(m.group(2)).get("matches", []) if r.get("played")]
    except OSError:
        pass
    return []


def fotmob_link(mid):
    """(video id or None, answered?) from the match's public FotMob page."""
    sys.path.insert(0, os.path.join(ROOT, "..", "XLALIGA", "laliga"))
    import fotmob_pages
    pp = fotmob_pages.page_props(f"https://www.fotmob.com/match/{mid}", retries=1)
    if not pp:
        return None, False
    hl = ((pp.get("content") or {}).get("matchFacts") or {}).get("highlights") or {}
    m = ID.search(hl.get("url") or "")
    return (m.group(1) if m else None), True


def official(vid, channels):
    """{y, ch} when YouTube's oEmbed answers for the video (public, embeddable) and its channel is one we trust."""
    q = urllib.parse.quote(f"https://www.youtube.com/watch?v={vid}", safe="")
    try:
        with urllib.request.urlopen(f"https://www.youtube.com/oembed?format=json&url={q}", timeout=20) as r:
            o = json.load(r)
    except (OSError, ValueError):
        return None
    handle = (o.get("author_url") or "").rstrip("/").rsplit("/", 1)[-1].lower()
    if handle not in channels:
        print(f"  ! {vid}: channel {handle or '?'} is not in the list, not kept")
        return None
    return {"y": vid, "ch": o.get("author_name") or handle}


def main():
    offline, everything, asked, missed, kept, today = "--offline" in sys.argv, "--all" in sys.argv, 0, 0, 0, datetime.date.today()
    os.makedirs(OUT, exist_ok=True)
    for lg in rs_common.leagues("site"):
        key = lg["key"]
        path = os.path.join(OUT, key + ".js")
        old = read(path)
        new = dict(old)
        cfg = lg.get("videos") or {}
        season = rs_common.current_season(key)
        want = (cfg.get("teams") or {}).get(season) or []
        every = want == "all"
        teams = set() if every else set(want)
        channels = {c.lower() for c in cfg.get("channels") or []}
        for r in season_matches(key, season) if (teams or every) and channels else []:
            mid = str(r["id"])
            if mid in new or not (every or {r.get("home"), r.get("away")} & teams):
                continue
            try:
                age = (today - datetime.date.fromisoformat(r.get("date") or "")).days
            except ValueError:
                age = 0
            if offline or (age > RETRY_DAYS and not everything) or asked >= MAX_PAGES or missed >= STOP_AFTER:
                continue
            asked += 1
            vid, answered = fotmob_link(r.get("fotmob_id") or mid)
            missed = 0 if answered else missed + 1
            v = official(vid, channels) if vid else None
            if v:
                new[mid] = v
                kept += 1
            time.sleep(1.5)                          # one page at a time, politely
        if new != old or not os.path.exists(path):
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write("window.LL_VID=%s;\n" % json.dumps(dict(sorted(new.items())), separators=(",", ":"), ensure_ascii=False))
    print(f"videos: {asked} FotMob pages, {kept} new videos" + (", FotMob stopped answering" if missed >= STOP_AFTER else ""))


if __name__ == "__main__":
    main()
