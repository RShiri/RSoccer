#!/usr/bin/env python3
"""THE one update process for every competition on RSoccer: scrape, build, import, publish.

    py tools/sync_all.py --auto       # what the scheduled task runs every 15 min (see below)
    py tools/sync_all.py --catchup    # the daily safety net: only competitions with a match missing
    py tools/sync_all.py --check      # print what each competition has due, change nothing
    py tools/sync_all.py              # update every competition now, then import + publish
    py tools/sync_all.py --only epl   # one competition now
    py tools/sync_all.py --no-scrape  # import + publish only (no league update)
    py tools/sync_all.py --no-push    # everything but the push

One scheduled task, \\RSoccer\\RSoccer_Update (tools/register_update_task.ps1), replaces the
per-site ones (LaLiga_AutoUpdate, LaLiga_WeeklyUpdate, UCL_AutoUpdate, EPL_WeeklyUpdate,
RSoccer_Sync). Every tick:

1. For each competition (leagues/*/league.json, in "order"), read its newest schedule and list the
   matches that are over (finished, or kicked off 3 h+ ago) and have no raw scrape yet. That costs
   a few file reads, so a quiet tick ends here.
2. A competition with something due is updated with its own pipeline, ONE AT A TIME (WhoScored
   scrapes share one Chrome driver path, so two at once crash each other):
     every competition    ->  <repo>/<pkg>/weekly_update.py --season <s>   (XLALIGA / XEPL / XUCL / XSERIEA:
                              fixtures from FotMob, WhoScored scrape, build, commit + push that repo)
   Nothing due for 3 days still runs it once, so moved kickoffs and postponements are picked up.
   The same list of due matches after a run means it achieved nothing (WhoScored down, a match not
   up yet): the next try waits 30 min, then 1 h, 2 h ... up to 24 h.
3. If any competition ran (or an earlier publish is still pending), import_league.py for each,
   make_pages.py, then commit + push RSoccer (never force; a rejected push merges and retries).

Limits of a run (2026-12-20, the user's choice; WhoScored's own ws_session.py stays unconnected):
   * at most WS_DAILY_CAP matches a day are asked from WhoScored, all competitions together;
   * WhoScored blocking (backfill.py's report) stops asking it for WS_PAUSE: until then new matches
     are saved from FotMob alone, and the first run after that completes them;
   * no competition starts after START_BEFORE, scraping stops at STOP_SCRAPING and a league run is ended
     at LEAGUE_END, so import + publish fit in the Monday task's 3 h. The rest waits for the next run.
   * a build cut off in the middle (shutdown) leaves <pkg>/matches/.rebuild_pending: it is finished by the
     next run, and publish() keeps the last good copy of that competition until then.

State and the long log live outside the repo: %LOCALAPPDATA%\\RSoccer\\update_state.json, update.log.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import rs_common as R  # noqa: E402
PY = sys.executable
PY_CON = os.path.join(os.path.dirname(PY), "python.exe")      # the task runs pythonw; children need python
if not os.path.exists(PY_CON):
    PY_CON = PY
GH = ["-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential"]
STATE_DIR = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "RSoccer")
STATE_FILE = os.path.join(STATE_DIR, "update_state.json")
LOG_FILE = os.path.join(STATE_DIR, "update.log")
LOCK_DIR = os.environ.get("TEMP") or os.environ.get("TMP") or STATE_DIR

FINISH_MARGIN = datetime.timedelta(hours=3)     # kickoff + this = over (extra time and penalties fit)
STALE_AFTER = datetime.timedelta(days=7)        # still not finished after this = postponed / placeholder
REFRESH_EVERY = datetime.timedelta(days=3)      # run a quiet competition anyway, for fixture changes
PARTIAL_WINDOW = datetime.timedelta(days=21)    # a match saved from FotMob alone this recently is retried
WS_BLOCK_FILE = os.path.join(os.path.expanduser("~"), ".rsoccer", "ws_block.json")   # ws_session.py's cool-down
WS_DAILY_CAP = 40                               # matches asked from WhoScored per day, all leagues together
WS_PAUSE = datetime.timedelta(hours=24)         # after WhoScored blocked: no attempts for this long
START_BEFORE, STOP_SCRAPING, LEAGUE_END = 100 * 60, 115 * 60, 145 * 60     # seconds from the start of the run
BACKOFF_FIRST = datetime.timedelta(minutes=30)
BACKOFF_MAX = datetime.timedelta(hours=24)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc)


def log(msg):
    line = f"{datetime.datetime.now():%Y-%m-%d %H:%M} {msg}"
    if sys.stdout is not None:
        print(line, flush=True)
    os.makedirs(STATE_DIR, exist_ok=True)
    try:                                         # keep one old copy: update.log.1, about 2 MB each
        if os.path.getsize(LOG_FILE) > 2_000_000:
            os.replace(LOG_FILE, LOG_FILE + ".1")
    except OSError:                              # no log yet, or another run has it open: try next time
        pass
    with open(LOG_FILE, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def run(args, cwd=None, check=False, quiet=False):
    cwd = cwd or ROOT                         # at call time (the tests point ROOT at a scratch repo)
    if not quiet:
        log("$ " + " ".join(args))
    # children print club names: UTF-8 whatever the console's code page (cp1255 crashed them, 2026-12-21)
    r = subprocess.run(args, cwd=cwd, text=True, encoding="utf-8", errors="replace", env=R.child_env(),
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=NO_WINDOW)
    tail = "\n".join(r.stdout.strip().splitlines()[-6:])
    if tail and not quiet:
        log(tail)
    if check and r.returncode:
        raise SystemExit(f"failed ({r.returncode}): {' '.join(args)}")
    return r.returncode, r.stdout


def run_logged(args, cwd, env=None, timeout=None):
    """A long pipeline run: everything it prints goes to update.log. One still going after `timeout` seconds
    is ended together with the processes it started (its Chrome too); then the return code is 124."""
    log(f"$ {' '.join(args)}   (in {cwd})")
    with open(LOG_FILE, "a", encoding="utf-8") as fh:
        p = subprocess.Popen(args, cwd=cwd, env=R.child_env(env), stdout=fh, stderr=subprocess.STDOUT, creationflags=NO_WINDOW)
        try:
            return p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], stdout=fh, stderr=subprocess.STDOUT,
                           creationflags=NO_WINDOW)
            p.wait()
            return 124


def leagues():
    """Every competition on the site, in "order" ("planned" ones, tools/new_league.py, are not live yet)."""
    return R.leagues("site", ROOT)


def pipeline(lg):
    """(repo folder, package folder) of a competition's scrape pipeline, from its "source"."""
    src = os.path.normpath(os.path.join(ROOT, lg["source"]))      # e.g. ../XEPL/epl_dashboard
    repo = os.path.dirname(src)
    return repo, os.path.join(repo, lg.get("pkg") or lg["key"])


