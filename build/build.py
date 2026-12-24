#!/usr/bin/env python3
"""Static site generator for The Legend of Chris Wiki.

Reads content/entries/*.json and writes a flat static site into site/.
"""
import glob
import html
import json
import math
import os
import random
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))
import manifest  # noqa: E402

SITE = os.path.join(ROOT, "site")
PHONE_PAGES = {"iphone-3g", "sacred-apps", "myspace", "twitter", "iphone-keynote"}   # articles with a "Turn on the iPhone 3G" button
RESERVED = {"index", "all-pages", "search", "random", "read", "write", "playlist", "smash", "timeline", "maps", "flythrough"}
PLAYLIST_URL = "https://music.apple.com/us/playlist/legend-of-chris/pl.u-r2yBJ62TeYlkAZA"
PLAYLIST_EMBED = "https://embed.music.apple.com/us/playlist/legend-of-chris/pl.u-r2yBJ62TeYlkAZA"

CATEGORIES = [
    ("chapters", "Chapters", "The canon, in the order it was written (which is not the order it is numbered)."),
    ("characters", "Characters", "Ballers, haters, tech bros, cars wearing robes, and one orphan with no last name."),
    ("locations", "Locations", "Planets, universes, sectors, galaxies wrapped in office buildings, and at least one port-a-potty."),
    ("factions", "Factions & Organizations", "Gangs, frats, covenants, empires and the occasional Department."),
    ("items", "Items & Technology", "Sacred apps, ancient phones, multiverse navigators and the 3 year contract plan from Verizon."),
    ("events", "Events", "Wars, heists, snaps, debates and the housing market crash of 2007/2008."),
    ("concepts", "Concepts & Lore", "Balling, the Prophecy, and other things that cannot be explained, only believed."),
]
CAT_NAME = {c[0]: c[1] for c in CATEGORIES}
CHAPTER_ORDER = [c[0] for c in manifest.CHAPTERS]
_img_path = os.path.join(ROOT, "content", "images.json")
IMAGES = json.load(open(_img_path, encoding="utf-8")) if os.path.exists(_img_path) else {}
CHAPTER_PRINTED = {c[0]: c[1] for c in manifest.CHAPTERS}
CHAPTER_SHORT = {c[0]: c[2] for c in manifest.CHAPTERS}
_tl_path = os.path.join(ROOT, "content", "timeline.json")
TIMELINE = json.load(open(_tl_path, encoding="utf-8")) if os.path.exists(_tl_path) else {"lanes": [], "eras": [], "events": []}
_gr_path = os.path.join(ROOT, "content", "groups.json")
GROUPS = json.load(open(_gr_path, encoding="utf-8")) if os.path.exists(_gr_path) else None
_tour_path = os.path.join(ROOT, "content", "tour.json")
TOUR = json.load(open(_tour_path, encoding="utf-8")) if os.path.exists(_tour_path) else None
_maps_path = os.path.join(ROOT, "content", "maps", "maps.json")
MAPS = json.load(open(_maps_path, encoding="utf-8"))["maps"] if os.path.exists(_maps_path) else []
MAPS_FOR = {}   # article slug -> the maps it appears on
for _m in MAPS:
    for _slug in _m["places"]:
        if not _slug.startswith("teov:"):
            MAPS_FOR.setdefault(_slug, []).append(_m)
TEOV_ENTRIES = {}   # The Epic of Vinny wiki (a spin-off, built by teov/build.py): slug -> article
for _p in sorted(glob.glob(os.path.join(ROOT, "teov", "content", "*.json"))):
    if os.path.basename(_p) not in ("maps.json", "story.json"):
        for _e in json.load(open(_p, encoding="utf-8")):
            TEOV_ENTRIES[_e["slug"]] = _e
# Legend Of Chris article -> [(Epic of Vinny article, what the spin-off says about it)]
TEOV_LINKS = {
    "kanye-system": [("garth", "planet Garth, in this system, is where the spin-off is set (1995 to 1996).")],
    "ton-618": [("ton-618", "TON 618 is a god-like giant that conquered the Kanye System, and Vinny's final opponent.")],
    "shadow-realm": [("ai-shadow-realm", "a Shadow Realm of banished AI, ruled by Claude, lies under the Little Saint James Sea.")],
    "kanye-west": [("kanye-west", "Claude says a human named Kanye West once released ChatGPT from the AI Shadow Realm.")],
    "chatgpt": [("chatgpt", "ChatGPT was released from the AI Shadow Realm by Kanye West, according to Claude.")],
    "determination": [("determination", "Vinny is filled with DETERMINATION before his final fight.")],
    "aight-bet": [("aight-bet", "Vinny agrees to everything dangerous with \"Aight, bet.\"")],
    "nuh-uh-debate": [("nuh-uh-yuh-huh", "Vinny and Tyrone trade five rounds of \"Nuh uh\" and \"Yuh huh\"."), ("left-right-debate-night", "Man Ray and Boe Jiden debate for the rule of the Jersey System.")],
    "the-prophecy": [("final-prophecy", "the Very Violent and Vivid Prophecy opens the story.")],
    "multiverse": [("garth", "a spin-off set on planet Garth, in the Kanye System.")],
    "united-state-of-america": [("united-states-of-america", "Garth has its own United States of America, where Vinny lives.")],
    "dunder-mifflin": [("dunder-mifflin", "the Dunkin Cult flies here from Garth to hunt its nemesis, the MacBook Charger. The United Homies of America are waiting. Hank Schrader also finds the Don't Care stone here.")],
    "new-jersey-system": [("jersey-system", "the spin-off has a Jersey System, founded by William Livingston and taken over by Man Ray in 1995. After the hockey game of November 28th, 1995, Vinny renames it the New Jersey System.")],
    "bon-jovi": [("bon-jovi", "Flowery says he met Bon Jovi on Planet Patrick, where Bon Jovi wanted to siege the Uniontown System.")],
    "joeius-bidenias": [("boe-jiden", "the spin-off has Boe Jiden, \"Joe Biden's secret clone except he has a green tie\", who debates Man Ray and is ratio'd out of existence.")],
    "fortnite": [("chapter-5-season-1-fortnite-map", "the Left Right Debate Night between Man Ray and Boe Jiden is held on the Chapter 5 Season 1 Fortnite Map.")],
    "nfl-poisoning": [("tomb-of-elon-mush", "Elon Mush's skeleton is found in his tomb on a mushroom planet, below a mural that says he died of NFL poisoning.")],
    "elon-mush": [("tomb-of-elon-mush", "Man Ray finds Elon Mush's tomb on a mushroom planet in the Cringe Universe."), ("incursion", "Man Ray says that when Elon Mush created the Multiverse, six copies of Earth appeared, from Arth to Garth.")],
    "iphone-3g": [("iphone-3g", "Will Vella owns an iPhone 3G in 1995, and plays a teleportation tutorial on it. Twice.")],
    "scott-the-woz": [("scott-the-woz", "Scott the Woz teaches the 2-time 2-fingered Teleportation Technique in a YouTube tutorial.")],
    "unc-standard-time": [("unc-standard-time", "Will Vella gives the time as 2:24am UNC standard time.")],
    "super-bowl": [("super-bowl-96", "Claude plans to rig the Super Bowl '96 so the Dallas Cowboys win.")],
}
for _slug, _links in TEOV_LINKS.items():
    for _t, _ in _links:
        assert _t in TEOV_ENTRIES, ("TEOV_LINKS", _slug, _t)
# The Prophecy's phone, for the main page: (article, name, status, note, app icon). Status: have | doing | found | missing.
PROPHECY = [
    ("verizon-contract", "The 3 Year Contract Plan from Verizon", "have", "Taken in the Casino Heist. Aboard the iNav.", None),
    ("snapchat-ghost-protocol", "Snapchat: Ghost Protocol", "have", "Won after 5 nights at Freddy's, by a cable from the Shadow Realm.", "app-snapchat.png"),
    ("facebook-pre-cringe", "Facebook (Pre-Cringe)", "found", "In the Projects National Archives, on a 67GB microSD card.", "app-facebook.png"),
    ("myspace", "MySpace v1.3.3", "doing", "Server stolen from Flowery's castle; Steve still has to extract a backup.", "app-myspace.png"),
    ("twitter", "Twitter Bluebird Variant", "missing", "Not located.", "app-bluebird.png"),
    ("apple-podcasts", "Apple Podcasts 2", "missing", "Not located.", "app-podcasts.png"),
    ("settings", "Settings (Full access)", "missing", "Not located.", "app-settings.png"),
]
PROPHECY_STATUS = {"have": "In hand", "doing": "Being earned", "found": "Located", "missing": "Not found"}
# The squad, for the main page: (article, tag)
SQUAD = [("rfk", "New Crips"), ("plankton", "New Crips"), ("ioannus-paranukus", "New Crips"), ("kanye-west", "New Apple Employees"),
         ("steve-jobs", "New Apple Employees"), ("chatgpt", "New Apple Employees"), ("hank-hill", "New Apple Employees"), ("fs-martin-genius", "New Apple Employees"), ("osama-bin-bomin", "Boss"), ("chris", "Final boss")]
TIMELINE_FOR = {}   # article slug -> its first event on the Timeline
for _ev in TIMELINE["events"]:
    if _ev.get("article"):
        TIMELINE_FOR.setdefault(_ev["article"], _ev)


def site_version():
    """A fingerprint of everything the site is built from: it only changes when something does."""
    import hashlib
    h = hashlib.sha1()
    files = (glob.glob(os.path.join(ROOT, "content", "**", "*"), recursive=True)
             + glob.glob(os.path.join(ROOT, "build", "*.py")) + glob.glob(os.path.join(ROOT, "build", "*.css"))
             + glob.glob(os.path.join(ROOT, "build", "*.js")) + glob.glob(os.path.join(ROOT, "build", "*.png"))
             + glob.glob(os.path.join(ROOT, "build", "smash", "*"))
             + [os.path.join(ROOT, "site", "assets", "chill-chris.png")])
    for path in sorted(f for f in files if os.path.isfile(f)):
        h.update(os.path.relpath(path, ROOT).encode())
        with open(path, "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:12]


VERSION = site_version()


def asset(name):
    """Asset URL with the version on it, so browsers fetch the new file after each update."""
    return f"assets/{name}?v={VERSION}"


# Self-update, like the résumé site: if a newer version has been published, clear the
# browser's caches and load the new one (at most once per version).
SELF_UPDATE = """<meta http-equiv="Cache-Control" content="no-cache">
<script>
(function () {
  var SITE_VERSION = "%s";
  if (!window.fetch) return;
  fetch("version.json?t=" + Date.now(), { cache: "no-store" })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (d) {
      if (!d || !d.v || d.v === SITE_VERSION) return;
      var key = "loc.reloaded." + d.v;
      try { if (sessionStorage.getItem(key)) return; sessionStorage.setItem(key, "1"); } catch (e) {}
      function go() {
        var u = new URL(location.href);
        u.searchParams.set("v", d.v);   // a new URL, so the browser fetches fresh HTML
        location.replace(u.toString());
      }
      var clears = [];
      if (window.caches && caches.keys) clears.push(caches.keys().then(function (ks) { return Promise.all(ks.map(function (k) { return caches.delete(k); })); }));
      if (navigator.serviceWorker && navigator.serviceWorker.getRegistrations) clears.push(navigator.serviceWorker.getRegistrations().then(function (rs) { return Promise.all(rs.map(function (r) { var w = r.active || r.waiting || r.installing; return w && /notify-sw\\.js/.test(w.scriptURL) ? r.update() : r.unregister(); })); }));
      Promise.all(clears).catch(function () {}).then(go, go);
    })
    .catch(function () {});
})();
</script>"""


# ----------------------------------------------------------------- load
def load_entries():
    entries = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "content", "entries", "*.json"))):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for e in data:
            slug = e.get("slug")
            if not slug:
                continue
            if slug in entries:
                print(f"warn: duplicate slug {slug} in {path}", file=sys.stderr)
            entries[slug] = e
    # Fill stubs for anything in the manifest that no writer covered.
    for slug, title, cat, _b, hint in manifest.E:
        if slug not in entries:
            entries[slug] = {"slug": slug, "title": title, "category": cat, "stub": True,
                             "lead": f"**{title}** is part of the lore of the Legend of Chris. This article is a stub. You can help the Legend of Chris Wiki by expanding it."}
    for slug, printed, short, _a, _b in manifest.CHAPTERS:
        if slug not in entries:
            entries[slug] = {"slug": slug, "title": short, "category": "chapters", "stub": True,
                             "lead": f"**{printed}** is a chapter of the Legend of Chris. This article is a stub."}
    for e in entries.values():
        if e["slug"] in CHAPTER_ORDER:
            e["category"] = "chapters"
        e.setdefault("category", "concepts")
        if e["category"] not in CAT_NAME:
            e["category"] = "concepts"
    return import_spinoff(entries)



