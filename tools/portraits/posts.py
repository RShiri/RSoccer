"""The same players for the LinkedIn and X posts, under the posts' own keys.

    from posts import P, XI
    from face import portrait
    svg_body = portrait("x1", **P["yamal"])        # 400 x 500 canvas, as in the first carousels

P: key of who.json -> the arguments of face.portrait(), in the shirt of his club. XI: match -> [home keys, away keys] (xi.py).
"""
import json
import os

from player import args
from render import kit, measures, players
from xi import XI  # noqa: F401

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "who.json"), encoding="utf-8") as fh:
    WHO = json.load(fh)
_LINES, _M = players(), measures()
_KEEPERS = {"joan-garcia", "roberto", "fortuno", "raya", "kelleher", "lunin", "soria", "de-gea", "mandas"}


def _shirt(club, keeper):
    from art import value
    from render import ROOT
    return kit(club, keeper, value(os.path.join(ROOT, "art", "data.js"), "window.RS_ART_DATA =")["clubs"])


P = {k: args(_LINES[str(i)], _M[str(i)], _shirt(club, k in _KEEPERS)) for k, (i, club, _) in WHO.items()}
