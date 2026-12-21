#!/usr/bin/env python3
"""Builds the service, city, price-guide and clinic-calculator pages.

Content:  tools/pages_en.py and tools/pages_fr.py
Look:     tools/site_common.py (page shell) and tools/page.css
Run:      python3 tools/build_pages.py   (or build_all.py for the whole site)
"""
import pages_en, pages_fr
from site_common import (ORG_ID, SITE, breadcrumbs, cta_html, esc, faq_html, faqpage, french, org_ref, section_html, shell, webapp,
                         webpage, website, write)

MODIFIED = "2026-12-21"
PUBLISHED = "2026-12-21"

T = {"en": {"faq": "Questions", "book": "Book a demo", "related": "Keep reading", "related_title": "Where to go next.", "sources": "Sources", "root": "/en/"},
     "fr": {"faq": "Questions", "book": "Réserver une démo", "related": "À lire aussi", "related_title": "La suite.", "sources": "Sources", "root": "/"}}


def service_node(c, lang):
    area = [{"@type": t, "name": n} for t, n in c.get("area", [])] or [{"@type": "Country", "name": "Canada"}]
    return {"@type": "Service", "@id": SITE + c["path"] + "#service", "name": c["service"], "serviceType": c["service"], "url": SITE + c["path"],
            "description": c["desc"], "provider": {"@id": ORG_ID}, "areaServed": area,
            "audience": {"@type": "Audience", "audienceType": "Cliniques dentaires" if lang == "fr" else "Dental clinics"},
            "availableChannel": {"@type": "ServiceChannel", "serviceUrl": SITE + ("/#contact" if lang == "fr" else "/en/#contact"),
                                 "availableLanguage": ["English", "French"]},
            "offers": {"@type": "Offer", "price": "450", "priceCurrency": "CAD", "url": SITE + ("/tarifs/" if lang == "fr" else "/en/pricing/"),
                       "priceSpecification": {"@type": "UnitPriceSpecification", "price": "450", "priceCurrency": "CAD", "unitCode": "MON",
                                              "unitText": "par mois, par clinique" if lang == "fr" else "per month, per clinic"}}}


def article_node(c, lang):
    return {"@type": "Article", "@id": SITE + c["path"] + "#article", "headline": (c["h1"] + " " + c.get("h1_em", "")).strip(),
            "description": c["desc"], "inLanguage": lang + "-CA", "datePublished": PUBLISHED, "dateModified": MODIFIED,
            "image": SITE + "/og-image.png", "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID},
            "mainEntityOfPage": {"@id": SITE + c["path"] + "#page"}}


def build(c, lang):
    t, path = T[lang], c["path"]
    crumbs = [("SSS", t["root"]), (c["crumb"], path)]
    main = {"service": lambda: service_node(c, lang), "city": lambda: service_node(c, lang), "article": lambda: article_node(c, lang),
            "app": lambda: webapp(path, lang, c["app_name"], c["desc"], c["app_audience"])}[c["type"]]()
    nodes = [webpage(path, lang, c["title"], c["desc"], MODIFIED, mainEntity={"@id": main["@id"]}, breadcrumb={"@id": SITE + path + "#crumbs"}),
             main, breadcrumbs(path, crumbs), org_ref(), website(), faqpage(path, c["faq"])]

    book = c["book"]
    sections = [section_html(i + 1, s) for i, s in enumerate(c["sections"])]
    n = len(sections) + 1
    tone = lambda i: "section--surface-b" if i % 2 else "section--paper"
    sections.append(f"""<section class="section {tone(n)}" id="faq" aria-labelledby="faqTitle">
  <div class="section-rule"></div>
  <div class="container">
    <div class="section-head fade-in"><span>{esc(t['faq'])}</span></div>
    <h2 class="section-title fade-in d1" id="faqTitle">{esc(c['faq_title'])}</h2>
    <div class="faq fade-in d2">
{faq_html(c['faq'])}
    </div>
{cta_html(c['cta'], book, t['book'])}
  </div>
</section>""")
    cards = "".join(f'<a href="{h}"><strong>{esc(n_)}</strong><span>{esc(d)}</span></a>' for h, n_, d in c["related"])
    extra = ""
    if c.get("sources"):
        extra += f'\n    <div class="sources">\n      <h2>{esc(t["sources"])}</h2>\n      <ul>' + "".join(
            f'<li><a href="{u}" target="_blank" rel="noopener">{esc(n_)}</a></li>' for n_, u in c["sources"]) + "</ul>"
        extra += f'\n      <p class="disclaimer">{esc(c["disclaimer"])}</p>\n    </div>'
    sections.append(f"""<section class="section {tone(n + 1)}" id="more" aria-labelledby="moreTitle">
  <div class="section-rule"></div>
  <div class="container">
    <div class="section-head fade-in"><span>{esc(t['related'])}</span></div>
    <h2 class="section-title fade-in d1" id="moreTitle">{esc(t['related_title'])}</h2>
    <div class="related fade-in">{cards}</div>{extra}
  </div>
</section>""")
    return shell(dict(c, lang=lang, crumbs=crumbs, nodes=nodes, body="\n\n".join(sections), generator="tools/build_pages.py",
                      widget=any("widget" in s for s in c["sections"]), hero_cta=c.get("hero_cta", (book, t["book"]))))


# Old address -> new address. The old one is on emails, clinic sites and social posts, so it must keep working.
REDIRECTS = {"/cdcp/": "/en/cdcp-calculator-for-clinics/"}


def redirect(to):
    """GitHub Pages can't send a 301. An instant refresh plus the canonical is what Google accepts in its place.
    The script runs first and keeps the campaign tags (utm_...) and the #anchor."""
    return f"""<!doctype html>
<html lang="en-CA">
<!-- GENERATED by tools/build_pages.py. Do not edit by hand. -->
<head>
<meta charset="utf-8">
<title>This page has moved | SSS Marketing</title>
<script>location.replace("{to}"+location.search+location.hash);</script>
<meta http-equiv="refresh" content="0; url={to}">
<link rel="canonical" href="{SITE}{to}">
<meta name="viewport" content="width=device-width,initial-scale=1">
</head>
<body>
<p>This page has moved: <a href="{to}">the CDCP calculator for dental clinics</a>.</p>
</body>
</html>
"""


def main():
    for c in pages_en.PAGES:
        write(c["path"], build(dict(c, book=pages_en.BOOK), "en"))
    for c in pages_fr.PAGES:
        write(c["path"], build(dict(french(c), book=pages_fr.BOOK), "fr"))
    for old, new in REDIRECTS.items():
        write(old, redirect(new))


if __name__ == "__main__":
    main()
