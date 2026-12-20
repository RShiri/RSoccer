"""tools/possession_value.py: the defending read from the raw WhoScored file, possessions and how a chance was made."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import possession_value as M  # noqa: E402


def ev(ty, team, minute, sec, x=50, y=50, ok=True, pid=1, period=1, quals=()):
    return {"type": {"displayName": ty}, "teamId": team, "minute": minute, "second": sec, "x": x, "y": y, "playerId": pid,
            "period": {"value": period}, "outcomeType": {"displayName": "Successful" if ok else "Unsuccessful"},
            "qualifiers": [{"type": {"displayName": q}} for q in quals]}


def raw(events):
    return {"home": {"teamId": 1, "players": [{"playerId": 10, "name": "Home Défender"}]},
            "away": {"teamId": 2, "players": [{"playerId": 20, "name": "Away Passer"}]}, "events": events}


def detail(passes=(), dribbles=(), shots=()):
    return {"home": {"name": "H"}, "away": {"name": "A"}, "passes": list(passes), "dribbles": list(dribbles), "shots": list(shots)}


def pas(team, mn, sec, x, y, ex, ey, ok=True, player="P", cross=False):
    return {"team": team, "min": mn, "sec": sec, "x": x, "y": y, "ex": ex, "ey": ey, "ok": ok, "player": player, "cross": cross}


def shot(team, mn, sec, x=90, y=50, sit="Open Play", goal=False):
    return {"team": team, "min": mn, "sec": sec, "x": x, "y": y, "sit": sit, "goal": goal, "xg": 0.2, "player": "S"}


def tokens(md, tmp_path):
    import json
    p = tmp_path / "m.json"
    p.write_text(json.dumps(md), encoding="utf-8")
    return M.raw_tokens(str(p))


def test_defending_lines_up_with_the_match_file(tmp_path):
    md = raw([ev("Pass", 2, 10, 0, 40, 50, ok=False, pid=20), ev("Interception", 1, 10, 1, 30, 40, pid=10),
              ev("Pass", 1, 10, 2, 32, 40, pid=10), ev("SavedShot", 1, 10, 5, 90, 50, pid=10),
              ev("Pass", 1, 1, 0, period=5)])                       # shoot-out: left out
    D = detail(passes=[pas("away", 10, 0, 40, 50, 60, 50, ok=False, player="Away Passer"), pas("home", 10, 2, 32, 40, 60, 40, player="Home Defender")],
               shots=[shot("home", 10, 5)])
    D["_raw"] = tokens(md, tmp_path)
    acts = M.actions(D)
    assert [a["kind"] for a in acts] == [0, 3, 0, 2] and acts[0]["defended"]
    d = acts[1]
    assert d["team"] == "home" and d["win"] and d["player"] == "Home Defender"   # the match file's spelling for the id


def test_without_a_raw_file_the_on_ball_actions_stay():
    D = detail(passes=[pas("home", 1, 0, 50, 50, 60, 50)], shots=[shot("home", 1, 4)])
    D["_raw"] = None
    acts = M.actions(D)
    assert [a["kind"] for a in acts] == [0, 2] and not acts[0]["defended"]


def act(kind, team, t, x=50, y=50, ok=True, win=False, sub=0, ex=None, ey=None, cross=False, sit=None, through=False):
    a = M._act(kind, team, "p", x, y, x if ex is None else ex, y if ey is None else ey, ok, cross, through, sub=sub, win=win)
    a.update(t=t, period=1, reset=False, defended=True)
    if sit:
        a["sit"] = sit
    return a


def cls(seq):
    seq[0]["reset"] = True
    st = M.possession_starts(seq)
    return M.chance_class(seq, len(seq) - 1, st)


def test_counter_and_high_turnover():
    won_low = [act(0, "away", 0, 70, 50, ok=False), act(3, "home", 1, 30, 50, win=True, sub=2), act(0, "home", 3, 30, 50, ex=80, ey=50), act(2, "home", 9, 90, 50, sit="Open Play")]
    assert cls(won_low) == "counter"
    won_high = [act(0, "away", 0, 20, 50, ok=False), act(3, "home", 1, 75, 50, win=True, sub=1), act(2, "home", 5, 88, 50, sit="Open Play")]
    assert cls(won_high) == "high"
    slow = [act(3, "home", 0, 30, 50, win=True, sub=3), act(0, "home", 20, 60, 50, ex=80, ey=50), act(0, "home", 40, 80, 50, ex=90, ey=50), act(2, "home", 42, 90, 50, sit="Open Play")]
    assert cls(slow) == "open"


def test_a_clearance_or_block_does_not_end_the_possession():
    seq = [act(0, "home", 0, 50, 50, ex=80, ey=50), act(3, "away", 1, 20, 50, ok=True, sub=5), act(0, "home", 3, 85, 20, ex=95, ey=48, cross=True),
           act(2, "home", 4, 94, 50, sit="Open Play")]
    assert cls(seq) == "cross"


def test_cutback_set_pieces_and_solo():
    cut = [act(0, "home", 0, 60, 50, ex=96, ey=25), act(0, "home", 3, 96, 25, ex=88, ey=45), act(2, "home", 4, 88, 45, sit="Open Play")]
    assert cls(cut) == "cutback"
    assert cls([act(0, "home", 0), act(2, "home", 2, sit="Corner")]) == "corner"
    assert cls([act(0, "home", 0), act(2, "home", 2, sit="Penalty")]) == "pen"
    assert cls([act(0, "home", 0, 40, 50, ex=60, ey=50), act(1, "home", 12, 60, 50), act(2, "home", 14, 80, 50, sit="Open Play")]) == "solo"
