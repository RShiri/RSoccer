#!/usr/bin/env python3
"""Official highlights videos for the Match Centre: pv/video/<key>.js (window.LL_VID = {match id: {y, ch}}).

    py tools/videos.py              # run by sync_all.publish(), after live_extra
    py tools/videos.py --offline    # write the files from what is already here, never ask FotMob or YouTube
    py tools/videos.py --all        # also matches older than 7 days (first fill, or a club added to the list)
    py tools/videos.py --import-saved <file.mhtml|file.html>   # a channel's Videos page saved by hand (Ctrl+S), see below

Which matches: league.json "videos" = {"teams": {"<season>": [club, ...] or "all"}, "channels": ["@LaLiga", ...]}
(the user's choices, 2026-12-22: La Liga 2026-27 Real Madrid and Barcelona only; Ligat HaAl 2026-27 every match). Only each competition's newest
season is looked at (past seasons are frozen); entries already in the file are kept.

Where the video comes from: FotMob's public match page (the same page live_extra reads), field
content.matchFacts.highlights.url, a YouTube link FotMob picks per match. It is kept only if YouTube's oEmbed answers
(public) and the video's channel is in "channels". The page links to YouTube; it does not play the video itself. No video is downloaded or stored: only its id.
A match with no video yet is asked again on later runs, until 7 days after it was played.

Channels whose titles name the round, the clubs and the score (TITLED: Ligat HaAl's @Ipflofficial,
"מחזור 15 | תקציר מורחב: הפועל ב"ש - הפועל ר"ג 3-1") are also matched by title, because FotMob links few of their videos.
Their uploads come from the channel's RSS feed (its last 15, read every run) and, for older ones, from the channel's
Videos page that the user saved by hand (--import-saved; never read by script: YouTube's terms). Every upload seen is kept
in %LOCALAPPDATA%/RSoccer/video_uploads.json, so matching needs no network; each video chosen is still checked by oEmbed.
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
TITLED = {"@ipflofficial": "UCxjaVFauWASy0CuJfHKZeiw"}          # handle -> channel id (for its RSS feed)
UPLOADS = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "RSoccer", "video_uploads.json")
# "מחזור 8 | תקציר מורחב: <home> - <away> 2-6"; seen too: a score written "0:3", and the clubs with no " - " between them
TITLE = re.compile(r"מחזור\s*(\d+)\s*\|\s*(תקציר מורחב|תקציר|המשחק המלא)\s*:\s*(.+?)\s+(\d+)\s*[-:]\s*(\d+)\s*$")
KINDS = ["תקציר מורחב", "תקציר"]                                   # which video a match gets, in this order
ABBR = {'ב"ש': "באר שבע", 'ר"ג': "רמת גן", 'פ"ת': "פתח תקווה", 'ק"ש': "קריית שמונה", 'ת"א': "תל אביב",
        "י-ם": "ירושלים", 'ראשל"צ': "ראשון לציון", 'ק"ג': "קריית גת", 'ק"א': "קריית אתא"}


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


# ---------------------------------------------------------------- uploads matched by title
def load_uploads():
    try:
        with open(UPLOADS, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def save_uploads(u):
    os.makedirs(os.path.dirname(UPLOADS), exist_ok=True)
    with open(UPLOADS, "w", encoding="utf-8") as fh:
        json.dump(u, fh, ensure_ascii=False, indent=0, sort_keys=True)


def rss(channel_id):
    """{video id: title} of the channel's last 15 uploads (YouTube's public feed, no key)."""
    import html
    url = "https://www.youtube.com/feeds/videos.xml?channel_id=" + channel_id
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            x = r.read().decode("utf-8", "replace")
    except OSError as exc:
        print(f"  ! feed {channel_id}: {exc}")
        return {}
    return {v: html.unescape(n) for v, n in re.findall(r"<yt:videoId>([\w-]{11})</yt:videoId>.*?<title>(.*?)</title>", x, re.S)}


def read_saved(path):
    """{video id: title} from a channel's Videos page saved by hand: .mhtml ("Single File") or .html ("Complete")."""
    import email
    import html
    with open(path, "rb") as fh:
        raw = fh.read()
    texts = []
    if path.lower().endswith((".mhtml", ".mht")):
        for part in email.message_from_bytes(raw).walk():
            if part.get_content_type() in ("text/html", "application/json", "text/javascript"):
                b = part.get_payload(decode=True) or b""
                texts.append(b.decode(part.get_content_charset() or "utf-8", "replace"))
    else:
        texts.append(raw.decode("utf-8", "replace"))
    out = {}
    for t in texts:
        # the drawn page: <a ... href="/watch?v=ID" ... title="..."> (or aria-label)
        for tag in re.findall(r"<a\b[^>]*watch\?v=[\w-]{11}[^>]*>", t):
            v = re.search(r"watch\?v=([\w-]{11})", tag).group(1)
            n = re.search(r'\btitle="([^"]+)"', tag) or re.search(r'aria-label="([^"]+)"', tag)
            if n and TITLE.search(html.unescape(n.group(1))):
                out[v] = html.unescape(n.group(1))
        # the drawn page, 2026 layout: <h3 ... title="..."><a href="https://www.youtube.com/watch?v=ID" ...>
        for n, v in re.findall(r'\btitle="([^"]+)"\s*>\s*<a\b[^>]*?watch\?v=([\w-]{11})', t):
            n = html.unescape(n)
            if TITLE.search(n):
                out.setdefault(v, n)
        # the page's own data (ytInitialData): "videoId":"ID" ... "title":{"runs":[{"text":"..."}]} or {"content":"..."}
        for v, n in re.findall(r'"(?:videoId|contentId)":"([\w-]{11})".{0,1500}?"title":\{(?:"runs":\[\{"text"|"content"):"((?:[^"\\]|\\.)*)"', t, re.S):
            try:
                n = json.loads('"' + n + '"')
            except ValueError:
                continue
            if TITLE.search(n):
                out.setdefault(v, n)
    return out


