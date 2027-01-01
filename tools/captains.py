"""Who wore the armband: each club's captain(s) this season, per competition, from FotMob's line-ups.

Source: FotMob's public match page (`/match/<id>`, the `__NEXT_DATA__` JSON that tools/live_extra.py and every
pipeline's fotmob_pages.py read). Its `content.lineup.homeTeam/awayTeam.starters[]` marks the captain with
`"isCaptain": true` (a sub can carry it too; the starter is counted, a sub only when no starter has it).
WhoScored's `matchCentreData.home/away.formations[].captainPlayerId` has it as well, but the scraped raw files drop
`formations`, and only some pages were saved by hand, so WhoScored is not used (and never asked).

Polite: one request at a time, a pause between them, a long wait on HTTP 429, and each match's answer is cached in
%LOCALAPPDATA%\\RSoccer\\captains_cache\\<fotmob id>.json, so a match is read once (a rerun reads only new matches).

Names: clubs and players are written in the site's names where the competition's raw file (<pkg>/matches/<season>/
<fotmob id>.json) gives them (home/away name, `_fotmob_player_ids`), else FotMob's.

Writes pv/captains/<key>.js  (window.LL_CAPT = {club: [[player, matches], ...]}, most first)
       captains_report.md     (readable, with the matches where no captain was found)

  py tools/captains.py                  every live competition, newest season
  py tools/captains.py ucl epl          some of them
  py tools/captains.py --pause 4        seconds between requests (default 3)
  py tools/captains.py --no-fetch       only the cache (no request)
"""
import argparse
import gzip
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rs_common  # noqa: E402

ROOT = rs_common.ROOT
DESK = os.path.dirname(ROOT)
CACHE = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "RSoccer", "captains_cache")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36")
_NEXT = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)


class RateLimited(Exception):
    pass


def repo_pkg(lg):
    """('..../XSERIEA', 'seriea') from league.json "source": "../XSERIEA/seriea_dashboard"."""
    src = os.path.normpath(os.path.join(ROOT, lg["source"]))
    return os.path.dirname(src), os.path.basename(src).replace("_dashboard", "")


