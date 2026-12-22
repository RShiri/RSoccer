#!/usr/bin/env python3
"""What the live pitch shows beyond the match file, one small file per match: pv/live/<key>/<id>.js (window.LL_LIVE).

    py tools/live_extra.py              # only the seasons in league.json "live_pitch"; run by sync_all.publish()
    py tools/live_extra.py --offline    # never ask FotMob

df    defending, from the raw WhoScored file: [away, x, y, player, minute, kind, won, high, then], kind as in
      possession_value.py (20 = foul), high = won within 40 m of the opponent's goal, then = 1 a shot / 2 a goal within 20 s
ev    cards and substitutions: [away, "y" yellow / "yy" second yellow / "r" red / "s" substitution, minute, player, who came on]
S     each side's defending totals; gk the goalkeepers (left out of the ball wins)
mom, mv, form   FotMob's momentum, market values by player and formations: read once from the match's public page
      (no browser), then kept from the file already here. A match FotMob did not answer for is tried again next run."""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import possession_value as pv  # noqa: E402
import rs_common  # noqa: E402

ROOT = pv.ROOT
OUT = os.path.join(ROOT, "pv", "live")
MAX_PAGES = 200          # FotMob pages in one run
STOP_AFTER = 4           # misses in a row: FotMob is not answering, leave the rest for the next run


def kind(v):
    return v if isinstance(v, str) else (v or {}).get("displayName", "")


def fold(s):
    """Raw WhoScored names against the line-ups' (already plain ASCII): one rule for both, rs_common.ascii_name, so
    "Højlund" meets "Hojlund" (NFD alone kept the "ø" and the two never matched)."""
    return rs_common.ascii_name(s)


def defending(D, raw):
    acts = pv.actions(D)
    if not acts or not acts[0]["defended"]:
        return None
    players = [(s, p) for s in ("home", "away") for q in ("starters", "subs") for p in D["lineups"][s][q]]
    gk = sorted({p["name"] for _, p in players if p.get("pos") == "GK"} | {a["player"] for a in acts if a["kind"] == 3 and a["sub"] == 7 and a["player"]})
    df = []
    for i, a in enumerate(acts):
        if a["kind"] != 3 or a["sub"] not in (1, 2, 3, 4, 5, 6, 8) or not a["player"]:
            continue
        high, then = bool(a["win"]) and a["x"] >= 100 - 40 / 1.05, 0
        if high:
            for b in acts[i + 1:]:
                if b["period"] != a["period"] or b["t"] - a["t"] > 20:
                    break
                if b["kind"] == 2 and b["team"] == a["team"]:
                    then = 2 if b["ok"] else max(then, 1)
        df.append([int(a["team"] == "away"), round(a["x"], 1), round(a["y"], 1), a["player"], round(a["t"] / 60, 2), a["sub"], int(a["ok"]), int(high), then])
    ids = {raw["home"]["teamId"]: 0, raw["away"]["teamId"]: 1}
    names = {str(k): fold(v) for k, v in (raw.get("playerIdNameDictionary") or {}).items()}
    known = {fold(p["name"]): p["name"] for _, p in players}
    ev = [e for e in raw.get("events", []) if e.get("teamId") in ids and e.get("x") is not None]
    foul = lambda e: kind(e.get("type")) == "Foul" and kind(e.get("outcomeType")) == "Unsuccessful"
    for e in ev:
        if foul(e) and e.get("playerId"):
            n = names.get(str(e["playerId"]), "")
            df.append([ids[e["teamId"]], round(e["x"], 1), round(e["y"], 1), known.get(n, n), round((e.get("minute") or 0) + (e.get("second") or 0) / 60, 2), 20, 0, 0, 0])
    S = {}
    for s, t in (("home", 0), ("away", 1)):
        mine = [d for d in df if d[0] == t]
        cnt = lambda k: [sum(d[6] for d in mine if d[5] == k), sum(d[5] == k for d in mine)]
        wins = [d for d in mine if d[6] and d[5] in (1, 2, 3) and d[3] not in gk]
        opp = sum(1 for e in ev if ids[e["teamId"]] != t and kind(e["type"]) == "Pass" and e["x"] < 60)
        acted = sum(1 for e in ev if ids[e["teamId"]] == t and e["x"] > 40 and (kind(e["type"]) in ("Tackle", "Interception", "Challenge") or foul(e)))
        P = [p for p in D.get("passes") or [] if p["team"] == s and p.get("ex") is not None]
        inbox = lambda x, y: x >= 83 and 21.1 <= y <= 78.9
        S[s] = {"tk": cnt(1), "ic": cnt(2)[1], "rc": cnt(3)[1], "cl": cnt(5)[1], "bl": cnt(4)[1], "ae": cnt(6)[0], "ppda": round(opp / max(1, acted), 1),
                "tilt": sum(p["x"] >= 66.7 for p in P), "box": sum(bool(p["ok"]) and inbox(p["ex"], p["ey"]) and not inbox(p["x"], p["y"]) for p in P),
                "high": sum(d[7] for d in wins)}
        ms = raw.get("match_stats") or {}
        for k, m in (("bl", "blocks"), ("cl", "clearances"), ("of", "offsides")):
            v = (ms.get(m) or {}).get(s) if isinstance(ms.get(m), dict) else None
            if v is not None:
                S[s][k] = v
    return {"df": df, "gk": gk, "S": S}


