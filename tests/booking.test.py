#!/usr/bin/env python3
"""Booking calendar: what a visitor sees when the booking service is well, slow, or failing.

Covers every page that carries the calendar, in French and English. The service is
simulated, so no real booking is ever made. Everything runs at the same time;
allow about 45 seconds (the "never answers" case waits out the real time limits).

Run a local server from the repo root first:
  python3 -m http.server 8123
"""
import asyncio, datetime, json, re, sys
from urllib.parse import urlparse, parse_qs
from playwright.async_api import async_playwright

BASE = "http://localhost:8123"
PAGES = {"/": "fr", "/en/": "en", "/fetes/": "fr", "/en/holidays/": "en"}
CORS = {"access-control-allow-origin": "*"}
TEXT = {
    "fr": {"down": "Impossible de joindre le service", "retry": "Réessayer", "tz": "heure de l'Est",
           "unconfirmed": "Nous n'avons pas reçu la confirmation", "taken": "vient d'être réservé"},
    "en": {"down": "Could not reach the booking service", "retry": "Try again", "tz": "Eastern time",
           "unconfirmed": "We did not get a confirmation back", "taken": "was just booked"},
}
PASS, FAIL = [], []


def ok(name, cond, detail=""):
    (PASS if cond else FAIL).append(name + ("" if cond else f": {str(detail)[:200]}"))


def slots_between(q, times):
    d = datetime.date.fromisoformat(q["start"][0])
    end = datetime.date.fromisoformat(q["end"][0])
    out = {}
    while d <= end:
        if d.weekday() in (0, 1, 3, 4):
            out[d.isoformat()] = times
        d += datetime.timedelta(days=1)
    return out


class Api:
    """The booking service. `gets` and `posts` list one behaviour per call; the last one repeats."""

    def __init__(self, gets=("ok",), posts=("ok",), times=("14:00", "15:00")):
        self.gets, self.posts, self.times = list(gets), list(posts), list(times)
        self.n_get, self.bodies = 0, []

    async def handle(self, route):
        rq = route.request
        if rq.method == "POST":
            how = self.posts[min(len(self.bodies), len(self.posts) - 1)]
            self.bodies.append(json.loads(rq.post_data))
        else:
            how = self.gets[min(self.n_get, len(self.gets) - 1)]
            self.n_get += 1
        if how == "drop":
            return await route.abort()
        if how == "hang":
            return
        if how == "html":
            return await route.fulfill(status=200, content_type="text/html", headers=CORS, body="<html>Sorry, unable to open the file.</html>")
        if how.startswith("error:"):
            return await route.fulfill(json={"error": how[6:]}, headers=CORS)
        if rq.method == "POST":
            return await route.fulfill(json={"ok": True, "summary": "Booked", "googleLink": "https://calendar.google.com/x"}, headers=CORS)
        q = parse_qs(urlparse(rq.url).query)
        await route.fulfill(json={"tz": "America/Montreal", "slots": slots_between(q, self.times)}, headers=CORS)


async def open_page(browser, path, api, tz="America/Toronto", now=None):
    ctx = await browser.new_context(timezone_id=tz)
    pg = await ctx.new_page()
    if now:
        await pg.clock.set_fixed_time(now)
    await pg.route(re.compile(r"^https://(?!localhost)"), lambda r: r.abort())
    await pg.route(re.compile(r"script\.google\.com"), api.handle)
    await pg.goto(BASE + path, wait_until="domcontentloaded")
    return pg


async def loads(b, path, label, gets, calls):
    api = Api(gets)
    pg = await open_page(b, path, api)
    try:
        await pg.wait_for_selector("#bookingTimes button.bk-time", timeout=15000)
        ok(f"{path} {label}: times shown", True)
    except Exception:
        ok(f"{path} {label}: times shown", False, await pg.text_content("#bookingTimes"))
    ok(f"{path} {label}: {calls} call(s)", api.n_get == calls, api.n_get)
    t = TEXT[PAGES[path]]
    ok(f"{path} times labelled as Eastern", t["tz"] in await pg.text_content(".bk-meta"))
    await pg.context.close()


async def down_then_retry(b, path):
    t = TEXT[PAGES[path]]
    api = Api(["drop", "drop", "drop", "ok"])
    pg = await open_page(b, path, api)
    await pg.wait_for_selector(".bk-retry", timeout=15000)
    txt = await pg.text_content("#bookingTimes")
    ok(f"{path} down: message and button in the page language", t["down"] in txt and t["retry"] in txt, txt)
    ok(f"{path} down: gave up after 3 tries", api.n_get == 3, api.n_get)
    await pg.click(".bk-retry")
    await pg.wait_for_selector("#bookingTimes button.bk-time", timeout=8000)
    ok(f"{path} down: button brings the times back", await pg.locator(".bk-retry").count() == 0)
    await pg.context.close()


async def never_answers(b, path):
    api = Api(["hang"])
    pg = await open_page(b, path, api)
    try:
        await pg.wait_for_selector(".bk-retry", timeout=50000)
        ok(f"{path} no answer: ends in a message, not endless loading", True)
    except Exception:
        ok(f"{path} no answer: ends in a message, not endless loading", False)
    ok(f"{path} no answer: not left busy", await pg.get_attribute("#bookingTimes", "aria-busy") is None)
    await pg.context.close()


