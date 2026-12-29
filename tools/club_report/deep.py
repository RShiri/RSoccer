"""Phase-by-phase detail for the Barcelona report. Writes out.json (everything the page shows)."""
import io, contextlib, json, os, statistics as st
from collections import defaultdict, Counter

with contextlib.redirect_stdout(io.StringIO()):
    from club import *  # noqa  (LL, UCL, league, B, BU, ranks, POS, table, helpers)

OUT = {}
L = B["_L"]
BM = team_matches(BAR, LL)
BM.sort(key=lambda m: m["meta"]["date"])
NAMES = {}
for m in list(LL.values()) + list(UCL.values()):
    for pid, p in m["players"].items():
        NAMES[int(pid)] = p["name"]


def nm(pid):
    return fold(NAMES.get(pid, "?")) if pid else "?"


def team_row(d):
    return next(v for k, v in d.items() if fold(k) == BAR)


def r2(x, n=2):
    return round(x, n) if isinstance(x, float) else x


def jsload(path):
    t = open(path, encoding="utf-8").read()
    i = t.index("={", t.rindex("window.")) + 1 if "={" in t else t.index("{")
    return json.loads(t[i:].rstrip().rstrip(";"), strict=False)


# ================================================================ 0. results
res = []
for m in BM:
    home = m["home"]["id"] == BID
    me, op = (m["home"], m["away"]) if home else (m["away"], m["home"])
    sh = [s for s in L["shots"] if s["m"] == m["id"]]
    sa = [s for s in L["shotsA"] if s["m"] == m["id"]]
    res.append(dict(id=m["id"], date=m["meta"]["date"], md=m["meta"].get("matchday"), opp=op["name"], ha="H" if home else "A",
                    gf=me["score"], ga=op["score"], xg=r2(sum(s["xg"] for s in sh)), xga=r2(sum(s["xg"] for s in sa)),
                    shots=len(sh), shotsA=len(sa), tier=tier(op["name"]), pos=POS.get(op["name"])))
OUT["results"] = res
OUT["me"] = BAR
OUT["table"] = [dict(club=c, pos=POS[c], **table[c]) for c in order]

# ================================================================ 1. ranks (league)
OUT["ranks"] = {k: {kk: (r2(vv, 3) if isinstance(vv, float) else vv) for kk, vv in v.items()} for k, v in ranks.items()}

# ================================================================ 2. build-up
lanes = {}
for k in ("b1_", "f3_"):
    tot = sum(league[BAR][k + l] for l in "LCR") if any(k + l in league[BAR] for l in "LCR") else 1
    lg = {l: st.mean(league[c].get(k + l, 0) / max(sum(league[c].get(k + x, 0) for x in "LCR"), 1) for c in clubs) for l in "LCR"}
    lanes[k] = {l: dict(n=league[BAR].get(k + l, 0), pct=100 * league[BAR].get(k + l, 0) / tot, lg=100 * lg[l]) for l in "LCR"}
OUT["lanes"] = lanes

# own-half receptions and what happens next
evs = {m["id"]: m["_ev"] for m in BM}
rec = defaultdict(lambda: dict(n=0, lost=0, fwd=0, mins=0))
for m in BM:
    ev = m["_ev"]
    for i, e in enumerate(ev):
        if e["team"] != BID or e["t"] != "Pass" or e["ok"] != 1 or restart_of(e) or not e.get("recv") or e["ex"] is None:
            continue
        if e["ex"] >= 50:
            continue
        r = rec[e["recv"]]
        r["n"] += 1
        # his next action within 5 s
        for f in ev[i + 1:i + 8]:
            if tsec(f) - tsec(e) > 6:
                break
            if f["pid"] == e["recv"] and f["team"] == BID and f["t"] in ("Pass", "TakeOn", "Dispossessed", "BallTouch"):
                if f["ok"] == 0 or f["t"] == "Dispossessed":
                    r["lost"] += 1
                elif f["t"] == "Pass" and f["ex"] is not None and f["ex"] - f["x"] >= 10:
                    r["fwd"] += 1
                break
            if f["team"] != BID and f["t"] == "Tackle" and f["ok"] == 1:
                r["lost"] += 1
                break
