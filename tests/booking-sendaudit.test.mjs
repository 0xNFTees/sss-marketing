// Runs booking.gs in Node with Apps Script stubs and checks the `sendaudit` action.
// Run: node --test tests/booking-sendaudit.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

function load({ aliases = ["audit@sss.marketing"], secret = "s3cret", sendThrows = false } = {}) {
  const sent = [];
  const cache = new Map();
  const ctx = {
    Logger: { log() {} },
    ContentService: {
      MimeType: { JSON: "json" },
      createTextOutput: (t) => ({ text: t, setMimeType() { return this; } }),
    },
    PropertiesService: { getScriptProperties: () => ({ getProperty: (k) => (k === "AUDIT_SEND_SECRET" ? secret : null) }) },
    GmailApp: {
      getAliases: () => aliases,
      sendEmail: (to, subject, body, opts) => { if (sendThrows) throw new Error("quota"); sent.push({ to, subject, body, opts }); },
    },
    CacheService: { getScriptCache: () => ({ get: (k) => cache.get(k) ?? null, put: (k, v) => { cache.set(k, v); } }) },
    MailApp: { sendEmail() {} }, CalendarApp: {}, Session: { getScriptTimeZone: () => "America/Toronto" },
    Utilities: { formatDate: () => "" },
  };
  vm.createContext(ctx);
  vm.runInContext(readFileSync(new URL("../booking.gs", import.meta.url), "utf8"), ctx);
  const post = (body) => JSON.parse(ctx.doPost({ postData: { contents: JSON.stringify(body) } }).text);
  return { post, sent };
}
const OK = { action: "sendaudit", secret: "s3cret", to: "owner@clinique.ca", subject: "Votre audit Google — Clinique de l'Île", html: "<p>Rapport</p>" };

test("wrong secret is forbidden and sends nothing", () => {
  const { post, sent } = load();
  assert.equal(post({ ...OK, secret: "nope" }).error, "forbidden");
  assert.equal(sent.length, 0);
});

test("no secret configured in Script Properties is forbidden", () => {
  const { post } = load({ secret: null });
  assert.equal(post({ ...OK, secret: "" }).error, "forbidden");
});

test("missing recipient or html is invalid_input", () => {
  const { post } = load();
  assert.equal(post({ ...OK, to: "" }).error, "invalid_input");
  assert.equal(post({ ...OK, html: "" }).error, "invalid_input");
  assert.equal(post({ ...OK, to: "not-an-email" }).error, "invalid_input");
});

test("missing audit@ alias fails with alias_missing", () => {
  const { post, sent } = load({ aliases: [] });
  const r = post(OK);
  assert.equal(r.error, "send_failed"); assert.equal(r.detail, "alias_missing"); assert.equal(sent.length, 0);
});

test("valid call sends from audit@ with the subject unescaped", () => {
  const { post, sent } = load();
  assert.deepEqual(post(OK), { ok: true });
  assert.equal(sent.length, 1);
  assert.equal(sent[0].to, "owner@clinique.ca");
  assert.equal(sent[0].subject, "Votre audit Google — Clinique de l'Île");
  assert.equal(sent[0].opts.from, "audit@sss.marketing");
  assert.equal(sent[0].opts.replyTo, "audit@sss.marketing");
  assert.equal(sent[0].opts.htmlBody, "<p>Rapport</p>");
});

test("a Gmail failure is reported as send_failed", () => {
  const { post } = load({ sendThrows: true });
  assert.equal(post(OK).error, "send_failed");
});

test("booking action still routes (unchanged)", () => {
  const { post } = load();
  assert.notEqual(post({ action: "nope" }).error, undefined);
});

test("the same report id is sent only once (lost response, retry)", () => {
  const { post, sent } = load();
  assert.deepEqual(post({ ...OK, reportId: "r-1" }), { ok: true });
  const again = post({ ...OK, reportId: "r-1" });
  assert.equal(again.ok, true); assert.equal(again.duplicate, true);
  assert.equal(sent.length, 1);
  post({ ...OK, reportId: "r-2" });
  assert.equal(sent.length, 2);
});
