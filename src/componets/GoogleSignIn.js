import { useRef, useState } from 'react';
import API from '../services/api';
import GoogleButton from './GoogleButton';
import GoogleMobilePrompt from './GoogleMobilePrompt';

/**
 * "Continue with Google" on the login and register pages.
 *
 * Google's own button hands us an ID token; the server verifies it
 * (POST /auth/google/). A Google account already linked to a TokenWalla account
 * signs straight in. An unknown one, on the PATIENT pages, opens
 * GoogleMobilePrompt: every account is keyed on a verified mobile — the token
 * SMS and WhatsApp go there — so the first time, they prove a number with an OTP
 * and the Google account is linked to it (an existing account on that number, or
 * a new one).
 *
 * `audience="hospital"` is the hospital login page: there an unknown Google
 * account is never turned into an account. Hospital staff are linked from inside
 * the dashboard (hospital/GoogleStaffSignIn), so we say that instead.
 *
 * Renders nothing until REACT_APP_GOOGLE_CLIENT_ID is set on Vercel, so this
 * can merge before the Google Cloud client exists.
 */
export default function GoogleSignIn({ onSignedIn, audience = 'patient' }) {
  const clientId = process.env.REACT_APP_GOOGLE_CLIENT_ID;
  const [error,   setError]   = useState('');
  const [busy,    setBusy]    = useState(false);
  const [pending, setPending] = useState(null);   // { link_token, name, email } → prompt open

  const doneRef = useRef(onSignedIn);
  doneRef.current = onSignedIn;

  const onCredential = async (credential) => {
    setBusy(true); setError('');
    try {
      const { data } = await API.post('/auth/google/', { credential });
      if (data.access) doneRef.current(data);
      else if (data.needs_mobile && audience === 'hospital') {
        setError("This Google account isn't linked to a hospital yet. Sign in with your hospital "
          + 'mobile and password, then add it under Profile → Google sign-in.');
      } else if (data.needs_mobile) setPending(data);
      else setError('Google sign-in failed. Please try again.');
    } catch (err) {
      setError(err?.response?.data?.message || 'Google sign-in failed. Please try again.');
    } finally {
      setBusy(false);
    }
  };

  if (!clientId) return null;

  return (
    <div className="google-signin" data-testid="google-signin">
      <GoogleButton
        clientId={clientId}
        onCredential={onCredential}
        onLoadError={() => setError("Couldn't load Google sign-in. Use your mobile number instead.")}
      />
      {busy && <div style={{ textAlign: 'center', fontSize: 13, color: 'var(--gray-500)', marginTop: 6 }}>Signing in with Google…</div>}
      {error && (
        <div className="auth-alert-error" role="alert" style={{ marginTop: 10 }}>
          <span><i className="bi bi-exclamation-triangle me-1" /></span> {error}
        </div>
      )}
      {pending && (
        <GoogleMobilePrompt
          linkToken={pending.link_token}
          name={pending.name}
          email={pending.email}
          onClose={() => setPending(null)}
          onSignedIn={(data) => { setPending(null); doneRef.current(data); }}
        />
      )}
    </div>
  );
}
