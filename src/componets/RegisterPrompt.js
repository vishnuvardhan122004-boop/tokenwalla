import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import API from '../services/api';
import { passwordComplaint } from '../services/password';
import useOtpCooldown from './useOtpCooldown';

/**
 * The sign-up popup the login page opens for a mobile number with no account.
 *
 * Tapping Get OTP or Sign In with an unregistered number used to end in a red
 * "not registered, create an account first": the patient had to leave, retype
 * the number and start again. This keeps the number they already typed and asks
 * the three things the register page asks, one question at a time — name, the
 * OTP we text them, a password — against the same endpoints and rules, so there
 * is no new API.
 *
 * An SMS is sent only when they tap "Send OTP" here, never by the popup opening.
 */

// What profilecreate.js asks of a name. The server accepts any non-empty one.
const NAME_RE = /^[A-Za-z\s]{2,}$/;
const STEP_TITLES = ['Your name', 'Verify your mobile', 'Choose a password'];

export default function RegisterPrompt({ mobile, onClose, onRegistered }) {
  const [step,      setStep]      = useState(1);          // 1 name · 2 OTP · 3 password
  const [name,      setName]      = useState('');
  const [otp,       setOtp]       = useState('');
  const [otpToken,  setOtpToken]  = useState('');
  const [password,  setPassword]  = useState('');
  const [showPass,  setShowPass]  = useState(false);
  const [error,     setError]     = useState('');
  const [busy,      setBusy]      = useState(false);
  const [cooldown,  startCooldown] = useOtpCooldown();

  // Esc closes, and the page behind stops scrolling while the popup is up. The
  // handler is read through a ref so the effect runs once, not on every render
  // of the login page (its onClose is a new function each time).
  const closeRef = useRef(onClose);
  closeRef.current = onClose;
  useEffect(() => {
    const onKey = (e) => { if (e.key === 'Escape') closeRef.current(); };
    const scroll = document.body.style.overflow;
    document.addEventListener('keydown', onKey);
    document.body.style.overflow = 'hidden';
    return () => {
      document.removeEventListener('keydown', onKey);
      document.body.style.overflow = scroll;
    };
  }, []);

  const requestOtp = async () => {
    setBusy(true); setError('');
    try {
      const { data: sent } = await API.post('/auth/otp/request/', { mobile });
      startCooldown(sent?.retry_after);
      return true;
    } catch (err) {
      setError(err?.response?.data?.message || 'OTP failed. Try again.');
      // A 429 is the server's own 60s cooldown talking. Count it down too, or
      // the button stays live and the next tap sends for real.
      if (err?.response?.status === 429) startCooldown(err.response.data?.retry_after);
      return false;
    } finally { setBusy(false); }
  };

  const verifyOtp = async () => {
    setBusy(true); setError('');
    try {
      const { data } = await API.post('/auth/otp/verify/', { mobile, otp });
      if (data.verified) { setOtpToken(data.otp_token || ''); setStep(3); }
      else setError('Invalid OTP. Please try again.');
    } catch (err) {
      setError(err?.response?.data?.message || 'Invalid OTP. Please try again.');
    } finally { setBusy(false); }
  };

  const createAccount = async () => {
    const complaint = passwordComplaint(password);
    if (complaint) { setError(complaint); return; }
    setBusy(true); setError('');
    try {
      const { data } = await API.post('/auth/register/', {
        name: name.trim(), mobile, password, otp_token: otpToken,
      });
      onRegistered(data);
    } catch (err) {
      // RegisterSerializer refuses with field-keyed errors ({password: [...]}),
      // not the {message} every other auth endpoint uses.
      const d = err?.response?.data;
      setError(d?.password?.[0] || d?.mobile?.[0] || d?.message || 'Registration failed. Try again.');
      setBusy(false);
    }
  };

  const submit = async (e) => {
    e.preventDefault();
    if (busy) return;
    if (step === 1) {
      if (!NAME_RE.test(name.trim())) { setError('Enter your full name (letters only)'); return; }
      if (await requestOtp()) setStep(2);
    } else if (step === 2) {
      await verifyOtp();
    } else {
      await createAccount();
    }
  };

  const resend = async () => { await requestOtp(); };

  return createPortal(
    <>
      <style>{rpCSS}</style>
      <div className="rp-overlay">
        <div className="rp-card" role="dialog" aria-modal="true" aria-labelledby="rp-title">
          <button type="button" className="rp-close" onClick={onClose} aria-label="Close">
            <i className="bi bi-x-lg" />
          </button>

          <div className="rp-badge"><i className="bi bi-person-plus" /></div>
          <h2 id="rp-title" className="rp-title">Create your free account</h2>
          <p className="rp-sub">
            <b>{mobile}</b> isn't registered yet. Three quick questions and you're in.
          </p>

          <div className="auth-progress">
            {[1, 2, 3].map(n => (
              <div key={n} className={`auth-progress-step ${n < step ? 'done' : n === step ? 'active' : ''}`} />
            ))}
          </div>
          <div className="rp-step">Step {step} of 3 · {STEP_TITLES[step - 1]}</div>

          {error && (
            <div className="auth-alert-error" role="alert">
              <span><i className="bi bi-exclamation-triangle me-1" /></span> {error}
            </div>
          )}

          <form onSubmit={submit} noValidate>
            {step === 1 && (
              <div className="auth-field">
                <label htmlFor="rp-name" className="auth-field-label">Your full name</label>
                <div className="auth-input-wrap">
                  <span className="auth-input-icon"><i className="bi bi-person-circle" /></span>
                  <input id="rp-name" className="auth-input" type="text" autoFocus autoComplete="name"
                    placeholder="e.g. Rahul Kumar" value={name}
                    onChange={e => { setName(e.target.value.trimStart()); setError(''); }} />
                </div>
                <span className="rp-hint">As it should appear on your token. We'll text a 6-digit code to {mobile}.</span>
              </div>
            )}

            {step === 2 && (
              <div className="auth-field">
                <label htmlFor="rp-otp" className="auth-field-label">6-digit OTP</label>
                <div className="auth-input-wrap">
                  <span className="auth-input-icon"><i className="bi bi-123" /></span>
                  <input id="rp-otp" className="auth-input" type="text" inputMode="numeric" autoFocus
                    autoComplete="one-time-code" placeholder="Enter the code" value={otp}
                    onChange={e => { setOtp(e.target.value.replace(/\D/g, '').slice(0, 6)); setError(''); }} />
                </div>
                <span className="rp-hint">Sent to {mobile}.</span>
              </div>
            )}

            {step === 3 && (
              <div className="auth-field">
                <label htmlFor="rp-password" className="auth-field-label">Password</label>
                <div className="auth-input-wrap">
                  <span className="auth-input-icon"><i className="bi bi-key" /></span>
                  <input id="rp-password" className="auth-input has-eye" autoFocus autoComplete="new-password"
                    type={showPass ? 'text' : 'password'} placeholder="Min 6 chars, letters + numbers"
                    value={password} onChange={e => { setPassword(e.target.value); setError(''); }} />
                  <button type="button" className="auth-eye" onClick={() => setShowPass(p => !p)}
                    aria-label={showPass ? 'Hide password' : 'Show password'}>
                    <i className={`bi ${showPass ? 'bi-eye-slash' : 'bi-eye'}`} />
                  </button>
                </div>
              </div>
            )}

            <button className="auth-submit" disabled={busy || (step === 1 && cooldown > 0) || (step === 2 && otp.length !== 6)}>
              {busy ? <><div className="spinner" /> Please wait…</>
                : step === 1 ? (cooldown > 0 ? `Wait ${cooldown}s` : 'Send OTP →')
                : step === 2 ? 'Verify →'
                : 'Create my account →'}
            </button>
          </form>

          {step === 2 && (
            <button type="button" className="rp-link" onClick={resend} disabled={busy || cooldown > 0}>
              {cooldown > 0 ? `Resend OTP in ${cooldown}s` : "Didn't get it? Resend OTP"}
            </button>
          )}
          <button type="button" className="rp-link" onClick={onClose}>
            Wrong number? Change it
          </button>
        </div>
      </div>
    </>,
    document.body,
  );
}

