#!/usr/bin/env python3
"""CRM (/crm) — admin-only "Audits" view for Google audit drafts.

Supabase auth, REST and the gaudit-admin function are mocked. Run a local server first:
  python3 -m http.server 8123
then:  python3 tests/crm-audits.test.py
"""
import json, sys, time
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123"
PASS = 0
FAIL = []

def ok(name, cond, detail=""):
    global PASS
    if cond: PASS += 1
    else: FAIL.append(name + (" — " + str(detail)[:220] if detail else ""))

USERS = {
    "admin": {"user_id": "u-admin", "email": "hamza@sss.marketing", "name": "Hamza", "role": "admin", "active": True},
    "caller": {"user_id": "u-caller", "email": "wissame@sss.marketing", "name": "Wissame", "role": "caller", "active": True},
}

def session_for(u):
    exp = int(time.time()) + 3600
    return {"access_token": "tok-" + u["role"], "refresh_token": "r", "token_type": "bearer", "expires_in": 3600, "expires_at": exp,
            "user": {"id": u["user_id"], "email": u["email"], "aud": "authenticated", "role": "authenticated", "user_metadata": {"full_name": u["name"]}}}

def drafts():
    return [
        {"id": "r1", "lead_id": "L-203", "clinic": "Clinique Dentaire La Cité", "city": "Montréal", "email": "owner@clinique.ca", "first_name": "Marie",
         "lang": "fr", "ranking_status": "ok", "status": "draft", "created_at": "2026-12-03T14:00:00Z", "sent_at": None},
        {"id": "r2", "lead_id": "L-204", "clinic": "Rose Dental", "city": "Niagara Falls", "email": "info@rose.ca", "first_name": "Tom",
         "lang": "en", "ranking_status": "unavailable", "status": "draft", "created_at": "2026-12-03T13:00:00Z", "sent_at": None},
    ]

