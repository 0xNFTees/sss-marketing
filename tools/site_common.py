"""Shared by every page builder in tools/: which pages exist, how they pair up between
French and English, the company's structured data, and the page shell.

Change something here, then run:  python3 tools/build_all.py
"""
import hashlib, html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://sss.marketing"
# Changes with the file, so browsers fetch the new calculator as soon as it is published.
EMBED_V = hashlib.md5((ROOT / "embed" / "index.js").read_bytes()).hexdigest()[:8]


def set_embed_version(s):
    return re.sub(r"/embed/index\.js\?v=[0-9a-f]+", "/embed/index.js?v=" + EMBED_V, s)


# --------------------------------------------------------------------------
# Pages Google may index. Each row is one page and its translation, if it has one.
# hreflang and sitemap.xml are both written from this list, so they cannot disagree.
# --------------------------------------------------------------------------
PAGES = [
    {"fr": "/", "en": "/en/", "priority": "1.0"},
    {"fr": "/tarifs/", "en": "/en/pricing/", "priority": "0.9"},
    {"fr": "/google-ads-dentistes/", "en": "/en/google-ads-for-dentists/", "priority": "0.9"},
    {"fr": "/seo-local-dentistes/", "en": "/en/dental-local-seo/", "priority": "0.9"},
    {"fr": "/seo-multi-succursales-dentaire/", "en": "/en/multi-location-dental-seo/", "priority": "0.8"},
    {"fr": "/agence-marketing-dentaire-montreal/", "en": "/en/dental-marketing-montreal/", "priority": "0.8"},
    {"en": "/en/dental-marketing-toronto-ontario/", "priority": "0.8"},
    {"en": "/en/dental-marketing-vancouver-bc/", "priority": "0.8"},
    {"en": "/en/dental-marketing-calgary-alberta/", "priority": "0.8"},
    {"fr": "/prix-marketing-dentaire-quebec/", "en": "/en/dental-marketing-cost-canada/", "priority": "0.9"},
    {"fr": "/rcsd/", "en": "/en/cdcp-calculator-for-clinics/", "priority": "0.9"},
    {"fr": "/calculateur-rcsd/", "en": "/cdcp-calculator/", "priority": "0.9"},
]
# Campaign pages: linked from emails only, kept out of Google and out of the sitemap.
NOINDEX_PAGES = [{"fr": "/fetes/", "en": "/en/holidays/"}]


def alternates(path):
    """[(hreflang, absolute url)] for a page, itself included. x-default is the English page."""
    for row in PAGES + NOINDEX_PAGES:
        if path in (row.get("fr"), row.get("en")):
            out = [(code, SITE + row[lg]) for lg, code in (("fr", "fr-CA"), ("en", "en-CA")) if row.get(lg)]
            return out + [("x-default", SITE + (row.get("en") or row["fr"]))]
    raise KeyError(path + " is not listed in PAGES")


def twin(path, lang):
    """Path of the same page in `lang`, or None."""
    for row in PAGES + NOINDEX_PAGES:
        if path in (row.get("fr"), row.get("en")):
            return row.get(lang)


def head_links(path):
    """Canonical and hreflang tags."""
    out = [f'<link rel="canonical" href="{SITE}{path}">']
    out += [f'<link rel="alternate" hreflang="{code}" href="{url}">' for code, url in alternates(path)]
    return "\n".join(out)


def set_head_links(s, path):
    """Replaces the canonical and hreflang tags of a finished page."""
    s = re.sub(r'<link rel="alternate" hreflang="[^>]*>\s*', "", s)
    s, n = re.subn(r'<link rel="canonical" href="[^"]*">\n?', lambda m: head_links(path) + "\n", s, count=1)
    assert n == 1, ("no canonical", path)
    return s


