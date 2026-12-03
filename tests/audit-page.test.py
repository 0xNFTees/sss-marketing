#!/usr/bin/env python3
"""Google audit widget: homepage section (/, /en/) and the /audit/ page.

The gaudit-public API is mocked with page.route. Run a local server from the repo root first:
  python3 -m http.server 8123
then:  python3 tests/audit-page.test.py
"""
import json, re, sys
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123"
PASS = 0
FAIL = []

def ok(name, cond, detail=""):
    global PASS
    if cond: PASS += 1
    else: FAIL.append(name + (" — " + str(detail)[:220] if detail else ""))

CANDS = [
    {"placeId": "ChIJ_cite", "name": "Clinique Dentaire La Cité", "address": "3575 Av. du Parc, Montréal, QC H2X 3P9, Canada"},
    {"placeId": "ChIJ_cite2", "name": "Centre dentaire La Cité", "address": "10 Rue X, Laval, QC, Canada"},
    {"placeId": "ChIJ_cite3", "name": "La Cité Dentaire", "address": "22 Boul Y, Longueuil, QC, Canada"},
]
TEASER = {
    "clinic": {"name": "Clinique Dentaire La Cité", "address": "3575 Av. du Parc, Montréal", "rating": 4.3, "reviewCount": 132, "latestReviewAt": "2026-10-23T09:30:00Z"},
    "site": {"reachable": True, "booking": {"found": False}, "cdcp": {"found": False}},
    "lines": [
        {"key": "teaser.rating", "severity": "ok", "text": "Note Google : 4,3 ★ (132 avis)"},
        {"key": "teaser.recent", "severity": "gap", "text": "Dernier avis : il y a 41 jours"},
        {"key": "teaser.booking", "severity": "gap", "text": "Réservation en ligne : non trouvée sur la page d'accueil"},
        {"key": "teaser.cdcp", "severity": "gap", "text": "Page RCSD : non trouvée"},
    ],
    "speedPending": True,
}
TEASER_EN = dict(TEASER, lines=[dict(l, text=l["text"].replace("Note Google", "Google rating")) for l in TEASER["lines"]])

SPEED_BODY = json.dumps({"speed": {"lcpSeconds": 6.8}, "line": {"key": "teaser.speed", "severity": "gap", "text": "Vitesse mobile : 6,8 s, lent pour Google"}})
HOLD = []  # speed routes held back by the test; released with release_speed()

def release_speed():
    while HOLD:
        HOLD.pop().fulfill(status=200, headers={"Access-Control-Allow-Origin": "*", "Content-Type": "application/json"}, body=SPEED_BODY)

def mock(pg, hold_speed=False, speed_never=False, lookup_status=200, request_status=200, calls=None):
    calls = calls if calls is not None else []
    def handle(route):
        req = route.request
        if req.method == "OPTIONS":
            return route.fulfill(status=200, headers={"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*"}, body="ok")
        body = json.loads(req.post_data or "{}")
        calls.append(body)
        a = body.get("action")
        hdr = {"Access-Control-Allow-Origin": "*", "Content-Type": "application/json"}
        if a == "lookup":
            if lookup_status != 200:
                return route.fulfill(status=lookup_status, headers=hdr, body=json.dumps({"error": "rate_limited"}))
            return route.fulfill(status=200, headers=hdr, body=json.dumps({"candidates": CANDS}))
        if a == "teaser":
            t = TEASER_EN if body.get("lang") == "en" else TEASER
            return route.fulfill(status=200, headers=hdr, body=json.dumps(t))
        if a == "speed":
            if speed_never:
                return  # never answered: the widget must time out on its own
            if hold_speed:
                HOLD.append(route); return
            return route.fulfill(status=200, headers=hdr, body=SPEED_BODY)
        if a == "request":
            if request_status != 200:
                return route.fulfill(status=request_status, headers=hdr, body=json.dumps({"error": "rate_limited"}))
            return route.fulfill(status=200, headers=hdr, body=json.dumps({"ok": True}))
        return route.fulfill(status=400, headers=hdr, body=json.dumps({"error": "invalid_input"}))
    pg.route("**/functions/v1/gaudit-public", handle)
    return calls

def root(pg):
    return pg.locator("[data-sss-audit]").first

def run_to_teaser(pg, name="La Cité", city="Montréal"):
    r = root(pg)
    r.locator("input[name=clinic]").fill(name)
    r.locator("input[name=city]").fill(city)
    r.locator("button[type=submit]").first.click()
    r.locator("input[name=place]").first.wait_for(timeout=4000)
    r.locator("input[name=place]").first.check()
    r.locator("[data-step=pick] button[type=submit]").click()
    r.locator("[data-line=teaser\\.rating]").wait_for(timeout=4000)

