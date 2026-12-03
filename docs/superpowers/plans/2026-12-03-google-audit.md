# Google Visibility Audit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a free Google visibility audit to sss.marketing. It shows an instant teaser, collects an email for the full report, saves the lead and a draft report in /crm, and lets H review the report and send it from audit@sss.marketing.

**Architecture:** The static site (GitHub Pages) calls two new Supabase edge functions in project `pqdzoaaukavkuqwzhqev`. `gaudit-public` is anonymous and handles lookup, teaser and request. `gaudit-admin` requires an admin and handles list, rerun, note and send. The function logic sits in small pure modules under `supabase/functions/_shared/audit/` and is tested with `deno test`. Email goes out through a new `sendaudit` action in the existing `booking.gs` Apps Script, which runs as hamza@ and uses the audit@ send-as alias.

**Tech Stack:** Deno edge functions (TypeScript, `npm:@supabase/supabase-js@2`), Postgres with RLS, Google Places API (New), PageSpeed Insights v5, a Maps ranking API (DataForSEO Google Maps live endpoint is the default; see Task 3), Apps Script `GmailApp`, vanilla JS on the site, and Playwright (Python) for page tests.

**Spec:** project doc `claude/GOOGLE-AUDIT-DESIGN-2026-12.md` (approved by H on Dec 3 2026)

## Global Constraints

- FR is the default language. EN is reached with `?lang=en` on `/audit/`; on the homepage, `/en/` is built by `tools/build_en.py`.
- No overall score anywhere, whether a website score, a Google score or a percentage. No "Excellent" grades.
- Report section order is fixed: Maps position → Google profile → Reviews → Ads → How your website affects your Google results → What to do next.
- Every website finding states what it costs on Google.
- Copy is positive and never condescending. No absolute "only Google" claims.
- Reports are never sent automatically. Only an active `crm_members.role = 'admin'` can see drafts or send them.
- Sender: `audit@sss.marketing`. Replies go to the same address, which lands in H's inbox through the alias.
- On the homepage the calculator stays first. The `#audit` section goes directly after `#calculateur`, and the hero and nav calls to action do not change.
- The paid ranking check runs only after an email has been submitted.
- API keys live only in edge-function secrets (`GOOGLE_API_KEY`, `RANKING_LOGIN`, `RANKING_PASSWORD`, `AUDIT_SEND_URL`, `AUDIT_SEND_SECRET`), never in repo or page code.
- CORS allows only `https://sss.marketing` and `https://www.sss.marketing`, plus `http://localhost:8123` for tests.
- Limits: **5 clinic lookups per IP per hour** and **1 report request per IP per day** (H, Dec 3). Builder's values, adjustable later: 40 paid ranking checks per day in total, and a 24-hour result cache per Google place id.
- Law 25 line under the form (FR/EN). The updates checkbox is unticked by default. The lead's `consent` field records the basis: `requested-report`, plus `updates-optin` when the box was ticked.
- Don't name the new functions `audit-*`, because `audit-anchor` already exists for DentRefer. Use the `gaudit-` prefix.

## Review Focus

1. **The clinic has no website, or its website times out or blocks bots.** The teaser and report should still work, and website lines should say "not checked" rather than failing or reporting "slow." (Tasks 2, 3, 5)
2. **PageSpeed takes 20–40 s.** The Google data must show first and the speed line fill in afterwards. The page must never look stuck, and a speed timeout must not block the email form. (Tasks 5, 8)
3. **The clinic isn't in the top 20 Maps results, or the ranking service fails.** The draft should be saved with ranking marked `unavailable`, H can re-run it, and the report must never say "rank #0." (Tasks 3, 4, 7)
4. **The same email or clinic requests twice, or an existing CRM lead requests.** Update the existing lead (matched by email, then by website domain) instead of creating a duplicate, and keep a single pending draft. (Task 5)
5. **Clinic names with accents and apostrophes ("Clinique dentaire de l'Île")** must be handled correctly in the lookup, the HTML report and the email subject (no `&#39;`, no mojibake). (Tasks 4, 6)

