import { useState } from 'react';
import { Link, useNavigate } from 'react-router';
import API from '../services/api';
import { tenDigitMobile } from '../services/phone';
import { authCSS } from './authStyles';
import useAuthKeyboard from './useAuthKeyboard';
import useOtpCooldown from './useOtpCooldown';
import RegisterPrompt from './RegisterPrompt';
import GoogleSignIn from './GoogleSignIn';
import SEO from './SEO';
import { staticSeo } from '../services/seoPages';

export default function Login() {
  const navigate = useNavigate();
  useAuthKeyboard();
  const [details,    setDetails]    = useState({ mobile: '', password: '' });
  const [loading,    setLoading]    = useState(false);
  const [otpLoading, setOtpLoading] = useState(false);
  const [otpSent,    setOtpSent]    = useState(false);
  const [showPass,   setShowPass]   = useState(false);
  const [error,      setError]      = useState('');
  const [cooldown,   startCooldown] = useOtpCooldown();
  // Open when the number typed has no account: offers to create one right here.
  const [signUp,     setSignUp]     = useState(false);

  // Mobile normalises through the shared helper; maxLength is deliberately
  // absent because it clips a paste before this runs (see services/phone.js),
  // which makes this filter the length cap too.
  const handleChange = e => setDetails(prev => ({
    ...prev,
    [e.target.name]: e.target.name === 'mobile' ? tenDigitMobile(e.target.value) : e.target.value,
  }));

  const requestOTP = async () => {
    if (!details.mobile) { setError('Enter mobile number first'); return; }
    if (!/^[6-9]\d{9}$/.test(details.mobile)) {
      setError('Enter a valid 10-digit mobile number');
      return;
    }

    setOtpLoading(true);
    setError('');

    try {
      // ── Step 1: Verify the account exists before sending an OTP ──────────
      const { data: check } = await API.post('/auth/check-mobile/', {
        mobile: details.mobile,
        type: 'patient',
      });

      if (!check.exists) {
        // A new patient: offer to create the account here, not a dead-end error.
        // No OTP is sent until they say yes inside the popup.
        setSignUp(true);
        return;
      }

      if (check.status === 'blocked') {
        setError('This account has been blocked. Please contact support.');
        return;
      }

      // ── Step 2: Account confirmed — send OTP ──────────────────────────────
      const { data: sent } = await API.post('/auth/otp/request/', { mobile: details.mobile });
      setOtpSent(true);
      startCooldown(sent?.retry_after);

    } catch (err) {
      setError(err?.response?.data?.message || 'OTP failed. Please try again.');
      // A 429 is the server's own 60s cooldown talking. Start the countdown
      // anyway, or the button stays live and the next tap sends for real.
      if (err?.response?.status === 429) startCooldown(err.response.data?.retry_after);
    } finally {
      setOtpLoading(false);
    }
  };

  // "No such account" and "wrong password" are both a 401 from /auth/login/, so
  // /auth/check-mobile/ (already public, and what Get OTP uses) says which. Any
  // failure here just means "not known to be new": the login error stands.
  const isUnregistered = async (mobile) => {
    if (!/^[6-9]\d{9}$/.test(mobile)) return false;
    try {
      const { data } = await API.post('/auth/check-mobile/', { mobile, type: 'patient' });
      return data.exists === false;
    } catch {
      return false;
    }
  };

  const finishLogin = (data) => {
    localStorage.setItem('access',  data.access);
    localStorage.setItem('refresh', data.refresh);
    localStorage.setItem('user',    JSON.stringify(data.user));
    // Staff who use Continue with Google here still belong on their dashboard.
    const role = data.user?.role;
    navigate(role === 'hospital' ? '/Hdashboard' : role === 'shop' ? '/shop' : '/alldoctor');
  };

  // Closing the popup lands back on the number, in case it was a typo.
  const closeSignUp = () => {
    setSignUp(false);
    document.getElementById('login-mobile')?.focus();
  };

  const submitHandler = async e => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      if (!details.mobile || !details.password) {
        // A new patient often types only their number and taps Sign In.
        if (await isUnregistered(details.mobile)) setSignUp(true);
        else setError('Enter your mobile and password / OTP');
        return;
      }
      const { data } = await API.post('/auth/login/', details);
      finishLogin(data);
    } catch (err) {
      if (err?.response?.status === 401 && await isUnregistered(details.mobile)) setSignUp(true);
      else setError(err?.response?.data?.message || 'Invalid credentials');
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <SEO {...staticSeo('/login')} noIndex={false} />
      <style>{authCSS}</style>
      <div className="auth-page">

        {/* Left */}
        <div className="auth-left">
          <div className="auth-left-grid" />
          <div className="auth-left-glow" />
          <div className="auth-left-content">
            <Link to="/" className="auth-brand">
              <div className="auth-brand-logo"><img src="/logo.png" alt="TokenWalla" /></div>
              <span className="auth-brand-name"><span className="accent">Token</span>walla</span>
            </Link>

            <div className="auth-panel-label">Patient Login</div>
            <h1 className="auth-panel-title">Welcome<br /><span className="accent">Back!</span></h1>
            <p className="auth-panel-sub">
              Log in to view your bookings, track your live queue position,
              and book new doctor appointments instantly.
            </p>

            <div className="auth-features">
              {[
                { icon: 'bi-ticket-perforated', title: 'Instant Token',       desc: 'Get your token immediately after booking'  },
                { icon: 'bi-geo-alt', title: 'Live Queue Tracking', desc: 'Know your exact position in the queue'      },
                { icon: 'bi-shield-lock', title: 'Secure & Private',    desc: 'Your data is encrypted and never shared'    },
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

        {/* Right */}
        <div className="auth-right">
          <div className="auth-form-title">Sign In</div>
          <div className="auth-form-sub">Enter your mobile number to continue</div>

          {error && (
            <div className="auth-alert-error">
              <span><i className="bi bi-exclamation-triangle me-1" /></span> {error}
            </div>
          )}

          <form onSubmit={submitHandler}>
            <div className="auth-field">
              <label htmlFor="login-mobile" className="auth-field-label">Mobile Number</label>
              <div className="auth-input-wrap">
                <span className="auth-input-icon"><i className="bi bi-phone me-1" /></span>
                <input id="login-mobile"
                  className="auth-input"
                  type="text"
                  inputMode="numeric"
                  autoComplete="tel-national"
                  name="mobile"
                  placeholder="10-digit mobile number"
                  value={details.mobile}
                  onChange={handleChange}
                />
              </div>
            </div>

            <div className="auth-field">
              <label htmlFor="login-password" className="auth-field-label">Password / OTP</label>
              <div className="auth-otp-row">
                <div className="auth-input-wrap">
                  <span className="auth-input-icon"><i className="bi bi-key me-1" /></span>
                  <input id="login-password"
                    className="auth-input has-eye"
                    type={showPass ? 'text' : 'password'}
                    name="password"
                    placeholder={otpSent ? 'Enter OTP sent to your mobile' : 'Password or OTP'}
                    value={details.password}
                    onChange={handleChange}
                  />
                  <button
                    type="button"
                    className="auth-eye"
                    onClick={() => setShowPass(p => !p)}
                    aria-label={showPass ? 'Hide password' : 'Show password'}
                  >
                    <i className={`bi ${showPass ? "bi-eye-slash" : "bi-eye"}`} />
                  </button>
                </div>
                <button
                  type="button"
                  className="auth-otp-btn"
                  onClick={requestOTP}
                  disabled={otpLoading || cooldown > 0}
                >
                  {otpLoading ? '...' : cooldown > 0 ? `Resend in ${cooldown}s` : otpSent ? 'Resend' : 'Get OTP'}
                </button>
              </div>
              {otpSent && <span className="otp-hint">✓ OTP sent to {details.mobile}</span>}
            </div>

            <button className="auth-submit" disabled={loading}>
              {loading ? <><div className="spinner" /> Signing in...</> : 'Sign In →'}
            </button>
          </form>

          <div style={{ textAlign: 'right', marginTop: 8 }}>
            <Link to="/forgot-password" style={{ fontSize: 13, color: 'var(--blue-600)' }}>
              Forgot Password?
            </Link>
          </div>

          <div className="auth-divider">or</div>

          <GoogleSignIn onSignedIn={finishLogin} />

          <div className="auth-switch" style={{ marginTop: 16 }}>
            Don't have an account? <Link to="/profilecreate">Create one free →</Link>
          </div>

          <div style={{ marginTop: 16, textAlign: 'center', fontSize: 13, color: 'var(--gray-400)' }}>
            Stationery or medical shop?{' '}
            <Link to="/shop/register" style={{ color: 'var(--blue-600)', fontWeight: 600, textDecoration: 'none' }}>
              Register here
            </Link>
          </div>

          <div style={{ marginTop: 28, paddingTop: 20, borderTop: '1px solid var(--blue-50)', textAlign: 'center' }}>
            <span style={{ fontSize: 13, color: 'var(--gray-400)' }}>
              Are you a hospital?{' '}
              <Link to="/Hlogin" style={{ color: 'var(--blue-600)', fontWeight: 600, textDecoration: 'none' }}>
                Hospital Login →
              </Link>
            </span>
          </div>
        </div>
      </div>

      {signUp && (
        <RegisterPrompt mobile={details.mobile} onClose={closeSignUp} onRegistered={finishLogin} />
      )}
    </>
  );
}