/* RSoccer top bar: the SAME bar on every page of the site (home, every competition, match, team, compare).
   "RSoccer" home link + one link per competition, the current one underlined in its colour, and on the far
   side the language (עברית / English) and design buttons that brand.js provides. brand.js builds its own
   portfolio bar (.rs-bar); this file turns that bar into the RSoccer one, so the language engine keeps
   working, and hides the portfolio links. Opening another competition keeps the page you are on
   (index / team / compare). tools/make_pages.py fills LEAGUES and writes a copy at the site root for the
   home page. */
(function () {
  var LEAGUES = [{"key": "laliga", "name": "La Liga", "he": "לה ליגה", "status": "live", "accent": "#d7ff3a"}, {"key": "epl", "name": "Premier League", "he": "פרמייר ליג", "status": "live", "accent": "#a855f7"}, {"key": "ucl", "name": "Champions League", "he": "ליגת האלופות", "status": "live", "accent": "#3b82f6"}, {"key": "seriea", "name": "Serie A", "he": "סרייה A", "status": "live", "accent": "#3fa9f5"}];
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
    ".rsc-nav{display:flex;align-items:stretch;flex:0 0 auto}" +
    ".rs-bar.rsc .rsc-nav a{--acc:var(--rs-accent,#d7ff3a);display:flex;align-items:center;gap:8px;padding:11px 16px;white-space:nowrap;" +
    "text-decoration:none;font:700 14px/1 var(--rs-display,'Barlow Condensed','Arial Narrow',sans-serif);letter-spacing:.08em;" +
    "text-transform:uppercase;color:var(--rs-muted,#8b929d);border-bottom:3px solid transparent}" +
    ".rs-bar.rsc .rsc-nav a:hover,.rs-bar.rsc .rsc-nav a:focus-visible{color:var(--rs-ink,#eceef1);outline:none;background:var(--rs-accent-soft,rgba(255,255,255,.03))}" +
    ".rs-bar.rsc .rsc-nav a.on{color:var(--rs-ink,#eceef1);border-bottom-color:var(--acc)}" +
    ".rsc-nav .dot{width:8px;height:8px;background:var(--acc);transform:skewX(-12deg)}html[data-site-style=c] .rsc-nav .dot{transform:none}" +
    ".rs-bar.rsc .rsc-nav a.rsc-home{color:var(--rs-ink,#eceef1);font-weight:800;font-style:italic;letter-spacing:.02em;font-size:17px}html[data-site-style=c] .rs-bar.rsc .rsc-nav a.rsc-home{font-style:normal;font-weight:700;letter-spacing:.08em;font-size:15px}" +
    ".rs-bar.rsc .rsc-nav a.rsc-home b{color:var(--rs-accent,#d7ff3a);font-weight:inherit}" +
    ".rs-bar.rsc .rs-bar__end{margin-inline-start:auto;padding-inline:8px;flex:0 0 auto}" +
    ".rs-nav{display:none!important}";       // the old header picker, if a cached page still has it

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
  }
  // brand.js builds its bar on DOMContentLoaded; this listener is added later, so it runs after it
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", build); else build();
  window.addEventListener("sitelangchange", build);
})();
