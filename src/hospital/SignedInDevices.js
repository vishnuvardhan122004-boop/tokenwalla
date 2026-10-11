import { useCallback, useEffect, useState } from "react";
import API from "../services/api";

// A hospital is one shared login, so this lists every device still holding it
// and lets staff sign the others out. Backend: backend/users/sessions.py.
// A signed-out device's next request 401s, its refresh 401s, and the api.js
// response interceptor already sends it to a login screen — nothing to do here.

// last_seen_at is only written every ~5 minutes, so anything inside 10 is "now".
const lastActive = (iso) => {
  const mins = Math.floor((Date.now() - new Date(iso)) / 60000);
  if (mins < 10) return "Active now";
  if (mins < 60) return `Active ${mins} min ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `Active ${hours} h ago`;
  const days = Math.floor(hours / 24);
  return `Active ${days} day${days === 1 ? "" : "s"} ago`;
};

const shortDate = (iso) =>
  new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "short" });

const SignedInDevices = ({ showToast }) => {
  const [sessions, setSessions] = useState(null);   // null = loading
  const [error,    setError]    = useState("");
  const [busy,     setBusy]     = useState(false);

  const load = useCallback(() =>
    API.get("/auth/sessions/")
      .then(({ data }) => { setSessions(Array.isArray(data) ? data : []); setError(""); })
      .catch((err) => setError(err?.response?.data?.message || "Could not load signed-in devices.")),
  []);

  useEffect(() => { load(); }, [load]);

  const signOut = async (question, url, done) => {
    if (!window.confirm(question)) return;
    setBusy(true);
    try {
      await API.post(url);
      showToast(done);
    } catch (err) {
      showToast(err?.response?.data?.message || "Could not sign out. Please try again.", "error");
    }
    // Reload either way: a 404 means another device already signed this one out.
    await load();
    setBusy(false);
  };

  const n = sessions?.length || 0;

  return (
    <div className="card shadow-sm border-0 p-4 mb-4">
      <h6 className="fw-bold mb-1"><i className="bi bi-shield-lock me-2" />Signed-in devices</h6>

      {sessions === null ? (
        error ? <p className="text-danger small mb-0">{error}</p>
              : <div className="py-2"><span className="spinner-border spinner-border-sm text-primary" /></div>
      ) : n === 0 ? (
        <p className="text-muted small mb-0">No signed-in devices to show.</p>
      ) : (
        <>
          <p className="text-muted small mb-2">
            {n} device{n === 1 ? "" : "s"} signed in to this account
          </p>
          <ul className="list-unstyled mb-0">
            {sessions.map((s) => {
              const label = s.device || "Unknown device";
              return (
                <li key={s.id} className="d-flex align-items-center gap-2 py-2 border-bottom">
                  <div className="flex-grow-1" style={{ minWidth: 0 }}>
                    <div className="fw-semibold small text-break">
                      {label}
                      {s.current && <span className="badge bg-success-subtle text-success border border-success-subtle ms-2">This device</span>}
                    </div>
                    <div className="text-muted" style={{ fontSize: 12 }}>
                      {lastActive(s.last_seen_at)} · Signed in {shortDate(s.created_at)}
                      {s.ip && <> · {s.ip}</>}
                    </div>
                  </div>
                  {!s.current && (
                    <button
                      className="btn btn-sm btn-outline-danger flex-shrink-0"
                      aria-label={`Sign out ${label}`}
                      disabled={busy}
                      onClick={() => signOut(
                        `Sign out ${label}? It will need the password or an OTP to get back in.`,
                        `/auth/sessions/${s.id}/revoke/`,
                        `${label} signed out.`,
                      )}
                    >Sign out</button>
                  )}
                </li>
              );
            })}
          </ul>
          {n >= 2 && (
            <button
              className="btn btn-outline-danger w-100 mt-3"
              disabled={busy}
              onClick={() => signOut(
                "Sign out all other devices? They will need the password or an OTP to get back in.",
                "/auth/sessions/revoke-others/",
                "All other devices signed out.",
              )}
            >Sign out all other devices</button>
          )}
          {error && <p className="text-danger small mt-2 mb-0">{error}</p>}
        </>
      )}
    </div>
  );
};

export default SignedInDevices;