def seasons_on_disk(pkg):
    d = os.path.join(pkg, "schedules")
    return sorted(f[9:-5] for f in os.listdir(d) if f.startswith("SCHEDULE_") and f.endswith(".json")) if os.path.isdir(d) else []


def newest_season(pkg):
    names = seasons_on_disk(pkg)
    return names[-1] if names else None


def ws_blocked(now):
    """WhoScored's cool-down (ws_session.py): while it runs, retrying FotMob-only matches is pointless."""
    try:
        with open(WS_BLOCK_FILE, encoding="utf-8") as fh:
            until = json.load(fh).get("until")
        return bool(until) and now < datetime.datetime.fromisoformat(until)
    except (OSError, ValueError, TypeError):
        return False


def raw_state(path):
    """As backfill.py's _scrape_state: "none" (missing, no events, or cut off by a shutdown), "partial" (saved
    from FotMob alone, no WhoScored event stream: backfill.py --redo-partial finishes it) or "full"."""
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return "none"
    if not d.get("events"):
        return "none"
    return "full" if "whoscored" in (d.get("_sources") or []) else "partial"


def rebuild_pending(lg):
    """The last build of this competition was cut off: its dashboard folder is half new, half old."""
    return os.path.exists(os.path.join(pipeline(lg)[1], "matches", ".rebuild_pending"))


def ws_left(st):
    """Matches that may still be asked from WhoScored today."""
    d = st.get("_ws_day") or {}
    return WS_DAILY_CAP - (d.get("asked", 0) if d.get("date") == f"{datetime.date.today()}" else 0)


