"""The tools' safety nets (2026-12-22): UTF-8 children, publish staging only generated files, run.json per competition,
the health check, backups that never shrink, the shared name fold, import stamps, older open seasons, the seeded
projection. No network, no browser.   py -m pytest tests/test_tools_fixes.py"""
import datetime
import json
import os
import shutil
import subprocess
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import backup_raw  # noqa: E402
import health_check  # noqa: E402
import import_league  # noqa: E402
import rs_common  # noqa: E402
import sync_all as S  # noqa: E402

NAMES = "Rasmus Højlund, Martin Ødegaard, Deportivo Alavés, Qarabağ FK, Łukasz, Çalhanoğlu"


# ---------------------------------------------------------------- 1. encoding
def test_child_prints_accents_under_a_cp1255_parent(tmp_path, monkeypatch):
    """The crash of 2026-12-21: a child inherited PYTHONIOENCODING=cp1255 and died printing a name."""
    monkeypatch.setenv("PYTHONIOENCODING", "cp1255")
    monkeypatch.delenv("PYTHONUTF8", raising=False)
    monkeypatch.setattr(S, "LOG_FILE", str(tmp_path / "log.txt"))
    monkeypatch.setattr(S, "STATE_DIR", str(tmp_path))
    child = [sys.executable, "-c", f"print({NAMES!r})"]
    bare = subprocess.run(child, capture_output=True)            # what used to happen
    assert bare.returncode != 0
    rc, out = S.run(child)                                       # what sync_all / fixtures_update run now
    assert rc == 0 and "Højlund" in out
    rc = S.run_logged(child, cwd=str(tmp_path))
    assert rc == 0 and "Ødegaard" in (tmp_path / "log.txt").read_text(encoding="utf-8")


def cp1255_env():
    env = {**os.environ, "PYTHONIOENCODING": "cp1255"}
    env.pop("PYTHONUTF8", None)
    return env


@pytest.mark.parametrize("tool", ["make_pages", "import_league", "roles", "possession_value"])
def test_tools_print_names_on_a_cp1255_pipe(tool):
    """make_pages prints club names (search.js's missing Hebrew list); piped to a cp1255 console that crashed.
    make_pages / import_league switch in main(), roles / possession_value when imported."""
    code = (f"import sys; sys.path.insert(0, {os.path.join(ROOT, 'tools')!r}); import {tool} as T; "
            + ("T.rs_common.console_utf8(); " if tool in ("make_pages", "import_league") else "")
            + f"print('  search.js: no Hebrew name in leagues/teams_he.json for', {NAMES!r})")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, env=cp1255_env(), cwd=ROOT)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    assert "Højlund" in r.stdout.decode("utf-8")


def test_health_check_prints_hebrew_on_a_cp1255_pipe():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "health_check.py")], capture_output=True,
                       env=cp1255_env(), cwd=ROOT)
    assert r.returncode in (0, 1), r.stderr.decode("utf-8", "replace")
    assert "RSoccer" in r.stdout.decode("utf-8") or "תקין" in r.stdout.decode("utf-8")


def test_make_pages_main_sets_utf8_before_printing():
    src = open(os.path.join(ROOT, "tools", "make_pages.py"), encoding="utf-8").read()
    main = src[src.index("def main():"):]
    assert main.index("console_utf8()") < main.index("print(")


# ---------------------------------------------------------------- names
def test_ascii_name_spells_out_letters_nfkd_drops():
    assert rs_common.ascii_name("Rasmus Højlund") == "Rasmus Hojlund"
    assert rs_common.ascii_name("Martin Ødegaard") == "Martin Odegaard"
    assert rs_common.ascii_name("Bodø/Glimt") == "Bodo/Glimt"
    assert rs_common.ascii_name("Strauß Łukasz Đorđe Yıldız Æsir") == "Strauss Lukasz Dorde Yildiz AEsir".replace("AE", "Ae")
    assert rs_common.fold("Deportivo Alavés") == rs_common.fold("Deportivo Alaves") == "deportivo alaves"