recv = sorted(([nm(p), v["n"], v["lost"], v["fwd"]] for p, v in rec.items() if v["n"] >= 60), key=lambda r: -r[1])
OUT["own_half_recv"] = [dict(name=n, n=a, lost=b, lost_pct=round(100 * b / a, 1), fwd_pct=round(100 * c / a, 1)) for n, a, b, c in recv[:12]]

# average positions in possession and pass links (starts only, open play)
pos = defaultdict(lambda: [0, 0.0, 0.0])
links = Counter()
start_count = Counter()
for m in BM:
    starters = {int(pid) for pid, p in m["players"].items() if p["start"] and p["side"] == ("home" if m["home"]["id"] == BID else "away")}
    for p in starters:
        start_count[p] += 1
    for e in m["_ev"]:
        if e["team"] == BID and e["t"] == "Pass" and not restart_of(e) and e["pid"] in starters and e["x"] is not None:
            a = pos[e["pid"]]; a[0] += 1; a[1] += e["x"]; a[2] += e["y"]
            if e["ok"] == 1 and e.get("recv") in starters:
                links[(e["pid"], e["recv"])] += 1
core = [p for p, n in start_count.most_common() if n >= 6][:14]
OUT["shape"] = dict(nodes=[dict(name=nm(p), starts=start_count[p], n=pos[p][0], x=round(pos[p][1] / pos[p][0], 1),
                                y=round(pos[p][2] / pos[p][0], 1)) for p in core if pos[p][0]],
                    links=[dict(a=nm(a), b=nm(b), n=n) for (a, b), n in links.most_common(40) if a in core and b in core])
tp = team_row(jsload(os.path.join(RS, KEY, "team_pages", SEASON + ".js"))["teams"])
OUT["formations"] = tp["formations"]
OUT["gameState_tp"] = tp["gameState"]

# goal kicks
gk = Counter()
for m in BM:
    for e in m["_ev"]:
        if e["team"] == BID and e["t"] == "Pass" and "GoalKick" in e["q"]:
            ln = float(e["q"].get("Length", 0))
            gk["short" if ln < 32 else "long"] += 1
            if ln < 32:
                gk["short_" + ("L" if e["ey"] > 50 else "R")] += 1
OUT["goal_kicks"] = dict(gk)

# ================================================================ 3. pressing and regains
grid = [[0] * 4 for _ in range(6)]
for r in L["regains"]:
    gx = min(int(r["x"] / (100 / 6)), 5); gy = min(int(r["y"] / 25), 3)
    grid[gx][gy] += 1
OUT["regain_grid"] = grid
OUT["regain_types"] = Counter(r["t"] for r in L["regains"])
reg_goals = [r for r in L["regains"] if r["goal"] and r["x"] >= 60]
OUT["high_regain_goals"] = [dict(opp=r["opp"], min=r["min"], who=nm(r["pid"]), x=r["x"], y=r["y"]) for r in reg_goals]
regainers = Counter(nm(r["pid"]) for r in L["regains"] if r["x"] >= 60)
OUT["high_regainers"] = regainers.most_common(8)
# per match PPDA trend
trend = []
for m in BM:
    one = {m["_key"] if "_key" in m else (KEY, m["id"]): m}
    t = team_metrics(BAR, {(KEY, m["id"]): m})
    trend.append(dict(id=m["id"], date=m["meta"]["date"], opp=[r["opp"] for r in res if r["id"] == m["id"]][0],
                      ppda=r2(t["ppda"]), xg=r2(t["xg"]), xga=r2(t["xgA"]), poss=t["poss"], cp5=r2(t["cp5_pct"], 1),
                      regain_x=r2(t["regain_x"], 1), trans_xg=r2(t.get("trans_xg", 0.0))))
OUT["trend"] = trend

# ================================================================ 4. chance creation
S = [s for s in L["shots"]]
def agg(rows, key):
    d = defaultdict(lambda: [0, 0.0, 0])
    for s in rows:
        a = d[s[key]]; a[0] += 1; a[1] += s["xg"]; a[2] += s["goal"]
    return {k: dict(n=v[0], xg=round(v[1], 2), g=v[2]) for k, v in d.items()}
OUT["for_by_sit"] = agg(S, "sit")
OUT["for_by_zone"] = agg(S, "zone")
OUT["for_by_assist"] = agg([s for s in S if not s["pen"]], "assist")
OUT["for_by_origin"] = agg(S, "origin")
OUT["for_by_state"] = agg(S, "state")
OUT["shots_for"] = [dict(x=s["x"], y=s["y"], xg=round(s["xg"], 3), g=int(s["goal"]), sit=s["sit"], head=int(s["head"]),
                         who=nm(s["pid"]), opp=s["opp"], min=s["min"]) for s in S]