def setup(b, who, send_result=None):
    u = USERS[who]
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.add_init_script("try{localStorage.setItem('sss-crm-auth', %s);}catch(e){}" % json.dumps(json.dumps(session_for(u))))
    state = {"drafts": drafts(), "sent": [], "calls": [], "note": ""}

    def rest(route):
        url = route.request.url
        accept = route.request.headers.get("accept", "")
        hdr = {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"}
        if "crm_members" in url:
            if "vnd.pgrst.object" in accept:
                return route.fulfill(status=200, headers=hdr, body=json.dumps(u))
            return route.fulfill(status=200, headers=hdr, body=json.dumps([u]))
        return route.fulfill(status=200, headers=hdr, body="[]")

    def fn(route):
        hdr = {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*"}
        if route.request.method == "OPTIONS":
            return route.fulfill(status=200, headers=hdr, body="ok")
        body = json.loads(route.request.post_data or "{}")
        state["calls"].append(body)
        auth = route.request.headers.get("authorization", "")
        if auth != "Bearer tok-admin":
            return route.fulfill(status=403, headers=hdr, body=json.dumps({"error": "not_admin"}))
        a = body.get("action")
        if a == "list":
            rows = state["sent"] if body.get("status") == "sent" else state["drafts"]
            return route.fulfill(status=200, headers=hdr, body=json.dumps({"reports": rows}))
        if a == "get":
            r = next((x for x in state["drafts"] + state["sent"] if x["id"] == body["id"]), None)
            html = "<html><body><h1>Votre audit Google</h1>" + ("<p>" + state["note"] + "</p>" if state["note"] else "") + "<h2>Votre position dans Google Maps</h2></body></html>"
            return route.fulfill(status=200, headers=hdr, body=json.dumps({"report": dict(r, html=html, personal_note=state["note"]),
                "findings": [{"key": "website.cdcp.gap", "severity": "gap", "section": "website"}, {"key": "website.booking.gap", "severity": "gap", "section": "website"},
                             {"key": "profile.hours.ok", "severity": "ok", "section": "profile"}],
                "overridable": ["maps", "website.cdcp", "website.booking", "profile.hours"]}))
        if a == "override":
            on = body.get("notChecked")
            return route.fulfill(status=200, headers=hdr, body=json.dumps({"html": "<html><body><p>Page RCSD : non vérifiée.</p></body></html>" if on else "<html><body><p>RCSD gap</p></body></html>",
                "findings": [{"key": "website.cdcp.unknown" if on else "website.cdcp.gap", "severity": "unknown" if on else "gap", "section": "website"},
                             {"key": "website.booking.gap", "severity": "gap", "section": "website"}, {"key": "profile.hours.ok", "severity": "ok", "section": "profile"}]}))
        if a == "note":
            state["note"] = body.get("note", "")
            return route.fulfill(status=200, headers=hdr, body=json.dumps({"html": "<html><body><p>" + state["note"] + "</p><h2>Votre position dans Google Maps</h2></body></html>"}))
        if a == "rerun":
            return route.fulfill(status=200, headers=hdr, body=json.dumps({"ranking_status": "ok", "html": "<html><body><h2>Rerun</h2></body></html>"}))
        if a == "send":
            res = send_result or {"ok": True}
            if res.get("ok"):
                r = next(x for x in state["drafts"] if x["id"] == body["id"])
                state["drafts"].remove(r); r = dict(r, status="sent", sent_at="2026-12-03T15:00:00Z"); state["sent"].append(r)
                return route.fulfill(status=200, headers=hdr, body=json.dumps({"ok": True}))
            return route.fulfill(status=409 if res.get("error") == "already_sent" else 502, headers=hdr, body=json.dumps(res))
        return route.fulfill(status=400, headers=hdr, body=json.dumps({"error": "unknown_action"}))

    pg.route("**/rest/v1/**", rest)
    pg.route("**/auth/v1/**", lambda r: r.fulfill(status=200, headers={"Content-Type": "application/json"}, body="{}"))
    pg.route("**/functions/v1/gaudit-admin", fn)
    pg.goto(BASE + "/crm/index.html#audits")
    pg.wait_for_timeout(1500)
    return pg, state, errs

def nav_text(pg):
    return pg.evaluate("()=>document.getElementById('nav').innerText")

with sync_playwright() as p:
    b = p.chromium.launch()

    # ---- caller: no Audits link, view renders nothing for them ----
    pg, st, errs = setup(b, "caller")
    ok("caller: signed in (nav rendered)", "Today" in nav_text(pg), nav_text(pg))
    ok("caller: no Audits link", "Audits" not in nav_text(pg))
    ok("caller: #audits does not show drafts", "Clinique Dentaire La Cité" not in pg.inner_text("#view"))
    ok("caller: never called gaudit-admin", not st["calls"], st["calls"])
    pg.close()

    # ---- admin: nav count, list, open, note, send flow ----
    pg, st, errs = setup(b, "admin")
    nt = nav_text(pg)
    ok("admin: Audits link present", "Audits" in nt, nt)
    cnt = pg.evaluate("()=>{const a=[...document.querySelectorAll('#nav a')].find(x=>x.getAttribute('href')==='#audits');const c=a&&a.querySelector('.count');return c?c.textContent.trim():null}")
    ok("admin: nav count = number of drafts", cnt == "2", cnt)
    view = pg.inner_text("#view")
    ok("admin: drafts listed with clinic and city", "Clinique Dentaire La Cité" in view and "Montréal" in view and "Rose Dental" in view, view[:300])
    ok("admin: unavailable ranking flagged", "ranking" in view.lower())

    pg.click("[data-act=audit-open][data-id=r1]"); pg.wait_for_timeout(500)
    ok("admin: report shown in a sandboxed iframe", pg.locator("iframe.audit-frame[sandbox]").count() == 1)
    srcdoc = pg.evaluate("()=>document.querySelector('iframe.audit-frame').srcdoc")
    ok("admin: iframe holds the report html", "Votre position dans Google Maps" in srcdoc)

    ok("admin: each 'to improve' finding has a 'mark not checked' control", pg.locator("[data-act=audit-override]").count() == 2)
    pg.click("[data-act=audit-override][data-key='website.cdcp']"); pg.wait_for_timeout(400)
    ov = [c for c in st["calls"] if c.get("action") == "override"]
    ok("admin: override sent for website.cdcp", len(ov) == 1 and ov[0].get("key") == "website.cdcp" and ov[0].get("notChecked") is True, ov)
    ok("admin: preview refreshed after override", "non vérifiée" in pg.evaluate("()=>document.querySelector('iframe.audit-frame').srcdoc"))
    ok("admin: overridden finding can be restored", pg.locator("[data-act=audit-override][data-key='website.cdcp'][data-v='0']").count() == 1)
    pg.fill("#auditNote", "Bonjour Marie, voici votre audit.")
    pg.click("[data-act=audit-note]"); pg.wait_for_timeout(400)
    ok("admin: note saved through gaudit-admin", any(c.get("action") == "note" and c.get("note") == "Bonjour Marie, voici votre audit." for c in st["calls"]))
    srcdoc = pg.evaluate("()=>document.querySelector('iframe.audit-frame').srcdoc")
    ok("admin: preview refreshed after note", "Bonjour Marie" in srcdoc)

    pg.click("[data-act=audit-send]"); pg.wait_for_timeout(300)
    ok("admin: send asks for confirmation naming recipient and clinic",
       pg.locator("#modal").is_visible() and "owner@clinique.ca" in pg.inner_text("#modal") and "Clinique Dentaire La Cité" in pg.inner_text("#modal"))
    pg.click("#modal [data-act=modal-close]"); pg.wait_for_timeout(200)
    ok("admin: cancel makes no send call", not any(c.get("action") == "send" for c in st["calls"]))
    pg.click("[data-act=audit-send]"); pg.wait_for_timeout(200)
    pg.click("#modal [data-act=audit-send-go]"); pg.wait_for_timeout(700)
    sends = [c for c in st["calls"] if c.get("action") == "send"]
    ok("admin: confirm sends exactly once", len(sends) == 1 and sends[0].get("id") == "r1", sends)
    cnt = pg.evaluate("()=>{const a=[...document.querySelectorAll('#nav a')].find(x=>x.getAttribute('href')==='#audits');const c=a&&a.querySelector('.count');return c?c.textContent.trim():null}")
    ok("admin: draft count drops after send", cnt == "1", cnt)
    pg.click("[data-act=audit-tab][data-v=sent]"); pg.wait_for_timeout(500)
    ok("admin: sent tab lists the sent report", "Clinique Dentaire La Cité" in pg.inner_text("#view"))
    ok("admin: no page errors", not errs, errs)
    pg.close()

    # ---- admin: failed send keeps the draft and shows the error ----
    pg, st, errs = setup(b, "admin", send_result={"error": "send_failed", "detail": "alias_missing"})
    pg.click("[data-act=audit-open][data-id=r1]"); pg.wait_for_timeout(400)
    pg.click("[data-act=audit-send]"); pg.wait_for_timeout(200)
    pg.click("#modal [data-act=audit-send-go]"); pg.wait_for_timeout(700)
    toast = pg.inner_text("#toast") if pg.locator("#toast").is_visible() else ""
    ok("failed send: error shown (alias)", "audit@" in toast, toast)
    ok("failed send: draft still listed", "Clinique Dentaire La Cité" in pg.inner_text("#view"))
    pg.close()

    pg, st, errs = setup(b, "admin", send_result={"error": "already_sent"})
    pg.click("[data-act=audit-open][data-id=r1]"); pg.wait_for_timeout(400)
    pg.click("[data-act=audit-send]"); pg.wait_for_timeout(200)
    pg.click("#modal [data-act=audit-send-go]"); pg.wait_for_timeout(700)
    toast = pg.inner_text("#toast") if pg.locator("#toast").is_visible() else ""
    ok("already sent: error shown", "already" in toast.lower(), toast)
    pg.close()
    b.close()

print("PASS", PASS, "FAIL", len(FAIL))
for f in FAIL: print("  ✗", f)
sys.exit(1 if FAIL else 0)
