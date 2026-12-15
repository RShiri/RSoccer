"""Possession value: what each pass, carry and shot does to the chance of scoring and of conceding.

    py tools/possession_value.py            # fit, test, write pv/ for the site
    py tools/possession_value.py --report   # fit and test only, write nothing

The xT the league repos already compute ("xt_added_p90" in Player Lab) values a zone of the pitch.
Tested here on a season it never saw, the xT surface ranks actions no better than distance to goal
alone (both AUC ~0.70), and a lost ball costs nothing in it. This is the VAEP idea instead:

* Label: for every action, did the acting team score within its next 10 actions, and did it
  concede within them? (On-ball events from the RSoccer match files: passes, carries / take-ons,
  shots. Tackles, interceptions and clearances are not in the files, so defending without the
  ball earns nothing here.)
* Features: where the action starts and ends, distance and angle to goal at both ends, pass /
  carry / shot, whether it worked, cross / through ball / progressive, and the action before it
  (same team or not, where it ended, how long ago). No feature looks ahead: key pass and assist
  are left out because they are defined by what happened next.
* Two LightGBM classifiers, P(score) and P(concede), fitted on 2022-23 to 2024-25 of LaLiga, the
  Premier League and the Champions League (Serie A starts in 2026-27), tested on 2025-26.
* Value of an action = change in P(score) minus change in P(concede) from the action before
  (seen from the acting team, so a turnover is charged to whoever lost the ball).

Per player and season: PV/90 from passes and carries only (shots are left out so the number is
about moving the ball, not finishing), with minutes from the match line-ups.

Output: pv/model.json (test results, repeatability, calibration) and
pv/<key>_<season>.js -> window.LL_PV[key][season]["Team @@ Player"] = [mins, pv_moves, pv_all, n_moves].
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import re
import sys
from collections import defaultdict

import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAGUES = ["laliga", "epl", "seriea", "ucl"]
TRAIN = {"2022-23", "2023-24", "2024-25"}
TEST = "2025-26"
HORIZON = 10
GX, GY = 16, 12

FEATURES = ["type_pass", "type_carry", "type_shot", "ok", "x", "y", "ex", "ey", "dist0", "ang0", "dist1", "ang1",
            "dx", "cross", "through", "prog", "prev_none", "prev_same", "prev_type", "prev_ok", "prev_ex", "prev_ey", "dt"]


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
    for key in LEAGUES:
        seasons = season_of_matches(key)
        for path in sorted(glob.glob(os.path.join(ROOT, key, "matches_detail", "*.js"))):
            mid = os.path.splitext(os.path.basename(path))[0]
            if mid not in seasons:
                continue
            with open(path, encoding="utf-8") as fh:
                txt = fh.read()
            yield key, seasons[mid], mid, unpack(json.loads(txt[txt.index("=") + 1:].strip().rstrip(";")))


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


def actions(D):
    """Match-ordered on-ball actions as dicts (coordinates in the acting team's own direction).
    "reset" marks the first action of a period and the first after a goal: no chain runs across those."""
    ev = []
    P = {k: periods(D.get(k) or []) for k in ("passes", "dribbles", "shots")}
    for j, p in enumerate(D.get("passes") or []):
        if p.get("x") is None or p.get("ex") is None:
            continue
        ev.append((P["passes"][j], p["min"] * 60 + (p.get("sec") or 0), 0, 0, {
            "kind": 0, "team": p["team"], "player": p.get("player"), "x": p["x"], "y": p["y"], "ex": p["ex"], "ey": p["ey"],
            "ok": bool(p.get("ok")), "cross": bool(p.get("cross")), "through": bool(p.get("through")), "prog": bool(p.get("prog"))}))
    for j, d in enumerate(D.get("dribbles") or []):
        if d.get("x") is None:
            continue
        ok = bool(d.get("ok")) and (d.get("ex") is not None) and d["ex"] >= 0
        ex, ey = (d["ex"], d["ey"]) if ok else (d["x"], d["y"])
        ev.append((P["dribbles"][j], d["min"] * 60 + (d.get("sec") or 0), 0, 1, {
            "kind": 1, "team": d["team"], "player": d.get("player"), "x": d["x"], "y": d["y"], "ex": ex, "ey": ey,
            "ok": ok, "cross": False, "through": False, "prog": False}))
    for j, s in enumerate(D.get("shots") or []):
        if s.get("x") is None or s.get("sit") == "Own Goal":
            continue
        ev.append((P["shots"][j], s["min"] * 60 + (s.get("sec") or 0), 1, 2, {
            "kind": 2, "team": s["team"], "player": s.get("player"), "x": s["x"], "y": s["y"], "ex": s["x"], "ey": s["y"],
            "ok": bool(s.get("goal")), "cross": False, "through": False, "prog": False}))
    ev.sort(key=lambda e: (e[0], e[1], e[2]))
    out = []
    for per, t, _, _, a in ev:
        a["t"], a["period"] = t, per
        a["reset"] = not out or out[-1]["period"] != per or (out[-1]["kind"] == 2 and out[-1]["ok"])
        out.append(a)
    return out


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
        if a["reset"]:
            row += [1, 0, -1, 0, 50, 50, 0]
        else:
            p = acts[i - 1]
            same = p["team"] == a["team"]
            pex, pey = (p["ex"], p["ey"]) if same else (100 - p["ex"], 100 - p["ey"])
            row += [0, same, p["kind"], p["ok"], pex, pey, min(a["t"] - p["t"], 120)]
        X[i] = row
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
        if acts[i - 1]["team"] == a["team"]:
            v[i] = (ps[i] - ps[i - 1]) - (pc[i] - pc[i - 1])
        else:
            v[i] = (ps[i] - pc[i]) - start_value(a["x"], a["y"])
    return v


def start_values(tables, preds):
    """Mean P(score) - P(concede) of the first action of a possession, per 16 x 12 zone."""
    num, den = defaultdict(float), defaultdict(int)
    for t, (ps, pc) in zip(tables, preds):
        acts = t[7]
        for i, a in enumerate(acts):
            if i and not a["reset"] and acts[i - 1]["team"] != a["team"]:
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


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true", help="fit and test only; write nothing")
    args = ap.parse_args()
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
    m_s = lgb.LGBMClassifier(**params).fit(Xtr, ystr)
    m_c = lgb.LGBMClassifier(**params).fit(Xtr, yctr)

    # baselines, fitted on train: one goal rate per 2 m distance band, and one per 16 x 12 zone
    fi = {f: i for i, f in enumerate(FEATURES)}
    dist_key = lambda X: (X[:, fi["dist0"]] // 2).astype(int)
    zone_key = lambda X: [zone(x, y) for x, y in zip(X[:, fi["x"]], X[:, fi["y"]])]
    res = {"train_seasons": sorted(TRAIN), "test_season": TEST, "horizon_actions": HORIZON,
           "train_actions": int(len(Xtr)), "test_actions": int(len(Xte)), "test_matches": len(te)}
    for lab, ytr, yte, m in (("score", ystr, yste, m_s), ("concede", yctr, ycte, m_c)):
        p = m.predict_proba(Xte)[:, 1]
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
    preds = [(m_s.predict_proba(t[4])[:, 1], m_c.predict_proba(t[4])[:, 1]) for t in tables]
    sv = start_values([t for t in tables if t[1] in TRAIN], [p for t, p in zip(tables, preds) if t[1] in TRAIN])
    tab = defaultdict(lambda: [0, 0.0, 0.0, 0])
    for (key, season, mid, D, X, ys, yc, acts), (ps, pc) in zip(tables, preds):
        v = action_values(acts, ps, pc, sv)
        mins = minutes(D)
        side = {"home": D["home"]["name"], "away": D["away"]["name"]}
        seen = set()
        for a, val in zip(acts, v):
            if not a["player"]:
                continue
            k = (key, season, side[a["team"]], a["player"])
            r = tab[k]
            if k not in seen:
                seen.add(k)
                r[0] += mins.get((side[a["team"]], a["player"]), 0)
            r[2] += val
            if a["kind"] != 2:
                r[1] += val
                r[3] += 1
    res["repeatability"] = {f"{a}->{b}": {"pv_moves": repeatability(tab, a, b, 1), "pv_all": repeatability(tab, a, b, 2)}
                            for a, b in (("2023-24", "2024-25"), ("2024-25", "2025-26"))}
    print("repeatability", json.dumps(res["repeatability"]))
    imp = sorted(zip(FEATURES, m_s.booster_.feature_importance("gain")), key=lambda t: -t[1])
    res["top_features_score"] = [f for f, _ in imp[:8]]
    print("top features", res["top_features_score"])

    rows = [(k, r[0], r[1] / r[0] * 90) for k, r in tab.items() if r[0] >= 900 and k[1] == TEST and k[0] != "ucl"]
    print("top PV/90 (moves), 2025-26 league, 900+ min:")
    for k, mins, v in sorted(rows, key=lambda t: -t[2])[:15]:
        print(f"   {k[3]:<26}{k[2]:<24}{v:.3f}")
    if args.report:
        return

    out_dir = os.path.join(ROOT, "pv")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "model.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    by_file = defaultdict(dict)
    for (key, season, team, name), (mins, mv, al, n) in tab.items():
        by_file[(key, season)][team + " @@ " + name] = [mins, round(mv, 3), round(al, 3), n]
    for (key, season), d in sorted(by_file.items()):
        with open(os.path.join(out_dir, f"{key}_{season}.js"), "w", encoding="utf-8") as fh:
            fh.write("window.LL_PV=window.LL_PV||{};window.LL_PV[%s]=window.LL_PV[%s]||{};window.LL_PV[%s][%s]=%s;\n" % (
                json.dumps(key), json.dumps(key), json.dumps(key), json.dumps(season),
                json.dumps(d, separators=(",", ":"), ensure_ascii=False)))
    print(f"wrote pv/model.json and {len(by_file)} season files")


if __name__ == "__main__":
    main()