# creators: xA (xG of the shot after his pass) and assist flank
cr = defaultdict(lambda: [0, 0.0, 0])
flank = Counter(); flank_xg = Counter()
for s in S:
    if s["pas_pid"] and not s["pen"]:
        a = cr[nm(s["pas_pid"])]; a[0] += 1; a[1] += s["xg"]; a[2] += s["goal"]
        if s["assist"] != "setpiece" and s["pas_y"] is not None:
            flank[lane(s["pas_y"])] += 1; flank_xg[lane(s["pas_y"])] += s["xg"]
OUT["creators"] = sorted(([k, v[0], round(v[1], 2), v[2]] for k, v in cr.items()), key=lambda r: -r[2])[:10]
OUT["assist_flank"] = {k: dict(n=flank[k], xg=round(flank_xg[k], 2)) for k in "LCR"}
sh_by = defaultdict(lambda: [0, 0.0, 0, 0])
for s in S:
    a = sh_by[nm(s["pid"])]; a[0] += 1; a[1] += s["xg"]; a[2] += s["goal"]; a[3] += s["pen"]
OUT["shooters"] = sorted(([k, v[0], round(v[1], 2), v[2], v[3]] for k, v in sh_by.items()), key=lambda r: -r[2])[:10]

# ================================================================ 5. set pieces (corners and free kicks), from the raw events
def corner_zone(ex, ey):
    # attacking frame, goal at x=100, y 45.2-54.8 posts; near post depends on corner side
    if ex is None:
        return "?"
    if ex < 83:
        return "short/edge"
    if ey < 36.8:
        return "R side box"
    if ey > 63.2:
        return "L side box"
    if ex >= 94.2:
        return "six-yard"
    return "penalty spot"

corners = []
for m in BM:
    ev = m["_ev"]
    for i, e in enumerate(ev):
        if e["team"] != BID or e["t"] != "Pass" or "CornerTaken" not in e["q"]:
            continue
        side = "R" if e["y"] < 50 else "L"
        q = e["q"]
        swing = "in" if "Inswinger" in q else ("out" if "Outswinger" in q else ("straight" if "Straight" in q else "?"))
        short = float(q.get("Length", 99)) < 20
        # near/far post relative to corner side
        z = corner_zone(e["ex"], e["ey"])
        if z == "six-yard" or z == "penalty spot":
            near = (e["ey"] < 50) == (side == "R")
            z = z + (" (near half)" if near else " (far half)")
        # first contact + outcome in the next 12 s
        first = None; shot = None; goal = None
        for f in ev[i + 1:i + 25]:
            if tsec(f) - tsec(e) > 12 or f["per"] != e["per"]:
                break
            if first is None and f["pid"] and f["t"] in ("Pass", "Aerial", "Clearance", "SavedShot", "MissedShots", "Goal", "ShotOnPost", "BallTouch", "Claim", "Punch", "KeeperPickup", "Interception"):
                first = (f["team"] == BID, nm(f["pid"]), f["t"])
            if f["team"] == BID and is_shot(f):
                shot = shot or f
                if f["t"] == "Goal":
                    goal = f
                    break
        corners.append(dict(m=m["id"], opp=[r["opp"] for r in res if r["id"] == m["id"]][0], min=e["min"], taker=nm(e["pid"]), side=side,
                            swing=swing, short=short, zone=z, ex=e["ex"], ey=e["ey"],
                            first_ours=first[0] if first else None, first=first[1] if first else None,
                            shot=bool(shot), xg=round(shot.get("xg", 0), 3) if shot else 0,
                            goal=bool(goal), scorer=nm(goal["pid"]) if goal else None, head=bool(goal and "Head" in goal["q"])))
OUT["corners"] = corners
cs = Counter((c["taker"], c["side"], c["swing"]) for c in corners)
OUT["corner_takers"] = [[k[0], k[1], k[2], n] for k, n in cs.most_common(8)]
OUT["corner_zones"] = {z: dict(n=sum(1 for c in corners if c["zone"] == z), first=sum(1 for c in corners if c["zone"] == z and c["first_ours"]),
                               shots=sum(1 for c in corners if c["zone"] == z and c["shot"]), goals=sum(1 for c in corners if c["zone"] == z and c["goal"]))
                       for z in sorted(set(c["zone"] for c in corners))}
