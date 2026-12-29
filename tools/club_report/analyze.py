"""The measures every club gets, and this club's ranks. Reads the pickles of load.py."""
from cfg import *  # noqa
import pickle, json, math, os, statistics as st
from collections import defaultdict, Counter

M = {}
for _c in (KEY, "ucl"):
    _p = os.path.join(CACHE, _c + "_" + SEASON + ".pkl")
    if os.path.exists(_p):
        M.update(pickle.load(open(_p, "rb"))["m"])
SHOTS = {"Goal", "SavedShot", "MissedShots", "ShotOnPost", "BlockedShot"}
CONTROL = {"Pass", "TakeOn", "BallRecovery", "KeeperPickup", "Claim", "BallTouch", "Goal", "SavedShot", "MissedShots",
           "ShotOnPost", "Interception", "Dispossessed", "Error", "Smother", "KeeperSweeper", "ShieldBallOpp"}
RESTART = ("CornerTaken", "FreekickTaken", "ThrowIn", "GoalKick", "KickOff")
DEFACT = {"Tackle", "Interception", "Challenge", "BlockedPass"}


def is_og(e):
    return e["t"] == "Goal" and (e["og"] or "OwnGoal" in e["q"])


def is_shot(e):
    return e["t"] in SHOTS and not is_og(e)


def tsec(e):
    return (e["min"] or 0) * 60 + (e["sec"] or 0)


def lane(y):
    # y is in the attacking team's frame: y<33.3 = its right
    return "R" if y < 33.3 else ("L" if y > 66.7 else "C")


def zone(x, y):
    if x >= 94.2 and 36.8 <= y <= 63.2:
        return "six"
    if x >= 83 and 21.1 <= y <= 78.9:
        return "boxC" if 36.8 <= y <= 63.2 else "boxW"
    return "out"


def shot_sit(e):
    q = e["q"]
    if "Penalty" in q: return "pen"
    if "FastBreak" in q: return "fast"
    if "FromCorner" in q: return "corner"
    if "DirectFreekick" in q: return "dfk"
    if "SetPiece" in q or "ThrowinSetPiece" in q: return "setpiece"
    return "open"


def restart_of(e):
    for r in RESTART:
        if r in e["q"]:
            return r
    return None


# ---------------------------------------------------------------- per match prep
def prep(m):
    ids = {"home": m["home"]["id"], "away": m["away"]["id"]}
    name = {m["home"]["id"]: m["home"]["name"], m["away"]["id"]: m["away"]["name"]}
    side_of = {v: k for k, v in ids.items()}
    ev = [e for e in m["ev"] if e["per"] in (1, 2, 3, 4) and e["team"] in side_of]
    # model xG from the built match file, joined on side + minute + second
    det = m.get("det") or {}
    dshots = det.get("shots") or []
    pool = defaultdict(list)
    for s in dshots:
        pool[(s["team"], s["min"])].append(s)
    for e in ev:
        if is_shot(e):
            side = side_of[e["team"]]
            best, bd = None, 1e9
            for mm in (e["min"], e["min"] - 1, e["min"] + 1):
                for s in pool.get((side, mm), []):
                    d = abs((s["min"] * 60 + s["sec"]) - tsec(e)) + abs(s["x"] - e["x"]) + abs(s["y"] - e["y"])
                    if d < bd:
                        best, bd = s, d
            if best is not None and bd < 30:
                e["xg"] = best.get("xg") or 0.0
                e["xgot"] = best.get("xgot_model")
                e["big"] = best.get("big")
                e["body"] = best.get("body")
                pool[(side, best["min"])].remove(best)
            else:
                e["xg"] = 0.76 if "Penalty" in e["q"] else 0.05
                e["xgot"] = None
                e["big"] = "BigChance" in e["q"]
                e["nojoin"] = True
    # score state before each event
    sc = {m["home"]["id"]: 0, m["away"]["id"]: 0}
    for e in ev:
        e["gs"] = dict(sc)
        if e["t"] == "Goal":
            if is_og(e):
                other = ids["away"] if e["team"] == ids["home"] else ids["home"]
                sc[other] += 1
            else:
                sc[e["team"]] += 1
    # receiver = next event by the same team, if the pass was completed
    for i, e in enumerate(ev):
        if e["t"] == "Pass" and e["ok"] == 1:
            for f in ev[i + 1:i + 6]:
                if f["team"] == e["team"] and f["pid"] and f["t"] in CONTROL | {"Foul", "Aerial"}:
                    e["recv"] = f["pid"]
                    break
    # possession chains
    chains, cur = [], None
    for i, e in enumerate(ev):
        if e["t"] not in CONTROL:
            if cur is not None:
                cur["all"].append(e)
            continue
        if cur is None or e["team"] != cur["team"] or e["per"] != cur["per"]:
            cur = dict(team=e["team"], per=e["per"], ev=[], all=[], start=e, t0=tsec(e))
            chains.append(cur)
        cur["ev"].append(e)
        cur["all"].append(e)
    for c in chains:
        c["t1"] = tsec(c["ev"][-1])
        c["restart"] = restart_of(c["start"])
        c["shots"] = [e for e in c["all"] if is_shot(e) and e["team"] == c["team"]]
    m["_ev"], m["_chains"], m["_ids"], m["_name"], m["_side"] = ev, chains, ids, name, side_of
    return m


