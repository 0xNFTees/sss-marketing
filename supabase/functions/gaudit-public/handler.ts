// gaudit-public: anonymous API behind the audit on sss.marketing (lookup → teaser → speed → request).
import { assembleAudit, BOOKING_URL, type Ctx, type Env, loadClinic, loadSite, loadSpeed } from "../_shared/audit/assemble.ts";
import type { AuditDb } from "../_shared/audit/db.ts";
import { upsertAuditLead } from "../_shared/audit/leads.ts";
import { checkAndHit, hashIp, underLimit } from "../_shared/audit/limits.ts";
import { searchClinics } from "../_shared/audit/places.ts";
import { renderReportHtml, speedLine, teaser } from "../_shared/audit/report.ts";

export type Deps = {
  db: AuditDb; fetch: typeof fetch; now: () => Date; env: Env; pollMs?: number;
  waitUntil: (p: Promise<unknown>) => void;
};

const ORIGINS = ["https://sss.marketing", "https://www.sss.marketing", "http://localhost:8123"];
function cors(req: Request): Record<string, string> {
  const o = req.headers.get("origin") || "";
  return {
    "Access-Control-Allow-Origin": ORIGINS.includes(o) ? o : ORIGINS[0],
    "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Vary": "Origin",
  };
}
function json(req: Request, body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { ...cors(req), "Content-Type": "application/json" } });
}

const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/;
const str = (v: unknown, max = 200) => (typeof v === "string" ? v.trim().slice(0, max) : "");
const langOf = (v: unknown): "fr" | "en" => (v === "en" ? "en" : "fr");

export async function handler(req: Request, deps: Deps): Promise<Response> {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors(req) });
  if (req.method !== "POST") return json(req, { error: "method" }, 405);
  // deno-lint-ignore no-explicit-any
  let b: any;
  try { b = await req.json(); } catch { return json(req, { error: "invalid_input" }, 400); }
  const ctx: Ctx = { db: deps.db, fetch: deps.fetch, now: deps.now, env: deps.env, pollMs: deps.pollMs };
  const ip = (req.headers.get("x-forwarded-for") || "").split(",")[0].trim() || "unknown";
  const ipHash = await hashIp(ip, deps.env.IP_SALT || "");

  try {
    if (b?.action === "lookup") {
      const name = str(b.name, 120), city = str(b.city, 80);
      if (!name) return json(req, { error: "invalid_input" }, 400);
      if (!(await checkAndHit(deps.db, ipHash, "lookup", deps.now()))) return json(req, { error: "rate_limited" }, 429);
      const candidates = await searchClinics(name, city, deps.env.GOOGLE_API_KEY, deps.fetch);
      for (const c of candidates) {
        const cache = (await deps.db.getCache(c.placeId)) || {};
        cache.candidate = c;
        await deps.db.putCache(c.placeId, cache);
      }
      return json(req, { candidates });
    }

    if (b?.action === "teaser") {
      const placeId = str(b.placeId);
      const lang = langOf(b.lang);
      const loaded = placeId ? await loadClinic(ctx, placeId) : null;
      if (!loaded) return json(req, { error: "not_found" }, 404);
      const { cache, clinic } = loaded;
      const site = await loadSite(ctx, placeId, cache, clinic.website);
      return json(req, {
        clinic: { name: clinic.name, address: clinic.address, rating: clinic.rating, reviewCount: clinic.reviewCount, latestReviewAt: clinic.latestReviewAt },
        site: { reachable: site.reachable, booking: site.booking, cdcp: site.cdcp },
        lines: teaser({ clinic, site }, lang, deps.now()),
        speedPending: site.reachable,
      });
    }

    if (b?.action === "speed") {
      const placeId = str(b.placeId);
      const lang = langOf(b.lang);
      const loaded = placeId ? await loadClinic(ctx, placeId) : null;
      if (!loaded) return json(req, { error: "not_found" }, 404);
      const speed = await loadSpeed(ctx, placeId, loaded.cache, loaded.clinic.website);
      return json(req, { speed, line: speedLine(speed, lang) });
    }

    if (b?.action === "request") {
      const placeId = str(b.placeId);
      const email = str(b.email, 200).toLowerCase();
      const firstName = str(b.firstName, 80);
      const role = (["owner", "manager", "other"] as const).find((r) => r === b.role);
      const lang = langOf(b.lang);
      if (!placeId || !EMAIL.test(email) || !firstName || !role) return json(req, { error: "invalid_input" }, 400);
      const cache = await deps.db.getCache(placeId);
      if (!cache) return json(req, { error: "not_found" }, 404);
      if (!(await underLimit(deps.db, ipHash, "request", deps.now()))) return json(req, { error: "rate_limited" }, 429);
      const loaded = await loadClinic(ctx, placeId);
      if (!loaded) return json(req, { error: "not_found" }, 404);
      const today = deps.now().toISOString().slice(0, 10);
      const leadId = await upsertAuditLead(deps.db, {
        email, firstName, role, lang, updatesOptIn: b.updatesOptIn === true, clinic: loaded.clinic, today,
      });
      const existing = await deps.db.findDraft(email, placeId);
      const base = { lead_id: leadId, place_id: placeId, lang, email, first_name: firstName, role, ranking_status: "pending" as const };
      let reportId: string;
      if (existing) { reportId = existing.id; await deps.db.updateReport(reportId, base); }
      else reportId = await deps.db.insertReport({ ...base, data: { clinic: loaded.clinic } });
      await deps.db.addHit("request", ipHash); // only once the request is safely stored

      deps.waitUntil((async () => {
        try {
          const data = await assembleAudit(ctx, placeId, lang);
          const note = (await deps.db.getReport(reportId))?.personal_note || "";
          await deps.db.updateReport(reportId, {
            data, html: renderReportHtml(data, lang, note, BOOKING_URL[lang], deps.now()),
            ranking_status: data.ranking.status === "ok" ? "ok" : "unavailable",
          });
        } catch (e) {
          console.error("gaudit request background failed", e);
          await deps.db.updateReport(reportId, { ranking_status: "unavailable" });
        }
      })());
      return json(req, { ok: true });
    }
  } catch (e) {
    console.error("gaudit-public error", e);
    return json(req, { error: "upstream" }, 502);
  }
  return json(req, { error: "invalid_input" }, 400);
}
