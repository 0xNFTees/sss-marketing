import { deepStrictEqual as eq, ok } from "node:assert/strict";
import { buildFindings, renderReportHtml, subjectLine, teaser, topGaps, type AuditData } from "./report.ts";
import type { Place } from "./places.ts";

const NOW = new Date("2026-12-03T12:00:00Z");
function place(over: Partial<Place> = {}): Place {
  return {
    placeId: "ChIJ_cite", name: "Clinique Dentaire La Cité", address: "3575 Av. du Parc, Montréal, QC",
    lat: 45.5, lng: -73.5, phone: "+1 514-555-0101", website: "https://cliniquelacite.ca/",
    rating: 4.3, reviewCount: 40, latestReviewAt: "2026-10-23T09:30:00Z", hoursSet: true, photoCount: 4,
    categories: ["dentist"], ...over,
  };
}
function data(over: Partial<AuditData> = {}): AuditData {
  return {
    clinic: place(),
    ranking: { status: "ok", position: 5, paidOnName: null, above: [
      { name: "Dentiste Beta", placeId: "b", rating: 4.8, reviewCount: 210 },
      { name: "Dentiste Gamma", placeId: "g", rating: 4.6, reviewCount: 150 },
      { name: "Dentiste Delta", placeId: "d", rating: 4.7, reviewCount: 95 },
    ] },
    competitors: [],
    site: { reachable: true, booking: { found: false }, cdcp: { found: false }, phones: ["5145550101"] },
    speed: { lcpSeconds: 6.8 },
    query: "dentiste Montréal",
    ...over,
  };
}
const FR_ORDER = ["Votre position dans Google Maps", "Votre fiche Google", "Vos avis", "Publicité", "Comment votre site influence vos résultats Google", "Prochaines étapes"];
const EN_ORDER = ["Your position in Google Maps", "Your Google profile", "Your reviews", "Ads", "How your website affects your Google results", "Next steps"];

function assertOrder(html: string, headings: string[]) {
  let last = -1;
  for (const h of headings) {
    const i = html.indexOf(h);
    ok(i > last, `heading "${h}" missing or out of order`);
    last = i;
  }
}

Deno.test("report sections appear in the fixed order (FR and EN)", () => {
  assertOrder(renderReportHtml(data(), "fr", "", "https://sss.marketing/#contact", NOW), FR_ORDER);
  assertOrder(renderReportHtml(data(), "en", "", "https://sss.marketing/#contact", NOW), EN_ORDER);
});

Deno.test("report never shows a score or an 'Excellent' grade", () => {
  for (const lang of ["fr", "en"] as const) {
    const html = renderReportHtml(data(), lang, "", "https://x", NOW);
    for (const bad of ["/100", "Excellent", "score global", "overall score", "Score"]) ok(!html.includes(bad), `${lang}: ${bad}`);
    ok(!/\d+\s?%/.test(html.replace(/<[^>]+>/g, " ")), `${lang}: percentage in text`);
  }
});

Deno.test("unavailable ranking uses maps.unavailable and never says rank 0", () => {
  const d = data({ ranking: { status: "unavailable", position: null, above: [], paidOnName: null } });
  const f = buildFindings(d, NOW).filter((x) => x.section === "maps");
  eq(f.map((x) => x.key), ["maps.unavailable"]);
  const html = renderReportHtml(d, "fr", "", "https://x", NOW);
  ok(!html.includes("#0") && !html.includes("position 0") && !html.includes("0<sup>"));
});

Deno.test("clinic absent from the top 20 is a gap, not position 0", () => {
  const d = data({ ranking: { status: "ok", position: null, above: data().ranking.above, paidOnName: null } });
  const f = buildFindings(d, NOW).find((x) => x.section === "maps")!;
  eq(f.key, "maps.notfound"); eq(f.severity, "gap");
});

Deno.test("unreachable website makes every website finding 'unknown' with not-checked copy", () => {
  const d = data({ site: { reachable: false, booking: null, cdcp: null, phones: [] }, speed: null });
  const w = buildFindings(d, NOW).filter((x) => x.section === "website");
  ok(w.length >= 3);
  ok(w.every((x) => x.severity === "unknown"));
  const html = renderReportHtml(d, "fr", "", "https://x", NOW);
  ok(html.includes("Non vérifié"));
  ok(!/\blent\b/.test(html), "must not call an unchecked site slow");
});

