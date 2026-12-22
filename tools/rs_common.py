"""Small helpers shared by the tools (no imports beyond the standard library).

* Competitions: leagues() reads every leagues/<key>/league.json once, sorted by "order"; which= picks
  "site"     everything but "planned" (sync_all, make_pages: a finished competition stays on the site)
  "updating" the site's competitions minus "finished" (fixtures_update: nothing left to fetch)
  "live"     "status": "live" only (possession_value, roles: the seasons the models are fitted on)
* Names: ascii_name() is the builders' xg_model.ascii_name (letters NFKD can't split are spelled out first,
  so "Højlund" -> "Hojlund", not "Hjlund"); fold() is the same, lower case, for comparing club names.
* console_utf8(): print club and player names on a cp1255 console (or a pipe) without crashing.
"""
import glob
import json
import os
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Letters NFKD does not decompose, so encode("ASCII", "ignore") would drop them
# ("Martin Ødegaard" -> "Martin degaard"). The same table as the league repos' xg_model.py.
_TRANSLIT = str.maketrans({"ø": "o", "Ø": "O", "æ": "ae", "Æ": "Ae", "œ": "oe", "Œ": "Oe",
                           "ß": "ss", "ł": "l", "Ł": "L", "đ": "d", "Đ": "D", "ð": "d", "Ð": "D",
                           "þ": "th", "Þ": "Th", "ı": "i", "ħ": "h", "Ħ": "H"})


def ascii_name(name):
    return unicodedata.normalize("NFKD", (name or "").translate(_TRANSLIT)).encode("ASCII", "ignore").decode("ASCII").strip()


def fold(name):
    return ascii_name(name).lower()


def console_utf8():
    for s in (sys.stdout, sys.stderr):
        if s is not None and hasattr(s, "reconfigure"):
            try:
                s.reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


def child_env(extra=None):
    """The environment for a child Python: UTF-8 whatever the console's code page (cp1255 here)."""
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    env.update(extra or {})
    return env


def read_leagues(root=None):
    out = []
    for p in glob.glob(os.path.join(root or ROOT, "leagues", "*", "league.json")):
        with open(p, encoding="utf-8") as fh:
            out.append(json.load(fh))
    return sorted(out, key=lambda l: (l.get("order", 99), l["key"]))


def on_site(lg):
    return lg.get("status") != "planned"


def leagues(which="site", root=None):
    test = {"site": on_site,
            "updating": lambda l: on_site(l) and l.get("status") != "finished",
            "live": lambda l: l.get("status") == "live"}[which]
    return [l for l in read_leagues(root) if test(l)]


# ---------------------------------------------------------------- past seasons are frozen
# The user's rule (2026-12-22): routine updates never change a past season on the site. Only each competition's
# newest season (and files that are not about one season: code, indexes, crests) is copied or written. A past season
# changes only on purpose: --past-seasons (sync_all, fixtures_update, import_league, make_pages, possession_value,
# roles) or RSOCCER_PAST_SEASONS=1, which children inherit.
PAST_ENV = "RSOCCER_PAST_SEASONS"


def past_allowed():
    return os.environ.get(PAST_ENV) == "1" or "--past-seasons" in sys.argv


def allow_past_seasons(log=print):
    """Turn the opt-in on for this process and its children, and say so loudly."""
    os.environ[PAST_ENV] = "1"
    log("*** PAST SEASONS UNFROZEN for this run (--past-seasons / RSOCCER_PAST_SEASONS=1): their files may be rewritten ***")


def seasons_in_index(path):
    """The seasons listed in a data/index.js (window.LL_INDEX = {..., "seasons": {...}}), sorted; [] if unreadable."""
    try:
        with open(path, encoding="utf-8") as fh:
            t = fh.read()
        return sorted(json.loads(t[t.index("=") + 1:].strip().rstrip(";")).get("seasons") or {})
    except (OSError, ValueError):
        return []


def current_season(key, root=None):
    """A competition's newest season on the site: its data/index.js, else its newest data/<season>.js."""
    d = os.path.join(root or ROOT, key, "data")
    s = seasons_in_index(os.path.join(d, "index.js"))
    if not s and os.path.isdir(d):
        import re
        s = sorted(f[:-3] for f in os.listdir(d) if re.fullmatch(r"\d{4}-\d{2}\.js", f))
    return s[-1] if s else None


def frozen(season, current):
    """Is this season's file off limits in this run? (a past season, and no opt-in)"""
    return bool(season and current and season < current and not past_allowed())
