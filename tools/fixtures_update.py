"""FotMob-only fixture updater: keeps fixtures, kick-off times and results current on RSoccer
without opening Chrome or touching WhoScored (no scraping, no 40-a-day budget used).

    py tools/fixtures_update.py              # every live competition: refresh, rebuild if changed, publish
    py tools/fixtures_update.py --only epl   # one competition
    py tools/fixtures_update.py --no-push    # rebuild and commit locally, push nothing

What a run does, per competition (its source repo from leagues/<key>/league.json "source"):
    1. <pkg>/build_schedule.py --season <newest>     FotMob's public pages (fotmob_pages.py), no browser. Past
       seasons are frozen (the user's rule, 2026-12-22): only the newest season's schedule is fetched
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
import subprocess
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


STATE = os.path.join(S.STATE_DIR, "fixtures_state.json")


def load_state():
    try:
        with open(STATE, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def save_state(st):
    with open(STATE, "w", encoding="utf-8") as fh:
        json.dump(st, fh, indent=1)


def committed(repo, path):
    """The file as last committed (None if it never was): what "changed" is judged against, so a
    schedule fetched by a run that then failed to build is still a change on the next run."""
    rel = os.path.relpath(path, repo).replace(os.sep, "/")
    r = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=repo, stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, creationflags=S.NO_WINDOW)
    return r.stdout if r.returncode == 0 else None


def git_push(repo, paths, msg, push):
    S.run(["git", "add", "--", *paths], cwd=repo)
    rc, _ = S.run(["git", "diff", "--cached", "--quiet"], cwd=repo)
    note = "nothing to commit"
    if rc:
        rc, _ = S.run(["git", "commit", "-q", "-m", msg], cwd=repo)
        if rc:
            return False, f"commit rc={rc}"
        note = "committed"
    if not push:
        return True, note
    _, ahead = S.run(["git", "rev-list", "--count", "@{u}..HEAD"], cwd=repo)
    if (ahead or "").strip() == "0":
        return True, note
    rc, _ = S.run(["git", *S.GH, "push", "-q", "origin", "HEAD"], cwd=repo)
    if rc:   # rejected: merge (never force) and push again; a conflicted merge is aborted
        rc, _ = S.run(["git", *S.GH, "pull", "--no-rebase", "-q", "origin", "HEAD"], cwd=repo)
        if rc:
            S.run(["git", "merge", "--abort"], cwd=repo)
            return False, "merge with origin has conflicts, aborted"
        rc, _ = S.run(["git", *S.GH, "push", "-q", "origin", "HEAD"], cwd=repo)
    return (rc == 0), ("pushed" if rc == 0 else f"push rc={rc}")


def refresh(lg, repo, pkg, season):
    """build_schedule.py for one season: True if the schedule changed (against the committed copy), False if not,
    None if FotMob failed (the schedule is kept as it was)."""
    name = os.path.basename(pkg)
    sched = os.path.join(pkg, "schedules", f"SCHEDULE_{season}.json")
    old = read_bytes(sched)
    rc, _ = S.run([S.PY_CON, "-u", os.path.join(name, "build_schedule.py"), "--season", season], cwd=repo)
    if rc:
        S.log(f"fixtures: {lg['key']} {season}: build_schedule rc={rc}, schedule kept as it was")
        return None
    base = committed(repo, sched)
    if content_hash(read_bytes(sched)) == content_hash(base if base is not None else old):
        if old is not None and content_hash(old) == content_hash(read_bytes(sched)):
            with open(sched, "wb") as fh:   # only the fetch stamp moved: put the file back, so git sees no change
                fh.write(old)
        return False
    return True


def update(lg, push, st, results=None):
    """True when the competition's schedule changed and it was rebuilt. A rebuild or push that
    fails is remembered in fixtures_state.json and tried again on the next run. results (run.json):
    {key: {rc, note}} for a rebuild that ran, good or bad."""
    results = {} if results is None else results
    repo, pkg = S.pipeline(lg)
    name = os.path.basename(pkg)
    newest = S.newest_season(pkg)
    seasons = [newest] if newest else []
    if not seasons:
        S.log(f"fixtures: {lg['key']}: no schedule on disk, skipped")
        return False
    if S.lock_held(lg):
        S.log(f"fixtures: {lg['key']}: scrape lock held, skipped")
        return False
    got = {s: refresh(lg, repo, pkg, s) for s in seasons}
    if all(v is None for v in got.values()):
        return False
    season = ", ".join(s for s, v in got.items() if v) or seasons[0]
    retry = st.setdefault("retry", [])
    if not any(got.values()) and lg["key"] not in retry and not S.rebuild_pending(lg):
        S.log(f"fixtures: {lg['key']} {'/'.join(seasons)}: no change")
        return False
    if lg["key"] not in retry:
        retry.append(lg["key"])
    save_state(st)                    # a killed or failed run is picked up next time
    dash = name + "_dashboard"
    rc, _ = S.run([S.PY_CON, "-u", os.path.join(dash, "build_site.py")], cwd=repo)
    results[lg["key"]] = {"rc": rc, "note": f"fixtures: build_site rc={rc}"}
    if rc:
        S.log(f"fixtures: {lg['key']}: build_site rc={rc}, will retry next run")
        return False
    mark = os.path.join(pkg, "matches", ".rebuild_pending")     # a scrape's build that was cut off is whole again
    if os.path.exists(mark):
        os.remove(mark)
    ok, note = git_push(repo, [os.path.join(name, "schedules"), dash], f"[{name.upper()}] fixtures and results from FotMob ({season})", push)
    S.log(f"fixtures: {lg['key']} {season}: schedule changed, rebuilt, {note}")
    if ok:
        retry.remove(lg["key"])
    st["publish"] = True              # RSoccer imports the local build either way
    save_state(st)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="*", help="competition keys (default: every live one)")
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--past-seasons", action="store_true", help="also rewrite past seasons' files on RSoccer (frozen otherwise)")
    args = ap.parse_args()
    if args.past_seasons:
        S.R.allow_past_seasons(S.log)
    S.R.console_utf8()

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

    probe = S.take_lock(S.UPDATE_LOCK)      # a scraping run (sync_all.py) refreshes and builds the same folders
    if probe is None:
        S.log("fixtures: an update run is going, skipped")
        return
    probe.close()
    st = load_state()
    changed, results = [], {}
    for lg in S.R.leagues("updating", S.ROOT):
        if lg.get("static") or not lg.get("source"):
            continue
        if lg.get("scrape") == "manual":     # Ligat HaAl has its own updater, once per round (XLIGAT/ligat/round_update.py)
            continue
        if args.only and lg["key"] not in args.only:
            continue
        if not os.path.isdir(S.pipeline(lg)[1]):
            continue
        try:
            if update(lg, not args.no_push, st, results):
                changed.append(lg["key"])
        except Exception as e:   # one competition failing never stops the others
            S.log(f"fixtures: {lg['key']}: {type(e).__name__}: {e}")
    if results:
        # run.json: a failed rebuild is news; a clean one clears an earlier failure of that competition (a scrape
        # that crashed on 2026-12-21 is shown fixed once its pipeline builds again), never a good scrape's record
        S.write_run(results, S.now_utc(), keep_failed_only=True)
    if changed or st.get("publish"):
        ok = S.publish(not args.no_push, [f"fixtures from FotMob: {', '.join(changed) or 'retry'}"])
        S.log(f"fixtures: published ({', '.join(changed) or 'retry'})" if ok else "fixtures: publish failed, will retry next run")
        st["publish"] = not ok
        save_state(st)
    else:
        S.log("fixtures: nothing changed")


if __name__ == "__main__":
    main()