def ws_paused(st, now):
    """The end of our own pause after a block, or None."""
    until = st.get("_ws_pause_until")
    until = datetime.datetime.fromisoformat(until) if until else None
    return until if until and now < until else None


def due_matches(lg, now, paused=False):
    """(season, [match ...]) over and not scraped yet, oldest first; also, unless WhoScored is
    cooling down, recent matches saved from FotMob alone (the pipeline's --redo-partial completes them).
    The newest season only: past seasons are frozen (the user's rule, 2026-12-22; see rs_common.past_allowed)."""
    if lg.get("scrape") == "manual":     # saved by hand (Ligat HaAl: Sofascore rounds), never scraped here
        return None, []
    repo, pkg = pipeline(lg)
    season = newest_season(pkg)
    if not season:
        return None, []
    with open(os.path.join(pkg, "schedules", f"SCHEDULE_{season}.json"), encoding="utf-8") as fh:
        matches = json.load(fh).get("matches", [])
    mdir = os.environ.get(f"{lg.get('env', lg['key']).upper()}_MATCH_DIR") or os.path.join(pkg, "matches")
    due, retry = [], not (paused or ws_blocked(now))
    for m in matches:
        fid = m.get("fotmob_id")
        if fid is None or str(fid).startswith("of-"):
            continue
        raw = os.path.join(mdir, season, f"{fid}.json")
        if os.path.exists(raw):
            try:
                age = now - datetime.datetime.fromisoformat(str(m["kickoff_utc"]).replace("Z", "+00:00"))
            except (KeyError, TypeError, ValueError):
                continue
            if datetime.timedelta(0) <= age <= PARTIAL_WINDOW:
                state = raw_state(raw)
                if state == "none" and m.get("finished") or state == "partial" and retry:
                    due.append(m)
            continue
        if m.get("finished"):
            due.append(m)
            continue
        try:
            age = now - datetime.datetime.fromisoformat(str(m["kickoff_utc"]).replace("Z", "+00:00"))
        except (KeyError, TypeError, ValueError):
            continue
        if FINISH_MARGIN <= age <= STALE_AFTER:       # over, the local schedule just hasn't heard yet
            due.append(m)
    due.sort(key=lambda m: str(m.get("kickoff_utc") or ""))
    return season, due


def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def save_state(st):
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as fh:
        json.dump(st, fh, indent=1)


def backoff(s):
    """How long to wait after the attempts so far at the same thing: 30 min, 1 h, 2 h ... 24 h."""
    return min(BACKOFF_FIRST * 2 ** max(s.get("attempts", 1) - 1, 0), BACKOFF_MAX)


def decide(lg, st, now):
    """('run' | 'wait' | 'idle', reason, season, due ids)."""
    season, due = due_matches(lg, now, bool(ws_paused(st, now)))
    if not season:
        return "idle", "no schedule", None, []
    ids = [m["fotmob_id"] for m in due]
    s = st.get(lg["key"], {})
    last = datetime.datetime.fromisoformat(s["last_run"]) if s.get("last_run") else None
    if rebuild_pending(lg):
        # a build that failed again backs off like any other failure (it used to retry every 30 min forever)
        if s.get("rc") and last and now < last + backoff(s):
            return "wait", f"{len(ids)} due, unfinished build, retry after {(last + backoff(s)).astimezone():%a %H:%M}", season, ids
        return "run", f"{len(ids)} due, unfinished build", season, ids
    if ids and ws_left(st) <= 0 and not ws_paused(st, now):
        return "wait", f"{len(ids)} due, today's {WS_DAILY_CAP} WhoScored matches are used up", season, ids
    if not ids:
        if last is None or now - last >= REFRESH_EVERY:
            return "run", "fixture refresh", season, ids
        return "idle", "nothing due", season, ids
    if s.get("ids") == ids and last:                # tried this exact list already: back off
        wait = backoff(s)
        if now < last + wait:
            return "wait", f"{len(ids)} due, retry after {(last + wait).astimezone():%a %H:%M}", season, ids
    return "run", f"{len(ids)} due (first: {due[0].get('home')} v {due[0].get('away')})", season, ids