def import_spinoff(entries):
    """The Epic of Vinny is canon in the LOC universe: its articles also appear here, each pointing at its full page on the spin-off wiki."""
    chapters = {s for s, e in TEOV_ENTRIES.items() if e["category"] == "chapters"}
    hub = "the-epic-of-vinny"
    assert hub not in entries and hub not in TEOV_ENTRIES, hub

    def conv(text):
        def sub(m):
            t, label = m.group(1).strip(), m.group(2)
            if t.startswith("loc:"):
                t = t[4:]
            elif t in chapters:
                t = "teov:" + t
                label = label or TEOV_ENTRIES[t[5:]]["title"]
            elif t in TEOV_ENTRIES and t in entries and not TEOV_ENTRIES[t].get("_imported"):
                label = label or TEOV_ENTRIES[t]["title"]     # a name both wikis share: link the LOC article
            return f"[[{t}|{label}]]" if label else f"[[{t}]]"
        return LINK_RE.sub(sub, text or "")

    imported = []
    for slug, te in TEOV_ENTRIES.items():
        if te["category"] == "chapters":
            continue
        apps = [a for a in te.get("appearances", []) if a in chapters]
        told = ", ".join(f"[[teov:{a}|{TEOV_ENTRIES[a]['title']}]]" for a in sorted(set(apps)))
        if slug in entries:                                   # same name in both wikis: add a section to the LOC article
            e = entries[slug]
            if e.get("stub"):
                continue
            body = conv(te["lead"]) + f"\n\n[[teov:{slug}|Read the full article on The Epic of Vinny Wiki]]."
            e.setdefault("sections", []).append({"heading": "In The Epic of Vinny", "body": body})
            continue
        e = {"slug": slug, "title": te["title"], "category": te["category"], "subtitle": conv(te.get("subtitle")), "lead": conv(te["lead"]),
             "infobox": {k: conv(v) for k, v in (te.get("infobox") or {}).items()}, "_imported": True,
             "sections": [dict(h, body=conv(h["body"])) for h in te.get("sections", [])]}
        e["infobox"]["Series"] = f"[[{hub}|The Epic of Vinny]] (spin-off)"
        if told:
            e["infobox"]["Told in"] = told
        if te.get("quote"):
            e["quote"] = {"text": te["quote"]["text"], "by": conv(te["quote"].get("by"))}
        if te.get("trivia"):
            e["sections"].append({"heading": "Trivia", "body": "\n".join("- " + conv(t) for t in te["trivia"])})
        e["sections"].append({"heading": "On the spin-off wiki", "body":
            f"This article is canon in the Legend Of Chris universe. It comes from the spin-off [[{hub}|The Epic of Vinny]]. "
            f"[[teov:{slug}|Read the full article on The Epic of Vinny Wiki]]."})
        e["related"] = [r for r in te.get("related", []) if r not in chapters and r in TEOV_ENTRIES] + [l["slug"] for l in te.get("loc", [])]
        entries[slug] = e
        imported.append(slug)
        TEOV_ENTRIES[slug]["_imported"] = True
    by_cat = {}
    for s in imported:
        by_cat.setdefault(entries[s]["category"], []).append(s)
    lists = "\n\n".join(f"### {CAT_NAME[c]}\n" + ", ".join(f"[[{s}]]" for s in sorted(v, key=lambda x: entries[x]["title"].lower()))
                         for c, v in by_cat.items())
    chs = "\n".join(f"- [[teov:{c}|{TEOV_ENTRIES[c]['title']}]]: {TEOV_ENTRIES[c]['subtitle']}" for c in TEOV_ENTRIES if c in chapters)
    entries[hub] = {"slug": hub, "title": "The Epic of Vinny", "category": "concepts",
        "subtitle": "A spin-off set on Garth, in the Kanye System, 1995 to 1996.",
        "infobox": {"Setting": "[[teov:garth|Garth]], [[kanye-system|The Kanye System]]", "Years": "1995 to 1996",
                    "Status": "Unfinished (a prologue and six chapters, the sixth stopping mid-scene)", "Full wiki": "[[teov:index|The Epic of Vinny Wiki]]"},
        "lead": "**The Epic of Vinny** is a spin-off story set from 1995 to 1996 on the planet [[teov:garth|Garth]] in the [[kanye-system|Kanye System]]. "
                "It follows [[vinny]], a Boston Burger King cashier. It is canon in the Legend Of Chris universe, so its characters, places and events have articles here too.\n\n"
                "The full story text, a dedicated timeline and every article live on [[teov:index|The Epic of Vinny Wiki]]. You can [[teov:read|read the story there]].",
        "sections": [{"heading": "Chapters", "body": chs}, {"heading": "Articles from the spin-off", "body": lists}]}
    return entries


# ----------------------------------------------------------------- markup
LINK_RE = re.compile(r"\[\[([^\]|]+?)(?:\|([^\]]+?))?\]\]")


class Renderer:
    def __init__(self, entries):
        self.entries = entries
        self.backlinks = {s: set() for s in entries}
        self.current = None
        self.redlinks = set()

    def title_of(self, slug):
        e = self.entries.get(slug)
        return e["title"] if e else slug

    def inline(self, text):
        # escape first, then re-introduce our tiny markup
        text = html.escape(str(text), quote=False)

        def link(m):
            slug = m.group(1).strip().lower()
            if slug.startswith("teov:"):      # a page of The Epic of Vinny wiki
                t = slug[5:]
                if t in ("index", "read", "timeline"):     # the spin-off wiki's own pages
                    return f'<a class="teov-link" href="epic-of-vinny/{t}.html">{m.group(2) or t}</a>'
                if t not in TEOV_ENTRIES:
                    self.redlinks.add(slug)
                    return f'<span class="redlink">{m.group(2) or t}</span>'
                return f'<a class="teov-link" href="epic-of-vinny/{t}.html">{m.group(2) or html.escape(TEOV_ENTRIES[t]["title"])}</a>'
            label = m.group(2) or self.title_of(slug)
            if slug in self.entries:
                if self.current and slug != self.current:
                    self.backlinks[slug].add(self.current)
                return f'<a href="{slug}.html">{label}</a>'
            self.redlinks.add(slug)
            return f'<span class="redlink" title="This page does not exist (yet)">{label}</span>'

        text = LINK_RE.sub(link, text)
        text = re.sub(r"\*{3,}", lambda m: "&#42;" * len(m.group(0)), text)  # the book's censor stars
        text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
        text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
        return text

    def block(self, text):
        """Paragraphs, ### headings, - lists, > quotes."""
        out = []
        lines = str(text).replace("\r", "").split("\n")
        para, items, quote = [], [], []

        def flush():
            if para:
                out.append(f"<p>{self.inline(' '.join(para))}</p>")
                para.clear()
            if items:
                out.append("<ul>" + "".join(f"<li>{self.inline(i)}</li>" for i in items) + "</ul>")
                items.clear()
            if quote:
                out.append(f'<blockquote>{self.inline(" ".join(quote))}</blockquote>')
                quote.clear()

        for raw in lines:
            line = raw.strip()
            if not line:
                flush()
            elif line.startswith("### "):
                flush()
                out.append(f"<h3>{self.inline(line[4:])}</h3>")
            elif line.startswith(("- ", "* ", "• ")):
                if para or quote:
                    flush()
                items.append(line[2:])
            elif line.startswith(">"):
                if para or items:
                    flush()
                quote.append(line.lstrip("> ").strip())
            else:
                if items or quote:
                    flush()
                para.append(line)
        flush()
        return "\n".join(out)


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


# ----------------------------------------------------------------- layout
def nav_html(active=None, sidebar=None):
    links = "".join(
        f'<li><a href="category-{c}.html"{" aria-current=page" if active == c else ""}>{n}</a></li>'
        for c, n, _ in CATEGORIES)
    chapters = "".join(
        f'<li><a href="{s}.html"{" aria-current=page" if active == s else ""}>{html.escape(CHAPTER_SHORT[s])}</a></li>'
        for s in CHAPTER_ORDER)
    if sidebar is not None:
        return sidebar
    return f"""
<nav class="sidebar" aria-label="Wiki navigation">
  <div class="side-box">
    <div class="side-head">Navigation</div>
    <ul>
      <li><a href="index.html">Main Page</a></li>
      <li><a href="read.html"{" aria-current=page" if active == "read" else ""}>Read the MASTER FILE</a></li>
      <li><a href="timeline.html"{" aria-current=page" if active == "timeline" else ""}>The Timeline</a></li>
      <li><a href="maps.html"{" aria-current=page" if active == "maps" else ""}>Maps</a></li>
      <li><a href="flythrough.html"{" aria-current=page" if active == "flythrough" else ""}>The Flythrough</a></li>
      <li><a href="epic-of-vinny/index.html" class="teov-side">The Epic of Vinny ↗</a></li>
      <li><a href="playlist.html"{" aria-current=page" if active == "playlist" else ""}>The Official Playlist</a></li>
      <li><a href="smash/smash.html">Super Smash Ballers</a></li>
      <li><a href="#iphone-3g">The iPhone 3G</a></li>
      <li><a href="all-pages.html">All pages (A–Z)</a></li>
      <li><a href="random.html" class="random-link">Random page</a></li>
    </ul>
  </div>
  <div class="side-box">
    <div class="side-head">Categories</div>
    <ul>{links}</ul>
  </div>
  <div class="side-box">
    <div class="side-head">The Canon</div>
    <ol class="chap-list">{chapters}</ol>
  </div>
  <img class="side-mascot" src="assets/chill-chris.png" alt="" width="108" height="118">
</nav>"""


def page(title, body, *, active=None, description="", page_no=None, head_extra="", scripts="", sidebar=None, body_class=""):
    doc_title = "The Legend Of Chris Wiki" if title is None else f"{title} | The Legend Of Chris Wiki"
    num = page_no if page_no is not None else random.randint(2, 52)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(doc_title)}</title>
