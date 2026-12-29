# -*- coding: utf-8 -*-
"""What a club's goalkeeper does with the ball: pv/keeper_<key>.js (window.LL_KP = {season: {club: {...}}}).

    py tools/keeper_play.py            # run by sync_all.publish(), after possession_value
    py tools/keeper_play.py --past-seasons     # past seasons too (frozen otherwise)

Read from the raw WhoScored files (<repo>/<pkg>/matches/), only the competition's newest season. Every pass of the
goalkeeper counts: goal kicks, throws, free kicks and passes in play. Each one is exactly one of
  d  completed to a defender, at any distance        m  completed to a midfielder or a forward, under 32 m
  x  a pass under 32 m that was lost                 h  a long kick (32 m+) whose next event is an aerial duel
  l  any other long kick
For the long kicks: hw = duels the club won, k = the club had the ball next (the next completed pass, shot, foul won,
restart or keeper pick-up was its own), len = metres. t = its players in those duels: [name, duels, won].
The position is where the player started that match; for a substitute, where he starts most often.
One file per competition, with a season inside only when there is data, so the page never asks for a missing file."""
import argparse
import glob
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rs_common                                                # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "RSoccer", "keeper_raw")
V = 1
SHOTS = {"MissedShots", "SavedShot", "ShotOnPost", "BlockedShot", "Goal"}
RESTART = {"ThrowIn", "GoalKick", "FreekickTaken", "CornerTaken", "KickOff"}
LONG = 32.0
CATS = "dmxhl"


def _name(o):
    return (o or {}).get("displayName") if isinstance(o, dict) else None


def quals(ev):
    return {_name(q.get("type")) for q in ev.get("qualifiers") or []}


def next_ball(evs, i):
    """The team that had the ball next after event i, or None (the half ended)."""
    per = (evs[i].get("period") or {}).get("value")
    for e in evs[i + 1:]:
        if (e.get("period") or {}).get("value") != per:
            return None
        t, ok = _name(e.get("type")), _name(e.get("outcomeType")) == "Successful"
        if t in SHOTS or t in ("KeeperPickup", "Claim") or (t == "Foul" and ok) or (t == "Pass" and (ok or quals(e) & RESTART)):
            return e.get("teamId")
    return None


def read_match(md):
    """{"home"|"away": {"p": [[category or receiver id, metres, duel won 0/1/None, own player in the duel, kept 0/1/None]],
    "pos": {player id: starting position}, "names": {...}}}; None for a match without WhoScored's events."""
    if "whoscored" not in (md.get("_sources") or ["whoscored"]) or not md.get("events"):
        return None
    out, side_of, keepers = {}, {}, set()
    for sd in ("home", "away"):
        side_of[md[sd]["teamId"]] = sd
        pl = md[sd].get("players") or []
        out[sd] = {"p": [], "pos": {str(p["playerId"]): p["position"] for p in pl if p.get("position") not in (None, "", "Sub")},
                   "names": {str(p["playerId"]): p.get("name") for p in pl}}
        keepers |= {p["playerId"] for p in pl if p.get("position") == "GK"}
    evs = [e for e in md["events"] if (e.get("period") or {}).get("value") in (1, 2, 3, 4) and e.get("teamId") in side_of]
    # a keeper who came on is listed as "Sub": he is the one with keeper actions
    for e in evs:
        t = _name(e.get("type"))
        if e.get("playerId") and (t in ("KeeperPickup", "Claim", "Smother", "Punch") or (t == "Save" and "OutfielderBlock" not in quals(e))):
            sd = side_of[e["teamId"]]
            if str(e["playerId"]) not in out[sd]["pos"]:
                keepers.add(e["playerId"])
    for i, e in enumerate(evs):
        if _name(e.get("type")) != "Pass" or e.get("playerId") not in keepers or e.get("endX") is None:
            continue
        team, q, ok = e["teamId"], quals(e), _name(e.get("outcomeType")) == "Successful"
        dist = ((e["endX"] - e["x"]) ** 2 * 1.05 ** 2 + (e["endY"] - e["y"]) ** 2 * .68 ** 2) ** .5
        nx = evs[i + 1] if i + 1 < len(evs) else {}
        long_ = dist >= LONG and "KeeperThrow" not in q
        duel = who = None
        if long_ and (_name(nx.get("type")) == "Aerial" or (_name(nx.get("type")) == "Foul" and "AerialFoul" in quals(nx))):
            for f in evs[i + 1:i + 3]:                         # the duel is two events, one for each side
                if f["teamId"] == team and _name(f.get("type")) == _name(nx.get("type")):
                    duel, who = int(_name(f.get("outcomeType")) == "Successful"), f.get("playerId")
            if duel is None:
                duel = int((nx["teamId"] == team) == (_name(nx.get("outcomeType")) == "Successful"))
        if duel is not None:
            cat = "h"
        elif ok:
            rec = next((f.get("playerId") for f in evs[i + 1:i + 4] if f["teamId"] == team and f.get("playerId") not in (None, e["playerId"])), None)
            cat = ("L" if long_ else "S") + str(rec or "")      # who received it is turned into a line in total(), when his position is known
        else:
            cat = "l" if long_ else "x"
        nb = next_ball(evs, i) if long_ else None
        out[side_of[team]]["p"].append([cat, round(dist, 1), duel, who, None if nb is None else int(nb == team)])
    return out


