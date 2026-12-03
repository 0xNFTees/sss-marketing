// gaudit-admin edge function entrypoint (verify_jwt: true). Logic lives in handler.ts.
import { createClient } from "npm:@supabase/supabase-js@2";
import { supabaseDb } from "../_shared/audit/db.ts";
import { handler } from "./handler.ts";

const sb = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });
const db = supabaseDb(sb);
const env = {
  GOOGLE_API_KEY: Deno.env.get("GOOGLE_API_KEY") || "",
  RANKING_LOGIN: Deno.env.get("RANKING_LOGIN") || "",
  RANKING_PASSWORD: Deno.env.get("RANKING_PASSWORD") || "",
  AUDIT_SEND_URL: Deno.env.get("AUDIT_SEND_URL") || "",
  AUDIT_SEND_SECRET: Deno.env.get("AUDIT_SEND_SECRET") || "",
};

Deno.serve((req) => handler(req, {
  db, fetch, now: () => new Date(), env,
  getUserId: async (token) => {
    const { data, error } = await sb.auth.getUser(token);
    return error || !data?.user ? null : data.user.id;
  },
}));
