#!/usr/bin/env python3
"""Checks every public page the way a search engine reads it: no browser, no network.

Run:  python3 tests/seo.test.py
Covers: title and description (length, unique), one h1, language, canonical, hreflang (both ways),
JSON-LD (valid, references resolve, FAQ text matches the page), internal links and #anchors,
sitemap.xml, robots.txt, and that each page can be reached from its homepage.
"""
import html, json, pathlib, re, sys, xml.etree.ElementTree as ET
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from site_common import NOINDEX_PAGES, PAGES, SITE, alternates  # noqa: E402

# Titles asked for word for word, outside the 50-60 range.
TITLE_EXCEPTIONS = {"Free CDCP Calculator for Dental Clinics in Canada | SSS Marketing"}
PASS, FAIL = 0, []


def ok(name, cond, detail=""):
    global PASS
    if cond:
        PASS += 1
    else:
        FAIL.append(f"{name}  {detail}")


class Page(HTMLParser):
    VOID = {"meta", "link", "img", "br", "input", "hr", "source", "path", "circle", "rect"}

    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.lang = self.title = self.desc = self.canonical = self.robots = None
        self.alts, self.links, self.ids, self.imgs, self.h1, self.ld = {}, [], set(), [], [], []
        self.titles = self.descs = self.canonicals = 0
        self._cap, self._buf = None, []
        self.feed(text)

    def handle_starttag(self, tag, a):
        a = dict(a)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "meta" and a.get("name") == "description":
            self.desc = a.get("content"); self.descs += 1
        elif tag == "meta" and a.get("name") == "robots":
            self.robots = a.get("content")
        elif tag == "link":
            if a.get("rel") == "canonical":
                self.canonical = a.get("href"); self.canonicals += 1
            elif a.get("rel") == "alternate" and a.get("hreflang"):
                self.alts[a["hreflang"]] = a.get("href")
            elif a.get("href"):
                self.links.append(("link", a["href"], a))
        elif tag == "a" and a.get("href") is not None:
            self.links.append(("a", a["href"], a))
        elif tag in ("script", "img") and a.get("src"):
            self.links.append((tag, a["src"], a))
        if tag == "img":
            self.imgs.append(a)
        if tag == "h1" or tag == "title" or (tag == "script" and a.get("type") == "application/ld+json"):
            if tag == "title" and self.titles:
                return      # <title> inside an svg
            self._cap, self._buf = tag, []

    def handle_data(self, d):
        if self._cap:
            self._buf.append(d)

    def handle_endtag(self, tag):
        if tag != self._cap:
            return
        t = "".join(self._buf)
        if tag == "title":
            self.title = t; self.titles += 1
        elif tag == "h1":
            self.h1.append(" ".join(t.split()))
        else:
            self.ld.append(t)
        self._cap = None


def file_of(path):
    path = path.split("#")[0].split("?")[0]
    f = ROOT / path.lstrip("/")
    return f / "index.html" if path.endswith("/") else f


