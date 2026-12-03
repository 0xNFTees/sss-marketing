import { deepStrictEqual as eq, ok } from "node:assert/strict";
import { searchClinics, placeDetails } from "./places.ts";
import { mobileSpeed } from "./pagespeed.ts";
import { mapsRanking } from "./ranking.ts";

const fx = (n: string) => Deno.readTextFileSync(new URL(`./fixtures/${n}`, import.meta.url));
type Call = { url: string; init?: RequestInit };
function fakeFetch(body: string, status = 200, calls: Call[] = []): typeof fetch {
  return ((url: string, init?: RequestInit) => {
    calls.push({ url: String(url), init });
    return Promise.resolve(new Response(body, { status }));
  }) as unknown as typeof fetch;
}
const creds = { login: "l", password: "p" };

Deno.test("searchClinics returns at most 3 candidates and sends a field mask", async () => {
  const calls: Call[] = [];
  const r = await searchClinics("La Cité", "Montréal", "KEY", fakeFetch(fx("places_search.json"), 200, calls));
  eq(r.length, 3);
  eq(r[0], { placeId: "ChIJ_cite", name: "Clinique Dentaire La Cité", address: "3575 Av. du Parc, Montréal, QC H2X 3P9, Canada" });
  const h = new Headers(calls[0].init?.headers);
  ok(h.get("X-Goog-FieldMask")?.includes("places.id"));
  eq(h.get("X-Goog-Api-Key"), "KEY");
  const body = JSON.parse(String(calls[0].init?.body));
  eq(body.includedType, "dentist");
  eq(body.regionCode, "CA");
});

Deno.test("searchClinics returns [] when Places finds nothing", async () => {
  eq(await searchClinics("zzz", "nowhere", "K", fakeFetch("{}")), []);
});

Deno.test("placeDetails maps fields and takes the newest review date", async () => {
  const p = await placeDetails("ChIJ_cite", "K", fakeFetch(fx("places_details.json")));
  eq(p.latestReviewAt, "2026-10-23T09:30:00Z");
  eq(p.reviewCount, 132);
  eq(p.rating, 4.3);
  eq(p.phone, "+1 514-555-0101");
  eq(p.website, "https://cliniquelacite.ca/");
  eq(p.hoursSet, true);
  eq(p.photoCount, 3);
  eq(p.lat, 45.5101);
});

Deno.test("placeDetails handles a place with no reviews, phone or site", async () => {
  const p = await placeDetails("x", "K", fakeFetch(JSON.stringify({ id: "x", displayName: { text: "X" } })));
  eq(p.reviewCount, 0); eq(p.rating, null); eq(p.latestReviewAt, null); eq(p.phone, null); eq(p.website, null); eq(p.hoursSet, false);
});

Deno.test("mobileSpeed reads LCP in seconds, 1 decimal", async () => {
  eq(await mobileSpeed("https://x.ca", "K", fakeFetch(fx("psi_mobile.json"))), { lcpSeconds: 6.8 });
});

Deno.test("mobileSpeed returns null when the call fails", async () => {
  const f = (() => Promise.reject(new Error("timeout"))) as unknown as typeof fetch;
  eq(await mobileSpeed("https://x.ca", "K", f), null);
  eq(await mobileSpeed("https://x.ca", "K", fakeFetch("{}", 500)), null);
});

Deno.test("mapsRanking finds the clinic's position and the 3 above it", async () => {
  const r = await mapsRanking("dentiste Montréal", 45.5, -73.5, "ChIJ_cite", creds, fakeFetch(fx("ranking_maps.json")));
  eq(r.status, "ok");
  eq(r.position, 5);
  eq(r.above.map((a) => a.placeId), ["ChIJ_b", "ChIJ_g", "ChIJ_d"]);
});

Deno.test("mapsRanking returns null position and the top 3 when the clinic is absent", async () => {
  const r = await mapsRanking("dentiste Montréal", 45.5, -73.5, "ChIJ_nope", creds, fakeFetch(fx("ranking_maps.json")));
  eq(r.status, "ok");
  eq(r.position, null);
  eq(r.above.map((a) => a.placeId), ["ChIJ_a", "ChIJ_b", "ChIJ_g"]);
});

Deno.test("mapsRanking for a clinic ranked 1st has nobody above", async () => {
  const r = await mapsRanking("q", 1, 1, "ChIJ_a", creds, fakeFetch(fx("ranking_maps.json")));
  eq(r.position, 1); eq(r.above, []);
});

Deno.test("mapsRanking is unavailable on HTTP 500 or a task error", async () => {
  eq((await mapsRanking("q", 1, 1, "p", creds, fakeFetch("x", 500))).status, "unavailable");
  eq((await mapsRanking("q", 1, 1, "p", creds, fakeFetch(JSON.stringify({ tasks: [{ status_code: 40501 }] })))).status, "unavailable");
});
