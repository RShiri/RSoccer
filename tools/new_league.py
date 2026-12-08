#!/usr/bin/env python3
"""Add a competition to RSoccer: its config here, and its own data-source repo X<KEY> made from XSERIEA.

    py tools/new_league.py bundesliga                 # a preset (bundesliga, ligue1): config + local repo
    py tools/new_league.py ligue1 --github            # ... and create + push github.com/RShiri/XLIGUE1 (public)
    py tools/new_league.py mykey --name "Eredivisie" --he "ארדיביזי" --country Netherlands --country-he הולנד \
        --fotmob 57 --ws-url https://www.whoscored.com/Regions/155/Tournaments/13/Netherlands-Eredivisie \
        --accent "#ff6a00" --teams 18

What it writes:
  1. leagues/<key>/league.json, with "status": "planned". A planned competition is left out of the site
     (make_pages), the home page and the update process (sync_all) until you set it to "live".
  2. Desktop\\X<KEY>\\ : every tracked file of XSERIEA with "seriea" -> <key> in paths and text (tools/sync_core.py
     pairs: package, dashboard folder, crest folder, env prefix, names, accent) plus the WhoScored region /
     tournament / slug. No data comes along: no schedules, no raw matches, no built files, an empty journal.
     A git repo with one commit; --github also creates the public GitHub repo and pushes.

Then, to bring it online (README_HE.md section 6):
  py <key>/build_schedule.py --season 2026-27          (in X<KEY>: fixtures + results from FotMob)
  find the season's first WhoScored match id, then py <key>/scrape_range.py 2026-27 <first> <first+800>
  py <key>_update.py --no-scrape                       (every builder)
  set "status": "live" in leagues/<key>/league.json; the next RSoccer_Update tick imports and publishes it.
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DESK = os.path.dirname(ROOT)
TEMPLATE_KEY = "seriea"
TEMPLATE_REPO = os.path.join(DESK, "XSERIEA")
sys.path.insert(0, HERE)
from sync_core import pairs, translate  # noqa: E402

PRESETS = {
    "bundesliga": dict(name="Bundesliga", he="בונדסליגה", country="Germany", country_he="גרמניה", fotmob=54,
                       ws_url="https://www.whoscored.com/Regions/81/Tournaments/3/Germany-Bundesliga",
                       accent="#e2231a", teams=18, order=5, ccode="GER", fotmob_names=["bundesliga", "1. bundesliga"]),
    "ligue1": dict(name="Ligue 1", he="ליגה 1", country="France", country_he="צרפת", fotmob=53,
                   ws_url="https://www.whoscored.com/Regions/74/Tournaments/22/France-Ligue-1",
                   accent="#1e9bff", teams=18, order=6, ccode="FRA",
                   fotmob_names=["ligue 1", "ligue1", "ligue 1 mcdonald's", "ligue 1 uber eats"]),
}

# generated data and per-league state that must not be copied into a new league's repo
SKIP = re.compile(r"^(PROGRESS\.md|league\.json|{k}/schedules/|{k}/ws_range_|{k}/whoscored_ids\.json|{k}/team_stats/|team_logos/{k}/|"
                  r"{k}_dashboard/(data|matches_detail|player_lab|team_pages|player_pages|database)/|"
                  r"{k}_dashboard/[^/]+\.js$)".format(k=TEMPLATE_KEY))
TEXT = (".py", ".ps1", ".md", ".json", ".js", ".txt", ".css", ".html", ".gitignore")


def darker(hexc, f=0.72):
    h = hexc.lstrip("#")
    return "#" + "".join(f"{int(int(h[i:i + 2], 16) * f):02x}" for i in (0, 2, 4))


def config(key, o, tpl):
    words = o["name"].split(" ", 1)
    cfg = dict(tpl)
    cfg.update({
        "key": key, "pkg": key, "dash": f"{key}_dashboard", "png_dir": f"{key}_png", "crests": f"team_logos/{key}",
        "env": key.upper(), "name": o["name"], "name_he": o["he"],
        "brand": [words[0], words[1] if len(words) > 1 else ""], "short": key.upper(),
        "xg_league": o["name"].replace(" ", ""), "fotmob_id": o["fotmob"], "format": "round_robin",
        "accent": o["accent"], "palette": {"accent": o["accent"], "accent_dim": darker(o["accent"])},
        "aliases": [], "country": o["country"], "country_he": o["country_he"], "order": o.get("order", 9),
        "status": "planned", "source": f"../X{key.upper()}/{key}_dashboard", "own_files": ["portfolio-content.js"],
        "ws_url": o["ws_url"], "seasons_wanted": tpl.get("seasons_wanted", ["2026-27"]), "teams": o.get("teams", 20),
        "repo": f"https://github.com/RShiri/X{key.upper()}",
        "ccode": o.get("ccode", o["country"][:3].upper()), "fotmob_names": o.get("fotmob_names") or [o["name"].lower()],
        "_doc": f"{o['name']}: planned. Pipeline in its own repo X{key.upper()} (made by tools/new_league.py from XSERIEA).",
    })
    return cfg


def ws_parts(url):
    m = re.search(r"/Regions/(\d+)/Tournaments/(\d+)/([^/?#]+)", url)
    if not m:
        raise SystemExit(f"not a WhoScored tournament URL: {url}")
    return f"Regions/{m.group(1)}/Tournaments/{m.group(2)}", m.group(3)


def make_repo(cfg, tpl, github):
    dest = os.path.join(DESK, "X" + cfg["key"].upper())
    if os.path.exists(dest):
        print(f"  {dest} exists, left as it is")
        return dest
    names = cfg.get("fotmob_names") or [cfg["name"].lower()]
    country = {"GER": "GERMANY", "FRA": "FRANCE"}.get(cfg.get("ccode", ""), cfg["country"].upper())
    # Italy-specific bits of the template first (FotMob league id / names / country code, quoted folder names)
    reps = [('{"serie a", "seriea", "serie a enilive", "serie a tim"}', "{" + ", ".join(json.dumps(n) for n in names) + "}"),
            ('FOTMOB_LEAGUE_ID", "55"', f'FOTMOB_LEAGUE_ID", "{cfg["fotmob_id"]}"'),
            ('FOTMOB_LEAGUE_ID", 55)', f'FOTMOB_LEAGUE_ID", {cfg["fotmob_id"]})'),
            ('"ITALY"', json.dumps(country)), ('"ITA"', json.dumps(cfg.get("ccode", cfg["country"][:3].upper()))),
            ('"Italy"', json.dumps(cfg["country"])), ('"serie a" in', json.dumps(names[0]) + " in"),
            ('"seriea"', json.dumps(cfg["key"])), ("'seriea'", repr(cfg["key"])), ("seriea_", cfg["key"] + "_"),
            ("league id 55", f"league id {cfg['fotmob_id']}"), ("Italian top flight", f"{cfg['country']} top flight")]
    reps += pairs(tpl, cfg)
    a, sa = ws_parts(tpl["ws_url"])
    b, sb = ws_parts(cfg["ws_url"])
    reps += [(a, b), (sa, sb), ("XSERIEA", "X" + cfg["key"].upper())]
    files = subprocess.run(["git", "ls-files"], cwd=TEMPLATE_REPO, capture_output=True, text=True, check=True).stdout.split()
    n = 0
    for f in files:
        if SKIP.match(f):
            continue
        out = translate(f, [(TEMPLATE_KEY + "_dashboard", cfg["key"] + "_dashboard"), (TEMPLATE_KEY + "/", cfg["key"] + "/"),
                            (TEMPLATE_KEY + "_update", cfg["key"] + "_update")])
        src, dst = os.path.join(TEMPLATE_REPO, f), os.path.join(dest, out)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if f.endswith(TEXT) and not f.startswith(("xg_core", "xgot_core")):   # the shared models stay as they are
            with open(src, encoding="utf-8", newline="") as fh:
                t = fh.read()
            t = translate(t, reps + [(TEMPLATE_KEY + "_update", cfg["key"] + "_update")])
            with open(dst, "w", encoding="utf-8", newline="") as fh:
                fh.write(t)
        else:
            with open(src, "rb") as fh, open(dst, "wb") as gh:
                gh.write(fh.read())
        n += 1
    for d in (f"{cfg['key']}/schedules", f"team_logos/{cfg['key']}"):
        os.makedirs(os.path.join(dest, d), exist_ok=True)
        open(os.path.join(dest, d, ".gitkeep"), "w").close()
    local = {k: v for k, v in cfg.items() if k != "source"}
    with open(os.path.join(dest, "league.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(local, ensure_ascii=False, indent=2) + "\n")
    with open(os.path.join(dest, "PROGRESS.md"), "w", encoding="utf-8") as fh:
        fh.write(f"# {cfg['name']} — progress journal\n\n<!-- progress:scrapes -->\n\n<!-- progress:platform -->\n\n<!-- progress:lessons -->\n")
    print(f"  {dest}: {n} files from XSERIEA")
    git = lambda *a: subprocess.run(["git", *a], cwd=dest, check=True, capture_output=True, text=True)
    git("init", "-q", "-b", "main")
    git("add", "-A")
    git("commit", "-q", "-m", f"X{cfg['key'].upper()}: {cfg['name']} pipeline from the XSERIEA template\n\n"
        "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>")
    if github:
        subprocess.run(["gh", "repo", "create", f"RShiri/X{cfg['key'].upper()}", "--public", "--source", ".", "--remote", "origin",
                        "--description", f"{cfg['name']} data source for RSoccer (scrape + build)"], cwd=dest, check=True)
        subprocess.run(["git", "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential",
                        "push", "-q", "-u", "origin", "main"], cwd=dest, check=True)
    return dest


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("key")
    for f in ("name", "he", "country", "country-he", "ws-url", "accent"):
        ap.add_argument("--" + f)
    ap.add_argument("--fotmob", type=int)
    ap.add_argument("--teams", type=int)
    ap.add_argument("--no-repo", action="store_true", help="only leagues/<key>/league.json")
    ap.add_argument("--github", action="store_true", help="also create + push the public GitHub repo")
    a = ap.parse_args()
    key = a.key.lower()
    o = dict(PRESETS.get(key, {}))
    for k, v in (("ccode", None), ("name", a.name), ("he", a.he), ("country", a.country), ("country_he", a.country_he),
                 ("ws_url", a.ws_url), ("accent", a.accent), ("fotmob", a.fotmob), ("teams", a.teams)):
        if v is not None:
            o[k] = v
    missing = [k for k in ("name", "he", "country", "country_he", "ws_url", "accent", "fotmob") if k not in o]
    if missing:
        raise SystemExit("missing: " + ", ".join(missing))
    with open(os.path.join(ROOT, "leagues", TEMPLATE_KEY, "league.json"), encoding="utf-8") as fh:
        tpl = json.load(fh)
    cfg = config(key, o, tpl)
    p = os.path.join(ROOT, "leagues", key, "league.json")
    if os.path.exists(p):
        print(f"  {p} exists, left as it is")
        with open(p, encoding="utf-8") as fh:
            cfg = json.load(fh)
    else:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n")
        print(f"  wrote {p}")
    if not a.no_repo:
        make_repo(cfg, tpl, a.github)


if __name__ == "__main__":
    main()
