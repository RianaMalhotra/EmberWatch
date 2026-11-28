"""Sprint 7 (#59): security and privacy regression tests.

No database or network is needed. Each section matches an acceptance criterion
of #59 and the findings in docs/security-privacy-hardening.md:

1. Route inventory: every route that can change data is known and classified.
2. Staff authorization: no token, forged headers, expired, ordinary user,
   Supabase outage, and the allowlisted user, on every staff route.
3. Public endpoints cannot change a report's status.
4. Input validation and escaping.
5. Rate limiting (Ask Ash and staff routes).
6. Response headers and caching.
7. Secrets handling.
8. Audit trail, and the least-privilege migration.
"""
import io
import json
import os
import re
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from unittest.mock import patch

import pytest

import app as api
import report_moderation as rm
from services.rate_limiter import SlidingWindowLimiter
from services.report_store import INSERT_SQL
from services.report_validation import validate_report

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

STAFF_UUID = "11111111-1111-1111-1111-111111111111"
ORDINARY_UUID = "22222222-2222-2222-2222-222222222222"


@pytest.fixture
def client():
    api.app.config["TESTING"] = True
    return api.app.test_client()


@pytest.fixture
def staff_env(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://project.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "public-anon-key")
    monkeypatch.setenv("REPORTS_STAFF_USER_IDS", STAFF_UUID)


class _SupabaseUser:
    def __init__(self, user):
        self.user = user

    def __enter__(self):
        return io.BytesIO(json.dumps(self.user).encode())

    def __exit__(self, *args):
        return False


def supabase_says(user=None, error=None):
    """Patch the call to Supabase Auth: it returns ``user`` or raises ``error``."""
    if error is not None:
        return patch("report_moderation.urlopen", side_effect=error)
    return patch("report_moderation.urlopen", return_value=_SupabaseUser(user))


class _FakeConn:
    def __init__(self, rows=(), one=None):
        self.rows, self.one, self.queries = rows, one, []

    def execute(self, sql, params=()):
        self.queries.append((sql, params))
        return self

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.one


@contextmanager
def _db(conn):
    yield conn


def use_db(conn):
    """Make both the app and the moderation blueprint use ``conn``."""
    return patch.multiple("report_moderation", get_connection=lambda: _db(conn))


# 1. Route inventory
# Routes that accept a body from anyone. Adding a route that changes data means
# adding it here on purpose, after asking what an anonymous caller could do with it.
PUBLIC_WRITE_ROUTES = {
    ("POST", "/api/reports"),
    ("POST", "/api/risk-score"),
    ("POST", "/api/ash-detective"),
}
# Routes that need an allowlisted staff member.
STAFF_ROUTES = {
    ("GET", "/api/staff/reports"),
    ("PATCH", "/api/reports/<int:report_id>/status"),
    ("GET", "/api/reports/<int:report_id>/audit"),
}


def _routes():
    for rule in api.app.url_map.iter_rules():
        for method in rule.methods - {"HEAD", "OPTIONS"}:
            yield method, rule.rule, rule.endpoint


def test_every_data_changing_route_is_known():
    """The older guard only looked under /api/staff, which missed the two most
    sensitive routes (PATCH .../status and GET .../audit). This lists them all."""
    unknown = [
        (method, path) for method, path, _ in _routes()
        if method != "GET" and (method, path) not in PUBLIC_WRITE_ROUTES | STAFF_ROUTES
    ]
    assert not unknown, f"New route(s) that accept writes need a security review: {unknown}"


def test_staff_routes_match_the_rate_limited_endpoints():
    staff_endpoints = {endpoint for method, path, endpoint in _routes() if (method, path) in STAFF_ROUTES}
    assert staff_endpoints == rm.STAFF_ENDPOINTS


def test_every_report_blueprint_route_is_staff_only_or_a_known_public_read():
    public_reads = {"reports.active_reports"}
    for _, path, endpoint in _routes():
        if endpoint.startswith("reports.") and endpoint not in public_reads:
            assert endpoint in rm.STAFF_ENDPOINTS, f"{path} is not staff-protected"



# 2. Staff authorization on every staff route
def _call(client, method, path, headers=None):
    path = path.replace("<int:report_id>", "1")
    return client.open(path, method=method, headers=headers or {}, json={"status": "verified"})


STAFF_CALLS = sorted(STAFF_ROUTES)


@pytest.mark.parametrize("method,path", STAFF_CALLS)
def test_no_token_is_refused(client, staff_env, method, path):
    with supabase_says(STAFF_UUID) as auth:
        assert _call(client, method, path).status_code == 403
        auth.assert_not_called()  # no token: Supabase is not even asked


@pytest.mark.parametrize("method,path", STAFF_CALLS)
@pytest.mark.parametrize("header", ["Bearer", "Bearer   ", "Basic abc", "abc", "bearer lowercase"])
def test_malformed_authorization_is_refused(client, staff_env, method, path, header):
    with supabase_says(STAFF_UUID):
        assert _call(client, method, path, {"Authorization": header}).status_code == 403


@pytest.mark.parametrize("method,path", STAFF_CALLS)
def test_forged_role_headers_are_ignored(client, staff_env, method, path):
    forged = {"X-User-Role": "staff", "X-Staff": "true", "X-Forwarded-User": "admin", "X-User-Id": STAFF_UUID}
    with supabase_says(STAFF_UUID):
        assert _call(client, method, path, forged).status_code == 403


@pytest.mark.parametrize("method,path", STAFF_CALLS)
def test_expired_or_invalid_token_is_refused(client, staff_env, method, path):
    expired = HTTPError("https://project.supabase.co/auth/v1/user", 401, "Unauthorized", {}, None)
    with supabase_says(error=expired):
        assert _call(client, method, path, {"Authorization": "Bearer expired"}).status_code == 403


@pytest.mark.parametrize("method,path", STAFF_CALLS)
def test_valid_user_who_is_not_staff_is_refused(client, staff_env, method, path):
    with supabase_says({"id": ORDINARY_UUID}):
        assert _call(client, method, path, {"Authorization": "Bearer ordinary-user"}).status_code == 403


@pytest.mark.parametrize("method,path", STAFF_CALLS)
@pytest.mark.parametrize("error", [URLError("down"), TimeoutError(), OSError("reset"), ValueError("bad json")])
def test_supabase_outage_fails_closed(client, staff_env, method, path, error):
    with supabase_says(error=error):
        assert _call(client, method, path, {"Authorization": "Bearer anything"}).status_code == 403


@pytest.mark.parametrize("bad_reply", [None, [], "staff", {"id": 5}, {"id": None}, {}])
def test_unexpected_supabase_reply_is_refused(client, staff_env, bad_reply):
    with supabase_says(bad_reply):
        assert client.get("/api/staff/reports", headers={"Authorization": "Bearer t"}).status_code == 403


def test_denied_requests_never_reach_the_database(client, staff_env):
    conn = _FakeConn()
    with use_db(conn), supabase_says({"id": ORDINARY_UUID}):
        for method, path in STAFF_CALLS:
            _call(client, method, path, {"Authorization": "Bearer ordinary-user"})
    assert conn.queries == []


def test_allowlisted_staff_member_is_let_in(client, staff_env):
    conn = _FakeConn(rows=[])
    with use_db(conn), supabase_says({"id": STAFF_UUID}):
        assert client.get("/api/staff/reports", headers={"Authorization": "Bearer good"}).status_code == 200


def test_staff_denials_are_logged_with_a_reason_but_never_the_token(client, staff_env, caplog):
    secret_token = "super-secret-token-value"
    with caplog.at_level("WARNING"), supabase_says({"id": ORDINARY_UUID}):
        client.get("/api/staff/reports", headers={"Authorization": f"Bearer {secret_token}"})
    text = caplog.text
    assert "Staff authorization denied" in text and "allowlist" in text
    assert secret_token not in text



# 3. Public endpoints cannot change statuses
@pytest.mark.parametrize("path", ["/api/reports", "/api/reports/1", "/api/reports/1/status", "/api/reports/verified"])
@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
def test_anonymous_cannot_change_or_delete_reports(client, staff_env, path, method):
    response = client.open(path, method=method, json={"status": "verified", "review_status": "verified"})
    assert response.status_code in (403, 404, 405)


def test_report_form_cannot_choose_its_own_review_status(client, monkeypatch):
    saved = {}

    def fake_save(conn, report, key, limit, window):
        saved.update(report)
        return {"id": 1, "review_status": "unverified", "linked_report_id": None, "linked_detection_id": None}

    monkeypatch.setattr(api, "save_report", fake_save)
    monkeypatch.setattr(api, "get_connection", lambda: _db(object()))
    body = {
        "latitude": 49.2, "longitude": -123.1, "location_source": "map", "observed_type": "smoke",
        "observed_at": datetime.now(timezone.utc).isoformat(), "description": "smoke",
        "review_status": "verified", "status": "confirmed", "id": 99, "client_key": "x",
        "linked_report_id": 5, "source": "staff", "ended_at": "2026-01-01T00:00:00Z",
    }
    response = client.post("/api/reports", json=body)
    assert response.status_code == 201
    assert set(saved) == {"latitude", "longitude", "location_source", "observed_type", "observed_at", "description"}


def test_verified_reports_list_is_read_only_and_rounded(client):
    row = (7, 49.2512, -123.1049, "smoke", datetime(2026, 11, 20, tzinfo=timezone.utc), datetime(2026, 11, 20, tzinfo=timezone.utc))
    conn = _FakeConn(rows=[(7, 49.25, -123.1, "smoke", row[4], row[5])])
    with patch("app.get_connection", lambda: _db(conn)):
        response = client.get("/api/reports/verified")
    report = response.get_json()["reports"][0]
    assert set(report) == {"id", "latitude", "longitude", "observed_type", "observed_at", "created_at", "review_status", "source"}



# 4. Input validation and escaping
NOW = datetime.now(timezone.utc)


def report(**overrides):
    body = {
        "latitude": 49.25, "longitude": -123.1, "location_source": "map", "observed_type": "smoke",
        "observed_at": (NOW - timedelta(minutes=5)).isoformat(), "description": "Grey smoke",
    }
    body.update(overrides)
    return body


def test_nul_and_control_characters_are_removed_from_the_description():
    cleaned, errors = validate_report(report(description="a\x00b\x07c\x1bd\x7fe"), NOW)
    assert errors == [] and cleaned["description"] == "abcde"


def test_bidirectional_overrides_are_removed_from_the_description():
    cleaned, _ = validate_report(report(description="exit‮ gnp.exe ⁦x⁩"), NOW)
    assert cleaned["description"] == "exit gnp.exe x"


def test_newlines_and_tabs_are_kept():
    cleaned, _ = validate_report(report(description="line one\r\nline\ttwo"), NOW)
    assert cleaned["description"] == "line one\r\nline\ttwo"


def test_description_that_is_only_control_characters_becomes_empty():
    cleaned, errors = validate_report(report(description="\x00\x01\x02"), NOW)
    assert errors == [] and cleaned["description"] is None


def test_length_limit_applies_after_cleaning():
    cleaned, errors = validate_report(report(description="a" * 500 + "\x00" * 50), NOW)
    assert errors == [] and len(cleaned["description"]) == 500
    _, errors = validate_report(report(description="a" * 501), NOW)
    assert errors


XSS_PAYLOADS = [
    "<script>alert(1)</script>",
    '"><img src=x onerror=alert(1)>',
    "<svg/onload=alert(1)>",
    "javascript:alert(1)",
    "'; DROP TABLE fire_reports; --",
    "{{7*7}} ${7*7}",
]


@pytest.mark.parametrize("payload", XSS_PAYLOADS)
def test_markup_in_a_description_is_kept_as_plain_text(payload):
    """The description is stored and returned as text. Safety comes from output
    escaping (React) and the JSON-only response headers, not from rewriting what
    people typed, so a payload comes back unchanged."""
    cleaned, errors = validate_report(report(description=payload), NOW)
    assert errors == [] and cleaned["description"] == payload


@pytest.mark.parametrize("payload", XSS_PAYLOADS)
def test_api_returns_markup_only_as_json_that_browsers_will_not_render(client, payload):
    row = (1, 49.25, -123.1, "smoke", payload, datetime(2026, 11, 20, tzinfo=timezone.utc), "verified", datetime(2026, 11, 20, tzinfo=timezone.utc))
    with patch("report_moderation.get_connection", lambda: _db(_FakeConn(rows=[row]))):
        response = client.get("/api/reports")
    assert response.mimetype == "application/json"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]
    assert response.get_json()["data"][0]["description"] == payload


