/* RSoccer home page: renders window.RS_HUB (tools/build_hub.js) as a football stats hub —
   competition bar, latest results, upcoming fixtures, leaders across the leagues, and one panel per
   competition (table, top scorers, xG table). English and Hebrew: brand.js sets data-site-lang and
   the page re-renders when it changes. */
(function () {
  var HUB = window.RS_HUB || { leagues: [] };
  var L = HUB.leagues;
  var LIVE = L.filter(function (l) { return l.status !== "finished"; });
  var state = { latest: "all", lead: "goals" };

  function he() { return document.documentElement.getAttribute("data-site-lang") === "he"; }
  function T(en, hb) { return he() ? hb : en; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function nm(l) { return he() ? l.he : l.name; }
  function crestDir(l) { return l.key === "wc" ? "wc2026" : l.key; }
  function crest(l, team, size) {
    var src = (l.crests && l.crests[team]) || ("team_logos/" + crestDir(l) + "/" + encodeURIComponent(team) + ".png");
    return '<img src="' + esc(src) + '" alt="" width="' + (size || 20) +
      '" height="' + (size || 20) + '" loading="lazy" onerror="this.style.visibility=\'hidden\'">';
  }
  function matchUrl(l, m) {
    if (!m.ev) return null;
    return l.key === "wc" ? "wc/match.html?id=" + encodeURIComponent(m.id)
      : l.key + "/match.html?season=" + encodeURIComponent(l.season) + "&id=" + encodeURIComponent(m.id);
  }
  function teamUrl(l, t) { return l.key === "wc" ? null : l.key + "/team.html#" + encodeURIComponent(l.season) + "/" + encodeURIComponent(t); }
  function playerUrl(l, p) {
    return l.key === "wc" ? "wc/index.html" : l.key + "/index.html#" + encodeURIComponent(l.season) + "/playerlab/" + encodeURIComponent(p.t + " @@ " + p.n);
  }
  function teamCell(l, t) {
    var u = teamUrl(l, t), inner = crest(l, t) + "<span>" + esc(t) + "</span>";
    return u ? '<a class="team" href="' + esc(u) + '">' + inner + "</a>" : '<span class="team">' + inner + "</span>";
  }
  function fmtDate(d, withDay) {
    var dt = new Date(d + (d.length === 10 ? "T12:00:00" : ""));
    if (isNaN(dt)) return d;
    return dt.toLocaleDateString(he() ? "he-IL" : "en-GB", withDay ? { weekday: "short", day: "numeric", month: "short" } : { day: "numeric", month: "short" });
  }
  function fmtTime(k) {
    if (!k) return "";
    var dt = new Date(k);
    return isNaN(dt) ? "" : dt.toLocaleTimeString(he() ? "he-IL" : "en-GB", { hour: "2-digit", minute: "2-digit" });
  }
  function seasonLabel(s) { return String(s).replace(/^20(\d\d)-(\d\d)$/, "$1/$2"); }

  /* ---------- competition bar ---------- */
  function bar() {
    var h = '<a class="home on" href="index.html">R<b>Soccer</b></a>';
    L.forEach(function (l) {
      h += '<a href="' + l.key + '/index.html" style="--acc:' + esc(l.accent) + '"><span class="dot"></span>' + esc(nm(l)) +
        (l.status === "finished" ? ' <span class="fin">' + T("Final", "הסתיים") + "</span>" : "") + "</a>";
    });
    document.getElementById("rsBar").innerHTML = h;
  }

  /* ---------- headline numbers ---------- */
  function kpis() {
    // the current season only: the finished World Cup is not counted (it has its own panel)
    var played = 0, xg = 0, clubs = {};
    LIVE.forEach(function (l) {
      played += (l.counts && l.counts.played) || 0;
      xg += (l.counts && l.counts.xg) || 0;
      (l.table || []).forEach(function (r) { clubs[r.t] = 1; });   // a club in its league and the Champions League counts once
    });
    var rows = [[T("Competitions", "תחרויות"), LIVE.length], [T("Matches this season", "משחקים העונה"), played],
                [T("With xG and event data", "עם xG ונתוני אירועים"), xg], [T("Clubs", "קבוצות"), Object.keys(clubs).length]];
    document.getElementById("kpis").innerHTML = rows.map(function (r) {
      return "<div><dt>" + esc(r[0]) + "</dt><dd>" + r[1].toLocaleString("en-US") + "</dd></div>";
    }).join("");
  }

  /* ---------- result / fixture cards ---------- */
  function card(l, m, upcoming) {
    var u = matchUrl(l, m);
    var head = '<div class="meta"><span class="lg">' + esc(nm(l)) + "</span><span>" +
      esc(m.md ? T("MD ", "מחזור ") + m.md : (m.st || "")) + " · " + esc(fmtDate(m.d, true)) + "</span></div>";
    var rows;
    if (upcoming) {
      rows = '<div class="row">' + crest(l, m.h, 22) + '<span class="nm">' + esc(m.h) + '</span><span class="ko">' + esc(fmtTime(m.k)) + "</span></div>" +
             '<div class="row">' + crest(l, m.a, 22) + '<span class="nm">' + esc(m.a) + "</span><span></span></div>";
    } else {
      var hw = m.hs > m.as || (m.pen && m.pen[0] > m.pen[1]), aw = m.as > m.hs || (m.pen && m.pen[1] > m.pen[0]);
      rows = '<div class="row ' + (hw ? "win" : aw ? "lose" : "") + '">' + crest(l, m.h, 22) + '<span class="nm">' + esc(m.h) + '</span><span class="sc">' + m.hs + "</span></div>" +
             '<div class="row ' + (aw ? "win" : hw ? "lose" : "") + '">' + crest(l, m.a, 22) + '<span class="nm">' + esc(m.a) + '</span><span class="sc">' + m.as + "</span></div>" +
             (m.xh != null ? '<div class="xg">xG <b>' + m.xh.toFixed(2) + "</b> – <b>" + m.xa.toFixed(2) + "</b></div>" : '<div class="xg">' + T("Result only", "תוצאה בלבד") + "</div>");
    }
    var tag = u ? "a" : "div";
    return "<" + tag + ' class="mcard" style="--acc:' + esc(l.accent) + '"' + (u ? ' href="' + esc(u) + '"' : "") + ">" + head + rows + "</" + tag + ">";
  }
  function strips() {
    var seg = [["all", T("All", "הכל")]].concat(LIVE.map(function (l) { return [l.key, nm(l)]; }));
    segment("latestSeg", seg, state.latest, function (v) { state.latest = v; strips(); });
    var lat = [], nxt = [];
    LIVE.forEach(function (l) {
      if (state.latest === "all" || state.latest === l.key) (l.last || []).forEach(function (m) { lat.push([l, m]); });
      (l.next || []).forEach(function (m) { nxt.push([l, m]); });
    });
    function when(m) { return m.k || m.d; }
    lat.sort(function (a, b) { return when(b[1]).localeCompare(when(a[1])); });
    nxt.sort(function (a, b) { return when(a[1]).localeCompare(when(b[1])); });
    document.getElementById("latest").innerHTML = lat.slice(0, 16).map(function (x) { return card(x[0], x[1], false); }).join("") ||
      '<p class="empty">' + T("No results yet.", "אין עדיין תוצאות.") + "</p>";
    document.getElementById("next").innerHTML = nxt.slice(0, 16).map(function (x) { return card(x[0], x[1], true); }).join("") ||
      '<p class="empty">' + T("No fixtures scheduled.", "אין משחקים מתוכננים.") + "</p>";
  }
  function segment(id, opts, cur, onPick) {
    var box = document.getElementById(id);
    box.innerHTML = opts.map(function (o) {
      return '<button role="tab" aria-selected="' + (o[0] === cur) + '" data-v="' + esc(o[0]) + '"><span>' + esc(o[1]) + "</span></button>";
    }).join("");
    box.onclick = function (e) { var b = e.target.closest("button"); if (b) onPick(b.getAttribute("data-v")); };
  }

  /* ---------- leaders across the leagues ---------- */
  var STAT = {
    goals: { en: "Goals", he: "שערים", f: function (p) { return p.g; } },
    assists: { en: "Assists", he: "בישולים", f: function (p) { return p.a; } },
    ga: { en: "Goals + assists", he: "שערים + בישולים", f: function (p) { return p.g + p.a; } },
    xg: { en: "Expected goals", he: "שערים צפויים (xG)", f: function (p) { return p.xg || 0; }, dec: true },
  };
  function leaders() {
    segment("leadSeg", Object.keys(STAT).map(function (k) { return [k, T(STAT[k].en, STAT[k].he)]; }), state.lead,
      function (v) { state.lead = v; leaders(); });
    var S = STAT[state.lead], rows = [];
    LIVE.forEach(function (l) { (l.leaders[state.lead] || []).forEach(function (p) { rows.push([l, p]); }); });
    rows.sort(function (a, b) { return S.f(b[1]) - S.f(a[1]) || a[1].min - b[1].min; });
    rows = rows.slice(0, 15);
    document.getElementById("leadNote").textContent = T("Current season of each league, all competitions' players in one list. Per 90 = per 90 minutes played.",
      "העונה הנוכחית בכל ליגה, כל השחקנים ברשימה אחת. ל־90 = לכל 90 דקות משחק.");
    var h = "<thead><tr><th class='l'>#</th><th class='l'>" + T("Player", "שחקן") + "</th><th class='l hide-s'>" + T("Club", "קבוצה") +
      "</th><th class='l'>" + T("League", "ליגה") + "</th><th class='hide-s'>" + T("Apps", "הופעות") + "</th><th class='hide-s'>" +
      T("Mins", "דקות") + "</th><th>" + T("Per 90", "ל־90") + "</th><th>" + esc(T(S.en, S.he)) + "</th></tr></thead><tbody>";
    rows.forEach(function (x, i) {
      var l = x[0], p = x[1], v = S.f(p), p90 = p.min ? v * 90 / p.min : 0;
      h += "<tr><td class='rk l'>" + (i + 1) + "</td><td class='l'>" +
        (p.ph ? '<img class="ph" src="' + esc(p.ph) + '" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">' : '<img class="ph" alt="" src="data:image/gif;base64,R0lGODlhAQABAAAAACw=">') +
        '<a class="pl" style="--acc:' + esc(l.accent) + '" href="' + esc(playerUrl(l, p)) + '">' + esc(p.n) + "</a></td>" +
        "<td class='l hide-s'>" + teamCell(l, p.t) + "</td><td class='l'><span class='tag' style='--acc:" + esc(l.accent) + "'>" + esc(nm(l)) + "</span></td>" +
        "<td class='hide-s'>" + p.mp + "</td><td class='hide-s'>" + p.min.toLocaleString("en-US") + "</td><td>" + p90.toFixed(2) +
        "</td><td class='v'>" + (S.dec ? v.toFixed(2) : v) + "</td></tr>";
    });
    document.getElementById("leaders").innerHTML = h + "</tbody>";
  }

  /* ---------- one panel per competition ---------- */
  var ZONES = {
    round_robin: [[1, 4, "#3b82f6", "Champions League", "ליגת האלופות"], [5, 5, "#f59e0b", "Europa League", "הליגה האירופית"],
                  [6, 6, "#34d17a", "Conference League", "הקונפרנס ליג"], [-3, -1, "#ff2a4d", "Relegation", "ירידה"]],
    cup: [[1, 8, "#34d17a", "Round of 16", "שמינית הגמר"], [9, 24, "#f59e0b", "Knockout play-off", "פלייאוף"], [25, 36, "#ff2a4d", "Eliminated", "הודחו"]],
  };
  function zoneOf(l, rank, n) {
    var z = ZONES[l.format] || [];
    for (var i = 0; i < z.length; i++) {
      var a = z[i][0] < 0 ? n + z[i][0] + 1 : z[i][0], b = z[i][1] < 0 ? n + z[i][1] + 1 : z[i][1];
      if (rank >= a && rank <= b) return z[i];
    }
    return null;
  }
  function table(l) {
    var n = l.table.length;
    var h = "<div class='" + (n > 24 ? "tbl-scroll" : "") + "'><table><thead><tr><th class='l'>#</th><th class='l'>" + T("Club", "קבוצה") + "</th><th>" + T("P", "מש׳") +
      "</th><th class='hide-s'>" + T("W", "נ") + "</th><th class='hide-s'>" + T("D", "ת") + "</th><th class='hide-s'>" + T("L", "ה") +
      "</th><th class='hide-s'>" + T("Goals", "שערים") + "</th><th>" + T("GD", "הפרש") + "</th><th>" + T("Pts", "נק׳") + "</th><th class='l hide-s'>" +
      T("Form", "כושר") + "</th></tr></thead><tbody>";
    l.table.forEach(function (r) {
      var z = zoneOf(l, r.r, n);
      h += "<tr" + (z ? ' data-z style="--z:' + z[2] + '"' : "") + "><td class='rk l'>" + r.r + "</td><td class='l'>" + teamCell(l, r.t) +
        "</td><td class='num'>" + r.p + "</td><td class='num hide-s'>" + r.w + "</td><td class='num hide-s'>" + r.d + "</td><td class='num hide-s'>" + r.l +
        "</td><td class='num hide-s'>" + r.gf + ":" + r.ga + "</td><td class='num " + (r.gd > 0 ? "pos" : r.gd < 0 ? "neg" : "") + "'>" + (r.gd > 0 ? "+" : "") + r.gd +
        "</td><td class='pts'>" + r.pts + "</td><td class='l hide-s'><span class='form'>" +
        r.f.map(function (x) { return '<i class="' + esc(x) + '">' + esc(he() ? { W: "נ", D: "ת", L: "ה" }[x] || x : x) + "</i>"; }).join("") + "</span></td></tr>";
    });
    h += "</tbody></table></div><div class='legend'>" + (ZONES[l.format] || []).map(function (z) {
      return '<span style="--z:' + z[2] + '">' + esc(T(z[3], z[4])) + "</span>";
    }).join("") + "</div>";
    return h;
  }
  /* top scorers: photo (club crest when there is none), club, and a bar of goals against xG on one scale,
     so finishing above or below the chances shows at a glance */
  function scorers(l) {
    var top = (l.leaders.goals || []).slice(0, 6);
    if (!top.length || !top[0].g) return "<p class='empty'>" + T("Scorers appear once matches are scraped.", "מלכי השערים יופיעו כשהמשחקים ייסרקו.") + "</p>";
    var max = Math.max.apply(null, top.map(function (p) { return Math.max(p.g || 0, p.xg || 0); })) || 1;
    return "<ol class='scorers' style='--acc:" + esc(l.accent) + "'>" + top.map(function (p, i) {
      var g = p.g || 0, x = p.xg || 0, d = g - x;
      var face = p.ph
        ? '<img class="face" src="' + esc(p.ph) + '" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">'
        : '<span class="face crest">' + crest(l, p.t, 26) + "</span>";
      return "<li><span class='rk'>" + (i + 1) + "</span>" + face +
        "<div class='who'><a class='pl' href='" + esc(playerUrl(l, p)) + "'>" + esc(p.n) + "</a>" +
        "<span class='club'>" + (p.ph ? crest(l, p.t, 14) : "") + esc(p.t) + "</span>" +
        "<div class='gx' title='" + esc(T("Goals " + g + " · xG " + x.toFixed(1), "שערים " + g + " · xG " + x.toFixed(1))) + "'>" +
          "<i class='g' style='width:" + (g / max * 100).toFixed(1) + "%'></i><i class='x' style='--x:" + (x / max * 100).toFixed(1) + "%'></i></div>" +
        "<span class='gxl'>xG " + x.toFixed(1) + " · <b class='" + (d >= 0 ? "pos" : "neg") + "'>" + (d >= 0 ? "+" : "") + d.toFixed(1) + "</b> " +
          T("v xG", "מול xG") + "</span></div>" +
        "<span class='goals'>" + g + "</span></li>";
    }).join("") + "</ol><div class='gx-key' style='--acc:" + esc(l.accent) + "'><span><i class='g'></i>" + T("Goals", "שערים") + "</span><span><i class='x'></i>xG</span></div>";
  }
  function xgPanel(l) {
    var rows = (l.xgTable || []).filter(function (r) { return r.n >= 1; });
    if (rows.length < 4) return "<p class='empty'>" + T("The xG table fills in as matches are scraped.", "טבלת ה־xG תתמלא כשהמשחקים ייסרקו.") + "</p>";
    var max = Math.max.apply(null, rows.map(function (r) { return Math.abs(r.xgd / r.n); })) || 1;
    var pick = rows.slice(0, 5).concat(rows.length > 10 ? rows.slice(-3) : []);
    return "<table class='mini'><thead><tr><th class='l'>" + T("Club", "קבוצה") + "</th><th class='hide-s'>xG</th><th class='hide-s'>xGA</th><th>" +
      T("xGD / game", "הפרש xG למשחק") + "</th><th style='width:34%'></th></tr></thead><tbody>" + pick.map(function (r) {
        var v = r.xgd / r.n, w = Math.abs(v) / max * 50;
        return "<tr><td class='l'>" + teamCell(l, r.t) + "</td><td class='num hide-s'>" + (r.xgf / r.n).toFixed(2) + "</td><td class='num hide-s'>" +
          (r.xga / r.n).toFixed(2) + "</td><td class='num " + (v >= 0 ? "pos" : "neg") + "'>" + (v >= 0 ? "+" : "") + v.toFixed(2) +
          "</td><td><div class='bar'><i class='" + (v < 0 ? "n" : "") + "' style='" + (v >= 0 ? "left:50%;width:" : "right:50%;width:") + w.toFixed(1) + "%'></i></div></td></tr>";
      }).join("") + "</tbody></table>";
  }
  function links(l) {
    var s = encodeURIComponent(l.season), k = l.key;
    return "<div class='links'><a class='main' href='" + k + "/index.html#" + s + "/standings'>" + T("Full dashboard", "לדשבורד המלא") + "</a>" +
      "<a href='" + k + "/index.html#" + s + "/matches'>" + T("Matches", "משחקים") + "</a>" +
      "<a href='" + k + "/index.html#" + s + "/teams'>" + T("Clubs", "קבוצות") + "</a>" +
      "<a href='" + k + "/compare.html#" + s + "'>" + T("Compare clubs", "השוואת קבוצות") + "</a>" +
      "<a href='" + k + "/index.html#" + s + "/playerlab'>" + T("Players", "שחקנים") + "</a>" +
      "<a href='" + k + "/index.html#" + s + "/xg'>xG</a></div>";
  }
  function liveComp(l) {
    var c = l.counts || {}, pct = c.total ? Math.round(100 * c.played / c.total) : 0;
    var sub = seasonLabel(l.season) + " · " + (l.format === "cup" ? T("League phase", "שלב הליגה") : T("Matchday ", "מחזור ") + (c.md || 0) + T(" of ", " מתוך ") + (c.mds || 38)) +
      " · " + c.played + "/" + c.total + T(" played", " שוחקו") + (c.xg < c.played ? " · " + c.xg + T(" with xG so far", " עם xG עד עכשיו") : "") +
      (l.overdue ? " · " + l.overdue + T(" awaiting results", " ממתינים לתוצאה") : "");
    return "<section class='comp' id='" + l.key + "' style='--acc:" + esc(l.accent) + "'><div class='comp-head'><div><h2>" + esc(nm(l)) + "</h2><div class='sub'>" +
      esc(sub) + "</div><div class='prog'><i style='width:" + pct + "%'></i></div></div>" + links(l) + "</div>" +
      "<div class='comp-grid'><div class='panel'><h3>" + T("Table", "טבלה") + "</h3>" + table(l) + "</div><div class='side'>" +
      "<div class='panel'><h3>" + T("Top scorers", "מלכי השערים") + "</h3>" + scorers(l) + "</div>" +
      "<div class='panel'><h3>" + T("Expected goals table ", "טבלת שערים צפויים ") + "<small>" + T("best and worst xG difference per game", "הפרש ה־xG למשחק, הטובות והחלשות") + "</small></h3>" + xgPanel(l) + "</div>" +
      "</div></div></section>";
  }
  function finishedComp(l) {
    var f = l.final;
    var fin = f ? card(l, f, false) : "";
    return "<section class='comp' id='" + l.key + "' style='--acc:" + esc(l.accent) + "'><div class='comp-head'><div><h2>" + esc(nm(l)) + "</h2><div class='sub'>" +
      esc(T("Finished · ", "הסתיים · ") + (l.counts.played || 0) + T(" matches · ", " משחקים · ") + (l.counts.teams || 0) + T(" nations", " נבחרות")) + "</div></div>" +
      "<div class='links'><a class='main' href='wc/index.html'>" + T("Tournament dashboard", "לדשבורד הטורניר") + "</a></div></div>" +
      "<div class='comp-grid'><div class='panel'><div class='final'><div class='trophy'>" + crest(l, l.champion, 54) + T("Champions", "אלופת העולם") + "<b>" + esc(l.champion) + "</b></div>" +
      "<div>" + fin + "</div></div></div><div class='panel'><h3>" + T("Top scorers", "מלכי השערים") + "</h3>" + scorers(l) + "</div></div></section>";
  }

  function render() {
    document.documentElement.lang = he() ? "he" : "en";
    bar(); kpis(); strips(); leaders();
    document.getElementById("comps").innerHTML = L.map(function (l) { return l.status === "finished" ? finishedComp(l) : liveComp(l); }).join("");

    var T2 = [["hLatest", "Latest results", "תוצאות אחרונות"], ["hNext", "Upcoming fixtures", "המשחקים הבאים"], ["hLeaders", "Leaders across the leagues", "המובילים בכל הליגות"]];
    T2.forEach(function (x) { document.getElementById(x[0]).textContent = T(x[1], x[2]); });
    document.getElementById("lede").textContent = T("Football stats, match by match: tables, results and fixtures, expected goals, shot and pass maps, and a profile for every player.",
      "סטטיסטיקת כדורגל, משחק אחרי משחק: טבלאות, תוצאות ומשחקים קרובים, שערים צפויים (xG), מפות בעיטות ומסירות ופרופיל לכל שחקן.");
    document.getElementById("foot").textContent = T("Event data from WhoScored and FotMob. xG and xA from our own calibrated models. Updated ",
      "נתוני האירועים מ־WhoScored ומ־FotMob. ה־xG וה־xA מהמודלים המכוילים שלנו. עודכן ") + (HUB.generated || "") + ".";
  }
  render();
  new MutationObserver(render).observe(document.documentElement, { attributes: true, attributeFilter: ["data-site-lang"] });
})();
