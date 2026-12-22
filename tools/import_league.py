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
A match file whose source size and time are as at the last import (and whose copy here is untouched) is not
unpacked and packed again: a stamp per file in %LOCALAPPDATA%\\RSoccer\\import_stamps\\<key>.json, void when the
photo fixes, pack.py or this file change. The output is the same either way, about 20x faster when little changed.
Past seasons are frozen (the user's rule, 2026-12-22): only the newest season of the source (its data/index.js)
is copied: data/, team_pages/, player_pages/ <season>.js, player_lab/<season>/ and the match files of that season's
matches; a past season's files here are neither rewritten nor removed. Files listing every season (data/index.js,
data/players_all.js, player_lab/_index.js) take the newest season from the source and keep every past season's
entry as it is here. --past-seasons (or RSOCCER_PAST_SEASONS=1) copies everything, as before.
Run tools/make_pages.py afterwards (it reads data/index.js for the cache version).
"""
import argparse
import hashlib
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
import rs_common  # noqa: E402

STAMP_DIR = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "RSoccer", "import_stamps")


class Stamps:
    """Source size + mtime per packed file, so an unchanged one is skipped. `salt` covers everything else the
    packed bytes depend on (the photo table, pack.py and this file): a different salt starts afresh."""

    def __init__(self, key, salt):
        self.path = os.path.join(STAMP_DIR, key + ".json")
        self.salt, self.new, self.skipped = salt, {}, 0
        try:
            with open(self.path, encoding="utf-8") as fh:
                d = json.load(fh)
            self.old = d["files"] if d.get("salt") == salt else {}
        except (OSError, ValueError, KeyError):
            self.old = {}

    @staticmethod
    def _sig(sp, dp):
        a, b = os.stat(sp), os.stat(dp)
        return [a.st_size, a.st_mtime_ns, b.st_size, b.st_mtime_ns]

    def wrap(self, transform):
        def run(sp, dp):
            k = os.path.basename(sp)
            if os.path.exists(dp) and self.old.get(k) == self._sig(sp, dp):
                self.new[k] = self.old[k]
                self.skipped += 1
                return False
            changed = transform(sp, dp)
            self.new[k] = self._sig(sp, dp)
            return changed
        return run

    def save(self):
        os.makedirs(STAMP_DIR, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"salt": self.salt, "files": self.new}, fh, separators=(",", ":"))
        os.replace(tmp, self.path)

# WhoScored player id -> [FotMob id, name], for players the builders could not match by name (nicknames, spelling).
# It only fills a missing photo; a photo the builder found stays.
PHOTO_GAP = re.compile(r'("pid":(\d+),"name":"((?:[^"\\]|\\.)*)","team":"((?:[^"\\]|\\.)*)","pos":(?:"[^"]*"|null),"photo":)(null|"[^"]*")')
PHOTO_URL = "https://images.fotmob.com/image_resources/playerimages/%s.png"
PLAIN_DIRS = ("data", "team_pages", "player_pages", "player_lab", "database")


def _copy(sp, dp):
    with open(sp, "rb") as fh:
        b = fh.read()
    if os.path.exists(dp):
        with open(dp, "rb") as fh:
            if fh.read() == b:
                return False
    os.makedirs(os.path.dirname(dp), exist_ok=True)
    with open(dp, "wb") as fh:
        fh.write(b)
    return True


def load_league(key):
    with open(os.path.join(ROOT, "leagues", key, "league.json"), encoding="utf-8") as fh:
        return json.load(fh)


# files tools/make_pages.py writes into <key>/data/ itself: never stale
MADE_HERE = re.compile(r"(h2h|priors|domestic|crests|stars_\d{4}-\d{2})\.js$")


def sync_tree(src, dst, transform=None, only=None, keep=None, frozen=None):
    """Mirror src -> dst. transform(path_in, path_out) writes one file and returns True if it changed.
    keep: a compiled pattern of file names in dst that are not the source's and stay.
    frozen(rel path): a past season's file, left exactly as it is here (not written, not removed)."""
    changed = removed = 0
    want = set()
    for base, _dirs, files in os.walk(src):
        for f in files:
            if only and not only(f):
                continue
            sp = os.path.join(base, f)
            rel = os.path.relpath(sp, src)
            want.add(os.path.normcase(rel))
            if frozen and frozen(rel):
                continue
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
                if (keep and keep.fullmatch(f)) or (frozen and frozen(os.path.relpath(dp, dst))):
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


SEASON = re.compile(r"(\d{4}-\d{2})")


def season_of_rel(rel):
    """The season a data / team_pages / player_pages / player_lab file belongs to ("2022-23.js", "2022-23/Team.js"),
    or None for a file of every season (index.js, players_all.js, _index.js, crests...)."""
    m = SEASON.fullmatch(rel.replace(os.sep, "/").split("/")[0].removesuffix(".js"))
    return m.group(1) if m else None


def match_seasons(src_data):
    """match id -> season, from the source's data/<season>.js (every season, played or not)."""
    out = {}
    for f in sorted(os.listdir(src_data)) if os.path.isdir(src_data) else []:
        if re.fullmatch(r"\d{4}-\d{2}\.js", f):
            with open(os.path.join(src_data, f), encoding="utf-8") as fh:
                for line in fh:
                    m = re.match(r'window\.LL_DATA\.seasons\["([^"]+)"\]=(\{.*\});?\s*$', line)
                    if m:
                        for x in json.loads(m.group(2)).get("matches") or []:
                            out.setdefault(str(x.get("id")), m.group(1))
    return out


