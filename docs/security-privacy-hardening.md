# Security and privacy hardening (Sprint 7, #59)

User stories: #13 (public reporting), #4 (reliability), #12 (maintainable modules). This page records what was tested, what was found, what was fixed, how to check each fix by hand, and what is still open. Automated checks are in `backend/tests/test_security_sprint7.py` and run in the **Dependency security** workflow on every pull request.

Related pages: [Sprint 5 moderation and Auth](sprint5-moderation-auth.md), [public reports](reports.md), [deployment](deployment-vercel-render.md), [monitoring and security](monitoring-and-security.md).

## Summary

| # | Finding | Severity | Status |
|---|---|---|---|
| 1 | `POST /api/ash-detective` needs no sign-in, had no limit, and spends the operator's OpenAI key | High | **Fixed:** 10 requests per minute per sender |
| 2 | The API connects to the database as the owner role, which ignores row level security and can edit or delete anything, including the audit trail | High | **Fixed in the repository, one step left for you:** two restricted roles and a check script (see [Least-privilege database access](#least-privilege-database-access)) |
| 3 | The staff-route CI guard only looked under `/api/staff`, so it never covered `PATCH /api/reports/<id>/status` or `GET /api/reports/<id>/audit`, the two most sensitive routes | Medium | **Fixed:** a route inventory test fails when any data-changing route is not classified; every staff route is tested with every kind of bad token |
| 4 | Staff routes had no attempt limit (each bad token was forwarded to Supabase Auth) and refusals were not logged | Medium | **Fixed:** 60 requests per minute per sender; every refusal logs a reason, never the token |
| 5 | No explanation of location use on the report form, and no consent or retention documentation | Medium | **Fixed:** notice on the form and [the section below](#location-consent-and-retention). Automatic deletion is **not** built (see Open items) |
| 6 | A report description containing a NUL character made PostgreSQL fail, so the caller got `503 "could not be saved"` instead of `400` | Low | **Fixed:** control characters and bidirectional overrides are removed before storing |
| 7 | A metrics token with a non-ASCII character raised `TypeError`, so the route answered `500` (revealing it exists) instead of `404` | Low | **Fixed** |
| 8 | API responses had no `nosniff` or content security headers, and staff responses (precise coordinates, report text) could be cached | Low | **Fixed** for the API. Site headers added in `frontend/vercel.json` |
| 9 | Only the report route limited request size, and only through `Content-Length`, so a chunked upload skipped it | Low | **Fixed:** the whole API refuses bodies over 256 KB before reading them |

Open items (not fixed, with reasons) are at the end.

## What was tested and found to be sound

No change was needed for these. Each is covered by a test or by reading the code named.

- **HTML and script escaping.** The pages never use `dangerouslySetInnerHTML` or `innerHTML`. Report text is shown through React, which escapes it. The only HTML built from strings is the two Leaflet map icons in `DetectionLayer.jsx`, and they contain only fixed text and a count. Tests: `StaffModeration.test.jsx` shows a description and a staff id full of markup as visible text with no element created. Descriptions are stored and returned as plain text, so a payload comes back unchanged; the API answers with `application/json`, `nosniff` and `Content-Security-Policy: default-src 'none'`, so a browser will not render it.
- **Staff authentication fails closed.** Missing configuration, no token, malformed header, expired token, valid user who is not on the allowlist, Supabase outage and an unexpected Supabase reply all give `403` and never reach the database (tests for all three staff routes).
- **Forged headers do nothing.** `X-User-Role`, `X-Staff` and similar are never read.
- **Public endpoints cannot change a status.** `PUT`, `PATCH` and `DELETE` from anonymous callers are refused; a report sent with `review_status`, `id`, `client_key` and other extra fields stores only the six form fields; the status of a new report is always `unverified`.
- **Public privacy.** Public report lists round coordinates to two decimals (about 1 km) and hide the description of unverified reports.
- **Audit trail.** A status change and its audit row are written in one transaction with the report row locked. The row records the verified Supabase user id. A refused change (409) writes nothing. Nothing in the API updates or deletes audit rows.
- **Secrets.** No credentials are committed (a test scans the tree and CI runs gitleaks). `.env` is ignored. No `VITE_` variable holds a secret. The service-role key and the staff allowlist appear nowhere in the frontend. Staff tokens live in component memory only.
- **CORS** allows only the configured origins. `app.run(debug=True)` is only reached by `python app.py` on the local machine; Docker and Render use gunicorn.

## What changed

| File | Change |
|---|---|
| `backend/services/rate_limiter.py` (new) | In-memory sliding-window limiter, memory-bounded |
| `backend/config.py`, `backend/.env.example`, deployment doc | `ASH_RATE_LIMIT_PER_MINUTE` (default 10), `STAFF_RATE_LIMIT_PER_MINUTE` (default 60) |
| `backend/app.py` | Ask Ash limit, 256 KB body cap, security headers, `no-store` on staff responses, metrics token compared as bytes |
| `backend/report_moderation.py` | Staff request limit, a logged reason for each refusal |
| `backend/services/report_validation.py` | Control characters removed from descriptions |
| `supabase/migrations/20261128000000_least_privilege_roles.sql` (new) | Restricted roles, grants and policies |
| `scripts/check_least_privilege.py` (new) | Proves what each restricted role can and cannot do |
| `frontend/src/components/ReportFire.jsx` | Location notice |
| `frontend/vercel.json` (new) | `nosniff`, `X-Frame-Options: DENY`, referrer policy, `Permissions-Policy` (location for this site only) |
| `.github/workflows/security.yml`, `tests.yml` | New tests run in CI; the limiter is in the coverage report |

## Least-privilege database access

**Why.** The API and the scheduled data loaders both used the project's `postgres` owner role. That role bypasses row level security, so the existing RLS (which only blocks the public Supabase REST keys) did not limit the code at all. A leaked `DATABASE_URL`, or a bug in one route, could change detections or rewrite the audit trail.

**What the migration does.** It creates two roles with no login. Applying it changes nothing until you give a role a password and switch a connection string.

| Role | Used by | Can | Cannot |
|---|---|---|---|
| `emberwatch_api` | Flask on Render | Read detections, areas, observations, reports and audit rows. Insert reports with only the form columns (status is always `unverified`; a policy also refuses anything else). Change only `review_status` and `ended_at` on a report. Append audit rows. | Change or delete detections or areas, delete reports, edit a report's text, update or delete audit rows, create tables |
| `emberwatch_ingest` | GitHub Actions loaders | Insert detections and observations, insert and update monitored areas | Read fire reports or the audit table, delete anything |

It also removes the default table privileges from Supabase's `anon` and `authenticated` roles (RLS already blocked them; this is a second lock). Nothing in the frontend uses the Supabase data API; it only uses Supabase Auth.

**Rollout (do staging first if you have one).**

1. Run `supabase/migrations/20261128000000_least_privilege_roles.sql` in the Supabase SQL editor. It can be run twice safely.
2. Set a strong password for each role (generate with `python -c "import secrets; print(secrets.token_urlsafe(32))"`; do not paste it anywhere that is saved):
   ```sql
   alter role emberwatch_api    login password '<generated>';
   alter role emberwatch_ingest login password '<generated>';
   ```
3. Build the two connection strings from the session pooler string you already use, replacing the user and password. On the pooler the user name is `<role>.<project-ref>`, for example `emberwatch_api.<project-ref>`. Check the exact form in Supabase, Connect.
4. Verify from your computer before changing anything in production:
   ```bash
   API_DATABASE_URL='...' INGEST_DATABASE_URL='...' python scripts/check_least_privilege.py
   ```
   Every row must say PASS. Each check runs in its own transaction that is **always rolled back, even when the check succeeds**, so nothing is stored and it is safe to repeat. The script never prints a connection string and exits `1` if any check fails. Two notes:
   - Use only the restricted-role strings here. If you accidentally use the owner string, the "cannot ..." rows report FAIL (the owner can do them), but nothing is changed, because those probes are rolled back too.
   - Identity counters are not rolled back, so a later real detection, area or report id can skip a few numbers. That is harmless.
5. In Render, set `DATABASE_URL` to the `emberwatch_api` string and redeploy. Then run `python scripts/smoke_check.py <backend url>`, send a test report, and approve it in Staff moderation.
6. In GitHub, set the `DATABASE_URL` repository secret to the `emberwatch_ingest` string, then run the **detections** and **weather** refresh workflows by hand (Actions, Run workflow).
7. Keep the owner connection string for yourself only: migrations and `scripts/check_migrations.py` still need it.

**Rollback.** Put the owner connection string back into Render and the GitHub secret. To remove the roles: `drop owned by emberwatch_api; drop role emberwatch_api;` (same for `emberwatch_ingest`).

**How this was checked.** On a local PostgreSQL 16 with the same tables and row level security, `check_least_privilege.py` passed 24 of 24 checks, the migration ran twice without error, and the real moderation routes (staff list, status changes including the `out` and reopen path, audit history) worked while connected as `emberwatch_api`. Two things were **not** exercised, because that machine had no PostGIS: the report insert and duplicate-link queries, and the risk and detection queries. Tests guarantee the granted insert columns match `INSERT_SQL` and the audit insert, but run steps 4 and 5 against the real project before relying on it, and watch the first test report closely.

## Rate limiting

| Route | Limit | Where |
|---|---|---|
| `POST /api/reports` | 5 per sender per 10 minutes (already in place) | database, shared by all workers |
| `POST /api/ash-detective` | 10 per sender per minute | memory, per worker |
| Staff routes | 60 per sender per minute | memory, per worker |

The sender is the address from `services/client_ip.py`, so `TRUSTED_PROXY_COUNT=1` is required on Render; with `0` everyone shares the proxy's address and one limit. Because the in-memory counts are per worker (the Dockerfile runs 2) the real ceiling is up to twice the number, and a restart clears them. That is enough for accidental loops and casual abuse. It does not stop a determined attacker with many addresses; for that use limits at the edge (Render or a CDN).

## Location, consent and retention

This describes what the code does today. It is a technical description, not legal advice: if EmberWatch is ever used beyond the course, have someone check the privacy law that applies (in Canada, PIPEDA).

**What a report collects**

| Data | Where it comes from | Stored as | Who can see it |
|---|---|---|---|
| Fire location | The device location (if the person presses **Use my current location** and allows it) or a point tapped on the map | Latitude and longitude exactly as sent, with `location_source` of `gps` or `map` | Staff: exact. Public: rounded to two decimals (about 1 km) |
| What was seen, and when | The form | `observed_type`, `observed_at` | Public once not rejected or out |
| Description (optional, up to 500 characters) | The form | Text; control characters removed | Staff: always. Public: only after staff move it past `unverified` |
| Network address | The request | **Not stored.** Only a salted SHA-256 hash (`client_key`), used for the report limit | Database access only |
| Staff user id | Supabase Auth, on each status change | `fire_report_audit.staff_id` | Staff only |
| Server logs | Render and gunicorn log each request with the sender address and path | Kept by Render for as long as the plan keeps logs; not controlled by this code | Operators |

**Consent**

- The browser's permission prompt is the consent step. The page does not read the location until the button is pressed (a test checks this), and it never watches it afterwards: one reading, kept in the form until the report is sent or the form is closed.
- Next to the button, the form says what happens to a shared location: it is sent with the report, staff see it, the public map rounds it, it is not tracked, and tapping the map is an alternative. Refusing permission still lets the person report by tapping the map.
- `frontend/vercel.json` allows the location feature for this site only (`geolocation=(self)`).
- The form does not ask for a name, email or phone number. A person can still type one into the description. Staff are the only readers before review, and review should reject or avoid publishing a description that contains personal details.
- A GPS point can be the reporter's own position rather than the fire's. It is stored as sent so staff can judge the report, and the public sees it rounded.

**Retention.** Today **nothing is deleted automatically.** Reports, audit rows and `client_key` hashes stay until someone removes them. The numbers below are a proposal for the team to confirm, with SQL for the owner role (the API role cannot do any of this). No scheduled job exists yet.

| Data | Proposed keeping time | Why |
|---|---|---|
| `client_key` | 7 days | The report limit looks back 10 minutes, so older hashes serve no purpose |
| Reports still `unverified` or `rejected` | 90 days | Never published, so no reason to keep them |
| Reviewed reports (`verified` to `out`) | Keep, as the public history | Already shown rounded; deleting a report also deletes its audit rows |

```sql
-- Run as the owner role (Supabase SQL editor).
update public.fire_reports set client_key = 'expired'
 where created_at < now() - interval '7 days' and client_key <> 'expired';

delete from public.fire_reports
 where review_status in ('unverified', 'rejected') and created_at < now() - interval '90 days';
```

To remove one person's report on request, delete that row by `id` as the owner role. The audit rows for it go with it (`on delete cascade`).

## Manual verification

Use the deployed backend, or `python app.py` locally. `API` is the backend address.

| # | Check | Expected |
|---|---|---|
| 1 | `for i in $(seq 1 12); do curl -s -o /dev/null -w "%{http_code}\n" -X POST $API/api/ash-detective -H 'Content-Type: application/json' -d '{"question":"hi"}'; done` | First 10 are `200` (or `503` if no OpenAI key); then `429`. `curl -si` on the 11th shows `Retry-After` |
| 2 | `curl -s -o /dev/null -w "%{http_code}\n" $API/api/staff/reports`, then again with `-H 'Authorization: Bearer nonsense'` | `403` both times |
| 3 | Sign in to Staff moderation as a Supabase user who is **not** in `REPORTS_STAFF_USER_IDS` | The page shows "Staff reports unavailable (403)" and no reports; the Render log has `Staff authorization denied (user not on the staff allowlist)` and no token |
| 4 | Sign in as an allowlisted user and change a report status, then **View audit history** | Status changes; the audit shows old status, new status and your Supabase user id |
| 5 | `curl -s -o /dev/null -w "%{http_code}\n" -X PATCH $API/api/reports/1/status -H 'Content-Type: application/json' -d '{"status":"verified"}'` and the same with `-X DELETE $API/api/reports/1/status` | `403`, then `405` |
| 6 | Send 61 requests to `/api/staff/reports` within a minute | The 61st is `429` |
| 7 | `curl -sI $API/api/health` and `curl -sI -H 'Authorization: Bearer x' $API/api/staff/reports` | `X-Content-Type-Options: nosniff` and a `Content-Security-Policy` header; the second also `Cache-Control: no-store` |
| 8 | `head -c 300000 /dev/zero \| curl -s -o /dev/null -w "%{http_code}\n" -X POST $API/api/risk-score -H 'Content-Type: application/json' --data-binary @-` | `413` |
| 9 | Submit a report whose description is `<img src=x onerror=alert(1)>`, then open it in Staff moderation | The text is shown literally; no alert; no image element in the page |
| 10 | Submit a report whose description contains a pasted control character, or send `"description":"a\u0000b"` with curl | `201` (not `503`), description stored as `ab` |
| 11 | Open **Report a fire**; look at the Network tab before pressing anything | The notice about location is visible; no request to `/api/reports` and no location prompt yet |
| 12 | Press **Use my current location**, then deny the prompt | The form asks you to tap the map and still works |
| 13 | `API_DATABASE_URL=... python scripts/check_least_privilege.py` | Every row PASS |
| 14 | After deploying, open the site and check Response Headers on the page | `X-Frame-Options: DENY`, `Permissions-Policy: geolocation=(self)...` |
| 15 | Automatic: `cd backend && python -m pytest -q tests/test_security_sprint7.py`, `cd frontend && npx vitest run src/components/StaffModeration.test.jsx src/components/ReportFire.test.jsx src/securityHeaders.test.js` | All pass |

The counts in checks 1 and 6 are per worker. With two gunicorn workers, the limit can take up to twice as many requests to reach, so keep sending until about double the number.

## Open items and known limitations

- **Retention is not enforced.** The policy above needs a team decision and a scheduled job (a GitHub Action using the owner connection string would work, or `pg_cron` in Supabase).
- **Expensive public reads are not limited.** `GET /api/risk-areas` runs a spatial query for every monitored area on each call, and the history routes can return large results. Add a platform-level limit or a short cache before opening the site to heavy traffic.
- **Ask Ash prompt injection.** The model only receives bounded, validated map data and can use no tools, so the worst outcome is a misleading answer and wasted tokens, and the new limit caps the spending. One gap remains: browser-supplied history can include turns labelled `assistant`, which the model may treat as its own earlier words. A stricter design sends history as quoted user data.
- **No Content-Security-Policy for the site.** The map needs inline styles, OpenStreetMap tile hosts, the Render API and Supabase Auth. Try a `Content-Security-Policy-Report-Only` header first so it cannot break the map. The API itself already sends a strict one.
- **Rate limits are per worker and per address** (see Rate limiting).
- **Dependencies are not pinned** and `pytest` is installed in the production image. `pip-audit` and `npm audit` run in CI, but unpinned versions make a result harder to reproduce. Pin `backend/requirements.txt` and move test tools to a separate file.
- **The audit trail records who and what, not why or from where.** It stores the staff user id and the two statuses with a time. It does not record reads of staff data, the sender address, or a reason. It cannot be edited through the API role, but the owner role can still edit it.
- **The `client_key` hash is `SHA-256(salt:ip)`.** With a secret salt of at least 32 characters that is adequate; an HMAC is the textbook form. Changing it now would reset every sender's limit window, so it was left.
- **Production is behind `main`.** The deployment doc records that Render was still running an old commit on 2026-11-26. None of these fixes protect the live site until that is resolved and a new deploy succeeds.
