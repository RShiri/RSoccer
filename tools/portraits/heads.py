"""Head shape of each player, from proportions measured on a front photo (measures.json: ratios to the cheek width).

z = how far a player is from the average player, in standard deviations; GAIN turns it into the `head` of face.py. The gains
exaggerate on purpose, as a caricature does: real faces differ by a few percent, which nobody sees at 30 pixels.
"""
import json
import os

from face import HEAD

HERE = os.path.dirname(os.path.abspath(__file__))
# measure -> (average, standard deviation): fixed, so that a new player never changes the drawings of the others
NORM = json.load(open(os.path.join(HERE, "norm.json"), encoding="utf-8"))
GAIN = {  # parameter: (neutral, [(measure, gain), ...], least, most)
    "fore": (1.1, [("fore", .03), ("low", -.014)], .98, 1.21), "cheek": (1.1, [("low", -.04), ("jaw", -.012)], .99, 1.23),
    "jaw": (1.07, [("jaw", .065), ("low", -.03)], .9, 1.28), "chin": (1.05, [("chin", .13), ("low", -.02)], .74, 1.48),
    "low": (.97, [("low", .05)], .86, 1.1), "up": (1, [("up", .02)], .94, 1.06), "space": (1, [("space", .035)], .92, 1.1),
    "eye": (1, [("eye", .04), ("open", .05)], .86, 1.16), "tilt": (0, [("tilt", 2.6)], -6, 7), "brow": (0, [("brow", 3.2)], -6, 9),
    "bang": (0, [("bang", 3)], -7, 8), "nlen": (1, [("nlen", .06)], .86, 1.16), "nwid": (1, [("nwid", .07)], .84, 1.18),
    "mwid": (1, [("mouth", .07)], .84, 1.16), "mlow": (0, [("mlow", 2)], -4, 5), "ear": (.94, [], .8, 1.3),
}


def head(m):
    z = {k: max(-2.5, min(2.5, (m[k] - a) / s)) for k, (a, s) in ((k, v[:2]) for k, v in NORM.items()) if k in m}
    # a smile widens the mouth: compare each player with others who smile as much
    z["mouth"] = max(-2.5, min(2.5, (m["mwid"] - NORM["_mouth"][0] - NORM["_mouth"][1] * m["smile"]) / NORM["_mouth"][2]))
    out = {}
    for k, (base, parts, lo, hi) in GAIN.items():
        v = max(lo, min(hi, base + sum(z[q] * g for q, g in parts)))
        if abs(v - HEAD[k]) > 1e-3:
            out[k] = round(v, 3)
    return out
