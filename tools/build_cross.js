#!/usr/bin/env node
/* RSoccer cross-competition data: cross/<season>.js + cross_index.js at the repo root, read by the home
 * page's Clubs / Players / Tables views (cross.js).
 *
 *   node tools/build_cross.js          (tools/make_pages.py runs it after build_hub.js)
 *
 * Per season, every live competition that has it:
 *   clubs   : table row + every club metric of team_pages/<season>.js (per game, compare.html's catalogue)
 *   players : season totals of data/<season>.js LL_PLAYERS (one row per player, 1+ minute) + possession value
 *             per 90 from pv/<key>_<season>.js. The page works out per-90 numbers and percentiles itself.
 * About 0.3-0.5 MB per season (0.1 MB gzipped), loaded only when one of those views is opened.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const crypto = require("crypto");

const ROOT = path.dirname(__dirname);
// a page-less stand-in for site/util.js and match_preview.js: enough DOM for their top level to run in node
function fakeDocument() {
  const el = () => ({ setAttribute() {}, getAttribute: () => null, appendChild() {}, addEventListener() {}, style: {}, classList: { add() {}, remove() {} } });
  return { documentElement: Object.assign(el(), { clientWidth: 1200 }), readyState: "complete", head: el(), body: el(),
    querySelector: () => null, querySelectorAll: () => [], getElementById: () => null, createElement: el, addEventListener() {} };
}
// RS_U.rank (site/util.js): the same tiebreak as the league tables (head-to-head in Spain and Italy)
const UTIL = (function () {
  const ctx = { window: {}, document: fakeDocument(), location: { pathname: "/", search: "" } };
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(path.join(ROOT, "site", "util.js"), "utf8"), ctx);
  return ctx.window.RS_U;
})();
// app.js's table zones when league.json has none; a cup's league phase: 1-8 through, 9-24 play-off, 25-36 out
const ZONES_LEAGUE = [{ cls: "z-ucl", from: 1, to: 4, en: "Champions League", he: "ליגת האלופות" },
  { cls: "z-uel", from: 5, to: 5, en: "Europa League", he: "הליגה האירופית" },
  { cls: "z-uecl", from: 6, to: 6, en: "Conference play-off", he: "פלייאוף הקונפרנס" },
  { cls: "z-rel", from: -3, to: -1, en: "Relegation", he: "ירידה" }];
const ZONES_CUP = [{ cls: "z-ucl", from: 1, to: 8, en: "Round of 16", he: "שמינית הגמר" },
  { cls: "z-uel", from: 9, to: 24, en: "Knockout play-off", he: "פלייאוף" },
  { cls: "z-rel", from: 25, to: 36, en: "Eliminated", he: "הודחו" }];

// The projection's random numbers: mulberry32 seeded with FNV-1a (32-bit) of "<competition key>|<season>", the same
// generator and seed site/app.js runProjection() uses, so the home page and the competition's Projection tab show
// the same odds (one generator R for everything, its numbers drawn in app.js's order).
function mulberry32(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function fnv1a(str) {
  let h = 0x811c9dc5;
  for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 0x01000193); }
  return h >>> 0;
}
const projSeed = (key, season) => fnv1a(key + "|" + season);
/* The season projection of site/app.js (computeStrengths + runProjection): home/away attack and defence from
   60% xG + 40% goals, shrunk toward last season's strengths (data/priors.js), 3,000 simulated seasons for the
   odds and 2,000 with 12% noise on each strength for the likely range. Per club: [projected points, P(1st),
   P(top zone), P(relegation / out), low, high]. */
