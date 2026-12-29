import io, contextlib, json
from collections import defaultdict, Counter
with contextlib.redirect_stdout(io.StringIO()):
    from club import *  # noqa
OUT = json.load(open(os.path.join(WORK, "out.json"), encoding="utf-8"))
BM = sorted(team_matches(BAR, LL), key=lambda m: m["meta"]["date"])
NAMES = {}
for m in LL.values():
    for pid, p in m["players"].items():
        NAMES[int(pid)] = fold(p["name"])
nm = lambda p: NAMES.get(p, "?")

# 1. goals conceded: the events just before the opponent's move
ctx = []
for m in BM:
    ev = m["_ev"]
    for i, e in enumerate(ev):
        if e["t"] == "Goal" and e["team"] != BID and not is_og(e):
            prev = [f"{f['min']}:{f['sec']:02d} {'BAR' if f['team']==BID else 'OPP'} {nm(f['pid'])} {f['t']}{'' if f['ok'] else '(fail)'} ({f['x']},{f['y']})" for f in ev[max(0, i - 7):i]]
            ctx.append(dict(opp=[m['home']['name'], m['away']['name']], min=e["min"], who=nm(e["pid"]), prev=prev))
        if e["t"] == "Goal" and is_og(e) and e["team"] == BID:
            ctx.append(dict(og=True, min=e["min"], who=nm(e["pid"]), opp=[m['home']['name'], m['away']['name']]))
for c in ctx:
    print(c["opp"], c["min"], c["who"], "OG" if c.get("og") else "")
    for p in c.get("prev", []):
        print("     ", p)

# 2. corners: short/worked v direct, foot
rows = []
for m in BM:
    ev = m["_ev"]
    for i, e in enumerate(ev):
        if e["team"] != BID or e["t"] != "Pass" or "CornerTaken" not in e["q"]:
            continue
        side = "R" if e["y"] < 50 else "L"
        foot = "L" if "LeftFoot" in e["q"] else ("R" if "RightFoot" in e["q"] else "?")
        swing = "?" if foot == "?" else ("in" if (side == "R") == (foot == "L") else "out")
        worked = float(e["q"].get("Length", 99)) < 20 or (e["ex"] or 0) < 83
        shot = goal = None; xg = 0
        for f in ev[i + 1:i + 30]:
            if tsec(f) - tsec(e) > 15 or f["per"] != e["per"]:
                break
            if f["team"] != BID and f["t"] in ("Pass", "KeeperPickup", "Claim") and f["ok"] == 1 and f["t"] != "Clearance":
                break
            if f["team"] == BID and is_shot(f):
                shot = True; xg += f.get("xg", 0); goal = goal or f["t"] == "Goal"
        rows.append(dict(side=side, foot=foot, swing=swing, worked=worked, taker=nm(e["pid"]), shot=bool(shot), xg=xg, goal=bool(goal)))
def summ(rr):
    return dict(n=len(rr), shots=sum(r["shot"] for r in rr), xg=round(sum(r["xg"] for r in rr), 2), goals=sum(r["goal"] for r in rr))
corner = dict(all=summ(rows), worked=summ([r for r in rows if r["worked"]]), direct=summ([r for r in rows if not r["worked"]]),
              direct_in=summ([r for r in rows if not r["worked"] and r["swing"] == "in"]), direct_out=summ([r for r in rows if not r["worked"] and r["swing"] == "out"]),
              right=summ([r for r in rows if r["side"] == "R"]), left=summ([r for r in rows if r["side"] == "L"]),
              takers=Counter((r["taker"], r["side"], r["swing"], "worked" if r["worked"] else "direct") for r in rows).most_common(10))
print(json.dumps(corner, indent=0))
# league: corners per game and xG from corners for everyone (RSoccer chance class 'corner'), for context
OUT["corner_split"] = corner