# --------------------------------------------------------------------------
# Structured data
# --------------------------------------------------------------------------
# Public profiles that belong to SSS (Google Business Profile, Clutch, LinkedIn...).
# Add the real URL once the profile is live, e.g. "https://clutch.co/profile/...".
# While the list is empty, `sameAs` is left out: a made-up URL would do harm.
SAME_AS = []

ORG_ID = SITE + "/#org"
WEBSITE_ID = SITE + "/#website"
ALT_NAMES = ["SSS Dental Marketing Canada", "SSS"]


def org(lang):
    fr = lang == "fr"
    d = {
        "@type": "ProfessionalService",
        "@id": ORG_ID,
        "name": "SSS Marketing",
        "alternateName": ALT_NAMES,
        "url": SITE + "/",
        "logo": SITE + "/logo-mark@3x.png",
        "image": SITE + "/og-image.png",
        "description": ("Agence de marketing pour cliniques dentaires partout au Canada : Google Ads, SEO local, avis Google et calculateur RCSD. "
                        "Un seul prix, 450 $ par mois par clinique." if fr else
                        "Marketing agency for dental clinics across Canada: Google Ads, local SEO, Google reviews and a CDCP calculator. "
                        "One price, $450 per month per clinic."),
        "email": "info@sss.marketing",
        "address": {"@type": "PostalAddress", "addressLocality": "Montréal" if fr else "Montreal", "addressRegion": "QC", "addressCountry": "CA"},
        "areaServed": [{"@type": "Country", "name": "Canada"}] + [
            {"@type": "AdministrativeArea", "name": n}
            for n in (("Québec", "Ontario", "Colombie-Britannique", "Alberta") if fr else ("Quebec", "Ontario", "British Columbia", "Alberta"))],
        "knowsLanguage": ["en-CA", "fr-CA"],
        "contactPoint": {"@type": "ContactPoint", "contactType": "sales", "email": "info@sss.marketing", "areaServed": "CA",
                         "availableLanguage": ["English", "French"]},
        "priceRange": "450 $ CA par mois par clinique" if fr else "CA$450 per month per clinic",
        "founder": {"@type": "Person", "name": "Hamza A.", "jobTitle": "Fondateur" if fr else "Founder"},
        "knowsAbout": ["Dental marketing", "Google Ads", "Performance Max", "Local SEO", "Google Business Profile",
                       "Canadian Dental Care Plan (CDCP)"],
        "makesOffer": {
            "@type": "Offer", "name": "Forfait mensuel par clinique" if fr else "Monthly plan, per clinic",
            "price": "450", "priceCurrency": "CAD", "url": SITE + ("/tarifs/" if fr else "/en/pricing/"),
            "priceSpecification": {"@type": "UnitPriceSpecification", "price": "450", "priceCurrency": "CAD", "unitCode": "MON",
                                   "unitText": "par mois, par clinique" if fr else "per month, per clinic"},
            "description": ("Gestion Google par clinique, facturée au mois. Le budget publicitaire Google est en sus, facturé au coût." if fr else
                            "Google management per clinic, billed monthly. The Google ad budget is extra, billed at cost."),
        },
    }
    if SAME_AS:
        d["sameAs"] = SAME_AS
    return d


def org_ref():
    """Enough of the company for a page that is not a homepage; same @id, so Google joins them."""
    return {"@type": "ProfessionalService", "@id": ORG_ID, "name": "SSS Marketing", "alternateName": ALT_NAMES, "url": SITE + "/",
            "logo": SITE + "/logo-mark@3x.png", "image": SITE + "/og-image.png", "email": "info@sss.marketing",
            "address": {"@type": "PostalAddress", "addressLocality": "Montréal", "addressRegion": "QC", "addressCountry": "CA"}}


def website():
    return {"@type": "WebSite", "@id": WEBSITE_ID, "url": SITE + "/", "name": "SSS Marketing", "alternateName": ALT_NAMES,
            "inLanguage": ["fr-CA", "en-CA"], "publisher": {"@id": ORG_ID}}


