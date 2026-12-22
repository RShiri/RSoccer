"""Possession value: what each pass, carry and shot does to the chance of scoring and of conceding.

    py tools/possession_value.py            # fit, test, write pv/ for the site
    py tools/possession_value.py --report   # fit and test only, write nothing

The xT the league repos already compute ("xt_added_p90" in Player Lab) values a zone of the pitch.
Tested here on a season it never saw, the xT surface ranks actions no better than distance to goal
alone (both AUC ~0.70), and a lost ball costs nothing in it. This is the VAEP idea instead:

* Label: for every action, did the acting team score within its next 10 actions, and did it
  concede within them? Actions: passes, take-ons and shots from the RSoccer match files, plus the
  defending (tackles, interceptions, recoveries, blocks, clearances, aerials, keeper actions)
  read from the raw WhoScored files in each competition's own repo (raw_tokens(), cached in
  %LOCALAPPDATA%/RSoccer/pv_raw). A match without its raw file keeps the on-ball actions only.
* Features: where the action starts and ends, distance and angle to goal at both ends, pass /
  carry / shot, whether it worked, cross / through ball / progressive, and the action before it
  (same team or not, where it ended, how long ago). No feature looks ahead: key pass and assist
  are left out because they are defined by what happened next.
* Two LightGBM classifiers, P(score) and P(concede), fitted on 2022-23 to 2024-25 of LaLiga, the
  Premier League and the Champions League (Serie A starts in 2026-27), tested on 2025-26.
* Value of an action = change in P(score) minus change in P(concede) from the action before
  (seen from the acting team, so a turnover is charged to whoever lost the ball and the tackle or
  interception that won it is paid for it).

Per player and season: PV/90 from passes and carries (shots are left out so the number is about
moving the ball, not finishing) and, apart, from defending; minutes from the match line-ups.

Also: how every shot's chance was made (chance_class(): penalty, corner, other set piece, counter,
high turnover, cutback, cross, through ball, solo / loose ball, other open play), per club for and
against -> pv/chances_<key>_<season>.js.

The two models are kept in %LOCALAPPDATA%/RSoccer/pv_models, named by a hash of everything they are fitted on
(training matches, their feature rows and labels, the parameters, MODEL_V, LightGBM's version): a publish whose
training seasons did not change only scores (the same numbers, byte for byte). --refit trains anew.

Output: pv/model.json (test results, repeatability, calibration) and
pv/<key>_<season>.js -> window.LL_PV[key][season]["Team @@ Player"] =
    [mins, pv_moves, pv_all, n_moves, pv_def, n_def, moves by zone (24), defending by zone (24)]
(zones: 6 bands along the pitch x 4 across, in thousandths; pv_all = moves + shots, defending apart).
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import os
import re
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rs_common  # noqa: E402

rs_common.console_utf8()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def live_leagues():
    """Every live competition (leagues/<key>/league.json), so a new league needs no change here."""
    return [lg["key"] for lg in rs_common.leagues("live", ROOT)]


LEAGUES = live_leagues()
# competitions whose actions have no time (Ligat HaAl: Sofascore per-player lists): their order is made up, so no
# "move before the shot" is written for them (an empty file each, so the Match Centre says so instead of a 404)
UNTIMED = {lg["key"] for lg in rs_common.leagues("live", ROOT) if lg.get("events_source") == "sofascore"}
TRAIN = {"2022-23", "2023-24", "2024-25"}
TEST = "2025-26"
HORIZON = 10
GX, GY = 16, 12

FEATURES = ["type_pass", "type_carry", "type_shot", "ok", "x", "y", "ex", "ey", "dist0", "ang0", "dist1", "ang1",
            "dx", "cross", "through", "prog", "prev_none", "prev_same", "prev_type", "prev_ok", "prev_ex", "prev_ey", "dt",
            "type_def", "def_sub", "win"]

# ---------------------------------------------------------------- raw WhoScored files (the defending)
SHOT_TYPES = {"MissedShots", "SavedShot", "ShotOnPost", "BlockedShot", "Goal"}     # as the builders' xg_model.py
# defending: event type -> sub-type (Save is a keeper save, or a block with "OutfielderBlock")
DEF_SUB = {"Tackle": 1, "Interception": 2, "BallRecovery": 3, "BlockedPass": 4, "Clearance": 5, "Aerial": 6,
           "KeeperPickup": 7, "Claim": 7, "Punch": 7, "KeeperSweeper": 7, "Smother": 7, "Challenge": 8}
WINS = {1, 2, 3, 7}            # these win the ball when they work (a block or a clearance need not)
ALWAYS_OK = {2, 3, 4, 7, 9}    # the feed marks them, they have no failed form worth reading
CACHE = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "RSoccer", "pv_raw")
RAW_V = 2          # 2: names spelled out before the accents go (ascii_name: "Højlund" -> "Hojlund", was "Hjlund")
MODEL_CACHE = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "RSoccer", "pv_models")
MODEL_V = 1        # change it when the meaning of a feature or a label changes without the numbers showing it


def raw_dirs():
    """league key -> folder of the raw scrapes (<repo>/<pkg>/matches), from leagues/<key>/league.json."""
    out = {}
    for key in LEAGUES:
        p = os.path.join(ROOT, "leagues", key, "league.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                lg = json.load(fh)
            if lg.get("source") and lg.get("pkg"):
                out[key] = os.path.normpath(os.path.join(ROOT, lg["source"], "..", lg["pkg"], "matches"))
    return out


def fold_name(n):
    """The match files' spelling of a raw WhoScored name (the builders' xg_model.ascii_name)."""
    return rs_common.ascii_name(n)


def write_atomic(path, text):
    """Write a whole file at once (a run cut off never leaves half a file the site would load), LF line ends."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(tmp, path)


