/* RSoccer top bar: the SAME bar on every page of the site (home, every competition, match, team, compare).
   "RSoccer" home link + one link per competition, the current one underlined in its colour, and on the far
   side the language (עברית / English) and design buttons that brand.js provides. brand.js builds its own
   portfolio bar (.rs-bar); this file turns that bar into the RSoccer one, so the language engine keeps
   working, and hides the portfolio links. Opening another competition keeps the page you are on
   (index / team / compare). tools/make_pages.py fills LEAGUES and writes a copy at the site root for the
   home page. */
(function () {
  var LEAGUES = [{"key": "laliga", "name": "La Liga", "he": "לה ליגה", "status": "live", "accent": "#d7ff3a"}, {"key": "epl", "name": "Premier League", "he": "פרמייר ליג", "status": "live", "accent": "#a855f7"}, {"key": "ucl", "name": "Champions League", "he": "ליגת האלופות", "status": "live", "accent": "#3b82f6"}, {"key": "seriea", "name": "Serie A", "he": "סרייה A", "status": "live", "accent": "#3fa9f5"}, {"key": "bundesliga", "name": "Bundesliga", "he": "בונדסליגה", "status": "live", "accent": "#e2231a"}, {"key": "ligue1", "name": "Ligue 1", "he": "ליגה 1", "status": "live", "accent": "#1e9bff"}, {"key": "ligat", "name": "Ligat HaAl", "he": "ליגת העל", "status": "live", "accent": "#22d3c5"}];
  var root = document.documentElement;
  var here = root.getAttribute("data-league") || "home";
  var base = here === "home" ? "" : "../";
  var page = location.pathname.split("/").pop() || "index.html";
  if (page === "match.html" || page === "player_compare.html") page = "index.html";   // a match belongs to one competition
  function he() { return root.getAttribute("data-site-lang") === "he"; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }

  var CSS =
    // pinned on the home page only: the competition pages pin their own header (and section bars) to the top
    ".rs-bar.rsc{position:" + (here === "home" ? "sticky" : "relative") + ";top:0;z-index:60;display:flex;align-items:stretch;gap:0;padding:0 8px;min-height:0;" +
    "overflow-x:auto;background:var(--rs-bg,#0c0d10);backdrop-filter:blur(6px);border-bottom:1px solid var(--rs-line,#242830);scrollbar-width:none}" +
    ".rs-bar.rsc::-webkit-scrollbar{display:none}" +
    ".rs-bar.rsc .rs-bar__brand,.rs-bar.rsc .rs-bar__back,.rs-bar.rsc .rs-bar__about{display:none!important}" +
    // the competitions give way first and scroll sideways; search, language and design always stay in view
    ".rs-bar.rsc .rsc-nav{display:flex;align-items:stretch;flex:0 1 auto;min-width:0;overflow-x:auto;scrollbar-width:none}.rs-bar.rsc .rsc-nav::-webkit-scrollbar{display:none}.rsc-nav a{flex:0 0 auto}" +
    ".rs-bar.rsc .rsc-nav a{--acc:var(--rs-accent,#d7ff3a);display:flex;align-items:center;gap:8px;padding:11px 16px;white-space:nowrap;" +
    "text-decoration:none;font:700 14px/1 var(--rs-display,'Barlow Condensed','Arial Narrow',sans-serif);letter-spacing:.08em;" +
    "text-transform:uppercase;color:var(--rs-muted,#8b929d);border-bottom:3px solid transparent}" +
    ".rs-bar.rsc .rsc-nav a:hover,.rs-bar.rsc .rsc-nav a:focus-visible{color:var(--rs-ink,#eceef1);outline:none;background:var(--rs-accent-soft,rgba(255,255,255,.03))}" +
    // keyboard focus shows as a ring inside the link (the bar scrolls sideways, so a ring outside it would be cut)
    ".rs-bar.rsc .rsc-nav a:focus-visible{outline:2px solid var(--rs-accent,#d7ff3a);outline-offset:-3px}" +
    // "Skip to content": the first stop of the Tab key on every page, shown only while it has the focus
    ".rsc-skip{position:absolute;top:0;inset-inline-start:0;z-index:100;padding:10px 14px;background:var(--rs-accent,#d7ff3a);color:var(--rs-accent-ink,#0c0d10);" +
    "font:700 14px/1 var(--rs-display,'Barlow Condensed','Arial Narrow',sans-serif);text-decoration:none;transform:translateY(-120%)}" +
    ".rsc-skip:focus{transform:none;outline:2px solid var(--rs-ink,#eceef1);outline-offset:2px}" +
    ".rs-bar.rsc .rsc-nav a.on{color:var(--rs-ink,#eceef1);border-bottom-color:var(--acc)}" +
    ".rsc-nav .dot{width:8px;height:8px;background:var(--acc);transform:skewX(-12deg)}html[data-site-style=c] .rsc-nav .dot{transform:none}" +
    ".rs-bar.rsc .rsc-nav a.rsc-home{color:var(--rs-ink,#eceef1);font-weight:800;font-style:italic;letter-spacing:.02em;font-size:17px}html[data-site-style=c] .rs-bar.rsc .rsc-nav a.rsc-home{font-style:normal;font-weight:700;letter-spacing:.08em;font-size:15px}" +
    ".rs-bar.rsc .rsc-nav a.rsc-home b{color:var(--rs-accent,#d7ff3a);font-weight:inherit}" +
    ".rs-bar.rsc .rs-bar__end{margin-inline-start:auto;padding-inline:8px;flex:0 0 auto}" +
    ".rs-nav{display:none!important}" +
    // the design switch: C / A (brand.js's own two) and D (daylight.css, this site's). It looks like brand.js's button, which it replaces.
    ".rs-bar.rsc .rs-bar__style:not(.rsc-style){display:none}" +
    ".rsc-style{cursor:default!important}.rsc-style button{all:unset;cursor:pointer;font-weight:700;padding:6px 4px;margin:-6px -4px}.rsc-style button.on{color:var(--rs-accent)}" +
    ".rsc-style button:focus-visible{outline:2px solid var(--rs-accent);outline-offset:1px}" +
    // search: the box sits in the bar, the results float under it (the bar scrolls sideways, so they are fixed, not inside it)
    ".rsc-search{display:flex;align-items:center;margin-inline-start:auto;padding:5px 8px;flex:0 0 auto}" +
    ".rsc-search input{width:190px;max-width:42vw;background:var(--rs-accent-soft,rgba(255,255,255,.05));border:1px solid var(--rs-line,#242830);color:var(--rs-ink,#eceef1);" +
    "font:500 13px/1 var(--rs-body,system-ui,sans-serif);padding:7px 10px;border-radius:2px;outline:none}" +
    ".rsc-search input:focus{border-color:var(--rs-accent,#d7ff3a)}" +
    "th[data-k]:focus-visible{outline:2px solid var(--rs-accent,#d7ff3a);outline-offset:-2px}" +
    ".rsc-res{position:fixed;z-index:200;min-width:280px;max-width:92vw;max-height:60vh;overflow-y:auto;overflow-x:hidden;background:var(--rs-bg,#0c0d10);border:1px solid var(--rs-line,#242830);box-shadow:0 10px 30px rgba(0,0,0,.5)}" +
    ".rsc-res a{display:flex;align-items:center;gap:10px;padding:8px 12px;text-decoration:none;color:var(--rs-ink,#eceef1);font:500 13.5px/1.3 var(--rs-body,system-ui,sans-serif);border-inline-start:3px solid transparent}" +
    ".rsc-res a.on,.rsc-res a:hover{background:rgba(255,255,255,.06);border-inline-start-color:var(--acc)}" +
    ".rsc-res a em{font-style:normal;color:var(--rs-muted,#8b929d);font-size:12px;margin-inline-start:auto;white-space:nowrap}" +
    ".rsc-res a i{font-style:normal;font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--acc);min-width:46px}" +
    ".rsc-res .none{padding:10px 12px;color:var(--rs-muted,#8b929d);font:13px var(--rs-body,system-ui,sans-serif)}" +
    ".rs-bar.rsc .rsc-search+.rs-bar__end{margin-inline-start:0}" +
    // the language button, small: brand.js hides it and opens every page in English; a click shows this page in Hebrew
    ".rs-bar.rsc .rs-bar__end{display:flex;align-items:center;gap:6px}" +
    // brand.css hides it with html[data-lang-ui=off] .rs-bar__lang{display:none!important}; this rule is more specific
    ".rs-bar.rsc .rs-bar__lang{display:inline-block!important;font:600 11px/1 var(--rs-body,system-ui,sans-serif)!important;padding:3px 6px!important;min-width:0!important;height:auto!important;" +
    "opacity:.6;background:transparent!important;border:1px solid var(--rs-line,#242830)!important;color:var(--rs-muted,#8b929d)!important;cursor:pointer}" +
    ".rs-bar.rsc .rs-bar__lang:hover{opacity:1}" +
    // laptops: the same row, a little tighter (design C's letters are the widest)
    "@media (max-width:1500px){.rs-bar.rsc .rsc-nav a{padding-inline:9px}.rsc-search input{width:160px}}" +
    "@media (min-width:1241px) and (max-width:1360px){html[data-site-style=c] .rs-bar.rsc .rsc-nav a{padding-inline:6px;gap:6px;letter-spacing:.03em}}" +
    // narrower: search, language and design on the first row, always in view; the competitions below
    "@media (max-width:1240px){.rs-bar.rsc{flex-wrap:wrap;overflow-x:visible;padding:0}" +
    ".rs-bar.rsc .rsc-search{order:1;flex:1 1 0;min-width:0;margin:0;padding:6px 4px 6px 8px}" +
    ".rsc-search input{width:100%;max-width:420px;padding:7px 10px}" +
    ".rs-bar.rsc .rs-bar__end{order:2}" +
    ".rs-bar.rsc .rsc-nav{order:3;flex:1 0 100%;border-top:1px solid var(--rs-line,#242830)}" +
    ".rs-bar.rsc .rsc-nav a{padding:10px 12px;font-size:13px}.rs-bar.rsc .rsc-nav a.rsc-home{font-size:15px}}" +
    "@media (max-width:720px){.rsc-search input{max-width:none;font-size:16px}}";   // 16px: iOS doesn't zoom the page on focus

  /* ---- search: clubs and players of every competition's current season (search.js, loaded on first use) ---- */
  var IDXS = null, loading = false, failed = false, res = null, hits = [], sel = 0;
  // accents off, lower case; Hebrew: geresh/gershayim and quotes alike, final letters as ordinary ones (so "צ'לסי" = "צ׳לסי")
  function norm(s) {
    return String(s || "").normalize("NFD").replace(/[\u0300-\u036f\u0591-\u05c7]/g, "").toLowerCase()
      .replace(/[\u05f3\u2019`]/g, "'").replace(/[\u05f4\u201d]/g, '"')
      .replace(/[\u05da\u05dd\u05df\u05e3\u05e5]/g, function (c) { return { "\u05da": "\u05db", "\u05dd": "\u05de", "\u05df": "\u05e0", "\u05e3": "\u05e4", "\u05e5": "\u05e6" }[c]; });
  }
  // search.js's version: its content hash when make_pages writes one (RS_SEARCH_V, leagues.js), else the build
  // version of this page's data, else the hour, so a cached copy is never older than that
  function searchV() {
    var v = window.RS_SEARCH_V || (window.LL_INDEX && window.LL_INDEX.v) || (window.RS_HUB && window.RS_HUB.generated);
    return v ? String(v) : String(Math.floor(Date.now() / 36e5));
  }
  var waiting = [];
  function loadIndex(cb) {
    if (window.RS_SEARCH) { cb(); return; }
    waiting.push(cb);   // every caller while it loads is called back once it is in
    if (loading) return; loading = true;
    var sc = document.createElement("script"); sc.src = base + "search.js?v=" + encodeURIComponent(searchV());
    function done() { loading = false; var l = waiting; waiting = []; l.forEach(function (f) { f(); }); }
    sc.onload = function () { failed = false; done(); };
    sc.onerror = function () { failed = true; sc.remove(); done(); };   // typing again retries
    document.head.appendChild(sc);
  }
  function entries() {
    if (IDXS) return IDXS;
    IDXS = [];
    (window.RS_SEARCH || []).forEach(function (l) {
      Object.keys(l.t).forEach(function (t) {
        var hn = (l.th || {})[t] || [];
        IDXS.push({ kind: "club", name: t, he: hn[0], team: t, l: l, n: norm(t), ns: hn.map(norm), url: base + l.k + "/team.html#" + l.s + "/" + encodeURIComponent(t) });
        l.t[t].forEach(function (p) {
          IDXS.push({ kind: "player", name: p, team: t, l: l, n: norm(p), url: base + l.k + "/" + l.pp.replace("{s}", l.s) + encodeURIComponent(t + " @@ " + p) });
        });
      });
    });
    return IDXS;
  }
  function score1(n, q, e) {
    var i = n.indexOf(q); if (i < 0) return -1;
    return (i === 0 ? 0 : /[\s\-'/.]/.test(n.charAt(i - 1)) ? 1 : 2) * 2 + (e.kind === "club" ? 0 : 1);
  }
  function score(e, q) {       // the best of the English name and the Hebrew ones
    return [e.n].concat(e.ns || []).reduce(function (b, n) { var s = score1(n, q, e); return s >= 0 && (b < 0 || s < b) ? s : b; }, -1);
  }
  function place(inp) {
    var r = inp.getBoundingClientRect(), w = Math.min(window.innerWidth - 16, Math.max(380, r.width));
    res.style.top = (r.bottom + 4) + "px";
    res.style.left = Math.max(8, Math.min(window.innerWidth - w - 8, he() ? r.left : r.right - w)) + "px";
    res.style.width = w + "px";
  }
  function show(inp) {
    var q = norm(inp.value).trim();
    if (!res) { res = document.createElement("div"); res.className = "rsc-res"; res.id = "rsc-res"; res.setAttribute("role", "listbox"); document.body.appendChild(res); }
    if (q.length < 2) { hide(inp); return; }
    hits = entries().map(function (e) { return [score(e, q), e]; }).filter(function (x) { return x[0] >= 0; })
      .sort(function (a, b) { return a[0] - b[0] || a[1].name.length - b[1].name.length; }).slice(0, 14).map(function (x) { return x[1]; });
    sel = 0;
    var heQ = /[\u0590-\u05ff]/.test(q);     // typed in Hebrew: show the clubs' Hebrew names
    res.innerHTML = hits.length ? hits.map(function (e, i) {
      return '<a href="' + esc(e.url) + '" id="rsc-o' + i + '" role="option" aria-selected="' + (i === 0) + '" tabindex="-1" style="--acc:' + esc(e.l.acc || "#d7ff3a") + '"' + (i === 0 ? ' class="on"' : "") + ">" +
        "<i>" + (e.kind === "club" ? (he() ? "מועדון" : "Club") : (he() ? "שחקן" : "Player")) + "</i><span>" + esc((he() || heQ) && e.he ? e.he : e.name) + "</span>" +
        "<em>" + esc((e.kind === "player" ? e.team + " · " : "") + (he() ? e.l.he : e.l.n)) + "</em></a>";
    }).join("") : '<div class="none">' + (window.RS_SEARCH ? (he() ? "לא נמצא מועדון או שחקן" : "No club or player found") : (failed ? (he() ? "החיפוש לא נטען, נסו שוב" : "Search didn't load, try again") : he() ? "טוען…" : "Loading…")) + "</div>";
    res.style.display = "block"; place(inp);
    inp.setAttribute("aria-expanded", "true");
    active(inp);
  }
  // screen readers: the box is a combobox over the results list; the highlighted result is its active descendant
  function active(inp) {
    var as = res ? res.querySelectorAll("a") : [];
    as.forEach(function (a, i) { a.classList.toggle("on", i === sel); a.setAttribute("aria-selected", String(i === sel)); });
    if (as[sel]) inp.setAttribute("aria-activedescendant", as[sel].id); else inp.removeAttribute("aria-activedescendant");
  }
  function hide(inp) {
    if (res) res.style.display = "none";
    inp.setAttribute("aria-expanded", "false"); inp.removeAttribute("aria-activedescendant");
  }
  function wireSearch(bar) {
    var box = bar.querySelector(".rsc-search");
    if (!box) {
      box = document.createElement("div"); box.className = "rsc-search";
      box.innerHTML = '<input type="search" autocomplete="off" spellcheck="false">';
      var end = bar.querySelector(".rs-bar__end");
      if (end) bar.insertBefore(box, end); else bar.appendChild(box);
      var inp = box.querySelector("input");
      inp.setAttribute("role", "combobox"); inp.setAttribute("aria-autocomplete", "list");
      inp.setAttribute("aria-controls", "rsc-res"); inp.setAttribute("aria-expanded", "false");
      inp.addEventListener("focus", function () { loadIndex(function () { IDXS = null; show(inp); }); });
      inp.addEventListener("input", function () { if (failed) loadIndex(function () { IDXS = null; show(inp); }); show(inp); });
      inp.addEventListener("keydown", function (e) {
        if (!res || res.style.display === "none") return;
        var as = res.querySelectorAll("a");
        if (e.key === "ArrowDown" || e.key === "ArrowUp") {
          e.preventDefault(); if (!as.length) return;
          sel = (sel + (e.key === "ArrowDown" ? 1 : as.length - 1)) % as.length;
          active(inp); as[sel].scrollIntoView({ block: "nearest" });
        } else if (e.key === "Enter" && hits[sel]) { e.preventDefault(); location.href = hits[sel].url; hide(inp); inp.blur(); }
        else if (e.key === "Escape") { hide(inp); inp.blur(); }
      });
      inp.addEventListener("blur", function () { setTimeout(function () { hide(inp); }, 180); });
      window.addEventListener("resize", function () { if (res && res.style.display === "block") place(inp); });
      bar.addEventListener("scroll", function () { if (res && res.style.display === "block") place(inp); });
    }
    var i2 = box.querySelector("input");
    i2.placeholder = he() ? "חיפוש מועדון או שחקן" : "Search a club or player";
    i2.setAttribute("aria-label", i2.placeholder);
  }       // the old header picker, if a cached page still has it

  function links() {
    var h = '<a class="rsc-home' + (here === "home" ? " on" : "") + '" href="' + base + 'index.html" dir="ltr">R<b>Soccer</b></a>';
    LEAGUES.forEach(function (l) {
      var target = here === "home" ? "index.html" : page;
      h += '<a class="' + (l.key === here ? "on" : "") + '" style="--acc:' + esc(l.accent || "#d7ff3a") + '" href="' + base + l.key + "/" + target + '">' +
        '<span class="dot"></span>' + esc(he() ? l.he : l.name) + "</a>";
    });
    return h;
  }

  function build() {
    if (!document.getElementById("rscCss")) {
      var s = document.createElement("style"); s.id = "rscCss"; s.textContent = CSS; document.head.appendChild(s);
    }
    var bar = document.querySelector(".rs-bar");
    if (!bar) {                                  // brand.js missing: a bar of our own
      bar = document.createElement("div"); bar.className = "rs-bar";
      document.body.insertBefore(bar, document.body.firstChild);
    }
    bar.classList.add("rsc");
    var nav = bar.querySelector(".rsc-nav");
    if (!nav) {
      nav = document.createElement("nav"); nav.className = "rsc-nav";
      var end = bar.querySelector(".rs-bar__end");
      if (end) bar.insertBefore(nav, end); else bar.appendChild(nav);
    }
    nav.setAttribute("aria-label", he() ? "תחרויות" : "Competitions");
    nav.innerHTML = links();
    // where the row scrolls (phones), start with this page's competition in view; the page itself doesn't move
    var on = nav.querySelector("a.on");
    if (on && nav.scrollWidth > nav.clientWidth) { var nr = nav.getBoundingClientRect(), or = on.getBoundingClientRect(); nav.scrollLeft += (or.left + or.right - nr.left - nr.right) / 2; }
    skipLink();
    var lb = bar.querySelector(".rs-bar__lang");
    if (lb) lb.hidden = false;
    wireSearch(bar);
    wireStyle(bar);
  }
  // a "Skip to content" link before the bar, to the page's <main>
  function skipLink() {
    var main = document.querySelector("main");
    if (!main) return;
    if (!main.id) main.id = "main";
    if (!main.hasAttribute("tabindex")) main.setAttribute("tabindex", "-1");   // so the jump moves the keyboard focus too
    var a = document.getElementById("rscSkip");
    if (!a) {
      a = document.createElement("a"); a.id = "rscSkip"; a.className = "rsc-skip";
      document.body.insertBefore(a, document.body.firstChild);
    }
    a.href = "#" + main.id;
    a.textContent = he() ? "דלגו לתוכן" : "Skip to content";
    if (!a._w) {
      a._w = 1;
      // the pages keep their own state in the address (#season/tab): move the focus without touching it
      a.addEventListener("click", function (e) { e.preventDefault(); main.focus({ preventScroll: false }); main.scrollIntoView(); });
    }
  }
  /* ---- the design switch ---- */
  var STYLES = [["c", "HUD", "HUD"], ["a", "Matchday", "יום משחק"], ["d", "Daylight", "אור יום"]];
  function wireStyle(bar) {
    var end = bar.querySelector(".rs-bar__end"); if (!end) return;
    var g = end.querySelector(".rsc-style"), cur = root.getAttribute("data-site-style");
    if (!g) {
      g = document.createElement("span"); g.className = "rs-bar__style rsc-style"; g.setAttribute("role", "group"); g.dir = "ltr";
      g.innerHTML = STYLES.map(function (s) { return '<button type="button" data-s="' + s[0] + '">' + s[0].toUpperCase() + "</button>"; }).join('<span aria-hidden="true">/</span>');
      g.addEventListener("click", function (e) { var b = e.target.closest("button"); if (b) setStyle(b.getAttribute("data-s"), bar); });
      end.appendChild(g);
    }
    g.setAttribute("aria-label", he() ? "עיצוב האתר" : "Site design");
    g.querySelectorAll("button").forEach(function (b, i) {
      var on = b.getAttribute("data-s") === cur, n = STYLES[i][he() ? 2 : 1];
      b.classList.toggle("on", on); b.setAttribute("aria-pressed", String(on)); b.title = n; b.setAttribute("aria-label", b.textContent + ": " + n);
    });
  }
  function setStyle(v, bar) {
    var was = root.getAttribute("data-site-style"); if (v === was) return;
    try { localStorage.setItem("rsoccer-style", v); if (v !== "d") localStorage.setItem("site-style", v); } catch (e) { /* private mode: this page only */ }
    if (v === "d" || was === "d") {        // the scripts pick club colours for a white or a dark page as they draw: draw again
      var u = new URL(location.href); u.searchParams.set("style", v);
      try { if (localStorage.getItem("rsoccer-style") === v) u.searchParams.delete("style"); } catch (e) { /* the address carries it */ }
      if (u.href === location.href) location.reload(); else { history.replaceState(null, "", u.href); location.reload(); }
      return;
    }
    root.setAttribute("data-site-style", v); wireStyle(bar);
    window.dispatchEvent(new CustomEvent("sitestylechange", { detail: v }));
  }
  /* ---- sortable tables (th[data-k], built by app.js / compare.js): reachable by keyboard, sort state for screen readers ----
     Every page loads this file, so one watcher covers all of them: a header gets tabindex, Enter / Space clicks it, and
     aria-sort follows the arrow the table draws (▼ descending, ▲ ascending) or compare.js's "on" class. */
  function markSorts() {
    document.querySelectorAll("th[data-k]").forEach(function (th) {
      if (!th.hasAttribute("tabindex")) th.tabIndex = 0;
      var a = th.querySelector(".arr"), s = a ? a.textContent : "";
      var v = /▼/.test(s) ? "descending" : /▲/.test(s) ? "ascending" : th.classList.contains("on") ? "other" : "none";
      if (th.getAttribute("aria-sort") !== v) th.setAttribute("aria-sort", v);
    });
  }
  document.addEventListener("keydown", function (e) {
    var th = e.target && e.target.closest && e.target.closest("th[data-k]");
    if (!th || (e.key !== "Enter" && e.key !== " ")) return;
    e.preventDefault();
    // the table is redrawn: put the focus back on the same column's new header (same place among the page's headers of that key)
    var sel = 'th[data-k="' + th.getAttribute("data-k") + '"]', i = [].indexOf.call(document.querySelectorAll(sel), th);
    th.click();
    var again = document.querySelectorAll(sel)[i];
    if (again) { again.tabIndex = 0; again.focus(); markSorts(); }
  });
  var sortQueued = false;
  function queueSorts() { if (sortQueued) return; sortQueued = true; setTimeout(function () { sortQueued = false; markSorts(); }, 30); }
  function watchSorts() { markSorts(); new MutationObserver(queueSorts).observe(document.body, { childList: true, subtree: true }); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", watchSorts); else watchSorts();

  /* ---- service worker (sw.js at the site root): repeat visits load the site's files from the phone ---- */
  if ("serviceWorker" in navigator && /^https:|^http:\/\/localhost/.test(location.href)) {
    window.addEventListener("load", function () { navigator.serviceWorker.register(base + "sw.js", { scope: base || "./" }).catch(function () {}); });
  }

  /* ---- Hebrew: the whole page reads right to left (lang + dir on <html>) and the tab title follows ----
     The pages' head scripts set lang/dir before the first paint; this keeps them in step with the language switch.
     Pitches and charts stay left to right (styles.css / home.css: svg, canvas {direction: ltr}). */
  var titleEn = null, titleSet = null;
  var TITLE_HE = [[/ v /g, " נגד "], [/Match Centre/g, "מרכז המשחק"], [/Club comparison/g, "השוואת קבוצות"], [/Team page/g, "עמוד קבוצה"],
    [/Player Lab/g, "מעבדת שחקנים"], [/ Dashboard/g, ""], [/Football stats/g, "סטטיסטיקת כדורגל"]];
  function heTitle(t) {
    LEAGUES.forEach(function (l) { if (l.he) t = t.split(l.name).join(l.he); });
    TITLE_HE.forEach(function (r) { t = t.replace(r[0], r[1]); });
    return t;
  }
  function applyLang() {
    var h = he(), lg = h ? "he" : "en", d = h ? "rtl" : "ltr";
    if (root.getAttribute("lang") !== lg) root.setAttribute("lang", lg);
    if (root.getAttribute("dir") !== d) root.setAttribute("dir", d);
    if (document.title !== titleSet) titleEn = document.title;     // a page script set a new (English) title
    titleSet = h ? heTitle(titleEn) : titleEn;
    if (document.title !== titleSet) document.title = titleSet;
  }
  /* In Hebrew, text the scripts draw gets two fixes on the fly (and is put back on the way to English):
     0. a text that matches one of window.RS_I18N_RX's patterns ([regex, replacement], whole text; site/i18n_he.js) is translated;
     1. dates ("Sat 19 Dec", "20 Dec 2026") and "Matchday 17" are written the Hebrew way;
     2. numbers that must read left to right inside right-to-left text (a sign "+53" / "−4", a score or range "7–6",
        "2026-27", a time "00:50") are wrapped in invisible isolates (U+2066 ... U+2069), so "+53" doesn't show as "53+".
     brand.js's own swaps (RS_I18N keys, data-he) come first; a node it swapped, or one still waiting for its data-he, is left alone. */
  var WD = { Sun: "א׳", Mon: "ב׳", Tue: "ג׳", Wed: "ד׳", Thu: "ה׳", Fri: "ו׳", Sat: "ש׳" };
  var MO = { Jan: "ינו׳", Feb: "פבר׳", Mar: "מרץ", Apr: "אפר׳", May: "מאי", Jun: "יוני", Jul: "יולי", Aug: "אוג׳", Sep: "ספט׳", Sept: "ספט׳",
    Oct: "אוק׳", Nov: "נוב׳", Dec: "דצמ׳" };
  var DATE_RX = /\b(?:(Sun|Mon|Tue|Wed|Thu|Fri|Sat),? )?(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\b(,? \d{4})?/g;
  var ISO_RX = /(^|[^\w.\u2066])((?:[+\-−–]\d[\d.,]*|\d[\d.,]*(?=\s?[–\-−:\/]\s?[+\-−]?\d)|\d+(?=[′']))(?:[%′'σ])?(?:\s?[–\-−:\/]\s?[+\-−]?\d[\d.,]*(?:[%′'σ])?)*)/g;
  function heText(s) {
    var t = s.replace(DATE_RX, function (m, wd, d, mo, y) {
      return (wd ? "יום " + WD[wd] + ", " : "") + d + " ב" + MO[mo] + (y ? " " + y.replace(/\D/g, "") : "");
    }).replace(/\bMatchday (\d+)\b/g, "מחזור $1");
    return t.replace(ISO_RX, function (m, pre, num) { return pre + "\u2066" + num + "\u2069"; });
  }
  var touched = [], dict = function () { return window.RS_I18N || {}; };
  function fixNode(n) {
    var p = n.parentElement;
    if (!p || n.__rsOrig != null || /^(SCRIPT|STYLE|NOSCRIPT|TEXTAREA|OPTION)$/.test(p.tagName)) return;
    if (p.closest("[data-he]:not([data-en]), [data-he-html]:not([dir=rtl]), .rs-bar, [translate=no]")) return;
    var src = n.__rsSrc != null && n.nodeValue === n.__rsOut ? n.__rsSrc : n.nodeValue;
    var key = src.trim();
    if (!key || Object.prototype.hasOwnProperty.call(dict(), key)) return;
    var out = src, rx = window.RS_I18N_RX || [];
    for (var i = 0; i < rx.length; i++) if (rx[i][0].test(key)) { out = src.replace(key, key.replace(rx[i][0], rx[i][1])); break; }
    if (/\d/.test(out)) out = heText(out);
    if (out === src) { if (n.__rsSrc != null && n.nodeValue !== n.__rsOut) n.__rsSrc = null; return; }
    if (n.__rsSrc == null) touched.push(n);
    n.__rsSrc = src; n.__rsOut = out;
    if (n.nodeValue !== out) n.nodeValue = out;
  }
  function fixTree(el) {
    if (el.nodeType === 3) { fixNode(el); return; }
    if (el.nodeType !== 1) return;
    var w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), n;
    while ((n = w.nextNode())) fixNode(n);
  }
  function unfix() {
    touched.forEach(function (n) { if (n.__rsSrc != null && n.nodeValue === n.__rsOut) n.nodeValue = n.__rsSrc; n.__rsSrc = n.__rsOut = null; });
    touched = [];
  }
  var fixMo = new MutationObserver(function (ms) {
    if (!he()) return;
    ms.forEach(function (m) {
      if (m.type === "characterData") fixNode(m.target);
      else m.addedNodes.forEach(fixTree);
    });
    if (touched.length > 4000) touched = touched.filter(function (n) { return n.isConnected; });
  });
  function fixAll() { if (he()) { if (document.body) fixTree(document.body); } else unfix(); }
  window.RS_HE_TEXT = heText;     // for scripts that write Hebrew into a canvas or an attribute
  function startFix() { fixAll(); fixMo.observe(document.body, { childList: true, subtree: true, characterData: true }); }

  applyLang();
  new MutationObserver(function () { applyLang(); fixAll(); }).observe(root, { attributes: true, attributeFilter: ["data-site-lang"] });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", startFix); else startFix();
  window.addEventListener("load", fixAll);
  var titleEl = document.querySelector("head > title");
  if (titleEl) new MutationObserver(applyLang).observe(titleEl, { childList: true, characterData: true, subtree: true });

  // brand.js builds its bar on DOMContentLoaded; this listener is added later, so it runs after it
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", build); else build();
  window.addEventListener("sitelangchange", build);
})();