def squash(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\u00a0", " ").replace("’", "'").split())


paths = [r[lg] for r in PAGES for lg in ("fr", "en") if r.get(lg)]
campaign = [r[lg] for r in NOINDEX_PAGES for lg in ("fr", "en") if r.get(lg)]
raw, pages = {}, {}
for p in paths + campaign:
    f = file_of(p)
    ok(p + ": file exists", f.is_file())
    if f.is_file():
        raw[p] = f.read_text(encoding="utf-8"); pages[p] = Page(raw[p])
french = {r["fr"] for r in PAGES + NOINDEX_PAGES if r.get("fr")}

for p, d in pages.items():
    indexed = p in paths
    n = len(d.title or "")
    ok(p + ": one title, one description, one canonical", (d.titles, d.descs, d.canonicals) == (1, 1, 1), (d.titles, d.descs, d.canonicals))
    if indexed:
        ok(p + ": title 50-60 characters", 50 <= n <= 60 or d.title in TITLE_EXCEPTIONS, f"{n}: {d.title}")
        ok(p + ": description 140-155 characters", 140 <= len(d.desc or "") <= 155, f"{len(d.desc or '')}: {d.desc}")
        ok(p + ": can be indexed", "noindex" not in (d.robots or ""))
    else:
        ok(p + ": campaign page stays out of Google", "noindex" in (d.robots or ""))
    ok(p + ": exactly one h1", len(d.h1) == 1 and d.h1[0], d.h1)
    ok(p + ": html lang", d.lang == ("fr-CA" if p in french else "en-CA"), d.lang)
    ok(p + ": canonical points at itself", d.canonical == SITE + p, d.canonical)
    ok(p + ": hreflang as listed", d.alts == dict(alternates(p)), d.alts)
    ok(p + ": lists itself in hreflang", SITE + p in d.alts.values())
    ok(p + ": has x-default", "x-default" in d.alts)
    for code, url in d.alts.items():
        q = url[len(SITE):]
        ok(f"{p}: {code} links back", q in pages and pages[q].alts == d.alts, url)
    ok(p + ": og:url and og:image", f'<meta property="og:url" content="{SITE}{p}">' in raw[p] and 'property="og:image"' in raw[p])
    ok(p + ": every image has an alt attribute", all("alt" in i for i in d.imgs))

    # JSON-LD
    ids, refs, types, faqs = set(), set(), set(), []

    def walk(o):
        if isinstance(o, dict):
            if set(o) == {"@id"}:
                refs.add(o["@id"])
            elif "@id" in o:
                ids.add(o["@id"])
            if "@type" in o:
                types.add(o["@type"])
                if o["@type"] == "FAQPage":
                    faqs.extend(o["mainEntity"])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    for block in d.ld:
        try:
            walk(json.loads(block))
        except ValueError as e:
            ok(p + ": JSON-LD is valid JSON", False, e)
    if indexed:
        ok(p + ": has JSON-LD for the company", "ProfessionalService" in types, types)
        ok(p + ": JSON-LD references resolve", refs <= ids, refs - ids)
        body = squash(re.sub(r"<(script|style)\b.*?</\1>", "", raw[p][raw[p].index("<body"):], flags=re.S))
        for q in faqs:
            ok(p + ": FAQ question is on the page", squash(q["name"]) in body, q["name"])
            ok(p + ": FAQ answer is on the page", re.sub(r"\s", "", squash(q["acceptedAnswer"]["text"])) in re.sub(r"\s", "", body), q["acceptedAnswer"]["text"][:70])
        if p in ("/", "/en/"):
            ok(p + ": home FAQ marked up", len(faqs) >= 8, len(faqs))
            o = next(n for b in d.ld for n in json.loads(b).get("@graph", []) if n["@type"] == "ProfessionalService")
            ok(p + ": company data", o["name"] == "SSS Marketing" and "SSS Dental Marketing Canada" in o["alternateName"] and o["address"]["addressRegion"] == "QC"
               and len(o["areaServed"]) == 5 and o["contactPoint"]["availableLanguage"] == ["English", "French"], o)
        if p in ("/rcsd/", "/calculateur-rcsd/", "/cdcp-calculator/", "/en/cdcp-calculator-for-clinics/"):
            ok(p + ": WebApplication", "WebApplication" in types, types)

    # links
    for tag, href, a in d.links:
        if href.startswith(SITE):
            href = href[len(SITE):] or "/"
        if re.match(r"(https?:|mailto:|tel:|data:)", href):
            if tag == "a" and a.get("target") == "_blank":
                ok(p + ": new-tab link has rel=noopener", "noopener" in (a.get("rel") or ""), href)
            continue
        path, _, frag = href.partition("#")
        path = path.split("?")[0]
        ok(p + ": link is root-relative", not path or path.startswith("/"), href)
        target = p if not path else path
        f = file_of(target)
        ok(p + ": link works", f.is_file(), href)
        ok(p + ": link skips the /cdcp/ redirect", target != "/cdcp/", href)
        if frag and tag == "a" and f.is_file() and f.suffix == ".html":
            ids_there = pages[target].ids if target in pages else Page(f.read_text(encoding="utf-8")).ids
            ok(p + ": #anchor exists", frag in ids_there, href)

for what, get in (("title", lambda d: d.title), ("description", lambda d: d.desc), ("h1", lambda d: d.h1[0])):
    seen = {}
    for p in paths:
        seen.setdefault(get(pages[p]), []).append(p)
    ok(f"every {what} is unique", all(len(v) == 1 for v in seen.values()), [v for v in seen.values() if len(v) > 1])

# every page is reachable from its own homepage, in two clicks or fewer
for home in ("/", "/en/"):
    seen, layer = {home}, {home}
    for _ in range(2):
        layer = {h.split("#")[0].split("?")[0] for p in layer for t, h, _a in pages[p].links if t == "a"} & set(paths) - seen
        seen |= layer
    mine = {p for p in paths if (p in french) == (home == "/")}
    ok(home + ": reaches every page in its language within two clicks", mine <= seen, mine - seen)

# sitemap and robots
ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "x": "http://www.w3.org/1999/xhtml"}
urls = ET.parse(ROOT / "sitemap.xml").getroot().findall("s:url", ns)
ok("sitemap lists every public page once, and nothing else", sorted(u.find("s:loc", ns).text for u in urls) == sorted(SITE + p for p in paths))
for u in urls:
    loc = u.find("s:loc", ns).text
    alts = {x.get("hreflang"): x.get("href") for x in u.findall("x:link", ns)}
    ok(f"sitemap {loc}: same hreflang as the page", alts == dict(alternates(loc[len(SITE):])), alts)
    ok(f"sitemap {loc}: lastmod is a date", re.fullmatch(r"\d{4}-\d\d-\d\d", u.find("s:lastmod", ns).text or ""))
robots = (ROOT / "robots.txt").read_text()
ok("robots.txt names the sitemap", f"Sitemap: {SITE}/sitemap.xml" in robots)
blocked = re.findall(r"^Disallow:\s*(\S+)", robots, re.M)
ok("robots.txt blocks no public page", "/" not in blocked and not [p for p in paths for b in blocked if p.startswith(b)], blocked)

# old address
old = (ROOT / "cdcp" / "index.html").read_text()
ok("/cdcp/ sends visitors to the new page and keeps their campaign tags", 'location.replace("/en/cdcp-calculator-for-clinics/"+location.search+location.hash)' in old
   and 'http-equiv="refresh" content="0; url=/en/cdcp-calculator-for-clinics/"' in old and f'rel="canonical" href="{SITE}/en/cdcp-calculator-for-clinics/"' in old)

print("PASS", PASS, "FAIL", len(FAIL))
for f in FAIL:
    print("  ✗", f)
sys.exit(1 if FAIL else 0)
