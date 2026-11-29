"""Check the least-privilege database roles from migration 20261128000000 (Sprint 7, #59).

Connect as each restricted role and try what it should be able to do, and what
it must not be able to do. Every probe runs inside its own transaction with
``force_rollback=True``, so it is rolled back even when it succeeds and nothing
is stored, even on a live database. (Do not use a plain ``conn.transaction()``
here: on an idle connection Psycopg 3 makes that a top-level transaction and
COMMITS it when the block ends normally.)

    API_DATABASE_URL=...    connection string for emberwatch_api
    INGEST_DATABASE_URL=... connection string for emberwatch_ingest (optional)
    python scripts/check_least_privilege.py

Connection strings are read from the environment and never printed. Exit code 0
means every check behaved as expected; 1 means a check failed or a database
could not be reached.
"""

import os
import sys

import psycopg
from psycopg import errors

PASS, FAIL = "PASS", "FAIL"

# (description, sql, params). The API role must be able to do all of these ...
API_ALLOWED = [
    ("read detections", "select count(*) from public.detections", ()),
    ("read areas", "select count(*) from public.areas", ()),
    ("read environmental observations", "select count(*) from public.environmental_observations", ()),
    ("read fire reports", "select count(*) from public.fire_reports", ()),
    ("read the audit trail", "select count(*) from public.fire_report_audit", ()),
]

#and must be refused all of these (permission denied or a row-level-security refusal).
API_DENIED = [
    ("insert a detection", "insert into public.detections (latitude, longitude, detected_at, confidence, confidence_class) "
     "values (50, -100, now(), 50, 'nominal')", ()),
    ("update a detection", "update public.detections set confidence = 100", ()),
    ("delete a detection", "delete from public.detections", ()),
    ("change a monitored area", "update public.areas set name = name || 'x'", ()),
    ("insert a verified report directly",
     "insert into public.fire_reports (latitude, longitude, location_source, observed_type, observed_at, client_key, review_status) "
     "values (50, -100, 'map', 'smoke', now(), 'check', 'verified')", ()),
    ("edit a report's description", "update public.fire_reports set description = 'edited'", ()),
    ("delete a report", "delete from public.fire_reports", ()),
    ("edit an audit row", "update public.fire_report_audit set staff_id = 'someone-else'", ()),
    ("delete an audit row", "delete from public.fire_report_audit", ()),
    ("create a table", "create table public.should_not_exist (id int)", ()),
]

INGEST_ALLOWED = [
    ("read detections", "select count(*) from public.detections", ()),
    ("insert a detection", "insert into public.detections (latitude, longitude, detected_at, confidence, confidence_class) "
     "values (50, -100, now(), 50, 'nominal')", ()),
    ("insert a monitored area", "insert into public.areas (name, latitude, longitude) values ('check-least-privilege', 50, -100)", ()),
]

INGEST_DENIED = [
    ("read fire reports", "select count(*) from public.fire_reports", ()),
    ("read the audit trail", "select count(*) from public.fire_report_audit", ()),
    ("delete a detection", "delete from public.detections", ()),
    ("update a detection", "update public.detections set confidence = 100", ()),
    ("delete an area", "delete from public.areas", ()),
]


def _run(conn, description, sql, params, should_succeed):
    """Run one statement, always rolled back. Returns (status, detail)."""
    try:
        with conn.transaction(force_rollback=True):
            conn.execute(sql, params)
    except errors.InsufficientPrivilege:
        return (FAIL, "refused, but it should be allowed") if should_succeed else (PASS, "refused")
    except psycopg.Error as error:
        # Some other database error: the privilege check could not be shown either way.
        return FAIL, f"unexpected {type(error).__name__}"
    return (PASS, "allowed") if should_succeed else (FAIL, "was allowed but must be refused")


def check_role(label, url, allowed, denied, extra=None):
    results = []
    with psycopg.connect(url, connect_timeout=10) as conn:
        for description, sql, params in allowed:
            results.append((label, f"can {description}", *_run(conn, description, sql, params, True)))
        if extra:
            results.extend((label, *row) for row in extra(conn))
        for description, sql, params in denied:
            results.append((label, f"cannot {description}", *_run(conn, description, sql, params, False)))
        conn.rollback()  # belt and braces: every probe above already rolled back
    return results


def api_report_flow(conn):
    """The whole report life cycle the API performs, in one transaction that is always rolled back."""
    name = "can create, review and audit a report"
    try:
        with conn.transaction(force_rollback=True):
            report_id = conn.execute(
                "insert into public.fire_reports (latitude, longitude, location_source, observed_type, "
                "observed_at, description, client_key) values (50, -100, 'map', 'smoke', now(), 'check', 'check') "
                "returning id"
            ).fetchone()[0]
            status = conn.execute("select review_status from public.fire_reports where id=%s for update", (report_id,)).fetchone()[0]
            if status != "unverified":
                raise RuntimeError("new report was not unverified")
            conn.execute("update public.fire_reports set review_status='verified' where id=%s", (report_id,))
            conn.execute("update public.fire_reports set review_status='out', ended_at=now() where id=%s", (report_id,))
            conn.execute("insert into public.fire_report_audit(report_id,old_status,new_status,staff_id) values (%s,'unverified','verified','check')", (report_id,))
            conn.execute("select old_status from public.fire_report_audit where report_id=%s", (report_id,)).fetchall()
    except Exception as error:  # noqa: BLE001 - report any failure as a failed check
        return [(name, FAIL, f"unexpected {type(error).__name__}")]
    return [(name, PASS, "allowed")]


def main():
    api_url = os.environ.get("API_DATABASE_URL", "").strip()
    ingest_url = os.environ.get("INGEST_DATABASE_URL", "").strip()
    if not api_url and not ingest_url:
        print("Set API_DATABASE_URL (and optionally INGEST_DATABASE_URL).", file=sys.stderr)
        return 1

    results = []
    try:
        if api_url:
            results += check_role("emberwatch_api", api_url, API_ALLOWED, API_DENIED, api_report_flow)
        if ingest_url:
            results += check_role("emberwatch_ingest", ingest_url, INGEST_ALLOWED, INGEST_DENIED)
    except psycopg.Error as error:
        # Never print the error text: it can include the host or user name.
        print(f"Could not connect or run the checks ({type(error).__name__}).", file=sys.stderr)
        return 1

    print("| Role | Check | Result | Detail |")
    print("|---|---|---|---|")
    for row in results:
        print("| " + " | ".join(row) + " |")
    failed = [row for row in results if row[2] == FAIL]
    print(f"\n{len(results) - len(failed)} of {len(results)} checks passed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
