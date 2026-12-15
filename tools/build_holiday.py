#!/usr/bin/env python3
"""Builds the holiday email landing pages from the homepage, so they share its look,
its calculator demo and its booking calendar.

    index.html  ->  fetes/index.html        (French)
                ->  en/holidays/index.html  (English)

The pages keep: nav (trimmed), a holiday hero, the calculator section, the closing
"what the call covers" panel, the booking calendar and the footer. Everything else
on the homepage is left out so the clinic has one thing to do: try the calculator,
then pick a time.

Edit the copy in HERO_HTML and COPY below, then run:  python3 tools/build_holiday.py
Run it again after any change to index.html so the pages pick it up.

Links for the emails (the utm values are kept for the whole visit by /s.js, so the
button clicks and the booking count toward the campaign):
    https://sss.marketing/fetes/?utm_source=outreach&utm_medium=email&utm_campaign=fetes-2026
    https://sss.marketing/en/holidays/?utm_source=outreach&utm_medium=email&utm_campaign=fetes-2026
"""
import html, json, re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://sss.marketing"
PATH = {"fr": "/fetes/", "en": "/en/holidays/"}
OUT = {"fr": ROOT / "fetes" / "index.html", "en": ROOT / "en" / "holidays" / "index.html"}

# New keys, and homepage keys whose wording changes on this page.
COPY = {
    "fr": {
        "metaTitle": "Le calculateur RCSD sur le site de votre clinique, installé sans frais | SSS",
        "metaDesc": "Votre clinique ferme pour les Fêtes. En quatre questions, le calculateur RCSD dit au patient s'il est admissible et ce qu'il paiera. Installé sans frais pendant un appel de 30 minutes.",
        "cta": "Choisir un créneau",
        "hxLabel": "Avant la fermeture des Fêtes",
        "hxTitleA": "Votre clinique ferme pour les Fêtes.",
        "hxTitleB": "Votre site peut encore répondre aux questions sur le RCSD.",
        "hxSub": "En quatre questions, le calculateur RCSD dit au patient s'il est admissible et combien il paiera. Nous l'installons sans frais sur votre site pendant un appel de 30 minutes.",
        "hxCta": "Choisir un créneau",
        "hxTry": "Essayer le calculateur",
        "hxNote": "30 minutes sur Google Meet, avec le propriétaire ou le gestionnaire. Sans engagement.",
        "hxStepsHead": "Comment ça se passe",
        "hxStepsTime": "30 min",
        "hxStep1": "Essayez le calculateur comme le ferait un patient.",
        "hxStep2": "Choisissez un créneau de 30 minutes plus bas.",
        "hxStep3": "Nous l'installons sur votre site pendant l'appel.",
        "hxStepsNote": "Sur la version sans frais, le badge « Propulsé par SSS » reste affiché.",
        "hxTrust1": "Basés à Montréal",
        "hxTrust2": "Seulement des cliniques dentaires",
        "hxTrust3": "En français ou en anglais",
        "hxTrust4": "Sans engagement",
        "offerCta": "Choisir un créneau",
        "closeLabel": "Réserver",
        "closeTitle": "Choisissez votre créneau de 30 minutes",
        "closeSub": "Sur Google Meet. Le calculateur est installé pendant l'appel.",
        "footerBook": "Choisir un créneau",
    },
    "en": {
        "metaTitle": "The CDCP calculator on your clinic's website, installed at no charge | SSS",
        "metaDesc": "Your clinic closes for the holidays. In four questions, the CDCP calculator tells a patient whether they qualify and what they will pay. Installed at no charge during a 30-minute call.",
        "cta": "Pick a time",
        "hxLabel": "Before your holiday closure",
        "hxTitleA": "Your clinic closes for the holidays.",
        "hxTitleB": "Your website can still answer CDCP questions.",
        "hxSub": "In four questions, the CDCP calculator tells a patient whether they qualify and what they will pay. We install it on your site at no charge during a 30-minute call.",
        "hxCta": "Pick a time",
        "hxTry": "Try the calculator",
        "hxNote": "30 minutes on Google Meet, with the owner or practice manager. No commitment.",
        "hxStepsHead": "How it works",
        "hxStepsTime": "30 min",
        "hxStep1": "Try the calculator the way a patient would.",
        "hxStep2": "Pick a 30-minute time below.",
        "hxStep3": "We install it on your site during the call.",
        "hxStepsNote": "On the no-charge version, the “Powered by SSS” badge stays on.",
        "hxTrust1": "Based in Montreal",
        "hxTrust2": "Dental clinics only",
        "hxTrust3": "English or French",
        "hxTrust4": "No commitment",
        "offerCta": "Pick a time",
        "closeLabel": "Book",
        "closeTitle": "Pick your 30-minute time",
        "closeSub": "On Google Meet. The calculator is installed during the call.",
        "footerBook": "Pick a time",
    },
}