def fit_or_load(lgb, Xtr, ystr, yctr, params, train_ids, refit=False):
    """(P(score) booster, P(concede) booster, "cached" | "trained"). The boosters are saved under a hash of what they
    are fitted on, so a run with the same training data loads them instead of fitting (LightGBM's text model
    keeps every number exactly: the predictions are the same to the last bit)."""
    h = hashlib.sha1(json.dumps([MODEL_V, lgb.__version__, params, FEATURES, sorted(train_ids)]).encode("utf-8"))
    for a in (Xtr, ystr, yctr):
        h.update(np.ascontiguousarray(a).tobytes())
    key = h.hexdigest()[:16]
    paths = [os.path.join(MODEL_CACHE, f"{key}_{lab}.txt") for lab in ("score", "concede")]
    if not refit and all(os.path.exists(p) for p in paths):
        try:
            return lgb.Booster(model_file=paths[0]), lgb.Booster(model_file=paths[1]), "cached"
        except Exception as e:      # noqa: BLE001  (a damaged file: fit again)
            print("model cache unreadable, fitting again:", e)
    boosters = [lgb.LGBMClassifier(**params).fit(Xtr, y).booster_ for y in (ystr, yctr)]
    os.makedirs(MODEL_CACHE, exist_ok=True)
    for b, p in zip(boosters, paths):
        b.save_model(p + ".tmp")
        os.replace(p + ".tmp", p)
    old = sorted(glob.glob(os.path.join(MODEL_CACHE, "*_score.txt")), key=os.path.getmtime)[:-3]
    for p in old:                  # keep the newest three models
        for q in (p, p[:-len("_score.txt")] + "_concede.txt"):
            if os.path.exists(q):
                os.remove(q)
    return boosters[0], boosters[1], "trained"


def raw_tokens(path):
    """The raw file's events in their own order, as the match file's builder reads them:
    ["P"|"T"|"S", period, seconds, playerId] for each pass, take-on and shot (the same events, in the same
    order, as the match file's passes / dribbles / shots), and
    ["D", period, seconds, playerId, sub, side, x, y, ok] for each defending action.
    None for a match saved from FotMob alone."""
    with open(path, encoding="utf-8") as fh:
        md = json.load(fh)
    if "whoscored" not in (md.get("_sources") or ["whoscored"]):
        return None
    side_of = {md.get("home", {}).get("teamId"): "home", md.get("away", {}).get("teamId"): "away"}
    names = {}
    for sd in ("home", "away"):
        for q in md.get(sd, {}).get("players", []):
            names[str(q.get("playerId"))] = fold_name(q.get("name"))
    tok = []
    for ev in md.get("events", []):
        side = side_of.get(ev.get("teamId"))
        per = ev.get("period", {})
        per = per.get("value") if isinstance(per, dict) else None
        if side is None or per not in (1, 2, 3, 4):      # 5 = shoot-out, 14/16 = before / after the game
            continue
        ty = ev.get("type", {})
        ty = ty.get("displayName") if isinstance(ty, dict) else ""
        t = (ev.get("minute") or 0) * 60 + (ev.get("second") or 0)
        pid = ev.get("playerId")
        if ty in SHOT_TYPES:
            quals = {q.get("type", {}).get("displayName", "") for q in ev.get("qualifiers", [])}
            if ty == "Goal" and (ev.get("isOwnGoal") or "OwnGoal" in quals):
                continue                    # not in the match file's shots either
            tok.append(["S", per, t, pid])
        elif ty == "Pass":
            tok.append(["P", per, t, pid])
        elif ty == "TakeOn":
            tok.append(["T", per, t, pid])
        elif (ty in DEF_SUB or ty == "Save") and ev.get("x") is not None:
            sub = DEF_SUB.get(ty)
            if ty == "Save":
                quals = {q.get("type", {}).get("displayName", "") for q in ev.get("qualifiers", [])}
                sub = 9 if "OutfielderBlock" in quals else 7
            ok = sub in ALWAYS_OK or (sub != 8 and ev.get("outcomeType", {}).get("displayName") == "Successful")
            tok.append(["D", per, t, pid, sub, side, round(ev["x"], 1), round(ev["y"], 1), int(ok)])
    return {"v": RAW_V, "tok": tok, "names": names}


def cached_tokens(key, mid, raw_index):
    """raw_tokens() of one match, from the cache when the raw file has not changed since."""
    src = raw_index.get(mid)
    if not src:
        return None
    st = os.stat(src)
    cp = os.path.join(CACHE, key, mid + ".json")
    if os.path.exists(cp):
        try:
            with open(cp, encoding="utf-8") as fh:
                c = json.load(fh)
            if c.get("v") == RAW_V and c.get("size") == st.st_size and c.get("mtime") == int(st.st_mtime):
                return c.get("data")
        except (OSError, ValueError):
            pass
    try:
        data = raw_tokens(src)
    except (OSError, ValueError):
        return None
    os.makedirs(os.path.dirname(cp), exist_ok=True)
    tmp = cp + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"v": RAW_V, "size": st.st_size, "mtime": int(st.st_mtime), "data": data}, fh, separators=(",", ":"))
    os.replace(tmp, cp)
    return data


