"""Which league and club the steps work on. tactics.py sets them; every step does `from cfg import *` when it is (re)imported."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(RS, "tools"))
import rs_common                                    # noqa: E402
from rs_common import ascii_name                    # noqa: E402  ("Ødegaard" -> "Odegaard")

LG = {lg["key"]: lg for lg in rs_common.leagues("site", RS)}
KEY = os.environ.get("CR_KEY", "epl")
SEASON = os.environ.get("CR_SEASON") or rs_common.current_season(KEY, RS)
CLUB = SLUG = WORK = HAND = ""
CACHE = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "RSoccer", "tactics")
os.makedirs(CACHE, exist_ok=True)


def slug_of(club):
    return "-".join(ascii_name(club).lower().replace("&", "and").replace("'", "").split())


def set_club(club):
    global CLUB, SLUG, WORK, HAND
    CLUB, SLUG = club, slug_of(club)
    WORK = os.path.join(CACHE, f"{KEY}_{SEASON}", SLUG)              # numbers: can always be made again
    HAND = os.path.join(HERE, "text", f"{KEY}-{SLUG}.json")          # text written for this club, and corrections: kept for good
    os.makedirs(WORK, exist_ok=True)


def raw_dir(key):
    lg = LG[key]
    return os.path.normpath(os.path.join(RS, lg["source"], "..", lg["pkg"], "matches", SEASON))


def jread(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def jwrite(p, o):
    with open(p + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(o, fh, ensure_ascii=False, default=lambda x: dict(x) if hasattr(x, "items") else str(x))
    os.replace(p + ".tmp", p)