function project(D, prior, cup, h2h, zones, seed) {
  const first = m => !cup || m.stage === "group" || m.stage === "league";
  const mix = (xg, g) => (xg == null ? g : 0.6 * xg + 0.4 * g);
  let played = (D.matches || []).filter(m => m.played && first(m));     // app.js computeStrengths' filter
  if (played.length < 20) return null;
  const pm = played.map(m => ({ home: m.home, away: m.away, hs: mix(m.xg_home, m.hs), as: mix(m.xg_away, m.as) }));
  let hg = 0, ag = 0; pm.forEach(m => { hg += m.hs; ag += m.as; });
  const lgH = hg / pm.length, lgA = ag / pm.length, t = {};
  (D.standings || []).forEach(r => { t[r.team] = { gfH: 0, gaH: 0, nH: 0, gfA: 0, gaA: 0, nA: 0 }; });
  pm.forEach(m => { if (!t[m.home] || !t[m.away]) return;
    t[m.home].gfH += m.hs; t[m.home].gaH += m.as; t[m.home].nH++; t[m.away].gfA += m.as; t[m.away].gaA += m.hs; t[m.away].nA++; });
  const w = 4, REG = 0.6, str = {};
  Object.keys(t).forEach(tm => {
    const x = t[tm], p = prior && prior[tm];
    const q = k => (p ? 1 + REG * (p[k] - 1) : 1);
    str[tm] = { atkH: ((x.gfH + w * lgH * q("atkH")) / (x.nH + w)) / lgH, defH: ((x.gaH + w * lgA * q("defH")) / (x.nH + w)) / lgA,
                atkA: ((x.gfA + w * lgA * q("atkA")) / (x.nA + w)) / lgA, defA: ((x.gaA + w * lgH * q("defA")) / (x.nA + w)) / lgH };
  });
  const lam = (h, a) => (str[h] && str[a] ? [lgH * str[h].atkH * str[a].defA, lgA * str[a].atkA * str[h].defH] : null);
  const R = mulberry32(seed);
  const pois = l => { const L = Math.exp(-l); let k = 0, p = 1; do { k++; p *= R(); } while (p > L); return k - 1; };
  const base = {}, gd0 = {}, gf0 = {};
  (D.standings || []).forEach(r => { base[r.team] = r.Pts; gd0[r.team] = r.GD; gf0[r.team] = r.GF; });
  const teams = Object.keys(base), n = teams.length;
  const place = v => (v < 0 ? n + 1 + v : v);
  const zTop = zones.filter(z => z.cls === "z-ucl")[0], zRel = zones.filter(z => z.cls === "z-rel");
  const topTo = zTop ? place(zTop.to) : 4, relFrom = zRel.length ? Math.min.apply(null, zRel.map(z => place(z.from))) : n + 1;
  const left = (D.matches || []).filter(m => !m.played && first(m)).map(m => ({ m, L: lam(m.home, m.away) })).filter(x => x.L);
  const done = h2h ? played.map(m => ({ home: m.home, away: m.away, hs: m.hs, as: m.as })) : [];
  const N = 3000, N2 = 2000, tally = {};
  teams.forEach(tm => { tally[tm] = { pts: 0, t1: 0, top: 0, rel: 0 }; });
  for (let s = 0; s < N; s++) {
    const pts = {}, gd = {}, gf = {}, lot = {};
    teams.forEach(tm => { pts[tm] = base[tm]; gd[tm] = gd0[tm]; gf[tm] = gf0[tm]; lot[tm] = R(); });
    const sim = left.map(x => {
      const m = x.m, a = pois(x.L[0]), b = pois(x.L[1]);
      gd[m.home] += a - b; gd[m.away] += b - a; gf[m.home] += a; gf[m.away] += b;
      if (a > b) pts[m.home] += 3; else if (a < b) pts[m.away] += 3; else { pts[m.home]++; pts[m.away]++; }
      return { home: m.home, away: m.away, hs: a, as: b };
    });
    UTIL.rank(teams.map(tm => ({ t: tm, p: pts[tm], gd: gd[tm], gf: gf[tm] })), h2h ? done.concat(sim) : [], h2h, tm => lot[tm])
      .forEach((r, i) => { const T = tally[r.t]; T.pts += pts[r.t]; if (i === 0) T.t1++; if (i + 1 <= topTo) T.top++; if (i + 1 >= relFrom) T.rel++; });
  }
  const runs = {}; teams.forEach(tm => { runs[tm] = []; });
  const gauss = () => Math.sqrt(-2 * Math.log(1 - R())) * Math.cos(2 * Math.PI * R());
  for (let s = 0; s < N2; s++) {
    const a = {}, d = {}, p2 = {};
    teams.forEach(tm => { p2[tm] = base[tm]; a[tm] = Math.exp(0.12 * gauss()); d[tm] = Math.exp(0.12 * gauss()); });
    left.forEach(x => { const m = x.m, h = pois(x.L[0] * a[m.home] * d[m.away]), g = pois(x.L[1] * a[m.away] * d[m.home]);
      if (h > g) p2[m.home] += 3; else if (h < g) p2[m.away] += 3; else { p2[m.home]++; p2[m.away]++; } });
    teams.forEach(tm => runs[tm].push(p2[tm]));
  }
  const out = {};
  teams.forEach(tm => { runs[tm].sort((x, y) => x - y); const T = tally[tm];
    out[tm] = [rnd(T.pts / N, 1), rnd(T.t1 / N, 3), rnd(T.top / N, 3), rnd(T.rel / N, 3), runs[tm][Math.floor(N2 * 0.1)], runs[tm][Math.floor(N2 * 0.9)]]; });
  return { left: left.length, top: topTo, rel: relFrom <= n ? n - relFrom + 1 : 0, prior: !!prior, t: out };
}
const OUT = path.join(ROOT, "cross");

