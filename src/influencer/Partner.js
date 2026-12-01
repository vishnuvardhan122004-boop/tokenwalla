import { useCallback, useEffect, useState } from 'react';
import API from '../services/api';
import { tenDigitMobile } from '../services/phone';
import { passwordComplaint } from '../services/password';
import useOtpCooldown from '../componets/useOtpCooldown';
import SEO from '../componets/SEO';

/**
 * /partner — the private page TokenWalla shares with influencers (ROADMAP 81).
 * Not in any menu or the sitemap, and noindex. One page does it all: sign up
 * (or log in), say where to be paid, then see the code and the numbers. The
 * server decides everything; this only asks and shows.
 */

const inr = (v) => Number(v || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const errText = (err) => {
  const d = err?.response?.data;
  return d?.message || (d && Object.values(d).flat()[0]) || 'Something went wrong. Please try again.';
};
const STATUS_LABEL = { CONFIRMED: 'Booked', PENDING: 'Booked', IN_PROGRESS: 'Booked', ON_HOLD: 'Booked',
  COMPLETED: 'Completed', CANCELLED: 'Cancelled', NO_SHOW: 'No-show' };

function Shell({ children }) {
  return (
    <div className="d-flex justify-content-center px-3 py-4" style={{ minHeight: '100vh', background: 'var(--gray-50, #F8FAFC)' }}>
      <SEO title="TokenWalla creators" noIndex />
      <div className="card shadow-sm w-100" style={{ maxWidth: 520, alignSelf: 'flex-start' }}>
        <div className="card-body p-4">{children}</div>
      </div>
    </div>
  );
}

function PayoutFields({ f, set }) {
  return (
    <>
      <label htmlFor="pt-upi" className="form-label mb-1">UPI ID</label>
      <input id="pt-upi" className="form-control mb-3" name="upi_id" value={f.upi_id} onChange={set}
        placeholder="name@bank" autoCapitalize="none" />
      <label htmlFor="pt-bank" className="form-label mb-1">Or bank details</label>
      <textarea id="pt-bank" className="form-control mb-3" rows={2} name="bank_details" value={f.bank_details}
        onChange={set} placeholder="Name, account number, IFSC" />
    </>
  );
}

function Join({ onDone, loggedIn }) {
  const [mode, setMode] = useState(loggedIn ? 'apply' : 'new');
  const [f, setF] = useState({ name: '', mobile: '', password: '', instagram_id: '', upi_id: '', bank_details: '' });
  const [otp, setOtp] = useState('');
  const [otpSent, setOtpSent] = useState(false);
  const [otpToken, setOtpToken] = useState('');
  const [verified, setVerified] = useState(false);
  const [cooldown, startCooldown] = useOtpCooldown();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const set = (e) => setF((p) => ({ ...p, [e.target.name]: e.target.name === 'mobile' ? tenDigitMobile(e.target.value) : e.target.value }));

  const signIn = async (mobile, password) => {
    const { data } = await API.post('/auth/login/', { mobile, password });
    localStorage.setItem('access', data.access);
    localStorage.setItem('refresh', data.refresh);
    localStorage.setItem('user', JSON.stringify(data.user));
  };

  const requestOtp = async () => {
    if (!/^[6-9]\d{9}$/.test(f.mobile)) { setError('Enter a valid 10-digit mobile number.'); return; }
    setError('');
    try { const { data: sent } = await API.post('/auth/otp/request/', { mobile: f.mobile }); setOtpSent(true); startCooldown(sent?.retry_after); }
    catch (err) { setError(errText(err)); if (err?.response?.status === 429) startCooldown(err.response.data?.retry_after); }
  };
  const verifyOtp = async () => {
    try {
      const { data } = await API.post('/auth/otp/verify/', { mobile: f.mobile, otp });
      if (data.verified) { setVerified(true); setOtpToken(data.otp_token || ''); setError(''); }
      else setError('Invalid OTP. Please try again.');
    } catch { setError('Invalid OTP. Please try again.'); }
  };

  const submit = async (e) => {
    e.preventDefault();
    setError('');
    const details = { instagram_id: f.instagram_id, upi_id: f.upi_id, bank_details: f.bank_details };
    if (mode === 'login') {
      setBusy(true);
      try { await signIn(f.mobile, f.password); onDone(); }
      catch (err) { setError(err?.response?.data?.message || 'Wrong mobile or password.'); }
      finally { setBusy(false); }
      return;
    }
    if (mode === 'new') {
      if (!f.name.trim()) { setError('Please enter your name.'); return; }
      if (!verified) { setError('Please verify your mobile number first.'); return; }
      const weak = passwordComplaint(f.password);
      if (weak) { setError(weak); return; }
    }
    setBusy(true);
    try {
      if (mode === 'new') {
        await API.post('/influencers/register/', { ...details, name: f.name, mobile: f.mobile, password: f.password, otp_token: otpToken });
        await signIn(f.mobile, f.password);
      } else {
        await API.post('/influencers/apply/', details);
      }
      onDone();
    } catch (err) { setError(errText(err)); } finally { setBusy(false); }
  };

  return (
    <form onSubmit={submit}>
      <h1 className="h4 fw-bold">Earn with TokenWalla</h1>
      <p className="text-muted">
        Share your code. When a patient books with your code, they save ₹5, and you earn ₹5 once the visit is done.
      </p>
      {!loggedIn && (
        <div className="btn-group w-100 mb-3" role="group" aria-label="Account">
          <button type="button" className={`btn ${mode === 'new' ? 'btn-primary' : 'btn-outline-primary'}`} onClick={() => setMode('new')}>New to TokenWalla</button>
          <button type="button" className={`btn ${mode === 'login' ? 'btn-primary' : 'btn-outline-primary'}`} onClick={() => setMode('login')}>I have an account</button>
        </div>
      )}
      {error && <div className="alert alert-danger py-2" role="alert">{error}</div>}

      {mode === 'new' && (
        <>
          <label htmlFor="pt-name" className="form-label mb-1">Your name</label>
          <input id="pt-name" className="form-control mb-3" name="name" value={f.name} onChange={set} />
        </>
      )}
      {mode !== 'apply' && (
        <>
          <label htmlFor="pt-mobile" className="form-label mb-1">Mobile</label>
          <div className="input-group mb-3">
            <input id="pt-mobile" className="form-control" type="tel" inputMode="numeric" name="mobile" value={f.mobile}
              onChange={set} disabled={mode === 'new' && verified} placeholder="10-digit mobile" />
            {mode === 'new' && !verified && (
              <button type="button" className="btn btn-outline-primary" onClick={requestOtp} disabled={cooldown > 0}>
                {cooldown > 0 ? `Resend in ${cooldown}s` : otpSent ? 'Resend' : 'Get OTP'}
              </button>
            )}
          </div>
          {mode === 'new' && otpSent && !verified && (
            <div className="input-group mb-3">
              <input className="form-control" type="tel" inputMode="numeric" aria-label="OTP" placeholder="6-digit OTP"
                value={otp} onChange={(e) => setOtp(e.target.value.replace(/\D/g, '').slice(0, 6))} />
              <button type="button" className="btn btn-success" onClick={verifyOtp} disabled={otp.length !== 6}>Verify OTP</button>
            </div>
          )}
          {mode === 'new' && verified && <div className="text-success small mb-3"><i className="bi bi-check-circle me-1" />Mobile verified</div>}
          <label htmlFor="pt-pass" className="form-label mb-1">Password</label>
          <input id="pt-pass" className="form-control mb-3" type="password" name="password" value={f.password} onChange={set}
            placeholder={mode === 'new' ? 'Min 6 chars, letters + numbers' : ''} autoComplete={mode === 'new' ? 'new-password' : 'current-password'} />
        </>
      )}
      {mode !== 'login' && (
        <>
          <label htmlFor="pt-insta" className="form-label mb-1">Instagram ID</label>
          <input id="pt-insta" className="form-control mb-3" name="instagram_id" value={f.instagram_id} onChange={set}
            placeholder="yourname" autoCapitalize="none" />
          <PayoutFields f={f} set={set} />
        </>
      )}
      <button className="btn btn-primary w-100" disabled={busy}>
        {busy ? 'Please wait…' : mode === 'login' ? 'Log in' : 'Apply'}
      </button>
    </form>
  );
}

// Pick your own code, live at once. The server holds every rule (4–12 letters
// and numbers, not taken, no blocked words); old codes keep working.
function ChangeCode({ me, reload }) {
  const [open, setOpen] = useState(false);
  const [code, setCode] = useState('');
  const [msg, setMsg] = useState('');
  const [busy, setBusy] = useState(false);
  const save = async (e) => {
    e.preventDefault();
    if (!code.trim() || busy) return;
    setBusy(true); setMsg('');
    try {
      await API.post('/influencers/me/code/', { code });
      setOpen(false); setCode(''); reload();
    } catch (err) { setMsg(errText(err)); }
    setBusy(false);
  };
  const old = me.old_codes || [];
  return (
    <div className="mt-2">
      {old.length > 0 && <div className="small text-muted">Your old {old.length > 1 ? 'codes still work' : 'code still works'}: {old.join(', ')}</div>}
      {open ? (
        <form onSubmit={save} className="mt-2 text-start">
          <label htmlFor="pt-code" className="form-label mb-1 small">New code (4 to 12 letters and numbers)</label>
          <div className="d-flex gap-2">
            <input id="pt-code" className="form-control" value={code} autoCapitalize="characters"
              onChange={(e) => setCode(e.target.value.toUpperCase())} placeholder="e.g. SITA2026" />
            <button className="btn btn-primary" disabled={busy || !code.trim()}>{busy ? 'Saving…' : 'Save'}</button>
          </div>
          <button type="button" className="btn btn-link btn-sm px-0" onClick={() => { setOpen(false); setMsg(''); }}>Cancel</button>
          {msg && <div className="small text-danger" role="alert">{msg}</div>}
        </form>
      ) : (
        <button type="button" className="btn btn-link btn-sm" onClick={() => setOpen(true)}>Change code</button>
      )}
    </div>
  );
}

function Dashboard({ me, reload, logout }) {
  const [f, setF] = useState({ upi_id: me.upi_id, bank_details: me.bank_details });
  const [msg, setMsg] = useState('');
  const [copied, setCopied] = useState(false);
  const s = me.stats;
  const set = (e) => setF((p) => ({ ...p, [e.target.name]: e.target.value }));
  const save = async (e) => {
    e.preventDefault();
    try { await API.patch('/influencers/me/', f); setMsg('Saved.'); reload(); }
    catch (err) { setMsg(errText(err)); }
  };
  const copy = async () => {
    try { await navigator.clipboard.writeText(me.code); setCopied(true); } catch { /* the code is on screen */ }
  };
  const banner = {
    pending: ['warning', 'We are checking your Instagram. Your code starts working once you are approved.'],
    rejected: ['danger', 'Sorry, we could not approve this account.'],
  }[me.status];

  return (
    <>
      <div className="d-flex justify-content-between align-items-start">
        <h1 className="h4 fw-bold">Your dashboard</h1>
        <button type="button" className="btn btn-link btn-sm" onClick={logout}>Log out</button>
      </div>
      <p className="text-muted mb-3">@{me.instagram_id}</p>
      {banner && <div className={`alert alert-${banner[0]} py-2`} role="status">{banner[1]}</div>}
      {me.status === 'pending' && (
        <div className="border rounded p-3 text-center mb-3">
          <div className="text-muted small">Your promo code (works once you are approved)</div>
          <div className="fs-4 fw-bold" style={{ letterSpacing: 2 }}>{me.code}</div>
          <ChangeCode me={me} reload={reload} />
        </div>
      )}
      {me.status === 'active' && (
        <>
          <div className="border rounded p-3 text-center mb-3">
            <div className="text-muted small">Your promo code</div>
            <div className="fs-2 fw-bold" style={{ letterSpacing: 2 }}>{me.code}</div>
            <button type="button" className="btn btn-outline-primary btn-sm mt-1" onClick={copy}>{copied ? 'Copied' : 'Copy code'}</button>
            {!me.codes_live && <div className="small text-muted mt-2">Codes start working very soon.</div>}
            <ChangeCode me={me} reload={reload} />
          </div>
          <div className="row g-2 mb-3 text-center">
            {[['Bookings with your code', s.bookings], ['Visits done', s.completed],
              ['Earned', `₹${inr(s.earned)}`], ['To be paid', `₹${inr(s.owed)}`],
              ['Coming (visits not done yet)', `₹${inr(s.coming)}`]].map(([label, value], i) => (
              <div className={i === 4 ? 'col-12' : 'col-6'} key={label}>
                <div className="border rounded p-2"><div className="fw-bold fs-5">{value}</div><div className="small text-muted">{label}</div></div>
              </div>
            ))}
          </div>
          <p className="small text-muted">
            {me.code_uses > 1
              ? `You earn ₹${inr(me.commission)} for each completed visit booked with your code, up to ${me.code_uses} per patient. `
              : `You earn ₹${inr(me.commission)} for each patient's first visit that is completed. `}{s.waiting > 0 && `${s.waiting} booked, waiting for the visit. `}
            We pay by UPI or bank once you have ₹{inr(me.min_payout)} to be paid. Paid so far: ₹{inr(s.paid)}.
          </p>
          {me.recent.length > 0 && (
            <ul className="list-group mb-3">
              {me.recent.map((r, i) => (
                <li className="list-group-item d-flex justify-content-between" key={i}>
                  <span>{r.date} · {STATUS_LABEL[r.status] || r.status}</span>
                  <span>{Number(r.earned) > 0 ? `+₹${inr(r.earned)}` : '—'}</span>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
      <form onSubmit={save}>
        <h2 className="h6 fw-bold">Where we pay you</h2>
        <PayoutFields f={f} set={set} />
        <button className="btn btn-outline-primary w-100">Save payout details</button>
        {msg && <div className="small mt-2" role="status">{msg}</div>}
      </form>
    </>
  );
}

export default function Partner() {
  const [state, setState] = useState({ loading: true });
  const loggedIn = !!localStorage.getItem('access');

  const load = useCallback(async () => {
    if (!localStorage.getItem('access')) { setState({ loading: false, anon: true }); return; }
    try {
      const { data } = await API.get('/influencers/me/');
      // So the site menu shows Partner dashboard, even for a login from before they applied.
      if (data.registered) {
        try {
          const u = JSON.parse(localStorage.getItem('user') || 'null');
          if (u && !u.is_influencer) localStorage.setItem('user', JSON.stringify({ ...u, is_influencer: true }));
        } catch { /* the menu link waits for the next login */ }
      }
      setState({ loading: false, me: data });
    } catch { setState({ loading: false, anon: true }); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const logout = () => {
    ['access', 'refresh', 'user'].forEach((k) => localStorage.removeItem(k));
    setState({ loading: false, anon: true });
  };

  if (state.loading) return <Shell><p className="text-muted mb-0">Loading…</p></Shell>;
  const role = (() => { try { return JSON.parse(localStorage.getItem('user') || '{}').role; } catch { return ''; } })();
  if (!state.anon && role && role !== 'patient') {
    return <Shell><p>Please log in with a patient account to join.</p>
      <button type="button" className="btn btn-outline-primary" onClick={logout}>Log out</button></Shell>;
  }
  return (
    <Shell>
      {state.me?.registered
        ? <Dashboard me={state.me} reload={load} logout={logout} />
        : <Join loggedIn={loggedIn && !state.anon} onDone={load} />}
    </Shell>
  );
}