import unicodedata
ALIAS = {"Deportivo Alaves": "Alaves"}          # written both ways within one season
def fold(n):
    n = ascii_name(n)
    return ALIAS.get(n, n)
for m in M.values():
    for s_ in ("home", "away"):
        m[s_]["name"] = fold(m[s_]["name"])
LL = {k: prep(m) for k, m in M.items() if k[0] == KEY}
UCL = {k: prep(m) for k, m in M.items() if k[0] == "ucl"}
for k, m in list(LL.items()):
    if not m["_ev"]:
        del LL[k]

# ---------------------------------------------------------------- standings (for opponent tiers)
table = defaultdict(lambda: dict(p=0, gf=0, ga=0, mp=0))
for m in LL.values():
    h, a = m["home"], m["away"]
    for t, o in ((h, a), (a, h)):
        r = table[t["name"]]
        r["mp"] += 1; r["gf"] += t["score"]; r["ga"] += o["score"]
        r["p"] += 3 if t["score"] > o["score"] else (1 if t["score"] == o["score"] else 0)
order = sorted(table, key=lambda n: (-table[n]["p"], -(table[n]["gf"] - table[n]["ga"]), -table[n]["gf"]))
POS = {n: i + 1 for i, n in enumerate(order)}


THIRD = round(len(order) / 3)
MEMO = {}          # what a step works out for every club, kept for the next club


def tier(opp):
    p = POS.get(opp, 99)
    return "top" if p <= THIRD else ("mid" if p <= 2 * THIRD else "low")


# ---------------------------------------------------------------- team metrics (any club, any set of matches)
def team_matches(club, src):
    return [m for m in src.values() if club in (m["home"]["name"], m["away"]["name"])]


def flip(y):
    return 100 - y


