#!/usr/bin/env python3
"""Does the published site still work? Opens the main pages of every live competition in a real browser
(Chromium through Playwright) and prints a short report (Hebrew, for the GitHub issue). Exits 1 when a
page fails, 0 when all is well.

    py tools/smoke_test.py                       # the live site
    py tools/smoke_test.py http://localhost:8795/  # a local copy (py -m http.server 8795)
    SMOKE_LEAGUES=laliga,ucl py tools/smoke_test.py ...   # only these competitions (and the home page)

Run by .github/workflows/smoke.yml after every GitHub Pages build and once a day. Per competition it opens
the Standings, Matches, Player Lab, Team Lab and xG tabs, the latest analysed match, one team page and the
club comparison, plus the home page; a page fails on a JavaScript error, a file of the site that doesn't
load (404 / 5xx), a page that stays empty, or (phone size) a page wider than the screen. Every tab is also
opened at phone size. A 5xx is retried once: GitHub's servers sometimes answer 503 for a minute right after a deploy.
Language: pages opened in Hebrew and switched to English fail when Hebrew stays on screen; pages opened in English
and switched to Hebrew fail when more than EN_ALLOW English labels are left on screen (club and player names don't count);
any English left under that allowance is listed at the end.
Readable text (UNREADABLE): a page fails when a text, or a tooltip opened over its charts, has almost the colour of
its background, or is squeezed to no width. Checked in the default design (D, the light one) on every page, and in design C
for every competition; design A shares C's dark colours, so only La Liga and the home page are opened in it. Text drawn
inside a chart (svg, canvas) is not judged.
"""
import glob
import json
import os
import sys
import time
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get("SMOKE_BASE", "https://rshiri.github.io/RSoccer/")).rstrip("/") + "/"
NAMES = {"laliga": "הליגה הספרדית", "epl": "הפרמייר ליג", "ucl": "ליגת האלופות", "seriea": "הסרייה א",
         "bundesliga": "הבונדסליגה", "ligue1": "הליגה הצרפתית"}
BUST = str(int(time.time()))          # a fresh copy of each page, not one the CDN kept from before the deploy


# a competition page's tabs
TABS = (("standings", "טבלה"), ("matches", "משחקים"), ("playerlab", "Player Lab"), ("teamlab", "Team Lab"), ("xg", "xG"),
        ("projection", "תחזית"), ("standouts", "בולטים"), ("players", "שחקנים"), ("teams", "קבוצות"), ("data", "נתונים"))


def leagues():
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "leagues", "*", "league.json"))):
        with open(p, encoding="utf-8") as fh:
            lg = json.load(fh)
        if lg.get("status") == "live" and not lg.get("hidden") and lg["key"] in os.environ.get("SMOKE_LEAGUES", lg["key"]).split(","):
            out.append(lg["key"])
    return out


def live_seasons(key):
    """The seasons whose match pages offer the live pitch view (league.json "live_pitch")."""
    with open(os.path.join(ROOT, "leagues", key, "league.json"), encoding="utf-8") as fh:
        return json.load(fh).get("live_pitch") or []