# 3. who played right-back, and long balls into Barcelona's right per match
rb = []
for m in BM:
    side = "home" if m["home"]["id"] == BID else "away"
    starters = [p for pid, p in m["players"].items() if p["side"] == side and p["start"]]
    det = m["det"]["lineups"][side]["starters"]; n = m["det"]["_n"]
    rows_ = [dict(zip(det["_k"], v)) for v in det["_v"]]
    rbn = [n[r["name"]] if isinstance(r["name"], int) else r["name"] for r in rows_ if r["pos"] == "DR"]
    lbn = [n[r["name"]] if isinstance(r["name"], int) else r["name"] for r in rows_ if r["pos"] == "DL"]
    cnt = dict(n=0, ok=0, shot=0, xg=0.0)
    for c in m["_chains"]:
        if c["team"] == BID:
            continue
        for e in c["ev"]:
            if e["t"] == "Pass" and "Longball" in e["q"] and restart_of(e) not in ("CornerTaken", "ThrowIn") and e["ex"] is not None and e["ex"] >= 66.7 and e["ey"] > 66.7:
                cnt["n"] += 1; cnt["ok"] += e["ok"] == 1
                sh = [s for s in c["shots"] if 0 <= tsec(s) - tsec(e) <= 10]
                cnt["shot"] += bool(sh); cnt["xg"] += sum(s["xg"] for s in sh)
    rb.append(dict(id=m["id"], opp=m["away"]["name"] if side == "home" else m["home"]["name"], rb=rbn, lb=lbn, **cnt))
by = defaultdict(lambda: dict(m=0, n=0, ok=0, shot=0, xg=0.0))
for r in rb:
    k = fold(r["rb"][0]) if r["rb"] else "?"
    b = by[k]; b["m"] += 1
    for kk in ("n", "ok", "shot", "xg"):
        b[kk] += r[kk]
for k, b in by.items():
    print("RB", k, b, "ok%", round(100 * b["ok"] / max(b["n"], 1)), "xg/g", round(b["xg"] / b["m"], 2))
OUT["rb_split"] = {k: dict(b, xg=round(b["xg"], 2)) for k, b in by.items()}
OUT["rb_matches"] = rb

# 4. Eric Garcia's average position by match role, and RB average positions
pos = defaultdict(lambda: [0, 0.0, 0.0])
for m in BM:
    side = "home" if m["home"]["id"] == BID else "away"
    det = m["det"]["lineups"][side]["starters"]; n = m["det"]["_n"]
    rows_ = [dict(zip(det["_k"], v)) for v in det["_v"]]
    role = {fold(n[r["name"]] if isinstance(r["name"], int) else r["name"]): r["pos"] for r in rows_}
    for e in m["_ev"]:
        if e["team"] == BID and e["t"] == "Pass" and not restart_of(e) and e["pid"]:
            k = (nm(e["pid"]), role.get(nm(e["pid"]), "sub"))
            a = pos[k]; a[0] += 1; a[1] += e["x"]; a[2] += e["y"]
for k in sorted(pos, key=lambda k: -pos[k][0])[:22]:
    a = pos[k]
    print("POS", k, a[0], round(a[1] / a[0], 1), round(a[2] / a[0], 1))
OUT["pos_by_role"] = [[k[0], k[1], a[0], round(a[1] / a[0], 1), round(a[2] / a[0], 1)] for k, a in pos.items() if a[0] >= 100]

# 5. how many goals came from high regains (shot within the same move, regain at x>=60)
OUT["high_regain_goal_n"] = len(OUT["high_regain_goals"])
print("high regain goals", OUT["high_regain_goal_n"])
# the real spelling of every player and club (the joins above use the folded one)
REAL = {}
for m in list(LL.values()) + list(UCL.values()):
    for p in m["players"].values():
        REAL[fold(p["name"])] = p["name"]
def spell(o):
    if isinstance(o, str):
        return REAL.get(o, o)
    if isinstance(o, dict):
        return {REAL.get(k, k): spell(v) for k, v in o.items()}
    return [spell(v) for v in o] if isinstance(o, list) else o
jwrite(os.path.join(WORK, "out.json"), spell(json.loads(json.dumps(OUT, default=str))))