def lock_held(lg):
    """Is that competition's own scrape lock (its _runlock.py) held by a run started by hand?"""
    p = os.path.join(LOCK_DIR, f"{lg.get('pkg') or lg['key']}_scrape.lock")
    if not os.path.exists(p):
        return False
    try:
        fh = open(p, "a+")
    except OSError as e:
        # can't even open it (permissions, a folder of that name...): that is not a scrape running. Held only while
        # it is fresh, so a broken file can't block the competition for ever (it used to return True every time)
        try:
            fresh = time.time() - os.path.getmtime(p) < LEAGUE_END
        except OSError:
            fresh = False
        log(f"{lg['key']}: can't read its scrape lock {p} ({e}): " + ("treated as held (recent)" if fresh else "ignored (old)"))
        return fresh
    try:
        import msvcrt
        fh.seek(0)
        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        fh.seek(0)
        msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        return False
    except (OSError, ImportError):
        return os.name == "nt"
    finally:
        fh.close()


FIXTURES_LOCK, UPDATE_LOCK = "rsoccer_fixtures.lock", "rsoccer_update.lock"


def take_lock(name, wait_min=0):
    """The open, locked file (keep it: closing it releases the lock), or None if another process still
    holds it after wait_min minutes. Windows frees it by itself when the holder dies."""
    import msvcrt
    end = time.time() + wait_min * 60
    while True:
        fh = open(os.path.join(LOCK_DIR, name), "a+")
        try:
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            return fh
        except OSError:
            fh.close()
        if time.time() >= end:
            return None
        time.sleep(20)


def update_league(lg, season, started, now):
    """Run one competition's pipeline inside the limits, then count what it asked from WhoScored."""
    repo, pkg = pipeline(lg)
    st = load_state()
    paused = ws_paused(st, now)
    report = os.path.join(STATE_DIR, "scrape_report.json")
    if os.path.exists(report):
        os.remove(report)
    env = {**os.environ, "RSOCCER_REPORT": report, "RSOCCER_STOP_AT": str(started + STOP_SCRAPING)}
    if paused:
        env["RSOCCER_FOTMOB_ONLY"] = "1"
    else:
        env["RSOCCER_MAX_MATCHES"] = str(max(0, ws_left(st)))
    script = os.path.join(os.path.basename(pkg), "weekly_update.py")
    rc = run_logged([PY_CON, "-u", script, "--season", season], cwd=repo, env=env,
                    timeout=max(60, started + LEAGUE_END - time.time()))
    note = f"weekly_update rc={rc}" + (" (out of time, ended)" if rc == 124 else "")
    try:
        with open(report, encoding="utf-8") as fh:
            rep = json.load(fh)
    except (OSError, ValueError):             # nothing to scrape
        rep = {}
    if rep.get("asked"):
        st["_ws_day"] = {"date": f"{datetime.date.today()}", "asked": WS_DAILY_CAP - ws_left(st) + rep["asked"]}
        note += f", {rep.get('ok', '?')} saved, {rep.get('failed', '?')} failed, WhoScored today {st['_ws_day']['asked']}/{WS_DAILY_CAP}"
    if rep.get("blocked"):
        until = now_utc() + WS_PAUSE
        st["_ws_pause_until"] = until.isoformat()
        note += f", WhoScored blocked: FotMob only until {until.astimezone():%a %H:%M}"
    save_state(st)
    return rc, note


def on_main():
    """Publish only from main. A session that left this folder on a feature branch made every
    update commit there and every push of `main` fail (10-13 Dec 2026: the site froze for 2 days)."""
    _, out = run(["git", "branch", "--show-current"])
    branch = (out or "").strip()
    if branch == "main":
        return True
    _, dirty = run(["git", "status", "--porcelain"])
    if (dirty or "").strip():
        log(f"publish: folder is on branch '{branch}' with uncommitted changes -- not publishing")
        return False
    log(f"publish: folder was left on branch '{branch}' -- switching back to main")
    rc, _ = run(["git", "checkout", "-q", "main"])
    return rc == 0


