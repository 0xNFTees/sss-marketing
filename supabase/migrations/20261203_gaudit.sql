-- Google visibility audit (lead magnet). Spec: project doc claude/GOOGLE-AUDIT-DESIGN-2026-12.md
-- Public traffic goes through the gaudit-public edge function (service role).
-- Drafts are readable and editable only by an active CRM admin.

create table if not exists public.gaudit_cache (
  place_id   text primary key,
  payload    jsonb not null default '{}'::jsonb,
  fetched_at timestamptz not null default now()
);

create table if not exists public.gaudit_hits (
  id      bigserial primary key,
  ip_hash text not null,
  kind    text not null check (kind in ('lookup','request','ranking')),
  at      timestamptz not null default now()
);
create index if not exists gaudit_hits_lookup_idx on public.gaudit_hits (kind, ip_hash, at desc);

create table if not exists public.gaudit_reports (
  id             uuid primary key default gen_random_uuid(),
  lead_id        text references public.crm_leads(id) on delete set null,
  place_id       text not null,
  lang           text not null default 'fr' check (lang in ('fr','en')),
  email          text not null,
  first_name     text not null default '',
  role           text not null default '',
  data           jsonb not null default '{}'::jsonb,
  html           text not null default '',
  personal_note  text not null default '',
  ranking_status text not null default 'pending' check (ranking_status in ('pending','ok','unavailable')),
  status         text not null default 'draft' check (status in ('draft','sent','discarded')),
  created_at     timestamptz not null default now(),
  sent_at        timestamptz,
  sent_by        uuid
);
create unique index if not exists gaudit_reports_one_draft
  on public.gaudit_reports (lower(email), place_id) where status = 'draft';
create index if not exists gaudit_reports_status_idx on public.gaudit_reports (status, created_at desc);

alter table public.gaudit_cache   enable row level security;
alter table public.gaudit_hits    enable row level security;
alter table public.gaudit_reports enable row level security;

-- No policies on cache and hits: only the service role (edge functions) touches them.
revoke all on public.gaudit_cache, public.gaudit_hits from anon, authenticated;
revoke all on public.gaudit_reports from anon;

drop policy if exists gaudit_reports_admin_select on public.gaudit_reports;
create policy gaudit_reports_admin_select on public.gaudit_reports
  for select to authenticated
  using (exists (select 1 from public.crm_members m
                 where m.user_id = auth.uid() and m.active and m.role = 'admin'));

drop policy if exists gaudit_reports_admin_update on public.gaudit_reports;
create policy gaudit_reports_admin_update on public.gaudit_reports
  for update to authenticated
  using (exists (select 1 from public.crm_members m
                 where m.user_id = auth.uid() and m.active and m.role = 'admin'))
  with check (exists (select 1 from public.crm_members m
                 where m.user_id = auth.uid() and m.active and m.role = 'admin'));

-- Next CRM lead id (L-###), callable by the edge functions' service role only.
create or replace function public.gaudit_next_lead_id() returns text
language sql security definer set search_path = public as $$
  select 'L-' || lpad(nextval('crm_lead_seq')::text, 3, '0');
$$;
revoke all on function public.gaudit_next_lead_id() from public, anon, authenticated;
grant execute on function public.gaudit_next_lead_id() to service_role;
