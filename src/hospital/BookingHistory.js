import { useCallback, useEffect, useRef, useState } from 'react';
import API from '../services/api';
import { csvText } from '../services/csv';

// The hospital's register (ROADMAP 105): every booking between two dates, on
// screen and as a CSV. Read-only. The queue only keeps 7 days; this keeps all.

const pad = (n) => String(n).padStart(2, '0');
// Local calendar day, never toISOString(): that is UTC and would give
// yesterday's date to a phone opened just after midnight in India.
const ymd = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

export const periodRange = (key, now = new Date()) => {
  const y = now.getFullYear(), m = now.getMonth(), d = now.getDate();
  if (key === 'week') {                       // Monday to Sunday
    const monday = new Date(y, m, d - ((now.getDay() + 6) % 7));
    return [ymd(monday), ymd(new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + 6))];
  }
  if (key === 'month') return [ymd(new Date(y, m, 1)), ymd(new Date(y, m + 1, 0))];
  return [ymd(now), ymd(now)];
};

const PERIODS = [['today', 'Today'], ['week', 'This week'], ['month', 'This month'], ['custom', 'Pick dates']];
const STATUS = {
  PENDING: 'Pending', CONFIRMED: 'Confirmed', IN_PROGRESS: 'In progress', ON_HOLD: 'On hold',
  COMPLETED: 'Completed', CANCELLED: 'Cancelled', NO_SHOW: 'No show',
};
const inr = (v) => '₹' + Number(v || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const show = (d) => {                          // 2026-12-04 -> 4 Dec 2026
  const [y, m, day] = d.split('-').map(Number);
  return new Date(y, m - 1, day).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
};

const COLS = ['Date', 'Slot', 'Doctor / test', 'Token', 'Patient', 'Mobile', 'Age', 'Status',
  'Booked through', 'Paid online (₹)', 'To pay at clinic (₹)', 'Handled by'];
const toRow = (r) => [r.date, r.slot, r.provider, r.number, r.patient_name, r.patient_mobile,
  r.patient_age ?? '', STATUS[r.status] || r.status, r.booked_via, r.paid_online, r.to_collect ?? '', r.handled_by];

// The BOM is what makes Excel read the file as UTF-8, so Telugu names show.
export const buildHistoryCsv = (rows) => '﻿' + csvText([COLS, ...rows.map(toRow)]);

const BookingHistory = ({ hospitalId }) => {
  const [period, setPeriod] = useState('today');
  const [[from, to], setDates] = useState(() => periodRange('today'));
  const [data, setData] = useState(null);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);
  const latest = useRef(0);

  const load = useCallback(() => {
    if (!hospitalId || !from || !to) return;
    const mine = ++latest.current;             // a slow old answer must not overwrite a newer one
    setLoading(true);
    API.get(`/bookings/history/${hospitalId}/`, { params: { from, to } })
      .then(({ data: d }) => { if (mine === latest.current) { setData(d); setErr(''); } })
      .catch((e) => {
        if (mine !== latest.current) return;
        setData(null);
        setErr(e?.response?.data?.message || 'Could not load the bookings. Please try again.');
      })
      .finally(() => { if (mine === latest.current) setLoading(false); });
  }, [hospitalId, from, to]);
  useEffect(load, [load]);

  const pick = (key) => {
    setPeriod(key);
    if (key !== 'custom') setDates(periodRange(key));   // custom keeps the boxes as they are
  };

  const rows = data?.bookings || [];
  const s = data?.summary;

  const download = () => {
    const url = URL.createObjectURL(new Blob([buildHistoryCsv(rows)], { type: 'text/csv;charset=utf-8' }));
    const a = Object.assign(document.createElement('a'), {
      href: url, download: `tokenwalla-bookings-${data.from}-to-${data.to}.csv`,
    });
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="bh">
      <style>{`
        .bh-tile{background:#fff;border:1px solid #e3e8ee;border-radius:12px;padding:10px 12px}
        .bh-tile b{display:block;font-size:20px;line-height:1.2}
        .bh-tile span{font-size:12px;color:#5b6672}
        .bh-tiles{display:grid;grid-template-columns:repeat(2,1fr);gap:8px}
        .bh-card{background:#fff;border:1px solid #e3e8ee;border-radius:12px;padding:10px 12px;font-size:14px}
        .bh-table{display:none}
        @media (min-width:768px){
          .bh-tiles{grid-template-columns:repeat(6,1fr)}
          .bh-table{display:block}
          .bh-cards{display:none}
        }
        .bh-btn{min-height:44px}
      `}</style>

      <div className="d-flex flex-wrap gap-2 mb-3">
        {PERIODS.map(([key, label]) => (
          <button key={key} type="button"
                  className={`btn bh-btn ${period === key ? 'btn-primary' : 'btn-outline-primary'}`}
                  onClick={() => pick(key)}>{label}</button>
        ))}
      </div>

      {period === 'custom' && (
        <div className="row g-2 mb-3">
          <div className="col-6">
            <label className="form-label small mb-1" htmlFor="bh-from">From</label>
            <input id="bh-from" type="date" className="form-control bh-btn" value={from}
                   onChange={(e) => setDates([e.target.value, to])} />
          </div>
          <div className="col-6">
            <label className="form-label small mb-1" htmlFor="bh-to">To</label>
            <input id="bh-to" type="date" className="form-control bh-btn" value={to}
                   onChange={(e) => setDates([from, e.target.value])} />
          </div>
        </div>
      )}

      {err && <div className="alert alert-warning" role="alert">{err}</div>}
      {loading && !data && !err && <p className="text-muted">Loading…</p>}

      {data && (
        <>
          <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-2">
            <div className="text-muted small">
              {data.from === data.to ? show(data.from) : `${show(data.from)} to ${show(data.to)}`}
            </div>
            <button type="button" className="btn btn-success bh-btn" onClick={download} disabled={rows.length === 0}>
              <i className="bi bi-download me-1" />Download
            </button>
          </div>

          <div className="bh-tiles mb-3">
            {[
              ['Bookings', s.total],
              ['Completed', s.by_status.COMPLETED],
              ['Cancelled', s.by_status.CANCELLED],
              ['No show', s.by_status.NO_SHOW],
              ['Paid online', inr(s.paid_online)],
              ['To pay at clinic', inr(s.to_collect)],
            ].map(([label, value]) => (
              <div className="bh-tile" key={label}><b>{value}</b><span>{label}</span></div>
            ))}
          </div>

          {data.truncated && (
            <div className="alert alert-info">
              Showing the first {rows.length.toLocaleString('en-IN')} bookings only. Pick fewer dates to see the rest.
            </div>
          )}

          {rows.length === 0 ? (
            <p className="text-muted">No bookings on these dates.</p>
          ) : (
            <>
              <div className="bh-table table-responsive">
                <table className="table table-sm align-middle">
                  <thead>
                    <tr>{['Date', 'Slot', 'Doctor / test', 'Token', 'Patient', 'Age', 'Status', 'Booked through',
                      'Paid online', 'To pay at clinic', 'Handled by'].map((h) => <th key={h}>{h}</th>)}</tr>
                  </thead>
                  <tbody>
                    {rows.map((r, i) => (
                      <tr key={i}>
                        <td className="text-nowrap">{show(r.date)}</td>
                        <td className="text-nowrap">{r.slot}</td>
                        <td>{r.provider}</td>
                        <td>{r.number}</td>
                        <td>{r.patient_name}<div className="small text-muted">{r.patient_mobile}</div></td>
                        <td>{r.patient_age ?? ''}</td>
                        <td>{STATUS[r.status] || r.status}</td>
                        <td>{r.booked_via}</td>
                        <td className="text-nowrap">{inr(r.paid_online)}</td>
                        <td className="text-nowrap">{r.to_collect == null ? '' : inr(r.to_collect)}</td>
                        <td>{r.handled_by}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="bh-cards d-grid gap-2" data-testid="bh-cards">
                {rows.map((r, i) => (
                  <div className="bh-card" key={i}>
                    <div className="d-flex justify-content-between gap-2">
                      <b>{r.patient_name}</b><span>{STATUS[r.status] || r.status}</span>
                    </div>
                    <div className="text-muted small">{r.patient_mobile}{r.patient_age != null ? ` · ${r.patient_age} yrs` : ''}</div>
                    <div>{show(r.date)} · {r.slot}</div>
                    <div>{r.provider} · {r.number}</div>
                    <div className="small">
                      {r.booked_via} · Paid online {inr(r.paid_online)}
                      {r.to_collect != null && ` · To pay at clinic ${inr(r.to_collect)}`}
                    </div>
                    {r.handled_by && <div className="small text-muted">Handled by {r.handled_by}</div>}
                  </div>
                ))}
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
};

export default BookingHistory;