---

## Prerequisites: H does these (billing and accounts), before Task 10

- [ ] Google Cloud project: enable **Places API (New)** and **PageSpeed Insights API**, create one API key, and restrict it to those two APIs.
- [ ] Ranking service account (DataForSEO by default), with a small prepaid balance.
- [ ] Google Workspace: add **audit@sss.marketing** as an alias on hamza@, then in Gmail add it as a "Send mail as" address. Create a Gmail filter that labels mail to audit@ as "Audit".
- [ ] Give the keys to the builder session to store as Supabase secrets. Never paste them into the repo.

---

### Task 1: Database tables and access rules

**Files:**
- Create: `supabase/migrations/20261203_gaudit.sql`
- Test: `supabase/tests/gaudit_rls.sql`

**Interfaces:**
- Produces tables:
  - `gaudit_cache(place_id text pk, payload jsonb, fetched_at timestamptz)`
  - `gaudit_hits(id bigserial pk, ip_hash text, kind text check (kind in ('lookup','request','ranking')), at timestamptz default now())`
  - `gaudit_reports(id uuid pk default gen_random_uuid(), lead_id text references crm_leads(id), place_id text, lang text check (lang in ('fr','en')), email text, first_name text, role text, data jsonb, html text, personal_note text default '', ranking_status text check (ranking_status in ('pending','ok','unavailable')) default 'pending', status text check (status in ('draft','sent','discarded')) default 'draft', created_at timestamptz default now(), sent_at timestamptz, sent_by uuid)`
  - A partial unique index: one `draft` per `(email, place_id)`.
- RLS is on for all three tables. `gaudit_reports` allows select and update only where `exists (select 1 from crm_members m where m.user_id = auth.uid() and m.active and m.role = 'admin')`. There are no anon policies at all; the edge functions use the service role.

- [ ] **Step 1: Write the failing test** `supabase/tests/gaudit_rls.sql`. As a caller-role JWT (`set local role authenticated; set local request.jwt.claims = '{"sub":"<caller uuid>"}'`), `select count(*) from gaudit_reports` returns 0 rows even when 1 draft exists. As H's admin uuid it returns 1. As `anon`, select on all three tables returns a permission or empty result.
- [ ] **Step 2: Run it against a Supabase branch (or `execute_sql` inside `begin … rollback`) and confirm it fails** because the tables don't exist.
- [ ] **Step 3: Write the migration** with the tables, index and policies above.
- [ ] **Step 4: Apply it with `apply_migration` (name `gaudit`) and re-run the test.** Expected: caller 0, admin 1, anon denied or empty.
- [ ] **Step 5: Commit** `supabase/migrations/20261203_gaudit.sql supabase/tests/gaudit_rls.sql`, with message `feat(audit): tables and admin-only RLS`.

### Task 2: Website signal detection (pure functions)

**Files:**
- Create: `supabase/functions/_shared/audit/site_scan.ts`
- Test: `supabase/functions/_shared/audit/site_scan_test.ts`, with fixtures in `supabase/functions/_shared/audit/fixtures/*.html`

**Interfaces:**
- Produces:
  - `detectBooking(html: string): { found: boolean; vendor?: string }`
  - `detectCdcp(html: string): { found: boolean; url?: string }`
  - `extractPhones(html: string): string[]`, normalised to the 10 digits
  - `napMatch(sitePhones: string[], googlePhone: string | null): 'match' | 'mismatch' | 'unknown'`
  - `scanSite(url: string | null, fetcher: typeof fetch): Promise<SiteScan>`, where `SiteScan = { reachable: boolean; booking: ReturnType<typeof detectBooking> | null; cdcp: ReturnType<typeof detectCdcp> | null; phones: string[] }`

