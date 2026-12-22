/* Helpers shared by every competition page (loaded before the page's own scripts, see the <script> list of
   index / match / team / compare.html). One copy here instead of one per file, so the pages can't drift apart:
   e.g. the same xG rounded the same way in the match header and in the story under it.
   rsoccer.js keeps its own small copies: it also runs on the home page, which doesn't load this file. */
(function () {
  "use strict";
  var ENT = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  window.RS_U = {
    // part of a URL, decoded; "" when it is malformed (a cut-off link like ?id=%E0%A4%A throws in decodeURIComponent)
    dec: function (s) { try { return decodeURIComponent(s || ""); } catch (e) { return ""; } },
    // a lookup table keyed by names from the URL, without Object's own keys ("constructor" is not a club or a season)
    bare: function (o) { return o && Object.setPrototypeOf ? Object.setPrototypeOf(o, null) : o; },
    // a club name without case and accents: "Deportivo Alavés" = "Deportivo Alaves"
    fold: function (s) { return String(s == null ? "" : s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim(); },
    // does this competition split clubs level on points by the games between them? (league.json "tiebreak")
    h2h: function () { return document.documentElement.getAttribute("data-tiebreak") === "h2h"; },
    // A league table in order. rows: [{t, p, gd, gf}], games: every game counted in them [{home, away, hs, as}].
    // Spain and Italy: level clubs are ordered by their own games (points, then goal difference) once all of
    // those are played; until then, and everywhere else, goal difference and goals scored decide.
    // lot(t): the last resort, default the club's name. Same rule as rank_rows() in the pipelines' build_data.py.
    rank: function (rows, games, h2h, lot) {
      var cmp = function (a, b) { return b.gd - a.gd || b.gf - a.gf || (lot ? lot(a.t) - lot(b.t) : a.t < b.t ? -1 : 1); };
      rows = rows.slice().sort(function (a, b) { return b.p - a.p || cmp(a, b); });
      for (var i = 0; h2h && i < rows.length; i = j) {
        var j = i + 1;
        while (j < rows.length && rows[j].p === rows[i].p) j++;
        var n = j - i, T = {}, seen = 0;
        if (n < 2) continue;
        rows.slice(i, j).forEach(function (r) { T[r.t] = { p: 0, gd: 0 }; });
        for (var k = 0; k < games.length; k++) {
          var g = games[k], H = T[g.home], A = T[g.away], d = g.hs - g.as;
          if (!H || !A) continue;
          seen++; H.gd += d; A.gd -= d;
          if (d > 0) H.p += 3; else if (d < 0) A.p += 3; else { H.p++; A.p++; }
        }
        if (seen < n * (n - 1)) continue;
        rows.slice(i, j).sort(function (a, b) { return T[b.t].p - T[a.t].p || T[b.t].gd - T[a.t].gd || cmp(a, b); })
          .forEach(function (r, x) { rows[i + x] = r; });
      }
      return rows;
    },
    // How a chance was made (tools/possession_value.py chance_class), in the order the bars stack:
    // [key, English, Hebrew, colour, English definition, Hebrew definition]
    CHANCE: [
      ["counter", "Counter-attack", "מתפרצת", "#ffb020", "ball won in its own half, shot within 15 seconds", "כדור שנחטף בחצי שלה ובעיטה תוך 15 שניות"],
      ["high", "Won high", "חטיפה גבוהה", "#ff6b3d", "ball won in the opponent's half, shot within 15 seconds", "כדור שנחטף בחצי של היריבה ובעיטה תוך 15 שניות"],
      ["cutback", "Cutback", "מסירה לאחור מהקו", "#3fa9f5", "pass from the byline area, wide of the posts, played back into the middle of the box", "מסירה מאזור קו השער, מחוץ לקורות, אחורה למרכז הרחבה"],
      ["cross", "Cross", "הרמה", "#9fd0ff", "the last pass was a cross", "המסירה האחרונה הייתה הרמה"],
      ["through", "Through ball", "כדור עומק", "#c58cff", "the last pass was a through ball", "המסירה האחרונה הייתה כדור עומק"],
      ["open", "Other passing move", "מהלך מסירות אחר", "#7ad8c8", "any other pass in the 6 seconds before the shot", "כל מסירה אחרת ב־6 השניות שלפני הבעיטה"],
      ["solo", "Solo or loose ball", "אישי או כדור חופשי", "#e0a3c8", "no team-mate's pass in the 6 seconds before: a dribble, a rebound, a loose ball", "בלי מסירה של חבר לקבוצה ב־6 השניות שלפני: דריבל, ריבאונד, כדור חופשי"],
      ["corner", "Corner", "קרן", "#8b929d", "from a corner", "מקרן"],
      ["setpiece", "Free kick or other set play", "בעיטה חופשית או מצב נייח אחר", "#5d6470", "direct free kicks, and moves from free kicks and throw-ins", "בעיטות חופשיות ישירות, ומהלכים מבעיטות חופשיות ומחלבונים"],
      ["pen", "Penalty", "פנדל", "#3a3f48", "penalties", "פנדלים"]
    ],
    // ../pv/chances_<key>_<season>.js (possession_value.py): window.LL_CH[key][season]; cb() once it is in
    // (at once when it is already there; not at all when there is no file)
    chances: function (season, cb) {
      var key = location.pathname.split("/").slice(-2)[0], C = window.LL_CH && window.LL_CH[key] && window.LL_CH[key][season];
      if (C) return C;
      // every caller waiting for the same file is called back once it is in
      var id = key + "/" + season, W = (RS_U._chWait = RS_U._chWait || {}), GONE = (RS_U._chGone = RS_U._chGone || {});
      if (GONE[id]) return null;   // no file for this season (a 404 once is enough)
      if (W[id]) { if (W[id].indexOf(cb) < 0) W[id].push(cb); return null; }
      W[id] = [cb];
      var sc = document.createElement("script"), v = (window.LL_INDEX && window.LL_INDEX.v) || "";
      sc.src = "../pv/chances_" + encodeURIComponent(key) + "_" + encodeURIComponent(season) + ".js?v=" + encodeURIComponent(v);
      sc.onload = function () { var l = W[id]; W[id] = null; if (window.LL_CH && window.LL_CH[key] && window.LL_CH[key][season]) l.forEach(function (f) { f(); }); };
      sc.onerror = function () { W[id] = null; GONE[id] = 1; sc.remove(); };
      document.head.appendChild(sc);
      return null;
    },
    // A club's style: for each chance type (penalties left out), its share of the club's xG minus the league's share,
    // in percentage points ([[CHANCE entry, diff], ...]). Shares, not amounts: a strong side does not lead every type.
    chanceStyle: function (C, team, side) {
      var K = RS_U.CHANCE.filter(function (c) { return c[0] !== "pen"; }), o = C.t[team];
      if (!o || !o[side]) return null;
      function shares(d) {
        var v = K.map(function (c) { return d[c[0]] ? d[c[0]][1] : 0; }), s = v.reduce(function (a, b) { return a + b; }, 0);
        return v.map(function (x) { return s ? x / s * 100 : 0; });
      }
      var t = shares(o[side]), l = shares(C.lg);
      return K.map(function (c, i) { return [c, t[i] - l[i]]; });
    },
    // Fair result: who the match's own numbers say should have won. m: a match row of data.js.
    // xG FAIR_GAP or more apart: the side with more xG. Closer: a draw, unless one side dominated: at least
    // FAIR_DOM times the other (and 2+ more) in three of shots, shots on target, big chances and box entries, with
    // the other side ahead that way in none. FAIR_GAP 0.4 makes 25% of 3,782 league games draws (really 24.5%).
    // Returns {r: 1 home / 0 draw / -1 away, why: "xg" | "level" | "dom"}, or null without xG.
    FAIR_GAP: 0.4, FAIR_DOM: 1.8,
    fairResult: function (m) {
      if (!m || m.xg_home == null || m.xg_away == null) return null;
      var d = Math.round((m.xg_home - m.xg_away) * 100) / 100, st = m.stats || {}, v = [0, 0];
      if (Math.abs(d) >= window.RS_U.FAIR_GAP) return { r: d > 0 ? 1 : -1, why: "xg" };
      [st.shots, st.sot, st.big_chances, m.box].forEach(function (x) {
        if (!x || x[0] == null || x[1] == null) return;
        [0, 1].forEach(function (i) {
          if (x[i] >= window.RS_U.FAIR_DOM * Math.max(x[1 - i], 1) && x[i] - x[1 - i] >= 2) v[i]++;
        });
      });
      if (v[0] >= 3 && !v[1]) return { r: 1, why: "dom" };
      if (v[1] >= 3 && !v[0]) return { r: -1, why: "dom" };
      return { r: 0, why: "level" };
    },
    // design D ("Daylight", daylight.css) is on: the page is white, the pitches stay green
    day: function () { return document.documentElement.getAttribute("data-site-style") === "d"; },
    // a club colour for a line or a bar on the page. In D a pale one (white, yellow) is darkened, hue kept, until it
    // stands out from white and the light panels (3:1); in the other designs it comes back as it is.
    onPage: function (c) {
      var m = /^#?([0-9a-f]{6})$/i.exec(String(c || "").trim());
      if (!m || !window.RS_U.day()) return c;
      var n = parseInt(m[1], 16), v = [n >> 16 & 255, n >> 8 & 255, n & 255];
      if (Math.min(v[0], v[1], v[2]) > 190) return "#3b4137";   // a white kit: dark grey, apart from the grey of a draw
      var lum = function (a) { a = a.map(function (x) { x /= 255; return x > 0.04045 ? Math.pow((x + 0.055) / 1.055, 2.4) : x / 12.92; }); return 0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2]; };
      while (1.05 / (lum(v) + 0.05) < 3.4) v = v.map(function (x) { return x * 0.94; });
      return "#" + v.map(function (x) { return ("0" + Math.round(x).toString(16)).slice(-2); }).join("");
    },
    // the same for a mark on D's grass (#14522d): a dark kit is lifted toward white until it stands out (3:1)
    onGrass: function (c) {
      var m = /^#?([0-9a-f]{6})$/i.exec(String(c || "").trim());
      if (!m || !window.RS_U.day()) return c;
      var n = parseInt(m[1], 16), v = [n >> 16 & 255, n >> 8 & 255, n & 255];
      var lum = function (a) { a = a.map(function (x) { x /= 255; return x > 0.04045 ? Math.pow((x + 0.055) / 1.055, 2.4) : x / 12.92; }); return 0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2]; };
      while ((lum(v) + 0.05) / 0.1145 < 3 && Math.max(v[0], v[1], v[2]) < 250 && Math.max(v[0], v[1], v[2]) > 20) v = v.map(function (x) { return Math.min(255, x * 1.05); });   // brighter first, so navy turns blue and not grey
      while ((lum(v) + 0.05) / 0.1145 < 3) v = v.map(function (x) { return x + (255 - x) * 0.06; });
      return "#" + v.map(function (x) { return ("0" + Math.round(x).toString(16)).slice(-2); }).join("");
    },
    // text for innerHTML / attributes
    esc: function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return ENT[c]; }); },
    // Hebrew mode on? (brand.js sets data-site-lang)
    he: function () { return document.documentElement.getAttribute("data-site-lang") === "he"; },
    // English + Hebrew in one piece of markup: brand.js swaps it both ways when the language changes, no redraw needed.
    // bi: plain text (data-he); biH: markup (data-he-html, both arguments already escaped).
    bi: function (en, he, tag, cls) {
      tag = tag || "span";
      return "<" + tag + (cls ? ' class="' + cls + '"' : "") + ' data-he="' + window.RS_U.esc(he) + '">' + window.RS_U.esc(en) + "</" + tag + ">";
    },
    biH: function (en, he, tag, cls) {
      tag = tag || "span";
      return "<" + tag + (cls ? ' class="' + cls + '"' : "") + ' data-he-html="' + window.RS_U.esc(he) + '">' + en + "</" + tag + ">";
    },
    // one rounding for xG everywhere: 1.7249999 -> "1.72" (toFixed, never Math.round(x*100)/100)
    xg: function (x) { return Number(x).toFixed(2); },
    // A player's position code. tp: that season's team_pages (LL_TEAMPAGE[season]), whose ppos is the position each
    // player started in most; players.js `pos` is the position the player started in most at that club, and "Sub" only for
    // a player who never started there. Without either: "".
    posCode: function (p, tp) {
      if (!p) return "";
      var pp = p.ppos || (tp && tp.teams && tp.teams[p.team] && tp.teams[p.team].ppos && tp.teams[p.team].ppos[p.name]);
      if (pp) return pp;
      return p.pos && p.pos !== "Sub" ? p.pos : "";
    },
    // GK / DEF / MID / FWD / OTH from a position code ("DMC", "AML", "FW"...) or a player (see posCode)
    posGroup: function (x, tp) {
      var s = String((x && typeof x === "object" ? window.RS_U.posCode(x, tp) : x) || "").toUpperCase();
      if (s === "GK") return "GK";
      if (s[0] === "F" || s === "ST" || s === "CF" || s[0] === "A") return "FWD";
      if (s[0] === "M" || s.indexOf("DM") === 0) return "MID";
      if (s[0] === "D" || s[0] === "W" || s === "B") return "DEF";
      return "OTH";   // no position known ("Sub" with no start)
    },
    // Seeded random numbers, so the projection is the same on every visit and on the home page (tools/build_cross.js
    // uses the same two functions and the same seed: key + "|" + season).
    mulberry32: function (a) {
      return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    },
    fnv1a: function (s) {
      var h = 0x811c9dc5;
      for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193); }
      return h >>> 0;
    },
    // expected points of one match from its xG, two independent Poisson counts: [home, away]
    xpts: function (lh, la) {
      function pois(l, k) { var f = 1; for (var i = 2; i <= k; i++) f *= i; return Math.pow(l, k) * Math.exp(-l) / f; }
      var w = 0, d = 0, l = 0;
      for (var i = 0; i <= 10; i++) for (var j = 0; j <= 10; j++) { var p = pois(lh, i) * pois(la, j); if (i > j) w += p; else if (i === j) d += p; else l += p; }
      return [3 * w + d, 3 * l + d];
    },
    // Put a floating tooltip (position: fixed) next to the pointer, or next to an element when there is no pointer
    // (keyboard focus), and keep it inside the window: it flips to the other side of the pointer near an edge.
    placeTip: function (tip, e, el) {
      if (!tip) return;
      var x, y;
      if (e && e.clientX != null) { x = e.clientX; y = e.clientY; }
      else { var b = (el || (e && e.target) || tip).getBoundingClientRect(); x = b.right; y = b.bottom; }
      var w = tip.offsetWidth || 240, h = tip.offsetHeight || 40, W = document.documentElement.clientWidth || window.innerWidth,
        H = window.innerHeight, l = x + 14, t = y + 14;
      if (l + w > W - 8) l = x - 14 - w;
      if (t + h > H - 8) t = y - 14 - h;
      tip.style.left = Math.max(8, Math.min(l, W - w - 8)) + "px";
      tip.style.top = Math.max(8, Math.min(t, H - h - 8)) + "px";
    },
    // Long pages on a phone (640px and under): each section folds under its heading, and the heading opens it.
    // list: [{ head: element, body: [elements], open: shown at first, key: remembers the reader's choice }].
    // Above 640px nothing changes: the bodies always show there (styles.css .fold-b).
    folds: function (page, list) {
      var mq = window.matchMedia("(max-width: 640px)"), done = false;
      function build() {
        if (done || !mq.matches) return;
        done = true;
        var kept = {};
        try { kept = JSON.parse(localStorage.getItem("ll-folds-" + page) || "{}") || {}; } catch (e) {}
        list.forEach(function (s, i) {
          if (!s.head || !s.body.length) return;
          var row = document.createElement("div"), box = document.createElement("div"), b = document.createElement("button");
          row.className = "fold-h"; box.className = "fold-b"; box.id = "fold-" + page + "-" + s.key;
          s.head.id = s.head.id || box.id + "-h";
          s.head.parentNode.insertBefore(row, s.head); row.appendChild(s.head); row.appendChild(b);
          row.parentNode.insertBefore(box, row.nextSibling);
          s.body.forEach(function (e) { box.appendChild(e); });
          b.type = "button"; b.setAttribute("aria-labelledby", s.head.id); b.setAttribute("aria-controls", box.id);
          function set(open) { row.classList.toggle("open", open); b.setAttribute("aria-expanded", open ? "true" : "false"); }
          set(s.key in kept ? !!kept[s.key] : !!s.open);
          b.addEventListener("click", function () {
            var open = !row.classList.contains("open");
            set(open); kept[s.key] = open ? 1 : 0;
            try { localStorage.setItem("ll-folds-" + page, JSON.stringify(kept)); } catch (e) {}
          });
        });
      }
      build();
      if (mq.addEventListener) mq.addEventListener("change", build);
    },
    // Only the first n children of host at first, with a button for the rest (what: ["clubs", "הקבוצות"]).
    // phone: only at 640px and under. Follows the host when it is drawn again.
    more: function (host, n, what, phone) {
      if (!host) return;
      var b = document.createElement("button"), open = false;
      b.type = "button"; b.className = "more-b" + (phone ? " phone" : "");
      host.classList.add("few"); if (phone) host.classList.add("phone");
      host.parentNode.insertBefore(b, host.nextSibling);
      function draw() {
        var k = (host.querySelector("tbody") || host).children;
        for (var i = 0; i < k.length; i++) k[i].classList.toggle("over", !open && i >= n);
        b.hidden = k.length <= n; b.setAttribute("aria-expanded", open ? "true" : "false");
        b.innerHTML = open ? '<span data-he="להציג פחות">Show fewer</span>'
          : '<span data-he="להציג את כל ' + k.length + " " + what[1] + '">Show all ' + k.length + " " + what[0] + "</span>";
      }
      b.addEventListener("click", function () {
        open = !open; draw();
        if (!open) host.scrollIntoView({ block: "nearest" });
      });
      new MutationObserver(draw).observe(host, { childList: true });
      draw();
    },
    // the phone's own share sheet (WhatsApp etc.): navigator.share, with a file when the browser takes one.
    // Resolves "shared" / "cancelled"; rejects (e.name "NotAllowedError") when the browser wants a fresh tap.
    /* ---- Player role scores (tools/roles.py, leagues/roles.json) ----
       ../roles/defs.js         window.LL_ROLE_DEFS  = {threshold, groups: [{id, en, he, roles: [{id, en, he, metrics: [...]}]}]}
       ../roles/<key>_<season>.js  window.LL_ROLES[key][season]["Team @@ Player"] = [group, mins, s1, s2, s3, [pcts], [pcts], [pcts]]
       A score is the player's percentile among the players of his position group in his own competition and season. */
    roles: {
      // cb(defs, table) once both files are in; table is null when this competition-season has no file (defs may be null too)
      load: function (key, season, v, cb) {
        var pending = 2, defs = null, table = null, done = false;
        function fin() { if (--pending || done) return; done = true; cb(defs, table); }
        // a file that was missing (404) is not asked for again on this visit; one already on its way is waited for
        var GONE = (RS_U._roleGone = RS_U._roleGone || {}), WAIT = (RS_U._roleWait = RS_U._roleWait || {});
        function get(src, ok) {
          if (GONE[src]) { fin(); return; }
          if (WAIT[src]) { WAIT[src].push(function () { ok(); fin(); }); return; }
          WAIT[src] = [function () { ok(); fin(); }];
          var sc = document.createElement("script");
          sc.src = src + "?v=" + encodeURIComponent(v || "");
          sc.onload = function () { var l = WAIT[src]; delete WAIT[src]; l.forEach(function (f) { f(); }); };
          sc.onerror = function () { sc.remove(); GONE[src] = 1; var l = WAIT[src]; delete WAIT[src]; l.forEach(function (f) { f(); }); };
          document.head.appendChild(sc);
        }
        if (window.LL_ROLE_DEFS) { defs = window.LL_ROLE_DEFS; pending--; } else get("../roles/defs.js", function () { defs = window.LL_ROLE_DEFS || null; });
        var have = window.LL_ROLES && window.LL_ROLES[key] && window.LL_ROLES[key][season];
        if (have) { table = have; fin(); } else get("../roles/" + encodeURIComponent(key) + "_" + encodeURIComponent(season) + ".js",
          function () { table = (window.LL_ROLES && window.LL_ROLES[key] && window.LL_ROLES[key][season]) || null; });
      },
      // one player's record {g, mins, s: [3 scores], pc: [[pcts], ...]} or null
      of: function (table, team, name) {
        var r = table && table[team + " @@ " + name];
        return r ? { g: r[0], mins: r[1], s: [r[2], r[3], r[4]], pc: [r[5], r[6], r[7]] } : null;
      },
      // list: anything with .s = [3 scores]. -> {mask: [items]}; bit i of the mask = score i is at least thr; no bits = left out
      regions: function (list, thr) {
        var out = {};
        list.forEach(function (it) {
          var m = 0;
          for (var i = 0; i < 3; i++) if (it.s[i] >= thr) m |= 1 << i;
          if (m) (out[m] = out[m] || []).push(it);
        });
        return out;
      },
      // Where to draw each player in a three-circle Venn: [{it, x, y, mask}], each inside exactly his own region, never on a circle's edge.
      // circles: [{x, y, r}] (3). Fully deterministic: the best (lowest) score in his region sits nearest the region's centre.
      layout: function (regions, circles, w, h, dot) {
        dot = dot || 12.5;
        var margin = dot * 0.65, pts = {}, out = [];
        function maskAt(x, y) {
          var k = 0;
          for (var i = 0; i < 3; i++) {
            var e = Math.hypot(x - circles[i].x, y - circles[i].y) - circles[i].r;
            if (Math.abs(e) < margin) return -1;
            if (e < 0) k |= 1 << i;
          }
          return k;
        }
        function grid(step) {
          var res = {};
          for (var y = step; y < h - step; y += step) for (var x = step; x < w - step; x += step) {
            var xx = x + (Math.round(y / step) % 2 ? step / 2 : 0), k = maskAt(xx, y);
            if (k > 0) (res[k] = res[k] || []).push([xx, y]);
          }
          return res;
        }
        Object.keys(regions).forEach(function (key) {
          var group = regions[key].slice(), step = dot, cand = (pts[step] = pts[step] || grid(step))[key] || [];
          while (cand.length < group.length && step > 4) { step *= 0.85; cand = (pts[step] = pts[step] || grid(step))[key] || []; }
          if (!cand.length) return;
          var cx = 0, cy = 0;
          cand.forEach(function (c) { cx += c[0]; cy += c[1]; });
          cx /= cand.length; cy /= cand.length;
          cand = cand.slice().sort(function (a, b) { return Math.hypot(a[0] - cx, a[1] - cy) - Math.hypot(b[0] - cx, b[1] - cy) || a[0] - b[0] || a[1] - b[1]; });
          var bits = [0, 1, 2].filter(function (i) { return (key >> i) & 1; });
          group.sort(function (a, b) {
            var ma = Math.min.apply(null, bits.map(function (i) { return a.s[i]; })), mb = Math.min.apply(null, bits.map(function (i) { return b.s[i]; }));
            return mb - ma || (a.name < b.name ? -1 : 1);
          });
          group.forEach(function (it, i) { var c = cand[Math.min(i, cand.length - 1)]; out.push({ it: it, x: c[0], y: c[1], mask: +key }); });
        });
        return out;
      }
    },
    canShare: function () { return typeof navigator.share === "function"; },
    share: function (o) {
      var d = { title: o.title, text: o.text, url: o.url || location.href };
      if (o.file && navigator.canShare && navigator.canShare({ files: [o.file] })) d.files = [o.file];
      return navigator.share(d).then(function () { return "shared"; }, function (e) {
        if (e && e.name === "AbortError") return "cancelled";
        throw e;
      });
    }
  };

  /* Charts for screen readers: every chart <svg> drawn on a page without a role gets role="img" and a name, the
     heading of its section ("Shot map", "Style map"...), so it is announced as one picture instead of hundreds of
     shapes. Icons (a viewBox of 40 or less), svgs inside buttons and ones marked aria-hidden are left alone.
     A chart that names itself (role / aria-label in its own markup) keeps its own name. */
  var HEAD = "h1, h2, h3, h4, .tp-h4, summary";
  function svgName(svg) {
    // the nearest heading before it: in its own box, or before the box (compare.html: an h2, then its sections)
    var h = null;
    for (var n = svg; n && n !== document.body && !h; n = n.parentElement) {
      for (var s = n.previousElementSibling; s && !h; s = s.previousElementSibling) h = s.matches(HEAD) ? s : s.querySelector(HEAD);
    }
    var t = h ? h.textContent.replace(/\s+/g, " ").trim() : "";
    return (t || (window.RS_U.he() ? "תרשים" : "Chart")).slice(0, 120);
  }
  function labelSvgs(again) {
    var list = document.querySelectorAll("main svg:not([role]), main svg[role=img]:not([aria-label]):not([aria-labelledby])" + (again ? ", main svg[data-auto-name]" : ""));
    for (var i = 0; i < list.length; i++) {
      var s = list[i];
      if (s.getAttribute("aria-hidden") === "true" || s.closest("button, a, [aria-hidden=true]") || s.parentNode.closest("svg")) continue;
      var vb = (s.getAttribute("viewBox") || "").split(/[\s,]+/).map(Number);
      if (vb.length === 4 && vb[2] <= 40 && vb[3] <= 40) continue;
      if (!vb[2] && (+s.getAttribute("width") || 99) <= 40) continue;
      s.setAttribute("role", "img");
      s.setAttribute("data-auto-name", "");
      s.setAttribute("aria-label", svgName(s));
    }
  }
  var lsQueued = false;
  function queueLabel() { if (lsQueued) return; lsQueued = true; (window.requestAnimationFrame || setTimeout)(function () { lsQueued = false; labelSvgs(); }); }
  function startLabels() {
    var m = document.querySelector("main");
    if (!m || !window.MutationObserver) return;
    new MutationObserver(queueLabel).observe(m, { childList: true, subtree: true });
    // the language changes the headings, then the names follow
    new MutationObserver(function () { setTimeout(function () { labelSvgs(true); }, 150); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-site-lang"] });
    queueLabel();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", startLabels); else startLabels();
})();
