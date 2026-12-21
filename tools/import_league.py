#!/usr/bin/env python3
"""Bring one competition's built site data into RSoccer/<key>/.

    py tools/import_league.py laliga            # from leagues/laliga/league.json "source"
    py tools/import_league.py epl --src D:/path/epl_dashboard

What it copies, from the source dashboard folder (the per-league repo's build output):
  data/*.js, team_pages/, player_pages/, player_lab/, database/   as they are
  matches_detail/*.js                                            packed (tools/pack.py, ~3x smaller)
  ../team_logos/<key>/                                           -> RSoccer/team_logos/<key>/
Links to the pipeline's matplotlib PNGs ("../<key>_png/<id>.png") are dropped ("png": null): RSoccer
stores no images and links to no other site. Every Match Centre draws its own image in the browser
(match_export.js, "Download image") instead. Files are written only when their bytes change, and files that are gone
from the source are removed here, so the copy is always exact.
Run tools/make_pages.py afterwards (it reads data/index.js for the cache version).
"""
import argparse
import json
import os
import re
import shutil
import sys

# a stored-PNG link, wherever it points (../laliga_png/, the old site, ...): the site keeps none
PNG_LINK = re.compile(r'"(png|png_dark)":\s*"[^"]*\.png"')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pack  # noqa: E402

# WhoScored player id -> [FotMob id, name], for players the builders could not match by name (nicknames, spelling).
# It only fills a missing photo; a photo the builder found stays.
PHOTO_GAP = re.compile(r'("pid":(\d+),"name":"((?:[^"\\]|\\.)*)","team":"((?:[^"\\]|\\.)*)","pos":(?:"[^"]*"|null),"photo":)(null|"[^"]*")')
PHOTO_URL = "https://images.fotmob.com/image_resources/playerimages/%s.png"
PLAIN_DIRS = ("data", "team_pages", "player_pages", "player_lab", "database")


def load_league(key):
    with open(os.path.join(ROOT, "leagues", key, "league.json"), encoding="utf-8") as fh:
        return json.load(fh)


# files tools/make_pages.py writes into <key>/data/ itself: never stale
MADE_HERE = re.compile(r"(h2h|priors|domestic|crests|stars_\d{4}-\d{2})\.js$")


def sync_tree(src, dst, transform=None, only=None, keep=None):
    """Mirror src -> dst. transform(path_in, path_out) writes one file and returns True if it changed.
    keep: a compiled pattern of file names in dst that are not the source's and stay."""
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
        stale = []
        have = 0
        for base, _dirs, files in os.walk(dst):
            for f in files:
                have += 1
                dp = os.path.join(base, f)
                if keep and keep.fullmatch(f):
                    have -= 1
                    continue
                if os.path.normcase(os.path.relpath(dp, dst)) not in want:
                    stale.append(dp)
        # A missing or half-built source must never wipe the published copy.
        if stale and (not want or (have >= 20 and len(stale) > 0.2 * have)):
            raise SystemExit(f"refusing to remove {len(stale)} of {have} files in {dst}: "
                             f"source {src} has {len(want)} (missing or incomplete?)")
        for dp in stale:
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

    with open(os.path.join(ROOT, "leagues", "player_photos.json"), encoding="utf-8") as fh:
        extra = json.load(fh)
    by_name = {}   # (team, player) -> the photos seen for it, for the line-ups (they carry no player id)

    def fill_photo(m):
        pid, photo = m.group(2), m.group(5)
        if photo == "null" and pid in extra:
            photo = '"' + PHOTO_URL % extra[pid][0] + '"'
        if photo != "null":
            by_name.setdefault((json.loads('"%s"' % m.group(4)), json.loads('"%s"' % m.group(3))), set()).add(photo.strip('"'))
        return m.group(1) + photo

    def fix_png_text(sp, dp):
        with open(sp, encoding="utf-8") as fh:
            t = fh.read()
        t = PHOTO_GAP.sub(fill_photo, PNG_LINK.sub(r'"\1":null', t))
        return pack.write_if_changed(dp, t)

    for d in PLAIN_DIRS:
        sd = os.path.join(src, d)
        if not os.path.isdir(sd):
            print(f"  {d}: (none in source)")
            continue
        tf = fix_png_text if d == "data" else (pack.pack_lab_file if d == "player_lab" else None)
        c, r = sync_tree(sd, os.path.join(out, d), tf, keep=MADE_HERE if d == "data" else None)
        print(f"  {d}: {c} written, {r} removed")

    def fix_detail(obj):
        if isinstance(obj, dict):
            for k in ("png", "png_dark"):
                if isinstance(obj.get(k), str):
                    obj[k] = None
            for side in ("home", "away"):
                team = (obj.get(side) or {}).get("name")
                lu = (obj.get("lineups") or {}).get(side) or {}
                for p in [q for v in lu.values() if isinstance(v, list) for q in v if isinstance(q, dict)]:
                    seen = by_name.get((team, p.get("name")), ())
                    if "photo" in p and not p["photo"] and len(seen) == 1:   # two photos for one name: leave it
                        p["photo"] = next(iter(seen))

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
