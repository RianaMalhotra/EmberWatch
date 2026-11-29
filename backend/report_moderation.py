"""Report moderation: all writes run on the backend with staff authorization."""
import os
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from flask import Blueprint, current_app, jsonify, request
from config import get_staff_rate_limit, get_trusted_proxy_count
from db import get_connection
from services.client_ip import client_ip
from services.rate_limiter import SlidingWindowLimiter

reports_bp = Blueprint("reports", __name__)
staff_limiter = SlidingWindowLimiter()
# Every route that calls _staff(). Keep in sync: tests/test_security_sprint7.py
# fails if a route in this blueprint is neither listed here nor public.
STAFF_ENDPOINTS = frozenset({"reports.staff_reports", "reports.moderate_report", "reports.report_audit"})
STATUSES = frozenset({"unverified", "verified", "confirmed", "rejected", "out_of_control", "being_held", "under_control", "out"})
ALLOWED_TRANSITIONS = {"unverified":["verified","confirmed","rejected"],"verified":["confirmed","rejected"],"confirmed":["out_of_control","being_held","under_control","out","rejected"],"out_of_control":["being_held","under_control","out","rejected"],"being_held":["out_of_control","under_control","out","rejected"],"under_control":["out_of_control","being_held","out","rejected"],"out":["confirmed"],"rejected":["verified"]}
ACTIVE = tuple(sorted(STATUSES - {"rejected", "out"}))
PUBLIC_REPORT_FIELDS = ("id", "latitude", "longitude", "observed_type", "description", "observed_at", "review_status", "created_at")


def _public_report(row):
    """Never publish raw text or precise GPS for unreviewed community reports."""
    report = dict(zip(PUBLIC_REPORT_FIELDS, row))
    if report["review_status"] == "unverified":
        report["description"] = None
    # Apply approximate location to ALL public reports; staff need separate authorized detail.
    for coordinate in ("latitude", "longitude"):
        if report[coordinate] is not None:
            report[coordinate] = round(float(report[coordinate]), 2)
    return report


@reports_bp.before_request
def _limit_staff_requests():
    """Sprint 7 (#59): each staff request makes an outbound call to Supabase Auth,
    so cap how often one sender may try (STAFF_RATE_LIMIT_PER_MINUTE)."""
    if request.method == "OPTIONS" or request.endpoint not in STAFF_ENDPOINTS:
        return None
    sender = client_ip(
        request.remote_addr, request.headers.get("X-Forwarded-For"), get_trusted_proxy_count()
    )
    allowed, retry_after = staff_limiter.check(sender, get_staff_rate_limit(), 60)
    if allowed:
        return None
    current_app.logger.warning("Staff route rate limited: %s %s", request.method, request.path)
    response = jsonify({"status": "error", "message": "Too many requests. Please wait and try again."})
    response.headers["Retry-After"] = str(retry_after)
    return response, 429


def _deny(reason):
    """Log why staff access was refused (never the token) and return None."""
    current_app.logger.warning("Staff authorization denied (%s): %s %s", reason, request.method, request.path)
    return None


def _staff():
    """Verify a Supabase access token with Supabase Auth and allowlist its user ID.

    Never trust client-supplied roles, IDs, or unverified JWT claims.
    Fail closed if Auth is unavailable or not configured. Every refusal is
    logged with a reason so failed attempts can be found (Sprint 7, #59).
    """
    auth = request.headers.get("Authorization", "")
    token = auth[7:].strip() if auth.startswith("Bearer ") else ""
    base = os.environ.get("SUPABASE_URL", "").rstrip("/")
    anon_key = os.environ.get("SUPABASE_ANON_KEY", "")
    allowed = {uid.strip() for uid in os.environ.get("REPORTS_STAFF_USER_IDS", "").split(",") if uid.strip()}
    if not (base.startswith("https://") and anon_key and allowed):
        return _deny("staff auth not configured")
    if not token:
        return _deny("no bearer token")
    try:
        req = Request(
            base + "/auth/v1/user",
            headers={"Authorization": "Bearer " + token, "apikey": anon_key},
        )
        with urlopen(req, timeout=5) as response:
            user = json.load(response)
        uid = user.get("id") if isinstance(user, dict) else None
        if isinstance(uid, str) and uid in allowed:
            return uid
        return _deny("user not on the staff allowlist")
    except HTTPError:
        return _deny("token rejected by Supabase Auth")
    except (URLError, TimeoutError, ValueError, OSError):
        return _deny("Supabase Auth unreachable or sent an invalid reply")