function load(files) {
  const ctx = { window: {} };
  vm.createContext(ctx);
  for (const f of files) if (fs.existsSync(f)) vm.runInContext(fs.readFileSync(f, "utf8"), ctx, { filename: f });
  return ctx.window;
}
// cross: false (league.json) keeps a competition out of every cross-competition view: the user's rule for Ligat HaAl (2026-12-22).
function leagues() {
  return fs.readdirSync(path.join(ROOT, "leagues"))
    .map(k => path.join(ROOT, "leagues", k, "league.json"))
    .filter(p => fs.existsSync(p))
    .map(p => JSON.parse(fs.readFileSync(p, "utf8")))
    .filter(l => l.status === "live" && !l.hidden && !l.static && l.cross !== false && fs.existsSync(path.join(ROOT, l.key, "data", "index.js")))
    .sort((a, b) => (a.order || 99) - (b.order || 99));
}
const rnd = (x, d) => (x == null || !isFinite(x) ? null : Math.round(x * Math.pow(10, d)) / Math.pow(10, d));
function writeIfChanged(p, txt) {
  if (fs.existsSync(p) && fs.readFileSync(p, "utf8") === txt) return false;
  fs.mkdirSync(path.dirname(p), { recursive: true });
  fs.writeFileSync(p, txt);
  return true;
}

// club metrics, in compare.js's order (C): the page has the names, directions and units
const CLUB_KEYS = ["xg", "gf", "shots", "finish", "box", "cross", "setGF", "fastGF", "headGF", "xga", "ga", "shotsA", "bigA", "keep",
  "boxA", "crossA", "setGA", "headGA", "lateGA", "ppda", "highTO", "cpress", "tilt", "aerial", "fouls", "pressShot", "ownLoss",
  "poss", "block", "long", "gkShort"];
// player columns: [name in the file, LL_PLAYERS key or function, decimals]
const PCOLS = [
  ["mp", "mp", 0], ["st", "starts", 0], ["min", "mins", 0], ["g", "g", 0], ["a", "a", 0], ["xg", "xg", 2], ["xa", "xa", 2],
  ["npg", "npg", 0], ["npxg", "npxg", 2], ["sh", "shots", 0], ["sot", "sot", 0], ["kp", "keyPasses", 0], ["drb", "dribbles", 0],
  ["pas", "passes", 0], ["pp", "pass_pct", 0], ["prp", "prog_passes", 0], ["prc", "prog_carries", 0], ["tch", "touches", 0],
  ["tkl", "tackles", 0], ["int", "interceptions", 0], ["clr", "clearances", 0], ["aer", "aerials", 0], ["fls", "fouls", 0],
  ["dis", "dispossessed", 0], ["bcm", "bc_missed", 0], ["sav", "saves", 0], ["gkp", "gk_goals_prevented", 2],
  ["gkx", "gk_xgot_faced", 2], ["gkc", "gk_goals_conceded", 0], ["gks", "gk_shots_faced", 0], ["rat", "rating", 2],
  ["xt", "xt_added_p90", 3], ["yc", "yc", 0], ["rc", "rc", 0],
];

