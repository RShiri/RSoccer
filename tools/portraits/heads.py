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
    "jaw": (1.09, [("jaw", .065), ("low", -.03)], .9, 1.28), "chin": (1.1, [("chin", .13), ("low", -.02)], .9, 1.48),
    "low": (.97, [("low", .05)], .86, 1.1), "up": (1, [("up", .02)], .94, 1.06), "space": (1, [("space", .035)], .92, 1.1),
    "eye": (1, [("eye", .04), ("open", .05)], .86, 1.16), "tilt": (0, [("tilt", 2.6)], -6, 7), "brow": (0, [("brow", 3.2)], -6, 9),
    "bang": (0, [("bang", 3)], -7, 8), "nlen": (1, [("nlen", .06)], .86, 1.16), "nwid": (1, [("nwid", .07)], .84, 1.18),
    "mwid": (1, [("mouth", .07)], .84, 1.16), "mlow": (0, [("mlow", 2)], -4, 5), "ear": (.94, [], .8, 1.3),
}


# eight kinds of head, added to what was measured: type -> (how near a player is to it, from his z values; what it adds)
TYPES = {
    "oval": (lambda z: .75, {}),
    "long": (lambda z: z["low"] - .3 * z["chin"], dict(low=.07, up=.03, cheek=-.05, jaw=-.04)),
    "round": (lambda z: -.7 * z["low"] + .6 * z["chin"], dict(low=-.03, cheek=.07, jaw=.06, chin=.16, corner=.03)),
    "square": (lambda z: .8 * z["jaw"] + .5 * z["chin"], dict(jaw=.07, chin=.2, corner=.1, fore=-.02)),
    "heart": (lambda z: -.8 * z["jaw"] + .4 * z["fore"], dict(fore=.05, cheek=.02, jaw=-.035, chin=-.05, corner=-.03)),
    "diamond": (lambda z: -.6 * z["fore"] - .6 * z["jaw"], dict(fore=-.06, cheek=.06, jaw=-.03, chin=-.05)),
    "pear": (lambda z: .7 * z["jaw"] - .7 * z["fore"], dict(fore=-.07, cheek=-.01, jaw=.08, chin=.1, corner=.05)),
    "wide": (lambda z: -z["low"] - .2 * abs(z["chin"]), dict(low=-.05, fore=.04, cheek=.07, jaw=.05)),
}


def kind(m):
    """The kind of head a player has."""
    z = {k: max(-2.5, min(2.5, (m[k] - NORM[k][0]) / NORM[k][1])) for k in ("fore", "jaw", "chin", "low")}
    return max(TYPES, key=lambda t: TYPES[t][0](z))


def head(m, form=None):
    z = {k: max(-2.5, min(2.5, (m[k] - a) / s)) for k, (a, s) in ((k, v[:2]) for k, v in NORM.items()) if k in m}
    # a smile widens the mouth: compare each player with others who smile as much
    z["mouth"] = max(-2.5, min(2.5, (m["mwid"] - NORM["_mouth"][0] - NORM["_mouth"][1] * m["smile"]) / NORM["_mouth"][2]))
    out = {}
    for k, (base, parts, lo, hi) in GAIN.items():
        v = max(lo, min(hi, base + sum(z[q] * g for q, g in parts)))
        if abs(v - HEAD[k]) > 1e-3:
            out[k] = round(v, 3)
    for k, v in TYPES[form or kind(m)][1].items():
        out[k] = round(out.get(k, HEAD[k]) + v, 3)
    return calm(out)


CALM = .45      # the user's choice (2027-01-02): heads differ, but mildly; 1 = the full caricature, 0 = one head for everyone
BASE = dict(fore=1.03, cheek=1.03, jaw=1.03, chin=1.03, low=1.0)        # the head of the first drawings, a little wider


def calm(out):
    """Most of the way back to one calm head: CALM of what sets this player apart is kept."""
    o = {}
    for k, v in out.items():
        mid = GAIN[k][0] if k in GAIN else 1
        o[k] = round(BASE.get(k, HEAD[k]) + CALM * (v - mid), 3)
    return {**BASE, **o}