# what a page must show once it has loaded (a JS expression returning true / a short reason)
READY = {
    "standings": "document.querySelectorAll('table.standings tbody tr').length > 0",
    "matches": "document.querySelectorAll('.match-card').length > 0",
    "playerlab": "(document.getElementById('view-playerlab')||{innerText:''}).innerText.length > 300",
    "teamlab": "document.querySelectorAll('th[data-k]').length > 0",
    "xg": "(document.getElementById('view-xg')||document.querySelector('main')).innerText.length > 300",
    "projection": "document.querySelectorAll('table.proj .prange').length > 0",
    "players": "document.querySelectorAll('#view-players tbody tr').length > 0",
    "teams": "document.querySelectorAll('#teamsGrid > *').length > 0",
    "data": "document.querySelectorAll('#dataTable tr').length > 1",
    "standouts": "document.querySelectorAll('#playerBoards .fin-row').length > 0",
    "match": "document.querySelectorAll('main svg').length > 2 && (!document.getElementById('mv-chain') || document.querySelectorAll('#mv-chain .ch-chip, #mv-chain .stat-note').length > 0)",
    "live": "document.querySelectorAll('.lp .list button').length > 0 && document.querySelectorAll('.lp .stg svg circle').length > 3 && document.querySelectorAll('.lp .tw svg path').length > 1",
    "team": "document.querySelector('main').innerText.length > 500 && !/Loading/.test((document.getElementById('tpWins') || {innerText: ''}).innerText)",
    # a competition with the tactical data must have drawn it; the others show the older sections only
    "tactics": "!document.getElementById('tpTac').hidden && document.querySelectorAll('#ttNav button').length > 3 && !!window.LL_TAC && (!Object.keys(window.LL_TAC).length || document.querySelectorAll('#ttRanks .tt-rk').length > 15)",
    "compare": "document.querySelectorAll('#cmpGrid tbody tr').length > 0 && document.querySelectorAll('#cmpChances .ch-row').length > 1",
    "home": "document.querySelectorAll('a[href*=\"match.html\"]').length > 0",
    # the home page menu's tabs across the competitions (cross.js)
    "xstandings": "document.querySelectorAll('.xtab tbody tr').length > 40",
    "xmatches": "document.querySelectorAll('.xmatches .xm').length > 20",
    "xplayers": "document.querySelectorAll('table.xall tbody tr').length > 20",
    "xstandouts": "document.querySelectorAll('#xDist circle').length > 20 && document.querySelectorAll('#xSc circle').length > 20 && document.querySelectorAll('.xboard li').length > 8",
    "xteams": "document.querySelectorAll('.xteam').length > 40",
    "xteamlab": "document.querySelectorAll('table.xall tbody tr').length > 20 && document.querySelectorAll('#xMap circle').length > 20",
    "xplayerlab": "document.querySelectorAll('.xcard').length === 2 && document.querySelectorAll('.xbar').length > 8",
    "xxg": "document.querySelectorAll('table.xall tbody tr').length > 40 && document.querySelectorAll('#xXp circle').length > 20",
    "xdata": "document.querySelectorAll('.xdlb').length === 3",
    "xprojection": "document.querySelectorAll('.xproj tbody tr').length > 40",
}


# Hebrew left on screen after switching to English: labels drawn in JS that do not redraw on the switch.
# Text inside .rs-bar / .rs-about (the language button itself) and form fields is not counted.
LANG_LEFT = r"""() => {
    const he = /[\u0590-\u05FF]/, out = [];
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, { acceptNode: n => {
        const p = n.parentElement;
        if (!p || /^(SCRIPT|STYLE|NOSCRIPT|TEXTAREA|OPTION)$/.test(p.tagName) || p.closest('.rs-bar, .rs-about, [hidden], [aria-hidden=true]')) return NodeFilter.FILTER_REJECT;
        if (!he.test(n.nodeValue)) return NodeFilter.FILTER_SKIP;
        const r = p.getBoundingClientRect(), cs = getComputedStyle(p);
        return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP; } });
    while (w.nextNode() && out.length < 4) out.push(w.currentNode.nodeValue.trim().slice(0, 50));
    return out; }"""

EN_ALLOW = 3      # English labels a page may keep in Hebrew before it fails (a regression net, not a dictionary check)

# English left on screen after switching to Hebrew. Club and player names stay in Latin letters in Hebrew too, so
# only text with an English function word (the, and, of, per...) or a common label word counts. -> [count, samples]
EN_LEFT = r"""() => {
    const word = /\b(the|and|of|to|in|per|for|with|from|by|is|are|on|than|this|that|each|every|all|more|less|no|not|show|games?|goals?|shots?|players?|matches|season|minutes|points|average|league|club|clubs|table|chance|chances|played|scored|conceded|home|away|loading|pick|open|click|tap|how|what|where|who|why|rank|percentile|position)\b/i;
    const out = []; let n = 0;
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, { acceptNode: x => {
        const p = x.parentElement;
        if (!p || /^(SCRIPT|STYLE|NOSCRIPT|TEXTAREA|OPTION)$/.test(p.tagName) || p.closest('.rs-bar, .rs-about, [hidden], [aria-hidden=true], svg, [translate=no], .src-credit')) return NodeFilter.FILTER_REJECT;
        // names stay in Latin letters: a run of two or more Capitalised words ("Athletic Club", "Club Brugge") is not English to translate
        const t = x.nodeValue.trim(), bare = t.replace(/\b[A-Z][\p{L}'’.-]*(?:\s+[A-Z][\p{L}'’.-]*)+/gu, " ");
        if (t.length < 4 || !/[A-Za-z]{3}/.test(t) || /[\u0590-\u05FF]/.test(t) || !word.test(bare)) return NodeFilter.FILTER_SKIP;
        const r = p.getBoundingClientRect(), cs = getComputedStyle(p);
        return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP; } });
    while (w.nextNode()) { n++; if (out.length < 5) out.push(w.currentNode.nodeValue.trim().replace(/\s+/g, ' ').slice(0, 50)); }
    return [n, out]; }"""