@pytest.mark.parametrize("field,value", [
    ("latitude", True), ("latitude", "49.2"), ("latitude", float("nan")), ("latitude", 91),
    ("longitude", None), ("longitude", -181), ("location_source", "wifi"), ("observed_type", "<b>smoke</b>"),
    ("observed_at", "yesterday"), ("observed_at", "2026-11-20T10:00:00"), ("description", 5), ("description", ["x"]),
])
def test_bad_report_fields_are_rejected_with_400(client, field, value):
    body = report()
    body[field] = value
    response = client.post("/api/reports", data=json.dumps(body, allow_nan=True), content_type="application/json")
    assert response.status_code == 400


@pytest.mark.parametrize("raw", [b"", b"not json", b"[1,2]", b'"text"', b"null", b'{"latitude":'])
def test_non_object_json_is_rejected_with_400(client, raw):
    assert client.post("/api/reports", data=raw, content_type="application/json").status_code == 400


def test_a_report_body_over_the_report_limit_is_refused(client):
    assert client.post("/api/reports", json=report(description="x" * 20_000)).status_code == 413


def test_any_body_over_256_kb_is_refused_before_it_is_read(client):
    big = b"x" * (300 * 1024)
    for path in ("/api/risk-score", "/api/ash-detective", "/api/reports"):
        response = client.post(path, data=big, content_type="application/json")
        assert response.status_code == 413, path
        assert response.mimetype == "application/json"


