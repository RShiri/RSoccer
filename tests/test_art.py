"""The players' pictures: site/art.js (the page) and tools/art.py (the data) must name a club and a file the same way."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import art  # noqa: E402

DATA = {"season": "2026-27", "drawn": {"7": ["barcelona", "espanyol"]}, "clubs": {"barcelona": ["#004D98", "#A50044", {"9": 21}]}}
PHOTO = "https://images.fotmob.com/image_resources/playerimages/%s.png"


def js(expr):
    code = ("global.window={RS_ART_DATA:%s};global.document={querySelector:()=>({src:'http://x/art/data.js?v=1'})};" % json.dumps(DATA) +
            open(os.path.join(ROOT, "site", "art.js"), encoding="utf-8").read() + "\nconsole.log(JSON.stringify(%s))" % expr)
    return json.loads(subprocess.run(["node", "-"], input=code, capture_output=True, text=True, encoding="utf-8", check=True).stdout)


def test_slug_is_the_same_in_both():
    names = ["Bayern München", "1. FC Köln", "Brighton & Hove Albion", "Bodø/Glimt", "Deportivo Alavés", "Borussia Mönchengladbach", "Łódź", "", "Beşiktaş"]
    assert js("%s.map(window.RS_ART.slug)" % json.dumps(names)) == [art.slug(n) for n in names]


def test_portrait_in_the_shirt_of_that_season():
    got = js("[['Espanyol'],['Barcelona'],['Elsewhere']].map(c=>window.RS_ART.src(%s,c[0]))" % json.dumps(PHOTO % 7))
    assert got == ["http://x/art/7-espanyol.webp", "http://x/art/7-barcelona.webp", "http://x/art/7-barcelona.webp"]


def test_shirt_number():
    def num(o):
        return js("decodeURIComponent(window.RS_ART.src(%s,'Barcelona',%s))" % (json.dumps(PHOTO % 9), json.dumps(o)))
    assert ">21</text>" in num({"season": "2026-27"})
    assert "</text>" not in num({"season": "2023-24"})          # an older season: today's number may not be his then
    assert ">14</text>" in num({"season": "2023-24", "num": 14})  # the line-up knows
    assert "fotmob" not in num({})


def test_every_portrait_has_a_player():
    here = os.path.join(ROOT, "tools", "portraits")
    with open(os.path.join(here, "players.txt"), encoding="utf-8") as fh:
        rows = [ln.split("#")[0].split() for ln in fh if ln.strip()]
    ids = {r[0] for r in rows}
    assert len(ids) == len(rows) and all(len(r) >= 4 for r in rows)
    with open(os.path.join(here, "measures.json"), encoding="utf-8") as fh:
        assert ids == set(json.load(fh))
    with open(os.path.join(here, "who.json"), encoding="utf-8") as fh:
        assert {str(v[0]) for v in json.load(fh).values()} <= ids
    if os.path.isdir(os.path.join(ROOT, "art")):
        assert ids == set(art.drawn())
