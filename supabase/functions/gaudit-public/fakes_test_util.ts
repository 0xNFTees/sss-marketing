// Test-only in-memory fakes shared by the audit function tests.
import type { AuditDb, CachePayload, HitKind, LeadRow, Member, ReportRow } from "../_shared/audit/db.ts";

export class FakeDb implements AuditDb {
  hits: { kind: HitKind; ip_hash: string; at: string }[] = [];
  cache = new Map<string, CachePayload>();
  leads: LeadRow[] = [];
  reports: ReportRow[] = [];
  logs: Record<string, unknown>[] = [];
  members: Member[] = [];
  seq = 202;
  writes = 0;
  constructor(public clock: () => Date) {}
  countHits(kind: HitKind, ip: string | null, since: string) {
    return Promise.resolve(this.hits.filter((h) => h.kind === kind && (!ip || h.ip_hash === ip) && h.at >= since).length);
  }
  addHit(kind: HitKind, ip: string) { this.hits.push({ kind, ip_hash: ip, at: this.clock().toISOString() }); return Promise.resolve(); }
  getCache(p: string) { return Promise.resolve(this.cache.has(p) ? structuredClone(this.cache.get(p)!) : null); }
  putCache(p: string, v: CachePayload) { this.cache.set(p, structuredClone(v)); return Promise.resolve(); }
  getLead(id: string) { return Promise.resolve(this.leads.find((l) => l.id === id) || null); }
  findLeadByEmail(e: string) { return Promise.resolve(this.leads.find((l) => String(l.email).toLowerCase() === e.toLowerCase()) || null); }
  findLeadByDomain(d: string) { return Promise.resolve(this.leads.find((l) => String(l.web || "").toLowerCase().includes(d)) || null); }
  nextLeadId() { this.seq++; return Promise.resolve("L-" + String(this.seq).padStart(3, "0")); }
  insertLead(r: LeadRow) { this.writes++; this.leads.push({ ...r }); return Promise.resolve(); }
  updateLead(id: string, p: Record<string, unknown>) { this.writes++; Object.assign(this.leads.find((l) => l.id === id)!, p); return Promise.resolve(); }
  findDraft(e: string, p: string) {
    return Promise.resolve(this.reports.find((r) => r.email.toLowerCase() === e.toLowerCase() && r.place_id === p && r.status === "draft") || null);
  }
  insertReport(r: Partial<ReportRow>) {
    this.writes++;
    const id = crypto.randomUUID();
    this.reports.push({ id, lead_id: null, place_id: "", lang: "fr", email: "", first_name: "", role: "", data: {}, html: "",
      personal_note: "", ranking_status: "pending", status: "draft", created_at: this.clock().toISOString(), sent_at: null, sent_by: null, ...r } as ReportRow);
    return Promise.resolve(id);
  }
  updateReport(id: string, p: Partial<ReportRow>) { this.writes++; Object.assign(this.reports.find((r) => r.id === id)!, p); return Promise.resolve(); }
  getReport(id: string) { return Promise.resolve(this.reports.find((r) => r.id === id) || null); }
  listReports(s: "draft" | "sent") { return Promise.resolve(this.reports.filter((r) => r.status === s)); }
  getMember(u: string) { return Promise.resolve(this.members.find((m) => m.user_id === u) || null); }
  insertLog(r: Record<string, unknown>) { this.writes++; this.logs.push(r); return Promise.resolve(); }
}

const fx = (n: string) => Deno.readTextFileSync(new URL(`../_shared/audit/fixtures/${n}`, import.meta.url));

/** Routes outbound calls to fixtures. Set `rankingFails` / `siteHtml` to vary behaviour. */
export function fakeNet(opts: { rankingFails?: boolean; siteHtml?: string | null } = {}) {
  const calls: string[] = [];
  const f = ((input: string | URL | Request, init?: RequestInit) => {
    const url = String(input instanceof Request ? input.url : input);
    calls.push(url);
    const ok = (b: string) => Promise.resolve(new Response(b, { status: 200 }));
    if (url.includes("places:searchText")) return ok(fx("places_search.json"));
    if (url.includes("places.googleapis.com/v1/places/")) {
      const id = decodeURIComponent(url.split("/places/")[1].split("?")[0]);
      const base = JSON.parse(fx("places_details.json"));
      if (id !== "ChIJ_cite") { base.id = id; base.displayName = { text: "Comp " + id }; base.userRatingCount = 150; base.websiteUri = null; }
      if (id === "ChIJ_cite2") { delete base.websiteUri; }
      return ok(JSON.stringify(base));
    }
    if (url.includes("pagespeedonline")) return ok(fx("psi_mobile.json"));
    if (url.includes("dataforseo")) {
      if (opts.rankingFails) return Promise.resolve(new Response("boom", { status: 500 }));
      return ok(fx("ranking_maps.json"));
    }
    if (url.startsWith("https://cliniquelacite.ca")) {
      if (opts.siteHtml === null) return Promise.reject(new Error("unreachable"));
      return ok(opts.siteHtml ?? `<a href="tel:5145550101">t</a>`);
    }
    void init;
    return Promise.resolve(new Response("not found", { status: 404 }));
  }) as typeof fetch;
  return { f, calls };
}
