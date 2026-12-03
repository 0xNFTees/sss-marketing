import { deepStrictEqual as eq, ok } from "node:assert/strict";
import { handler, type AdminDeps } from "./handler.ts";
import { FakeDb, fakeNet } from "../gaudit-public/fakes_test_util.ts";
import { buildFindings } from "../_shared/audit/report.ts";

const now = new Date("2026-12-03T15:00:00Z");
const ADMIN = "fd81078a-admin", CALLER = "2025f3a4-caller", OLD_ADMIN = "inactive-admin";

async function seeded(opts: { send?: (body: unknown) => unknown; net?: ReturnType<typeof fakeNet> } = {}) {
  const net = opts.net || fakeNet();
  const db = new FakeDb(() => now);
  db.members.push(
    { user_id: ADMIN, name: "Hamza", role: "admin", active: true },
    { user_id: CALLER, name: "Wissame", role: "caller", active: true },
    { user_id: OLD_ADMIN, name: "Old", role: "admin", active: false },
  );
  db.leads.push({ id: "L-203", email: "owner@clinique.ca", stage: "new", last: "", notes: "" });
  // A lookup + complete report as gaudit-public would leave it.
  db.cache.set("ChIJ_cite", { candidate: { placeId: "ChIJ_cite", name: "Clinique Dentaire La Cité", address: "x" } });
  const sends: unknown[] = [];
  const deps: AdminDeps = {
    db, fetch: ((input: string | URL | Request, init?: RequestInit) => {
      const url = String(input instanceof Request ? input.url : input);
      if (url.startsWith("https://script.example/exec")) {
        const body = JSON.parse(String(init?.body));
        sends.push(body);
        return Promise.resolve(new Response(JSON.stringify(opts.send ? opts.send(body) : { ok: true }), { status: 200 }));
      }
      return net.f(input, init);
    }) as typeof fetch,
    now: () => now, pollMs: 5,
    env: { GOOGLE_API_KEY: "G", RANKING_LOGIN: "l", RANKING_PASSWORD: "p", AUDIT_SEND_URL: "https://script.example/exec", AUDIT_SEND_SECRET: "s3cret" },
    getUserId: (token) => Promise.resolve(token === "tok-admin" ? ADMIN : token === "tok-caller" ? CALLER : token === "tok-old" ? OLD_ADMIN : null),
  };
  // Build a finished draft through the admin rerun path.
  const id = await db.insertReport({ lead_id: "L-203", place_id: "ChIJ_cite", lang: "fr", email: "owner@clinique.ca", first_name: "Marie", role: "owner" });
  await call(deps, "tok-admin", { action: "rerun", id });
  return { db, deps, id, sends, net };
}
async function call(deps: AdminDeps, token: string | null, body: unknown) {
  const r = await handler(new Request("https://x/functions/v1/gaudit-admin", {
    method: "POST", body: JSON.stringify(body),
    headers: { "content-type": "application/json", origin: "https://sss.marketing", ...(token ? { authorization: `Bearer ${token}` } : {}) },
  }), deps);
  return { status: r.status, body: await r.json() };
}

Deno.test("callers, inactive admins and anonymous users are refused on every action", async () => {
  const { deps, id } = await seeded();
  for (const action of ["list", "get", "note", "rerun", "send"]) {
    eq((await call(deps, "tok-caller", { action, id })).status, 403, action);
    eq((await call(deps, "tok-old", { action, id })).status, 403, action);
    eq((await call(deps, null, { action, id })).status, 401, action);
  }
});

Deno.test("list returns drafts with clinic name and city", async () => {
  const { deps } = await seeded();
  const r = await call(deps, "tok-admin", { action: "list", status: "draft" });
  eq(r.status, 200); eq(r.body.reports.length, 1);
  eq(r.body.reports[0].clinic, "Clinique Dentaire La Cité");
  eq(r.body.reports[0].city, "Montréal");
  eq(r.body.reports[0].ranking_status, "ok");
  ok(!("html" in r.body.reports[0]), "list stays light");
});

Deno.test("get returns the html", async () => {
  const { deps, id } = await seeded();
  const r = await call(deps, "tok-admin", { action: "get", id });
  ok(r.body.report.html.includes("Votre position dans Google Maps"));
});

Deno.test("note is stored raw and rendered escaped", async () => {
  const { deps, db, id } = await seeded();
  const r = await call(deps, "tok-admin", { action: "note", id, note: "Bonjour Marie <script>x</script>" });
  eq(r.status, 200);
  eq(db.reports[0].personal_note, "Bonjour Marie <script>x</script>");
  ok(r.body.html.includes("Bonjour Marie &lt;script&gt;"));
  ok(!r.body.html.includes("<script>"));
});

