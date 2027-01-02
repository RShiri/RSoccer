#!/usr/bin/env python3
"""Write the site of every competition from the ONE shared copy of the code in site/.

    py tools/make_pages.py            # every league in leagues/*/league.json
    py tools/make_pages.py epl ucl    # only these

site/ is written in La Liga's terms (leagues/laliga/league.json). For each competition <key> every file
of site/ is translated to that competition (tools/sync_core.py: names, brand, folders, accent colour)
and written to <key>/, next to the data tools/import_league.py put there. A competition can replace a
shared file, or add its own, in leagues/<key>/site/ (per-league text and win model); those are copied as
they are. A cup (league.json "format": "cup", UCL) gets <html data-format="cup">, which switches the shared
code to its cup views (league phase / groups, knockout bracket, rounds). Asset links get a content-hash
`?v=`; data/index.js keeps the version its own build wrote. Every page also loads rsoccer.js (competition switcher). Writes only what changed.
The home page (index.html) and leagues.js at the repo root list the competitions.
"""
import datetime
import glob
import hashlib
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from pack import read_detail, write_if_changed  # noqa: E402
from sync_core import pairs, translate  # noqa: E402
import art  # noqa: E402
import rs_common  # noqa: E402

SITE = os.path.join(ROOT, "site")
BASE = "laliga"   # the league site/ is written for


def leagues():
    """Every competition on the site; a "planned" one (tools/new_league.py) stays out until it goes live."""
    return rs_common.leagues("site", ROOT)


