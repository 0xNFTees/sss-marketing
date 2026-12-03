import { deepStrictEqual as eq, ok } from "node:assert/strict";
import { handler, type Deps } from "./handler.ts";
import { FakeDb, fakeNet } from "./fakes_test_util.ts";

let now = new Date("2026-12-03T15:00:00Z");
function setup(net = fakeNet()) {
  const db = new FakeDb(() => now);
  const bg: Promise<unknown>[] = [];
  const deps: Deps = {
    db, fetch: net.f, now: () => now, waitUntil: (p) => bg.push(p), pollMs: 5,
    env: { GOOGLE_API_KEY: "G", RANKING_LOGIN: "l", RANKING_PASSWORD: "p", IP_SALT: "s" },
  };
  return { db, deps, bg, net };
}
function req(body: unknown, ip = "1.2.3.4", origin = "https://sss.marketing") {
  return new Request("https://x/functions/v1/gaudit-public", {
    method: "POST", body: JSON.stringify(body),
    headers: { "content-type": "application/json", "x-forwarded-for": ip, origin },
  });
}
const call = async (deps: Deps, body: unknown, ip?: string) => {
  const r = await handler(req(body, ip), deps);
  return { status: r.status, body: await r.json(), headers: r.headers };
};
const REQ = { action: "request", placeId: "ChIJ_cite", email: "Owner@Clinique.ca", firstName: "Marie", role: "owner", lang: "fr", updatesOptIn: false };

Deno.test("lookup returns at most 3 candidates; 6th lookup in an hour is rate limited", async () => {
  const { deps } = setup();
  const r = await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  eq(r.status, 200); eq(r.body.candidates.length, 3);
  for (let i = 0; i < 4; i++) eq((await call(deps, { action: "lookup", name: "x", city: "y" })).status, 200);
  const sixth = await call(deps, { action: "lookup", name: "x", city: "y" });
  eq(sixth.status, 429); eq(sixth.body.error, "rate_limited");
  eq((await call(deps, { action: "lookup", name: "x", city: "y" }, "9.9.9.9")).status, 200, "other visitors unaffected");
});

Deno.test("lookup with a missing name is invalid", async () => {
  const { deps } = setup();
  eq((await call(deps, { action: "lookup", name: "", city: "Montréal" })).status, 400);
});

Deno.test("teaser refuses a placeId no lookup returned", async () => {
  const { deps } = setup();
  eq((await call(deps, { action: "teaser", placeId: "ChIJ_random" })).status, 404);
});

Deno.test("teaser returns clinic data and lines; reuses the cache within 24 h", async () => {
  const { deps, net } = setup();
  await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  const t = await call(deps, { action: "teaser", placeId: "ChIJ_cite", lang: "fr" });
  eq(t.status, 200);
  eq(t.body.clinic.name, "Clinique Dentaire La Cité");
  eq(t.body.clinic.reviewCount, 132);
  ok(t.body.lines.length >= 3);
  eq(t.body.speedPending, true);
  const before = net.calls.filter((u) => u.includes("/v1/places/ChIJ_cite")).length;
  await call(deps, { action: "teaser", placeId: "ChIJ_cite", lang: "fr" });
  eq(net.calls.filter((u) => u.includes("/v1/places/ChIJ_cite")).length, before, "details not fetched again");
});

Deno.test("teaser for a clinic without a website is unreachable but still has clinic data", async () => {
  const { deps } = setup();
  await call(deps, { action: "lookup", name: "La Cité", city: "Laval" });
  const t = await call(deps, { action: "teaser", placeId: "ChIJ_cite2", lang: "en" });
  eq(t.status, 200);
  eq(t.body.site.reachable, false);
  eq(t.body.speedPending, false);
  ok(t.body.clinic.name);
});

Deno.test("speed returns LCP seconds and its line", async () => {
  const { deps } = setup();
  await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  await call(deps, { action: "teaser", placeId: "ChIJ_cite", lang: "fr" });
  const s = await call(deps, { action: "speed", placeId: "ChIJ_cite", lang: "fr" });
  eq(s.body.speed, { lcpSeconds: 6.8 });
  ok(s.body.line.text.includes("6,8"));
});

Deno.test("request with an invalid email is rejected with no writes", async () => {
  const { deps, db } = setup();
  await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  const r = await call(deps, { ...REQ, email: "not-an-email" });
  eq(r.status, 400); eq(db.writes, 0);
});

Deno.test("request creates a lead and one draft, then completes the report in the background", async () => {
  const { deps, db, bg, net } = setup();
  await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  const r = await call(deps, REQ);
  eq(r.status, 200); eq(r.body, { ok: true });
  eq(db.leads.length, 1);
  const lead = db.leads[0];
  eq(lead.id, "L-203"); eq(lead.email, "owner@clinique.ca"); eq(lead.consent, "inquiry");
  eq(lead.stage, "new"); eq(lead.owner, ""); eq(lead.city, "Montréal"); eq(lead.prov, "QC"); eq(lead.lang, "FR");
  eq(db.reports.length, 1); eq(db.reports[0].status, "draft"); eq(db.reports[0].lead_id, "L-203");
  ok(!net.calls.some((u) => u.includes("dataforseo")), "ranking not called before the response");
  await Promise.all(bg);
  eq(db.reports[0].ranking_status, "ok");
  ok(db.reports[0].html.includes("Votre position dans Google Maps"));
  eq(db.reports[0].data.ranking.position, 5);
});