OUT["corner_goals"] = [c for c in corners if c["goal"]]
# every set-piece goal (corner, free kick, throw) for and against, with sequence
def sp_goals(rows):
    return [dict(opp=s["opp"], min=s["min"], who=nm(s["pid"]), sit=s["sit"], restart=s["restart"], head=s["head"], xg=round(s["xg"], 2),
                 pas=nm(s["pas_pid"]) if s["pas_pid"] else None, x=s["x"], y=s["y"], date=s["date"])
            for s in rows if s["goal"] and (s["restart"] in ("CornerTaken", "FreekickTaken", "ThrowIn") or s["sit"] in ("corner", "setpiece", "dfk"))]
OUT["sp_goals_for"] = sp_goals(S)
OUT["sp_goals_against"] = sp_goals(L["shotsA"])

# ================================================================ 6. defending
SA = L["shotsA"]
OUT["against_by_sit"] = agg(SA, "sit")
OUT["against_by_zone"] = agg(SA, "zone")
OUT["against_by_assist"] = agg([s for s in SA if not s["pen"]], "assist")
OUT["against_by_origin"] = agg(SA, "origin")
OUT["shots_against"] = [dict(x=s["x"], y=s["y"], xg=round(s["xg"], 3), g=int(s["goal"]), pen=int(s["pen"]), sit=s["sit"], head=int(s["head"]),
                             who=nm(s["pid"]), opp=s["opp"], min=s["min"], origin=s["origin"], assist=s["assist"],
                             chain_dur=s["chain_dur"], x0=s["chain_x0"]) for s in SA]
# goals conceded: how each move started
gc = []
for s in SA:
    if not s["goal"]:
        continue
    gc.append(dict(opp=s["opp"], date=s["date"], min=s["min"], who=nm(s["pid"]), xg=round(s["xg"], 2), sit=s["sit"], zone=s["zone"],
                   assist=s["assist"], pas=nm(s["pas_pid"]) if s["pas_pid"] else None, origin=s["origin"], dur=s["chain_dur"],
                   passes=s["chain_len"], x0=s["chain_x0"], y0=s["chain_y0"], head=s["head"], state=s["state"], x=s["x"], y=s["y"],
                   pas_y=s["pas_y"], pas_x=s["pas_x"]))
OUT["goals_conceded"] = gc

# opponents' long balls into Barcelona's last third, by Barcelona's flank
def bflank(oy):  # opponent frame y -> Barcelona's defensive flank: opponent's left (y>66.7) = Barcelona's right
    return "BR" if oy > 66.7 else ("BL" if oy < 33.3 else "BC")

lb = defaultdict(lambda: dict(n=0, ok=0, behind=0, behind_ok=0, shot10=0, xg10=0.0, goal10=0))
lb_rows = []
for m in BM:
    ev = m["_ev"]; ch = m["_chains"]
    for c in ch:
        if c["team"] == BID:
            continue
        for e in c["ev"]:
            if e["t"] != "Pass" or "Longball" not in e["q"] or restart_of(e) in ("CornerTaken", "ThrowIn") or e["ex"] is None:
                continue
            if e["ex"] < 66.7:
                continue
            f = bflank(e["ey"])
            d = lb[f]; d["n"] += 1; d["ok"] += e["ok"] == 1
            behind = e["ex"] >= 80
            d["behind"] += behind; d["behind_ok"] += behind and e["ok"] == 1
            sh = [s for s in c["shots"] if 0 <= tsec(s) - tsec(e) <= 10]
            if sh:
                d["shot10"] += 1; d["xg10"] += sum(s["xg"] for s in sh); d["goal10"] += any(s["t"] == "Goal" for s in sh)
            lb_rows.append(dict(x=e["x"], y=e["y"], ex=e["ex"], ey=e["ey"], ok=e["ok"], shot=bool(sh), goal=any(s["t"] == "Goal" for s in sh),
                                xg=round(sum(s["xg"] for s in sh), 3), opp=[r["opp"] for r in res if r["id"] == m["id"]][0], min=e["min"]))
