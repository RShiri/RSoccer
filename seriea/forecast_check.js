/* How good are the match odds? (Projection tab)
   Every played match of the season is given the odds the match preview gives (match_preview.js
   MATCH_PREVIEW.odds), worked out only from the games before its kick-off, then compared with the
   result: how often the favourite won, the Brier score against plain home/draw/away rates, a
   calibration chart (when we said 60%, did it happen about 60% of the time?) and the biggest upsets.
   window.FORECAST_CHECK.render(host, seasonData, seasonKey). */
(function () {
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function sp(en, he, cls) { return "<span" + (cls ? ' class="' + cls + '"' : "") + ' data-he="' + esc(he) + '">' + esc(en) + "</span>"; }
  function para(en, he, cls) { return "<p" + (cls ? ' class="' + cls + '"' : "") + ' data-he="' + esc(he) + '">' + esc(en) + "</p>"; }
  function pc(x) { return Math.round(x * 100) + "%"; }
  function isHe() { return document.documentElement.getAttribute("data-site-lang") === "he"; }
  function when(m) { return String(m.kickoff || m.date || ""); }

  var cache = {};
  function score(D, key) {
    var sig = key + ":" + (D.matches || []).filter(function (m) { return m.played; }).length;
    if (cache[sig]) return cache[sig];
    var odds = window.MATCH_PREVIEW && window.MATCH_PREVIEW.odds;
    if (!odds) return null;
    var played = (D.matches || []).filter(function (m) { return m.played && m.hs != null && m.as != null; })
      .sort(function (a, b) { return when(a).localeCompare(when(b)); });
    var rows = [], base = [0, 0, 0], seen = 0;
    played.forEach(function (m) {
      var res = m.hs > m.as ? 0 : m.hs === m.as ? 1 : 2, M = null;
      try { M = odds(m, D); } catch (e) { M = null; }
      if (M && seen >= 10) {
        var p = [M.home, M.draw, M.away], b = base.map(function (v) { return v / seen; });
        var br = 0, bb = 0;
        for (var k = 0; k < 3; k++) { var o = k === res ? 1 : 0; br += (p[k] - o) * (p[k] - o); bb += (b[k] - o) * (b[k] - o); }
        rows.push({ m: m, p: p, res: res, brier: br, base: bb });
      }
      base[res]++; seen++;
    });
    return (cache[sig] = rows);
  }

  function chart(rows) {
    // calibration: every match gives three (probability, happened?) pairs; ten 10% bins
    var bins = [];
    for (var i = 0; i < 10; i++) bins.push({ n: 0, p: 0, hit: 0 });
    rows.forEach(function (r) {
      r.p.forEach(function (p, k) {
        var b = bins[Math.min(9, Math.floor(p * 10))];
        b.n++; b.p += p; b.hit += k === r.res ? 1 : 0;
      });
    });
    var W = 520, H = 330, L = 46, R = 14, T = 14, B = 42, pw = W - L - R, ph = H - T - B;
    var x = function (v) { return L + v * pw; }, y = function (v) { return T + (1 - v) * ph; };
    var g = "";
    for (var t = 0; t <= 10; t += 2) {
      var v = t / 10;
      g += '<line class="fc-grid" x1="' + x(0) + '" x2="' + x(1) + '" y1="' + y(v) + '" y2="' + y(v) + '"/>' +
           '<text class="fc-ax" x="' + (L - 8) + '" y="' + (y(v) + 4) + '" text-anchor="end">' + (t * 10) + "%</text>" +
           '<text class="fc-ax" x="' + x(v) + '" y="' + (T + ph + 18) + '" text-anchor="middle">' + (t * 10) + "%</text>";
    }
    g += '<line class="fc-diag" x1="' + x(0) + '" y1="' + y(0) + '" x2="' + x(1) + '" y2="' + y(1) + '"/>';
    var maxN = Math.max.apply(null, bins.map(function (b) { return b.n; }).concat([1]));
    bins.forEach(function (b, i) {
      if (b.n < 5) return;
      var px = b.p / b.n, py = b.hit / b.n, r = 4 + 6 * Math.sqrt(b.n / maxN);
      g += '<circle class="fc-hit" cx="' + x(px).toFixed(1) + '" cy="' + y(py).toFixed(1) + '" r="22" ' +
           'data-lo="' + (i * 10) + '" data-hi="' + (i * 10 + 10) + '" data-n="' + b.n + '" data-said="' + pc(px) + '" data-got="' + pc(py) + '"/>' +
           '<circle class="fc-dot" cx="' + x(px).toFixed(1) + '" cy="' + y(py).toFixed(1) + '" r="' + r.toFixed(1) + '"/>';
    });
    return '<svg class="fc-chart" viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Calibration: predicted chance against how often it happened">' + g +
      '<text class="fc-lab" x="' + (L + pw / 2) + '" y="' + (H - 4) + '" text-anchor="middle" data-he="מה שאמרנו (הסיכוי לפני המשחק)">What we said (the chance before kick-off)</text>' +
      '<text class="fc-lab" transform="translate(12 ' + (T + ph / 2) + ') rotate(-90)" text-anchor="middle" data-he="כמה פעמים זה קרה">How often it happened</text></svg>';
  }

  function wireTips(host) {
    var tip = document.getElementById("tooltip");
    if (!tip) return;
    host.querySelectorAll(".fc-hit").forEach(function (c) {
      c.addEventListener("mousemove", function (e) {
        var d = c.dataset;
        tip.innerHTML = isHe()
          ? '<div class="t-team">אמרנו ' + d.lo + "–" + d.hi + "%</div><div class=\"t-line\">" + d.n + " תוצאות אפשריות, ממוצע " + d.said + ". קרו: " + d.got + ".</div>"
          : '<div class="t-team">We said ' + d.lo + "–" + d.hi + "%</div><div class=\"t-line\">" + d.n + " possible outcomes, average " + d.said + ". They happened: " + d.got + ".</div>";
        tip.style.opacity = "1";
        tip.style.left = Math.min(e.clientX + 14, window.innerWidth - 250) + "px";
        tip.style.top = (e.clientY + 14) + "px";
      });
      c.addEventListener("mouseleave", function () { tip.style.opacity = "0"; });
    });
  }

  window.FORECAST_CHECK = {
    render: function (host, D, key) {
      if (!host) return;
      var rows = score(D, key);
      var head = '<div class="section-head fc-head"><h2 data-he="כמה הסיכויים שלנו צדקו?">How good are our match odds?</h2>' +
        para("Every match played this season, with the odds our match preview gives, worked out only from the games before its kick-off, then checked against the result.",
             "כל משחק ששוחק העונה, עם הסיכויים שהתצוגה המקדימה נותנת, מחושבים רק מהמשחקים שלפני שריקת הפתיחה, ובדוקים מול התוצאה.") + "</div>";
      if (!rows || rows.length < 10) {
        host.innerHTML = head + para("Not enough matches yet: the check starts once ten games have been played and needs at least ten more.",
          "עוד אין מספיק משחקים: הבדיקה מתחילה אחרי עשרה משחקים וצריכה לפחות עשרה נוספים.", "hint");
        return;
      }
      var n = rows.length, fav = 0, strong = 0, strongW = 0, br = 0, bb = 0;
      rows.forEach(function (r) {
        var top = r.p.indexOf(Math.max.apply(null, r.p));
        if (top === r.res) fav++;
        if (Math.max(r.p[0], r.p[2]) >= 0.65) { strong++; if ((r.p[0] >= 0.65 ? 0 : 2) === r.res) strongW++; }
        br += r.brier; bb += r.base;
      });
      var skill = 1 - br / bb;
      var tile = function (v, en, he, sub, subHe) {
        return '<div class="stat"><div class="v">' + v + '</div><div class="k" data-he="' + esc(he) + '">' + esc(en) + "</div>" +
          (sub ? '<div class="fc-sub" data-he="' + esc(subHe) + '">' + esc(sub) + "</div>" : "") + "</div>";
      };
      var tiles = '<div class="stats-strip fc-tiles">' +
        tile(n, "Matches checked", "משחקים שנבדקו", "from the 11th game on", "מהמשחק ה־11 ואילך") +
        tile(pc(fav / n), "Favourite won", "הפייבוריטית ניצחה", fav + " of " + n, fav + " מתוך " + n) +
        (strong ? tile(pc(strongW / strong), "Won at 65%+", "ניצחה כשנתנו 65%+", strongW + " of " + strong + " strong favourites", strongW + " מתוך " + strong + " פייבוריטיות ברורות") : "") +
        tile((skill >= 0 ? "+" : "−") + Math.abs(Math.round(skill * 100)) + "%", "Better than simple rates", "טוב יותר משיעורים פשוטים",
             "Brier " + (br / n).toFixed(3) + " vs " + (bb / n).toFixed(3), "Brier ‏" + (br / n).toFixed(3) + " מול " + (bb / n).toFixed(3)) +
        "</div>";
      var ups = rows.slice().sort(function (a, b) { return a.p[a.res] - b.p[b.res]; }).slice(0, 5).map(function (r) {
        var m = r.m, d = new Date(when(m)), ds = isNaN(d) ? String(m.date || "") : d.toLocaleDateString("en-GB", { day: "numeric", month: "short" });
        var what = r.res === 1 ? ["a draw", "תיקו"] : [(/^[aeiou]/i.test(r.res === 0 ? m.home : m.away) ? "an " : "a ") + (r.res === 0 ? m.home : m.away) + " win", "ניצחון " + (r.res === 0 ? m.home : m.away)];
        return '<a class="fc-up" href="match.html?season=' + encodeURIComponent(key) + "&id=" + encodeURIComponent(m.id) + '">' +
          '<span class="fc-up-d">' + esc(ds) + "</span>" +
          '<span class="fc-up-m">' + esc(m.home) + " <b>" + m.hs + "–" + m.as + "</b> " + esc(m.away) + "</span>" +
          '<span class="fc-up-p">' + sp("we gave " + what[0] + " " + pc(r.p[r.res]), "נתנו ל" + what[1] + " " + pc(r.p[r.res])) + "</span></a>";
      }).join("");
      host.innerHTML = head + tiles +
        '<div class="fc-two"><div class="card fc-card"><h3 data-he="כיול: כשאמרנו X%, זה קרה X% מהפעמים?">Calibration: when we said X%, did it happen X% of the time?</h3>' + chart(rows) +
        para("Each dot is every outcome (home win, draw, away win) we gave a chance in that 10% band; bigger dots, more outcomes. On the dashed line, the odds were right; above it, things happened more often than we said.",
             "כל נקודה היא כל התוצאות (ניצחון בית, תיקו, ניצחון חוץ) שנתנו להן סיכוי בטווח של 10% הזה; נקודה גדולה = יותר תוצאות. על הקו המקווקו הסיכויים צדקו; מעליו, דברים קרו יותר ממה שאמרנו.", "fc-note") + "</div>" +
        '<div class="card fc-card"><h3 data-he="ההפתעות הגדולות">Biggest upsets</h3><div class="fc-ups">' + ups + "</div>" +
        para("The results we gave the lowest chance. Brier score: the squared error of the three odds (0 is perfect); simple rates means the home/draw/away shares of the games before.",
             "התוצאות שנתנו להן את הסיכוי הנמוך ביותר. ציון Brier: השגיאה בריבוע של שלושת הסיכויים (0 = מושלם); שיעורים פשוטים = אחוזי ניצחון בית/תיקו/חוץ מהמשחקים שלפני.", "fc-note") + "</div></div>";
      wireTips(host);
    }
  };
})();
