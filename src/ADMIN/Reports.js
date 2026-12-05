import { useEffect, useRef, useState } from 'react';
import API from '../services/api';
import { cancelResultText } from '../services/cancelResult';
import StaffRescheduleModal, { localToday } from '../componets/StaffRescheduleModal';

const STATUS_STYLES = {
  COMPLETED:   { bg: 'var(--color-success-bg)',  text: 'var(--color-success-text)',  border: 'var(--color-success-border)',  label: 'Completed'   },
  CONFIRMED:   { bg: 'var(--color-warning-bg)',  text: 'var(--color-warning-text)',  border: 'var(--color-warning-border)',  label: 'Confirmed'   },
  IN_PROGRESS: { bg: 'var(--blue-50)',           text: 'var(--blue-700)',            border: 'var(--blue-200)',              label: 'In Progress' },
  ON_HOLD:     { bg: 'var(--color-warning-bg)',  text: 'var(--color-warning-text)',  border: 'var(--color-warning-border)',  label: 'On Hold'     },
  CANCELLED:   { bg: 'var(--gray-100)',          text: 'var(--gray-600)',            border: 'var(--gray-200)',              label: 'Cancelled'   },
  NO_SHOW:     { bg: 'var(--gray-100)',          text: 'var(--gray-600)',            border: 'var(--gray-200)',              label: 'No Show'     },
};

// Where the token was made (Booking.booked_via); blank on bookings from before it was recorded.
const BOOKED_VIA = { app: 'App', web: 'Website', desk: 'Walk-in', self: 'Self check-in' };

// `collected` is the server's total over every booking: paid online, minus
// refunds. An older server doesn't send it, so say nothing rather than guess.
export const collectedText = (c, paise = 2) =>
  c == null ? '—' : `₹${Number(c).toLocaleString('en-IN', { minimumFractionDigits: paise, maximumFractionDigits: paise })}`;

// YYYY-MM-DD in the browser's own day, `offset` days from today.
export const dayISO = (offset = 0) => {
  const d = new Date();
  d.setDate(d.getDate() + offset);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};

const DAYS = [['Yesterday', -1], ['Today', 0], ['Tomorrow', 1]];