Deno.test("send marks sent, logs one email_sent entry, updates the lead; a 2nd send is refused", async () => {
  const { deps, db, id, sends } = await seeded();
  const r = await call(deps, "tok-admin", { action: "send", id });
  eq(r.status, 200); eq(r.body, { ok: true });
  eq(sends.length, 1);
  // deno-lint-ignore no-explicit-any
  const s = sends[0] as any;
  eq(s.action, "sendaudit"); eq(s.secret, "s3cret"); eq(s.to, "owner@clinique.ca");
  eq(s.subject, "Votre audit Google — Clinique Dentaire La Cité");
  ok(s.html.includes("Votre position dans Google Maps"));
  eq(db.reports[0].status, "sent"); eq(db.reports[0].sent_by, ADMIN); ok(db.reports[0].sent_at);
  eq(db.logs.length, 1);
  eq(db.logs[0].lead, "L-203"); eq(db.logs[0].outcome, "email_sent"); eq(db.logs[0].by, "Hamza"); eq(db.logs[0].by_id, ADMIN);
  eq(db.leads[0].stage, "contacted"); eq(db.leads[0].last, "2026-12-03");
  const again = await call(deps, "tok-admin", { action: "send", id });
  eq(again.status, 409); eq(again.body.error, "already_sent"); eq(sends.length, 1);
});

Deno.test("send does not move a lead backwards from a later stage", async () => {
  const { deps, db, id } = await seeded();
  db.leads[0].stage = "talking";
  await call(deps, "tok-admin", { action: "send", id });
  eq(db.leads[0].stage, "talking");
});

Deno.test("a failed send leaves the draft, writes no log and surfaces the error", async () => {
  const { deps, db, id } = await seeded({ send: () => ({ error: "send_failed", detail: "alias_missing" }) });
  const r = await call(deps, "tok-admin", { action: "send", id });
  eq(r.status, 502); eq(r.body, { error: "send_failed", detail: "alias_missing" });
  eq(db.reports[0].status, "draft"); eq(db.logs.length, 0);
});

Deno.test("send refuses a draft whose report is still being prepared", async () => {
  const { deps, db, id } = await seeded();
  db.reports[0].ranking_status = "pending"; db.reports[0].html = "";
  eq((await call(deps, "tok-admin", { action: "send", id })).body.error, "not_ready");
});

Deno.test("rerun forces a fresh ranking check", async () => {
  const { deps, id, net } = await seeded();
  const before = net.calls.filter((u) => u.includes("dataforseo")).length;
  const r = await call(deps, "tok-admin", { action: "rerun", id });
  eq(r.body.ranking_status, "ok");
  eq(net.calls.filter((u) => u.includes("dataforseo")).length, before + 1);
});

Deno.test("rerun at the daily cap returns unavailable without calling the ranking service", async () => {
  const { deps, db, id, net } = await seeded();
  for (let i = 0; i < 40; i++) db.hits.push({ kind: "ranking", ip_hash: "z" + i, at: now.toISOString() });
  const before = net.calls.filter((u) => u.includes("dataforseo")).length;
  const r = await call(deps, "tok-admin", { action: "rerun", id });
  eq(r.body.ranking_status, "unavailable");
  eq(net.calls.filter((u) => u.includes("dataforseo")).length, before);
  ok(buildFindings(db.reports[0].data, now).some((f) => f.key === "maps.unavailable"));
});

Deno.test("send reads the stage of the report's own lead even when the lead has another email", async () => {
  const { deps, db, id } = await seeded();
  db.leads[0].email = "info@clinique.ca"; // lead matched by website domain, different address
  db.leads[0].stage = "talking";
  await call(deps, "tok-admin", { action: "send", id });
  eq(db.leads[0].stage, "talking");
});

Deno.test("FIX#3 override action marks a finding not checked and re-renders", async () => {
  const { deps, db, id } = await seeded();
  const r = await call(deps, "tok-admin", { action: "override", id, key: "website.cdcp", notChecked: true });
  eq(r.status, 200);
  eq(db.reports[0].data.notChecked, ["website.cdcp"]);
  ok(r.body.html.includes("Page RCSD : non vérifiée"));
  const g = await call(deps, "tok-admin", { action: "get", id });
  ok(g.body.findings.some((f: { key: string; severity: string }) => f.key === "website.cdcp.unknown"));
  const back = await call(deps, "tok-admin", { action: "override", id, key: "website.cdcp", notChecked: false });
  eq(db.reports[0].data.notChecked, []); ok(!back.body.html.includes("Page RCSD : non vérifiée"));
  eq((await call(deps, "tok-admin", { action: "override", id, key: "bogus", notChecked: true })).status, 400);
});

Deno.test("FIX send passes the report id so Apps Script can refuse a duplicate", async () => {
  const { deps, id, sends } = await seeded();
  await call(deps, "tok-admin", { action: "send", id });
  // deno-lint-ignore no-explicit-any
  eq((sends[0] as any).reportId, id);
});
