// Storage interface used by the audit edge functions, plus its Supabase implementation.
// Tests use an in-memory fake with the same interface.
import type { Candidate, Place } from "./places.ts";
import type { Ranking } from "./ranking.ts";
import type { SiteScan } from "./site_scan.ts";

export type HitKind = "lookup" | "request" | "ranking";
export type CachePayload = {
  candidate?: Candidate;
  clinic?: Place; clinicAt?: string;
  site?: SiteScan; siteAt?: string; siteUrl?: string | null;
  speed?: { lcpSeconds: number } | null; speedAt?: string;
  ranking?: Ranking; rankingAt?: string; rankingQuery?: string;
  competitors?: Place[];
};
export type LeadRow = Record<string, string | number | boolean | null> & { id: string };
export type ReportRow = {
  id: string; lead_id: string | null; place_id: string; lang: "fr" | "en"; email: string; first_name: string; role: string;
  // deno-lint-ignore no-explicit-any
  data: any; html: string; personal_note: string; ranking_status: "pending" | "ok" | "unavailable";
  status: "draft" | "sent" | "discarded"; created_at: string; sent_at: string | null; sent_by: string | null;
};
export type Member = { user_id: string; name: string; role: string; active: boolean };

export interface AuditDb {
  countHits(kind: HitKind, ipHash: string | null, sinceIso: string): Promise<number>;
  addHit(kind: HitKind, ipHash: string): Promise<void>;
  getCache(placeId: string): Promise<CachePayload | null>;
  putCache(placeId: string, payload: CachePayload): Promise<void>;
  getLead(id: string): Promise<LeadRow | null>;
  findLeadByEmail(email: string): Promise<LeadRow | null>;
  /** Leads whose website contains the domain (candidates; caller checks exact hostname). */
  findLeadsByDomain(domain: string): Promise<LeadRow[]>;
  nextLeadId(): Promise<string>;
  insertLead(row: LeadRow): Promise<void>;
  updateLead(id: string, patch: Record<string, unknown>): Promise<void>;
  findDraft(email: string, placeId: string): Promise<ReportRow | null>;
  insertReport(row: Partial<ReportRow>): Promise<string>;
  updateReport(id: string, patch: Partial<ReportRow>): Promise<void>;
  getReport(id: string): Promise<ReportRow | null>;
  listReports(status: "draft" | "sent"): Promise<ReportRow[]>;
  getMember(userId: string): Promise<Member | null>;
  insertLog(row: Record<string, unknown>): Promise<void>;
}

// deno-lint-ignore no-explicit-any
type SB = any;
// deno-lint-ignore no-explicit-any
function must(r: { data: any; error: unknown }, what: string): any {
  if (r.error) throw new Error(`${what}: ${(r.error as { message?: string }).message || r.error}`);
  return r.data;
}

export function supabaseDb(sb: SB): AuditDb {
  return {
    async countHits(kind, ipHash, sinceIso) {
      let q = sb.from("gaudit_hits").select("id", { count: "exact", head: true }).eq("kind", kind).gte("at", sinceIso);
      if (ipHash) q = q.eq("ip_hash", ipHash);
      const r = await q;
      if (r.error) throw new Error("countHits: " + r.error.message);
      return r.count || 0;
    },
    async addHit(kind, ipHash) { must(await sb.from("gaudit_hits").insert({ kind, ip_hash: ipHash }), "addHit"); },
    async getCache(placeId) {
      const d = must(await sb.from("gaudit_cache").select("payload").eq("place_id", placeId).maybeSingle(), "getCache");
      return d ? d.payload : null;
    },
    async putCache(placeId, payload) {
      must(await sb.from("gaudit_cache").upsert({ place_id: placeId, payload, fetched_at: new Date().toISOString() }), "putCache");
    },
    async getLead(id) {
      return must(await sb.from("crm_leads").select("*").eq("id", id).maybeSingle(), "getLead");
    },
    async findLeadByEmail(email) {
      const d = must(await sb.from("crm_leads").select("*").ilike("email", email).limit(1), "findLeadByEmail");
      return d && d[0] ? d[0] : null;
    },
    async findLeadsByDomain(domain) {
      const safe = domain.replace(/[%_\\]/g, (c) => "\\" + c);
      return must(await sb.from("crm_leads").select("*").ilike("web", `%${safe}%`).limit(25), "findLeadsByDomain") || [];
    },
    async nextLeadId() { return must(await sb.rpc("gaudit_next_lead_id"), "nextLeadId") as string; },
    async insertLead(row) { must(await sb.from("crm_leads").insert(row), "insertLead"); },
    async updateLead(id, patch) { must(await sb.from("crm_leads").update(patch).eq("id", id), "updateLead"); },
    async findDraft(email, placeId) {
      const d = must(await sb.from("gaudit_reports").select("*").ilike("email", email).eq("place_id", placeId).eq("status", "draft").limit(1), "findDraft");
      return d && d[0] ? d[0] : null;
    },
    async insertReport(row) {
      const d = must(await sb.from("gaudit_reports").insert(row).select("id").single(), "insertReport");
      return d.id;
    },
    async updateReport(id, patch) { must(await sb.from("gaudit_reports").update(patch).eq("id", id), "updateReport"); },
    async getReport(id) {
      return must(await sb.from("gaudit_reports").select("*").eq("id", id).maybeSingle(), "getReport");
    },
    async listReports(status) {
      return must(await sb.from("gaudit_reports").select("*").eq("status", status).order("created_at", { ascending: false }).limit(200), "listReports");
    },
    async getMember(userId) {
      return must(await sb.from("crm_members").select("user_id,name,role,active").eq("user_id", userId).maybeSingle(), "getMember");
    },
    async insertLog(row) { must(await sb.from("crm_log").insert(row), "insertLog"); },
  };
}
