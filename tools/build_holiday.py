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
        "hxCta": "Choisir un créneau",
        "hxTry": "Essayer le calculateur",
        "hxSub": "Essayez le calculateur comme le ferait un patient : quatre questions, moins d'une minute. Nous l'installons sans frais sur votre site pendant un appel de 30 minutes.",
        "hxStep1": "Essayez le calculateur, comme un patient.",
        "hxStep2": "Choisissez un créneau de 30 minutes.",
        "hxStep3": "Nous l'installons sur votre site pendant l'appel.",
        "hxNote": "Google Meet, avec le propriétaire ou le gestionnaire. Sans engagement. Sur la version sans frais, le badge « Propulsé par SSS » reste affiché.",
        "hxBookKicker": "Prochaine étape",
        "hxBookAudit": "Pendant l'appel : le calculateur installé sur votre site, puis un regard sur votre présence Google.",
        "hxSticky": "Choisir un créneau de 30 min",
        "offerLabel": "Pourquoi le calculateur",
        "hxStepsHead": "Comment ça se passe",
        "hxStepsTime": "30 min",
        "hxStepsNote": "Sur la version sans frais, le badge « Propulsé par SSS » reste affiché.",
        "hxTrust1": "Basés à Montréal",
        "hxTrust2": "Seulement des cliniques dentaires",
        "hxTrust3": "En français ou en anglais",
        "hxTrust4": "Sans engagement",
        "offerCta": "Choisir un créneau",
        "closeLabel": "Réserver",
        "closeTitle": "Choisissez votre créneau de 30 minutes",
        "closeSub": "Sur Google Meet. Choisissez un jour, puis une heure.",
        "footerBook": "Choisir un créneau",
    },
    "en": {
        "metaTitle": "The CDCP calculator on your clinic's website, installed at no charge | SSS",
        "metaDesc": "Your clinic closes for the holidays. In four questions, the CDCP calculator tells a patient whether they qualify and what they will pay. Installed at no charge during a 30-minute call.",
        "cta": "Pick a time",
        "hxLabel": "Before your holiday closure",
        "hxTitleA": "Your clinic closes for the holidays.",
        "hxTitleB": "Your website can still answer CDCP questions.",
        "hxCta": "Pick a time",
        "hxTry": "Try the calculator",
        "hxSub": "Try the calculator the way a patient would: four questions, under a minute. We install it on your site at no charge during a 30-minute call.",
        "hxStep1": "Try the calculator, as a patient would.",
        "hxStep2": "Pick a 30-minute time.",
        "hxStep3": "We install it on your site during the call.",
        "hxNote": "Google Meet, with the owner or practice manager. No commitment. On the no-charge version, the “Powered by SSS” badge stays on.",
        "hxBookKicker": "Next step",
        "hxBookAudit": "On the call: the calculator installed on your site, then a look at your Google presence.",
        "hxSticky": "Pick a 30-minute time",
        "offerLabel": "Why the calculator",
        "hxStepsHead": "How it works",
        "hxStepsTime": "30 min",
        "hxStepsNote": "On the no-charge version, the “Powered by SSS” badge stays on.",
        "hxTrust1": "Based in Montreal",
        "hxTrust2": "Dental clinics only",
        "hxTrust3": "English or French",
        "hxTrust4": "No commitment",
        "offerCta": "Pick a time",
        "closeLabel": "Book",
        "closeTitle": "Pick your 30-minute time",
        "closeSub": "On Google Meet. Pick a day, then a time.",
        "footerBook": "Pick a time",
    },
}

CHECK = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8.5l3.2 3L13 4.5" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>'
ARROW = '<svg width="14" height="10" viewBox="0 0 14 10" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><path d="M1 5h12m0 0L9 1m4 4L9 9" stroke="currentColor" stroke-width="1.2" stroke-linecap="square"/></svg>'

