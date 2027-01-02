/* Player pictures: drawn portraits, and a shirt with the number for everyone who has not been drawn yet.
   (Ram's choice, 2027-01-02: the site shows no photos of players.)

   RS_ART.src(photo, club, {num, season}) -> an image address for <img> or <image>, "" when there is nothing to draw.
     photo   the FotMob photo address or its number: only the player's id is taken from it, the photo is never loaded
     num     the shirt number when the page knows it (line-ups); else the number he wore last, for the newest season only
   Data: art/data.js (tools/art.py), loaded just before this file. Portraits: art/<FotMob id>-<club>.webp. */
(function () {
  "use strict";
  var me = document.querySelector('script[src*="art/data.js"]'), DIR = me ? me.src.replace(/data\.js.*$/, "") : "../art/";
  var A = window.RS_ART_DATA || { drawn: {}, clubs: {}, season: "" }, INK = "#17110e", made = {};
  var PLAIN = { "ø": "o", "Ø": "O", "ł": "l", "Ł": "L", "ß": "ss", "æ": "ae", "Æ": "AE", "đ": "d", "ı": "i" };
  function slug(t) {        // the same as slug() in tools/art.py
    return String(t == null ? "" : t).replace(/[øØłŁßæÆđı]/g, function (c) { return PLAIN[c]; }).normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  }
  function lum(h) {
    var v = [1, 3, 5].map(function (i) { var x = parseInt(h.slice(i, i + 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  function ratio(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function shirt(c1, c2, num) {
    var key = c1 + c2 + num;
    if (made[key]) return made[key];
    var ink = ratio(c1, c2) >= 3.5 ? c2 : ratio(c1, "#ffffff") >= 3 ? "#ffffff" : INK, n = num == null ? "" : String(num).replace(/\D/g, "");
    var body = "M36 15L14 25L3 53L20 60L23 53V104H77V53L80 60L97 53L86 25L64 15C60 25 40 25 36 15Z";
    return (made[key] = "data:image/svg+xml," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100">' +
      '<g stroke="' + INK + '" stroke-width="4" stroke-linejoin="round"><path d="' + body + '" fill="' + c1 + '"/>' +
      '<path d="M3 53L20 60L23 53L24 47L7 40ZM97 53L80 60L77 53L76 47L93 40Z" fill="' + c2 + '"/></g>' +
      '<path d="M36 16C40 27 60 27 64 16" fill="none" stroke="' + INK + '" stroke-width="10"/><path d="M36 16C40 27 60 27 64 16" fill="none" stroke="' + c2 + '" stroke-width="4.5"/>' +
      (n ? '<text x="50" y="79" text-anchor="middle" font-family="Barlow Condensed,Arial Narrow,Arial,sans-serif" font-weight="800" font-size="' + (n.length > 1 ? 46 : 50) + '" fill="' + ink + '">' + n + "</text>" : "") + "</svg>"));
  }
  function src(photo, club, o) {
    o = o || {};
    var m = typeof photo === "number" ? [0, photo || ""] : /playerimages\/(\d+)\.png/.exec(photo || ""), id = m ? String(m[1]) : "", s = slug(club);
    var d = id && A.drawn[id];
    if (d) return DIR + id + "-" + (d.indexOf(s) >= 0 ? s : d[0]) + ".webp";
    var c = A.clubs[s], num = o.num;
    if (!c && !id) return "";
    if (num == null && c && (!o.season || o.season === A.season)) num = c[2][id];
    return shirt(c ? c[0] : "#64708a", c ? c[1] : "#ffffff", num);
  }
  window.RS_ART = { src: src, slug: slug };
})();
