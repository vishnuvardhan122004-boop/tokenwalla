import { useState } from 'react';
import { Link } from 'react-router';
import API from '../services/api';
import { tenDigitMobile } from '../services/phone';
import { passwordComplaint } from '../services/password';
import useOtpCooldown from '../componets/useOtpCooldown';
import { SHOP_TYPES } from './ShopShell';

const EMPTY = { shop_type: 'stationery', shop_name: '', owner_name: '', mobile: '', password: '', address: '', city: '' };

export default function ShopRegister() {
  const [f, setF] = useState(EMPTY);
  const [otp, setOtp] = useState('');
  const [otpSent, setOtpSent] = useState(false);
  const [otpToken, setOtpToken] = useState('');
  const [verified, setVerified] = useState(false);
  const [cooldown, startCooldown] = useOtpCooldown();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState('');

  // Mobile digits only; no maxLength (it clips a paste before onChange, see services/phone.js).
  const set = e => setF(p => ({ ...p, [e.target.name]: e.target.name === 'mobile' ? tenDigitMobile(e.target.value) : e.target.value }));
  const fail = err => {
    const d = err?.response?.data;
    setError(d?.message || (d && Object.values(d).flat()[0]) || 'Something went wrong. Please try again.');
  };

  const requestOtp = async () => {
    if (!/^[6-9]\d{9}$/.test(f.mobile)) { setError('Enter a valid 10-digit mobile number.'); return; }
    setError('');
    try { const { data: sent } = await API.post('/auth/otp/request/', { mobile: f.mobile }); setOtpSent(true); startCooldown(sent?.retry_after); }
    catch (err) { fail(err); if (err?.response?.status === 429) startCooldown(err.response.data?.retry_after); }
  };

  const verifyOtp = async () => {
    try {
      const { data } = await API.post('/auth/otp/verify/', { mobile: f.mobile, otp });
      if (data.verified) { setVerified(true); setOtpToken(data.otp_token || ''); setError(''); }
      else setError('Invalid OTP. Please try again.');
    } catch { setError('Invalid OTP. Please try again.'); }
  };

  const submit = async e => {
    e.preventDefault();
    if (!verified) { setError('Please verify your mobile number first.'); return; }
    const missing = ['shop_name', 'owner_name', 'address', 'city'].some(k => !f[k].trim());
    if (missing) { setError('Please fill in every field.'); return; }
    const weak = passwordComplaint(f.password);
    if (weak) { setError(weak); return; }
    setBusy(true); setError('');
    try {
      const { data } = await API.post('/shops/register/', { ...f, otp_token: otpToken });
      setDone(data.message);
    } catch (err) { fail(err); } finally { setBusy(false); }
  };

  return (
    <div className="d-flex justify-content-center px-3 py-4" style={{ minHeight: '100vh', background: 'var(--gray-50, #F8FAFC)' }}>
      <div className="card shadow-sm w-100" style={{ maxWidth: 480, alignSelf: 'flex-start' }}>
        <div className="card-body p-4">
          {done ? (
            <div className="text-center py-3">
              <div style={{ fontSize: 40 }}><i className="bi bi-check-circle text-success" /></div>
              <p className="fw-semibold mt-2">{done}</p>
              <Link to="/login" className="btn btn-primary">Go to login</Link>
            </div>
          ) : (
            <form onSubmit={submit}>
              <h1 className="h4 fw-bold">Register your shop</h1>
              <p className="text-muted">Book doctor tokens for your customers and save ₹5 on every booking.</p>
              {error && <div className="alert alert-danger py-2" role="alert">{error}</div>}

              <div className="form-label mb-1" id="sr-type">Type of shop</div>
              <div className="btn-group w-100 mb-3" role="radiogroup" aria-labelledby="sr-type">
                {Object.entries(SHOP_TYPES).map(([k, name]) => [
                  <input key={k} id={`sr-type-${k}`} type="radio" className="btn-check" name="shop_type" value={k}
                    checked={f.shop_type === k} onChange={set} />,
                  <label key={`${k}-l`} htmlFor={`sr-type-${k}`} className="btn btn-outline-primary">{name}</label>,
                ])}
              </div>

              <label htmlFor="sr-shop" className="form-label mb-1">Shop name</label>
              <input id="sr-shop" className="form-control mb-3" name="shop_name" value={f.shop_name} onChange={set} />

              <label htmlFor="sr-owner" className="form-label mb-1">Owner name</label>
              <input id="sr-owner" className="form-control mb-3" name="owner_name" value={f.owner_name} onChange={set} />

              <label htmlFor="sr-mobile" className="form-label mb-1">Mobile</label>
              <div className="input-group mb-3">
                <input id="sr-mobile" className="form-control" type="tel" inputMode="numeric" name="mobile"
                  value={f.mobile} onChange={set} disabled={verified} placeholder="10-digit mobile" />
                {!verified && (
                  <button type="button" className="btn btn-outline-primary" onClick={requestOtp} disabled={cooldown > 0}>
                    {cooldown > 0 ? `Resend in ${cooldown}s` : otpSent ? 'Resend' : 'Get OTP'}
                  </button>
                )}
              </div>
              {otpSent && !verified && (
                <div className="input-group mb-3">
                  <input className="form-control" type="tel" inputMode="numeric" aria-label="OTP" placeholder="6-digit OTP"
                    value={otp} onChange={e => setOtp(e.target.value.replace(/\D/g, '').slice(0, 6))} />
                  <button type="button" className="btn btn-success" onClick={verifyOtp} disabled={otp.length !== 6}>Verify OTP</button>
                </div>
              )}
              {verified && <div className="text-success small mb-3"><i className="bi bi-check-circle me-1" />Mobile verified</div>}

              <label htmlFor="sr-pass" className="form-label mb-1">Password</label>
              <input id="sr-pass" className="form-control mb-3" type="password" name="password" value={f.password}
                onChange={set} placeholder="Min 6 chars, letters + numbers" autoComplete="new-password" />

              <label htmlFor="sr-address" className="form-label mb-1">Shop address</label>
              <textarea id="sr-address" className="form-control mb-3" rows={2} name="address" value={f.address} onChange={set} />

              <label htmlFor="sr-city" className="form-label mb-1">City</label>
              <input id="sr-city" className="form-control mb-4" name="city" value={f.city} onChange={set} />

              <button className="btn btn-primary w-100" disabled={busy}>{busy ? 'Registering…' : 'Register shop'}</button>
              <div className="text-center mt-3 small">Already registered? <Link to="/login">Log in</Link></div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
