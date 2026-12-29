"""One club inside its league: its detail, its ranks. analyze.py (all clubs) is loaded once per league, this once per club."""
from analyze import *  # noqa
from cfg import *  # noqa

BAR = fold(CLUB)
B = team_metrics(BAR, LL, detail=True)
BU = team_metrics(BAR, UCL, detail=True)


def rank(key, hi=True):
    vals = sorted(((league[c][key], c) for c in clubs), reverse=hi)
    r = [c for _, c in vals].index(BAR) + 1
    avg = st.mean(league[c][key] for c in clubs)
    return dict(v=league[BAR][key], rank=r, avg=avg, best=vals[0][1], bestv=vals[0][0])


league_n = len(clubs)
KEYS = {  # key: higher is better for Barcelona's rank (1 = most)
    "xg_pg": True, "xgA_pg": False, "shots_pg": True, "shotsA_pg": False, "poss": True, "ppda": False, "long_share": False,
    "gk_short_pct": True, "passes_per_regain": False, "regain_x": True, "regain_high_pg": True, "high_regain_shot_pg": True,
    "cp5_pct": True, "trans_shot_pg": False, "trans_xg_pg": False, "trans_shot_pct": False, "bigA_pg": False, "xg_per_shotA": False,
    "opp_box_entry_pg": False, "box_entry_pg": True, "offside_prov_pg": True, "def_height": True, "gk_prevented": True,
    "loss_open_pg": False, "goals_pg": True, "goalsA_pg": False, "oppL_pg_R": False, "oppL_pg_L": False, "oppL_pg_C": False,
}
ranks = {k: rank(k, hi) for k, hi in KEYS.items()}
BID = next((m["home"]["id"] if m["home"]["name"] == BAR else m["away"]["id"]) for m in LL.values() if BAR in (m["home"]["name"], m["away"]["name"]))
