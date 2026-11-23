import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import API from '../services/api';
import { tenDigitMobile } from '../services/phone';
import { rpCSS } from './RegisterPrompt';
import useOtpCooldown from './useOtpCooldown';

/**
 * The one-time "add your mobile" step after a first Continue with Google.
 *
 * Google gives no phone number, and every TokenWalla account is keyed on one.
 * The patient types a number, proves it with the usual OTP, and the server
 * links the Google account to that number's account, creating a patient
 * account if the number is new (POST /auth/google/link/). From then on Google
 * alone signs them in.
 *
 * An SMS is sent only when they tap Send OTP, never by the popup opening.
 */
export default function GoogleMobilePrompt({ linkToken, name, email, onClose, onSignedIn }) {
  const [step,     setStep]     = useState(1);           // 1 mobile · 2 OTP
  const [mobile,   setMobile]   = useState('');
  const [otp,      setOtp]      = useState('');
  const [error,    setError]    = useState('');
  const [busy,     setBusy]     = useState(false);
  const [cooldown, startCooldown] = useOtpCooldown();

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
      if (err?.response?.status === 429) startCooldown(err.response.data?.retry_after);
      return false;
    } finally { setBusy(false); }
  };

  const verifyAndLink = async () => {
    setBusy(true); setError('');
    try {
      const { data: v } = await API.post('/auth/otp/verify/', { mobile, otp });
      if (!v.verified) { setError('Invalid OTP. Please try again.'); setBusy(false); return; }
      const { data } = await API.post('/auth/google/link/', {
        link_token: linkToken, mobile, otp_token: v.otp_token || '',
      });
      onSignedIn(data);
    } catch (err) {
      setError(err?.response?.data?.message || 'Something went wrong. Please try again.');
      setBusy(false);
    }
  };

  const submit = async (e) => {
    e.preventDefault();
    if (busy) return;
    if (step === 1) {
      if (!/^[6-9]\d{9}$/.test(mobile)) { setError('Enter a valid 10-digit mobile number'); return; }
      if (await requestOtp()) setStep(2);
    } else {
      await verifyAndLink();
    }
  };

  return createPortal(
    <>
      <style>{rpCSS}</style>
      <div className="rp-overlay">
        <div className="rp-card" role="dialog" aria-modal="true" aria-labelledby="gmp-title">
          <button type="button" className="rp-close" onClick={onClose} aria-label="Close">
            <i className="bi bi-x-lg" />
          </button>

          <div className="rp-badge"><i className="bi bi-phone" /></div>
          <h2 id="gmp-title" className="rp-title">
            {name ? `Hi ${name.split(' ')[0]}, add your mobile` : 'Add your mobile number'}
          </h2>
          <p className="rp-sub">
            Your token updates come by SMS and WhatsApp, so we need your mobile once.
            {email && <> After this, <b>{email}</b> signs you straight in.</>}
            {' '}Already have a TokenWalla account? Use its number and we'll connect Google to it.
          </p>

          <div className="auth-progress">
            {[1, 2].map(n => (
              <div key={n} className={`auth-progress-step ${n < step ? 'done' : n === step ? 'active' : ''}`} />
            ))}
          </div>
          <div className="rp-step">Step {step} of 2 · {step === 1 ? 'Your mobile' : 'Verify your mobile'}</div>

          {error && (
            <div className="auth-alert-error" role="alert">
              <span><i className="bi bi-exclamation-triangle me-1" /></span> {error}
            </div>
          )}

          <form onSubmit={submit} noValidate>
            {step === 1 && (
              <div className="auth-field">
                <label htmlFor="gmp-mobile" className="auth-field-label">Mobile number</label>
                <div className="auth-input-wrap">
                  <span className="auth-input-icon"><i className="bi bi-phone" /></span>
                  <input id="gmp-mobile" className="auth-input" type="tel" inputMode="numeric" autoFocus
                    autoComplete="tel-national" placeholder="10-digit mobile number" value={mobile}
                    onChange={e => { setMobile(tenDigitMobile(e.target.value)); setError(''); }} />
                </div>
                <span className="rp-hint">We'll text a 6-digit code to this number.</span>
              </div>
            )}

            {step === 2 && (
              <div className="auth-field">
                <label htmlFor="gmp-otp" className="auth-field-label">6-digit OTP</label>
                <div className="auth-input-wrap">
                  <span className="auth-input-icon"><i className="bi bi-123" /></span>
                  <input id="gmp-otp" className="auth-input" type="text" inputMode="numeric" autoFocus
                    autoComplete="one-time-code" placeholder="Enter the code" value={otp}
                    onChange={e => { setOtp(e.target.value.replace(/\D/g, '').slice(0, 6)); setError(''); }} />
                </div>
                <span className="rp-hint">Sent to {mobile}.</span>
              </div>
            )}

            <button className="auth-submit" disabled={busy || (step === 1 && cooldown > 0) || (step === 2 && otp.length !== 6)}>
              {busy ? <><div className="spinner" /> Please wait…</>
                : step === 1 ? (cooldown > 0 ? `Wait ${cooldown}s` : 'Send OTP →')
                : 'Verify & continue →'}
            </button>
          </form>

          {step === 2 && (
            <>
              <button type="button" className="rp-link" onClick={requestOtp} disabled={busy || cooldown > 0}>
                {cooldown > 0 ? `Resend OTP in ${cooldown}s` : "Didn't get it? Resend OTP"}
              </button>
              <button type="button" className="rp-link" onClick={() => { setStep(1); setOtp(''); setError(''); }}>
                Wrong number? Change it
              </button>
            </>
          )}
        </div>
      </div>
    </>,
    document.body,
  );
}