# ---------------------------------------------------------------- loading
def unpack(d):
    """Same as site/match.js unpack(): {_k,_v} record lists, names by index, 0/1 booleans."""
    if not isinstance(d, dict) or "_n" not in d:
        return d
    names, bools, nk = d["_n"], set(d.get("_b", [])), set(d.get("_nk", []))

    def un(o):
        if isinstance(o, list):
            return [un(x) for x in o]
        if not isinstance(o, dict):
            return o
        if "_k" in o and "_v" in o:
            out = []
            for row in o["_v"]:
                r = {}
                for k, v in zip(o["_k"], row):
                    if k in nk and isinstance(v, int) and not isinstance(v, bool):
                        v = names[v]
                    elif k in bools and v in (0, 1):
                        v = v == 1
                    else:
                        v = un(v)
                    r[k] = v
                out.append(r)
            return out
        return {k: un(v) for k, v in o.items() if k not in ("_n", "_b", "_nk")}
    return un(d)


def season_of_matches(key):
    """match id -> season, from the season bundles <key>/data/<season>.js (played matches only)."""
    out = {}
    for path in glob.glob(os.path.join(ROOT, key, "data", "20*.js")):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                m = re.match(r'window\.LL_DATA\.seasons\["([^"]+)"\]=(\{.*\});?\s*$', line)
                if m:
                    for r in json.loads(m.group(2)).get("matches", []):
                        if r.get("played"):
                            out[str(r["id"])] = m.group(1)
    return out


def load_matches():
    dirs = raw_dirs()
    for key in LEAGUES:
        seasons = season_of_matches(key)
        raw_index = {}
        if key in dirs and os.path.isdir(dirs[key]):
            for f in glob.glob(os.path.join(dirs[key], "*", "*.json")):
                b = os.path.splitext(os.path.basename(f))[0]
                if b.isdigit():
                    raw_index[b] = f
        for path in sorted(glob.glob(os.path.join(ROOT, key, "matches_detail", "*.js"))):
            mid = os.path.splitext(os.path.basename(path))[0]
            if mid not in seasons:
                continue
            with open(path, encoding="utf-8") as fh:
                txt = fh.read()
            D = unpack(json.loads(txt[txt.index("=") + 1:].strip().rstrip(";")))
            D["_raw"] = cached_tokens(key, mid, raw_index)
            yield key, seasons[mid], mid, D


# ---------------------------------------------------------------- actions
def periods(L):
    """Period number per event of one list. Each list is stored in match order and the clock restarts
    at 45:00 (and 90:00 for extra time), so a step back of more than a minute starts a new period. A
    list with no such step (few dribbles, say) falls back to the clock: from 45:00 on is period 2."""
    t = [e["min"] * 60 + (e.get("sec") or 0) for e in L]
    if any(b < a - 60 for a, b in zip(t, t[1:])):
        out, p = [], 1
        for i, x in enumerate(t):
            if i and x < t[i - 1] - 60:
                p += 1
            out.append(p)
        return out
    return [1 if x < 45 * 60 else 2 for x in t]


def _act(kind, team, player, x, y, ex, ey, ok, cross=False, through=False, prog=False, **kw):
    a = {"kind": kind, "team": team, "player": player, "x": x, "y": y, "ex": ex, "ey": ey, "ok": ok,
         "cross": cross, "through": through, "prog": prog, "sub": 0, "win": False}
    a.update(kw)
    return a


def _on_ball(D):
    """The match file's passes, take-ons and shots as actions (None where the record can't be used)."""
    P = []
    for p in D.get("passes") or []:
        P.append(None if p.get("x") is None or p.get("ex") is None else _act(
            0, p["team"], p.get("player"), p["x"], p["y"], p["ex"], p["ey"], bool(p.get("ok")),
            bool(p.get("cross")), bool(p.get("through")), bool(p.get("prog"))))
    T = []
    for d in D.get("dribbles") or []:
        if d.get("x") is None:
            T.append(None)
            continue
        ok = bool(d.get("ok")) and (d.get("ex") is not None) and d["ex"] >= 0
        ex, ey = (d["ex"], d["ey"]) if ok else (d["x"], d["y"])
        T.append(_act(1, d["team"], d.get("player"), d["x"], d["y"], ex, ey, ok))
    S = []
    for j, s in enumerate(D.get("shots") or []):
        S.append(None if s.get("x") is None or s.get("sit") == "Own Goal" else _act(
            2, s["team"], s.get("player"), s["x"], s["y"], s["x"], s["y"], bool(s.get("goal")),
            xg=s.get("xg") or 0.0, sit=s.get("sit") or "Open Play", j=j))
    return P, T, S