def hnorm(s):
    for a, b in ABBR.items():
        s = s.replace(a, b).replace(a.replace('"', "\u05f4"), b)
    s = re.sub(r"[\"'\u05f3\u05f4`]", "", s).replace("קרית", "קריית").replace("תקוה", "תקווה")
    return set(s.split())


def sim(name, club, he):
    names = he.get(club) or []
    names = [names] if isinstance(names, str) else names
    a = hnorm(name)
    return max([len(a & hnorm(n)) / len(a | hnorm(n)) for n in names if n] or [0])


def splits(clubs):
    """(home, away) readings of a title's clubs: at " - ", or, when it has none, at every space."""
    if re.search(r"\s[-–]\s", clubs):
        return [tuple(re.split(r"\s[-–]\s", clubs, 1))]
    w = clubs.split()
    return [(" ".join(w[:i]), " ".join(w[i:])) for i in range(1, len(w))] or [(clubs, "")]


def by_title(matches, uploads, new, he):
    """{match id: video id} for the matches not in new, from titled uploads: same round, both clubs, same score."""
    ups = []
    for v, n in uploads.items():
        m = TITLE.search(n)
        if m and m.group(2) in KINDS:
            ups.append((v, int(m.group(1)), m.group(2), m.group(3), sorted((int(m.group(4)), int(m.group(5))))))
    out = {}
    for r in matches:
        mid = str(r["id"])
        if mid in new or r.get("hs") is None:
            continue
        score, best = sorted((r["hs"], r["as"])), None
        for v, rnd, kind, clubs, sc in ups:
            s1, s2 = max(((sim(h, r["home"], he), sim(a, r["away"], he)) for h, a in splits(clubs)), key=min)
            if min(s1, s2) < .6:                     # "מכבי פ"ת" v Hapoel Petah Tikva is 0.5: not the same club
                continue
            # another score only in the same round with both clubs named exactly: a result awarded later (0-3) keeps
            # the video of the game that was played
            if sc != score and not (rnd == r.get("matchday") and min(s1, s2) >= .9):
                continue
            rank = (rnd == r.get("matchday"), sc == score, -KINDS.index(kind), s1 + s2)
            if best is None or rank > best[0]:
                best = (rank, v)
        if best:
            out[mid] = best[1]
    return out


def main():
    if "--import-saved" in sys.argv:
        path = sys.argv[sys.argv.index("--import-saved") + 1]
        got = read_saved(path)
        u = load_uploads()
        for h in TITLED:                                  # a saved page is one channel's: the only titled one we know
            u.setdefault(h, {}).update(got)
        save_uploads(u)
        print(f"videos: {len(got)} titled videos read from {os.path.basename(path)}")
    uploads = load_uploads()
    with open(os.path.join(ROOT, "leagues", "teams_he.json"), encoding="utf-8") as fh:
        he = json.load(fh)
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
        titled = [h for h in channels if h in TITLED]
        for h in titled if "--offline" not in sys.argv else []:
            uploads.setdefault(h, {}).update(rss(TITLED[h]))
            save_uploads(uploads)
        if titled and (teams or every):
            allup = {v: n for h in titled for v, n in uploads.get(h, {}).items()}
            ms = [r for r in season_matches(key, season) if every or {r.get("home"), r.get("away")} & teams]
            for mid, vid in by_title(ms, allup, new, he).items():
                v = official(vid, channels) if "--offline" not in sys.argv else None
                if v:
                    new[mid] = v
                    kept += 1
                time.sleep(.5)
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