# Text nobody can read: [description, ...]. Contrast is WCAG's ratio against the nearest solid background; where a
# picture, a gradient or a ::before / ::after paints the background it is unknown and the text is skipped.
# The limits are low on purpose (a regression net): club colours differ from match to match.
UNREADABLE = r"""() => {
    const MIN_TEXT = 2, MIN_TIP = 3, TIPS = 500;
    const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), memo = {}, bgs = new Map();
    const rgba = c => { if (memo[c]) return memo[c]; cv.clearRect(0, 0, 1, 1); cv.fillStyle = c; cv.fillRect(0, 0, 1, 1);
        const d = cv.getImageData(0, 0, 1, 1).data; return memo[c] = [d[0], d[1], d[2], d[3] / 255]; };
    const over = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
    const lum = c => { const f = c.slice(0, 3).map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; };
    const painted = (e, w) => { const s = getComputedStyle(e, w); return s.content !== 'none' && s.content !== 'normal' && (s.backgroundImage !== 'none' || rgba(s.backgroundColor)[3] > 0); };
    const ground = e => {           // null = unknown
        if (!e) return [255, 255, 255, 1];
        if (bgs.has(e)) return bgs.get(e);
        const s = getComputedStyle(e), c = rgba(s.backgroundColor); let b;
        if (s.backgroundImage !== 'none' || painted(e, '::before') || painted(e, '::after')) b = null;
        else if (c[3] >= .99) b = c;
        else { b = ground(e.parentElement); if (b && c[3] > 0) b = over(c, b); }
        bgs.set(e, b); return b; };
    const contrast = e => { const b = ground(e); if (!b) return 99; const x = lum(over(rgba(getComputedStyle(e).color), b)), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
    const texts = root => { const o = [], w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); while (w.nextNode()) {
        const t = w.currentNode.nodeValue.trim().replace(/\s+/g, ' '), p = w.currentNode.parentElement;
        if (/[\p{L}\p{N}]/u.test(t) && p && !p.closest('svg, script, style, noscript, option, textarea, [hidden], [aria-hidden=true]')) o.push([p, t]); } return o; };
    const clipped = e => {          // inside a box that hides its overflow and has no width left
        for (let p = e, i = 0; p && i < 4; p = p.parentElement, i++) { const b = p.getBoundingClientRect(); if (b.width < 4 && b.height > 6 && /hidden|clip/.test(getComputedStyle(p).overflowX)) return true; }
        return false; };
    const name = e => { const p = e.parentElement, n = x => x.tagName.toLowerCase() + (typeof x.className === 'string' && x.className.trim() ? '.' + x.className.trim().split(/\s+/).join('.') : ''); return (p ? n(p) + ' > ' : '') + n(e); };
    const out = new Map(), add = (kind, e, t, q) => { const k = kind + ' ' + name(e); if (!out.has(k)) out.set(k, `${kind}: "${t.slice(0, 40)}" (${name(e)}${q ? ', contrast ' + q.toFixed(2) : ''})`); };
    const tip = document.getElementById('tooltip');
    for (const [e, t] of texts(document.body)) {
        if (tip && tip.contains(e)) continue;
        const r = e.getClientRects()[0], s = getComputedStyle(e);
        if (!r || s.visibility !== 'visible' || +s.opacity < .1) continue;
        if (r.height > 6 && t.length > 1 && (r.width < 4 || clipped(e))) { add('text squeezed to no width', e, t); continue; }
        if (r.width < 4) continue;
        const q = contrast(e); if (q < MIN_TEXT) add('text that cannot be read', e, t, q);
    }
    if (tip) {                      // open the shared tooltip over an even sample of the marks
        let els = [...document.querySelectorAll('[data-info], [data-tip], svg circle, svg path, svg g')].filter(e => e.getClientRects().length);
        const step = Math.max(1, els.length / TIPS);
        for (let i = 0; i < els.length; i += step) {
            const e = els[Math.floor(i)], r = e.getBoundingClientRect(), o = { bubbles: true, clientX: r.x + r.width / 2, clientY: r.y + r.height / 2 };
            tip.textContent = ''; tip.style.opacity = '0';
            for (const k of ['pointerover', 'pointerenter', 'pointermove']) e.dispatchEvent(new PointerEvent(k, o));
            for (const k of ['mouseover', 'mouseenter', 'mousemove']) e.dispatchEvent(new MouseEvent(k, o));
            if (tip.style.opacity !== '1') continue;
            for (const [x, t] of texts(tip)) { bgs.delete(x); const q = contrast(x); if (q < MIN_TIP) add('tooltip that cannot be read', x, t, q); }
        }
        tip.style.opacity = '0';
    }
    return [...out.values()].slice(0, 4); }"""


