import { useEffect, useRef } from 'react';

/**
 * Google's own "Continue with Google" button (Google Identity Services), and
 * nothing else: it hands the ID token it gets to `onCredential`. What to DO
 * with the token is the caller's business — sign in (GoogleSignIn) or link an
 * account to a hospital (hospital/GoogleStaffSignIn).
 *
 * Renders an empty box until the script loads. `onLoadError` fires if it can't.
 */

const GSI_SRC = 'https://accounts.google.com/gsi/client';
let gsiPromise = null;

export function loadGsi() {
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

export default function GoogleButton({ clientId, onCredential, onLoadError, text = 'continue_with' }) {
  const boxRef = useRef(null);

  // Read through refs: the parent's handlers are new functions every render, and
  // Google's callback is registered once.
  const credRef = useRef(onCredential);
  credRef.current = onCredential;
  const errRef = useRef(onLoadError);
  errRef.current = onLoadError;

  useEffect(() => {
    if (!clientId) return undefined;
    let cancelled = false;
    loadGsi().then((google) => {
      if (cancelled || !boxRef.current) return;
      google.accounts.id.initialize({
        client_id: clientId,
        callback: ({ credential }) => credRef.current?.(credential),
      });
      google.accounts.id.renderButton(boxRef.current, {
        type: 'standard', theme: 'outline', size: 'large', shape: 'pill',
        text, logo_alignment: 'center',
        width: Math.min(400, boxRef.current.offsetWidth || 320),
      });
    }).catch(() => { if (!cancelled) errRef.current?.(); });
    return () => { cancelled = true; };
  }, [clientId, text]);

  return <div ref={boxRef} style={{ display: 'flex', justifyContent: 'center', minHeight: 44 }} />;
}