OUT["opp_long"] = {k: dict(v, xg10=round(v["xg10"], 2)) for k, v in lb.items()}
OUT["opp_long_rows"] = lb_rows

# the same for every club, to rank Barcelona's right and left
def long_for(club):
    out = defaultdict(lambda: [0, 0, 0, 0.0])
    cid = None
    for m in team_matches(club, LL):
        cid = m["home"]["id"] if m["home"]["name"] == club else m["away"]["id"]
        for c in m["_chains"]:
            if c["team"] == cid:
                continue
            for e in c["ev"]:
                if e["t"] != "Pass" or "Longball" not in e["q"] or restart_of(e) in ("CornerTaken", "ThrowIn") or e["ex"] is None or e["ex"] < 66.7:
                    continue
                f = bflank(e["ey"])
                o = out[f]; o[0] += 1; o[1] += e["ok"] == 1
                sh = [s for s in c["shots"] if 0 <= tsec(s) - tsec(e) <= 10]
                o[2] += bool(sh); o[3] += sum(s["xg"] for s in sh)
    mp = len(team_matches(club, LL))
    return {f: dict(pg=v[0] / mp, okpct=100 * v[1] / max(v[0], 1), shot_pct=100 * v[2] / max(v[0], 1), xg_pg=v[3] / mp) for f, v in out.items()}

LBL = MEMO.setdefault("LBL", None) or {c: long_for(c) for c in clubs}
MEMO["LBL"] = LBL
lbrank = {}
for f in ("BR", "BL", "BC"):
    for k, hi in (("okpct", False), ("shot_pct", False), ("xg_pg", False), ("pg", False)):
        vals = sorted(((LBL[c].get(f, {}).get(k, 0), c) for c in clubs), reverse=not hi)
        # rank 1 = best defence (lowest)
        vals = sorted(((LBL[c].get(f, {}).get(k, 0), c) for c in clubs))
        lbrank[f + "_" + k] = dict(v=round(LBL[BAR].get(f, {}).get(k, 0), 2), rank=[c for _, c in vals].index(BAR) + 1,
                                    avg=round(st.mean(LBL[c].get(f, {}).get(k, 0) for c in clubs), 2))
OUT["opp_long_rank"] = lbrank

# crosses conceded by Barcelona flank and box entries
cr_ag = defaultdict(lambda: [0, 0])
for m in BM:
    for e in m["_ev"]:
        if e["team"] != BID and e["t"] == "Pass" and "Cross" in e["q"] and not restart_of(e):
            f = bflank(e["y"]); cr_ag[f][0] += 1; cr_ag[f][1] += e["ok"] == 1
OUT["crosses_against"] = {k: dict(n=v[0], ok=v[1]) for k, v in cr_ag.items()}

# losses that led to an opponent shot within 15 s
LO = L["losses"]
lgrid = [[0] * 4 for _ in range(6)]; lsgrid = [[0] * 4 for _ in range(6)]
for r in LO:
    gx = min(int(r["x"] / (100 / 6)), 5); gy = min(int(r["y"] / 25), 3)
    lgrid[gx][gy] += 1; lsgrid[gx][gy] += r["shot"]
OUT["loss_grid"] = lgrid; OUT["loss_shot_grid"] = lsgrid
OUT["losses_to_shots"] = [dict(x=r["x"], y=r["y"], t=r["t"], who=nm(r["pid"]), opp=r["opp"], min=r["min"], xg=round(r["xg"], 3), goal=r["goal"])
                          for r in LO if r["shot"]]
lpl = defaultdict(lambda: [0, 0, 0.0, 0])
for r in LO:
    a = lpl[nm(r["pid"])]; a[0] += 1; a[1] += r["shot"]; a[2] += r["xg"]; a[3] += r["goal"]
OUT["loss_players"] = sorted(([k, *v[:2], round(v[2], 2), v[3]] for k, v in lpl.items()), key=lambda r: -r[3] * 10 - r[2])[:10]
# counter-press by zone of loss
cpz = defaultdict(lambda: [0, 0])
for r in LO:
    z = "own third" if r["x"] < 33.3 else ("middle third" if r["x"] < 66.7 else "final third")
    cpz[z][0] += 1; cpz[z][1] += r["rec5"]
OUT["cp_by_zone"] = {k: dict(n=v[0], rec5=v[1], pct=round(100 * v[1] / v[0], 1)) for k, v in cpz.items()}

