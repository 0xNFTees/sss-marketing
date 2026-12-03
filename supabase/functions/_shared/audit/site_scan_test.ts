import { deepStrictEqual as assertEquals } from "node:assert/strict";
import { detectBooking, detectCdcp, extractPhones, napMatch, scanSite } from "./site_scan.ts";

const vendors = ["https://dentitek.ca/rdv/x", "https://www.gorendezvous.com/clinique", "https://bookappt.com/a",
  "https://sesame.care/x", "https://clinic.janeapp.com", "https://x.cliniko.com/bookings", "https://dentalhub.ca/b",
  "https://www.localmed.com/x", "https://nexhealth.com/x", "https://www.zocdoc.com/x"];

Deno.test("detectBooking finds each known booking vendor link", () => {
  for (const v of vendors) {
    assertEquals(detectBooking(`<a href="${v}">RDV</a>`).found, true, v);
  }
});

Deno.test("detectBooking finds FR and EN online-booking anchor text", () => {
  assertEquals(detectBooking(`<a href="/x">Prendre rendez-vous en ligne</a>`).found, true);
  assertEquals(detectBooking(`<a href="/y">Book online</a>`).found, true);
});

Deno.test("detectBooking is false for a phone-only page", () => {
  assertEquals(detectBooking(`<a href="tel:5145550101">Appelez-nous</a>`).found, false);
});

Deno.test("detectCdcp finds cdcp/rcsd links and plan names", () => {
  assertEquals(detectCdcp(`<a href="/cdcp">x</a>`).found, true);
  assertEquals(detectCdcp(`<a href="https://c.ca/rcsd/">x</a>`).found, true);
  assertEquals(detectCdcp(`<cdcp-calculator></cdcp-calculator><script src="/cdcp-calculator/x.js"></script>`).found, true);
  assertEquals(detectCdcp(`<p>Nous acceptons le Régime canadien de soins dentaires</p>`).found, true);
  assertEquals(detectCdcp(`<p>We accept the Canadian Dental Care Plan</p>`).found, true);
  assertEquals(detectCdcp(`<p>Bienvenue</p>`).found, false);
});

Deno.test("extractPhones normalises tel links to 10 digits", () => {
  assertEquals(extractPhones('<a href="tel:+1-514-555-0101">'), ["5145550101"]);
  assertEquals(extractPhones('<p>Tél. : (450) 555-0199</p>'), ["4505550199"]);
});

Deno.test("napMatch compares site phones with the Google phone", () => {
  assertEquals(napMatch(["5145550101"], "+1 514-555-0101"), "match");
  assertEquals(napMatch(["4505550199"], "+1 514-555-0101"), "mismatch");
  assertEquals(napMatch([], "+1 514-555-0101"), "unknown");
  assertEquals(napMatch(["5145550101"], null), "unknown");
});

Deno.test("scanSite with no website is unreachable and empty", async () => {
  const f = (() => { throw new Error("should not fetch"); }) as unknown as typeof fetch;
  assertEquals(await scanSite(null, f), { reachable: false, booking: null, cdcp: null, phones: [] });
});

Deno.test("scanSite marks a throwing fetcher unreachable", async () => {
  const f = (() => Promise.reject(new Error("ECONNRESET"))) as unknown as typeof fetch;
  assertEquals((await scanSite("https://x.ca", f)).reachable, false);
});

Deno.test("scanSite reads a homepage", async () => {
  const html = `<a href="https://www.gorendezvous.com/c">Réserver</a><a href="tel:5145550101">t</a><a href="/rcsd">RCSD</a>`;
  const f = ((_u: string) => Promise.resolve(new Response(html, { status: 200 }))) as unknown as typeof fetch;
  const r = await scanSite("https://x.ca", f);
  assertEquals(r.reachable, true);
  assertEquals(r.booking?.found, true);
  assertEquals(r.cdcp?.found, true);
  assertEquals(r.phones, ["5145550101"]);
});

Deno.test("scanSite treats HTTP 500 as unreachable", async () => {
  const f = (() => Promise.resolve(new Response("err", { status: 500 }))) as unknown as typeof fetch;
  assertEquals((await scanSite("https://x.ca", f)).reachable, false);
});