def actions(D):
    """Match-ordered actions as dicts (coordinates in the acting team's own direction).
    "reset" marks the first action of a period and the first after a goal: no chain runs across those.
    With the raw file's tokens (D["_raw"]) the defending is in too ("defended": True); without them, or
    when they don't line up with the match file, the on-ball actions alone, timed by periods()."""
    P, T, S = _on_ball(D)
    R = D.get("_raw") or {}
    tok = R.get("tok")
    if tok and [sum(1 for x in tok if x[0] == c) for c in "PTS"] == [len(P), len(T), len(S)]:
        seq, it, pid_name = [], {"P": iter(P), "T": iter(T), "S": iter(S)}, {}
        names = R.get("names") or {}
        for x in tok:                      # the match file's names for the raw ids (its spelling)
            if x[0] != "D":
                a = next(it[x[0]])
                if a is not None and a["player"] and x[3] is not None:
                    pid_name.setdefault(str(x[3]), a["player"])
                seq.append((x[1], x[2], a))
            else:
                _, per, t, pid, sub, side, xx, yy, ok = x
                nm = pid_name.get(str(pid)) or names.get(str(pid))
                seq.append((per, t, _act(3, side, nm, xx, yy, xx, yy, bool(ok), sub=sub, win=bool(ok) and sub in WINS)))
        for i, (per, t, a) in enumerate(seq):       # names first seen after the defending action
            if a is not None and a["kind"] == 3 and a["player"] is None:
                a["player"] = names.get(str(tok[i][3]))
        ev = sorted([(per, t, i, a) for i, (per, t, a) in enumerate(seq) if a is not None], key=lambda e: (e[0], e[1], e[2]))
        defended = True
    else:
        per_of = {k: periods(D.get(k) or []) for k in ("passes", "dribbles", "shots")}
        ev = []
        for lst, k, tie in ((P, "passes", 0), (T, "dribbles", 0), (S, "shots", 1)):
            for j, a in enumerate(lst):
                if a is not None:
                    r = D[k][j]
                    ev.append((per_of[k][j], r["min"] * 60 + (r.get("sec") or 0), tie, a))
        ev.sort(key=lambda e: (e[0], e[1], e[2]))
        defended = False
    out = []
    for per, t, _, a in ev:
        a["t"], a["period"], a["defended"] = t, per, defended
        a["reset"] = not out or out[-1]["period"] != per or (out[-1]["kind"] == 2 and out[-1]["ok"])
        out.append(a)
    return out


def possession_starts(acts):
    """For each action, the index of the action that began its team's current possession. The ball
    changes hands with an on-ball action of the other side or a defending action that wins it (a block,
    clearance, aerial or failed challenge does not)."""
    start, owner, s0 = [], None, 0
    for i, a in enumerate(acts):
        if a["reset"]:
            owner, s0 = None, i
        if a["team"] != owner and (a["kind"] != 3 or a["win"]):
            owner, s0 = a["team"], i
        start.append(s0 if a["team"] == owner else i)
    return start


CLASSES = ["pen", "corner", "setpiece", "counter", "high", "cutback", "cross", "through", "solo", "open"]


def chance_class(acts, i, start):
    """How the chance of shot i was made (CLASSES). Set pieces from the shot's own situation; a counter
    = the ball won in the team's own half and the shot within 15 s (or WhoScored's "fast break"); a high
    turnover = won in the opponent's half (x 60+) and the shot within 15 s; otherwise the team's last
    pass in the 6 s before the shot: a cutback (from the byline area wide of the posts, played back to
    the middle of the box), a cross, a through ball, another pass ("open"); no such pass = solo / loose ball."""
    a = acts[i]
    sit = a.get("sit") or "Open Play"
    if sit == "Penalty":
        return "pen"
    if sit == "Corner":
        return "corner"
    if sit in ("Free Kick", "Set Piece"):
        return "setpiece"
    s0 = acts[start[i]]
    quick = s0["period"] == a["period"] and a["t"] - s0["t"] <= 15 and start[i] != i
    # won = the possession began by taking the ball: a defending action, or the first touch after the other
    # side's failed pass / take-on (not a throw-in, goal kick or free kick after the ball went dead)
    before = acts[start[i] - 1] if start[i] > 0 and not s0["reset"] else None
    won = s0["kind"] == 3 or (before is not None and before["team"] != a["team"] and before["kind"] in (0, 1)
                              and not before["ok"] and s0["t"] - before["t"] <= 3)
    if sit == "Fast Break" or (quick and won and s0["x"] < 50):
        return "counter"
    if quick and won and s0["x"] >= 60:
        return "high"
    for j in range(i - 1, start[i] - 1, -1):
        b = acts[j]
        if b["period"] != a["period"] or a["t"] - b["t"] > 6:
            break
        if b["team"] == a["team"] and b["kind"] == 0 and b["ok"]:
            wide = abs(b["y"] - 50)
            if b["x"] >= 85 and wide >= 9 and b["ex"] <= b["x"] - 2 and b["ex"] >= 83 and abs(b["ey"] - 50) < min(wide, 19):
                return "cutback"
            if b["cross"]:
                return "cross"
            if b["through"]:
                return "through"
            return "open"
    return "solo"


def dist_ang(x, y):
    # WhoScored 0-100 on both axes, pitch ~105 x 68 m, goal centre at (100, 50)
    dx, dy = (100 - x) * 1.05, (50 - y) * 0.68
    return math.hypot(dx, dy), abs(math.atan2(dy, dx))