# Files people edit by hand. Uncommitted changes there mean someone is mid-edit: publishing then would
# build pages from half-done code and commit it under "[RSoccer] update", so the run waits.
HAND_EDITED = ["site", "tools", "tests", ".github", "assets", ".gitignore", ".nojekyll", "home.js", "home.css", "cross.js",
               "sw.js", "404.html", "status.html", "CLAUDE.md", "PLAN.md", "README.md", "README_HE.md", "ARCHIVE_PLAN.md",
               "DEVELOPMENT.md", "PROGRESS.md", "leagues/seriea/site", ":(glob)leagues/*/league.json", "leagues/teams_he.json",
               "leagues/roles.json", "leagues/player_photos.json", ":(glob)art/*.webp"]
# index.html is both: written by hand, and make_pages.py re-versions its links (?v=) and its <!--rs-meta--> block.
# A change beyond those is a hand edit (index_hand_edited()).


def generated_paths():
    """What the publish commits: the files the tools write, nothing else (a stray file or a half-done hand edit
    elsewhere is never swept into an "[RSoccer] update" commit, as `git add -A` did).
      import_league.py   <key>/, team_logos/<key>/, leagues/<key>/site/ (own_files)
      possession_value / keeper_play / tactics / live_extra / roles / videos   pv/, roles/
      make_pages.py      <key>/, sitemap.xml, leagues.js, search.js, rsoccer.js, index.html (versions only),
                         hub.js + health.json (build_hub.js), cross/ + cross_index.js (build_cross.js)
      write_run()        run.json"""
    keys = [lg["key"] for lg in R.read_leagues(ROOT)]
    out = keys + ["team_logos", "art/data.js", "pv", "roles", "cross", "cross_index.js", "hub.js", "health.json", "run.json", "search.js",
                  "leagues.js", "rsoccer.js", "sitemap.xml", "index.html"]
    out += [f"leagues/{k}/site" for k in keys if k != "seriea"]       # Serie A's own files are hand-edited (HAND_EDITED)
    return out


def _strip_generated(t):
    import re
    t = re.sub(r"\n?<!--rs-meta-->.*?<!--/rs-meta-->", "", t, flags=re.S)
    return re.sub(r"\?v=[0-9a-f]*", "", t).replace("\r\n", "\n")


def index_hand_edited():
    """index.html differs from the commit in more than make_pages.py's versions and meta block."""
    rc, head = run(["git", "show", "HEAD:index.html"], quiet=True)
    try:
        with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as fh:
            now = fh.read()
    except OSError:
        return False
    return rc == 0 and _strip_generated(now) != _strip_generated(head)


class _PublishLock:
    """One publish at a time (the fixtures task and a run by hand both call publish())."""
    def __init__(self):
        self.fh = None

    def __enter__(self):
        import msvcrt
        self.fh = open(os.path.join(LOCK_DIR, "rsoccer_publish.lock"), "a+")
        try:
            self.fh.seek(0)
            msvcrt.locking(self.fh.fileno(), msvcrt.LK_NBLCK, 1)
            return True
        except OSError:
            self.fh.close()
            self.fh = None
            return False

    def __exit__(self, *exc):
        if self.fh:
            import msvcrt
            self.fh.seek(0)
            msvcrt.locking(self.fh.fileno(), msvcrt.LK_UNLCK, 1)
            self.fh.close()


def safe_to_publish():
    if os.path.exists(os.path.join(ROOT, ".git", "MERGE_HEAD")):
        log("publish: a merge is unfinished in RSoccer (.git/MERGE_HEAD) -- not publishing")
        return False
    rc, dirty = run(["git", "status", "--porcelain", "--", *HAND_EDITED])
    if rc:
        log(f"publish: git status failed (rc={rc}) -- not publishing")
        return False
    dirty = [l[3:] for l in (dirty or "").splitlines() if l.strip()]
    if index_hand_edited():
        dirty.append("index.html")
    if dirty:
        log("publish: uncommitted hand edits (" + ", ".join(dirty)[:200] + ") -- not publishing until they are committed")
        return False
    return True


INDEX_LOCK_STALE = 30 * 60      # seconds


def git_running():
    """Is any git process running on this computer (Windows)?"""
    try:
        r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq git.exe", "/NH"], capture_output=True, text=True,
                           creationflags=NO_WINDOW, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return True                                  # can't tell: assume it is
    return "git.exe" in (r.stdout or "").lower()