- [ ] **Step 1: Write the failing tests.**
  - `detectBooking` is found for links to `dentitek`, `gorendezvous.com`, `bookappt`, `sesame.care`, `janeapp`, `cliniko`, `dentalhub`, `localmed`, `nexhealth`, `zocdoc`, and for the anchor text "Prendre rendez-vous en ligne" / "Book online". It is not found for a page with only `tel:` links.
  - `detectCdcp` is found for an `href` containing `/cdcp`, `/rcsd`, `cdcp-calculator`, or for text matching "Régime canadien de soins dentaires" / "Canadian Dental Care Plan". It is not found otherwise.
  - `extractPhones('<a href="tel:+1-514-555-0101">')` returns `['5145550101']`.
  - `napMatch(['5145550101'], '+1 514-555-0101')` returns `'match'`. `napMatch([], '+1 514…')` returns `'unknown'`.
  - `scanSite(null, f)` returns `{reachable:false, booking:null, cdcp:null, phones:[]}`. A fetcher that throws or times out after 8 s returns `reachable:false`.
- [ ] **Step 2: Run** `deno test supabase/functions/_shared/audit/site_scan_test.ts`. Expected: FAIL (module not found). If Deno is missing, run `npm i -g deno` first.
- [ ] **Step 3: Implement the five functions.** `scanSite` fetches the homepage with an 8 s `AbortSignal.timeout`, a `User-Agent` of `SSS-Audit/1.0 (+https://sss.marketing/audit/)`, and a 1.5 MB read cap.
- [ ] **Step 4: Run the tests.** Expected: PASS.
- [ ] **Step 5: Commit** with message `feat(audit): website signal detection`.

### Task 3: Google and ranking clients

**Files:**
- Create: `supabase/functions/_shared/audit/places.ts`, `pagespeed.ts`, `ranking.ts`
- Test: `supabase/functions/_shared/audit/clients_test.ts`, with fixtures `fixtures/places_search.json`, `places_details.json`, `psi_mobile.json`, `ranking_maps.json`

**Interfaces:**
- Produces:
  - `searchClinics(name: string, city: string, key: string, f: typeof fetch): Promise<Candidate[]>`, where `Candidate = { placeId: string; name: string; address: string }`. Uses Places Text Search (New) with `includedType: "dentist"`, `languageCode` `fr`, `regionCode` `CA`, and returns at most 3.
  - `placeDetails(placeId: string, key: string, f: typeof fetch): Promise<Place>`, where `Place = { placeId; name; address; lat; lng; phone: string|null; website: string|null; rating: number|null; reviewCount: number; latestReviewAt: string|null; hoursSet: boolean; photoCount: number; categories: string[] }`. Uses a field mask limited to exactly those fields. `latestReviewAt` is the max `publishTime` from the reviews returned.
  - `mobileSpeed(url: string, key: string, f: typeof fetch): Promise<{ lcpSeconds: number } | null>`. Uses PSI v5 `strategy=mobile&category=performance`, takes `lighthouseResult.audits['largest-contentful-paint'].numericValue / 1000` rounded to 1 decimal, has a 45 s timeout, and returns null on any error.
  - `mapsRanking(query: string, lat: number, lng: number, placeId: string, creds: {login: string; password: string}, f: typeof fetch): Promise<Ranking>`, where `Ranking = { status: 'ok'|'unavailable'; position: number|null; above: { name: string; placeId: string|null; rating: number|null; reviewCount: number|null }[]; paidOnName: boolean|null }`. The default implementation uses the DataForSEO `serp/google/maps/live/advanced` endpoint with `depth: 20` and `location_coordinate` of `lat,lng,14z`. `position` is null when the place isn't in the results. `above` holds the first 3 results ranked above the clinic, or the top 3 when it isn't found. `paidOnName` stays null unless the service returns paid items.

- [ ] **Step 1: Write the failing tests.** Use a fake `fetch` that serves the fixtures.
  - `searchClinics` maps the 3 fixture places and sends the `X-Goog-FieldMask` header.
  - `placeDetails` computes `latestReviewAt` as the newest of the fixture reviews.
  - `mobileSpeed` on `psi_mobile.json` (LCP 6812 ms) returns `{lcpSeconds: 6.8}`, and a fetch that throws returns `null`.
  - `mapsRanking` with the clinic at index 4 returns `position 5` and `above.length 3` (indexes 1–3). With the clinic absent it returns `position null` and the top 3 in `above`. An HTTP 500 returns `status 'unavailable'`.
