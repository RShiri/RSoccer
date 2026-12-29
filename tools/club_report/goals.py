"""Every goal conceded, coded from the event sequence: how the move began, the side the last ball came from, and one plain line
about it. A first draft: clubs/<club>/text/<club>.json "goals" overrides any goal, and stays when the data is updated."""
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from club import *  # noqa

NAMES = {}
for m in LL.values():
    for pid, p in m["players"].items():
        NAMES[int(pid)] = p["name"]
nm = lambda p: NAMES.get(p, "?")
LOSS = {"Pass", "Dispossessed", "BallTouch", "TakeOn", "Error", "Challenge"}
FAST_S, ERR_S, LOGGED_S, BOX_S = 15, 5, 10, 5          # seconds from the regain to the goal


def ball_side(p):
    """Side of the last ball: a long ball counts where it lands, a ball from inside the last 17 m from the edge of the six-yard box out."""
    if "Longball" in p["q"] and "Cross" not in p["q"] and p["ey"] is not None:
        return flank(p["ey"])
    if p["x"] >= 83:
        return "R" if p["y"] > 63.2 else ("L" if p["y"] < 36.8 else "C")
    return flank(p["y"])


def flank(y):                            # opponent's frame: his left (y > 66.7) is our right
    return None if y is None else ("R" if y > 66.7 else ("L" if y < 33.3 else "C"))


def third(x):                            # our own frame
    return "in their own third" if x < 33.3 else ("in midfield" if x < 66.7 else "high up the pitch")


def code(m, sh, og):
    ev, ch = m["_ev"], m["_chains"]
    opp_id = sh["team"] if not og else next(t for t in m["_name"] if t != sh["team"])
    i = next(i for i, e in enumerate(ev) if e is sh)
    # the opponent's move: his possessions in a row, bridging our touches that kept nothing (one event, under 3 s)
    k = next((k for k, c in enumerate(ch) if any(e is sh for e in c["all"])), None)
    c = ch[k] if k is not None else None
    if c is not None and c["team"] != opp_id:                       # an own goal, or a shot after our touch
        k = next((j for j in range(k, -1, -1) if ch[j]["team"] == opp_id), k); c = ch[k]
    start = k
    while start is not None and start >= 2 and not ch[start]["restart"]:
        a, b = ch[start - 1], ch[start - 2]
        if b["team"] == opp_id and b["per"] == c["per"] and len(a["ev"]) == 1 and a["ev"][0]["t"] in ("Interception", "BallTouch", "BallRecovery", "Pass") \
                and not a["ev"][0]["ok"] == 1 and ch[start]["t0"] - a["t0"] <= 3 and not a["restart"]:
            start -= 2
        else:
            break
    c0 = ch[start]
    prev = ch[start - 1] if start else None
    dur = tsec(sh) - c0["t0"]
    n_pass = sum(1 for j in range(start, k + 1) if ch[j]["team"] == opp_id for e in ch[j]["ev"] if e["t"] == "Pass" and e["ok"] == 1)
    last = prev["ev"][-1] if prev and prev["team"] != opp_id and not c0["restart"] and prev["per"] == c0["per"] else None
    bad = last is not None and (last["t"] in LOSS)
    # last completed pass before the shot
    pas = None
    for f in reversed(ev[max(0, i - 12):i]):
        if f["team"] == opp_id and f["t"] == "Pass":
            if f["ok"] == 1 and tsec(sh) - tsec(f) <= 8:
                pas = f
            break
    recent_set = next((f for f in reversed(ev[max(0, i - 40):i]) if f["team"] == opp_id and f["t"] == "Pass" and f["per"] == sh["per"]
                       and tsec(sh) - tsec(f) <= 20 and ("CornerTaken" in f["q"] or ("FreekickTaken" in f["q"] and f["x"] >= 55))), None)
    sit = shot_sit(sh)
    if og:
        typ = "own"
    elif sit == "pen":
        typ = "pen"
    elif sit in ("corner", "dfk", "setpiece") or recent_set is not None:
        typ = "set"
    elif bad and last["t"] == "Error" and last["x"] < 36 and dur <= LOGGED_S:
        typ = "error"                                                # WhoScored itself logged the error
    elif bad and dur <= ERR_S and (last["t"] == "Error" or (last["x"] < 36 and not (last["t"] == "BallTouch" and last["x"] < 17))):
        typ = "error"
    elif dur <= BOX_S and c0["start"]["x"] >= 78 and not c0["restart"]:
        typ = "box"                                                  # a clearance or a touch that falls to them in the box
    elif dur <= FAST_S and not c0["restart"]:
        typ = "fast"
    else:
        typ = "sustained"
    side = "-"
    if typ in ("fast", "sustained"):
        side = (ball_side(pas) if pas else flank(sh["y"])) or "-"
    return dict(type=typ, side=side, dur=dur, n_pass=n_pass, sit=sit, loser=nm(last["pid"]) if bad and last["pid"] else None, loss_x=last["x"] if bad else None,
                loss_t=last["t"] if bad else None, pas=pas, start_x=c0["start"]["x"], head="Head" in sh["q"], assist=nm(pas["pid"]) if pas else None,
                corner=bool(recent_set and "CornerTaken" in recent_set["q"]) or sit == "corner", restart=c0["restart"])


