/* Team page. Reads data/<season>.js (standings, matches with goal timelines, crests)
   and team_pages/<season>.js (build_team_pages.py: formations, probable XI, goal locations,
   flanks, ranked metrics). URL: team.html#<season>/<Team>, and
   .../tactics for the detailed view (team_tactics.js draws its new sections). Hebrew via data-he / data-he-html. */
(function () {
  "use strict";
  var IDX = window.LL_INDEX;
  window.RS_U.bare(IDX.seasons);
  window.LL_DATA = window.LL_DATA || { seasons: {} };
  window.LL_TEAMPAGE = window.LL_TEAMPAGE || {};
  var ACC = "#e2231a", RED = "#ff2a4d", BLUE = "#9fd0ff", MUTED = "#b9bfc9";
  var season, team, D, TP, view = "";      // view: "" the overview, "tactics" the detailed page
  var tooltip = document.getElementById("tooltip");

  // a cup (html[data-format="cup"], UCL): first-phase KPIs (group / league phase), "the competition" not "the league"
  var CUP = document.documentElement.getAttribute("data-format") === "cup";
  var LGA = CUP ? ["all-club avg", "ממוצע כל המועדונים"] : ["league avg", "ממוצע הליגה"];
  var esc = window.RS_U.esc;
  function profUrl(name) { return "index.html#" + season + "/playerlab/" + encodeURIComponent(team + " @@ " + name); }
  function ordinal(n) { var s = ["th", "st", "nd", "rd"], v = n % 100; return n + (s[(v - 20) % 10] || s[v] || s[0]); }
  function f1(x) { return (Math.round(x * 10) / 10).toFixed(1); }
  function f2(x) { return (Math.round(x * 100) / 100).toFixed(2); }
  function bi(en, he, tag) { tag = tag || "span"; return "<" + tag + ' data-he="' + esc(he) + '">' + esc(en) + "</" + tag + ">"; }
  function biHtml(en, he, tag) { tag = tag || "span"; return "<" + tag + ' data-he-html="' + esc(he) + '">' + en + "</" + tag + ">"; }
  function crest(t, size) {
    var u = D && D.crests && D.crests[t];
    return u ? '<img class="crest" src="' + esc(u) + '" alt="" width="' + (size || 22) + '" height="' + (size || 22) + '">' : "";
  }
  function load(src, cb) {
    var sc = document.createElement("script");
    sc.src = src + "?v=" + encodeURIComponent(IDX.v || "");
    sc.onload = cb; sc.onerror = cb;
    document.head.appendChild(sc);
  }
  function loadSeason(s, cb) {
    var need = 2, done = function () { if (--need === 0) cb(); };
    if (window.LL_DATA.seasons[s]) done(); else load("data/" + encodeURIComponent(s) + ".js", done);
    if (window.LL_TEAMPAGE[s]) done(); else load("team_pages/" + encodeURIComponent(s) + ".js", done);
  }
  function readHash() {
    var p = location.hash.replace(/^#/, "").split("/");
    var t = ""; try { t = decodeURIComponent(p[1] || ""); } catch (e) {}
    if (!p[0]) {   // a shared link in query form: team.html?season=2026-27&team=Sevilla
      var q = new URLSearchParams(location.search);
      return { season: q.get("season") || "", team: q.get("team") || "", view: q.get("view") === "tactics" ? "tactics" : "" };
    }
    return { season: p[0] || "", team: t, view: p[2] === "tactics" ? "tactics" : "" };
  }
  function writeHash() { history.replaceState(null, "", "#" + season + "/" + encodeURIComponent(team) + (view ? "/" + view : "")); }

  /* ---------- metric catalogue: label + sentence in both languages ---------- */
  var M = {
    xg:     { en: "Chance creation", he: "יצירת מצבים", s: "creates {v} xG per game", sh: "מייצרת {v} xG למשחק", f: f2 },
    xga:    { en: "Chances allowed", he: "מצבים ליריבה", s: "allows {v} xG per game", sh: "מאפשרת {v} xG למשחק", f: f2 },
    gf:     { en: "Goals scored", he: "שערי זכות", s: "scores {v} goals per game", sh: "כובשת {v} שערים למשחק", f: f2 },
    ga:     { en: "Goals conceded", he: "שערי חובה", s: "concedes {v} goals per game", sh: "סופגת {v} שערים למשחק", f: f2 },
    finish: { en: "Finishing vs xG", he: "גימור מול xG", s: "scores {v} per game more than its chances are worth", sh: "כובשת {v} למשחק יותר משווי המצבים שלה",
              sn: "scores {v} per game fewer than its chances are worth", shn: "כובשת {v} למשחק פחות משווי המצבים שלה", f: f2, signed: true },
    keep:   { en: "Defending vs xG", he: "הגנה מול xG", s: "concedes {v} per game fewer than the chances it allows are worth", sh: "סופגת {v} למשחק פחות משווי המצבים שהיא מאפשרת",
              sn: "concedes {v} per game more than the chances it allows are worth", shn: "סופגת {v} למשחק יותר משווי המצבים שהיא מאפשרת", f: f2, signed: true },
    shots:  { en: "Shots", he: "בעיטות", s: "takes {v} shots per game", sh: "בועטת {v} פעמים למשחק", f: f1 },
    shotsA: { en: "Shots allowed", he: "בעיטות ליריבה", s: "allows {v} shots per game", sh: "מאפשרת {v} בעיטות למשחק", f: f1 },
    bigA:   { en: "Big chances allowed", he: "הזדמנויות גדולות ליריבה", s: "allows {v} big chances per game", sh: "מאפשרת {v} הזדמנויות גדולות למשחק", f: f2 },
    setGA:  { en: "Set-piece defending", he: "הגנה במצבים נייחים", s: "concedes {v} set-piece goals per game", sh: "סופגת {v} שערים ממצבים נייחים למשחק", f: f2 },
    headGA: { en: "Aerial defending", he: "הגנה באוויר", s: "concedes {v} headed goals per game", sh: "סופגת {v} שערי ראש למשחק", f: f2 },
    lateGA: { en: "Late-game defending", he: "הגנה בסיום המשחק", s: "concedes {v} goals per game after the 75th minute", sh: "סופגת {v} שערים למשחק אחרי הדקה ה־75", f: f2 },
    setGF:  { en: "Set-piece threat", he: "איום ממצבים נייחים", s: "scores {v} set-piece goals per game", sh: "כובשת {v} שערים ממצבים נייחים למשחק", f: f2 },
    fastGF: { en: "Counter-attacks", he: "מתפרצות", s: "scores {v} counter-attack goals per game", sh: "כובשת {v} שערים ממתפרצות למשחק", f: f2 },
    headGF: { en: "Aerial threat", he: "איום באוויר", s: "scores {v} headed goals per game", sh: "כובשת {v} שערי ראש למשחק", f: f2 },
    box:    { en: "Box entries", he: "כניסות לרחבה", s: "gets into the box {v} times per game", sh: "נכנסת לרחבה {v} פעמים למשחק", f: f1 },
    boxA:   { en: "Box entries allowed", he: "כניסות לרחבה ליריבה", s: "lets opponents into its box {v} times per game", sh: "מאפשרת ליריבות להיכנס לרחבה {v} פעמים למשחק", f: f1 },
    ppda:   { en: "Pressing (PPDA)", he: "לחץ (PPDA)", s: "lets opponents make {v} passes per defensive action", sh: "מאפשרת ליריבה {v} מסירות לכל פעולה הגנתית", f: f1 },
    cross:  { en: "Crossing", he: "הגבהות", s: "completes {v} crosses per game", sh: "משלימה {v} הגבהות למשחק", f: f1 },
    crossA: { en: "Crosses allowed", he: "הגבהות ליריבה", s: "allows {v} completed crosses per game", sh: "מאפשרת {v} הגבהות מוצלחות למשחק", f: f1 }
  };
  function metricText(k, v, lang) {
    var m = M[k];
    // a signed metric reads by its sign: "-0.42 fewer" said the opposite of what it meant
    if (m.signed && v < 0) return (lang === "he" ? m.shn : m.sn).replace("{v}", m.f(-v));
    return (lang === "he" ? m.sh : m.s).replace("{v}", m.f(v));
  }

  /* ---------- the club's colours: a two-colour stripe down the hero's edge (LL_INDEX.teamColors) ----------
     a thin light outline keeps a black half (Juventus) visible on the dark card */
  function kitStripe(el) {
    var tc = IDX.teamColors || {}, f = function (s) { return String(s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); };
    var k = tc[team];
    if (!k) for (var t in tc) if (f(t) === f(team)) { k = tc[t]; break; }
    var lum = function (h) {
      var n = parseInt(String(h || "").replace("#", ""), 16);
      if (isNaN(n)) return -1;
      var c = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(function (v) { v /= 255; return v > 0.04045 ? Math.pow((v + 0.055) / 1.055, 2.4) : v / 12.92; });
      return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
    };
    var cs = (k || []).filter(function (c) { return lum(c) >= 0; });   // a near-black half keeps a light outline (team.css)
    el.classList.toggle("tp-kit", cs.length > 0);
    if (cs.length) { el.style.setProperty("--k1", cs[0]); el.style.setProperty("--k2", cs[1] || cs[0]); el.style.setProperty("--k1-ink", lum(cs[0]) > 0.22 ? "#11140f" : "#fff"); }
  }

  /* ---------- hero ---------- */
  function renderHero() {
    var row = (D.standings || []).filter(function (r) { return r.team === team; })[0] || {};
    var T = TP.teams[team] || { formations: [] }, mt = T.metrics || {};
    var form = (row.form || []).map(function (r) { return '<i class="tp-form ' + (r === "W" ? "w" : r === "L" ? "l" : "d") + '">' + r + "</i>"; }).join("");
    var kpi = function (v, en, he) { return '<div class="tp-kpi"><b>' + v + "</b>" + bi(en, he) + "</div>"; };
    kitStripe(document.getElementById("tpHero"));
    document.getElementById("tpHero").innerHTML =
      '<div class="tp-id">' + crest(team, 64) + "<div><h2>" + esc(team) + "</h2>" +
      '<div class="tp-sub">' + bi("Season", "עונה") + " " + esc(season.replace("-", "/")) +
      (T.formations[0] ? " · " + bi("Usual shape", "מערך קבוע") + " <b>" + esc(T.formations[0][0]) + "</b>" : "") + "</div>" +
      '<div class="tp-formrow">' + form + "</div></div></div>" +
      '<div class="tp-kpis">' +
      (!CUP ? kpi("#" + (row.rank || "–"), "Position", "מקום")
        : row.group ? kpi(esc(row.group) + row.grank, "Group · place", "בית · מקום") : kpi("#" + (row.rank || "–"), "League phase", "שלב הליגה")) +
      kpi(row.Pts != null ? row.Pts : "–", !CUP ? "Points" : row.group ? "Group points" : "League-phase pts",
        !CUP ? "נקודות" : row.group ? "נקודות בבית" : "נקודות בשלב הליגה") +
      kpi((row.W || 0) + "-" + (row.D || 0) + "-" + (row.L || 0), "W-D-L", "נ-ת-ה") +
      kpi((row.GF || 0) + ":" + (row.GA || 0), "Goals", "שערים") +
      kpi(mt.xg ? f2(mt.xg[0]) : "–", "xG / game", "xG למשחק") +
      kpi(mt.xga ? f2(mt.xga[0]) : "–", "xGA / game", "xGA למשחק") +
      "</div>";
  }

  /* ---------- the next three matches, each with the preview's odds (match_preview.js) ---------- */
  function renderNext() {
    var host = document.getElementById("tpNext");
    if (!host) return;
    var MP = window.MATCH_PREVIEW;
    var up = (D.matches || []).filter(function (m) { return !m.played && (m.home === team || m.away === team); })
      .sort(function (a, b) { return String(a.kickoff || a.date).localeCompare(String(b.kickoff || b.date)); }).slice(0, 3);
    if (!up.length) { host.innerHTML = ""; return; }
    var cards = up.map(function (m) {
      var home = m.home === team, opp = home ? m.away : m.home, M = null;
      try { M = MP && MP.odds(m, D); } catch (e) { M = null; }
      var d = new Date(m.kickoff || m.date), ok = !isNaN(d);
      var ds = ok ? d.toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" }) : String(m.date || "");
      var ts = ok && m.kickoff ? d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", hourCycle: "h23" }) : "";
      var odds = "";
      if (M) {
        var w = home ? M.home : M.away, l = home ? M.away : M.home, pc = function (x) { return Math.round(x * 100) + "%"; };
        var cc = window.RS_CLUB_COLOURS ? window.RS_CLUB_COLOURS.pair(team, opp, host) : { h: ACC, a: BLUE };
        odds = '<div class="tp-nx-bar"><i style="flex:' + w.toFixed(3) + ";background:" + cc.h + '"></i><i class="d" style="flex:' + M.draw.toFixed(3) +
          '"></i><i style="flex:' + l.toFixed(3) + ";background:" + cc.a + '"></i></div>' +
          '<div class="tp-nx-o"><span>' + bi("Win " + pc(w), "ניצחון " + pc(w)) + "</span><span>" + bi("Draw " + pc(M.draw), "תיקו " + pc(M.draw)) +
          "</span><span>" + bi("Loss " + pc(l), "הפסד " + pc(l)) + "</span></div>";
      }
      return '<a class="tp-nx" href="match.html?season=' + encodeURIComponent(season) + "&id=" + encodeURIComponent(m.id) + '">' +
        '<div class="tp-nx-meta">' + esc(ds) + (ts ? " · " + esc(ts) : "") + (m.matchday ? " · " + bi("MD " + m.matchday, "מחזור " + m.matchday) : "") + "</div>" +
        '<div class="tp-nx-opp">' + crest(opp, 28) + "<b>" + esc(opp) + "</b>" + (home ? bi("home", "בית", "em") : bi("away", "חוץ", "em")) + "</div>" + odds + "</a>";
    }).join("");
    host.innerHTML = '<h2 class="tp-h">' + bi("Next matches", "המשחקים הבאים") + '</h2><div class="tp-nx-row">' + cards + "</div>";
  }

  /* ---------- full club reports written by hand (season -> club -> page). A pilot: one club so far ---------- */
  var REPORTS = { "2026-27": {      // club -> [address, Hebrew name, does it name players to sign]
    "Barcelona": ["https://rshiri.github.io/reports/barcelona/", "ברצלונה", true],
    "Arsenal": ["https://rshiri.github.io/reports/arsenal/", "ארסנל", false] } };
  function renderFull() {
    var r = (REPORTS[season] || {})[team];
    document.getElementById("tpFull").innerHTML = !r ? "" : '<a href="' + esc(r[0]) + '" target="_blank" rel="noopener">' + (r[2] ? bi("The longer report on " + team + ", with what to buy (opens a page of its own)", "הדוח הארוך על " + r[1] + ", כולל את מי להחתים (באנגלית, בדף נפרד)")
      : bi("The same report on " + team + " as a page of its own", "אותו דוח על " + r[1] + " בדף נפרד (באנגלית)")) + "</a>";
  }

  /* ---------- the two views, and the tactical file of the club (../pv/tactics/, tools/tactics.py) ---------- */
  var TAC = {}, TAC_LOAD = 0;
  function comp() { return location.pathname.split("/").slice(-2)[0]; }
  function setView(v, jump) {
    view = v;
    document.getElementById("tpOver").hidden = !!v; document.getElementById("tpTac").hidden = !v;
    Array.prototype.forEach.call(document.querySelectorAll("#tpViews button"), function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-view") === v ? "true" : "false"); });
    writeHash();
    if (jump) { var e = document.getElementById("tpViews"); if (e.getBoundingClientRect().top < 0) e.scrollIntoView(); }
  }
  function renderNav() {
    var nav = document.getElementById("ttNav");
    nav.innerHTML = Array.prototype.filter.call(document.querySelectorAll("#tpTac > section[data-nav]"), function (x) { return !x.hidden && getComputedStyle(x).display !== "none"; }).map(function (x) {
      return '<button type="button" data-to="' + x.id + '">' + bi(x.getAttribute("data-nav"), x.getAttribute("data-nav-he")) + "</button>";
    }).join("");
  }
  function renderTactics() {
    if (!window.LL_TAC) {
      if (!TAC_LOAD) { TAC_LOAD = 1; load("../pv/tactics/" + comp() + ".js", function () { window.LL_TAC = window.LL_TAC || {}; renderTactics(); }); }
      return;
    }
    var slug = (window.LL_TAC[season] || {})[team], k = season + "/" + slug, d = slug && TAC[k];
    if (slug && !(k in TAC)) {
      TAC[k] = null;
      load("../pv/tactics/" + comp() + "/" + k + ".js", function () { TAC[k] = window.LL_TAC_ONE || null; window.LL_TAC_ONE = null; if (TAC[k]) TAC[k].season = season; renderTactics(); });
      return;
    }
    Array.prototype.forEach.call(document.querySelectorAll(".tt-new"), function (x) { x.hidden = !d; });
    var b = document.getElementById("ttBrief");
    b.hidden = !d; b.innerHTML = d ? window.LL_TACTICS.brief(d) : "";
    if (d) window.LL_TACTICS.draw(d, { link: profUrl }); else window.LL_TACTICS.clear();
    renderNav();
  }

  /* ---------- season story: team_story.js (shared with the UCL team page) ---------- */
  function renderStory() {
    var host = document.getElementById("tpStory");
    if (host && window.TEAM_STORY) window.TEAM_STORY(host, D, team, { cup: CUP });
  }

  /* ---------- scouting report ---------- */
  function renderReport() {
    var T = TP.teams[team], mt = T.metrics || {}, n = TP.n || 20, L = TP.league || {};
    var keys = Object.keys(M).filter(function (k) { return mt[k]; });
    var strong = keys.filter(function (k) { return mt[k][1] <= 3; }).sort(function (a, b) { return mt[a][1] - mt[b][1]; }).slice(0, 5);
    // weaknesses: the league's bottom 3, and also metrics well below the club's OWN level (5+ places under its
    // median rank and in the bottom half), so a top side's soft spots show too, not only a bottom side's
    var ranks = keys.map(function (k) { return mt[k][1]; }).sort(function (a, b) { return a - b; });
    var med = ranks.length ? ranks[Math.floor((ranks.length - 1) / 2)] : n / 2;
    var relCut = Math.max(Math.ceil(n / 2), med + 5);
    // ...and clearly worse than the league average (half a standard deviation or more), so a metric where
    // the club sits right on the average is not called a weakness
    function badGap(k) {
      var vals = [], best = null;
      Object.keys(TP.teams).forEach(function (t) {
        var q = (TP.teams[t].metrics || {})[k];
        if (q && q[0] != null) { vals.push(q[0]); if (q[1] === 1) best = q[0]; }
      });
      if (vals.length < 4 || best == null) return 1;
      var mean = vals.reduce(function (a, b) { return a + b; }, 0) / vals.length;
      var sd = Math.sqrt(vals.reduce(function (a, b) { return a + (b - mean) * (b - mean); }, 0) / vals.length);
      if (!sd) return 0;
      return (mean - mt[k][0]) * (best >= mean ? 1 : -1) / sd;
    }
    function isRel(k) { return mt[k][1] < n - 2 && mt[k][1] >= relCut && badGap(k) >= 0.5; }
    var weak = keys.filter(function (k) { return mt[k][1] >= n - 2 || isRel(k); }).sort(function (a, b) { return mt[b][1] - mt[a][1]; }).slice(0, 5);
    // attack against defence: which side of the game carries the club
    var AT = ["xg", "gf", "shots", "finish", "box"], DF = ["xga", "ga", "shotsA", "bigA", "keep"];
    function avgRank(list) { var q = list.filter(function (k) { return mt[k]; }); return q.length ? q.reduce(function (t, k) { return t + mt[k][1]; }, 0) / q.length : null; }
    var ra = avgRank(AT), rd = avgRank(DF), balance = "";
    if (ra != null && rd != null && Math.abs(ra - rd) >= 3) {
      var row0 = (D.standings || []).filter(function (r) { return r.team === team; })[0] || {}, pos = row0.rank;
      var defFirst = rd < ra, lo = Math.round(Math.max(ra, rd)), hi = Math.round(Math.min(ra, rd));
      balance = '<p class="tp-balance" data-he="' + esc((defFirst ? "ההגנה סוחבת את הקבוצה: מדדי ההגנה במקום " + hi + " בממוצע, מדדי ההתקפה רק במקום " + lo + "." : "ההתקפה סוחבת את הקבוצה: מדדי ההתקפה במקום " + hi + " בממוצע, מדדי ההגנה רק במקום " + lo + ".") +
          (pos && pos <= 4 && defFirst ? " לקבוצה במקום ה־" + pos + ", ההתקפה לא מספיק קטלנית." : "")) + '">' +
        esc((defFirst ? "The defence carries this side: its defensive metrics rank " + hi + " on average, its attacking ones only " + lo + "." : "The attack carries this side: its attacking metrics rank " + hi + " on average, its defensive ones only " + lo + ".") +
          (pos && pos <= 4 && defFirst ? " For a side in " + ordinal(pos) + " place, the attack is not as sharp as the position suggests." : "")) + "</p>";
    }
    function item(k, good) {
      var v = mt[k][0], r = mt[k][1], rel = !good && isRel(k);
      return '<li class="' + (good ? "pos" : "neg") + '"><span class="tp-rank">' + (good ? "#" + r : "#" + r) + "</span><div><b>" + bi(M[k].en, M[k].he) + "</b>" +
        '<span class="tp-sent" data-he="' + esc(metricText(k, v, "he") + " (" + LGA[1] + " " + M[k].f(L[k]) + ")") + '">' +
        esc(metricText(k, v, "en") + " (" + LGA[0] + " " + M[k].f(L[k]) + ")") + "</span>" +
        (rel ? '<span class="tp-rel" data-he="' + esc("מתחת לרמה של הקבוצה עצמה (בדרך כלל סביב מקום " + med + ")") + '">' + esc("below the club's own level (usually around " + ordinal(med) + ")") + "</span>" : "") + "</div></li>";
    }
    var none = function (en, he) { return '<li class="none">' + bi(en, he) + "</li>"; };
    var cols = '<div class="tp-sw"><h3 class="pos">' + bi("Strengths", "חוזקות") + "</h3><ul>" +
      (strong.length ? strong.map(function (k) { return item(k, true); }).join("") : (CUP ? none("No metric in the top 3 of the competition.", "אין מדד בין 3 הטובים בתחרות.") : none("No metric in the league's top 3.", "אין מדד בין 3 הטובים בליגה."))) +
      '</ul></div><div class="tp-sw"><h3 class="neg">' + bi("Weaknesses", "חולשות") + "</h3><ul>" +
      (weak.length ? weak.map(function (k) { return item(k, false); }).join("") : none("No metric in the league's bottom 3 or far below the club's own level.", "אין מדד בין 3 החלשים בליגה או הרחק מתחת לרמה של הקבוצה.")) + "</ul></div>";
    // full ranking strip: every metric, rank 1 (left) .. 20 (right)
    var strip = keys.sort(function (a, b) { return mt[a][1] - mt[b][1]; }).map(function (k) {
      var r = mt[k][1], pct = (r - 1) / Math.max(1, n - 1) * 100, cls = r <= 3 ? "pos" : r >= n - 2 ? "neg" : "";
      return '<div class="tp-rk"><span class="tp-rk-l">' + bi(M[k].en, M[k].he) + '</span><span class="tp-rk-v">' + (M[k].signed && mt[k][0] > 0 ? "+" : "") + M[k].f(mt[k][0]) +
        '</span><div class="tp-rk-track"><i class="' + cls + '" style="left:' + pct.toFixed(1) + '%"></i></div><span class="tp-rk-n">#' + r + "</span></div>";
    }).join("");
    document.getElementById("tpReport").innerHTML = balance + '<div class="tp-sw-wrap">' + cols + "</div>" +
      '<details class="tp-all"><summary>' + (CUP ? bi("Every metric, ranked (1 = best in the competition)", "כל המדדים, מדורגים (1 = הטוב בתחרות)") : bi("Every metric, ranked (1 = best in the league)", "כל המדדים, מדורגים (1 = הטוב בליגה)")) + '</summary><div class="tp-rks">' + strip + "</div></details>";
  }

  /* ---------- probable XI on a vertical pitch ---------- */
  var LINE_Y = { GK: 8.2, D: 26, DM: 40, M: 53, AM: 68, F: 84 };
  function lineOf(code) {
    if (code === "GK") return "GK";
    if (/^D[RCL]$/.test(code)) return "D";
    if (code === "DMC") return "DM";
    if (/^(M[RCL]|DM[RL])$/.test(code)) return "M";
    if (/^AM/.test(code)) return "AM";
    return "F";
  }
  function sideRank(code) { return /L$/.test(code) ? 0 : /R$/.test(code) ? 2 : 1; }
  function pitchSvg(W, H, inner, half) {
    var s = '<svg viewBox="0 0 ' + W + " " + H + '" class="tp-pitch" role="img">' +
      '<rect x="0" y="0" width="' + W + '" height="' + H + '" class="tp-turf"/>';
    if (!half) {
      s += '<rect x="2" y="2" width="' + (W - 4) + '" height="' + (H - 4) + '" class="tp-ln"/>' +
        '<line x1="2" y1="' + H / 2 + '" x2="' + (W - 2) + '" y2="' + H / 2 + '" class="tp-ln"/>' +
        '<circle cx="' + W / 2 + '" cy="' + H / 2 + '" r="9" class="tp-ln"/>' +
        '<rect x="' + (W / 2 - 20) + '" y="2" width="40" height="16" class="tp-ln"/>' +
        '<rect x="' + (W / 2 - 20) + '" y="' + (H - 18) + '" width="40" height="16" class="tp-ln"/>';
    }
    return s + inner + "</svg>";
  }
  function renderXI() {
    var T = TP.teams[team], xi = T.xi || [];
    if (!xi.length) { document.getElementById("tpXI").innerHTML = '<div class="empty"><b>' + bi("No line-ups yet", "עדיין אין הרכבים") + "</b></div>"; return; }
    var W = 68, H = 105, lines = {}, pics = {};
    ((window.LL_PLAYERS || {})[season] || []).forEach(function (p) { if (p.team === team) pics[p.name] = p.photo; });
    function role(p) { return p.role || p.pos; }
    xi.forEach(function (p) { (lines[lineOf(role(p))] = lines[lineOf(role(p))] || []).push(p); });
    var hasDM = !!lines.DM, g = "";
    Object.keys(lines).forEach(function (ln) {
      var arr = lines[ln];
      var yy = LINE_Y[ln] + (ln === "M" && !hasDM ? -5 : 0);
      // across: the player's real average width (y 100 = the club's left = screen left),
      // falling back to the code's side; then pushed apart so names never collide
      var xs = arr.map(function (p) {
        return p.ap ? 7 + (W - 14) * (100 - p.ap[1]) / 100 : W / 2 + (sideRank(role(p)) - 1) * 22;
      });
      var order = arr.map(function (_, i) { return i; }).sort(function (a, b) { return xs[a] - xs[b]; });
      var gap = arr.length >= 5 ? 13 : arr.length === 4 ? 15 : 18;
      for (var k = 1; k < order.length; k++) xs[order[k]] = Math.max(xs[order[k]], xs[order[k - 1]] + gap);
      var over = xs[order[order.length - 1]] - (W - 7);
      if (over > 0) order.forEach(function (i) { xs[i] -= over; });
      for (k = order.length - 2; k >= 0; k--) xs[order[k]] = Math.min(xs[order[k]], xs[order[k + 1]] - gap);
      var under = 7 - xs[order[0]];
      if (under > 0) order.forEach(function (i) { xs[i] += under; });
      // the back line also shows depth: a full-back who lives in midfield sits higher
      var dmean = 0, nd = 0;
      if (ln === "D") arr.forEach(function (p) { if (p.ap) { dmean += p.ap[0]; nd++; } });
      dmean = nd ? dmean / nd : 0;
      arr.forEach(function (p, i) {
        var x = xs[i], lift = ln === "D" && p.ap && nd ? Math.max(-2.5, Math.min(8, (p.ap[0] - dmean) * 0.8)) : 0;
        var y = H - (yy + lift) * H / 100;
        var tagW = role(p).length * 1.35 + 1.5, tagX = Math.min(x + 2.2, W - 1 - tagW);      // the position, on the picture's corner
        var parts = p.name.split(" "), last = parts[parts.length - 1];
        // "Vinicius Junior" / "Ze Neto": the suffix is not the name people use
        if (parts.length > 1 && /^(junior|jr\.?|filho|neto|sobrinho)$/i.test(last)) last = parts[0];
        var info = esc(p.name) + " · " + esc(role(p)) + (role(p) !== p.pos ? " (WhoScored: " + esc(p.pos) + ")" : "") +
          " · " + p.slot + "/" + T.formations[0][1] + (p.ap ? " · avg position " + p.ap[0] + " / " + p.ap[1] : "");
        g += '<a href="' + esc(profUrl(p.name)) + '"><g class="tp-pl' + (role(p) !== p.pos ? " moved" : "") + '" data-tip="' + info + '"><circle cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="5"/>' +
          '<image href="' + esc(window.RS_ART.src(pics[p.name], team, { season: season })) + '" x="' + (x - 4.7).toFixed(1) + '" y="' + (y - 4.7).toFixed(1) + '" width="9.4" height="9.4" style="clip-path:circle(50%)"/>' +
          '<rect x="' + tagX.toFixed(1) + '" y="' + (y - 5.6).toFixed(1) + '" width="' + tagW.toFixed(1) + '" height="2.9" rx=".6" class="tp-rolebg"/>' +
          '<text x="' + (tagX + tagW / 2).toFixed(1) + '" y="' + (y - 3.4).toFixed(1) + '" class="tp-pos">' + esc(role(p)) + "</text>" +
          '<text x="' + x.toFixed(1) + '" y="' + (y + 8).toFixed(1) + '" class="tp-name">' + esc(last) + "</text></g></a>";
      });
    });
    g += '<text x="4" y="8" class="tp-shape">' + esc(T.formations[0][0]) + "</text>";
    document.getElementById("tpXI").innerHTML = pitchSvg(W, H, g);
    var total = T.formations.reduce(function (a, f) { return a + f[1]; }, 0);
    document.getElementById("tpShapes").innerHTML = '<div class="tp-shapes-h">' + bi("Shapes used", "מערכים ששימשו") + "</div>" +
      T.formations.map(function (f) {
        return '<div class="tp-shape-row"><b>' + esc(f[0]) + '</b><div class="tp-bar"><i style="width:' + (f[1] / total * 100).toFixed(1) + '%"></i></div><span>' + f[1] + "</span></div>";
      }).join("");
    document.getElementById("tpStarters").innerHTML = "<table class='rank'><thead><tr><th>#</th><th class='team'>" + bi("Player", "שחקן") +
      "</th><th>" + bi("Pos", "עמדה") + "</th><th>" + bi("Starts", "פתיחות") + "</th><th>" + bi("Mins", "דקות") + "</th><th>" + bi("G", "ש") + "</th><th>" + bi("A", "ב") + "</th></tr></thead><tbody>" +
      T.starters.map(function (p, i) {
        var inXI = xi.some(function (q) { return q.name === p.name; });
        return "<tr" + (inXI ? " class='tp-inxi'" : "") + "><td class='pos'>" + (i + 1) + "</td><td class='team'><a class='plink' href='" + esc(profUrl(p.name)) + "'>" + esc(p.name) + "</a></td><td" + (p.role && p.role !== p.pos ? " class='tp-moved' title='WhoScored: " + esc(p.pos) + "'" : "") + ">" + esc(p.role || p.pos) +
          "</td><td class='pts'>" + p.starts + "</td><td>" + p.mins + "</td><td>" + p.g + "</td><td>" + p.a + "</td></tr>";
      }).join("") + "</tbody></table>";
  }

  /* ---------- goal maps (shooter's frame: x 50..100 toward goal, y 100 = shooter's left) ---------- */
  var SIT = { open: ["Open play", "משחק פתוח", ACC], fast: ["Counter-attack", "מתפרצת", BLUE], set: ["Set piece", "מצב נייח", "#ffb020"], pen: ["Penalty", "פנדל", RED] };
  var ZONE = { six: ["Six-yard box", "רחבת 5"], boxC: ["Box · central", "רחבה · מרכז"], boxW: ["Box · wide", "רחבה · צדדים"], out: ["Outside the box", "מחוץ לרחבה"] };
  function goalMap(hostId, goals, shots, conceded) {
    var W = 68, H = 52.5;
    function X(y) { return (100 - y) / 100 * W; }
    function Y(x) { return (100 - x) / 50 * H; }
    var g = '<rect x="1" y="0" width="' + (W - 2) + '" height="' + (H - 1) + '" class="tp-ln"/>' +
      '<rect x="' + X(78.9) + '" y="0" width="' + (X(21.1) - X(78.9)) + '" height="' + Y(83) + '" class="tp-ln"/>' +
      '<rect x="' + X(63.2) + '" y="0" width="' + (X(36.8) - X(63.2)) + '" height="' + Y(94.2) + '" class="tp-ln"/>' +
      '<rect x="' + (W / 2 - 3.7) + '" y="-1.2" width="7.4" height="1.6" class="tp-goal"/>';
    (shots || []).forEach(function (s) {
      if (s[3]) return;
      g += '<circle cx="' + X(s[1]).toFixed(1) + '" cy="' + Y(s[0]).toFixed(1) + '" r="' + (0.5 + Math.sqrt(s[2]) * 2.2).toFixed(2) + '" class="tp-shot"/>';
    });
    goals.forEach(function (r) {
      var c = SIT[r[4]] || SIT.open;
      g += '<circle cx="' + X(r[1]).toFixed(1) + '" cy="' + Y(r[0]).toFixed(1) + '" r="1.6" fill="' + c[2] + '" class="tp-gdot" data-tip="' +
        esc((r[3] || "?") + " · " + r[2] + "′ · " + c[0] + (r[5] ? " · header" : "")) + '"/>';
    });
    // flank labels in the defending (conceded) or attacking (scored) club's own frame
    var lft = conceded ? ["their right", "הימין שלה"] : ["their left", "השמאל שלה"], rgt = conceded ? ["their left", "השמאל שלה"] : ["their right", "הימין שלה"];
    var who = conceded ? ["Own goal", "השער שלה"] : ["Opponent goal", "שער היריבה"];
    g += '<text x="2.5" y="' + (H - 3) + '" class="tp-mlab" data-he="' + lft[1] + '">' + lft[0] + "</text>" +
      '<text x="' + (W - 2.5) + '" y="' + (H - 3) + '" class="tp-mlab end" data-he="' + rgt[1] + '">' + rgt[0] + "</text>" +
      '<text x="' + W / 2 + '" y="' + (H - 3) + '" class="tp-mlab mid" data-he="' + who[1] + ' ↑">' + who[0] + " ↑</text>";
    document.getElementById(hostId).innerHTML = '<svg viewBox="0 -2 ' + W + " " + (H + 2) + '" class="tp-pitch half" role="img"><rect x="0" y="-2" width="' + W + '" height="' + (H + 2) + '" class="tp-turf"/>' + g + "</svg>" +
      '<div class="tp-legend">' + Object.keys(SIT).map(function (k) { return '<span><i style="background:' + SIT[k][2] + '"></i>' + bi(SIT[k][0], SIT[k][1]) + "</span>"; }).join("") +
      (shots ? '<span><i class="ring"></i>' + bi("Shot, no goal (size = xG)", "בעיטה בלי שער (גודל = xG)") + "</span>" : "") + "</div>";
  }
  function sumBlock(hostId, sum, total, leagueSum, conceded) {
    function bars(obj, defs, lg) {
      return Object.keys(defs).map(function (k) {
        var v = obj[k] || 0, pct = total ? v / total * 100 : 0, lp = lg ? lg[k] : null;
        return '<div class="tp-zrow"><span class="tp-zl">' + bi(defs[k][0], defs[k][1]) + '</span><div class="tp-bar ' + (conceded ? "neg" : "") + '"><i style="width:' + pct.toFixed(1) + '%"></i>' +
          (lp != null ? '<em style="left:' + lp.toFixed(1) + '%"></em>' : "") + '</div><span class="tp-zv">' + v + " · " + Math.round(pct) + "%</span></div>";
      }).join("");
    }
    var sitDefs = {}; Object.keys(SIT).forEach(function (k) { sitDefs[k] = SIT[k]; });
    var html = '<div class="tp-sum-total"><b>' + total + "</b> " + (conceded ? bi("goals conceded", "שערים שנספגו") : bi("goals scored", "שערים שנכבשו")) +
      " · <b>" + (sum.head || 0) + "</b> " + bi("headers", "בראש") + gapNote(total, conceded) + "</div>" +
      '<h3 class="tp-h4">' + bi("By zone", "לפי אזור") + "</h3>" + bars(sum.zone || {}, ZONE, leagueSum.zone) +
      '<h3 class="tp-h4">' + bi("By situation", "לפי מצב") + "</h3>" + bars(sum.sit || {}, sitDefs, leagueSum.sit) +
      '<p class="tp-note">' + (CUP ? bi("Thin mark = share across every club.", "הקו הדק = החלק בכל המועדונים.") : bi("Thin mark = league-wide share.", "הקו הדק = החלק בכל הליגה.")) + "</p>";
    document.getElementById(hostId).innerHTML = html;
  }
  // the table counts own goals and games without event data; the maps don't: say why the totals differ
  function gapNote(total, conceded) {
    var row = (D.standings || []).filter(function (r) { return r.team === team; })[0];
    if (!row) return "";
    var inTable = conceded ? row.GA : row.GF, d = inTable - total;
    if (!(d > 0)) return "";
    var all = (TP.teams[team].mp || 0) >= row.P;
    var en = all ? (d === 1 ? "1 own goal" : d + " own goals") + (conceded ? "" : " by opponents") + " not shown"
                 : d + " more in games without event data or own goals";
    var heT = all ? (d === 1 ? "שער עצמי אחד" : d + " שערים עצמיים") + (conceded ? "" : " של היריבות") + " לא מוצגים"
                  : "עוד " + d + " במשחקים בלי נתוני אירועים או שערים עצמיים";
    return ' <span class="tp-gap">(' + bi("table: " + inTable + "; " + en, "בטבלה: " + inTable + "; " + heT) + ")</span>";
  }
  function leagueShares(key) {
    var z = {}, s = {}, tz = 0;
    Object.keys(TP.teams).forEach(function (t) {
      var x = TP.teams[t][key];
      Object.keys(x.zone || {}).forEach(function (k) { z[k] = (z[k] || 0) + x.zone[k]; tz += x.zone[k]; });
      Object.keys(x.sit || {}).forEach(function (k) { s[k] = (s[k] || 0) + x.sit[k]; });
    });
    Object.keys(z).forEach(function (k) { z[k] = z[k] / tz * 100; });
    Object.keys(s).forEach(function (k) { s[k] = s[k] / tz * 100; });
    return { zone: z, sit: s };
  }

  /* ---------- flanks ---------- */
  function renderFlanks() {
    var T = TP.teams[team];
    function share(o) { var t = (o.L || 0) + (o.C || 0) + (o.R || 0) || 1; return { L: (o.L || 0) / t * 100, C: (o.C || 0) / t * 100, R: (o.R || 0) / t * 100, n: t }; }
    function lg(kind) { var s = { L: 0, C: 0, R: 0 }; Object.keys(TP.teams).forEach(function (t) { var c = TP.teams[t].channels[kind]; s.L += c.L || 0; s.C += c.C || 0; s.R += c.R || 0; }); return share(s); }
    function block(kind, title, he, neg) {
      var me = share(T.channels[kind]), L = lg(kind), mp = T.mp || 1;
      var defs = [["L", "Left", "שמאל"], ["C", "Centre", "מרכז"], ["R", "Right", "ימין"]];
      var top = defs.slice().sort(function (a, b) { return (me[b[0]] - L[b[0]]) - (me[a[0]] - L[a[0]]); })[0];
      var diff = me[top[0]] - L[top[0]];
      var verdict = kind === "made"
        ? (diff > 3 ? ["Uses the " + top[1].toLowerCase() + " more than the league: " + Math.round(me[top[0]]) + "% of its entries (league " + Math.round(L[top[0]]) + "%).",
                      "משתמשת ב" + top[2] + " יותר מהליגה: " + Math.round(me[top[0]]) + "% מהכניסות שלה (ליגה " + Math.round(L[top[0]]) + "%)."]
                    : ["Balanced across the flanks.", "מאוזנת בין האגפים."])
        : (diff > 3 ? ["Most exposed on its " + top[1].toLowerCase() + ": " + Math.round(me[top[0]]) + "% of what it allows (league " + Math.round(L[top[0]]) + "%).",
                      "הכי חשופה ב" + top[2] + " שלה: " + Math.round(me[top[0]]) + "% ממה שהיא מאפשרת (ליגה " + Math.round(L[top[0]]) + "%)."]
                    : ["No flank stands out as a weak side.", "אין אגף שבולט כחלש."]);
      return '<div class="card tp-flank"><h3>' + bi(title, he) + '</h3><div class="tp-flank-n">' + f1(me.n / mp) + " " + bi("per game", "למשחק") + "</div>" +
        defs.map(function (d) {
          return '<div class="tp-zrow"><span class="tp-zl">' + bi(d[1], d[2]) + '</span><div class="tp-bar ' + (neg ? "neg" : "") + '"><i style="width:' + me[d[0]].toFixed(1) + '%"></i><em style="left:' + L[d[0]].toFixed(1) + '%"></em></div><span class="tp-zv">' + Math.round(me[d[0]]) + "%</span></div>";
        }).join("") + '<p class="tp-verdict" data-he="' + esc(verdict[1]) + '">' + esc(verdict[0]) + "</p></div>";
    }
    document.getElementById("tpFlanks").innerHTML = block("made", "Attack: final-third entries", "התקפה: כניסות לשליש האחרון", false) +
      block("allowed", "Defence: entries allowed", "הגנה: כניסות שהיא מאפשרת", true);
  }

  /* ---------- goal timing + game state (from the season bundle's goal timelines) ---------- */
  var BUCKETS = ["1-15", "16-30", "31-45", "46-60", "61-75", "76-90+"];
  function bucket(min) { return Math.max(0, Math.min(5, Math.floor((Math.max(1, min) - 1) / 15))); }
  function timingTable() {
    var T = {};
    (D.matches || []).forEach(function (m) {
      if (!m.played || !m.gt) return;
      [m.home, m.away].forEach(function (t) { var r = T[t] || (T[t] = { team: t, mp: 0, f: [0, 0, 0, 0, 0, 0], a: [0, 0, 0, 0, 0, 0] }); r.mp++; });
      m.gt.g.forEach(function (ev) {
        var b = bucket(ev[0]), sc = ev[1] === 0 ? m.home : m.away, cd = ev[1] === 0 ? m.away : m.home;
        T[sc].f[b]++; T[cd].a[b]++;
      });
    });
    return T;
  }
  function renderTiming() {
    var TT = timingTable(), me = TT[team];
    var host = document.getElementById("tpTiming");
    if (!me) { host.innerHTML = '<div class="empty"><b>' + bi("No goal timelines yet", "עדיין אין רצפי שערים") + "</b></div>"; return; }
    var teams = Object.keys(TT), lgF = [0, 0, 0, 0, 0, 0], lgMp = 0;
    teams.forEach(function (t) { TT[t].f.forEach(function (v, i) { lgF[i] += v; }); lgMp += TT[t].mp; });
    var avg = lgF.map(function (v) { return v / lgMp * me.mp; });   // league goals per club over the same number of games
    var max = Math.max.apply(null, me.f.concat(me.a, avg)) || 1;
    var H = 150, cols = BUCKETS.map(function (b, i) {
      var hf = me.f[i] / max * H, ha = me.a[i] / max * H, hl = avg[i] / max * H;
      return '<div class="tp-tcol"><div class="tp-tbars" style="height:' + H + 'px">' +
        '<div class="tp-tb f" style="height:' + hf.toFixed(1) + 'px" title="' + me.f[i] + '"><span>' + me.f[i] + "</span></div>" +
        '<div class="tp-tb a" style="height:' + ha.toFixed(1) + 'px" title="' + me.a[i] + '"><span>' + me.a[i] + "</span></div>" +
        '<em style="bottom:' + hl.toFixed(1) + 'px"></em></div><div class="tp-tlab">' + b + "′</div></div>";
    }).join("");
    var net = me.f.map(function (v, i) { return v - me.a[i]; });
    var bestI = net.indexOf(Math.max.apply(null, net)), worstI = net.indexOf(Math.min.apply(null, net));
    var verdict = '<p class="tp-verdict"><span data-he="' + esc("הרבע־שעה החזק: " + BUCKETS[bestI] + "′ (" + (net[bestI] >= 0 ? "+" : "") + net[bestI] + "). החלש: " + BUCKETS[worstI] + "′ (" + (net[worstI] >= 0 ? "+" : "") + net[worstI] + ").") + '">' +
      esc("Strongest quarter-hour: " + BUCKETS[bestI] + "′ (" + (net[bestI] >= 0 ? "+" : "") + net[bestI] + "). Weakest: " + BUCKETS[worstI] + "′ (" + (net[worstI] >= 0 ? "+" : "") + net[worstI] + ").") + "</span></p>";
    host.innerHTML = '<div class="tp-timing">' + cols + '</div><div class="tp-legend"><span><i style="background:' + ACC + '"></i>' + bi("Scored", "כבשה") +
      '</span><span><i style="background:' + RED + '"></i>' + bi("Conceded", "ספגה") + '</span><span><i class="dash"></i>' + (CUP ? bi("All-club average (goals scored)", "ממוצע כל המועדונים (שערים שנכבשו)") : bi("League average (goals scored)", "ממוצע הליגה (שערים שנכבשו)")) + "</span></div>" + verdict;

    // game state: share of match time ahead / level / behind (same maths as the Team Lab table)
    var l = 0, d = 0, tr = 0, len = 0;
    (D.matches || []).forEach(function (m) {
      if (!m.played || !m.gt || !m.gt.len || (m.home !== team && m.away !== team)) return;
      var home = m.home === team, t = 0, diff = 0;
      m.gt.g.forEach(function (ev) {
        var dur = Math.max(0, ev[0] - t), my = home ? diff : -diff;
        if (my > 0) l += dur; else if (my < 0) tr += dur; else d += dur;
        diff += ev[1] === 0 ? 1 : -1; t = Math.max(t, ev[0]);
      });
      var rest = Math.max(0, m.gt.len - t), my2 = home ? diff : -diff;
      if (my2 > 0) l += rest; else if (my2 < 0) tr += rest; else d += rest;
      len += m.gt.len;
    });
    if (len) {
      var pl = l / len * 100, pd = d / len * 100, pt = tr / len * 100;
      document.getElementById("tpState").innerHTML = '<h3 class="tp-h4">' + bi("Match time ahead · level · behind", "זמן משחק ביתרון · בתיקו · בפיגור") + "</h3>" +
        '<div class="gs-bar tp-gs"><i class="gs-lead" style="width:' + pl.toFixed(2) + '%"></i><i class="gs-level" style="width:' + pd.toFixed(2) + '%"></i><i class="gs-trail" style="width:' + pt.toFixed(2) + '%"></i></div>' +
        '<div class="tp-gs-l"><span>' + bi("Ahead", "ביתרון") + " <b>" + Math.round(pl) + "%</b> · " + Math.round(l / me.mp) + "′</span><span>" + bi("Level", "בתיקו") + " <b>" + Math.round(pd) + "%</b> · " + Math.round(d / me.mp) +
        "′</span><span>" + bi("Behind", "בפיגור") + " <b>" + Math.round(pt) + "%</b> · " + Math.round(tr / me.mp) + "′</span></div>";
    }
  }

  /* ---------- wiring ---------- */
  // how the chances are made, for and against (../pv/chances_<key>_<season>.js), against the league per team-game
  function renderChances() {
    var he = window.RS_U.he, host = document.getElementById("tpChances");
    if (!host) return;
    var C = window.RS_U.chances(season, renderChances), K = window.RS_U.CHANCE;
    var o = C && C.t[team];
    if (!o || !o.m) { host.innerHTML = C ? "" : "<div class='empty'>" + bi("Loading…", "טוען…") + "</div>"; return; }
    var per2 = (C.games || 1) * 2;
    function card(side, en, heb) {
      var rows = K.map(function (c) {
        var x = (o[side] || {})[c[0]] || [0, 0, 0], lg = (C.lg[c[0]] || [0, 0, 0])[1] / per2;
        return { c: c, x: x, v: x[1] / o.m, lg: lg };
      });
      var mx = Math.max.apply(null, rows.map(function (r) { return Math.max(r.v, r.lg); })) || 1;
      return "<div class='card tp-ch'><h3>" + bi(en, heb) + "</h3>" + rows.map(function (r) {
        var d = r.v - r.lg, good = side === "f" ? d > 0.02 : d < -0.02, bad = side === "f" ? d < -0.02 : d > 0.02;
        var tip = (he() ? r.c[5] : r.c[4]) + " · " + r.x[0] + (he() ? " בעיטות, " : " shots, ") + r.x[1].toFixed(1) + " xG, " + r.x[2] + (he() ? " שערים" : " goals") +
          (he() ? " · ממוצע הליגה " : " · league average ") + r.lg.toFixed(2);
        return "<div class='tp-ch-row' data-tip='" + esc(tip) + "'><span class='tp-ch-k'><i style='background:" + r.c[3] + "'></i>" + bi(r.c[1], r.c[2]) + "</span>" +
          "<span class='tp-ch-bar'><b style='width:" + (r.v / mx * 100).toFixed(1) + "%;background:" + r.c[3] + "'></b><em style='inset-inline-start:" + (r.lg / mx * 100).toFixed(1) + "%'></em></span>" +
          "<span class='tp-ch-v" + (good ? " up" : bad ? " dn" : "") + "'>" + r.v.toFixed(2) + "</span></div>";
      }).join("") + "</div>";
    }
    // the style in one line: the types it leans on and avoids most, as shares of its xG against the league's
    var st = window.RS_U.chanceStyle(C, team, "f").slice().sort(function (a, b) { return b[1] - a[1]; });
    function nm(x) { return esc(he() ? x[0][2] : x[0][1].toLowerCase()) + " (" + (x[1] >= 0 ? "+" : "−") + Math.abs(x[1]).toFixed(0) + ")"; }
    var line = "<p class='tp-ch-style'>" + (he() ? "הסגנון: נשענת יותר מהליגה על " : "Style: leans more than the league on ") + "<b>" + nm(st[0]) + "</b>" +
      (st[1][1] > 1.5 ? (he() ? " ועל " : " and ") + "<b>" + nm(st[1]) + "</b>" : "") + (he() ? ", ופחות על " : ", less on ") + "<b>" + nm(st[st.length - 1]) + "</b>" +
      (he() ? ". נקודות אחוז מה־xG שלה, בלי פנדלים." : ". Points of its non-penalty xG share.") + "</p>";
    host.innerHTML = line + card("f", "Created, xG per game", "יצרה, xG למשחק") + card("a", "Allowed, xG per game", "אפשרה, xG למשחק");
  }

  // what the goalkeeper does with the ball (../pv/keeper_<key>.js, tools/keeper_play.py): shares of all his passes, and what the
  // long kicks lead to. The file has only the seasons with data, so the section stays hidden for the others.
  var KP_LOAD = 0;
  function renderKeeper() {
    var box = document.getElementById("tpKeeper"), wrap = document.getElementById("tpKeeperBox"), he = window.RS_U.he();
    if (!box) return;
    if (!window.LL_KP) {
      if (!KP_LOAD) { KP_LOAD = 1; load("../pv/keeper_" + location.pathname.split("/").slice(-2)[0] + ".js", function () { if (window.LL_KP) { renderKeeper(); renderNav(); } }); }
      wrap.hidden = true; return;
    }
    var S = window.LL_KP[season] || {}, o = S[team];
    wrap.hidden = !o;
    if (!o) return;
    var sum = function (t) { return t.d + t.m + t.x + t.h + t.l; }, names = Object.keys(S), L = {};
    names.forEach(function (t) { ["d", "m", "x", "h", "l", "hw", "k", "kn", "g"].forEach(function (k) { L[k] = (L[k] || 0) + S[t][k]; }); L.len = (L.len || 0) + S[t].len * (S[t].h + S[t].l); });
    var pct = function (a, b) { return b ? a / b * 100 : 0; };
    var rank = function (f) { var v = f(o); return 1 + names.filter(function (t) { return f(S[t]) > v + 1e-9; }).length; };
    var ROWS = [["d", "To a defender", "לשחקן הגנה", "#5cc46b", "Completed to a defender, at any distance", "מסירה מוצלחת לשחקן הגנה, מכל מרחק"],
      ["m", "Short to midfield or attack", "קצר לקישור או להתקפה", "#4aa3ff", "Completed, under 32 metres", "מסירה מוצלחת, עד 32 מטר"],
      ["h", "Long, into a header duel", "ארוך, למאבק אווירי", "#ff9d3d", "The next touch is two players jumping for it", "הנגיעה הבאה היא שני שחקנים שקופצים לכדור"],
      ["l", "Long, no duel", "ארוך, בלי מאבק", "#a7adb8", "Controlled, headed away freely or out of play", "נשלט, הורחק בלי מאבק או יצא החוצה"],
      ["x", "Short and lost", "קצר ואבד", "#ff5470", "A failed pass under 32 metres", "מסירה שלא הצליחה, עד 32 מטר"]];
    var n = sum(o), N = sum(L), mx = Math.max.apply(null, ROWS.map(function (r) { return Math.max(pct(o[r[0]], n), pct(L[r[0]], N)); })) || 1;
    var one = "<div class='card tp-ch'><h3>" + bi("Share of his passes", "חלק מהמסירות שלו") + "</h3>" + ROWS.map(function (r) {
      var v = pct(o[r[0]], n), l = pct(L[r[0]], N);
      return "<div class='tp-ch-row' data-tip='" + esc((he ? r[5] : r[4]) + " · " + o[r[0]] + (he ? " מסירות · ממוצע הליגה " : " passes · league average ") + l.toFixed(0) + "%") + "'><span class='tp-ch-k'><i style='background:" + r[3] + "'></i>" + bi(r[1], r[2]) + "</span>" +
        "<span class='tp-ch-bar'><b style='width:" + (v / mx * 100).toFixed(1) + "%;background:" + r[3] + "'></b><em style='inset-inline-start:" + (l / mx * 100).toFixed(1) + "%'></em></span><span class='tp-ch-v'>" + v.toFixed(0) + "%</span></div>";
    }).join("") + "<p class='tp-note'>" + bi(n + " passes in " + o.g + " matches.", n + " מסירות ב־" + o.g + " משחקים.") + "</p></div>";
    var row = function (en, h, v, l, unit, d) {      // coloured only where more is clearly better, and there is enough of it
      var cls = d ? (v > l * 1.1 ? " up" : v < l * 0.9 ? " dn" : "") : "";
      return "<div class='tp-win-row'><span>" + bi(en, h) + "</span><b class='" + cls + "'>" + v.toFixed(0) + unit + "</b><small>" + (he ? "ליגה " : "league ") + l.toFixed(0) + unit + "</small></div>";
    };
    var few = o.h < 20, tg = o.t.filter(function (t) { return t[1] > 1; }).slice(0, 3);
    var two = "<div class='card tp-wins-side'><h3>" + bi("After the long kicks", "אחרי הבעיטות הארוכות") + "</h3>" +
      row("Header duels won", "מאבקים אוויריים שהקבוצה ניצחה", pct(o.hw, o.h), pct(L.hw, L.h), "%", !few) +
      row("Has the ball next", "הכדור נשאר אצלה", pct(o.k, o.kn), pct(L.k, L.kn), "%", o.kn >= 40) +
      row("Average length", "אורך ממוצע", o.len, L.len / (L.h + L.l || 1), he ? " מ'" : " m", false) +
      (tg.length ? "<p class='tp-kp-t'>" + bi("Who goes up for them:", "מי עולה לכדורים האלה:") + " " + tg.map(function (t) {
        return "<span class='tp-kp-p'><a href='" + esc(profUrl(t[0])) + "'><bdi>" + esc(t[0]) + "</bdi></a> " + bi("(won " + t[2] + " of " + t[1] + ")", "(ניצח " + t[2] + " מתוך " + t[1] + ")") + "</span>";
      }).join("") + "</p>" : "") +
      "<p class='tp-note'>" + (few ? bi("Only " + o.h + " duels so far, so read the percentage with care.", "רק " + o.h + " מאבקים עד עכשיו, אז כדאי להתייחס לאחוז בזהירות.") + " " : "") +
      bi("Has the ball next: the next completed pass, shot or foul won was the club's.", "הכדור נשאר אצלה: המסירה המוצלחת, הבעיטה או העבירה הבאה הייתה שלה.") + "</p></div>";
    var fd = function (t) { return pct(t.d, sum(t)); }, fh = function (t) { return pct(t.h, sum(t)); }, T = names.length;
    var line = "<p class='tp-ch-style'>" + biHtml(
      "Finds a defender with <b>" + fd(o).toFixed(0) + "%</b> of his passes (" + ordinal(rank(fd)) + " of " + T + ") and sends <b>" + fh(o).toFixed(0) + "%</b> into a header duel (" + ordinal(rank(fh)) + " of " + T + "; 1st = the most).",
      "מוצא שחקן הגנה ב־<b>" + fd(o).toFixed(0) + "%</b> מהמסירות (מקום " + rank(fd) + " מ־" + T + ") ושולח <b>" + fh(o).toFixed(0) + "%</b> למאבק אווירי (מקום " + rank(fh) + " מ־" + T + "; מקום 1 = הכי הרבה).") + "</p>";
    box.innerHTML = line + one + two;
  }

  // where the club wins the ball (12 x 8 zones, ../pv/chances_<key>_<season>.js "w"), against the league's share
  function renderWins() {
    var he = window.RS_U.he, host = document.getElementById("tpWins");
    if (!host) return;
    var C = window.RS_U.chances(season, renderWins), o = C && C.t[team];
    if (!o || !o.w) { host.innerHTML = C ? "<div class='empty'>" + bi("No ball-win data for this club yet", "עדיין אין נתוני זכייה בכדור לקבוצה הזו") + "</div>" : "<div class='empty'>" + bi("Loading…", "טוען…") + "</div>"; return; }
    var lg = new Array(96).fill(0), lgN = 0, lgOp = 0, lgM = 0, lgX = 0, teams = 0;
    Object.keys(C.t).forEach(function (t) {
      var r = C.t[t]; if (!r.w) return;
      var n = r.w.reduce(function (a, b) { return a + b; }, 0);
      r.w.forEach(function (v, i) { lg[i] += v; });
      lgN += n; lgOp += r.op; lgM += r.wm; lgX += r.wx * n; teams++;
    });
    var n = o.w.reduce(function (a, b) { return a + b; }, 0);
    // smoothed shares: each zone with its neighbours (3 x 3), so one busy corner does not decide the picture
    function smooth(w, tot) {
      var out = [];
      for (var y = 0; y < 8; y++) for (var x = 0; x < 12; x++) {
        var s = 0, k = 0;
        for (var dy = -1; dy <= 1; dy++) for (var dx = -1; dx <= 1; dx++) {
          var xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx > 11 || yy > 7) continue;
          var wt = dx === 0 && dy === 0 ? 2 : 1; s += w[xx + 12 * yy] * wt; k += wt;
        }
        out.push(s / k / tot);
      }
      return out;
    }
    var ts = smooth(o.w, n), ls = smooth(lg, lgN), diff = ts.map(function (v, i) { return ls[i] ? v / ls[i] - 1 : 0; });
    var W = 300, H = 200, cw = W / 12, chh = H / 8, g = "";
    diff.forEach(function (d, i) {
      var x = (i % 12) * cw, y = (7 - Math.floor(i / 12)) * chh, a = Math.min(1, Math.abs(d) / 0.6);
      g += "<rect x='" + x.toFixed(1) + "' y='" + y.toFixed(1) + "' width='" + (cw + 0.3).toFixed(1) + "' height='" + (chh + 0.3).toFixed(1) + "' fill='" + (d >= 0 ? "#e2231a" : "#ff2a4d") +
        "' fill-opacity='" + (0.04 + 0.66 * a).toFixed(2) + "'><title>" + (d >= 0 ? "+" : "") + Math.round(d * 100) + (he() ? "% מול הליגה" : "% v league") + "</title></rect>";
    });
    var pitch = "<rect x='0' y='0' width='300' height='200' class='pv-line'/><line x1='150' y1='0' x2='150' y2='200' class='pv-line'/><circle cx='150' cy='100' r='26' class='pv-line'/>" +
      "<rect x='0' y='42' width='47' height='116' class='pv-line'/><rect x='253' y='42' width='47' height='116' class='pv-line'/>" +
      "<line x1='100' y1='0' x2='100' y2='200' class='pv-third'/><line x1='200' y1='0' x2='200' y2='200' class='pv-third'/>";
    var map = "<div class='card tp-pitch-card'><svg viewBox='-2 -2 304 214' class='tp-wins-svg'><defs><filter id='twBlur'><feGaussianBlur stdDeviation='6'/></filter><clipPath id='twClip'><rect x='0' y='0' width='300' height='200'/></clipPath></defs>" +
      "<g clip-path='url(#twClip)'><g filter='url(#twBlur)'>" + g + "</g></g>" + pitch +
      "<text x='150' y='211' class='tp-wins-dir'>" + (he() ? "כיוון ההתקפה ←" : "attacking direction →") + "</text></svg>" +
      "<div class='tp-wins-key'><span><i style='background:#ff2a4d'></i>" + bi("less than the league", "פחות מהליגה") + "</span><span><i style='background:#e2231a'></i>" + bi("more than the league", "יותר מהליגה") + "</span></div></div>";
    function third(w, tot, a, b) { var s = 0; for (var i = 0; i < 96; i++) { var x = i % 12; if (x >= a && x < b) s += w[i]; } return s / tot * 100; }
    var per100 = n / o.op * 100, lg100 = lgN / lgOp * 100, hgt = o.wx * 1.05, lgH = lgX / lgN * 1.05;
    function row(en, h, v, l, unit, good) {
      var d = v - l, cls = Math.abs(d) < 0.03 * l ? "" : (good ? d > 0 : d < 0) ? " up" : " dn";
      return "<div class='tp-win-row'><span>" + bi(en, h) + "</span><b class='" + cls + "'>" + v.toFixed(1) + unit + "</b><small>" + (he() ? "ליגה " : "league ") + l.toFixed(1) + unit + "</small></div>";
    }
    var side = "<div class='card tp-wins-side'>" +
      row("Ball wins per game", "זכיות בכדור למשחק", n / o.wm, lgN / lgM, "", true) +
      row("Per 100 opponent passes", "ל־100 מסירות של היריבה", per100, lg100, "", true) +
      row("Average height, metres from own goal", "גובה ממוצע, מטרים מהשער שלה", hgt, lgH, (he() ? " מ'" : " m"), true) +
      row("Won in the final third", "בשליש האחרון", third(o.w, n, 8, 12), third(lg, lgN, 8, 12), "%", true) +
      row("Won in its own third", "בשליש שלה", third(o.w, n, 0, 4), third(lg, lgN, 0, 4), "%", false) +
      "<p class='tp-note'>" + bi("Per 100 opponent passes rises with pressing and falls for a side that lets the opponent pass. Height and thirds say where it chooses to win the ball.",
        "ל־100 מסירות של היריבה עולה כשהקבוצה לוחצת ויורד כשהיא נותנת ליריבה למסור. הגובה והשלישים אומרים איפה היא בוחרת לזכות בכדור.") + "</p></div>";
    host.innerHTML = map + side;
  }

  function renderAll() {
    D = window.LL_DATA.seasons[season]; TP = window.LL_TEAMPAGE[season];
    if (D && (!TP || !Object.keys(TP.teams || {}).length) && (D.standings || []).length) { TP = { league: {}, teams: {}, n: 0 }; renderNoRich(); return; }
    if (!D || !TP) { document.getElementById("tpHero").innerHTML = '<div class="empty"><b>No team data for ' + esc(season.replace("-", "/")) + " yet.</b><span>Pick another season above.</span></div>"; return; }
    window.RS_U.bare(TP.teams);
    var teams = Object.keys(TP.teams).sort();
    var asked = team, notFound = false;
    if (team && !TP.teams[team]) {   // "sevilla", "Atletico Madrid" for "Atlético Madrid": match without case and accents
      var fold = window.RS_U.fold;
      team = teams.filter(function (t) { return fold(t) === fold(asked); })[0] || teams.filter(function (t) { return fold(t).indexOf(fold(asked)) >= 0; })[0] || "";
      notFound = !team;
    }
    if (!TP.teams[team]) team = ((D.standings || []).filter(function (r) { return TP.teams[r.team]; })[0] || {}).team || teams[0];
    var ts = document.getElementById("teamSel");
    ts.innerHTML = teams.map(function (t) { return "<option" + (t === team ? " selected" : "") + ">" + esc(t) + "</option>"; }).join("");
    writeHash();
    renderHero(); renderNext(); renderFull(); renderStory(); renderReport(); renderXI();
    if (notFound) document.getElementById("tpHero").insertAdjacentHTML("afterbegin", '<p class="tp-notfound" data-he="' + esc("לא נמצא מועדון בשם \"" + asked + "\" בעונה " + season.replace("-", "/") + ". מוצג " + team + ".") + '">' +
      esc('No club called "' + asked + '" in ' + season.replace("-", "/") + ". Showing " + team + ".") + "</p>");
    var T = TP.teams[team];
    goalMap("tpConcededMap", T.conceded, T.shotsAgainst, true);
    sumBlock("tpConcededSum", T.concededSum, T.conceded.length, leagueShares("concededSum"), true);
    goalMap("tpScoredMap", T.scored, null, false);
    sumBlock("tpScoredSum", T.scoredSum, T.scored.length, leagueShares("scoredSum"), false);
    renderFlanks(); renderTiming(); renderChances(); renderKeeper(); renderWins();
    document.getElementById("tpViews").hidden = false;
    setView(view); renderTactics();
    document.getElementById("tpBack").href = "index.html#" + encodeURIComponent(season) + "/teams";
    document.getElementById("tpCompare").href = "compare.html#" + encodeURIComponent(season);
    document.getElementById("footNote").textContent = "Team page · season " + season + " · " + T.mp + " matches with event data · generated " + (IDX.generated || "");
  }
  // a season without the deep-scraped layer (no matches_detail, so no team_pages entries, e.g. UCL 2022-23):
  // the hero and next matches come from the results, every other block says why it is empty
  function renderNoRich() {
    document.getElementById("tpKeeperBox").hidden = true; document.getElementById("tpViews").hidden = true; document.getElementById("ttBrief").hidden = true;
    setView("");                       // no events, no tactics
    var teams = (D.standings || []).map(function (r) { return r.team; }).sort();
    if (teams.indexOf(team) < 0) team = teams[0];
    document.getElementById("teamSel").innerHTML = teams.map(function (t) { return "<option" + (t === team ? " selected" : "") + ">" + esc(t) + "</option>"; }).join("");
    writeHash();
    renderHero(); renderNext(); renderFull(); renderStory();
    var s = season.replace("-", "/");
    var msg = '<div class="empty"><b data-he="לעונה הזו עדיין אין נתוני אירועים">No event data for this season yet</b>' +
      '<span data-he="' + esc("החלק הזה נבנה מהאירועים של WhoScored (הרכבים, בעיטות, מסירות), ואלה עוד לא נאספו לעונה " + s + ".") + '">' +
      esc("This part is built from WhoScored's event data (line-ups, shots, passes), which hasn't been scraped for " + s + " yet.") + "</span></div>";
    ["tpReport", "tpXI", "tpShapes", "tpStarters", "tpConcededMap", "tpConcededSum", "tpScoredMap", "tpScoredSum", "tpFlanks", "tpTiming", "tpState", "tpChances", "tpWins"]
      .forEach(function (id) { var e = document.getElementById(id); if (e) e.innerHTML = /^tp(Report|XI|ConcededMap|ScoredMap|Flanks|Timing)$/.test(id) ? msg : ""; });
    document.getElementById("tpBack").href = "index.html#" + encodeURIComponent(season) + "/teams";
    document.getElementById("tpCompare").href = "compare.html#" + encodeURIComponent(season);
    document.getElementById("footNote").textContent = "Team page · season " + season + " · results only (no event data) · generated " + (IDX.generated || "");
  }
  function start() {
    var h = readHash();
    season = IDX.seasons[h.season] ? h.season : IDX.defaultSeason;
    team = h.team; view = h.view;
    var ss = document.getElementById("seasonSel");
    ss.innerHTML = Object.keys(IDX.seasons).sort().map(function (s) { return '<option value="' + s + '"' + (s === season ? " selected" : "") + ">" + s.replace("-", "/") + "</option>"; }).join("");
    ss.addEventListener("change", function () { season = ss.value; loadSeason(season, renderAll); });
    document.getElementById("teamSel").addEventListener("change", function (e) { team = e.target.value; renderAll(); window.scrollTo({ top: 0 }); });
    document.addEventListener("pointermove", function (e) {
      var t = e.target && e.target.closest && e.target.closest("[data-tip]");
      if (t) { tooltip.textContent = t.getAttribute("data-tip"); tooltip.style.opacity = "1"; window.RS_U.placeTip(tooltip, e); }
      else tooltip.style.opacity = "0";
    });
    // a pasted link / edited hash on the open page switches club and season too
    window.addEventListener("hashchange", function () {
      var h = readHash();
      if (h.season === season && h.team === team) { if (h.view !== view) { setView(h.view, true); renderNav(); } return; }
      if (IDX.seasons[h.season]) { season = h.season; ss.value = season; }
      team = h.team; view = h.view;
      loadSeason(season, function () { renderAll(); window.scrollTo({ top: 0 }); });
    });
    document.getElementById("tpViews").addEventListener("click", function (e) { var b = e.target.closest("button"); if (b) { setView(b.getAttribute("data-view"), true); renderNav(); } });
    document.getElementById("ttBrief").addEventListener("click", function (e) { if (e.target.closest(".tt-go")) { setView("tactics"); renderNav(); document.getElementById("tpViews").scrollIntoView(); } });
    document.getElementById("ttNav").addEventListener("click", function (e) {
      var b = e.target.closest("button"), x = b && document.getElementById(b.getAttribute("data-to")), f = x && x.querySelector(".fold-h:not(.open) button");
      if (f) f.click();                // folded on a phone
      if (x) x.scrollIntoView();
    });
    window.RS_U.folds("team", Array.prototype.map.call(document.querySelectorAll("#tpTac > section"), function (x) {
      var h2 = x.querySelector("h2");
      return { head: h2, key: x.id, open: x.id === "ttSecRanks" || x.id === "ttSecPlan", body: Array.prototype.filter.call(x.children, function (c) { return c !== h2; }) };
    }));
    // labels drawn in JS (ball wins, chance types, style line) follow the language toggle
    new MutationObserver(function () { if (D && TP) renderAll(); })
      .observe(document.documentElement, { attributes: true, attributeFilter: ["data-site-lang"] });
    loadSeason(season, renderAll);
  }
  // Share (phones): this team page's link into the phone's share sheet
  (function () {
    var b = document.getElementById("tpShare");
    if (!b || !window.RS_U.canShare()) return;
    b.hidden = false;
    b.addEventListener("click", function () {
      var h = document.querySelector("main h1, main h2"), club = h ? h.textContent.trim() : "";
      var lg = (document.querySelector("header.site .title") || {}).textContent || "";
      window.RS_U.share({ title: (club ? club + " · " : "") + lg.trim() + " · RSoccer", url: location.href }).catch(function () {});
    });
  })();
  start();
})();