async def book(b, path, posts, check):
    api = Api(posts=posts)
    pg = await open_page(b, path, api)
    await pg.click("#bookingTimes button.bk-time >> nth=0")
    await pg.fill("#bookingFieldName", "Test")
    await pg.fill("#bookingFieldEmail", "test@example.com")
    await pg.click("#bookingSubmitBtn")
    await check(pg, api)
    await pg.context.close()


async def booked(pg, api):
    path = urlparse(pg.url).path
    await pg.wait_for_selector("#bookingSuccess.is-visible", timeout=8000)
    p = api.bodies[0]
    ok(f"{path} booking confirmed", True)
    ok(f"{path} payload", p["lang"] == PAGES[path] and p["slot"] == "14:00" and p["tz"] == "America/Montreal"
       and re.fullmatch(r"\d{4}-\d\d-\d\d", p["date"]), p)


async def dropped(pg, api):
    path = urlparse(pg.url).path
    await pg.wait_for_function("document.getElementById('bookingFormStatus').textContent.trim().length>0")
    txt = await pg.text_content("#bookingFormStatus")
    ok(f"{path} lost reply: says to check the inbox", TEXT[PAGES[path]]["unconfirmed"] in txt, txt)
    await pg.wait_for_timeout(3500)
    ok(f"{path} lost reply: never sent twice", len(api.bodies) == 1, len(api.bodies))
    ok(f"{path} lost reply: form usable again", await pg.is_enabled("#bookingSubmitBtn"))


async def taken(pg, api):
    path = urlparse(pg.url).path
    await pg.wait_for_function("document.getElementById('bookingFormStatus').textContent.trim().length>0")
    txt = await pg.text_content("#bookingFormStatus")
    ok(f"{path} slot taken message", TEXT[PAGES[path]]["taken"] in txt, txt)
    await pg.wait_for_timeout(800)
    ok(f"{path} slot taken: times loaded again", api.n_get == 2, api.n_get)


async def time_zones(b):
    # Monday Jan 4 2027, 12:30 in Montreal, 13:30 in Halifax, 10:30 in Vancouver:
    # BC and Alberta stay on daylight time all year since 2026, so their winter gap
    # with Montreal is one hour smaller than it used to be.
    now = datetime.datetime(2027, 1, 4, 17, 30, tzinfo=datetime.timezone.utc)
    for tz, theirs in (("America/Vancouver", "12:00 your time"), ("America/Edmonton", "13:00 your time"), ("America/Halifax", "15:00 your time"), ("America/Toronto", None)):
        pg = await open_page(b, "/en/", Api(times=("12:00", "13:00", "14:00")), tz=tz, now=now)
        await pg.wait_for_selector("#bookingTimes button.bk-time")
        times = [x.strip() for x in await pg.locator("#bookingTimes button.bk-time").all_text_contents()]
        ok(f"{tz}: only times past in Montreal are hidden", times == ["13:00", "14:00"], times)
        await pg.click("#bookingTimes button.bk-time >> nth=1")
        dt = await pg.text_content("#bookingConfirmDatetime")
        ok(f"{tz}: visitor's own time", (theirs in dt) if theirs else ("your time" not in dt), dt)
        await pg.context.close()


async def holidays(b, path):
    # Thursday Dec 24 2026, 18:00 in Montreal. The service offers Friday the 25th and Jan 1; the page must not.
    pg = await open_page(b, path, Api(), now=datetime.datetime(2026, 12, 24, 23, 0, tzinfo=datetime.timezone.utc))
    await pg.wait_for_selector("#bookingTimes button.bk-time")
    days = "els => els.map(e => [e.textContent.match(/\\d+/)[0], !e.disabled])"
    week = await pg.eval_on_selector_all("#bookingDays button", days)
    ok(f"{path} skips Dec 25 to the next open week, Jan 1 closed", [d for d, on in week if on] == ["28", "29", "31"], week)
    await pg.click("#bookingPrev")
    await pg.wait_for_timeout(300)
    week = await pg.eval_on_selector_all("#bookingDays button", days)
    ok(f"{path} Dec 25 can't be picked", len(week) == 7 and not dict(week)["25"], week)
    await pg.context.close()


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        jobs = [time_zones(b)]
        for path in PAGES:
            jobs += [loads(b, path, "healthy", ["ok"], 1), loads(b, path, "one dropped request", ["drop", "ok"], 2),
                     loads(b, path, "HTML error page", ["html", "ok"], 2), loads(b, path, "server_error", ["error:server_error", "ok"], 2),
                     down_then_retry(b, path), book(b, path, ["ok"], booked), book(b, path, ["drop"], dropped),
                     book(b, path, ["error:slot_taken"], taken), holidays(b, path)]
        jobs += [never_answers(b, "/"), never_answers(b, "/en/")]
        gate = asyncio.Semaphore(8)

        async def run(j):
            async with gate:
                try:
                    await j
                except Exception as e:
                    ok(getattr(j, "__name__", "job"), False, e)
        await asyncio.gather(*(run(j) for j in reversed(jobs)))
        await b.close()
    print("PASS", len(PASS), "FAIL", len(FAIL))
    for f in FAIL:
        print("  x", f)
    sys.exit(1 if FAIL else 0)

asyncio.run(main())