def line(g, d):
    """One sentence, only from what the events show."""
    who, p = g["who"], d["pas"]
    lost = {"Pass": "'s pass is lost", "Dispossessed": " is tackled", "BallTouch": " loses control", "TakeOn": " loses a dribble", "Error": " makes an error",
            "Challenge": " is beaten in a challenge"}.get(d["loss_t"])
    a = f"{d['loser']}{lost} {third(d['loss_x'])}" if lost and d["loser"] else None
    if p is not None and d["assist"] != who:
        to = "Longball" in p["q"] and "Cross" not in p["q"]
        kind = "crosses" if "Cross" in p["q"] else ("plays a through ball" if "Throughball" in p["q"] else ("hits it long" if "Longball" in p["q"] else "passes"))
        fl = {"R": " from CLUB's right", "L": " from CLUB's left", "C": " through the middle"}[ball_side(p)]
        if p["x"] >= 83 and (p["y"] < 36.8 or p["y"] > 63.2) and p["ex"] is not None and p["ex"] < p["x"] - 1 and 30 <= p["ey"] <= 70 and "Cross" not in p["q"]:
            kind = "cuts it back"
        if to:
            fl = {"R": " into the space on CLUB's right", "L": " into the space on CLUB's left", "C": " down the middle"}[ball_side(p)]
        b = f"{d['assist']} {kind}{fl}, {who} {'heads in' if d['head'] else 'scores'}"
    else:
        b = f"{who} {'heads in' if d['head'] else 'scores'} with no pass before the shot"
    b = b.replace("CLUB", CLUB)
    if d["type"] == "pen":
        return f"Penalty, scored by {who}"
    if d["type"] == "own":
        return f"Own goal by {who}"
    if d["type"] == "set":
        return ("Corner: " if d["corner"] else ("Direct free kick: " if d["sit"] == "dfk" else "Free kick or throw: ")) + b
    if d["type"] in ("error", "fast") and a:
        return f"{a}; " + (f"{d['dur']} seconds later " if d["dur"] > 2 else "at once, ") + b
    if d["type"] == "box":
        return "Loose ball in the box: " + b
    return f"{d['n_pass']}-pass move of {d['dur']} seconds: {b}" if d["n_pass"] > 1 else b