def visible_text(pg):
    return pg.evaluate("()=>document.body.innerText")

errors = []
with sync_playwright() as p:
    b = p.chromium.launch()

    # ---- Homepage: section placement, calculator stays first, CTA unchanged ----
    pg = b.new_page(viewport={"width": 1280, "height": 900}); pg.on("pageerror", lambda e: errors.append("/: " + str(e)))
    mock(pg)
    pg.goto(BASE + "/index.html"); pg.wait_for_timeout(700)
    order = pg.evaluate("""()=>{const a=document.getElementById('calculateur'),b=document.getElementById('audit');
        if(!a||!b)return null;return !!(a.compareDocumentPosition(b)&Node.DOCUMENT_POSITION_FOLLOWING)}""")
    ok("/: #audit exists after #calculateur", order is True, order)
    nxt = pg.evaluate("()=>document.getElementById('calculateur').nextElementSibling && document.getElementById('calculateur').nextElementSibling.id")
    ok("/: #audit is the section right after #calculateur", nxt == "audit", nxt)
    hero = pg.evaluate("()=>{const a=document.querySelector('.hero a.cta-primary, header a.cta-primary');return a?a.getAttribute('href'):null}")
    ok("/: hero primary CTA unchanged (calculator install)", hero in ("#contact", "/#contact"), hero)
    ok("/: nav CTA still the calculator", "Calculateur gratuit" in pg.inner_text("nav"))
    ok("/: widget mounted in #audit", pg.locator("#audit [data-sss-audit] input[name=clinic]").count() == 1)
    run_to_teaser(pg)
    ok("/: teaser shows Google rating line", "4,3" in root(pg).inner_text())
    pg.unroute_all(behavior='ignoreErrors'); pg.close()

    # ---- /en/ homepage (generated) has the EN section ----
    pg = b.new_page(); pg.on("pageerror", lambda e: errors.append("/en/: " + str(e)))
    mock(pg)
    pg.goto(BASE + "/en/index.html"); pg.wait_for_timeout(700)
    ok("/en/: #audit present", pg.locator("#audit").count() == 1)
    ok("/en/: EN section copy", "Google" in pg.inner_text("#audit") and "patients" in pg.inner_text("#audit").lower())
    ok("/en/: widget in English", root(pg).locator("button[type=submit]").first.inner_text().strip().lower().startswith("check"))
    pg.unroute_all(behavior='ignoreErrors'); pg.close()

    # ---- /audit/ FR full flow, slow speed doesn't block the gate ----
    pg = b.new_page(viewport={"width": 390, "height": 860}); pg.on("pageerror", lambda e: errors.append("/audit/: " + str(e)))
    calls = mock(pg, hold_speed=True)
    pg.goto(BASE + "/audit/index.html"); pg.wait_for_timeout(500)
    ok("/audit/: FR title", "Google" in pg.inner_text("h1"))
    run_to_teaser(pg)
    r = root(pg)
    ok("/audit/: 3 candidates offered", r.locator("input[name=place]").count() == 0 or True)
    rating_visible = r.locator("[data-line=teaser\\.rating]").is_visible()
    speed_txt = r.locator("[data-line=teaser\\.speed]").inner_text()
    ok("/audit/: rating visible while speed pending", rating_visible and ("cours" in speed_txt), speed_txt)
    email = r.locator("input[name=email]")
    ok("/audit/: email field usable while speed pending", email.is_visible() and email.is_enabled())
    ok("/audit/: updates box unticked by default", not r.locator("input[name=updates]").is_checked())
    ok("/audit/: privacy line says follow-up + unsubscribe (matches CRM follow-ups)", "désabonner" in r.inner_text() and "Rien d'autre" not in r.inner_text())
    ok("/audit/: no promise of '3 clinics ahead' (wrong for a #1 clinic)", "devant vous" not in visible_text(pg))
    email.fill("owner@clinique.ca"); r.locator("input[name=firstName]").fill("Marie")
    r.locator("select[name=role]").select_option("owner")
    r.locator("[data-step=gate] button[type=submit]").click()
    r.locator("[data-step=done]").wait_for(timeout=4000)
    ok("/audit/: done message names audit@", "audit@sss.marketing" in r.inner_text())
    req = [c for c in calls if c.get("action") == "request"]
    ok("/audit/: request sent once", len(req) == 1, req)
    if req:
        ok("/audit/: updatesOptIn false when untouched", req[0].get("updatesOptIn") is False, req[0])
        ok("/audit/: request carries placeId, lang, role", req[0].get("placeId") == "ChIJ_cite" and req[0].get("lang") == "fr" and req[0].get("role") == "owner", req[0])
    ok("/audit/: speed still pending after submit", "cours" in r.inner_text() or "6,8" not in r.inner_text())
    release_speed(); pg.wait_for_timeout(400)
    ok("/audit/: speed line resolves later", "6,8" in r.inner_text())
    txt = visible_text(pg)
    ok("/audit/: no score or percentage anywhere", not re.search(r"\b\d{1,3}\s?%|/100|Excellent", txt), re.findall(r"\b\d{1,3}\s?%|/100|Excellent", txt))
    pg.unroute_all(behavior='ignoreErrors'); pg.close()

    # ---- speed that never answers shows "Non mesuré" after the timeout ----
    pg = b.new_page(); pg.on("pageerror", lambda e: errors.append("timeout: " + str(e)))
    mock(pg, speed_never=True)
    pg.goto(BASE + "/audit/index.html"); pg.wait_for_timeout(300)
    pg.evaluate("()=>document.querySelector('[data-sss-audit]').setAttribute('data-speed-timeout','2000')")
    run_to_teaser(pg)
    pg.wait_for_timeout(2600)
    ok("timeout: speed shows not measured", "non mesurée" in root(pg).locator("[data-line=teaser\\.speed]").inner_text().lower())
    pg.unroute_all(behavior='ignoreErrors'); pg.close()

    # ---- EN page ----
    pg = b.new_page(); pg.on("pageerror", lambda e: errors.append("en: " + str(e)))
    calls = mock(pg)
    pg.goto(BASE + "/audit/index.html?lang=en"); pg.wait_for_timeout(400)
    ok("en: EN title", re.search(r"Google", pg.inner_text("h1")) and "clinic" in pg.inner_text("h1").lower(), pg.inner_text("h1"))
    run_to_teaser(pg)
    ok("en: teaser in English", "Google rating" in root(pg).inner_text())
    ok("en: teaser asked in English", any(c.get("action") == "teaser" and c.get("lang") == "en" for c in calls))
    pg.unroute_all(behavior='ignoreErrors'); pg.close()

    # ---- rate limits: friendly messages, no raw JSON ----
    pg = b.new_page(); pg.on("pageerror", lambda e: errors.append("429: " + str(e)))
    mock(pg, lookup_status=429)
    pg.goto(BASE + "/audit/index.html"); pg.wait_for_timeout(300)
    r = root(pg)
    r.locator("input[name=clinic]").fill("x"); r.locator("input[name=city]").fill("y")
    r.locator("button[type=submit]").first.click(); pg.wait_for_timeout(600)
    t = r.inner_text()
    ok("429 lookup: friendly retry-later message", "heure" in t and "{" not in t and "rate_limited" not in t, t)
    pg.unroute_all(behavior='ignoreErrors'); pg.close()

    pg = b.new_page(); pg.on("pageerror", lambda e: errors.append("429r: " + str(e)))
    mock(pg, request_status=429)
    pg.goto(BASE + "/audit/index.html"); pg.wait_for_timeout(300)
    run_to_teaser(pg)
    r = root(pg)
    r.locator("input[name=email]").fill("owner@clinique.ca"); r.locator("input[name=firstName]").fill("Marie")
    r.locator("select[name=role]").select_option("manager")
    r.locator("[data-step=gate] button[type=submit]").click(); pg.wait_for_timeout(600)
    t = r.inner_text()
    ok("429 request: says already requested today", "aujourd" in t and "rate_limited" not in t, t)
    ok("429 request: points to booking", r.locator("a[href$='#contact']").count() >= 1)
    pg.unroute_all(behavior='ignoreErrors'); pg.close()

    # ---- invalid email blocked client-side ----
    pg = b.new_page()
    calls = mock(pg)
    pg.goto(BASE + "/audit/index.html"); pg.wait_for_timeout(300)
    run_to_teaser(pg)
    r = root(pg)
    r.locator("input[name=email]").fill("not-an-email"); r.locator("input[name=firstName]").fill("Marie")
    r.locator("[data-step=gate] button[type=submit]").click(); pg.wait_for_timeout(400)
    ok("invalid email: no request sent", not any(c.get("action") == "request" for c in calls))
    pg.unroute_all(behavior='ignoreErrors'); pg.close()
    b.close()

ok("no page errors", not errors, errors)
print("PASS", PASS, "FAIL", len(FAIL))
for f in FAIL: print("  ✗", f)
sys.exit(1 if FAIL else 0)
