// Collects (and caches for 24 h) everything one audit needs for one clinic.
import type { AuditDb, CachePayload } from "./db.ts";
import { CACHE_MS, checkAndHit, fresh } from "./limits.ts";
import { parseAddress } from "./leads.ts";
import { mobileSpeed } from "./pagespeed.ts";
import { type Place, placeDetails } from "./places.ts";
import { mapsRanking, type Ranking } from "./ranking.ts";
import type { AuditData } from "./report.ts";
import { scanSite, type SiteScan } from "./site_scan.ts";

export type Env = { GOOGLE_API_KEY: string; RANKING_LOGIN: string; RANKING_PASSWORD: string; IP_SALT?: string };
export type Ctx = { db: AuditDb; fetch: typeof fetch; now: () => Date; env: Env; pollMs?: number };

export const BOOKING_URL = { fr: "https://sss.marketing/#contact", en: "https://sss.marketing/en/#contact" } as const;
const UNAVAILABLE: Ranking = { status: "unavailable", position: null, above: [], paidOnName: null };

export function rankingQuery(clinic: Place, lang: "fr" | "en"): string {
  const { city } = parseAddress(clinic.address);
  const where = city || clinic.address.split(",").slice(-3, -2)[0]?.trim() || "";
  return `${lang === "fr" ? "dentiste" : "dentist"} ${where}`.trim();
}

/** Clinic details; null when no lookup ever returned this placeId. */
export async function loadClinic(ctx: Ctx, placeId: string): Promise<{ cache: CachePayload; clinic: Place } | null> {
  const cache = await ctx.db.getCache(placeId);
  if (!cache) return null;
  const now = ctx.now();
  if (cache.clinic && fresh(cache.clinicAt, now)) return { cache, clinic: cache.clinic };
  const clinic = await placeDetails(placeId, ctx.env.GOOGLE_API_KEY, ctx.fetch);
  cache.clinic = clinic;
  cache.clinicAt = now.toISOString();
  await ctx.db.putCache(placeId, cache);
  return { cache, clinic };
}

export async function loadSite(ctx: Ctx, placeId: string, cache: CachePayload, url: string | null): Promise<SiteScan> {
  const now = ctx.now();
  if (cache.site && fresh(cache.siteAt, now) && cache.siteUrl === url) return cache.site;
  const site = await scanSite(url, ctx.fetch);
  cache.site = site; cache.siteAt = now.toISOString(); cache.siteUrl = url;
  await ctx.db.putCache(placeId, cache);
  return site;
}

export async function loadSpeed(ctx: Ctx, placeId: string, cache: CachePayload, url: string | null): Promise<{ lcpSeconds: number } | null> {
  if (!url) return null;
  const now = ctx.now();
  if (cache.speedAt && fresh(cache.speedAt, now) && cache.siteUrl === url) return cache.speed ?? null;
  const speed = await mobileSpeed(url, ctx.env.GOOGLE_API_KEY, ctx.fetch);
  const latest = (await ctx.db.getCache(placeId)) || cache;
  latest.speed = speed; latest.speedAt = now.toISOString();
  await ctx.db.putCache(placeId, latest);
  Object.assign(cache, latest);
  return speed;
}

async function loadRanking(
  ctx: Ctx, placeId: string, cache: CachePayload, clinic: Place, query: string, force: boolean,
): Promise<{ ranking: Ranking; query: string }> {
  const now = ctx.now();
  if (!force && cache.ranking?.status === "ok" && fresh(cache.rankingAt, now)) {
    return { ranking: cache.ranking, query: cache.rankingQuery || query };
  }
  if (clinic.lat === null || clinic.lng === null) return { ranking: UNAVAILABLE, query };
  const placeKey = `place:${placeId}`;
  if (!force) {
    // One paid ranking check per clinic per 24 h, enforced in the database so parallel requests share it.
    const since = new Date(now.getTime() - CACHE_MS).toISOString();
    if ((await ctx.db.countHits("ranking", placeKey, since)) > 0) {
      const waited = await waitForRanking(ctx, placeId);
      return waited ? { ranking: waited.ranking!, query: waited.rankingQuery || query } : { ranking: UNAVAILABLE, query };
    }
  }
  if (!(await checkAndHit(ctx.db, placeKey, "ranking", now))) return { ranking: UNAVAILABLE, query };
  const ranking = await mapsRanking(query, clinic.lat, clinic.lng, placeId,
    { login: ctx.env.RANKING_LOGIN, password: ctx.env.RANKING_PASSWORD }, ctx.fetch);
  const competitors: Place[] = [];
  for (const a of ranking.above.slice(0, 3)) {
    if (!a.placeId) continue;
    try { competitors.push(await placeDetails(a.placeId, ctx.env.GOOGLE_API_KEY, ctx.fetch)); } catch { /* table falls back to ranking data */ }
  }
  const latest = (await ctx.db.getCache(placeId)) || cache;
  Object.assign(latest, { ranking, rankingAt: ctx.now().toISOString(), rankingQuery: query, competitors });
  await ctx.db.putCache(placeId, latest);
  Object.assign(cache, latest);
  return { ranking, query };
}

/** Another request is (or was) checking this clinic: wait for its result to land in the cache. */
async function waitForRanking(ctx: Ctx, placeId: string): Promise<CachePayload | null> {
  const pollMs = ctx.pollMs ?? 2000;
  const tries = Math.ceil(70_000 / pollMs);
  for (let i = 0; i < tries; i++) {
    const c = await ctx.db.getCache(placeId);
    if (c?.ranking && fresh(c.rankingAt, ctx.now())) return c.ranking.status === "ok" ? c : null;
    await new Promise((r) => setTimeout(r, pollMs));
  }
  return null;
}

export async function assembleAudit(
  ctx: Ctx, placeId: string, lang: "fr" | "en", opts: { forceRanking?: boolean; website?: string | null } = {},
): Promise<AuditData> {
  const loaded = await loadClinic(ctx, placeId);
  if (!loaded) throw new Error("not_found");
  const { cache, clinic } = loaded;
  const url = opts.website !== undefined ? opts.website : clinic.website;
  const site = await loadSite(ctx, placeId, cache, url);
  const speed = site.reachable ? await loadSpeed(ctx, placeId, cache, url) : null;
  const { ranking, query } = await loadRanking(ctx, placeId, cache, clinic, rankingQuery(clinic, lang), !!opts.forceRanking);
  const competitors = ranking.status === "ok" ? (cache.competitors || []) : [];
  return { clinic, ranking, competitors, site, speed, query };
}