- [ ] **Step 2: Run** `deno test supabase/functions/_shared/audit/clients_test.ts`. Expected: FAIL.
- [ ] **Step 3: Implement the four functions** with the signatures above. Each takes `fetch` as a parameter so tests never hit the network.
- [ ] **Step 4: Run the tests.** Expected: PASS.
- [ ] **Step 5: Commit** with message `feat(audit): Places, PageSpeed and Maps ranking clients`.

### Task 4: Findings and report HTML (FR/EN)

**Files:**
- Create: `supabase/functions/_shared/audit/report.ts`, `supabase/functions/_shared/audit/copy.ts`
- Test: `supabase/functions/_shared/audit/report_test.ts`

**Interfaces:**
- Consumes: `Place`, `Ranking`, `SiteScan`, and the `mobileSpeed` result from Tasks 2 and 3.
- Produces:
  - `type AuditData = { clinic: Place; ranking: Ranking; competitors: Place[]; site: SiteScan; speed: {lcpSeconds:number}|null; query: string }`
  - `buildFindings(d: AuditData): Finding[]`, where `Finding = { section: 'maps'|'profile'|'reviews'|'ads'|'website'; key: string; severity: 'gap'|'ok'|'unknown'; values: Record<string, string|number> }`
  - `topGaps(f: Finding[]): Finding[]`, the 3 most important `gap` findings in section order
  - `teaser(d: Pick<AuditData,'clinic'|'site'|'speed'>): TeaserLine[]`
  - `renderReportHtml(d: AuditData, lang: 'fr'|'en', personalNote: string, bookingUrl: string): string`, which produces email-safe inline-styled HTML and escapes all clinic data
  - `subjectLine(d: AuditData, lang): string`
- `copy.ts` holds every string as `{ fr: string; en: string }`, keyed by `Finding.key`, with `{placeholders}`.