def team_metrics(club, src, detail=False):
    ms = team_matches(club, src)
    R = defaultdict(float)
    L = defaultdict(list)  # lists for detail
    R["mp"] = len(ms)
    for m in ms:
        me = m["home"]["id"] if m["home"]["name"] == club else m["away"]["id"]
        opp_id = m["away"]["id"] if me == m["home"]["id"] else m["home"]["id"]
        opp = m["_name"][opp_id]
        ev, ch = m["_ev"], m["_chains"]
        mid = m["id"]
        # --- passes
        for e in ev:
            if e["t"] != "Pass" or e["x"] is None:
                continue
            q = e["q"]
            setp = restart_of(e)
            if e["team"] == me:
                if not setp and "Cross" not in q:
                    R["op_pass"] += 1
                    if "Longball" in q:
                        R["op_long"] += 1
                if "GoalKick" in q:
                    R["gk"] += 1
                    if float(q.get("Length", 0)) < 32:
                        R["gk_short"] += 1
                if not setp and e["ok"] == 1 and e["ex"] is not None:
                    if e["x"] < 66.7 <= e["ex"]:
                        R["f3_" + lane(e["ey"])] += 1
                    if e["ex"] >= 83 and 21.1 <= e["ey"] <= 78.9 and not (e["x"] >= 83 and 21.1 <= e["y"] <= 78.9):
                        R["box_entry"] += 1
                    if e["x"] < 33.3 <= e["ex"]:
                        R["b1_" + lane(e["ey"])] += 1
                if detail and not setp:
                    L["passes"].append(dict(m=mid, x=e["x"], y=e["y"], ex=e["ex"], ey=e["ey"], ok=e["ok"], pid=e["pid"],
                                            long="Longball" in q, cross="Cross" in q, through="Throughball" in q,
                                            recv=e.get("recv"), min=e["min"], t=tsec(e)))
            else:
                if not setp:
                    R["opp_op_pass"] += 1
                    if e["x"] < 60:
                        R["opp_pass_own60"] += 1
                    if "Longball" in q:
                        R["opp_long"] += 1
                        if e["ex"] is not None and e["ex"] >= 66.7:
                            ln = lane(e["ey"])
                            R["oppL_" + ln] += 1
                            R["oppL_ok_" + ln] += e["ok"] == 1
                    if "Cross" in q:
                        R["opp_cross_" + lane(e["y"])] += 1
                        R["opp_cross_ok_" + lane(e["y"])] += e["ok"] == 1
                    if e["ok"] == 1 and e["ex"] is not None and e["ex"] >= 83 and 21.1 <= e["ey"] <= 78.9 and not (e["x"] >= 83 and 21.1 <= e["y"] <= 78.9):
                        R["opp_box_entry"] += 1
                        R["opp_box_entry_" + lane(e["y"])] += 1
                if detail and "Longball" in q and not setp:
                    L["opp_long"].append(dict(m=mid, opp=opp, x=e["x"], y=e["y"], ex=e["ex"], ey=e["ey"], ok=e["ok"], min=e["min"], t=tsec(e)))
        # --- defensive actions / PPDA
        for e in ev:
            if e["team"] == me and e["x"] is not None:
                if (e["t"] in DEFACT and not (e["t"] == "BlockedPass")) or (e["t"] == "Foul" and e["ok"] == 0):
                    if e["x"] > 40:
                        R["def_high"] += 1
                    R["def_all"] += 1
                    R["def_x_sum"] += e["x"]
                if e["t"] == "OffsideProvoked":
                    R["offside_prov"] += 1
        # --- chains: regains, losses, counter-press, transitions
        for i, c in enumerate(ch):
            prev = ch[i - 1] if i else None
            if c["team"] == me:
                R["chains"] += 1
                if prev and prev["team"] != me and not c["restart"] and c["per"] == prev["per"]:
                    s = c["start"]
                    R["regain"] += 1
                    if s["x"] >= 60:
                        R["regain_high"] += 1
                    R["regain_x_sum"] += s["x"]
                    # shot within 10 s of a high regain, in the same possession
                    if s["x"] >= 60 and any(tsec(sh) - c["t0"] <= 10 for sh in c["shots"]):
                        R["high_regain_shot"] += 1
                    if detail:
                        L["regains"].append(dict(m=mid, opp=opp, x=s["x"], y=s["y"], t=s["t"], min=s["min"], pid=s["pid"],
                                                 shot=bool(c["shots"]), xg=sum(sh["xg"] for sh in c["shots"]),
                                                 shot10=any(tsec(sh) - c["t0"] <= 10 for sh in c["shots"]),
                                                 goal=any(sh["t"] == "Goal" for sh in c["shots"])))
                for sh in c["shots"]:
                    R["shots"] += 1
                    R["xg"] += sh["xg"]
                    R["goals"] += sh["t"] == "Goal"
                    if detail:
                        L["shots"].append(shot_row(m, sh, c, me, opp, prev))
            else:
                # opponent chain
                if prev and prev["team"] == me and c["per"] == prev["per"] and not c["restart"]:
                    last = prev["ev"][-1]
                    R["loss_open"] += 1
                    nxt = ch[i + 1] if i + 1 < len(ch) else None
                    rec5 = nxt is not None and nxt["team"] == me and nxt["t0"] - c["t0"] <= 5 and nxt["per"] == c["per"]
                    R["cp5"] += rec5
                    sh15 = [sh for sh in c["shots"] if tsec(sh) - c["t0"] <= 15]
                    if sh15:
                        R["trans_shot"] += 1
                        R["trans_xg"] += sum(s["xg"] for s in sh15)
                        R["trans_goal"] += sum(s["t"] == "Goal" for s in sh15)
                    if last["x"] is not None:
                        if last["x"] < 50:
                            R["loss_own_half"] += 1
                        if detail:
                            L["losses"].append(dict(m=mid, opp=opp, x=last["x"], y=last["y"], t=last["t"], pid=last["pid"], min=last["min"],
                                                    rec5=rec5, shot=bool(sh15), xg=sum(s["xg"] for s in sh15),
                                                    goal=any(s["t"] == "Goal" for s in sh15)))
                for sh in c["shots"]:
                    R["shotsA"] += 1
                    R["xgA"] += sh["xg"]
                    R["goalsA"] += sh["t"] == "Goal"
                    R["bigA"] += bool(sh.get("big"))
                    if sh.get("xgot") is not None and not "Penalty" in sh["q"]:
                        R["xgotA"] += sh["xgot"]
                        R["sotA_goals"] += sh["t"] == "Goal"
                    if detail:
                        L["shotsA"].append(shot_row(m, sh, c, opp_id, opp, prev, against=True))
        # own goals for/against
        for e in ev:
            if is_og(e):
                if e["team"] == me:
                    R["og_against"] += 1
                else:
                    R["og_for"] += 1
        fm = m.get("fm") or {}
        if fm.get("possession"):
            side = "home" if me == m["home"]["id"] else "away"
            R["poss_sum"] += fm["possession"][side]; R["poss_n"] += 1
    mp = max(R["mp"], 1)
    out = dict(R)
    out["ppda"] = R["opp_pass_own60"] / max(R["def_high"], 1)
    out["long_share"] = 100 * R["op_long"] / max(R["op_pass"], 1)
    out["gk_short_pct"] = 100 * R["gk_short"] / max(R["gk"], 1)
    out["passes_per_regain"] = R["opp_op_pass"] / max(R["regain"], 1)
    out["regain_x"] = R["regain_x_sum"] / max(R["regain"], 1)
    out["cp5_pct"] = 100 * R["cp5"] / max(R["loss_open"], 1)
    out["trans_shot_pct"] = 100 * R["trans_shot"] / max(R["loss_open"], 1)
    out["def_height"] = R["def_x_sum"] / max(R["def_all"], 1)
    out["gk_prevented"] = R["xgotA"] - R["sotA_goals"]
    for k in ("xg", "xgA", "shots", "shotsA", "regain_high", "high_regain_shot", "trans_shot", "trans_xg", "bigA",
              "opp_box_entry", "box_entry", "offside_prov", "loss_open", "regain", "goals", "goalsA"):
        out[k + "_pg"] = R[k] / mp
    out["poss"] = R["poss_sum"] / max(R["poss_n"], 1)
    out["xg_per_shotA"] = R["xgA"] / max(R["shotsA"], 1)
    for ln in "LCR":
        out["oppL_pg_" + ln] = R["oppL_" + ln] / mp
        out["oppL_okpct_" + ln] = 100 * R["oppL_ok_" + ln] / max(R["oppL_" + ln], 1)
    if detail:
        out["_L"] = L
    return out


