import { useCallback, useEffect, useState } from "react";
import API from "../services/api";
import GoogleButton from "../componets/GoogleButton";
import useOtpCooldown from "../componets/useOtpCooldown";

// "Google sign-in" on the hospital profile (backend: users/google_auth.py).
//
// A hospital is one shared login, so staff each link their own Google account
// to it and then use Continue with Google on the hospital login page. Adding one
// takes an OTP sent to the hospital's own mobile, so an unlocked tablet alone
// can't add a permanent way in. Removing one signs out the devices that Google
// account opened. A password reset removes them all.
//
// Renders nothing until REACT_APP_GOOGLE_CLIENT_ID is set (same switch as the
// login pages).

const shortDate = (iso) =>
  new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });

const lastUsed = (iso) => (iso ? `Last signed in ${shortDate(iso)}` : "Not used yet");

const hospitalMobile = () => {
  try { return JSON.parse(localStorage.getItem("user") || "null")?.mobile || ""; }
  catch { return ""; }
};

const GoogleStaffSignIn = ({ showToast }) => {
  const clientId = process.env.REACT_APP_GOOGLE_CLIENT_ID;
  const mobile = hospitalMobile();

  const [links,    setLinks]    = useState(null);   // null = loading
  const [loadErr,  setLoadErr]  = useState("");
  const [step,     setStep]     = useState(0);      // 0 closed · 1 enter OTP · 2 pick Google account
  const [otp,      setOtp]      = useState("");
  const [otpToken, setOtpToken] = useState("");
  const [busy,     setBusy]     = useState(false);
  const [error,    setError]    = useState("");
  const [cooldown, startCooldown] = useOtpCooldown();

  const load = useCallback(() =>
    API.get("/auth/google/identities/")
      .then(({ data }) => { setLinks(Array.isArray(data) ? data : []); setLoadErr(""); })
      .catch((err) => setLoadErr(err?.response?.data?.message || "Could not load linked Google accounts.")),
  []);

  useEffect(() => { if (clientId) load(); }, [clientId, load]);

  if (!clientId) return null;

  const close = () => { setStep(0); setOtp(""); setOtpToken(""); setError(""); };

  const sendOtp = async () => {
    setBusy(true); setError("");
    try {
      const { data: sent } = await API.post("/auth/otp/request/", { mobile });
      startCooldown(sent?.retry_after);
      setStep(1);
    } catch (err) {
      setError(err?.response?.data?.message || "Could not send the OTP. Try again.");
      if (err?.response?.status === 429) startCooldown(err.response.data?.retry_after);
    } finally { setBusy(false); }
  };

  const verifyOtp = async () => {
    setBusy(true); setError("");
    try {
      const { data } = await API.post("/auth/otp/verify/", { mobile, otp });
      if (data.verified) { setOtpToken(data.otp_token || ""); setStep(2); }
      else setError("Invalid OTP. Please try again.");
    } catch (err) {
      setError(err?.response?.data?.message || "Invalid OTP. Please try again.");
    } finally { setBusy(false); }
  };

  const addLink = async (credential) => {
    setBusy(true); setError("");
    try {
      const { data } = await API.post("/auth/google/identities/", { credential, otp_token: otpToken });
      showToast(`${data.email || "Google account"} can now sign in with Google.`);
      close();
      await load();
    } catch (err) {
      setError(err?.response?.data?.message || "Could not add that Google account.");
    } finally { setBusy(false); }
  };

  const remove = async (link) => {
    const who = link.email || "this Google account";
    if (!window.confirm(`Remove ${who}? Anyone signed in with it will be signed out.`)) return;
    setBusy(true);
    try {
      await API.delete(`/auth/google/identities/${link.id}/`);
      showToast(`${who} removed.`);
    } catch (err) {
      showToast(err?.response?.data?.message || "Could not remove it. Please try again.", "error");
    }
    // Reload either way: a 404 means it was already removed elsewhere.
    await load();
    setBusy(false);
  };

  return (
    <div className="card shadow-sm border-0 p-4 mb-4">
      <h6 className="fw-bold mb-1"><i className="bi bi-google me-2" />Google sign-in</h6>
      <p className="text-muted small mb-2">
        Staff you add here can use <b>Continue with Google</b> on the hospital login page,
        without the password.
      </p>

      {links === null ? (
        loadErr ? <p className="text-danger small mb-0">{loadErr}</p>
                : <div className="py-2"><span className="spinner-border spinner-border-sm text-primary" /></div>
      ) : (
        <>
          {links.length === 0 ? (
            <p className="text-muted small mb-2">No Google accounts added yet.</p>
          ) : (
            <ul className="list-unstyled mb-2">
              {links.map((l) => (
                <li key={l.id} className="d-flex align-items-center gap-2 py-2 border-bottom">
                  <div className="flex-grow-1" style={{ minWidth: 0 }}>
                    <div className="fw-semibold small text-break">{l.email || "Google account"}</div>
                    <div className="text-muted" style={{ fontSize: 12 }}>
                      Added {shortDate(l.created_at)} · {lastUsed(l.last_used_at)}
                    </div>
                  </div>
                  <button
                    className="btn btn-sm btn-outline-danger flex-shrink-0"
                    aria-label={`Remove ${l.email || "Google account"}`}
                    disabled={busy}
                    onClick={() => remove(l)}
                  >Remove</button>
                </li>
              ))}
            </ul>
          )}

          {step === 0 && (
            <button className="btn btn-outline-primary w-100" disabled={busy || !mobile} onClick={sendOtp}>
              <i className="bi bi-plus-lg me-1" />Add a Google account
            </button>
          )}

          {step === 1 && (
            <div className="border rounded p-3">
              <p className="small mb-2">
                We sent a 6-digit code to <b>{mobile}</b>, the hospital's mobile. This confirms it is you.
              </p>
              <input
                className="form-control mb-2"
                inputMode="numeric"
                autoComplete="one-time-code"
                aria-label="6-digit OTP"
                placeholder="Enter the code"
                value={otp}
                onChange={(e) => { setOtp(e.target.value.replace(/\D/g, "").slice(0, 6)); setError(""); }}
              />
              <div className="d-flex gap-2">
                <button className="btn btn-primary flex-grow-1" disabled={busy || otp.length !== 6} onClick={verifyOtp}>
                  {busy ? "Please wait…" : "Verify"}
                </button>
                <button className="btn btn-outline-secondary" disabled={busy || cooldown > 0} onClick={sendOtp}>
                  {cooldown > 0 ? `Resend in ${cooldown}s` : "Resend"}
                </button>
                <button className="btn btn-link text-muted" disabled={busy} onClick={close}>Cancel</button>
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="border rounded p-3">
              <p className="small mb-2">Now choose the Google account to add.</p>
              <GoogleButton
                clientId={clientId}
                onCredential={addLink}
                onLoadError={() => setError("Couldn't load Google sign-in. Try again later.")}
              />
              <button className="btn btn-link text-muted w-100 mt-1" disabled={busy} onClick={close}>Cancel</button>
            </div>
          )}

          {error && <p className="text-danger small mt-2 mb-0" role="alert">{error}</p>}
        </>
      )}
    </div>
  );
};

export default GoogleStaffSignIn;
