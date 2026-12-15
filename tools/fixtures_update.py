"""FotMob-only fixture updater: keeps fixtures, kick-off times and results current on RSoccer
without opening Chrome or touching WhoScored (no scraping, no 40-a-day budget used).

    py tools/fixtures_update.py              # every live competition: refresh, rebuild if changed, publish
    py tools/fixtures_update.py --only epl   # one competition
    py tools/fixtures_update.py --no-push    # rebuild and commit locally, push nothing

What a run does, per competition (its source repo from leagues/<key>/league.json "source"):
    1. <pkg>/build_schedule.py --season <newest>     FotMob's public pages (fotmob_pages.py), no browser
    2. only if the schedule file changed: <pkg>_dashboard/build_site.py   (the season bundle: fixtures,
       results, table; matches over but not scraped show as "result only" until a scrape saves them)
    3. commit just the schedule + dashboard in that repo and push (never force; merge if rejected)
Then, if any competition changed, sync_all.publish(): import_league, make_pages, commit and push RSoccer.

Registered as \\RSoccer\\RSoccer_Fixtures (tools/register_fixtures_task.ps1, every 3 hours). It is NOT the
full updater: \\RSoccer\\RSoccer_Update (sync_all.py --auto) is kept off by the user's choice
(2026-12-13), so new matches get their shot and pass data only from a scrape started by hand.
Skips a competition whose scrape lock is held (a scrape started by hand), and skips the whole tick
if another fixtures run is still going. Log: %LOCALAPPDATA%\\RSoccer\\update.log ("fixtures:" lines).
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sync_all as S  # noqa: E402  (log, run, leagues, pipeline, newest_season, lock_held, publish)


def read_bytes(p):
    if not os.path.exists(p):
        return None
    with open(p, "rb") as fh:
        return fh.read()


def content_hash(raw):
    """The schedule without its "generated_utc" stamp, which changes on every fetch."""
    if raw is None:
        return None
    try:
        d = json.loads(raw.decode("utf-8"))
        d.pop("generated_utc", None)
        return hashlib.sha1(json.dumps(d, sort_keys=True).encode("utf-8")).hexdigest()
    except ValueError:
        return hashlib.sha1(raw).hexdigest()


def git_push(repo, paths, msg, push):
    S.run(["git", "add", "--", *paths], cwd=repo)
    rc, _ = S.run(["git", "diff", "--cached", "--quiet"], cwd=repo)
    if rc == 0:
        return "nothing to commit"
    rc, _ = S.run(["git", "commit", "-q", "-m", msg], cwd=repo)
    if rc:
        return f"commit rc={rc}"
    if not push:
        return "committed"
    rc, _ = S.run(["git", *S.GH, "push", "-q", "origin", "HEAD"], cwd=repo)
    if rc:   # rejected: merge (never force) and push again
        S.run(["git", *S.GH, "pull", "--no-rebase", "-q", "origin", "HEAD"], cwd=repo)
        rc, _ = S.run(["git", *S.GH, "push", "-q", "origin", "HEAD"], cwd=repo)
    return "pushed" if rc == 0 else f"push rc={rc}"


def update(lg, push):
    """True when the competition's schedule changed and it was rebuilt."""
    repo, pkg = S.pipeline(lg)
    name = os.path.basename(pkg)
    season = S.newest_season(pkg)
    if not season:
        S.log(f"fixtures: {lg['key']}: no schedule on disk, skipped")
        return False
    if S.lock_held(lg):
        S.log(f"fixtures: {lg['key']}: scrape lock held, skipped")
        return False
    sched = os.path.join(pkg, "schedules", f"SCHEDULE_{season}.json")
    old = read_bytes(sched)
    rc, _ = S.run([S.PY_CON, "-u", os.path.join(name, "build_schedule.py"), "--season", season], cwd=repo)
    if rc:
        S.log(f"fixtures: {lg['key']}: build_schedule rc={rc}, schedule kept as it was")
        return False
    if content_hash(read_bytes(sched)) == content_hash(old):
        if old is not None:   # only the fetch stamp moved: put the file back, so git sees no change
            with open(sched, "wb") as fh:
                fh.write(old)
        S.log(f"fixtures: {lg['key']} {season}: no change")
        return False
    dash = name + "_dashboard"
    rc, _ = S.run([S.PY_CON, "-u", os.path.join(dash, "build_site.py")], cwd=repo)
    if rc:
        S.log(f"fixtures: {lg['key']}: build_site rc={rc}, not published")
        return False
    note = git_push(repo, [os.path.join(name, "schedules"), dash], f"[{name.upper()}] fixtures and results from FotMob ({season})", push)
    S.log(f"fixtures: {lg['key']} {season}: schedule changed, rebuilt, {note}")
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="*", help="competition keys (default: every live one)")
    ap.add_argument("--no-push", action="store_true")
    args = ap.parse_args()

    os.makedirs(S.STATE_DIR, exist_ok=True)
    lock = open(os.path.join(S.LOCK_DIR, "rsoccer_fixtures.lock"), "a+")
    try:
        import msvcrt
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    except (OSError, ImportError):
        if os.name == "nt":
            S.log("fixtures: another fixtures run is still going, skipped")
            return

    changed = []
    for lg in S.leagues():
        if lg.get("static") or lg.get("status") == "finished" or not lg.get("source"):
            continue
        if args.only and lg["key"] not in args.only:
            continue
        if not os.path.isdir(S.pipeline(lg)[1]):
            continue
        try:
            if update(lg, not args.no_push):
                changed.append(lg["key"])
        except Exception as e:   # one competition failing never stops the others
            S.log(f"fixtures: {lg['key']}: {type(e).__name__}: {e}")
    if changed:
        ok = S.publish(not args.no_push, [f"fixtures from FotMob: {', '.join(changed)}"])
        S.log(f"fixtures: published ({', '.join(changed)})" if ok else "fixtures: publish failed")
    else:
        S.log("fixtures: nothing changed")


if __name__ == "__main__":
    main()