def line_he(g, d):
    """The same sentence in Hebrew."""
    who, p = g["who"], d["pas"]
    n = lambda x: f"<bdi>{x}</bdi>"
    where = lambda x: "בשליש שלה" if x < 33.3 else ("במרכז המגרש" if x < 66.7 else "גבוה במגרש")
    los = {"Pass": "מסירה של {} לא מגיעה ליעד", "Dispossessed": "{} מתוקל ומאבד את הכדור", "BallTouch": "{} מאבד שליטה", "TakeOn": "{} מאבד את הכדור בדריבל", "Error": "{} טועה",
           "Challenge": "{} מפסיד במאבק"}.get(d["loss_t"])
    a = f"{los.format(n(d['loser']))} {where(d['loss_x'])}" if los and d["loser"] else None
    end = "נוגח פנימה" if d["head"] else "כובש"
    if p is not None and d["assist"] != who:
        to = "Longball" in p["q"] and "Cross" not in p["q"]
        kind = "מרים" if "Cross" in p["q"] else ("מוסר לעומק" if "Throughball" in p["q"] else ("שולח כדור ארוך" if "Longball" in p["q"] else "מוסר"))
        fl = {"R": "מהצד הימני שלה", "L": "מהצד השמאלי שלה", "C": "דרך המרכז"}[ball_side(p)]
        if p["x"] >= 83 and (p["y"] < 36.8 or p["y"] > 63.2) and p["ex"] is not None and p["ex"] < p["x"] - 1 and 30 <= p["ey"] <= 70 and "Cross" not in p["q"]:
            kind = "מחזיר כדור לאחור"
        if to:
            fl = {"R": "לשטח בצד ימין שלה", "L": "לשטח בצד שמאל שלה", "C": "במרכז"}[ball_side(p)]
        b = f"{n(d['assist'])} {kind} {fl}, {n(who)} {end}"
    else:
        b = f"{n(who)} {end} בלי מסירה לפני הבעיטה"
    if d["type"] == "pen":
        return f"פנדל של {n(who)}"
    if d["type"] == "own":
        return f"שער עצמי של {n(who)}"
    if d["type"] == "set":
        return ("קרן: " if d["corner"] else ("בעיטה חופשית ישירה: " if d["sit"] == "dfk" else "בעיטה חופשית או חוץ: ")) + b
    if d["type"] in ("error", "fast") and a:
        return f"{a}. " + (f"{d['dur']} שניות אחר כך " if d["dur"] > 2 else "מיד אחר כך ") + b
    if d["type"] == "box":
        return "כדור חופשי ברחבה: " + b
    return f"מהלך של {d['n_pass']} מסירות ב־{d['dur']} שניות: {b}" if d["n_pass"] > 1 else b


out = []
for m in sorted(team_matches(BAR, LL), key=lambda m: m["meta"]["date"]):
    opp = m["away"]["name"] if m["home"]["id"] == BID else m["home"]["name"]
    for e in m["_ev"]:
        og = is_og(e)
        if e["t"] != "Goal" or (og and e["team"] != BID) or (not og and e["team"] == BID):
            continue
        d = code(m, e, og)
        g = dict(id=f"{opp}@{e['min']}", mid=m["id"], opp=opp, date=m["meta"]["date"], min=e["min"], who=nm(e["pid"]), xg=round(e.get("xg") or 0, 2),
                 x=(100 - e["x"]) if og else e["x"], y=(100 - e["y"]) if og else e["y"], pas_x=d["pas"]["x"] if d["pas"] else None, pas_y=d["pas"]["y"] if d["pas"] else None,
                 type=d["type"], side=d["side"], note=line(dict(who=nm(e["pid"])), d), note_he=line_he(dict(who=nm(e["pid"])), d), dur=d["dur"], n_pass=d["n_pass"], corner=d["corner"], loser=d["loser"], loss_x=d["loss_x"], start_x=d["start_x"])
        out.append(g)
jwrite(os.path.join(WORK, "goals.json"), out)
if __name__ == "__main__":
    print(len(out), "goals against coded;", dict(Counter(g["type"] for g in out)))