def match_table(D):
    """(features [n x F], y_score [n], y_concede [n], actions) for one match."""
    acts = actions(D)
    n = len(acts)
    X = np.zeros((n, len(FEATURES)), dtype=np.float32)
    ys, yc = np.zeros(n, dtype=np.int8), np.zeros(n, dtype=np.int8)
    goals = [(i, a["team"]) for i, a in enumerate(acts) if a["kind"] == 2 and a["ok"]]
    for i, a in enumerate(acts):
        d0, g0 = dist_ang(a["x"], a["y"])
        d1, g1 = dist_ang(a["ex"], a["ey"])
        row = [a["kind"] == 0, a["kind"] == 1, a["kind"] == 2, a["ok"], a["x"], a["y"], a["ex"], a["ey"], d0, g0, d1, g1,
               a["ex"] - a["x"], a["cross"], a["through"], a["prog"]]
        tail = [a["kind"] == 3, a["sub"], a["win"]]
        if a["reset"]:
            row += [1, 0, -1, 0, 50, 50, 0]
        else:
            p = acts[i - 1]
            same = p["team"] == a["team"]
            pex, pey = (p["ex"], p["ey"]) if same else (100 - p["ex"], 100 - p["ey"])
            row += [0, same, p["kind"], p["ok"], pex, pey, min(a["t"] - p["t"], 120)]
        X[i] = row + tail
        for gi, gt in goals:
            if i <= gi < i + HORIZON and acts[gi]["period"] == a["period"]:
                if gt == a["team"]:
                    ys[i] = 1
                else:
                    yc[i] = 1
    return X, ys, yc, acts


# ---------------------------------------------------------------- baselines
def zone(x, y):
    return int(min(max(y, 0), 99.999) / 100 * GY) * GX + int(min(max(x, 0), 99.999) / 100 * GX)


def rate_table(keys, y, min_n=50):
    num, den = defaultdict(int), defaultdict(int)
    for k, v in zip(keys, y):
        num[k] += int(v)
        den[k] += 1
    prior = float(np.mean(y))
    return {k: (num[k] + prior * 20) / (den[k] + 20) for k in den if den[k] >= min_n}, prior


def apply_rates(tab, keys):
    t, prior = tab
    return np.array([t.get(k, prior) for k in keys])


def auc(y, p):
    from sklearn.metrics import roc_auc_score
    return float(roc_auc_score(y, p))


def scores(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return {"auc": round(auc(y, p), 4), "brier": round(float(np.mean((p - y) ** 2)), 6),
            "log_loss": round(float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))), 5)}


def calibration(y, p, bins=10):
    order = np.argsort(p)
    return [{"predicted": round(float(p[c].mean()), 4), "observed": round(float(y[c].mean()), 4), "n": int(len(c))}
            for c in np.array_split(order, bins)]


# ---------------------------------------------------------------- values
def action_values(acts, ps, pc, start_value):
    """VAEP-style: change in P(score) minus change in P(concede), from the acting team's side.
    Within a possession the change is from the action before. The first action after the ball
    changes hands is measured against an average possession that starts on the same spot
    (start_value, by zone, from the train seasons) and not against the opponent's last action:
    the tackle, interception or save that won the ball is not in the data, so whoever touched
    the ball next would otherwise be paid for the opponent's chance going away (keepers most)."""
    v = np.zeros(len(acts))
    for i, a in enumerate(acts):
        if a["reset"]:
            continue                      # a kick-off: nothing before it to compare with
        p = acts[i - 1]
        if a["defended"] and fresh(acts, i):
            # the first touch after winning the ball (a keeper's throw after a save, a pass after a tackle):
            # the winning is paid to the defending action; the move is measured from where a possession
            # there usually stands, as without the defending (else a keeper's kick earns the save's danger)
            v[i] = (ps[i] - pc[i]) - start_value(a["x"], a["y"])
        elif p["team"] == a["team"]:
            v[i] = (ps[i] - ps[i - 1]) - (pc[i] - pc[i - 1])
        elif a["defended"]:
            # the other side acted last: its chance to score is ours to concede, and the other way round (VAEP)
            v[i] = (ps[i] - pc[i - 1]) - (pc[i] - ps[i - 1])
        else:
            v[i] = (ps[i] - pc[i]) - start_value(a["x"], a["y"])
    return v


def fresh(acts, i):
    """Is action i the first on-ball action of a possession that start_value() measures from? After the other
    side's action in a match without the defending; after the team's own ball-winning action in one with it."""
    a = acts[i]
    if not i or a["reset"] or a["kind"] == 3:
        return False
    p = acts[i - 1]
    if a["defended"]:
        # also the restart after the other side's shot (goal kick, keeper's throw): its miss is not ours to earn
        return (p["team"] == a["team"] and p["kind"] == 3 and p["win"]) or (p["team"] != a["team"] and p["kind"] == 2)
    return p["team"] != a["team"]


def start_values(tables, preds):
    """Mean P(score) - P(concede) of the first action of a possession, per 16 x 12 zone."""
    num, den = defaultdict(float), defaultdict(int)
    for t, (ps, pc) in zip(tables, preds):
        acts = t[7]
        for i, a in enumerate(acts):
            if fresh(acts, i):
                z = zone(a["x"], a["y"])
                num[z] += ps[i] - pc[i]
                den[z] += 1
    overall = sum(num.values()) / max(sum(den.values()), 1)
    tab = {z: (num[z] + overall * 20) / (den[z] + 20) for z in den}
    return lambda x, y: tab.get(zone(x, y), overall)