class Checker:
    def __init__(self, browser):
        self.browser = browser
        self.host = urlparse(BASE).netloc

    def open(self, url, kind, phone=False, style=None):
        """Load url; return a list of problems (empty = fine) and the page (left open for the caller)."""
        ctx = self.browser.new_context(viewport={"width": 375, "height": 812} if phone else {"width": 1280, "height": 900},
                                       is_mobile=phone, has_touch=phone)
        if style:
            # rsoccer.js keeps the choice in two places: D is this site's own, A and C are also brand.js's
            keys = ["rsoccer-style"] + (["site-style"] if style != "d" else [])
            ctx.add_init_script("try {" + "".join(f"localStorage.setItem('{k}', '{style}');" for k in keys) + "} catch (e) {}")
        page = ctx.new_page()
        errs, bad, five = [], [], []
        page.on("pageerror", lambda e: errs.append(str(e).splitlines()[0][:160]))
        page.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and errs.append(m.text[:160]))

        def resp(r):
            if urlparse(r.url).netloc == self.host and r.status >= 400:
                (five if r.status >= 500 else bad).append(f"{r.status} {urlparse(r.url).path}")
        page.on("response", resp)
        try:
            page.goto(url, wait_until="load", timeout=60000)
            page.wait_for_function(READY[kind], timeout=25000)
        except Exception as e:      # noqa: BLE001 - any failure is a finding
            errs.append(("timed out waiting for the content" if "Timeout" in type(e).__name__ else str(e).splitlines()[0])[:160])
        if phone and not errs:
            sw, w = page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
            if sw > w + 2:
                errs.append(f"wider than a phone screen ({sw}px > {w}px)")
        problems = errs + bad + five
        return problems, page, ctx, bool(five) and not errs and not bad

    def check_lang(self, url, kind):
        """Open the page in Hebrew, switch to English the way the language button does, and list
        any Hebrew still on screen. url must carry ?lang=he."""
        problems, page, ctx, _ = self.open(url, kind)
        try:
            if not problems:
                if not page.evaluate("document.documentElement.getAttribute('data-site-lang') === 'he'"):
                    problems.append("did not open in Hebrew")
                else:
                    page.evaluate("window.RSBrand ? RSBrand.setLang('en') : document.documentElement.setAttribute('data-site-lang', 'en')")
                    page.wait_for_timeout(1500)
                    left = page.evaluate(LANG_LEFT)
                    if left:
                        problems.append("Hebrew left after switching to English: " + " | ".join(left))
        finally:
            ctx.close()
        return problems

    def check_lang_he(self, url, kind):
        """Open the page in English, switch to Hebrew, and return (problems, [count, samples]) of English left.
        The caller fails the page when the count is over EN_ALLOW."""
        problems, page, ctx, _ = self.open(url, kind)
        left = [0, []]
        try:
            if not problems:
                page.evaluate("window.RSBrand ? RSBrand.setLang('he') : document.documentElement.setAttribute('data-site-lang', 'he')")
                page.wait_for_timeout(1500)
                if page.evaluate("document.documentElement.getAttribute('data-site-lang') !== 'he'"):
                    problems.append("did not switch to Hebrew")
                else:
                    left = page.evaluate(EN_LEFT)
        finally:
            ctx.close()
        return problems, left

    def check(self, url, kind, phone=False, style=None):
        for attempt in (1, 2):
            problems, page, ctx, only5xx = self.open(url, kind, phone, style)
            try:
                if not problems:
                    if style and page.evaluate("document.documentElement.getAttribute('data-site-style')") != style:
                        problems.append(f"did not open in design {style.upper()}")
                    page.wait_for_timeout(400)         # the last charts
                    problems += page.evaluate(UNREADABLE)
            except Exception as e:      # noqa: BLE001 - any failure is a finding
                problems.append(f"readable-text check: {str(e).splitlines()[0][:140]}")
            finally:
                ctx.close()
            if not (only5xx and attempt == 1):
                return problems
            time.sleep(20)
        return problems


