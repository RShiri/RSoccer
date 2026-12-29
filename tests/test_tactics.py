# -*- coding: utf-8 -*-
"""The tactical analysis (tools/tactics.py, tools/club_report/say.py): the sentences' rules, run on a small made-up club."""
import importlib
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "club_report"))


def fact(v, rank=None, avg=1.0):
    f = {"v": v, "s": str(v), "label": "x"}
    if rank:
        f.update(rank=rank, rank_s=f"{rank}th", n=20, avg=avg, avg_s=str(avg))
    return f


@pytest.fixture
def say(tmp_path, monkeypatch):
    """say.py for a club that is average everywhere, except where the test says otherwise."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path)); monkeypatch.setenv("CR_KEY", "epl"); monkeypatch.setenv("CR_SEASON", "2026-27")
    for m in ("cfg", "say"):
        sys.modules.pop(m, None)
    cfg = importlib.import_module("cfg")
    monkeypatch.setattr(cfg, "RS", str(tmp_path))

    def make(ranks=None, sel=None, own=None, **values):
        cfg.set_club("Test Town")
        F = {k: fact(1.5, 10) for k in ("goals_pg xg_pg shots_pg box_entry_pg poss long_share gk_short_pct ppda passes_per_regain regain_high_pg high_regain_shot_pg cp5_pct def_height goalsA_pg xgA_pg "
             "shotsA_pg opp_box_entry_pg xg_per_shotA bigA_pg trans_xg_pg gk_prevented cha_corner cha_cross cha_through cha_counter chf_corner chf_counter f3_L f3_C f3_R").split()}
        F.update({k: fact(1) for k in ("mp gf hrg ga_error ga_fast ga_corner ga_sustained cp_fin af_L af_C af_R co_all_n co_all_shots co_all_xg co_all_goals loss_own_pct loss_fin_pct h_first_n h_first_xg h_first_xga "
                 "h_last_n h_last_xg h_last_xga v_H_xg v_H_xga v_A_xg v_A_xga").split()})
        F.update(league_n=fact(20), ga=fact(20), ga_quick=fact(1), ga_set=fact(1), last_date=fact("2026-12-28"))
        for k, r in (ranks or {}).items():
            F[k] = fact(1.5, r)
        F.update({k: fact(x) for k, x in values.items()})
        O = dict(results=[], own_half_recv=[], creators=[], shooters=[], high_regainers=[], keepers={}, players=[], shape=dict(nodes=[], links=[]), gameState_tp={}, formations=[], opp_long_rows=[], losses_to_shots=[], for_by_assist={}, tiers={})
        cfg.jwrite(os.path.join(cfg.WORK, "facts.json"), dict(facts=F, squad={}, goals=[])); cfg.jwrite(os.path.join(cfg.WORK, "out.json"), O)
        p = tmp_path / "pv" / "tactics" / "epl" / "2026-27"; p.mkdir(parents=True, exist_ok=True)
        (p / "test-town.js").write_text("window.LL_TAC_ONE=" + json.dumps({"sel": sel or {}}) + ";\n", encoding="utf-8")
        cfg.HAND = str(tmp_path / "own.json")
        cfg.jwrite(cfg.HAND, own or {})
        sys.modules.pop("say", None)
        return importlib.import_module("say")
    yield make
    for m in ("cfg", "say"):
        sys.modules.pop(m, None)


def test_text_in_both_languages_and_no_errors(say):
    m = say({"xg_pg": 1, "cp5_pct": 20})
    assert not m.ERR
    assert m.OUT["t"]["h1"][0][0] == "Test Town create a lot, but react slowly to a loss."
    assert all(len(p) == 2 and p[0] != p[1] for rows in m.OUT["t"].values() for p in rows)
    assert not any("{" in t for rows in m.OUT["t"].values() for p in rows for t in p)


def test_a_point_stays_while_its_rank_is_near(say):
    assert "xg_pg" not in say({"xg_pg": 6}).SEL["good"]                                   # 6th is not among the best
    assert "xg_pg" in say({"xg_pg": 6}, sel={"good": ["xg_pg"]}).SEL["good"]              # but a point already made stays
    assert "xg_pg" not in say({"xg_pg": 8}, sel={"good": ["xg_pg"]}).SEL["good"]          # until the club has clearly left it
    assert "cp5_pct" in say({"cp5_pct": 13}, sel={"bad": ["cp5_pct"]}).SEL["bad"]
    assert "cp5_pct" not in say({"cp5_pct": 12}, sel={"bad": ["cp5_pct"]}).SEL["bad"]


def test_same_data_gives_the_same_file(say):
    r = {"xg_pg": 2, "ppda": 3, "xgA_pg": 19, "cha_corner": 15}
    a = say(r); b = say(r, sel=json.loads(json.dumps(a.SEL)))
    assert a.OUT == b.OUT


def test_written_text_stays_until_its_rank_moves(say):
    own = {"ranks": {"fix": {"xg_pg": 3}}, "text": {"fix": [["Written, {xg_pg.rank}.", "כתוב, {xg_pg.rank}."]]}}
    m = say({"xg_pg": 7}, own=own, mp=38)
    assert m.OUT["t"]["fix"] == [["Written, 7th.", "כתוב, 7."]]                            # new number, same point
    assert say({"xg_pg": 8}, own=own).OUT["t"]["fix"][0][0] != "Written, 8th."


@pytest.mark.parametrize("pair,why", [
    (["They made 7 shots.", "בעיטות."], "a number typed by hand"),
    (["{nothing} here", "{nothing} כאן"], "no such fact"),
    (["{xg_pg} xG", "xG"], "the two languages use different facts"),
    (["The best attack in the league.", "ההתקפה."], "a league superlative without a rank"),
    (["They won two games.", "משחקים."], "a number in words")])
def test_check_refuses(say, pair, why):
    assert why in [e[1] for e in say().check({"fix": [pair]})]


def test_one_is_singular(say):
    m = say()
    assert m.fill("{mp} goals", False) == "1 goal" and m.fill("{mp} שערים", True) == "שער אחד"
    assert m.fill("ו־{mp} הפסדים", True) == "והפסד אחד"


def test_hebrew_goal_line():
    src = open(os.path.join(ROOT, "tools", "club_report", "goals.py"), encoding="utf-8").read()
    assert "note_he=line_he(" in src
