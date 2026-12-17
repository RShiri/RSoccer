#!/usr/bin/env python3
"""Which English text on the pages has no Hebrew? Hebrew mode (brand.js, ?lang=he) translates a text node when
its element (or an ancestor) carries data-he / data-he-html, or when the trimmed text is a key of the page's
RS_I18N dictionary (<key>/portfolio-content.js, La Liga's dictionary filling the gaps). This reads the
generated pages of each competition and lists the texts neither covers.

    py tools/i18n_check.py            # every live competition
    py tools/i18n_check.py laliga

make_pages.py runs it after writing the pages and prints the count (and the first few texts) per competition.
Text drawn by the scripts (app.js and the rest) is not seen here: only the static HTML of the pages.
"""
import glob
import json
import os
import re
import subprocess
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ("index.html", "match.html", "team.html", "compare.html")
SKIP_TAGS = {"script", "style", "noscript", "svg", "title"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


def dictionary(key):
    """RS_I18N of <key>/portfolio-content.js as the page sees it (run in node, so the La Liga fallback is in)."""
    js = ("global.window={};require(process.argv[1]);"
          "process.stdout.write(JSON.stringify(Object.keys(window.RS_I18N||{})))")
    out = subprocess.run(["node", "-e", js, os.path.join(ROOT, key, "portfolio-content.js")],
                         capture_output=True, text=True, encoding="utf-8")
    return set(json.loads(out.stdout or "[]"))


def wordy(t):
    """English worth translating: a real word of three letters or more (not a name-like acronym such as xG, PPDA)."""
    if re.fullmatch(r"\W*[\w-]+\.(sqlite|csv|json|zip)", t):     # a file name ("⬇ laliga.sqlite")
        return False
    return bool(re.search(r"[a-z]{3,}", t)) and not re.fullmatch(r"[\W\d_]*", t)


# brand.js matches these elements on their whole normalised text first (paragraphs split by inline markup)
WHOLE_TAGS = {"p", "li", "dd", "dt", "td", "th", "h1", "h2", "h3", "h4", "h5", "label", "figcaption", "small"}
WHOLE_CLS = {"chart-tip", "sub", "lead", "note", "caption", "hint", "desc"}
NO_FLATTEN = {"input", "select", "textarea", "button", "img", "svg", "canvas", "video", "iframe", "datalist"}


class El:
    def __init__(self, tag, attrs, parent):
        self.tag, self.a, self.parent, self.kids = tag, dict(attrs), parent, []


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = El("#root", [], None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        el = El(tag, attrs, self.cur)
        self.cur.kids.append(el)
        if tag not in VOID:
            self.cur = el

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:      # tolerate unclosed tags
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.kids.append(data)


def text_of(el):
    return "".join(k if isinstance(k, str) else text_of(k) for k in el.kids)


def has_blocker(el):
    for k in el.kids:
        if isinstance(k, El) and (k.tag in NO_FLATTEN or "id" in k.a or has_blocker(k)):
            return True
    return False


def texts(root, keys):
    """English text nodes Hebrew mode would leave in English."""
    out = []

    def walk(el, covered):
        if el.tag in SKIP_TAGS:
            return
        a = el.a
        cls = set((a.get("class") or "").split())
        # the competition's logo ("La<span>Liga</span>") stays as it is in both languages
        covered = covered or "data-he" in a or "data-he-html" in a or a.get("lang") == "he" or "rs-bar" in cls or "title" in cls
        if not covered and (el.tag in WHOLE_TAGS or cls & WHOLE_CLS) and any(isinstance(k, El) for k in el.kids) \
                and not has_blocker(el) and re.sub(r"\s+", " ", text_of(el)).strip() in keys:
            covered = True
        for k in el.kids:
            if isinstance(k, El):
                walk(k, covered)
            elif not covered:
                t = k.strip()
                if t and wordy(t) and t not in keys:
                    out.append(t)

    walk(root, False)
    return out


def missing(key):
    keys = dictionary(key)
    out = []
    for page in PAGES:
        p = os.path.join(ROOT, key, page)
        if not os.path.exists(p):
            continue
        tree = Tree()
        with open(p, encoding="utf-8") as fh:
            tree.feed(fh.read())
        out += [(page, re.sub(r"\s+", " ", x)) for x in texts(tree.root, keys)]
    seen, uniq = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            uniq.append(x)
    return uniq


def live():
    keys = []
    for p in sorted(glob.glob(os.path.join(ROOT, "leagues", "*", "league.json"))):
        with open(p, encoding="utf-8") as fh:
            lg = json.load(fh)
        if lg.get("status") == "live" and os.path.isdir(os.path.join(ROOT, lg["key"])):
            keys.append(lg["key"])
    return keys


def report(keys, show=5):
    total = 0
    for k in keys:
        m = missing(k)
        total += len(m)
        if m:
            print(f"  {k} Hebrew: {len(m)} text(s) on the pages have no translation (tools/i18n_check.py {k}):")
            for page, t in m[:show]:
                print(f"    {page}: {t[:110]}")
        else:
            print(f"  {k} Hebrew: every page text has a translation")
    return total


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(1 if report(sys.argv[1:] or live(), show=1000) else 0)
