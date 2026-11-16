import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router';
import API from '../services/api';
import { tenDigitMobile } from '../services/phone';
import ShopShell, { rupees, SHOP_TYPES } from './ShopShell';

const BADGE = { CONFIRMED: 'badge-blue', IN_PROGRESS: 'badge-blue', ON_HOLD: 'badge-amber',
  COMPLETED: 'badge-green', CANCELLED: 'badge-red', NO_SHOW: 'badge-red' };
const WA = { shop: 'Shop', customer: 'Customer', both: 'Both' };
const label = s => s.replace('_', ' ').toLowerCase().replace(/^\w/, c => c.toUpperCase());

export default function ShopDashboard() {
  const navigate = useNavigate();
  const [me, setMe] = useState(null);
  const [rows, setRows] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [q, setQ] = useState('');
  const [error, setError] = useState('');
  const [editing, setEditing] = useState(false);   // the WhatsApp number card
  const [waNumber, setWaNumber] = useState('');
  const [toast, setToast] = useState('');

  const loadMe = useCallback(() => API.get('/shops/me/').then(({ data }) => setMe(data)).catch(() => setError('Could not load your shop.')), []);
  const loadRows = useCallback(async (search, p) => {
    try {
      const { data } = await API.get('/shops/bookings/', { params: { q: search || undefined, page: p } });
      setCount(data.count);
      setRows(prev => (p === 1 ? data.results : [...prev, ...data.results]));
    } catch { setError('Could not load bookings.'); }
  }, []);

  useEffect(() => { loadMe(); }, [loadMe]);
  useEffect(() => {
    const t = setTimeout(() => loadRows(q, page), q && page === 1 ? 300 : 0);
    return () => clearTimeout(t);
  }, [q, page, loadRows]);

  const saveNumber = async number => {
    try {
      const { data } = await API.patch('/shops/me/', { whatsapp_mobile: number });
      setMe(m => ({ ...m, ...data })); setEditing(false); setError('');
      setToast('WhatsApp number saved'); setTimeout(() => setToast(''), 3000);
    } catch (err) { setError(err?.response?.data?.message || 'Could not save the number.'); }
  };

  const search = e => { setQ(e.target.value); setPage(1); };

  const cancel = async b => {
    const refund = Number(b.refund_preview || 0);
    const msg = `Cancel token ${b.token} for ${b.patient_name}? ` +
      (refund > 0 ? `${rupees(refund)} will be refunded to you.` : 'No refund is due at this time.');
    if (!window.confirm(msg)) return;
    try {
      await API.patch(`/bookings/cancel/${b.id}/`);
      setPage(1); loadRows(q, 1); loadMe();
    } catch (err) { setError(err?.response?.data?.message || 'Could not cancel this booking.'); }
  };

  if (!me) return <ShopShell>{error ? <div className="alert alert-danger">{error}</div> : <p className="text-muted">Loading…</p>}</ShopShell>;

  const active = me.status === 'active';
  const stats = [['Today\'s bookings', me.stats.today], ['This month', me.stats.month], ['Saved this month (₹)', me.stats.saved_month]];

  return (
    <ShopShell wide>
      {me.status === 'pending' && (
        <div className="alert alert-warning" role="alert">
          Your shop is waiting for approval. You can book tokens once TokenWalla approves it.
        </div>
      )}
      {me.status === 'rejected' && (
        <div className="alert alert-danger" role="alert">
          Your shop wasn't approved. Call or WhatsApp TokenWalla support.
        </div>
      )}
      {error && <div className="alert alert-danger py-2">{error}</div>}

      <div className="d-flex justify-content-between align-items-start gap-2 mb-3">
        <div>
          <h1 className="h4 fw-bold mb-0">{me.shop_name}</h1>
          <div className="text-muted small">{SHOP_TYPES[me.shop_type] || SHOP_TYPES.stationery} · {me.city}</div>
        </div>
        {me.discount_enabled
          ? <span className="badge badge-green">₹5 off every booking</span>
          : <span className="badge" style={{ background: '#F1F5F9', color: '#475569', border: '1px solid #E2E8F0' }}>Shop discount paused</span>}
      </div>

      {active ? (
        <Link to="/shop/book" className="btn btn-primary btn-lg w-100 mb-3">+ Book a token</Link>
      ) : (
        <button type="button" className="btn btn-primary btn-lg w-100 mb-3" disabled>+ Book a token</button>
      )}

      <div className="row g-2 mb-4">
        {stats.map(([name, v]) => (
          <div className="col-12 col-sm-4" key={name}>
            <div className="card shadow-sm"><div className="card-body py-3">
              <div className="text-muted small">{name}</div>
              <div className="h4 fw-bold mb-0">{v}</div>
            </div></div>
          </div>
        ))}
      </div>

      {toast && <div className="alert alert-success py-2" role="status">{toast}</div>}
      <div className="card shadow-sm mb-3"><div className="card-body py-3">
        <div className="text-muted small">WhatsApp number</div>
        {editing ? (
          <div className="d-flex flex-wrap gap-2 mt-1">
            <input className="form-control w-auto" type="tel" inputMode="numeric" aria-label="WhatsApp number" value={waNumber}
              onChange={e => setWaNumber(tenDigitMobile(e.target.value))} />
            <button type="button" className="btn btn-primary" onClick={() => saveNumber(waNumber)}>Save</button>
            <button type="button" className="btn btn-outline-secondary" onClick={() => setEditing(false)}>Cancel</button>
          </div>
        ) : (
          <div>
            Booking and cancellation messages for your customers go to <strong>{me.whatsapp_mobile}</strong>{' '}
            <button type="button" className="btn btn-link btn-sm p-0 align-baseline" onClick={() => { setWaNumber(me.whatsapp_mobile || ''); setEditing(true); }}>Edit</button>
            {!me.whatsapp_mobile_is_login && (
              <> · <button type="button" className="btn btn-link btn-sm p-0 align-baseline" onClick={() => saveNumber('')}>Use my login number</button></>
            )}
          </div>
        )}
      </div></div>

      <input className="form-control mb-3" type="search" placeholder="Search by name or mobile" aria-label="Search bookings"
        value={q} onChange={search} />

      {rows.length === 0 && <p className="text-muted text-center py-4">No bookings yet.</p>}

      {/* Table from tablet up, a card per booking on phones. */}
      <div className="d-none d-md-block">
        {rows.length > 0 && (
          <table className="table table-sm align-middle bg-white">
            <thead><tr><th>Token</th><th>Patient</th><th>Mobile</th><th>Doctor</th><th>Date &amp; slot</th><th>Status</th><th>Paid</th><th /></tr></thead>
            <tbody>
              {rows.map(b => (
                <tr key={b.id}>
                  <td className="fw-semibold">{b.token}</td><td>{b.patient_name}</td><td>{b.patient_mobile}</td>
                  <td>{b.doctor_name}</td><td>{b.date} · {b.slot}</td>
                  <td><span className={`badge ${BADGE[b.status] || 'badge-blue'}`}>{label(b.status)}</span></td>
                  <td>{rupees(b.paid)}<div className="text-muted small">Customer price {rupees(b.customer_price || b.paid)}</div><div className="text-muted small">WhatsApp: {WA[b.whatsapp_to]}</div></td>
                  <td className="text-end text-nowrap"><Actions b={b} navigate={navigate} cancel={cancel} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      <div className="d-md-none">
        {rows.map(b => (
          <div className="card shadow-sm mb-2" key={b.id}><div className="card-body py-3">
            <div className="d-flex justify-content-between">
              <span className="fw-bold">{b.token}</span>
              <span className={`badge ${BADGE[b.status] || 'badge-blue'}`}>{label(b.status)}</span>
            </div>
            <div>{b.patient_name} · {b.patient_mobile}</div>
            <div className="text-muted small">{b.doctor_name} · {b.date} · {b.slot}</div>
            <div className="small">Paid {rupees(b.paid)} · Customer price {rupees(b.customer_price || b.paid)}</div>
            <div className="text-muted small mb-2">WhatsApp: {WA[b.whatsapp_to]}</div>
            <Actions b={b} navigate={navigate} cancel={cancel} />
          </div></div>
        ))}
      </div>

      {rows.length < count && (
        <button type="button" className="btn btn-outline-primary w-100" onClick={() => setPage(p => p + 1)}>Load more</button>
      )}
    </ShopShell>
  );
}

function Actions({ b, navigate, cancel }) {
  return (
    <>
      <button type="button" className="btn btn-sm btn-outline-primary me-2" onClick={() => navigate(`/shop/slip/${b.id}`)}>Print slip</button>
      {b.status === 'CONFIRMED' && (
        <button type="button" className="btn btn-sm btn-outline-danger" onClick={() => cancel(b)}>Cancel</button>
      )}
    </>
  );
}