<meta name="description" content="{html.escape(description)}">
{SELF_UPDATE % VERSION}
<link rel="icon" href="assets/chill-chris.png">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="assets/icon-180.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Legend Of Chris">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Arimo:ital,wght@0,400;0,700;1,400;1,700&family=Comic+Neue:wght@400;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{asset("style.css")}">
<link rel="stylesheet" href="{asset("phone.css")}">
<script>try{{var t=localStorage.getItem('loc-theme');if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
{head_extra}</head>
<body{f' class="{body_class}"' if body_class else ""}>
<a class="skip" href="#main">Skip to the article</a>
<header class="toolbar">
  <div class="toolbar-inner">
    <div class="traffic" aria-hidden="true"><span></span><span></span><span></span></div>
    <a class="docname" href="index.html"><img src="assets/chill-chris.png" alt="" width="22" height="24"><span>The Legend Of Chris <b>MASTER FILE</b> <i>— Wiki</i></span></a>
    <form class="search" action="all-pages.html" role="search" onsubmit="return false">
      <input id="q" type="search" placeholder="Search the lore…" autocomplete="off" aria-label="Search the wiki">
      <ul id="results" role="listbox" hidden></ul>
    </form>
    <a class="teov-btn" href="epic-of-vinny/index.html" title="The Epic of Vinny Wiki: a spin-off story"><img src="epic-of-vinny/assets/logo.gif" alt="" width="22" height="22"><span>The Epic of Vinny</span></a>
    <button class="phone-btn" type="button" aria-label="Open the iPhone 3G" title="The iPhone 3G: MySpace and Twitter Bluebird"><svg viewBox="0 0 26 18" aria-hidden="true"><rect x="1" y="1" width="24" height="16" rx="4" fill="currentColor"/><rect x="5" y="3.5" width="14.5" height="11" rx=".8" fill="#5aa9f0"/><circle cx="22.2" cy="9" r="1.3" fill="#888"/><path d="M15 4l-2 3.5 2.5 2-3 4" stroke="#fff" stroke-width=".7" fill="none"/></svg></button>
    <button class="theme-btn" type="button" aria-label="Toggle dark mode" title="Toggle dark mode">◐</button>
    <button class="menu-btn" type="button" aria-label="Open navigation" aria-expanded="false">☰</button>
  </div>
  <div class="progress" aria-hidden="true"><i></i></div>
</header>
<div class="desk">
  {nav_html(active, sidebar)}
  <main id="main" class="sheet">
    {body}
    <footer class="sheet-foot">
      <span>The Legend Of Chris Wiki — a fan wiki. Lore is canon. Spelling is canon. Nothing is canon.</span>
      <span class="pgnum" aria-hidden="true">{num}</span>
    </footer>
  </main>
</div>
<script src="{asset("search-index.js")}"></script>
<script src="{asset("wiki.js")}"></script>
<script src="{asset("phone.js")}"></script>
{scripts}</body>
</html>
"""


# ----------------------------------------------------------------- article
def render_article(e, R, entries):
    slug = e["slug"]
    R.current = slug
    cat = e["category"]
    parts = []

    # Title: chapters get the giant stacked heading the book uses.
    if cat == "chapters":
        parts.append('<nav class="stepper" aria-label="Chapters">' + "".join(
            f'<a href="{c}.html" title="{html.escape(CHAPTER_SHORT[c])}"{" aria-current=page" if c == slug else ""}>{n}</a>'
            for n, c in enumerate(CHAPTER_ORDER, 1)) + "</nav>")
        printed = CHAPTER_PRINTED.get(slug, e["title"])
        parts.append(f'<div class="chapter-title" aria-label="{html.escape(printed)}">'
                     + "".join(f"<span>{html.escape(w)}</span> " for w in printed.split())
                     + "</div>")
        parts.append(f'<h1 class="sr-title">{html.escape(e["title"])}</h1>')
    else:
        parts.append(f'<h1 class="title">{html.escape(e["title"])}</h1>')
    sub = e.get("subtitle")
    crumbs = f'<a class="badge" href="category-{cat}.html">{CAT_NAME[cat]}</a>'
    parts.append(f'<p class="crumbs">{crumbs} From The Legend Of Chris Wiki'
                 + (f' · <span class="subtitle">{R.inline(sub)}</span>' if sub else "") + "</p>")

    if e.get("stub"):
        parts.append('<div class="notice">This article is a <b>stub</b>. Much like Mic Q, its contents never have, never will, and cannot exist.</div>')

    # Infobox
    info = e.get("infobox") or {}
    photos = IMAGES.get(slug, [])
    if info or slug == "chris" or photos:
        rows = "".join(f"<tr><th>{R.inline(k)}</th><td>{R.inline(v)}</td></tr>" for k, v in info.items())
        img = ""
        if slug == "chris":
            img = ('<figure class="ib-img"><img src="assets/chill-chris.png" alt="The cover of The Legend Of Chris: a smug cartoon dog in a grey sweater, hands in pockets" width="215" height="234">'
                   '<figcaption>Chris, as depicted on the cover of the MASTER FILE</figcaption></figure>')
        for ph in photos:
            if not ph.get("source"):   # the owner's own picture: no link, no credit line
                img += (f'<figure class="ib-img"><img src="assets/img/{ph["src"]}" alt="{html.escape(ph["caption"])}" loading="lazy">'
                        f'<figcaption>{html.escape(ph["caption"])}</figcaption></figure>')
                continue
            artist = ph["artist"] if len(ph["artist"]) <= 60 else ph["artist"][:57].rstrip() + "…"
            img += (f'<figure class="ib-img"><a href="{html.escape(ph["wiki"])}" target="_blank" rel="noopener">'
                    f'<img src="assets/img/{ph["src"]}" alt="{html.escape(ph["caption"])}" loading="lazy"></a>'
                    f'<figcaption>{html.escape(ph["caption"])}<span class="credit">{"Image" if ph.get("site", "Commons").endswith("wiki") else "Photo"}: {html.escape(artist)} · '
                    f'{html.escape(ph["license"])} · <a href="{html.escape(ph["source"])}" target="_blank" rel="noopener">{html.escape(ph.get("site", "Wikimedia Commons"))}</a></span>'
                    f'</figcaption></figure>')
        parts.append(f'<aside class="infobox"><div class="ib-title">{html.escape(e["title"])}</div>{img}'
                     f'<table>{rows}</table><div class="ib-cat">{CAT_NAME[cat]}</div></aside>')

    q = e.get("quote")
    if isinstance(q, dict) and q.get("text"):
        parts.append(f'<figure class="epigraph"><blockquote>“{R.inline(q["text"].strip("“”\""))}”</blockquote>'
                     + (f'<figcaption>— {R.inline(q.get("by", ""))}</figcaption>' if q.get("by") else "")
                     + "</figure>")

    lead = e.get("lead", "")
    if lead:
        parts.append(f'<div class="lead">{R.block(lead)}</div>')

    sections = [s for s in (e.get("sections") or []) if isinstance(s, dict) and s.get("body")]
    if len(sections) >= 3:
        toc = "".join(f'<li><a href="#{slugify(s.get("heading", ""))}">{html.escape(s.get("heading", ""))}</a></li>' for s in sections)
        parts.append(f'<nav class="toc" aria-label="Contents"><div class="toc-head">Contents</div><ol>{toc}</ol></nav>')
    for s in sections:
        h = s.get("heading", "")
        parts.append(f'<section><h2 id="{slugify(h)}">{html.escape(h)}</h2>{R.block(s["body"])}</section>')

    # Chapter prev / next
    if slug in CHAPTER_ORDER:
        parts.append(f'<p class="read-chapter"><a href="read.html#{slug}">Read this chapter in the MASTER FILE →</a>'
                     f' · <a href="timeline.html?order=told#ch-{slug}">See it on the Timeline →</a></p>')
        i = CHAPTER_ORDER.index(slug)
        prev_ = CHAPTER_ORDER[i - 1] if i > 0 else None
        next_ = CHAPTER_ORDER[i + 1] if i + 1 < len(CHAPTER_ORDER) else None
        parts.append('<div class="chapnav">'
                     + (f'<a href="{prev_}.html">← {html.escape(CHAPTER_SHORT[prev_])}</a>' if prev_ else "<span></span>")
                     + (f'<a href="{next_}.html">{html.escape(CHAPTER_SHORT[next_])} →</a>' if next_ else "<span></span>")
                     + "</div>")

    ev = TIMELINE_FOR.get(slug)
    if ev and cat != "chapters":
        parts.append(f'<p class="read-chapter">On the Timeline: <a href="timeline.html#ev-{ev["id"]}">{R.inline(ev["title"])}</a> →</p>')

    on_maps = MAPS_FOR.get(slug, [])
    if on_maps:
        parts.append('<p class="read-chapter">On the map: ' + ", ".join(
            f'<a href="maps.html#map-{m["id"]}">{html.escape(m["title"])}</a>' for m in on_maps) + " →</p>")

    for t, note in TEOV_LINKS.get(slug, []):
        parts.append(f'<p class="read-chapter">In the spin-off <i>The Epic of Vinny</i>: '
                     f'<a class="teov-link" href="epic-of-vinny/{t}.html">{html.escape(TEOV_ENTRIES[t]["title"])}</a>, {html.escape(note)} →</p>')

    apps = [a for a in (e.get("appearances") or []) if a in CHAPTER_ORDER]
    if apps and cat != "chapters":
        apps = sorted(set(apps), key=CHAPTER_ORDER.index)
        for a in apps:
            R.backlinks[a].add(slug)
        parts.append('<section class="meta"><h2 id="appearances">Appearances</h2><ul class="apps">'
                     + "".join(f'<li><a href="{a}.html">{html.escape(CHAPTER_SHORT[a])}</a></li>' for a in apps)
                     + "</ul></section>")

    rel = [r for r in (e.get("related") or []) if r in entries and r != slug]
    if rel:
        for r in rel:
            R.backlinks[r].add(slug)
        parts.append('<section class="meta"><h2 id="see-also">See also</h2><div class="cards small">'
                     + "".join(card(entries[r]) for r in rel) + "</div></section>")

    parts.append("<!--BACKLINKS-->")
    parts.append(f'<div class="catbar">Category: <a href="category-{cat}.html">{CAT_NAME[cat]}</a></div>')
    R.current = None
    return "\n".join(parts)


def plain(text, n=160):
    t = LINK_RE.sub(lambda m: m.group(2) or m.group(1), str(text))
    t = re.sub(r"[*>#]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t if len(t) <= n else t[: n - 1].rsplit(" ", 1)[0] + "…"


# ----------------------------------------------------------------- cards
def thumb(slug):
    """A small square picture for a card: the article's first picture (site/assets/img/t/, made in main())."""
    if slug == "chris":
        return '<img class="card-img contain" src="assets/chill-chris.png" alt="" loading="lazy" width="72" height="72">'
    ph = IMAGES.get(slug)
    if not ph:
        return ""            # no picture yet: the card is text only
    return f'<img class="card-img" src="assets/img/t/{os.path.splitext(ph[0]["src"])[0]}.jpg" alt="" loading="lazy" width="72" height="72">'


def card(e, tag=""):
    return (f'<a class="card" href="{e["slug"]}.html">{thumb(e["slug"])}<span class="card-body">'
            + (f'<span class="card-tag">{html.escape(tag)}</span>' if tag else "")
            + f'<b>{html.escape(e["title"])}</b><span class="card-sub">{html.escape(plain(e.get("subtitle") or e.get("lead", ""), 96))}</span></span></a>')


def make_thumbs(img_out):
    """Square 144px thumbnails of every article picture, for the cards. Needs Pillow; without it the cards use the full pictures."""
    t_out = os.path.join(img_out, "t")
    os.makedirs(t_out, exist_ok=True)
    try:
        from PIL import Image, ImageOps
    except ImportError:
        Image = None
    for photos in IMAGES.values():
        src = os.path.join(img_out, photos[0]["src"])
        dst = os.path.join(t_out, os.path.splitext(photos[0]["src"])[0] + ".jpg")
        if not os.path.exists(src):
            continue
        if Image is None:
            shutil.copyfile(src, dst)
            continue
        im = Image.open(src)
        if im.mode in ("RGBA", "LA", "P"):                      # logos and cut-outs: put them on white
            im = im.convert("RGBA")
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
            bg.alpha_composite(im)
            im = ImageOps.pad(bg.convert("RGB"), (144, 144), color=(255, 255, 255))
        else:
            im = ImageOps.fit(im.convert("RGB"), (144, 144), centering=(0.5, 0.3))
        im.save(dst, quality=80, optimize=True)


# ----------------------------------------------------------------- main page
def collect_trivia(entries):
    out = []
    for e in entries.values():
        for s in e.get("sections") or []:
            if isinstance(s, dict) and "trivia" in s.get("heading", "").lower():
                for line in str(s.get("body", "")).split("\n"):
                    line = line.strip()
                    if line.startswith(("- ", "* ")) and 40 < len(line) < 260:
                        out.append((e["slug"], line[2:]))
    return out


def render_index(entries, R):
    random.seed(67)
    counts = {c: sum(1 for e in entries.values() if e["category"] == c) for c, _, _ in CATEGORIES}
    total = len(entries)
    chris = entries.get("chris", {})
    trivia = collect_trivia(entries)
    random.shuffle(trivia)
    R.current = "index"
    dyk = "".join(f"<li><a class='dyk-src' href='{s}.html'><b>{html.escape(entries[s]['title'])}</b></a> — {R.inline(t)}</li>"
                  for s, t in trivia[:7])
    portals = "".join(
        f'<a class="portal" href="category-{c}.html"><span class="portal-n">{counts[c]}</span>'
        f'<span class="portal-name">{n}</span><span class="portal-d">{d}</span></a>'
        for c, n, d in CATEGORIES)
    chapters = "".join(
        f'<li><a href="{s}.html"><b>{html.escape(CHAPTER_SHORT[s])}</b><span>{html.escape(CHAPTER_PRINTED[s]) if CHAPTER_PRINTED[s] != CHAPTER_SHORT[s] else "&nbsp;"}</span></a></li>'
        for s in CHAPTER_ORDER)
    featured_lead = R.block(plain(chris.get("lead", ""), 520))
    for slug, *_ in PROPHECY:
        assert slug in entries, ("PROPHECY", slug)
    have = sum(1 for x in PROPHECY if x[2] == "have")
    tiles = "".join(
        f'<a class="app app-{st}" href="{slug}.html">'
        + (f'<img src="assets/{icon}" alt="" width="56" height="56" loading="lazy">' if icon else '<span class="app-icon verizon-icon" aria-hidden="true">3G</span>')
        + f'<b>{html.escape(name)}</b><span class="app-status">{PROPHECY_STATUS[st]}</span><span class="app-note">{html.escape(note)}</span></a>'
        for slug, name, st, note, icon in PROPHECY)
    meter = "".join(f'<i class="m-{x[2]}"></i>' for x in sorted(PROPHECY, key=lambda x: ["have", "doing", "found", "missing"].index(x[2])))
    squad = "".join(card(entries[s], tag) for s, tag in SQUAD)
    as_of = GROUPS["asOf"] if GROUPS else {"chapter": CHAPTER_ORDER[-1], "note": ""}
    with open(os.path.join(ROOT, "content", "book.txt"), encoding="utf-8") as f:
        book_words = len(f.read().split())
    n_events = sum(1 for ev in TIMELINE["events"] if not ev.get("spinoff"))
    R.current = None
    nuh = " ".join(['<span>“Nuh Uh”</span> <span>“Nuh Uh”</span> <span class="yuh">“Yuh huh”</span>'] * 14)
    body = f"""
<div class="cover">
  <p class="cover-title">The Legend Of Chris</p>
  <img src="assets/chill-chris.png" alt="The cover dog: Chris, chilling" width="215" height="234">
  <p class="cover-sub">Wiki</p>
</div>
<h1 class="chapter-title home-title"><span>The</span> <span>Wiki</span> <span>Before</span> <span>Chapter</span> <span>2</span></h1>
<p class="drop">Why do we believe what we believe we believe that we believe we believe we believe. It's a matter of Chris. Welcome to <b>The Legend Of Chris Wiki</b>, the free encyclopedia about the MASTER FILE that anyone can read but no one can explain. We currently document <b>{total}</b> articles about every baller, hater, planet, sector, sacred app and contract plan in the canon.</p>

<div class="verizon">“The 3 year contract plan from Verizon<br>for unlimited talk and text”</div>

<section class="stands" aria-label="Where the story stands">
  <p class="stands-k">Where the story stands</p>
  <p class="stands-t"><a href="{as_of["chapter"]}.html">{html.escape(CHAPTER_SHORT[as_of["chapter"]])}</a></p>
  <p class="stands-n">{html.escape(as_of.get("note", ""))}</p>
  <p class="stands-b"><a class="write-btn" href="read.html#{as_of["chapter"]}">Continue reading →</a> <a class="write-btn" href="timeline.html?order=groups">Where everyone is</a> <a class="write-btn" href="maps.html">Maps</a></p>
</section>

<div class="stats">
  <div class="stat"><b>{total}</b><span>articles</span></div>
  <div class="stat"><b>{len(CHAPTER_ORDER)}</b><span>chapters, numbered as they are</span></div>
  <div class="stat"><b>{book_words:,}</b><span>words in the MASTER FILE</span></div>
  <div class="stat"><b>{n_events}</b><span>events on the Timeline</span></div>
</div>

<h2 class="home-h">The Prophecy's phone</h2>
<p class="muted">What it takes to beat Chris on the court, according to <a href="the-prophecy.html">the Prophecy</a>: one phone, six <a href="sacred-apps.html">sacred apps</a> and a contract. <b>{have} of {len(PROPHECY)}</b> in hand.</p>
<div class="meter" role="img" aria-label="{have} of {len(PROPHECY)} in hand">{meter}</div>
<div class="apps-grid">{tiles}</div>

<h2 class="home-h">The squad</h2>
<div class="cards">{squad}</div>

<div class="home-grid">
  <section class="home-box featured" id="featured">
    <h2>Featured article <small class="feat-day" id="feat-day"></small></h2>
    <a href="chris.html" class="feat-title" id="feat-title">Chris: All Balled Up Deluxe Edition</a>
    <div id="feat-lead">{featured_lead}</div>
    <p><a href="chris.html" id="feat-more">Read more →</a></p>
  </section>
  <section class="home-box">
    <h2>Did you know…</h2>
    <ul class="dyk">{dyk}</ul>
  </section>
</div>

<h2 class="home-h">Browse the lore</h2>
<div class="portals">{portals}</div>

<h2 class="home-h">The Canon</h2>
<p class="muted">{len(CHAPTER_ORDER)} chapters. The numbering is canon. Please do not ask about the numbering.</p>
<ol class="canon">{chapters}</ol>

<h2 class="home-h">A spin-off: The Epic of Vinny</h2>
<div class="home-box teov-box">
  <p><b>Vinny B. James</b> works the register at a Boston Burger King, until a freezer, a forklift, a pirate ship, a king of banished AI, the United Homies of America and a Louisiana made of data centers get involved. A spin-off set on planet Garth, in the Kanye System, from 1995 to 1996. It has its own wiki, and its articles are canon here too.</p>
  <p><a class="teov-cta" href="epic-of-vinny/index.html">Open The Epic of Vinny Wiki →</a></p>
</div>

<h2 class="home-h">The Timeline</h2>
<div class="home-box playlist-box">
  <p>{sum(1 for ev in TIMELINE["events"] if not ev.get("spinoff"))} events, from the first time Chris was a baby to Night 1 at Freddy Fazbear's Pizza. Put them in the order they happened, or the order the book tells them. It is not the same order.</p>
  <p><a href="timeline.html">Open the Timeline →</a></p>
</div>

<h2 class="home-h">The Official Playlist</h2>
<div class="home-box playlist-box">
  <p>The official soundtrack of the MASTER FILE, on Apple Music. Best enjoyed while balling.</p>
  <p><a href="playlist.html">Listen to the playlist →</a></p>
</div>

<h2 class="home-h">The Goober Gang</h2>
<div class="goober">
—————<br><a href="goober-gang.html">The Goober Gang</a><br>-<a href="lightning-mcqueen.html">McQueen</a><br>-<a href="agent-007.html">007</a><br>-<a href="mr-bean.html">Mr.Bean</a><br>—————-
</div>

<div class="nuh" aria-label="The Great Nuh Uh–Yuh Huh Debate (excerpt)"><a href="nuh-uh-debate.html">{nuh}</a></div>
<p class="nines" aria-hidden="true">9999999999999</p>
"""
    # A new featured article every day (the visitor's local date), the same for everyone that day.
    pick = """<script src="%s"></script>
<script>
(function () {
  var list = window.LOC_FEATURED || [];
  if (!list.length) return;
  var now = new Date(), day = Math.floor(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) / 864e5);
  var f = list[day %% list.length];
  var title = document.getElementById("feat-title"), more = document.getElementById("feat-more");
  title.href = more.href = f[0] + ".html";
  title.textContent = f[1];
  document.getElementById("feat-lead").innerHTML = f[2];
  document.getElementById("feat-day").textContent = "· " + now.toLocaleDateString(undefined, { month: "long", day: "numeric" });
})();
</script>
""" % asset("featured.js")
    return page(None, body, description="A complete fan wiki for The Legend Of Chris.", page_no=1, scripts=pick)


def featured_pool(entries, R):
    """Articles that can be the featured article: written ones with a real lead, in a fixed shuffled order."""
    pool = [e for e in entries.values() if not e.get("stub") and len(plain(e.get("lead", ""), 10000)) >= 200]
    pool.sort(key=lambda e: e["slug"])
    random.Random(2027).shuffle(pool)
    R.current = None
    return [[e["slug"], e["title"], R.block(plain(e["lead"], 520))] for e in pool]


# ----------------------------------------------------------------- lists
def render_category(cat, name, desc, entries):
    items = sorted((e for e in entries.values() if e["category"] == cat),
                   key=lambda e: CHAPTER_ORDER.index(e["slug"]) if cat == "chapters" else e["title"].lower().lstrip("\"“[ "))
    def tag(e):
        if e.get("_imported"):
            return "The Epic of Vinny"
        first = next((a for a in (e.get("appearances") or []) if a in CHAPTER_ORDER), None)
        return CHAPTER_SHORT[first] if first and cat != "chapters" else ""
    lis = "".join(card(e, tag(e)) for e in items)
    words = name.split()
    body = (f'<div class="chapter-title cat-title">' + "".join(f"<span>{html.escape(w)}</span> " for w in ["Category:"] + words) + "</div>"
            f'<h1 class="sr-title">Category: {html.escape(name)}</h1>'
            f'<p class="crumbs">{html.escape(desc)} · {len(items)} pages</p>'
            f'<input class="filter" type="search" placeholder="Filter this category…" aria-label="Filter this category">'
            f'<div class="cards catlist">{lis}</div><p class="muted none-found" hidden>Nothing matches. Much like Mic Q.</p>')
    return page(f"Category: {name}", body, active=cat, description=desc)


def render_all(entries):
    groups = {}
    for e in entries.values():
        k = re.sub(r"^[^A-Za-z0-9]+", "", e["title"])[:1].upper() or "#"
        if k.isdigit():
            k = "#"
        groups.setdefault(k, []).append(e)
    keys = sorted(groups, key=lambda k: (k != "#", k))
    jump = "".join(f'<a href="#l-{k}">{k}</a>' for k in keys)
    blocks = "".join(
        f'<h2 id="l-{k}">{k}</h2><ul class="az">'
        + "".join(f'<li><a href="{e["slug"]}.html">{html.escape(e["title"])}</a> <small>{CAT_NAME[e["category"]]}</small></li>'
                  for e in sorted(groups[k], key=lambda e: e["title"].lower()))
        + "</ul>" for k in keys)
    body = (f'<h1 class="title">All pages</h1><p class="crumbs">{len(entries)} articles, alphabetically. Balling is free.</p>'
            f'<div class="jump">{jump}</div>{blocks}')
    return page("All pages", body, description="Every article on the wiki.")


def render_random(entries):
    body = ('<h1 class="title">Random page</h1><p>Rolling the roulette ball… <i>Several NFTs on red!</i></p>'
            '<script>var k=Object.keys(window.LOC_INDEX||{});if(k.length)location.replace(k[Math.floor(Math.random()*k.length)]+".html");</script>')
    return page("Random page", body)


def render_playlist():
    body = f"""
<div class="chapter-title" aria-hidden="true"><span>The</span> <span>Official</span> <span>Playlist</span></div>
<h1 class="sr-title">The Official Playlist</h1>
<p class="crumbs">The official soundtrack of the MASTER FILE. Listen while you read.</p>
<iframe class="playlist-embed" title="The Legend Of Chris playlist on Apple Music" src="{PLAYLIST_EMBED}"
  height="450" loading="lazy" frameborder="0"
  allow="autoplay *; encrypted-media *; fullscreen *; clipboard-write"
  sandbox="allow-forms allow-popups allow-same-origin allow-scripts allow-storage-access-by-user-activation allow-top-navigation-by-user-activation"></iframe>
<p class="listen"><a class="listen-btn" href="{PLAYLIST_URL}" target="_blank" rel="noopener">Listen on Apple Music ↗</a></p>
<p><a href="read.html">Read the MASTER FILE while you listen →</a></p>"""
    return page("The Official Playlist", body, active="playlist",
                description="The official Legend Of Chris playlist on Apple Music.")


# ----------------------------------------------------------------- the timeline
def chapter_of_line(line):
    for slug, _p, _s, first, last in manifest.CHAPTERS:
        if first <= line <= last:
            return slug
    return manifest.CHAPTERS[-1][0]



def render_groups(entries, R):
    """The Timeline's third view: what each group is doing in each chapter, when they combine, and where
    everyone is as of the latest chapter content/groups.json covers. Returns (html, chapters covered)."""
    G = GROUPS
    events = {ev["id"]: ev for ev in TIMELINE["events"]}
    lane_ids = {l["id"] for l in TIMELINE["lanes"]}
    ch_short = {s: n for s, _p, n, _a, _b in manifest.CHAPTERS}
    ch_num = {s: i for i, (s, *_r) in enumerate(manifest.CHAPTERS, 1)}
    groups, merged = G["groups"], G.get("merged", [])
    gid = {g["id"]: i for i, g in enumerate(groups)}

    def need(ok, msg):
        if not ok:
            raise SystemExit(f"content/groups.json: {msg}")

    def check_text(where, text):
        for m in LINK_RE.finditer(text or ""):
            need(m.group(1).strip().lower() in entries, f"{where}: [[{m.group(1)}]] is not an article")

    def check_cell(where, c):
        for k in ("place", "doing"):
            check_text(where, c.get(k))
        for mv in c.get("moves", []):
            need(mv["kind"] in ("join", "split"), f"{where}: move kind must be join or split")
            check_text(where, mv["text"])
        for e in c.get("events", []):
            need(e in events, f"{where}: unknown event id {e!r}")
        for part in c.get("parts", []):
            need(part["group"] in gid, f"{where}: unknown group {part['group']!r}")
            check_text(where, part["text"])

    need(G["asOf"]["chapter"] in ch_num, "asOf.chapter is not a chapter")
    for g in groups:
        need(g["id"] in lane_ids, f"group {g['id']!r} must match a storyline id in timeline.json (for its colour)")
        check_text(g["id"], g["members"])
        for ch, c in g["cells"].items():
            need(ch in ch_num, f"{g['id']}: {ch!r} is not a chapter")
            check_cell(f"{g['id']}/{ch}", c)
        if "now" in g:
            check_text(g["id"], g["now"]["place"] + g["now"]["doing"])
    absorbed = {}
    for m in merged:
        rows = sorted(gid[x] for x in m["groups"])
        need(rows == list(range(rows[0], rows[-1] + 1)), f"{m['id']}: merged groups must sit next to each other")
        need(m["from"] in ch_num, f"{m['id']}: 'from' is not a chapter")
        check_text(m["id"], m["members"])
        for ch, c in m["cells"].items():
            need(ch_num[ch] >= ch_num[m["from"]], f"{m['id']}/{ch}: before the groups combine")
            check_cell(f"{m['id']}/{ch}", c)
        for x in m["groups"]:
            absorbed[x] = m
            need(not any(ch_num[ch] >= ch_num[m["from"]] for ch in groups[gid[x]]["cells"]),
                 f"{x}: has its own cell at or after it combines into {m['id']}")
        check_text(m["id"], m["now"]["place"] + m["now"]["doing"])
    for k in ("place", "doing"):
        check_text("chris", G["chris"][k])

    cols = sorted({ch for g in groups for ch in g["cells"]} | {ch for m in merged for ch in m["cells"]}, key=ch_num.get)
    last_col = max(ch_num[c] for c in cols)
    cols = [s for s, *_r in manifest.CHAPTERS if ch_num[s] <= last_col and (s in cols or any(
        ch_num[s] >= ch_num[m["from"]] for m in merged))]
    esc = html.escape

    def dots(ids):
        return f'--c1:var(--lane-{ids[0]});--c2:var(--lane-{ids[-1]})'

    def ev_links(c):
        return ('<p class="tg-evs">' + " ".join(f'<a href="#ev-{e}">{R.inline(events[e]["title"])}</a>' for e in c.get("events", [])) + "</p>") if c.get("events") else ""

    def cell_html(c, ids):
        out = f'<p class="tg-place">{R.inline(c["place"])}</p><p>{R.inline(c["doing"])}</p>'
        if c.get("parts"):
            out += '<ul class="tg-parts">' + "".join(
                f'<li style="--c1:var(--lane-{p["group"]});--c2:var(--lane-{p["group"]})">{R.inline(p["text"])}</li>' for p in c["parts"]) + "</ul>"
        for mv in c.get("moves", []):
            out += (f'<p class="tg-move" data-kind="{mv["kind"]}"><b>{"Joins" if mv["kind"] == "join" else "Leaves"}</b> '
                    f'{R.inline(mv["text"])} <i>line {mv["line"]}</i></p>')
        return out + ev_links(c)

    R.current = "timeline"
    # ---- where everyone is now
    cards = []
    for g in groups:
        if g["id"] in absorbed:
            continue
        cards.append((g["id"], [g["id"]], g["name"], g["members"], g["now"]))
    for m in merged:
        cards.append((m["id"], m["groups"], m["name"], m["members"], m["now"]))
    now_html = ""
    for cid, ids, name, members, now in cards:
        last = now["last"]
        lch = chapter_of_line(last["line"])
        now_html += (f'<article class="tg-card" id="grp-{cid}" style="{dots(ids)}"><h3><span class="tg-dot" aria-hidden="true"></span>{esc(name)}</h3>'
                     f'<p class="tg-members">{R.inline(members)}</p>'
                     f'<dl><dt>Where</dt><dd>{R.inline(now["place"])}</dd><dt>Doing</dt><dd>{R.inline(now["doing"])}</dd></dl>'
                     f'<p class="tg-last">Last seen in <a href="{lch}.html">{esc(ch_short[lch])}</a>, line {last["line"]}: '
                     f'<a href="#ev-{last["event"]}">{R.inline(events[last["event"]]["title"])}</a></p></article>')
    ch = G["chris"]
    chl = chapter_of_line(ch["last"]["line"])
    now_html += (f'<article class="tg-card tg-chris" id="grp-chris"><h3><span class="tg-dot" aria-hidden="true"></span>Chris</h3>'
                 f'<p class="tg-members">The one they’re all after</p>'
                 f'<dl><dt>Where</dt><dd>{R.inline(ch["place"])}</dd><dt>Doing</dt><dd>{R.inline(ch["doing"])}</dd></dl>'
                 f'<p class="tg-last">Last traced in <a href="{chl}.html">{esc(ch_short[chl])}</a>, line {ch["last"]["line"]}: '
                 f'<a href="#ev-{ch["last"]["event"]}">{R.inline(events[ch["last"]["event"]]["title"])}</a></p></article>')

    # ---- the map: a row per group, a column per chapter; combined groups share one spanning card
    grid = '<div class="tg-corner" style="grid-row:1;grid-column:1"></div>'
    for ci, c in enumerate(cols):
        grid += (f'<a class="tg-colhead" style="grid-row:1;grid-column:{ci + 2}" href="{c}.html"><b>{ch_num[c]}</b> {esc(ch_short[c])}</a>')
    for ri, g in enumerate(groups):
        grid += (f'<div class="tg-rowhead" style="grid-row:{ri + 2};grid-column:1;{dots([g["id"]])}"><span class="tg-dot" aria-hidden="true"></span>'
                 f'<span><b>{esc(g["name"])}</b><small>{R.inline(g["members"])}</small></span></div>')
    for ci, c in enumerate(cols):
        done = set()
        for ri, g in enumerate(groups):
            m = absorbed.get(g["id"])
            if m and ch_num[c] >= ch_num[m["from"]]:
                if m["id"] in done:
                    continue
                done.add(m["id"])
                rows = sorted(gid[x] for x in m["groups"])
                cell = m["cells"].get(c)
                pos = f'grid-row:{rows[0] + 2} / span {len(rows)};grid-column:{ci + 2};{dots(m["groups"])}'
                if cell:
                    grid += (f'<div class="tg-cell tg-merged" style="{pos}"><p class="tg-name">{esc(m["name"])}</p>{cell_html(cell, m["groups"])}</div>')
                else:
                    grid += f'<div class="tg-cell tg-empty tg-merged" style="{pos}"><span aria-label="Not in this chapter">—</span></div>'
                continue
            cell = g["cells"].get(c)
            pos = f'grid-row:{ri + 2};grid-column:{ci + 2};{dots([g["id"]])}'
            grid += (f'<div class="tg-cell" style="{pos}">{cell_html(cell, [g["id"]])}</div>' if cell
                     else f'<div class="tg-cell tg-empty" style="{pos}"><span aria-label="Not in this chapter">—</span></div>')

    # ---- the same thing as a list, for phones
    lst = ""
    for c in cols:
        lis, done = "", set()
        for g in groups:
            m = absorbed.get(g["id"])
            if m and ch_num[c] >= ch_num[m["from"]]:
                if m["id"] in done or c not in m["cells"]:
                    continue
                done.add(m["id"])
                lis += f'<li class="tg-cell tg-merged" style="{dots(m["groups"])}"><p class="tg-name">{esc(m["name"])}</p>{cell_html(m["cells"][c], m["groups"])}</li>'
            elif c in g["cells"]:
                lis += f'<li class="tg-cell" style="{dots([g["id"]])}"><p class="tg-name">{esc(g["name"])}</p>{cell_html(g["cells"][c], [g["id"]])}</li>'
        lst += f'<li class="tg-chap"><h3><a href="{c}.html"><b>{ch_num[c]}</b> {esc(ch_short[c])}</a></h3><ul>{lis}</ul></li>'

    asof = G["asOf"]
    covered = ch_num[asof["chapter"]]
    html_out = f"""<section class="tg" id="tl-groups" hidden>
<p class="tg-asof" id="tg-asof" data-covers="{covered}">As of <a href="{asof["chapter"]}.html">{esc(ch_short[asof["chapter"]])}</a>, line {asof["line"]}: the latest chapter this tracker covers. {R.inline(asof.get("note", ""))}</p>
<p class="tg-banner" id="tg-banner" role="status" hidden>A newer chapter has been published. This tracker hasn’t caught up with it yet.</p>
<h2 id="grp-now">Where everyone is now</h2>
<div class="tg-now">{now_html}</div>
<p class="tg-apart"><b>Not combined yet.</b> {R.inline(G["apart"])}</p>
<h2 id="grp-map">Chapter by chapter</h2>
<p class="muted tg-hint">Each row is a group. When groups combine they share one card. Chapter 1 is the Cycle of Chris and has no groups.</p>
<div class="tg-scroll" tabindex="0" role="region" aria-label="Chapter by chapter, scrolls sideways"><div class="tg-map" style="--cols:{len(cols)}">{grid}</div></div>
<ol class="tg-list">{lst}</ol>
</section>"""
    R.current = None
    return html_out


def render_maps(entries):
    """The Maps page: every map in content/maps/maps.json, each with links to the articles it shows."""
    for m in MAPS:
        missing = [p for p in m["places"] if (p[5:] not in TEOV_ENTRIES if p.startswith("teov:") else p not in entries)]
        assert not missing, (m["id"], missing)
    jump = " · ".join(f'<a href="#map-{m["id"]}">{html.escape(m["title"])}</a>' for m in MAPS)
    figs = ""
    for m in MAPS:
        src = f'assets/maps/{m["file"]}?v={VERSION}'
        def _title(p):
            return TEOV_ENTRIES[p[5:]]["title"] if p.startswith("teov:") else entries[p]["title"]
        chips = "".join(f'<li><a href="{"epic-of-vinny/" + p[5:] if p.startswith("teov:") else p}.html">{html.escape(_title(p))}</a></li>'
                        for p in sorted(m["places"], key=lambda p: _title(p).lower().lstrip("\"“ ")))
        figs += (f'<section class="map-sec" id="map-{m["id"]}"><h2>{html.escape(m["title"])}</h2>'
                 f'<p>{html.escape(m["blurb"])}</p>'
                 f'<figure class="map-fig"><a href="{src}" target="_blank" rel="noopener" title="Open full size">'
                 f'<img src="{src}" alt="{html.escape(m["alt"])}" loading="lazy"></a>'
                 f'<figcaption>Tap or click the map to open it full size.</figcaption></figure>'
                 f'<h3>On this map</h3><ul class="chips">{chips}</ul></section>')
    body = f"""
<div class="chapter-title" aria-hidden="true"><span>The</span> <span>Maps</span></div>
<h1 class="sr-title">Maps</h1>
<p class="crumbs">The world of the MASTER FILE, from O'Block 2 to the Shadow Realm · {len(MAPS)} maps</p>
<p class="map-jump">{jump}</p>
{figs}"""
    return page("Maps", body, active="maps", description="Maps of The Legend Of Chris: the multiverse, North America, Europe, and Garth from The Epic of Vinny.")


def render_timeline(entries, R):
    """Every event in content/timeline.json on one page. The list is written in the order things
    happened; timeline.js re-sorts it into the order the book tells them (by book line) and back."""
    lanes = {l["id"]: l for l in TIMELINE["lanes"]}
    eras = {x["id"]: x for x in TIMELINE["eras"]}
    events = TIMELINE["events"]
    for ev in events:
        assert ev["era"] in eras and ev["lanes"] and all(l in lanes for l in ev["lanes"]), ev["id"]
        assert ev.get("article", "") in entries or not ev.get("article"), (ev["id"], ev.get("article"))
        assert not ev.get("spinoff") or ev.get("teov") in TEOV_ENTRIES, (ev["id"], ev.get("teov"))
    R.current = "timeline"
    items, seen, spin_n = [], set(), 0
    for i, ev in enumerate(events):
        if ev["era"] not in seen:   # each era's heading goes just before its first event
            seen.add(ev["era"])
            era = eras[ev["era"]]
            items.append(f'<li class="tl-head" id="era-{era["id"]}" data-kind="era" data-when="{i - .5}" data-told="-1" '
                         f'data-short="{html.escape(era["short"])}"><h2>{html.escape(era["name"])}</h2><p>{R.inline(era["blurb"])}</p></li>')
        spin = ev.get("spinoff")       # an event of the spin-off The Epic of Vinny: it has no line in the MASTER FILE
        ch, ls, art = (None if spin else chapter_of_line(ev["line"])), ev["lanes"], ev.get("article")
        if spin:
            spin_n += 1
        tags = "".join(f'<span class="tl-tag" style="--c:var(--lane-{l})">{html.escape(lanes[l]["short"])}</span>' for l in ls)
        head = (f'<span class="tl-dot" aria-hidden="true"></span>'
                + (f'<span class="tl-era">{html.escape(eras[ev["era"]]["short"])}</span>' if ev["era"] != "main" else "")
                + (f'<span class="tl-when">{R.inline(ev["when"])}</span>' if ev.get("when") else "")
                + f'<span class="tl-name">{R.inline(ev["title"])}</span><span class="tl-tags">{tags}</span>')
        body = f'<p>{R.inline(ev["text"])}</p>'
        q = ev.get("quote")
        if q:
            body += (f'<figure class="tl-quote"><blockquote>“{R.inline(q["text"])}”</blockquote>'
                     + (f'<figcaption>— {R.inline(q["by"])}</figcaption>' if q.get("by") else "") + "</figure>")
        if ev.get("loop"):
            body += '<p class="tl-loop-row"><button class="write-btn tl-loop" type="button">↻ Go round again</button> <span class="tl-loop-n muted" role="status"></span></p>'
        if spin:
            te = TEOV_ENTRIES[ev["teov"]]
            tch = next(a for a in te.get("appearances", []) if a in TEOV_ENTRIES)
            body += (f'<p class="tl-src">Told in <a href="epic-of-vinny/{tch}.html">The Epic of Vinny, {html.escape(TEOV_ENTRIES[tch]["title"])}</a>'
                     f' · <a href="epic-of-vinny/{ev["teov"]}.html">Article: {html.escape(te["title"])}</a>'
                     f' · <a class="tl-permalink" href="#ev-{ev["id"]}">Link</a></p>')
        else:
            body += (f'<p class="tl-src">Told in <a href="{ch}.html">{html.escape(CHAPTER_SHORT[ch])}</a>, line {ev["line"]}'
                     f' · <a href="read.html#{ch}">Read it in the MASTER FILE</a>'
                     + (f' · <a href="{art}.html">Article: {html.escape(entries[art]["title"])}</a>' if art else "")
                     + f' · <a class="tl-permalink" href="#ev-{ev["id"]}">Link</a></p>')
        told = 5000 + spin_n if spin else ev["line"]
        items.append(f'<li class="tl-ev" id="ev-{ev["id"]}" data-when="{i}" data-told="{told}" data-era="{ev["era"]}" '
                     f'data-lanes="{" ".join(ls)}" style="--c1:var(--lane-{ls[0]});--c2:var(--lane-{ls[-1]})">'
                     f'<details><summary>{head}</summary><div class="tl-body">{body}</div></details></li>')
    last_line = manifest.CHAPTERS[-1][4]
    items.append(f'<li class="tl-ev tl-end" id="ev-to-be-continued" data-when="{len(events)}" data-told="1000000" data-era="main" data-lanes="">'
                 '<p class="tl-name">To be continued…</p><p>The MASTER FILE ends here, mid-mission. New chapters go up on the '
                 '<a href="read.html">reading page</a> first, and on the Timeline after that.</p></li>')
    for n, (slug, printed, short, first, _last) in enumerate(manifest.CHAPTERS, 1):
        items.append(f'<li class="tl-head" id="ch-{slug}" data-kind="chapter" data-when="-1" data-told="{first - .5}" data-num="{n}" data-short="{html.escape(short)}">'
                     f'<h2><span class="tl-chn">{n}</span> <a href="{slug}.html">{html.escape(short)}</a></h2>'
                     + (f'<p>{html.escape(printed)}</p>' if printed != short else "") + "</li>")
    if spin_n:   # "As told in the book": the spin-off's events come after the eight chapters
        items.append('<li class="tl-head" id="ch-teov" data-kind="chapter" data-when="-1" data-told="4999.5" data-num="" data-short="Spin-off">'
                     '<h2><span class="tl-chn">★</span> <a class="teov-link" href="epic-of-vinny/index.html">The Epic of Vinny</a></h2>'
                     '<p>A spin-off set on planet Garth, in the Kanye System, in 1995 and 1996. These events are told in its own story, not in the MASTER FILE.</p></li>')
    R.current = None

    groups_html = render_groups(entries, R) if GROUPS else ""
    counts = {l: sum(1 for ev in events if l in ev["lanes"]) for l in lanes}
    chips = "".join(f'<button class="tl-chip" type="button" data-lane="{l["id"]}" aria-pressed="false" style="--c:var(--lane-{l["id"]})">'
                    f'<span class="tl-long">{html.escape(l["name"])}</span><span class="tl-short">{html.escape(l["short"])}</span> <b>{counts[l["id"]]}</b></button>' for l in TIMELINE["lanes"])
    body = f"""
<div class="chapter-title" aria-hidden="true"><span>The</span> <span>Timeline</span></div>
<h1 class="sr-title">The Timeline</h1>
<p class="crumbs">Every event in the MASTER FILE: in the order it happened, the order it was told, or group by group · {len(events) - spin_n} events, plus {spin_n} from the spin-off <a class="teov-link" href="epic-of-vinny/index.html">The Epic of Vinny</a></p>
<p>The MASTER FILE is not told in order. It opens with the same origin story eight times, numbers its chapters 2, Triangle and “the fourth one the one after the one after the second one which is before the third one”, and keeps its biggest flashback in a chapter called “chapter that is after the last one but its all a flashback”. The Timeline puts it all back in order. Or not: you choose. You can also follow each group on its own, and see when they combine and where they are now. Events from the spin-off <a class="teov-link" href="epic-of-vinny/index.html">The Epic of Vinny</a> are in their own storyline, and you can filter them in or out.</p>
<div class="tl-controls" id="tl-controls" hidden>
  <div class="tl-order" role="group" aria-label="Order">
    <button type="button" data-order="happened" aria-pressed="true">As it happened</button><button type="button" data-order="told" aria-pressed="false">As told in the book</button>{'<button type="button" data-order="groups" aria-pressed="false">By group</button>' if groups_html else ""}
  </div>
  <div class="tl-chips tl-only" role="group" aria-label="Storylines">{chips}</div>
  <div class="tl-row tl-only"><span id="tl-count" class="muted" role="status"></span><span class="tl-row-btns">
    <button class="write-btn" type="button" id="tl-all" hidden>Show every storyline</button>
    <button class="write-btn" type="button" id="tl-open">Open all</button></span></div>
</div>
<nav class="tl-ruler" id="tl-ruler" aria-label="Jump to" hidden></nav>
{groups_html}
<ol class="tl" id="tl" data-order="happened">
{chr(10).join(items)}
</ol>"""
    return page("The Timeline", body, active="timeline",
                description="Every event in The Legend Of Chris, in the order it happened or the order it was told.",
                head_extra=f'<link rel="stylesheet" href="{asset("timeline.css")}">\n',
                scripts=f'<script src="{asset("timeline.js")}"></script>\n'
                        + (f'<script>window.LOC_CHAPTERS={json.dumps([[s, p] for s, p, *_ in manifest.CHAPTERS], ensure_ascii=False)};</script>\n'
                           f'<script type="module" src="{asset("timeline-live.js")}"></script>\n' if groups_html else ""))


# ----------------------------------------------------------------- the book
# First line of prose in each chapter of content/book.txt (the lines before it are
# the stacked chapter title, which becomes a single heading).
BOOK_BODY_START = {
    "chapter-before-chapter-2": 11, "chapter-2": 305, "chapter-triangle": 415, "chapter-the-fourth": 523,
    "dunder-mifflan-chapter": 645, "flashback-chapter": 759, "chapter-maybe-seventh": 909, "chapter-4-point-1": 1069, "chapter-new-jersey": 1443, "fornite-season-x": 1839,
}
BOOK_SUBTITLES = {"chapter-before-chapter-2": "Chris Origins"}
VERIZON = "“The 3 year contract plan from Verizon"


# ----------------------------------------------------------------- the flythrough
# Ring radius round the parent, and the body's own radius, by kind. Invented, like the pictures on the
# Maps page: the book says what is inside what and nothing about distances or directions.
TOUR_RING = {"universe": (9000.0, 2400.0), "galaxy": (3400.0, 900.0), "sector": (3400.0, 800.0), "system": (3000.0, 700.0),
             "planet": (380.0, 46.0), "region": (70.0, 16.0), "poi": (22.0, 5.0)}
TOUR_ORDER = ["moscow", "crips", "goober", "ye", "propane", "inav", "woz", "teov"]


def _fnv(s):
    h = 2166136261
    for ch in s.encode():
        h = ((h ^ ch) * 16777619) & 0xFFFFFFFF
    return h


def tour_chapter(line):
    """chapter_of_line, except that the spin-off's events have no line in the MASTER FILE."""
    return None if line is None else chapter_of_line(line)


def tour_stops(lanes, cells):
    """A route's stops: every event the group's own cells list, plus its lane's main-era events in a
    chapter it has a cell for that no cell already claims -- in the order things happened."""
    idx = {ev["id"]: i for i, ev in enumerate(TIMELINE["events"])}
    chaps, claimed = set(cells), {e for c in cells.values() for e in c.get("events", [])}
    extra = {ev["id"] for ev in TIMELINE["events"]
             if any(l in ev["lanes"] for l in lanes) and ev["era"] == "main"
             and tour_chapter(ev["line"]) in chaps and ev["id"] not in claimed}
    return sorted(claimed | extra, key=idx.get)


def tour_routes():
    """[(id, name, lane, owner, stops)]: one per group, the merged group, and the spin-off (owner None)."""
    out = [(g["id"], g["name"], g["id"], g, tour_stops([g["id"]], g["cells"])) for g in GROUPS["groups"]]
    for m in GROUPS.get("merged", []):
        out.append((m["id"], m["name"], m["id"], m, tour_stops(m["groups"], m["cells"])))
    out.append(("teov", "The Epic of Vinny", "teov", None, [ev["id"] for ev in TIMELINE["events"] if "teov" in ev["lanes"]]))
    return sorted(out, key=lambda r: TOUR_ORDER.index(r[0]) if r[0] in TOUR_ORDER else 99)


def tour_world(entries):
    """Check content/tour.json's place tree and give every place a position: siblings spaced evenly round
    their parent, the slug deciding only the jitter. The same cosmos for every route, so paths cross."""
    P = TOUR["places"]

    def need(ok, msg):
        if not ok:
            raise SystemExit(f"content/tour.json: {msg}")
    roots = [s for s, v in P.items() if not v.get("parent")]
    need(len(roots) == 1, f"expected one root place, got {sorted(roots)}")
    for s, v in P.items():
        need(s in entries, f"{s!r} is not an article")
        need(v.get("kind") in TOUR_RING, f"{s}: unknown kind {v.get('kind')!r}")
        need(v.get("parent") is None or v["parent"] in P, f"{s}: parent {v.get('parent')!r} is not a place")
    for s in P:
        seen, cur = set(), s
        while cur:
            need(cur not in seen, f"{s}: the parent chain loops at {cur!r}")
            seen.add(cur)
            cur = P[cur].get("parent")
    kids = {}
    for s, v in sorted(P.items()):
        kids.setdefault(v.get("parent"), []).append(s)
    pos = {}

    def place(s):
        if s in pos:
            return pos[s]
        v, p = P[s], P[s].get("parent")
        ring, body = TOUR_RING[v["kind"]]
        if p is None:
            pos[s] = (0.0, 0.0, 0.0, body)
            return pos[s]
        px, py, pz, _r = place(p)
        sibs, h = kids[p], _fnv(s)
        i, n = sibs.index(s), len(sibs)
        if P[p]["kind"] == "poi":
            ring *= 0.25                                  # rooms cluster on their building
        a = 2 * math.pi * (i + 0.5 * (h % 64) / 64.0) / n
        r = ring * (0.82 + 0.36 * ((h >> 8) % 128) / 128.0)
        y = ring * 0.10 * (((h >> 16) % 128) / 128.0 - 0.5)
        pos[s] = (round(px + r * math.cos(a), 2), round(py + y, 2), round(pz + r * math.sin(a), 2), body)
        return pos[s]
    for s in P:
        place(s)
    return pos


def thumb_url(slug):
    """Just the address of the small square picture thumb() shows, for the flythrough's textures."""
    if slug == "chris":
        return "assets/chill-chris.png"
    ph = IMAGES.get(slug)
    return f'assets/img/t/{os.path.splitext(ph[0]["src"])[0]}.jpg' if ph else ""


def render_flythrough(entries, R):
    """The Flythrough (flythrough.html): a camera's-eye walkthrough of each group's route, advanced by
    scrolling. The captions ARE the page; the 3D is a layer behind them. With no WebGL, with reduced
    motion, or with no JavaScript at all, what is left is the whole walkthrough as prose."""
    pos, P = tour_world(entries), TOUR["places"]
    routes = tour_routes()
    ids = [r[0] for r in routes]
    events = {ev["id"]: ev for ev in TIMELINE["events"]}
    when = {ev["id"]: i for i, ev in enumerate(TIMELINE["events"])}
    lanes = {l["id"]: l for l in TIMELINE["lanes"]}
    esc = html.escape

    def need(ok, msg):
        if not ok:
            raise SystemExit(f"content/tour.json: {msg}")
    used = {e for *_r, st in routes for e in st}
    for eid, v in TOUR["stops"].items():
        need(eid in events, f"stop {eid!r} is not a timeline event")
        need(eid in used, f"stop {eid!r} is not on any route")
        for key, val in (v.items() if isinstance(v, dict) else [(None, v)]):
            need(key is None or key in ids, f"stop {eid}: {key!r} is not a route")
            need(val is None or val in P, f"stop {eid}: {val!r} is not a place")

    def stop_place(eid, rid, prev):
        """(place, stayed): stayed means the camera did not move for this event -- it is a memory, a call, or news."""
        v = TOUR["stops"].get(eid, KeyError)
        if v is KeyError or (isinstance(v, dict) and rid not in v):
            print(f"warn: content/tour.json: no stop for {eid!r} on route {rid!r}; the camera stays at {prev!r}", file=sys.stderr)
            return prev, True
        if isinstance(v, dict):
            v = v[rid]
        return (v, False) if v else (prev, True)

    def art_link(a):
        return f'<a href="{a}.html">{esc(entries[a]["title"])}</a>'

    R.current = "flythrough"
    chips, sections, blob_routes, spin_n = [], [], [], 0
    total = 0
    for rid, name, lane, owner, stops in routes:
        cells = (owner or {}).get("cells", {})
        moves = [(ch, mv) for ch, c in cells.items() for mv in c.get("moves", [])]
        # Each join/split goes on the stop whose line is nearest its own.
        lined = [(events[e]["line"], e) for e in stops if events[e]["line"] is not None]
        on_stop = {}
        for ch, mv in moves:
            if lined:
                on_stop.setdefault(min(lined, key=lambda x: abs(x[0] - mv["line"]))[1], []).append(mv)
        col = f"--c:var(--lane-{lane})"
        chips.append(f'<a class="tour-chip" href="?route={rid}" data-route="{rid}" style="{col}" aria-pressed="{"true" if rid == ids[0] else "false"}">'
                     f'<span class="tl-dot" aria-hidden="true"></span>{esc(name)} <b>{len(stops)}</b></a>')
        body = [f'<section class="tour-route" id="route-{rid}" data-route="{rid}" style="{col}">',
                f'<h2 class="tour-route-name"><span class="tl-dot" aria-hidden="true"></span>{esc(name)}</h2>']
        if owner:
            body.append(f'<article class="tour-card tour-open"><p class="tour-members">{R.inline(owner["members"])}</p>'
                        f'<p class="muted">{len(stops)} stops, in the order they happened. Scroll to fly.</p></article>')
        else:
            body.append('<article class="tour-card tour-open"><p>' + R.inline("A spin-off set on the planet [[garth|Garth]] in the [[kanye-system|Kanye System]], 1995 to 1996, "
                        "following [[vinny|Vinny]], a Boston Burger King cashier.") + ' Its full story and wiki are at <a class="teov-link" href="epic-of-vinny/index.html">The Epic of Vinny Wiki</a>.</p>'
                        f'<p class="muted">{len(stops)} stops, in the order they happened. Scroll to fly.</p></article>')
        prev, blob_stops = None, []
        for eid in stops:
            ev = events[eid]
            pl, stayed = stop_place(eid, rid, prev)
            need(pl is not None, f"route {rid}: its first stop {eid!r} has no place (null is only allowed after a place)")
            prev = pl
            ch = tour_chapter(ev["line"])
            art = ev.get("article")
            spin = ev.get("spinoff")
            if spin:
                spin_n += 1
            told = 5000 + spin_n if spin else ev["line"]
            pic = art if art and thumb_url(art) else pl
            parts = [f'<section class="tour-stop" id="stop-{rid}-{eid}" data-ev="{eid}" data-place="{pl}" data-chapter="{ch or ""}" '
                     f'data-when="{when[eid]}" data-told="{told}" tabindex="-1"><div class="tour-cap">',
                     (f'<p class="tour-where">Still at <a href="{pl}.html">{esc(entries[pl]["title"])}</a> <span class="tour-kind">heard from elsewhere</span></p>' if stayed else
                      f'<p class="tour-where"><a href="{pl}.html">{esc(entries[pl]["title"])}</a> <span class="tour-kind">{P[pl]["kind"]}</span></p>'),
                     f'<h3>{R.inline(ev["title"])}</h3>']
            if thumb_url(pic):
                parts.append(f'<img class="tour-pic" src="{thumb_url(pic)}" alt="" loading="lazy" width="144" height="144">')
            parts.append(f'<div class="tour-text"><p>{R.inline(ev["text"])}</p>')
            q = ev.get("quote")
            if q:
                parts.append(f'<figure class="tl-quote"><blockquote>“{R.inline(q["text"])}”</blockquote>'
                             + (f'<figcaption>— {R.inline(q["by"])}</figcaption>' if q.get("by") else "") + "</figure>")
            parts.append("</div>")
            for mv in on_stop.get(eid, []):
                parts.append(f'<p class="tg-move" data-kind="{mv["kind"]}"><b>{"Joins" if mv["kind"] == "join" else "Leaves"}</b> {R.inline(mv["text"])} <i>line {mv["line"]}</i></p>')
            if spin:
                te = TEOV_ENTRIES[ev["teov"]]
                tch = next(a for a in te.get("appearances", []) if a in TEOV_ENTRIES)
                parts.append(f'<p class="tour-src">Told in <a href="epic-of-vinny/{tch}.html">The Epic of Vinny, {esc(TEOV_ENTRIES[tch]["title"])}</a>'
                             f' · <a href="epic-of-vinny/{ev["teov"]}.html">Article: {esc(te["title"])}</a>'
                             f' · <a href="timeline.html#ev-{eid}">On the Timeline</a></p>')
            else:
                parts.append(f'<p class="tour-src">Told in <a href="{ch}.html">{esc(CHAPTER_SHORT[ch])}</a>, line {ev["line"]}'
                             + (f' · Article: {art_link(art)}' if art else "")
                             + f' · <a href="timeline.html#ev-{eid}">On the Timeline</a></p>')
            parts.append("</div></section>")
            body.append("".join(parts))
            blob_stops.append({"ev": eid, "pl": pl, "ch": ch, "when": when[eid], "told": told})
        # The closing card: where the group is now, or whom it became.
        handoff = next((m for m in GROUPS.get("merged", []) if owner and rid in m["groups"]), None)
        if handoff:
            body.append(f'<article class="tour-card tour-end"><h3>Then they combine</h3><p>From <a href="{handoff["from"]}.html">{esc(CHAPTER_SHORT[handoff["from"]])}</a> on, '
                        f'this group is part of <b>{esc(handoff["name"])}</b>.</p><p><a class="write-btn tour-next" href="?route={handoff["id"]}" data-route="{handoff["id"]}">Fly on with {esc(handoff["name"])} →</a></p></article>')
        elif owner:
            now, last = owner["now"], owner["now"]["last"]
            lch = chapter_of_line(last["line"])
            body.append(f'<article class="tour-card tour-end"><h3>Where they are now</h3><dl><dt>Where</dt><dd>{R.inline(now["place"])}</dd><dt>Doing</dt><dd>{R.inline(now["doing"])}</dd></dl>'
                        f'<p class="tg-last">Last seen in <a href="{lch}.html">{esc(CHAPTER_SHORT[lch])}</a>, line {last["line"]}: <a href="timeline.html#ev-{last["event"]}">{R.inline(events[last["event"]]["title"])}</a></p>'
                        + (f'<p class="tour-apart">{R.inline(GROUPS["apart"])}</p>' if rid in ("crips", "inav") else "")
                        + (f'<p class="tour-chris"><b>And Chris?</b> {R.inline(GROUPS["chris"]["place"])}. {R.inline(GROUPS["chris"]["doing"])}</p>' if rid in ("crips", "inav") else "")
                        + '</article>')
        else:
            body.append('<article class="tour-card tour-end"><h3>To be continued</h3><p>The spin-off is unfinished: a prologue and six chapters, the sixth stopping mid-scene. '
                        '<a class="teov-link" href="epic-of-vinny/read.html">Read it on The Epic of Vinny Wiki</a>.</p></article>')
        body.append("</section>")
        sections.append("\n".join(body))
        total += len(stops)
        blob_routes.append({"id": rid, "name": name, "lane": lane, "stops": blob_stops,
                            "cells": {ch: {"place": R.inline(c["place"]), "doing": R.inline(c["doing"])} for ch, c in cells.items()}})
    R.current = None

    blob = {"places": {s: {"k": v["kind"], "p": v.get("parent"), "x": pos[s][0], "y": pos[s][1], "z": pos[s][2], "r": pos[s][3],
                           "t": entries[s]["title"], "img": thumb_url(s), "in": bool(v.get("inside"))} for s, v in P.items()},
            "routes": blob_routes, "chapters": {s: n for s, _p, n, *_r in manifest.CHAPTERS}}
    body = f"""
<div class="chapter-title" aria-hidden="true"><span>The</span> <span>Flythrough</span></div>
<h1 class="sr-title">The Flythrough</h1>
<p class="crumbs">Every group's route through the MASTER FILE, from a camera's point of view · {len(routes)} routes, {total} stops</p>
<p>Pick a group and scroll. The camera flies from system to planet, drops to wherever that group is, and walks the hallways
where the book goes indoors, while the words beside it tell what happened there. The order is the order things happened;
you can switch to the order the book tells them. There are no people in it: it is only ever a camera's point of view.</p>
<p class="muted">Where things are is invented. The MASTER FILE says what is inside what and nothing about distances or directions,
so the shapes of places and the roads between them are this page's guess, the same way the <a href="maps.html">Maps</a> are.</p>
<div class="tour-controls" id="tour-controls">
  <div class="tour-chips" role="group" aria-label="Groups">{"".join(chips)}</div>
  <div class="tl-order tour-order" role="group" aria-label="Order">
    <button type="button" data-order="happened" aria-pressed="true">As it happened</button><button type="button" data-order="told" aria-pressed="false">As told in the book</button>
  </div>
  <div class="tl-row"><span id="tour-count" class="muted" role="status"></span><span class="tl-row-btns">
    <button class="write-btn" type="button" id="tour-motion" aria-pressed="true" hidden>Camera: moving</button></span></div>
  <p class="tour-nogl muted" id="tour-nogl" hidden>This browser can't draw the 3D, so here is the walkthrough as words and pictures.</p>
</div>
<aside class="tour-hud" id="tour-hud" aria-live="polite" hidden><p class="tour-hud-ch"></p><dl><dt>Where</dt><dd class="tour-hud-place"></dd><dt>Doing</dt><dd class="tour-hud-doing"></dd></dl></aside>
<div class="tour-routes" id="tour-routes">
{chr(10).join(sections)}
</div>
<noscript><p class="muted">The flythrough itself needs JavaScript. Everything it would show is written above.</p></noscript>"""
    return page("The Flythrough", body, active="flythrough",
                description="A scroll-driven camera flythrough of every group's route through The Legend Of Chris, planet to planet and down the hallways.",
                body_class="tour",
                head_extra=f'<link rel="stylesheet" href="{asset("timeline.css")}">\n<link rel="stylesheet" href="{asset("tour.css")}">\n',
                scripts=f'<script>window.LOC_TOUR={json.dumps(blob, ensure_ascii=False, separators=(",", ":"))};</script>\n'
                        f'<script src="{asset("tour.js")}"></script>\n<script src="{asset("tour3d.js")}"></script>\n'
                        '<script type="module">import * as THREE from "./smash/three.module.min.js"; window.THREE = THREE; '
                        'if (window.LOCTour) window.LOCTour.enable3d();</script>\n')


def render_book_html():
    """content/book.txt (hard-wrapped text from the PDF) as clean HTML: one <h1> per chapter, real paragraphs."""
    with open(os.path.join(ROOT, "content", "book.txt"), encoding="utf-8") as f:
        lines = f.read().replace("\x0c", "").split("\n")
    out = []
    for slug, printed, _short, _a, last in manifest.CHAPTERS:
        out.append(f'<h1 id="{slug}">{html.escape(printed)}</h1>')
        if slug in BOOK_SUBTITLES:
            out.append(f'<h2 class="ql-align-center">{html.escape(BOOK_SUBTITLES[slug])}</h2>')
        para, verse = [], []

        def flush():
            if para:
                out.append(f"<p>{html.escape(' '.join(para))}</p>")
                para.clear()
            if verse:
                out.append("<p>" + "<br>".join(html.escape(v) for v in verse) + "</p>")
                verse.clear()

        body = [l.strip() for l in lines[BOOK_BODY_START[slug] - 1:last]]
        i, keep_going = 0, False
        while i < len(body):
            s = body[i]
            nxt = body[i + 1] if i + 1 < len(body) else ""
            if not s:
                if not keep_going:
                    flush()
                i += 1
                continue
            keep_going = False
            if i == 0 and re.match(r"^[A-Z]\s{3,}\w", s):     # the drop cap: "W         hy do we believe"
                s = re.sub(r"^([A-Z])\s+", r"\1", s)
                keep_going = True
            if s.lstrip("“").startswith(VERIZON.lstrip("“")):                         # the sacred plan, always set apart
                flush()
                quote = [s]
                if not s.endswith("”") and nxt:
                    quote.append(nxt)
                    i += 1
                out.append(f'<p class="ql-align-center"><strong>{html.escape(" ".join(quote))}</strong></p>')
                i += 1
                continue
            if len(s) < 20 and (verse or (len(nxt) < 20 and nxt)):   # a little list, e.g. the Goober Gang
                if para:
                    flush()
                verse.append(s)
                i += 1
                continue
            if verse:
                flush()
            if not para and len(body[i]) and lines[BOOK_BODY_START[slug] - 1 + i].startswith(" " * 12) and not nxt:
                out.append(f'<p class="ql-align-center"><em>{html.escape(s)}</em></p>')   # "(This is a Flashback)"
                i += 1
                continue
            para.append(s)
            # A short line that ends a sentence ends the paragraph, unless the sentence carries on.
            if len(s) < 48 and re.search(r"[.…”\"!?)]$", s) and not re.match(r"^[a-z]", nxt):
                flush()
            i += 1
        flush()
    return "\n".join(out)


def render_read(book_html):
    chapters = json.dumps([[s, p] for s, p, *_ in manifest.CHAPTERS], ensure_ascii=False)
    body = f"""
<div class="read-actions">
  <button id="notify-btn" class="write-btn" type="button" aria-pressed="false" hidden>🔔 Notify me</button>
  <a class="write-btn" href="write.html" title="Sign in to the writing room (author only)">✎ Write</a>
  <p id="notify-msg" class="notify-msg" role="status" hidden></p>
</div>
<div class="chapter-title read-title" aria-hidden="true"><span>The</span> <span>Legend</span> <span>Of</span> <span>Chris</span></div>
<h1 class="sr-title">The Legend Of Chris — the MASTER FILE</h1>
<figure class="read-cover"><img src="assets/chill-chris.png" alt="Chris, the chill dog from the cover of the MASTER FILE" width="215" height="234"></figure>
<p class="crumbs read-meta">The complete text of the MASTER FILE · <span id="book-updated">Original edition</span></p>
<nav class="toc book-toc" aria-label="Chapters"><div class="toc-head">Contents</div><ol id="book-toc"></ol></nav>
<article class="book" id="book">
{book_html}
</article>
<script>window.LOC_CHAPTERS={chapters};</script>"""
    return page("Read the MASTER FILE", body, active="read",
                description="The complete text of The Legend Of Chris, the MASTER FILE.",
                scripts=f'<script type="module" src="{asset("reader.js")}"></script>\n'
                        f'<script type="module" src="{asset("notify.js")}"></script>\n')


QUILL = "https://cdn.jsdelivr.net/npm/quill@2.0.3/dist"


def render_write():
    chapters = json.dumps([[s, p] for s, p, *_ in manifest.CHAPTERS], ensure_ascii=False)
    sidebar = """
<nav class="sidebar" aria-label="Outline">
  <div class="side-box outline-box">
    <div class="side-head">Outline</div>
    <ol class="outline" id="outline"><li class="muted">Headings show up here.</li></ol>
  </div>
  <div class="side-box">
    <div class="side-head">Wiki</div>
    <ul>
      <li><a href="read.html" target="_blank" rel="noopener">Published version ↗</a></li>
      <li><a href="index.html">Main Page</a></li>
    </ul>
  </div>
</nav>"""
    icon = lambda d: f'<svg viewBox="0 0 18 18"><path class="ql-stroke" fill="none" d="{d}"/></svg>'
    body = f"""
<section id="gate">
  <h1 class="title">Writing room</h1>
  <p class="crumbs">Where the MASTER FILE gets written. Only the author can sign in. Everyone else can <a href="read.html">read it here</a>.</p>
  <p id="gate-loading" class="muted">Loading…</p>
  <form id="signin" class="signin" hidden>
    <label>Email <input id="email" type="email" autocomplete="username" required></label>
    <label>Password <input id="password" type="password" autocomplete="current-password" required></label>
    <div class="signin-row"><button class="btn primary" type="submit">Sign in</button> <button class="linkish" type="button" id="forgot">Forgot password?</button></div>
    <p id="signin-msg" class="form-msg" role="status"></p>
  </form>
  <div id="setup" class="notice" hidden></div>
</section>

<section id="studio" hidden>
  <div class="studio-bar">
    <span id="save-state" class="save-state" role="status">Saved</span>
    <span id="words" class="muted"></span>
    <span class="studio-spacer"></span>
    <button id="import-btn" class="btn" type="button" title="Import a Word (.docx), Pages, HTML, Markdown or text file" aria-label="Import a file">⇪<span class="lbl"> Import</span></button>
    <details class="studio-menu export-menu" id="export-menu">
      <summary class="btn" title="Download the draft as Word, PDF, Rich Text, a web page, Markdown or plain text" aria-label="Export">⇩<span class="lbl"> Export</span> ▾</summary>
      <div class="menu-pop" id="export-pop"></div>
    </details>
    <input id="import-file" type="file" accept=".docx,.doc,.pages,.txt,.text,.md,.html,.htm" hidden>
    <button id="notes-btn" class="btn" type="button" aria-expanded="false" aria-controls="notes">✎ Notes</button>
    <details class="studio-menu">
      <summary class="btn" aria-label="More">More ▾</summary>
      <div class="menu-pop">
        <button type="button" data-act="history">Version history…</button>
        <button type="button" data-act="revert">Revert draft to published</button>
        <button type="button" data-act="import">Import the original book…</button>
        <button type="button" data-act="signout">Sign out</button>
      </div>
    </details>
    <button id="publish" class="btn primary" type="button">Publish</button>
  </div>
  <div id="conflict" class="notice conflict" hidden>This draft was just changed on another device.
    <button class="btn" type="button" id="take-theirs">Load that version</button>
    <button class="btn" type="button" id="keep-mine">Keep mine</button></div>
  <div id="toolbar" class="pages-toolbar">
    <span class="ql-formats">
      <button type="button" class="ql-undo" title="Undo">{icon("M5 7h7a4 4 0 0 1 0 8H8M5 7l3-3M5 7l3 3")}</button>
      <button type="button" class="ql-redo" title="Redo">{icon("M13 7H6a4 4 0 0 0 0 8h4M13 7l-3-3M13 7l-3 3")}</button>
    </span>
    <span class="ql-formats">
      <select class="ql-header" title="Paragraph style"><option value="1">Chapter title</option><option value="2">Heading</option><option value="3">Subheading</option><option selected>Body</option></select>
      <select class="ql-font" title="Font"><option selected>Comic Sans</option><option value="arial">Arial</option></select>
      <select class="ql-size" title="Size"><option value="small"></option><option selected></option><option value="large"></option><option value="huge"></option></select>
    </span>
    <span class="ql-formats">
      <button type="button" class="ql-bold" title="Bold"></button><button type="button" class="ql-italic" title="Italic"></button>
      <button type="button" class="ql-underline" title="Underline"></button><button type="button" class="ql-strike" title="Strikethrough"></button>
      <select class="ql-color" title="Text colour"></select><select class="ql-background" title="Highlight"></select>
    </span>
    <span class="ql-formats">
      <select class="ql-align" title="Alignment"></select>
      <button type="button" class="ql-list" value="ordered" title="Numbered list"></button><button type="button" class="ql-list" value="bullet" title="Bulleted list"></button>
      <button type="button" class="ql-indent" value="-1" title="Outdent"></button><button type="button" class="ql-indent" value="+1" title="Indent"></button>
    </span>
    <span class="ql-formats">
      <button type="button" class="ql-blockquote" title="Quote"></button><button type="button" class="ql-link" title="Link"></button>
      <button type="button" class="ql-image" title="Picture from a link"></button><button type="button" class="ql-clean" title="Clear formatting"></button>
    </span>
  </div>
  <div class="page-wrap"><div id="editor" class="book"></div></div>
  <div id="empty" class="empty-draft" hidden>
    <p><b>Your draft is empty.</b> Start from the original MASTER FILE, or start writing on a blank page.</p>
    <button class="btn primary" type="button" id="empty-import">Import the original book</button>
    <button class="btn" type="button" id="empty-blank">Blank page</button>
  </div>
</section>

<aside id="notes" class="notes" aria-label="Notes for later" hidden>
  <div class="notes-head">
    <b>Notes for later</b>
    <span id="notes-state" class="muted" role="status"></span>
    <span class="studio-spacer"></span>
    <button id="notes-new" class="btn primary" type="button">+ New note</button>
    <button id="notes-close" class="btn" type="button" aria-label="Close notes">✕</button>
  </div>
  <p class="muted notes-hint">Private to you. Ideas, jokes, continuity fixes, things to write next. Saved as you type; never shown to readers.</p>
  <ul id="notes-list" class="notes-list"></ul>
  <div id="notes-edit" class="notes-edit" hidden>
    <input id="notes-title" type="text" placeholder="Title" maxlength="120" aria-label="Note title">
    <textarea id="notes-text" placeholder="Write a note…" aria-label="Note text"></textarea>
    <div class="notes-row"><span id="notes-meta" class="muted"></span><span class="studio-spacer"></span>
      <button id="notes-del" class="btn" type="button">Delete note</button></div>
  </div>
</aside>

<dialog id="dlg" class="dlg"><form method="dialog">
  <h2 id="dlg-title"></h2><div id="dlg-body"></div>
  <div class="dlg-row"><button class="btn" value="cancel">Cancel</button> <button class="btn primary" id="dlg-ok" value="ok">OK</button></div>
</form></dialog>
<div id="toast" class="toast" role="status" hidden></div>
<script>window.LOC_CHAPTERS={chapters};</script>"""
    head = (f'<meta name="robots" content="noindex">\n<link rel="stylesheet" href="{QUILL}/quill.snow.css">\n'
            f'<link rel="stylesheet" href="{asset("editor.css")}">\n')
    scripts = f'<script src="{QUILL}/quill.js" defer></script>\n<script type="module" src="{asset("editor.js")}"></script>\n'
    return page("Writing room", body, description="", page_no=0, head_extra=head, scripts=scripts,
                sidebar=sidebar, body_class="writing")


# ----------------------------------------------------------------- build
def copy_smash():
    """Super Smash Ballers lives in its own folder (site/smash/) so the *.html wipe above never touches it."""
    src, out = os.path.join(ROOT, "build", "smash"), os.path.join(SITE, "smash")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    for path in sorted(glob.glob(os.path.join(src, "*.js")) + glob.glob(os.path.join(src, "*.html")) + glob.glob(os.path.join(src, "*.txt"))):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        if path.endswith(".html"):
            text = re.sub(r'src="([\w-]+\.js)"', lambda m: f'src="{m.group(1)}?v={VERSION}"', text)
        with open(os.path.join(out, os.path.basename(path)), "w", encoding="utf-8") as f:
            f.write(text)


def main():
    entries = load_entries()
    clash = RESERVED & set(entries)
    assert not clash, clash
    R = Renderer(entries)

    os.makedirs(os.path.join(SITE, "assets"), exist_ok=True)
    for f in glob.glob(os.path.join(SITE, "*.html")):
        os.remove(f)
    img_out = os.path.join(SITE, "assets", "img")
    shutil.rmtree(img_out, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "content", "images"), img_out)
    make_thumbs(img_out)
    maps_out = os.path.join(SITE, "assets", "maps")
    shutil.rmtree(maps_out, ignore_errors=True)
    os.makedirs(maps_out)
    for m in MAPS:
        shutil.copyfile(os.path.join(ROOT, "content", "maps", m["file"]), os.path.join(maps_out, m["file"]))
    for name in ("style.css", "wiki.js", "phone.css", "phone.js", "editor.css", "book.js", "reader.js", "docx.js", "editor.js", "notify.js", "firebase-config.js",
                 "timeline.css", "timeline.js", "timeline-live.js", "tour.css", "tour.js", "tour3d.js"):
        with open(os.path.join(ROOT, "build", name), encoding="utf-8") as f:
            text = f.read()
        if name.endswith(".js"):
            text = re.sub(r'from "\./([\w-]+\.js)"', lambda m: f'from "./{m.group(1)}?v={VERSION}"', text)
            text = text.replace("__LOC_VERSION__", VERSION)
        with open(os.path.join(SITE, "assets", name), "w", encoding="utf-8") as f:
            f.write(text)
    copy_smash()
    for png in glob.glob(os.path.join(ROOT, "build", "app-*.png")):   # app icons for the iPhone 3G
        shutil.copyfile(png, os.path.join(SITE, "assets", os.path.basename(png)))
    for png in glob.glob(os.path.join(ROOT, "build", "icon-*.png")):  # Home Screen / notification icons
        shutil.copyfile(png, os.path.join(SITE, "assets", os.path.basename(png)))
    # The notification worker lives at the top of the site so it covers every page.
    with open(os.path.join(ROOT, "build", "notify-sw.js"), encoding="utf-8") as f:
        sw = f.read()
    with open(os.path.join(SITE, "notify-sw.js"), "w", encoding="utf-8") as f:
        f.write(sw)
    with open(os.path.join(SITE, "manifest.webmanifest"), "w", encoding="utf-8") as f:
        f.write(json.dumps({
            "name": "The Legend Of Chris Wiki", "short_name": "Legend Of Chris",
            "description": "The fan wiki for The Legend Of Chris, and the complete MASTER FILE.",
            "start_url": "read.html", "scope": "./", "display": "standalone",
            "background_color": "#ffffff", "theme_color": "#ffffff",
            "icons": [{"src": "assets/icon-192.png", "sizes": "192x192", "type": "image/png"},
                      {"src": "assets/icon-512.png", "sizes": "512x512", "type": "image/png"},
                      {"src": "assets/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
        }, indent=2) + "\n")
    with open(os.path.join(SITE, "version.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"v": VERSION}) + "\n")

    random.seed(1)
    articles = {}
    for slug, e in entries.items():
        articles[slug] = render_article(e, R, entries)

    for slug, body in articles.items():
        e = entries[slug]
        bl = sorted(R.backlinks.get(slug, set()) - {slug}, key=lambda s: entries[s]["title"].lower())
        bl = [b for b in bl if b in entries]
        if bl:
            block = ('<details class="meta backlinks"><summary>What links here (' + str(len(bl)) + ')</summary><ul class="chips">'
                     + "".join(f'<li><a href="{b}.html">{html.escape(entries[b]["title"])}</a></li>' for b in bl)
                     + "</ul></details>")
        else:
            block = '<p class="orphan muted">No pages link here. This article is an orphan, like Plankton.</p>'
        if slug in PHONE_PAGES:
            block = ('<p class="phone-cta"><button class="phone-open" type="button">Turn on the iPhone 3G</button> '
                     '<span class="muted">MySpace v1.3.3 and Twitter: Bluebird Variant are installed.</span></p>' + block)
        body = body.replace("<!--BACKLINKS-->", block)
        with open(os.path.join(SITE, f"{slug}.html"), "w", encoding="utf-8") as f:
            f.write(page(e["title"], body, active=slug if slug in CHAPTER_ORDER else e["category"],
                         description=plain(e.get("lead", ""), 150)))

    for c, n, d in CATEGORIES:
        with open(os.path.join(SITE, f"category-{c}.html"), "w", encoding="utf-8") as f:
            f.write(render_category(c, n, d, entries))
    with open(os.path.join(SITE, "all-pages.html"), "w", encoding="utf-8") as f:
        f.write(render_all(entries))
    with open(os.path.join(SITE, "random.html"), "w", encoding="utf-8") as f:
        f.write(render_random(entries))
    with open(os.path.join(SITE, "playlist.html"), "w", encoding="utf-8") as f:
        f.write(render_playlist())
    with open(os.path.join(SITE, "timeline.html"), "w", encoding="utf-8") as f:
        f.write(render_timeline(entries, R))
    with open(os.path.join(SITE, "maps.html"), "w", encoding="utf-8") as f:
        f.write(render_maps(entries))
    if TOUR and GROUPS:
        with open(os.path.join(SITE, "flythrough.html"), "w", encoding="utf-8") as f:
            f.write(render_flythrough(entries, R))
    book_html = render_book_html()
    with open(os.path.join(SITE, "assets", "book-import.html"), "w", encoding="utf-8") as f:
        f.write(book_html + "\n")
    with open(os.path.join(SITE, "read.html"), "w", encoding="utf-8") as f:
        f.write(render_read(book_html))
    with open(os.path.join(SITE, "write.html"), "w", encoding="utf-8") as f:
        f.write(render_write())
    with open(os.path.join(SITE, "index.html"), "w", encoding="utf-8") as f:
        idx_html = render_index(entries, R)
        f.write(idx_html)
    # Artifact variant of the main page: the publisher adds its own document skeleton.
    head = idx_html.split("<head>", 1)[1].split("</head>", 1)[0]
    head = re.sub(r'<meta (charset|name="viewport")[^>]*>\n?', "", head)
    bodyhtml = idx_html.split("<body>", 1)[1].split("</body>", 1)[0]
    with open(os.path.join(ROOT, "build", "artifact-index.html"), "w", encoding="utf-8") as f:
        f.write(head.strip() + "\n" + bodyhtml.strip() + "\n")

    index = {s: [e["title"], CAT_NAME[e["category"]], plain(e.get("subtitle") or e.get("lead", ""), 90),
                 " ".join(str(v) for k, v in (e.get("infobox") or {}).items() if "alias" in k.lower() or "name" in k.lower())]
             for s, e in entries.items()}
    with open(os.path.join(SITE, "assets", "featured.js"), "w", encoding="utf-8") as f:
        f.write("window.LOC_FEATURED=" + json.dumps(featured_pool(entries, R), ensure_ascii=False) + ";")
    with open(os.path.join(SITE, "assets", "search-index.js"), "w", encoding="utf-8") as f:
        f.write("window.LOC_INDEX=" + json.dumps(index, ensure_ascii=False) + ";")

    stubs = [s for s, e in entries.items() if e.get("stub")]
    print(f"built {len(entries)} articles + {len(CATEGORIES)} categories; stubs={len(stubs)}; redlinks={sorted(R.redlinks)}")
    import subprocess   # The Epic of Vinny Wiki (site/epic-of-vinny/) has its own generator
    subprocess.run([sys.executable, os.path.join(ROOT, "teov", "build.py")], check=True)
    stamp_pictures()
    if stubs:
        print("stubs:", ", ".join(stubs))


def stamp_pictures():
    """Give every link to a picture a fingerprint of the file, e.g. assets/img/chris-1.png?h=3f9a1c20.
    A replaced picture keeps its file name, so without this a browser goes on showing the copy it already
    has. With it, a changed picture gets a new address and an unchanged one keeps its old one (and stays
    cached). Runs over both wikis' pages after they are written."""
    import hashlib
    img_root = os.path.join(SITE, "assets", "img")
    sums = {}

    def fingerprint(rel):
        if rel not in sums:
            path = os.path.join(img_root, rel)
            sums[rel] = hashlib.sha1(open(path, "rb").read()).hexdigest()[:8] if os.path.isfile(path) else None
        return sums[rel]

    pat = re.compile(r'(assets/img/((?:t/)?[\w.%-]+\.(?:png|jpe?g|webp|gif)))(\?h=[0-9a-f]+)?')

    def sub(m):
        h = fingerprint(m.group(2))
        return f"{m.group(1)}?h={h}" if h else m.group(0)
    pages = glob.glob(os.path.join(SITE, "*.html")) + glob.glob(os.path.join(SITE, "epic-of-vinny", "*.html"))
    for path in pages:
        text = open(path, encoding="utf-8").read()
        new = pat.sub(sub, text)
        if new != text:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new)


if __name__ == "__main__":
    main()
