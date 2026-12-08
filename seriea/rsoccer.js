/* RSoccer competition switcher: a small "RSoccer" home link + a picker of the other competitions,
   added to the header of every page. Opening another competition keeps the page you are on
   (index / team / compare / player_compare), and keeps the season when that competition has it.
   tools/make_pages.py fills the list below. */
(function () {
  var LEAGUES = [{"key": "laliga", "name": "La Liga", "he": "לה ליגה", "status": "live", "accent": "#d7ff3a"}, {"key": "epl", "name": "Premier League", "he": "פרמייר ליג", "status": "live", "accent": "#a855f7"}, {"key": "ucl", "name": "Champions League", "he": "ליגת האלופות", "status": "live", "accent": "#3b82f6"}, {"key": "seriea", "name": "Serie A", "he": "סרייה A", "status": "live", "accent": "#3fa9f5"}, {"key": "wc", "name": "World Cup 2026", "he": "מונדיאל 2026", "status": "finished", "accent": "#f5c542"}];
  var here = document.documentElement.getAttribute("data-league");
  function he() { return document.documentElement.getAttribute("data-site-lang") === "he"; }
  var page = location.pathname.split("/").pop() || "index.html";
  if (page === "match.html") page = "index.html";   // a match id belongs to one competition only

  function css() {
    var s = document.createElement("style");
    s.textContent =
      ".rs-nav{display:flex;align-items:center;gap:8px;margin-inline-start:14px;font-family:'Barlow Condensed',sans-serif;" +
      "text-transform:uppercase;letter-spacing:.08em;font-size:13px}" +
      ".rs-nav a.rs-home{color:inherit;opacity:.75;text-decoration:none;font-weight:800}" +
      ".rs-nav a.rs-home:hover{opacity:1}" +
      ".rs-nav select{background:transparent;color:inherit;border:1px solid currentColor;opacity:.85;font:inherit;" +
      "text-transform:uppercase;letter-spacing:.06em;padding:2px 6px;cursor:pointer}" +
      ".rs-nav select option{color:#111;background:#fff}" +
      "@media (max-width:560px){.rs-nav a.rs-home{display:none}}";
    document.head.appendChild(s);
  }

  function build() {
    var brand = document.querySelector("header .brand") || document.querySelector("header");
    if (!brand || document.querySelector(".rs-nav")) return;
    css();
    var box = document.createElement("div");
    box.className = "rs-nav";
    var a = document.createElement("a");
    a.className = "rs-home";
    a.href = "../index.html";
    a.textContent = "RSoccer";
    a.title = he() ? "כל התחרויות" : "All competitions";
    var sel = document.createElement("select");
    sel.setAttribute("aria-label", he() ? "תחרות" : "Competition");
    LEAGUES.forEach(function (l) {
      var o = document.createElement("option");
      o.value = l.key;
      o.textContent = (he() ? l.he : l.name) + (l.status === "finished" ? (he() ? " · הסתיים" : " · finished") : "");
      if (l.key === here) o.selected = true;
      sel.appendChild(o);
    });
    sel.addEventListener("change", function () {
      var to = LEAGUES.filter(function (l) { return l.key === sel.value; })[0];
      if (!to) return;
      var target = to.status === "finished" ? "index.html" : page;
      location.href = "../" + to.key + "/" + target;
    });
    box.appendChild(a);
    box.appendChild(sel);
    brand.appendChild(box);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", build);
  else build();
})();
