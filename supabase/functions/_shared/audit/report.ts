// Turns collected audit data into findings, a teaser, and the emailed report (FR/EN).
// No scores or grades anywhere: each finding is "to improve", "in place" or "not checked".

import type { Place } from "./places.ts";
import type { Ranking } from "./ranking.ts";
import { napMatch, type SiteScan } from "./site_scan.ts";
import { BADGE, FINDING, fill, type Lang, NEXT, SECTION, TEASER, UI } from "./copy.ts";

export type AuditData = {
  clinic: Place;
  ranking: Ranking;
  competitors: Place[];
  site: SiteScan;
  speed: { lcpSeconds: number } | null;
  query: string;
  /** Findings the admin marked "not checked" (base keys such as "website.cdcp" or "maps"). */
  notChecked?: string[];
};
export const OVERRIDABLE = [
  "maps", "profile.hours", "profile.photos", "profile.website", "reviews.count", "reviews.recent",
  "website.speed", "website.booking", "website.cdcp", "website.nap",
] as const;
export function baseKey(key: string): string {
  return key.startsWith("maps.") ? "maps" : key.split(".").slice(0, 2).join(".");
}
export type Severity = "gap" | "ok" | "unknown";
export type Section = "maps" | "profile" | "reviews" | "ads" | "website";
export type Finding = { section: Section; key: string; severity: Severity; values: Record<string, string | number> };
export type TeaserLine = { key: string; severity: Severity; text: string };

const SECTION_ORDER: Section[] = ["maps", "profile", "reviews", "ads", "website"];
const SPEED_GAP = 4.0;
const SPEED_OK = 2.5;
const REVIEW_STALE_DAYS = 30;

function daysSince(iso: string | null, now: Date): number | null {
  if (!iso) return null;
  const t = Date.parse(iso);
  if (isNaN(t)) return null;
  return Math.max(0, Math.floor((now.getTime() - t) / 86_400_000));
}

function median(nums: number[]): number | null {
  const a = nums.filter((n) => typeof n === "number" && isFinite(n)).sort((x, y) => x - y);
  if (!a.length) return null;
  const m = Math.floor(a.length / 2);
  return a.length % 2 ? a[m] : Math.round((a[m - 1] + a[m]) / 2);
}

function competitorCounts(d: AuditData): number[] {
  const fromDetails = d.competitors.map((c) => c.reviewCount);
  if (fromDetails.length) return fromDetails;
  return d.ranking.above.map((a) => a.reviewCount).filter((n): n is number => typeof n === "number");
}