Deno.test("clinic data is escaped in HTML and the subject keeps accents/apostrophes", () => {
  const d = data({ clinic: place({ name: "Clinique dentaire de l'Île & Fils <b>" }) });
  const html = renderReportHtml(d, "fr", "", "https://x", NOW);
  ok(html.includes("Clinique dentaire de l&#39;Île &amp; Fils &lt;b&gt;"));
  ok(!html.includes("Fils <b>"));
  eq(subjectLine(d, "fr"), "Votre audit Google — Clinique dentaire de l'Île & Fils <b>");
});

Deno.test("personal note renders escaped above the first section", () => {
  const html = renderReportHtml(data(), "fr", "Bonjour Dre X, <script>", "https://x", NOW);
  const note = html.indexOf("Bonjour Dre X, &lt;script&gt;");
  ok(note > 0 && note < html.indexOf(FR_ORDER[0]));
  ok(!html.includes("<script>"));
});

Deno.test("booking button points to the booking URL", () => {
  ok(renderReportHtml(data(), "en", "", "https://sss.marketing/?lang=en#contact", NOW).includes('href="https://sss.marketing/?lang=en#contact"'));
});

Deno.test("topGaps returns at most 3 gap findings", () => {
  const g = topGaps(buildFindings(data(), NOW));
  ok(g.length > 0 && g.length <= 3);
  ok(g.every((x) => x.severity === "gap"));
});

Deno.test("speed thresholds: >4 s gap, <=2.5 s ok, null unknown", () => {
  const sp = (s: number | null) => buildFindings(data({ speed: s === null ? null : { lcpSeconds: s } }), NOW).find((x) => x.key.startsWith("website.speed"))!;
  eq(sp(6.8).severity, "gap"); eq(sp(2.1).severity, "ok"); eq(sp(null).severity, "unknown");
  eq(sp(3.2).key, "website.speed.mid");
});

Deno.test("reviews: an old highlighted review is 'unknown' (not proof), a fresh one is ok", () => {
  const r = buildFindings(data(), NOW).find((x) => x.key.startsWith("reviews.recent"))!;
  eq(r.severity, "unknown"); eq(r.key, "reviews.recent.old"); eq(r.values.days, 41);
  const fresh = buildFindings(data({ clinic: place({ latestReviewAt: "2026-11-25T00:00:00Z" }) }), NOW).find((x) => x.key.startsWith("reviews.recent"))!;
  eq(fresh.severity, "ok");
});

Deno.test("review count below competitors' median is a gap", () => {
  const r = buildFindings(data(), NOW).find((x) => x.key.startsWith("reviews.count"))!;
  eq(r.severity, "gap"); eq(r.values.median, 150);
});

Deno.test("teaser gives Google lines first, in the requested language", () => {
  const t = teaser(data(), "en", NOW);
  eq(t[0].key, "teaser.rating");
  ok(t[0].text.includes("4.3"));
  ok(t.some((l) => l.key === "teaser.booking" && l.severity === "gap"));
  ok(teaser(data(), "fr", NOW)[0].text.includes("4,3"));
});

// ---- final-review fixes ----
Deno.test("FIX#2 an old 'latest' review is not asserted as a gap", () => {
  const r = buildFindings(data(), NOW).find((x) => x.key.startsWith("reviews.recent"))!;
  eq(r.severity, "unknown");
  ok(!topGaps(buildFindings(data(), NOW)).some((x) => x.key.startsWith("reviews.recent")));
  const html = renderReportHtml(data(), "fr", "", "https://x", NOW);
  ok(html.includes("met de l&#39;avant") || html.includes("met en avant"));
  const t = teaser(data(), "fr", NOW).find((l) => l.key === "teaser.recent")!;
  eq(t.severity, "unknown");
});

Deno.test("FIX#3 CDCP/booking gaps are hedged, never absolute", () => {
  const html = renderReportHtml(data(), "fr", "", "https://x", NOW);
  ok(!html.includes("ne peut pas ressortir"));
  ok(html.includes("Nous n&#39;avons pas trouvé de page RCSD"));
});

Deno.test("FIX#3 admin override marks a finding not checked", () => {
  const d = { ...data(), notChecked: ["website.cdcp", "website.speed"] };
  const f = buildFindings(d, NOW);
  eq(f.find((x) => x.key.startsWith("website.cdcp"))!.severity, "unknown");
  eq(f.find((x) => x.key.startsWith("website.speed"))!.severity, "unknown");
  ok(!topGaps(f).some((x) => x.key.startsWith("website.cdcp")));
});

Deno.test("FIX a clinic with no reviews is not told it is rated 0", () => {
  const d = data({ clinic: place({ reviewCount: 0, rating: null, latestReviewAt: null }) });
  const html = renderReportHtml(d, "fr", "", "https://x", NOW);
  ok(!html.includes("note de 0"));
  ok(html.includes("aucun avis"));
});
