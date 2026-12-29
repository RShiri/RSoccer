"""tools/keeper_play.py: each keeper pass lands in one group, the duel and "who had the ball next" are read right."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import keeper_play as K                                         # noqa: E402

A, B = 1, 2


def ev(team, pid, t, ok=1, x=10, y=50, ex=None, ey=50, q=()):
    return {"teamId": team, "playerId": pid, "type": {"displayName": t}, "outcomeType": {"displayName": "Successful" if ok else "Unsuccessful"},
            "period": {"value": 1}, "x": x, "y": y, "endX": ex, "endY": ey, "qualifiers": [{"type": {"displayName": k}} for k in q]}


def side(team, base):
    return {"teamId": team, "players": [{"playerId": base + i, "name": f"p{base + i}", "position": p} for i, p in enumerate(["GK", "DC", "MC", "FW", "Sub"])]}


def run(*evs):
    r = K.read_match({"home": side(A, 10), "away": side(B, 20), "events": list(evs)})
    return K.total([("A", r["home"]), ("B", r["away"])])["A"]


def test_short_to_defender_and_midfielder_and_lost():
    t = run(ev(A, 10, "Pass", ex=20), ev(A, 11, "Pass", ex=30), ev(A, 10, "Pass", ex=25), ev(A, 12, "Pass", ex=40), ev(A, 10, "Pass", 0, ex=25), ev(B, 23, "BallRecovery"))
    assert (t["d"], t["m"], t["x"], t["h"], t["l"]) == (1, 1, 1, 0, 0)


def test_long_pass_to_a_defender_is_to_a_defender():
    t = run(ev(A, 10, "Pass", ex=50), ev(A, 11, "Pass", ex=60))
    assert t["d"] == 1 and t["l"] == 0


def test_duel_won_then_ball_lost():
    t = run(ev(A, 10, "Pass", 1, ex=60), ev(A, 13, "Aerial", 1), ev(B, 21, "Aerial", 0), ev(A, 13, "Pass", 0, ex=70), ev(B, 22, "Pass", 1, ex=50))
    assert (t["h"], t["hw"], t["k"], t["kn"]) == (1, 1, 0, 1) and t["t"] == [["p13", 1, 1]]


def test_duel_lost_whichever_side_is_listed_first():
    t = run(ev(A, 10, "Pass", 0, ex=60), ev(B, 21, "Aerial", 1), ev(A, 13, "Aerial", 0), ev(A, 12, "Pass", 1, ex=60))
    assert (t["h"], t["hw"], t["k"]) == (1, 0, 1)


def test_a_throw_is_never_a_long_kick_and_a_foul_in_the_air_is_a_duel():
    t = run(ev(A, 10, "Pass", ex=50, q=["KeeperThrow"]), ev(A, 12, "Pass", ex=60), ev(A, 10, "Pass", 0, ex=60), ev(B, 21, "Foul", 0, q=["AerialFoul"]), ev(A, 13, "Foul", 1, q=["AerialFoul"]))
    assert (t["m"], t["h"], t["hw"], t["k"]) == (1, 1, 1, 1)


def test_substitute_keeper_is_found_by_his_saves():
    t = run(ev(A, 14, "Save"), ev(A, 14, "Pass", ex=20), ev(A, 11, "Pass", ex=30))
    assert t["d"] == 1


def test_fotmob_only_match_is_left_out():
    assert K.read_match({"_sources": ["fotmob"], "events": [1]}) is None