def shot_row(m, sh, c, team_id, opp, prev, against=False):
    q = sh["q"]
    # assist / preceding pass inside the same possession
    idx = c["all"].index(sh)
    pas = None
    for f in reversed(c["all"][:idx]):
        if f["t"] == "Pass" and f["team"] == sh["team"]:
            if tsec(sh) - tsec(f) <= 8 and f["ok"] == 1:
                pas = f
            break
    a = "none"
    if pas is not None:
        pq = pas["q"]
        if restart_of(pas) in ("CornerTaken", "FreekickTaken", "ThrowIn"):
            a = "setpiece"
        elif "Cross" in pq:
            a = "cross"
        elif "Throughball" in pq:
            a = "through"
        elif pas["x"] >= 83 and (pas["y"] < 36.8 or pas["y"] > 63.2) and pas["ex"] is not None and pas["ex"] < pas["x"] - 1 and 30 <= pas["ey"] <= 70:
            a = "cutback"
        elif "Longball" in pq:
            a = "long"
        else:
            a = "short"
    origin = "set" if c["restart"] in ("CornerTaken", "FreekickTaken", "ThrowIn") else (
        "regain" if (prev is not None and not c["restart"]) else ("restart" if c["restart"] else "other"))
    gs = sh["gs"]
    me, ot = team_id, [t for t in gs if t != team_id][0]
    diff = gs[me] - gs[ot]
    return dict(m=m["id"], opp=opp, min=sh["min"], sec=sh["sec"], x=sh["x"], y=sh["y"], xg=sh["xg"], xgot=sh.get("xgot"),
                goal=sh["t"] == "Goal", ot=sh["t"] in ("Goal",) or (sh["t"] == "SavedShot" and "Blocked" not in q),
                sit=shot_sit(sh), zone=zone(sh["x"], sh["y"]), head="Head" in q, big=bool(sh.get("big")),
                assist=a, pas_pid=pas["pid"] if pas else None, pas_x=pas["x"] if pas else None, pas_y=pas["y"] if pas else None,
                pid=sh["pid"], state="lead" if diff > 0 else ("trail" if diff < 0 else "level"),
                chain_len=len(c["ev"]), chain_dur=tsec(sh) - c["t0"], origin=origin,
                chain_x0=c["start"]["x"], chain_y0=c["start"]["y"], restart=c["restart"],
                pen="Penalty" in q, home=m["home"]["name"], away=m["away"]["name"], date=m["meta"]["date"])


# ---------------------------------------------------------------- run
clubs = sorted(table)
league = {c: team_metrics(c, LL) for c in clubs}