// When the admin ticked Called, e.g. "5 Dec, 3:10 pm".
export const calledWhen = iso => new Date(iso).toLocaleString('en-IN', {
  day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit', hour12: true });

const CALLED_FILTERS = [['all', 'All'], ['yes', 'Called'], ['no', 'Not called']];

const Reports = () => {
  const [data,    setData]    = useState({ total: 0, completed: 0, waiting: 0, collected: null, by_location: [], bookings: [] });
  const [loading, setLoading] = useState(false);
  const [filter,  setFilter]  = useState('all');
  const [search,  setSearch]  = useState('');
  const [error,   setError]   = useState('');
  // '' = every day; otherwise the appointment date the server lists.
  const [day,     setDay]     = useState('');
  // Walk-ins and self check-ins are kept out of the normal list; this shows only them.
  const [walkin,  setWalkin]  = useState(false);

  const [moving, setMoving] = useState(null);
  // The call note being written: { id, text }, one row at a time.
  const [noting,  setNoting]  = useState(null);
  const [noteBusy, setNoteBusy] = useState(false);
  const [noteErr, setNoteErr] = useState('');
  // The Called tick (ROADMAP 110): saved at once, put back if the server refuses.
  const [calledFilter, setCalledFilter] = useState('all');
  const [calledBusy, setCalledBusy] = useState(null);
  const [calledErr, setCalledErr] = useState(null);
  // Cancelling for a patient who phoned: the row being cancelled (the others wait
  // so two refunds never run at once), and what the server said, as a toast that
  // stays put when a status filter takes the cancelled row off the list.
  const [cancelling, setCancelling] = useState(null);
  const [toast, setToast] = useState(null);
  const toastTimer = useRef();

  const showToast = (msg, type = 'success') => {
    clearTimeout(toastTimer.current);
    setToast({ msg, type });
    toastTimer.current = setTimeout(() => setToast(null), 6000);
  };
  useEffect(() => () => clearTimeout(toastTimer.current), []);

  const setRow = (id, patch) =>
    setData(d => ({ ...d, bookings: d.bookings.map(b => b.id === id ? { ...b, ...patch } : b) }));

  // The same cancel the patient has (refund tiers, pass credit, messages), run
  // by an admin. The words come from the server's answer, as on My Bookings.
  const cancelBooking = b => {
    const who = b.patient_name || b.patient_mobile || 'this patient';
    // The same pass warnings the patient's own cancel shows (My Bookings).
    const passLine = b.pass_role === 'purchase'
      ? "\nThis booking bought the patient's Appointment Pass: cancelling it ends the pass, and only the unused part is refunded."
      : b.pass_role === 'redeemed' ? "\nThe visit goes back on the patient's Appointment Pass." : '';
    if (!window.confirm(`Cancel this booking for ${who}?\nThe refund follows the normal cancellation rules, and the patient gets the usual cancellation message.${passLine}`)) return;
    setCancelling(b.id);
    API.patch(`/bookings/cancel/${b.id}/`)
      .then(({ data: done }) => {
        setRow(b.id, { status: 'CANCELLED' });
        showToast(cancelResultText(done, true));
      })
      .catch(e => showToast(e?.response?.data?.message || "Couldn't cancel it. Try again.", 'error'))
      .finally(() => setCancelling(null));
  };

  const toggleCalled = b => {
    const before = { called_at: b.called_at ?? null, called_by: b.called_by || '' };
    const called = !b.called_at;
    setCalledErr(null);
    setCalledBusy(b.id);
    setRow(b.id, { called_at: called ? new Date().toISOString() : null, called_by: '' });
    API.patch(`/payment/reports/${b.id}/called/`, { called })
      .then(({ data: saved }) => setRow(b.id, saved))
      .catch(e => {
        setRow(b.id, before);
        setCalledErr({ id: b.id, msg: e?.response?.data?.error || "Couldn't save. Try again." });
      })
      .finally(() => setCalledBusy(null));
  };

  const saveNote = () => {
    setNoteBusy(true);
    setNoteErr('');
    API.patch(`/payment/reports/${noting.id}/note/`, { note: noting.text })
      .then(({ data: saved }) => {
        setData(d => ({ ...d, bookings: d.bookings.map(b => b.id === noting.id ? { ...b, ...saved } : b) }));
        setNoting(null);
      })
      .catch(e => setNoteErr(e?.response?.data?.error || "Couldn't save the note. Try again."))
      .finally(() => setNoteBusy(false));
  };

  const load = () => {
    setLoading(true);
    setError('');
    const params = { ...(day && { date: day }), ...(walkin && { kind: 'walkin' }) };
    (Object.keys(params).length ? API.get('/payment/reports/', { params }) : API.get('/payment/reports/'))
      .then(({ data: raw }) => {
        // AdminReportsView returns flat { total, completed, waiting, by_location, bookings: [] }
        setData({
          total:       raw.total       || 0,
          completed:   raw.completed   || 0,
          waiting:     raw.waiting     || 0,
          collected:   raw.collected   ?? null,
          by_location: Array.isArray(raw.by_location) ? raw.by_location : [],
          bookings:    Array.isArray(raw.bookings)    ? raw.bookings    : [],
          by_hospital: Array.isArray(raw.by_hospital) ? raw.by_hospital : [],
        });
      })
      .catch(() => setError('Failed to load reports.'))
      .finally(() => setLoading(false));
  };
  useEffect(load, [day, walkin]);  // eslint-disable-line react-hooks/exhaustive-deps

  const bookingsArr = data.bookings;

  const filtered = bookingsArr.filter(b => {
    const matchStatus = (filter === 'all' || b.status === filter) &&
      (calledFilter === 'all' || (calledFilter === 'yes') === !!b.called_at);
    const q           = search.toLowerCase();
    const matchSearch = !search ||
      (b.token        || '').toLowerCase().includes(q) ||
      (b.patient_name || '').toLowerCase().includes(q) ||
      (b.patient_mobile || '').includes(q) ||
      (b.user_mobile  || '').includes(q) ||
      (b.doctor_name  || '').toLowerCase().includes(q) ||
      (b.call_note    || '').toLowerCase().includes(q);
    return matchStatus && matchSearch;
  });

  return (
    <>
      <style>{`
        .rp-header { margin-bottom: 24px; }
        .rp-title { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.4rem; font-weight: 800; color: var(--gray-900); margin-bottom: 4px; }
        .rp-sub { font-size: 14px; color: var(--gray-400); }
        .rp-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 24px; }
        .rp-stat { background: #fff; border: 1px solid var(--tw-line); border-radius: 16px; padding: 20px 22px; position: relative; overflow: hidden; }
        .rp-stat::before { content:''; position:absolute; top:0;left:0;right:0;height:3px; }
        .rp-stat.p::before { background: var(--blue-600); }
        .rp-stat.s::before { background: var(--color-success-text); }
        .rp-stat.w::before { background: var(--color-warning-text); }
        .rp-stat.i::before { background: #0EA5E9; }
        .rp-stat-val { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.8rem; font-weight: 800; color: var(--gray-900); line-height: 1; margin-bottom: 4px; }
        .rp-stat-label { font-size: 13px; color: var(--gray-500); }
        .rp-revenue { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.3rem; font-weight: 800; color: var(--blue-600); }
        .rp-toolbar { display: flex; gap: 12px; flex-wrap: wrap; align-items: center; margin-bottom: 16px; }
        .rp-search-wrap { position: relative; }
        .rp-search-icon { position: absolute; left: 12px; top: 50%; transform: translateY(-50%); font-size: 14px; color: var(--gray-400); pointer-events: none; }
        .rp-search { background: #fff; border: 1px solid var(--tw-line); border-radius: 11px; padding: 10px 14px 10px 36px; font-family: 'DM Sans', sans-serif; font-size: 14px; outline: none; width: 220px; transition: all 0.15s; }
        .rp-search:focus { border-color: var(--blue-400); box-shadow: 0 0 0 3px rgba(55,138,221,0.12); }
        .rp-filter-btn { padding: 9px 14px; border-radius: 10px; border: 1px solid var(--tw-line); background: #fff; font-family: 'DM Sans', sans-serif; font-size: 13px; font-weight: 500; color: var(--gray-600); cursor: pointer; transition: all 0.15s; }
        .rp-filter-btn.active { background: var(--blue-600); color: #fff; border-color: var(--blue-600); }
        .rp-filter-btn:hover:not(.active) { border-color: var(--blue-300); color: var(--blue-700); background: var(--blue-50); }
        .rp-day { background: #fff; border: 1px solid var(--tw-line); border-radius: 10px; padding: 7px 10px; font-family: 'DM Sans', sans-serif; font-size: 13px; color: var(--gray-700); }
        .rp-day.active { border-color: var(--blue-600); box-shadow: 0 0 0 2px var(--blue-100); }
        .rp-call { color: var(--blue-700); font-weight: 600; text-decoration: none; display: inline-flex; align-items: center; gap: 4px; }
        .rp-call:hover { text-decoration: underline; }
        .rp-note-cell { min-width: 200px; }
        .rp-note-cell .btn-link { white-space: nowrap; }
        .rp-note { display: block; font-size: 13px; color: var(--gray-700); white-space: pre-wrap; max-width: 260px; }
        .rp-note-edit textarea { width: 100%; min-width: 200px; font-size: 14px; border: 1px solid var(--tw-line); border-radius: 8px; padding: 6px 8px; }
        .rp-called { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; cursor: pointer; margin: 0; }
        .rp-called input { width: 18px; height: 18px; }
        .rp-act-btns { display: flex; flex-wrap: wrap; gap: 8px; }
        .rp-toast { position: fixed; bottom: 28px; left: 50%; transform: translateX(-50%); padding: 12px 24px; border-radius: 12px; font-size: 14px; font-weight: 500; z-index: 9999; width: max-content; max-width: calc(100vw - 32px); text-align: center; line-height: 1.45; box-shadow: var(--shadow-lg); }
        .rp-toast.success { background: var(--color-success-text); color: #fff; }
        .rp-toast.error { background: var(--color-error-text); color: #fff; }
        .rp-count { margin-left: auto; font-size: 13px; color: var(--gray-400); }
        .rp-card { background: #fff; border: 1px solid var(--tw-line); border-radius: 16px; overflow: hidden; }
        .rp-table { width: 100%; border-collapse: collapse; }
        .rp-table th { padding: 11px 18px; text-align: left; font-size: 11px; font-weight: 600; letter-spacing: 1px; text-transform: uppercase; color: var(--gray-400); background: var(--gray-50); border-bottom: 1px solid var(--blue-50); }
        .rp-table td { padding: 12px 18px; font-size: 14px; border-bottom: 1px solid var(--blue-50); vertical-align: middle; color: var(--gray-800); }
        .rp-table tr:last-child td { border-bottom: none; }
        .rp-table tr:hover td { background: var(--blue-50); }
        .rp-badge { display: inline-flex; align-items: center; padding: 3px 10px; border-radius: 100px; font-size: 12px; font-weight: 600; border: 1px solid transparent; }
        .rp-payer { display: block; font-size: 12px; color: var(--gray-500); }
        .rp-token { font-family: 'DM Mono', monospace; font-size: 13px; color: var(--blue-700); font-weight: 500; }
        .rp-empty { text-align: center; padding: 60px 20px; color: var(--gray-400); font-size: 14px; }
        .rp-loc-card { background: #fff; border: 1px solid var(--tw-line); border-radius: 16px; padding: 20px 22px; margin-bottom: 24px; }
        .rp-loc-title { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1rem; font-weight: 700; color: var(--gray-900); margin-bottom: 14px; }
        .rp-loc-row { display: flex; align-items: center; gap: 12px; margin-bottom: 10px; }
        .rp-loc-row:last-child { margin-bottom: 0; }
        .rp-loc-city { width: 140px; flex-shrink: 0; font-size: 13px; font-weight: 500; color: var(--gray-700); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .rp-loc-bar-wrap { flex: 1; background: var(--gray-100); border-radius: 6px; height: 10px; overflow: hidden; }
        .rp-loc-bar { height: 100%; background: var(--blue-600); border-radius: 6px; transition: width 0.3s; }
        .rp-loc-value { width: 92px; flex-shrink: 0; text-align: right; font-size: 13px; color: var(--gray-500); }
        .rp-loc-value strong { color: var(--gray-900); font-weight: 700; }
        @media (max-width: 900px) { .rp-stats { grid-template-columns: 1fr 1fr; } .rp-loc-city { width: 90px; } }
        @media (max-width: 767.98px) {
          .rp-card { background: none; border: none; border-radius: 0; overflow: visible; }
          .rp-table thead { display: none; }
          .rp-table, .rp-table tbody, .rp-table tr, .rp-table td { display: block; }
          .rp-table tr { background: #fff; border: 1px solid var(--tw-line); border-radius: 14px; padding: 12px 14px; margin-bottom: 10px; }
          .rp-table td { padding: 5px 0; border: none; text-align: right; }
          .rp-table tr:hover td { background: none; }
          .rp-table td[data-label] { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
          .rp-table td[data-label]::before { content: attr(data-label); font-size: 11px; font-weight: 600; letter-spacing: 1px; text-transform: uppercase; color: var(--gray-400); text-align: left; }
          .rp-table td.rp-main { text-align: left; padding-bottom: 8px; }
          .rp-table td.rp-empty { padding: 48px 0; text-align: center; }
          .rp-call { min-height: 44px; }
          .rp-table td.rp-note-edit { display: block; text-align: left; }
          .rp-note { max-width: none; text-align: right; }
          .rp-note-cell .btn { min-height: 44px; }
          .rp-called { min-height: 44px; }
          .rp-act-btns { justify-content: flex-end; }
          .rp-act-btns .btn { min-height: 44px; }
          .rp-filter-btn, .rp-day { min-height: 44px; }
        }
      `}</style>

      <div className="rp-header">
        <div className="rp-title"><i className="bi bi-clipboard me-1" />Booking Reports</div>
        <div className="rp-sub">Detailed view of all platform bookings and revenue</div>
      </div>

      {error && (
        <div style={{ background: 'var(--color-error-bg)', border: '1px solid var(--color-error-border)', borderRadius: 12, padding: '12px 16px', color: 'var(--color-error-text)', fontSize: 14, marginBottom: 20 }}>
          <i className="bi bi-exclamation-triangle me-1" />{error}
        </div>
      )}

      <div className="rp-toolbar" role="group" aria-label="Booking type">
        <button className={`rp-filter-btn ${!walkin ? 'active' : ''}`} onClick={() => setWalkin(false)}>Online bookings</button>
        <button className={`rp-filter-btn ${walkin ? 'active' : ''}`} onClick={() => setWalkin(true)}>Walk-ins</button>
      </div>

      <div className="rp-stats">
        <div className="rp-stat p">
          <div style={{ fontSize: '1.4rem', marginBottom: 8 }}><i className="bi bi-bar-chart me-1" /></div>
          <div className="rp-stat-val">{data.total}</div>
          <div className="rp-stat-label">{walkin ? 'Walk-ins' : 'Total Bookings'}</div>
        </div>
        <div className="rp-stat s">
          <div style={{ fontSize: '1.4rem', marginBottom: 8 }}><i className="bi bi-check-circle me-1" /></div>
          <div className="rp-stat-val">{data.completed}</div>
          <div className="rp-stat-label">Completed</div>
        </div>
        <div className="rp-stat w">
          <div style={{ fontSize: '1.4rem', marginBottom: 8 }}><i className="bi bi-hourglass-split me-1" /></div>
          <div className="rp-stat-val">{data.waiting}</div>
          <div className="rp-stat-label">Waiting</div>
        </div>
        {!walkin && <div className="rp-stat i">
          <div style={{ fontSize: '1.4rem', marginBottom: 8 }}><i className="bi bi-cash-coin me-1" /></div>
          <div className="rp-revenue">{collectedText(data.collected)}</div>
          <div className="rp-stat-label">Paid online, after refunds</div>
        </div>}
      </div>

      {walkin && !loading && data.by_hospital.length > 0 && (
        <div className="rp-loc-card">
          <div className="rp-loc-title"><i className="bi bi-hospital me-1" />Walk-ins by hospital</div>
          {data.by_hospital.map(row => (
            <div className="rp-loc-row" key={row.hospital}>
              <div className="rp-loc-city" title={row.hospital}>{row.hospital}</div>
              <div className="rp-loc-bar-wrap">
                <div className="rp-loc-bar" style={{ width: `${Math.round(row.count / (data.total || 1) * 100)}%` }} />
              </div>
              <div className="rp-loc-value"><strong>{row.count}</strong></div>
            </div>
          ))}
        </div>
      )}

      {!walkin && !loading && data.by_location.length > 0 && (
        <div className="rp-loc-card">
          <div className="rp-loc-title"><i className="bi bi-geo-alt me-1" />Bookings by Location</div>
          {data.by_location.map(row => (
            <div className="rp-loc-row" key={row.city}>
              <div className="rp-loc-city" title={row.city}>{row.city}</div>
              <div className="rp-loc-bar-wrap">
                <div className="rp-loc-bar" style={{ width: `${Math.round(row.fraction * 100)}%` }} />
              </div>
              <div className="rp-loc-value"><strong>{row.count}</strong> ({Math.round(row.fraction * 100)}%)</div>
            </div>
          ))}
        </div>
      )}

      <div className="rp-toolbar" role="group" aria-label="Appointment day">
        <button className={`rp-filter-btn ${day === '' ? 'active' : ''}`} onClick={() => setDay('')}>All days</button>
        {DAYS.map(([label, offset]) => (
          <button key={label} className={`rp-filter-btn ${day === dayISO(offset) ? 'active' : ''}`}
                  onClick={() => setDay(dayISO(offset))}>{label}</button>
        ))}
        <input type="date" aria-label="Pick a day" value={day}
               className={`rp-day ${day && !DAYS.some(([, o]) => dayISO(o) === day) ? 'active' : ''}`}
               onChange={e => setDay(e.target.value)} />
      </div>

      <div className="rp-toolbar">
        <div className="rp-search-wrap">
          <span className="rp-search-icon"><i className="bi bi-search me-1" /></span>
          <input
            className="rp-search"
            placeholder="Name, mobile, token or note…"
            value={search}
            onChange={e => setSearch(e.target.value)}
          />
        </div>
        {['all', 'CONFIRMED', 'IN_PROGRESS', 'ON_HOLD', 'COMPLETED', 'CANCELLED', 'NO_SHOW'].map(s => (
          <button
            key={s}
            className={`rp-filter-btn ${filter === s ? 'active' : ''}`}
            onClick={() => setFilter(s)}
          >
            {s === 'all' ? 'All' : s.replace('_', ' ').toLowerCase().replace(/\b\w/g, c => c.toUpperCase())}
          </button>
        ))}
        <span className="rp-count">
          {filtered.length} {walkin ? 'walk-ins' : 'bookings'}
          {day && ` on ${day}`}
          {!day && data.total > bookingsArr.length && ` · showing the latest ${bookingsArr.length} of ${data.total}`}
        </span>
      </div>

      <div className="rp-toolbar" role="group" aria-label="Called">
        {CALLED_FILTERS.map(([key, label]) => (
          <button key={key} className={`rp-filter-btn ${calledFilter === key ? 'active' : ''}`}
                  onClick={() => setCalledFilter(key)}>{label}</button>
        ))}
      </div>

      {loading ? (
        <div style={{ display: 'flex', justifyContent: 'center', padding: '60px 0' }}>
          <div style={{ width: 36, height: 36, border: '3px solid var(--tw-line)', borderTopColor: 'var(--blue-600)', borderRadius: '50%', animation: 'adSpin 0.7s linear infinite' }} />
          <style>{`@keyframes adSpin { to { transform: rotate(360deg); } }`}</style>
        </div>
      ) : (
        <div className="rp-card">
          <div style={{ overflowX: 'auto' }}>
            <table className="rp-table">
              <thead>
                <tr>
                  <th>Token</th>
                  <th>Patient</th>
                  <th>Mobile</th>
                  <th>Doctor</th>
                  <th>Hospital</th>
                  <th>Date</th>
                  <th>Slot</th>
                  <th>₹</th>
                  <th>From</th>
                  <th>Status</th>
                  <th>Called</th>
                  <th>Call note</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {filtered.length === 0 && (
                  <tr><td colSpan={13} className="rp-empty">{walkin ? (day ? 'No walk-ins on this day' : 'No walk-ins match your filter') : day ? 'No bookings on this day' : 'No bookings match your filter'}</td></tr>
                )}
                {filtered.map(b => {
                  const st = STATUS_STYLES[b.status] || STATUS_STYLES.CANCELLED;
                  return (
                    <tr key={b.id}>
                      <td className="rp-main"><span className="rp-token">{b.token}</span>{b.day_number ? <span className="rp-payer">No. {b.day_number}</span> : null}</td>
                      <td data-label="Patient" style={{ fontWeight: 500 }}>{b.patient_name || '—'}{b.patient_age != null && <span style={{ color: 'var(--gray-500)', fontWeight: 400 }}>, {b.patient_age} yrs</span>}</td>
                      <td data-label="Mobile">
                        <span>
                          {b.patient_mobile
                            ? <a className="rp-call" href={`tel:${b.patient_mobile}`}><i className="bi bi-telephone" />{b.patient_mobile}</a>
                            : '—'}
                          {/* Booked for someone else: the payer's own number too. */}
                          {b.user_mobile && b.user_mobile !== b.patient_mobile && (
                            <span className="rp-payer">Paid by <a className="rp-call" href={`tel:${b.user_mobile}`}>{b.user_mobile}</a></span>
                          )}
                        </span>
                      </td>
                      <td data-label="Doctor">{b.doctor_name || '—'}</td>
                      <td data-label="Hospital" style={{ color: 'var(--gray-500)' }}>{b.hospital_name || '—'}</td>
                      <td data-label="Date" style={{ color: 'var(--gray-500)' }}>{b.date || '—'}</td>
                      <td data-label="Slot" style={{ color: 'var(--gray-500)' }}>
                        <span>
                          {b.slot || '—'}
                          {b.moved_by && <span className="rp-payer">Moved by {b.moved_by === 'admin' ? 'admin' : 'hospital'}</span>}
                        </span>
                      </td>
                      <td data-label="₹" style={{ fontWeight: 600 }}>₹{b.amount || 0}</td>
                      <td data-label="From" style={{ color: 'var(--gray-500)' }}>{BOOKED_VIA[b.booked_via] || '—'}</td>
                      <td data-label="Status">
                        <span className="rp-badge" style={{ background: st.bg, color: st.text, borderColor: st.border }}>
                          {st.label}
                        </span>
                      </td>
                      <td data-label="Called">
                        <span>
                          <label className="rp-called">
                            <input type="checkbox" checked={!!b.called_at} disabled={calledBusy === b.id}
                                   onChange={() => toggleCalled(b)} />
                            Called{b.called_at && ` · ${calledWhen(b.called_at)}`}
                          </label>
                          {b.called_by && <span className="rp-payer">by {b.called_by}</span>}
                          {calledErr?.id === b.id && <span className="rp-payer" style={{ color: 'var(--color-error-text)' }}>{calledErr.msg}</span>}
                        </span>
                      </td>
                      {noting?.id === b.id ? (
                        <td className="rp-note-edit rp-note-cell">
                          <textarea aria-label="Call note" rows={3} maxLength={1000} value={noting.text} disabled={noteBusy}
                                    onChange={e => setNoting({ id: b.id, text: e.target.value })} />
                          {noteErr && <div className="small" style={{ color: 'var(--color-error-text)' }}>{noteErr}</div>}
                          <div style={{ display: 'flex', gap: 8, marginTop: 6 }}>
                            <button className="btn btn-primary btn-sm" onClick={saveNote} disabled={noteBusy}>
                              {noteBusy ? 'Saving…' : 'Save note'}
                            </button>
                            <button className="btn btn-outline-secondary btn-sm" onClick={() => { setNoting(null); setNoteErr(''); }} disabled={noteBusy}>
                              Cancel
                            </button>
                          </div>
                        </td>
                      ) : (
                        <td data-label="Call note" className="rp-note-cell">
                          <span>
                            {b.call_note && <span className="rp-note">{b.call_note}</span>}
                            <button className="btn btn-link btn-sm p-0" onClick={() => { setNoting({ id: b.id, text: b.call_note || '' }); setNoteErr(''); }}>
                              {b.call_note ? 'Edit note' : 'Add note'}
                            </button>
                          </span>
                        </td>
                      )}
                      <td>
                        {b.status === 'CONFIRMED' && (
                          <div className="rp-act-btns">
                            {(b.doctor || b.scan) && b.date >= localToday() && (
                              <button className="btn btn-outline-secondary btn-sm" onClick={() => setMoving(b)}>Reschedule</button>
                            )}
                            <button className="btn btn-outline-danger btn-sm text-nowrap" disabled={cancelling !== null} onClick={() => cancelBooking(b)}>
                              {cancelling === b.id ? 'Cancelling…' : 'Cancel booking'}
                            </button>
                          </div>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
      {moving && (
        <StaffRescheduleModal booking={moving} onClose={() => setMoving(null)}
          onDone={() => { setMoving(null); load(); }} />
      )}
      {toast && <div className={`rp-toast ${toast.type}`} role={toast.type === 'error' ? 'alert' : 'status'}>{toast.msg}</div>}
    </>
  );
};

export default Reports;