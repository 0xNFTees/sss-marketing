// Rate limits and spending cap for the public audit.
import type { AuditDb, HitKind } from "./db.ts";

export const LIMITS: Record<HitKind, { max: number; windowMs: number; perIp: boolean }> = {
  lookup: { max: 5, windowMs: 3_600_000, perIp: true },    // 5 clinic lookups per visitor per hour (H)
  request: { max: 1, windowMs: 86_400_000, perIp: true },  // 1 report request per visitor per day (H)
  ranking: { max: 40, windowMs: 86_400_000, perIp: false }, // spending cap: 40 paid ranking checks per day, all clinics
};
export const CACHE_MS = 86_400_000; // results reused for 24 hours

/** Records a hit and returns true when under the limit; returns false (and records nothing) when over. */
export async function checkAndHit(db: AuditDb, ipHash: string, kind: HitKind, now: Date = new Date()): Promise<boolean> {
  const l = LIMITS[kind];
  const since = new Date(now.getTime() - l.windowMs).toISOString();
  const n = await db.countHits(kind, l.perIp ? ipHash : null, since);
  if (n >= l.max) return false;
  await db.addHit(kind, ipHash);
  return true;
}

export async function hashIp(ip: string, salt: string): Promise<string> {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(`${salt}|${ip}`));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export function fresh(at: string | undefined, now: Date): boolean {
  if (!at) return false;
  const t = Date.parse(at);
  return !isNaN(t) && now.getTime() - t < CACHE_MS;
}