def splice_past(text, dst, current):
    """A file listing every season (window.X = {...}): the source's text, with every past season's entry taken from
    the copy here (the seasons are obj["seasons"] or the object itself). Returns the text to write."""
    if not os.path.exists(dst):
        return text
    i = text.index("=")
    pre, body = text[:i + 1], text[i + 1:]
    sp = " " if body.startswith(" ") else ""
    new = json.loads(body.strip().rstrip(";"))
    if pre + sp + json.dumps(new, separators=(",", ":"), ensure_ascii=False) + ";\n" != text:
        raise SystemExit(f"import_league: can't keep the past seasons of {dst}: its format is not the expected one")
    with open(dst, encoding="utf-8") as fh:
        t = fh.read()
    old = json.loads(t[t.index("=") + 1:].strip().rstrip(";"))
    ns, os_ = (new.get("seasons"), old.get("seasons")) if "seasons" in new else (new, old)
    if not isinstance(ns, dict) or not isinstance(os_, dict):
        return text
    fields_new, fields_old = new.get("fields"), old.get("fields")
    for s in list(ns) + [s for s in os_ if s not in ns]:
        if not (s < current) or s not in os_:
            continue
        v = os_[s]
        if fields_new is not None and fields_old != fields_new and isinstance(v, dict) and isinstance(v.get("rows"), list):
            # the columns changed: the same old rows, put in the new columns (a new column is null for them)
            idx = {f: j for j, f in enumerate(fields_old or [])}
            v = dict(v, rows=[[r[idx[f]] if f in idx and idx[f] < len(r) else None for f in fields_new] for r in v["rows"]])
        ns[s] = v
    if "seasons" in new:
        new["seasons"] = dict(sorted(ns.items()))
    else:
        new = dict(sorted(ns.items()))
    return pre + sp + json.dumps(new, separators=(",", ":"), ensure_ascii=False) + ";\n"


SPANNING = {"data": ("index.js", "players_all.js"), "player_lab": ("_index.js",)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("league")
    ap.add_argument("--src", help="source dashboard folder (default: league.json 'source')")
    ap.add_argument("--no-stamps", action="store_true", help="unpack and pack every match file again")
    ap.add_argument("--past-seasons", action="store_true", help="copy past seasons too (frozen otherwise)")
    args = ap.parse_args()
    rs_common.console_utf8()
    if args.past_seasons:
        rs_common.allow_past_seasons()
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

    seasons = rs_common.seasons_in_index(os.path.join(src, "data", "index.js"))
    current = seasons[-1] if seasons else None
    if not current:
        raise SystemExit(f"import_league: no season list in {src}/data/index.js")
    freeze = not rs_common.past_allowed()
    print(f"  current season {current}" + (": past seasons frozen" if freeze else ": PAST SEASONS UNFROZEN (--past-seasons)"))
    past = lambda rel: freeze and rs_common.frozen(season_of_rel(rel), current)

    def spanning(d, tf):
        """index.js / players_all.js / _index.js: the source's, past seasons' entries kept from here."""
        def run(sp, dp):
            if not freeze or os.path.basename(sp) not in SPANNING.get(d, ()) or os.path.dirname(os.path.relpath(sp, os.path.join(src, d))):
                return tf(sp, dp) if tf else _copy(sp, dp)
            if tf is pack.pack_lab_file or tf is None:
                with open(sp, encoding="utf-8") as fh:
                    t = fh.read()
            else:   # fix_png_text: the same fixes, in memory
                with open(sp, encoding="utf-8") as fh:
                    t = PHOTO_GAP.sub(fill_photo, PNG_LINK.sub(r'"\1":null', fh.read()))
            return pack.write_if_changed(dp, splice_past(t, dp, current))
        return run

    # the photos seen in a frozen season's players still fill the line-ups of the current one (by_name), as before
    for f in sorted(os.listdir(os.path.join(src, "data"))):
        if past(f):
            with open(os.path.join(src, "data", f), encoding="utf-8") as fh:
                PHOTO_GAP.sub(fill_photo, fh.read())

    for d in PLAIN_DIRS:
        sd = os.path.join(src, d)
        if not os.path.isdir(sd):
            print(f"  {d}: (none in source)")
            continue
        tf = fix_png_text if d == "data" else (pack.pack_lab_file if d == "player_lab" else None)
        c, r = sync_tree(sd, os.path.join(out, d), spanning(d, tf), keep=MADE_HERE if d == "data" else None,
                         frozen=past if d != "database" else None)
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

    code = b"".join(open(os.path.join(HERE, f), "rb").read() for f in ("pack.py", "import_league.py"))
    salt = hashlib.sha1(code + json.dumps([lg.get("pack", True), sorted((list(k), sorted(v)) for k, v in by_name.items())],
                                          ensure_ascii=False).encode("utf-8")).hexdigest()
    stamps = Stamps(lg["key"], salt) if not args.no_stamps else None
    of = match_seasons(os.path.join(src, "data"))
    # a past season's match (or one no season lists) is left as it is here
    past_match = lambda rel: freeze and (of.get(os.path.basename(rel)[:-3]) or "0000-00") < current
    c, r = sync_tree(os.path.join(src, "matches_detail"), os.path.join(out, "matches_detail"), stamps.wrap(pk) if stamps else pk,
                     only=lambda f: re.fullmatch(r"\d+\.js", f) is not None, frozen=past_match)
    if stamps:
        stamps.save()
    print(f"  matches_detail: {c} packed, {r} removed" + (f" ({stamps.skipped} unchanged since the last import)" if stamps else ""))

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
