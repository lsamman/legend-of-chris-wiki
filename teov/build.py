#!/usr/bin/env python3
"""Generator for The Epic of Vinny Wiki.

A spin-off wiki that lives inside the Legend Of Chris site, in site/epic-of-vinny/.
Reads teov/content/*.json and writes the site, with its own look. Run directly, or through
python3 build/build.py, which runs it last.
"""
import glob
import hashlib
import html
import json
import os
import random
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "teov")
CONTENT = os.path.join(SRC, "content")
ASSETS = os.path.join(SRC, "assets")
OUT = os.path.join(ROOT, "site", "epic-of-vinny")
LOC_MAP_IMAGES = os.path.join(ROOT, "content", "maps")

SITE_NAME = "The Epic of Vinny Wiki"
RESERVED = {"index", "all-pages", "timeline", "random", "read"}
CATEGORIES = [
    ("chapters", "Chapters", "The story so far: a prologue and seven chapters, the last unfinished."),
    ("characters", "Characters", "A Burger King cashier, a pirate captain, an AI king, a Bagel Man and the United Homies of America."),
    ("locations", "Locations", "Garth, the backrooms, a castle of AI, a Dunkin in Wyoming, Buc-ee's HQ and a Louisiana made of data centers."),
    ("factions", "Factions", "Crews, alliances, cults, homies and the banished AI."),
    ("items", "Items", "Double Whoppers, a fork, a knife, a cape, a Ford-F150 and a ship built from data centers."),
    ("concepts", "Concepts & Lore", "Prophecies, Vellatosis, Aesopian, Freedom and the advanced technique of lying."),
    ("events", "Events", "Everything that happens, in order."),
]
CAT_GLYPH = {"chapters": "§", "characters": "☻", "locations": "⌖", "factions": "⚑", "items": "◆", "concepts": "✦", "events": "✸"}
# Vinny's route through the story, for the main page: (article, label, chapter)
ROUTE = [("burger-king-boston", "Burger King, Boston", "chapter-1"), ("backrooms", "The Backrooms", "chapter-1"), ("ss-vessel", "The S.S. Vessel", "chapter-2"),
         ("little-saint-james-sea", "Little Saint James Sea", "chapter-2"), ("ai-shadow-realm", "AI Shadow Realm", "chapter-2"), ("wyoming", "A mountain in Wyoming", "chapter-3"),
         ("dunkin-wyoming", "The Dunkin", "chapter-3"), ("austin-texas", "Austin, Texas", "chapter-3"), ("freedom-road-trip", "Route 66", "chapter-3"),
         ("louisiana", "Louisiana", "chapter-3"), ("burger-king-boston", "Back at the register", "chapter-4"),
         ("double-whopper-chopper", "The Double Whopper Chopper", "chapter-4"), ("trenton", "Trenton, the Jersey System", "chapter-4"),
         ("chapter-5-season-1-fortnite-map", "The Chapter 5 Season 1 Fortnite Map", "chapter-6"), ("drunken-clam-bar", "The Drunken Clam Bar", "chapter-6"),
         ("vvss-5000", "The VVSS-5000", "chapter-6"), ("planet-mall", "Planet Mall", "chapter-6"), ("evil-base", "The E.V.I.L. Base", "chapter-6"),
         ("prudential-center", "The Prudential Center, Planet Newark", "chapter-6"), ("new-york-city-garth", "New York City, Garth", "chapter-7"),
         ("israel", "Israel", "chapter-7")]
PARTY = [("vinny", "Hero"), ("flowery", "Party member"), ("aesop-rock", "Party member"), ("man-ray", "Party member"), ("verity", "Joining"),
         ("mf-doom", "Current boss"), ("claude", "Past boss"), ("ton-618", "Final boss")]
CAT_NAME = {c[0]: c[1] for c in CATEGORIES}
_img = os.path.join(ROOT, "content", "images.json")     # the pictures the Legend Of Chris wiki shows for the same articles
PICTURES = json.load(open(_img, encoding="utf-8")) if os.path.exists(_img) else {}
LINK_RE = re.compile(r"\[\[([^\]|]+?)(?:\|([^\]]+?))?\]\]")


# ----------------------------------------------------------------- load
def load_loc():
    """Slug -> title for every Legend Of Chris article (the crossover links must point at real pages)."""
    out = {}
    for path in glob.glob(os.path.join(ROOT, "content", "entries", "*.json")):
        with open(path, encoding="utf-8") as f:
            for e in json.load(f):
                if e.get("slug"):
                    out[e["slug"]] = e["title"]
    return out


