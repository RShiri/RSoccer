#!/usr/bin/env python3
"""Bring RSoccer up to date and publish it: the one command a scheduled task runs.

    py tools/sync_all.py              # import every league, Serie A update, pages, commit + push
    py tools/sync_all.py --no-push    # everything but the push
    py tools/sync_all.py --no-scrape  # skip the Serie A WhoScored scrape (fixtures + rebuild only)
    py tools/sync_all.py --match-days # only if a fixture kicked off in the last 30 h (scheduled task)

1. import_league.py for each competition that has a "source" build folder (La Liga, EPL, UCL);
   their own repos keep scraping and building on their existing schedules.
2. Serie A, whose pipeline lives here (pipeline/): refresh the FotMob fixtures, scrape new played
   matches from WhoScored, rebuild its dashboard data, import it.
3. make_pages.py, then commit + push only if something changed (push through the gh login, so no
   credential window ever opens). A log line goes to PROGRESS.md.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable
GH = ["-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential"]


def run(args, cwd=ROOT, check=False):
    print("$", " ".join(args), flush=True)
    r = subprocess.run(args, cwd=cwd, text=True, encoding="utf-8", errors="replace",
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    tail = "\n".join(r.stdout.strip().splitlines()[-6:])
    if tail:
        print(tail, flush=True)
    if check and r.returncode:
        raise SystemExit(f"failed ({r.returncode}): {' '.join(args)}")
    return r.returncode, r.stdout


def leagues():
    out = []
    for k in sorted(os.listdir(os.path.join(ROOT, "leagues"))):
        p = os.path.join(ROOT, "leagues", k, "league.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                out.append(json.load(fh))
    return out


def recent_matches(hours=30):
    """Fixtures, in any competition, that kicked off in the last `hours`: the scheduled task
    runs every 2 h but only does the work on match days (Fri-Mon, midweek rounds, Champions
    League nights) and the morning after. Schedules are read from each league's own pipeline
    (<source without _dashboard>/schedules), so this costs nothing on a quiet day."""
    now = datetime.datetime.now(datetime.timezone.utc)
    found = []
    for lg in leagues():
        src = lg.get("source")
        if lg.get("static") or not src:
            continue
        sched = os.path.join(ROOT, src.replace("_dashboard", ""), "schedules")
        if not os.path.isdir(sched):
            continue
        for f in sorted(os.listdir(sched))[-1:]:          # the newest season only
            try:
                with open(os.path.join(sched, f), encoding="utf-8") as fh:
                    ms = json.load(fh).get("matches", [])
            except (OSError, ValueError):
                continue
            for m in ms:
                k = m.get("kickoff_utc")
                if not k:
                    continue
                try:
                    t = datetime.datetime.fromisoformat(k.replace("Z", "+00:00"))
                except ValueError:
                    continue
                if now - datetime.timedelta(hours=hours) <= t <= now:
                    found.append(f"{lg['key']}: {m.get('home')} v {m.get('away')}")
    return found


def seriea(scrape):
    from seriea_update import update   # pipeline/seriea_update.py
    return update(scrape=scrape)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--no-scrape", action="store_true")
    ap.add_argument("--match-days", action="store_true",
                    help="do nothing unless some competition had a fixture in the last 30 h (the scheduled task uses this)")
    a = ap.parse_args()
    if sys.stdout is not None and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")          # club names with accents on a cp1255 console
    if a.match_days:
        recent = recent_matches()
        if not recent:
            print("sync_all: no fixture in the last 30 h in any competition, nothing to do")
            return
        print(f"sync_all: {len(recent)} recent fixture(s), e.g. {recent[0]}")
    notes = []
    for lg in leagues():
        if lg.get("static") or not lg.get("source"):
            continue
        if lg["key"] == "seriea":
            sys.path.insert(0, os.path.join(ROOT, "pipeline"))
            try:
                notes.append("seriea: " + seriea(not a.no_scrape))
            except Exception as exc:          # one league failing must not stop the others
                notes.append(f"seriea FAILED: {exc}")
                continue
        rc, _ = run([PY, os.path.join(HERE, "import_league.py"), lg["key"]])
        if rc:
            notes.append(f"{lg['key']} import rc={rc}")
    run([PY, os.path.join(HERE, "make_pages.py")], check=True)
    run(["git", "add", "-A"])
    rc, _ = run(["git", "diff", "--cached", "--quiet"])
    if rc == 0:
        print("sync_all: nothing changed")
        return
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(os.path.join(ROOT, "PROGRESS.md"), "a", encoding="utf-8") as fh:
        fh.write(f"- {stamp} sync_all: {'; '.join(notes) or 'imported'}\n")
    run(["git", "add", "PROGRESS.md"])
    run(["git", "commit", "-q", "-m", f"[RSoccer] sync {stamp}"], check=True)
    if not a.no_push:
        rc, out = run(["git", *GH, "push", "-q", "origin", "main"])
        if rc:   # rejected: merge (never force) and push again
            run(["git", *GH, "pull", "--no-rebase", "-q", "origin", "main"], check=True)
            run(["git", *GH, "push", "-q", "origin", "main"], check=True)
    print("sync_all: done")


if __name__ == "__main__":
    main()
