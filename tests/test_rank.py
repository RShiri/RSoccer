"""site/util.js RS_U.rank(): the order of clubs level on points (head-to-head in Spain and Italy). Needs node."""
import json
import os
import shutil
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = """
global.window = {}; global.document = {documentElement: {getAttribute: () => null}, readyState: "complete", querySelector: () => null, querySelectorAll: () => [], addEventListener() {}};
require(process.argv[1]);
const [rows, games, h2h] = JSON.parse(process.argv[2]);
console.log(JSON.stringify(window.RS_U.rank(rows, games, h2h).map(r => r.t)));
"""
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")


def rank(rows, games, h2h=True):
    rows = [dict(t=t, p=p, gd=gd, gf=gf) for t, p, gd, gf in rows]
    games = [{"home": h, "hs": hs, "as": a_, "away": a} for h, hs, a_, a in games]
    r = subprocess.run(["node", "-e", JS, os.path.join(ROOT, "site", "util.js"), json.dumps([rows, games, h2h])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


TWO = [("A", 50, 20, 60), ("B", 50, 5, 50), ("C", 49, 30, 70)]


def test_own_games_beat_goal_difference():
    assert rank(TWO, [("A", 0, 1, "B"), ("B", 2, 2, "A")]) == ["B", "A", "C"]


def test_goal_difference_where_the_league_uses_it():
    assert rank(TWO, [("A", 0, 1, "B"), ("B", 2, 2, "A")], h2h=False) == ["A", "B", "C"]


def test_goal_difference_until_both_games_are_played():
    assert rank(TWO, [("A", 0, 1, "B")]) == ["A", "B", "C"]


def test_level_own_games_fall_back_to_goal_difference():
    assert rank(TWO, [("A", 0, 1, "B"), ("B", 0, 1, "A")]) == ["A", "B", "C"]


def test_three_level_clubs_share_one_small_table():
    rows = [("A", 40, 9, 40), ("B", 40, 8, 40), ("C", 40, 7, 40)]
    games = [("C", 1, 0, "A"), ("A", 0, 1, "C"), ("C", 1, 0, "B"), ("B", 0, 0, "C"), ("A", 1, 1, "B"), ("B", 2, 0, "A")]
    assert rank(rows, games) == ["C", "B", "A"]