def load_entries():
    entries = {}
    for path in sorted(glob.glob(os.path.join(CONTENT, "*.json"))):
        if os.path.basename(path) in ("maps.json", "story.json"):      # the list of maps, not articles
            continue
        with open(path, encoding="utf-8") as f:
            for e in json.load(f):
                if e["slug"] in entries:
                    raise SystemExit(f"teov: duplicate slug {e['slug']}")
                entries[e["slug"]] = e
    return entries


def version(files):
    h = hashlib.sha1()
    for path in sorted(f for f in files if os.path.isfile(f)):
        h.update(os.path.relpath(path, ROOT).encode())
        with open(path, "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:10]


# ----------------------------------------------------------------- markup
class Renderer:
    def __init__(self, entries, loc):
        self.entries, self.loc = entries, loc
        self.backlinks = {s: set() for s in entries}
        self.current = None
        self.errors = []

    def title_of(self, slug):
        return self.entries[slug]["title"]

    def inline(self, text):
        text = html.escape(str(text), quote=False)

        def link(m):
            target = m.group(1).strip()
            if target.startswith("loc:"):      # a page of the Legend Of Chris wiki
                slug = target[4:].lower()
                if slug not in self.loc:
                    self.errors.append(f"{self.current}: [[{target}]] is not a Legend Of Chris article")
                    return m.group(0)
                return f'<a class="loc-link" href="../{slug}.html">{m.group(2) or html.escape(self.loc[slug])}</a>'
            slug = target.lower()
            if slug not in self.entries:
                self.errors.append(f"{self.current}: [[{target}]] is not an article")
                return m.group(0)
            if self.current and slug != self.current:
                self.backlinks[slug].add(self.current)
            return f'<a href="{slug}.html">{m.group(2) or html.escape(self.title_of(slug))}</a>'

        text = LINK_RE.sub(link, text)
        text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
        text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
        return text

    def rich(self, text):
        """Paragraphs, plus bulleted lists written as lines starting with "- "."""
        out = []
        for p in str(text).split("\n\n"):
            lines = [l for l in p.strip().split("\n") if l.strip()]
            if lines and all(l.lstrip().startswith("- ") for l in lines):
                out.append("<ul>" + "".join(f"<li>{self.inline(l.lstrip()[2:])}</li>" for l in lines) + "</ul>")
            elif lines:
                out.append(f"<p>{self.inline(p.strip())}</p>")
        return "\n".join(out)

    def block(self, text):
        return "\n".join(f"<p>{self.inline(p.strip())}</p>" for p in str(text).split("\n\n") if p.strip())


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


TITLES = {}   # slug -> title, so summaries show "Boston", not "boston"


def plain(text, n=160):
    t = LINK_RE.sub(lambda m: m.group(2) or TITLES.get(m.group(1).strip().lower(), m.group(1)), str(text))
    t = re.sub(r"[*>#]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t if len(t) <= n else t[: n - 1].rsplit(" ", 1)[0] + "…"


# ----------------------------------------------------------------- layout
# The logo is a animated star, if teov/assets/logo.gif exists; otherwise a plain grey V.
if os.path.exists(os.path.join(ASSETS, "logo.gif")):
    LOGO = '<img class="logo-img" src="assets/logo.gif" alt="" width="30" height="30">'
else:
    LOGO = ('<svg class="logo" viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="9" fill="#55555e"/>'
            '<path d="M7 9h8l5 15 5-15h8L24 33h-8z" fill="#ffd26a"/></svg>')


def nav_html(entries, active=None):
    cats = "".join(f'<li><a href="category-{c}.html"{" aria-current=page" if active == c else ""}><span class="glyph" aria-hidden="true">{CAT_GLYPH[c]}</span>{n}</a></li>'
                   for c, n, _ in CATEGORIES)
    chapters = "".join(f'<li><a href="{s}.html"{" aria-current=page" if active == s else ""}>{html.escape(entries[s]["title"])}</a></li>'
                       for s in entries if entries[s]["category"] == "chapters")
    cur = lambda k: " aria-current=page" if active == k else ""
    return f"""
<nav class="side" aria-label="Wiki navigation">
  <div class="box">
    <div class="box-head">Menu</div>
    <ul>
      <li><a href="index.html"{cur("index")}>Main Page</a></li>
      <li><a href="read.html"{cur("read")}>Read the story</a></li>
      <li><a href="timeline.html"{cur("timeline")}>Timeline</a></li>
      <li><a href="all-pages.html"{cur("all-pages")}>All pages (A–Z)</a></li>
      <li><a href="random.html" class="random-link">Random page</a></li>
    </ul>
  </div>
  <div class="box"><div class="box-head">Categories</div><ul>{cats}</ul></div>
  <div class="box"><div class="box-head">The story</div><ul class="chaps">{chapters}</ul></div>
  <a class="back-box" href="../index.html"><b>← The Legend Of Chris Wiki</b><span>The multiverse this story is set in</span></a>
</nav>"""


def page(entries, title, body, *, active=None, description="", head_extra="", scripts="", ver="", body_class=""):
    doc_title = SITE_NAME if title is None else f"{title} | {SITE_NAME}"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(doc_title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="icon" type="image/png" href="assets/favicon.png">
<script>try{{var t=localStorage.getItem('teov-theme');if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Comic+Neue:ital,wght@0,400;0,700;1,400;1,700&display=swap">
<link rel="stylesheet" href="assets/style.css?v={ver}">
{head_extra}</head>
<body class="{body_class}">
<a class="skip" href="#main">Skip to the article</a>
<header class="top">
  <div class="top-in">
    <a class="brand" href="index.html">{LOGO}<span>The Epic of Vinny <b>Wiki</b></span></a>
    <form class="search" action="all-pages.html" role="search" onsubmit="return false">
      <input id="q" type="search" placeholder="Search the story…  ( / )" autocomplete="off" aria-label="Search the wiki">
      <ul id="results" role="listbox" hidden></ul>
    </form>
    <a class="loc-btn" href="../index.html" title="Back to The Legend Of Chris Wiki"><span aria-hidden="true">←</span> <span class="loc-btn-text">Legend Of Chris</span></a>
    <button class="theme-btn" type="button" aria-label="Toggle light and dark" title="Toggle light and dark">◐</button>
    <button class="menu-btn" type="button" aria-label="Open navigation" aria-expanded="false">☰</button>
  </div>
  <div class="progress" aria-hidden="true"><i></i></div>
</header>
<div class="shell">
  {nav_html(entries, active)}
  <main class="sheet" id="main">
    {body}
    <footer class="foot"><span class="foot-star" aria-hidden="true">✦</span> The Epic of Vinny Wiki: a fan wiki for <i>The Epic of Vinny</i>, a spin-off set in the <a href="../index.html">Legend Of Chris</a> multiverse. The story is unfinished. You are filled with DETERMINATION.</footer>
  </main>
</div>
<script src="assets/search-index.js?v={ver}"></script>
<script src="assets/wiki.js?v={ver}"></script>
{scripts}</body>
</html>
"""


# ----------------------------------------------------------------- pages
def chips(items):
    return '<ul class="chips">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def render_article(e, R, entries, loc, maps, ver):
    slug, cat = e["slug"], e["category"]
    R.current = slug
    parts = []
    if cat == "chapters":
        order = [c for c in entries if entries[c]["category"] == "chapters"]
        parts.append('<nav class="stepper" aria-label="Chapters">' + "".join(
            f'<a href="{c}.html"{" aria-current=page" if c == slug else ""}>{html.escape(entries[c]["title"].split(":")[0].replace("Chapter ", "Ch. "))}</a>' for c in order) + "</nav>")
    parts.append(f'<h1 class="title">{html.escape(e["title"])}</h1>')
    crumbs = f'<a class="badge cat-{cat}" href="category-{cat}.html"><span aria-hidden="true">{CAT_GLYPH[cat]}</span> {CAT_NAME[cat]}</a>'
    sub = e.get("subtitle")
    parts.append(f'<p class="crumbs">{crumbs}' + (f' <span class="subtitle">{R.inline(sub)}</span>' if sub else "") + "</p>")

    info = e.get("infobox") or {}
    img = e.get("image")
    photo = None if img else (PICTURES.get(slug) or [None])[0]
    if info or img or photo:
        rows = "".join(f"<tr><th>{R.inline(k)}</th><td>{R.inline(v)}</td></tr>" for k, v in info.items())
        fig = ""
        if img:
            fig = (f'<figure class="ib-img"><a href="assets/{img["file"]}" target="_blank" rel="noopener">'
                   f'<img src="assets/{img["file"]}?v={ver}" alt="{html.escape(img["alt"])}" loading="lazy"></a>'
                   f'<figcaption>{R.inline(img.get("caption", ""))}</figcaption></figure>')
        elif photo and not photo.get("source"):   # the owner's own picture: no link, no credit line
            fig = (f'<figure class="ib-img photo"><img src="../assets/img/{photo["src"]}" alt="{html.escape(photo["caption"])}" loading="lazy">'
                   f'<figcaption>{html.escape(photo["caption"])}</figcaption></figure>')
        elif photo:
            fig = (f'<figure class="ib-img photo"><a href="{html.escape(photo["source"])}" target="_blank" rel="noopener">'
                   f'<img src="../assets/img/{photo["src"]}" alt="{html.escape(photo["caption"])}" loading="lazy"></a>'
                   f'<figcaption>{html.escape(photo["caption"])}<span class="credit">Photo: {html.escape(photo["artist"][:60])} · {html.escape(photo["license"])} · '
                   f'<a href="{html.escape(photo["source"])}" target="_blank" rel="noopener">{html.escape(photo.get("site", "Wikimedia Commons"))}</a></span></figcaption></figure>')
        parts.append(f'<aside class="infobox cat-{cat}"><div class="ib-title"><span class="ib-glyph" aria-hidden="true">{CAT_GLYPH[cat]}</span>{html.escape(e["title"])}</div>{fig}<table>{rows}</table>'
                     f'<div class="ib-cat">{CAT_NAME[cat]}</div></aside>')

    q = e.get("quote")
    if q:
        parts.append(f'<figure class="textbox"><blockquote>{R.inline(q["text"])}</blockquote>'
                     + (f'<figcaption>— {R.inline(q["by"])}</figcaption>' if q.get("by") else "") + "</figure>")

    parts.append(f'<div class="lead">{R.block(e["lead"])}</div>')
    if cat == "chapters":
        parts.append(f'<p class="read-cta"><a class="btn primary" href="read.html#{slug}">Read this chapter →</a></p>')

    secs = e.get("sections") or []
    if len(secs) >= 3:
        toc = "".join(f'<li><a href="#{slugify(s["heading"])}">{html.escape(s["heading"])}</a></li>' for s in secs)
        parts.append(f'<nav class="toc" aria-label="Contents"><div class="toc-head">Contents</div><ol>{toc}</ol></nav>')
    for s in secs:
        parts.append(f'<section><h2 id="{slugify(s["heading"])}">{html.escape(s["heading"])}</h2>{R.rich(s["body"])}</section>')
    if e.get("trivia"):
        parts.append('<section><h2 id="trivia">Trivia</h2><ul>' + "".join(f"<li>{R.inline(t)}</li>" for t in e["trivia"]) + "</ul></section>")

    if cat == "chapters":
        order = [s for s in entries if entries[s]["category"] == "chapters"]
        i = order.index(slug)
        prev_, next_ = (order[i - 1] if i else None), (order[i + 1] if i + 1 < len(order) else None)
        parts.append('<div class="chapnav">'
                     + (f'<a href="{prev_}.html">← {html.escape(entries[prev_]["title"])}</a>' if prev_ else "<span></span>")
                     + (f'<a href="{next_}.html">{html.escape(entries[next_]["title"])} →</a>' if next_ else "<span>Next chapter: not yet written</span>")
                     + "</div>")

    for m in maps:
        if slug in m["places"]:
            parts.append(f'<p class="on-map">On the map: <a href="{m["href"]}">{html.escape(m["title"])}</a> →</p>')

    if e.get("loc"):
        items = ""
        for c in e["loc"]:
            if c["slug"] not in loc:
                R.errors.append(f"{slug}: loc crossover {c['slug']!r} is not a Legend Of Chris article")
                continue
            items += f'<li><a class="loc-link" href="../{c["slug"]}.html">{html.escape(loc[c["slug"]])}</a>: {R.inline(c["note"])}</li>'
        parts.append(f'<aside class="crossover"><h2 id="in-the-legend-of-chris">In The Legend Of Chris</h2><ul>{items}</ul></aside>')

    apps = [a for a in (e.get("appearances") or []) if a in entries]
    if apps and cat != "chapters":
        for a in apps:
            R.backlinks[a].add(slug)
        parts.append('<section class="meta"><h2 id="appearances">Appearances</h2>'
                     + chips(f'<a href="{a}.html">{html.escape(entries[a]["title"])}</a>' for a in apps) + "</section>")
    rel = [r for r in (e.get("related") or []) if r in entries and r != slug]
    if rel:
        for r in rel:
            R.backlinks[r].add(slug)
        parts.append('<section class="meta"><h2 id="see-also">See also</h2>'
                     + chips(f'<a href="{r}.html">{html.escape(entries[r]["title"])}</a>' for r in rel) + "</section>")
    parts.append("<!--BACKLINKS-->")
    parts.append(f'<div class="catbar">Category: <a href="category-{cat}.html">{CAT_NAME[cat]}</a></div>')
    R.current = None
    return "\n".join(parts)


def card(e, tag=""):
    ph = PICTURES.get(e["slug"])
    pic = f'<img class="card-img" src="../assets/img/t/{os.path.splitext(ph[0]["src"])[0]}.jpg" alt="" loading="lazy" width="56" height="56">' if ph else ""
    return (f'<a class="card cat-{e["category"]}" href="{e["slug"]}.html">{pic}<span class="card-top"><span class="card-glyph" aria-hidden="true">{CAT_GLYPH[e["category"]]}</span>'
            f'<span class="card-tag">{html.escape(tag or CAT_NAME[e["category"]])}</span></span>'
            f'<b>{html.escape(e["title"])}</b><span class="card-sub">{html.escape(plain(e.get("subtitle") or e["lead"], 110))}</span></a>')


def render_index(entries, R, story, ver):
    counts = {c: sum(1 for e in entries.values() if e["category"] == c) for c, _, _ in CATEGORIES}
    R.current = "index"
    trivia = [(s, t) for s, e in entries.items() for t in e.get("trivia", [])]
    random.Random(95).shuffle(trivia)
    dyk = "".join(f"<li><a class='dyk-src' href='{s}.html'><b>{html.escape(entries[s]['title'])}</b></a>: {R.inline(t)}</li>" for s, t in trivia[:5])
    portals = "".join(f'<a class="portal cat-{c}" href="category-{c}.html"><span class="portal-n">{counts[c]}</span>'
                      f'<span class="portal-name"><span aria-hidden="true">{CAT_GLYPH[c]}</span> {n}</span><span class="portal-d">{d}</span></a>' for c, n, d in CATEGORIES)
    chap_slugs = [s for s in entries if entries[s]["category"] == "chapters"]
    chapters = "".join(f'<li><a href="{s}.html"><b>{html.escape(entries[s]["title"])}</b><span>{html.escape(entries[s]["subtitle"])}</span></a></li>' for s in chap_slugs)
    latest = entries[chap_slugs[-1]]
    words = sum(len(b.get("text", "").split()) for c in story["chapters"] for b in c["blocks"] if b["k"] != "box")
    route = ""
    for slug, label, ch in ROUTE:
        for x in (slug, ch):
            if x not in entries:
                raise SystemExit(f"teov: ROUTE: {x!r} is not an article")
        route += (f'<li><a href="{slug}.html"><span class="route-dot" aria-hidden="true"></span><b>{html.escape(label)}</b>'
                  f'<span>{html.escape(entries[ch]["title"].split(":")[0])}</span></a></li>')
    party = "".join(card(entries[s], tag) for s, tag in PARTY)
    vinny = entries["vinny"]
    feat = R.block(vinny["lead"])
    R.current = None
    body = f"""
<section class="hero">
  <div class="hero-mark">{LOGO}</div>
  <p class="hero-kicker">A spin-off of The Legend Of Chris</p>
  <h1 class="hero-title">The Epic of Vinny</h1>
  <p class="hero-meta">Planet <a href="garth.html">Garth</a> · <a href="kanye-system.html">The Kanye System</a> · <a href="jersey-system.html">The Jersey System</a> · 1995 to 1996</p>
  <p class="hero-btns"><a class="btn primary" href="read.html">Read the story</a> <a class="btn" href="chapter-1.html">Chapter 1</a> <a class="btn" href="timeline.html">Timeline</a> <a class="btn gold" href="../index.html">← Legend Of Chris Wiki</a></p>
</section>
<section class="save" aria-label="Where the story stands">
  <div class="save-row"><b>VINNY</b><span>LV {len(chap_slugs) - 1}</span><span>November 28th, 1995</span></div>
  <div class="save-place">Israel, Garth · {html.escape(latest["title"])}</div>
  <p class="save-flavor">* Garth is back in the Kanye System. MF DOOM got away, and the Vigorous IV have found a fifth member in Israel. You are filled with DETERMINATION.</p>
  <div class="save-btns"><a href="read.html#{latest["slug"]}"><span aria-hidden="true">♥</span> Continue</a><a href="read.html"><span aria-hidden="true">♥</span> Start from the prologue</a></div>
</section>
<p class="drop">Welcome to <b>{SITE_NAME}</b>, the free encyclopedia about <i>The Epic of Vinny</i>: the story of Vinny B. James, a Boston Burger King cashier who walks into a freezer on the Fourth of July and, four months later, has ended the Age of Claude. <b>The story is still being written.</b></p>
<div class="stats">
  <div class="stat"><b>{len(entries)}</b><span>articles</span></div>
  <div class="stat"><b>{len(chap_slugs)}</b><span>chapters, counting the prologue</span></div>
  <div class="stat"><b>{words:,}</b><span>words of story so far</span></div>
  <div class="stat wide"><b>98.578462849224%</b><span>of the time, someone in the Kanye System orders a Double Whopper with Cheese</span></div>
</div>
<h2 class="home-h">The weird route</h2>
<p class="muted home-note">Where Vinny has been, in order. July 4th to November 28th, 1995. The Jersey System, Planet Mall and Israel are off the map of Garth, so they are stops here only.</p>
<ol class="route">{route}</ol>
<h2 class="home-h">The party</h2>
<div class="cards">{party}</div>
<div class="home-grid">
  <section class="home-box">
    <h2>Featured article</h2>
    <a class="feat-title" href="vinny.html">{html.escape(vinny["title"])}</a>
    {feat}
    <p><a href="vinny.html">Read more →</a></p>
  </section>
  <section class="home-box">
    <h2>Did you know…</h2>
    <ul class="dyk">{dyk}</ul>
  </section>
</div>
<h2 class="home-h">Browse the story</h2>
<div class="portals">{portals}</div>
<h2 class="home-h">The chapters</h2>
<ol class="canon">{chapters}</ol>
<h2 class="home-h">Part of the multiverse</h2>
<div class="crossover wide">
  <p>This story is set on <a href="garth.html">Garth</a>, a planet in the Kanye System, in the same multiverse as <i>The Legend Of Chris</i>. Elements cross over: <a class="loc-link" href="../kanye-system.html">The Kanye System</a>, <a class="loc-link" href="../ton-618.html">TON 618</a> (the story says it is the same one), <a class="loc-link" href="../shadow-realm.html">the Shadow Realm</a>, <a class="loc-link" href="../dunder-mifflin.html">the Dunder Mifflin Galaxy</a>, <a class="loc-link" href="../iphone-3g.html">the iPhone 3G</a>, <a class="loc-link" href="../kanye-west.html">Kanye West</a> and <a class="loc-link" href="../chatgpt.html">ChatGPT</a>.</p>
  <p><a class="btn gold" href="../index.html">← The Legend Of Chris Wiki</a> <a class="btn" href="../timeline.html">Legend Of Chris timeline</a> <a class="btn" href="../maps.html#map-garth">Map of Garth</a></p>
</div>
"""
    return page(entries, None, body, active="index", description="A fan wiki for The Epic of Vinny, a spin-off set in the Legend Of Chris multiverse.", ver=ver, body_class="home")


def render_category(entries, cat, name, desc, ver):
    order = (lambda e: list(entries).index(e["slug"])) if cat == "chapters" else \
            (lambda e: e.get("timeline", {}).get("order", 999)) if cat == "events" else (lambda e: e["title"].lower().lstrip("\"“[ "))
    items = sorted((e for e in entries.values() if e["category"] == cat), key=order)
    def tag(e):
        if cat == "chapters":
            return plain(e["infobox"].get("In-story date", ""), 34)
        if cat == "events" and e.get("timeline"):          # events are listed in the order they happen, with their dates
            return plain(e["timeline"]["when"].replace("Before the story: ", "").split(" (")[0], 34)
        first = next((a for a in e.get("appearances", []) if a in entries), None)
        return ("First seen: " + entries[first]["title"].split(":")[0].replace("Chapter ?", "Prologue")) if first else ""
    cards = "".join(card(e, tag(e)) for e in items)
    body = (f'<h1 class="title"><span class="title-glyph" aria-hidden="true">{CAT_GLYPH[cat]}</span> {name}</h1><p class="crumbs">{html.escape(desc)} · {len(items)} pages</p>'
            f'<input class="filter" type="search" placeholder="Filter this category…" aria-label="Filter this category">'
            f'<div class="cards catlist">{cards}</div><p class="muted none-found" hidden>Nothing matches. Not even a Double Whopper with Cheese.</p>')
    return page(entries, f"Category: {name}", body, active=cat, description=desc, ver=ver)


def render_all(entries, ver):
    groups = {}
    for e in entries.values():
        k = re.sub(r"^[^A-Za-z0-9]+", "", e["title"])[:1].upper() or "#"
        groups.setdefault("#" if k.isdigit() else k, []).append(e)
    keys = sorted(groups, key=lambda k: (k != "#", k))
    jump = "".join(f'<a href="#l-{k}">{k}</a>' for k in keys)
    blocks = "".join(f'<h2 id="l-{k}">{k}</h2><ul class="az">' + "".join(
        f'<li><a href="{e["slug"]}.html">{html.escape(e["title"])}</a> <small>{CAT_NAME[e["category"]]}</small></li>'
        for e in sorted(groups[k], key=lambda e: re.sub(r"^[^a-z0-9]+", "", e["title"].lower()))) + "</ul>" for k in keys)
    body = f'<h1 class="title">All pages</h1><p class="crumbs">{len(entries)} articles, alphabetically.</p><div class="jump">{jump}</div>{blocks}'
    return page(entries, "All pages", body, active="all-pages", description="Every article on the wiki.", ver=ver)


def story_runs(runs):
    """Styled runs from content/story.json -> HTML; the class names are the PDF's fonts and colours."""
    return "".join(f'<span class="s-{k}">{html.escape(t)}</span>' if k else html.escape(t) for k, t in runs)


FACES = {"gaster": (6, 62), "flowery": (9, 62), "tenna": (2, 44)}   # portraits per speaker in assets/, and their height at 44 px wide


def render_read(entries, R, story, ver):
    """The full text of the story, coloured and set like the PDF, from content/story.json."""
    R.current = "read"
    out, toc, face = "", "", {}
    for ch in story["chapters"]:
        a = entries.get(ch["slug"])
        short = ch["heading"].split(":")[0].title().replace("Chapter ?", "Prologue")
        toc += f'<a href="#{ch["slug"]}">{html.escape(short)}</a>'
        out += f'<h2 id="{ch["slug"]}">{story_runs(ch["hruns"])}</h2>'
        if a:
            out += f'<p class="story-note"><a href="{ch["slug"]}.html">Wiki article: {html.escape(a["title"])}</a></p>'
        for b in ch["blocks"]:
            if b["k"] == "pic":
                out += f'<figure class="story-pic"><img src="assets/{b["file"]}?v={ver}" alt="{html.escape(b["alt"])}" loading="lazy" width="{b.get("w", 960)}" height="{b.get("h", 540)}"></figure>'
                continue
            t = story_runs(b["runs"])
            if b["k"] == "quote":
                out += f'<p class="epigraph">{t}</p>'
            elif b["k"] == "box":
                who = b.get("who", "gaster")      # each box shows its speaker's face, as in the PDF
                n, size = FACES[who]
                face[who] = face.get(who, 0) + 1
                out += (f'<figure class="textbox {who}"><img src="assets/{who}-{min(face[who], n)}.png" alt="{who.title()}" width="44" height="{size}">'
                        f'<blockquote><p>{t}</p></blockquote></figure>')
            else:
                out += f"<p>{t}</p>"
    R.current = None
    words = sum(len(b.get("text", "").split()) for c in story["chapters"] for b in c["blocks"] if b["k"] != "box")
    body = (f'<h1 class="title">Read the story</h1><p class="crumbs">The full text so far · {words:,} words · about {max(1, round(words / 230))} minutes</p>'
            '<p class="story-note muted">Typed up from the PDF, with its colours and fonts: Comic Sans for the narration, Arial for Claude\'s lines. '
            'The in-story text boxes are rebuilt as text, each with its speaker\'s face. One word in the first one is partly starred out. The story is unfinished and this page grows with it.</p>'
            f'<nav class="story-toc" aria-label="Chapters">{toc}</nav>'
            f'<div class="story"><p class="story-title"><span class="s-gb">[The Epic of Vinny]</span></p>{out}'
            '<p class="story-end">* To be continued.</p></div>')
    fonts = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Anton&family=EB+Garamond:ital,wght@0,600;1,700&family=Lobster&family=Merriweather&family=Playfair+Display:wght@600&display=swap">\n')
    return page(entries, "Read the story", body, active="read", description="The full text of The Epic of Vinny.", ver=ver, body_class="reading", head_extra=fonts)


def render_random(entries, ver):
    body = ('<h1 class="title">Random page</h1><p>Rolling for a random article…</p>'
            '<script>var k=Object.keys(window.TEOV_INDEX||{});if(k.length)location.replace(k[Math.floor(Math.random()*k.length)]+".html");</script>')
    return page(entries, "Random page", body, ver=ver)


def render_timeline(entries, R, ver):
    evs = sorted((e for e in entries.values() if e.get("timeline")), key=lambda e: e["timeline"]["order"])
    R.current = "timeline"
    chap = lambda e: next((a for a in e.get("appearances", []) if a in entries), None)
    groups = [("Before the story", "Backstory told in Chapter 1.", lambda e: e["timeline"]["when"].startswith("Before"))]
    for c in [s for s in entries if entries[s]["category"] == "chapters" and s != "chapter-prologue"]:
        groups.append((entries[c]["title"], entries[c]["infobox"].get("In-story date", ""), lambda e, c=c: chap(e) == c and not e["timeline"]["when"].startswith(("Before", "Later"))))
    groups.append(("Flash-forward", "Told first, in the prologue, but it happens after everything else.", lambda e: e["timeline"]["when"].startswith("Later")))
    out, seen = "", set()
    for name, note, test in groups:
        lis = ""
        for e in evs:
            if e["slug"] in seen or not test(e):
                continue
            seen.add(e["slug"])
            ch = chap(e)
            lis += (f'<li class="tl-item"><span class="tl-when">{html.escape(e["timeline"]["when"].replace("Before the story: ", ""))}</span>'
                    f'<a class="tl-name" href="{e["slug"]}.html">{html.escape(e["title"])}</a>'
                    f'<span class="tl-sub">{R.inline(e["subtitle"])}</span>'
                    + (f'<span class="tl-ch">Told in <a href="{ch}.html">{html.escape(entries[ch]["title"])}</a></span>' if ch else "") + "</li>")
        if lis:
            out += f'<h2 id="{slugify(name)}">{html.escape(name)}</h2><p class="muted">{R.inline(note)}</p><ol class="tl">{lis}</ol>'
    missing = [e["slug"] for e in evs if e["slug"] not in seen]
    if missing:
        raise SystemExit(f"teov: timeline events in no group: {missing}")
    R.current = None
    body = ('<h1 class="title">Timeline</h1><p class="crumbs">Every event in <i>The Epic of Vinny</i> in the order it happens, not the order it is told · '
            f'{len(evs)} events</p><p>The story is set from 1995 to 1996. So far it runs from July 4th to November 28th, 1995 (with a flashback to 1992). '
            'See the <a class="loc-link" href="../timeline.html">Legend Of Chris timeline</a> for where these events sit in the multiverse.</p>' + out)
    return page(entries, "Timeline", body, active="timeline", description="The events of The Epic of Vinny in order.", ver=ver)


# ----------------------------------------------------------------- build
def main():
    entries, loc = load_entries(), load_loc()
    TITLES.update({s: e["title"] for s, e in entries.items()})
    clash = RESERVED & set(entries)
    if clash:
        raise SystemExit(f"teov: reserved slugs used: {clash}")
    chapter_slugs = {s for s, e in entries.items() if e["category"] == "chapters"}
    for s, e in entries.items():
        if e["category"] not in CAT_NAME:
            raise SystemExit(f"teov: {s}: unknown category {e['category']!r}")
        for k in ("related", "appearances"):
            for t in e.get(k, []):
                if t not in entries:
                    raise SystemExit(f"teov: {s}: {k} {t!r} is not an article")
        for a in e.get("appearances", []):
            if a not in chapter_slugs:
                raise SystemExit(f"teov: {s}: appearance {a!r} is not a chapter")

    maps_path = os.path.join(CONTENT, "maps.json")
    maps = json.load(open(maps_path, encoding="utf-8")) if os.path.exists(maps_path) else []
    for m in maps:
        for p in m["places"]:
            if p not in entries:
                raise SystemExit(f"teov: map {m['title']!r}: {p!r} is not an article")

    files = (glob.glob(os.path.join(CONTENT, "*")) + glob.glob(os.path.join(ASSETS, "*")) + [os.path.abspath(__file__)]
             + glob.glob(os.path.join(LOC_MAP_IMAGES, "garth.png")))
    ver = version(files)

    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(os.path.join(OUT, "assets"))
    for name in os.listdir(ASSETS):
        shutil.copyfile(os.path.join(ASSETS, name), os.path.join(OUT, "assets", name))
    garth_png = os.path.join(LOC_MAP_IMAGES, "garth.png")
    if os.path.exists(garth_png):
        shutil.copyfile(garth_png, os.path.join(OUT, "assets", "garth-map.png"))

    story = json.load(open(os.path.join(CONTENT, "story.json"), encoding="utf-8"))
    R = Renderer(entries, loc)
    bodies = {s: render_article(e, R, entries, loc, maps, ver) for s, e in entries.items()}
    pages = {"index": render_index(entries, R, story, ver), "all-pages": render_all(entries, ver),
             "random": render_random(entries, ver), "read": render_read(entries, R, story, ver), "timeline": render_timeline(entries, R, ver)}
    for c, n, d in CATEGORIES:
        pages[f"category-{c}"] = render_category(entries, c, n, d, ver)
    if R.errors:
        raise SystemExit("teov: broken links:\n  " + "\n  ".join(sorted(set(R.errors))))

    for slug, body in bodies.items():
        e = entries[slug]
        bl = sorted(R.backlinks.get(slug, set()) - {slug, "index", "timeline"}, key=lambda s: entries[s]["title"].lower())
        bl = [b for b in bl if b in entries]
        block = ('<details class="meta backlinks"><summary>What links here (' + str(len(bl)) + ')</summary>' + chips(f'<a href="{b}.html">{html.escape(entries[b]["title"])}</a>' for b in bl) + "</details>"
                 if bl else '<p class="orphan muted">No pages link here yet.</p>')
        pages[slug] = page(entries, e["title"], body.replace("<!--BACKLINKS-->", block),
                           active=slug if e["category"] == "chapters" else e["category"],
                           description=plain(e["lead"], 150), ver=ver)
    for name, text in pages.items():
        with open(os.path.join(OUT, f"{name}.html"), "w", encoding="utf-8") as f:
            f.write(text)

    index = {s: [e["title"], CAT_NAME[e["category"]], plain(e.get("subtitle") or e["lead"], 90)] for s, e in entries.items()}
    with open(os.path.join(OUT, "assets", "search-index.js"), "w", encoding="utf-8") as f:
        f.write("window.TEOV_INDEX=" + json.dumps(index, ensure_ascii=False) + ";")
    print(f"teov: built {len(entries)} articles + {len(CATEGORIES)} categories into site/epic-of-vinny/")


if __name__ == "__main__":
    main()
