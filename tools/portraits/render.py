#!/usr/bin/env python3
"""The site's player portraits: draws every player of who.json to art/<FotMob id>-<club>.webp.

    py tools/portraits/render.py              # all of them
    py tools/portraits/render.py yamal pedri  # only these

face.py draws; people.py, first.py and xi.py describe the players (the LinkedIn posts use the same four files). Each
player is described by hand from photos; never guess how someone looks. A new player: add him there, add his line to who.json, run
this, then `py tools/art.py` (make_pages.py runs it too) so that the pages know about the new file.
Needs Chromium through Playwright for node, and Pillow. A picture is drawn once per club the site has him at, in that club's shirt.
"""
import glob
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import xi  # noqa: E402,F401  (adds its players and first.py's to P)
from people import P, portrait  # noqa: E402
from art import slug, value  # noqa: E402

# name in xi.py / people.py / first.py -> [FotMob id, the club whose shirt the drawing wears, his name on the site]
with open(os.path.join(HERE, "who.json"), encoding="utf-8") as _fh:
    WHO = json.load(_fh)
KEEPERS = {"joan-garcia", "fortuno", "de-gea", "mandas", "lunin", "soria", "raya", "kelleher"}    # the same keeper's shirt at every club
# shirts that two plain colours (art/data.js) do not describe
KIT = {
    "Newcastle United": dict(shirt="#1b1b1d", stripes="#f4f6f8", trim="#1b1b1d"), "Manchester City": dict(shirt="#6cabdd", trim="#ffffff"),
    "AFC Bournemouth": dict(shirt="#d3202c", stripes="#16130f", trim="#16130f"), "Elche": dict(shirt="#f3f4f2", trim="#0a6b3d"),
    "Inter": dict(shirt="#0068a8", stripes="#17110e", trim="#17110e"), "Atalanta": dict(shirt="#1e71b8", stripes="#17110e", trim="#17110e"),
    "Juventus": dict(shirt="#f4f6f8", stripes="#17110e", trim="#17110e"), "Real Madrid": dict(shirt="#f3f4f2", trim="#c9a548"),
    "Real Sociedad": dict(shirt="#1f63b8", stripes="#f4f6f8", trim="#1f63b8"), "Brentford": dict(shirt="#d8232f", stripes="#f4f6f8", trim="#17110e"),
}


def other_clubs():
    """FotMob id -> the other clubs the site's data has him at, in any season."""
    row = re.compile(r'"pid":[^,]*,"name":"[^"]*","team":"([^"]*)","pos":[^,]*,"photo":"[^"]*/(\d+)\.png"')
    ids, out = {str(w[0]): w[1] for w in WHO.values()}, {}
    for f in sorted(glob.glob(os.path.join(ROOT, "*", "data", "20*.js"))):
        with open(f, encoding="utf-8") as fh:
            for club, fid in row.findall(fh.read()):
                if fid in ids and club != ids[fid]:
                    out.setdefault(fid, set()).add(club)
    return out


PX = 288                      # the largest place a portrait is shown is 72 px wide, on a 3x phone 216
BOX = "-10 20 420 420"       # hair, chin and collar: a round crop must not cut the face
JS = """
const { chromium } = require(process.argv[2]); const fs = require("fs");
(async () => { const b = await chromium.launch(process.env.CHROMIUM ? { executablePath: process.env.CHROMIUM } : {});
  const dir = process.argv[3], todo = fs.readdirSync(dir).filter(f => f.endsWith(".svg"));
  await Promise.all([1, 2, 3, 4].map(async () => { const p = await b.newPage({ viewport: { width: PX, height: PX } });
  for (let f; (f = todo.pop());) {
    await p.setContent("<style>*{margin:0}svg{display:block}</style>" + fs.readFileSync(dir + "/" + f, "utf8"));
    await p.screenshot({ path: dir + "/" + f.replace(".svg", ".png"), omitBackground: true }); } }));
  await b.close(); })();
""".replace("PX", str(PX))


def main():
    from PIL import Image
    want = sys.argv[1:] or list(WHO)
    others, clubs = other_clubs(), (value(os.path.join(ROOT, "art", "data.js"), "window.RS_ART_DATA =") or {}).get("clubs", {})
    missing = sorted(set(P) - set(WHO))
    if missing:
        print("  no line in who.json, skipped:", ", ".join(missing))
    npm = subprocess.run([shutil.which("npm"), "root", "-g"], capture_output=True, text=True).stdout.strip()
    with tempfile.TemporaryDirectory() as tmp:
        for k in want:
            fid, own = WHO[k][:2]
            for club in [own] + sorted(others.get(str(fid), ())):
                d = dict(P[k])
                if club != own and k not in KEEPERS:
                    c = clubs.get(slug(club)) or ["#64708a", "#ffffff"]
                    d.pop("stripes", None)
                    d.update(KIT.get(club) or dict(shirt=c[0], trim=c[1]))
                d["hair"] = d["hair"] or "#1d1310"
                with open(os.path.join(tmp, f"{fid}-{slug(club)}.svg"), "w", encoding="utf-8") as fh:
                    fh.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{BOX}" width="{PX}" height="{PX}">{portrait(k, **d)}</svg>')
        js = os.path.join(tmp, "shot.cjs")
        with open(js, "w") as fh:
            fh.write(JS)
        subprocess.run(["node", js, os.path.join(npm, "playwright"), tmp], check=True)
        n = 0
        for f in sorted(os.listdir(tmp)):
            if f.endswith(".png"):
                out = io.BytesIO()
                Image.open(os.path.join(tmp, f)).save(out, "WEBP", quality=82, method=6)
                with open(os.path.join(ROOT, "art", f[:-4] + ".webp"), "wb") as fh:
                    fh.write(out.getvalue())
                n += 1
    print(f"  {n} portraits in art/")


if __name__ == "__main__":
    main()