def minutes(D):
    out = {}
    for t in ("home", "away"):
        L = (D.get("lineups") or {}).get(t) or {}
        for q in (L.get("starters") or []) + (L.get("subs") or []):
            if q.get("mins"):
                out[(D[t]["name"], q["name"])] = q["mins"]
    return out


def repeatability(tab, a, b, idx, floor=900):
    """Correlation of a player's per-90 value in season a and in season b (floor minutes in both)."""
    xs = defaultdict(dict)
    for (key, season, team, name), r in tab.items():
        if r[0] >= floor and season in (a, b):
            xs[(key, name)][season] = r[idx] / r[0] * 90
    pairs = np.array([[v[a], v[b]] for v in xs.values() if a in v and b in v])
    if len(pairs) < 30:
        return None
    return {"players": int(len(pairs)), "r": round(float(np.corrcoef(pairs[:, 0], pairs[:, 1])[0, 1]), 3)}


CHAIN_MAX = 12


def chain_of(acts, i, start, v, cls):
    """The move before shot i (a goal or a chance of 0.1 xG or more): its possession's actions (the last CHAIN_MAX), in the shooting team's direction.
    Each action: [kind, own side 1/0, player, x, y, ex, ey, ok, value x1000, sub-type, seconds before the shot]."""
    a = acts[i]
    lo = max(start[i], i - CHAIN_MAX + 1)
    # a defending action of the other side just before the possession (the ball lost), for context
    if start[i] > 0 and acts[start[i] - 1]["team"] != a["team"] and lo == start[i] and acts[start[i] - 1]["period"] == a["period"]:
        lo = start[i] - 1
    out = []
    for b in acts[lo:i + 1]:
        own = b["team"] == a["team"]
        f = (lambda q: int(round(q))) if own else (lambda q: int(round(100 - q)))
        out.append([b["kind"], int(own), b["player"] or "", f(b["x"]), f(b["y"]), f(b["ex"]), f(b["ey"]), int(bool(b["ok"])),
                    0, b["sub"], a["t"] - b["t"]])
    for k, idx in enumerate(range(lo, i + 1)):
        out[k][8] = int(round(float(v[idx]) * 1000))
    return {"j": a.get("j"), "c": cls, "a": out}


