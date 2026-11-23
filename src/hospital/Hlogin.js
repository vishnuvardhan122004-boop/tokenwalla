import { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router';
import API from '../services/api';
import { tenDigitMobile } from '../services/phone';
import { authCSS } from '../componets/authStyles';
import useAuthKeyboard from '../componets/useAuthKeyboard';
import useOtpCooldown from '../componets/useOtpCooldown';
import GoogleSignIn from '../componets/GoogleSignIn';

export default function Hlogin() {
  const navigate = useNavigate();
  useAuthKeyboard();

  // Already signed in as a hospital? Skip the login page.
  useEffect(() => {
    try {
      const user = JSON.parse(localStorage.getItem('user') || 'null');
      if (user?.role === 'hospital' && localStorage.getItem('access')) {
        navigate('/Hdashboard', { replace: true });
      }
    } catch { /* ignore malformed storage */ }
  }, [navigate]);

  const [details,    setDetails]    = useState({ mobile: '', password: '' });
  const [loading,    setLoading]    = useState(false);
  const [otpLoading, setOtpLoading] = useState(false);
  const [otpSent,    setOtpSent]    = useState(false);
  const [showPass,   setShowPass]   = useState(false);
  const [error,      setError]      = useState('');
  const [cooldown,   startCooldown] = useOtpCooldown();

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
      // ── Step 1: Verify the hospital account exists before sending OTP ─────
      const { data: check } = await API.post('/auth/check-mobile/', {
        mobile: details.mobile,
        type: 'hospital',
      });

      if (!check.exists) {
        setError('This mobile is not registered as a hospital or scanning centre. Please register first.');
        return;
      }

      if (check.status === 'pending') {
        setError('Your hospital registration is under review. Please wait for admin approval.');
        return;
      }

      if (check.status === 'rejected') {
        setError('Your hospital registration was not approved. Please contact support at support@tokenwalla.com.');
        return;
      }

      // ── Step 2: Account confirmed and active — send OTP ───────────────────
      const { data: sent } = await API.post('/auth/otp/request/', { mobile: details.mobile });
      setOtpSent(true);
      startCooldown(sent?.retry_after);

    } catch (err) {
      setError(err?.response?.data?.message || 'OTP failed. Please try again.');
      if (err?.response?.status === 429) startCooldown(err.response.data?.retry_after);
    } finally {
      setOtpLoading(false);
    }
  };

  const submitHandler = async e => {
    e.preventDefault();
    if (!details.mobile || !details.password) {
      setError('Enter mobile & password / OTP');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const { data } = await API.post('/hospitals/login/', details);
      localStorage.clear();
      localStorage.setItem('access',  data.access);
      localStorage.setItem('refresh', data.refresh);
      localStorage.setItem('user',    JSON.stringify(data.user));
      navigate('/Hdashboard');
    } catch (err) {
      setError(err?.response?.data?.message || 'Invalid credentials');
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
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

            <div className="auth-panel-label">Hospital Login</div>
            <h1 className="auth-panel-title">Manage Your<br /><span className="accent">Hospital Queue</span></h1>
            <p className="auth-panel-sub">
              Log in to manage your doctors, view the live patient queue,
              and keep your hospital running smoothly.
            </p>

            <div className="auth-features">
              {[
                { icon: '🏥', title: 'Queue Management',   desc: 'View and manage waiting, in-progress & completed patients' },
                { icon: '👨‍⚕️', title: 'Doctor Management', desc: 'Add doctors, set slots and manage availability'             },
                { icon: '📊', title: 'Live Dashboard',     desc: 'Real-time stats updated every 10 seconds'                   },
              ].map((f, i) => (
                <div className="auth-feature" key={i}>
                  <div className="auth-feature-icon">{f.icon}</div>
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
          <div className="auth-form-title">Hospital Sign In</div>
          <div className="auth-form-sub">Enter your registered mobile to continue</div>

          {error && <div className="auth-alert-error"><span>⚠️</span> {error}</div>}

          <form onSubmit={submitHandler}>
            <div className="auth-field">
              <label htmlFor="hlogin-mobile" className="auth-field-label">Mobile Number</label>
              <div className="auth-input-wrap">
                <span className="auth-input-icon">📱</span>
                <input id="hlogin-mobile"
                  className="auth-input"
                  type="text"
                  name="mobile"
                  placeholder="Registered mobile number"
                  value={details.mobile}
                  onChange={handleChange}
                />
              </div>
            </div>

            <div className="auth-field">
              <label htmlFor="hlogin-password" className="auth-field-label">Password / OTP</label>
              <div className="auth-otp-row">
                <div className="auth-input-wrap">
                  <span className="auth-input-icon">🔑</span>
                  <input id="hlogin-password"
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
                    {showPass ? '🙈' : '👁️'}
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
            <Link to="/Hforgot-password" style={{ fontSize: 13, color: 'var(--blue-600)' }}>
              Forgot Password?
            </Link>
          </div>

          <div className="auth-divider">or</div>

          <GoogleSignIn
            audience="hospital"
            onSignedIn={(data) => {
              // A patient's Google account used on the hospital page is not a
              // hospital session: don't store it as one.
              if (data.user?.role !== 'hospital') {
                setError('That Google account is a patient account. Use Patient Login instead.');
                return;
              }
              localStorage.clear();
              localStorage.setItem('access',  data.access);
              localStorage.setItem('refresh', data.refresh);
              localStorage.setItem('user',    JSON.stringify(data.user));
              navigate('/Hdashboard');
            }}
          />

          <div className="auth-switch" style={{ marginTop: 16 }}>
            New hospital? <Link to="/Husercreate">Register here →</Link>
          </div>
          <div className="auth-switch" style={{ marginTop: 6 }}>
            New scanning centre? <Link to="/Husercreate?kind=SCAN_CENTER">Register here →</Link>
          </div>
          <div className="auth-switch" style={{ marginTop: 6 }}>
            New blood centre? <Link to="/Husercreate?kind=BLOOD_CENTER">Register here →</Link>
          </div>

          <div style={{ marginTop: 28, paddingTop: 20, borderTop: '1px solid var(--blue-50)', textAlign: 'center' }}>
            <span style={{ fontSize: 13, color: 'var(--gray-400)' }}>
              Are you a patient?{' '}
              <Link to="/login" style={{ color: 'var(--blue-600)', fontWeight: 600, textDecoration: 'none' }}>
                Patient Login →
              </Link>
            </span>
          </div>
        </div>
      </div>
    </>
  );
}