Deno.test("a 2nd request from the same visitor within 24 h is rate limited and writes nothing", async () => {
  const { deps, db, bg } = setup();
  await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  await call(deps, REQ);
  await Promise.all(bg);
  const w = db.writes;
  const r = await call(deps, { ...REQ, email: "other@clinique.ca" });
  eq(r.status, 429); eq(r.body.error, "rate_limited"); eq(db.writes, w);
});

Deno.test("existing lead matched by email is updated, not duplicated; one draft per email+clinic", async () => {
  const { deps, db, bg } = setup();
  db.leads.push({ id: "L-012", email: "owner@clinique.ca", clinic: "La Cité", consent: "published", notes: "old", web: "" });
  await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  await call(deps, REQ);
  await call(deps, REQ, "5.5.5.5");
  await Promise.all(bg);
  eq(db.leads.length, 1);
  eq(db.leads[0].id, "L-012");
  eq(db.leads[0].consent, "published", "existing consent basis kept");
  ok(String(db.leads[0].notes).startsWith("old\n"));
  eq(db.reports.filter((r) => r.status === "draft").length, 1);
});

Deno.test("existing lead matched by website domain", async () => {
  const { deps, db } = setup();
  db.leads.push({ id: "L-050", email: "", web: "https://www.cliniquelacite.ca/fr", consent: "" });
  await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  await call(deps, REQ);
  eq(db.leads.length, 1); eq(db.leads[0].id, "L-050"); eq(db.leads[0].email, "owner@clinique.ca");
});

Deno.test("updates opt-in stores express consent", async () => {
  const { deps, db } = setup();
  await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  await call(deps, { ...REQ, updatesOptIn: true });
  eq(db.leads[0].consent, "express");
});

Deno.test("ranking failure still produces a draft with html and ranking unavailable", async () => {
  const { deps, db, bg } = setup(fakeNet({ rankingFails: true }));
  await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  await call(deps, REQ);
  await Promise.all(bg);
  eq(db.reports[0].ranking_status, "unavailable");
  ok(db.reports[0].html.length > 500);
  ok(!db.reports[0].html.includes("#0"));
});

Deno.test("global ranking cap: over 40 checks a day marks ranking unavailable without calling the service", async () => {
  const { deps, db, bg, net } = setup();
  for (let i = 0; i < 40; i++) db.hits.push({ kind: "ranking", ip_hash: "x" + i, at: now.toISOString() });
  await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  await call(deps, REQ);
  await Promise.all(bg);
  eq(db.reports[0].ranking_status, "unavailable");
  ok(!net.calls.some((u) => u.includes("dataforseo")));
});

Deno.test("a clinic's ranking is checked at most once per 24 h", async () => {
  const { deps, db, bg, net } = setup();
  await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  await call(deps, REQ);
  await call(deps, { ...REQ, email: "manager@clinique.ca" }, "7.7.7.7");
  await Promise.all(bg);
  eq(net.calls.filter((u) => u.includes("dataforseo")).length, 1);
  eq(db.reports.length, 2);
});

Deno.test("CORS: unknown origins get the sss.marketing origin back", async () => {
  const { deps } = setup();
  const r = await handler(new Request("https://x", { method: "OPTIONS", headers: { origin: "https://evil.example" } }), deps);
  eq(r.headers.get("Access-Control-Allow-Origin"), "https://sss.marketing");
  const r2 = await handler(new Request("https://x", { method: "OPTIONS", headers: { origin: "http://localhost:8123" } }), deps);
  eq(r2.headers.get("Access-Control-Allow-Origin"), "http://localhost:8123");
});

Deno.test("unknown action is a 400", async () => {
  const { deps } = setup();
  eq((await call(deps, { action: "nope" })).status, 400);
});

// ---- final-review fixes ----
Deno.test("FIX#1 domain match is exact: bigsmile.ca is not smile.ca", async () => {
  const net = fakeNet();
  const { deps, db } = setup(net);
  db.leads.push({ id: "L-090", email: "", web: "https://www.notcliniquelacite.ca/", consent: "" });
  await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  await call(deps, REQ);
  eq(db.leads.length, 2, "no merge into a lead whose domain only contains ours");
});

Deno.test("FIX#1 domain match skipped when the lead belongs to another email at another domain", async () => {
  const { deps, db } = setup();
  db.leads.push({ id: "L-091", email: "someone@gmail.com", web: "https://cliniquelacite.ca/", consent: "" });
  await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  await call(deps, REQ);
  eq(db.leads.length, 2);
});

Deno.test("FIX#1 domain match allowed when the lead's email is at the clinic's domain", async () => {
  const { deps, db } = setup();
  db.leads.push({ id: "L-092", email: "info@cliniquelacite.ca", web: "https://cliniquelacite.ca/", consent: "" });
  await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  await call(deps, { ...REQ, email: "owner@cliniquelacite.ca" });
  eq(db.leads.length, 1); eq(db.leads[0].id, "L-092");
});

Deno.test("FIX#4 global daily lookup cap applies across visitors", async () => {
  const { deps, db } = setup();
  for (let i = 0; i < 300; i++) db.hits.push({ kind: "lookup", ip_hash: "other" + i, at: now.toISOString() });
  const r = await call(deps, { action: "lookup", name: "x", city: "y" }, "8.8.8.8");
  eq(r.status, 429);
});

Deno.test("FIX a failed request does not lock the visitor out", async () => {
  const { deps, db } = setup();
  await call(deps, { action: "lookup", name: "La Cité", city: "Montréal" });
  const orig = db.insertLead.bind(db);
  db.insertLead = () => Promise.reject(new Error("db down"));
  eq((await call(deps, REQ)).status, 502);
  db.insertLead = orig;
  eq((await call(deps, REQ)).status, 200, "retry allowed after a server failure");
});
