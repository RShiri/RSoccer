#!/usr/bin/env python3
"""The site's player portraits: draws every player of players.txt to art/<FotMob id>-<club>.webp.

    py tools/portraits/render.py                 # all of them (about 25 ms each)
    py tools/portraits/render.py 1467236 701154  # only these FotMob ids

players.txt has one line per player: `<FotMob id> <style> <colour> <beard> [marks]  # name`, the codes of hair.py (CODES).
measures.json has his proportions (head shape, eyes, nose, mouth) and skin tone, measured on a front photo; heads.py turns
them into the shape of the drawing and player.py puts it together. Both are written by looking at a photo of the player:
never guess how someone looks. A player is drawn once per club the site has him at, in that club's shirt.
After this run `py tools/art.py` (make_pages.py runs it too). Needs `pip install resvg-py pillow`.
"""
import glob
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from art import slug, value  # noqa: E402
from player import draw  # noqa: E402

PX = 224                      # the largest place a portrait is shown is 72 px wide, on a 3x phone 216
BOX = "-10 20 420 420"        # hair, chin and collar: a round crop must not cut the face
WHITE, BLACK = "#f4f6f8", "#17110e"
# shirts that two plain colours (art/data.js) do not describe
KIT = {
    "Barcelona": dict(shirt="#1b4fa8", stripes="#a3123f", trim="#f2c230"), "Real Madrid": dict(shirt="#f3f4f2", trim="#c9a548"),
    "Espanyol": dict(shirt="#1f63b8", stripes=WHITE, trim="#1f63b8"), "Real Sociedad": dict(shirt="#1f63b8", stripes=WHITE, trim="#1f63b8"),
    "Atletico Madrid": dict(shirt="#cb3524", stripes=WHITE, trim="#262e62"), "Athletic Club": dict(shirt="#d8202c", stripes=WHITE, trim=BLACK),
    "Real Betis": dict(shirt="#0b8a4b", stripes=WHITE, trim="#0b8a4b"), "Elche": dict(shirt="#f3f4f2", trim="#0a6b3d"),
    "Newcastle United": dict(shirt="#1b1b1d", stripes=WHITE, trim="#1b1b1d"), "Manchester City": dict(shirt="#6cabdd", trim="#ffffff"),
    "AFC Bournemouth": dict(shirt="#d3202c", stripes=BLACK, trim=BLACK), "Brentford": dict(shirt="#d8232f", stripes=WHITE, trim=BLACK),
    "Sunderland": dict(shirt="#d8202c", stripes=WHITE, trim=BLACK), "Inter": dict(shirt="#0068a8", stripes=BLACK, trim=BLACK),
    "AC Milan": dict(shirt="#c8102e", stripes=BLACK, trim=BLACK), "Milan": dict(shirt="#c8102e", stripes=BLACK, trim=BLACK),
    "Atalanta": dict(shirt="#1e71b8", stripes=BLACK, trim=BLACK), "Juventus": dict(shirt=WHITE, stripes=BLACK, trim=BLACK),
    "Udinese": dict(shirt=WHITE, stripes=BLACK, trim=BLACK),
}
KEEPER = [dict(shirt="#1f9a5b", trim="#0d4a2c"), dict(shirt="#e2792b", trim="#7a3510"), dict(shirt="#e0c12f", trim="#5c4c08"), dict(shirt="#2b2d33", trim="#b9bec7")]
ROW = re.compile(r'"pid":[^,]*,"name":"([^"]*)","team":"([^"]*)","pos":("[^"]*"|null),"photo":"[^"]*/(\d+)\.png"')


def players():
    """FotMob id -> his line of players.txt."""
    with open(os.path.join(HERE, "players.txt"), encoding="utf-8") as fh:
        rows = [ln.split("#")[0].split(None, 1) for ln in fh if ln.split("#")[0].strip()]
    return {i: line.strip() for i, line in rows}


def measures():
    with open(os.path.join(HERE, "measures.json"), encoding="utf-8") as fh:
        return json.load(fh)


def clubs_of(ids):
    """FotMob id -> {club: goalkeeper?}: every club the site's data has him at, in any season."""
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "*", "data", "20*.js"))):
        with open(f, encoding="utf-8") as fh:
            for _, club, pos, fid in ROW.findall(fh.read()):
                if fid in ids:
                    c = out.setdefault(fid, {})
                    c[club] = c.get(club) or pos == '"GK"'
    return {i: {c: any(v.values()) for c in v} for i, v in out.items()}


def kit(club, keeper, colours):
    if keeper:
        c = (colours.get(slug(club)) or ["#000000"])[0]
        first = sum(map(ord, slug(club))) % 4
        far = lambda k: sum(abs(int(k["shirt"][i:i + 2], 16) - int(c[i:i + 2], 16)) for i in (1, 3, 5))  # noqa: E731
        return next(k for k in KEEPER[first:] + KEEPER[:first] if far(k) > 150)      # never near the team's own shirt
    c = colours.get(slug(club)) or ["#64708a", "#ffffff"]
    return KIT.get(club) or dict(shirt=c[0], trim=c[1])


def png(body, px=PX):
    import resvg_py
    return bytes(resvg_py.svg_to_bytes(svg_string=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{BOX}" width="{px}" height="{px}">{body}</svg>'))


def one(job):
    """Draws one player in one club's shirt and saves it."""
    from PIL import Image
    f, *player = job
    out = io.BytesIO()
    Image.open(io.BytesIO(png(draw(*player)))).convert("RGBA").save(out, "WEBP", quality=78, method=4)
    with open(os.path.join(ROOT, "art", f), "wb") as fh:
        fh.write(out.getvalue())
    return f


def main():
    from multiprocessing import Pool
    lines, M = players(), measures()
    want = set(sys.argv[1:]) or set(lines)
    colours = (value(os.path.join(ROOT, "art", "data.js"), "window.RS_ART_DATA =") or {}).get("clubs", {})
    jobs = [(f"{fid}-{slug(club)}.webp", fid, lines[fid], M.get(fid) or {}, kit(club, keeper, colours))
            for fid, clubs in clubs_of(want).items() for club, keeper in clubs.items()]
    with Pool() as pool:
        made = set(pool.map(one, jobs, chunksize=16))
    if not sys.argv[1:]:            # a full run leaves nothing of a player who was taken out
        for p in glob.glob(os.path.join(ROOT, "art", "*.webp")):
            if os.path.basename(p) not in made:
                os.remove(p)
    print(f"  {len(made)} portraits of {len(want)} players in art/")


if __name__ == "__main__":
    main()
