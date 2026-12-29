# -*- coding: utf-8 -*-
"""The tactical analysis of every club, for the team page's second view: pv/tactics/<key>.js (which clubs have one) and
pv/tactics/<key>/<season>/<club>.js (window.LL_TAC_ONE).

    py tools/tactics.py                    # run by sync_all.publish(): only the leagues whose matches or texts changed
    py tools/tactics.py --league epl       # one league      --force  even if nothing changed      --facts Arsenal  the facts a text may use
    py tools/tactics.py --league epl --club Arsenal --stamp     # after writing tools/club_report/text/epl-arsenal.json: keeps the ranks it was written on

League competitions with WhoScored events, newest season only (past seasons are frozen). One child process per league, two at a time."""
import argparse
import concurrent.futures as cf
import contextlib
import glob
import hashlib
import importlib
import io
import json
import os
import subprocess
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rs_common                                                # noqa: E402

ROOT = os.path.dirname(HERE)
CODE = os.path.join(HERE, "club_report")
OUT = os.path.join(ROOT, "pv", "tactics")
MIN_MATCHES = 6                                                  # before that, a rank or a first half against a second half says nothing


def write(path, text):
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            if fh.read() == text:
                return False
    except OSError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(path + ".tmp", path)
    return True


def keys():
    return [lg["key"] for lg in rs_common.leagues("updating", ROOT) if lg.get("events_source") != "sofascore" and lg.get("format") != "cup" and lg.get("source") and lg.get("pkg")]


def stamp(key, season):
    """What the league's files are made from: its raw matches, the built files the steps read, this code and the texts."""
    with open(os.path.join(ROOT, "leagues", key, "league.json"), encoding="utf-8") as fh:
        lg = json.load(fh)
    raw = os.path.normpath(os.path.join(ROOT, lg["source"], "..", lg["pkg"], "matches", season))
    files = glob.glob(os.path.join(raw, "*.json"))
    h = hashlib.md5(json.dumps(sorted((os.path.basename(f), os.path.getsize(f), int(os.path.getmtime(f))) for f in files)).encode())
    for f in [__file__] + sorted(glob.glob(os.path.join(CODE, "*.py"))) + sorted(glob.glob(os.path.join(CODE, "text", key + "-*.json"))) + [
            os.path.join(ROOT, *p) for p in ((key, "team_pages", season + ".js"), ("pv", f"{key}_{season}.js"), ("pv", f"chances_{key}_{season}.js"), ("pv", f"keeper_{key}.js"), ("roles", f"{key}_{season}.js"))]:
        if os.path.exists(f):
            with open(f, "rb") as fh:
                h.update(fh.read())
    return h.hexdigest()


def league(key, only=None, facts=False, stamp_text=False):
    """Every club of one league, in this process: the matches are read once, the steps are run again for each club."""
    os.environ["CR_KEY"] = key
    sys.path.insert(0, CODE)
    import cfg
    import load
    season, bad, idx, wrote = cfg.SEASON, [], {}, 0
    with contextlib.redirect_stdout(io.StringIO()):
        load.main()
        import analyze
    with open(os.path.join(ROOT, key, "team_pages", season + ".js"), encoding="utf-8") as fh:
        t = fh.read()
    clubs = sorted(json.loads(t[t.index("={", t.rindex("window.")) + 1:].rstrip().rstrip(";"))["teams"])
    for club in clubs:
        if only and club != only:
            continue
        name = rs_common.ascii_name(club)
        if analyze.table.get(analyze.ALIAS.get(name, name), {}).get("mp", 0) < MIN_MATCHES:
            continue
        cfg.set_club(club)
        try:
            for step in ("club", "deep", "extra", "goals", "facts", "say"):
                sys.modules.pop(step, None)
                with contextlib.redirect_stdout(io.StringIO()):
                    m = importlib.import_module(step)
        except Exception:                                       # one club's odd data must not stop the others; its last file stays
            bad.append(f"{club}: {step}: " + traceback.format_exc().strip().splitlines()[-1]); traceback.print_exc()
        else:
            if facts:
                for k, f in m.F.items():
                    print(k, "|", f["s"], "|", f.get("rank_s", ""), "|", f.get("avg_s", ""), "|", f["label"])
                return 0
            if stamp_text and m.HW.get("text"):
                with open(cfg.HAND, "w", encoding="utf-8", newline="\n") as fh:
                    json.dump({"mp": m.v("mp"), "ranks": m.snapshot(m.HW["text"]), "text": m.HW["text"]}, fh, ensure_ascii=False, indent=1)
            if m.ERR:
                bad += [f"{club}: {' · '.join(e)}" for e in m.ERR[:8]]
            else:
                wrote += write(os.path.join(OUT, key, season, cfg.SLUG + ".js"), "window.LL_TAC_ONE=" + json.dumps(m.OUT, ensure_ascii=False, separators=(",", ":")) + ";\n")
        if os.path.exists(os.path.join(OUT, key, season, cfg.SLUG + ".js")):
            idx[club] = cfg.SLUG
    if not only:
        index(key, season, idx)
    print(f"{key} {season}: {len(idx)} clubs, {wrote} files changed" + (f", {len(bad)} problems" if bad else ""))
    for b in bad:
        print("  " + b)
    return 1 if bad else 0


def index(key, season=None, idx=None):
    p = os.path.join(OUT, key + ".js")
    try:
        with open(p, encoding="utf-8") as fh:
            d = json.loads(fh.read().split("=", 1)[1].rstrip().rstrip(";"))
    except (OSError, ValueError, IndexError):
        d = {}
    if idx:
        d[season] = idx
    write(p, "window.LL_TAC=" + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--league"); ap.add_argument("--club"); ap.add_argument("--force", action="store_true"); ap.add_argument("--facts"); ap.add_argument("--stamp", action="store_true"); ap.add_argument("--child", action="store_true")
    a = ap.parse_args()
    rs_common.console_utf8()
    if a.child or a.facts or a.club:
        return league(a.league, a.facts or a.club, bool(a.facts), a.stamp)
    for lg in rs_common.leagues("site", ROOT):
        index(lg["key"])                                        # every competition has the list, empty where there is no analysis
    sp = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "RSoccer", "tactics", "stamps.json")
    try:
        with open(sp, encoding="utf-8") as fh:
            old = json.load(fh)
    except (OSError, ValueError):
        old = {}
    todo = []
    for k in keys():
        if a.league and k != a.league:
            continue
        s = stamp(k, rs_common.current_season(k, ROOT))
        if a.force or old.get(k) != s:
            todo.append((k, s))
        else:
            print(k, "unchanged")
    t0, rc = time.time(), 0
    with cf.ThreadPoolExecutor(2) as ex:                         # about 1.5 GB each
        jobs = [(k, s, ex.submit(subprocess.run, [sys.executable, os.path.abspath(__file__), "--child", "--league", k], capture_output=True, text=True, encoding="utf-8", env=rs_common.child_env())) for k, s in todo]
        for k, s, j in jobs:
            r = j.result()
            print(r.stdout.strip() or r.stderr.strip()[-600:])
            if r.returncode:
                rc = 1
                print(r.stderr.strip()[-600:])
            else:
                old[k] = s
    write(sp, json.dumps(old))
    print(f"{time.time() - t0:.0f} s")
    return rc


if __name__ == "__main__":
    sys.exit(main())
