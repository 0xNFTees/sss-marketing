// Reads a clinic's homepage for the signals the Google audit reports on:
// online booking, a CDCP/RCSD page, and the phone number(s) shown.

export type Detection = { found: boolean; vendor?: string; url?: string };
export type SiteScan = {
  reachable: boolean;
  booking: Detection | null;
  cdcp: Detection | null;
  phones: string[];
};

const BOOKING_VENDORS = [
  "dentitek", "gorendezvous", "bookappt", "sesame.care", "janeapp", "cliniko",
  "dentalhub", "localmed", "nexhealth", "zocdoc", "patientgain", "flexbooker",
];
const BOOKING_TEXT = /(prendre\s+rendez-vous\s+en\s+ligne|r[ée]server\s+en\s+ligne|rendez-vous\s+en\s+ligne|book\s+(an\s+appointment\s+)?online|online\s+booking|request\s+an\s+appointment\s+online)/i;
const CDCP_HREF = /href\s*=\s*["'][^"']*(\/cdcp|\/rcsd|cdcp-calculator|calculateur-rcsd)[^"']*["']/i;
const CDCP_TAG = /<cdcp-calculator\b|cdcp-calculator\//i;
const CDCP_TEXT = /(r[ée]gime\s+canadien\s+de\s+soins\s+dentaires|canadian\s+dental\s+care\s+plan)/i;

export function detectBooking(html: string): Detection {
  const lower = html.toLowerCase();
  for (const v of BOOKING_VENDORS) {
    if (lower.includes(v)) return { found: true, vendor: v };
  }
  if (BOOKING_TEXT.test(html)) return { found: true };
  return { found: false };
}

export function detectCdcp(html: string): Detection {
  const m = html.match(CDCP_HREF);
  if (m) {
    const href = m[0].match(/["']([^"']+)["']/);
    return { found: true, url: href ? href[1] : undefined };
  }
  if (CDCP_TAG.test(html) || CDCP_TEXT.test(html)) return { found: true };
  return { found: false };
}

function tenDigits(raw: string): string | null {
  let d = raw.replace(/\D/g, "");
  if (d.length === 11 && d.startsWith("1")) d = d.slice(1);
  return d.length === 10 ? d : null;
}

export function extractPhones(html: string): string[] {
  const out = new Set<string>();
  for (const m of html.matchAll(/tel:([+\d\-\s().]{7,20})/gi)) {
    const d = tenDigits(m[1]);
    if (d) out.add(d);
  }
  const text = html.replace(/<[^>]+>/g, " ");
  for (const m of text.matchAll(/(?:\+?1[\s.\-]?)?\(?\b(\d{3})\)?[\s.\-]?(\d{3})[\s.\-](\d{4})\b/g)) {
    out.add(m[1] + m[2] + m[3]);
  }
  return [...out];
}

export function napMatch(sitePhones: string[], googlePhone: string | null): "match" | "mismatch" | "unknown" {
  if (!googlePhone || sitePhones.length === 0) return "unknown";
  const g = tenDigits(googlePhone);
  if (!g) return "unknown";
  return sitePhones.includes(g) ? "match" : "mismatch";
}

const MAX_BYTES = 1_500_000;
const UA = "SSS-Audit/1.0 (+https://sss.marketing/audit/)";

async function readCapped(res: Response): Promise<string> {
  if (!res.body) return await res.text();
  const reader = res.body.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  while (total < MAX_BYTES) {
    const { done, value } = await reader.read();
    if (done || !value) break;
    chunks.push(value);
    total += value.length;
  }
  try { await reader.cancel(); } catch { /* already closed */ }
  const buf = new Uint8Array(Math.min(total, MAX_BYTES));
  let off = 0;
  for (const c of chunks) {
    const take = Math.min(c.length, buf.length - off);
    buf.set(c.subarray(0, take), off);
    off += take;
    if (off >= buf.length) break;
  }
  return new TextDecoder().decode(buf);
}

export async function scanSite(url: string | null, fetcher: typeof fetch): Promise<SiteScan> {
  const empty: SiteScan = { reachable: false, booking: null, cdcp: null, phones: [] };
  if (!url) return empty;
  try {
    const res = await fetcher(url, {
      headers: { "User-Agent": UA, "Accept": "text/html" },
      redirect: "follow",
      signal: AbortSignal.timeout(8000),
    });
    if (!res.ok) return empty;
    const html = await readCapped(res);
    return { reachable: true, booking: detectBooking(html), cdcp: detectCdcp(html), phones: extractPhones(html) };
  } catch {
    return empty;
  }
}
