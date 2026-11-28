"""Tests for scripts/check_least_privilege.py (Sprint 7, #59).

The script probes a database as a restricted role, including statements that
must be REFUSED (delete a detection, edit an audit row). If a probe were ever
committed, a successful "insert" would leave test rows behind and, worse, a
role that was wrongly allowed to delete would really delete production data.
Psycopg 3 commits a plain ``conn.transaction()`` block on an idle connection,
so every probe must use ``force_rollback=True``.

The first group needs no database. The second group needs ``TEST_DATABASE_URL``
(the PostGIS integration workflow provides it) and is skipped otherwise.
"""
import os
import re
import sys
from contextlib import contextmanager

import psycopg
import pytest
from psycopg import errors

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import check_least_privilege as clp  # noqa: E402

ALL_PROBES = clp.API_ALLOWED + clp.API_DENIED + clp.INGEST_ALLOWED + clp.INGEST_DENIED


class _Result:
    def fetchone(self):
        return ("unverified",)

    def fetchall(self):
        return []


class FakeConn:
    """Records how transactions are opened; optionally refuses matching SQL."""

    def __init__(self, refuse=None):
        self.transactions = []
        self.statements = []
        self.refuse = refuse

    @contextmanager
    def transaction(self, **kwargs):
        self.transactions.append(kwargs)
        yield

    def execute(self, sql, params=()):
        self.statements.append(sql)
        if self.refuse and self.refuse in sql:
            raise errors.InsufficientPrivilege("permission denied")
        return _Result()



# No database needed
@pytest.mark.parametrize("description,sql,params", ALL_PROBES, ids=[p[0] for p in ALL_PROBES])
def test_every_probe_runs_in_a_transaction_that_is_always_rolled_back(description, sql, params):
    conn = FakeConn()
    clp._run(conn, description, sql, params, should_succeed=True)
    assert conn.transactions == [{"force_rollback": True}]


def test_refused_probes_are_rolled_back_too():
    conn = FakeConn(refuse="delete")
    status, _ = clp._run(conn, "delete", "delete from public.detections", (), should_succeed=False)
    assert status == clp.PASS and conn.transactions == [{"force_rollback": True}]


def test_a_probe_that_succeeds_but_must_be_refused_fails_the_check():
    status, detail = clp._run(FakeConn(), "delete", "delete from public.detections", (), should_succeed=False)
    assert status == clp.FAIL and "must be refused" in detail


def test_the_report_life_cycle_check_is_rolled_back():
    conn = FakeConn()
    rows = clp.api_report_flow(conn)
    assert rows == [("can create, review and audit a report", clp.PASS, "allowed")]
    assert conn.transactions == [{"force_rollback": True}]
    assert len(conn.statements) >= 5  # it really ran the whole flow


def test_the_script_never_opens_a_plain_committing_transaction():
    with open(os.path.join(ROOT, "scripts", "check_least_privilege.py"), encoding="utf-8") as handle:
        code = re.sub(r"#[^\n]*", "", handle.read())
    code = re.sub(r'""".*?"""', "", code, flags=re.S)
    assert not re.search(r"\.transaction\(\s*\)", code)
    assert not re.search(r"\.commit\(", code)



# Real database (skipped without TEST_DATABASE_URL)
@pytest.fixture
def scratch_table():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is required for the real-database check")
    with psycopg.connect(url) as conn:
        conn.execute("drop table if exists public.lp_probe_check")
        conn.execute("create table public.lp_probe_check (id int primary key)")
        conn.execute("insert into public.lp_probe_check values (100)")
    yield url
    with psycopg.connect(url) as conn:
        conn.execute("drop table if exists public.lp_probe_check")


def _ids(url):
    with psycopg.connect(url) as conn:
        return [row[0] for row in conn.execute("select id from public.lp_probe_check order by id").fetchall()]


def test_successful_insert_probes_leave_no_rows_behind(scratch_table):
    insert = ("insert a row", "insert into public.lp_probe_check values (1)", ())
    # Twice: when probes were committed, the second run failed on the duplicate key.
    for _ in range(2):
        results = clp.check_role("scratch", scratch_table, [insert], [])
        assert [row[2] for row in results] == [clp.PASS]
    assert _ids(scratch_table) == [100]


def test_a_probe_that_was_wrongly_allowed_does_not_change_the_data(scratch_table):
    """The owner may do anything, so these 'must be refused' probes succeed and
    the check reports FAIL, but the rows must still be there afterwards."""
    denied = [
        ("delete the seed row", "delete from public.lp_probe_check", ()),
        ("rewrite the seed row", "update public.lp_probe_check set id = 7", ()),
        ("add a row", "insert into public.lp_probe_check values (2)", ()),
    ]
    results = clp.check_role("scratch", scratch_table, [], denied)
    assert [row[2] for row in results] == [clp.FAIL] * 3
    assert _ids(scratch_table) == [100]


def test_a_failed_probe_does_not_poison_the_probes_after_it(scratch_table):
    probes = [
        ("insert a duplicate", "insert into public.lp_probe_check values (100)", ()),  # unique violation
        ("insert a row", "insert into public.lp_probe_check values (1)", ()),
    ]
    results = clp.check_role("scratch", scratch_table, probes, [])
    assert [row[2] for row in results] == [clp.FAIL, clp.PASS]
    assert _ids(scratch_table) == [100]
