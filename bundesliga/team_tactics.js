/* Team page, the "Tactical analysis" view: the sections drawn from ../pv/tactics/<key>/<season>/<club>.js (tools/tactics.py).
   team.js calls LL_TACTICS.draw(club file, helpers). Every sentence comes in both languages: [English, Hebrew]. */
(function () {
  "use strict";
  var U = window.RS_U, esc = U.esc, LIME = "#d7ff3b", RED = "#ff4a68";
  var X = function (x) { return (x * 1.05).toFixed(1); }, Y = function (y) { return ((100 - y) * 0.68).toFixed(1); };
  var R = function (xg) { return (0.45 + 3.2 * Math.sqrt(Math.max(xg, 0))).toFixed(2); };      // the circle's AREA follows xG
  var last = function (n) { return String(n).split(" ").slice(-1)[0]; };
  var $ = function (id) { return document.getElementById(id); };
  var bi = U.bi, biH = U.biH, link;
  var el = function (tag, en, he) { return "<" + tag + ' data-he-html="' + esc(he) + '">' + en + "</" + tag + ">"; };

  // [English, Hebrew, what is good: 1 more, -1 less, 0 neither]. Ranks: 1 = the best side of the measure
  var RK = {
    goals_pg: ["Goals", "שערים"], xg_pg: ["xG", "xG"], shots_pg: ["Shots", "בעיטות"], box_entry_pg: ["Passes into the box", "מסירות לרחבה"],
    poss: ["Possession", "החזקת כדור"], long_share: ["Share of long passes", "חלק המסירות הארוכות"], gk_short_pct: ["Goal kicks played short", "בעיטות שער קצרות"],
    ppda: ["PPDA: opponent passes per defensive action", "PPDA: מסירות יריבה לכל פעולת הגנה"], passes_per_regain: ["Opponent passes per ball won", "מסירות יריבה לכל חטיפה"],
    regain_high_pg: ["Balls won within 40 m of goal", "חטיפות עד 40 מטר מהשער"], high_regain_shot_pg: ["Shots within 10 s of such a win", "בעיטות תוך 10 שניות מחטיפה כזו"],
    cp5_pct: ["Losses won back within 5 s", "איבודים שהוחזרו תוך 5 שניות"], def_height: ["Height of defensive actions (0–100)", "גובה פעולות ההגנה (0–100)"],
    goalsA_pg: ["Goals against", "שערי חובה"], xgA_pg: ["xG against", "xG נגדה"], shotsA_pg: ["Shots against", "בעיטות נגדה"], opp_box_entry_pg: ["Opponent passes into the box", "מסירות יריבה לרחבה"],
    xg_per_shotA: ["xG per shot against", "xG לבעיטה נגדה"], bigA_pg: ["Big chances against", "הזדמנויות גדולות נגדה"], trans_xg_pg: ["xG against within 15 s of a loss", "xG נגדה תוך 15 שניות מאיבוד"],
    gk_prevented: ["Goals prevented by the keepers (season)", "שערים שהשוערים מנעו (בעונה)"]
  };
  var NEUTRAL = { poss: 1, long_share: 1, gk_short_pct: 1, def_height: 1 };                    // a style, not a quality: no colour
  var GROUPS = [["With the ball", "עם הכדור", 0, 7], ["Pressing", "לחץ", 7, 13], ["Without the ball", "בלי הכדור", 13, 21]];
  var TYPE = { fast: ["Fast attack after a loss", "התקפה מהירה אחרי איבוד"], error: ["Error in their own third", "טעות בשליש שלה"], set: ["Set piece", "מצב נייח"], sustained: ["Longer attack", "התקפה ארוכה"],
    box: ["Loose ball in the box", "כדור חופשי ברחבה"], pen: ["Penalty", "פנדל"], own: ["Own goal", "שער עצמי"] };
  var ASSIST = { short: ["a short pass", "מסירה קצרה"], cross: ["a cross", "הרמה"], through: ["a through ball", "מסירת עומק"], cutback: ["a cut-back", "כדור חוזר לאחור"], long: ["a long ball", "כדור ארוך"],
    setpiece: ["a set piece", "מצב נייח"], none: ["no pass", "בלי מסירה"] };
  var STATE = { top: ["Top third of the table", "השליש העליון"], mid: ["Middle third", "השליש האמצעי"], low: ["Bottom third", "השליש התחתון"] };

  function text(T, k, tag) { return (T[k] || []).map(function (p) { return el(tag || "p", p[0], p[1]); }).join(""); }
  function put(id, html) { var e = $(id); if (e) { e.innerHTML = html || ""; e.hidden = !html; } }
  function table(cls, head, rows) {
    return '<div class="table-scroll"><table class="tt-t ' + cls + '"><thead><tr>' + head.map(function (h, i) { return '<th scope="col"' + (i ? ' class="n"' : "") + ' data-he="' + esc(h[1]) + '">' + esc(h[0]) + "</th>"; }).join("") + "</tr></thead><tbody>" + rows.join("") + "</tbody></table></div>";
  }
  function name(n) { return '<a class="plink" href="' + esc(link(n)) + '"><bdi>' + esc(n) + "</bdi></a>"; }
  function td(v, cls) { return '<td class="n' + (cls ? " " + cls : "") + '">' + (v == null ? "–" : v) + "</td>"; }
  function tip(en, he) { return ' data-tip="' + esc(U.he() ? he : en) + '"'; }

  function pitch(marks, dirEn, dirHe, topEn, topHe) {
    var s = '<svg viewBox="0 -5 105 79" class="tp-pitch tt-p" role="img" aria-label="' + esc(U.he() ? dirHe : dirEn) + '"><rect x="0" y="-5" width="105" height="79" class="tp-turf"/>' +
      '<rect x="0.3" y="0" width="104.4" height="68" class="tp-ln"/><line x1="52.5" y1="0" x2="52.5" y2="68" class="tp-ln"/><circle cx="52.5" cy="34" r="9.15" class="tp-ln"/>' +
      '<rect x="0.3" y="13.8" width="16.2" height="40.4" class="tp-ln"/><rect x="88.5" y="13.8" width="16.2" height="40.4" class="tp-ln"/><rect x="0.3" y="24.8" width="5.2" height="18.4" class="tp-ln"/><rect x="99.5" y="24.8" width="5.2" height="18.4" class="tp-ln"/>';
    if (topEn) s += '<text x="1" y="-1.4" class="tt-l" data-he="' + esc(topHe) + '">' + esc(topEn) + "</text>";
    return s + marks + '<text x="1" y="72.2" class="tt-l" data-he="' + esc(dirHe) + '">' + esc(dirEn) + "</text></svg>";
  }
  function key(items) { return '<div class="tp-legend">' + items.map(function (k) { return '<span><i class="' + (k[3] || "") + '" style="' + (k[3] ? "border-color:" : "background:") + k[2] + '"></i>' + bi(k[0], k[1]) + "</span>"; }).join("") + "</div>"; }

  function shape(d) {
    var N = d.shape, s = "", mxL = Math.max.apply(null, d.links.map(function (l) { return l[2]; }).concat([1])), mxN = Math.max.apply(null, N.map(function (n) { return n[1]; }).concat([1])), taken = [], same = {};
    N.forEach(function (n) { same[last(n[0])] = (same[last(n[0])] || 0) + 1; });                   // two Garcías: with the first letter
    d.links.forEach(function (l) {
      var a = N[l[0]], b = N[l[1]];
      s += '<line x1="' + X(a[2]) + '" y1="' + Y(a[3]) + '" x2="' + X(b[2]) + '" y2="' + Y(b[3]) + '" stroke="' + LIME + '" stroke-opacity=".4" stroke-width="' + (0.3 + 2 * l[2] / mxL).toFixed(2) + '"' + tip(a[0] + " → " + b[0] + ": " + l[2] + " passes", a[0] + " ← " + b[0] + ": " + l[2] + " מסירות") + "/>";
    });
    N.forEach(function (n) { taken.push([+X(n[2]) - 2.6, +Y(n[3]) - 2.6, +X(n[2]) + 2.6, +Y(n[3]) + 2.6]); });
    N.forEach(function (n) {
      var r = 1.4 + 2.2 * Math.sqrt(n[1] / mxN), t = (same[last(n[0])] > 1 ? n[0].charAt(0) + ". " : "") + last(n[0]), w = t.length * 1.75, x = +X(n[2]), y = +Y(n[3]);   // the name goes where it covers no player and no other name
      var at = [[x, y - r - .9, "middle", x - w / 2], [x, y + r + 3.1, "middle", x - w / 2], [x + r + .7, y + 1.1, "start", x + r + .7], [x - r - .7, y + 1.1, "end", x - r - .7 - w]];
      var best = at.map(function (p) {
        var b = [p[3], p[1] - 2.7, p[3] + w, p[1] + .4];
        return [taken.filter(function (q) { return b[0] < q[2] && b[2] > q[0] && b[1] < q[3] && b[3] > q[1]; }).length + (b[0] < 0 || b[2] > 105 ? 3 : 0), p, b];
      }).sort(function (a, b) { return a[0] - b[0]; })[0];
      taken.push(best[2]);
      s += '<circle cx="' + x + '" cy="' + y + '" r="' + r.toFixed(2) + '" fill="' + LIME + '" class="tt-n"' + tip(n[0] + ": " + n[1] + " passes", n[0] + ": " + n[1] + " מסירות") + "/>" +
        '<text x="' + best[1][0].toFixed(1) + '" y="' + best[1][1].toFixed(1) + '" text-anchor="' + best[1][2] + '" class="tt-nm">' + esc(t) + "</text>";
    });
    return '<div class="card tp-pitch-card">' + pitch(s, "Attacking →", "ההתקפה לכיוון →", "Their left", "השמאל שלה") + '<p class="tp-note">' +
      bi("Average place of each player's open-play passes, the eleven with the most starts. Line width = passes between the two.", "המקום הממוצע של המסירות במשחק פתוח, 11 השחקנים שפתחו הכי הרבה. עובי הקו = מספר המסירות בין השניים.") + "</p></div>";
  }
  function longs(d) {
    var s = '<line x1="70" y1="0" x2="70" y2="68" class="tp-ln" stroke-dasharray="1 1"/>';
    d.longs.slice().sort(function (a, b) { return a[4] - b[4]; }).forEach(function (q) {
      s += '<line x1="' + X(q[0]) + '" y1="' + Y(q[1]) + '" x2="' + X(q[2]) + '" y2="' + Y(q[3]) + '" stroke="' + (q[4] ? RED : "#fff") + '" stroke-opacity="' + (q[4] ? 1 : .28) + '" stroke-width="' + (q[4] ? .6 : .3) + '"/>';
      if (q[4]) s += '<circle cx="' + X(q[2]) + '" cy="' + Y(q[3]) + '" r=".9" fill="' + RED + '"/>';
    });
    return pitch(s, "Opponents attack →", "היריבה תוקפת לכיוון →", "This club's right side", "צד ימין של הקבוצה") +
      key([["Completed long ball", "כדור ארוך שהגיע ליעד", "#9aa69e"], ["A shot followed within 10 seconds", "בעיטה הגיעה תוך 10 שניות", RED]]);
  }
  function losses(d) {
    var s = '<line x1="35" y1="0" x2="35" y2="68" class="tp-ln" stroke-dasharray="1 1"/><line x1="70" y1="0" x2="70" y2="68" class="tp-ln" stroke-dasharray="1 1"/>';
    d.loss.slice().sort(function (a, b) { return b[2] - a[2]; }).forEach(function (q) {
      s += '<circle cx="' + X(q[0]) + '" cy="' + Y(q[1]) + '" r="' + R(q[2]) + '" fill="' + RED + '" fill-opacity="' + (q[3] ? .9 : .12) + '" stroke="' + RED + '" stroke-width=".4"' + tip(q[4] + " · xG " + q[2].toFixed(2) + (q[3] ? " · goal" : ""), q[4] + " · xG " + q[2].toFixed(2) + (q[3] ? " · שער" : "")) + "/>";
    });
    return pitch(s, "Attacking →", "ההתקפה לכיוון →", "Their left", "השמאל שלה") + key([["The loss ended in a goal against", "האיבוד נגמר בשער נגדה", RED], ["In a shot (size = xG)", "בבעיטה (גודל = xG)", RED, "ring"]]);
  }

  function ranks(d) {
    var n = d.N;
    return '<div class="tt-ranks">' + GROUPS.map(function (g) {
      return '<div class="card"><h3>' + bi(g[0], g[1]) + "</h3>" + d.rk.slice(g[2], g[3]).map(function (r) {
        var top = Math.max(3, Math.round(n * .22)), low = n - Math.max(3, Math.round(n * .28)) + 1, c = NEUTRAL[r[0]] ? "" : r[3] <= top ? " up" : r[3] >= low ? " dn" : "";
        return '<div class="tt-rk"' + tip("League average " + r[2], "ממוצע הליגה " + r[2]) + "><span>" + bi(RK[r[0]][0], RK[r[0]][1]) + "</span><b>" + r[1] + "</b><small>" + bi("avg " + r[2], "ממוצע " + r[2]) + "</small>" +
          '<em class="tt-pl' + c + '">' + bi(r[3] + "/" + n, r[3] + "/" + n) + '</em><i class="tt-dot"><u style="inset-inline-start:' + (100 * (n - r[3]) / (n - 1)).toFixed(1) + '%"></u></i></div>';
      }).join("") + "</div>";
    }).join("") + '</div><p class="tp-note">' + bi("Per game unless it says otherwise. The dot is the place in the league: the far end is 1st. For possession, long passes, short goal kicks and height, 1st is not better, only a style, so they have no colour (long passes: 1st = the fewest).",
      "למשחק, אם לא כתוב אחרת. הנקודה היא המקום בליגה, והקצה הרחוק הוא מקום 1. בהחזקה, במסירות ארוכות, בבעיטות שער קצרות ובגובה מקום 1 הוא סגנון ולא יתרון, ולכן הם בלי צבע (במסירות ארוכות מקום 1 = הכי מעט).") + "</p>";
  }
  function goals(d) {
    return table("tt-goals", [["Match", "משחק"], ["Scorer", "כובש"], ["Type", "סוג"], ["xG", "xG"], ["How it happened", "איך זה קרה"]], d.goals.map(function (g) {
      return '<tr><td><a href="match.html?season=' + encodeURIComponent(d.season) + "&id=" + encodeURIComponent(g[9]) + '"><bdi>' + esc(g[1]) + "</bdi></a> <small>" + g[2] + "′</small></td><td><bdi>" + esc(g[3]) + "</bdi></td><td>" +
        '<span class="tt-ty' + (g[4] === "fast" || g[4] === "error" ? " hot" : "") + '">' + bi(TYPE[g[4]][0], TYPE[g[4]][1]) + '</span></td><td class="n">' + g[6].toFixed(2) + "</td>" + el("td", esc(g[7]), g[8]) + "</tr>";
    }));
  }
  function matches(d) {
    var mx = Math.max.apply(null, d.res.map(function (r) { return Math.max(r[4], r[5]); }).concat([1]));
    return '<div class="card tt-ms"><h3>' + bi("Match by match: xG against xG allowed", "משחק אחר משחק: xG מול xG נגדה") + "</h3>" + d.res.map(function (r) {
      var a = Math.min(r[4], r[5]), b = Math.max(r[4], r[5]);
      return '<a class="tt-m" href="match.html?season=' + encodeURIComponent(d.season) + "&id=" + encodeURIComponent(r[6]) + '"' + tip("xG " + r[4].toFixed(2) + " v " + r[5].toFixed(2), "xG " + r[4].toFixed(2) + " מול " + r[5].toFixed(2)) + "><span><bdi>" + esc(r[0]) + "</bdi></span><small>" +
        bi(r[1] === "H" ? "home" : "away", r[1] === "H" ? "בית" : "חוץ") + " " + r[2] + "–" + r[3] + '</small><i><s class="' + (r[4] >= r[5] ? "w" : "l") + '" style="inset-inline-start:' + (100 * a / mx).toFixed(1) + "%;width:" + (100 * (b - a) / mx).toFixed(1) + '%"></s><u class="f" style="inset-inline-start:' + (100 * r[4] / mx).toFixed(1) +
        '%"></u><u class="a" style="inset-inline-start:' + (100 * r[5] / mx).toFixed(1) + '%"></u></i></a>';
    }).join("") + '<div class="tp-legend"><span><i class="f"></i>' + bi("xG", "xG שלה") + '</span><span><i class="a"></i>' + bi("xG against", "xG נגדה") + "</span></div></div>";
  }
  function squad(d) {
    var sg = function (v, good) { return v == null ? "<td class='n'>–</td>" : '<td class="n ' + (Math.abs(v) < .15 ? "" : (v > 0) === good ? "up" : "dn") + '">' + (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(2) + "</td>"; };
    return table("tt-sq", [["Player", "שחקן"], ["Minutes", "דקות"], ["Goals", "שערים"], ["Assists", "בישולים"], ["xG", "xG"], ["xA", "xA"], ["PV per 90", "PV ל־90"], ["xG with him", "xG איתו"], ["xG against with him", "xG נגדה איתו"]], d.pl.map(function (p) {
      return "<tr><td>" + name(p[0]) + " <small>" + esc(p[1] || "") + "</small></td>" + td(p[2].toLocaleString("en-US")) + td(p[3]) + td(p[4]) + td(p[5].toFixed(1)) + td(p[6].toFixed(1)) + td(p[7] == null ? null : p[7].toFixed(2)) + sg(p[10], true) + sg(p[11], false) + "</tr>";
    })) + '<p class="tp-note">' + bi("With him: the club's xG per 90 with the player on the pitch, minus without him. It also depends on who plays beside him and against whom. PV = possession value: how much his passes and dribbles raise the chance to score.",
      "איתו: ה־xG של הקבוצה ל־90 דקות כשהשחקן על המגרש, פחות כשהוא לא. זה תלוי גם במי שמשחק לידו ומול מי. PV = ערך החזקה: כמה המסירות והדריבלים שלו מעלים את הסיכוי לכבוש.") + "</p>";
  }

  // the short version, on the Overview
  function brief(d) {
    var T = d.t;
    return '<div class="tt-brief"><h2 class="tt-h1">' + el("span", T.h1[0][0], T.h1[0][1]) + "</h2>" + (T.plan ? "<h3>" + bi("How to play against them", "איך לשחק נגדה") + "</h3><ol>" + text(T, "plan", "li") + "</ol>" : "") +
      '<button type="button" class="tt-go">' + bi("Open the tactical analysis", "לניתוח הטקטי המלא") + "</button></div>";
  }

  function draw(d, o) {
    var T = d.t; link = o.link;
    put("ttTop", '<p class="tt-h1">' + el("span", T.h1[0][0], T.h1[0][1]) + '</p><div class="tt-3">' + [["what", "What works", "מה עובד"], ["weak", "Where it hurts", "איפה זה כואב"], ["plan", "How to play against them", "איך לשחק נגדה"]].map(function (c) {
      return '<div class="card tt-c ' + c[0] + '"><h3>' + bi(c[1], c[2]) + "</h3><ul>" + text(T, c[0], "li") + "</ul></div>";
    }).join("") + "</div>");
    put("ttRanks", ranks(d));
    put("ttBuild", '<div class="tp-grid2">' + shape(d) + '<div class="tt-tx">' + text(T, "buildup") + table("tt-rc", [["Receives in his own half", "מקבל בחצי שלו"], ["Passes", "מסירות"], ["Loses next", "מאבד מיד"], ["Plays forward", "מוסר קדימה"]], d.recv.map(function (r) {
      return "<tr><td>" + name(r[0]) + "</td>" + td(r[1]) + td(r[2].toFixed(1) + "%") + td(r[3].toFixed(0) + "%") + "</tr>";
    })) + "</div></div>");
    put("ttKeeper", T.keeperplay ? '<div class="tt-tx">' + text(T, "keeperplay") + "</div>" : "");
    put("ttPress", '<div class="tt-tx">' + text(T, "press") + "</div>");
    put("ttChances", '<div class="tp-grid2"><div class="tt-tx">' + text(T, "chances") + "</div><div>" + table("tt-cr", [["Sets up shots", "מכין בעיטות"], ["Shots", "בעיטות"], ["Worth xG", "שוות xG"], ["Goals", "שערים"]], d.crea.map(function (c) {
      return "<tr><td>" + name(c[0]) + "</td>" + td(c[1]) + td(c[2].toFixed(1)) + td(c[3]) + "</tr>";
    })) + table("tt-cr", [["Shots after", "בעיטות אחרי"], ["Shots", "בעיטות"], ["xG", "xG"], ["Goals", "שערים"]], d.assist.map(function (c) {
      return "<tr><td>" + bi(ASSIST[c[0]][0], ASSIST[c[0]][1]) + "</td>" + td(c[1]) + td(c[2].toFixed(1)) + td(c[3]) + "</tr>";
    })) + "</div></div>");
    put("ttGoals", '<div class="tt-tx">' + text(T, "goals") + "</div>" + (d.goals.length ? goals(d) : ""));
    put("ttLong", '<div class="tp-grid2"><div class="card tp-pitch-card"><h3>' + bi("Long balls against them", "כדורים ארוכים נגדה") + "</h3>" + longs(d) + text(T, "long") + '</div><div class="card tp-pitch-card"><h3>' + bi("Losses that became a shot against", "איבודים שהפכו לבעיטה נגדה") + "</h3>" + losses(d) + text(T, "loss") + "</div></div>");
    put("ttPhases", '<div class="tp-grid2">' + matches(d) + '<div class="tt-tx">' + text(T, "phases") + table("tt-ti", [["Against", "מול"], ["Matches", "משחקים"], ["Points", "נקודות"], ["Goals", "שערים"], ["xG a game", "xG למשחק"], ["xG against", "xG נגדה"]], d.tiers.map(function (t) {
      return "<tr><td>" + bi(STATE[t[0]][0], STATE[t[0]][1]) + "</td>" + td(t[1]) + td(t[2]) + td("<bdi dir='ltr'>" + t[3] + "–" + t[4] + "</bdi>") + td(t[5].toFixed(2)) + td(t[6].toFixed(2)) + "</tr>";
    })) + "</div></div>");
    put("ttPlayers", '<div class="tt-3">' + (T.cards || []).map(function (c) {
      var a = c[0].split(" | "), b = c[1].split(" | ");
      return '<div class="card tt-c">' + el("h3", a[0], b[0]) + el("p", a[1], b[1]) + "</div>";
    }).join("") + '</div><div class="tt-tx">' + text(T, "keeper") + "</div>" + squad(d));
    put("ttPlan", '<div class="tp-grid2"><div class="card tt-c weak"><h3>' + bi("How to play against them", "איך לשחק נגדה") + "</h3><ol>" + text(T, "beat", "li") + '</ol></div><div class="card tt-c what"><h3>' + bi("What they should fix", "מה כדאי לה לתקן") + "</h3><ol>" + text(T, "fix", "li") + "</ol></div></div>");
    put("ttMethod", '<div class="tt-tx">' + el("p", "<b>Pilot.</b> Made automatically from " + d.n + " league matches, up to " + d.last + ". " + (d.own ? "The sentences were written by an AI from the same numbers and read by a person; a sentence whose numbers have moved goes back to a fixed rule." : "The sentences are fixed rules: each one appears when the club is among the best or the weakest in the league in that measure.") +
      " The numbers are filled in again after every round. The tactical points stay as they are, and change only when the numbers behind them clearly do.", "<b>פיילוט.</b> נוצר אוטומטית מ־" + d.n + " משחקי ליגה, עד " + d.last + ". " + (d.own ? "המשפטים נכתבו בידי AI מתוך אותם מספרים ונקראו בידי אדם. משפט שהמספרים שלו זזו חוזר לכלל קבוע." : "המשפטים הם כללים קבועים: כל אחד מופיע כשהקבוצה בין הטובות או בין החלשות בליגה באותו מדד.") + " המספרים מתעדכנים אחרי כל מחזור. הנקודות הטקטיות נשארות, ומשתנות רק כשהמספרים שמאחוריהן משתנים בבירור.") +
      el("p", "<b>What the numbers cannot say.</b> Events show what happened to the ball, not where the other players stood. A suggestion here is a place to look on video, not a conclusion. The way each goal began is read from the events by rules, and a rule can be wrong about a single goal.",
        "<b>מה המספרים לא יודעים.</b> האירועים מראים מה קרה לכדור, ולא איפה עמדו שאר השחקנים. הצעה כאן היא מקום לבדוק בווידאו, לא מסקנה. הדרך שבה התחיל כל שער נקבעת לפי כללים, וכלל יכול לטעות בשער בודד.") + "</div>");
  }
  function clear() { ["ttTop", "ttRanks", "ttBuild", "ttKeeper", "ttPress", "ttChances", "ttGoals", "ttLong", "ttPhases", "ttPlayers", "ttPlan", "ttMethod"].forEach(function (i) { put(i, ""); }); }
  window.LL_TACTICS = { draw: draw, brief: brief, clear: clear };
})();
