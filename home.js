/* RSoccer home page: renders window.RS_HUB (tools/build_hub.js) as a football stats hub —
   competition bar, latest results, upcoming fixtures, leaders across the leagues, and one panel per
   competition (table, top scorers, xG table). English and Hebrew: brand.js sets data-site-lang and
   the page re-renders when it changes. */
(function () {
  var HUB = window.RS_HUB || { leagues: [] };
  var L = HUB.leagues;
  var LIVE = L;   // the competitions on show: all of them, or the one the visitor focuses on
  var state = { latest: "all", lead: "goals", focus: "all" };
  /* Focus: the whole page (numbers, results, fixtures, leaders, tables) for one competition only.
     Kept in the address (#league=laliga) and remembered for the next visit. */
  function readFocus() {
    var h = (location.hash || "").replace(/^#(league=)?/, ""), saved = null;
    try { saved = localStorage.getItem("rsFocus"); } catch (e) { /* private mode */ }
    if (/^(overview|standings|matches|players|standouts|teams|teamlab|playerlab|xg|data|projection|clubs|tables)(\/|$)/.test(h)) h = "";   // the menu's other tabs (cross.js), not a league
    var k = h || saved || "all";
    return k === "all" || L.some(function (l) { return l.key === k; }) ? k : "all";
  }
  function setFocus(k, push) {
    state.focus = k; state.latest = "all";
    LIVE = k === "all" ? L : L.filter(function (l) { return l.key === k; });
    try { localStorage.setItem("rsFocus", k); } catch (e) { /* private mode */ }
    if (push) history.replaceState(null, "", k === "all" ? location.pathname : "#league=" + k);
  }

  function he() { return document.documentElement.getAttribute("data-site-lang") === "he"; }
  function T(en, hb) { return he() ? hb : en; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function nm(l) { return he() ? l.he : l.name; }
  function crestDir(l) { return l.key; }
  function crest(l, team, size) {
    var src = (l.crests && l.crests[team]) || ("team_logos/" + crestDir(l) + "/" + encodeURIComponent(String(team).replace(/\//g, "-")) + ".png");   // a "/" in a club name (Bodø/Glimt) is "-" in the file name
    return '<img src="' + esc(src) + '" alt="" width="' + (size || 20) +
      '" height="' + (size || 20) + '" loading="lazy" onerror="this.style.visibility=\'hidden\'">';
  }
  function matchUrl(l, m, upcoming) {
    if (!m.ev && !upcoming) return null;   // a fixture opens its preview (match_preview.js)
    return l.key + "/match.html?season=" + encodeURIComponent(l.season) + "&id=" + encodeURIComponent(m.id);
  }
  function teamUrl(l, t) { return l.key + "/team.html#" + encodeURIComponent(l.season) + "/" + encodeURIComponent(t); }
  function playerUrl(l, p) {
    return l.key + "/index.html#" + encodeURIComponent(l.season) + "/playerlab/" + encodeURIComponent(p.t + " @@ " + p.n);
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

  /* ---------- headline numbers ---------- */
  function kpis() {
    var played = 0, full = 0, clubs = {};
    LIVE.forEach(function (l) {
      played += (l.counts && l.counts.played) || 0;
      full += full_(l);
      (l.table || []).forEach(function (r) { clubs[r.t] = 1; });   // a club in its league and the Champions League counts once
    });
    var rows = [[T("Competitions", "תחרויות"), LIVE.length], [T("Matches this season", "משחקים העונה"), played],
                [T("Clubs", "קבוצות"), Object.keys(clubs).length]];
    var kp = document.getElementById("kpis");
    kp.innerHTML = rows.map(function (r) {
      return "<div><dt>" + esc(r[0]) + "</dt><dd>" + r[1].toLocaleString("en-US") + "</dd></div>";
    }).join("");
    health(kp);
  }

  /* ---------- health: are the analyses up to date? (build_hub.js "wait", also in health.json) ---------- */
  function health(after) {
    var box = document.getElementById("hubHealth");
    if (!box) { box = document.createElement("p"); box.id = "hubHealth"; box.className = "health"; after.parentNode.insertBefore(box, after.nextSibling); }
    var waitN = 0, waits = [], upd = "";
    LIVE.forEach(function (l) {
      waitN += l.waitN || 0;
      (l.wait || []).forEach(function (m) { waits.push({ l: l, m: m }); });
      if (l.updated && l.updated > upd) upd = l.updated;
    });
    waits.sort(function (x, y) { return String(y.m.d).localeCompare(String(x.m.d)); });
    var when = upd ? fmtDate(upd.slice(0, 10)) + ", " + upd.slice(11, 16) : "";
    var html;
    if (!waitN) html = '<span class="ok"></span>' + esc(T("Every match played is analysed.", "כל המשחקים ששוחקו נותחו.")) +
      (when ? " " + esc(T("Data updated ", "הנתונים עודכנו ")) + esc(when) + "." : "");
    else html = '<span class="wait"></span>' + esc(waitN === 1 ? T("1 match has its result but awaits analysis: ", "משחק אחד עם תוצאה ממתין לניתוח: ")
        : T(waitN + " matches have their result but await analysis: ", waitN + " משחקים עם תוצאה ממתינים לניתוח: ")) +
      waits.slice(0, 4).map(function (w) { return esc(w.m.h + " v " + w.m.a + " (" + fmtDate(w.m.d) + ")"); }).join(", ") +
      (waitN > 4 ? esc(T(" and " + (waitN - 4) + " more", " ועוד " + (waitN - 4))) : "") + "." +
      (when ? " " + esc(T("Data updated ", "הנתונים עודכנו ")) + esc(when) + "." : "");
    box.innerHTML = html;
  }

  /* ---------- result / fixture cards ---------- */
  function card(l, m, upcoming) {
    var u = matchUrl(l, m, upcoming);
    var head = '<div class="meta"><span class="lg" title="' + esc(nm(l)) + '">' + esc(nm(l).length > 13 ? l.short : nm(l)) + "</span><span>" +
      esc(m.md ? T("MD ", "מחזור ") + m.md : (m.st || "")) + " · " + esc(fmtDate(m.d, upcoming)) + "</span></div>";   // the weekday matters for what is coming, less for results
    var rows;
    if (upcoming) {
      rows = '<div class="row">' + crest(l, m.h, 22) + '<span class="nm">' + esc(m.h) + '</span><span class="ko">' + esc(fmtTime(m.k)) + "</span></div>" +
             '<div class="row">' + crest(l, m.a, 22) + '<span class="nm">' + esc(m.a) + "</span><span></span></div>" + oddsLine(m);
    } else {
      var hw = m.hs > m.as || (m.pen && m.pen[0] > m.pen[1]), aw = m.as > m.hs || (m.pen && m.pen[1] > m.pen[0]);
      rows = '<div class="row ' + (hw ? "win" : aw ? "lose" : "") + '">' + crest(l, m.h, 22) + '<span class="nm">' + esc(m.h) + '</span><span class="sc">' + m.hs + "</span></div>" +
             '<div class="row ' + (aw ? "win" : hw ? "lose" : "") + '">' + crest(l, m.a, 22) + '<span class="nm">' + esc(m.a) + '</span><span class="sc">' + m.as + "</span></div>" +
             (m.xh != null ? '<div class="xg">xG <b>' + m.xh.toFixed(2) + "</b> – <b>" + m.xa.toFixed(2) + "</b></div>" : '<div class="xg">' + T("Result only", "תוצאה בלבד") + "</div>") +
             (m.fo ? '<div class="fo" title="' + esc(T("Players, passes and the full shot map arrive with the next WhoScored scrape", "שחקנים, מסירות ומפת הבעיטות המלאה יגיעו בסריקת WhoScored הבאה")) + '">' + T("Partial data · FotMob", "נתונים חלקיים · FotMob") + "</div>" : "");
    }
    var tag = u ? "a" : "div";
    return "<" + tag + ' class="mcard" style="--acc:' + esc(l.accent) + '"' + (u ? ' href="' + esc(u) + '"' : "") + ">" + head + rows + "</" + tag + ">";
  }
  // the preview's odds (build_hub.js): a three-part bar, home | draw | away, with the numbers under it
  function oddsLine(m) {
    if (!m.o) return "";
    var tip = m.h + " " + m.o[0] + "% · " + T("Draw", "תיקו") + " " + m.o[1] + "% · " + m.a + " " + m.o[2] + "%";
    return '<div class="odds" title="' + esc(tip) + '"><div class="ob"><i class="h" style="flex:' + m.o[0] + '"></i><i class="d" style="flex:' + m.o[1] +
      '"></i><i class="a" style="flex:' + m.o[2] + '"></i></div><div class="on"><span>' + m.o[0] + "%</span><span>" + T("draw ", "תיקו ") + m.o[1] +
      "%</span><span>" + m.o[2] + "%</span></div></div>";
  }
  // match of the week: in the next 8 days, the closest game between two sides from the top half
  // (points per game), weighted toward the stronger pair
  function matchOfWeek() {
    var box = document.getElementById("motw");
    if (!box) return;
    var now = Date.now(), best = null;
    LIVE.forEach(function (l) {
      var ppg = {}, n = (l.table || []).length;
      (l.table || []).forEach(function (r) { ppg[r.t] = { v: r.p ? r.pts / r.p : 0, r: r.r }; });
      (l.next || []).forEach(function (m) {
        var t = Date.parse(m.k || m.d);
        if (!m.o || isNaN(t) || t - now > 8 * 864e5 || t < now - 3 * 36e5) return;
        var H = ppg[m.h], A = ppg[m.a];
        if (!H || !A || (n && (H.r > Math.ceil(n / 2) || A.r > Math.ceil(n / 2)))) return;
        var close = 1 - Math.abs(m.o[0] - m.o[2]) / 100, score = close * (H.v + A.v);
        if (!best || score > best.s) best = { s: score, l: l, m: m, H: H, A: A };
      });
    });
    if (!best) { box.innerHTML = ""; box.style.display = "none"; return; }
    var l = best.l, m = best.m, u = matchUrl(l, m, true);
    var ord = function (r) { return he() ? "מקום " + r : r + (["th", "st", "nd", "rd"][(r % 100 - 20) % 10] || ["th", "st", "nd", "rd"][r % 100] || "th"); };
    var why = T(ord(best.H.r) + " v " + ord(best.A.r) + ", the closest odds between two top-half sides this week",
                ord(best.H.r) + " מול " + ord(best.A.r) + ", הסיכויים הכי צמודים בין שתי קבוצות מהחצי העליון השבוע");
    box.style.display = "";
    box.innerHTML = '<a class="motw" style="--acc:' + esc(l.accent) + '" href="' + esc(u) + '">' +
      '<div class="mw-tag">' + esc(T("Match of the week", "משחק השבוע")) + " · " + esc(nm(l)) + " · " + esc(fmtDate(m.d, true)) + " " + esc(fmtTime(m.k)) + "</div>" +
      '<div class="mw-teams"><span class="mw-t">' + crest(l, m.h, 40) + "<b>" + esc(m.h) + "</b><em>" + m.o[0] + "%</em></span>" +
      '<span class="mw-d">' + esc(T("draw", "תיקו")) + "<em>" + m.o[1] + "%</em></span>" +
      '<span class="mw-t a"><em>' + m.o[2] + "%</em><b>" + esc(m.a) + "</b>" + crest(l, m.a, 40) + "</span></div>" +
      '<div class="ob"><i class="h" style="flex:' + m.o[0] + '"></i><i class="d" style="flex:' + m.o[1] + '"></i><i class="a" style="flex:' + m.o[2] + '"></i></div>' +
      '<div class="mw-why">' + esc(why) + " · " + esc(T("Preview →", "לתצוגה המקדימה ←")) + "</div></a>";
  }
  function focusBar() {
    var box = document.getElementById("focus");
    box.innerHTML = '<span class="fl">' + esc(T("Show", "הצג")) + "</span>" +
      [["all", T("All leagues", "כל הליגות"), "var(--lime)"]].concat(L.map(function (l) { return [l.key, nm(l), l.accent]; })).map(function (o) {
        return '<button role="tab" aria-selected="' + (o[0] === state.focus) + '" data-v="' + esc(o[0]) + '" style="--acc:' + esc(o[2]) + '">' +
          (o[0] === "all" ? "" : '<span class="dot"></span>') + "<span>" + esc(o[1]) + "</span></button>";
      }).join("");
    box.onclick = function (e) {
      var b = e.target.closest("button"); if (!b) return;
      setFocus(b.getAttribute("data-v"), true); render();
    };
  }
  function strips() {
    document.getElementById("latestSeg").style.display = LIVE.length < 2 ? "none" : "";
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
    matchOfWeek();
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
  /* a competition whose matches are mostly not scraped yet has player numbers from a handful of games:
     leave it out of the leader lists and say how far the scrape is instead of showing a misleading top 6 */
  /* "fully scraped" = the match has WhoScored's event stream (player stats, passes); a FotMob-only match has the
     result, shots and team xG but no player numbers */
  function full_(l) { var c = l.counts || {}; return c.full != null ? c.full : (c.xg || 0); }
  function thin(l) { var c = l.counts || {}; return (c.played || 0) > 0 && full_(l) < c.played * 0.5; }
  function thinNote(l) {
    var c = l.counts || {};
    return "<p class='empty'>" + esc(T("Player stats are still being collected: " + full_(l) + " of " + c.played + " played matches fully scraped so far.",
      "נתוני השחקנים עדיין נאספים: " + full_(l) + " מתוך " + c.played + " משחקים נסרקו במלואם עד עכשיו.")) + "</p>";
  }
  function leaders() {
    segment("leadSeg", Object.keys(STAT).map(function (k) { return [k, T(STAT[k].en, STAT[k].he)]; }), state.lead,
      function (v) { state.lead = v; leaders(); });
    var S = STAT[state.lead], rows = [];
    // a list across the leagues leaves out cross:false competitions (Ligat HaAl, the user's rule); its own focus shows them
    var mixed = LIVE.length > 1;
    LIVE.forEach(function (l) { if (!thin(l) && !(mixed && l.nocross)) (l.leaders[state.lead] || []).forEach(function (p) { rows.push([l, p]); }); });
    var left = LIVE.filter(thin);
    rows.sort(function (a, b) { return S.f(b[1]) - S.f(a[1]) || a[1].min - b[1].min; });
    rows = rows.slice(0, 15);
    document.getElementById("leadNote").textContent = LIVE.length > 1 ?
      T("Current season of each league, all competitions' players in one list. Per 90 = per 90 minutes played.",
        "העונה הנוכחית בכל ליגה, כל השחקנים ברשימה אחת. ל־90 = לכל 90 דקות משחק.") :
      T("Current season. Per 90 = per 90 minutes played.", "העונה הנוכחית. ל־90 = לכל 90 דקות משחק.");
    if (left.length) document.getElementById("leadNote").textContent += " " + T("Not yet included (still being scraped): ", "עדיין לא כלולות (בסריקה): ") +
      left.map(function (l) { var c = l.counts || {}; return nm(l) + " " + full_(l) + "/" + c.played; }).join(", ") + ".";
    var h = "<thead><tr><th class='l'>#</th><th class='l'>" + T("Player", "שחקן") + "</th><th class='l hide-s'>" + T("Club", "קבוצה") +
      "</th><th class='l'>" + T("League", "ליגה") + "</th><th class='hide-s'>" + T("Apps", "הופעות") + "</th><th class='hide-s'>" +
      T("Mins", "דקות") + "</th><th>" + T("Per 90", "ל־90") + "</th><th>" + esc(T(S.en, S.he)) + "</th></tr></thead><tbody>";
    rows.forEach(function (x, i) {
      var l = x[0], p = x[1], pic = window.RS_ART.src(p.ph, p.t, { season: l.season }), v = S.f(p), p90 = p.min ? v * 90 / p.min : 0;
      h += "<tr><td class='rk l'>" + (i + 1) + "</td><td class='l'>" +
        (pic ? '<img class="ph" src="' + esc(pic) + '" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">' : '<img class="ph crest" alt="" src="' + esc((l.crests && l.crests[p.t]) || ("team_logos/" + crestDir(l) + "/" + encodeURIComponent(p.t) + ".png")) + '" onerror="this.style.visibility=\'hidden\'">') +
        '<a class="pl" style="--acc:' + esc(l.accent) + '" href="' + esc(playerUrl(l, p)) + '">' + esc(p.n) + "</a></td>" +
        "<td class='l hide-s'>" + teamCell(l, p.t) + "</td><td class='l'><span class='tag' style='--acc:" + esc(l.accent) + "' title='" + esc(nm(l)) + "'><span class='full'>" + esc(nm(l)) + "</span><span class='abbr'>" + esc(l.short || nm(l)) + "</span></span></td>" +
        "<td class='hide-s'>" + p.mp + "</td><td class='hide-s'>" + p.min.toLocaleString("en-US") + "</td><td>" + p90.toFixed(2) +
        "</td><td class='v'>" + (S.dec ? v.toFixed(2) : v) + "</td></tr>";
    });
    if (!rows.length) h += "<tr><td colspan='8' class='l'>" + thinNote(LIVE[0]) + "</td></tr>";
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
    if (thin(l)) return thinNote(l);
    var top = (l.leaders.goals || []).slice(0, 6);
    if (!top.length || !top[0].g) return "<p class='empty'>" + T("Scorers appear once matches are scraped.", "מלכי השערים יופיעו כשהמשחקים ייסרקו.") + "</p>";
    var max = Math.max.apply(null, top.map(function (p) { return Math.max(p.g || 0, p.xg || 0); })) || 1;
    return "<ol class='scorers' style='--acc:" + esc(l.accent) + "'>" + top.map(function (p, i) {
      var g = p.g || 0, x = p.xg || 0, d = g - x;
      var pic = window.RS_ART.src(p.ph, p.t, { season: l.season });      // the drawn portrait, or the shirt with the number (site/art.js)
      var face = pic
        ? '<img class="face" width="44" height="44" src="' + esc(pic) + '" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">'
        : '<span class="face crest">' + crest(l, p.t, 26) + "</span>";
      return "<li><span class='rk'>" + (i + 1) + "</span>" + face +
        "<div class='who'><a class='pl' href='" + esc(playerUrl(l, p)) + "'>" + esc(p.n) + "</a>" +
        "<span class='club'>" + (pic ? crest(l, p.t, 14) : "") + esc(p.t) + "</span>" +
        "<div class='gx' title='" + esc(T("Goals " + g + " · xG " + x.toFixed(1), "שערים " + g + " · xG " + x.toFixed(1))) + "'>" +
          "<i class='g' style='width:" + (g / max * 100).toFixed(1) + "%'></i><i class='x' style='--x:" + (x / max * 100).toFixed(1) + "%'></i></div>" +
        "<span class='gxl'>xG " + x.toFixed(1) + " · <b class='" + (d >= 0 ? "pos" : "neg") + "'>" + (d >= 0 ? "+" : "") + d.toFixed(1) + "</b> " +
          T("v xG", "מול xG") + "</span></div>" +
        "<span class='goals'>" + g + "</span></li>";
    }).join("") + "</ol><div class='gx-key' style='--acc:" + esc(l.accent) + "'><span><i class='g'></i>" + T("Goals", "שערים") + "</span><span><i class='x'></i>xG</span></div>";
  }
  function xgPanel(l) {
    if (thin(l)) return thinNote(l);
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
      " · " + c.played + "/" + c.total + T(" played", " שוחקו") + (full_(l) < c.played ? " · " + full_(l) + T(" fully scraped", " נסרקו במלואם") : "") +
      (l.overdue ? " · " + l.overdue + T(" awaiting results", " ממתינים לתוצאה") : "");
    return "<section class='comp' id='" + l.key + "' style='--acc:" + esc(l.accent) + "'><div class='comp-head'><div><h2>" + esc(nm(l)) + "</h2><div class='sub'>" +
      esc(sub) + "</div><div class='prog'><i style='width:" + pct + "%'></i></div></div>" + links(l) + "</div>" +
      "<div class='comp-grid'><div class='panel'><h3>" + T("Table", "טבלה") + "</h3>" + table(l) + "</div><div class='side'>" +
      "<div class='panel'><h3>" + T("Top scorers", "מלכי השערים") + "</h3>" + scorers(l) + "</div>" +
      "<div class='panel'><h3>" + T("Expected goals table ", "טבלת שערים צפויים ") + "<small>" + T("best and worst xG difference per game", "הפרש ה־xG למשחק, הטובות והחלשות") + "</small></h3>" + xgPanel(l) + "</div>" +
      "</div></div></section>";
  }
  function render() {
    document.documentElement.lang = he() ? "he" : "en";
    focusBar(); kpis(); strips(); leaders();
    document.getElementById("comps").innerHTML = LIVE.map(liveComp).join("");

    var one = LIVE.length === 1 ? LIVE[0] : null;
    var T2 = [["hLatest", "Latest results", "תוצאות אחרונות"], ["hNext", "Upcoming fixtures", "המשחקים הבאים"],
              ["hLeaders", one ? "Leaders · " + one.name : "Leaders across the leagues", one ? "המובילים · " + one.he : "המובילים בכל הליגות"]];
    T2.forEach(function (x) { document.getElementById(x[0]).textContent = T(x[1], x[2]); });
  }
  // the hero line and the footer are on screen on every tab of the menu: kept in the page's language even while the Overview is hidden
  function shell() {
    document.getElementById("lede").textContent = T("Football stats, match by match: tables, results and fixtures, expected goals, shot and pass maps, and a profile for every player.",
      "סטטיסטיקת כדורגל, משחק אחרי משחק: טבלאות, תוצאות ומשחקים קרובים, שערים צפויים (xG), מפות בעיטות ומסירות ופרופיל לכל שחקן.");
    document.getElementById("foot").textContent = T("Event data from WhoScored and FotMob. xG and xA from our own calibrated models. Updated ",
      "נתוני האירועים מ־WhoScored ומ־FotMob. ה־xG וה־xA מהמודלים המכוילים שלנו. עודכן ") + (HUB.generated || "") + ". ";
    var st = document.createElement("a"); st.href = "status.html"; st.textContent = T("Site status", "מצב האתר");
    document.getElementById("foot").appendChild(st);
  }
  // Drawn only while the Overview is on screen: another tab of the menu (cross.js, #standings...) hides it, and
  // drawing it there would load ~160 crests for nothing. cross.js calls RS_HOME.show() when it shows the Overview.
  var TAB = /^(standings|matches|players|standouts|teams|teamlab|playerlab|xg|data|projection|clubs|tables)(\/|$)/, dirty = true;
  function onScreen() {
    var ov = document.getElementById("ov");
    if (ov && ov.hidden) return false;
    return !TAB.test((location.hash || "").replace(/^#/, ""));
  }
  function draw() {
    document.documentElement.lang = he() ? "he" : "en";
    shell();
    if (!onScreen()) { dirty = true; return; }
    dirty = false; render();
  }
  window.RS_HOME = { show: function () { if (dirty) draw(); } };
  setFocus(readFocus(), false);
  draw();
  window.addEventListener("hashchange", function () { setFocus(readFocus(), false); dirty = true; draw(); });
  new MutationObserver(function () { dirty = true; draw(); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-site-lang"] });
})();
