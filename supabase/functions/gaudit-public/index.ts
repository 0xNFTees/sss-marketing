// gaudit-public edge function entrypoint (verify_jwt: false). Logic lives in handler.ts.
import { createClient } from "npm:@supabase/supabase-js@2";
import { supabaseDb } from "../_shared/audit/db.ts";
import { handler } from "./handler.ts";

const sb = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });
const db = supabaseDb(sb);
const env = {
  GOOGLE_API_KEY: Deno.env.get("GOOGLE_API_KEY") || "",
  RANKING_LOGIN: Deno.env.get("RANKING_LOGIN") || "",
  RANKING_PASSWORD: Deno.env.get("RANKING_PASSWORD") || "",
  IP_SALT: Deno.env.get("IP_SALT") || "",
};
// deno-lint-ignore no-explicit-any
const runtime = (globalThis as any).EdgeRuntime;

Deno.serve((req) => handler(req, {
  db, fetch, now: () => new Date(), env,
  waitUntil: (p) => (runtime?.waitUntil ? runtime.waitUntil(p) : p.catch(() => {})),
}));