def happened(D, raw):
    """Cards and substitutions with the names the line-ups use, in match order."""
    sides = {raw["home"]["teamId"]: 0, raw["away"]["teamId"]: 1}
    names = {str(k): fold(v) for k, v in (raw.get("playerIdNameDictionary") or {}).items()}
    known = {fold(p["name"]): p["name"] for s in ("home", "away") for q in ("starters", "subs") for p in D["lineups"][s][q]}
    who = lambda i: known.get(names.get(str(i), ""), names.get(str(i), ""))
    out = []
    for e in raw.get("events", []):
        side, t = sides.get(e.get("teamId")), round((e.get("minute") or 0) + (e.get("second") or 0) / 60, 2)
        if side is None or not e.get("playerId"):       # a card shown to the bench has no player
            continue
        k = {"Yellow": "y", "SecondYellow": "yy", "Red": "r"}.get(kind(e.get("cardType"))) if kind(e.get("type")) == "Card" else None
        if k:
            out.append([side, k, t, who(e["playerId"]), ""])
        elif kind(e.get("type")) == "SubstitutionOff":
            out.append([side, "s", t, who(e["playerId"]), who(e.get("relatedPlayerId"))])
    return sorted(out, key=lambda x: x[2])


def from_fotmob(mid, D):
    sys.path.insert(0, os.path.join(ROOT, "..", "XLALIGA", "laliga"))
    import fotmob_pages
    c = (fotmob_pages.page_props(f"https://www.fotmob.com/match/{mid}", retries=1) or {}).get("content") or {}
    lu = c.get("lineup") or {}
    if not lu:
        return None
    worth = {str(p.get("id")): p.get("marketValue") for k in ("homeTeam", "awayTeam") for q in ("starters", "subs") for p in (lu.get(k) or {}).get(q) or []}
    mv = {}
    for s in ("home", "away"):
        for q in ("starters", "subs"):
            for p in D["lineups"][s][q]:
                m = re.search(r"/(\d+)\.png", p.get("photo") or "")
                if m and worth.get(m.group(1)):
                    mv[p["name"]] = worth[m.group(1)]
    mom = c.get("momentum") or {}
    mom = ((mom.get("main") or mom) if isinstance(mom, dict) else {}).get("data") or []
    return {"mom": [[m["minute"], m["value"]] for m in mom if m.get("value") is not None], "mv": mv,
            "form": [(lu.get(k) or {}).get("formation") or "" for k in ("homeTeam", "awayTeam")],
            "tot": [(lu.get(k) or {}).get("totalStarterMarketValue") or 0 for k in ("homeTeam", "awayTeam")]}


def read(path):
    try:
        with open(path, encoding="utf-8") as fh:
            t = fh.read()
        return json.loads(t[t.index("]=") + 2:].strip().rstrip(";"))
    except (OSError, ValueError):
        return {}


def main():
    offline, asked, missed, wrote, n = "--offline" in sys.argv, 0, 0, 0, 0
    dirs = pv.raw_dirs()
    for key in pv.LEAGUES:
        with open(os.path.join(ROOT, "leagues", key, "league.json"), encoding="utf-8") as fh:
            on = set(json.load(fh).get("live_pitch") or [])
        for mid, season in sorted(pv.season_of_matches(key).items()) if on else []:
            src = os.path.join(ROOT, key, "matches_detail", mid + ".js")
            if season not in on or not os.path.exists(src):
                continue
            with open(src, encoding="utf-8") as fh:
                t = fh.read()
            D = pv.unpack(json.loads(t[t.index("=") + 1:].strip().rstrip(";")))
            if (D.get("home") or {}).get("score") is None:
                continue
            path, n = os.path.join(OUT, key, mid + ".js"), n + 1
            old = read(path)
            new = {k: old[k] for k in ("mom", "mv", "form", "tot") if k in old}
            raw = os.path.join(dirs.get(key, ""), season, mid + ".json")
            d = None
            if os.path.exists(raw):
                D["_raw"] = pv.cached_tokens(key, mid, {mid: raw})
                with open(raw, encoding="utf-8") as fh:
                    r = json.load(fh)
                d = dict(defending(D, r) or {k: old[k] for k in ("df", "gk", "S") if k in old}, ev=happened(D, r))
            new.update(d or {k: old[k] for k in ("df", "gk", "S", "ev") if k in old})
            if "mom" not in new and not offline and asked < MAX_PAGES and missed < STOP_AFTER:
                asked += 1
                f = from_fotmob(mid, D)
                missed = 0 if f else missed + 1
                new.update(f or {})
                time.sleep(.6)
            if new and new != old:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write("window.LL_LIVE=window.LL_LIVE||{};window.LL_LIVE[%s]=%s;\n" % (json.dumps(mid), json.dumps(new, separators=(",", ":"), ensure_ascii=False)))
                wrote += 1
    print(f"live extra: {n} matches, {wrote} files changed, {asked} FotMob pages" + (", FotMob stopped answering" if missed >= STOP_AFTER else ""))


if __name__ == "__main__":
    main()