def clear_index_lock():
    """True when git may write its index. A .git/index.lock left by a git that died (a shutdown) blocks every
    later `git add` / commit: one older than 30 min with no git running is removed (and logged); otherwise False."""
    p = os.path.join(ROOT, ".git", "index.lock")
    if not os.path.exists(p):
        return True
    try:
        age = time.time() - os.path.getmtime(p)
    except OSError:
        return not os.path.exists(p)
    if age < INDEX_LOCK_STALE or git_running():
        log(f"publish: .git/index.lock is held ({age / 60:.0f} min old, git {'running' if git_running() else 'not running'}) -- not publishing")
        return False
    try:
        os.remove(p)
    except OSError as e:
        log(f"publish: could not remove a stale .git/index.lock ({e}) -- not publishing")
        return False
    log(f"publish: removed a stale .git/index.lock ({age / 60:.0f} min old, no git running)")
    return True


def stage_generated():
    """git add only the generated paths (generated_paths()): the list staged, or None (logged) if git refused."""
    paths = []
    for p in generated_paths():
        if os.path.exists(os.path.join(ROOT, p)):
            paths.append(p)
        else:                                        # gone from disk: stage the removal if git knows it
            _, known = run(["git", "ls-files", "--", p], quiet=True)
            if (known or "").strip():
                paths.append(p)
    if not paths:
        return []
    rc, out = run(["git", "add", "-A", "--", *paths])
    if rc:
        log(f"publish: git add failed (rc={rc}) -- not committing")
        return None
    return paths


def publish(push, notes):
    with _PublishLock() as got:
        if not got:
            log("publish: another publish is running -- skipped")
            return False
        return _publish(push, notes)


def _publish(push, notes):
    if not on_main() or not safe_to_publish():
        return False
    for lg in leagues():
        if lg.get("static") or not lg.get("source") or not os.path.isdir(os.path.join(ROOT, lg["source"])):
            continue
        if lock_held(lg):        # a scrape by hand is writing that build: keep the copy already here
            notes.append(f"{lg['key']} skipped (scrape running)")
            continue
        if rebuild_pending(lg):
            notes.append(f"{lg['key']} skipped (its build was cut off; the next run finishes it)")
            log(f"publish: {lg['key']}: unfinished build, keeping the copy already here")
            continue
        rc, _ = run([PY, os.path.join(HERE, "import_league.py"), lg["key"]])
        if rc:
            notes.append(f"{lg['key']} import rc={rc}")
            run(["git", "checkout", "-q", "--", lg["key"], f"team_logos/{lg['key']}"])   # back to the last good copy
            run(["git", "clean", "-fdq", "--", lg["key"], f"team_logos/{lg['key']}"])
    # possession value per player (pv/), from the match files just imported; a failure keeps the old files
    rc, _ = run([PY, os.path.join(HERE, "possession_value.py")])
    if rc:
        notes.append(f"possession_value rc={rc}")
    # what each club's goalkeeper does with the ball (pv/keeper_<key>.js); a failure keeps the old files
    rc, _ = run([PY, os.path.join(HERE, "keeper_play.py")])
    if rc:
        notes.append(f"keeper_play rc={rc}")
    # the tactical analysis on the team page (pv/tactics/): new numbers after every round; a failure keeps the old files
    rc, _ = run([PY, os.path.join(HERE, "tactics.py")])
    if rc:
        notes.append(f"tactics rc={rc}")
    # player role scores (roles/), from the players files just imported; a failure keeps the old files
    rc, _ = run([PY, os.path.join(HERE, "roles.py")])
    if rc:
        notes.append(f"roles rc={rc}")
    # the live pitch's extra data (defending, momentum, market values), only for the seasons it is on for
    rc, _ = run([PY, os.path.join(HERE, "live_extra.py")])
    if rc:
        notes.append(f"live_extra rc={rc}")
    # official highlights links (pv/video/), for the clubs in league.json "videos"; a failure keeps the old files
    rc, _ = run([PY, os.path.join(HERE, "videos.py")])
    if rc:
        notes.append(f"videos rc={rc}")
    run([PY, os.path.join(HERE, "make_pages.py")], check=True)
    # make_pages takes minutes: someone may have started a hand edit meanwhile, or a dead git left its lock
    paths = safe_to_publish() and clear_index_lock() and stage_generated()
    if paths is None or paths is False:
        notes.append("not committed (see update.log)")
        return False
    # only those paths: anything someone else staged by hand stays out of the update commit
    rc, _ = run(["git", "diff", "--cached", "--quiet", "--", *paths]) if paths else (0, "")
    if rc == 0:
        log("publish: nothing changed")
        return push_if_ahead(push)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    # what the run did goes in the commit message (and update.log), not in a PROGRESS.md line per publish
    msg = f"[RSoccer] update {stamp}" + (f"\n\n{'; '.join(notes)}" if notes else "")
    run(["git", "commit", "-q", "-m", msg, "--", *paths], check=True)
    return push_if_ahead(push)