export function buildFindings(d: AuditData, now: Date = new Date()): Finding[] {
  const out: Finding[] = [];
  const c = d.clinic;

  // Maps
  if (d.ranking.status !== "ok") {
    out.push({ section: "maps", key: "maps.unavailable", severity: "unknown", values: {} });
  } else if (d.ranking.position === null) {
    out.push({ section: "maps", key: "maps.notfound", severity: "gap", values: { query: d.query } });
  } else {
    const p = d.ranking.position;
    out.push({
      section: "maps", key: p <= 3 ? "maps.top3" : "maps.below", severity: p <= 3 ? "ok" : "gap",
      values: { position: p, query: d.query },
    });
  }

  // Profile
  out.push({ section: "profile", key: c.hoursSet ? "profile.hours.ok" : "profile.hours.gap", severity: c.hoursSet ? "ok" : "gap", values: {} });
  const fewPhotos = c.photoCount < 10;
  out.push({ section: "profile", key: fewPhotos ? "profile.photos.gap" : "profile.photos.ok", severity: fewPhotos ? "gap" : "ok", values: { photos: c.photoCount } });
  out.push({ section: "profile", key: c.website ? "profile.website.ok" : "profile.website.gap", severity: c.website ? "ok" : "gap", values: {} });

  // Reviews
  const med = median(competitorCounts(d));
  const rating = c.rating ?? 0;
  if (c.reviewCount === 0) {
    out.push({ section: "reviews", key: "reviews.count.none", severity: "gap", values: {} });
  } else if (med === null) {
    out.push({ section: "reviews", key: "reviews.count.unknown", severity: "unknown", values: { count: c.reviewCount, rating } });
  } else {
    const below = c.reviewCount < med;
    out.push({
      section: "reviews", key: below ? "reviews.count.gap" : "reviews.count.ok", severity: below ? "gap" : "ok",
      values: { count: c.reviewCount, rating, median: med },
    });
  }
  const days = daysSince(c.latestReviewAt, now);
  // Places returns a few "most relevant" reviews, not the newest: an old date here is not proof of a slow pace.
  if (days === null) {
    out.push({ section: "reviews", key: "reviews.recent.unknown", severity: "unknown", values: {} });
  } else if (days > REVIEW_STALE_DAYS) {
    out.push({ section: "reviews", key: "reviews.recent.old", severity: "unknown", values: { days } });
  } else {
    out.push({ section: "reviews", key: "reviews.recent.ok", severity: "ok", values: { days } });
  }

  // Ads (not measured in v1)
  out.push({ section: "ads", key: "ads.unchecked", severity: "unknown", values: {} });

  // Website, only what affects Google
  const reachable = d.site.reachable;
  if (!reachable || !d.speed) {
    out.push({ section: "website", key: "website.speed.unknown", severity: "unknown", values: {} });
  } else {
    const s = d.speed.lcpSeconds;
    const key = s > SPEED_GAP ? "website.speed.gap" : s <= SPEED_OK ? "website.speed.ok" : "website.speed.mid";
    out.push({ section: "website", key, severity: s > SPEED_GAP ? "gap" : "ok", values: { s } });
  }
  for (const k of ["booking", "cdcp"] as const) {
    const det = reachable ? d.site[k] : null;
    if (!det) out.push({ section: "website", key: `website.${k}.unknown`, severity: "unknown", values: {} });
    else out.push({ section: "website", key: `website.${k}.${det.found ? "ok" : "gap"}`, severity: det.found ? "ok" : "gap", values: {} });
  }
  const nap = reachable ? napMatch(d.site.phones, c.phone) : "unknown";
  out.push({
    section: "website", key: `website.nap.${nap === "match" ? "ok" : nap === "mismatch" ? "gap" : "unknown"}`,
    severity: nap === "match" ? "ok" : nap === "mismatch" ? "gap" : "unknown", values: {},
  });
  const off = new Set(d.notChecked || []);
  return off.size ? out.map((f) => {
    const b = baseKey(f.key);
    if (!off.has(b)) return f;
    return { section: f.section, key: b === "maps" ? "maps.unavailable" : `${b}.unknown`, severity: "unknown" as const, values: {} };
  }) : out;
}

export function topGaps(f: Finding[]): Finding[] {
  return f
    .filter((x) => x.severity === "gap" && NEXT[x.key])
    .sort((a, b) => SECTION_ORDER.indexOf(a.section) - SECTION_ORDER.indexOf(b.section))
    .slice(0, 3);
}

// ---- formatting ----

