import { useEffect, useRef, useState } from 'react';
import API from '../services/api';
import GoogleMobilePrompt from './GoogleMobilePrompt';

/**
 * "Continue with Google" for patients, on the login and register pages.
 *
 * Google's own button (Google Identity Services) hands us an ID token; the
 * server verifies it (POST /auth/google/). A Google account already linked to a
 * TokenWalla account signs straight in. A new one opens GoogleMobilePrompt:
 * every account is keyed on a verified mobile — the token SMS and WhatsApp go
 * there — so the first time, they prove a number with an OTP and the Google
 * account is linked to it (an existing account on that number, or a new one).
 *
 * Renders nothing until REACT_APP_GOOGLE_CLIENT_ID is set on Vercel, so this
 * can merge before the Google Cloud client exists.
 */

const GSI_SRC = 'https://accounts.google.com/gsi/client';
let gsiPromise = null;

function loadGsi() {
  if (window.google?.accounts?.id) return Promise.resolve(window.google);
  if (gsiPromise) return gsiPromise;
  gsiPromise = new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = GSI_SRC;
    s.async = true;
    s.defer = true;
    s.onload = () => resolve(window.google);
    s.onerror = () => { gsiPromise = null; reject(new Error('gsi load failed')); };
    document.head.appendChild(s);
  });
  return gsiPromise;
}

export default function GoogleSignIn({ onSignedIn }) {
  const clientId = process.env.REACT_APP_GOOGLE_CLIENT_ID;
  const buttonRef = useRef(null);
  const [error,   setError]   = useState('');
  const [busy,    setBusy]    = useState(false);
  const [pending, setPending] = useState(null);   // { link_token, name, email } → prompt open

  // Read through a ref: the parent's handler is a new function every render,
  // and Google's callback is registered once.
  const doneRef = useRef(onSignedIn);
  doneRef.current = onSignedIn;

  useEffect(() => {
    if (!clientId) return undefined;
    let cancelled = false;

    const onCredential = async ({ credential }) => {
      setBusy(true); setError('');
      try {
        const { data } = await API.post('/auth/google/', { credential });
        if (data.access) doneRef.current(data);
        else if (data.needs_mobile) setPending(data);
        else setError('Google sign-in failed. Please try again.');
      } catch (err) {
        setError(err?.response?.data?.message || 'Google sign-in failed. Please try again.');
      } finally {
        setBusy(false);
      }
    };

    loadGsi().then((google) => {
      if (cancelled || !buttonRef.current) return;
      google.accounts.id.initialize({ client_id: clientId, callback: onCredential });
      google.accounts.id.renderButton(buttonRef.current, {
        type: 'standard', theme: 'outline', size: 'large', shape: 'pill',
        text: 'continue_with', logo_alignment: 'center',
        width: Math.min(400, buttonRef.current.offsetWidth || 320),
      });
    }).catch(() => {
      if (!cancelled) setError("Couldn't load Google sign-in. Use your mobile number instead.");
    });

    return () => { cancelled = true; };
  }, [clientId]);

  if (!clientId) return null;

  return (
    <div className="google-signin" data-testid="google-signin">
      <div ref={buttonRef} style={{ display: 'flex', justifyContent: 'center', minHeight: 44 }} />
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