Thresholds (builder's values, recorded here):
- Speed is a gap when `lcpSeconds > 4.0`, ok when ≤ 2.5, and stated neutrally between those.
- Reviews are a gap when the clinic's count is below the competitors' median, or `latestReviewAt` is more than 30 days ago.
- Profile is a gap when hours are not set, photos < 10, or the website is missing.

- [ ] **Step 1: Write the failing tests.**
  - The section headings in the rendered HTML appear in the fixed Global Constraints order, for both `fr` and `en`.
  - The HTML contains none of: `/100`, `%` next to a score word, `Excellent`, `score global`, `overall score`.
  - With `ranking.status 'unavailable'` the Maps section uses copy key `maps.unavailable` and the HTML does not contain `#0` or `position 0`.
  - With `site.reachable false`, every website finding has `severity 'unknown'` and renders the "not checked" copy.
  - A clinic named `Clinique dentaire de l'Île & Fils <b>` renders escaped in the HTML, and `subjectLine` keeps `l'Île` unescaped.
  - The personal note, when non-empty, appears above the first section, escaped. The booking button href equals `bookingUrl`.
  - `topGaps` returns at most 3 findings and never includes `ok` or `unknown`.
- [ ] **Step 2: Run** `deno test …/report_test.ts`. Expected: FAIL.
- [ ] **Step 3: Implement.** Write the FR and EN copy in `copy.ts`. Every website-section key's text ends with its Google cost (for example `website.speed.gap.fr`: "Votre site met {s} s à s'afficher sur mobile. Google en tient compte dans le classement, et une partie des patients repart avant de voir votre numéro.").
- [ ] **Step 4: Run the tests.** Expected: PASS.
- [ ] **Step 5: Commit** with message `feat(audit): findings and bilingual report rendering`.

### Task 5: `gaudit-public` edge function (lookup, teaser, request)

**Files:**
- Create: `supabase/functions/gaudit-public/index.ts`, `supabase/functions/gaudit-public/handler.ts`
- Create: `supabase/functions/_shared/audit/limits.ts`, `supabase/functions/_shared/audit/leads.ts`
- Test: `supabase/functions/gaudit-public/handler_test.ts`

**Interfaces:**
- Consumes: Tasks 1–4.
- Produces an HTTP API: POST JSON, `verify_jwt false`, CORS per Global Constraints.
  - `{action:'lookup', name, city}` returns `{candidates: Candidate[]}`
  - `{action:'teaser', placeId, website?}` returns `{clinic:{name,address,rating,reviewCount,latestReviewAt}, site:{reachable,booking,cdcp}, lines: TeaserLine[], speedPending: boolean}`
  - `{action:'speed', placeId}` returns `{speed:{lcpSeconds}|null}`. The page calls this separately so the slow PSI call never blocks the teaser.
  - `{action:'request', placeId, email, firstName, role:'owner'|'manager'|'other', lang:'fr'|'en', updatesOptIn:boolean, website?}` returns `{ok:true}`
  - Errors: `{error:'rate_limited'|'invalid_input'|'not_found'|'upstream'}` with status 429/400/404/502
- `limits.ts`: `checkAndHit(db, ipHash: string, kind: 'lookup'|'request'|'ranking'): Promise<boolean>`, using the limits from Global Constraints. `ipHash` is the SHA-256 of `x-forwarded-for`'s first IP plus a `IP_SALT` secret.
- `leads.ts`: `upsertAuditLead(db, input): Promise<string /* lead id */>`. It matches by `lower(email)`, then by website domain. On insert it uses `id` from `'L-' || lpad(nextval('crm_lead_seq')::text,3,'0')` and sets `source='audit'`, `stage='new'`, `owner=''`, `consent` per Global Constraints, `proof='audit form'`, `proofDate` = today (YYYY-MM-DD), and `lang` FR/EN. On match it updates only empty fields and appends a dated line to `notes`.
- `request` flow: validate the input, `checkAndHit(request)`, `upsertAuditLead`, and upsert the `gaudit_reports` draft with `ranking_status 'pending'`. Respond `{ok:true}` right away, then use `EdgeRuntime.waitUntil` to run the ranking (gated by `checkAndHit(ranking)`; when over the cap, set `ranking_status 'unavailable'`), fetch competitor details, re-render, and save `data` and `html`.

- [ ] **Step 1: Write the failing tests** against `handler(req, deps)`, where `deps` holds fake db, fetch and clock.
  - `lookup` returns at most 3 candidates. The 6th lookup from the same IP within an hour returns 429.
  - A 2nd `request` from the same IP within 24 h returns 429 `rate_limited`, writes nothing and creates no draft.
  - `teaser` for a place with `website null` returns `site.reachable false` and still returns the clinic data.
  - `teaser` reuses `gaudit_cache` within 24 h (the fake fetch is not called a second time).
  - `request` with an invalid email returns 400 and makes no db writes.
  - `request` for an email that matches existing lead `L-012` updates `L-012` and creates no new lead. Two `request`s for the same email and place leave exactly one `draft`.
  - `request` never calls the ranking fetcher before the lead and draft rows are written. When the ranking fetch fails, the draft ends with `ranking_status 'unavailable'` and has `html`.
  - `updatesOptIn false` stores consent `requested-report`; `true` stores `requested-report,updates-optin`.
  - A preflight from `https://evil.example` gets `Access-Control-Allow-Origin: https://sss.marketing`.
- [ ] **Step 2: Run** `deno test supabase/functions/gaudit-public/`. Expected: FAIL.
- [ ] **Step 3: Implement** `handler.ts` (testable logic), `index.ts` (wires up the real Supabase service client, `fetch` and env secrets), `limits.ts` and `leads.ts`.
- [ ] **Step 4: Run the tests.** Expected: PASS.
- [ ] **Step 5: Deploy** with `deploy_edge_function` (slug `gaudit-public`, `verify_jwt false`) and set the secrets `GOOGLE_API_KEY`, `RANKING_LOGIN`, `RANKING_PASSWORD`, `IP_SALT`. Smoke test with `curl -X POST …/functions/v1/gaudit-public -d '{"action":"lookup","name":"Clinique Dentaire La Cité","city":"Montréal"}'`. Expected: 1–3 candidates. (Skip the smoke test until the prerequisites are done.)
- [ ] **Step 6: Commit** with message `feat(audit): public lookup/teaser/request function`.

### Task 6: Send action in Apps Script (from audit@)

**Files:**
- Modify: `booking.gs`, at `doPost` (line ~115) and a new function after `book_`

**Interfaces:**
- Produces: `doPost` action `sendaudit` with body `{action:'sendaudit', secret, to, subject, html, replyTo}`. It returns `{ok:true}` or `{error:'forbidden'|'invalid_input'|'send_failed'}`.
- `sendAudit_(body)` checks `body.secret === PropertiesService.getScriptProperties().getProperty('AUDIT_SEND_SECRET')`, then `GmailApp.sendEmail(to, subject, '', {htmlBody: html, from: 'audit@sss.marketing', name: 'SSS — Audit Google', replyTo: 'audit@sss.marketing'})`. Before sending, it checks that `GmailApp.getAliases()` includes `audit@sss.marketing`; if not, it returns `send_failed` with detail `alias_missing`.

- [ ] **Step 1: Write the test as a manual script** `tools/test_sendaudit.sh`. It `curl`s the deployed `/exec` URL three times: (a) wrong secret, expecting `forbidden`; (b) missing `to`, expecting `invalid_input`; (c) a valid call to H's own address with subject `Test — Clinique de l'Île`, expecting `ok` and an email in H's inbox from audit@ with the subject unescaped.
- [ ] **Step 2: Run (a) against the current deployment.** Expected: `unknown_action`, which is the failing state.
- [ ] **Step 3: Implement** the `sendaudit` branch and `sendAudit_` in `booking.gs`, plus a `CONFIG.AUDIT_FROM = 'audit@sss.marketing'` constant.
- [ ] **Step 4: H pastes `booking.gs` into the "SSS Booking" Apps Script project in hamza@sss.marketing**, approves the new Gmail permission, sets the Script Property `AUDIT_SEND_SECRET`, and deploys a new version (Deploy → Manage deployments → pencil → New version; the URL stays the same). Then run `tools/test_sendaudit.sh`. Expected: (a) forbidden, (b) invalid_input, (c) ok, with the email received from audit@.
- [ ] **Step 5: Commit** `booking.gs tools/test_sendaudit.sh` with message `feat(audit): sendaudit action in booking.gs (from audit@)`.

### Task 7: `gaudit-admin` edge function (list, rerun, note, send)

**Files:**
- Create: `supabase/functions/gaudit-admin/index.ts`, `supabase/functions/gaudit-admin/handler.ts`
- Test: `supabase/functions/gaudit-admin/handler_test.ts`

**Interfaces:**
- Consumes: `gaudit_reports`, Task 4 `renderReportHtml` / `subjectLine`, Task 3 `mapsRanking`, Task 6 `sendaudit`.
- Produces an HTTP API: POST, `verify_jwt true`. The admin check copies `crm-admin` exactly: `getUser(token)`, then `crm_members` must have `role === 'admin' && active`, otherwise 403 `not_admin`.
  - `{action:'list', status?:'draft'|'sent'}` returns `{reports:[{id, lead_id, clinic, city, email, lang, ranking_status, status, created_at, sent_at}]}`, newest first
  - `{action:'get', id}` returns `{report:{…, html, personal_note, data}}`
  - `{action:'note', id, note}` saves `personal_note`, re-renders `html` and returns the `{html}`
  - `{action:'rerun', id}` re-runs the ranking and competitors, re-renders, and returns `{ranking_status, html}`
  - `{action:'send', id}` posts to `AUDIT_SEND_URL` with the `sendaudit` body. On `ok` it sets `status 'sent'`, `sent_at`, `sent_by`, inserts a `crm_log` row (`lead`, `outcome 'audit-sent'`, `by` = admin's name, `by_id`), and sets the lead `stage='contacted'` and `last` = today. It refuses with `already_sent` when the status isn't `draft`.

- [ ] **Step 1: Write the failing tests.**
  - A caller-role token on any action returns 403 `not_admin`, and so does an inactive admin.
  - `send` with a fake send that returns `{ok:true}` marks the report sent, writes exactly one `crm_log` row, and updates the lead. A second `send` returns `already_sent`, and the send fake is called once in total.
  - `send` with a fake that returns `send_failed` leaves the status `draft`, writes no log, and surfaces `{error:'send_failed', detail}`.
  - `note` with `<script>` stores it raw, and the re-rendered `html` contains it escaped.
  - `rerun` while the ranking cap is reached returns `ranking_status 'unavailable'` without calling the ranking fetcher.
- [ ] **Step 2: Run** `deno test supabase/functions/gaudit-admin/`. Expected: FAIL.
- [ ] **Step 3: Implement** `handler.ts` and `index.ts`.
- [ ] **Step 4: Run the tests.** Expected: PASS.
- [ ] **Step 5: Deploy** `gaudit-admin` (`verify_jwt true`) and set the secrets `AUDIT_SEND_URL` (the booking `/exec` URL) and `AUDIT_SEND_SECRET`.
- [ ] **Step 6: Commit** with message `feat(audit): admin review and send function`.

### Task 8: Audit widget, `/audit/` page and homepage section

**Files:**
- Create: `audit/audit.js`, `audit/audit.css`, `audit/index.html`
- Modify: `index.html` (new `<section id="audit">` right after the `#calculateur` section closes, around line 1026; script tag near `mountOfferCalc`), `tools/build_en.py` (carry the section's EN strings into `/en/`), `sitemap.xml` (add `/audit/`, with hreflang alternates `?lang=en`)
- Test: `tests/audit-page.test.py`

**Interfaces:**
- Consumes: the `gaudit-public` API (Task 5) and the booking anchor `/#contact`.
- Produces: `window.SSSAudit.mount(el: HTMLElement, {lang:'fr'|'en', api:string})`. The `api` URL comes from a `data-audit-api` attribute, following the `data-booking-api` pattern.
- UI states, in order: `form` → `pick` (up to 3 radio candidates, plus "Pas dans la liste ?", which keeps the form open with a hint to add the city or street) → `teaser` (Google lines render immediately; the speed line shows "Mesure en cours…" until `speed` resolves or 45 s passes, then shows "Non mesuré") → `gate` (email, first name, role, updates checkbox unticked, Law 25 line) → `done` ("Votre rapport complet arrivera d'ici un jour ouvrable, de audit@sss.marketing.").
- Visual: the brand system and fonts from the live homepage rebuild, and the same panel treatment as the `#calculateur` offer band. No score dials or percentages.

- [ ] **Step 1: Write the failing Playwright test** `tests/audit-page.test.py`, in the style of `tests/cdcp-calculator.test.py` (local server on 8123). Use `page.route` to mock `gaudit-public`.
  - On `/`, `#audit` exists and comes after `#calculateur` in document order. The hero primary button still points to the calculator install, unchanged from before.
  - `/audit/` in FR runs lookup (3 candidates), pick, teaser, gate and done. The speed mock is delayed 5 s: the rating line is visible before the speed line resolves, and the email field is usable while the speed is pending.
  - A speed mock that never resolves shows "Non mesuré" after the timeout (use the test clock or a `timeout` data attribute set to 2 s in the test).
  - `/audit/?lang=en` shows the EN copy.
  - The `request` payload has `updatesOptIn false` when the box is untouched.
  - A 429 from lookup shows a friendly retry-later message, with no stack trace or raw JSON. A 429 from request says a report was already requested today and points to `/#contact` to book a call instead.
  - No element's text matches `/\b\d{1,3}\s?%|\/100|Excellent/`.
- [ ] **Step 2: Run** `python3 -m http.server 8123 &` then `python3 tests/audit-page.test.py`. Expected: FAIL.
- [ ] **Step 3: Implement** `audit.js`, `audit.css`, `audit/index.html`, the homepage section, the `build_en.py` strings and the sitemap entry. Then run `python3 tools/build_en.py` to regenerate `/en/`.
- [ ] **Step 4: Run** the new test and the existing `tests/cdcp-calculator.test.py`. Expected: both PASS (the calculator is not regressed).
- [ ] **Step 5: Commit** with message `feat(audit): audit widget, /audit page and homepage section`.

### Task 9: "Audits" view in /crm (admin only)

**Files:**
- Modify: `crm/index.html` (`VIEWS` list: add `{k:'audits', l:'Audits', icon:…, admin:true}`; new `renderAudits()` next to `renderTeam()` around line 1993; `render()` dispatch; count in `renderNav`)
- Test: `tests/crm-audits.test.py`

**Interfaces:**
- Consumes: the `gaudit-admin` actions (Task 7), called with the signed-in session token like the Team page calls `crm-admin`.
- Produces: a list of drafts (clinic, city, language, ranking status badge, age), a detail pane showing the report HTML in a sandboxed `iframe srcdoc`, a personal-note textarea with a save button (calls `note`), "Relancer le classement" (calls `rerun`), and "Envoyer à {email}" (calls `send`, confirming first with recipient and clinic). A "Sent" tab lists sent reports. The nav count shows the number of drafts.

- [ ] **Step 1: Write the failing Playwright test.** Mock Supabase auth and `gaudit-admin` with `page.route`.
  - Signed in as a caller, there is no "Audits" link and `#audits` renders nothing.
  - Signed in as admin, the nav count equals the number of drafts.
  - Opening a draft shows the HTML in an `iframe[sandbox]`.
  - Saving a note calls `note` and refreshes the preview.
  - Send asks for confirmation; declining makes no call; accepting calls `send` once and the draft moves to Sent.
  - An `already_sent` or `send_failed` response shows the error, and the draft stays put.
- [ ] **Step 2: Run** the test. Expected: FAIL.
- [ ] **Step 3: Implement** in `crm/index.html`, following the existing `renderTeam` / `isAdmin()` patterns.
- [ ] **Step 4: Run the test.** Expected: PASS.
- [ ] **Step 5: Commit** with message `feat(audit): admin-only Audits view in CRM`.

### Task 10: End-to-end check with a real clinic and go-live

**Files:**
- Modify: `index.html` and `audit/index.html` (set `data-audit-api` to the deployed function URL)
- Create: project doc `claude/GOOGLE-AUDIT-STATE-2026-12.md` (what's live, secrets set, limits, how to switch to automatic sending later)

- [ ] **Step 1: Confirm the prerequisites are done**, then set the secrets.
- [ ] **Step 2: Run a real audit** on `/audit/` (deployed to a preview branch or locally pointing at the live function) for **Clinique Dentaire La Cité**, using H's own email as the requester. Expected: the right clinic is offered, the teaser lines look sensible, the draft appears in /crm → Audits within 2 minutes with `ranking_status ok`, and the lead is created or updated with `source 'audit'`.
- [ ] **Step 3: H reads the draft** (FR), adds a personal line, and sends. Expected: an email from audit@sss.marketing in H's inbox, with sections in the fixed order, no scores, the booking button working, the lead `stage 'contacted'`, and one `crm_log` row.
- [ ] **Step 4: Repeat in EN** with an Ontario clinic, and with a clinic that has no website. Expected: website lines say "not checked."
- [ ] **Step 5: H approves going live.** Push to `main` (GitHub Pages deploys), check `https://sss.marketing/#audit` and `/audit/` on a phone, and write the state doc to the project.
- [ ] **Step 6: Commit** with message `feat(audit): go live`.