def main():
    report, failed, n = [], 0, 0
    en_left = []          # English labels left after switching to Hebrew, under the allowance (listed, not a failure)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        c = Checker(browser)

        def run_he(label, url, kind):
            nonlocal failed, n
            n += 1
            p, left = c.check_lang_he(url, kind)
            if not p and left[0] > EN_ALLOW:
                p = [f"{left[0]} English labels left after switching to Hebrew (allowed {EN_ALLOW}): " + " | ".join(left[1])]
            if p:
                failed += 1
                report.append(f"* **{label}** ({url})\n" + "".join(f"  * `{x}`\n" for x in p[:6]))
            elif left[0]:
                en_left.append(f"* {label}: {left[0]} · " + " | ".join(f"`{x}`" for x in left[1]) + "\n")
            print(("FAIL " if p else "ok   ") + label + ("" if p or not left[0] else f"  (English left: {left[0]})"), *p[:3],
                  sep="\n     " if p else "", file=sys.stderr)

        def run(label, url, kind, phone=False, lang=False, style=None):
            nonlocal failed, n
            n += 1
            p = c.check_lang(url, kind) if lang else c.check(url, kind, phone, style)
            if p:
                failed += 1
                report.append(f"* **{label}** ({url})\n" + "".join(f"  * `{x}`\n" for x in p[:6]))
            print(("FAIL " if p else "ok   ") + label, *p[:3], sep="\n     " if p else "", file=sys.stderr)

        run("עמוד הבית", f"{BASE}index.html?smoke={BUST}", "home")
        run("עמוד הבית (טלפון)", f"{BASE}index.html?smoke={BUST}", "home", phone=True)
        for v, he in (("standings", "טבלה"), ("matches", "משחקים"), ("players", "שחקנים"), ("standouts", "בולטים"), ("teams", "קבוצות"),
                      ("teamlab", "מעבדת קבוצות"), ("playerlab", "מעבדת שחקנים"), ("xg", "ניתוח xG"), ("data", "נתונים"), ("projection", "תחזית")):
            run(f"עמוד הבית · {he}", f"{BASE}index.html?smoke={BUST}#{v}", "x" + v)
            run(f"עמוד הבית · {he} (טלפון)", f"{BASE}index.html?smoke={BUST}#{v}", "x" + v, phone=True)
            for st in ("c", "a"):      # D is the default, so the runs above are D
                run(f"עמוד הבית · {he} (עיצוב {st.upper()})", f"{BASE}index.html?smoke={BUST}#{v}", "x" + v, style=st)
        for key in leagues():
            nm = NAMES.get(key, key)
            # the season, a team and the latest analysed match, read from the page itself
            ctx = browser.new_context()
            page = ctx.new_page()
            info = None
            try:
                page.goto(f"{BASE}{key}/index.html?smoke={BUST}", wait_until="load", timeout=60000)
                page.wait_for_function("window.LL_INDEX && window.LL_DATA && window.LL_DATA.seasons[window.LL_INDEX.defaultSeason]", timeout=30000)
                info = page.evaluate("""() => { const s = LL_INDEX.defaultSeason, D = LL_DATA.seasons[s];
                    const ms = (D.matches || []).filter(m => m.played && m.has_events);
                    const last = ms.sort((a, b) => String(a.date).localeCompare(String(b.date))).pop();
                    return { s, team: (D.standings && D.standings[0] || {}).team || (last && last.home), id: last && last.id }; }""")
            except Exception as e:  # noqa: BLE001
                failed += 1
                report.append(f"* **{nm}**: העמוד הראשי לא נטען ({str(e).splitlines()[0][:160]})\n")
            ctx.close()
            if not info:
                continue
            s = info["s"]
            for tab, he in TABS:
                run(f"{nm} · {he}", f"{BASE}{key}/index.html?smoke={BUST}#{s}/{tab}", tab)
                # every tab at phone size too: nothing may be wider than the screen
                run(f"{nm} · {he} (טלפון)", f"{BASE}{key}/index.html?smoke={BUST}#{s}/{tab}", tab, phone=True)
            if info.get("id"):
                u = f"{BASE}{key}/match.html?season={s}&id={info['id']}&smoke={BUST}"
                run(f"{nm} · עמוד משחק", u, "match")
                run(f"{nm} · עמוד משחק (טלפון)", u, "match", phone=True)
                if s in live_seasons(key):
                    run(f"{nm} · מגרש חי", u + "&view=live", "live")
                    run(f"{nm} · מגרש חי (טלפון)", u + "&view=live", "live", phone=True)
                    run(f"{nm} · מגרש חי (מעברית לאנגלית)", u + "&view=live&lang=he", "live", lang=True)
                run(f"{nm} · קישור לשיתוף משחק", f"{BASE}{key}/m/{info['id']}.html?smoke={BUST}", "match")
            if info.get("team"):
                u = f"{BASE}{key}/team.html?smoke={BUST}#{s}/{info['team']}"
                run(f"{nm} · עמוד קבוצה", u, "team")
                run(f"{nm} · עמוד קבוצה (טלפון)", u, "team", phone=True)
                run(f"{nm} · ניתוח טקטי", u + "/tactics", "tactics")
                run(f"{nm} · ניתוח טקטי (טלפון)", u + "/tactics", "tactics", phone=True)
            run(f"{nm} · השוואת קבוצות", f"{BASE}{key}/compare.html?smoke={BUST}", "compare")
            # the other designs: is everything readable there too?
            for st in ("c", "a") if key == "laliga" else ("c",):
                look = [(tab, f"{BASE}{key}/index.html?smoke={BUST}#{s}/{tab}", he) for tab, he in TABS]
                if info.get("id"):
                    u = f"{BASE}{key}/match.html?season={s}&id={info['id']}&smoke={BUST}"
                    look.append(("match", u, "עמוד משחק"))
                    if s in live_seasons(key):
                        look.append(("live", u + "&view=live", "מגרש חי"))
                if info.get("team"):
                    look.append(("team", f"{BASE}{key}/team.html?smoke={BUST}#{s}/{info['team']}", "עמוד קבוצה"))
                    look.append(("tactics", f"{BASE}{key}/team.html?smoke={BUST}#{s}/{info['team']}/tactics", "ניתוח טקטי"))
                look.append(("compare", f"{BASE}{key}/compare.html?smoke={BUST}", "השוואת קבוצות"))
                for kind, u, he in look:
                    run(f"{nm} · {he} (עיצוב {st.upper()})", u, kind, style=st)
            # language switch: opened in Hebrew, switched to English, nothing Hebrew may stay
            sw = [("standouts", f"{BASE}{key}/index.html?lang=he&smoke={BUST}#{s}/standouts", "בולטים"),
                  ("playerlab", f"{BASE}{key}/index.html?lang=he&smoke={BUST}#{s}/playerlab", "Player Lab"),
                  ("compare", f"{BASE}{key}/compare.html?lang=he&smoke={BUST}", "השוואת קבוצות")]
            if info.get("id"):
                sw.append(("match", f"{BASE}{key}/match.html?season={s}&id={info['id']}&lang=he&smoke={BUST}", "עמוד משחק"))
            if info.get("team"):
                sw.append(("team", f"{BASE}{key}/team.html?lang=he&smoke={BUST}#{s}/{info['team']}", "עמוד קבוצה"))
                sw.append(("tactics", f"{BASE}{key}/team.html?lang=he&smoke={BUST}#{s}/{info['team']}/tactics", "ניתוח טקטי"))
            for kind, u, he in sw:
                run(f"{nm} · {he} (מעברית לאנגלית)", u, kind, lang=True)
                # the other way: opened in English, switched to Hebrew: English left over the allowance fails
                run_he(f"{nm} · {he} (מאנגלית לעברית)", u.replace("lang=he&", "lang=en&"), kind)
        browser.close()

    stamp = time.strftime("%Y-%m-%d %H:%M", time.gmtime())
    if failed:
        print(f"## בדיקת האתר: {failed} מתוך {n} עמודים נכשלו\n")
        print(f"עמוד נכשל כשיש בו שגיאת JavaScript, קובץ של האתר שלא נטען, תוכן שלא הופיע, (בטלפון) רוחב גדול מהמסך, טקסט או חלונית שאי אפשר לקרוא (צבע קרוב מדי לרקע, או רוחב אפס), עברית שנשארה אחרי מעבר לאנגלית, או יותר מ־{EN_ALLOW} תוויות באנגלית שנשארו אחרי מעבר לעברית.\n")
        print("".join(report))
    else:
        print(f"## בדיקת האתר: כל {n} העמודים תקינים\n")
    if en_left:
        print("\n### לידיעה בלבד: אנגלית שנשארה אחרי מעבר לעברית\n")
        print(f"עד {EN_ALLOW} בעמוד לא נחשב לכישלון; יותר מזה נכשל.\n")
        print("".join(en_left))
    print(f"_נבדק {stamp} UTC מול {BASE}_")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