def read(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read().replace("\r\n", "\n")


def files_for(lg, base):
    """{name: text} of the competition's site, before versioning."""
    reps = pairs(base, lg) if lg["key"] != base["key"] else []
    out = {}
    for f in sorted(os.listdir(SITE)):
        p = os.path.join(SITE, f)
        if os.path.isfile(p) and f.endswith((".html", ".js", ".css")):
            t = read(p)
            out[f] = translate(t, reps) if reps and f != "rsoccer.js" else t
            if f == "app.js":      # the table zones of this competition (league.json "zones"), else app.js's La Liga ones
                out[f] = out[f].replace("/*ZONES*/null", json.dumps(lg["zones"], ensure_ascii=False) if lg.get("zones") else "null", 1)
    own = os.path.join(ROOT, "leagues", lg["key"], "site")
    if os.path.isdir(own):
        for f in sorted(os.listdir(own)):
            if f.endswith((".html", ".js", ".css")):
                out[f] = read(os.path.join(own, f))
    # Hebrew: each competition's own dictionary (RS_I18N, keyed by the exact English text) misses sentences of the
    # shared pages that La Liga's has. La Liga's, put through the same name translation as the pages, fills the gaps.
    if reps and "portfolio-content.js" in out:
        bp = os.path.join(ROOT, "leagues", base["key"], "site", "portfolio-content.js")
        m = re.search(r"^window\.RS_I18N = (\{.*?^\});", read(bp), re.S | re.M) if os.path.exists(bp) else None
        if m:
            out["portfolio-content.js"] += (
                "\n// Added by tools/make_pages.py: La Liga's dictionary for any text this one lacks.\n"
                "(function () { var B = " + translate(m.group(1), reps) + ";\n"
                "  var D = window.RS_I18N = window.RS_I18N || {};\n"
                "  for (var k in B) if (!Object.prototype.hasOwnProperty.call(D, k)) D[k] = B[k];\n})();\n")
    return out


SITE_URL = "https://rshiri.github.io/RSoccer/"
META = re.compile(r"\n?<!--rs-meta-->.*?<!--/rs-meta-->", re.S)
PAGE_WHAT = {"index.html": "table, results and fixtures, match odds, xG, players and the season projection",
             "match.html": "Match Centre: xG, shot and pass maps, win probability, or the odds before kick-off",
             "team.html": "club pages: season story, strengths and weaknesses, next matches, probable XI",
             "compare.html": "every club side by side", "player_compare.html": "players side by side"}


SEARCH_V = ""     # search.js's content hash (search_index()), for rsoccer.js: search.js?v=<window.RS_SEARCH_V>


def head_meta(t, rel, page, lg=None):
    """Description, link-preview (Open Graph) tags, the icon and the phone manifest, in one marked block in <head>,
    so a shared link shows a card in WhatsApp / Telegram and the site can be added to a phone's home screen.
    The icons are drawn by tools/make_icons.py, the link picture by tools/make_social.py, into assets/."""
    tm = re.search(r"<title>([^<]*)</title>", t)
    title = html.unescape(tm.group(1)) if tm else "RSoccer"
    if lg:
        desc = f"{lg['name']} on RSoccer · {PAGE_WHAT.get(page, 'football stats, match by match')}."
        url = SITE_URL + lg["key"] + "/" + page
    else:
        desc = ("Football stats, match by match, for La Liga, the Premier League, the Champions League, "
                "Serie A, the Bundesliga and Ligue 1: "
                "tables, results, fixtures, match odds, xG, shot and pass maps, and a profile for every player.")
        url = SITE_URL
    a = lambda s: html.escape(s, quote=True)
    block = ("<!--rs-meta-->\n"
             f'<meta name="description" content="{a(desc)}" />\n'
             f'<meta property="og:type" content="website" />\n'
             f'<meta property="og:site_name" content="RSoccer" />\n'
             f'<meta property="og:title" content="{a(title)}" />\n'
             f'<meta property="og:description" content="{a(desc)}" />\n'
             f'<meta property="og:url" content="{a(url)}" />\n'
             f'<meta property="og:image" content="{SITE_URL}assets/og.png" />\n'
             '<meta property="og:image:width" content="1200" />\n<meta property="og:image:height" content="630" />\n'
             '<meta name="twitter:card" content="summary_large_image" />\n'
             f'<link rel="icon" href="{rel}assets/icon.svg" type="image/svg+xml" />\n'
             f'<link rel="icon" href="{rel}assets/icon-192.png" sizes="192x192" type="image/png" />\n'
             f'<link rel="apple-touch-icon" href="{rel}assets/apple-touch-icon.png" />\n'
             f'<link rel="manifest" href="{rel}assets/manifest.webmanifest" />\n'
             # the HTML is fetched network-first (sw.js), so this is always the current search.js version
             + (f'<script>window.RS_SEARCH_V="{SEARCH_V}";</script>\n' if SEARCH_V else "") +
             "<!--/rs-meta-->")
    t = META.sub("", t)
    t = re.sub(r'\n?<meta name="description"[^>]*>', "", t)            # the page's own, if any: the block has one
    return re.sub(r"(<title>[^<]*</title>)", lambda m: m.group(1) + "\n" + block, t, count=1)


ASSET = re.compile(r'(src|href)="([A-Za-z0-9_\-./]+\.(?:js|css))(?:\?v=[0-9a-f]*)?"')


def data_version(key):
    p = os.path.join(ROOT, key, "data", "index.js")
    if not os.path.exists(p):
        return ""
    m = re.search(r'"v":"([0-9a-f]+)"', read(p))
    return m.group(1) if m else ""


def render(lg, base, all_leagues):
    key = lg["key"]
    files = files_for(lg, base)
    assets = {f: t for f, t in files.items() if not f.endswith(".html")}
    v = hashlib.sha1("".join(k + assets[k] for k in sorted(assets)).encode("utf-8")).hexdigest()[:10]
    dv = data_version(key)

    def ver(m):
        attr, path = m.group(1), m.group(2)
        if path == "data/index.js":
            return f'{attr}="{path}?v={dv}"'
        if path in ("database/manifest.js", "data/domestic.js", "data/crests.js", "../art/data.js"):     # versioned by their own content
            mp = os.path.join(ROOT, key, *path.split("/"))
            if os.path.exists(mp):
                return f'{attr}="{path}?v={hashlib.sha1(open(mp, "rb").read()).hexdigest()[:10]}"'
        if path in assets:
            return f'{attr}="{path}?v={v}"'
        return m.group(0)

    changed = 0
    for f, t in files.items():
        if f.endswith(".html"):
            t = ASSET.sub(ver, t)
            # data-format="cup" switches the shared code to the cup views (league phase / groups, bracket, rounds)
            fmt = ' data-format="cup"' if lg.get("format") == "cup" else ""
            # data-tiebreak="h2h": clubs level on points are split by the games between them (RS_U.rank)
            if lg.get("tiebreak"):
                fmt += f' data-tiebreak="{lg["tiebreak"]}"'
            # data-live-pitch="2026-27": the seasons whose match pages offer the live pitch view (match.js wireLive)
            # data-untimed="1": the competition's actions have no real time (Ligat HaAl, Sofascore): the views that need
            # the order of play (counter-press, press to shot, how chances are made, the move before a shot) are hidden
            if lg.get("events_source") == "sofascore":
                fmt += ' data-untimed="1"'
            # data-video-embed="1": the league channel lets its highlights play on other sites (match.js wireVideo)
            if f == "match.html" and (lg.get("videos") or {}).get("embed"):
                fmt += ' data-video-embed="1"'
            if f == "match.html" and lg.get("live_pitch"):
                fmt += f' data-live-pitch="{" ".join(lg["live_pitch"])}"'
            t = re.sub(r"<html([^>]*)>", lambda m: "<html" + re.sub(r'\s+data-(league|format|tiebreak|live-pitch|untimed|video-embed)="[^"]*"', "", m.group(1)) +
                       f' data-league="{key}"{fmt}>', t, count=1)
            for opt in ("domestic", "crests"):   # written only where needed (domestic(), crests())
                if not os.path.exists(os.path.join(ROOT, key, "data", opt + ".js")):
                    t = re.sub(r'<script src="data/' + opt + r'\.js[^"]*"></script>[^\n]*\n', "", t)
            if "rsoccer.js" not in t:
                t = t.replace("</body>", f'<script src="rsoccer.js?v={v}"></script>\n</body>', 1)
            t = head_meta(t, "../", f, lg)
        if f == "rsoccer.js":
            t = t.replace("/*LEAGUES*/[]", json.dumps(nav_list(all_leagues), ensure_ascii=False), 1)
        changed += write_if_changed(os.path.join(ROOT, key, f), t)
    for f in os.listdir(os.path.join(ROOT, key)):     # code files dropped from site/ go here too
        if f.endswith((".html", ".js", ".css")) and f not in files:
            os.remove(os.path.join(ROOT, key, f))
            changed += 1
    return changed


def nav_list(all_leagues):
    return [{"key": l["key"], "name": l["name"], "he": l["name_he"], "status": l.get("status", "live"),
             "accent": l.get("accent")} for l in all_leagues if not l.get("hidden") and (os.path.isdir(os.path.join(ROOT, l["key"], "data"))
            or l.get("status") == "finished")]


def home(all_leagues):
    """leagues.js for the home page: what each competition has (seasons, counts) from its data/index.js."""
    rows = []
    for l in nav_list(all_leagues):
        idx = {}
        p = os.path.join(ROOT, l["key"], "data", "index.js")
        if os.path.exists(p):
            t = read(p)
            try:
                idx = json.loads(t[t.index("=") + 1:].strip().rstrip(";"))
            except ValueError:
                idx = {}
        lj = next(x for x in all_leagues if x["key"] == l["key"])
        seasons = idx.get("seasons") or {}
        rows.append(dict(l, country=lj.get("country", ""), country_he=lj.get("country_he", ""),
                         format=lj.get("format"), default=idx.get("defaultSeason"),
                         seasons=[{"s": s, "played": (v.get("counts") or {}).get("played"),
                                   "total": (v.get("counts") or {}).get("total"), "status": v.get("status")}
                                  for s, v in sorted(seasons.items())] or lj.get("seasons_static", [])))
    txt = ("// AUTO-GENERATED by tools/make_pages.py — the competitions on the home page.\nwindow.RS_LEAGUES = " +
           json.dumps(rows, ensure_ascii=False) + ";\n")
    return write_if_changed(os.path.join(ROOT, "leagues.js"), txt)


def strengths(sd):
    """site/app.js computeStrengths(season, no prior): home/away attack and defence multipliers."""
    played = [m for m in sd.get("matches") or [] if m.get("played") and m.get("hs") is not None and m.get("as") is not None]
    if len(played) < 20:
        return None
    n = len(played)
    mix = lambda xg, g: g if xg is None else 0.6 * xg + 0.4 * g          # the same 60% xG + 40% goals as app.js
    played = [{"home": m["home"], "away": m["away"], "hs": mix(m.get("xg_home"), m["hs"]),
               "as": mix(m.get("xg_away"), m["as"])} for m in played]
    lg_h = sum(m["hs"] for m in played) / n
    lg_a = sum(m["as"] for m in played) / n
    t = {r["team"]: dict(gfH=0, gaH=0, nH=0, gfA=0, gaA=0, nA=0) for r in sd.get("standings") or [] if r.get("team")}
    for m in played:
        if m["home"] not in t or m["away"] not in t:
            continue
        h, a = t[m["home"]], t[m["away"]]
        h["gfH"] += m["hs"]; h["gaH"] += m["as"]; h["nH"] += 1
        a["gfA"] += m["as"]; a["gaA"] += m["hs"]; a["nA"] += 1
    w = 4
    return {tm: {"atkH": round(((x["gfH"] + w * lg_h) / (x["nH"] + w)) / lg_h, 4),
                 "defH": round(((x["gaH"] + w * lg_a) / (x["nH"] + w)) / lg_a, 4),
                 "atkA": round(((x["gfA"] + w * lg_a) / (x["nA"] + w)) / lg_a, 4),
                 "defA": round(((x["gaA"] + w * lg_h) / (x["nA"] + w)) / lg_h, 4)} for tm, x in t.items()}


def fold(name):
    """Club names for comparing across seasons and competitions (rs_common.fold: "ø" -> "o" before the accents go)."""
    return rs_common.fold(name)


def spelling(season_data):
    """{folded name: the club's name in that season}: the sources change accents between seasons ("Deportivo Alaves"
    until 2025-26, "Deportivo Alavés" since), and last season's numbers must still find the club."""
    names = {x.get(k) for x in season_data.get("matches") or [] for k in ("home", "away")} - {None, ""}
    return {fold(n): n for n in names}


def season_json(d, s):
    m = re.search(r'^window\.LL_DATA\.seasons\["' + re.escape(s) + r'"\]=(.*?);?\s*$', read(os.path.join(d, s + ".js")), re.M)
    try:
        return json.loads(m.group(1)) if m else None
    except ValueError:
        return None


def read_js_obj(path):
    """The object of a `window.X = {...};` file, {} if there is none."""
    try:
        t = read(path)
        return json.loads(t[t.index("=") + 1:].strip().rstrip(";"))
    except (OSError, ValueError):
        return {}


def priors(key):
    """<key>/data/priors.js: last season's team strengths for each season's projection, so the
    Projection tab needs a few KB instead of the whole previous season (about 1.9 MB)."""
    d = os.path.join(ROOT, key, "data")
    seasons = sorted(f[:-3] for f in os.listdir(d) if re.fullmatch(r"\d{4}-\d{2}\.js", f)) if os.path.isdir(d) else []
    out = {}
    for prev, cur in zip(seasons, seasons[1:]):
        before = season_json(d, prev)
        st = strengths(before) if before else None
        if st:
            now = spelling(season_json(d, cur) or {})
            out[cur] = {now.get(fold(tm), tm): v for tm, v in st.items()}
    if not out:
        return False
    old = read_js_obj(os.path.join(d, "priors.js"))
    cur = seasons[-1] if seasons else None
    for s in [s for s in old if rs_common.frozen(s, cur)]:      # a past season's prior stays as it is
        out[s] = old[s]
    out = dict(sorted(out.items()))
    txt = ("// AUTO-GENERATED by tools/make_pages.py: each season's projection prior (last season's strengths).\n"
           "window.LL_PRIORS = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
    return write_if_changed(os.path.join(d, "priors.js"), txt)


def h2h(key):
    """<key>/data/h2h.js: every played match of every season in a few compact columns, so the match
    preview can list earlier meetings of the two clubs without loading whole seasons. A row is
    [season index, date, home index, away index, home goals, away goals, home xG, away xG, id or 0]
    (id only when the match has its own page)."""
    d = os.path.join(ROOT, key, "data")
    seasons = sorted(f[:-3] for f in os.listdir(d) if re.fullmatch(r"\d{4}-\d{2}\.js", f)) if os.path.isdir(d) else []
    teams, ti, rows = [], {}, []
    latest = {}
    for s in seasons:                      # the newest season's spelling wins
        latest.update(spelling(season_json(d, s) or {}))

    def t(n):
        n = latest.get(fold(n), n)
        if n not in ti:
            ti[n] = len(teams)
            teams.append(n)
        return ti[n]

    for si, s in enumerate(seasons):
        m = re.search(r'^window\.LL_DATA\.seasons\["' + re.escape(s) + r'"\]=(.*?);?\s*$', read(os.path.join(d, s + ".js")), re.M)
        if not m:
            continue
        try:
            ms = json.loads(m.group(1)).get("matches") or []
        except ValueError:
            continue
        for x in ms:
            if not x.get("played") or x.get("hs") is None or x.get("as") is None or not x.get("home") or not x.get("away"):
                continue
            xg = [x.get("xg_home"), x.get("xg_away")]
            xg = [round(v, 2) if isinstance(v, (int, float)) else None for v in xg]
            rows.append([si, str(x.get("date") or x.get("kickoff") or "")[:10], t(x["home"]), t(x["away"]),
                         x["hs"], x["as"], xg[0], xg[1], str(x.get("id") or "") if x.get("has_events") else 0])
    if not rows:
        return False
    out = {"seasons": seasons, "teams": teams, "m": rows}
    txt = ("// AUTO-GENERATED by tools/make_pages.py: every played match, for head-to-head in the match preview.\n"
           "window.LL_H2H = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
    return write_if_changed(os.path.join(d, "h2h.js"), txt)


def domestic(lg, all_leagues):
    """<cup>/data/domestic.js for a cup competition (UCL): every domestic league game (La Liga, Premier League,
    Serie A, every season on file) of the clubs that play in the cup, as [kickoff, attack, defence], where
    attack/defence are the game's goals for/against (0.6 xG + 0.4 goals, as match_preview.js blends them) over
    that league's average for the venue. match_preview.js turns the games before a cup tie's kick-off into a
    strength the cup games are shrunk toward (backtest on 450 UCL games 2024-27: Brier 0.579 -> 0.573)."""
    if lg.get("format") != "cup":
        return False
    norm = fold

    def season_rows(key):
        d = os.path.join(ROOT, key, "data")
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if not re.fullmatch(r"\d{4}-\d{2}\.js", f):
                continue
            m = re.search(r'^window\.LL_DATA\.seasons\["' + re.escape(f[:-3]) + r'"\]=(.*?);?\s*$', read(os.path.join(d, f)), re.M)
            if m:
                try:
                    yield json.loads(m.group(1)).get("matches") or []
                except ValueError:
                    pass

    cup = {}
    for ms in season_rows(lg["key"]):
        for x in ms:
            for t in (x.get("home"), x.get("away")):
                if t:
                    cup[norm(t)] = t
    blend = lambda xg, g: g if xg is None else 0.6 * xg + 0.4 * g
    lgs, games = {}, {}
    for o in all_leagues:
        if o["key"] == lg["key"] or o.get("format") == "cup" or o.get("static"):
            continue
        for ms in season_rows(o["key"]):
            pl = [x for x in ms if x.get("played") and x.get("hs") is not None and x.get("as") is not None]
            if len(pl) < 20:
                continue
            bh = sum(blend(x.get("xg_home"), x["hs"]) for x in pl) / len(pl)
            ba = sum(blend(x.get("xg_away"), x["as"]) for x in pl) / len(pl)
            for x in pl:
                fh, fa = blend(x.get("xg_home"), x["hs"]), blend(x.get("xg_away"), x["as"])
                k = str(x.get("kickoff") or x.get("date") or "")
                for t, a, d in ((x["home"], fh / bh, fa / ba), (x["away"], fa / ba, fh / bh)):
                    c = cup.get(norm(t))
                    if c:
                        lgs[c] = o["key"]
                        games.setdefault(c, []).append([k, round(a, 3), round(d, 3)])
    for g in games.values():
        g.sort()
    out = {"lg": lgs, "g": games}
    txt = ("// AUTO-GENERATED by tools/make_pages.py: the cup clubs' domestic league games, for the match odds.\n"
           "window.LL_DOMESTIC = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
    return write_if_changed(os.path.join(ROOT, lg["key"], "data", "domestic.js"), txt)


def stars(key):
    """<key>/data/stars_<season>.js: the best-rated player of every analysed match (WhoScored rating from
    the match file's line-ups), for the round-up's player of the matchday. A row is
    id -> [name, team, rating, goals, assists, xG, xA, minutes]. An older season's file is read again only when its
    season data changed (the hash of <season>.js is in the file's first line)."""
    d = os.path.join(ROOT, key, "data")
    seasons = sorted(f[:-3] for f in os.listdir(d) if re.fullmatch(r"\d{4}-\d{2}\.js", f)) if os.path.isdir(d) else []
    wrote = 0
    for s in seasons:
        out_p = os.path.join(d, f"stars_{s}.js")
        season_txt = read(os.path.join(d, s + ".js"))
        src_v = hashlib.sha1(season_txt.encode("utf-8")).hexdigest()[:12]
        if s != seasons[-1] and os.path.exists(out_p):
            if rs_common.frozen(s, seasons[-1]):          # past seasons are frozen (--past-seasons to rewrite)
                continue
            with open(out_p, encoding="utf-8") as fh:
                if f"(season data {src_v})" in fh.readline():
                    continue
        m = re.search(r'^window\.LL_DATA\.seasons\["' + re.escape(s) + r'"\]=(.*?);?\s*$', season_txt, re.M)
        if not m:
            continue
        try:
            ms = json.loads(m.group(1)).get("matches") or []
        except ValueError:
            continue
        best = {}
        for x in ms:
            if not x.get("played") or not x.get("has_events"):
                continue
            p = os.path.join(ROOT, key, "matches_detail", f"{x['id']}.js")
            if not os.path.exists(p):
                continue
            try:
                det = read_detail(p)
            except (ValueError, OSError):
                continue
            top = None
            for side, team in (("home", x["home"]), ("away", x["away"])):
                lu = (det.get("lineups") or {}).get(side) or {}
                for r in (lu.get("starters") or []) + (lu.get("subs") or []):
                    if not isinstance(r, dict) or r.get("rating") is None or (r.get("mins") or 0) < 30:
                        continue
                    k = (r["rating"], (r.get("g") or 0) + (r.get("a") or 0), (r.get("xg") or 0) + (r.get("xa") or 0))
                    if top is None or k > top[0]:
                        top = (k, [r.get("name"), team, r["rating"], r.get("g") or 0, r.get("a") or 0,
                                   round(r.get("xg") or 0, 2), round(r.get("xa") or 0, 2), r.get("mins") or 0])
            if top and top[1][0]:
                best[str(x["id"])] = top[1]
        if not best:
            continue
        txt = (f"// AUTO-GENERATED by tools/make_pages.py: each match's best-rated player, for the round-up (season data {src_v}).\n"
               "window.LL_STARS = window.LL_STARS || {};\nwindow.LL_STARS[" + json.dumps(s) + "] = " +
               json.dumps(best, ensure_ascii=False, separators=(",", ":")) + ";\n")
        wrote += write_if_changed(out_p, txt)
    return wrote


def search_index(all_leagues):
    """search.js at the site root: every club and player of each competition's current season, for the
    search box in the top bar (rsoccer.js loads it the first time the box is used)."""
    rows = []
    he_p = os.path.join(ROOT, "leagues", "teams_he.json")      # Hebrew club names, so "ברצלונה" finds Barcelona
    he_names = {}
    if os.path.exists(he_p):
        with open(he_p, encoding="utf-8") as fh:
            he_names = {k: (v if isinstance(v, list) else [v]) for k, v in json.load(fh).items() if not k.startswith("_")}
    for l in nav_list(all_leagues):
        key = l["key"]
        p = os.path.join(ROOT, key, "data", "index.js")
        if not os.path.exists(p):
            continue
        m = re.search(r'"defaultSeason"\s*:\s*"([^"]+)"', read(p))
        if not m:
            continue
        season = m.group(1)
        teams, players = set(), {}
        pp = os.path.join(ROOT, key, "player_pages", season + ".js")
        if os.path.exists(pp):
            for t, n in re.findall(r'"([^"@]+?) @@ ([^"]+?)":\{', read(pp)):
                teams.add(t)
                players.setdefault(t, []).append(n)
        lab = os.path.join(ROOT, key, "player_lab", "_index.js")
        if os.path.exists(lab):
            mm = re.search(r'=\s*(\{.*\})\s*;?\s*$', read(lab), re.S)
            if mm:
                try:
                    teams.update((json.loads(mm.group(1)).get(season) or {}).keys())
                except ValueError:
                    pass
        rows.append({"k": key, "s": season, "n": l["name"], "he": l["he"], "acc": l.get("accent"),
                     # player links: the Player Lab tab where app.js hosts it, else the old player page (UCL)
                     "pp": "index.html#{s}/playerlab/",     # every competition's player page is the Player Lab tab
                     "t": {t: sorted(set(players.get(t, []))) for t in sorted(teams)},
                     "th": {t: he_names[t] for t in sorted(teams) if t in he_names}})
    missing = sorted({t for r in rows for t in r["t"]} - set(he_names))
    if missing:
        print("  search.js: no Hebrew name in leagues/teams_he.json for", ", ".join(missing))
    txt = ("// AUTO-GENERATED by tools/make_pages.py: clubs and players for the top-bar search (rsoccer.js).\nwindow.RS_SEARCH = " +
           json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + ";\n")
    global SEARCH_V
    SEARCH_V = hashlib.sha1(txt.encode("utf-8")).hexdigest()[:10]
    return write_if_changed(os.path.join(ROOT, "search.js"), txt)


def static(lg, all_leagues):
    key = lg["key"]
    js = read(os.path.join(SITE, "rsoccer.js")).replace("/*LEAGUES*/[]", json.dumps(nav_list(all_leagues), ensure_ascii=False), 1)
    changed = write_if_changed(os.path.join(ROOT, key, "rsoccer.js"), js)
    # the in-browser match image (no stored PNGs anywhere): the shared renderer, as it is
    exp = read(os.path.join(SITE, "match_export.js"))
    changed += write_if_changed(os.path.join(ROOT, key, "match_export.js"), exp)
    v = hashlib.sha1((js + exp).encode("utf-8")).hexdigest()[:10]
    for f in os.listdir(os.path.join(ROOT, key)):
        if not f.endswith(".html"):
            continue
        t = read(os.path.join(ROOT, key, f))
        t = re.sub(r"<html([^>]*)>", lambda m: "<html" + re.sub(r'\s+data-league="[^"]*"', "", m.group(1)) +
                   f' data-league="{key}">', t, count=1)
        t = re.sub(r'<script src="(rsoccer|match_export)\.js[^"]*"></script>\n', "", t)
        if f == "match.html":
            t = t.replace("</body>", f'<script src="match_export.js?v={v}"></script>\n</body>', 1)
        t = t.replace("</body>", f'<script src="rsoccer.js?v={v}"></script>\n</body>', 1)
        changed += write_if_changed(os.path.join(ROOT, key, f), t)
    return changed


def crests(key):
    """<key>/data/crests.js: the clubs whose crest is not a file in team_logos/<key>/ (the season data links FotMob's
    instead, or nothing: "" = no crest). The match page builds crest paths from the club's name and looks these up first.
    Removed when none."""
    ext = {}
    for f in sorted(glob.glob(os.path.join(ROOT, key, "data", "[0-9][0-9][0-9][0-9]-[0-9][0-9].js"))):
        m = re.search(r'"crests":(\{[^{}]*\})', open(f, encoding="utf-8").read())
        for team, url in (json.loads(m.group(1)) if m else {}).items():
            if not (url.startswith("../team_logos/") and os.path.exists(os.path.join(ROOT, url[3:]))):
                ext[team] = url or ext.get(team, "")
    bare = lambda n: re.sub(r"^(AC|FC|FK|RB|SL|SK|SC) | (FC|CF|SC)$", "", n)
    for team in [t for t in ext if not ext[t]]:   # an older season's name for the club ("AC Milan" = "Milan")
        ext[team] = next((u for t, u in ext.items() if u and bare(t) == bare(team)), "")
    for team in ext:   # another competition's crest file beats a FotMob link (no CORS for the image export) or none
        own = glob.glob(os.path.join(ROOT, "team_logos", "*", team.replace("/", "-") + ".png"))
        if own:
            ext[team] = "../" + os.path.relpath(sorted(own)[0], ROOT).replace(os.sep, "/")
    out = os.path.join(ROOT, key, "data", "crests.js")
    if not ext:
        if os.path.exists(out):
            os.remove(out)
            return True
        return False
    txt = ("// AUTO-GENERATED by tools/make_pages.py: crests that are not in team_logos/ (match.js crestSrc).\n"
           "window.LL_CRESTS = " + json.dumps(dict(sorted(ext.items())), ensure_ascii=False) + ";\n")
    return write_if_changed(out, txt)


STUB = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{title}</title>
<meta name="description" content="{desc}" />
<meta property="og:type" content="article" />
<meta property="og:site_name" content="RSoccer" />
<meta property="og:title" content="{title}" />
<meta property="og:description" content="{desc}" />
<meta property="og:url" content="{url}" />
<meta property="og:image" content="{site}assets/og.png" />
<meta name="twitter:card" content="summary_large_image" />
<link rel="canonical" href="{url}" />
<script>location.replace("{to}" + location.hash);</script>
<noscript><meta http-equiv="refresh" content="0;url={to_attr}" /></noscript>
</head>
<body><p><a href="{to_attr}">{title}</a></p><p>{desc}</p></body>
</html>
"""


def stubs(lg):
    """<key>/m/<id>.html: one small page per match with its own title and summary, which then opens the Match Centre.
    WhatsApp, X and the rest read the HTML and never run the page's scripts, so a link to match.html?id= shows the
    same general card for every match; the Share button gives this link instead.
    -> (pages written, [(stub address, last change "YYYY-MM-DD")] for sitemap.xml)"""
    key, name = lg["key"], lg["name"]
    d = os.path.join(ROOT, key, "data")
    seasons = sorted(f[:-3] for f in os.listdir(d) if re.fullmatch(r"\d{4}-\d{2}\.js", f)) if os.path.isdir(d) else []
    out = os.path.join(ROOT, key, "m")
    os.makedirs(out, exist_ok=True)
    want, urls, wrote, complete = set(), [], 0, True
    a = lambda s: html.escape(s, quote=True)
    for s in seasons:
        sd = season_json(d, s)
        if not sd:
            complete = False
            continue
        for m in sd.get("matches") or []:
            mid = str(m.get("id") or "")
            if not re.fullmatch(r"\d+", mid) or not (m.get("has_events") or not m.get("played")):
                continue                                # no Match Centre page for it (the same rule as app.js's links)
            day = str(m.get("date") or "")[:10]
            if m.get("played"):
                title = f"{m['home']} {m['hs']}-{m['as']} {m['away']}"
                xg = (f"xG {m['xg_home']:.2f}-{m['xg_away']:.2f}. "
                      if m.get("xg_home") is not None and m.get("xg_away") is not None else "")
                desc = f"{name} {s.replace('-', '/')}, {day}. {xg}Shot and pass maps, win probability and player ratings."
            else:
                title = f"{m['home']} v {m['away']}"
                desc = f"{name} {s.replace('-', '/')}, {day}. Match odds, form and head-to-head before kick-off."
            to = f"../match.html?season={s}&id={mid}"
            txt = STUB.format(title=a(f"{title} · {name}"), desc=a(desc), url=f"{SITE_URL}{key}/m/{mid}.html",
                              site=SITE_URL, to=to, to_attr=a(to))
            f = mid + ".html"
            want.add(f)
            if not (rs_common.frozen(s, seasons[-1]) and os.path.exists(os.path.join(out, f))):   # a past match's page stays
                wrote += write_if_changed(os.path.join(out, f), txt)
            # last change: the stub (result, xG) or the match file behind it, whichever is newer
            det = os.path.join(ROOT, key, "matches_detail", mid + ".js")
            t = max(os.path.getmtime(os.path.join(out, f)), os.path.getmtime(det) if os.path.exists(det) else 0)
            urls.append((f"{SITE_URL}{key}/m/{mid}.html", datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%d")))
    if want and complete and (rs_common.past_allowed() or len(seasons) < 2):
        # a season file that could not be read must not cost its matches their pages; with past seasons frozen a
        # page is never removed either (it may be a past match's)
        for f in os.listdir(out):
            if f.endswith(".html") and f not in want:
                os.remove(os.path.join(out, f))
    return wrote, urls


def sitemap(all_leagues, match_urls):
    """sitemap.xml at the site root: the home page, every competition's pages and every match's own page
    (<key>/m/<id>.html, the address the Share button gives, with its last change; limit 50,000)."""
    urls = [(SITE_URL, None)]
    for l in nav_list(all_leagues):
        base = SITE_URL + l["key"] + "/"
        urls += [(base, None), (base + "compare.html", None)] + match_urls.get(l["key"], [])
    txt = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
           "".join(f"<url><loc>{html.escape(u)}</loc>" + (f"<lastmod>{d}</lastmod>" if d else "") + "</url>\n"
                   for u, d in urls) + "</urlset>\n")
    return write_if_changed(os.path.join(ROOT, "sitemap.xml"), txt)


def main():
    rs_common.console_utf8()               # club names with accents on a cp1255 console or a pipe
    if "--past-seasons" in sys.argv:
        rs_common.allow_past_seasons()     # build_cross.js (a child) reads RSOCCER_PAST_SEASONS
    only = set(a for a in sys.argv[1:] if not a.startswith("--"))
    match_urls = {}
    all_l = leagues()
    # search.js first: its version goes into every page's head (head_meta) for rsoccer.js
    print("  search.js:", "written" if search_index(all_l) else "unchanged")
    art.main()                             # art/data.js: the players' pictures; before the pages, which carry its version
    base = next(l for l in all_l if l["key"] == BASE)
    for lg in all_l:
        if only and lg["key"] not in only:
            continue
        if lg.get("static"):          # a frozen site imported whole (the World Cup): only add the switcher
            print(f"  {lg['key']}: {static(lg, all_l)} files written (frozen site)")
            continue
        if lg.get("format") == "cup":
            print(f"  {lg['key']} domestic.js:", "written" if domestic(lg, all_l) else "unchanged")
        print(f"  {lg['key']} crests.js:", "written" if crests(lg["key"]) else "unchanged")
        print(f"  {lg['key']}: {render(lg, base, all_l)} files written")
        print(f"  {lg['key']} priors.js:", "written" if priors(lg["key"]) else "unchanged")
        print(f"  {lg['key']} h2h.js:", "written" if h2h(lg["key"]) else "unchanged")
        print(f"  {lg['key']} stars:", stars(lg["key"]), "file(s) written")
        n, match_urls[lg["key"]] = stubs(lg)
        print(f"  {lg['key']} m/:", n, "match page(s) written")
    if not only:                       # a partial run knows only its own matches
        print("  sitemap.xml:", "written" if sitemap(all_l, match_urls) else "unchanged")
    print("  leagues.js:", "written" if home(all_l) else "unchanged")
    import subprocess
    hub = subprocess.run(["node", os.path.join(HERE, "build_hub.js")], check=False)   # home page summary (hub.js)
    if hub.returncode:      # don't fail the whole build, but say so: an old hub.js would go unnoticed
        print(f"  WARNING hub.js: build_hub.js failed (rc={hub.returncode}), the home page summary is stale", file=sys.stderr)
    # the home page menu's tabs across every competition: clubs, players, matches, projection per season (cross/, cross_index.js)
    cx = subprocess.run(["node", os.path.join(HERE, "build_cross.js")], check=False)
    if cx.returncode:
        print(f"  WARNING cross/: build_cross.js failed (rc={cx.returncode}), the home page comparisons are stale", file=sys.stderr)
    # the home page's copy of the shared top bar (rsoccer.js, the same list of competitions)
    bar = read(os.path.join(SITE, "rsoccer.js")).replace("/*LEAGUES*/[]", json.dumps(nav_list(all_l), ensure_ascii=False), 1)
    print("  rsoccer.js (home):", "written" if write_if_changed(os.path.join(ROOT, "rsoccer.js"), bar) else "unchanged")
    print("  index.html:", "versioned" if version_home() else "unchanged")
    # how much of GitHub Pages' 1 GB the site uses (the committed files); ARCHIVE_PLAN.md says what to do past 750 MB
    try:
        lst = subprocess.run(["git", "ls-tree", "-r", "-l", "HEAD"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout
        mb = sum(int(x.split()[3]) for x in lst.splitlines() if x.split()[3].isdigit()) / 1e6
        print(f"  site size: {mb:.0f} MB of GitHub Pages' 1 GB" + ("  WARNING: past 750 MB, see ARCHIVE_PLAN.md" if mb > 750 else ""))
    except (OSError, IndexError, ValueError):
        pass
    # English text of the pages with no Hebrew (tools/i18n_check.py lists them all); a report, never a failure
    try:
        import i18n_check
        i18n_check.report([lg["key"] for lg in all_l if lg.get("status") == "live" and os.path.isdir(os.path.join(ROOT, lg["key"]))])
    except Exception as e:      # noqa: BLE001
        print("  Hebrew check skipped:", e)


def version_home():
    """Give the home page's own files a content-hash ?v= so a returning visitor never mixes old and new."""
    p = os.path.join(ROOT, "index.html")
    t = read(p)

    def ver(m):
        attr, path = m.group(1), m.group(2)
        f = os.path.normpath(os.path.join(ROOT, path))
        # any file of this repo, in a folder too (site/util.js); nothing outside it ("../")
        if not f.startswith(os.path.normpath(ROOT) + os.sep) or not os.path.isfile(f):
            return m.group(0)
        with open(f, "rb") as fh:
            return f'{attr}="{path}?v={hashlib.sha1(fh.read()).hexdigest()[:10]}"'
    return write_if_changed(p, head_meta(ASSET.sub(ver, t), "", "index.html"))


if __name__ == "__main__":
    main()
