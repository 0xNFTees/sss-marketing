-- Google audit RLS test. Run inside a transaction that is rolled back:
--   begin; <this file>; rollback;
-- Prints PASS, or raises an exception naming the failed check.
do $$
declare
  n int;
  admin_id  constant text := 'fd81078a-4e3c-4a75-9a9e-568bbd1c84fc'; -- Hamza (admin)
  caller_id constant text := '2025f3a4-5dfd-4686-bd26-54d7983902ac'; -- Wissame (caller)
  manager_id constant text := '0bb97ffe-1788-445a-92ff-20bfc9e30eee'; -- Ali (manager)
begin
  insert into public.gaudit_reports (place_id, lang, email, first_name, role, data, html)
  values ('test-place', 'fr', 'rls-test@example.com', 'Test', 'owner', '{}'::jsonb, '<p>x</p>');
  insert into public.gaudit_cache (place_id, payload, fetched_at) values ('test-place', '{}'::jsonb, now());
  insert into public.gaudit_hits (ip_hash, kind) values ('h', 'lookup');

  -- caller sees no drafts
  perform set_config('request.jwt.claims', json_build_object('sub', caller_id, 'role', 'authenticated')::text, true);
  execute 'set local role authenticated';
  select count(*) into n from public.gaudit_reports;
  if n <> 0 then raise exception 'FAIL caller sees % reports', n; end if;
  execute 'reset role';

  -- manager sees no drafts (admin only)
  perform set_config('request.jwt.claims', json_build_object('sub', manager_id, 'role', 'authenticated')::text, true);
  execute 'set local role authenticated';
  select count(*) into n from public.gaudit_reports;
  if n <> 0 then raise exception 'FAIL manager sees % reports', n; end if;
  execute 'reset role';

  -- admin sees the draft
  perform set_config('request.jwt.claims', json_build_object('sub', admin_id, 'role', 'authenticated')::text, true);
  execute 'set local role authenticated';
  select count(*) into n from public.gaudit_reports;
  if n <> 1 then raise exception 'FAIL admin sees % reports, expected 1', n; end if;
  -- admin still cannot read cache/hits directly (functions only)
  begin
    select count(*) into n from public.gaudit_cache;
    if n <> 0 then raise exception 'FAIL admin reads cache'; end if;
  exception when insufficient_privilege then null; end;
  execute 'reset role';

  -- anon sees nothing anywhere
  perform set_config('request.jwt.claims', '{"role":"anon"}', true);
  execute 'set local role anon';
  begin
    select count(*) into n from public.gaudit_reports;
    if n <> 0 then raise exception 'FAIL anon sees reports'; end if;
  exception when insufficient_privilege then null; end;
  begin
    select count(*) into n from public.gaudit_hits;
    if n <> 0 then raise exception 'FAIL anon sees hits'; end if;
  exception when insufficient_privilege then null; end;
  execute 'reset role';
  raise notice 'PASS';
end $$;
select 'PASS' as result;
