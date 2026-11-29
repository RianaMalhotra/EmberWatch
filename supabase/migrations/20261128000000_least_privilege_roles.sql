-- Sprint 7 (#59): least-privilege database roles.
--
-- Until now the Flask API (Render) and the scheduled data loaders (GitHub
-- Actions) both connected as the project's `postgres` owner role. That role
-- ignores row level security and can change or delete anything, so one leaked
-- DATABASE_URL, or one SQL mistake in a route, could rewrite every table
-- including the moderation audit trail.
--
-- This migration creates two roles that can do only what each program does:
--
--   emberwatch_api     Flask API.   Reads the data tables. Creates reports
--                      (always 'unverified'), changes only a report's
--                      review_status / ended_at, and appends to the audit table.
--                      It cannot update or delete audit rows, change a
--                      detection or an area, or delete a report.
--   emberwatch_ingest  Data loaders. Inserts detections and environmental
--                      observations, and upserts monitored areas. It cannot
--                      read or touch fire reports or the audit table.
--
-- The roles are created WITHOUT a login or password (a password must never be
-- committed). Give each one a password in the Supabase SQL editor, then switch
-- DATABASE_URL over. The exact steps, including how to roll back, are in
-- docs/security-privacy-hardening.md.
--
-- Row level security is on for every table and no earlier policy named these
-- roles, so each role needs explicit policies below. The `postgres` owner role
-- and `service_role` are unaffected by this migration.

do $$
begin
    if not exists (select 1 from pg_roles where rolname = 'emberwatch_api') then
        create role emberwatch_api nologin;
    end if;
    if not exists (select 1 from pg_roles where rolname = 'emberwatch_ingest') then
        create role emberwatch_ingest nologin;
    end if;
end
$$;

-- Defence in depth: the public Supabase REST API (anon / authenticated keys) is
-- not used for data. RLS with no policy already blocks it; this also removes the
-- table privileges Supabase grants by default.
revoke all on table
    public.detections, public.areas, public.environmental_observations,
    public.risk_assessments, public.fire_reports, public.fire_report_audit
from anon, authenticated;

-- Start both roles from nothing, so re-running this file is safe.
revoke all on table
    public.detections, public.areas, public.environmental_observations,
    public.risk_assessments, public.fire_reports, public.fire_report_audit
from emberwatch_api, emberwatch_ingest;

grant usage on schema public, extensions to emberwatch_api, emberwatch_ingest;


-- emberwatch_api (Flask)
grant select on public.detections, public.areas, public.environmental_observations
    to emberwatch_api;

-- New reports: only the columns the form supplies. review_status is not in the
-- list, so it always takes its default 'unverified' (and the policy below
-- would refuse anything else). It cannot choose its own id or created_at.
grant select on public.fire_reports to emberwatch_api;
grant insert (latitude, longitude, location_source, observed_type, observed_at,
              description, client_key, linked_report_id, linked_detection_id)
    on public.fire_reports to emberwatch_api;
-- Moderation: the only two columns a status change writes.
grant update (review_status, ended_at) on public.fire_reports to emberwatch_api;

-- Audit trail: append and read only. No update, no delete.
grant select on public.fire_report_audit to emberwatch_api;
grant insert (report_id, old_status, new_status, staff_id)
    on public.fire_report_audit to emberwatch_api;

drop policy if exists api_read_detections on public.detections;
create policy api_read_detections on public.detections
    for select to emberwatch_api using (true);

drop policy if exists api_read_areas on public.areas;
create policy api_read_areas on public.areas
    for select to emberwatch_api using (true);

drop policy if exists api_read_environmental_observations on public.environmental_observations;
create policy api_read_environmental_observations on public.environmental_observations
    for select to emberwatch_api using (true);

drop policy if exists api_read_fire_reports on public.fire_reports;
create policy api_read_fire_reports on public.fire_reports
    for select to emberwatch_api using (true);

drop policy if exists api_create_fire_reports on public.fire_reports;
create policy api_create_fire_reports on public.fire_reports
    for insert to emberwatch_api with check (review_status = 'unverified');

drop policy if exists api_moderate_fire_reports on public.fire_reports;
create policy api_moderate_fire_reports on public.fire_reports
    for update to emberwatch_api using (true) with check (true);

drop policy if exists api_read_fire_report_audit on public.fire_report_audit;
create policy api_read_fire_report_audit on public.fire_report_audit
    for select to emberwatch_api using (true);

drop policy if exists api_append_fire_report_audit on public.fire_report_audit;
create policy api_append_fire_report_audit on public.fire_report_audit
    for insert to emberwatch_api with check (true);


-- emberwatch_ingest (GitHub Actions data loaders)
grant select, insert on public.detections to emberwatch_ingest;
grant select, insert, update on public.areas to emberwatch_ingest;
grant select, insert on public.environmental_observations to emberwatch_ingest;

drop policy if exists ingest_read_detections on public.detections;
create policy ingest_read_detections on public.detections
    for select to emberwatch_ingest using (true);
drop policy if exists ingest_insert_detections on public.detections;
create policy ingest_insert_detections on public.detections
    for insert to emberwatch_ingest with check (true);

drop policy if exists ingest_read_areas on public.areas;
create policy ingest_read_areas on public.areas
    for select to emberwatch_ingest using (true);
drop policy if exists ingest_insert_areas on public.areas;
create policy ingest_insert_areas on public.areas
    for insert to emberwatch_ingest with check (true);
drop policy if exists ingest_update_areas on public.areas;
create policy ingest_update_areas on public.areas
    for update to emberwatch_ingest using (true) with check (true);

drop policy if exists ingest_read_environmental_observations on public.environmental_observations;
create policy ingest_read_environmental_observations on public.environmental_observations
    for select to emberwatch_ingest using (true);
drop policy if exists ingest_insert_environmental_observations on public.environmental_observations;
create policy ingest_insert_environmental_observations on public.environmental_observations
    for insert to emberwatch_ingest with check (true);
