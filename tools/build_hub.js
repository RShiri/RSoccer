#!/usr/bin/env node
/* RSoccer home-page summary: hub.js at the repo root (window.RS_HUB), read by index.html.
 *
 *   node tools/build_hub.js            (tools/make_pages.py runs it after writing the pages)
 *
 * For each live competition it loads <key>/data/index.js + the default season bundle exactly as the
 * site does, and keeps only what the home page shows: the table, the last results, the next
 * fixtures and the player leaders.
 * its top scorers. About 60 KB instead of the ~8 MB of season bundles behind it.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = path.dirname(__dirname);
// a page-less stand-in for site/util.js and match_preview.js: enough DOM for their top level to run in node
function fakeDocument() {
  const el = () => ({ setAttribute() {}, getAttribute: () => null, appendChild() {}, addEventListener() {}, style: {}, classList: { add() {}, remove() {} } });
  return { documentElement: Object.assign(el(), { clientWidth: 1200 }), readyState: "complete", head: el(), body: el(),
    querySelector: () => null, querySelectorAll: () => [], getElementById: () => null, createElement: el, addEventListener() {} };
}

function load(files) {
  const ctx = { window: {}, document: fakeDocument(), location: { pathname: "/", search: "" } };
  vm.createContext(ctx);
  for (const f of files) vm.runInContext(fs.readFileSync(f, "utf8"), ctx, { filename: f });
  return ctx.window;
}

function leagues() {
  return fs.readdirSync(path.join(ROOT, "leagues"))
    .map(k => path.join(ROOT, "leagues", k, "league.json"))
    .filter(p => fs.existsSync(p))
    .map(p => JSON.parse(fs.readFileSync(p, "utf8")))
    .filter(l => l.status !== "planned" && !l.hidden)
    .sort((a, b) => (a.order || 99) - (b.order || 99));
}

const r2 = x => (x == null ? null : Math.round(x * 100) / 100);

// the match preview's odds model (site/match_preview.js), so each upcoming fixture carries its odds
const PW = load([path.join(ROOT, "site", "util.js"), path.join(ROOT, "site", "match_preview.js")]), PREVIEW = PW.MATCH_PREVIEW;
function oddsOf(m, D) {
  try {
    const M = PREVIEW.odds(m, D);
    if (!M) return null;
    const h = Math.round(M.home * 100), a = Math.round(M.away * 100);
    return [h, 100 - h - a, a];
  } catch (e) { return null; }
}

function playerRow(p) {
  return { n: p.name, t: p.team, pos: p.pos, g: p.g || 0, a: p.a || 0, xg: r2(p.xg), xa: r2(p.xa),
           mp: p.mp || 0, min: p.mins || 0, r: p.rating != null ? r2(p.rating) : null, pid: p.pid || null, ph: p.photo || null };
}

function leaders(players, minMins) {
  const pool = players.filter(p => (p.mins || 0) > 0);
  const top = (key, n, f) => pool.filter(f || (() => true)).slice().sort((a, b) => (b[key] || 0) - (a[key] || 0)
    || (a.mins || 0) - (b.mins || 0)).slice(0, n).map(playerRow);
  return {
    goals: top("g", 10), assists: top("a", 10), xg: top("xg", 10),
    ga: pool.slice().sort((a, b) => ((b.g || 0) + (b.a || 0)) - ((a.g || 0) + (a.a || 0)) || (b.xg || 0) - (a.xg || 0))
      .slice(0, 10).map(playerRow),
    minMins: minMins,
  };
}

function matchRow(m) {
  return { id: m.id, d: m.date, k: m.kickoff || null, md: m.matchday || null, st: m.stage || null,
           h: m.home, a: m.away, hs: m.hs, as: m.as, xh: r2(m.xg_home), xa: r2(m.xg_away),
           ev: !!m.has_events, pen: m.pens || null, aet: !!m.aet,
           // saved from FotMob alone (WhoScored was cooling down): no player / pass data until the next scrape
           fo: m.played && Array.isArray(m.sources) && m.sources.indexOf("whoscored") < 0 ? 1 : undefined };
}

function league(lg) {
  const dir = path.join(ROOT, lg.key, "data");
  const idxW = load([path.join(dir, "index.js")]);
  const IDX = idxW.LL_INDEX;
  const s = IDX.defaultSeason;
  const W = load([path.join(dir, s + ".js")]);
  const D = W.LL_DATA.seasons[s];
  // a cup's odds also use its clubs' domestic form (data/domestic.js, written by make_pages.py)
  const domP = path.join(dir, "domestic.js");
  PW.LL_DOMESTIC = fs.existsSync(domP) ? load([domP]).LL_DOMESTIC : undefined;
  const players = W.LL_PLAYERS[s] || [];
  const played = D.matches.filter(m => m.played && m.hs != null);
  const today = new Date().toISOString().slice(0, 10);
  const upcoming = D.matches.filter(m => !m.played && m.date >= today);
  const overdue = D.matches.filter(m => !m.played && m.date < today).length;   // kicked off, no result yet
  // played but no match file yet (no WhoScored scrape): the result is shown, the analysis waits
  const waiting = played.filter(m => !m.has_events).sort((a, b) => (b.kickoff || b.date).localeCompare(a.kickoff || a.date));
  // saved from FotMob alone (no WhoScored events): the result and the shots, no passes or player data yet
  const partial = played.filter(m => Array.isArray(m.sources) && m.sources.indexOf("whoscored") < 0)
    .sort((a, b) => (a.kickoff || a.date).localeCompare(b.kickoff || b.date));
  const byDate = (a, b) => (a.kickoff || a.date).localeCompare(b.kickoff || b.date);
  const last = played.slice().sort(byDate).reverse().slice(0, 12).map(matchRow);
  const next = upcoming.slice().sort(byDate).slice(0, 12).map(m => Object.assign(matchRow(m), { o: oddsOf(m, D) }));
  const c = D.counts || {};
  const maxMins = Math.max(0, ...players.map(p => p.mins || 0));
  const out = {
    key: lg.key, name: lg.name, he: lg.name_he, short: lg.short || lg.name, accent: lg.accent, format: lg.format, country: lg.country || "",
    nocross: lg.cross === false ? 1 : 0,     // league.json cross:false (Ligat HaAl): never in a list that mixes the leagues
    country_he: lg.country_he || "", season: s, status: D.status || "", stageNow: D.stageNow || null,
    counts: { played: c.played, total: c.total, xg: c.with_xg, full: played.filter(m => !m.sources || m.sources.includes("whoscored")).length, md: Math.max(0, ...(D.standings || []).map(r => r.P || 0)), mds: c.matchdays },
    champion: D.champion || null, overdue,
    updated: IDX.generated || null,
    wait: waiting.slice(0, 12).map(m => ({ id: m.id, h: m.home, a: m.away, d: m.date })), waitN: waiting.length,
    crests: Object.fromEntries(Object.entries(D.crests || {}).map(([t, u]) => [t, String(u).replace(/^\.\.\//, "")])),
    table: (D.standings || []).map(r => ({ r: r.rank, t: r.team, p: r.P, w: r.W, d: r.D, l: r.L, gf: r.GF, ga: r.GA,
                                           gd: r.GD, pts: r.Pts, f: (r.form || []).slice(-5) })),
    xgTable: xgTable(D),
    last, next,
    leaders: leaders(players, Math.round(maxMins * 0.3)),
    seasons: Object.keys(IDX.seasons || {}).sort(),
  };
  // for health.json only (not in hub.js): the oldest of ALL the waiting matches (wait keeps the 12 newest)
  Object.defineProperty(out, "_health", { enumerable: false, value: {
    oldest_waiting: waiting.length ? waiting[waiting.length - 1].date : null,
    partial: partial.length, oldest_partial: partial.length ? partial[0].date : null } });
  return out;
}

/* expected-goals table: xG for / against per team over the played matches that have xG */
function xgTable(D) {
  const T = {};
  for (const m of D.matches) {
    if (!m.played || m.xg_home == null || m.xg_away == null) continue;
    for (const [t, f, a] of [[m.home, m.xg_home, m.xg_away], [m.away, m.xg_away, m.xg_home]]) {
      const o = T[t] || (T[t] = { t, n: 0, f: 0, a: 0 });
      o.n++; o.f += f; o.a += a;
    }
  }
  return Object.values(T).map(o => ({ t: o.t, n: o.n, xgf: r2(o.f), xga: r2(o.a), xgd: r2(o.f - o.a) }))
    .sort((a, b) => b.xgd - a.xgd);
}