def webpage(path, lang, title, desc, modified, **extra):
    return {"@type": "WebPage", "@id": SITE + path + "#page", "url": SITE + path, "name": title, "description": desc,
            "inLanguage": lang + "-CA", "dateModified": modified, "isPartOf": {"@id": WEBSITE_ID}, "publisher": {"@id": ORG_ID}, **extra}


def breadcrumbs(path, crumbs):
    return {"@type": "BreadcrumbList", "@id": SITE + path + "#crumbs",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p} for i, (n, p) in enumerate(crumbs)]}


def faqpage(path, faq):
    return {"@type": "FAQPage", "@id": SITE + path + "#faq",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in faq]}


def webapp(path, lang, name, desc, audience):
    return {"@type": "WebApplication", "@id": SITE + path + "#app", "name": name, "url": SITE + path + "#calculator", "description": desc,
            "applicationCategory": "HealthApplication", "operatingSystem": "Any", "browserRequirements": "Requires JavaScript",
            "inLanguage": ["en-CA", "fr-CA"], "isAccessibleForFree": True, "audience": {"@type": "Audience", "audienceType": audience},
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "CAD"}, "publisher": {"@id": ORG_ID}}


def ld_script(nodes):
    body = json.dumps({"@context": "https://schema.org", "@graph": nodes}, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return '<script type="application/ld+json">\n' + body + "\n</script>"


# --------------------------------------------------------------------------
# Text
# --------------------------------------------------------------------------
def esc(s):
    return html.escape(s, quote=True)


LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def rich(s):
    """Escaped text in which [words](url) becomes a link."""
    def a(m):
        ext = ' target="_blank" rel="noopener"' if m.group(2).startswith("http") else ""
        return f'<a href="{m.group(2)}"{ext}>{m.group(1)}</a>'
    return LINK.sub(a, esc(s))


def plain(s):
    return LINK.sub(r"\1", s)


def french(x):
    """French typography: non-breaking spaces before : ; ? ! % $ and inside « » and numbers."""
    if isinstance(x, str):
        parts = re.split(r"(\]\([^)]*\))", x)          # leave link targets alone
        for i in range(0, len(parts), 2):
            p = re.sub(r" ([:;?!%$»])", "\u00a0\\1", parts[i])
            p = p.replace("« ", "«\u00a0")
            parts[i] = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "\u00a0", p)
        return "".join(parts)
    if isinstance(x, dict):
        return {k: (v if k in ("path", "id", "href") else french(v)) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return type(x)(french(v) for v in x)
    return x


# --------------------------------------------------------------------------
# Footer links to the service, city, price and calculator pages
# --------------------------------------------------------------------------
SITE_LINKS = {
    "en": [
        ("Services", [("/en/google-ads-for-dentists/", "Google Ads for dentists"),
                      ("/en/dental-local-seo/", "Dental local SEO and reviews"),
                      ("/en/multi-location-dental-seo/", "SEO for dental groups and DSOs"),
                      ("/en/cdcp-calculator-for-clinics/", "Free CDCP calculator for clinics")]),
        ("Across Canada", [("/en/dental-marketing-toronto-ontario/", "Toronto and Ontario"),
                           ("/en/dental-marketing-vancouver-bc/", "Vancouver and BC"),
                           ("/en/dental-marketing-calgary-alberta/", "Calgary and Alberta"),
                           ("/en/dental-marketing-montreal/", "Montreal and Quebec")]),
        ("Prices and guides", [("/en/pricing/", "Our pricing"),
                               ("/en/dental-marketing-cost-canada/", "What dental marketing costs"),
                               ("/cdcp-calculator/", "CDCP guide for patients")]),
    ],
    "fr": [
        ("Services", [("/google-ads-dentistes/", "Google Ads pour dentistes"),
                      ("/seo-local-dentistes/", "SEO local et avis Google"),
                      ("/seo-multi-succursales-dentaire/", "SEO pour groupes de cliniques"),
                      ("/rcsd/", "Calculateur RCSD gratuit pour cliniques")]),
        ("Où nous travaillons", [("/agence-marketing-dentaire-montreal/", "Montréal et le Québec"),
                                 ("/#faq", "Partout au Canada, à distance")]),
        ("Prix et guides", [("/tarifs/", "Nos tarifs"),
                            ("/prix-marketing-dentaire-quebec/", "Combien coûte le marketing dentaire"),
                            ("/calculateur-rcsd/", "Guide RCSD pour les patients")]),
    ],
}
LINKS_START, LINKS_END = "<!-- SITE-LINKS (tools/site_common.py) -->", "<!-- /SITE-LINKS -->"


def site_links(lang):
    cols = "\n".join(
        f'      <div class="footer-col">\n        <div class="footer-col-label">{esc(label)}</div>\n        <ul>\n'
        + "\n".join(f'          <li><a href="{h}">{esc(t)}</a></li>' for h, t in items)
        + "\n        </ul>\n      </div>"
        for label, items in SITE_LINKS[lang])
    return f'{LINKS_START}\n    <div class="footer-grid site-links">\n{cols}\n    </div>\n    {LINKS_END}'


def set_site_links(s, lang):
    s, n = re.subn(re.escape(LINKS_START) + r".*?" + re.escape(LINKS_END), lambda m: site_links(lang), s, count=1, flags=re.S)
    assert n == 1, "SITE-LINKS markers missing"
    return s


def strip_site_links(s):
    return re.sub(r"\s*" + re.escape(LINKS_START) + r".*?" + re.escape(LINKS_END), "", s, count=1, flags=re.S)


# --------------------------------------------------------------------------
# Page shell for every generated page (guides, services, cities, prices, clinic calculator)
# --------------------------------------------------------------------------
UI = {
    "en": {"skip": "Skip to content", "nav_aria": "Main", "home": "/en/", "locale": "en_CA", "alt_locale": "fr_CA",
           "nav": [("/en/#services", "Method"), ("/en/pricing/", "Pricing"), ("/en/#team", "Team")], "other": ("fr", "Français", "/"),
           "book": ("/en/#contact", "Book a demo"), "tag": "Dental marketing, measured at the chair.",
           "fnav": [("/en/", "Home"), ("/en/#services", "Method"), ("/en/#team", "Team"), ("/en/#faq", "Questions")],
           "legal": "© 2026 SSS Marketing. All rights reserved. Prices in Canadian dollars, before taxes. Anonymous visit counts, no cookies.",
           "loc": "Montreal, QC", "sources": "Sources", "hero_note": "30 minutes on Google Meet, no commitment.", "related": "Keep reading"},
    "fr": {"skip": "Aller au contenu", "nav_aria": "Principal", "home": "/", "locale": "fr_CA", "alt_locale": "en_CA",
           "nav": [("/#services", "Méthode"), ("/tarifs/", "Tarifs"), ("/#team", "Équipe")], "other": ("en", "English", "/en/"),
           "book": ("/#contact", "Réserver une démo"), "tag": "Marketing dentaire, mesuré au fauteuil.",
           "fnav": [("/", "Accueil"), ("/#services", "Méthode"), ("/#team", "Équipe"), ("/#faq", "Questions")],
           "legal": "© 2026 SSS Marketing. Tous droits réservés. Prix en dollars canadiens, avant taxes. Mesure d'audience anonyme, sans témoins.",
           "loc": "Montréal, QC", "sources": "Sources", "hero_note": "30 minutes sur Google Meet, sans engagement.", "related": "À lire aussi"},
}
ARROW = ""


def heading(t):
    """A heading of one sentence has no final period. Two sentences keep theirs."""
    return t[:-1] if t.endswith(".") and not t.endswith("..") and not re.search(r"[.?!]\s", t[:-1]) else t


def css():
    return (ROOT / "tools" / "page.css").read_text(encoding="utf-8").rstrip()


def section_html(i, s):
    """One section. `i` sets the alternating background; the keys present in `s` decide what is drawn, in this order."""
    def cells(kind, items, tpl):
        n = len(items)
        cls = {"grid": "criteria-grid criteria-grid--%d", "cols": "cov-grid cov-grid--%d", "steps": "steps steps--%d", "stats": "stats stats--%d"}[kind] % n
        return f'    <div class="{cls} fade-in">' + "".join(tpl(x) for x in items) + "</div>"

    out = [f'<section class="section {"section--surface-b" if i % 2 else "section--paper"}" id="{s["id"]}" aria-labelledby="{s["id"]}-t">',
           '  <div class="section-rule"></div>\n  <div class="container">',
           f'    <h2 class="section-title fade-in d1" id="{s["id"]}-t">{esc(heading(s["title"]))}</h2>']
    if s.get("lede"):
        out.append(f'    <p class="section-lede fade-in d2">{rich(s["lede"])}</p>')
    if "widget" in s:
        out.append(widget_html(s["widget"]))
    if "prose" in s:
        out.append('    <div class="prose fade-in">' + "".join(f"<p>{rich(p)}</p>" for p in s["prose"]) + "</div>")
    if "grid" in s:
        out.append(cells("grid", s["grid"], lambda x: f'<div class="criteria-cell"><div class="criteria-label">{esc(x[0])}</div>'
                         f'<h3 class="criteria-value">{esc(x[1])}</h3><p class="criteria-note">{rich(x[2])}</p></div>'))
    if "table" in s:
        t = s["table"]
        head = "".join(f'<th scope="col">{esc(h)}</th>' for h in t["head"])
        kind = (" tbl--" + t["kind"]) if t.get("kind") else ""
        # on phones each row of a wide table becomes a small block, so every cell carries its column name
        cell = lambda i, c: f'<td data-label="{esc(t["head"][i])}"><span>{rich(c)}</span></td>' if kind and i else f"<td>{rich(c)}</td>"
        rows = "".join("<tr>" + "".join(cell(i, c) for i, c in enumerate(r)) + "</tr>" for r in t["rows"])
        table = f'<table class="tbl{kind} fade-in"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>'
        out.append(f'    <div class="tbl-wrap">{table}</div>' if kind else "    " + table)
    if "example" in s:
        items = "".join(f"<dt>{esc(a)}</dt><dd>{rich(b)}</dd>" for a, b in s["example"])
        out.append(f'    <div class="example fade-in"><h3>{esc(s["example_title"])}</h3><dl>{items}</dl></div>')
    if "cols" in s:
        out.append(cells("cols", s["cols"], lambda x: f'<div class="cov-col"><h3>{esc(x[0])}</h3><ul>' + "".join(f"<li>{rich(y)}</li>" for y in x[1]) + "</ul></div>"))
    if "steps" in s:
        out.append(cells("steps", s["steps"], lambda x: f'<div class="step"><h3>{esc(x[0])}</h3><p>{rich(x[1])}</p></div>'))
    if "stats" in s:
        out.append(cells("stats", s["stats"], lambda x: f'<div class="stat"><span class="stat-n">{esc(x[0])}</span><span class="stat-l">{rich(x[1])}</span></div>'))
    for p in ([s["after"]] if isinstance(s.get("after"), str) else s.get("after", [])):
        out.append(f'    <p class="sec-after fade-in">{rich(p)}</p>')
    if s.get("link"):
        href, txt, *lg = s["link"]
        hl = f' hreflang="{lg[0]}"' if lg else ""
        out.append(f'    <p class="sec-after fade-in"><a class="text-link" href="{href}"{hl}>{esc(txt)}</a></p>')
    if s.get("cta"):
        out.append(cta_html(*s["cta"]))
    if s.get("src"):
        out.append(f'    <p class="src fade-in">{rich(s["src"])}</p>')
    if s.get("html"):
        out.append(s["html"])
    out.append("  </div>\n</section>")
    return "\n".join(out)


def widget_html(w):
    note = f'\n      <p class="calc-note">{rich(w["note"])}</p>' if w.get("note") else ""
    return (f'    <div class="quiz-wrap fade-in d2">\n      <cdcp-calculator data-lang="{w["lang"]}" data-province="{w["province"]}" '
            f'data-primary-color="#1B3B36" data-clinic-name="{esc(w["clinic"])}" data-booking-url="{w["booking"]}"></cdcp-calculator>{note}\n    </div>')


def cta_html(title, href, label):
    return (f'    <div class="demo-cta demo-cta--in fade-in">\n      <p>{esc(title)}</p>\n'
            f'      <a href="{href}" class="cta-primary">{esc(label)}{ARROW}</a>\n    </div>')


def faq_html(faq):
    return "\n".join(f'<details><summary>{esc(q)}</summary><div class="faq-a">{rich(a)}</div></details>' for q, a in faq)


def shell(c):
    """A complete page. Needed: path, lang, title, desc, crumbs, eyebrow, h1, sub, body, nodes.
    Optional: h1_em, og_title, og_image, hero_note, hero_cta, nav, nav_cta, widget, other_label."""
    lang, u = c["lang"], UI[c["lang"]]
    path, url = c["path"], SITE + c["path"]
    olang, olabel, ohome = u["other"]
    ohref = twin(path, olang) or ohome
    nav_links = "".join(f'<a href="{h}">{esc(t)}</a>' for h, t in c.get("nav", u["nav"]))
    crumbs = '<span aria-hidden="true">/</span>'.join(
        (f'<a href="{p}">{esc(n)}</a>' if i < len(c["crumbs"]) - 1 else f'<span aria-current="page">{esc(n)}</span>')
        for i, (n, p) in enumerate(c["crumbs"]))
    book_h, book_t = u["book"]
    nav_h, nav_t = c.get("nav_cta", u["book"])
    em = f'<br><em>{esc(c["h1_em"] if c["h1"].endswith(".") else heading(c["h1_em"]))}</em>' if c.get("h1_em") else ""
    actions = ""
    if c.get("hero_cta"):
        h, t = c["hero_cta"]
        actions = f'\n      <div class="hero-actions fade-in d3"><a href="{h}" class="cta-primary">{esc(t)}{ARROW}</a><span class="hero-note">{esc(c.get("hero_cta_note", u["hero_note"]))}</span></div>'
    verified = f'\n      <p class="verified fade-in d3">{esc(c["verified"])}</p>' if c.get("verified") else ""
    fnav = "".join(f'<li><a href="{h}">{esc(t)}</a></li>' for h, t in u["fnav"])
    embed = f'\n<script src="/embed/index.js?v={EMBED_V}" defer></script>' if c.get("widget") else ""
    og_title, og_image = esc(c.get("og_title", c["title"])), SITE + c.get("og_image", "/og-image.png")
    has_twin = twin(path, olang) is not None
    alt_locale = f'<meta property="og:locale:alternate" content="{u["alt_locale"]}">\n' if has_twin else ""
    return f"""<!doctype html>
<html lang="{lang}-CA">
<!-- GENERATED by {c['generator']}. Do not edit by hand. -->
<head>
<meta charset="utf-8">
<script src="/ab.js"></script>
<script src="/dark.js"></script>
<link rel="stylesheet" href="/dark.css">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#fefae0">
<title>{esc(c['title'])}</title>
<meta name="description" content="{esc(c['desc'])}">
<meta name="format-detection" content="telephone=no">
{head_links(path)}
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.png" type="image/png" sizes="32x32">
<link rel="shortcut icon" href="/favicon.ico">
<meta property="og:type" content="website">
<meta property="og:site_name" content="SSS Marketing">
<meta property="og:locale" content="{u['locale']}">
{alt_locale}<meta property="og:url" content="{url}">
<meta property="og:title" content="{og_title}">
<meta property="og:description" content="{esc(c['desc'])}">
<meta property="og:image" content="{og_image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{og_title}">
<meta name="twitter:description" content="{esc(c['desc'])}">
<meta name="twitter:image" content="{og_image}">
{ld_script(c['nodes'])}
<style>
{css()}
</style>
<link rel="stylesheet" href="/look.css">
</head>
<body>
<a class="skip-link" href="#main-content">{esc(u['skip'])}</a>

<nav id="nav" aria-label="{u['nav_aria']}">
  <div class="nav-inner">
    <a href="{u['home']}" class="nav-logo" aria-label="SSS">
      <img src="/logo-nav.png" srcset="/logo-nav.png 1x, /logo-nav@2x.png 2x, /logo-nav@3x.png 3x" alt="SSS" width="74" height="30" fetchpriority="high" loading="eager" decoding="async">
    </a>
    <div class="nav-links">{nav_links}</div>
    <div class="nav-right">
      <a class="nav-lang-link" href="{ohref}" hreflang="{olang}" lang="{olang}">{olabel}</a>
      <button type="button" class="mode-btn"><svg class="mode-moon" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" aria-hidden="true"><path d="M16.5 12.2A7 7 0 0 1 7.8 3.5a7 7 0 1 0 8.7 8.7z"/></svg><svg class="mode-sun" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><circle cx="10" cy="10" r="3.4"/><path d="M10 2v1.6M10 16.4V18M2 10h1.6M16.4 10H18M4.3 4.3l1.2 1.2M14.5 14.5l1.2 1.2M4.3 15.7l1.2-1.2M14.5 5.5l1.2-1.2"/></svg></button>
      <a href="{nav_h}" class="cta-nav">{esc(nav_t)}</a>
    </div>
  </div>
</nav>

<main id="main-content">
<header class="hero" id="top">
  <div class="container">
    <div class="hero-left">
      <p class="crumbs fade-in">{crumbs}</p>
      <p class="eyebrow label fade-in d1">{esc(c['eyebrow'])}</p>
      <h1 class="fade-in d2">{esc(c['h1'] if em else heading(c['h1'])).replace("co-pay", '<span class="nb">co-pay</span>')}{em}</h1>
      <p class="hero-sub fade-in d3">{rich(c['sub'])}</p>{verified}{actions}
    </div>
  </div>
</header>

{c['body']}
</main>

<footer>
  <div class="container">
    <div class="footer-grid">
      <div>
        <div class="footer-brand-mark"><img src="/logo-mark.png" srcset="/logo-mark.png 1x, /logo-mark@2x.png 2x, /logo-mark@3x.png 3x" alt="SSS" width="148" height="61" loading="lazy" decoding="async"></div>
        <p class="footer-brand-tag">{esc(u['tag'])}</p>
      </div>
      <div class="footer-col"><div class="footer-col-label">Navigation</div><ul>{fnav}</ul></div>
      <div class="footer-col"><div class="footer-col-label">Contact</div><ul><li><a href="mailto:info@sss.marketing">info@sss.marketing</a></li><li><a href="{book_h}">{esc(book_t)}</a></li><li><span>{esc(u['loc'])}</span></li></ul></div>
    </div>
    {site_links(lang)}
    <div class="footer-legal">{esc(u['legal'])}</div>
  </div>
</footer>

<script>
(function(){{
  var nav=document.getElementById("nav"),ticking=false;
  window.addEventListener("scroll",function(){{if(!ticking){{requestAnimationFrame(function(){{nav.classList.toggle("scrolled",window.scrollY>24);ticking=false;}});ticking=true;}}}},{{passive:true}});
}})();
</script>
<script src="/s.js" defer></script>{embed}
</body>
</html>
"""


def write(path, text):
    out = ROOT / path.strip("/") / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print("wrote", out.relative_to(ROOT))