// Also styles GoogleMobilePrompt, which shares this popup's look.
export const rpCSS = `
  .rp-overlay {
    position: fixed; inset: 0; z-index: 3000;
    display: flex; align-items: center; justify-content: center; padding: 16px;
    background: rgba(15, 23, 42, 0.55);
    animation: rpFade 0.15s ease both;
  }
  .rp-card {
    position: relative; width: 100%; max-width: 440px;
    max-height: calc(100vh - 32px); max-height: calc(100dvh - 32px); overflow-y: auto;
    padding: 28px 28px 20px; background: #fff; border-radius: 22px;
    box-shadow: 0 24px 60px rgba(15, 23, 42, 0.28);
    font-family: var(--font-body); color: var(--gray-900);
    animation: rpPop 0.2s ease both;
  }
  .rp-close {
    position: absolute; top: 10px; right: 10px; width: 44px; height: 44px;
    display: flex; align-items: center; justify-content: center;
    border: none; border-radius: 50%; background: none; cursor: pointer;
    font-size: 16px; color: var(--gray-500);
  }
  .rp-close:hover { background: var(--gray-100); }
  .rp-badge {
    width: 52px; height: 52px; margin-bottom: 14px; border-radius: 16px;
    display: flex; align-items: center; justify-content: center;
    background: var(--blue-50); color: var(--blue-600); font-size: 24px;
  }
  .rp-title { font-family: var(--font-display); font-size: 1.45rem; font-weight: 800; margin: 0 0 6px; }
  .rp-sub { margin: 0 0 18px; font-size: 14px; line-height: 1.6; color: var(--gray-600); }
  .rp-sub b { color: var(--gray-900); }
  .rp-step { margin-bottom: 16px; font-size: 12px; font-weight: 700; letter-spacing: 0.6px; text-transform: uppercase; color: var(--blue-600); }
  .rp-card .auth-progress { margin-bottom: 10px; }
  .rp-hint { display: block; margin-top: 6px; font-size: 12px; line-height: 1.5; color: var(--gray-500); }
  .rp-link {
    display: block; width: 100%; padding: 12px; margin-top: 2px;
    border: none; background: none; cursor: pointer;
    font-family: var(--font-body); font-size: 14px; font-weight: 600; color: var(--blue-600);
  }
  .rp-link:hover:not(:disabled) { color: var(--blue-800); }
  .rp-link:disabled { color: var(--gray-400); cursor: not-allowed; }
  @keyframes rpFade { from { opacity: 0; } to { opacity: 1; } }
  @keyframes rpPop  { from { opacity: 0; transform: translateY(10px) scale(0.98); } to { opacity: 1; transform: none; } }

  /* A bottom sheet on phones: nearer the thumb, and clear of the keyboard. */
  @media (max-width: 520px) {
    .rp-overlay { align-items: flex-end; padding: 0; }
    .rp-card { max-width: none; border-radius: 22px 22px 0 0; padding: 24px 20px 12px; max-height: 92dvh; }
  }
`;
