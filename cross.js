/* RSoccer home page menu: the same tabs as a competition page, each across every competition.
   Overview is home.js; every other tab is drawn here from cross/<season>.js (clubs + players) and
   cross/<season>_m.js (matches + the season projection), both written by tools/build_cross.js; the season
   list and versions are in cross_index.js. Addresses:
     #standings  #matches  #players/<ALL|GK|DEF|MID|FWD>  #standouts  #teams  #teamlab  #playerlab/<A>/<B>
     #xg  #data  #projection
   A player or club is "<league key>~<Team>[ @@ <Player>]", each part URI-encoded. English and Hebrew (T());
   redrawn when the language or the design changes. Colours come from home.css's tokens. */
(function () {
  "use strict";
  var XI = window.RS_XI;
  var root = document.documentElement;
  var menu = document.getElementById("menu"), ov = document.getElementById("ov"), xv = document.getElementById("xv");
  if (!XI || !menu || !ov || !xv) return;

  function he() { return root.getAttribute("data-site-lang") === "he"; }
  function T(en, h) { return he() ? h : en; }
  function day() { return root.getAttribute("data-site-style") === "d"; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function seasonLabel(s) { return String(s).replace(/^20(\d\d)-(\d\d)$/, "$1/$2"); }
  function pctTxt(x) { return x == null || x <= 0 ? "–" : x >= 0.995 ? "99%+" : (x * 100).toFixed(x < 0.1 ? 1 : 0) + "%"; }
  function fmtDate(d, wd) {
    var dt = new Date(String(d).length === 10 ? d + "T12:00:00" : d);
    return isNaN(dt) ? d : dt.toLocaleDateString(he() ? "he-IL" : "en-GB", wd ? { weekday: "short", day: "numeric", month: "short" } : { day: "numeric", month: "short" });
  }
  function fmtTime(k) { var dt = new Date(k); return !k || isNaN(dt) ? "" : dt.toLocaleTimeString(he() ? "he-IL" : "en-GB", { hour: "2-digit", minute: "2-digit" }); }

  /* ---------- state (kept between visits) ---------- */
  var S = { view: "overview", season: XI.def, cmp: { t: {}, p: {} }, pos: "FWD", per90: true, mins: "auto", grp: "att", sortK: null, sortDir: 0,
            tSort: null, tDir: 0, pick: [], pA: null, pB: null, mx: "xg", my: "xga", all: false,
            soStat: "npxg", soPos: "FWD", spot: null, sx: "npxg", sy: "xa", one: false, mRes: "res", mQ: "", mN: 120, xSort: "dpts", xDir: 0 };
  var KEEP = ["season", "cmp", "pos", "per90", "mins", "grp", "pick", "pA", "pB", "mx", "my", "soStat", "soPos", "sx", "sy", "one", "mRes"];
  try { var saved = JSON.parse(localStorage.getItem("rsCross") || "{}"); KEEP.forEach(function (k) { if (k in saved) S[k] = saved[k]; }); } catch (e) { /* private mode */ }
  if (!XI.seasons[S.season]) S.season = XI.def;
  if (!S.cmp || typeof S.cmp !== "object") S.cmp = {};
  ["t", "p"].forEach(function (g) { if (!S.cmp[g] || typeof S.cmp[g] !== "object") S.cmp[g] = {}; });
  function keep() {
    var o = {}; KEEP.forEach(function (k) { o[k] = S[k]; });
    try { localStorage.setItem("rsCross", JSON.stringify(o)); } catch (e) { /* private mode */ }
  }

  /* ---------- data ---------- */
  var DATA = {}, MDATA = {}, loading = {};
  function script(src, cb) {
    if (loading[src]) { loading[src].push(cb); return; }
    loading[src] = [cb];
    var sc = document.createElement("script");
    sc.src = src;
    sc.onload = sc.onerror = function () { var cbs = loading[src]; delete loading[src]; cbs.forEach(function (f) { f(); }); };
    document.head.appendChild(sc);
  }
  function load(s, needM, cb) {
    var info = XI.seasons[s] || {}, need = 1 + (needM ? 1 : 0);
    function done() { if (--need === 0) cb(DATA[s], MDATA[s]); }
    if (DATA[s] !== undefined) done();
    else script("cross/" + encodeURIComponent(s) + ".js?v=" + encodeURIComponent(info.v || ""), function () {
      var raw = (window.RS_X || {})[s]; DATA[s] = raw ? decode(raw) : null; done();
    });
    if (!needM) return;
    if (MDATA[s] !== undefined) done();
    else script("cross/" + encodeURIComponent(s) + "_m.js?v=" + encodeURIComponent(info.vm || ""), function () {
      var raw = (window.RS_XM || {})[s];
      // the club file first: the matches need its competitions
      var wait = function () { if (DATA[s] === undefined) return setTimeout(wait, 30); MDATA[s] = raw && DATA[s] ? decodeM(raw, DATA[s]) : null; done(); };
      wait();
    });
  }
  // GK / DEF / MID / FWD / OTH (site/util.js, the competition pages' rule): the position the player started in most
  // (`ppos`, when build_cross.js writes it), else `pos` unless it is "Sub" (the last match's, often a regular's)
  function posGroup(p) { return window.RS_U.posGroup(p); }
  function decode(raw) {
    var D = { comps: raw.comps, byKey: {}, clubs: [], club: {}, players: [], player: {} };
    raw.comps.forEach(function (c, i) { c.i = i; c.cup = c.fmt === "cup"; D.byKey[c.k] = c; c.n0 = 0; });
    raw.clubs.forEach(function (r) {
      var c = raw.comps[r[0]], m = {};
      XI.clubKeys.forEach(function (k, j) { m[k] = r[11][j]; });
      var o = { c: c, t: r[1], crest: r[2], r: r[3], P: r[4], W: r[5], D: r[6], L: r[7], GF: r[8], GA: r[9], Pts: r[10], m: m, form: r[12] || "" };
      o.id = c.k + "~" + o.t;
      o.m.ppg = o.P ? o.Pts / o.P : null;
      o.m.xgd = m.xg != null && m.xga != null ? m.xg - m.xga : null;
      D.clubs.push(o); D.club[o.id] = o; c.n0++;
    });
    var F = XI.fields;
    raw.players.forEach(function (r) {
      var o = {};
      F.forEach(function (f, j) { o[f] = r[j]; });
      o.c = raw.comps[r[0]]; o.grp = posGroup(o);
      o.id = o.c.k + "~" + o.t + " @@ " + o.n;
      var cl = D.club[o.c.k + "~" + o.t];
      o.P = cl ? cl.P : 0;
      o.xgi = (o.xg || 0) + (o.xa || 0);
      o.ti = (o.tkl || 0) + (o.int || 0);
      D.players.push(o); D.player[o.id] = o;
    });
    return D;
  }
  function decodeM(raw, D) {
    var M = { matches: [], proj: raw.proj || [] };
    raw.matches.forEach(function (r) {
      M.matches.push({ c: D.comps[r[0]], id: r[1], d: r[2], k: r[3], md: r[4], st: r[5], h: r[6], a: r[7], hs: r[8], as: r[9], xh: r[10], xa: r[11], pl: !!r[12], ev: !!r[13], fo: !!r[14] });
    });
    return M;
  }
  function crestImg(c, t, src, size) {
    var u = src || ("team_logos/" + c.k + "/" + encodeURIComponent(String(t).replace(/\//g, "-")) + ".png");
    return '<img class="cr" src="' + esc(u) + '" alt="" width="' + (size || 18) + '" height="' + (size || 18) + '" loading="lazy" onerror="this.style.visibility=\'hidden\'">';
  }
  function clubCrest(D, c, t, size) { var cl = D.club[c.k + "~" + t]; return crestImg(c, t, cl && cl.crest, size); }
  function photo(p, cls) {
    var u = window.RS_ART.src(p.ph, p.t, { season: S.season });      // the drawn portrait, or the shirt with the number (site/art.js)
    return u ? '<img class="' + (cls || "ph") + '" src="' + esc(u) + '" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">' : '<span class="' + (cls || "ph") + ' none"></span>';
  }
  function compName(c) { return he() ? c.he : c.n; }
  function tag(c) {
    return "<span class='tag' style='--acc:" + esc(c.acc) + "' title='" + esc(compName(c)) + "'><span class='full'>" + esc(compName(c)) +
      "</span><span class='abbr'>" + esc(c.short || compName(c)) + "</span></span>";
  }
  function playerUrl(p) { return p.c.k + "/index.html#" + encodeURIComponent(S.season) + "/playerlab/" + encodeURIComponent(p.t + " @@ " + p.n); }
  function teamUrl(c, t) { return c.k + "/team.html#" + encodeURIComponent(S.season) + "/" + encodeURIComponent(t); }
  function teamLink(D, c, t) { return "<a class='team' href='" + esc(teamUrl(c, t)) + "'>" + clubCrest(D, c, t) + "<span>" + esc(t) + "</span></a>"; }
  // one colour per competition for the charts (the brand accents are three blues): dark grounds / Daylight
  var CHART = { laliga: ["#d7ff3a", "#4d7a00"], epl: ["#b57bff", "#6d28d9"], ucl: ["#e6e9f2", "#11140f"], seriea: ["#3fc8f5", "#0b67a6"],
                bundesliga: ["#ff4d4d", "#c3150f"], ligue1: ["#ffa53a", "#b45309"] };
  function chartCol(c) { var x = CHART[c.k] || ["#9fd0ff", "#1f5fae"]; return day() ? x[1] : x[0]; }
  function inkCols() { return day() ? { ink: "#454b40", grid: "#e0e4d9", txt: "#11140f", bg: "#fff" } : { ink: "#8b929d", grid: "rgba(255,255,255,.07)", txt: "#eceef1", bg: "#0c0d10" }; }

  // percentile of v among vals (sorted): share below, ties count half
  function pctOf(sorted, v) {
    if (v == null || !sorted.length) return null;
    var lo = 0, hi = sorted.length;
    while (lo < hi) { var m = (lo + hi) >> 1; if (sorted[m] < v) lo = m + 1; else hi = m; }
    var below = lo, eq = 0;
    while (lo + eq < sorted.length && sorted[lo + eq] === v) eq++;
    return (below + eq / 2) / sorted.length;
  }
  function sortedVals(rows, f) { return rows.map(f).filter(function (v) { return v != null && isFinite(v); }).sort(function (a, b) { return a - b; }); }
  function hashN(s) { var h = 0; for (var i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) | 0; return ((h >>> 0) % 1000) / 1000; }
  function niceTicks(lo, hi) {
    var st = Math.pow(10, Math.floor(Math.log10((hi - lo) / 4 || 1))), n = (hi - lo) / st; st *= n > 8 ? 2 : n > 4 ? 1 : 0.5;
    var out = []; for (var v = Math.ceil(lo / st) * st; v <= hi + 1e-9; v += st) out.push(+v.toFixed(6)); return out;
  }

  /* ---------- competitions filter and shared controls ---------- */
  /* Which competitions are ticked. Two groups of views keep their own choice: "t" (standings, matches, teams,
     projection: a cup is on by default) and "p" (players, clubs compared, xG...: a cup is off by default, it would count
     the same clubs and players twice). Only the reader's changes from that default are kept (S.cmp[group][key] = 1 on,
     0 off), so a competition added later shows up by itself. */
  function compGroup(all) { return all ? "t" : "p"; }
  function activeComps(D, all) {
    var o = S.cmp[compGroup(all)] || {};
    var ks = D.comps.filter(function (c) { return c.k in o ? !!o[c.k] : !c.cup || all; }).map(function (c) { return c.k; });
    if (!ks.length) ks = D.comps.map(function (c) { return c.k; });
    return ks;
  }
  function viewAll(v) { return v === "standings" || v === "matches" || v === "teams" || v === "projection"; }
  function seasonRow() {
    var ss = Object.keys(XI.seasons).sort().reverse();
    return "<div class='xrow'><span class='xl'>" + T("Season", "עונה") + "</span><div class='seg' data-act='season'>" +
      ss.map(function (s) { return '<button role="tab" aria-selected="' + (s === S.season) + '" data-v="' + esc(s) + '"><span>' + seasonLabel(s) + "</span></button>"; }).join("") + "</div></div>";
  }
  function compRow(D, comps) {
    var on = activeComps(D, viewAll(S.view));
    return "<div class='xrow'><span class='xl'>" + T("Competitions", "תחרויות") + "</span><div class='chips' data-act='comp'>" +
      (comps || D.comps).map(function (c) {
        return '<button aria-pressed="' + (on.indexOf(c.k) >= 0) + '" data-v="' + esc(c.k) + '" style="--acc:' + esc(c.acc) + ";--dot:" + chartCol(c) + '"><i></i><span>' + esc(compName(c)) + "</span></button>";
      }).join("") + "</div></div>";
  }
  function controls(D, withComps, extra) { return "<div class='xctl'>" + seasonRow() + (withComps ? compRow(D) : "") + (extra || "") + "</div>"; }
  function segRow(label, act, opts, cur) {
    return "<div class='xrow'><span class='xl'>" + esc(label) + "</span><div class='seg' data-act='" + act + "'>" + opts.map(function (o) {
      return '<button role="tab" aria-selected="' + (String(o[0]) === String(cur)) + '" data-v="' + esc(o[0]) + '"><span>' + esc(o[1]) + "</span></button>";
    }).join("") + "</div></div>";
  }
  function strengthNote(D, extra) {
    var cup = D.comps.filter(function (c) { return c.cup; })[0];
    return "<p class='xnote'>" + esc(T("Leagues differ in strength: the same number is harder to reach in a stronger league. Read these as how a club or player does in its own competition, side by side.",
      "הליגות שונות ברמתן: אותו מספר קשה יותר להשיג בליגה חזקה יותר. קראו את המספרים כהישג של קבוצה או שחקן בתחרות שלהם, זה לצד זה.")) +
      (cup ? " " + esc(T(compName(cup) + " rows are the same clubs and players against European opposition, over fewer games; they are off until you tick them.",
        "השורות של " + compName(cup) + " הן אותן קבוצות ואותם שחקנים מול יריבות אירופיות, בפחות משחקים; הן כבויות עד שמסמנים אותן.")) : "") +
      (extra ? " " + esc(extra) : "") + "</p>";
  }
  function head(en, hb, right) { return "<div class='block-head'><h2>" + esc(T(en, hb)) + "</h2>" + (right || "") + "</div>"; }

  /* ---------- club metrics (compare.js's catalogue): key, group, direction, en, he, unit en, unit he, decimals ---------- */
  var CG = { tbl: ["Table", "טבלה"], att: ["Attack", "התקפה"], def: ["Defence", "הגנה"], press: ["Pressing & duels", "לחץ ודו־קרבות"], style: ["Style", "סגנון"] };
  var CM = [
    ["ppg", "tbl", "hi", "Points per game", "נקודות למשחק", "points / game", "נקודות למשחק", 2],
    ["xg", "att", "hi", "Chance creation", "יצירת מצבים", "xG / game", "xG למשחק", 2],
    ["gf", "att", "hi", "Goals scored", "שערי זכות", "goals / game", "שערים למשחק", 2],
    ["shots", "att", "hi", "Shots", "בעיטות", "shots / game", "בעיטות למשחק", 1],
    ["finish", "att", "hi", "Finishing vs xG", "גימור מול xG", "goals − xG / game", "שערים פחות xG למשחק", 2],
    ["box", "att", "hi", "Box entries", "כניסות לרחבה", "per game", "למשחק", 1],
    ["cross", "att", "hi", "Crossing", "הגבהות", "completed / game", "מוצלחות למשחק", 1],
    ["setGF", "att", "hi", "Set-piece threat", "איום ממצבים נייחים", "goals / game", "שערים למשחק", 2],
    ["fastGF", "att", "hi", "Counter-attacks", "מתפרצות", "goals / game", "שערים למשחק", 2],
    ["headGF", "att", "hi", "Aerial threat", "איום באוויר", "headed goals / game", "שערי ראש למשחק", 2],
    ["xga", "def", "lo", "Chances allowed", "מצבים ליריבה", "xG against / game", "xG נגד למשחק", 2],
    ["ga", "def", "lo", "Goals conceded", "שערי חובה", "goals / game", "שערים למשחק", 2],
    ["shotsA", "def", "lo", "Shots allowed", "בעיטות ליריבה", "shots / game", "בעיטות למשחק", 1],
    ["bigA", "def", "lo", "Big chances allowed", "הזדמנויות גדולות ליריבה", "per game", "למשחק", 2],
    ["keep", "def", "hi", "Defending vs xG", "הגנה מול xG", "xG − goals against / game", "xG פחות שערים נגד למשחק", 2],
    ["boxA", "def", "lo", "Box entries allowed", "כניסות לרחבה ליריבה", "per game", "למשחק", 1],
    ["crossA", "def", "lo", "Crosses allowed", "הגבהות ליריבה", "completed / game", "מוצלחות למשחק", 1],
    ["setGA", "def", "lo", "Set-piece defending", "הגנה במצבים נייחים", "goals against / game", "שערים נגד למשחק", 2],
    ["headGA", "def", "lo", "Aerial defending", "הגנה באוויר", "headed goals against / game", "שערי ראש נגד למשחק", 2],
    ["lateGA", "def", "lo", "Late-game defending", "הגנה בסיום המשחק", "goals against after 75′ / game", "שערים נגד אחרי 75′ למשחק", 2],
    ["ppda", "press", "lo", "Pressing (PPDA)", "לחץ (PPDA)", "opp. passes per defensive action", "מסירות יריבה לפעולה הגנתית", 1],
    ["highTO", "press", "hi", "High ball wins", "חטיפות גבוהות", "won within ~40 m of goal / game", "בטווח ~40 מ׳ מהשער, למשחק", 1],
    ["cpress", "press", "hi", "Counter-press", "לחץ אחרי איבוד", "% of losses won back in 5 s", "% מהאיבודים שהוחזרו תוך 5 שנ׳", 1],
    ["tilt", "press", "hi", "Field tilt", "שליטה בשטח", "% of final-third passes", "% מהמסירות בשליש האחרון", 1],
    ["aerial", "press", "hi", "Aerial duels won", "דו־קרבות אוויר", "% won", "% ניצחון", 1],
    ["fouls", "press", "lo", "Fouls", "עבירות", "committed / game", "למשחק", 1],
    ["pressShot", "press", "hi", "Press to shot", "מלחץ לבעיטה", "high ball wins → shot within 10 s / game", "חטיפות גבוהות שהובילו לבעיטה תוך 10 שנ׳, למשחק", 2],
    ["ownLoss", "press", "lo", "Losses in own third", "איבודים בשליש שלה", "open-play losses / game", "איבודים במשחק פתוח, למשחק", 1],
    ["poss", "style", "n", "Possession", "החזקת כדור", "% of the ball", "% מהכדור", 1],
    ["block", "style", "n", "Block height", "גובה הבלוק", "avg x of ball wins (0 = own goal)", "גובה ממוצע של חטיפות (0 = השער שלה)", 1],
    ["long", "style", "n", "Long balls", "כדורים ארוכים", "% of open-play passes", "% מהמסירות במשחק פתוח", 1],
    ["gkShort", "style", "n", "Short goal kicks", "בעיטות שער קצרות", "% that stay in own third", "% שנשארות בשליש שלה", 0]
  ];
  var CBY = {}; CM.forEach(function (c) { CBY[c[0]] = { k: c[0], g: c[1], dir: c[2], en: c[3], he: c[4], uen: c[5], uhe: c[6], dp: c[7] }; });
  function cLabel(k) { return T(CBY[k].en, CBY[k].he); }
  function cUnit(k) { return T(CBY[k].uen, CBY[k].uhe); }
  function cFmt(k, v) { return v == null ? "–" : (+v).toFixed(CBY[k].dp); }
  // goodness 0..1 (1 = best of the pool) for a metric whose direction is known; style metrics: the plain percentile
  function good(dir, p) { return p == null ? null : dir === "lo" ? 1 - p : p; }
  function heat(g, dir) {
    if (g == null) return "";
    if (dir === "n") return " style='--a:" + (0.08 + g * 0.5).toFixed(2) + "' data-h='n'";
    return g >= 0.5 ? " style='--a:" + ((g - 0.5) * 2 * 0.75).toFixed(2) + "' data-h='g'" : " style='--a:" + ((0.5 - g) * 2 * 0.6).toFixed(2) + "' data-h='b'";
  }
  // players: only the top of the column is shaded (a defender is not "bad" at shooting)
  function heatTop(g) { return g == null || g < 0.6 ? "" : " style='--a:" + ((g - 0.6) / 0.4 * 0.75).toFixed(2) + "' data-h='g'"; }
  function clubPool(D) { var on = activeComps(D); return D.clubs.filter(function (c) { return on.indexOf(c.c.k) >= 0 && c.P > 0; }); }
  function clubKeys(D) { return CM.map(function (c) { return c[0]; }).filter(function (k) { return D.clubs.some(function (c) { return c.m[k] != null; }); }); }

  /* ---------- zones (league.json "zones"; a cup's league phase) ---------- */
  var ZCOL = { "z-ucl": "#3b82f6", "z-uclq": "#60a5fa", "z-uel": "#f59e0b", "z-uecl": "#34d17a", "z-po": "#fb923c", "z-rel": "#ff2a4d" };
  function zoneOf(c, rank, n) {
    var z = c.zones || [];
    for (var i = 0; i < z.length; i++) {
      var a = z[i].from < 0 ? n + z[i].from + 1 : z[i].from, b = z[i].to < 0 ? n + z[i].to + 1 : z[i].to;
      if (rank >= a && rank <= b) return z[i];
    }
    return null;
  }
  function formHtml(f) {
    return "<span class='form'>" + String(f || "").split("").slice(-5).map(function (x) {
      return '<i class="' + esc(x) + '">' + esc(he() ? { W: "נ", D: "ת", L: "ה" }[x] || x : x) + "</i>";
    }).join("") + "</span>";
  }

  /* ================= STANDINGS ================= */
  function renderStandings(D) {
    var on = activeComps(D, true);
    var h = controls(D, true, segRow(T("Show", "הצג"), "one", [["0", T("By competition", "לפי תחרות")], ["1", T("All clubs in one table", "כל הקבוצות בטבלה אחת")]], S.one ? "1" : "0"));
    if (S.one) {
      var pool = D.clubs.filter(function (c) { return on.indexOf(c.c.k) >= 0 && c.P > 0; }).sort(function (a, b) { return (b.m.ppg || 0) - (a.m.ppg || 0) || (b.GF - b.GA) - (a.GF - a.GA); });
      h += head("All clubs", "כל הקבוצות") + "<p class='note'>" + esc(T("Ordered by points per game, since the competitions have played different numbers of games. xGD = expected goal difference per game.",
        "לפי נקודות למשחק, כי בתחרויות שוחקו מספרי משחקים שונים. הפרש xG = הפרש השערים הצפויים למשחק.")) + "</p>" +
        "<div class='table-wrap xscroll'><table class='xall'><thead><tr><th class='l'>#</th><th class='l stick'>" + T("Club", "קבוצה") + "</th><th class='l'>" + T("Comp.", "תחרות") +
        "</th><th>" + T("Place", "מקום") + "</th><th>" + T("P", "מש׳") + "</th><th>" + T("Pts", "נק׳") + "</th><th>" + T("Pts / game", "נק׳ למשחק") + "</th><th>" + T("GD", "הפרש") +
        "</th><th>" + T("xGD / game", "הפרש xG למשחק") + "</th><th class='l hide-s'>" + T("Form", "כושר") + "</th></tr></thead><tbody>" +
        pool.map(function (c, i) {
          var gd = c.GF - c.GA, x = c.m.xgd;
          return "<tr><td class='rk l'>" + (i + 1) + "</td><td class='l stick'>" + teamLink(D, c.c, c.t) + "</td><td class='l'>" + tag(c.c) + "</td><td class='num'>" + (c.r || "–") +
            "</td><td class='num'>" + c.P + "</td><td class='num'>" + c.Pts + "</td><td class='pts'>" + (c.m.ppg || 0).toFixed(2) + "</td><td class='num " + (gd > 0 ? "pos" : gd < 0 ? "neg" : "") + "'>" + (gd > 0 ? "+" : "") + gd +
            "</td><td class='num " + (x > 0 ? "pos" : x < 0 ? "neg" : "") + "'>" + (x == null ? "–" : (x > 0 ? "+" : "") + x.toFixed(2)) + "</td><td class='l hide-s'>" + formHtml(c.form) + "</td></tr>";
        }).join("") + "</tbody></table></div>";
      xv.innerHTML = h; return;
    }
    h += "<div class='xtables'>" + D.comps.filter(function (c) { return on.indexOf(c.k) >= 0; }).map(function (c) {
      var rows = D.clubs.filter(function (x) { return x.c === c; }).sort(function (a, b) { return (a.r || 99) - (b.r || 99); }), n = rows.length;
      return "<section class='xtab' style='--acc:" + esc(c.acc) + "'><div class='xtab-h'><h3>" + esc(compName(c)) + "</h3><span>" +
        esc(c.cup ? T("League phase", "שלב הליגה") : T("Matchday " + Math.min(c.md, c.mds) + " of " + c.mds, "מחזור " + Math.min(c.md, c.mds) + " מתוך " + c.mds)) +
        "</span><a href='" + esc(c.k + "/index.html#" + S.season + "/standings") + "'>" + T("Full table →", "לטבלה המלאה ←") + "</a></div>" +
        "<div class='" + (n > 24 ? "tbl-scroll" : "") + "'><table><thead><tr><th class='l'>#</th><th class='l'>" + T("Club", "קבוצה") + "</th><th>" + T("P", "מש׳") +
        "</th><th class='hide-s'>" + T("W", "נ") + "</th><th class='hide-s'>" + T("D", "ת") + "</th><th class='hide-s'>" + T("L", "ה") + "</th><th>" + T("GD", "הפרש") + "</th><th>" + T("Pts", "נק׳") +
        "</th><th class='hide-s' title='" + esc(T("Expected goal difference per game", "הפרש שערים צפוי למשחק")) + "'>xGD</th></tr></thead><tbody>" +
        rows.map(function (r) {
          var z = r.r ? zoneOf(c, r.r, n) : null, gd = r.GF - r.GA, x = r.m.xgd;
          return "<tr" + (z ? ' data-z style="--z:' + (ZCOL[z.cls] || "#8b929d") + '"' : "") + "><td class='rk l'>" + (r.r || "") + "</td><td class='l'>" + teamLink(D, c, r.t) +
            "</td><td class='num'>" + r.P + "</td><td class='num hide-s'>" + r.W + "</td><td class='num hide-s'>" + r.D + "</td><td class='num hide-s'>" + r.L +
            "</td><td class='num " + (gd > 0 ? "pos" : gd < 0 ? "neg" : "") + "'>" + (gd > 0 ? "+" : "") + gd + "</td><td class='pts'>" + r.Pts +
            "</td><td class='num hide-s " + (x > 0 ? "pos" : x < 0 ? "neg" : "") + "'>" + (x == null ? "–" : (x > 0 ? "+" : "") + x.toFixed(2)) + "</td></tr>";
        }).join("") + "</tbody></table></div><div class='legend'>" + (c.zones || []).map(function (z) {
          return '<span style="--z:' + (ZCOL[z.cls] || "#8b929d") + '">' + esc(T(z.en, z.he)) + "</span>";
        }).join("") + "</div></section>";
    }).join("") + "</div>";
    xv.innerHTML = h;
  }

  /* ================= MATCHES ================= */
  function matchUrl(m) {
    if (m.pl && !m.ev) return null;
    return m.c.k + "/match.html?season=" + encodeURIComponent(S.season) + "&id=" + encodeURIComponent(m.id);
  }
  function renderMatches(D, M) {
    var on = activeComps(D, true), q = (S.mQ || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
    var res = S.mRes !== "fix";
    var list = M.matches.filter(function (m) {
      if (on.indexOf(m.c.k) < 0 || m.pl !== res) return false;
      if (q && (m.h + " " + m.a).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").indexOf(q) < 0) return false;
      return true;
    }).sort(function (a, b) { var x = (a.k || a.d), y = (b.k || b.d); return res ? y.localeCompare(x) : x.localeCompare(y); });
    var h = controls(D, true, segRow(T("Show", "הצג"), "mres", [["res", T("Results", "תוצאות")], ["fix", T("Fixtures", "משחקים קרובים")]], res ? "res" : "fix") +
      "<div class='xrow'><span class='xl'>" + T("Club", "קבוצה") + "</span><input id='xMq' type='search' value='" + esc(S.mQ) + "' placeholder='" + esc(T("Filter by club…", "סינון לפי קבוצה…")) + "'></div>");
    h += "<p class='note'>" + esc(T(list.length + (res ? " results" : " fixtures") + ". A result with full data opens its Match Centre; a fixture opens its preview.",
      list.length + (res ? " תוצאות" : " משחקים") + ". תוצאה עם נתונים מלאים פותחת את מרכז המשחק; משחק קרוב פותח תצוגה מקדימה.")) + "</p>";
    var shown = list.slice(0, S.mN), lastD = null;
    h += "<div class='xmatches'>";
    shown.forEach(function (m) {
      var d = (m.k || m.d).slice(0, 10);
      if (d !== lastD) { lastD = d; h += "<h3 class='xday'>" + esc(fmtDate(m.d || d, true)) + "</h3>"; }
      var u = matchUrl(m), tg = u ? "a" : "div";
      var hw = m.pl && m.hs > m.as, aw = m.pl && m.as > m.hs;
      h += "<" + tg + " class='xm" + (u ? "" : " nolink") + "'" + (u ? " href='" + esc(u) + "'" : "") + " style='--acc:" + esc(m.c.acc) + "'>" +
        "<span class='xm-c'>" + tag(m.c) + "<em>" + esc(m.md ? T("MD ", "מחזור ") + m.md : m.st) + "</em></span>" +
        "<span class='xm-h" + (aw ? " lose" : "") + "'>" + "<span class='nm'>" + esc(m.h) + "</span>" + clubCrest(D, m.c, m.h, 20) + "</span>" +
        "<span class='xm-s'>" + (m.pl ? "<b>" + m.hs + "</b><i>–</i><b>" + m.as + "</b>" : "<b class='ko'>" + esc(fmtTime(m.k) || T("TBC", "טרם נקבע")) + "</b>") + "</span>" +
        "<span class='xm-a" + (hw ? " lose" : "") + "'>" + clubCrest(D, m.c, m.a, 20) + "<span class='nm'>" + esc(m.a) + "</span>" + "</span>" +
        "<span class='xm-x'>" + (m.pl ? (m.xh != null ? "xG " + m.xh.toFixed(2) + " – " + m.xa.toFixed(2) : T("Result only", "תוצאה בלבד")) + (m.fo ? " · <span class='fo'>" + T("Partial data · FotMob", "נתונים חלקיים · FotMob") + "</span>" : "") : "") + "</span>" +
        "</" + tg + ">";
    });
    if (!shown.length) h += "<p class='empty'>" + T("No matches.", "אין משחקים.") + "</p>";
    h += "</div>" + (list.length > shown.length ? "<button class='xmore' data-act='mmore'>" + esc(T("Show more (" + (list.length - shown.length) + " left)", "עוד (" + (list.length - shown.length) + " נותרו)")) + "</button>" : "");
    xv.innerHTML = h;
  }

  /* ================= player stats ================= */
  // key, en, he, kind (c = count: per 90 or total; r = rate; p = already per 90), decimals, direction
  var PS = [
    ["g", "Goals", "שערים", "c", 0, "hi"], ["npg", "Non-penalty goals", "שערים ללא פנדלים", "c", 0, "hi"], ["xg", "xG", "xG", "c", 2, "hi"],
    ["npxg", "Non-penalty xG", "xG ללא פנדלים", "c", 2, "hi"], ["sh", "Shots", "בעיטות", "c", 0, "hi"], ["sot", "Shots on target", "בעיטות למסגרת", "c", 0, "hi"],
    ["a", "Assists", "בישולים", "c", 0, "hi"], ["xa", "xA", "xA", "c", 2, "hi"], ["xgi", "xG + xA", "xG + xA", "c", 2, "hi"],
    ["kp", "Key passes", "מסירות מפתח", "c", 0, "hi"], ["xt", "Threat added (xT)", "איום שנוסף (xT)", "p", 3, "hi"],
    ["pvm", "Possession value", "ערך החזקה", "p", 3, "hi"], ["drb", "Dribbles", "דריבלים מוצלחים", "c", 0, "hi"],
    ["pas", "Passes", "מסירות", "c", 0, "hi"], ["pp", "Pass accuracy %", "דיוק מסירות %", "r", 0, "hi"], ["prp", "Progressive passes", "מסירות מתקדמות", "c", 0, "hi"],
    ["prc", "Progressive carries", "הובלות מתקדמות", "c", 0, "hi"], ["tch", "Touches", "נגיעות", "c", 0, "hi"],
    ["tkl", "Tackles", "תיקולים", "c", 0, "hi"], ["int", "Interceptions", "חטיפות מסירה", "c", 0, "hi"], ["ti", "Tackles + interceptions", "תיקולים + חטיפות", "c", 0, "hi"],
    ["clr", "Clearances", "הרחקות", "c", 0, "hi"], ["aer", "Aerials won", "ניצחונות באוויר", "c", 0, "hi"], ["pvd", "Defensive value", "ערך הגנתי", "p", 3, "hi"],
    ["fls", "Fouls", "עבירות", "c", 0, "lo"], ["dis", "Dispossessed", "איבודי כדור", "c", 0, "lo"],
    ["sav", "Saves", "הצלות", "c", 0, "hi"], ["gkp", "Goals prevented", "שערים שנמנעו", "c", 2, "hi"], ["gkc", "Goals conceded", "שערים שספג", "c", 0, "lo"],
    ["gkx", "xGOT faced", "xGOT שספג", "c", 2, "lo"], ["rat", "Match rating", "ציון משחק", "r", 2, "hi"]
  ];
  var PBY = {}; PS.forEach(function (p) { PBY[p[0]] = { k: p[0], en: p[1], he: p[2], kind: p[3], dp: p[4], dir: p[5] }; });
  var POS = { ALL: ["All", "כולם", "all players", "כל השחקנים"], GK: ["Goalkeepers", "שוערים", "goalkeepers", "שוערים"], DEF: ["Defenders", "מגנים", "defenders", "מגנים"],
              MID: ["Midfielders", "קשרים", "midfielders", "קשרים"], FWD: ["Forwards", "חלוצים", "forwards", "חלוצים"] };
  function pLabel(k) { return T(PBY[k].en, PBY[k].he); }
  // a player's value: per 90 for counts when per90, else as stored
  function pval(p, k, per90) {
    var M = PBY[k], v = p[k];
    if (v == null) return null;
    if (M.kind === "c" && per90) return p.min ? v * 90 / p.min : null;
    return v;
  }
  function pfmt(k, v, per90) {
    if (v == null) return "–";
    var M = PBY[k], dp = M.kind === "c" && per90 ? Math.max(2, M.dp) : M.dp;
    return (+v).toFixed(dp);
  }
  function minsFloor(p) { return S.mins !== "auto" ? +S.mins : p.P ? Math.round(p.P * 90 * 0.4) : 450; }
  function minsLabel() { return S.mins === "auto" ? T("40%+ of their club's minutes", "40%+ מדקות הקבוצה") : T(S.mins + "+ minutes", S.mins + "+ דקות"); }
  function qualifies(p) { return (p.min || 0) >= minsFloor(p); }
  function minsRow() {
    return "<div class='xrow'><span class='xl'>" + T("Minutes", "דקות") + "</span><select data-act='mins'>" +
      [["auto", T("40%+ of club's minutes", "40%+ מדקות הקבוצה")], ["450", "450+"], ["900", "900+"], ["1350", "1,350+"]].map(function (o) {
        return "<option value='" + o[0] + "'" + (String(S.mins) === o[0] ? " selected" : "") + ">" + esc(o[1]) + "</option>";
      }).join("") + "</select></div>";
  }
  function posRow(act, cur) { return segRow(T("Position", "עמדה"), act, ["ALL", "GK", "DEF", "MID", "FWD"].map(function (k) { return [k, T(POS[k][0], POS[k][1])]; }), cur); }
  function playerOpt(p) { return p.n + " · " + p.t + " · " + compName(p.c); }
  function playerList(D) { return "<datalist id='xPlList'>" + D.players.filter(function (p) { return p.min >= 90; }).map(function (p) { return "<option value='" + esc(playerOpt(p)) + "'>"; }).join("") + "</datalist>"; }

  /* ================= PLAYERS: every player, sortable ================= */
  var COLS = { ALL: ["g", "a", "xg", "xa", "sh", "kp", "pvm", "rat"], FWD: ["g", "npg", "xg", "npxg", "sh", "a", "xa", "drb"],
               MID: ["g", "a", "xa", "kp", "prp", "prc", "xt", "pvm"], DEF: ["tkl", "int", "clr", "aer", "prp", "pp", "pvd", "pvm"],
               GK: ["sav", "gkp", "gkc", "gkx", "pas", "pp", "rat"] };
  function renderPlayersTab(D) {
    var on = activeComps(D);
    var base = D.players.filter(function (p) { return on.indexOf(p.c.k) >= 0 && qualifies(p); });
    var pos = POS[S.pos] ? S.pos : "FWD";
    var rows = pos === "ALL" ? base : base.filter(function (p) { return p.grp === pos; });
    var h = controls(D, true, posRow("pos", pos) + minsRow() + segRow(T("Numbers", "מספרים"), "per90", [["1", T("Per 90", "ל־90")], ["0", T("Season totals", "סה״כ עונה")]], S.per90 ? "1" : "0")) + strengthNote(D);
    var cols = COLS[pos];
    var sk = S.tSort && cols.indexOf(S.tSort) >= 0 ? S.tSort : cols[0], M = PBY[sk], sdir = S.tDir || (M.dir === "lo" ? 1 : -1);
    var sorted = rows.slice().sort(function (a, b) {
      var x = pval(a, sk, S.per90), y = pval(b, sk, S.per90);
      if (x == null) return 1; if (y == null) return -1;
      return (x - y) * sdir || (b.min || 0) - (a.min || 0);
    });
    var shown = S.all ? sorted : sorted.slice(0, 50);
    h += head(POS[pos][0], POS[pos][1]) + "<p class='note'>" +
      esc(T(rows.length + " players with " + minsLabel() + ". " + (S.per90 ? "Per 90 minutes, except % and rating. " : "Season totals. ") + "Click a column to sort; ⇄ opens the player in the Player Lab comparison.",
        rows.length + " שחקנים עם " + minsLabel() + ". " + (S.per90 ? "ל־90 דקות, מלבד אחוזים וציון. " : "סה״כ עונה. ") + "לחיצה על עמודה ממיינת; ⇄ פותח את השחקן בהשוואה במעבדת השחקנים.")) + "</p>" +
      "<div class='table-wrap xscroll'><table class='xall lead'><thead><tr><th class='l'>#</th><th class='l stick'>" + T("Player", "שחקן") + "</th><th class='l hide-s'>" + T("Club", "קבוצה") + "</th><th class='l'>" + T("Comp.", "תחרות") +
      "</th><th class='hide-s'>" + T("Pos", "עמדה") + "</th><th>" + T("Mins", "דקות") + "</th>" + cols.map(function (k) {
        return "<th class='srt" + (k === sk ? " on" : "") + "' data-act='tsort' data-v='" + k + "' tabindex='0'>" + esc(pLabel(k)) + (k === sk ? (sdir < 0 ? " ▼" : " ▲") : "") + "</th>";
      }).join("") + "<th></th></tr></thead><tbody>";
    var SV = {}; cols.forEach(function (k) { SV[k] = sortedVals(rows, function (p) { return pval(p, k, S.per90); }); });
    shown.forEach(function (p, i) {
      h += "<tr><td class='rk l'>" + (i + 1) + "</td><td class='l stick'>" + photo(p, "ph") + "<a class='pl' style='--acc:" + esc(p.c.acc) + "' href='" + esc(playerUrl(p)) + "'>" + esc(p.n) + "</a></td>" +
        "<td class='l hide-s'>" + teamLink(D, p.c, p.t) + "</td><td class='l'>" + tag(p.c) + "</td>" +
        "<td class='hide-s'>" + esc(p.pos === "Sub" ? T("Sub", "מחליף") : p.pos) + "</td><td class='num'>" + (p.min || 0).toLocaleString("en-US") + "</td>" + cols.map(function (k) {
          var v = pval(p, k, S.per90);
          return "<td class='num hc" + (k === sk ? " sv" : "") + "'" + heatTop(good(PBY[k].dir, pctOf(SV[k], v))) + ">" + pfmt(k, v, S.per90) + "</td>";
        }).join("") + "<td><button class='xadd' data-act='cmp' data-v='" + esc(p.id) + "' title='" + esc(T("Compare " + p.n, "השוואת " + p.n)) + "' aria-label='" + esc(T("Compare " + p.n, "השוואת " + p.n)) + "'>⇄</button></td></tr>";
    });
    if (!rows.length) h += "<tr><td class='l' colspan='" + (cols.length + 7) + "'><p class='empty'>" + T("No player has enough minutes yet.", "לאף שחקן אין עדיין מספיק דקות.") + "</p></td></tr>";
    h += "</tbody></table></div>" + (sorted.length > 50 ? "<button class='xmore' data-act='all'>" + esc(S.all ? T("Show the top 50", "הצגת 50 הראשונים") : T("Show all " + sorted.length, "הצגת כל " + sorted.length)) + "</button>" : "");
    xv.innerHTML = h;
  }

  /* ================= STANDOUTS ================= */
  var BOARDS = { GK: ["gkp", "sav", "pp", "rat"], DEF: ["pvd", "ti", "aer", "prp"], MID: ["pvm", "xa", "prp", "prc"], FWD: ["npxg", "g", "xa", "drb"] };
  var RADAR = { FWD: ["npg", "npxg", "sh", "xa", "kp", "drb", "xt", "pvm"], MID: ["xa", "kp", "prp", "prc", "pas", "pp", "ti", "pvm"],
                DEF: ["ti", "clr", "aer", "prp", "pp", "pvd", "pvm", "drb"], GK: ["sav", "gkp", "pp", "pas", "rat"], OTH: ["npxg", "xa", "kp", "prp", "prc", "ti", "pvm", "drb"] };
  function board(D, rows, k, title) {
    var M = PBY[k];
    var top = rows.filter(function (p) { return pval(p, k, true) != null; }).sort(function (a, b) {
      var x = pval(a, k, true), y = pval(b, k, true); return M.dir === "lo" ? x - y : y - x;
    }).slice(0, 5);
    return "<div class='xboard'><h3>" + esc(title || pLabel(k)) + "<small>" + esc(M.kind === "r" ? "" : T("per 90", "ל־90")) + "</small></h3><ol>" +
      top.map(function (p) {
        return "<li style='--acc:" + esc(p.c.acc) + "'>" + photo(p, "ph") + "<span class='who'><a class='pl' href='" + esc(playerUrl(p)) + "'>" + esc(p.n) + "</a><span class='club'>" + clubCrest(D, p.c, p.t, 14) + esc(p.t) + " · " + esc(p.c.short) + "</span></span><b>" + pfmt(k, pval(p, k, true), true) + "</b></li>";
      }).join("") + "</ol></div>";
  }
  function soRows(D) {
    var on = activeComps(D), pos = POS[S.soPos] ? S.soPos : "FWD";
    return D.players.filter(function (p) { return on.indexOf(p.c.k) >= 0 && qualifies(p) && (pos === "ALL" || p.grp === pos); });
  }
  function statOpts(cur, pos) {
    return PS.filter(function (p) { return pos === "GK" || ["sav", "gkp", "gkc", "gkx"].indexOf(p[0]) < 0 || pos === "ALL"; }).map(function (p) {
      return "<option value='" + p[0] + "'" + (p[0] === cur ? " selected" : "") + ">" + esc(T(p[1], p[2])) + "</option>";
    }).join("");
  }
  function renderStandouts(D) {
    var pos = POS[S.soPos] ? S.soPos : "FWD", rows = soRows(D);
    if (!PBY[S.soStat]) S.soStat = "npxg";
    var k = S.soStat, M = PBY[k];
    var vals = rows.map(function (p) { return pval(p, k, true); }).filter(function (v) { return v != null; });
    var mean = vals.reduce(function (a, b) { return a + b; }, 0) / (vals.length || 1);
    var sd = Math.sqrt(vals.reduce(function (a, b) { return a + (b - mean) * (b - mean); }, 0) / (vals.length || 1)) || 0;
    var spot = S.spot && D.player[S.spot] ? D.player[S.spot] : null;
    var h = controls(D, true, posRow("sopos", pos) + minsRow() +
      "<div class='xrow'><span class='xl'>" + T("Stat", "מדד") + "</span><select data-act='sostat'>" + statOpts(k, pos) + "</select></div>" +
      "<div class='xrow'><span class='xl'>" + T("Spotlight", "זרקור") + "</span><input id='xSpot' list='xPlList' autocomplete='off' value='" + esc(spot ? playerOpt(spot) : "") + "' placeholder='" + esc(T("Find a player…", "חפשו שחקן…")) + "'>" +
      (spot ? "<button class='xadd' data-act='nospot' aria-label='" + esc(T("Clear", "ניקוי")) + "'>×</button>" : "") + "</div>") + playerList(D) +
      strengthNote(D, T("Per 90 minutes; " + minsLabel() + ".", "ל־90 דקות; " + minsLabel() + "."));
    // 1 · distribution
    h += "<section class='xblock'>" + head("Distribution", "התפלגות") + "<p class='note'>" + esc(T(pLabel(k) + (M.kind === "r" ? "" : " per 90") + " across " + rows.length + " " + POS[pos][2] +
      ". Each dot is a player, coloured by competition; the big dots are 2+ standard deviations above the average.",
      pLabel(k) + (M.kind === "r" ? "" : " ל־90") + " בין " + rows.length + " " + POS[pos][3] + ". כל נקודה היא שחקן, בצבע התחרות שלו; הנקודות הגדולות גבוהות מהממוצע ב־2 סטיות תקן ומעלה.")) + "</p>" +
      "<div id='xDist' class='xmap'></div>" + compKey(D) + "</section>";
    // 2 · biggest anomalies
    var an = rows.map(function (p) { var v = pval(p, k, true); return { p: p, v: v, z: sd && v != null ? (M.dir === "lo" ? mean - v : v - mean) / sd : 0 }; })
      .filter(function (x) { return x.v != null; }).sort(function (a, b) { return b.z - a.z; }).slice(0, 10);
    var zmax = an.length ? Math.max(1, an[0].z) : 1;
    h += "<section class='xblock'>" + head("Biggest anomalies", "החריגים הגדולים") + "<p class='note'>" + esc(T("How far above the average each player is, in standard deviations (σ).", "כמה גבוה מהממוצע כל שחקן, בסטיות תקן (σ).")) + "</p><ol class='xanom'>" +
      an.map(function (x, i) {
        return "<li style='--acc:" + esc(x.p.c.acc) + "'><span class='rk'>" + (i + 1) + "</span>" + photo(x.p, "ph") + "<span class='who'><a class='pl' href='" + esc(playerUrl(x.p)) + "'>" + esc(x.p.n) + "</a><span class='club'>" + clubCrest(D, x.p.c, x.p.t, 14) + esc(x.p.t) + " · " + esc(compName(x.p.c)) + "</span></span>" +
          "<span class='zb'><i style='width:" + Math.max(2, Math.round(Math.max(0, x.z) / zmax * 100)) + "%;background:" + chartCol(x.p.c) + "'></i></span><b>" + pfmt(k, x.v, true) + "</b><em>" + (x.z >= 0 ? "+" : "") + x.z.toFixed(1) + "σ</em></li>";
      }).join("") + "</ol></section>";
    // 3 · two-stat scatter
    if (!PBY[S.sx]) S.sx = "npxg"; if (!PBY[S.sy]) S.sy = "xa";
    h += "<section class='xblock'>" + head("Two-stat scatter", "פיזור של שני מדדים") + "<div class='xrow xsel'><label>" + T("Across", "ציר אופקי") + " <select data-act='sx'>" + statOpts(S.sx, pos) + "</select></label><label>" + T("Up", "ציר אנכי") +
      " <select data-act='sy'>" + statOpts(S.sy, pos) + "</select></label></div><p class='note'>" + esc(T("Per 90. The dashed lines are the averages; the players furthest up and right are named.", "ל־90. הקווים המקווקווים הם הממוצעים; השחקנים הרחוקים ביותר למעלה ולימין מסומנים בשם.")) + "</p>" +
      "<div id='xSc' class='xmap'></div>" + compKey(D) + "</section>";
    // 4 · radar
    var rp = spot || (an[0] && an[0].p);
    h += "<section class='xblock'>" + head("Player radar", "רדאר שחקן") + (rp ? "<p class='note'>" + esc(T(rp.n + " (" + rp.t + ", " + compName(rp.c) + "): percentile among " + (POS[rp.grp] ? POS[rp.grp][2] : "outfield players") + " of the competitions ticked above. The dashed ring is the middle (50%). Pick a player in Spotlight to change it.",
      rp.n + " (" + rp.t + ", " + compName(rp.c) + "): אחוזון בין " + (POS[rp.grp] ? POS[rp.grp][3] : "שחקני שדה") + " של התחרויות המסומנות. הטבעת המקווקוות היא האמצע (50%). בחרו שחקן בזרקור כדי להחליף.")) + "</p><div id='xRadar' class='xradar'></div>" : "<p class='empty'>" + T("Pick a player.", "בחרו שחקן.") + "</p>") + "</section>";
    // 5 · leaderboards
    h += "<section class='xblock'>" + head("Leaderboards", "טבלאות מובילים") + "<div class='xboards'>" +
      (pos === "ALL" ? ["GK", "DEF", "MID", "FWD"].map(function (g) { return board(D, rows.filter(function (p) { return p.grp === g; }), BOARDS[g][0], T(POS[g][0], POS[g][1]) + " · " + pLabel(BOARDS[g][0])); }).join("")
        : BOARDS[pos].map(function (b) { return board(D, rows, b); }).join("")) + "</div></section>";
    xv.innerHTML = h;
    drawDist(rows, k, mean, sd, spot);
    drawScatter(rows, S.sx, S.sy, spot);
    if (rp) drawRadar(D, rp);
  }
  function compKey(D) {
    var on = activeComps(D);
    return "<div class='xkey'>" + D.comps.filter(function (c) { return on.indexOf(c.k) >= 0; }).map(function (c) { return "<span><i style='background:" + chartCol(c) + "'></i>" + esc(compName(c)) + "</span>"; }).join("") + "</div>";
  }
  function drawDist(rows, k, mean, sd, spot) {
    var box = document.getElementById("xDist"); if (!box) return;
    var pts = rows.map(function (p) { return { p: p, v: pval(p, k, true) }; }).filter(function (x) { return x.v != null; });
    if (pts.length < 5) { box.innerHTML = "<p class='empty'>" + T("Too few players.", "מעט מדי שחקנים.") + "</p>"; return; }
    var C = inkCols(), W = Math.max(300, Math.min(1100, box.clientWidth || 800)), H = W < 560 ? 260 : 340, pl = 14, pr = 14, pt = 26, pb = 34;
    var lo = Math.min.apply(null, pts.map(function (x) { return x.v; })), hi = Math.max.apply(null, pts.map(function (x) { return x.v; })), sp = (hi - lo) || 1;
    var x0 = lo - sp * 0.04, x1 = hi + sp * 0.06, pw = W - pl - pr, ph = H - pt - pb, base = pt + ph;
    var sx = function (v) { return pl + (v - x0) / (x1 - x0) * pw; };
    var bw = 1.06 * (sd || sp * 0.1) * Math.pow(pts.length, -0.2), G = 120, dens = [], mx = 0;
    for (var i = 0; i <= G; i++) { var x = x0 + (x1 - x0) * i / G, d = 0; pts.forEach(function (q) { var z = (x - q.v) / bw; d += Math.exp(-0.5 * z * z); }); dens.push(d); if (d > mx) mx = d; }
    var dAt = function (v) { var t = (v - x0) / (x1 - x0) * G, i = Math.max(0, Math.min(G - 1, Math.floor(t))); return (dens[i] + (dens[i + 1] - dens[i]) * (t - i)) / mx; };
    var s = ["<svg viewBox='0 0 " + W + " " + H + "' width='100%' role='img' aria-label='" + esc(pLabel(k)) + "'>"];
    var area = "M" + sx(x0).toFixed(1) + " " + base;
    for (i = 0; i <= G; i++) area += " L" + sx(x0 + (x1 - x0) * i / G).toFixed(1) + " " + (base - dens[i] / mx * ph).toFixed(1);
    s.push("<path d='" + area + " L" + sx(x1).toFixed(1) + " " + base + " Z' fill='" + (day() ? "rgba(31,95,174,.08)" : "rgba(159,208,255,.08)") + "' stroke='" + C.ink + "' stroke-opacity='.5'/>");
    niceTicks(x0, x1).forEach(function (t) { s.push("<text x='" + sx(t).toFixed(1) + "' y='" + (base + 16) + "' fill='" + C.ink + "' font-size='11' text-anchor='middle'>" + t + "</text>"); });
    s.push("<line x1='" + pl + "' x2='" + (W - pr) + "' y1='" + base + "' y2='" + base + "' stroke='" + C.grid + "'/>");
    s.push("<line x1='" + sx(mean).toFixed(1) + "' x2='" + sx(mean).toFixed(1) + "' y1='" + pt + "' y2='" + base + "' stroke='" + C.ink + "' stroke-dasharray='4 4'/>");
    s.push("<text x='" + sx(mean).toFixed(1) + "' y='" + (pt - 8) + "' fill='" + C.ink + "' font-size='11' text-anchor='middle'>" + esc(T("average ", "ממוצע ")) + pfmt(k, mean, true) + "</text>");
    var M = PBY[k], lab = [];
    pts.sort(function (a, b) { return (spot && a.p === spot ? 1 : 0) - (spot && b.p === spot ? 1 : 0); }).forEach(function (q) {
      var z = sd ? (M.dir === "lo" ? mean - q.v : q.v - mean) / sd : 0, big = z >= 2, me = spot && q.p === spot;
      var y = base - 4 - hashN(q.p.id) * Math.max(6, dAt(q.v) * ph - 8);
      s.push("<circle cx='" + sx(q.v).toFixed(1) + "' cy='" + y.toFixed(1) + "' r='" + (me ? 6.5 : big ? 4.2 : 2.6) + "' fill='" + chartCol(q.p.c) + "' fill-opacity='" + (me || big ? 1 : 0.6) + "'" +
        (me || big ? " stroke='" + (me ? C.txt : C.bg) + "' stroke-width='" + (me ? 2 : 1) + "'" : "") + "><title>" + esc(q.p.n + " · " + q.p.t + " (" + compName(q.p.c) + ") — " + pfmt(k, q.v, true) + " (" + (z >= 0 ? "+" : "") + z.toFixed(1) + "σ)") + "</title></circle>");
      if (me) lab.push({ x: sx(q.v), y: y, t: q.p.n, me: 1 });
    });
    pts.slice().sort(function (a, b) { return M.dir === "lo" ? a.v - b.v : b.v - a.v; }).slice(0, 5).forEach(function (q) {
      var z = sd ? Math.abs(q.v - mean) / sd : 0;
      if (z >= 1.5 && !(spot && q.p === spot)) lab.push({ x: sx(q.v), y: base - dAt(q.v) * ph - 6, t: q.p.n });
    });
    lab.sort(function (a, b) { return a.x - b.x; });
    var lastX = -999, tier = 0;
    lab.forEach(function (L) {
      tier = L.x - lastX < 90 ? tier + 1 : 0; lastX = L.x;
      var ly = Math.max(pt + 8, Math.min(L.y, base - 30) - 10 - tier * 14), lx = Math.max(pl + 30, Math.min(W - pr - 30, L.x));
      s.push("<text x='" + lx.toFixed(1) + "' y='" + ly.toFixed(1) + "' fill='" + C.txt + "' font-size='11.5' font-weight='" + (L.me ? 800 : 600) + "' text-anchor='middle' paint-order='stroke' stroke='" + C.bg + "' stroke-width='3'>" + esc(L.t) + "</text>");
    });
    box.innerHTML = s.join("") + "</svg>";
  }
  function drawScatter(rows, kx, ky, spot) {
    var box = document.getElementById("xSc"); if (!box) return;
    var pts = rows.map(function (p) { return { p: p, x: pval(p, kx, true), y: pval(p, ky, true) }; }).filter(function (q) { return q.x != null && q.y != null; });
    if (pts.length < 5) { box.innerHTML = "<p class='empty'>" + T("Too few players.", "מעט מדי שחקנים.") + "</p>"; return; }
    var C = inkCols(), W = Math.max(300, Math.min(1100, box.clientWidth || 800)), H = Math.round(Math.min(560, Math.max(300, W * 0.58))), small = W < 560;
    var pad = { l: small ? 38 : 50, r: 14, t: 14, b: small ? 38 : 44 }, pw = W - pad.l - pad.r, ph = H - pad.t - pad.b;
    function ext(f) { var v = pts.map(f), lo = Math.min.apply(null, v), hi = Math.max.apply(null, v), sp = (hi - lo) || 1; return [lo - sp * 0.05, hi + sp * 0.07]; }
    var ex = ext(function (q) { return q.x; }), ey = ext(function (q) { return q.y; });
    var rx = PBY[kx].dir === "lo", ry = PBY[ky].dir === "lo";
    var X = function (v) { var t = (v - ex[0]) / (ex[1] - ex[0]); return pad.l + (rx ? 1 - t : t) * pw; };
    var Y = function (v) { var t = (v - ey[0]) / (ey[1] - ey[0]); return pad.t + (ry ? t : 1 - t) * ph; };
    var s = ["<svg viewBox='0 0 " + W + " " + H + "' width='100%' role='img' aria-label='" + esc(pLabel(kx) + " / " + pLabel(ky)) + "'>"];
    niceTicks(ex[0], ex[1]).forEach(function (v) { s.push("<line x1='" + X(v) + "' x2='" + X(v) + "' y1='" + pad.t + "' y2='" + (pad.t + ph) + "' stroke='" + C.grid + "'/><text x='" + X(v) + "' y='" + (pad.t + ph + 15) + "' fill='" + C.ink + "' font-size='11' text-anchor='middle'>" + v + "</text>"); });
    niceTicks(ey[0], ey[1]).forEach(function (v) { s.push("<line x1='" + pad.l + "' x2='" + (pad.l + pw) + "' y1='" + Y(v) + "' y2='" + Y(v) + "' stroke='" + C.grid + "'/><text x='" + (pad.l - 6) + "' y='" + (Y(v) + 4) + "' fill='" + C.ink + "' font-size='11' text-anchor='end'>" + v + "</text>"); });
    var mx = pts.reduce(function (a, q) { return a + q.x; }, 0) / pts.length, my = pts.reduce(function (a, q) { return a + q.y; }, 0) / pts.length;
    var sdx = Math.sqrt(pts.reduce(function (a, q) { return a + (q.x - mx) * (q.x - mx); }, 0) / pts.length) || 1, sdy = Math.sqrt(pts.reduce(function (a, q) { return a + (q.y - my) * (q.y - my); }, 0) / pts.length) || 1;
    s.push("<line x1='" + X(mx) + "' x2='" + X(mx) + "' y1='" + pad.t + "' y2='" + (pad.t + ph) + "' stroke='" + C.ink + "' stroke-dasharray='4 4'/><line x1='" + pad.l + "' x2='" + (pad.l + pw) + "' y1='" + Y(my) + "' y2='" + Y(my) + "' stroke='" + C.ink + "' stroke-dasharray='4 4'/>");
    s.push("<text x='" + (pad.l + pw) + "' y='" + (H - 4) + "' fill='" + C.txt + "' font-size='12' font-weight='700' text-anchor='end'>" + esc(pLabel(kx) + (rx ? T(" (fewer →)", " (פחות ←)") : " →")) + "</text>");
    s.push("<text transform='translate(12," + pad.t + ") rotate(-90)' fill='" + C.txt + "' font-size='12' font-weight='700' text-anchor='end'>" + esc(pLabel(ky) + (ry ? T(" (fewer ↑)", " (פחות ↑)") : " ↑")) + "</text>");
    var score = function (q) { return (rx ? mx - q.x : q.x - mx) / sdx + (ry ? my - q.y : q.y - my) / sdy; };
    var named = {}; pts.slice().sort(function (a, b) { return score(b) - score(a); }).slice(0, small ? 4 : 7).forEach(function (q) { named[q.p.id] = 1; });
    if (spot) named[spot.id] = 2;
    pts.sort(function (a, b) { return (named[a.p.id] || 0) - (named[b.p.id] || 0); }).forEach(function (q) {
      var me = named[q.p.id] === 2;
      s.push("<circle cx='" + X(q.x).toFixed(1) + "' cy='" + Y(q.y).toFixed(1) + "' r='" + (me ? 7 : named[q.p.id] ? 4.6 : small ? 3 : 3.6) + "' fill='" + chartCol(q.p.c) + "' fill-opacity='" + (named[q.p.id] ? 1 : 0.6) + "' stroke='" + (me ? C.txt : C.bg) + "' stroke-width='" + (me ? 2 : 0.7) + "'><title>" +
        esc(q.p.n + " · " + q.p.t + " (" + compName(q.p.c) + ") · " + pLabel(kx) + " " + pfmt(kx, q.x, true) + " · " + pLabel(ky) + " " + pfmt(ky, q.y, true)) + "</title></circle>");
      if (named[q.p.id]) {
        var left = X(q.x) > pad.l + pw * 0.75;
        s.push("<text x='" + (X(q.x) + (left ? -9 : 9)).toFixed(1) + "' y='" + (Y(q.y) + 4).toFixed(1) + "' fill='" + C.txt + "' font-size='11.5' font-weight='" + (me ? 800 : 600) + "' text-anchor='" + (left ? "end" : "start") + "' paint-order='stroke' stroke='" + C.bg + "' stroke-width='3'>" + esc(q.p.n) + "</text>");
      }
    });
    box.innerHTML = s.join("") + "</svg>";
  }
  function drawRadar(D, p) {
    var box = document.getElementById("xRadar"); if (!box) return;
    var on = activeComps(D), keys = RADAR[p.grp] || RADAR.OTH;
    var pool = D.players.filter(function (q) { return on.indexOf(q.c.k) >= 0 && qualifies(q) && (p.grp === "OTH" ? q.grp !== "GK" : q.grp === p.grp); });
    var C = inkCols(), R = 118, cx = 290, cy = 165, n = keys.length, s = ["<svg viewBox='0 0 580 330' width='100%' style='max-width:680px' role='img' aria-label='" + esc(p.n) + "'>"];
    [0.25, 0.5, 0.75, 1].forEach(function (f) {
      s.push("<polygon points='" + keys.map(function (k, i) { var a = -Math.PI / 2 + i * 2 * Math.PI / n; return (cx + Math.cos(a) * R * f).toFixed(1) + "," + (cy + Math.sin(a) * R * f).toFixed(1); }).join(" ") +
        "' fill='none' stroke='" + (f === 0.5 ? C.ink : C.grid) + "'" + (f === 0.5 ? " stroke-dasharray='4 4'" : "") + "/>");
    });
    var gs = keys.map(function (k) { return good(PBY[k].dir, pctOf(sortedVals(pool, function (q) { return pval(q, k, true); }), pval(p, k, true))); });
    var col = chartCol(p.c);
    s.push("<polygon points='" + gs.map(function (g, i) { var a = -Math.PI / 2 + i * 2 * Math.PI / n, r = R * Math.max(0.03, g || 0); return (cx + Math.cos(a) * r).toFixed(1) + "," + (cy + Math.sin(a) * r).toFixed(1); }).join(" ") +
      "' fill='" + col + "' fill-opacity='.3' stroke='" + col + "' stroke-width='2'/>");
    keys.forEach(function (k, i) {
      var a = -Math.PI / 2 + i * 2 * Math.PI / n, lx = cx + Math.cos(a) * (R + 16), ly = cy + Math.sin(a) * (R + 16), g = gs[i];
      var anc = Math.abs(Math.cos(a)) < 0.2 ? "middle" : Math.cos(a) > 0 ? "start" : "end";
      s.push("<text x='" + lx.toFixed(1) + "' y='" + (ly + 4).toFixed(1) + "' fill='" + C.txt + "' font-size='11' text-anchor='" + anc + "'>" + esc(pLabel(k)) + " <tspan font-weight='800'>" + (g == null ? "–" : Math.round(g * 100)) + "</tspan></text>");
    });
    box.innerHTML = s.join("") + "</svg>";
  }

  /* ================= TEAMS ================= */
  function renderTeams(D) {
    var on = activeComps(D, true);
    var h = controls(D, true) + "<p class='note'>" + esc(T("Every club, by competition. xGD = expected goal difference per game. + adds the club to the Team Lab comparison.",
      "כל הקבוצות, לפי תחרות. הפרש xG = הפרש השערים הצפויים למשחק. + מוסיף את הקבוצה להשוואה במעבדת הקבוצות.")) + "</p>";
    D.comps.filter(function (c) { return on.indexOf(c.k) >= 0; }).forEach(function (c) {
      var rows = D.clubs.filter(function (x) { return x.c === c; }).sort(function (a, b) { return (a.r || 99) - (b.r || 99); });
      h += "<section class='xblock' style='--acc:" + esc(c.acc) + "'>" + head(c.n, c.he) + "<div class='xteams'>" + rows.map(function (r) {
        var x = r.m.xgd, inPick = (S.pick || []).indexOf(r.id) >= 0;
        return "<div class='xteam' style='--acc:" + esc(c.acc) + "'><a href='" + esc(teamUrl(c, r.t)) + "'>" + crestImg(c, r.t, r.crest, 40) + "<b>" + esc(r.t) + "</b></a>" +
          "<span class='xt-r'>" + (r.r ? esc(T("#" + r.r, "מקום " + r.r)) + " · " : "") + r.Pts + T(" pts", " נק׳") + " · " + (r.m.ppg || 0).toFixed(2) + T(" / game", " למשחק") + "</span>" +
          "<span class='xt-x " + (x > 0 ? "pos" : x < 0 ? "neg" : "") + "'>xGD " + (x == null ? "–" : (x > 0 ? "+" : "") + x.toFixed(2)) + "</span>" + formHtml(r.form) +
          "<button class='xadd' data-act='add' data-v='" + esc(r.id) + "'" + (inPick || (S.pick || []).length >= 4 ? " disabled" : "") + " title='" + esc(T("Add to the Team Lab comparison", "הוספה להשוואה במעבדת הקבוצות")) + "'>" + (inPick ? "✓" : "+") + "</button></div>";
      }).join("") + "</div></section>";
    });
    xv.innerHTML = h;
  }

  /* ================= TEAM LAB (clubs compared) ================= */
  function defaultPick(D) {
    var p = (S.pick || []).filter(function (id) { return D.club[id]; });
    if (p.length || S.pickEmpty) return p;   // emptied by hand: stays empty until a club is added
    var out = [];
    D.comps.filter(function (c) { return !c.cup; }).slice(0, 2).forEach(function (c) {
      var top = D.clubs.filter(function (x) { return x.c === c && x.r === 1; })[0];
      if (top) out.push(top.id);
    });
    return out;
  }
  function renderClubs(D) {
    var pool = clubPool(D), keys = clubKeys(D);
    var SV = {}; keys.forEach(function (k) { SV[k] = sortedVals(pool, function (c) { return c.m[k]; }); });
    var pick = S.pick = defaultPick(D);
    var h = controls(D, true) + strengthNote(D, T("Every number is per game in the club's own competition.", "כל מספר הוא למשחק, בתחרות של הקבוצה."));
    var picked = pick.map(function (id) { return D.club[id]; });
    h += "<section class='xblock'>" + head("Side by side", "זו לצד זו") +
      "<p class='note'>" + esc(T("Up to four clubs from any competition. The bar is where the club ranks among the " + pool.length + " clubs of the competitions ticked above (full = best).",
        "עד ארבע קבוצות מכל תחרות. הפס מראה את מקום הקבוצה בין " + pool.length + " הקבוצות של התחרויות המסומנות למעלה (מלא = הטובה ביותר).")) + "</p>" +
      "<div class='xpick'><input id='xClubIn' list='xClubList' autocomplete='off' placeholder='" + esc(T("Add a club…", "הוסיפו קבוצה…")) + "'" + (pick.length >= 4 ? " disabled" : "") + ">" +
      "<datalist id='xClubList'>" + D.clubs.map(function (c) { return "<option value='" + esc(c.t + " · " + compName(c.c)) + "'>"; }).join("") + "</datalist></div>";
    if (picked.length) {
      h += "<div class='table-wrap'><table class='xside' style='--n:" + picked.length + "'><thead><tr><th class='l'></th>" + picked.map(function (c) {
        return "<th class='xc'><div class='xch'>" + crestImg(c.c, c.t, c.crest, 34) + "<a href='" + esc(teamUrl(c.c, c.t)) + "'>" + esc(c.t) + "</a>" + tag(c.c) +
          "<span class='xsub'>" + (c.r ? esc(T(c.r + " of " + c.c.n0, "מקום " + c.r + " מתוך " + c.c.n0)) + " · " : "") + c.P + T(" games", " משחקים") + "</span>" +
          "<button class='xrm' data-act='rm' data-v='" + esc(c.id) + "' aria-label='" + esc(T("Remove " + c.t, "הסרת " + c.t)) + "'>×</button></div></th>";
      }).join("") + "</tr></thead><tbody>";
      var lastG = null;
      keys.forEach(function (k) {
        var M = CBY[k];
        if (!M) return;
        if (M.g !== lastG) { lastG = M.g; h += "<tr class='xg'><th class='l' colspan='" + (picked.length + 1) + "'>" + esc(T(CG[M.g][0], CG[M.g][1])) + "</th></tr>"; }
        var gs = picked.map(function (c) { return good(M.dir, pctOf(SV[k], c.m[k])); });
        var best = M.dir === "n" || picked.length < 2 ? -1 : gs.indexOf(Math.max.apply(null, gs.map(function (g) { return g == null ? -1 : g; })));
        h += "<tr><td class='l xmet'><b>" + esc(cLabel(k)) + "</b><small>" + esc(cUnit(k)) + "</small></td>" + picked.map(function (c, i) {
          var g = gs[i];
          return "<td class='xv1" + (i === best ? " best" : "") + "'><span class='xn'>" + cFmt(k, c.m[k]) + "</span>" +
            (g == null ? "" : "<span class='pb" + (M.dir === "n" ? " n" : "") + "' title='" + esc(T("Better than " + Math.round(g * 100) + "% of the clubs", "טובה מ־" + Math.round(g * 100) + "% מהקבוצות")) + "'><i style='width:" + Math.max(2, Math.round(g * 100)) + "%'></i></span>") + "</td>";
        }).join("") + "</tr>";
      });
      h += "</tbody></table></div>";
    } else h += "<p class='empty'>" + T("Pick a club above.", "בחרו קבוצה למעלה.") + "</p>";
    h += "</section>";
    var gk = keys.filter(function (k) { return CBY[k] && CBY[k].g === S.grp; });
    if (!gk.length) { S.grp = "att"; gk = keys.filter(function (k) { return CBY[k] && CBY[k].g === "att"; }); }
    var sk = S.sortK && CBY[S.sortK] && keys.indexOf(S.sortK) >= 0 ? S.sortK : "ppg", sdir = S.sortDir || (CBY[sk].dir === "lo" ? 1 : -1);
    var rows = pool.slice().sort(function (a, b) {
      var x = a.m[sk], y = b.m[sk];
      if (x == null) return 1; if (y == null) return -1;
      return (x - y) * sdir || (b.m.ppg || 0) - (a.m.ppg || 0);
    });
    h += "<section class='xblock'>" + head("Every club", "כל הקבוצות", "<div class='seg' data-act='grp'>" +
      ["att", "def", "press", "style"].map(function (g) { return '<button role="tab" aria-selected="' + (g === S.grp) + '" data-v="' + g + '"><span>' + esc(T(CG[g][0], CG[g][1])) + "</span></button>"; }).join("") + "</div>") +
      "<p class='note'>" + esc(T(pool.length + " clubs. Per game; colour = rank among them (green best, red worst; blue = style, neither good nor bad). Click a column to sort.",
        pool.length + " קבוצות. למשחק; הצבע = הדירוג ביניהן (ירוק הכי טוב, אדום הכי חלש; כחול = סגנון, לא טוב ולא רע). לחיצה על עמודה ממיינת.")) + "</p>" +
      "<div class='table-wrap xscroll'><table class='xall'><thead><tr><th class='l'>#</th><th class='l stick'>" + T("Club", "קבוצה") + "</th><th class='l'>" + T("Comp.", "תחרות") +
      "</th><th>" + T("P", "מש׳") + "</th>" + ["ppg"].concat(gk).map(function (k) {
        return "<th class='srt" + (k === sk ? " on" : "") + "' data-act='sort' data-v='" + k + "' tabindex='0' title='" + esc(cLabel(k) + " · " + cUnit(k)) + "'>" + esc(cLabel(k)) + (k === sk ? (sdir < 0 ? " ▼" : " ▲") : "") + "</th>";
      }).join("") + "<th></th></tr></thead><tbody>";
    rows.forEach(function (c, i) {
      var on = pick.indexOf(c.id) >= 0;
      h += "<tr" + (on ? " class='on'" : "") + "><td class='rk l'>" + (i + 1) + "</td><td class='l stick'>" + teamLink(D, c.c, c.t) + "</td><td class='l'>" + tag(c.c) +
        "</td><td class='num'>" + c.P + "</td>" + ["ppg"].concat(gk).map(function (k) {
          return "<td class='num hc'" + heat(good(CBY[k].dir, pctOf(SV[k], c.m[k])), CBY[k].dir) + ">" + cFmt(k, c.m[k]) + "</td>";
        }).join("") + "<td><button class='xadd' data-act='add' data-v='" + esc(c.id) + "'" + (on || pick.length >= 4 ? " disabled" : "") + " title='" + esc(T("Add to side by side", "הוספה להשוואה")) + "'>" + (on ? "✓" : "+") + "</button></td></tr>";
    });
    h += "</tbody></table></div></section>";
    var opt = function (cur) {
      return keys.filter(function (k) { return k !== "ppg" && CBY[k]; }).map(function (k) { return "<option value='" + k + "'" + (k === cur ? " selected" : "") + ">" + esc(cLabel(k)) + "</option>"; }).join("");
    };
    h += "<section class='xblock'>" + head("Style map", "מפת סגנון") +
      "<p class='note'>" + esc(T("Each dot is a club, coloured by competition. Axes are turned so better is always up and right; the dashed lines are the average of these clubs. The clubs side by side are named.",
        "כל נקודה היא קבוצה, בצבע התחרות שלה. הצירים מסודרים כך שטוב יותר הוא תמיד למעלה ולימין; הקווים המקווקווים הם הממוצע של הקבוצות. הקבוצות שבהשוואה מסומנות בשם.")) + "</p>" +
      "<div class='xrow xsel'><label>" + T("Across", "ציר אופקי") + " <select data-act='mx'>" + opt(S.mx) + "</select></label><label>" + T("Up", "ציר אנכי") + " <select data-act='my'>" + opt(S.my) + "</select></label></div>" +
      "<div id='xMap' class='xmap'></div>" + compKey(D) + "</section>";
    xv.innerHTML = h;
    drawMap(pool);
  }
  // clubs on two axes, dots by competition; pts: clubs, kx/ky: metric keys (or functions for the xG tab)
  // a click (or a tap) on a dot writes the club's name next to it and its numbers under the chart; another click takes it off
  var PINS = {};
  function clubScatter(box, pts, ax, ay, auto, diag) {
    var pins = PINS[box.id] = PINS[box.id] || {}, named = {}, at = [], labs = [];
    Object.keys(auto).concat(Object.keys(pins)).forEach(function (id) { named[id] = 1; });
    var C = inkCols(), W = Math.max(300, Math.min(1100, box.clientWidth || 800)), H = Math.round(Math.min(560, Math.max(320, W * 0.6))), small = W < 560;
    var pad = { l: small ? 38 : 50, r: 14, t: 14, b: small ? 40 : 46 }, pw = W - pad.l - pad.r, ph = H - pad.t - pad.b;
    pts = pts.filter(function (c) { return ax.f(c) != null && ay.f(c) != null; });
    if (pts.length < 3) { box.innerHTML = "<p class='empty'>" + T("Not enough clubs with these numbers.", "אין מספיק קבוצות עם הנתונים האלה.") + "</p>"; return; }
    function ext(f) { var v = pts.map(f), lo = Math.min.apply(null, v), hi = Math.max.apply(null, v), sp = (hi - lo) || 1; return [lo - sp * 0.06, hi + sp * 0.06]; }
    var ex = ext(ax.f), ey = ext(ay.f);
    if (diag) { var lo = Math.min(ex[0], ey[0]), hi = Math.max(ex[1], ey[1]); ex = [lo, hi]; ey = [lo, hi]; }
    var X = function (v) { var t = (v - ex[0]) / (ex[1] - ex[0]); return pad.l + (ax.rev ? 1 - t : t) * pw; };
    var Y = function (v) { var t = (v - ey[0]) / (ey[1] - ey[0]); return pad.t + (ay.rev ? t : 1 - t) * ph; };
    var s = ["<svg viewBox='0 0 " + W + " " + H + "' width='100%' role='img' aria-label='" + esc(ax.label + " / " + ay.label) + "'>"];
    niceTicks(ex[0], ex[1]).forEach(function (v) { s.push("<line x1='" + X(v) + "' x2='" + X(v) + "' y1='" + pad.t + "' y2='" + (pad.t + ph) + "' stroke='" + C.grid + "'/><text x='" + X(v) + "' y='" + (pad.t + ph + 15) + "' fill='" + C.ink + "' font-size='11' text-anchor='middle'>" + v + "</text>"); });
    niceTicks(ey[0], ey[1]).forEach(function (v) { s.push("<line x1='" + pad.l + "' x2='" + (pad.l + pw) + "' y1='" + Y(v) + "' y2='" + Y(v) + "' stroke='" + C.grid + "'/><text x='" + (pad.l - 6) + "' y='" + (Y(v) + 4) + "' fill='" + C.ink + "' font-size='11' text-anchor='end'>" + v + "</text>"); });
    if (diag) s.push("<line x1='" + X(ex[0]) + "' y1='" + Y(ex[0]) + "' x2='" + X(ex[1]) + "' y2='" + Y(ex[1]) + "' stroke='" + C.ink + "' stroke-dasharray='4 4'/>");
    else {
      var mx = pts.reduce(function (a, c) { return a + ax.f(c); }, 0) / pts.length, my = pts.reduce(function (a, c) { return a + ay.f(c); }, 0) / pts.length;
      s.push("<line x1='" + X(mx) + "' x2='" + X(mx) + "' y1='" + pad.t + "' y2='" + (pad.t + ph) + "' stroke='" + C.ink + "' stroke-dasharray='4 4'/><line x1='" + pad.l + "' x2='" + (pad.l + pw) + "' y1='" + Y(my) + "' y2='" + Y(my) + "' stroke='" + C.ink + "' stroke-dasharray='4 4'/>");
    }
    s.push("<text x='" + (pad.l + pw) + "' y='" + (H - 6) + "' fill='" + C.txt + "' font-size='12' font-weight='700' text-anchor='end'>" + esc(ax.label + (ax.rev ? T(" (fewer →)", " (פחות ←)") : " →")) + "</text>");
    s.push("<text transform='translate(12," + pad.t + ") rotate(-90)' fill='" + C.txt + "' font-size='12' font-weight='700' text-anchor='end'>" + esc(ay.label + (ay.rev ? T(" (fewer ↑)", " (פחות ↑)") : " ↑")) + "</text>");
    pts.slice().sort(function (a, b) { return (named[a.id] ? 1 : 0) - (named[b.id] ? 1 : 0); }).forEach(function (c) {
      var x = X(ax.f(c)), y = Y(ay.f(c)), on = named[c.id];
      at.push({ c: c, x: x, y: y });
      s.push("<circle class='xdot' cx='" + x.toFixed(1) + "' cy='" + y.toFixed(1) + "' r='" + (on ? 7 : small ? 4 : 5) + "' fill='" + chartCol(c.c) + "' fill-opacity='" + (on ? 1 : 0.75) + "' stroke='" + (on ? C.txt : C.bg) + "' stroke-width='" + (on ? 2 : 1) + "'><title>" +
        esc(c.t + " (" + compName(c.c) + ") · " + ax.label + " " + ax.fmt(ax.f(c)) + " · " + ay.label + " " + ay.fmt(ay.f(c))) + "</title></circle>");
      if (on) {
        var left = x > pad.l + pw * 0.75, w = c.t.length * 7 + 6;
        labs.push({ t: c.t, x: x + (left ? -11 : 11), y: y + 4, left: left, a: left ? x - 11 - w : x + 11, b: left ? x - 11 : x + 11 + w });
      }
    });
    // two names on the same spot: the lower one moves down until it can be read
    labs.sort(function (a, b) { return a.y - b.y; }).forEach(function (l, i) {
      for (var j = 0; j < i; j++) { var o = labs[j]; if (l.a < o.b && o.a < l.b && l.y - o.y < 14) l.y = o.y + 14; }
      s.push("<text x='" + l.x.toFixed(1) + "' y='" + l.y.toFixed(1) + "' fill='" + C.txt + "' font-size='12.5' font-weight='700' text-anchor='" + (l.left ? "end" : "start") + "' paint-order='stroke' stroke='" + C.bg + "' stroke-width='3' pointer-events='none'>" + esc(l.t) + "</text>");
    });
    var say = at.filter(function (q) { return pins[q.c.id]; }).map(function (q) {
      return "<span><b>" + esc(q.c.t) + "</b> " + tag(q.c.c) + " " + esc(ax.label) + " <b dir='ltr'>" + ax.fmt(ax.f(q.c)) + "</b> · " + esc(ay.label) + " <b dir='ltr'>" + ay.fmt(ay.f(q.c)) + "</b></span>";
    });
    box.innerHTML = s.join("") + "</svg><p class='note xpins' aria-live='polite'>" + (say.length ? say.join("") : esc(T("Click or tap a dot to see the club's name.", "לחיצה על נקודה מציגה את שם הקבוצה."))) + "</p>";
    var svg = box.querySelector("svg");
    svg.onclick = function (e) {
      var r = svg.getBoundingClientRect(), k = W / r.width, mx = (e.clientX - r.left) * k, my = (e.clientY - r.top) * k, best = null, bd = 18 * k;
      at.forEach(function (q) { var d = Math.hypot(q.x - mx, q.y - my); if (d < bd) { bd = d; best = q.c; } });   // the nearest dot: a finger is wider than one
      if (!best) return;
      if (pins[best.id]) delete pins[best.id]; else pins[best.id] = 1;
      clubScatter(box, pts, ax, ay, auto, diag);
    };
  }
  function drawMap(pool) {
    var box = document.getElementById("xMap"); if (!box) return;
    var kx = CBY[S.mx] ? S.mx : "xg", ky = CBY[S.my] ? S.my : "xga";
    var named = {}; (S.pick || []).forEach(function (id) { named[id] = 1; });
    var ax = function (k) { return { f: function (c) { return c.m[k]; }, rev: CBY[k].dir === "lo", label: cLabel(k), fmt: function (v) { return cFmt(k, v); } }; };
    clubScatter(box, pool, ax(kx), ax(ky), named);
  }

  /* ================= PLAYER LAB (players compared) ================= */
  var GROUPS = [
    ["Shooting", "בעיטות ושערים", ["npg", "npxg", "sh", "sot"]],
    ["Creating", "יצירה", ["a", "xa", "kp", "xt", "pvm"]],
    ["On the ball", "עם הכדור", ["pas", "pp", "prp", "prc", "drb", "dis"]],
    ["Defending", "הגנה", ["tkl", "int", "clr", "aer", "pvd"]],
    ["Goalkeeping", "שוערות", ["sav", "gkp", "gkc"]]
  ];
  function defaultPlayers(D) {
    var A = S.pA && D.player[S.pA], B = S.pB && D.player[S.pB];
    var tops = D.comps.filter(function (c) { return !c.cup; }).map(function (c) {
      return D.players.filter(function (p) { return p.c === c; }).sort(function (a, b) { return (b.g || 0) - (a.g || 0) || (b.xg || 0) - (a.xg || 0); })[0];
    }).filter(Boolean);
    if (!A) A = tops[0] || null;
    if (!B) B = tops.filter(function (p) { return p !== A; })[0] || null;
    S.pA = A && A.id; S.pB = B && B.id;
    return [A, B];
  }
  function renderPlayers(D) {
    var AB = defaultPlayers(D), A = AB[0], B = AB[1];
    var dom = D.players.filter(function (p) { return !p.c.cup && qualifies(p); });
    var h = controls(D, false) + strengthNote(D, T("Per 90 minutes. The bar is the player's percentile among players of his position in the leagues (" + minsLabel() + "): full = the best.",
      "ל־90 דקות. הפס הוא האחוזון של השחקן בין שחקני העמדה שלו בליגות (" + minsLabel() + "): מלא = הטוב ביותר."));
    h += "<div class='xpp'>" + [A, B].map(function (p, i) {
      return "<div class='xpick'><label class='xl'>" + (i ? T("Player B", "שחקן ב׳") : T("Player A", "שחקן א׳")) + "</label><input data-slot='" + i + "' list='xPlList' autocomplete='off' value='" + esc(p ? playerOpt(p) : "") + "' placeholder='" + esc(T("Search any player…", "חפשו שחקן…")) + "'></div>";
    }).join("<button class='xswap' data-act='swap' title='" + esc(T("Swap", "החלפה")) + "' aria-label='" + esc(T("Swap", "החלפה")) + "'>⇄</button>") + "</div>" + playerList(D);
    if (!A || !B) { xv.innerHTML = h + "<p class='empty'>" + T("Pick two players.", "בחרו שני שחקנים.") + "</p>"; return; }
    function poolOf(p) { return dom.filter(function (q) { return p.grp === "OTH" ? q.grp !== "GK" : q.grp === p.grp; }); }
    var PA = poolOf(A), PB = poolOf(B);
    function card(p, pool, side) {
      var small = (p.min || 0) < minsFloor(p);
      var facts = [[T("Apps", "הופעות"), p.mp], [T("Minutes", "דקות"), (p.min || 0).toLocaleString("en-US")], [T("Goals", "שערים"), p.g], [T("Assists", "בישולים"), p.a],
                   ["xG", (p.xg || 0).toFixed(1)], ["xA", (p.xa || 0).toFixed(1)]];
      if (p.rat) facts.push([T("Rating", "ציון"), (+p.rat).toFixed(2)]);
      return "<div class='xcard " + side + "' style='--acc:" + esc(p.c.acc) + "'>" + photo(p, "face") + "<div class='who'><a class='pl' href='" + esc(playerUrl(p)) + "'>" + esc(p.n) + "</a>" +
        "<span class='club'>" + clubCrest(D, p.c, p.t, 16) + esc(p.t) + "</span><span class='xmeta'>" + tag(p.c) + " <span>" + (window.RS_U.posCode(p) ? esc(window.RS_U.posCode(p)) + " · " : "") + esc(T(POS[p.grp] ? POS[p.grp][0] : "Substitute", POS[p.grp] ? POS[p.grp][1] : "מחליף")) + "</span></span></div>" +
        "<dl class='xfacts'>" + facts.map(function (f) { return "<div><dt>" + esc(f[0]) + "</dt><dd>" + esc(f[1]) + "</dd></div>"; }).join("") + "</dl>" +
        "<p class='xpool'>" + esc(T("Compared with " + pool.length + " " + (POS[p.grp] ? POS[p.grp][2] : "outfield players") + ".", "מול " + pool.length + " " + (POS[p.grp] ? POS[p.grp][3] : "שחקני שדה") + ".")) +
        (small ? " <b class='warn'>" + esc(T("Few minutes: a small sample.", "מעט דקות: מדגם קטן.")) + "</b>" : "") + "</p>" +
        "<a class='xlab' href='" + esc(playerUrl(p)) + "'>" + T("His Player Lab →", "למעבדת השחקן שלו ←") + "</a></div>";
    }
    h += "<div class='xvs'>" + card(A, PA, "a") + card(B, PB, "b") + "</div>";
    var gkView = A.grp === "GK" || B.grp === "GK";
    h += "<div class='xbars'>";
    GROUPS.forEach(function (G) {
      if (G[0] === "Goalkeeping" && !gkView) return;
      if (G[0] !== "Goalkeeping" && G[0] !== "On the ball" && A.grp === "GK" && B.grp === "GK") return;
      var ks = G[2].filter(function (k) { return A[k] != null || B[k] != null; });
      if (!ks.length) return;
      h += "<h3>" + esc(T(G[0], G[1])) + "</h3>";
      ks.forEach(function (k) {
        var M = PBY[k], va = pval(A, k, true), vb = pval(B, k, true);
        var ga = good(M.dir, pctOf(sortedVals(PA, function (q) { return pval(q, k, true); }), va));
        var gb = good(M.dir, pctOf(sortedVals(PB, function (q) { return pval(q, k, true); }), vb));
        var win = ga != null && gb != null && Math.abs(ga - gb) >= 0.05 ? (ga > gb ? "a" : "b") : "";
        h += "<div class='xbar" + (win ? " w" + win : "") + "'><span class='va'>" + pfmt(k, va, true) + "</span>" +
          "<span class='ba'><i style='width:" + (ga == null ? 0 : Math.max(2, Math.round(ga * 100))) + "%;--c:" + chartCol(A.c) + "'></i></span>" +
          "<span class='lb'>" + esc(pLabel(k)) + (M.dir === "lo" ? "<small>" + T(" (fewer is better)", " (פחות עדיף)") + "</small>" : "") + "</span>" +
          "<span class='bb'><i style='width:" + (gb == null ? 0 : Math.max(2, Math.round(gb * 100))) + "%;--c:" + chartCol(B.c) + "'></i></span><span class='vb'>" + pfmt(k, vb, true) + "</span></div>";
      });
    });
    h += "</div><p class='note'>" + esc(T("Numbers are per 90 minutes, except pass accuracy (%) and threat and possession value, which are per 90 already. Bar = percentile (" +
      "share of players of the same position with a lower number); a thick bar on one side means a gap of 5 points or more.",
      "המספרים ל־90 דקות, מלבד דיוק מסירות (%) ואיום וערך החזקה, שהם כבר ל־90. פס = אחוזון (שיעור השחקנים באותה עמדה עם מספר נמוך יותר); פס מודגש בצד אחד = פער של 5 נקודות ומעלה.")) + "</p>";
    xv.innerHTML = h;
  }

  /* ================= xG ANALYSIS ================= */
  // expected points of one match from its xG: independent Poisson scorelines (site/util.js, as on every competition page)
  function xpts(xh, xa) { return window.RS_U.xpts(xh, xa); }
  function xgClubs(D, M, on) {
    var by = {};
    D.clubs.forEach(function (c) { if (on.indexOf(c.c.k) >= 0) by[c.id] = { club: c, id: c.id, c: c.c, t: c.t, n: 0, pts: 0, xp: 0, gf: 0, ga: 0, xf: 0, xa: 0 }; });
    M.matches.forEach(function (m) {
      if (!m.pl || m.xh == null || on.indexOf(m.c.k) < 0) return;
      if (m.c.cup && m.st !== "league" && m.st !== "group") return;
      var H = by[m.c.k + "~" + m.h], A = by[m.c.k + "~" + m.a];
      var x = xpts(m.xh, m.xa);
      [[H, m.hs, m.as, m.xh, m.xa, x[0]], [A, m.as, m.hs, m.xa, m.xh, x[1]]].forEach(function (r) {
        var o = r[0]; if (!o) return;
        o.n++; o.gf += r[1]; o.ga += r[2]; o.xf += r[3]; o.xa += r[4]; o.xp += r[5]; o.pts += r[1] > r[2] ? 3 : r[1] === r[2] ? 1 : 0;
      });
    });
    return Object.keys(by).map(function (k) { return by[k]; }).filter(function (o) { return o.n > 0; });
  }
  var XCOLS = [["pts", "Pts", "נק׳", 0], ["xp", "xPts", "xPts", 1], ["dpts", "Pts − xPts", "נק׳ פחות xPts", 1], ["xfg", "xG / game", "xG למשחק", 2], ["xag", "xGA / game", "xG נגד למשחק", 2],
               ["xdg", "xGD / game", "הפרש xG למשחק", 2], ["fin", "Goals − xG", "שערים פחות xG", 1], ["kep", "xGA − goals against", "xG נגד פחות ספיגות", 1]];
  // what each column means: on hover over its heading, and in words above the table
  var XWHY = {
    pts: ["Points won so far.", "הנקודות שהקבוצה צברה עד עכשיו."],
    xp: ["Expected points: what the chances in each of its games were worth, on average. A game it created far more in is worth close to 3.", "נקודות צפויות: כמה נקודות היו שווים בממוצע המצבים בכל משחק שלה. משחק שבו יצרה הרבה יותר מהיריבה שווה כמעט 3."],
    dpts: ["Plus: more points than its chances earned (good finishing, good goalkeeping or luck). Minus: fewer.", "פלוס: יותר נקודות משהמצבים הצדיקו (סיומת טובה, שוער טוב או מזל). מינוס: פחות."],
    xfg: ["Expected goals it creates per game: how good its chances are, whoever finishes them.", "שערים צפויים שהיא מייצרת במשחק: כמה טובים המצבים שלה, בלי קשר למי שמסיים."],
    xag: ["Expected goals it allows per game. Lower is better.", "שערים צפויים שהיא מאפשרת ליריבות במשחק. נמוך יותר = טוב יותר."],
    xdg: ["The two together: xG created minus xG allowed per game. The best single sign here of how a club plays.", "שני הקודמים יחד: xG שיצרה פחות xG שאפשרה, למשחק. המדד היחיד הכי טוב כאן לרמת המשחק של הקבוצה."],
    fin: ["Goals scored minus xG, over the season. Plus: it finishes better than its chances.", "שערים שכבשה פחות ה־xG שלה, לאורך העונה. פלוס: מסיימת טוב יותר מאיכות המצבים."],
    kep: ["xG allowed minus goals conceded, over the season. Plus: it concedes less than the chances against it (goalkeeper or poor finishing by opponents).", "ה־xG שאפשרה פחות השערים שספגה, לאורך העונה. פלוס: סופגת פחות ממה שהמצבים נגדה היו שווים (שוער, או סיומת חלשה של היריבות)."]
  };
  function xval(o, k) {
    return k === "pts" ? o.pts : k === "xp" ? o.xp : k === "dpts" ? o.pts - o.xp : k === "xfg" ? o.xf / o.n : k === "xag" ? o.xa / o.n : k === "xdg" ? (o.xf - o.xa) / o.n : k === "fin" ? o.gf - o.xf : o.xa - o.ga;
  }
  function renderXg(D, M) {
    var on = activeComps(D);
    var h = controls(D, true) + strengthNote(D, T("League games only (a cup's league phase). xPts: the points a club would expect from the xG of each of its games.",
      "משחקי ליגה בלבד (בגביע: שלב הליגה). xPts: הנקודות שקבוצה הייתה מצפה להן לפי ה־xG של כל משחק שלה."));
    // 1 · how the competitions differ
    var rows = D.comps.map(function (c) {
      var ms = M.matches.filter(function (m) { return m.c === c && m.pl && m.hs != null; }), mx = ms.filter(function (m) { return m.xh != null; });
      var n = ms.length; if (!n) return null;
      var g = ms.reduce(function (a, m) { return a + m.hs + m.as; }, 0), xg = mx.reduce(function (a, m) { return a + m.xh + m.xa; }, 0), gx = mx.reduce(function (a, m) { return a + m.hs + m.as; }, 0);
      var hw = ms.filter(function (m) { return m.hs > m.as; }).length, dr = ms.filter(function (m) { return m.hs === m.as; }).length;
      return { c: c, n: n, g: g / n, xg: mx.length ? xg / mx.length : null, gx: mx.length ? (gx - xg) / mx.length : null, hw: hw / n, dr: dr / n, aw: 1 - (hw + dr) / n,
               o25: ms.filter(function (m) { return m.hs + m.as > 2.5; }).length / n, bt: ms.filter(function (m) { return m.hs > 0 && m.as > 0; }).length / n };
    }).filter(Boolean);
    h += "<section class='xblock'>" + head("How the competitions differ", "במה התחרויות שונות") + "<p class='note'>" + esc(T("Every played game of the season, per game.", "כל המשחקים ששוחקו העונה, למשחק.")) + "</p>" +
      "<div class='table-wrap'><table class='xall'><thead><tr><th class='l'>" + T("Competition", "תחרות") + "</th><th>" + T("Games", "משחקים") + "</th><th>" + T("Goals / game", "שערים למשחק") +
      "</th><th>" + T("xG / game", "xG למשחק") + "</th><th>" + T("Goals − xG", "שערים פחות xG") + "</th><th>" + T("Home wins", "ניצחונות בית") + "</th><th>" + T("Draws", "תיקו") + "</th><th>" + T("Away wins", "ניצחונות חוץ") +
      "</th><th class='hide-s'>" + T("Over 2.5", "מעל 2.5") + "</th><th class='hide-s'>" + T("Both score", "שתיהן כובשות") + "</th></tr></thead><tbody>" +
      rows.map(function (r) {
        var p = function (x) { return Math.round(x * 100) + "%"; };
        return "<tr><td class='l'>" + tag(r.c) + "</td><td class='num'>" + r.n + "</td><td class='num'>" + r.g.toFixed(2) + "</td><td class='num'>" + (r.xg == null ? "–" : r.xg.toFixed(2)) +
          "</td><td class='num " + (r.gx > 0 ? "pos" : r.gx < 0 ? "neg" : "") + "'>" + (r.gx == null ? "–" : (r.gx > 0 ? "+" : "") + r.gx.toFixed(2)) + "</td><td class='num'>" + p(r.hw) + "</td><td class='num'>" + p(r.dr) +
          "</td><td class='num'>" + p(r.aw) + "</td><td class='num hide-s'>" + p(r.o25) + "</td><td class='num hide-s'>" + p(r.bt) + "</td></tr>";
      }).join("") + "</tbody></table></div></section>";
    // 2 · points v expected points: chart + ledger
    var cl = xgClubs(D, M, on);
    h += "<section class='xblock'>" + head("Are clubs getting the points they deserve?", "האם הקבוצות מקבלות את הנקודות שמגיעות להן?") + "<p class='note'>" + esc(T("Points per game against expected points per game. Above the dashed line: more points than their chances earned. Biggest gaps are named.",
      "נקודות למשחק מול נקודות צפויות למשחק. מעל הקו המקווקו: יותר נקודות משהמצבים הצדיקו. הפערים הגדולים מסומנים בשם.")) + "</p><div id='xXp' class='xmap'></div>" + compKey(D) + "</section>";
    var sk = XCOLS.some(function (c) { return c[0] === S.xSort; }) ? S.xSort : "dpts", sdir = S.xDir || -1;
    var sorted = cl.slice().sort(function (a, b) { return (xval(a, sk) - xval(b, sk)) * sdir; });
    var SV = {}; XCOLS.forEach(function (c) { SV[c[0]] = sortedVals(cl, function (o) { return xval(o, c[0]); }); });
    h += "<section class='xblock'>" + head("Club xG ledger", "יומן ה־xG של הקבוצות") + "<p class='note'>" + esc(T(cl.length + " clubs. Click a column to sort.", cl.length + " קבוצות. לחיצה על עמודה ממיינת.")) + "</p>" +
      "<details class='xwhy'" + (window.innerWidth > 640 ? " open" : "") + "><summary>" + T("What do the columns mean?", "מה אומרת כל עמודה?") + "</summary><dl>" +
      XCOLS.map(function (c) { return "<div><dt>" + esc(T(c[1], c[2])) + "</dt><dd>" + esc(T(XWHY[c[0]][0], XWHY[c[0]][1])) + "</dd></div>"; }).join("") + "</dl><p>" +
      esc(T("Colour compares the clubs in the table: red is among the worst, the other colour among the best. P = games played. Leagues have played different numbers of games, so compare the per-game columns between leagues, not the totals.",
        "הצבע משווה בין הקבוצות בטבלה: אדום = מהחלשות, הצבע השני = מהטובות. מש׳ = משחקים ששוחקו. הליגות שיחקו מספר שונה של משחקים, ולכן בין ליגות כדאי להשוות את העמודות שהן למשחק ולא את הסכומים.")) + "</p></details>" +
      "<div class='table-wrap xscroll'><table class='xall'><thead><tr><th class='l'>#</th><th class='l stick'>" + T("Club", "קבוצה") + "</th><th class='l'>" + T("Comp.", "תחרות") + "</th><th>" + T("P", "מש׳") + "</th>" +
      XCOLS.map(function (c) { return "<th class='srt" + (c[0] === sk ? " on" : "") + "' data-act='xsort' data-v='" + c[0] + "' tabindex='0' title='" + esc(T(XWHY[c[0]][0], XWHY[c[0]][1])).replace(/'/g, "&#39;") + "'>" + esc(T(c[1], c[2])) + (c[0] === sk ? (sdir < 0 ? " ▼" : " ▲") : "") + "</th>"; }).join("") +
      "</tr></thead><tbody>" + sorted.map(function (o, i) {
        return "<tr><td class='rk l'>" + (i + 1) + "</td><td class='l stick'>" + teamLink(D, o.c, o.t) + "</td><td class='l'>" + tag(o.c) + "</td><td class='num'>" + o.n + "</td>" +
          XCOLS.map(function (c) {
            var v = xval(o, c[0]), dir = c[0] === "xag" ? "lo" : "hi", sign = ["dpts", "fin", "kep", "xdg"].indexOf(c[0]) >= 0;
            return "<td class='num hc'" + heat(good(dir, pctOf(SV[c[0]], v)), dir) + ">" + (sign && v > 0 ? "+" : "") + v.toFixed(c[3]) + "</td>";
          }).join("") + "</tr>";
      }).join("") + "</tbody></table></div></section>";
    xv.innerHTML = h;
    var box = document.getElementById("xXp");
    if (box) {
      var gaps = cl.slice().sort(function (a, b) { return Math.abs(b.pts - b.xp) / b.n - Math.abs(a.pts - a.xp) / a.n; }).slice(0, box.clientWidth < 560 ? 4 : 8), named = {};
      gaps.forEach(function (o) { named[o.id] = 1; });
      clubScatter(box, cl, { f: function (o) { return o.xp / o.n; }, label: T("Expected points / game", "נקודות צפויות למשחק"), fmt: function (v) { return v.toFixed(2); } },
        { f: function (o) { return o.pts / o.n; }, label: T("Points / game", "נקודות למשחק"), fmt: function (v) { return v.toFixed(2); } }, named, true);
    }
  }

  /* ================= DATA ================= */
  function csv(rows) { return rows.map(function (r) { return r.map(function (v) { v = v == null ? "" : String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }).join(","); }).join("\n"); }
  function download(name, text) {
    var a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob(["\ufeff" + text], { type: "text/csv;charset=utf-8" }));
    a.download = name; document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }
  function renderData(D, M) {
    var h = controls(D, false) + "<p class='xnote'>" + esc(T("Event data from WhoScored and FotMob; xG, xA and possession value from our own models. Each competition's Data tab has its full tables as CSV and one SQLite file.",
      "נתוני האירועים מ־WhoScored ומ־FotMob; ה־xG, ה־xA וערך ההחזקה מהמודלים שלנו. בלשונית הנתונים של כל תחרות יש את כל הטבלאות כ־CSV וקובץ SQLite אחד.")) + "</p>";
    h += "<section class='xblock'>" + head("Coverage", "כיסוי") + "<div class='table-wrap'><table class='xall'><thead><tr><th class='l'>" + T("Competition", "תחרות") + "</th><th>" + T("Played", "שוחקו") +
      "</th><th>" + T("Fixtures", "משחקים") + "</th><th>" + T("Fully analysed", "נותחו במלואם") + "</th><th>" + T("FotMob only", "FotMob בלבד") + "</th><th>" + T("Clubs", "קבוצות") + "</th><th>" + T("Players", "שחקנים") +
      "</th><th class='l'></th></tr></thead><tbody>" + D.comps.map(function (c) {
        var ms = M.matches.filter(function (m) { return m.c === c; }), pl = ms.filter(function (m) { return m.pl; });
        return "<tr><td class='l'>" + tag(c) + "</td><td class='num'>" + pl.length + "</td><td class='num'>" + ms.length + "</td><td class='num'>" + pl.filter(function (m) { return m.ev; }).length +
          "</td><td class='num'>" + pl.filter(function (m) { return m.fo; }).length + "</td><td class='num'>" + c.n0 + "</td><td class='num'>" + D.players.filter(function (p) { return p.c === c; }).length +
          "</td><td class='l'><a class='xlink' href='" + esc(c.k + "/index.html#" + S.season + "/data") + "'>" + T("CSV / SQLite →", "CSV / SQLite ←") + "</a></td></tr>";
      }).join("") + "</tbody></table></div></section>";
    h += "<section class='xblock'>" + head("Every competition in one file", "כל התחרויות בקובץ אחד") + "<p class='note'>" + esc(T("Made in your browser from this page's data, for season " + seasonLabel(S.season) + ".", "נוצר בדפדפן מהנתונים של העמוד, לעונה " + seasonLabel(S.season) + ".")) + "</p><div class='xdl'>" +
      [["players", T("Every player", "כל השחקנים"), D.players.length], ["clubs", T("Every club", "כל הקבוצות"), D.clubs.length], ["results", T("Every match", "כל המשחקים"), M.matches.length]].map(function (x) {
        return "<button class='xdlb' data-act='csv' data-v='" + x[0] + "'><b>" + esc(x[1]) + "</b><span>" + x[2].toLocaleString("en-US") + T(" rows · CSV", " שורות · CSV") + "</span><em>⬇ " + T("Download", "הורדה") + "</em></button>";
      }).join("") + "</div></section>";
    xv.innerHTML = h;
  }
  function doCsv(D, M, what) {
    var s = S.season, out;
    if (what === "players") out = [["competition", "season"].concat(XI.fields.slice(1))].concat(D.players.map(function (p) { return [p.c.n, s].concat(XI.fields.slice(1).map(function (f) { return p[f]; })); }));
    else if (what === "clubs") out = [["competition", "season", "club", "rank", "P", "W", "D", "L", "GF", "GA", "Pts"].concat(XI.clubKeys)].concat(D.clubs.map(function (c) {
      return [c.c.n, s, c.t, c.r, c.P, c.W, c.D, c.L, c.GF, c.GA, c.Pts].concat(XI.clubKeys.map(function (k) { return c.m[k]; }));
    }));
    else out = [["competition", "season", "id", "date", "kickoff", "matchday", "stage", "home", "away", "home_goals", "away_goals", "home_xg", "away_xg", "played"]].concat(M.matches.map(function (m) {
      return [m.c.n, s, m.id, m.d, m.k, m.md, m.st, m.h, m.a, m.hs, m.as, m.xh, m.xa, m.pl ? 1 : 0];
    }));
    download("rsoccer_" + what + "_" + s + ".csv", csv(out));
  }

  /* ================= PROJECTION ================= */
  function renderProjection(D, M) {
    var comps = M.proj.map(function (p) { return D.comps[p.c]; });
    if (!comps.length) { xv.innerHTML = controls(D, false) + "<p class='empty'>" + T("Every competition of this season is finished: nothing left to project.", "כל התחרויות של העונה הזו הסתיימו: אין מה לחזות.") + "</p>"; return; }
    var on = activeComps(D, true);
    var h = "<div class='xctl'>" + seasonRow() + compRow(D, comps) + "</div><p class='xnote'>" + esc(T("3,000 simulated seasons per competition, from each club's attack and defence (60% xG, 40% goals, with last season's strengths early on). The same model as each competition's Projection tab; small differences come from the random draws. Likely range = 8 seasons in 10.",
      "3,000 עונות מדומות לכל תחרות, לפי ההתקפה וההגנה של כל קבוצה (60% xG, 40% שערים, ובתחילת העונה גם העוצמה מהעונה שעברה). אותו מודל כמו בלשונית התחזית של כל תחרות; הבדלים קטנים נובעים מההגרלות. טווח סביר = 8 עונות מתוך 10.")) + "</p>";
    // the favourite of each competition
    h += "<div class='xfav'>" + M.proj.filter(function (p) { return on.indexOf(D.comps[p.c].k) >= 0; }).map(function (p) {
      var c = D.comps[p.c], best = Object.keys(p.t).sort(function (a, b) { return p.t[b][1] - p.t[a][1]; })[0];
      return "<div class='xfv' style='--acc:" + esc(c.acc) + "'>" + tag(c) + clubCrest(D, c, best, 40) + "<b>" + esc(best) + "</b><em>" + pctTxt(p.t[best][1]) + "</em><span>" + esc(c.cup ? T("to finish first", "לסיים ראשונה") : T("to win the title", "לזכות באליפות")) + "</span></div>";
    }).join("") + "</div>";
    M.proj.forEach(function (p) {
      var c = D.comps[p.c]; if (on.indexOf(c.k) < 0) return;
      var top = (c.zones || []).filter(function (z) { return z.cls === "z-ucl"; })[0];
      var rows = Object.keys(p.t).map(function (t) { return { t: t, v: p.t[t], cl: D.club[c.k + "~" + t] }; }).sort(function (a, b) { return b.v[0] - a.v[0]; });
      var bar = function (x, cls) { return "<div class='pbar " + cls + "'><span><i style='width:" + Math.max(x > 0 ? 2 : 0, Math.round(x * 100)) + "%'></i></span><em>" + pctTxt(x) + "</em></div>"; };
      h += "<section class='xblock xproj' style='--acc:" + esc(c.acc) + "'>" + head(c.n, c.he, "<a class='xlink' href='" + esc(c.k + "/index.html#" + S.season + "/projection") + "'>" + T("Full projection →", "לתחזית המלאה ←") + "</a>") +
        "<p class='note'>" + esc(T(p.left + " games left." + (p.prior ? " Uses last season's strengths too." : ""), p.left + " משחקים נותרו." + (p.prior ? " נעזר גם בעוצמות מהעונה שעברה." : ""))) + "</p>" +
        "<div class='table-wrap'><table class='xall'><thead><tr><th class='l'>#</th><th class='l'>" + T("Club", "קבוצה") + "</th><th>" + T("Pts now", "נק׳ עכשיו") + "</th><th>" + T("Projected", "תחזית") +
        "</th><th class='hide-s'>" + T("Likely range", "טווח סביר") + "</th><th class='l'>" + esc(c.cup ? T("1st", "ראשונה") : T("Title", "אליפות")) + "</th><th class='l'>" + esc(top ? T(top.en, top.he) : T("Top 4", "4 הראשונות")) +
        "</th>" + (p.rel ? "<th class='l'>" + esc(c.cup ? T("Out", "הדחה") : T("Relegation", "ירידה")) + "</th>" : "") + "</tr></thead><tbody>" +
        rows.map(function (r, i) {
          return "<tr><td class='rk l'>" + (i + 1) + "</td><td class='l'>" + teamLink(D, c, r.t) + "</td><td class='num'>" + (r.cl ? r.cl.Pts : "") + "</td><td class='pts'>" + r.v[0].toFixed(0) +
            "</td><td class='num hide-s'>" + r.v[4] + "–" + r.v[5] + "</td><td class='l'>" + bar(r.v[1], "t") + "</td><td class='l'>" + bar(r.v[2], "z") + "</td>" + (p.rel ? "<td class='l'>" + bar(r.v[3], "r") + "</td>" : "") + "</tr>";
        }).join("") + "</tbody></table></div></section>";
    });
    xv.innerHTML = h;
  }

  /* ---------- menu, address, events ---------- */
  var VIEWS = [["overview", "Overview", "סקירה"], ["standings", "Standings", "טבלה"], ["matches", "Matches", "משחקים"], ["players", "Players", "שחקנים"],
               ["standouts", "Standouts", "בולטים"], ["teams", "Teams", "קבוצות"], ["teamlab", "Team Lab", "מעבדת קבוצות"], ["playerlab", "Player Lab", "מעבדת שחקנים"],
               ["xg", "xG Analysis", "ניתוח xG"], ["data", "Data", "נתונים"], ["projection", "Projection", "תחזית"]];
  var NEED_M = { matches: 1, xg: 1, data: 1, projection: 1 };
  var VKEYS = VIEWS.map(function (v) { return v[0]; });
  function drawMenu() {
    menu.innerHTML = VIEWS.map(function (v) {
      return '<button role="tab" aria-selected="' + (v[0] === S.view) + '" data-v="' + v[0] + '"' + (v[0] === S.view ? "" : ' tabindex="-1"') + "><span>" + esc(T(v[1], v[2])) + "</span></button>";
    }).join("");
    menu.setAttribute("aria-label", T("Sections", "חלקים"));
    var cur = menu.querySelector('[aria-selected="true"]');
    if (cur && cur.scrollIntoView && menu.scrollWidth > menu.clientWidth) {
      var l = cur.offsetLeft - (menu.clientWidth - cur.offsetWidth) / 2;
      menu.scrollLeft = he() ? l - menu.scrollWidth + menu.clientWidth : l;
    }
  }
  function encId(id) { var i = id.indexOf("~"); return encodeURIComponent(id.slice(0, i)) + "~" + encodeURIComponent(id.slice(i + 1)); }
  function decId(s) { var i = s.indexOf("~"); return i < 0 ? null : decodeURIComponent(s.slice(0, i)) + "~" + decodeURIComponent(s.slice(i + 1)); }
  function hashFor() {
    if (S.view === "overview") return "";
    if (S.view === "playerlab") return "#playerlab" + (S.pA && S.pB ? "/" + encId(S.pA) + "/" + encId(S.pB) : "");
    if (S.view === "players") return "#players/" + (S.pos || "FWD");
    return "#" + S.view;
  }
  function readHash() {
    var parts = (location.hash || "").slice(1).split("/");
    var v = parts[0];
    if (v === "clubs") v = "teamlab"; else if (v === "tables") v = "players";   // first names of these tabs
    if (v === "overview" || VKEYS.indexOf(v) < 0) { S.view = "overview"; return; }
    S.view = v;
    try {
      if (v === "playerlab" && parts[1] && parts[2]) { S.pA = decId(parts[1]) || S.pA; S.pB = decId(parts[2]) || S.pB; }
      if (v === "players" && POS[parts[1]]) S.pos = parts[1];
    } catch (e) { /* a broken link: keep the last choice */ }
  }
  function setHash(push) {
    var h = hashFor(), url = location.pathname + location.search + h;
    if ((location.hash || "") === h) return;
    if (push) history.pushState(null, "", url); else history.replaceState(null, "", url);
    lastAddr = location.href;
  }
  var R = { standings: renderStandings, matches: renderMatches, players: renderPlayersTab, standouts: renderStandouts, teams: renderTeams,
            teamlab: renderClubs, playerlab: renderPlayers, xg: renderXg, data: renderData, projection: renderProjection };
  function show() {
    drawMenu();
    var on = S.view !== "overview";
    ov.hidden = on; xv.hidden = !on;
    root.setAttribute("data-home-view", S.view);
    if (!on) { if (window.RS_HOME) window.RS_HOME.show(); return; }
    var s = S.season, v = S.view;
    if (!DATA[s] || (NEED_M[v] && !MDATA[s])) xv.innerHTML = "<p class='empty'>" + T("Loading…", "טוען…") + "</p>";
    load(s, !!NEED_M[v], function (D, M) {
      if (S.season !== s || S.view !== v) return;
      if (!D || (NEED_M[v] && !M)) { xv.innerHTML = "<p class='empty'>" + T("This season's numbers could not be loaded.", "לא ניתן לטעון את נתוני העונה.") + "</p>"; return; }
      var y = window.scrollY, focusId = document.activeElement && document.activeElement.id;
      R[v](D, M);
      window.scrollTo(0, y);
      if (focusId && document.getElementById(focusId)) { var el = document.getElementById(focusId); el.focus(); if (el.setSelectionRange && el.type !== "search") { try { el.setSelectionRange(el.value.length, el.value.length); } catch (e) { /* not text */ } } }
      setHash(false); keep();
    });
  }
  function toMenu() { window.scrollTo({ top: Math.max(0, menu.getBoundingClientRect().top + window.scrollY - 60) }); }
  menu.addEventListener("click", function (e) {
    var b = e.target.closest("button"); if (!b) return;
    S.view = b.getAttribute("data-v"); S.all = false; S.mN = 120;
    setHash(true); show();
    if (S.view !== "overview") toMenu();
  });
  menu.addEventListener("keydown", function (e) {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    var i = VKEYS.indexOf(S.view), d = (e.key === "ArrowRight") !== he() ? 1 : -1;
    S.view = VKEYS[(i + d + VKEYS.length) % VKEYS.length];
    setHash(true); show();
    var b = menu.querySelector('[aria-selected="true"]'); if (b) b.focus();
  });
  xv.addEventListener("click", function (e) {
    var b = e.target.closest("[data-act]"); if (!b || b.tagName === "SELECT" || b.tagName === "INPUT") return;
    var act = b.getAttribute("data-act"), t = e.target.closest("button[data-v]"), v = t ? t.getAttribute("data-v") : b.getAttribute("data-v");
    var D = DATA[S.season];
    if (act === "season" && t) { S.season = v; S.all = false; S.mN = 120; }
    else if (act === "comp" && t) {
      var all = viewAll(S.view), cur = activeComps(D, all), g = S.cmp[compGroup(all)], c = D.byKey[v], i = cur.indexOf(v);
      if (i >= 0 && cur.length < 2) return;   // the last one stays on
      var want = i < 0, def = c ? !c.cup || all : true;
      if (want === def) delete g[v]; else g[v] = want ? 1 : 0;
    }
    else if (act === "grp" && t) S.grp = v;
    else if (act === "one" && t) S.one = v === "1";
    else if (act === "mres" && t) { S.mRes = v; S.mN = 120; }
    else if (act === "mmore") S.mN += 200;
    else if (act === "sort") { if (S.sortK === v) S.sortDir = -(S.sortDir || (CBY[v].dir === "lo" ? 1 : -1)); else { S.sortK = v; S.sortDir = 0; } }
    else if (act === "tsort") { if (S.tSort === v) S.tDir = -(S.tDir || (PBY[v].dir === "lo" ? 1 : -1)); else { S.tSort = v; S.tDir = 0; } }
    else if (act === "xsort") { if (S.xSort === v) S.xDir = -(S.xDir || -1); else { S.xSort = v; S.xDir = 0; } }
    else if (act === "add") { S.pickEmpty = false; if (S.pick.indexOf(v) < 0 && S.pick.length < 4) S.pick.push(v); }
    else if (act === "rm") { S.pick = S.pick.filter(function (x) { return x !== v; }); S.pickEmpty = !S.pick.length; }
    else if (act === "pos" && t) { S.pos = v; S.all = false; S.tSort = null; }
    else if (act === "sopos" && t) { S.soPos = v; if (v === "GK" && !/^(gkp|sav|gkc|gkx|pp|pas|rat)$/.test(S.soStat)) S.soStat = "gkp"; if (v !== "GK" && v !== "ALL" && /^(gkp|sav|gkc|gkx)$/.test(S.soStat)) S.soStat = BOARDS[v][0]; }
    else if (act === "nospot") S.spot = null;
    else if (act === "per90" && t) S.per90 = v === "1";
    else if (act === "all") S.all = !S.all;
    else if (act === "swap") { var x = S.pA; S.pA = S.pB; S.pB = x; }
    else if (act === "cmp") { S.pB = v; S.view = "playerlab"; setHash(true); toMenu(); }
    else if (act === "csv") { doCsv(D, MDATA[S.season], v); return; }
    else return;
    show();
  });
  xv.addEventListener("keydown", function (e) {
    if ((e.key === "Enter" || e.key === " ") && e.target.matches("th[data-act]")) { e.preventDefault(); e.target.click(); }
  });
  var qt;
  xv.addEventListener("input", function (e) {
    if (e.target.id !== "xMq") return;
    clearTimeout(qt); var val = e.target.value;
    qt = setTimeout(function () { S.mQ = val; S.mN = 120; show(); }, 250);
  });
  xv.addEventListener("change", function (e) {
    var el = e.target, D = DATA[S.season];
    if (!D) return;
    var act = el.getAttribute("data-act");
    if (act === "mx" || act === "my") { S[act] = el.value; keep(); drawMap(clubPool(D)); return; }
    if (act === "sx" || act === "sy" || act === "sostat") { S[act === "sostat" ? "soStat" : act] = el.value; show(); return; }
    if (act === "mins") { S.mins = el.value; show(); return; }
    if (el.id === "xClubIn") {
      var hit = D.clubs.filter(function (c) { return c.t + " · " + compName(c.c) === el.value; })[0];
      if (hit) { S.pickEmpty = false; S.pick = S.pick.filter(function (x) { return D.club[x]; }); if (S.pick.indexOf(hit.id) < 0 && S.pick.length < 4) S.pick.push(hit.id); show(); }
      return;
    }
    if (el.id === "xSpot") {
      var sp = D.players.filter(function (q) { return playerOpt(q) === el.value; })[0];
      if (sp) { S.spot = sp.id; show(); }
      return;
    }
    if (el.hasAttribute("data-slot")) {
      var p = D.players.filter(function (q) { return playerOpt(q) === el.value; })[0];
      if (p) { if (el.getAttribute("data-slot") === "0") S.pA = p.id; else S.pB = p.id; show(); }
    }
  });
  var rt, lastW = window.innerWidth;
  window.addEventListener("resize", function () {
    if (Math.abs(window.innerWidth - lastW) < 40) return;   // a phone's address bar coming and going is not a resize worth a redraw
    lastW = window.innerWidth;
    clearTimeout(rt);
    rt = setTimeout(function () { if (["teamlab", "standouts", "xg"].indexOf(S.view) >= 0) show(); }, 200);
  });
  // back / forward fires both popstate and hashchange: one redraw per address
  var lastAddr = null;
  function onAddress() {
    if (location.href === lastAddr) return;
    lastAddr = location.href;
    readHash(); show();
  }
  window.addEventListener("hashchange", onAddress);
  window.addEventListener("popstate", onAddress);
  new MutationObserver(function () { show(); }).observe(root, { attributes: true, attributeFilter: ["data-site-lang", "data-site-style"] });
  readHash();
  lastAddr = location.href;
  show();
})();