def push_if_ahead(push):
    """Push main; also catches a commit whose push failed last time. A rejected push is merged
    (never forced); a merge with conflicts is aborted so nothing half-merged is ever published."""
    if not push:
        return True
    run(["git", *GH, "fetch", "-q", "origin", "main"])
    _, ahead = run(["git", "rev-list", "--count", "origin/main..main"])
    if (ahead or "0").strip() == "0":
        log("publish: done (nothing to push)")
        return True
    rc, _ = run(["git", *GH, "push", "-q", "origin", "main"])
    if rc:
        rc, _ = run(["git", *GH, "pull", "--no-rebase", "-q", "origin", "main"])
        if rc:
            run(["git", "merge", "--abort"])
            log("publish: merge with origin/main has conflicts -- aborted; needs a hand merge")
            return False
        rc, _ = run(["git", *GH, "push", "-q", "origin", "main"])
    if rc:
        return False
    log("publish: done")
    return True


def _iso(t):
    return t.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_run(results, now, keep_failed_only=False):
    """run.json at the site root: how each competition's latest run went, {rc, note, time} per competition. It is
    committed with the publish, and the GitHub Action .github/workflows/health.yml (tools/health_check.py) opens an
    issue when a competition failed, so a failed Monday reaches the phone without this computer doing anything.
    Merged with the file already there: a competition this run did not touch keeps its own last result, and a
    failure stays until that competition's next good run. keep_failed_only: a success only replaces a failed (or
    missing) entry (fixtures_update.py: a clean FotMob rebuild shows the pipeline works again, but is no news over a
    good scrape); a failure is always written."""
    p = os.path.join(ROOT, "run.json")
    try:
        with open(p, encoding="utf-8") as fh:
            old = json.load(fh)
    except (OSError, ValueError):
        old = {}
    leagues_ = {}
    for k, r in (old.get("leagues") or {}).items():
        if isinstance(r, dict):
            leagues_[k] = dict(r, time=r.get("time") or old.get("time"))     # files from before 2026-12-22: one time for all
    for k, r in results.items():
        if keep_failed_only and not r.get("rc") and k in leagues_ and not leagues_[k].get("rc"):
            continue
        leagues_[k] = {"rc": r.get("rc"), "note": r.get("note", ""), "time": _iso(now)}
    blk = None
    try:
        with open(WS_BLOCK_FILE, encoding="utf-8") as fh:
            blk = datetime.datetime.fromisoformat(str(json.load(fh).get("until")))
        if blk.tzinfo is None:
            blk = blk.replace(tzinfo=datetime.timezone.utc)
    except (OSError, ValueError, AttributeError, TypeError):
        blk = None
    pause = ws_paused(load_state(), now_utc())
    blk = pause or blk
    out = {"time": _iso(now), "leagues": dict(sorted(leagues_.items())),
           # only a pause still running: an old one would show in the health report as if it were now
           "whoscored_paused_until": _iso(blk) if blk and blk > now_utc() else None}
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, p)