CHECK = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8.5l3.2 3L13 4.5" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>'
ARROW = '<svg width="14" height="10" viewBox="0 0 14 10" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><path d="M1 5h12m0 0L9 1m4 4L9 9" stroke="currentColor" stroke-width="1.2" stroke-linecap="square"/></svg>'

HERO_HTML = """<header class="hero hx-hero" id="top">
  <div class="container">
    <div class="grid hero-grid">
      <div class="hero-copy">
        <span class="label fade-in" data-i="hxLabel">Avant la fermeture des Fêtes</span>
        <h1 class="fade-in d1"><span class="h1-a" data-i="hxTitleA"></span> <span class="h1-b" data-i="hxTitleB"></span></h1>
        <p class="hero-sub fade-in d2" data-i="hxSub"></p>
        <div class="hero-cta-row fade-in d3">
          <a href="#contact" class="cta-primary" data-track="holiday-hero-book">
            <span data-i="hxCta"></span>
            %(arrow)s
          </a>
          <a class="hero-try" href="#calculateur" data-track="holiday-hero-try" data-i="hxTry"></a>
          <span class="hero-cta-note" data-i="hxNote"></span>
        </div>
      </div>

      <figure class="hero-sheet sheet hx-steps fade-in d2">
        <div class="sheet-head">
          <span class="label" data-i="hxStepsHead"></span>
          <span class="label" data-i="hxStepsTime"></span>
        </div>
        <ol>
          <li class="sheet-row"><span class="sheet-time">1</span><span class="sheet-what" data-i="hxStep1"></span></li>
          <li class="sheet-row is-open"><span class="sheet-time">2</span><span class="sheet-what"><span data-i="hxStep2"></span></span></li>
          <li class="sheet-row"><span class="sheet-time">3</span><span class="sheet-what" data-i="hxStep3"></span></li>
        </ol>
        <figcaption>
          <p class="sheet-note" data-i="hxStepsNote"></p>
        </figcaption>
      </figure>
    </div>

    <ul class="trust-bar">
      <li>%(check)s<span data-i="hxTrust1"></span></li>
      <li>%(check)s<span data-i="hxTrust2"></span></li>
      <li>%(check)s<span data-i="hxTrust3"></span></li>
      <li>%(check)s<span data-i="hxTrust4"></span></li>
    </ul>
  </div>
</header>
""" % {"arrow": ARROW, "check": CHECK}

EXTRA_CSS = """<style id="holiday-layer">
/* Holiday landing page only (tools/build_holiday.py) */
.hx-hero .hero-copy > .label{color:var(--forest)}
.hx-steps .sheet-time{font-weight:700}
.tp-section{padding-top:clamp(48px,6vw,80px);padding-bottom:clamp(40px,5vw,64px)}
.tp-title{margin-bottom:clamp(24px,3vw,36px);max-width:22em}
.tp-section .tp-fig{margin-bottom:0}
.hx-steps .sheet-row{align-items:flex-start}
.hx-steps .sheet-what{line-height:1.45}
.hx-steps .sheet-note{font-size:15px;line-height:1.5;color:var(--ink-2)}
.nav-links{display:none}
</style>
"""

# Booking note: tells H, in the calendar event, which page and campaign the booking came from.
NOTE_JS = (
    "        var src=(function(){try{var s=JSON.parse(sessionStorage.getItem('sss_utm')||'null');return s&&s.uc?s.uc:'';}catch(_e){return '';}})();\n"
    "        notes = (('Page : '+location.pathname+(src?' · Campagne : '+src:''))+(notes?'\\n'+notes:'')).slice(0, 2000);\n"
)


