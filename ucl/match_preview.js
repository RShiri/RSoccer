/* Match preview: the odds of an upcoming match, with the reasons behind them.
   Model (all from the season bundle, nothing fetched): each team's attack and defence from this
   season's matches, measured as 60% xG + 40% goals (xG predicts better, goals keep it honest),
   relative to the league average at that venue, recent games weighted more (half-life 20 games)
   and shrunk toward average when a team has few games. Expected goals = league average at that
   venue x attack x opponent's defence; a Poisson score grid gives win / draw / loss over 90
   minutes and the likeliest scores (a Dixon-Coles draw correction is wired in but off: RHO = 0).
   window.MATCH_PREVIEW.render(host, rec, season) fills `host`; .odds(rec, season) returns the
   numbers (also usable for a played match: it only reads games played before kick-off). */
(function () {
  var esc = window.RS_U.esc;
  function bi(en, he, tag, cls) { tag = tag || "p"; return "<" + tag + (cls ? ' class="' + cls + '"' : "") + ' data-he="' + esc(he) + '">' + esc(en) + "</" + tag + ">"; }
  function f1(x) { return (Math.round(x * 10) / 10).toFixed(1); }
  function f2(x) { return (Math.round(x * 100) / 100).toFixed(2); }
  function pc(x) { return Math.round(x * 100) + "%"; }
  function nth(n) { var s = ["th", "st", "nd", "rd"], v = n % 100; return n + (s[(v - 20) % 10] || s[v] || s[0]); }
  function when(m) { return String(m.kickoff || m.date || ""); }

  var XG_W = 0.6, HALF_LIFE = 20, SHRINK = 3, RHO = 0, MAXG = 10;   // backtested on 2,362 matches (2024-27, four competitions): Brier 0.596 against 0.650 for base rates; the draw correction (RHO) only added error, so it is off

  function blend(xg, g) { return xg == null ? g : XG_W * xg + (1 - XG_W) * g; }
  function poisson(l, k) { var f = 1; for (var i = 2; i <= k; i++) f *= i; return Math.pow(l, k) * Math.exp(-l) / f; }

  function history(season, before) {
    return ((season && season.matches) || []).filter(function (m) {
      return m.played && m.hs != null && m.as != null && (!before || when(m) < before);
    }).sort(function (a, b) { return when(a).localeCompare(when(b)); });
  }

  // Cup ties: data/domestic.js (make_pages.py domestic()) holds the cup clubs' domestic league games. A club's
  // strength there (games before kick-off, recent ones weighted up), put on the cup's scale so each league's cup
  // clubs average out to the cup average, is what its cup games are shrunk toward. Clubs from leagues we don't
  // scrape keep the plain average. Backtest on 450 UCL games 2024-27: Brier 0.579 -> 0.573.
  var DOM_HL = 10, DOM_W = 4;
  function domPrior(season) {
    var X = window.LL_DOMESTIC;
    if (!X || !X.g || !season || !season.matches) return null;
    if (season._domP !== undefined) return season._domP;
    function rate(t, before) {
      var g = X.g[t];
      if (!g) return null;
      var N = 0;
      while (N < g.length && g[N][0] < before) N++;
      if (N < 3) return null;
      var sa = 0, sd = 0, sw = 0;
      for (var i = 0; i < N; i++) { var w = Math.pow(0.5, (N - 1 - i) / DOM_HL); sa += w * g[i][1]; sd += w * g[i][2]; sw += w; }
      return { atk: (sa + 3) / (sw + 3), def: (sd + 3) / (sw + 3), n: N };
    }
    var teams = {}, last = "", by = {}, scale = {};
    season.matches.forEach(function (m) { teams[m.home] = 1; teams[m.away] = 1; if (when(m) > last) last = when(m); });
    Object.keys(teams).forEach(function (t) {
      var l = X.lg[t], r = l && rate(t, last + "~");
      if (!r) return;
      var b = by[l] || (by[l] = { a: 0, d: 0, n: 0 });
      b.a += Math.log(r.atk); b.d += Math.log(r.def); b.n++;
    });
    Object.keys(by).forEach(function (l) { scale[l] = { a: Math.exp(by[l].a / by[l].n), d: Math.exp(by[l].d / by[l].n) }; });
    season._domP = function (t, before) {
      var l = X.lg[t], s = scale[l], r = s && rate(t, before);
      return r ? { atk: r.atk / s.a, def: r.def / s.d, w: DOM_W, n: r.n, league: l } : null;
    };
    return season._domP;
  }

  // a line under the method note when a club's domestic form went into the odds (cup ties)
  function domNote(M) {
    var LN = { laliga: ["La " + "Liga", "הליגה הספרדית"]   // split: make_pages would rename "Champions League" to each competition
             , epl: ["Premier League", "הפרמייר ליג"], seriea: ["Serie A", "הסרייה א"] };
    var q = [[M.H, 0], [M.A, 1]].filter(function (x) { return x[0].prior && x[0].prior.league; });
    if (!q.length) return "";
    var en = [], he = [];
    q.forEach(function (x) {
      var t = x[1] ? M.rec.away : M.rec.home, l = LN[x[0].prior.league] || [x[0].prior.league, x[0].prior.league];
      en.push(t + " (" + l[0] + ")"); he.push(t + " (" + l[1] + ")");
    });
    return bi("Also in these odds: the domestic league form of " + en.join(" and ") + ", put on the Champions League's scale. A club from a league we don't cover starts from the average.",
      "גם בסיכויים האלה: הכושר בליגה המקומית של " + he.join(" ו־") + ", מותאם לרמה של ליגת האלופות. קבוצה מליגה שאנחנו לא מכסים מתחילה מהממוצע.", "p", "mv-story-note");
  }

  function model(rec, season) {
    var played = history(season, when(rec));
    if (played.length < 10) return null;
    var n = played.length, lg = { gH: 0, gA: 0, bH: 0, bA: 0 };
    played.forEach(function (m) {
      lg.gH += m.hs; lg.gA += m.as;
      lg.bH += blend(m.xg_home, m.hs); lg.bA += blend(m.xg_away, m.as);
    });
    Object.keys(lg).forEach(function (k) { lg[k] /= n; });
    function rating(team) {
      var games = played.filter(function (m) { return m.home === team || m.away === team; });
      var N = games.length, sa = 0, sd = 0, sw = 0;
      games.forEach(function (m, i) {
        var w = Math.pow(0.5, (N - 1 - i) / HALF_LIFE), home = m.home === team;
        var bf = home ? blend(m.xg_home, m.hs) : blend(m.xg_away, m.as), ba = home ? blend(m.xg_away, m.as) : blend(m.xg_home, m.hs);
        sa += w * bf / (home ? lg.bH : lg.bA); sd += w * ba / (home ? lg.bA : lg.bH); sw += w;
      });
      // season.prior(team, kickoff) -> {atk, def, w}: a strength from elsewhere (e.g. the club's domestic league)
      // that the games here are shrunk toward instead of the average
      var pf = typeof season.prior === "function" ? season.prior : domPrior(season);
      var P = pf ? pf(team, when(rec)) : null;
      var pa = P ? P.atk : 1, pd = P ? P.def : 1, pw = P ? P.w : SHRINK;
      return { atk: (sa + pw * pa) / (sw + pw), def: (sd + pw * pd) / (sw + pw), n: N, games: games, prior: P };
    }
    var H = rating(rec.home), A = rating(rec.away);
    var lh = lg.bH * H.atk * A.def, la = lg.bA * A.atk * H.def;
    var grid = [], tot = 0;
    for (var i = 0; i <= MAXG; i++) {
      grid.push([]);
      for (var j = 0; j <= MAXG; j++) {
        var p = poisson(lh, i) * poisson(la, j), t = 1;
        if (i === 0 && j === 0) t = 1 - lh * la * RHO;
        else if (i === 0 && j === 1) t = 1 + lh * RHO;
        else if (i === 1 && j === 0) t = 1 + la * RHO;
        else if (i === 1 && j === 1) t = 1 - RHO;
        grid[i].push(p * t); tot += p * t;
      }
    }
    var pH = 0, pD = 0, pA = 0, scores = [];
    for (i = 0; i <= MAXG; i++) for (j = 0; j <= MAXG; j++) {
      var q = grid[i][j] /= tot;
      if (i > j) pH += q; else if (i === j) pD += q; else pA += q;
      scores.push([i, j, q]);
    }
    scores.sort(function (a, b) { return b[2] - a[2]; });
    return { rec: rec, home: pH, draw: pD, away: pA, lh: lh, la: la, scores: scores.slice(0, 3), top: scores.slice(0, 6), grid: grid, H: H, A: A, lg: lg, played: played };
  }

  // Season numbers of one team, for the reasons: per-game xG for/against, goals, venue record, form.
  function profile(team, played) {
    var g = played.filter(function (m) { return m.home === team || m.away === team; });
    var o = { n: g.length, xgf: 0, xga: 0, gf: 0, ga: 0, xn: 0, home: [0, 0, 0, 0], away: [0, 0, 0, 0], form: [], formG: [], formXg: 0, formXn: 0 };
    g.forEach(function (m, i) {
      var h = m.home === team, f = h ? m.hs : m.as, a = h ? m.as : m.hs, xf = h ? m.xg_home : m.xg_away, xa = h ? m.xg_away : m.xg_home;
      o.gf += f; o.ga += a;
      if (xf != null && xa != null) { o.xgf += xf; o.xga += xa; o.xn++; }
      var r = f > a ? "W" : f < a ? "L" : "D", rec = h ? o.home : o.away;
      rec[r === "W" ? 0 : r === "D" ? 1 : 2]++; rec[3] += r === "W" ? 3 : r === "D" ? 1 : 0;
      if (i >= g.length - 5) { o.form.push(r); o.formG.push({ r: r, opp: h ? m.away : m.home, h: h, f: f, a: a, d: String(m.date || "").slice(0, 10) }); if (xf != null && xa != null) { o.formXg += xf - xa; o.formXn++; } }
    });
    return o;
  }
  function rankOf(team, played, key, asc) {
    var teams = {};
    played.forEach(function (m) { teams[m.home] = 1; teams[m.away] = 1; });
    var rows = Object.keys(teams).map(function (t) { var p = profile(t, played); return { t: t, v: p.xn ? (key === "f" ? p.xgf : p.xga) / p.xn : null }; })
      .filter(function (r) { return r.v != null; }).sort(function (a, b) { return asc ? a.v - b.v : b.v - a.v; });
    var i = rows.map(function (r) { return r.t; }).indexOf(team);
    return i < 0 ? null : { r: i + 1, of: rows.length };
  }
  function wdl(r) { return r[0] + "-" + r[1] + "-" + r[2]; }
  function formHe(f) { return f.map(function (r) { return r === "W" ? "נ" : r === "D" ? "ת" : "ה"; }).join(" "); }

  function reasons(rec, M) {
    var H = rec.home, A = rec.away, out = [];
    var ph = profile(H, M.played), pa = profile(A, M.played);
    // 1 · the odds
    var fav = M.home >= M.away ? "home" : "away", favP = M[fav], nm = { home: H, away: A };
    var lean = Math.abs(M.home - M.away) < 0.08 ? ["An even game on paper.", "על הנייר, משחק שקול."] :
      favP >= 0.6 ? [nm[fav] + " are clear favourites.", nm[fav] + " פייבוריטית ברורה."] :
      [nm[fav] + " are slight favourites.", nm[fav] + " פייבוריטית קלה."];
    out.push(bi(lean[0] + " Over 90 minutes: " + H + " win " + pc(M.home) + ", draw " + pc(M.draw) + ", " + A + " win " + pc(M.away) + ".",
      lean[1] + " ב־90 דקות: ניצחון ל־" + H + " " + pc(M.home) + ", תיקו " + pc(M.draw) + ", ניצחון ל־" + A + " " + pc(M.away) + "."));
    // 2 · expected goals and likeliest scores
    var sc = M.scores.map(function (s) { return s[0] + "-" + s[1] + " (" + pc(s[2]) + ")"; }).join(", ");
    out.push(bi("Expected goals for this match: " + H + " " + f1(M.lh) + ", " + A + " " + f1(M.la) + ". Likeliest scores: " + sc + ".",
      "שערים צפויים במשחק: " + H + " " + f1(M.lh) + ", " + A + " " + f1(M.la) + ". התוצאות הסבירות ביותר: " + sc + "."));
    // 3 · attack and defence, the core of the odds
    [[H, ph], [A, pa]].forEach(function (t) {
      var p = t[1]; if (!p.xn) return;
      var rf = rankOf(t[0], M.played, "f", false), ra = rankOf(t[0], M.played, "a", true);
      out.push(bi(t[0] + " create " + f2(p.xgf / p.xn) + " xG a game" + (rf ? " (" + nth(rf.r) + " of " + rf.of + ")" : "") + " and allow " + f2(p.xga / p.xn) +
          (ra ? " (" + nth(ra.r) + " of " + ra.of + ")" : "") + "; " + p.gf + " scored and " + p.ga + " conceded in " + p.n + " games.",
        t[0] + " מייצרת " + f2(p.xgf / p.xn) + " xG למשחק" + (rf ? " (מקום " + rf.r + " מתוך " + rf.of + ")" : "") + " ומאפשרת " + f2(p.xga / p.xn) +
          (ra ? " (מקום " + ra.r + " מתוך " + ra.of + ")" : "") + "; " + p.gf + " שערי זכות ו־" + p.ga + " שערי חובה ב־" + p.n + " משחקים."));
    });
    // 4 · finishing against the chances: the odds lean on xG, so luck on either side matters
    [[H, ph], [A, pa]].forEach(function (t) {
      var p = t[1]; if (!p.xn || p.xn < 4) return;
      var d = p.gf - p.xgf;
      if (Math.abs(d) >= 3) out.push(bi(t[0] + " have scored " + p.gf + " from " + f1(p.xgf) + " xG this season: " + (d > 0 ? "finishing well above their chances, which rarely lasts, so the odds rate them a little below their goal tally." : "finishing well below their chances, so the odds rate them a little above their goal tally."),
        t[0] + " כבשה " + p.gf + " שערים מ־" + f1(p.xgf) + " xG העונה: " + (d > 0 ? "מסיימת הרבה מעל איכות המצבים, דבר שלרוב לא מחזיק, ולכן הסיכויים מעריכים אותה מעט מתחת למאזן השערים שלה." : "מסיימת הרבה מתחת לאיכות המצבים, ולכן הסיכויים מעריכים אותה מעט מעל מאזן השערים שלה.")));
    });
    // 5 · venue: the league's home edge, and each side's record at this venue
    var edge = M.lg.gA > 0 ? (M.lg.gH / M.lg.gA - 1) : 0;
    out.push(bi("Home sides here score " + f2(M.lg.gH) + " goals a game to " + f2(M.lg.gA) + " for away sides (" + (edge >= 0 ? "+" : "") + Math.round(edge * 100) + "%), and that edge is in the odds. " +
        H + " at home: " + wdl(ph.home) + " (W-D-L), " + ph.home[3] + " points; " + A + " away: " + wdl(pa.away) + ", " + pa.away[3] + " points.",
      "קבוצות הבית כאן כובשות " + f2(M.lg.gH) + " שערים למשחק מול " + f2(M.lg.gA) + " לקבוצות החוץ (" + (edge >= 0 ? "+" : "") + Math.round(edge * 100) + "%), והיתרון הזה נכלל בסיכויים. " +
        H + " בבית: " + ph.home[0] + " ניצחונות, " + ph.home[1] + " תיקו, " + ph.home[2] + " הפסדים (" + ph.home[3] + " נקודות); " + A + " בחוץ: " + pa.away[0] + " ניצחונות, " + pa.away[1] + " תיקו, " + pa.away[2] + " הפסדים (" + pa.away[3] + " נקודות)."));
    // 6 · form: the last five, and the xG balance behind them
    var fe = [], fh = [];
    [[H, ph], [A, pa]].forEach(function (t) {
      var p = t[1]; if (p.form.length < 3) return;
      var xd = p.formXn ? (p.formXg >= 0 ? "+" : "") + f2(p.formXg / p.formXn) : null;
      fe.push(t[0] + " " + p.form.join("") + (xd ? " (xG difference " + xd + " a game)" : ""));
      fh.push(t[0] + " " + formHe(p.form) + (xd ? " (הפרש xG " + xd + " למשחק)" : ""));
    });
    if (fe.length) out.push(bi("Last five: " + fe.join(", ") + ". Recent games count more in the odds (a game twenty matches ago counts half).",
      "חמשת המשחקים האחרונים (נ = ניצחון, ת = תיקו, ה = הפסד): " + fh.join(", ") + ". משחקים אחרונים שוקלים יותר בסיכויים (משחק מלפני עשרים משחקים שוקל חצי)."));
    // 7 · an earlier meeting this season
    var met = M.played.filter(function (m) { return (m.home === H && m.away === A) || (m.home === A && m.away === H); }).pop();
    if (met) {
      var xs = met.xg_home != null ? " (xG " + f2(met.xg_home) + "-" + f2(met.xg_away) + ")" : "";
      out.push(bi("They met earlier this season (" + String(met.date || "").slice(0, 10) + "): " + met.home + " " + met.hs + "-" + met.as + " " + met.away + xs + ".",
        "הן כבר נפגשו העונה (" + String(met.date || "").slice(0, 10) + "): " + met.home + " " + met.hs + "-" + met.as + " " + met.away + xs + "."));
    }
    // 8 · small samples
    var few = [[H, M.H.n], [A, M.A.n]].filter(function (t) { return t[1] < 6; });
    if (few.length) out.push(bi("Small sample: " + few.map(function (t) { return t[0] + " " + t[1]; }).join(", ") + " games so far, so their ratings stay close to average and the odds are less certain.",
      "מדגם קטן: " + few.map(function (t) { return t[0] + " " + t[1]; }).join(", ") + " משחקים עד עכשיו, אז הדירוג שלהן נשאר קרוב לממוצע והסיכויים פחות בטוחים."));
    return out;
  }

  /* ---------- the visual layer ---------- */
  function sp(en, he, cls) { return "<span" + (cls ? ' class="' + cls + '"' : "") + ' data-he="' + esc(he) + '">' + esc(en) + "</span>"; }
  function crest(team) {
    var base = (window.MATCH_PREVIEW_LOGO || "");
    var src = window.MATCH_PREVIEW_CREST ? window.MATCH_PREVIEW_CREST(team) : base + encodeURIComponent(String(team).replace(/\//g, "-")) + ".png";
    return base ? '<img src="' + esc(src) + '" alt="" width="34" height="34" onerror="this.style.visibility=\'hidden\'">' : "";
  }
  // 1 · the three outcomes as numbers, then one bar (2px gaps), labels under the bar, never inside it
  function oddsBlock(rec, M) {
    var fav = M.home >= M.away ? "h" : "a";
    var col = function (cls, p, nameEn, nameHe, logo) {
      return '<div class="mp-o ' + cls + (cls === fav ? " fav" : "") + '">' + (logo || "") + '<b>' + pc(p) + "</b>" + sp(nameEn, nameHe, "mp-o-l") + "</div>";
    };
    var seg = function (cls, p, tip) { return '<i class="' + cls + '" style="flex:' + Math.max(p, 0.015).toFixed(3) + '" data-tip="' + esc(tip) + '"></i>'; };
    return '<div class="mp-odds" dir="ltr">' +
      col("h", M.home, rec.home + " win", "ניצחון " + rec.home, crest(rec.home)) + col("d", M.draw, "Draw", "תיקו") + col("a", M.away, rec.away + " win", "ניצחון " + rec.away, crest(rec.away)) +
      '<div class="mp-bar2">' + seg("h", M.home, rec.home + " win · " + pc(M.home)) + seg("d", M.draw, "Draw · " + pc(M.draw)) + seg("a", M.away, rec.away + " win · " + pc(M.away)) + "</div></div>";
  }
  // 2 · expected goals + likeliest scores (bars), and the score grid (one neutral hue, lighter = likelier on the dark surface)
  function goalsBlock(rec, M) {
    var mx = M.top[0][2];
    var list = M.top.map(function (s) {
      var res = s[0] > s[1] ? "h" : s[0] < s[1] ? "a" : "d";
      return '<div class="mp-sc" data-tip="' + esc(rec.home + " " + s[0] + "-" + s[1] + " " + rec.away + " · " + pc(s[2])) + '"><span class="mp-sc-l">' + s[0] + "-" + s[1] +
        '</span><span class="mp-sc-t"><i class="' + res + '" style="width:' + (s[2] / mx * 100).toFixed(1) + '%"></i></span><span class="mp-sc-v">' + pc(s[2]) + "</span></div>";
    }).join("");
    var N = 5, gmax = 0, i, j;
    for (i = 0; i <= N; i++) for (j = 0; j <= N; j++) gmax = Math.max(gmax, M.grid[i][j]);
    var cells = '<div class="mp-g-corner"></div>';
    for (j = 0; j <= N; j++) cells += '<div class="mp-g-ax">' + j + (j === N ? "+" : "") + "</div>";
    for (i = 0; i <= N; i++) {
      cells += '<div class="mp-g-ax">' + i + (i === N ? "+" : "") + "</div>";
      for (j = 0; j <= N; j++) {
        var q = M.grid[i][j], a = Math.pow(q / gmax, 0.75);
        cells += '<div class="mp-g-c' + (q >= gmax * 0.999 ? " top" : "") + (i === j ? " dg" : "") + '" style="background:rgba(236,238,241,' + (0.04 + a * 0.62).toFixed(3) + ");color:" + (a > 0.55 ? "#0c0d10" : "var(--muted)") +
          '" data-tip="' + esc(rec.home + " " + i + "-" + j + " " + rec.away + " · " + (q * 100).toFixed(1) + "%") + '">' + (q >= 0.04 ? Math.round(q * 100) : "") + "</div>";
      }
    }
    return '<div class="mp-two">' +
      '<div class="mp-card"><h3>' + sp("Expected goals", "שערים צפויים") + "</h3>" +
        '<div class="mp-xg" dir="ltr"><div><b>' + f1(M.lh) + "</b><span>" + esc(rec.home) + '</span></div><em>–</em><div><b>' + f1(M.la) + "</b><span>" + esc(rec.away) + "</span></div></div>" +
        "<h3>" + sp("Likeliest scores", "התוצאות הסבירות") + '</h3><div class="mp-scores" dir="ltr">' + list + "</div></div>" +
      '<div class="mp-card"><h3>' + sp("Every score, % chance", "כל תוצאה, סיכוי ב־%") + "</h3>" +
        '<div class="mp-grid-wrap" dir="ltr"><div class="mp-g-yl">' + esc(rec.home) + ' →</div><div><div class="mp-g-xl">' + esc(rec.away) + ' →</div><div class="mp-grid">' + cells + "</div></div></div>" +
        '<p class="mp-cap">' + sp("Lighter = likelier; the framed square is the likeliest score. Below the diagonal " + rec.home + " win, above it " + rec.away + ", on it a draw.",
          "בהיר יותר = סביר יותר; הריבוע הממוסגר הוא התוצאה הסבירה ביותר. מתחת לאלכסון " + rec.home + " מנצחת, מעליו " + rec.away + ", ועליו תיקו.") + "</p></div></div>";
  }
  // 3 · the tale of the tape: mirrored bars on the league's own scale, better value in bold, league rank beside it
  function tapeBlock(rec, M) {
    var teams = {}; M.played.forEach(function (m) { teams[m.home] = 1; teams[m.away] = 1; });
    var P = {}; Object.keys(teams).forEach(function (t) { P[t] = profile(t, M.played); });
    var per = function (p, k) {
      if (k === "xgf") return p.xn ? p.xgf / p.xn : null; if (k === "xga") return p.xn ? p.xga / p.xn : null;
      if (k === "gf") return p.n ? p.gf / p.n : null; if (k === "ga") return p.n ? p.ga / p.n : null;
      if (k === "ppgH") { var hn = p.home[0] + p.home[1] + p.home[2]; return hn ? p.home[3] / hn : null; }
      if (k === "ppgA") { var an = p.away[0] + p.away[1] + p.away[2]; return an ? p.away[3] / an : null; }
      if (k === "form") return p.form.length ? p.form.reduce(function (t, r) { return t + (r === "W" ? 3 : r === "D" ? 1 : 0); }, 0) : null;
    };
    var rows = [
      ["xgf", "xgf", "xG created a game", "xG שנוצר למשחק", false, f2],
      ["xga", "xga", "xG allowed a game", "xG שמאופשר למשחק", true, f2],
      ["gf", "gf", "Goals scored a game", "שערי זכות למשחק", false, f2],
      ["ga", "ga", "Goals conceded a game", "שערי חובה למשחק", true, f2],
      ["ppgH", "ppgA", "Points a game (home / away)", "נקודות למשחק (בית / חוץ)", false, f2],
      ["form", "form", "Points, last five", "נקודות בחמשת האחרונים", false, function (v) { return String(v); }]
    ];
    var html = rows.map(function (r) {
      var all = Object.keys(P).map(function (t) { return per(P[t], r[0]); }).concat(Object.keys(P).map(function (t) { return per(P[t], r[1]); })).filter(function (v) { return v != null; });
      var mx = Math.max.apply(null, all.concat([0.01])), vh = per(P[rec.home], r[0]), va = per(P[rec.away], r[1]);
      if (vh == null || va == null) return "";
      var rank = function (t, k, v) { var vs = Object.keys(P).map(function (x) { return per(P[x], k); }).filter(function (x) { return x != null; }); return 1 + vs.filter(function (x) { return r[4] ? x < v : x > v; }).length; };
      var rh = rank(rec.home, r[0], vh), ra = rank(rec.away, r[1], va), nT = Object.keys(P).length;
      var better = r[4] ? (vh < va ? "h" : va < vh ? "a" : "") : (vh > va ? "h" : va > vh ? "a" : "");
      var cell = function (side, v, rk) {
        return '<div class="mp-t-side ' + side + (better === side ? " win" : "") + '"><span class="mp-t-v">' + r[5](v) + '</span><span class="mp-t-r">#' + rk + '</span><span class="mp-t-track"><i style="width:' + Math.min(100, v / mx * 100).toFixed(1) + '%"></i></span></div>';
      };
      return '<div class="mp-t-row" data-tip="' + esc(r[2] + ": " + rec.home + " " + r[5](vh) + " (#" + rh + " of " + nT + "), " + rec.away + " " + r[5](va) + " (#" + ra + ")" + (r[4] ? " · lower is better" : "")) + '">' +
        cell("h", vh, rh) + '<div class="mp-t-l">' + sp(r[2], r[3]) + (r[4] ? sp(" ↓ better", " ↓ עדיף", "mp-t-lo") : "") + "</div>" + cell("a", va, ra) + "</div>";
    }).join("");
    var chips = function (team) {
      return P[team].formG.map(function (g) {
        return '<i class="mp-f ' + g.r.toLowerCase() + '" data-tip="' + esc((g.h ? "v " : "at ") + g.opp + " " + g.f + "-" + g.a + " · " + g.d) + '">' + g.r + "</i>";
      }).join("");
    };
    return '<div class="mp-card mp-tape"><div class="mp-tape-head" dir="ltr"><div class="h">' + crest(rec.home) + "<b>" + esc(rec.home) + '</b><span class="mp-chips">' + chips(rec.home) + "</span></div>" +
      '<div class="a"><span class="mp-chips">' + chips(rec.away) + "</span><b>" + esc(rec.away) + "</b>" + crest(rec.away) + "</div></div>" +
      '<div class="mp-t" dir="ltr">' + html + "</div>" +
      '<p class="mp-cap">' + sp("Bars on the league's own scale; # = league rank; the better side of each row is bold. Form oldest to newest, hover for the games.",
        "הפסים בסקאלה של הליגה; # = מקום בליגה; הצד הטוב יותר בכל שורה מודגש. הכושר מהישן לחדש, רחפו לראות את המשחקים.") + "</p></div>";
  }
  var tipWired = false;
  function wireTips() {
    if (tipWired) return; tipWired = true;
    var tip = document.getElementById("tooltip");
    if (!tip) return;
    document.addEventListener("pointermove", function (e) {
      var t = e.target && e.target.closest ? e.target.closest(".mv-preview [data-tip]") : null;
      if (!t) { if (tip.getAttribute("data-mp")) { tip.style.opacity = "0"; tip.removeAttribute("data-mp"); } return; }
      tip.textContent = t.getAttribute("data-tip"); tip.style.opacity = "1"; tip.setAttribute("data-mp", "1");
      tip.style.left = Math.min(e.clientX + 14, window.innerWidth - 250) + "px"; tip.style.top = (e.clientY + 14) + "px";
    });
  }

  /* ---------- head to head: earlier meetings in every season we have (data/h2h.js, loaded here) ---------- */
  function h2hLoad(cb) {
    if (window.LL_H2H) { cb(window.LL_H2H); return; }
    var v = (window.LL_INDEX && window.LL_INDEX.v) || "";
    var sc = document.createElement("script");
    sc.src = "data/h2h.js" + (v ? "?v=" + encodeURIComponent(v) : "");
    sc.onload = function () { cb(window.LL_H2H || null); };
    sc.onerror = function () { cb(null); };
    document.head.appendChild(sc);
  }
  function h2hFill(el, rec, X) {
    if (!X) { el.remove(); return; }
    var H = rec.home, A = rec.away, hi = X.teams.indexOf(H), ai = X.teams.indexOf(A);
    var before = String(rec.kickoff || rec.date || "9999").slice(0, 10);
    var ms = hi < 0 || ai < 0 ? [] : X.m.filter(function (r) {
      return ((r[2] === hi && r[3] === ai) || (r[2] === ai && r[3] === hi)) && r[1] < before;
    }).sort(function (a, b) { return a[1] < b[1] ? 1 : -1; });
    var since = (X.seasons[0] || "").replace("-", "/");
    var head = '<h3>' + sp("Head to head", "ראש בראש") + "</h3>";
    if (!ms.length) {
      el.innerHTML = head + bi("No earlier meeting in our data (since " + since + ").", "אין מפגש קודם בנתונים שלנו (מאז " + since + ").", "p", "mp-cap");
      return;
    }
    var w = [0, 0, 0], g = [0, 0], xg = [0, 0], xn = 0;
    ms.forEach(function (r) {
      var hg = r[2] === hi ? r[4] : r[5], ag = r[2] === hi ? r[5] : r[4];
      g[0] += hg; g[1] += ag;
      w[hg > ag ? 0 : hg === ag ? 1 : 2]++;
      if (r[6] != null && r[7] != null) { xn++; xg[0] += r[2] === hi ? r[6] : r[7]; xg[1] += r[2] === hi ? r[7] : r[6]; }
    });
    var n = ms.length;
    var col = function (cls, k, en, he) { return '<div class="mp-o ' + cls + '"><b>' + k + "</b>" + sp(en, he, "mp-o-l") + "</div>"; };
    var seg = function (cls, k, tip) { return k ? '<i class="' + cls + '" style="flex:' + (k / n).toFixed(3) + '" data-tip="' + esc(tip) + '"></i>' : ""; };
    var rows = ms.slice(0, 6).map(function (r) {
      var s = X.seasons[r[0]], hn = X.teams[r[2]], an = X.teams[r[3]], hw = r[4] > r[5], aw = r[5] > r[4];
      var d = new Date(r[1] + "T12:00:00Z"), ds = isNaN(d) ? r[1] : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
      var body = '<span class="mp-h-d">' + esc(ds) + "</span>" +
        '<span class="mp-h-t h' + (hw ? " win" : "") + '">' + esc(hn) + "</span>" +
        '<span class="mp-h-s">' + r[4] + "–" + r[5] + "</span>" +
        '<span class="mp-h-t a' + (aw ? " win" : "") + '">' + esc(an) + "</span>" +
        '<span class="mp-h-x">' + (r[6] != null && r[7] != null ? "xG " + f1(r[6]) + "–" + f1(r[7]) : "") + "</span>";
      return r[8] ? '<a class="mp-h-row" href="match.html?season=' + encodeURIComponent(s) + "&id=" + encodeURIComponent(r[8]) + '">' + body + "</a>"
                  : '<div class="mp-h-row">' + body + "</div>";
    }).join("");
    var xs = xn ? " · xG " + f1(xg[0]) + "–" + f1(xg[1]) + (xn < n ? " (" + xn + ")" : "") : "";
    var xsHe = xn ? ". xG: " + H + " " + f1(xg[0]) + ", " + A + " " + f1(xg[1]) + (xn < n ? " (ב־" + xn + " משחקים)" : "") : "";
    el.innerHTML = head +
      '<div class="mp-odds mp-h2h-rec">' + col("h", w[0], H + " wins", "ניצחונות " + H) + col("d", w[1], "Draws", "תיקו") + col("a", w[2], A + " wins", "ניצחונות " + A) +
      '<div class="mp-bar2">' + seg("h", w[0], H + " " + w[0]) + seg("d", w[1], "Draws " + w[1]) + seg("a", w[2], A + " " + w[2]) + "</div></div>" +
      bi((n === 1 ? "1 meeting" : n + " meetings") + " since " + since + ", goals " + H + " " + g[0] + "–" + g[1] + " " + A + xs + " (home and away games together)." +
         (n > 6 ? " The last 6:" : ""),
         (n === 1 ? "מפגש אחד" : n + " מפגשים") + " מאז " + since + " (משחקי בית וחוץ יחד). שערים: " + H + " " + g[0] + ", " + A + " " + g[1] + xsHe + "." +
         (n > 6 ? " 6 האחרונים:" : ""), "p", "mp-cap") +
      '<div class="mp-h-list">' + rows + "</div>";
    wireTips();
  }

  /* ---------- club colours (LL_INDEX.teamColors: [primary, secondary]) ----------
     Each side takes its primary, else its secondary, else a neutral that reads; a colour must stand out
     from the card it sits on, from the grey of the draw, and (away side) from the home colour. */
  var CC = (function () {
    function rgb(h) {
      h = String(h || "").trim();
      var m = /^rgba?\((\d+),\s*(\d+),\s*(\d+)/.exec(h);
      if (m) return [+m[1], +m[2], +m[3]];
      h = h.replace("#", "");
      if (h.length === 3) h = h.replace(/./g, function (c) { return c + c; });
      var n = parseInt(h, 16);
      return (isNaN(n) || h.length !== 6) ? null : [(n >> 16) & 255, (n >> 8) & 255, n & 255];
    }
    function lab(c) {
      var f = function (v) { v /= 255; return v > 0.04045 ? Math.pow((v + 0.055) / 1.055, 2.4) : v / 12.92; };
      var r = f(c[0]), g = f(c[1]), b = f(c[2]);
      var t = function (v) { return v > 0.008856 ? Math.cbrt(v) : 7.787 * v + 16 / 116; };
      var x = t((r * 0.4124 + g * 0.3576 + b * 0.1805) / 0.95047), y = t(r * 0.2126 + g * 0.7152 + b * 0.0722), z = t((r * 0.0193 + g * 0.1192 + b * 0.9505) / 1.08883);
      return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
    }
    function dE(a, b) {
      var A = rgb(a), B = rgb(b); if (!A || !B) return 100;
      A = lab(A); B = lab(B);
      return Math.sqrt(Math.pow(A[0] - B[0], 2) + Math.pow(A[1] - B[1], 2) + Math.pow(A[2] - B[2], 2));
    }
    function surface(el) {
      var v = el && getComputedStyle(el).getPropertyValue("--plate");
      return (v && rgb(v)) ? v : "#15171c";
    }
    function kit(team) {
      var tc = (window.LL_INDEX && window.LL_INDEX.teamColors) || {};
      if (tc[team]) return tc[team];
      var f = function (s) { return String(s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }, k = f(team);
      for (var t in tc) if (f(t) === k) return tc[t];
      return [];
    }
    function lum(c) {
      return 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]);
      function lin(v) { v /= 255; return v > 0.04045 ? Math.pow((v + 0.055) / 1.055, 2.4) : v / 12.92; }
    }
    function hex(c) { return "#" + c.map(function (v) { return ("0" + Math.round(v).toString(16)).slice(-2); }).join(""); }
    // a club colour too dark for the dark card (navy, black) is lifted toward white, hue kept, until it
    // reaches 2.5:1 contrast with the card
    function lift(c, bg) {
      if (window.RS_U && window.RS_U.day()) return window.RS_U.onPage(c);
      var C = rgb(c), B = rgb(bg); if (!C || !B) return c;
      var lb = lum(B);
      for (var k = 0; k <= 10; k++) {
        var m = C.map(function (v) { return v + (255 - v) * k / 10; });
        var l = lum(m), r = (Math.max(l, lb) + 0.05) / (Math.min(l, lb) + 0.05);
        if (r >= 2.5 || lb > l) return k ? hex(m) : c;
      }
      return c;
    }
    return {
      pair: function (home, away, el) {
        var bg = surface(el), GREY = "#5b6270";
        // another hue as well as another shade: two blues read as one colour (match.js teamColours() does the same)
        function hue(c) { var L = lab(rgb(c)); return Math.hypot(L[1], L[2]) < 15 ? null : Math.atan2(L[2], L[1]) * 180 / Math.PI; }
        function sameHue(p, q) { var x = hue(p), y = hue(q); if (x == null || y == null) return false; var d = Math.abs(x - y); return Math.min(d, 360 - d) < 28; }
        function ok(c, other) { return !!rgb(c) && dE(c, GREY) >= 16 && (!other || dE(c, other) >= 28 && !sameHue(c, other)); }
        var up = function (c) { return c ? lift(c, bg) : c; };
        var kh = kit(home), ka = kit(away);
        var h = [up(kh[0]), up(kh[1]), "#3b82f6"].filter(function (c) { return ok(c); })[0];
        var a = [up(ka[0]), up(ka[1]), "#9fd0ff", "#e6e9f2", "#f0b64a", "#ff4d93"].map(function (c) { return window.RS_U && window.RS_U.day() ? window.RS_U.onPage(c) : c; }).filter(function (c) { return ok(c, h); })[0] || "#9fd0ff";
        return { h: h, a: a };
      }
    };
  })();
  window.RS_CLUB_COLOURS = CC;
  function paint(host, rec) {
    try { var c = CC.pair(rec.home, rec.away, host); host.style.setProperty("--c-h", c.h); host.style.setProperty("--c-a", c.a); } catch (e) { /* keep the defaults */ }
  }

  function bar(rec, M) {
    var seg = function (cls, p, lbl, he) { return '<span class="mp-seg ' + cls + '" style="flex:' + Math.max(p, 0.02).toFixed(3) + '"><b>' + pc(p) + '</b><em data-he="' + esc(he) + '">' + esc(lbl) + "</em></span>"; };
    return '<div class="mp-bar">' + seg("h", M.home, rec.home, rec.home) + seg("d", M.draw, "Draw", "תיקו") + seg("a", M.away, rec.away, rec.away) + "</div>";
  }

  window.MATCH_PREVIEW = {
    odds: model,
    render: function (host, rec, season) {
      if (!host) return false;
      var M = null;
      try { M = model(rec, season); } catch (e) { M = null; }
      if (!M) {
        host.innerHTML = bi("Not enough games played yet this season for a preview.", "עוד לא שוחקו מספיק משחקים העונה בשביל תצוגה מקדימה.");
        return false;
      }
      host.className = "mv-story mv-preview";
      paint(host, rec);
      var R = reasons(rec, M);
      host.innerHTML = oddsBlock(rec, M) + goalsBlock(rec, M) + tapeBlock(rec, M) +
        '<div class="mp-card mp-h2h" id="mpH2h"><h3>' + sp("Head to head", "ראש בראש") + "</h3></div>" +
        '<h3 class="mp-why">' + sp("Why these odds", "למה אלה הסיכויים") + "</h3>" + R.slice(2).join("") +
        bi("Written automatically from this season's results: each team's attack and defence is 60% xG and 40% goals, compared with the league average at that venue, " +
           "with recent games weighted more and few-game teams pulled toward average. The expected goals feed a Poisson score grid. Tested on 2,362 past matches, where it clearly beat plain home/draw/away rates. " +
           "Odds are for 90 minutes; injuries, suspensions and line-ups are not in the data.",
           "נכתב אוטומטית מתוצאות העונה: ההתקפה וההגנה של כל קבוצה הן 60% xG ו־40% שערים, ביחס לממוצע הליגה באותו מגרש (בית או חוץ), " +
           "משחקים אחרונים שוקלים יותר, וקבוצה עם מעט משחקים נמשכת לממוצע. השערים הצפויים נכנסים לטבלת תוצאות לפי התפלגות פואסון. המודל נבדק על 2,362 משחקי עבר, ושם הוא ניבא טוב בבירור משיעורי בית/תיקו/חוץ פשוטים. " +
           "הסיכויים הם ל־90 דקות; פציעות, הרחקות והרכבים לא נמצאים בנתונים.", "p", "mv-story-note") + domNote(M);
      wireTips();
      var hh = host.querySelector("#mpH2h");
      if (hh) h2hLoad(function (X) { h2hFill(hh, rec, X); });
      return true;
    }
  };
})();