HERO_HTML = """<section class="offer hx-top" id="top" aria-labelledby="hxTitle">
  <div class="container">
    <div class="grid offer-panel hx-panel">
      <div class="hx-intro">
        <span class="label" data-i="hxLabel"></span>
        <h1 class="hx-h1" id="hxTitle"><span class="hx-h1a" data-i="hxTitleA"></span> <span class="hx-h1b" data-i="hxTitleB"></span></h1>
        <p class="offer-lede" data-i="hxSub"></p>
      </div>
%%(demo)s
      <div class="hx-next">
        <ol class="hx-steps-list">
          <li><span class="hx-n">1</span><span data-i="hxStep1"></span></li>
          <li><span class="hx-n">2</span><span data-i="hxStep2"></span></li>
          <li><span class="hx-n">3</span><span data-i="hxStep3"></span></li>
        </ol>
        <a href="#contact" class="cta-primary" data-track="holiday-hero-book">
          <span data-i="hxCta"></span>
          %(arrow)s
        </a>
        <p class="hx-note" data-i="hxNote"></p>
      </div>
    </div>
  </div>
</section>
""" % {"arrow": ARROW}

STICKY_HTML = """<a href="#contact" class="hx-sticky" id="hxSticky" data-track="holiday-sticky-book" aria-hidden="true" tabindex="-1"><span data-i="hxSticky"></span> %(arrow)s</a>
""" % {"arrow": ARROW}

EXTRA_CSS = """<style id="holiday-layer">
/* Holiday landing page only (tools/build_holiday.py) */
.nav-links{display:none}
.hx-top{padding-top:clamp(20px,3vw,40px);padding-bottom:clamp(28px,4vw,56px)}
.hx-panel{row-gap:28px}
.hx-intro{grid-column:1 / span 6;grid-row:1}
.hx-next{grid-column:1 / span 6;grid-row:2;align-self:start}
.hx-top .offer-demo{grid-column:7 / span 6;grid-row:1 / span 2}
.hx-intro .label{display:block;color:var(--forest);margin-bottom:16px}
.hx-h1{font-family:var(--display);font-weight:400;font-size:clamp(32px,3.6vw,50px);line-height:1.08;letter-spacing:-0.01em;margin-bottom:18px;color:var(--ink)}
.hx-h1 span{display:block;text-wrap:balance}
.hx-h1b{color:var(--forest);font-size:.62em;line-height:1.25;margin-top:10px}
.hx-steps-list{list-style:none;margin:0 0 24px;border-top:1px solid var(--rule)}
.hx-steps-list li{display:flex;gap:14px;align-items:baseline;padding:11px 0;border-bottom:1px solid var(--rule);font-size:16px;line-height:1.4}
.hx-n{font-weight:700;color:var(--forest);min-width:1em}
.hx-note{margin-top:16px;font-size:14px;line-height:1.5;color:var(--ink-2);max-width:34em}
.hx-top .offer-calc{min-height:420px}
.hx-proof .offer-copy{grid-column:1 / span 8}
.hx-book-head{max-width:40em;margin-bottom:clamp(20px,3vw,32px)}
.hx-book-head .label{display:block;color:var(--forest);margin-bottom:10px}
.hx-book-head h2{margin-bottom:10px}
.hx-book-head p{font-size:16px;line-height:1.5;color:var(--ink-2)}
#contact.hx-book{padding-top:clamp(40px,5vw,72px)}
.hx-sticky{display:none}
.tp-section{padding-top:clamp(48px,6vw,80px);padding-bottom:clamp(40px,5vw,64px)}
.tp-title{margin-bottom:clamp(24px,3vw,36px);max-width:22em}
.tp-section .tp-fig{margin-bottom:0}
@media(max-width:1024px){
  .hx-intro,.hx-next,.hx-top .offer-demo,.hx-proof .offer-copy{grid-column:1 / -1;grid-row:auto}
}
@media(max-width:760px){
  .hx-sticky{display:flex;position:fixed;left:12px;right:12px;bottom:12px;z-index:60;justify-content:center;align-items:center;gap:10px;
    padding:15px 18px;border-radius:10px;background:var(--forest);color:#fff;font-size:16px;font-weight:600;box-shadow:0 6px 24px rgba(11,46,79,.28);
    transform:translateY(140%);transition:transform .25s ease}
  .hx-sticky.is-on{transform:none}
  .hx-sticky svg{flex-shrink:0}
  footer{padding-bottom:84px}
}
</style>
"""

