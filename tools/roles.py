"""Player role scores: what kind of player is he, and how good at each role (percentile in his own competition).

    py tools/roles.py             # write roles/ for the site
    py tools/roles.py --report    # print the counts and each role's leaders, write nothing

Reads <key>/data/players_all.js of every live competition. Definitions (position groups, roles, metrics) are in
leagues/roles.json: change them there, not here.

A role score (0-100) is the mean percentile of its metrics, taken among the players of the same position group in the
same competition and season who played enough: floor = floor_frac of the most minutes anyone has, in steps of 45,
capped at floor_cap (so early in a season a short stay still counts, and a full season asks for floor_cap).
A player below the floor has no score. Goalkeepers and full-backs have none (no validated roles yet).

Output:
  roles/defs.js              window.LL_ROLE_DEFS = {threshold, groups: [{id, en, he, roles: [{id, en, he, note_*, metrics: [...]}]}]}
  roles/<key>_<season>.js    window.LL_ROLES[key][season] = {"_": {floor, max, n: {group: pool size}},
                                 "Team @@ Player": [group index, minutes, score role 1, 2, 3, [metric percentiles of role 1], [role 2], [role 3]]}
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rs_common  # noqa: E402

rs_common.console_utf8()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "roles")


def live_leagues():
    return [lg["key"] for lg in rs_common.leagues("live", ROOT)]


def load_defs(path=None):
    with open(path or os.path.join(ROOT, "leagues", "roles.json"), encoding="utf-8") as fh:
        return json.load(fh)


def read_players(key):
    """{season: [row dict, ...]} from <key>/data/players_all.js (window.LL_PSEASONS=...;)."""
    path = os.path.join(ROOT, key, "data", "players_all.js")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        txt = fh.read()
    body = txt[txt.index("window.LL_PSEASONS=") + len("window.LL_PSEASONS="):].rstrip().rstrip(";")
    data = json.loads(body)
    fields = data["fields"]
    return {s: [dict(zip(fields, r)) for r in o.get("rows", [])] for s, o in data["seasons"].items()}


def metric_value(p, m):
    """One metric of one player, higher = better (sign applied). None when it cannot be computed."""
    mins = p.get("mins") or 0
    if mins <= 0:
        return None
    if "ratio" in m:
        a, b = m["ratio"]
        v = (p.get(a) or 0) / max(p.get(b) or 0, 1)
    elif "sum" in m:
        v = sum((p.get(f) or 0) for f in m["sum"])
        if m.get("per90"):
            v = v / mins * 90
    else:
        raw = p.get(m["f"])
        if raw is None:
            return None
        v = raw / mins * 90 if m.get("per90") else raw
    return v * m.get("sign", 1)


def pct_rank(values):
    """Percentile 0-100 of each value among all (ties share the average rank)."""
    n = len(values)
    order = sorted(range(n), key=lambda i: values[i])
    out = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and values[order[j + 1]] == values[order[i]]:
            j += 1
        r = (i + j) / 2
        for t in range(i, j + 1):
            out[order[t]] = 100 * r / max(n - 1, 1)
        i = j + 1
    return out


def floor_for(rows, cfg):
    top = max((p.get("mins") or 0) for p in rows) if rows else 0
    f = round(top * cfg["floor_frac"] / 45) * 45
    return int(max(cfg["floor_min"], min(cfg["floor_cap"], f))), top


def score_season(rows, cfg):
    """{ 'Team @@ Player': [group index, mins, s1, s2, s3, [pcts], [pcts], [pcts]] , '_': meta } for one competition-season."""
    floor, top = floor_for(rows, cfg)
    res = {"_": {"floor": floor, "max": top, "n": {}}}
    for gi, g in enumerate(cfg["groups"]):
        pool = [p for p in rows if p.get("pos") in g["pos"] and (p.get("mins") or 0) >= floor]
        if len(pool) < cfg["min_pool"]:
            continue
        res["_"]["n"][g["id"]] = len(pool)
        per_role = []
        for role in g["roles"]:
            cols = []
            for m in role["metrics"]:
                vals = [metric_value(p, m) for p in pool]
                vals = [0.0 if v is None else v for v in vals]
                cols.append(pct_rank(vals))
            per_role.append(cols)
        for i, p in enumerate(pool):
            pcts = [[int(round(c[i])) for c in cols] for cols in per_role]
            scores = [int(round(sum(c[i] for c in cols) / len(cols))) for cols in per_role]
            res[f"{p['team']} @@ {p['name']}"] = [gi, int(p["mins"]), *scores, *pcts]
    return res


def js_for(key, season, data):
    k, s = json.dumps(key), json.dumps(season)
    return (f"window.LL_ROLES=window.LL_ROLES||{{}};window.LL_ROLES[{k}]=window.LL_ROLES[{k}]||{{}};"
            f"window.LL_ROLES[{k}][{s}]={json.dumps(data, ensure_ascii=False, separators=(',', ':'))};\n")


def defs_js(cfg):
    keep = {"threshold": cfg["threshold"], "groups": cfg["groups"]}
    return "window.LL_ROLE_DEFS=" + json.dumps(keep, ensure_ascii=False, separators=(",", ":")) + ";\n"


def write_if_changed(path, text):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            if fh.read() == text:
                return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true", help="print only, write nothing")
    ap.add_argument("--past-seasons", action="store_true", help="rewrite past seasons too (frozen otherwise)")
    args = ap.parse_args()
    if args.past_seasons:
        rs_common.allow_past_seasons()
    cfg = load_defs()
    changed = 0
    if not args.report:
        changed += write_if_changed(os.path.join(OUT, "defs.js"), defs_js(cfg))
    for key in live_leagues():
        for season, rows in sorted(read_players(key).items()):
            if not rows:
                continue
            res = score_season(rows, cfg)
            n = res["_"]["n"]
            if args.report:
                print(f"{key} {season}: floor {res['_']['floor']} min, pools {n}")
                if season == max(read_players(key)):
                    for gi, g in enumerate(cfg["groups"]):
                        for ri, role in enumerate(g["roles"]):
                            top = sorted((v for k, v in res.items() if k != "_" and v[0] == gi), key=lambda v: -v[2 + ri])[:3]
                            names = [k for k, v in res.items() if k != "_" and v in top]
                            print(f"   {g['id']}/{role['id']}: " + ", ".join(f"{k.split(' @@ ')[1]} {v[2 + ri]}" for k, v in
                                                                      ((k, res[k]) for k in names)))
                continue
            if not n:
                continue
            if rs_common.frozen(season, max(read_players(key))) and os.path.exists(os.path.join(OUT, f"{key}_{season}.js")):
                continue                          # past seasons are frozen (the user's rule, 2026-12-22)
            changed += write_if_changed(os.path.join(OUT, f"{key}_{season}.js"), js_for(key, season, res))
    if not args.report:
        print(f"roles: {changed} file(s) written")


if __name__ == "__main__":
    main()
