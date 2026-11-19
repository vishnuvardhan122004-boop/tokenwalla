import { useEffect, useState } from 'react';
import API from '../services/api';

// Patients whose money Razorpay took but who never got a token (ROADMAP 76b).
// A row whose order saved the date and slot gets a Book token button (76c):
// the server books it exactly as verify would, or refunds if the slot is gone.
// Its own fetch, so a slow Razorpay call never holds up the rest of Overview.

const when = (iso) => new Date(iso).toLocaleString('en-IN', {
  day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit',
});

const PaidNoToken = () => {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  // payment_id → { busy } while booking, then { ok, msg } with the outcome.
  const [booked, setBooked] = useState({});

  const book = async (p) => {
    const who = p.patient_name || 'this patient';
    if (!window.confirm(`Book the token for ${who} on ${p.date}, ${p.slot}?\n\n`
      + 'If that slot is full or has passed, the patient is refunded instead.')) return;
    setBooked((b) => ({ ...b, [p.payment_id]: { busy: true } }));
    try {
      const { data: d } = await API.post('/payment/paid-no-token/book/', { order_id: p.order_id });
      setBooked((b) => ({ ...b, [p.payment_id]: d.success
        ? { ok: true, msg: `Token ${d.token} booked. The patient gets it on WhatsApp.` }
        : { ok: false, msg: d.message || 'Could not book it.' } }));
    } catch (e) {
      setBooked((b) => ({ ...b, [p.payment_id]: {
        ok: false, msg: e?.response?.data?.message || 'Could not book it. Try again.' } }));
    }
  };

  useEffect(() => {
    API.get('/payment/paid-no-token/')
      .then(({ data: d }) => setData(d))
      .catch((e) => setError(e?.response?.data?.message || 'Could not check Razorpay.'));
  }, []);

  if (!data && !error) return null;

  return (
    <div className="pnt">
      <style>{`
        .pnt { background:#fff; border:1px solid #B5D4F4; border-radius:16px; padding:16px 18px; margin-bottom:20px; }
        .pnt-top { display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; }
        .pnt-title { font-family:'Plus Jakarta Sans',sans-serif; font-size:14px; font-weight:800; color:#0F172A; }
        .pnt-sub { font-size:12px; color:#687789; margin-top:2px; }
        .pnt-clear { background:#EAF3DE; border:1px solid #97C459; color:#3B6D11; border-radius:100px; padding:4px 12px; font-size:12px; font-weight:700; }
        .pnt-err { color:#A32D2D; font-size:13px; margin-top:8px; }
        .pnt-list { display:flex; flex-direction:column; gap:10px; margin-top:12px; }
        .pnt-row { border-radius:12px; padding:12px 14px; font-size:13px; line-height:1.45; border:1px solid #E2E8F0; background:#F8FAFC; color:#334155; }
        .pnt-row.act { border-color:#F09595; background:#FCEBEB; }
        .pnt-head { display:flex; justify-content:space-between; gap:10px; font-weight:700; color:#0F172A; }
        .pnt-state { margin-top:4px; font-weight:600; }
        .pnt-row.act .pnt-state { color:#A32D2D; }
        .pnt-id { font-size:11px; color:#687789; word-break:break-all; margin-top:4px; user-select:all; }
        .pnt-book { margin-top:8px; background:#185FA5; color:#fff; border:none; border-radius:10px; padding:10px 16px; font-size:13px; font-weight:700; cursor:pointer; min-height:40px; }
        .pnt-book:disabled { opacity:.6; cursor:default; }
        .pnt-done { margin-top:8px; font-weight:700; }
        .pnt-done.ok { color:#3B6D11; }
        .pnt-done.no { color:#A32D2D; }
      `}</style>
      <div className="pnt-top">
        <div>
          <div className="pnt-title">Paid, no token</div>
          <div className="pnt-sub">Razorpay took the money but no token was made · last {data?.days || 30} days</div>
        </div>
        {data && data.count === 0 && <span className="pnt-clear">✓ Nobody</span>}
      </div>
      {error && <div className="pnt-err">{error}</div>}
      {data?.count > 0 && (
        <div className="pnt-list">
          {data.payments.map((p) => (
            <div key={p.payment_id} className={`pnt-row${p.needs_action ? ' act' : ''}`}>
              <div className="pnt-head">
                <span>{p.patient_name || 'Unknown patient'} · {p.patient_mobile || 'no number'}</span>
                <span>₹{p.amount}</span>
              </div>
              <div>
                {p.what}{p.provider ? ` with ${p.provider}` : ''}{p.hospital ? `, ${p.hospital}` : ''} · paid {when(p.paid_at)}
              </div>
              <div className="pnt-state">{p.state}</div>
              {p.can_book && <div>Picked {p.date}, {p.slot}</div>}
              {booked[p.payment_id]?.msg
                ? <div className={`pnt-done ${booked[p.payment_id].ok ? 'ok' : 'no'}`}>{booked[p.payment_id].msg}</div>
                : p.can_book && (
                  <button type="button" className="pnt-book" disabled={!!booked[p.payment_id]?.busy}
                    onClick={() => book(p)}>
                    {booked[p.payment_id]?.busy ? 'Booking…' : 'Book token'}
                  </button>
                )}
              <div className="pnt-id">Razorpay payment {p.payment_id}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default PaidNoToken;