def chance_reliability(ch, seasons=("2022-23", "2023-24", "2024-25", "2025-26")):
    """Per class: how repeatable a club's xG per game from it is, for and against. Each club's games are split
    in two halves by opponent; the correlation of the halves, stepped up to a whole season (Spearman-Brown)."""
    import zlib
    out = {}
    for c in CLASSES:
        for side in ("f", "a"):
            pairs = []
            for (key, season), C in ch.items():
                if season not in seasons or key == "ucl":
                    continue
                acc = defaultdict(lambda: [[0.0, set()], [0.0, set()]])
                for own, opp, mid, cl, xg in C["half"]:
                    team, other = (own, opp) if side == "f" else (opp, own)
                    h = zlib.crc32((season + min(team, other) + max(team, other)).encode()) % 2
                    acc[team][h][1].add(mid)
                    if cl == c:
                        acc[team][h][0] += xg
                pairs += [[x[0][0] / len(x[0][1]), x[1][0] / len(x[1][1])] for x in acc.values() if x[0][1] and x[1][1]]
            if len(pairs) > 30:
                p = np.array(pairs)
                r = float(np.corrcoef(p[:, 0], p[:, 1])[0, 1])
                out[f"{c}_{side}"] = round(2 * r / (1 + r), 2) if r > -1 else None
    return out


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true", help="fit and test only; write nothing")
    ap.add_argument("--refit", action="store_true", help="fit the two models again, whatever is saved")
    ap.add_argument("--past-seasons", action="store_true", help="rewrite past seasons' files too (frozen otherwise)")
    args = ap.parse_args()
    if args.past_seasons:
        rs_common.allow_past_seasons()
    import warnings
    warnings.filterwarnings("ignore", message="X does not have valid feature names")
    import lightgbm as lgb

    tables = []
    for key, season, mid, D in load_matches():
        X, ys, yc, acts = match_table(D)
        if len(acts):
            tables.append((key, season, mid, D, X, ys, yc, acts))
    tr = [t for t in tables if t[1] in TRAIN]
    te = [t for t in tables if t[1] == TEST]
    Xtr, Xte = np.vstack([t[4] for t in tr]), np.vstack([t[4] for t in te])
    ystr, yste = np.concatenate([t[5] for t in tr]), np.concatenate([t[5] for t in te])
    yctr, ycte = np.concatenate([t[6] for t in tr]), np.concatenate([t[6] for t in te])
    print(f"matches {len(tables)} (train {len(tr)}, test {len(te)}); actions train {len(Xtr):,}, test {len(Xte):,}")

    params = dict(n_estimators=400, learning_rate=0.05, num_leaves=63, min_child_samples=200, subsample=0.8,
                  subsample_freq=1, colsample_bytree=0.8, random_state=0, verbose=-1)
    import time
    t0 = time.time()
    m_s, m_c, how = fit_or_load(lgb, Xtr, ystr, yctr, params, [t[2] for t in tr], args.refit)
    print(f"models {how} ({time.time() - t0:.0f} s)")

    # baselines, fitted on train: one goal rate per 2 m distance band, and one per 16 x 12 zone
    fi = {f: i for i, f in enumerate(FEATURES)}
    dist_key = lambda X: (X[:, fi["dist0"]] // 2).astype(int)
    zone_key = lambda X: [zone(x, y) for x, y in zip(X[:, fi["x"]], X[:, fi["y"]])]
    res = {"train_seasons": sorted(TRAIN), "test_season": TEST, "horizon_actions": HORIZON,
           "train_actions": int(len(Xtr)), "test_actions": int(len(Xte)), "test_matches": len(te)}
    for lab, ytr, yte, m in (("score", ystr, yste, m_s), ("concede", yctr, ycte, m_c)):
        p = m.predict(Xte)
        res[lab] = {
            "rate": round(float(yte.mean()), 5),
            "model": scores(yte, p),
            "zone": scores(yte, apply_rates(rate_table(zone_key(Xtr), ytr), zone_key(Xte))),
            "distance": scores(yte, apply_rates(rate_table(dist_key(Xtr), ytr), dist_key(Xte))),
            "constant": scores(yte, np.full(len(yte), ytr.mean())),
            "calibration": calibration(yte, p)}
        print(lab, json.dumps({k: v for k, v in res[lab].items() if k != "calibration"}))
        for c in res[lab]["calibration"]:
            print(f"   predicted {c['predicted']:.4f}  observed {c['observed']:.4f}")

    # player values: one model scores every season (train seasons are in-sample, said so in model.json)
    preds = [(m_s.predict(t[4]), m_c.predict(t[4])) for t in tables]
    sv = start_values([t for t in tables if t[1] in TRAIN], [p for t, p in zip(tables, preds) if t[1] in TRAIN])
    tab = defaultdict(lambda: [0, 0.0, 0.0, 0, 0.0, 0, [0.0] * 24, [0.0] * 24])
    ch = defaultdict(lambda: {"m": defaultdict(int), "f": defaultdict(lambda: defaultdict(lambda: [0, 0.0, 0])),
                              "a": defaultdict(lambda: defaultdict(lambda: [0, 0.0, 0])), "half": [],
                              "w": {}, "wx": defaultdict(float), "op": defaultdict(int), "wm": defaultdict(int)})
    defended = defaultdict(lambda: [0, 0])
    chains = defaultdict(list)
    for (key, season, mid, D, X, ys, yc, acts), (ps, pc) in zip(tables, preds):
        v = action_values(acts, ps, pc, sv)
        mins = minutes(D)
        side = {"home": D["home"]["name"], "away": D["away"]["name"]}
        defended[(key, season)][0] += 1
        defended[(key, season)][1] += bool(acts and acts[0]["defended"])
        seen = set()
        for a, val in zip(acts, v):
            if not a["player"]:
                continue
            k = (key, season, side[a["team"]], a["player"])
            r = tab[k]
            if k not in seen:
                seen.add(k)
                r[0] += mins.get((side[a["team"]], a["player"]), 0)
            z = min(5, int(max(a["x"], 0) / 100 * 6)) + 6 * min(3, int(max(a["y"], 0) / 100 * 4))
            if a["kind"] == 3:
                r[4] += val
                r[5] += 1
                r[7][z] += val
            else:
                r[2] += val
                if a["kind"] != 2:
                    r[1] += val
                    r[3] += 1
                    r[6][z] += val
        # how each chance was made, per club, for and against
        C = ch[(key, season)]
        # where each club wins the ball (12 x 8 zones in its own direction) and how many passes the other side made
        if acts and acts[0]["defended"]:
            for a in acts:
                t = side[a["team"]]
                if a["kind"] == 3 and a["win"] and a["sub"] in (1, 2, 3):
                    w = C["w"].setdefault(t, [0] * 96)
                    w[min(11, int(max(a["x"], 0) / 100 * 12)) + 12 * min(7, int(max(a["y"], 0) / 100 * 8))] += 1
                    C["wx"][t] += a["x"]
                elif a["kind"] == 0:
                    C["op"][side["away" if a["team"] == "home" else "home"]] += 1
            for t in ("home", "away"):
                C["wm"][side[t]] += 1
        for t in ("home", "away"):
            C["m"][side[t]] += 1
        st = possession_starts(acts)
        for i, a in enumerate(acts):
            if a["kind"] != 2:
                continue
            c = chance_class(acts, i, st)
            own, opp = side[a["team"]], side["away" if a["team"] == "home" else "home"]
            for row in (C["f"][own][c], C["a"][opp][c]):
                row[0] += 1
                row[1] += a.get("xg") or 0.0
                row[2] += int(a["ok"])
            C["half"].append((own, opp, mid, c, a.get("xg") or 0.0))
            if key in UNTIMED:
                chains.setdefault((key, mid), [])
            elif a["ok"] or (a.get("xg") or 0) >= 0.1:     # goals and real chances: what the Match Centre lists
                chains[(key, mid)].append(chain_of(acts, i, st, v, c))
    res["repeatability"] = {f"{a}->{b}": {"pv_moves": repeatability(tab, a, b, 1), "pv_all": repeatability(tab, a, b, 2),
                                          "pv_def": repeatability(tab, a, b, 4)}
                            for a, b in (("2023-24", "2024-25"), ("2024-25", "2025-26"))}
    print("repeatability", json.dumps(res["repeatability"]))
    imp = sorted(zip(FEATURES, m_s.feature_importance("gain")), key=lambda t: -t[1])
    res["top_features_score"] = [f for f, _ in imp[:8]]
    print("top features", res["top_features_score"])

    res["defending_in"] = {f"{k}_{s}": f"{d[1]}/{d[0]}" for (k, s), d in sorted(defended.items())}
    print("matches with the defending:", json.dumps(res["defending_in"]))
    for idx, lab in ((1, "moves"), (4, "defending")):
        rows = [(k, r[0], r[idx] / r[0] * 90) for k, r in tab.items() if r[0] >= 900 and k[1] == TEST and k[0] != "ucl"]
        print(f"top PV/90 ({lab}), {TEST} league, 900+ min:")
        for k, mins, v in sorted(rows, key=lambda t: -t[2])[:12]:
            print(f"   {k[3]:<26}{k[2]:<24}{v:.3f}")
    res["chances"] = chance_reliability(ch)
    print("chances, how much of a club's season figure is repeatable (split-half, Spearman-Brown):", json.dumps(res["chances"]))
    if args.report:
        return

    out_dir = os.path.join(ROOT, "pv")
    os.makedirs(out_dir, exist_ok=True)
    # past seasons are frozen (the user's rule, 2026-12-22): only each competition's newest season is written
    newest = {}
    for t in tables:
        newest[t[0]] = max(newest.get(t[0], t[1]), t[1])
    season_of = {(t[0], t[2]): t[1] for t in tables}
    keep = lambda key, season, path: rs_common.frozen(season, newest.get(key)) and os.path.exists(path)
    write_atomic(os.path.join(out_dir, "model.json"), json.dumps(res, indent=1))
    by_file = defaultdict(dict)
    for (key, season, team, name), (mins, mv, al, n, df, ndf, gm, gd) in tab.items():
        by_file[(key, season)][team + " @@ " + name] = [mins, round(mv, 3), round(al, 3), n, round(df, 3), ndf,
                                                        [round(x * 1000) for x in gm], [round(x * 1000) for x in gd]]
    for (key, season), d in sorted(by_file.items()):
        if keep(key, season, os.path.join(out_dir, f"{key}_{season}.js")):
            continue
        write_atomic(os.path.join(out_dir, f"{key}_{season}.js"),
                     "window.LL_PV=window.LL_PV||{};window.LL_PV[%s]=window.LL_PV[%s]||{};window.LL_PV[%s][%s]=%s;\n" % (
                         json.dumps(key), json.dumps(key), json.dumps(key), json.dumps(season),
                         json.dumps(d, separators=(",", ":"), ensure_ascii=False)))
    for (key, season), C in sorted(ch.items()):
        if keep(key, season, os.path.join(out_dir, f"chances_{key}_{season}.js")):
            continue
        lg = defaultdict(lambda: [0, 0.0, 0])
        for team in C["f"]:
            for c, r in C["f"][team].items():
                for j in range(3):
                    lg[c][j] += r[j]
        rnd = lambda d: {c: [r[0], round(r[1], 2), r[2]] for c, r in d.items()}
        out = {"c": CLASSES, "games": sum(C["m"].values()) // 2, "lg": rnd(lg),
               "t": {team: {"m": C["m"][team], "f": rnd(C["f"][team]), "a": rnd(C["a"][team])} for team in sorted(C["m"])}}
        # ball wins: per club the 96 zones, its mean height (0-100) and the other side's passes, over wm games
        for team, w in C["w"].items():
            if team in out["t"] and sum(w):
                out["t"][team].update({"w": w, "wx": round(C["wx"][team] / sum(w), 1), "op": C["op"][team], "wm": C["wm"][team]})
        write_atomic(os.path.join(out_dir, f"chances_{key}_{season}.js"),
                     "window.LL_CH=window.LL_CH||{};window.LL_CH[%s]=window.LL_CH[%s]||{};window.LL_CH[%s][%s]=%s;\n" % (
                         json.dumps(key), json.dumps(key), json.dumps(key), json.dumps(season),
                         json.dumps(out, separators=(",", ":"), ensure_ascii=False)))
    # the move before every shot, one file per match (written only when it changed)
    n_ch = 0
    for (key, mid), lst in chains.items():
        if keep(key, season_of.get((key, mid)), os.path.join(out_dir, "chains", key, mid + ".js")):
            continue
        names = []
        for c in lst:
            for a in c["a"]:
                nm = a[2]
                if nm not in names:
                    names.append(nm)
                a[2] = names.index(nm)
        d = os.path.join(out_dir, "chains", key)
        os.makedirs(d, exist_ok=True)
        txt = "window.LL_CHAIN=window.LL_CHAIN||{};window.LL_CHAIN[%s]=%s;\n" % (
            json.dumps(mid), json.dumps({"n": names, "s": lst}, separators=(",", ":"), ensure_ascii=False))
        fp = os.path.join(d, mid + ".js")
        old = None
        if os.path.exists(fp):
            with open(fp, encoding="utf-8") as fh:
                old = fh.read()
        if old != txt:
            write_atomic(fp, txt)
            n_ch += 1
    print(f"wrote pv/model.json, {len(by_file)} season files, {len(ch)} chance files, {n_ch} of {len(chains)} chain files changed")


if __name__ == "__main__":
    main()
