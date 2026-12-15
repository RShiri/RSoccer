#!/usr/bin/env python3
"""Write the site of every competition from the ONE shared copy of the code in site/.

    py tools/make_pages.py            # every league in leagues/*/league.json
    py tools/make_pages.py epl ucl    # only these

site/ is written in La Liga's terms (leagues/laliga/league.json). For each competition <key> every file
of site/ is translated to that competition (tools/sync_core.py: names, brand, folders, accent colour)
and written to <key>/, next to the data tools/import_league.py put there. A competition can replace a
shared file, or add its own, in leagues/<key>/site/ (UCL's cup views, per-league text and win model);
those are copied as they are. Asset links get a content-hash `?v=`; data/index.js keeps the version
its own build wrote. Every page also loads rsoccer.js (competition switcher). Writes only what changed.
The home page (index.html) and leagues.js at the repo root list the competitions.
"""
import glob
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from pack import write_if_changed  # noqa: E402
from sync_core import pairs, translate  # noqa: E402

SITE = os.path.join(ROOT, "site")
BASE = "laliga"   # the league site/ is written for


def leagues():
    """Every competition on the site; a "planned" one (tools/new_league.py) stays out until it goes live."""
    out = []
    for p in glob.glob(os.path.join(ROOT, "leagues", "*", "league.json")):
        with open(p, encoding="utf-8") as fh:
            lg = json.load(fh)
        if lg.get("status") != "planned":
            out.append(lg)
    return sorted(out, key=lambda l: (l.get("order", 99), l["key"]))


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
    own = os.path.join(ROOT, "leagues", lg["key"], "site")
    if os.path.isdir(own):
        for f in sorted(os.listdir(own)):
            if f.endswith((".html", ".js", ".css")):
                out[f] = read(os.path.join(own, f))
    return out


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
        if path in assets:
            return f'{attr}="{path}?v={v}"'
        return m.group(0)

    changed = 0
    for f, t in files.items():
        if f.endswith(".html"):
            t = ASSET.sub(ver, t)
            t = re.sub(r"<html([^>]*)>", lambda m: "<html" + re.sub(r'\s+data-league="[^"]*"', "", m.group(1)) +
                       f' data-league="{key}">', t, count=1)
            if "rsoccer.js" not in t:
                t = t.replace("</body>", f'<script src="rsoccer.js?v={v}"></script>\n</body>', 1)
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


def search_index(all_leagues):
    """search.js at the site root: every club and player of each competition's current season, for the
    search box in the top bar (rsoccer.js loads it the first time the box is used)."""
    rows = []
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
                     "pp": "index.html#{s}/playerlab/" if "LL_PC" in read(os.path.join(ROOT, key, "app.js")) else "player_compare.html#{s}/",
                     "t": {t: sorted(set(players.get(t, []))) for t in sorted(teams)}})
    txt = ("// AUTO-GENERATED by tools/make_pages.py: clubs and players for the top-bar search (rsoccer.js).\nwindow.RS_SEARCH = " +
           json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + ";\n")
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


def main():
    only = set(sys.argv[1:])
    all_l = leagues()
    base = next(l for l in all_l if l["key"] == BASE)
    for lg in all_l:
        if only and lg["key"] not in only:
            continue
        if lg.get("static"):          # a frozen site imported whole (the World Cup): only add the switcher
            print(f"  {lg['key']}: {static(lg, all_l)} files written (frozen site)")
            continue
        print(f"  {lg['key']}: {render(lg, base, all_l)} files written")
    print("  leagues.js:", "written" if home(all_l) else "unchanged")
    print("  search.js:", "written" if search_index(all_l) else "unchanged")
    import subprocess
    subprocess.run(["node", os.path.join(HERE, "build_hub.js")], check=False)   # home page summary (hub.js)
    # the home page's copy of the shared top bar (rsoccer.js, the same list of competitions)
    bar = read(os.path.join(SITE, "rsoccer.js")).replace("/*LEAGUES*/[]", json.dumps(nav_list(all_l), ensure_ascii=False), 1)
    print("  rsoccer.js (home):", "written" if write_if_changed(os.path.join(ROOT, "rsoccer.js"), bar) else "unchanged")
    print("  index.html:", "versioned" if version_home() else "unchanged")


def version_home():
    """Give the home page's own files a content-hash ?v= so a returning visitor never mixes old and new."""
    p = os.path.join(ROOT, "index.html")
    t = read(p)

    def ver(m):
        attr, path = m.group(1), m.group(2)
        f = os.path.join(ROOT, path)
        if "/" in path or not os.path.isfile(f):
            return m.group(0)
        with open(f, "rb") as fh:
            return f'{attr}="{path}?v={hashlib.sha1(fh.read()).hexdigest()[:10]}"'
    return write_if_changed(p, ASSET.sub(ver, t))


if __name__ == "__main__":
    main()
