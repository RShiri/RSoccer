#!/usr/bin/env python3
"""art/data.js: what site/art.js needs to draw a player without a photo (run by make_pages.py).

    window.RS_ART_DATA = {season, drawn: {FotMob id: [club, ...]}, clubs: {club: [colour, second colour, {FotMob id: shirt number}]}}

* drawn: the portraits in art/ (<FotMob id>-<club>.webp, made by tools/portraits/render.py);
* clubs: every live competition's clubs, their colours (LL_INDEX.teamColors, else KITS below) and the shirt number each
  player wore last, from the newest season's line-ups. A club is keyed by slug() of its name, the same as RS_ART.slug().
"""
import glob
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

# LL_INDEX.teamColors has no club of these two leagues (their builders still carry Serie A's table)
KITS = {
    "1. FC Köln": ["#ED1C24", "#FFFFFF"], "Augsburg": ["#BA3733", "#FFFFFF"], "Bayer Leverkusen": ["#E32221", "#000000"],
    "Bayern München": ["#DC052D", "#FFFFFF"], "Borussia Dortmund": ["#FDE100", "#000000"],
    "Borussia Mönchengladbach": ["#FFFFFF", "#000000"], "Eintracht Frankfurt": ["#16130F", "#E1000F"],
    "Elversberg": ["#1A1A1A", "#FFFFFF"], "Freiburg": ["#D31F26", "#000000"], "Hamburger SV": ["#FFFFFF", "#0A3F86"],
    "Hoffenheim": ["#1961B5", "#FFFFFF"], "Mainz 05": ["#C3141E", "#FFFFFF"], "Paderborn": ["#005CA9", "#000000"],
    "RB Leipzig": ["#FFFFFF", "#DD0741"], "Schalke 04": ["#004D9D", "#FFFFFF"], "Union Berlin": ["#EB1923", "#FFFFFF"],
    "VfB Stuttgart": ["#FFFFFF", "#E32219"], "Werder Bremen": ["#1D9053", "#FFFFFF"],
    "Angers": ["#1A1A1A", "#FFFFFF"], "Auxerre": ["#FFFFFF", "#0053A0"], "Brest": ["#E30613", "#FFFFFF"],
    "Le Havre": ["#79BCE7", "#14234A"], "Le Mans": ["#C8102E", "#F7B500"], "Lens": ["#FFD400", "#E2001A"],
    "Lille": ["#E01E13", "#20325F"], "Lorient": ["#F58113", "#000000"], "Lyon": ["#FFFFFF", "#DA291C"],
    "Marseille": ["#FFFFFF", "#2FAEE0"], "Monaco": ["#E63031", "#FFFFFF"], "Nice": ["#D4121E", "#000000"],
    "Paris FC": ["#14234A", "#8FC8EE"], "Paris Saint-Germain": ["#004170", "#DA291C"], "Rennes": ["#E23028", "#000000"],
    "Strasbourg": ["#009FE3", "#FFFFFF"], "Toulouse": ["#6A3A8C", "#FFFFFF"], "Troyes": ["#0A5FB4", "#FFFFFF"],
}
SHIRT = {"Osasuna": ["#D0202C", "#14234A"]}      # clubs whose first colour in teamColors is not their shirt
PLAIN = str.maketrans({"ø": "o", "Ø": "O", "ł": "l", "Ł": "L", "ß": "ss", "æ": "ae", "Æ": "AE", "đ": "d", "ı": "i"})
FID = re.compile(r"playerimages/(\d+)\.png")


def slug(t):
    """'Bayern München' -> 'bayern-munchen'; the same as slug() in site/art.js."""
    t = unicodedata.normalize("NFD", str(t or "").translate(PLAIN))
    return re.sub(r"[^a-z0-9]+", "-", "".join(c for c in t if not unicodedata.combining(c)).lower()).strip("-")


def value(path, head):
    """The JSON value that follows `head` in a data file, or None."""
    try:
        with open(path, encoding="utf-8") as fh:
            t = fh.read()
    except OSError:
        return None
    i = t.find(head)
    return json.JSONDecoder().raw_decode(t[i + len(head):].lstrip())[0] if i >= 0 else None


def drawn():
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "art", "*.webp"))):
        fid, club = os.path.basename(f)[:-5].split("-", 1)
        out.setdefault(fid, []).append(club)
    return out


def build(leagues):
    import pack
    clubs, when, newest = {}, {}, ""
    for lg in leagues:
        base = os.path.join(ROOT, lg["key"])
        idx = value(os.path.join(base, "data", "index.js"), "window.LL_INDEX =") or value(os.path.join(base, "data", "index.js"), "window.LL_INDEX=") or {}
        for t, c in list(SHIRT.items()) + list((idx.get("teamColors") or {}).items()) + list(KITS.items()):
            clubs.setdefault(slug(t), [c[0], c[1] if len(c) > 1 else "#FFFFFF", {}])
        season = max(idx.get("seasons") or [""])
        newest = max(newest, season)
        D = ((value(os.path.join(base, "data", season + ".js"), f'window.LL_DATA.seasons["{season}"]=') or {})) if season else {}
        for m in D.get("matches") or []:
            M = m.get("played") and value(os.path.join(base, "matches_detail", f"{m['id']}.js"), "window.MATCH_DETAIL =")
            if not M:
                continue
            M = pack.unpack(M)
            for side in ("home", "away"):
                club = clubs.setdefault(slug(M[side]["name"]), [M[side].get("color") or "#64708a", "#FFFFFF", {}])
                lu = (M.get("lineups") or {}).get(side) or {}
                for p in (lu.get("starters") or []) + (lu.get("subs") or []):
                    fid = FID.search(p.get("photo") or "")
                    k = fid and (id(club), fid.group(1))
                    if fid and p.get("num") is not None and M.get("date", "") >= when.get(k, ""):
                        when[k] = M.get("date", "")
                        club[2][fid.group(1)] = p["num"]
    for c in clubs.values():
        c[2] = {k: c[2][k] for k in sorted(c[2], key=int)}
    return {"season": newest, "drawn": drawn(), "clubs": {k: clubs[k] for k in sorted(clubs)}}


def main(leagues=None):
    import rs_common as R
    d = build(leagues or [lg for lg in R.read_leagues(ROOT) if lg.get("status") == "live"])
    t = "/* written by tools/art.py */\nwindow.RS_ART_DATA = " + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";\n"
    p = os.path.join(ROOT, "art", "data.js")
    try:
        with open(p, encoding="utf-8") as fh:
            old = fh.read()
    except OSError:
        old = ""
    if old != t:
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(t)
    print(f"  art/data.js: {'written' if old != t else 'unchanged'} ({len(d['drawn'])} players drawn, "
          f"{sum(len(c[2]) for c in d['clubs'].values())} shirt numbers, {len(t) // 1024} KB)")


if __name__ == "__main__":
    main()