def test_possession_value_and_live_extra_use_the_shared_fold():
    import live_extra
    import possession_value as pv
    assert pv.fold_name("Rasmus Højlund") == "Rasmus Hojlund"
    assert live_extra.fold("Rasmus Højlund") == live_extra.fold("Rasmus Hojlund")


def test_one_league_filter():
    keys = lambda w: [l["key"] for l in rs_common.leagues(w, ROOT)]
    assert keys("site") == [l["key"] for l in S.leagues()]
    import make_pages
    import possession_value as pv
    import roles
    assert keys("site") == [l["key"] for l in make_pages.leagues()]
    assert keys("live") == pv.live_leagues() == roles.live_leagues()


# ---------------------------------------------------------------- 2. publish
def git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, encoding="utf-8")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    r = tmp_path / "repo"
    (r / "leagues" / "laliga").mkdir(parents=True)
    (r / "leagues" / "laliga" / "league.json").write_text('{"key": "laliga", "order": 1}')
    (r / "laliga" / "data").mkdir(parents=True)
    (r / "laliga" / "data" / "a.js").write_text("1")
    (r / "site").mkdir()
    (r / "site" / "app.js").write_text("app")
    (r / "index.html").write_text('<html><head><title>x</title>\n<!--rs-meta-->\nold\n<!--/rs-meta-->\n'
                                  '<script src="home.js?v=aaa"></script></head></html>\n')
    git(r, "init", "-q", "-b", "main")
    git(r, "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A")
    git(r, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
    monkeypatch.setattr(S, "ROOT", str(r))
    monkeypatch.setattr(S, "STATE_DIR", str(tmp_path))
    monkeypatch.setattr(S, "LOG_FILE", str(tmp_path / "log.txt"))
    return r


def test_generated_paths_cover_what_the_tools_write():
    g = S.generated_paths()
    for p in ["laliga", "epl", "ucl", "team_logos", "pv", "roles", "cross", "cross_index.js", "hub.js", "health.json",
              "run.json", "search.js", "leagues.js", "rsoccer.js", "sitemap.xml", "index.html", "leagues/epl/site"]:
        assert p in g
    for p in ["site", "tools", "tests", "home.js", "cross.js", "sw.js", "404.html", "status.html", ".github", "leagues/seriea/site"]:
        assert p not in g
    for p in [".github", "assets", ".gitignore", "DEVELOPMENT.md", "leagues/roles.json", "leagues/player_photos.json",
              "home.js", "home.css", "cross.js", "sw.js", "404.html", "status.html"]:
        assert p in S.HAND_EDITED


def test_stage_only_generated_files(repo):
    (repo / "laliga" / "data" / "a.js").write_text("2")             # generated: staged
    (repo / "laliga" / "data" / "b.js").write_text("new")           # new generated file: staged
    (repo / "stray.txt").write_text("x")                            # neither: left alone
    paths = S.stage_generated()
    assert "laliga" in paths
    staged = git(repo, "diff", "--cached", "--name-only").stdout.split()
    assert sorted(staged) == ["laliga/data/a.js", "laliga/data/b.js"]


def test_hand_edit_blocks_publish_but_versions_do_not(repo):
    assert S.safe_to_publish()
    t = (repo / "index.html").read_text()
    (repo / "index.html").write_text(t.replace("old", "new meta").replace("?v=aaa", "?v=bbb"))   # what make_pages does
    assert not S.index_hand_edited() and S.safe_to_publish()
    (repo / "index.html").write_text(t.replace("</head>", "<p>hand</p></head>"))
    assert S.index_hand_edited() and not S.safe_to_publish()
    (repo / "index.html").write_text(t)
    (repo / "site" / "app.js").write_text("half done")
    assert not S.safe_to_publish()


def test_stale_index_lock(repo, monkeypatch):
    lock = repo / ".git" / "index.lock"
    lock.write_text("")
    monkeypatch.setattr(S, "git_running", lambda: False)
    assert not S.clear_index_lock() and lock.exists()               # fresh: someone is using git
    old = time.time() - 3600
    os.utime(lock, (old, old))
    monkeypatch.setattr(S, "git_running", lambda: True)
    assert not S.clear_index_lock() and lock.exists()               # old, but a git is running
    monkeypatch.setattr(S, "git_running", lambda: False)
    assert S.clear_index_lock() and not lock.exists()               # old and nobody: removed
    assert "removed a stale" in (repo.parent / "log.txt").read_text(encoding="utf-8")


# ---------------------------------------------------------------- 3. run.json + health
def test_run_json_keeps_each_leagues_latest(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "ROOT", str(tmp_path))
    monkeypatch.setattr(S, "STATE_FILE", str(tmp_path / "state.json"))
    monkeypatch.setattr(S, "WS_BLOCK_FILE", str(tmp_path / "none.json"))
    (tmp_path / "run.json").write_text(json.dumps({"time": "2026-12-21T05:00:00Z", "whoscored_paused_until": "2026-12-20T11:59:53+00:00",
                                                   "leagues": {"epl": {"rc": 0, "note": "ok"}, "ligue1": {"rc": 1, "note": "bad"},
                                                               "bundesliga": {"rc": 1, "note": "bad"}}}))
    t1 = datetime.datetime(2026, 12, 22, 7, tzinfo=datetime.timezone.utc)
    S.write_run({"ligue1": {"rc": 0, "note": "weekly_update rc=0"}}, t1)
    d = json.loads((tmp_path / "run.json").read_text(encoding="utf-8"))
    assert d["leagues"]["ligue1"] == {"rc": 0, "note": "weekly_update rc=0", "time": "2026-12-22T07:00:00Z"}
    assert d["leagues"]["bundesliga"]["rc"] == 1 and d["leagues"]["bundesliga"]["time"] == "2026-12-21T05:00:00Z"
    assert d["leagues"]["epl"]["rc"] == 0 and d["whoscored_paused_until"] is None    # an old pause is not written
    # fixtures_update: a clean rebuild clears a failure, never overwrites a good scrape, and a failed one is written
    S.write_run({"bundesliga": {"rc": 0, "note": "fixtures"}, "epl": {"rc": 0, "note": "fixtures"}}, t1, keep_failed_only=True)
    S.write_run({"laliga": {"rc": 2, "note": "fixtures: build_site rc=2"}}, t1, keep_failed_only=True)
    d = json.loads((tmp_path / "run.json").read_text(encoding="utf-8"))
    assert d["leagues"]["bundesliga"]["note"] == "fixtures" and d["leagues"]["epl"]["note"] == "ok"
    assert d["leagues"]["laliga"]["rc"] == 2


def health(tmp_path, monkeypatch, run=None, hj=None):
    monkeypatch.setattr(health_check, "ROOT", str(tmp_path))
    monkeypatch.setattr(health_check, "last_commit", lambda: None)
    for n, d in (("run.json", run), ("health.json", hj)):
        if d is not None:
            (tmp_path / n).write_text(json.dumps(d), encoding="utf-8")
    return health_check.problems(datetime.datetime(2026, 12, 22, 5, tzinfo=datetime.timezone.utc))


def test_health_failure_clears_with_that_leagues_next_good_run(tmp_path, monkeypatch):
    run = {"time": "2026-12-22T04:00:00Z", "leagues": {
        "bundesliga": {"rc": 1, "note": "x", "time": "2026-12-21T05:00:00Z"},
        "ligue1": {"rc": 0, "note": "x", "time": "2026-12-22T04:00:00Z"},
        "epl": {"rc": 1, "note": "x", "time": "2026-12-01T05:00:00Z"}}}            # old: no longer news
    p = health(tmp_path, monkeypatch, run=run)
    assert len(p) == 1 and "הגרמנית" in p[0]
    run["leagues"]["bundesliga"] = {"rc": 0, "note": "fixtures", "time": "2026-12-22T04:30:00Z"}
    assert health(tmp_path, monkeypatch, run=run) == []
    # a file from before 2026-12-22: one time for all
    assert len(health(tmp_path, monkeypatch, run={"time": "2026-12-21T05:00:00Z", "leagues": {"ucl": {"rc": 1}}})) == 1


def test_health_old_partial_and_oldest_waiting(tmp_path, monkeypatch):
    hj = {"leagues": [{"key": "epl", "waiting": 0, "partial": 2, "oldest_partial": "2026-11-20", "overdue": 0},
                      {"key": "laliga", "waiting": 0, "partial": 3, "oldest_partial": "2026-12-15", "overdue": 0},
                      {"key": "ucl", "waiting": 2, "oldest_waiting": "2026-12-10", "overdue": 0}]}
    p = health(tmp_path, monkeypatch, hj=hj)
    assert len(p) == 2 and any("FotMob" in x and "2026-11-20" in x for x in p) and any("2026-12-10" in x for x in p)


def test_build_hub_oldest_waiting_is_the_oldest():
    src = open(os.path.join(ROOT, "tools", "build_hub.js"), encoding="utf-8").read()
    assert "waiting[waiting.length - 1].date" in src and "oldest_partial" in src


# ---------------------------------------------------------------- 5. backup
def test_backup_sources_from_league_json():
    keys = [s[0] for s in backup_raw.sources()]
    assert {l["key"] for l in rs_common.read_leagues(ROOT)} <= set(keys)


def test_backup_never_shrinks(tmp_path, monkeypatch):
    src = tmp_path / "XFOO" / "foo" / "matches" / "2026-27"
    src.mkdir(parents=True)
    for i in range(10):
        (src / f"{i}.json").write_text("x" * 1000)
    monkeypatch.setattr(backup_raw, "sources", lambda root=None: [("foo", str(src.parent), None)])
    out = tmp_path / "out"
    assert backup_raw.make(str(out)) == []
    (src / "0.json").unlink()                                      # a file lost
    assert backup_raw.make(str(out)) == ["foo_2026-27.zip"]
    (src / "0.json").write_text("x" * 1000)
    for i in range(10):
        (src / f"{i}.json").write_text("y" * 500)                  # half the size
    assert backup_raw.make(str(out)) == ["foo_2026-27.zip"]
    for i in range(10):
        (src / f"{i}.json").write_text("z" * 990)                  # within 10%: replaced, the old one kept
    assert backup_raw.make(str(out)) == []
    assert (out / "foo_2026-27.zip.prev").exists()


# ---------------------------------------------------------------- 7. import stamps
def test_import_stamps_skip_unchanged(tmp_path, monkeypatch):
    monkeypatch.setattr(import_league, "STAMP_DIR", str(tmp_path / "stamps"))
    s_dir, d_dir = tmp_path / "src", tmp_path / "dst"
    s_dir.mkdir(), d_dir.mkdir()
    (s_dir / "1.js").write_text("a")
    calls = []

    def tf(sp, dp):
        calls.append(sp)
        shutil.copyfile(sp, dp)
        return True

    def once(salt="s"):
        st = import_league.Stamps("k", salt)
        import_league.sync_tree(str(s_dir), str(d_dir), st.wrap(tf))
        st.save()
        return st
    once()
    assert once().skipped == 1 and len(calls) == 1               # unchanged: not packed again
    time.sleep(0.01)
    (s_dir / "1.js").write_text("bb")                             # source changed
    once()
    assert len(calls) == 2
    (d_dir / "1.js").write_text("hand")                           # copy here changed
    once()
    assert len(calls) == 3
    once(salt="other")                                            # pack.py / photos changed
    assert len(calls) == 4


# ---------------------------------------------------------------- 10. smaller
def test_unreadable_lock_is_not_held_for_ever(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "LOCK_DIR", str(tmp_path))
    monkeypatch.setattr(S, "LOG_FILE", str(tmp_path / "log.txt"))
    monkeypatch.setattr(S, "STATE_DIR", str(tmp_path))
    (tmp_path / "x_scrape.lock").mkdir()                          # a folder: open() fails
    old = time.time() - 6 * 3600
    os.utime(tmp_path / "x_scrape.lock", (old, old))
    assert S.lock_held({"key": "x"}) is False
    assert "can't read its scrape lock" in (tmp_path / "log.txt").read_text(encoding="utf-8")


def test_rebuild_pending_backs_off(tmp_path, monkeypatch):
    pkg = tmp_path / "XA" / "a"
    (pkg / "schedules").mkdir(parents=True)
    (pkg / "matches").mkdir()
    (pkg / "matches" / ".rebuild_pending").touch()
    (pkg / "schedules" / "SCHEDULE_2026-27.json").write_text('{"matches": []}')
    (tmp_path / "XA" / "dash").mkdir()
    lg = {"key": "a", "source": str(tmp_path / "XA" / "dash")}
    now = S.now_utc()
    st = lambda att, ago: {"a": {"ids": [], "attempts": att, "rc": 1, "last_run": (now - datetime.timedelta(minutes=ago)).isoformat()}}
    assert S.decide(lg, st(1, 40), now)[0] == "run"
    assert S.decide(lg, st(4, 40), now)[0] == "wait"             # 4th failure: 4 h
    assert S.decide(lg, st(4, 5 * 60), now)[0] == "run"


def test_report_without_counts_does_not_crash():
    src = open(os.path.join(ROOT, "tools", "sync_all.py"), encoding="utf-8").read()
    assert "rep['ok']" not in src and "rep['failed']" not in src


# ---------------------------------------------------------------- 8. build_cross
NODE = shutil.which("node")


@pytest.mark.skipif(not NODE, reason="node not installed")
def test_cross_seed_and_generator_match_util_js():
    js = r"""
const vm = require("vm"), fs = require("fs"), path = require("path");
const X = require(path.join(process.cwd(), "tools", "build_cross.js"));
const ctx = { window: {}, document: { documentElement: { getAttribute: () => null }, readyState: "complete", querySelector: () => null, querySelectorAll: () => [], addEventListener() {} }, location: { pathname: "/", search: "" } };
vm.createContext(ctx); vm.runInContext(fs.readFileSync(path.join(process.cwd(), "site", "util.js"), "utf8"), ctx);
const U = ctx.window.RS_U, out = {};
out.seed = X.projSeed("laliga", "2026-27");
out.ref = (function (s) { let h = 0x811c9dc5; for (const c of s) { h ^= c.charCodeAt(0); h = Math.imul(h, 0x01000193); } return h >>> 0; })("laliga|2026-27");
if (U.fnv1a) out.util = U.fnv1a("laliga|2026-27");
const a = X.mulberry32(out.seed), b = U.mulberry32 ? U.mulberry32(out.seed) : X.mulberry32(out.seed);
out.same = [0, 1, 2, 3, 4].every(() => a() === b());
console.log(JSON.stringify(out));
"""
    r = subprocess.run([NODE, "-e", js], capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert d["seed"] == d["ref"] and d.get("util", d["ref"]) == d["ref"] and d["same"]


@pytest.mark.skipif(not NODE, reason="node not installed")
def test_cross_comp_has_matchdays_and_tiebreak():
    src = open(os.path.join(ROOT, "tools", "build_cross.js"), encoding="utf-8").read()
    line = next(l for l in src.splitlines() if "mds:" in l)
    assert "//" not in line.split("mds:")[0]
    p = os.path.join(ROOT, "cross_index.js")
    if os.path.exists(p):
        idx = json.loads(open(p, encoding="utf-8").read().split("window.RS_XI=", 1)[1].rstrip().rstrip(";"))
        f = os.path.join(ROOT, "cross", idx["def"] + ".js")
        S_ = json.loads(open(f, encoding="utf-8").read().split("]=", 1)[1].rstrip().rstrip(";"))
        if "mds" in json.dumps(S_["comps"][0]):
            assert all(c["mds"] > 0 for c in S_["comps"] if c["fmt"] != "cup")


# ---------------------------------------------------------------- past seasons are frozen (the user's rule, 2026-12-22)
def _season_js(s, ids):
    return (f'window.LL_DATA=window.LL_DATA||{{seasons:{{}}}};\nwindow.LL_DATA.seasons["{s}"]='
            + json.dumps({"matches": [{"id": i, "date": "x"} for i in ids]}, separators=(",", ":")) + ";\n")


def _fake_import(tmp_path, monkeypatch, version, past_ok=False):
    """A source dashboard with 2025-26 (past) and 2026-27 (current); `version` changes every file's content."""
    src = tmp_path / "XFOO" / "foo_dashboard"
    for d in ("data", "team_pages", "player_pages", "player_lab/2025-26", "player_lab/2026-27", "matches_detail"):
        (src / d).mkdir(parents=True, exist_ok=True)
    (tmp_path / "XFOO" / "logos").mkdir(exist_ok=True)
    idx = {"v": version, "defaultSeason": "2026-27", "seasons": {"2025-26": {"n": version}, "2026-27": {"n": version}}}
    (src / "data" / "index.js").write_text("// x\nwindow.LL_INDEX=" + json.dumps(idx, separators=(",", ":")) + ";\n", encoding="utf-8")
    pa = {"fields": ["name", "g"], "seasons": {"2025-26": {"rows": [["a", version]]}, "2026-27": {"rows": [["b", version]]}}}
    (src / "data" / "players_all.js").write_text("// x\nwindow.LL_PSEASONS=" + json.dumps(pa, separators=(",", ":")) + ";\n", encoding="utf-8")
    (src / "data" / "2025-26.js").write_text(_season_js("2025-26", ["100"]) + f"//{version}\n", encoding="utf-8")
    (src / "data" / "2026-27.js").write_text(_season_js("2026-27", ["200"]) + f"//{version}\n", encoding="utf-8")
    for s in ("2025-26", "2026-27"):
        (src / "team_pages" / f"{s}.js").write_text(f"t{version}", encoding="utf-8")
        (src / "player_pages" / f"{s}.js").write_text(f"p{version}", encoding="utf-8")
        (src / "player_lab" / s / "Club.js").write_text(f"l{version}", encoding="utf-8")
    lab = {"2025-26": {"Club": {"players": version}}, "2026-27": {"Club": {"players": version}}}
    (src / "player_lab" / "_index.js").write_text("window.LL_PLAYERLAB_TEAMS = " + json.dumps(lab, separators=(",", ":")) + ";\n", encoding="utf-8")
    for i in ("100", "200"):
        (src / "matches_detail" / f"{i}.js").write_text(f'window.MATCH_DETAIL = {{"v":{version}}};\n', encoding="utf-8")
    root = tmp_path / "RS"
    (root / "leagues" / "foo").mkdir(parents=True, exist_ok=True)
    (root / "leagues" / "player_photos.json").write_text("{}")
    (root / "leagues" / "foo" / "league.json").write_text(json.dumps({"key": "foo", "source": str(src), "crests": "logos", "pack": False}))
    monkeypatch.setattr(import_league, "ROOT", str(root))
    monkeypatch.setattr(import_league, "STAMP_DIR", str(tmp_path / "stamps"))
    monkeypatch.setattr(sys, "argv", ["import_league.py", "foo"] + (["--past-seasons"] if past_ok else []))
    monkeypatch.delenv(rs_common.PAST_ENV, raising=False)
    import_league.main()
    return root / "foo"


def _snapshot(d):
    return {str(p.relative_to(d)): p.read_bytes() for p in d.rglob("*") if p.is_file()}


def test_import_leaves_past_seasons_as_they_are(tmp_path, monkeypatch):
    out = _fake_import(tmp_path, monkeypatch, 1, past_ok=True)       # the first copy: everything
    before = _snapshot(out)
    _fake_import(tmp_path, monkeypatch, 2)                            # a routine run: every source file changed
    after = _snapshot(out)
    past = ["data/2025-26.js", "team_pages/2025-26.js", "player_pages/2025-26.js", os.path.join("player_lab", "2025-26", "Club.js"),
            os.path.join("matches_detail", "100.js")]
    for p in past:
        assert after[os.path.normpath(p)] == before[os.path.normpath(p)], p
    for p in ["data/2026-27.js", "team_pages/2026-27.js", os.path.join("matches_detail", "200.js")]:
        assert after[os.path.normpath(p)] != before[os.path.normpath(p)], p
    idx = json.loads(after[os.path.normpath("data/index.js")].decode().split("=", 1)[1].rstrip().rstrip(";"))
    assert idx["v"] == 2 and idx["seasons"]["2025-26"] == {"n": 1} and idx["seasons"]["2026-27"] == {"n": 2}
    pa = json.loads(after[os.path.normpath("data/players_all.js")].decode().split("=", 1)[1].rstrip().rstrip(";"))
    assert pa["seasons"]["2025-26"]["rows"] == [["a", 1]] and pa["seasons"]["2026-27"]["rows"] == [["b", 2]]
    lab = json.loads(after[os.path.normpath("player_lab/_index.js")].decode().split("=", 1)[1].rstrip().rstrip(";"))
    assert lab["2025-26"]["Club"]["players"] == 1 and lab["2026-27"]["Club"]["players"] == 2
    # gone from the source: a past file is not removed either
    shutil.rmtree(tmp_path / "XFOO" / "foo_dashboard" / "player_lab" / "2025-26")
    (tmp_path / "XFOO" / "foo_dashboard" / "team_pages" / "2025-26.js").unlink()
    _fake_import(tmp_path, monkeypatch, 3)
    assert (out / "team_pages" / "2025-26.js").read_text() == "t1" and (out / "player_lab" / "2025-26" / "Club.js").exists()
    # with the opt-in, past seasons follow the source again
    (tmp_path / "XFOO" / "foo_dashboard" / "team_pages" / "2025-26.js").write_text("t4")
    _fake_import(tmp_path, monkeypatch, 4, past_ok=True)
    assert (out / "team_pages" / "2025-26.js").read_text() == "t4" and (out / "data" / "2025-26.js").read_text().endswith("//4\n")


def test_frozen_rule(monkeypatch):
    monkeypatch.delenv(rs_common.PAST_ENV, raising=False)
    monkeypatch.setattr(sys, "argv", ["x"])
    assert rs_common.frozen("2025-26", "2026-27") and not rs_common.frozen("2026-27", "2026-27")
    monkeypatch.setenv(rs_common.PAST_ENV, "1")
    assert not rs_common.frozen("2025-26", "2026-27")


def test_sync_all_passes_the_opt_in_to_children():
    src = open(os.path.join(ROOT, "tools", "sync_all.py"), encoding="utf-8").read()
    assert "--past-seasons" in src and "allow_past_seasons" in src
    for f in ("make_pages.py", "possession_value.py", "roles.py", "fixtures_update.py", "import_league.py"):
        assert "past" in open(os.path.join(ROOT, "tools", f), encoding="utf-8").read(), f
    assert "RSOCCER_PAST_SEASONS" in open(os.path.join(ROOT, "tools", "build_cross.js"), encoding="utf-8").read()