@reports_bp.get("/api/reports")
def active_reports():
    try:
        with get_connection() as conn:
            rows = conn.execute(
                "select id,latitude,longitude,observed_type,description,observed_at,review_status,created_at "
                "from public.fire_reports where review_status = any(%s) order by created_at desc limit 500",
                (list(ACTIVE),),
            ).fetchall()
        return jsonify({"status": "success", "data": [
            _public_report(row)
            for row in rows
        ]}), 200
    except Exception:
        current_app.logger.exception("Could not load public reports")
        return jsonify({"status": "unavailable", "message": "Reports unavailable"}), 503

@reports_bp.get("/api/staff/reports")
def staff_reports():
    """Full report queue, including rejected/out, accessible only to allowlisted staff."""
    if not _staff():
        return jsonify({"status": "error", "message": "Staff authorization required"}), 403
    try:
        with get_connection() as conn:
            rows = conn.execute(
                "select id,latitude,longitude,observed_type,description,observed_at,review_status,created_at "
                "from public.fire_reports order by created_at desc limit 500"
            ).fetchall()
        return jsonify({"status": "success", "data": [
            dict(zip(PUBLIC_REPORT_FIELDS, row)) for row in rows
        ]}), 200
    except Exception:
        current_app.logger.exception("Could not load staff reports")
        return jsonify({"status": "unavailable", "message": "Staff reports unavailable"}), 503


@reports_bp.patch("/api/reports/<int:report_id>/status")
def moderate_report(report_id):
    staff_id = _staff()
    if not staff_id:
        return jsonify({"status": "error", "message": "Staff authorization required"}), 403
    body = request.get_json(silent=True)
    status = body.get("status") if isinstance(body, dict) else None
    if not isinstance(status, str) or status not in STATUSES or status == "unverified":
        return jsonify({"status": "error", "message": "Invalid moderation status"}), 400
    try:
        with get_connection() as conn:
            row = conn.execute("select review_status from public.fire_reports where id=%s for update", (report_id,)).fetchone()
            if row is None:
                return jsonify({"status": "error", "message": "Report not found"}), 404
            previous = row[0]
            if previous == status:
                return jsonify({"status": "success", "data": {"id": report_id, "review_status": status, "unchanged": True}}), 200
            if status not in ALLOWED_TRANSITIONS.get(previous, ()):
                return jsonify({"status": "error", "message": "Invalid status transition"}), 409
            conn.execute(
                """
                UPDATE public.fire_reports
                SET review_status = %s,
                    ended_at = CASE
                        WHEN %s = 'out' THEN COALESCE(ended_at, NOW())
                        WHEN review_status = 'out' THEN NULL
                        ELSE ended_at
                    END
                WHERE id = %s
                """,
                (status, status, report_id),
            )
            conn.execute(
                "insert into public.fire_report_audit(report_id,old_status,new_status,staff_id) values (%s,%s,%s,%s)",
                (report_id, previous, status, staff_id),
            )
        return jsonify({"status": "success", "data": {"id": report_id, "review_status": status}}), 200
    except Exception:
        current_app.logger.exception("Could not moderate report %s", report_id)
        return jsonify({"status": "unavailable", "message": "Moderation unavailable"}), 503

@reports_bp.get("/api/reports/<int:report_id>/audit")
def report_audit(report_id):
    if not _staff():
        return jsonify({"status": "error", "message": "Staff authorization required"}), 403
    try:
        with get_connection() as conn:
            rows = conn.execute(
                "select old_status,new_status,staff_id,changed_at from public.fire_report_audit "
                "where report_id=%s order by changed_at desc", (report_id,),
            ).fetchall()
        return jsonify({"status": "success", "data": [
            dict(zip(("old_status","new_status","staff_id","changed_at"), row)) for row in rows
        ]}), 200
    except Exception:
        current_app.logger.exception("Could not load report audit %s", report_id)
        return jsonify({"status": "unavailable", "message": "Audit history unavailable"}), 503
