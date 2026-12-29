"""facts.json: every number a sentence in the report may use, by name, already formatted. The text never holds a number of its own:
it says {xgA_pg} or {xgA_pg.rank}, and build.py puts the value in. So a data update changes the numbers in every sentence, and a
number that is not in the data cannot get into the report."""
from cfg import *  # noqa
import statistics as st

O = jread(os.path.join(WORK, "out.json"))
FX = jread(HAND, {}) or {}
GOALS = [dict(g, **{k: v for k, v in (FX.get("goals", {}).get(g["id"]) or {}).items() if k in ("type", "side", "note", "note_he")}) for g in jread(os.path.join(WORK, "goals.json"))]
F = {}
N = len(O["table"])


def ordn(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def add(id_, v, label, fmt=0, unit="", rank=None, avg=None, n=None, kind=None, sample=None):
    if v is None:
        return
    s = v if isinstance(v, str) else f"{round(v, fmt) + 0.0:,.{fmt}f}" + unit      # + 0.0 turns -0.0 into 0.0 and leaves -0.05 alone
    f = dict(v=v, s=s, label=label)
    if rank:
        f.update(rank=rank, rank_s=ordn(rank), n=n or N)
    if avg is not None:
        f["avg"] = avg; f["avg_s"] = f"{avg:,.{fmt}f}{unit}"
    if sample is not None:
        f["sample"] = sample
    F[id_] = f


def slug(name):
    return ascii_name(name).lower().split()[-1].replace("'", "")


# ---- the league measures: 1st is always the best side of the measure
MEAS = {
    "goals_pg": ("goals a game", 2, ""), "xg_pg": ("xG a game", 2, ""), "shots_pg": ("shots a game", 1, ""), "box_entry_pg": ("passes into the box a game", 1, ""),
    "poss": ("possession", 0, "%"), "long_share": ("share of open-play passes that are long", 1, "%"), "gk_short_pct": ("goal kicks played short", 0, "%"),
    "ppda": ("PPDA (opponent passes per defensive action; lower = more pressing)", 1, ""), "passes_per_regain": ("opponent passes for every ball won back", 2, ""),
    "regain_high_pg": ("balls won within 40 m of goal, a game", 1, ""), "high_regain_shot_pg": ("shots within 10 seconds of such a win, a game", 2, ""),
    "cp5_pct": ("lost balls won back within 5 seconds", 0, "%"), "def_height": ("height of the defensive actions (0 = own goal line, 100 = theirs)", 1, ""),
    "offside_prov_pg": ("offsides won a game", 1, ""), "goalsA_pg": ("goals against a game", 2, ""), "xgA_pg": ("xG against a game", 2, ""),
    "shotsA_pg": ("shots against a game", 1, ""), "xg_per_shotA": ("xG per shot against", 3, ""), "bigA_pg": ("big chances against a game", 2, ""),
    "opp_box_entry_pg": ("opponent passes into the box a game", 1, ""), "trans_xg_pg": ("xG against within 15 seconds of losing the ball, a game", 2, ""),
    "trans_shot_pct": ("losses that led to a shot within 15 seconds", 1, "%"), "loss_open_pg": ("balls lost in open play a game", 0, ""), "gk_prevented": ("goals prevented by the keepers (xGOT minus goals)", 1, ""),
}
for k, (lab, fm, u) in MEAS.items():
    r = O["ranks"][k]
    add(k, r["v"], lab, fm, u, r["rank"], r["avg"])

# ---- record
R = O["results"]
me = next(t for t in O["table"] if t["pos"] and ascii_name(t["club"]) == O["me"])
W = sum(r["gf"] > r["ga"] for r in R); D = sum(r["gf"] == r["ga"] for r in R)
add("mp", len(R), "league matches"); add("w", W, "wins"); add("d", D, "draws"); add("l", len(R) - W - D, "defeats")
add("pts", me["p"], "points", rank=me["pos"]); add("gf", me["gf"], "goals for"); add("ga", me["ga"], "goals against")
other = O["table"][1] if me["pos"] == 1 else O["table"][0]
add("gap", abs(me["p"] - other["p"]), "points between them and " + other["club"]); add("rival", other["club"], "the club to compare with in the table")
add("league_n", N, "clubs in the league"); add("last_date", max(r["date"] for r in R), "last match in the data")
add("xg_worse", sum(r["xg"] < r["xga"] for r in R), "matches with less xG than the opponent")

# ---- goals against by type and side
TY = {"fast": "fast attacks after losing the ball", "error": "errors in their own third", "set": "set pieces", "sustained": "sustained attacks", "box": "loose balls in the box", "pen": "penalties", "own": "own goals"}
for t, lab in TY.items():
    add("ga_" + t, sum(g["type"] == t for g in GOALS), "goals against from " + lab)
add("ga_quick", F["ga_fast"]["v"] + F["ga_error"]["v"], "goals against within seconds of losing the ball (fast attacks + errors)")
op = [g for g in GOALS if g["type"] in ("fast", "sustained")]
add("ga_sided", len(op), "goals against from fast or sustained attacks")
for s_, lab in (("R", "right"), ("L", "left"), ("C", "middle")):
    add("ga_side_" + s_, sum(g["side"] == s_ for g in op), f"of those, last ball from their {lab}")
add("ga_corner", sum(bool(g.get("corner")) and g["type"] == "set" for g in GOALS), "goals against from corners")
add("ga_late", sum(g["min"] >= 75 for g in GOALS), "goals against from the 75th minute on")
los = {}
for g in GOALS:
    if g["type"] in ("fast", "error") and g.get("loser"):
        los.setdefault(g["loser"], []).append(g["id"])

# ---- chances for and against by class (RSoccer's own classes)
CL = {"counter": "counter-attacks", "high": "balls won high", "corner": "corners", "setpiece": "free kicks and throws", "cross": "crosses", "through": "through balls", "cutback": "cut-backs", "solo": "a dribble or a shot of his own", "open": "other open play"}
for c, r in O["chance_against_rank"].items():
    add("cha_" + c, r["xg_pg"], f"xG against a game from {CL[c]}", 2, "", r["rank"], r["lg_xg_pg"], sample=r["shots"])
    add("cha_" + c + "_g", r["goals"], f"goals against from {CL[c]} (chance classes)")
for c, r in O["chance_for_rank"].items():
    add("chf_" + c, r["xg_pg"], f"xG a game from {CL[c]}", 2, "", r["rank"], r["lg_xg_pg"], sample=r["shots"])
    add("chf_" + c + "_g", r["goals"], f"goals from {CL[c]}")
for k, v in O["for_by_assist"].items():
    add("fa_" + k + "_n", v["n"], f"shots after: {k}"); add("fa_" + k + "_xg", v["xg"], f"xG after: {k}", 2); add("fa_" + k + "_g", v["g"], f"goals after: {k}")
for k, v in O["for_by_sit"].items():
    add("fs_" + k + "_n", v["n"], f"shots, situation {k}"); add("fs_" + k + "_xg", v["xg"], f"xG, situation {k}", 2); add("fs_" + k + "_g", v["g"], f"goals, situation {k}")
for ph, lab in (("b1_", "out of their own third"), ("f3_", "into the final third")):
    for l, nm_ in (("L", "left"), ("C", "middle"), ("R", "right")):
        add(f"{ph}{l}", O["lanes"][ph][l]["pct"], f"passes {lab} down the {nm_}", 0, "%", avg=O["lanes"][ph][l]["lg"])
af = O["assist_flank"]
for l, nm_ in (("L", "left"), ("C", "middle"), ("R", "right")):
    add("af_" + l, af[l]["xg"], f"xG of open-play shots set up from the {nm_}", 2); add("af_" + l + "_n", af[l]["n"], f"open-play shots set up from the {nm_}")
cs = O["corner_split"]
for k in ("all", "worked", "direct"):
    for q, lab, fm in (("n", "corners", 0), ("shots", "shots", 0), ("xg", "xG", 2), ("goals", "goals", 0)):
        add(f"co_{k}_{q}", cs[k][q], f"own corners ({k}): {lab}", fm)
add("hrg", O["high_regain_goal_n"], "goals from a move that began with a ball won within 40 m of goal")

# ---- losses
lg, ls = O["loss_grid"], O["loss_shot_grid"]
for nm_, a in (("own", slice(0, 2)), ("mid", slice(2, 4)), ("fin", slice(4, 6))):
    n = sum(map(sum, lg[a])); s_ = sum(map(sum, ls[a])); lab = {"own": "own", "mid": "middle", "fin": "final"}[nm_]
    add("loss_" + nm_, n, f"balls lost in the {lab} third"); add("loss_" + nm_ + "_s", s_, f"shots against within 15 seconds of a loss in the {lab} third"); add("loss_" + nm_ + "_pct", 100 * s_ / max(n, 1), f"losses in the {lab} third that led to a shot", 1, "%")
    z = O["cp_by_zone"].get({"own": "own third", "mid": "middle third", "fin": "final third"}[nm_])
    if z:
        add("cp_" + nm_, z["pct"], f"losses in the {lab} third won back within 5 seconds", 0, "%")
for k, lab in (("BR", "right"), ("BC", "middle"), ("BL", "left")):
    v = O["opp_long"].get(k)
    if v:
        r = O["opp_long_rank"][k + "_okpct"]; x = O["opp_long_rank"][k + "_xg_pg"]
        add(f"lb_{k}_n", v["n"], f"opponents' long balls into their {lab}"); add(f"lb_{k}_ok", r["v"], f"of those completed ({lab})", 0, "%", r["rank"], r["avg"])
        add(f"lb_{k}_shots", v["shot10"], f"shots within 10 seconds of those ({lab})"); add(f"lb_{k}_xg", x["v"], f"xG a game after those ({lab})", 2, "", x["rank"], x["avg"]); add(f"lb_{k}_g", v["goal10"], f"goals after those ({lab})")

# ---- phases
gs = O["gameState_tp"]; tot = sum(gs[k][0] for k in ("lead", "level", "trail"))
for k in ("lead", "level", "trail"):
    lab = {"lead": "leading", "level": "level", "trail": "behind"}[k]
    add(f"gs_{k}_m", gs[k][0], f"minutes {lab}"); add(f"gs_{k}_pct", 100 * gs[k][0] / tot, f"share of minutes {lab}", 0, "%"); add(f"gs_{k}_xg", gs[k][1], f"xG per 90 when {lab}", 2, sample=gs[k][0]); add(f"gs_{k}_xga", gs[k][2], f"xG against per 90 when {lab}", 2, sample=gs[k][0])
for k, t in O["tiers"].items():
    lab = {"top": "the top third", "mid": "the middle third", "low": "the bottom third"}[k]
    add(f"t_{k}_n", t["n"], f"games v {lab}"); add(f"t_{k}_pts", t["pts"], f"points v {lab}"); add(f"t_{k}_max", 3 * t["n"], f"points available v {lab}"); add(f"t_{k}_xg", t["xg"] / t["n"], f"xG a game v {lab}", 2); add(f"t_{k}_xga", t["xga"] / t["n"], f"xG against a game v {lab}", 2)
for h, lab in (("H", "at home"), ("A", "away")):
    v = O["venue"][h]
    for q, l2, fm in (("n", "games", 0), ("xg", "xG a game", 2), ("xga", "xG against a game", 2), ("gf", "goals", 0), ("ga", "goals against", 0)):
        add(f"v_{h}_{q}", v[q], f"{l2} {lab}", fm)
for h, lab in (("first", "first"), ("last", "last")):
    v = O["halves"][h]
    for q, l2, fm in (("n", "games", 0), ("xg", "xG a game", 2), ("xga", "xG against a game", 2), ("ppda", "PPDA", 1), ("pts", "points", 0), ("gf", "goals", 0), ("ga", "goals against", 0)):
        add(f"h_{h}_{q}", v[q], f"{l2}, {lab} half of the matches so far", fm)
for b in range(6):
    lab = ["0-15", "15-30", "30-45", "45-60", "60-75", "75-90+"][b]
    for side, src in (("f", O["bins_for"]), ("a", O["bins_against"])):
        v = src.get(str(b)) or [0, 0]
        add(f"bin_{side}{b}_xg", v[0], f"xG {'for' if side == 'f' else 'against'}, minutes {lab}", 2); add(f"bin_{side}{b}_g", v[1], f"goals {'for' if side == 'f' else 'against'}, minutes {lab}")
if O.get("ucl"):
    U = O["ucl"]
    add("ucl_n", len(U), "Champions League matches"); add("ucl_w", sum(r["gf"] > r["ga"] for r in U), "Champions League wins"); add("ucl_l", sum(r["gf"] < r["ga"] for r in U), "Champions League defeats")
    add("ucl_xg", O["ucl_tot"]["xg_pg"], "Champions League xG a game", 2); add("ucl_xga", O["ucl_tot"]["xgA_pg"], "Champions League xG against a game", 2)

# ---- the goalkeeper's passing, as on the RSoccer team page (tools/keeper_play.py). Rank 1 = the most, not the best
_p = os.path.join(RS, "pv", f"keeper_{KEY}.js")
KP = (json.loads(open(_p, encoding="utf-8").read().split("=", 1)[1].strip().rstrip(";")) if os.path.exists(_p) else {}).get(SEASON, {})
if CLUB in KP:
    all_ = lambda t: sum(t[k] for k in "dmxhl")
    for k, lab, fn in (("kp_def", "keeper passes completed to a defender", lambda t: 100 * t["d"] / all_(t)), ("kp_mid", "keeper passes completed short to midfield or attack", lambda t: 100 * t["m"] / all_(t)),
                       ("kp_duel", "keeper passes that go long into an aerial duel", lambda t: 100 * t["h"] / all_(t)), ("kp_won", "aerial duels won from the keeper's long kicks", lambda t: 100 * t["hw"] / max(t["h"], 1)),
                       ("kp_kept", "keeper's long kicks after which the club had the ball next", lambda t: 100 * t["k"] / max(t["kn"], 1))):
        v_ = {c: fn(t) for c, t in KP.items()}
        r_ = 1 + sum(x > v_[CLUB] + 1e-9 for x in v_.values()); a_ = sum(v_.values()) / len(v_)
        add(k, v_[CLUB], lab, 0, "%")
        F[k].update(rank=r_, rank_s=ordn(r_), n=len(v_), avg=round(a_, 2), avg_s=f"{a_:.0f}%")
    add("kp_n", all_(KP[CLUB]), "keeper passes"); add("kp_h", KP[CLUB]["h"], "keeper's long kicks into an aerial duel")
    if KP[CLUB]["t"]:
        add("kp_t_n", KP[CLUB]["t"][0][1], f"aerial duels of {KP[CLUB]['t'][0][0]} from the keeper's long kicks"); add("kp_t_w", KP[CLUB]["t"][0][2], f"of them won by {KP[CLUB]['t'][0][0]}")
        KP_TARGET = KP[CLUB]["t"][0][0]

# ---- single matches: m.<opponent>_h or _a, u.<opponent>_h for the Champions League
for pre, rows in (("m.", R), ("u.", O.get("ucl") or [])):
    for r in rows:
        k = pre + ascii_name(r["opp"]).lower().replace("&", "and").replace(" ", "_") + "_" + r["ha"].lower()
        t = f"{r['opp']} ({'home' if r['ha'] == 'H' else 'away'}, {r['date']})"
        add(k + ".score", f"{r['gf']}\u2013{r['ga']}", f"score v {t}, their goals first"); add(k + ".xg", r["xg"], f"xG v {t}", 2); add(k + ".xga", r["xga"], f"xG against v {t}", 2)
        if "trans_xg" in r:
            add(k + ".trans", r["trans_xg"], f"xG against within 15 seconds of a loss v {t}", 2)
add("ga_mid", sum(30 <= g["min"] < 60 for g in GOALS), "goals against in minutes 30 to 60")

# ---- players: p.<surname>.<stat>
SQUAD = {}
P = {p["name"]: p for p in O["players"]}
for name, p in P.items():
    s_ = slug(name)
    if s_ in SQUAD.values():
        s_ = ascii_name(name).lower().replace(" ", "_").replace("'", "")
    SQUAD[name] = s_
    for q, l2, fm in (("mins", "league minutes", 0), ("starts", "starts", 0), ("g", "goals", 0), ("a", "assists", 0), ("xg", "xG", 1), ("xa", "xA", 1)):
        add(f"p.{s_}.{q}", p[q], f"{name}: {l2}", fm)
    if p.get("pv"):
        add(f"p.{s_}.pv", p["pv"]["pv"] * 90 / p["pv"]["mins"], f"{name}: possession value per 90", 2)
    if p.get("role"):
        add(f"p.{s_}.role", p["role"]["best"], f"{name}: best-fitting role"); add(f"p.{s_}.role_score", p["role"]["best_score"], f"{name}: score in that role (percentile)")
    sh = [x for x in O["shots_for"] if x["who"] == name]
    pg = sum(x["g"] for x in sh if x["sit"] == "pen"); np_ = sum(x["g"] for x in sh if x["sit"] != "pen"); nx = sum(x["xg"] for x in sh if x["sit"] != "pen")
    add(f"p.{s_}.pen_g", pg, f"{name}: penalties scored"); add(f"p.{s_}.np_g", np_, f"{name}: goals without penalties"); add(f"p.{s_}.np_xg", nx, f"{name}: xG without penalties", 1)
def pf(name, q, v, lab, fm=0, unit=""):
    if name in SQUAD:
        add(f"p.{SQUAD[name]}.{q}", v, f"{name}: {lab}", fm, unit)
for r in O["own_half_recv"]:
    pf(r["name"], "recv", r["n"], "passes received in his own half"); pf(r["name"], "recv_lost", r["lost_pct"], "of those lost on his next action", 1, "%"); pf(r["name"], "recv_fwd", r["fwd_pct"], "of those followed by a pass 10 m+ forward", 0, "%")
for r in O["creators"]:
    pf(r[0], "made", r[1], "shots set up"); pf(r[0], "made_xg", r[2], "xG of the shots he set up", 1); pf(r[0], "made_g", r[3], "goals set up")
for r in O["loss_players"]:
    pf(r[0], "loss_n", r[1], "balls lost in open play"); pf(r[0], "loss_shots", r[2], "of those, a shot against followed within 15 seconds"); pf(r[0], "loss_xg", r[3], "xG of those shots", 2); pf(r[0], "loss_g", r[4], "goals from those shots")
for n_, c in O["high_regainers"]:
    pf(n_, "high", c, "balls won within 40 m of goal")
for n_, ids in los.items():
    pf(n_, "to_goal", len(ids), "goals against that began with his loss or error (goal table)")
for n_, k in O["keepers"].items():
    pf(n_, "sot", k["sot"], "shots on target faced, no penalties"); pf(n_, "xgot", k["xgot"], "xGOT of those", 1); pf(n_, "conc", k["goals"], "goals from those"); pf(n_, "prev", k["prevented"], "goals prevented", 1)
jwrite(os.path.join(WORK, "facts.json"), dict(club=CLUB, season=SEASON, facts=F, squad=SQUAD, goals=GOALS))
if __name__ == "__main__":
    print(len(F), "facts")