export function esc(s: unknown): string {
  return String(s ?? "")
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function num(n: number, lang: Lang): string {
  const s = Number.isInteger(n) ? String(n) : n.toFixed(1);
  return lang === "fr" ? s.replace(".", ",") : s;
}

function displayValues(v: Record<string, string | number>, lang: Lang): Record<string, string> {
  const out: Record<string, string> = {};
  for (const [k, val] of Object.entries(v)) out[k] = typeof val === "number" ? num(val, lang) : val;
  if (typeof v.position === "number") out.ordinal = lang === "fr" ? (v.position === 1 ? "1re" : `${v.position}e`) : String(v.position);
  return out;
}

function findingText(f: Finding, lang: Lang): string {
  const c = FINDING[f.key];
  return c ? fill(c[lang], displayValues(f.values, lang)) : "";
}

export function teaser(d: Pick<AuditData, "clinic" | "site">, lang: Lang, now: Date = new Date()): TeaserLine[] {
  const c = d.clinic;
  const lines: TeaserLine[] = [];
  const t = (key: string, severity: Severity, v: Record<string, string | number> = {}) =>
    lines.push({ key: key.replace(/\.(ok|gap|unknown|none)$/, ""), severity, text: fill(TEASER[key][lang], displayValues(v, lang)) });
  if (c.reviewCount > 0 && c.rating !== null) t("teaser.rating", "ok", { rating: c.rating, count: c.reviewCount });
  else t("teaser.rating.none", "gap");
  const days = daysSince(c.latestReviewAt, now);
  if (days === null) t("teaser.recent.unknown", "unknown");
  else if (days > REVIEW_STALE_DAYS) lines.push({ key: "teaser.recent", severity: "unknown", text: fill(TEASER["teaser.recent.old"][lang], { days: String(days) }) });
  else lines.push({ key: "teaser.recent", severity: "ok", text: fill(TEASER["teaser.recent"][lang], { days: String(days) }) });
  for (const k of ["booking", "cdcp"] as const) {
    const det = d.site.reachable ? d.site[k] : null;
    if (!det) t(`teaser.${k}.unknown`, "unknown");
    else t(`teaser.${k}.${det.found ? "ok" : "gap"}`, det.found ? "ok" : "gap");
  }
  return lines;
}

export function speedLine(speed: { lcpSeconds: number } | null, lang: Lang): TeaserLine {
  if (!speed) return { key: "teaser.speed", severity: "unknown", text: TEASER["teaser.speed.unknown"][lang] };
  const s = speed.lcpSeconds;
  const k = s > SPEED_GAP ? "gap" : s <= SPEED_OK ? "ok" : "mid";
  return { key: "teaser.speed", severity: k === "gap" ? "gap" : "ok", text: fill(TEASER[`teaser.speed.${k}`][lang], { s: num(s, lang) }) };
}

export function subjectLine(d: AuditData, lang: Lang): string {
  return fill(UI.subject[lang], { clinic: d.clinic.name });
}

// ---- email HTML (inline styles only) ----

const INK = "#1c1812";
const FOREST = "#1B3B36";
const PAPER = "#fbf8ee";
const MUTED = "#6b665c";
const BADGE_STYLE: Record<Severity, string> = {
  gap: "background:#f6e3cf;color:#7a3e10",
  ok: "background:#e3ecd9;color:#2f4a1f",
  unknown: "background:#ecebe6;color:#55524a",
};

function badge(s: Severity, lang: Lang): string {
  return `<span style="display:inline-block;padding:2px 8px;border-radius:10px;font-size:12px;font-weight:600;${BADGE_STYLE[s]}">${esc(BADGE[s][lang])}</span>`;
}

function h2(text: string): string {
  return `<h2 style="font-family:Georgia,'Times New Roman',serif;font-weight:normal;font-size:21px;color:${INK};margin:32px 0 12px">${esc(text)}</h2>`;
}

function findingRow(f: Finding, lang: Lang): string {
  return `<tr><td style="padding:10px 0;border-top:1px solid #e7e2d3;vertical-align:top;width:110px">${badge(f.severity, lang)}</td>` +
    `<td style="padding:10px 0 10px 12px;border-top:1px solid #e7e2d3;font-size:15px;line-height:1.5;color:${INK}">${esc(findingText(f, lang))}</td></tr>`;
}

function competitorsTable(d: AuditData, lang: Lang): string {
  const rows = d.ranking.above;
  if (d.ranking.status !== "ok" || rows.length === 0) return "";
  const title = d.ranking.position === null ? UI.competitorsTop[lang] : UI.competitorsTitle[lang];
  const cell = "padding:6px 8px;border-bottom:1px solid #e7e2d3;font-size:14px";
  const body = rows.map((r) => {
    const det = d.competitors.find((c) => c.placeId === r.placeId);
    const rating = det?.rating ?? r.rating;
    const count = det?.reviewCount ?? r.reviewCount;
    return `<tr><td style="${cell}">${esc(r.name)}</td><td style="${cell};text-align:right">${rating === null || rating === undefined ? "—" : esc(num(rating, lang)) + " ★"}</td><td style="${cell};text-align:right">${count === null || count === undefined ? "—" : esc(count)}</td></tr>`;
  }).join("");
  return `<p style="font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:${MUTED};margin:16px 0 6px">${esc(title)}</p>` +
    `<table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;border-collapse:collapse"><tr>` +
    `<th style="${cell};text-align:left;color:${MUTED};font-weight:600">${esc(UI.colClinic[lang])}</th>` +
    `<th style="${cell};text-align:right;color:${MUTED};font-weight:600">${esc(UI.colRating[lang])}</th>` +
    `<th style="${cell};text-align:right;color:${MUTED};font-weight:600">${esc(UI.colReviews[lang])}</th></tr>${body}</table>`;
}

export function renderReportHtml(d: AuditData, lang: Lang, personalNote: string, bookingUrl: string, now: Date = new Date()): string {
  const findings = buildFindings(d, now);
  const section = (s: Section) => {
    const rows = findings.filter((f) => f.section === s).map((f) => findingRow(f, lang)).join("");
    const extra = s === "maps" ? competitorsTable(d, lang) : "";
    return h2(SECTION[s][lang]) + `<table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;border-collapse:collapse">${rows}</table>` + extra;
  };
  const gaps = topGaps(findings);
  const next = gaps.length
    ? `<ol style="margin:0 0 16px;padding-left:20px;font-size:15px;line-height:1.6;color:${INK}">${gaps.map((g) => `<li>${esc(NEXT[g.key][lang])}</li>`).join("")}</ol>`
    : `<p style="font-size:15px;line-height:1.5;color:${INK}">${esc(UI.nextNone[lang])}</p>`;
  const note = personalNote.trim()
    ? `<p style="font-size:16px;line-height:1.55;color:${INK};margin:0 0 20px;white-space:pre-line">${esc(personalNote.trim())}</p>`
    : "";
  return `<!DOCTYPE html><html lang="${lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(subjectLine(d, lang))}</title></head>` +
    `<body style="margin:0;padding:0;background:${PAPER}"><div style="max-width:620px;margin:0 auto;padding:32px 24px;font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;color:${INK}">` +
    `<p style="font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:${MUTED};margin:0 0 8px">SSS Marketing</p>` +
    `<h1 style="font-family:Georgia,'Times New Roman',serif;font-weight:normal;font-size:28px;line-height:1.2;margin:0 0 6px">${esc(UI.title[lang])}</h1>` +
    `<p style="font-size:16px;color:${MUTED};margin:0 0 24px">${esc(d.clinic.name)}</p>` +
    note +
    `<p style="font-size:15px;line-height:1.55;margin:0">${esc(fill(UI.intro[lang], { clinic: d.clinic.name, query: d.query }))}</p>` +
    SECTION_ORDER.map(section).join("") +
    h2(SECTION.next[lang]) + next +
    `<p style="font-size:15px;line-height:1.5;margin:0 0 16px">${esc(UI.ctaLead[lang])}</p>` +
    `<p style="margin:0 0 32px"><a href="${esc(bookingUrl)}" style="display:inline-block;background:${FOREST};color:#ffffff;text-decoration:none;padding:12px 20px;border-radius:6px;font-weight:600;font-size:15px">${esc(UI.cta[lang])}</a></p>` +
    `<p style="font-size:15px;margin:0 0 32px">${esc(UI.signoff[lang])}</p>` +
    `<p style="font-size:12px;line-height:1.5;color:${MUTED};border-top:1px solid #e7e2d3;padding-top:16px;margin:0">${esc(UI.footer[lang])}</p>` +
    `</div></body></html>`;
}
