import { useState } from 'react';
import { NAME_RE } from '../services/personName';
import { Link, useNavigate } from 'react-router';
import API from '../services/api';
import { tenDigitMobile } from '../services/phone';
import { passwordComplaint } from '../services/password';
import { authCSS } from './authStyles';
import useAuthKeyboard from './useAuthKeyboard';
import useOtpCooldown from './useOtpCooldown';
import GoogleSignIn from './GoogleSignIn';
import SEO from './SEO';
import { staticSeo } from '../services/seoPages';

export default function Profilecreate() {
  const navigate = useNavigate();
  useAuthKeyboard();
  const [user,        setUser]        = useState({ name: '', mobile: '', password: '', confirmPassword: '' });
  const [showPass,    setShowPass]    = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [errors,      setErrors]      = useState({});
  const [loading,     setLoading]     = useState(false);
  const [otpSent,     setOtpSent]     = useState(false);
  const [cooldown,    startCooldown] = useOtpCooldown();
  const [otpLoading,  setOtpLoading]  = useState(false);
  const [otp,         setOtp]         = useState('');
  const [otpVerified, setOtpVerified] = useState(false);
  const [otpToken,    setOtpToken]    = useState('');
  const [globalError, setGlobalError] = useState('');

  const changeUser = (e) => {
    const { name, value } = e.target;
    // Mobile normalises through the shared helper; maxLength is deliberately
    // absent because it clips a paste before this runs (see services/phone.js),
    // which makes this filter the length cap too.
    const v = name === 'mobile' ? tenDigitMobile(value) : value.trimStart();
    setUser(prev => ({ ...prev, [name]: v }));
    setErrors(prev => ({ ...prev, [name]: '' }));
  };

  const validate = () => {
    let errs = {};
    // Any language's letters, dots and initials (ROADMAP 102): "K. Ramesh", Telugu names.
    if (!NAME_RE.test(user.name.trim()))
      errs.name = 'Enter your full name';
    if (!/^[6-9]\d{9}$/.test(user.mobile.trim()))
      errs.mobile = 'Enter a valid 10-digit Indian mobile number';
    // The rule lives in services/password.js, shared with the login page's
    // sign-up popup. CommonPasswordValidator (a large word list) and the
    // mobile/name similarity check are NOT duplicated there — the server's
    // rejection message is shown (see submitHandler), so a round trip still
    // ends with the real reason instead of a guess.
    const passwordProblem = passwordComplaint(user.password);
    if (passwordProblem) errs.password = passwordProblem;
    if (user.password !== user.confirmPassword)
      errs.confirmPassword = 'Passwords do not match';
    setErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const requestOTP = async () => {
    if (!/^[6-9]\d{9}$/.test(user.mobile.trim())) {
      setErrors(prev => ({ ...prev, mobile: 'Enter valid mobile first' }));
      return;
    }
    setOtpLoading(true); setGlobalError('');
    try {
      const { data: sent } = await API.post('/auth/otp/request/', { mobile: user.mobile });
      setOtpSent(true);
      startCooldown(sent?.retry_after);
    } catch (err) {
      setGlobalError(err?.response?.data?.message || 'OTP failed. Try again.');
      if (err?.response?.status === 429) startCooldown(err.response.data?.retry_after);
    } finally { setOtpLoading(false); }
  };

  const verifyOTP = async () => {
    try {
      const { data } = await API.post('/auth/otp/verify/', { mobile: user.mobile, otp });
      if (data.verified) { setOtpVerified(true); setOtpToken(data.otp_token || ''); }
      else { setGlobalError('Invalid OTP. Please try again.'); }
    } catch { setGlobalError('Invalid OTP. Please try again.'); }
  };

  const submitHandler = async (e) => {
    e.preventDefault();
    if (!otpVerified) { setGlobalError('Please verify your mobile number first'); return; }
    if (!validate()) return;
    setLoading(true); setGlobalError('');
    try {
      const { data } = await API.post('/auth/register/', {
        name:      user.name.trim(),
        mobile:    user.mobile.trim(),
        password:  user.password,
        otp_token: otpToken,
      });
      localStorage.setItem('access',  data.access);
      localStorage.setItem('refresh', data.refresh);
      localStorage.setItem('user',    JSON.stringify(data.user));
      navigate('/alldoctor');
      window.location.reload();
    } catch (err) {
      const errData = err?.response?.data;
      // RegisterSerializer.validate() raises a field-keyed DRF error
      // ({password: [...]}) for a server-side password-strength rejection
      // (too common / all-numeric / too similar to the mobile number) — not
      // the {message} shape every other auth endpoint uses. Missing this
      // meant a rejected password fell straight to the generic fallback
      // below, hiding the real reason the server already computed.
      if (errData?.mobile) setErrors(prev => ({ ...prev, mobile: errData.mobile[0] }));
      else if (errData?.password) setErrors(prev => ({ ...prev, password: errData.password[0] }));
      else setGlobalError(errData?.message || 'Registration failed. Try again.');
    } finally { setLoading(false); }
  };

  const step = otpVerified ? 3 : otpSent ? 2 : 1;

  return (                                  
    <>
      {/* SEO is the FIRST thing inside return() */}
      <SEO {...staticSeo('/profilecreate')} />

      <style>{authCSS}</style>
      <div className="auth-page">

        {/* ── LEFT ── */}
        <div className="auth-left">
          <div className="auth-left-glow" />
          <div className="auth-left-content">
            <Link to="/" className="auth-brand">
              <div className="auth-brand-logo"><img src="/logo.png" alt="TokenWalla" /></div>
              <span className="auth-brand-name"><span className="accent">Token</span>walla</span>
            </Link>

            <div className="auth-panel-label">Create Account</div>
            <h1 className="auth-panel-title">
              Join<br /><span className="accent">TokenWalla</span>
            </h1>
            <p className="auth-panel-sub">
              Create your free account and start booking doctor appointments with digital tokens — no more long queues.
            </p>

            <div className="auth-features">
              {[
                { icon: 'bi-1-circle', title: 'Enter your details',    desc: 'Name, mobile number and password'           },
                { icon: 'bi-2-circle', title: 'Verify mobile via OTP', desc: "We'll send a 6-digit code to your number"   },
                { icon: 'bi-3-circle', title: 'Start booking',         desc: 'Find doctors and book your first appointment' },
              ].map((f, i) => (
                <div className="auth-feature" key={i}>
                  <div className="auth-feature-icon"><i className={`bi ${f.icon}`} /></div>
                  <div>
                    <div className="auth-feature-title">{f.title}</div>
                    <div className="auth-feature-desc">{f.desc}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* ── RIGHT ── */}
        <div className="auth-right">
          <div className="auth-progress">
            {[1,2,3].map(n => (
              <div key={n} className={`auth-progress-step ${n < step ? 'done' : n === step ? 'active' : ''}`} />
            ))}
          </div>

          <div className="auth-form-title">Create Account</div>
          <div className="auth-form-sub">
            {step === 1 && 'Fill in your details to get started'}
            {step === 2 && `Enter the OTP sent to ${user.mobile}`}
            {step === 3 && 'Mobile verified — set your password'}
          </div>

          {globalError && (
            <div className="auth-alert-error"><span><i className="bi bi-exclamation-triangle me-1" /></span> {globalError}</div>
          )}

          <form onSubmit={submitHandler}>

            <div className="auth-field">
              <label htmlFor="signup-name" className="auth-field-label">Full Name</label>
              <div className="auth-input-wrap">
                <span className="auth-input-icon"><i className="bi bi-person-circle me-1" /></span>
                <input id="signup-name"
                  className={`auth-input ${errors.name ? 'has-error' : ''}`}
                  type="text" name="name" placeholder="Your full name"
                  value={user.name} onChange={changeUser}
                />
              </div>
              {errors.name && <span className="auth-field-error">{errors.name}</span>}
            </div>

            <div className="auth-field">
              <label htmlFor="signup-mobile" className="auth-field-label">Mobile Number</label>
              <div className="auth-otp-row">
                <div className="auth-input-wrap">
                  <span className="auth-input-icon"><i className="bi bi-phone me-1" /></span>
                  <input id="signup-mobile"
                    className={`auth-input ${errors.mobile ? 'has-error' : ''}`}
                    type="text" inputMode="numeric" autoComplete="tel" name="mobile" placeholder="10-digit mobile"
                    value={user.mobile} onChange={changeUser}
                    disabled={otpVerified}
                  />
                </div>
                {!otpVerified && (
                  <button type="button" className="auth-otp-btn" onClick={requestOTP} disabled={otpLoading || cooldown > 0}>
                    {otpLoading ? '...' : cooldown > 0 ? `Resend in ${cooldown}s` : otpSent ? 'Resend' : 'Get OTP'}
                  </button>
                )}
              </div>
              {errors.mobile && <span className="auth-field-error">{errors.mobile}</span>}
            </div>

            {otpSent && !otpVerified && (
              <div className="auth-field">
                <label className="auth-field-label">Enter OTP</label>
                <div className="auth-input-wrap">
                  <span className="auth-input-icon"><i className="bi bi-123 me-1" /></span>
                  <input
                    className="auth-input" type="text" inputMode="numeric" autoComplete="one-time-code" placeholder="6-digit OTP"
                    value={otp} onChange={e => setOtp(e.target.value.replace(/\D/g, '').slice(0, 6))}
                  />
                </div>
                <button
                  type="button"
                  style={{
                    width:'100%', padding:'11px', marginTop:8, borderRadius:11,
                    border:'1px solid var(--color-success-border)',
                    background:'var(--color-success-bg)', color:'var(--color-success-text)',
                    fontFamily:'DM Sans,sans-serif', fontSize:14, fontWeight:600,
                    cursor: otp.length === 6 ? 'pointer' : 'not-allowed',
                    opacity: otp.length === 6 ? 1 : 0.5, transition:'all 0.15s',
                  }}
                  onClick={verifyOTP}
                  disabled={otp.length !== 6}
                >
                  Verify OTP →
                </button>
              </div>
            )}

            {otpVerified && (
              <div className="auth-verified" style={{ marginBottom:14 }}>
                <span style={{ fontSize:18 }}><i className="bi bi-check-circle me-1" /></span>
                Mobile verified — {user.mobile}
              </div>
            )}

            <div className="auth-field">
              <label htmlFor="signup-password" className="auth-field-label">Password</label>
              <div className="auth-input-wrap">
                <span className="auth-input-icon"><i className="bi bi-key me-1" /></span>
                <input id="signup-password"
                  className={`auth-input has-eye ${errors.password ? 'has-error' : ''}`}
                  type={showPass ? 'text' : 'password'} name="password"
                  placeholder="Min 6 chars, letters + numbers"
                  value={user.password} onChange={changeUser}
                />
                <button
                  type="button" className="auth-eye"
                  onClick={() => setShowPass(p => !p)}
                  aria-label={showPass ? 'Hide password' : 'Show password'}
                >
                  <i className={`bi ${showPass ? "bi-eye-slash" : "bi-eye"}`} />
                </button>
              </div>
              {errors.password && <span className="auth-field-error">{errors.password}</span>}
            </div>

            <div className="auth-field">
              <label htmlFor="signup-confirmPassword" className="auth-field-label">Confirm Password</label>
              <div className="auth-input-wrap">
                <span className="auth-input-icon"><i className="bi bi-lock me-1" /></span>
                <input id="signup-confirmPassword"
                  className={`auth-input has-eye ${errors.confirmPassword ? 'has-error' : ''}`}
                  type={showConfirm ? 'text' : 'password'} name="confirmPassword"
                  placeholder="Repeat your password"
                  value={user.confirmPassword} onChange={changeUser}
                />
                <button
                  type="button" className="auth-eye"
                  onClick={() => setShowConfirm(p => !p)}
                  aria-label={showConfirm ? 'Hide password' : 'Show password'}
                >
                  <i className={`bi ${showConfirm ? "bi-eye-slash" : "bi-eye"}`} />
                </button>
              </div>
              {errors.confirmPassword && <span className="auth-field-error">{errors.confirmPassword}</span>}
            </div>

            <button className="auth-submit" disabled={loading}>
              {loading ? <><div className="spinner" /> Creating account…</> : 'Create Account →'}
            </button>
          </form>

          <div className="auth-divider">or</div>
          <GoogleSignIn onSignedIn={(data) => {
            localStorage.setItem('access',  data.access);
            localStorage.setItem('refresh', data.refresh);
            localStorage.setItem('user',    JSON.stringify(data.user));
            navigate(data.user?.role === 'hospital' ? '/Hdashboard' : '/alldoctor');
            window.location.reload();
          }} />
          <div className="auth-switch" style={{ marginTop: 16 }}>
            Already have an account? <Link to="/login">Sign in →</Link>
          </div>
        </div>
      </div>
    </>
  );
}