function main() {
  const out = [];
  for (const lg of leagues()) {
    try {
      if (fs.existsSync(path.join(ROOT, lg.key, "data", "index.js"))) out.push(league(lg));
    } catch (e) {
      console.error("  hub: " + lg.key + " skipped: " + e.message);
    }
  }
  const text = "// AUTO-GENERATED by tools/build_hub.js — the home page's summary of every competition.\n" +
    "window.RS_HUB = " + JSON.stringify({ generated: new Date().toISOString().slice(0, 16).replace("T", " "), leagues: out }) + ";\n";
  const p = path.join(ROOT, "hub.js");
  const old = fs.existsSync(p) ? fs.readFileSync(p, "utf8") : "";
  // ignore the timestamp when deciding whether anything changed
  const strip = t => t.replace(/"generated":"[^"]*"/, "");
  if (strip(old) !== strip(text)) fs.writeFileSync(p, text);
  // health.json: the same state for a machine (a phone alert, a check from another session)
  const health = { leagues: out.map(l => ({ key: l.key, season: l.season, played: l.counts.played, analysed: l.counts.played - l.waitN,
    waiting: l.waitN, oldest_waiting: l._health.oldest_waiting, partial: l._health.partial, oldest_partial: l._health.oldest_partial,
    overdue: l.overdue, data_updated: l.updated })) };
  const hp = path.join(ROOT, "health.json"), htext = JSON.stringify(health, null, 1) + "\n";
  if (!fs.existsSync(hp) || fs.readFileSync(hp, "utf8") !== htext) fs.writeFileSync(hp, htext);
  console.log("  hub.js: " + out.length + " competitions, " + Math.round(text.length / 1024) + " KB" +
              (strip(old) !== strip(text) ? "" : " (unchanged)"));
}

main();
