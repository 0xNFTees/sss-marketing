// gaudit-admin: Hamza's review-and-send API for audit drafts. Active CRM admins only.
import { assembleAudit, BOOKING_URL, type Ctx, type Env } from "../_shared/audit/assemble.ts";
import type { AuditDb, ReportRow } from "../_shared/audit/db.ts";
import { parseAddress } from "../_shared/audit/leads.ts";
import { type AuditData, buildFindings, OVERRIDABLE, renderReportHtml, subjectLine } from "../_shared/audit/report.ts";

export type AdminDeps = {
  db: AuditDb; fetch: typeof fetch; now: () => Date; pollMs?: number;
  env: Env & { AUDIT_SEND_URL: string; AUDIT_SEND_SECRET: string };
  getUserId: (token: string) => Promise<string | null>;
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

const STAGES_BEFORE_CONTACT = new Set(["", "new"]);
const isComplete = (d: unknown): d is AuditData => !!d && typeof d === "object" && "ranking" in d && "site" in d;

function render(r: ReportRow, data: AuditData, note: string, now: Date): string {
  return renderReportHtml(data, r.lang, note, BOOKING_URL[r.lang], now);
}

export async function handler(req: Request, deps: AdminDeps): Promise<Response> {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors(req) });
  if (req.method !== "POST") return json(req, { error: "method" }, 405);
  const token = (req.headers.get("authorization") || "").replace(/^Bearer\s+/i, "");
  const userId = token ? await deps.getUserId(token) : null;
  if (!userId) return json(req, { error: "not_signed_in" }, 401);
  const me = await deps.db.getMember(userId);
  if (!me || !me.active || me.role !== "admin") return json(req, { error: "not_admin" }, 403);

  // deno-lint-ignore no-explicit-any
  let b: any;
  try { b = await req.json(); } catch { return json(req, { error: "bad_json" }, 400); }
  const ctx: Ctx = { db: deps.db, fetch: deps.fetch, now: deps.now, env: deps.env, pollMs: deps.pollMs };

  try {
    if (b.action === "list") {
      const rows = await deps.db.listReports(b.status === "sent" ? "sent" : "draft");
      return json(req, {
        reports: rows.map((r) => ({
          id: r.id, lead_id: r.lead_id, clinic: r.data?.clinic?.name || "", city: parseAddress(r.data?.clinic?.address || "").city,
          email: r.email, first_name: r.first_name, lang: r.lang, ranking_status: r.ranking_status, status: r.status,
          created_at: r.created_at, sent_at: r.sent_at,
        })),
      });
    }

    const r = typeof b.id === "string" ? await deps.db.getReport(b.id) : null;
    if (!r) return json(req, { error: "not_found" }, 404);

    if (b.action === "get") {
      const findings = isComplete(r.data) ? buildFindings(r.data, deps.now()).map((f) => ({ key: f.key, severity: f.severity, section: f.section })) : [];
      return json(req, { report: r, findings, overridable: OVERRIDABLE });
    }

    if (b.action === "override") {
      if (r.status !== "draft") return json(req, { error: "already_sent" }, 409);
      if (!isComplete(r.data)) return json(req, { error: "not_ready" }, 409);
      const key = String(b.key || "");
      if (!(OVERRIDABLE as readonly string[]).includes(key)) return json(req, { error: "invalid_input" }, 400);
      const set = new Set<string>(r.data.notChecked || []);
      if (b.notChecked === true) set.add(key); else set.delete(key);
      const data: AuditData = { ...r.data, notChecked: [...set] };
      const html = render(r, data, r.personal_note, deps.now());
      await deps.db.updateReport(r.id, { data, html });
      return json(req, { html, findings: buildFindings(data, deps.now()).map((f) => ({ key: f.key, severity: f.severity, section: f.section })) });
    }

    if (b.action === "note") {
      if (r.status !== "draft") return json(req, { error: "already_sent" }, 409);
      const note = typeof b.note === "string" ? b.note.slice(0, 2000) : "";
      const patch: Partial<ReportRow> = { personal_note: note };
      if (isComplete(r.data)) patch.html = render(r, r.data, note, deps.now());
      await deps.db.updateReport(r.id, patch);
      return json(req, { html: patch.html ?? r.html });
    }

    if (b.action === "rerun") {
      if (r.status !== "draft") return json(req, { error: "already_sent" }, 409);
      const fresh = await assembleAudit(ctx, r.place_id, r.lang, { forceRanking: true });
      const data: AuditData = { ...fresh, notChecked: isComplete(r.data) ? r.data.notChecked || [] : [] };
      const ranking_status = data.ranking.status === "ok" ? "ok" : "unavailable";
      const html = render(r, data, r.personal_note, deps.now());
      await deps.db.updateReport(r.id, { data, html, ranking_status });
      return json(req, { ranking_status, html });
    }

    if (b.action === "send") {
      if (r.status !== "draft") return json(req, { error: "already_sent" }, 409);
      if (!r.html || r.ranking_status === "pending" || !isComplete(r.data)) return json(req, { error: "not_ready" }, 409);
      const res = await deps.fetch(deps.env.AUDIT_SEND_URL, {
        method: "POST",
        headers: { "Content-Type": "text/plain;charset=utf-8" },
        body: JSON.stringify({
          action: "sendaudit", secret: deps.env.AUDIT_SEND_SECRET, reportId: r.id, to: r.email,
          subject: subjectLine(r.data, r.lang), html: r.html,
        }),
        redirect: "follow",
        signal: AbortSignal.timeout(60_000),
      });
      // deno-lint-ignore no-explicit-any
      let out: any = null;
      try { out = await res.json(); } catch { /* non-JSON = failure */ }
      if (!out?.ok) return json(req, { error: "send_failed", detail: out?.detail || out?.error || `http_${res.status}` }, 502);

      const now = deps.now();
      const today = now.toISOString().slice(0, 10);
      await deps.db.updateReport(r.id, { status: "sent", sent_at: now.toISOString(), sent_by: userId });
      if (r.lead_id) {
        await deps.db.insertLog({
          lead: r.lead_id, date: today, ts: now.getTime(), by: me.name, by_id: userId, outcome: "email_sent",
          note: `Google audit report sent from audit@sss.marketing to ${r.email}.`, cold: false,
        });
        const leadPatch: Record<string, unknown> = { last: today };
        const lead = await deps.db.getLead(r.lead_id);
        if (!lead || STAGES_BEFORE_CONTACT.has(String(lead.stage ?? ""))) leadPatch.stage = "contacted";
        await deps.db.updateLead(r.lead_id, leadPatch);
      }
      return json(req, { ok: true });
    }
  } catch (e) {
    console.error("gaudit-admin error", e);
    return json(req, { error: "upstream", detail: String((e as Error)?.message || e) }, 502);
  }
  return json(req, { error: "unknown_action" }, 400);
}
