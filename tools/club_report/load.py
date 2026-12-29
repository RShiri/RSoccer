"""Compact every match of the league (all clubs, for the ranks) and the Champions League into one pickle per competition.
Read-only on the source folders. A pickle is made again only when a raw file or a built match file is newer."""
import json, pickle, glob, os, sys

from cfg import *  # noqa

SRC = {k: (raw_dir(k), os.path.join(RS, k, "matches_detail")) for k in (KEY, "ucl")}
SHOT_TYPES = {"Goal", "SavedShot", "MissedShots", "ShotOnPost", "BlockedShot"}


def unpack(o, names):
    if isinstance(o, dict) and "_k" in o:
        rows = [dict(zip(o["_k"], v)) for v in o["_v"]]
        return rows
    return o


def detail(path):
    if not os.path.exists(path):
        return None
    t = open(path, encoding="utf-8").read()
    d = json.loads(t[t.index("{"): t.rindex("}") + 1])
    n = d.get("_n") or []
    nk = set(d.get("_nk") or [])
    out = {}
    for key in ("shots", "passes", "saves"):
        rows = unpack(d.get(key), n) or []
        for r in rows:
            for k in nk:
                if k in r and isinstance(r[k], int) and r[k] < len(n):
                    r[k] = n[r[k]]
        out[key] = rows
    out["lineups"] = d.get("lineups")
    out["_n"] = n
    out["home"] = d["home"]; out["away"] = d["away"]
    return out


def compact(ev):
    q = {}
    for x in ev.get("qualifiers") or []:
        q[(x.get("type") or {}).get("displayName")] = x.get("value", True)
    t = (ev.get("type") or {}).get("displayName")
    p = (ev.get("period") or {}).get("value")
    return dict(
        id=ev.get("eventId"), uid=ev.get("id"), team=ev.get("teamId"), pid=int(ev["playerId"]) if ev.get("playerId") else None,
        t=t, ok=(ev.get("outcomeType") or {}).get("value"), x=ev.get("x"), y=ev.get("y"),
        ex=ev.get("endX"), ey=ev.get("endY"), min=ev.get("minute"), sec=ev.get("second") or 0,
        xmin=ev.get("expandedMinute"), per=p, q=q, touch=ev.get("isTouch"), rel=ev.get("relatedEventId"),
        og=bool(ev.get("isOwnGoal")), gz=ev.get("goalMouthZ"), gy=ev.get("goalMouthY"),
    )


def main():
    for comp, (raw, det) in SRC.items():
        files = sorted(glob.glob(os.path.join(raw, "*.json")))
        pk = os.path.join(CACHE, comp + "_" + SEASON + ".pkl")
        dets = [os.path.join(det, os.path.basename(f)[:-5] + ".js") for f in files]
        stamp = max([os.path.getmtime(f) for f in files + dets if os.path.exists(f)] or [0])
        if os.path.exists(pk) and os.path.getmtime(pk) >= stamp:
            old = pickle.load(open(pk, "rb"))
            if old["n"] == len(files):
                print(comp, "unchanged,", len(old["m"]), "matches"); continue
        out = {}
        for f in files:
            try:
                d = json.load(open(f, encoding="utf-8"))
            except ValueError:
                print("unreadable, skipped:", f); continue
            if not d.get("events"):
                continue                                   # saved from FotMob alone: nothing to read here
            mid = str(d["matchId"])
            players = {}
            for side in ("home", "away"):
                for pl in d[side]["players"]:
                    players[pl["playerId"]] = dict(name=pl["name"], pos=pl.get("position"), start=pl.get("isFirstEleven"), side=side)
            out[(comp, mid)] = dict(
                comp=comp, id=mid, meta=d["meta"], home=dict(id=d["home"]["teamId"], name=d["home"]["name"], score=d["home"]["score"]),
                away=dict(id=d["away"]["teamId"], name=d["away"]["name"], score=d["away"]["score"]), players=players,
                ev=[compact(e) for e in d["events"]], fm=d.get("stats_by_source", {}).get("fotmob"),
                det=detail(os.path.join(det, mid + ".js")))
        pickle.dump(dict(n=len(files), m=out), open(pk + ".tmp", "wb"))
        os.replace(pk + ".tmp", pk)
        print(comp, len(out), "matches with events of", len(files))


if __name__ == "__main__":
    main()