def dicts(src):
    out = {}
    for lg in ("fr", "en"):
        m = re.search(r'^    %s:(\{"metaTitle".*\}),?\s*$' % lg, src, re.M)
        out[lg] = json.loads(m.group(1))
    return out


def cut(s, start, end):
    """Text from the first line containing `start` up to and including the line containing `end`."""
    i = s.index(start)
    i = s.rfind("\n", 0, i) + 1
    j = s.index(end, i)
    j = s.index("\n", j) + 1
    return s[i:j]


def one(s, old, new):
    assert s.count(old) == 1, ("expected once", old[:80], s.count(old))
    return s.replace(old, new)


def build():
    src = (ROOT / "index.html").read_text(encoding="utf-8")
    D = dicts(src)
    for lg in D:
        D[lg].update(COPY[lg])

    head = src[: src.index("<body>")]
    nav = cut(src, '<nav id="nav"', "</nav>")
    offer = cut(src, "<!-- Free calculator offer", '<!-- 01 · PROBLEM')
    offer = offer[: offer.rindex("</section>") + len("</section>\n")]
    book = cut(src, "<!-- 06 · CLOSE", "<!-- Booking calendar -->")
    book = book[: book.rindex("</section>") + len("</section>\n")]
    contact = cut(src, '<!-- Booking calendar -->', '</main>')
    contact = contact[: contact.rindex("</section>") + len("</section>\n")]
    tail = src[src.index("<footer>"):]
    photo = cut(src, "<!-- TEAM PHOTO", "<!-- /TEAM PHOTO -->")
    photo = ('<section class="section section--surface-a tp-section" aria-labelledby="tpTitle">\n  <div class="container">\n'
             '    <h2 class="h2 tp-title" id="tpTitle" data-i="teamTitle">Deux associés qui travaillent encore en clinique</h2>\n'
             + photo + '  </div>\n</section>\n')

    # ---- head ----
    head = re.sub(r'<!-- JSON-LD.*?</script>\s*', "", head, flags=re.S)
    head = re.sub(r'<link rel="alternate" hreflang[^>]*>\s*', "", head)
    head = head.replace('href="favicon.', 'href="/favicon.').replace('href="logo-nav.png"', 'href="/logo-nav.png"')
    head = one(head, 'location.replace("/en/"', 'location.replace("/en/holidays/"')
    head = one(head, '<meta name="format-detection"', '<meta name="robots" content="noindex">\n<meta name="format-detection"')
    head = one(head, "</head>", EXTRA_CSS + "</head>")

    # ---- nav: logo, language, one button ----
    nav = re.sub(r'\s*<div class="nav-links">.*?</div>', "", nav, flags=re.S)
    nav = nav.replace('href="/" hreflang="fr"', 'href="/fetes/" hreflang="fr"').replace('href="/en/" hreflang="en"', 'href="/en/holidays/" hreflang="en"')
    nav = one(nav, '<a href="#contact" class="cta-nav">', '<a href="#contact" class="cta-nav" data-track="holiday-nav-book">')

    offer = one(offer, '<a href="#contact" class="cta-primary">', '<a href="#contact" class="cta-primary" data-track="holiday-offer-book">')
    book = one(book, '<a href="#contact" class="cta-primary">', '<a href="#contact" class="cta-primary" data-track="holiday-close-book">')

    # ---- footer links to homepage sections ----
    tail = re.sub(r'href="#(services|process|pricing|team)"', r'href="/#\1" data-href-en="/en/#\1"', tail)
    # ---- scripts ----
    tail = re.sub(r'^    fr:\{"metaTitle".*$', lambda m: '    fr:' + json.dumps(D["fr"], ensure_ascii=False, separators=(",", ":")) + ",", tail, count=1, flags=re.M)
    tail = re.sub(r'^    en:\{"metaTitle".*$', lambda m: '    en:' + json.dumps(D["en"], ensure_ascii=False, separators=(",", ":")), tail, count=1, flags=re.M)
    tail = one(tail, '(b.getAttribute("data-lang")==="en"?"/en/":"/")+location.hash',
               '(b.getAttribute("data-lang")==="en"?"/en/holidays/":"/fetes/")+location.search+location.hash')
    tail = one(tail, 'c.setAttribute("data-booking-url",(lang==="en"?"/en/":"/")+"#contact");',
               'c.setAttribute("data-booking-url","#contact");')
    tail = one(tail, "        if(extra.length) notes = (extra.join(' · ') + (notes ? '\\n' + notes : '')).slice(0, 2000);\n",
               "        if(extra.length) notes = (extra.join(' · ') + (notes ? '\\n' + notes : '')).slice(0, 2000);\n" + NOTE_JS)

    page = head + "<body>\n\n" + '<a class="skip-link" href="#main-content" data-i="skipLink">Aller au contenu</a>\n\n' + nav + \
        '\n<main id="main-content">\n' + HERO_HTML + "\n" + offer + "\n" + photo + "\n" + book + "\n" + contact + "\n</main>\n\n" + tail

    for lg in ("fr", "en"):
        d = D[lg]
        p = page
        p = re.sub(r"<title>[^<]*</title>", "<title>" + html.escape(d["metaTitle"], quote=False) + "</title>", p, count=1)
        p = re.sub(r'(<meta name="description" content=")[^"]*(">)', lambda m: m.group(1) + html.escape(d["metaDesc"]) + m.group(2), p, count=1)
        for prop in ("og:title", "twitter:title"):
            p = re.sub(r'(<meta (?:property|name)="%s" content=")[^"]*(">)' % prop, lambda m: m.group(1) + html.escape(d["metaTitle"]) + m.group(2), p, count=1)
        for prop in ("og:description", "twitter:description"):
            p = re.sub(r'(<meta (?:property|name)="%s" content=")[^"]*(">)' % prop, lambda m: m.group(1) + html.escape(d["metaDesc"]) + m.group(2), p, count=1)
        p = re.sub(r'(<link rel="canonical" href=")[^"]*(">)', lambda m: m.group(1) + SITE + PATH[lg] + m.group(2), p, count=1)
        p = re.sub(r'(<meta property="og:url" content=")[^"]*(">)', lambda m: m.group(1) + SITE + PATH[lg] + m.group(2), p, count=1)
        # visible text, so the page reads right before (and without) JavaScript
        p = re.sub(r'(<(\w+)\b[^>]*\sdata-i="([^"]+)"[^>]*>)([^<]*)(</\2>)',
                   lambda m: m.group(1) + (html.escape(d[m.group(3)], quote=False) if m.group(3) in d else m.group(4)) + m.group(5), p)
        p = re.sub(r'(data-i-alt="([^"]+)" alt=")[^"]*(")', lambda m: m.group(1) + html.escape(d.get(m.group(2), ""), quote=True) + m.group(3), p)
        if lg == "en":
            p = p.replace('<html lang="fr-CA" data-page-lang="fr">', '<html lang="en-CA" data-page-lang="en">', 1)
            p = p.replace('<meta property="og:locale" content="fr_CA">', '<meta property="og:locale" content="en_CA">', 1)
            p = p.replace('<meta property="og:locale:alternate" content="en_CA">', '<meta property="og:locale:alternate" content="fr_CA">', 1)
            p = re.sub(r'href="([^"]*)"([^>]*)data-href-en="([^"]*)"', r'href="\3"\2data-href-en="\3"', p)
            p = p.replace('<nav id="nav" aria-label="Principale">', '<nav id="nav" aria-label="Main">', 1)
            p = p.replace('aria-label="Réservation"', 'aria-label="Booking"', 1)
            p = p.replace('aria-label="Semaine précédente"', 'aria-label="Previous week"').replace('aria-label="Semaine suivante"', 'aria-label="Next week"')
        OUT[lg].parent.mkdir(parents=True, exist_ok=True)
        OUT[lg].write_text(p, encoding="utf-8")
        print("wrote", OUT[lg].relative_to(ROOT), len(p))


if __name__ == "__main__":
    build()
