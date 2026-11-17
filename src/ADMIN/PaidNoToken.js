import { useEffect, useState } from 'react';
import API from '../services/api';

// Patients whose money Razorpay took but who never got a token (ROADMAP 76b).
// Read-only: the refund or the hand-made booking is done in Razorpay / by hand.
// Its own fetch, so a slow Razorpay call never holds up the rest of Overview.

const when = (iso) => new Date(iso).toLocaleString('en-IN', {
  day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit',
});

const PaidNoToken = () => {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');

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
              <div className="pnt-id">Razorpay payment {p.payment_id}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default PaidNoToken;
