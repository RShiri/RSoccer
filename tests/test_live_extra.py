"""live_extra.py: which defending counts as a high ball win, and what followed it."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import live_extra as lx  # noqa: E402


def act(kind, team, t, x=50.0, sub=None, ok=True, win=False, player="A", period=1):
    return {"kind": kind, "team": team, "t": t, "x": x, "y": 50.0, "sub": sub, "ok": ok, "win": win, "player": player, "period": period, "defended": True}


def run(monkeypatch, acts, events=()):
    monkeypatch.setattr(lx.pv, "actions", lambda D: acts)
    side = {"starters": [{"name": "A", "pos": "MC"}, {"name": "K", "pos": "GK"}], "subs": []}
    raw = {"home": {"teamId": 1}, "away": {"teamId": 2}, "playerIdNameDictionary": {"7": "Á"}, "events": list(events)}
    return lx.defending({"lineups": {"home": side, "away": {"starters": [], "subs": []}}, "passes": []}, raw)


def test_high_win_and_the_shot_after_it(monkeypatch):
    d = run(monkeypatch, [act(3, "home", 10, 80, 3, win=True), act(2, "home", 25, 90, ok=False), act(3, "home", 100, 80, 3, win=True), act(2, "home", 125, 90)])
    assert [r[7:] for r in d["df"]] == [[1, 1], [1, 0]]         # a shot after 15 s counts, a goal after 25 s does not
    assert d["S"]["home"]["high"] == 2


def test_keeper_and_deep_wins_are_not_high(monkeypatch):
    d = run(monkeypatch, [act(3, "home", 10, 80, 3, win=True, player="K"), act(3, "home", 20, 30, 1, win=True)])
    assert d["S"]["home"]["high"] == 0 and d["gk"] == ["K"]


def test_foul_uses_the_line_up_name(monkeypatch):
    d = run(monkeypatch, [act(3, "home", 1, 30, 5)], [{"teamId": 1, "playerId": 7, "x": 50, "y": 50, "minute": 3, "second": 30, "type": "Foul", "outcomeType": {"displayName": "Unsuccessful"}}])
    assert d["df"][-1][3:6] == ["A", 3.5, 20]


def test_events_have_a_side_a_kind_and_a_player():
    import json, glob, re
    files = glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pv", "live", "laliga", "*.js"))
    seen = set()
    for f in files:
        text = open(f, encoding="utf-8").read()
        m = re.search(r'"ev":(\[\[.*?\]\])', text)
        for side, kind, minute, player, _on in json.loads(m.group(1)) if m else []:
            assert side in (0, 1) and kind in ("y", "yy", "r", "s") and 0 <= minute < 130 and player
            seen.add(kind)
    assert seen >= {"y", "r", "s"}