function build() {
  const L = leagues();
  const bySeason = {};
  L.forEach((lg, li) => {
    const idx = load([path.join(ROOT, lg.key, "data", "index.js")]).LL_INDEX || {};
    Object.keys(idx.seasons || {}).forEach(s => {
      const W = load([path.join(ROOT, lg.key, "data", s + ".js"), path.join(ROOT, lg.key, "team_pages", s + ".js"),
                      path.join(ROOT, "pv", lg.key + "_" + s + ".js")]);
      const D = (W.LL_DATA && W.LL_DATA.seasons || {})[s];
      if (!D) return;
      const TP = (W.LL_TEAMPAGE || {})[s] || { teams: {}, league: {} };
      const PV = ((W.LL_PV || {})[lg.key] || {})[s] || {};
      const S = bySeason[s] = bySeason[s] || { comps: [], clubs: [], players: [], matches: [], proj: [] };
      const ci = S.comps.length;
      const crests = {};
      Object.keys(D.crests || {}).forEach(t => { crests[t] = String(D.crests[t]).replace(/^\.\.\//, ""); });
      const counts = D.counts || {};
      S.comps.push({ k: lg.key, n: lg.name, he: lg.name_he || lg.he || lg.name, acc: lg.accent, short: lg.short || lg.name,
        fmt: lg.format || "round_robin", st: D.status || "", pl: counts.played || 0, tot: counts.total || 0,
        md: Math.max(0, ...(D.standings || []).map(r => r.P || 0)),   // games played by the busiest club, as on the home page
        mds: counts.matchdays || 0, tb: lg.tiebreak || "",
        zones: lg.zones || (lg.format === "cup" ? ZONES_CUP : ZONES_LEAGUE),
        avg: CLUB_KEYS.map(k => rnd((TP.league || {})[k], 3)) });
      // every match: [comp, id, date, kickoff, matchday, stage, home, away, hs, as, xG home, xG away, played, analysed, FotMob only]
      (D.matches || []).forEach(m => {
        S.matches.push([ci, String(m.id), m.date || "", m.kickoff || "", m.matchday || null, m.stage || "", m.home, m.away,
          m.played ? m.hs : null, m.played ? m.as : null, m.played ? rnd(m.xg_home, 2) : null, m.played ? rnd(m.xg_away, 2) : null,
          m.played ? 1 : 0, m.has_events ? 1 : 0, m.played && Array.isArray(m.sources) && m.sources.indexOf("whoscored") < 0 ? 1 : 0]);
      });
      if (D.status === "in_progress") {
        const pr = load([path.join(ROOT, lg.key, "data", "priors.js")]).LL_PRIORS;
        const P = project(D, lg.format === "cup" ? null : (pr && pr[s]) || null, lg.format === "cup", lg.tiebreak === "h2h",
          lg.zones || (lg.format === "cup" ? ZONES_CUP : ZONES_LEAGUE), projSeed(lg.key, s));
        if (P) { P.c = ci; S.proj.push(P); }
      }
      const stand = {};
      (D.standings || []).forEach(r => { if (!stand[r.team]) stand[r.team] = r; });
      const clubs = Object.keys(TP.teams || {}).length ? Object.keys(TP.teams) : Object.keys(stand);
      clubs.forEach(t => {
        const r = stand[t] || {}, m = (TP.teams[t] || {}).metrics || {};
        S.clubs.push([ci, t, crests[t] || "", r.rank || null, r.P || 0, r.W || 0, r.D || 0, r.L || 0, r.GF || 0, r.GA || 0, r.Pts || 0,
          CLUB_KEYS.map(k => (m[k] ? rnd(m[k][0], 3) : null)), (r.form || []).join("")]);
      });
      const players = ((W.LL_PLAYERS || {})[s] || []).filter(p => (p.mins || 0) > 0);
      players.forEach(p => {
        const ph = String(p.photo || ""), id = /playerimages\/(\d+)\.png$/.exec(ph);
        const pv = PV[p.team + " @@ " + p.name];
        const pm = pv && pv[0] > 0 ? 90 / pv[0] : 0;
        S.players.push([ci, p.name, p.team, p.pos || "", id ? +id[1] : (ph || 0)].concat(
          PCOLS.map(c => { const v = p[c[1]]; return v == null ? null : rnd(+v, c[2]); }),
          [pv ? rnd(pv[1] * pm, 3) : null, pv ? rnd(pv[4] * pm, 3) : null,
           // the position he started in most (team pages' ppos): "Sub" as pos is often a regular's last match
           (((TP.teams || {})[p.team] || {}).ppos || {})[p.name] || null]));
      });
    });
  });
  return bySeason;
}

// Past seasons are frozen (the user's rule, 2026-12-22): cross/<season>.js of a season before the newest one is left as it
// is (its version is read from the file), unless RSOCCER_PAST_SEASONS=1 (make_pages.py --past-seasons).
const PAST_OK = process.env.RSOCCER_PAST_SEASONS === "1";
function main() {
  const by = build();
  const newest = Object.keys(by).sort().slice(-1)[0];
  const frozen = s => !PAST_OK && s < newest;
  const fields = ["c", "n", "t", "pos", "ph"].concat(PCOLS.map(c => c[0]), ["pvm", "pvd", "ppos"]);
  const index = { seasons: {}, def: null, clubKeys: CLUB_KEYS, fields };
  let wrote = 0;
  Object.keys(by).sort().forEach(s => {
    const S = by[s], M = { matches: S.matches, proj: S.proj };
    delete S.matches; delete S.proj;
    const txt = "// AUTO-GENERATED by tools/build_cross.js: every competition's clubs and players of one season, for the home page (cross.js).\n" +
      "window.RS_X=window.RS_X||{};window.RS_X[" + JSON.stringify(s) + "]=" + JSON.stringify(S) + ";\n";
    // matches and the projection: a second file, for the Matches / xG / Projection / Data tabs only
    const mtxt = "// AUTO-GENERATED by tools/build_cross.js: every competition's matches of one season and the season projection (cross.js).\n" +
      "window.RS_XM=window.RS_XM||{};window.RS_XM[" + JSON.stringify(s) + "]=" + JSON.stringify(M) + ";\n";
    const hash = x => crypto.createHash("sha1").update(x).digest("hex").slice(0, 10);
    const keep = (f, t) => (frozen(s) && fs.existsSync(f) ? fs.readFileSync(f, "utf8") : (writeIfChanged(f, t) && wrote++, t));
    const t1 = keep(path.join(OUT, s + ".js"), txt), t2 = keep(path.join(OUT, s + "_m.js"), mtxt);
    index.seasons[s] = { v: hash(t1), vm: hash(t2), comps: S.comps.map(c => c.k) };
  });
  // the default season: the newest one that most competitions are playing
  const ss = Object.keys(index.seasons).sort();
  index.def = ss.slice().sort((a, b) => index.seasons[b].comps.length - index.seasons[a].comps.length || b.localeCompare(a))[0] || null;
  // seasons that no competition ships any more
  if (fs.existsSync(OUT)) fs.readdirSync(OUT).forEach(f => { const s = f.replace(/(_m)?\.js$/, "");
    if (/\.js$/.test(f) && !index.seasons[s] && !frozen(s)) fs.unlinkSync(path.join(OUT, f)); });
  const itxt = "// AUTO-GENERATED by tools/build_cross.js: seasons of cross/<season>.js and their versions.\nwindow.RS_XI=" + JSON.stringify(index) + ";\n";
  const wi = writeIfChanged(path.join(ROOT, "cross_index.js"), itxt);
  const sizes = Object.keys(by).map(s => s + " " + Math.round((fs.statSync(path.join(OUT, s + ".js")).size + fs.statSync(path.join(OUT, s + "_m.js")).size) / 1024) + " KB").join(", ");
  console.log("  cross/: " + wrote + " season file(s) written" + (wi ? ", cross_index.js written" : "") + " (" + sizes + ")");
}
if (require.main === module) main();
module.exports = { mulberry32, fnv1a, projSeed, project };
