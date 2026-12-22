"""tools/roles.py (role scores) and site/util.js RS_U.roles (Venn regions and layout). The JS part needs node."""
import json
import os
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import roles  # noqa: E402


def row(name, pos="MC", mins=1800, **kw):
    r = {"name": name, "team": "T", "pos": pos, "mins": mins, "prog_passes": 0, "pass_pct": 80, "passes": 0, "dispossessed": 0,
         "xa": 0, "keyPasses": 0, "npxg": 0, "prog_carries": 0, "dribbles": 0}
    r.update(kw)
    return r


def test_pct_rank_ties_and_ends():
    assert roles.pct_rank([1, 2, 3]) == [0, 50, 100]
    assert roles.pct_rank([5, 5, 5]) == [50, 50, 50]
    assert roles.pct_rank([7]) == [0]


def test_metric_value_per90_ratio_sign():
    p = {"mins": 900, "passes": 450, "npxg": 3, "shots": 6, "dispossessed": 10, "xa": 1, "keyPasses": 4}
    assert roles.metric_value(p, {"f": "passes", "per90": True}) == 45
    assert roles.metric_value(p, {"ratio": ["npxg", "shots"]}) == 0.5
    assert roles.metric_value(p, {"f": "dispossessed", "per90": True, "sign": -1}) == -1
    assert roles.metric_value(p, {"sum": ["npxg", "xa"], "per90": True}) == pytest.approx(0.4)
    assert roles.metric_value({"mins": 0}, {"f": "passes"}) is None


def test_floor_scales_with_season_and_caps():
    cfg = roles.load_defs()
    assert roles.floor_for([{"mins": 180}], cfg)[0] == cfg["floor_min"]       # first matchday: the minimum
    assert roles.floor_for([{"mins": 3400}], cfg)[0] == cfg["floor_cap"]      # full season: the cap
    mid = roles.floor_for([{"mins": 1260}], cfg)[0]
    assert cfg["floor_min"] < mid < cfg["floor_cap"] and mid % 45 == 0


def test_score_season_picks_the_right_role():
    cfg = roles.load_defs()
    rows = [row("P%d" % i, prog_passes=40 + i, passes=900 + i * 5, xa=0.5, keyPasses=10) for i in range(10)]
    rows += [row("C%d" % i, xa=5 + i, keyPasses=60 + i * 3, npxg=3) for i in range(10)]
    rows += [row("D%d" % i, prog_carries=80 + i * 4, dribbles=40 + i) for i in range(10)]
    rows += [row("Keeper", pos="GK"), row("Short", mins=100, xa=99, keyPasses=99)]
    res = roles.score_season(rows, cfg)
    assert res["_"]["n"] == {"mid": 30}
    assert "T @@ Keeper" not in res and "T @@ Short" not in res              # other position / below the floor
    top_c = res["T @@ C9"]
    assert top_c[0] == 0 and top_c[3] == 100 and top_c[3] > top_c[2] and top_c[3] > top_c[4]   # his best role: creator, top of the pool
    assert res["T @@ D9"][4] > res["T @@ D9"][3]
    assert len(top_c) == 8 and len(top_c[5]) == 4 and len(top_c[6]) == 3 and len(top_c[7]) == 2


def test_small_pool_gets_no_scores():
    cfg = roles.load_defs()
    res = roles.score_season([row("A"), row("B")], cfg)
    assert res["_"]["n"] == {} and len(res) == 1


def test_every_role_metric_is_in_the_data():
    cfg = roles.load_defs()
    p = roles.read_players("laliga")
    if not p:
        pytest.skip("no laliga data")
    fields = set(next(iter(p.values()))[0])
    for g in cfg["groups"]:
        assert len(g["roles"]) == 3
        for r in g["roles"]:
            for m in r["metrics"]:
                for f in [m.get("f")] + list(m.get("sum", [])) + list(m.get("ratio", [])):
                    assert f is None or f in fields, (g["id"], r["id"], f)


JS = """
global.window = {}; global.document = {documentElement: {getAttribute: () => null}, readyState: "complete", querySelector: () => null, querySelectorAll: () => [], addEventListener() {}};
require(process.argv[1]);
const R = window.RS_U.roles, list = JSON.parse(process.argv[2]), thr = +process.argv[3];
const reg = R.regions(list, thr), C = [{x: 205, y: 392, r: 168}, {x: 320, y: 190, r: 168}, {x: 435, y: 392, r: 168}];
const lay = R.layout(reg, C, 640, 590);
const bad = lay.filter(p => { let k = 0; for (let i = 0; i < 3; i++) if (Math.hypot(p.x - C[i].x, p.y - C[i].y) < C[i].r) k |= 1 << i; return k !== p.mask; });
console.log(JSON.stringify({sizes: Object.keys(reg).map(k => [k, reg[k].length]), placed: lay.length, bad: bad.length}));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_venn_regions_and_layout():
    items = [{"name": "p%d" % i, "s": [(i * 7) % 100, (i * 13) % 100, (i * 29) % 100]} for i in range(60)]
    out = subprocess.run(["node", "-e", JS, os.path.join(ROOT, "site", "util.js"), json.dumps(items), "70"],
                         capture_output=True, text=True, check=True)
    r = json.loads(out.stdout)
    assert r["bad"] == 0                                    # every dot is inside exactly its own region
    inside = sum(n for _, n in r["sizes"])
    assert r["placed"] == inside and inside > 0             # nobody who qualifies is dropped
    expect = sum(1 for it in items if max(it["s"]) >= 70)
    assert inside == expect                                 # a player with no score at the line is not in the diagram