# ================================================================ 7. game state, time, opponent level, venue
def bins(rows):
    d = defaultdict(lambda: [0.0, 0])
    for s in rows:
        b = min(s["min"] // 15, 5)
        d[b][0] += s["xg"]; d[b][1] += s["goal"]
    return {int(k): [round(v[0], 2), v[1]] for k, v in sorted(d.items())}
OUT["bins_for"] = bins(S); OUT["bins_against"] = bins(SA)
tiers = {}
for t in ("top", "mid", "low"):
    rr = [r for r in res if r["tier"] == t]
    if rr:
        tiers[t] = dict(n=len(rr), pts=sum(3 if r["gf"] > r["ga"] else (1 if r["gf"] == r["ga"] else 0) for r in rr),
                        gf=sum(r["gf"] for r in rr), ga=sum(r["ga"] for r in rr), xg=round(sum(r["xg"] for r in rr), 2),
                        xga=round(sum(r["xga"] for r in rr), 2), opps=[r["opp"] for r in rr])
OUT["tiers"] = tiers
ven = {}
for h in ("H", "A"):
    rr = [r for r in res if r["ha"] == h]
    ven[h] = dict(n=len(rr), xg=round(sum(r["xg"] for r in rr) / len(rr), 2), xga=round(sum(r["xga"] for r in rr) / len(rr), 2),
                  gf=sum(r["gf"] for r in rr), ga=sum(r["ga"] for r in rr))
OUT["venue"] = ven
# momentum from FotMob (positive = home)
mom_b = defaultdict(list)
for m in BM:
    p = os.path.join(RS, "pv", "live", KEY, m["id"] + ".js")
    if not os.path.exists(p):
        continue
    t = open(p, encoding="utf-8").read()
    d = json.loads(t[t.index("={") + 1:].rstrip().rstrip(";"))
    sgn = 1 if m["home"]["id"] == BID else -1
    for mn, v in d.get("mom") or []:
        mom_b[min(int(mn) // 15, 5)].append(sgn * v)
OUT["momentum_bins"] = {k: round(st.mean(v), 1) for k, v in sorted(mom_b.items())}
# first 9 v last 9
half = len(res) // 2
def seg(rr):
    return dict(n=len(rr), xg=round(st.mean(r["xg"] for r in rr), 2), xga=round(st.mean(r["xga"] for r in rr), 2),
                gf=sum(r["gf"] for r in rr), ga=sum(r["ga"] for r in rr), pts=sum(3 if r["gf"] > r["ga"] else (1 if r["gf"] == r["ga"] else 0) for r in rr))
OUT["halves"] = dict(first=seg(res[:half]), last=seg(res[half:]))
ppda_first = st.mean(t["ppda"] for t in trend[:half]); ppda_last = st.mean(t["ppda"] for t in trend[half:])
OUT["halves"]["first"]["ppda"] = round(ppda_first, 2); OUT["halves"]["last"]["ppda"] = round(ppda_last, 2)
OUT["halves"]["first"]["trans_xg"] = round(st.mean(t.get("trans_xg", 0.0) for t in trend[:half]), 2)
OUT["halves"]["last"]["trans_xg"] = round(st.mean(t.get("trans_xg", 0.0) for t in trend[half:]), 2)

# ================================================================ 8. players: minutes, output, on/off, PV, roles
pl = defaultdict(lambda: dict(mins=0, starts=0, g=0, a=0, xg=0.0, xa=0.0, pos=Counter()))
onoff = {}
for m in BM:
    side = "home" if m["home"]["id"] == BID else "away"
    det = m["det"]; lu = det["lineups"][side]; n = det["_n"]
    rows = []
    for part in ("starters", "subs", "bench"):
        o = lu.get(part)
        if not o:
            continue
        rws = [dict(zip(o["_k"], v)) for v in o["_v"]] if isinstance(o, dict) and "_k" in o else o
        for r in rws:
            r["name"] = n[r["name"]] if isinstance(r["name"], int) else r["name"]
            r["start"] = part == "starters"
            rows.append(r)
    end = det.get("maxMin") or 93
    for r in rows:
        if not r.get("mins"):
            continue
        p = pl[r["name"]]
        p["mins"] += r["mins"]; p["starts"] += r["start"]; p["g"] += r.get("g") or 0; p["a"] += r.get("a") or 0
        p["xg"] += r.get("xg") or 0; p["xa"] += r.get("xa") or 0; p["pos"][r.get("pos")] += 1
        on = 0 if r["start"] else (r.get("on") or 0)
        off = r.get("off") or end
        onoff.setdefault(m["id"], []).append((r["name"], on, off))
# team xG for/against with each player on and off the pitch
mm = {m["id"]: m for m in BM}
def on_off(name):
    acc = dict(on_m=0, off_m=0, on_f=0.0, on_a=0.0, off_f=0.0, off_a=0.0)
    for mid, lst in onoff.items():
        m = mm[mid]; end = m["det"].get("maxMin") or 93
        span = [(a, b) for (nme, a, b) in lst if nme == name]
        def inside(t):
            return any(a <= t < b for a, b in span)
        acc["on_m"] += sum(b - a for a, b in span); acc["off_m"] += end - sum(b - a for a, b in span)
        for s in L["shots"]:
            if s["m"] == mid:
                acc["on_f" if inside(s["min"]) else "off_f"] += s["xg"]
        for s in L["shotsA"]:
            if s["m"] == mid:
                acc["on_a" if inside(s["min"]) else "off_a"] += s["xg"]
    f = lambda x, mn: round(90 * x / mn, 2) if mn > 0 else None
    return dict(on_m=acc["on_m"], off_m=acc["off_m"], on_f=f(acc["on_f"], acc["on_m"]), on_a=f(acc["on_a"], acc["on_m"]),
                off_f=f(acc["off_f"], acc["off_m"]), off_a=f(acc["off_a"], acc["off_m"]))
pvd = jsload(os.path.join(RS, "pv", KEY + "_" + SEASON + ".js"))
roles = jsload(os.path.join(RS, "roles", KEY + "_" + SEASON + ".js"))
rdefs = jsload(os.path.join(RS, "roles", "defs.js"))
def pv_of(name):
    for k, v in pvd.items():
        if fold(k.split(" @@ ")[0]) == BAR and fold(k.split(" @@ ")[1]) == fold(name):
            return dict(mins=v[0], pv=v[1], pv_all=v[2], pv_def=v[4])
def role_of(name):
    for k, v in roles.items():
        if fold(k.split(" @@ ")[0]) == BAR and fold(k.split(" @@ ")[1]) == fold(name):
            g = rdefs["groups"][v[0]]
            sc = v[2:5]
            best = max(range(3), key=lambda i: sc[i])
            return dict(group=g["en"], scores={g["roles"][i]["en"]: sc[i] for i in range(3)}, best=g["roles"][best]["en"], best_score=sc[best])
players = []
for name, p in sorted(pl.items(), key=lambda kv: -kv[1]["mins"]):
    if p["mins"] < 300:
        continue
    row = dict(name=fold(name), mins=p["mins"], starts=p["starts"], g=p["g"], a=p["a"], xg=round(p["xg"], 2), xa=round(p["xa"], 2),
               pos=p["pos"].most_common(1)[0][0], pv=pv_of(name), role=role_of(name))
    row.update({"onoff": on_off(name)})
    players.append(row)
OUT["players"] = players

# ================================================================ 9. goalkeepers
gkrow = {}
for m in BM:
    side = "home" if m["home"]["id"] == BID else "away"
    for mid_, lst in [(m["id"], onoff.get(m["id"], []))]:
        pass
for s in L["shotsA"]:
    pass
# keeper on the pitch for each shot
keepers = [p["name"] for p in players if p["pos"] == "GK"]
for k in keepers:
    acc = dict(sot=0, xgot=0.0, goals=0, pen=0, pen_g=0)
    for s in L["shotsA"]:
        span = [(a, b) for (nme, a, b) in onoff.get(s["m"], []) if fold(nme) == k]
        if not any(a <= s["min"] < b for a, b in span):
            continue
        if s["pen"]:
            acc["pen"] += 1; acc["pen_g"] += s["goal"]; continue
        if s["xgot"] is not None and s["ot"]:
            acc["sot"] += 1; acc["xgot"] += s["xgot"]; acc["goals"] += s["goal"]
    acc["xgot"] = round(acc["xgot"], 2); acc["prevented"] = round(acc["xgot"] - acc["goals"], 2)
    gkrow[k] = acc
OUT["keepers"] = gkrow
gkl = sorted(((league[c]["gk_prevented"], c) for c in clubs), reverse=True)
OUT["gk_rank"] = dict(rank=[c for _, c in gkl].index(BAR) + 1, v=round(league[BAR]["gk_prevented"], 2), top=[(c, round(v, 2)) for v, c in gkl[:3]])

# ================================================================ 10. RSoccer chance classes (league-wide, conceded)
chd = jsload(os.path.join(RS, "pv", "chances_" + KEY + "_" + SEASON + ".js"))
chd["t"] = {fold(c): v for c, v in chd["t"].items()}
ch_rank = {}
for cls in ("counter", "high", "corner", "setpiece", "cross", "through", "cutback", "solo", "open"):
    vals = sorted(((chd["t"][c]["a"].get(cls, [0, 0, 0])[1] / chd["t"][c]["m"], c) for c in chd["t"]))
    ch_rank[cls] = dict(xg_pg=round(chd["t"][BAR]["a"].get(cls, [0, 0, 0])[1] / chd["t"][BAR]["m"], 2),
                        rank=[c for _, c in vals].index(BAR) + 1, n=len(vals),
                        shots=chd["t"][BAR]["a"].get(cls, [0, 0, 0])[0], goals=chd["t"][BAR]["a"].get(cls, [0, 0, 0])[2],
                        lg_xg_pg=round(st.mean(v for v, _ in vals), 2))
OUT["chance_against_rank"] = ch_rank
cf_rank = {}
for cls in ch_rank:
    vals = sorted(((chd["t"][c]["f"].get(cls, [0, 0, 0])[1] / chd["t"][c]["m"], c) for c in chd["t"]), reverse=True)
    mine = chd["t"][BAR]["f"].get(cls, [0, 0, 0])
    cf_rank[cls] = dict(xg_pg=round(mine[1] / chd["t"][BAR]["m"], 2), rank=[c for _, c in vals].index(BAR) + 1, n=len(vals), shots=mine[0], goals=mine[2], lg_xg_pg=round(st.mean(v for v, _ in vals), 2))
OUT["chance_for_rank"] = cf_rank
OUT["chances_for"] = chd["t"][BAR]["f"]; OUT["chances_against"] = chd["t"][BAR]["a"]; OUT["chances_lg"] = chd["lg"]

# ================================================================ 11. UCL
ucl_res = []
for m in sorted(team_matches(BAR, UCL), key=lambda m: m["meta"]["date"]):
    home = m["home"]["name"] == BAR
    me, op = (m["home"], m["away"]) if home else (m["away"], m["home"])
    sh = [s for s in BU["_L"]["shots"] if s["m"] == m["id"]]; sa = [s for s in BU["_L"]["shotsA"] if s["m"] == m["id"]]
    t = team_metrics(BAR, {("ucl", m["id"]): m})
    ucl_res.append(dict(date=m["meta"]["date"], opp=op["name"], ha="H" if home else "A", gf=me["score"], ga=op["score"],
                        xg=r2(sum(s["xg"] for s in sh)), xga=r2(sum(s["xg"] for s in sa)), ppda=r2(t["ppda"]), poss=t["poss"],
                        cp5=r2(t["cp5_pct"], 1), trans_xg=r2(t.get("trans_xg", 0.0)), xg_per_shotA=r2(t["xg_per_shotA"], 3)))
OUT["ucl"] = ucl_res
OUT["ucl_tot"] = {k: (r2(BU[k], 3) if isinstance(BU[k], float) else BU[k]) for k in (("ppda", "poss", "cp5_pct", "trans_xg_pg", "xg_pg", "xgA_pg", "xg_per_shotA", "long_share", "passes_per_regain", "trans_shot_pg", "bigA_pg") if ucl_res else ())}
OUT["ucl_goals_conceded"] = [dict(opp=s["opp"], min=s["min"], who=nm(s["pid"]), sit=s["sit"], origin=s["origin"], dur=s["chain_dur"], xg=round(s["xg"], 2), x0=s["chain_x0"])
                             for s in BU["_L"].get("shotsA", []) if s["goal"]]

# clubs by their folded name
json.dump(OUT, open(os.path.join(WORK, "out.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=lambda o: dict(o) if isinstance(o, Counter) else str(o))
print("ok", len(json.dumps(OUT, default=str)))