def cached(key, mid, src):
    st, cp = os.stat(src), os.path.join(CACHE, key, mid + ".json")
    try:
        with open(cp, encoding="utf-8") as fh:
            c = json.load(fh)
        if (c["v"], c["size"], c["mtime"]) == (V, st.st_size, int(st.st_mtime)):
            return c["data"]
    except (OSError, ValueError, KeyError):
        pass
    with open(src, encoding="utf-8") as fh:
        data = read_match(json.load(fh))
    write(cp, json.dumps({"v": V, "size": st.st_size, "mtime": int(st.st_mtime), "data": data}, separators=(",", ":")))
    return data


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(path + ".tmp", path)


def total(rows):
    """rows = [(club, that side of read_match)] of one season -> {club: totals}."""
    usual = defaultdict(Counter)
    for _, r in rows:
        for p, pos in r["pos"].items():
            usual[p][pos] += 1
    T = {}
    for club, r in rows:
        t = T.setdefault(club, dict(m=0, d=0, m2=0, x=0, h=0, l=0, hw=0, k=0, kn=0, len=0.0, who=defaultdict(lambda: [0, 0])))
        t["m"] += 1
        for cat, dist, duel, who, kept in r["p"]:
            long_ = cat[0] in "Lhl"
            if cat[0] in "LS":
                pos = r["pos"].get(cat[1:]) or (usual[cat[1:]].most_common(1)[0][0] if usual.get(cat[1:]) else "")
                cat = "d" if pos[:1] == "D" and not pos.startswith("DMC") else ("l" if long_ else "m2")
            t[cat] += 1
            if cat in "hl":
                t["len"] += dist
                if kept is not None:
                    t["kn"] += 1
                    t["k"] += kept
            if cat == "h":
                t["hw"] += duel
                if who:
                    w = t["who"][r["names"].get(str(who)) or "?"]
                    w[0] += 1
                    w[1] += duel
    out = {}
    for club, t in sorted(T.items()):
        n = t["h"] + t["l"]
        out[club] = {"g": t["m"], "d": t["d"], "m": t["m2"], "x": t["x"], "h": t["h"], "l": t["l"], "hw": t["hw"], "k": t["k"], "kn": t["kn"],
                     "len": round(t["len"] / n, 1) if n else 0, "t": [[k, *v] for k, v in sorted(t["who"].items(), key=lambda q: (-q[1][0], q[0]))[:4]]}
    return out


def bundle(path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("window.LL_DATA.seasons["):
                return json.loads(line[line.index("=") + 1:].strip().rstrip(";"))
    return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--past-seasons", action="store_true")
    ap.add_argument("--league")
    args = ap.parse_args()
    if args.past_seasons:
        os.environ[rs_common.PAST_ENV] = "1"
    rs_common.console_utf8()
    for lg in rs_common.leagues("site", ROOT):
        key = lg["key"]
        if args.league and key != args.league:
            continue
        path = os.path.join(ROOT, "pv", f"keeper_{key}.js")
        try:
            with open(path, encoding="utf-8") as fh:
                old = json.loads(fh.read().split("=", 1)[1].strip().rstrip(";"))
        except (OSError, ValueError, IndexError):
            old = {}
        new = dict(old)
        files = sorted(glob.glob(os.path.join(ROOT, key, "data", "20*.js")))
        seasons = [os.path.basename(f)[:-3] for f in files]
        if lg.get("events_source") != "sofascore" and lg.get("source") and lg.get("pkg"):
            raw = os.path.normpath(os.path.join(ROOT, lg["source"], "..", lg["pkg"], "matches"))
            for f, season in zip(files, seasons):
                if rs_common.frozen(season, seasons[-1]):
                    continue
                rows = []
                for m in bundle(f).get("matches", []):
                    src = os.path.join(raw, season, f"{m['id']}.json")
                    if not m.get("played") or not os.path.exists(src):
                        continue
                    r = cached(key, str(m["id"]), src)
                    if r:
                        rows += [(m["home"], r["home"]), (m["away"], r["away"])]
                had = sum(t["g"] for t in (old.get(season) or {}).values())
                if len(rows) < had * .8:
                    print(f"{key} {season}: only {len(rows) // 2} raw matches (had {had // 2}), kept the old numbers")
                    continue
                if rows:
                    new[season] = total(rows)
                    print(f"{key} {season}: {len(rows) // 2} matches, {len(new[season])} clubs")
        text = "window.LL_KP=" + json.dumps(new, ensure_ascii=False, separators=(",", ":")) + ";\n"
        if new != old or not os.path.exists(path):
            write(path, text)


if __name__ == "__main__":
    main()
