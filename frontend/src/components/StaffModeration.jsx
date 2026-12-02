import { useEffect, useState } from "react";
import { moderatePublicReport, fetchReportAudit, fetchStaffReports } from "../services/reportApi";
import { signInStaff, signOutStaff, refreshStaff, staffAuthConfigured } from "../services/staffAuth";

const ALLOWED_TRANSITIONS = {"unverified":["verified","confirmed","rejected"],"verified":["confirmed","rejected"],"confirmed":["out_of_control","being_held","under_control","out","rejected"],"out_of_control":["being_held","under_control","out","rejected"],"being_held":["out_of_control","under_control","out","rejected"],"under_control":["out_of_control","being_held","out","rejected"],"out":["confirmed"],"rejected":["verified"]};
const optionsFor = (report) => [report.review_status, ...(ALLOWED_TRANSITIONS[report.review_status] || [])].filter((s) => s !== "unverified");
const selectedStatus = (report, selected) => optionsFor(report).includes(selected) ? selected : (optionsFor(report).includes("confirmed") ? "confirmed" : optionsFor(report)[0]);
export default function StaffModeration({ onUpdated, onViewHistory, onClose }) {  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [session, setSession] = useState(null);
  const [status, setStatus] = useState({});
  const [audit, setAudit] = useState({});
  const [reports, setReports] = useState([]);
  const [loadingReports, setLoadingReports] = useState(false);
  const [reload, setReload] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  // Refresh before expiry; never persist credentials or tokens in localStorage.
  useEffect(() => {
    if (!session?.refresh_token) return;
    const delay = Math.max(1000, (session.expires_at * 1000 || Date.now() + (session.expires_in || 3600) * 1000) - Date.now() - 60000);
    const timer = setTimeout(async () => {
      try { setSession(await refreshStaff(session.refresh_token)); }
      catch { setSession(null); setError("Staff session expired. Please sign in again."); }
    }, delay);
    return () => clearTimeout(timer);
  }, [session]);

  useEffect(() => {
    if (!session?.access_token) {
      setReports([]);
      return;
    }
    let active = true;
    setLoadingReports(true);
    fetchStaffReports(session.access_token).then((items) => {
      if (active) { setReports(items); setError(""); }
    }).catch((err) => {
      if (active) { setReports([]); setError(err.message); }
    }).finally(() => { if (active) setLoadingReports(false); });
    return () => { active = false; };
  }, [session?.access_token, reload]);

  async function login(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const next = await signInStaff(email, password);
      if (!next.access_token || !next.refresh_token) throw new Error("Staff session was not returned.");
      setSession(next);
      setPassword("");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }
  async function logout() {
    const token = session?.access_token;
    setSession(null);
    setAudit({});
    setReports([]);
    setError("");
    if (token) {
      try { await signOutStaff(token); }
      catch { setError("Signed out locally; server sign-out could not be confirmed."); }
    }
  }
  async function withStaff(action) {
    setBusy(true);
    setError("");
    try {
      if (!session?.access_token) throw new Error("Please sign in first.");
      await action(session.access_token);
    } catch (err) {
      if (/\(401\)|\(403\)/.test(err.message)) setError("Access denied. Your account may not be authorized for moderation.");
      else setError(err.message);
    } finally { setBusy(false); }
  }
  return (
    <section className="ew-staff-moderation" aria-label="Staff report moderation">
      <div className="ew-staff-header">
        <div>
          <h2>Staff moderation</h2>
          <p>Only approved staff accounts can change report status. Public reports are not satellite detections.</p>
        </div>
        <button
          type="button"
          className="ew-staff-close"
          onClick={onClose}
          >
          × Close
        </button>
      </div>
    {!staffAuthConfigured && <p role="alert">Staff sign-in is not configured. Set the public Supabase URL and anon key.</p>}
    {!session ? <form className="ew-staff-login" onSubmit={login}>
      <label>Staff email <input aria-label="Staff email" type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} /></label>
      <label>Password <input aria-label="Staff password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} /></label>
      <button type="submit" disabled={busy || !staffAuthConfigured}>Sign in</button>
    </form> : <>
      <p className="ew-staff-session">
        Signed in as <strong>{session.user?.email || email}</strong>
        <button type="button" onClick={logout}>Sign out</button>
      </p>
      <button type="button" disabled={busy || loadingReports} onClick={() => setReload((n) => n + 1)}>Refresh staff reports</button>
      {loadingReports && <p role="status">Loading staff reports...</p>}
      {!loadingReports && reports.length === 0 && <p>No reports available.</p>}
      {reports.map((report) => <article className="ew-staff-report" key={report.id}>
      <div className="ew-staff-report-header">
        <strong>Report #{report.id} — {report.review_status}</strong>

        <button
          type="button"
          onClick={() => onViewHistory?.(report)}
          disabled={!report.observed_at}
        >
          View in Historical Records →
        </button>
      </div>

      <p>
        {[report.observed_type, report.description].filter(Boolean).join(" — ")}
        {" · "}
        {report.latitude}, {report.longitude}
      </p>
        <div className="ew-staff-status-actions">
          <label>
            New status
            <select
              aria-label={`Status for report ${report.id}`}
              value={selectedStatus(report, status[report.id])}
              onChange={(e) =>
                setStatus((prev) => ({ ...prev, [report.id]: e.target.value }))
              }
            >
              {optionsFor(report).map((s) => (
                <option key={s} value={s}>
                  {s.replaceAll("_", " ")}
                </option>
              ))}
            </select>
          </label>

          <button
            type="button"
            disabled={busy}
            onClick={() =>
              withStaff(async (token) => {
                await moderatePublicReport(
                  report.id,
                  selectedStatus(report, status[report.id]),
                  token
                );

                setStatus((prev) => ({ ...prev, [report.id]: undefined }));

                // Refresh audit history if it has already been opened
                if (audit[report.id] !== undefined) {
                  const rows = await fetchReportAudit(report.id, token);
                  setAudit((prev) => ({ ...prev, [report.id]: rows }));
                }

                setReload((n) => n + 1);
                onUpdated?.();
              })
            }
          >
            Save Status
          </button>
        </div>
        <div className="ew-staff-history-actions">
          <button
            type="button"
            disabled={busy}
            onClick={() => {
              if (audit[report.id] !== undefined) {
                setAudit((prev) => {
                  const updated = { ...prev };
                  delete updated[report.id];
                  return updated;
                });
              } else {
                withStaff(async (token) => {
                  const rows = await fetchReportAudit(report.id, token);
                  setAudit((prev) => ({ ...prev, [report.id]: rows }));
                });
              }
            }}
          >
            {audit[report.id] !== undefined
              ? "Close audit history"
              : "View audit history"}

          </button>
        </div>
        {audit[report.id] && (
          audit[report.id].length > 0 ? (
            <ul>
              {audit[report.id].map((entry, i) => (
                <li key={i}>
                  {entry.old_status} → {entry.new_status} by {entry.staff_id} at{" "}
                  {new Date(entry.changed_at).toLocaleString()}
                </li>
              ))}
            </ul>
          ) : (
            <p className="ew-staff-no-audit">No Audit History Available.</p>
          )
        )}
      </article>)}
    </>}
    {error && <p role="alert">{error}</p>}
  </section>
  );
}