def fetch_props(mid):
    req = urllib.request.Request(f"https://www.fotmob.com/match/{mid}",
                                 headers={"User-Agent": UA, "Accept": "text/html", "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read()
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise RateLimited()
        if e.code == 404:
            return {}
        raise
    if body[:2] == b"\x1f\x8b":
        body = gzip.decompress(body)
    m = _NEXT.search(body.decode("utf-8", "replace"))
    return (json.loads(m.group(1)).get("props", {}).get("pageProps") or {}) if m else {}


def extract(props):
    """{"home": {...}, "away": {...}} with each side's captain, or {"lineup": False}."""
    lu = ((props or {}).get("content") or {}).get("lineup") or {}
    out = {"lineup": bool(lu.get("homeTeam") and lu.get("awayTeam"))}
    for side in ("home", "away"):
        t = lu.get(side + "Team") or {}
        cap, via = None, None
        for group in ("starters", "subs"):
            for p in t.get(group) or []:
                if p.get("isCaptain"):
                    cap, via = {"id": p.get("id"), "name": p.get("name")}, group
                    break
            if cap:
                break
        out[side] = {"name": t.get("name"), "id": t.get("id"), "captain": cap, "via": via}
    return out


def cached(mid, fetch, pause, state):
    path = os.path.join(CACHE, f"{mid}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    if not fetch:
        return None
    waits = [90, 300, 900]
    while True:
        if state["last"]:
            time.sleep(max(0.0, pause - (time.time() - state["last"])))
        state["last"] = time.time()
        try:
            data = extract(fetch_props(mid))
            break
        except RateLimited:
            if not waits:
                raise
            w = waits.pop(0)
            print(f"  429 from FotMob: waiting {w} s", flush=True)
            time.sleep(w)
        except (OSError, ValueError) as e:
            print(f"  ! {mid}: {e}", flush=True)
            return None
    state["fetched"] += 1
    if data.get("lineup"):            # a page with no line-up yet is asked again next time
        os.makedirs(CACHE, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
    return data


def site_names(raw_dir, mid):
    """Club names and FotMob player id -> name from the competition's raw file, if there is one."""
    p = os.path.join(raw_dir, f"{mid}.json")
    try:
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return {}, {}
    clubs = {s: (d.get(s) or {}).get("name") for s in ("home", "away")} if isinstance(d.get("home"), dict) else {}
    players = {}
    for row in d.get("_fotmob_player_ids") or []:
        if isinstance(row, dict) and row.get("fotmob_id"):
            players[row["fotmob_id"]] = row.get("player")
    return clubs, players


def run_league(lg, season, fetch, pause, state):
    repo, pkg = repo_pkg(lg)
    sched_p = os.path.join(repo, pkg, "schedules", f"SCHEDULE_{season}.json")
    if not os.path.exists(sched_p):
        return None
    with open(sched_p, encoding="utf-8") as fh:
        sched = json.load(fh)
    raw_dir = os.path.join(repo, pkg, "matches", season)
    played = [m for m in sched.get("matches", []) if m.get("finished") and m.get("fotmob_id")]
    caps, missing, done, fm_names = {}, [], 0, 0
    for i, m in enumerate(played, 1):
        mid = m["fotmob_id"]
        data = cached(mid, fetch, pause, state)
        if i % 25 == 0:
            print(f"  {lg['key']}: {i}/{len(played)}", flush=True)
        label = f"{m.get('date')} {m.get('home')} v {m.get('away')} (md {m.get('matchday')}, FotMob {mid})"
        if not data or not data.get("lineup"):
            missing.append((None, label, "no line-up on FotMob" if data is not None else "not read"))
            continue
        done += 1
        clubs, players = site_names(raw_dir, mid)
        for side in ("home", "away"):
            s = data[side]
            club = clubs.get(side) or m.get(side) or s.get("name")
            if not clubs.get(side):
                fm_names += 1
            c = s.get("captain")
            if not c:
                missing.append((club, label, "no captain marked"))
                continue
            name = players.get(c.get("id")) or c.get("name")
            # clubs and players change accents between files ("Atletico" / "Atlético"): count by the folded
            # name (players by FotMob id), show the spelling seen most often
            ck, pk = rs_common.fold(club), c.get("id") or rs_common.fold(name)
            e = caps.setdefault(ck, {"names": {}, "players": {}})
            e["names"][club] = e["names"].get(club, 0) + 1
            p = e["players"].setdefault(pk, {"names": {}, "n": 0})
            p["names"][name] = p["names"].get(name, 0) + 1
            p["n"] += 1
    top = lambda d: max(d.items(), key=lambda kv: (kv[1], kv[0]))[0]  # noqa: E731
    table = {}
    for e in sorted(caps.values(), key=lambda e: rs_common.fold(top(e["names"]))):
        ps = [(top(p["names"]), p["n"]) for p in e["players"].values()]
        table[top(e["names"])] = sorted(ps, key=lambda kv: (-kv[1], kv[0]))
    return {"played": len(played), "read": done, "caps": table, "missing": missing, "fm_names": fm_names}


def write_js(key, season, res):
    d = os.path.join(ROOT, "pv", "captains")
    os.makedirs(d, exist_ok=True)
    body = json.dumps({c: [[p, n] for p, n in ps] for c, ps in res["caps"].items()}, ensure_ascii=False,
                      separators=(",", ":"))
    with open(os.path.join(d, f"{key}.js"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"// {season} captains from FotMob line-ups (isCaptain): {res['read']} of {res['played']} "
                 f"played matches. tools/captains.py\nwindow.LL_CAPT = {body};\n")


def report(results, season):
    L = [f"# Captains, {season}", "",
         "Who wore the armband in each club's matches, from FotMob's line-ups (`content.lineup.<side>Team.starters[].isCaptain`).",
         "Written by `py tools/captains.py`. Data for the pages: `pv/captains/<key>.js`.", "",
         "| Competition | Played | Read | Clubs | Team-matches with no captain |", "|---|---:|---:|---:|---:|"]
    for lg, res in results:
        if res:
            L.append(f"| {lg.get('name') or lg['key']} | {res['played']} | "
                     f"{res['read']} | {len(res['caps'])} | {len(res['missing'])} |")
    for lg, res in results:
        name = lg.get("name") or lg["key"]
        L += ["", f"## {name}", ""]
        if not res:
            L.append("No schedule for this season.")
            continue
        for club, ps in res["caps"].items():
            L.append(f"* **{club}**: " + ", ".join(f"{p} ({n})" for p, n in ps))
        if res["missing"]:
            L += ["", "Not found:", ""]
            L += [f"* {club + ': ' if club else ''}{label}: {why}" for club, label, why in res["missing"]]
    with open(os.path.join(ROOT, "captains_report.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L) + "\n")


def main():
    rs_common.console_utf8()
    ap = argparse.ArgumentParser()
    ap.add_argument("keys", nargs="*")
    ap.add_argument("--pause", type=float, default=3.0)
    ap.add_argument("--no-fetch", action="store_true")
    a = ap.parse_args()
    state = {"last": 0.0, "fetched": 0}
    results = []
    season = None
    for lg in rs_common.leagues("live"):
        season = rs_common.current_season(lg["key"]) or "2026-27"
        if a.keys and lg["key"] not in a.keys:      # the report still lists it, from the cache only
            results.append((lg, run_league(lg, season, False, a.pause, state)))
            continue
        print(f"{lg['key']} {season}", flush=True)
        try:
            res = run_league(lg, season, not a.no_fetch, a.pause, state)
        except RateLimited:
            print("FotMob keeps answering 429: stopping here; run again later (the cache keeps what was read).")
            res = run_league(lg, season, False, a.pause, state)
            a.no_fetch = True
        results.append((lg, res))
        if res:
            write_js(lg["key"], season, res)
            print(f"  {res['read']}/{res['played']} matches, {len(res['caps'])} clubs, "
                  f"{len(res['missing'])} gaps", flush=True)
    report(results, season or "2026-27")
    print(f"done: {state['fetched']} pages read from FotMob")
    return 0


if __name__ == "__main__":
    sys.exit(main())
