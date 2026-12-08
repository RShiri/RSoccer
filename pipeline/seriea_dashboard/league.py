"""League identity for the shared dashboard core.

Every builder in the dashboard folder imports this instead of hard-coding "seriea" / "epl" / "ucl":
the values come from `league.json` at the repo root (one per league repo; tools/sync_core.py copies
this file but never league.json). Paths are absolute.

    import league
    league.MATCH_DIR, league.SCHED_DIR, league.PNG_DIRS, league.CREST_DIR, league.team_colors(), league.NAME
"""
import importlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# RSoccer: pipeline/<key>_dashboard/ reads leagues/<key>/league.json (an old league repo: ./league.json)
_LJ = os.path.join(os.path.dirname(ROOT), "leagues", os.path.basename(HERE)[:-len("_dashboard")], "league.json")
if not os.path.exists(_LJ):
    _LJ = os.path.join(ROOT, "league.json")
with open(_LJ, encoding="utf-8") as _fh:
    CFG = json.load(_fh)

KEY = CFG["key"]                     # "seriea"
PKG = CFG["pkg"]                     # pipeline package folder: seriea/ epl/ ucl/
DASH = CFG["dash"]                   # dashboard folder name
NAME = CFG["name"]                   # "Serie A"
NAME_HE = CFG.get("name_he", NAME)
SHORT = CFG.get("short", NAME.upper())
ENV = CFG["env"]                     # env-var prefix: SERIEA_MATCH_DIR, SERIEA_TEAM_COLORS
XG_LEAGUE = CFG.get("xg_league", NAME)
FORMAT = CFG.get("format", "round_robin")

PKG_DIR = os.path.join(ROOT, PKG)
SCHED_DIR = os.path.join(PKG_DIR, "schedules")
TEAM_STATS_DIR = os.path.join(PKG_DIR, "team_stats")
OUTPUT_DIR = os.path.join(PKG_DIR, "output")
MATCH_DIR = os.environ.get(ENV + "_MATCH_DIR") or os.path.join(PKG_DIR, "matches")
PNG_SUBDIR = CFG["png_dir"]          # published PNGs (tracked)
PNG_DIRS = [os.path.join(ROOT, PNG_SUBDIR), OUTPUT_DIR]
CREST_REL = CFG["crests"]            # "team_logos/seriea", relative to the repo root
CREST_DIR = os.path.join(ROOT, *CREST_REL.split("/"))


def team_colors():
    """{team: {"primary", "secondary", ...}} from <pkg>/team_colors.py (<ENV>_TEAM_COLORS)."""
    import sys
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    mod = importlib.import_module(PKG + ".team_colors")
    return getattr(mod, ENV + "_TEAM_COLORS")


def get_team_colors_fn():
    import sys
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    return importlib.import_module(PKG + ".team_colors").get_team_colors


def front_end():
    """What the browser needs (written into data/index.js as LL_INDEX.league by build_split.py)."""
    return {k: CFG[k] for k in ("key", "name", "name_he", "brand", "short", "format", "accent", "crests") if k in CFG}
