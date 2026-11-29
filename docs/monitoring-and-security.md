# Security, monitoring and Ask Ash

The security workflow runs on pull requests to main and audits Python packages,
production npm dependencies and secrets, and runs the staff authorization and
Sprint 7 security tests (`backend/tests/test_staff_authorization_guard.py` and
`test_security_sprint7.py`). Findings, fixes, manual checks and open items for #59
are in [security-privacy-hardening.md](security-privacy-hardening.md).

The scheduled refresh watchdog checks for a successful FIRMS refresh workflow
within seven hours. A failing watchdog job can generate GitHub Actions failure
notifications for maintainers who have enabled them. It monitors successful
workflow completion, not the number of fires detected. NASA FIRMS upstream errors
already fail the refresh workflow and appear in its logs.

GET /api/health/freshness reports latest_detection_at and latest_insert_at
separately, with a stale-ingestion flag. An absence of new detections is not
proof of a failed refresh, so interpret this flag alongside the watchdog.

Ask Ash remembers the last named or selected area within the mounted browser
component to resolve follow-up questions. New chat clears the context; the
emberwatch:logout browser event also clears it when the authentication UI
dispatches that event. The assistant must never treat conversation history as
verified fire data. No conversation history is stored server-side.

PRA6: risk scoring, malformed detection and freshness behavior have regression
tests in backend/tests. PRA4 usability testing remains assigned to the other
team member; this work does not substitute for observations from two real users.

## Authorization regression scope (main branch)

The security CI lists every registered Flask route and fails when a route that
accepts writes is not classified as public or staff-only. For all three staff
routes (`GET /api/staff/reports`, `PATCH /api/reports/<id>/status`,
`GET /api/reports/<id>/audit`) it checks: no token, malformed header, forged role
headers, an expired token, a valid user who is not on the allowlist, a Supabase
outage and an unexpected Supabase reply (all refused with 403 and no database
access), plus the allowlisted user (allowed). It also covers public attempts to
change a report status, request size, rate limits, response headers, secrets in
the repository, and the audit trail. These run on pushes and pull requests to
main. They use a fake Supabase and database, so they do not replace the live
checks in the Sprint 5 manual verification.
