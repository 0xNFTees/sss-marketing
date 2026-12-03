// Rate limits and spending cap for the public audit.
import type { AuditDb, HitKind } from "./db.ts";

export const LIMITS: Record<HitKind, { max: number; windowMs: number; perIp: boolean; globalMax?: number }> = {
  lookup: { max: 5, windowMs: 3_600_000, perIp: true, globalMax: 300 },  // 5 per visitor per hour (H); 300/day site-wide
  request: { max: 1, windowMs: 86_400_000, perIp: true, globalMax: 50 }, // 1 per visitor per day (H); 50/day site-wide
  ranking: { max: 40, windowMs: 86_400_000, perIp: false },              // spending cap: 40 paid ranking checks per day
};
const DAY_MS = 86_400_000;

/** True when one more hit of this kind is allowed (per visitor and site-wide). Records nothing. */
export async function underLimit(db: AuditDb, ipHash: string, kind: HitKind, now: Date = new Date()): Promise<boolean> {
  const l = LIMITS[kind];
  const since = new Date(now.getTime() - l.windowMs).toISOString();
  if ((await db.countHits(kind, l.perIp ? ipHash : null, since)) >= l.max) return false;
  if (l.globalMax !== undefined) {
    const day = new Date(now.getTime() - DAY_MS).toISOString();
    if ((await db.countHits(kind, null, day)) >= l.globalMax) return false;
  }
  return true;
}
export const CACHE_MS = 86_400_000; // results reused for 24 hours

/** Records a hit and returns true when under the limit; returns false (and records nothing) when over. */
export async function checkAndHit(db: AuditDb, ipHash: string, kind: HitKind, now: Date = new Date()): Promise<boolean> {
  if (!(await underLimit(db, ipHash, kind, now))) return false;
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