def test_status_values_for_moderation_are_checked(client, staff_env):
    with supabase_says({"id": STAFF_UUID}), use_db(_FakeConn()):
        for bad in ("unverified", "VERIFIED", "<script>", "", None, 5, ["verified"], {"a": 1}):
            response = client.patch("/api/reports/1/status", json={"status": bad}, headers={"Authorization": "Bearer t"})
            assert response.status_code == 400, bad


def test_report_ids_in_the_path_must_be_integers(client, staff_env):
    for path in ("/api/reports/abc/status", "/api/reports/1;drop/status", "/api/reports/-1x/audit", "/api/reports/1.5/audit"):
        assert client.open(path, method="PATCH" if path.endswith("status") else "GET").status_code in (404, 405)



# 5. Rate limiting
class _Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def test_limiter_allows_up_to_the_limit_then_refuses_with_retry_after():
    clock = _Clock()
    limiter = SlidingWindowLimiter(clock=clock)
    assert [limiter.check("a", 3, 60)[0] for _ in range(3)] == [True, True, True]
    allowed, retry_after = limiter.check("a", 3, 60)
    assert allowed is False and 1 <= retry_after <= 60


def test_limiter_is_per_sender_and_recovers_when_the_window_passes():
    clock = _Clock()
    limiter = SlidingWindowLimiter(clock=clock)
    for _ in range(2):
        limiter.check("a", 2, 60)
    assert limiter.check("a", 2, 60)[0] is False
    assert limiter.check("b", 2, 60)[0] is True
    clock.now += 61
    assert limiter.check("a", 2, 60)[0] is True


