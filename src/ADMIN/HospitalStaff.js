import { useCallback, useEffect, useState } from 'react';
import API from '../services/api';
import { adminCSS } from './adminStyles';
import StaffManager from '../hospital/StaffManager';
import UnnamedRewards from '../hospital/UnnamedRewards';
import IncentiveDetail from './IncentiveDetail';

// Every hospital's front-desk staff, ranked by the incentive they earned.
// Read from /payment/incentives/leaderboard/; adding, editing and removing
// people reuses the hospital's own StaffManager (admins pass its owner check).
// Paying stays in Doctor Payouts.

const PERIODS = [['week', 'This week'], ['month', 'This month'], ['all', 'All time']];
const day = (iso) => new Date(`${iso}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
const rupees = (v) => `₹${Number(v || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

const HospitalStaff = () => {
  const [period, setPeriod] = useState('month');
  const [cards, setCards] = useState(null);
  const [missed, setMissed] = useState(null);   // oldest unrecorded day, when a nightly run was missed
  const [error, setError] = useState('');
  const [open, setOpen] = useState(null);   // hospital_id whose Manage panel is open
  const [naming, setNaming] = useState(null);   // hospital_id whose held rewards are open
  const [detail, setDetail] = useState(null);   // `${hospital_id}:${staff_id}` whose bookings are open
  const [query, setQuery] = useState('');

  const load = useCallback(() => {
    API.get('/payment/incentives/leaderboard/', { params: { period } })
      .then(({ data }) => { setCards(data.hospitals || []); setMissed(data.run_missed ? data.oldest_waiting : null); setError(''); })
      .catch(() => setError('Could not load hospital staff. Try again.'));
  }, [period]);
  useEffect(load, [load]);

  // Search on what's already loaded. A hospital-name match shows the whole card;
  // otherwise a card shows only the staff whose name, UPI or phone match, still
  // numbered by their real rank. Phone matching ignores spaces, a +91 and a leading 0.
  const q = query.trim().toLowerCase();
  const qDigits = q.replace(/^(\+91|91(?=[\s-])|0)/, '').replace(/\D/g, '');
  const staffHit = (p) => [p.name, p.upi].some((v) => (v || '').toLowerCase().includes(q))
    || (qDigits.length >= 3 && (p.phone || '').replace(/\D/g, '').includes(qDigits));
  const shown = (cards || []).flatMap((h) => {
    const rows = h.staff.map((p, rank) => ({ p, rank }));
    if (!q || (h.hospital_name || '').toLowerCase().includes(q)) return [{ h, rows }];
    const hits = rows.filter(({ p }) => staffHit(p));
    return hits.length ? [{ h, rows: hits }] : [];
  });

  return (
    <>
      <style>{adminCSS}</style>
      <style>{`
        .hs-search { width:100%; max-width:420px; padding:10px 14px; border:1px solid var(--blue-200); border-radius:12px; font-size:16px; margin-bottom:12px; background:#fff; }
        .hs-chips { display:flex; gap:8px; flex-wrap:wrap; margin-bottom:16px; }
        .hs-chip { padding:7px 14px; border-radius:100px; border:1px solid var(--blue-200); background:#fff; color:var(--blue-700); font-size:13px; font-weight:600; cursor:pointer; }
        .hs-chip.on { background:var(--blue-600); border-color:var(--blue-600); color:#fff; }
        .hs-card { background:#fff; border:1px solid var(--tw-line); border-radius:16px; margin-bottom:16px; overflow:hidden; }
        .hs-head { display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap; padding:14px 16px; border-bottom:1px solid var(--blue-50); }
        .hs-name { font-family:'Plus Jakarta Sans',sans-serif; font-weight:800; font-size:16px; color:var(--gray-900); }
        .hs-meta { font-size:13px; color:var(--gray-500); }
        .hs-btn { padding:7px 12px; border-radius:10px; border:1px solid var(--blue-200); background:#fff; color:var(--blue-700); font-size:13px; font-weight:600; cursor:pointer; white-space:nowrap; }
        .hs-row { display:flex; gap:12px; align-items:flex-start; padding:12px 16px; border-bottom:1px solid var(--blue-50); }
        .hs-row:last-child { border-bottom:none; }
        .hs-rank { width:28px; height:28px; flex-shrink:0; border-radius:50%; background:var(--blue-50); color:var(--blue-700); font-weight:700; font-size:13px; display:flex; align-items:center; justify-content:center; }
        .hs-rank.top { background:#FAEEDA; color:#854F0B; }
        .hs-who { flex:1; min-width:0; }
        .hs-person { font-weight:600; color:var(--gray-900); }
        .hs-contact { font-size:12px; color:var(--gray-500); word-break:break-all; }
        .hs-tag { display:inline-block; margin-left:6px; padding:1px 8px; border-radius:100px; font-size:11px; font-weight:600; background:var(--blue-50); color:var(--blue-700); }
        .hs-tag.warn { background:var(--color-warning-bg); color:var(--color-warning-text); }
        .hs-money { text-align:right; flex-shrink:0; }
        .hs-earned { font-family:'Plus Jakarta Sans',sans-serif; font-weight:800; color:var(--blue-600); }
        .hs-split { font-size:12px; color:var(--gray-500); white-space:nowrap; }
        .hs-new { color:var(--color-success-text); font-weight:600; white-space:normal; }
        .hs-held { margin-top:6px; padding:6px 10px; border-radius:10px; font-size:13px; font-weight:600; background:var(--color-warning-bg); color:var(--color-warning-text); }
        .hs-link { padding:0; border:none; background:none; color:var(--blue-700); font-size:12px; font-weight:700; text-decoration:underline; cursor:pointer; }
        .hs-empty { padding:16px; font-size:14px; color:var(--gray-400); }
        .hs-manage { padding:12px 16px; background:var(--gray-50); border-top:1px solid var(--blue-50); }
        @media (max-width:520px) { .hs-row { flex-wrap:wrap; } .hs-money { text-align:left; width:100%; padding-left:40px; } }
      `}</style>

      <div className="po-header" style={{ marginBottom: 16 }}>
        <div className="po-sub">Staff at each hospital, top earner first. Pay them from Doctor Payouts.</div>
      </div>

      <input type="search" className="hs-search" aria-label="Search hospital or staff"
             placeholder="Search hospital, staff name or phone…"
             value={query} onChange={(e) => setQuery(e.target.value)} />

      <div className="hs-chips" role="group" aria-label="Period">
        {PERIODS.map(([key, label]) => (
          <button key={key} type="button" className={`hs-chip${period === key ? ' on' : ''}`}
                  aria-pressed={period === key} onClick={() => setPeriod(key)}>{label}</button>
        ))}
      </div>

      {error && <div className="alert alert-danger">{error}</div>}
      {missed && (
        <div className="hs-held" role="alert" data-testid="hs-run-missed" style={{ marginBottom: 16 }}>
          Rewards from {day(missed)} are still not recorded, so the nightly run may have stopped.
          {' '}Check payouts.cron on Railway. Nobody can be paid for them until it runs.
        </div>
      )}
      {!cards && !error && <div className="hs-empty">Loading…</div>}

      {cards && q && shown.length === 0 && (
        <div className="hs-empty">No hospital or staff matches “{query.trim()}”.</div>
      )}

      {cards && shown.map(({ h, rows }) => (
        <div className="hs-card" key={h.hospital_id}>
          <div className="hs-head">
            <div>
              <div className="hs-name">{h.hospital_name}</div>
              <div className="hs-meta">
                {h.city ? `${h.city} · ` : ''}{h.bookings} booking{h.bookings === 1 ? '' : 's'} · {rupees(h.earned)} earned
                {h.waiting_count > 0 && <span className="hs-new"> · +{rupees(h.waiting_amount)} just completed</span>}
              </div>
              {h.unnamed_count > 0 && (
                <div className="hs-held" data-testid="hs-unnamed">
                  {rupees(h.unnamed_amount)} from {h.unnamed_count} visit{h.unnamed_count === 1 ? '' : 's'} needs a staff name.
                  {' '}{h.staff.some((p) => !p.main_desk && !p.removed) ? 'Name' : 'No staff added yet: add staff and name'} {h.unnamed_count === 1 ? 'it' : 'them'} by {day(h.unnamed_name_by)} or {h.unnamed_count === 1 ? "it's" : "they're"} dropped.
                  {' '}<button type="button" className="hs-link" aria-expanded={naming === h.hospital_id}
                               onClick={() => setNaming(naming === h.hospital_id ? null : h.hospital_id)}>
                    {naming === h.hospital_id ? 'Close' : `Name ${h.unnamed_count === 1 ? 'it' : 'them'}`}
                  </button>
                </div>
              )}
            </div>
            <button type="button" className="hs-btn" aria-expanded={open === h.hospital_id}
                    onClick={() => setOpen(open === h.hospital_id ? null : h.hospital_id)}>
              {open === h.hospital_id ? 'Close' : 'Manage staff'}
            </button>
          </div>

          {naming === h.hospital_id && (
            <div className="hs-manage">
              <UnnamedRewards hospitalId={h.hospital_id} namedOnly onNamed={load}
                              staff={h.staff.filter((p) => !p.main_desk && !p.removed && p.active)
                                .map((p) => ({ id: p.staff_id, name: p.name, active: true }))}
                              onManage={() => { setNaming(null); setOpen(h.hospital_id); }} />
            </div>
          )}

          {h.staff.length === 0 && <div className="hs-empty">No staff yet.</div>}
          {rows.map(({ p, rank: i }) => {
            const key = `${h.hospital_id}:${p.staff_id ?? 'main'}`;
            return (<div key={p.staff_id ?? 'main'}>
            <div className="hs-row">
              <div className={`hs-rank${i === 0 && Number(p.earned) + Number(p.waiting_amount || 0) > 0 ? ' top' : ''}`}>{i + 1}</div>
              <div className="hs-who">
                <span className="hs-person">{p.name}</span>
                {p.main_desk && <span className="hs-tag">Main desk</span>}
                {p.removed && <span className="hs-tag warn">Removed</span>}
                {!p.removed && !p.active && <span className="hs-tag warn">Paused</span>}
                <div className="hs-contact">{[p.phone, p.upi].filter(Boolean).join(' · ') || 'No phone or UPI'}</div>
              </div>
              <div className="hs-money">
                <div className="hs-earned">{rupees(p.earned)}</div>
                <div className="hs-split">{p.bookings} booking{p.bookings === 1 ? '' : 's'}</div>
                <div className="hs-split">Paid {rupees(p.paid)} · Owed {rupees(p.unpaid)}</div>
                {p.waiting_count > 0 && (
                  <div className="hs-split hs-new" data-testid="hs-waiting">
                    +{rupees(p.waiting_amount)} just completed ({p.waiting_count}) · {p.upi
                      ? 'added to Owed tonight' : 'add a UPI to move it to Owed'}
                  </div>
                )}
                {(p.bookings > 0 || p.waiting_count > 0) && (
                  <button type="button" className="hs-link" aria-expanded={detail === key}
                          onClick={() => setDetail(detail === key ? null : key)}>
                    {detail === key ? 'Hide bookings' : 'Bookings'}
                  </button>
                )}
              </div>
            </div>
            {detail === key && (
              <div className="hs-manage">
                <IncentiveDetail hospitalId={h.hospital_id} staffId={p.staff_id} onChanged={load} />
              </div>
            )}
            </div>);
          })}

          {open === h.hospital_id && (
            <div className="hs-manage">
              <div className="hs-meta" style={{ marginBottom: 8 }}>
                The main desk person is set on the hospital's own Payments page.
              </div>
              <StaffManager hospitalId={h.hospital_id} onChanged={load} />
            </div>
          )}
        </div>
      ))}
    </>
  );
};

export default HospitalStaff;
