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
    // text for innerHTML / attributes
    esc: function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return ENT[c]; }); },
    // Hebrew mode on? (brand.js sets data-site-lang)
    he: function () { return document.documentElement.getAttribute("data-site-lang") === "he"; },
    // one rounding for xG everywhere: 1.7249999 -> "1.72" (toFixed, never Math.round(x*100)/100)
    xg: function (x) { return Number(x).toFixed(2); },
    // the phone's own share sheet (WhatsApp etc.): navigator.share, with a file when the browser takes one.
    // Resolves "shared" / "cancelled"; rejects (e.name "NotAllowedError") when the browser wants a fresh tap.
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
})();