def test_refused_requests_do_not_extend_the_wait():
    clock = _Clock()
    limiter = SlidingWindowLimiter(clock=clock)
    limiter.check("a", 1, 60)
    for _ in range(20):
        limiter.check("a", 1, 60)
        clock.now += 1
    clock.now += 41
    assert limiter.check("a", 1, 60)[0] is True


def test_limiter_memory_is_bounded(monkeypatch):
    monkeypatch.setattr("services.rate_limiter.MAX_TRACKED_KEYS", 50)
    limiter = SlidingWindowLimiter()
    for i in range(500):
        limiter.check(f"ip-{i}", 1, 60)
    assert len(limiter._hits) <= 50


def test_ask_ash_is_rate_limited_per_sender(client, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("ASH_RATE_LIMIT_PER_MINUTE", "3")
    ask = lambda addr: client.post("/api/ash-detective", json={"question": "hi"}, environ_overrides={"REMOTE_ADDR": addr})
    assert [ask("203.0.113.5").status_code for _ in range(3)] == [503, 503, 503]  # 503 = no key; not limited
    limited = ask("203.0.113.5")
    assert limited.status_code == 429 and int(limited.headers["Retry-After"]) >= 1
    assert ask("203.0.113.6").status_code == 503  # another sender is unaffected


def test_ask_ash_limit_is_counted_before_the_key_is_used(client, monkeypatch):
    """A refused request must never reach the paid model call."""
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-real")
    monkeypatch.setenv("ASH_RATE_LIMIT_PER_MINUTE", "1")
    with patch("urllib.request.urlopen") as model:
        model.side_effect = URLError("blocked in tests")
        first = client.post("/api/ash-detective", json={"question": "hi"})
        second = client.post("/api/ash-detective", json={"question": "hi"})
    assert first.status_code == 503 and second.status_code == 429
    assert model.call_count == 1


def test_forged_forwarded_for_cannot_reset_the_ash_limit(client, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("TRUSTED_PROXY_COUNT", raising=False)
    monkeypatch.setenv("ASH_RATE_LIMIT_PER_MINUTE", "2")
    codes = [client.post("/api/ash-detective", json={"question": "hi"}, headers={"X-Forwarded-For": f"198.51.100.{i}"}).status_code
             for i in range(4)]
    assert codes == [503, 503, 429, 429]


def test_invalid_rate_limit_setting_is_reported_not_ignored(monkeypatch):
    from config import get_ash_rate_limit, get_staff_rate_limit
    for name, getter in (("ASH_RATE_LIMIT_PER_MINUTE", get_ash_rate_limit), ("STAFF_RATE_LIMIT_PER_MINUTE", get_staff_rate_limit)):
        for bad in ("0", "-1", "ten"):
            monkeypatch.setenv(name, bad)
            with pytest.raises(ValueError):
                getter()
        monkeypatch.delenv(name)
        assert getter() >= 1


def test_staff_routes_are_rate_limited_even_for_bad_tokens(client, staff_env, monkeypatch):
    monkeypatch.setenv("STAFF_RATE_LIMIT_PER_MINUTE", "3")
    with supabase_says({"id": ORDINARY_UUID}) as auth:
        codes = [client.get("/api/staff/reports", headers={"Authorization": "Bearer guess"}).status_code for _ in range(5)]
    assert codes == [403, 403, 403, 429, 429]
    assert auth.call_count == 3  # throttled requests are not forwarded to Supabase


def test_staff_rate_limit_does_not_touch_public_routes_or_preflight(client, staff_env, monkeypatch):
    monkeypatch.setenv("STAFF_RATE_LIMIT_PER_MINUTE", "1")
    with use_db(_FakeConn(rows=[])):
        assert all(client.get("/api/reports").status_code == 200 for _ in range(5))
    preflight = [client.options("/api/staff/reports", headers={
        "Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "authorization"}).status_code for _ in range(5)]
    assert set(preflight) == {200}


def test_rate_limited_staff_response_has_retry_after(client, staff_env, monkeypatch):
    monkeypatch.setenv("STAFF_RATE_LIMIT_PER_MINUTE", "1")
    client.get("/api/staff/reports")
    response = client.get("/api/staff/reports")
    assert response.status_code == 429 and int(response.headers["Retry-After"]) >= 1



# 6. Response headers, caching and the metrics token
def test_security_headers_are_on_every_api_response(client):
    for path in ("/api/health", "/api/does-not-exist"):
        response = client.get(path)
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["Referrer-Policy"] == "no-referrer"
        assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]


def test_staff_responses_are_never_cached(client, staff_env):
    assert client.get("/api/staff/reports").headers["Cache-Control"] == "no-store"
    with supabase_says({"id": STAFF_UUID}), use_db(_FakeConn(rows=[])):
        assert client.get("/api/staff/reports", headers={"Authorization": "Bearer t"}).headers["Cache-Control"] == "no-store"
        assert client.get("/api/reports/1/audit", headers={"Authorization": "Bearer t"}).headers["Cache-Control"] == "no-store"


def test_public_verified_list_keeps_its_short_cache(client):
    with patch("app.get_connection", lambda: _db(_FakeConn(rows=[]))):
        assert client.get("/api/reports/verified").headers["Cache-Control"] == "public, max-age=60"


def test_metrics_token_with_non_ascii_characters_is_a_404_not_a_500(client, monkeypatch):
    monkeypatch.setenv("METRICS_TOKEN", "correct-token")
    response = client.get("/api/internal/metrics", environ_overrides={"HTTP_AUTHORIZATION": "Bearer café"})
    assert response.status_code == 404
    assert client.get("/api/internal/metrics", headers={"Authorization": "Bearer correct-token"}).status_code == 200
    assert client.get("/api/internal/metrics", headers={"Authorization": "Bearer wrong"}).status_code == 404


def test_server_errors_do_not_leak_details(client, monkeypatch):
    monkeypatch.setattr(api, "get_classified_detections", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("password=hunter2 host=db.internal")))
    monkeypatch.setattr(api, "get_connection", lambda: _db(object()))
    response = client.get("/api/detections")
    assert response.status_code == 503
    assert "hunter2" not in response.get_data(as_text=True) and "db.internal" not in response.get_data(as_text=True)



# 7. Secrets handling
SKIP_DIRS = {".git", "node_modules", ".venv", "__pycache__", "dist", ".pytest_cache"}
TEXT_SUFFIXES = (".py", ".js", ".jsx", ".json", ".md", ".yml", ".yaml", ".example", ".sql", ".toml", ".html")
# Throwaway values that already appear in tests and docs; anything else is suspect.
KNOWN_FAKE_PASSWORDS = {"hunter2", "secret", "test-only-password", "[YOUR-PASSWORD]", "password", "user", "pw", "p"}


def _repo_text_files():
    for folder, dirs, files in os.walk(REPO):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            if name.endswith(TEXT_SUFFIXES) and name != "package-lock.json":
                path = os.path.join(folder, name)
                with open(path, encoding="utf-8", errors="ignore") as handle:
                    yield os.path.relpath(path, REPO), handle.read()


def test_no_real_looking_credentials_are_committed():
    patterns = {
        "OpenAI-style key": re.compile(r"\bsk-[A-Za-z0-9_-]{24,}"),
        "JWT": re.compile(r"\beyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}"),
        "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
        "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"),
    }
    url = re.compile(r"postgres(?:ql)?://[^:@/\s]+:([^@\s/]+)@")
    problems = []
    for path, text in _repo_text_files():
        for label, pattern in patterns.items():
            if pattern.search(text):
                problems.append(f"{path}: {label}")
        for match in url.finditer(text):
            if match.group(1) not in KNOWN_FAKE_PASSWORDS:
                problems.append(f"{path}: database URL with a password")
    assert not problems, problems


def test_env_files_are_ignored_by_git():
    with open(os.path.join(REPO, ".gitignore"), encoding="utf-8") as handle:
        lines = {line.strip() for line in handle}
    assert ".env" in lines


def test_no_secret_is_exposed_through_a_vite_variable():
    """Anything named VITE_* is copied into the public JavaScript bundle."""
    forbidden = re.compile(r"VITE_[A-Z0-9_]*(SERVICE_ROLE|SECRET|PASSWORD|STAFF_USER|STAFF_IDS|OPENAI|METRICS|SALT|DATABASE)")
    problems = [path for path, text in _repo_text_files() if forbidden.search(text) and not path.startswith(("backend" + os.sep + "tests", "docs"))]
    assert not problems, problems


def test_service_role_key_is_never_referenced_by_application_code():
    for path, text in _repo_text_files():
        if path.startswith(("backend", "frontend" + os.sep + "src")) and not path.startswith("backend" + os.sep + "tests"):
            assert "service_role" not in text.lower(), path


def test_staff_secrets_are_read_only_on_the_server():
    for path, text in _repo_text_files():
        if path.startswith("frontend" + os.sep + "src"):
            assert "REPORTS_STAFF_USER_IDS" not in text, path


# 8. Audit trail and least-privilege migration
MIGRATION = os.path.join(REPO, "supabase", "migrations", "20261128000000_least_privilege_roles.sql")


def _migration():
    with open(MIGRATION, encoding="utf-8") as handle:
        return re.sub(r"--[^\n]*", "", handle.read()).lower()


def test_moderation_change_and_audit_row_are_one_unit_with_the_staff_uuid(client, staff_env):
    conn = _FakeConn(one=("unverified",))
    with use_db(conn), supabase_says({"id": STAFF_UUID}):
        response = client.patch("/api/reports/9/status", json={"status": "verified"}, headers={"Authorization": "Bearer t"})
    assert response.status_code == 200
    sql = [q[0].lower() for q in conn.queries]
    assert any("for update" in s for s in sql)  # the row is locked while it is judged
    assert any("update public.fire_reports" in s for s in sql)
    audit = [q for q in conn.queries if "insert into public.fire_report_audit" in q[0].lower()]
    assert len(audit) == 1 and audit[0][1] == (9, "unverified", "verified", STAFF_UUID)


def test_refused_transition_writes_no_audit_row(client, staff_env):
    conn = _FakeConn(one=("rejected",))
    with use_db(conn), supabase_says({"id": STAFF_UUID}):
        response = client.patch("/api/reports/9/status", json={"status": "out"}, headers={"Authorization": "Bearer t"})
    assert response.status_code == 409
    assert not any("insert" in q[0].lower() or "update public" in q[0].lower() for q in conn.queries)


def test_the_api_never_updates_or_deletes_audit_rows():
    for path in ("report_moderation.py", "app.py"):
        with open(os.path.join(REPO, "backend", path), encoding="utf-8") as handle:
            text = handle.read().lower()
        assert not re.search(r"(update|delete\s+from)\s+public\.fire_report_audit", text), path


def test_migration_grants_nothing_to_public_or_the_rest_api_roles():
    sql = _migration()
    assert not re.search(r"grant[^;]*\bto\b[^;]*\b(anon|authenticated|public|service_role)\b", sql)
    assert "grant all" not in sql and "all privileges" not in sql
    assert "password" not in sql  # a password must never be committed


def test_migration_gives_the_api_no_way_to_edit_or_delete_audit_rows():
    sql = _migration()
    for grant in re.findall(r"grant[^;]*on public\.fire_report_audit to emberwatch_api;", sql):
        assert "update" not in grant and "delete" not in grant
    assert not re.search(r"on public\.fire_report_audit\s+for (update|delete)", sql)


def test_migration_only_lets_the_api_set_two_report_columns_and_insert_unverified():
    sql = _migration()
    assert "grant update (review_status, ended_at) on public.fire_reports to emberwatch_api" in sql
    assert "with check (review_status = 'unverified')" in sql
    assert not re.search(r"grant[^;]*\bdelete\b[^;]*to emberwatch_(api|ingest)", sql)


def test_migration_insert_columns_match_what_the_report_store_inserts():
    """If a column is added to INSERT_SQL, the role must be granted it too, or
    reports would fail with 'permission denied' only in production."""
    insert_columns = re.search(r"insert into public\.fire_reports \((.*?)\)", INSERT_SQL, re.S).group(1)
    in_code = {c.strip() for c in insert_columns.split(",")}
    grant = re.search(r"grant insert \((.*?)\)\s+on public\.fire_reports", _migration(), re.S).group(1)
    in_grant = {c.strip() for c in grant.split(",")}
    assert in_code == in_grant


def test_migration_audit_insert_columns_match_the_moderation_route():
    with open(os.path.join(REPO, "backend", "report_moderation.py"), encoding="utf-8") as handle:
        code = handle.read()
    in_code = {c.strip() for c in re.search(r"fire_report_audit\(([^)]*)\)", code).group(1).split(",")}
    in_grant = {c.strip() for c in re.search(r"grant insert \(([^)]*)\)\s+on public\.fire_report_audit", _migration()).group(1).split(",")}
    assert in_code == in_grant
