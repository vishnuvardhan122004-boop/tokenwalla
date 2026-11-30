import { useCallback, useEffect, useState } from 'react';
import API from '../services/api';
import { adminCSS } from './adminStyles';

// Every booking behind one person's staff-incentive amount (ROADMAP 71), opened
// from the Payouts row before paying. The desk popup has no PIN, so this is
// where a wrong pick is caught: the unpaid rows must add up to the Amount Due,
// and an unpaid booking can be moved to the person who really handled it.

const STATE = {
  UNPAID:   { label: 'Unpaid',   cls: 'none' },
  PAID:     { label: 'Paid',     cls: 'ok' },
  ZERO:     { label: '₹0 (incentive was off)', cls: '' },
  REFUNDED: { label: 'Refunded: not owed', cls: '' },
  // Completed since the nightly run: not owed on Payouts until tonight, but can be moved now.
  WAITING:  { label: 'Completed, added tonight', cls: 'none' },
};

const csvCell = (v) => {
  const s = String(v ?? '');
  return `"${(/^[=+\-@]/.test(s) ? `'${s}` : s).replace(/"/g, '""')}"`;
};

export const buildIncentiveCsv = (d) => [
  ['Hospital', 'Payee', 'UPI', 'Booking', 'Token', 'Date', 'Slot', 'Doctor / test', 'Patient', 'Amount', 'Status', 'Paid on', 'UTR'],
  ...d.rows.map((r) => [
    d.hospital_name, d.payee_name, d.payee_upi, r.booking_id, r.token, r.date, r.slot, r.provider,
    r.patient_first_name, r.amount, (STATE[r.state] || {}).label || r.state,
    r.paid_at ? String(r.paid_at).slice(0, 10) : '', r.utr,
  ]),
].map((cols) => cols.map(csvCell).join(',')).join('\r\n');

const IncentiveDetail = ({ hospitalId, staffId, amountDue, onChanged }) => {
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  const [moving, setMoving] = useState(null);

  const load = useCallback(() => {
    API.get('/payment/incentives/detail/', { params: { hospital_id: hospitalId, staff_id: staffId ?? 'main' } })
      .then(({ data }) => { setD(data); setErr(''); })
      .catch((e) => setErr(e?.response?.data?.message || 'Could not load the bookings.'));
  }, [hospitalId, staffId]);
  useEffect(load, [load]);

  const move = async (row, to) => {
    const target = d.people.find((p) => String(p.staff_id ?? 'main') === to);
    if (!target || !window.confirm(`Move booking ${row.token} (₹${row.amount}) to ${target.name}?`)) return;
    setMoving(row.booking_id);
    try {
      await API.post('/payment/incentives/reassign/', { booking_id: row.booking_id, staff_id: target.staff_id });
      load(); if (onChanged) onChanged();
    } catch (e) {
      setErr(e?.response?.data?.message || 'Could not move the booking.');
    } finally {
      setMoving(null);
    }
  };

  const download = () => {
    const url = URL.createObjectURL(new Blob([buildIncentiveCsv(d)], { type: 'text/csv' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = `incentive-${d.hospital_name}-${d.payee_name}.csv`.replace(/\s+/g, '_');
    a.click();
    URL.revokeObjectURL(url);
  };

  if (err && !d) return <div className="text-danger small p-2">{err}</div>;
  if (!d) return <div className="small p-2" style={{ color: 'var(--gray-500)' }}>Loading bookings…</div>;

  const matches = amountDue === undefined || Number(d.unpaid_amount) === Number(amountDue);
  const others = d.people.filter((p) => (p.staff_id ?? null) !== (d.staff_id ?? null));

  return (
    <div className="p-2" data-testid="incentive-detail" style={{ fontSize: 13 }}>
      <style>{adminCSS}</style>
      <div className="d-flex flex-wrap gap-3 align-items-center mb-2">
        <span><strong>{d.payee_name}</strong>{d.removed && <span className="po-badge none" style={{ marginLeft: 6 }}>deleted by hospital</span>}</span>
        <span>UPI <code>{d.payee_upi || '—'}</code></span>
        <span>Mobile <code>{d.payee_phone || '—'}</code></span>
        <span data-testid="incentive-check" style={{ color: matches ? 'var(--color-success-text, green)' : 'crimson', fontWeight: 600 }}>
          {matches ? `✓ Unpaid bookings add up to ₹${d.unpaid_amount}`
                   : `✗ Unpaid bookings add up to ₹${d.unpaid_amount}, not ₹${Number(amountDue).toFixed(2)}. Reload before paying.`}
        </span>
        <button type="button" className="po-btn" onClick={download} disabled={d.rows.length === 0}>Download CSV</button>
      </div>
      {err && <div className="text-danger small mb-1">{err}</div>}
      <div style={{ overflowX: 'auto' }}>
        <table className="po-table">
          <thead>
            <tr><th>Date</th><th>Token</th><th>Doctor / test</th><th>Patient</th><th>Completed by</th><th>Amount</th><th>Status</th><th>Move to</th></tr>
          </thead>
          <tbody>
            {d.rows.length === 0 && <tr><td colSpan={8} className="po-empty">No bookings in the last 120 days</td></tr>}
            {d.rows.map((r) => (
              <tr key={r.booking_id}>
                <td>{r.date} <span style={{ color: 'var(--gray-500)' }}>{r.slot}</span></td>
                <td>{r.token}</td>
                <td>{r.provider}</td>
                <td>{r.patient_first_name}</td>
                <td>{d.payee_name}</td>
                <td>₹{r.amount}</td>
                <td>
                  <span className={`po-badge ${(STATE[r.state] || {}).cls || ''}`}>{(STATE[r.state] || {}).label || r.state}</span>
                  {r.utr && <div style={{ fontSize: 11, color: 'var(--gray-500)' }}>UTR {r.utr}</div>}
                </td>
                <td>
                  {(r.state === 'UNPAID' || r.state === 'WAITING') && others.length > 0 ? (
                    <select aria-label={`Move booking ${r.token}`} className="form-select form-select-sm"
                            value="" disabled={moving === r.booking_id} onChange={(e) => move(r, e.target.value)}>
                      <option value="">—</option>
                      {others.map((p) => <option key={p.staff_id ?? 'main'} value={p.staff_id ?? 'main'}>{p.name}</option>)}
                    </select>
                  ) : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default IncentiveDetail;