# Phones: a "Pick a time" bar at the bottom once the visitor is past the first screen,
# hidden again while the booking calendar is on screen.
STICKY_JS = """<script>
(function(){
  var bar=document.getElementById("hxSticky"),top=document.getElementById("top"),cal=document.getElementById("contact");
  if(!bar||!top||!cal||!("IntersectionObserver" in window))return;
  var pastTop=false,calOn=false;
  function set(){var on=pastTop&&!calOn;bar.classList.toggle("is-on",on);bar.setAttribute("aria-hidden",on?"false":"true");bar.tabIndex=on?0:-1;}
  new IntersectionObserver(function(e){pastTop=!e[0].isIntersecting;set();},{rootMargin:"-40% 0px 0px 0px"}).observe(top);
  new IntersectionObserver(function(e){calOn=e[0].isIntersecting;set();},{threshold:0.05}).observe(cal);
})();
</script>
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

    # ---- the calculator demo moves up into the hero; the rest of the offer section becomes the proof section ----
    d0 = offer.index('      <div class="offer-demo')
    d1 = offer.index("      </div>\n", offer.index('class="offer-live"')) + len("      </div>\n")
    demo = offer[d0:d1].replace('class="offer-demo fade-in d1"', 'class="offer-demo" id="calculateur"')
    proof = offer[:d0] + offer[d1:]
    proof = one(proof, '<section class="offer" id="calculateur"', '<section class="offer hx-proof" id="pourquoi"')
    proof = proof.replace("<!-- Free calculator offer", "<!-- Why the calculator (holiday page)")
    hero = HERO_HTML % {"demo": demo}

    # ---- booking right under the hero, with a short heading of its own ----
    book_head = ('    <div class="hx-book-head">\n'
                 '      <span class="label" data-i="hxBookKicker">Prochaine étape</span>\n'
                 '      <h2 class="h2" data-i="closeTitle"></h2>\n'
                 '      <p data-i="closeSub"></p>\n'
                 '      <p data-i="hxBookAudit"></p>\n'
                 '    </div>\n')
    contact = one(contact, '<section class="section section--paper" id="contact" aria-label="Réservation">\n  <div class="container">\n',
                  '<section class="section section--paper hx-book" id="contact" aria-label="Réservation">\n  <div class="container">\n' + book_head)

    # ---- footer links to homepage sections ----
    tail = re.sub(r'href="#(services|process|pricing|team)"', r'href="/#\1" data-href-en="/en/#\1"', tail)
    # ---- scripts ----
    tail = re.sub(r'^    fr:\{"metaTitle".*$', lambda m: '    fr:' + json.dumps(D["fr"], ensure_ascii=False, separators=(",", ":")) + ",", tail, count=1, flags=re.M)
    tail = re.sub(r'^    en:\{"metaTitle".*$', lambda m: '    en:' + json.dumps(D["en"], ensure_ascii=False, separators=(",", ":")), tail, count=1, flags=re.M)
    tail = one(tail, '(b.getAttribute("data-lang")==="en"?"/en/":"/")+location.hash',
               '(b.getAttribute("data-lang")==="en"?"/en/holidays/":"/fetes/")+location.search+location.hash')
    tail = one(tail, 'c.setAttribute("data-booking-url",(lang==="en"?"/en/":"/")+"#contact");',
               'c.setAttribute("data-booking-url","#contact");')
    tail = one(tail, "</body>", STICKY_JS + "</body>")
    tail = one(tail, "        if(extra.length) notes = (extra.join(' · ') + (notes ? '\\n' + notes : '')).slice(0, 2000);\n",
               "        if(extra.length) notes = (extra.join(' · ') + (notes ? '\\n' + notes : '')).slice(0, 2000);\n" + NOTE_JS)

    page = head + "<body>\n\n" + '<a class="skip-link" href="#main-content" data-i="skipLink">Aller au contenu</a>\n\n' + nav + \
        '\n<main id="main-content">\n' + hero + "\n" + contact + "\n" + proof + "\n" + photo + "\n</main>\n\n" + STICKY_HTML + "\n" + tail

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
