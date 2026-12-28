"""The limits of a scraping run (tools/sync_all.py): the daily WhoScored cap, the pause after a block, the
time budget and an interrupted build. No network and no browser: a fake pipeline stands in for each league.
Run:  py -m pytest tests/test_sync_limits.py"""
import datetime
import json
import os
import sys
import textwrap
import time

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import sync_all as S  # noqa: E402

FAKE = textwrap.dedent("""
    import json, os, time
    e = os.environ; here = os.path.dirname(os.path.abspath(__file__))
    cfg = json.load(open(os.path.join(here, "cfg.json")))
    open(os.path.join(here, "calls.txt"), "a").write(json.dumps({k: v for k, v in e.items() if k.startswith("RSOCCER_")}) + "\\n")
    time.sleep(cfg.get("sleep", 0))
    fm = e.get("RSOCCER_FOTMOB_ONLY") == "1"
    d = os.path.join(here, "matches", "2026-27")
    ids = [i for i in cfg["ids"] if not os.path.exists(os.path.join(d, f"{i}.json"))]
    ids = ids[:int(e["RSOCCER_MAX_MATCHES"])] if "RSOCCER_MAX_MATCHES" in e else ids
    for i in ids:
        src = ["fotmob"] if fm or cfg.get("blocked") else ["fotmob", "whoscored"]
        json.dump({"events": [1], "_sources": src}, open(os.path.join(d, f"{i}.json"), "w"))
    if ids:
        json.dump({"asked": 0 if fm else len(ids), "ok": len(ids), "failed": 0, "blocked": bool(cfg.get("blocked")) and not fm},
                  open(e["RSOCCER_REPORT"], "w"))
""")


@pytest.fixture
def world(tmp_path, monkeypatch):
    def league(key, n, **cfg):
        pkg = tmp_path / f"X{key}" / key
        (pkg / "matches" / "2026-27").mkdir(parents=True)
        (pkg / "schedules").mkdir()
        (tmp_path / f"X{key}" / "dash").mkdir()
        ids = [f"{key}{i}" for i in range(n)]
        ko = (S.now_utc() - datetime.timedelta(days=1)).isoformat()
        (pkg / "schedules" / "SCHEDULE_2026-27.json").write_text(json.dumps(
            {"matches": [{"fotmob_id": i, "finished": True, "kickoff_utc": ko, "home": "A", "away": "B"} for i in ids]}))
        (pkg / "weekly_update.py").write_text(FAKE)
        (pkg / "cfg.json").write_text(json.dumps({"ids": ids, **cfg}))
        lgs.append({"key": key, "source": str(tmp_path / f"X{key}" / "dash")})
        return pkg

    lgs, published = [], []
    monkeypatch.setattr(S, "ROOT", str(tmp_path))
    monkeypatch.setattr(S, "STATE_DIR", str(tmp_path))
    monkeypatch.setattr(S, "LOCK_DIR", str(tmp_path))
    monkeypatch.setattr(S, "STATE_FILE", str(tmp_path / "state.json"))
    monkeypatch.setattr(S, "LOG_FILE", str(tmp_path / "log.txt"))
    monkeypatch.setattr(S, "WS_BLOCK_FILE", str(tmp_path / "none.json"))
    monkeypatch.setattr(S, "leagues", lambda: lgs)
    monkeypatch.setattr(S, "backup", lambda: 0)
    monkeypatch.setattr(S, "publish", lambda push, notes: published.append(notes) or True)

    class W:
        add, pub = staticmethod(league), published

        @staticmethod
        def run(*args):
            monkeypatch.setattr(sys, "argv", ["sync_all.py", *(args or ["--auto"])])
            S.main()

        @staticmethod
        def calls(pkg):
            f = pkg / "calls.txt"
            return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []
    return W


def saved(pkg):
    return len(list((pkg / "matches" / "2026-27").glob("*.json")))


def test_daily_cap_is_shared_by_all_leagues(world):
    a, b, c = world.add("a", 30), world.add("b", 20), world.add("c", 5)
    world.run()
    assert (saved(a), saved(b), saved(c)) == (30, 10, 0)
    world.run()                                                # the same day: nothing more
    assert (saved(a), saved(b), saved(c)) == (30, 10, 0)
    st = S.load_state()
    st["_ws_day"]["date"] = "2000-01-01"                       # the next day
    S.save_state(st)
    world.run()
    assert (saved(a), saved(b), saved(c)) == (30, 20, 5)


def test_block_pauses_a_day_then_completes(world):
    a, b = world.add("a", 4, blocked=True), world.add("b", 3)
    world.run()
    assert world.calls(b)[-1].get("RSOCCER_FOTMOB_ONLY") == "1" and saved(b) == 3    # still on the site, from FotMob
    n = len(world.calls(a)) + len(world.calls(b))
    world.run()
    world.run("--catchup")
    assert len(world.calls(a)) + len(world.calls(b)) == n      # no more attempts while paused
    st = S.load_state()
    st["_ws_pause_until"] = (S.now_utc() - datetime.timedelta(minutes=1)).isoformat()
    for k in "ab":                                             # a day has passed
        st[k]["last_run"] = (S.now_utc() - S.WS_PAUSE).isoformat()
    S.save_state(st)
    assert S.decide(S.leagues()[0], st, S.now_utc())[0] == "run"
    world.run()
    assert "RSOCCER_FOTMOB_ONLY" not in world.calls(b)[-1]


def test_no_new_league_when_time_is_up(world, monkeypatch):
    a, b = world.add("a", 1, sleep=2), world.add("b", 1)
    monkeypatch.setattr(S, "START_BEFORE", 1)
    world.run()
    assert (saved(a), saved(b), len(world.pub)) == (1, 0, 1)   # what is done is published
    world.run()
    assert saved(b) == 1


def test_stuck_league_is_ended_and_run_publishes(world, monkeypatch):
    a = world.add("a", 1, sleep=300)
    monkeypatch.setattr(S, "LEAGUE_END", 0)
    monkeypatch.setattr(S, "max", lambda x, y: 2, raising=False)      # 2 s instead of the 60 s minimum
    t = time.time()
    world.run()
    assert time.time() - t < 60 and len(world.pub) == 1 and S.load_state()["a"]["rc"] == 124


def test_interrupted_build_is_run_again(world):
    a = world.add("a", 1)
    world.run()
    n = len(world.calls(a))
    world.run("--catchup")
    assert len(world.calls(a)) == n
    (a / "matches" / ".rebuild_pending").touch()
    world.run("--catchup")
    assert len(world.calls(a)) == n + 1


def test_half_written_match_is_due(world):
    a = world.add("a", 1)
    (a / "matches" / "2026-27" / "a0.json").write_text('{"events": [1, ')
    assert len(S.due_matches(S.leagues()[0], S.now_utc())[1]) == 1


def test_two_updates_never_run_at_once(world):
    a = world.add("a", 1)
    held = S.take_lock(S.UPDATE_LOCK)
    assert held
    assert S.take_lock(S.UPDATE_LOCK) is None
    world.run()                                                # another update holds the lock: this one leaves it alone
    assert saved(a) == 0
    held.close()
    world.run()
    assert saved(a) == 1
