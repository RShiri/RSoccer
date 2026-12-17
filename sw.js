/* RSoccer service worker: a returning visitor gets the site's files from the phone instead of the network.
   Registered by rsoccer.js on every page (scope: the whole site). Hand-edited here at the site root.

   * Pages (HTML) — network first, so a new deploy is seen at once; the saved copy only when offline.
   * Every other file of the site (scripts, styles, data, match files, crests) — served at once from the phone
     and refreshed in the background (the browser's own cache makes that a cheap 304 when nothing changed).
     make_pages versions the files (?v=), so after a deploy the page asks for new URLs anyway; a file that
     changed under the same ?v= is at most one visit old.
   Only this origin's GET requests are touched. Old saved files are trimmed (CAP entries). To retire the worker,
   replace this file with one that calls self.registration.unregister(). */
var CACHE = "rsoccer-v1";
var CAP = 600;            // a match file is ~70 KB packed: a few hundred of them is a few tens of MB at most

self.addEventListener("install", function () { self.skipWaiting(); });
self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k.indexOf("rsoccer-") === 0 && k !== CACHE; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

function keep(req, res) {
  if (!res || res.status !== 200 || res.type !== "basic") return res;
  var copy = res.clone();
  caches.open(CACHE).then(function (c) {
    return c.put(req, copy).then(function () { return c.keys(); }).then(function (ks) {
      // trim the oldest (keys() lists them in the order they were saved)
      if (ks.length > CAP) return Promise.all(ks.slice(0, ks.length - CAP).map(function (k) { return c.delete(k); }));
    });
  }).catch(function () {});
  return res;
}

self.addEventListener("fetch", function (e) {
  var req = e.request, url;
  if (req.method !== "GET") return;
  try { url = new URL(req.url); } catch (_) { return; }
  if (url.origin !== self.location.origin) return;
  if (url.pathname.slice(-6) === "/sw.js") return;

  if (req.mode === "navigate" || (req.headers.get("accept") || "").indexOf("text/html") >= 0) {
    e.respondWith(fetch(req).then(function (res) { return keep(req, res); }).catch(function () {
      return caches.match(req, { ignoreSearch: true }).then(function (r) { return r || Response.error(); });
    }));
    return;
  }
  e.respondWith(caches.match(req).then(function (hit) {
    var net = fetch(req).then(function (res) { return keep(req, res); });
    if (hit) { net.catch(function () {}); return hit; }
    return net;
  }));
});