def backup():
    """Zip the raw scrapes outside OneDrive (tools/backup_raw.py, about 45 s; unchanged zips are kept)."""
    rc, _ = run([PY, os.path.join(HERE, "backup_raw.py")])
    log(f"backup_raw rc={rc}")
    return rc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--auto", action="store_true", help="the scheduled tick: update only what is due")
    ap.add_argument("--catchup", action="store_true", help="the daily task: update only competitions with a match missing")
    ap.add_argument("--check", action="store_true", help="print what is due, change nothing")
    ap.add_argument("--only", nargs="*", help="competition keys to update (default: all)")
    ap.add_argument("--no-scrape", action="store_true", help="no league update, import + publish only")
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--past-seasons", action="store_true",
                    help="also rewrite past seasons' files (frozen otherwise: the user's rule, 2026-12-22)")
    ap.add_argument("--match-days", action="store_true", help=argparse.SUPPRESS)   # old task flag = --auto
    a = ap.parse_args()
    R.console_utf8()                          # club names with accents on a cp1255 console
    if a.past_seasons or R.past_allowed():
        R.allow_past_seasons(log)             # children (import_league, make_pages, pv, roles) inherit it
    started = time.time()                     # before the waits below: the task's own time limit counts them
    auto = a.auto or a.match_days or a.catchup
    held = []                                 # locks, kept until this process ends
    if not a.check and not a.no_scrape:
        # Tasks missed while the computer was off all start together: one scraping run at a time, and
        # never while fixtures_update.py is building the same folders (it skips its turn while we run).
        held.append(take_lock(UPDATE_LOCK))
        if not held[-1]:
            log("another update run is still going: skipped")
            return
        held.append(take_lock(FIXTURES_LOCK, wait_min=75))
        if not held[-1]:
            log("the fixtures run is still going after 75 min: skipped")
            return
    now = now_utc()
    st = load_state()
    notes, ran, results = [], False, {}
    busy = [lg["key"] for lg in leagues() if lg.get("source") and os.path.isdir(pipeline(lg)[1]) and lock_held(lg)]
    if busy and not a.check and not a.no_scrape:
        # a scrape started by hand is running: two Chromes at once crash each other, so wait a tick
        log(f"scrape lock held ({', '.join(busy)}): skipped this tick")
        return

    for lg in leagues():
        if lg.get("static") or not lg.get("source") or (a.only and lg["key"] not in a.only):
            continue
        if not os.path.isdir(pipeline(lg)[1]):        # a planned competition whose repo isn't there yet
            continue
        what, why, season, ids = decide(lg, st, now)
        if a.check:
            print(f"{lg['key']:8} {season or '-':8} {what:5} {why}")
            continue
        if a.no_scrape or (auto and not a.catchup and what != "run"):
            continue
        if a.catchup and not ids and not rebuild_pending(lg):             # nothing missing (once a day, so no back-off and no fixture refresh)
            log(f"catchup: {lg['key']} {season or '-'}: nothing missing")
            continue
        if not season or (auto and what == "wait" and ws_left(st) <= 0):
            log(f"{lg['key']}: {why}")
            continue
        if time.time() - started > START_BEFORE:
            log(f"{lg['key']}: {why}: left for the next run, this one has no time for another competition")
            continue
        s = st.get(lg["key"], {})
        st[lg["key"]] = {"ids": ids, "attempts": (s.get("attempts", 0) + 1) if s.get("ids") == ids else 1,
                         "last_run": now.isoformat()}
        save_state(st)                        # before the run: a killed run still counts as an attempt
        log(f"{lg['key']}: {why} -> updating {season}")
        rc, note = update_league(lg, season, started, now)
        notes.append(f"{lg['key']}: {note}")
        log(f"{lg['key']}: {note}")
        ran = True
        results[lg["key"]] = {"rc": rc, "note": note}
        st = load_state()
        st[lg["key"]]["rc"] = rc
        st["_publish_pending"] = True         # cut off before the publish below: the next run does it
        save_state(st)

    if a.check:
        pause = ws_paused(st, now)
        print(f"WhoScored: {WS_DAILY_CAP - ws_left(st)}/{WS_DAILY_CAP} asked today"
              + (f", paused until {pause.astimezone():%a %H:%M}" if pause else ""))
        print("publish pending" if st.get("_publish_pending") else "publish: up to date")
        return
    if auto and not ran and not st.get("_publish_pending"):
        return
    if ran:
        write_run(results, now)
        notes.append(f"backup_raw rc={backup()}")       # what was just scraped can't be rebuilt: zip it now
    st["_publish_pending"] = True
    save_state(st)
    ok = publish(not a.no_push, notes)
    st = load_state()
    st["_publish_pending"] = not ok
    save_state(st)


if __name__ == "__main__":
    main()
