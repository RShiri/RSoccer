"""py -m pytest tests -q   (from the RSoccer folder)"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import possession_value as M  # noqa: E402


def pas(team, mn, sec, x=50, ex=60, ok=1, player="A"):
    return {"team": team, "x": x, "y": 50, "ex": ex, "ey": 50, "min": mn, "sec": sec, "player": player, "ok": ok}


def shot(team, mn, sec, goal=0, player="S"):
    return {"team": team, "x": 90, "y": 50, "min": mn, "sec": sec, "player": player, "goal": goal, "sit": "Open Play"}


def test_second_half_follows_first_half_stoppage_time():
    # the clock restarts at 45:00, so a 47:10 pass comes BEFORE a 45:30 pass of the second half
    D = {"passes": [pas("home", 47, 10, player="late1st"), pas("away", 45, 30, player="early2nd")],
         "dribbles": [], "shots": []}
    acts = M.actions(D)
    assert [a["player"] for a in acts] == ["late1st", "early2nd"]
    assert acts[1]["reset"]                      # no chain across half-time


def test_kick_off_after_a_goal_is_not_paid_for_the_goal():
    D = {"passes": [pas("home", 10, 0), pas("away", 11, 0, player="kicker")],
         "dribbles": [], "shots": [shot("home", 10, 30, goal=1)]}
    acts = M.actions(D)
    assert [a["kind"] for a in acts] == [0, 2, 0]
    assert acts[2]["reset"]
    v = M.action_values(acts, np.array([.1, .99, .02]), np.array([.01, .0, .01]), lambda x, y: 0.0)
    assert v[2] == 0.0


def test_labels_and_values_from_the_acting_teams_side():
    D = {"passes": [pas("home", 1, 0), pas("home", 1, 5, ok=0), pas("away", 1, 9, player="B")],
         "dribbles": [], "shots": [shot("away", 1, 20, goal=1)]}
    X, ys, yc, acts = M.match_table(D)
    assert list(ys) == [0, 0, 1, 1] and list(yc) == [1, 1, 0, 0]
    ps, pc = np.array([.02, .01, .05, .9]), np.array([.01, .03, .01, .0])
    v = M.action_values(acts, ps, pc, lambda x, y: 0.03)
    assert abs(v[1] - ((.01 - .02) - (.03 - .01))) < 1e-12    # the lost ball is charged to home
    assert abs(v[2] - ((.05 - .01) - .03)) < 1e-12             # recovery measured against an average start there
