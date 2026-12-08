#!/usr/bin/env python3
"""Bring one competition's built site data into RSoccer/<key>/.

    py tools/import_league.py laliga            # from leagues/laliga/league.json "source"
    py tools/import_league.py epl --src D:/path/epl_dashboard

What it copies, from the source dashboard folder (the per-league repo's build output):
  data/*.js, team_pages/, player_pages/, player_lab/, database/   as they are
  matches_detail/*.js                                            packed (tools/pack.py, ~3x smaller)
  ../team_logos/<key>/                                           -> RSoccer/team_logos/<key>/
Links to matplotlib PNGs ("../<key>_png/<id>.png") are pointed at the old site, which keeps hosting them,
so RSoccer itself ships no PNGs. Files are written only when their bytes change, and files that are gone
from the source are removed here, so the copy is always exact.
Run tools/make_pages.py afterwards (it reads data/index.js for the cache version).
"""
import argparse
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pack  # noqa: E402

PLAIN_DIRS = ("data", "team_pages", "player_pages", "player_lab", "database")


def load_league(key):
    with open(os.path.join(ROOT, "leagues", key, "league.json"), encoding="utf-8") as fh:
        return json.load(fh)


def sync_tree(src, dst, transform=None, only=None):
    """Mirror src -> dst. transform(path_in, path_out) writes one file and returns True if it changed."""
    changed = removed = 0
    want = set()
    for base, _dirs, files in os.walk(src):
        for f in files:
            if only and not only(f):
                continue
            sp = os.path.join(base, f)
            rel = os.path.relpath(sp, src)
            want.add(os.path.normcase(rel))
            dp = os.path.join(dst, rel)
            if transform:
                changed += bool(transform(sp, dp))
            else:
                with open(sp, "rb") as fh:
                    b = fh.read()
                if os.path.exists(dp) and open(dp, "rb").read() == b:
                    continue
                os.makedirs(os.path.dirname(dp), exist_ok=True)
                with open(dp, "wb") as fh:
                    fh.write(b)
                changed += 1
    if os.path.isdir(dst):
        for base, _dirs, files in os.walk(dst):
            for f in files:
                dp = os.path.join(base, f)
                if os.path.normcase(os.path.relpath(dp, dst)) not in want:
                    os.remove(dp)
                    removed += 1
    return changed, removed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("league")
    ap.add_argument("--src", help="source dashboard folder (default: league.json 'source')")
    args = ap.parse_args()
    lg = load_league(args.league)
    src = os.path.abspath(args.src or os.path.join(ROOT, lg["source"]))
    out = os.path.join(ROOT, lg["key"])
    png_old = "../" + lg["png_dir"] + "/"
    png_new = lg.get("png_base")

    def fix_png_text(sp, dp):
        with open(sp, encoding="utf-8") as fh:
            t = fh.read()
        if png_new:
            t = t.replace('"' + png_old, '"' + png_new)
        return pack.write_if_changed(dp, t)

    for d in PLAIN_DIRS:
        sd = os.path.join(src, d)
        if not os.path.isdir(sd):
            print(f"  {d}: (none in source)")
            continue
        c, r = sync_tree(sd, os.path.join(out, d), fix_png_text if d == "data" else None)
        print(f"  {d}: {c} written, {r} removed")

    def fix_detail(obj):
        if png_new and isinstance(obj, dict) and isinstance(obj.get("png"), str):
            obj["png"] = obj["png"].replace(png_old, png_new)

    def pk(sp, dp):
        if lg.get("pack", True):
            return pack.pack_file(sp, dp, fix_detail)
        return fix_png_text(sp, dp)   # a competition with its own match.js that can't unpack yet

    c, r = sync_tree(os.path.join(src, "matches_detail"), os.path.join(out, "matches_detail"), pk,
                     only=lambda f: re.fullmatch(r"\d+\.js", f) is not None)
    print(f"  matches_detail: {c} packed, {r} removed")

    crest_src = os.path.join(os.path.dirname(src), lg["crests"])
    c, r = sync_tree(crest_src, os.path.join(ROOT, "team_logos", lg["key"]))
    print(f"  crests: {c} written, {r} removed")

    site = os.path.join(ROOT, "leagues", lg["key"], "site")
    for f in lg.get("own_files", []):
        sp = os.path.join(src, f)
        if os.path.exists(sp):
            os.makedirs(site, exist_ok=True)
            shutil.copyfile(sp, os.path.join(site, f))
    print("import_league:", lg["key"], "done ->", out)


if __name__ == "__main__":
    main()
