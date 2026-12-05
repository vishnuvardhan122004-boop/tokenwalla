import { useEffect, useState } from 'react';
import API from '../services/api';

// Patients whose money Razorpay took but who never got a token (ROADMAP 76b).
// A row whose order saved the date and slot gets a Book token button (76c):
// the server books it exactly as verify would, or refunds if the slot is gone.
// Mark done (76d) clears a row you refunded in Razorpay or booked by hand, and
// the header counts what is still open against what got done.
// Its own fetch, so a slow Razorpay call never holds up the rest of Overview.

const when = (iso) => new Date(iso).toLocaleString('en-IN', {
  day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit',
});

const PaidNoToken = () => {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  // payment_id → { busy } while booking, then { ok, msg } with the outcome.
  const [booked, setBooked] = useState({});
  // Refunds Razorpay refused that patients were promised. Database only, so it
  // loads (and shows) even when the Razorpay call above fails.
  const [owed, setOwed] = useState([]);
  const [owing, setOwing] = useState(null); // payment_id with the note box open
  const [note, setNote] = useState('');
  const [owedErr, setOwedErr] = useState('');
  const [saving, setSaving] = useState(false);

  const saveRefunded = async (r) => {
    setSaving(true); setOwedErr('');
    try {
      await API.post('/payment/refunds-owed/done/', { payment_id: r.payment_id, note: note.trim() });
      setOwed((l) => l.filter((x) => x.payment_id !== r.payment_id));
      setOwing(null); setNote('');
    } catch (e) {
      setOwedErr(e?.response?.data?.message || 'Could not save it. Try again.');
    }
    setSaving(false);
  };

  // One more row dealt with: the open count drops (if it needed action) and
  // the done count rises, without asking Razorpay again.
  const countDone = (p) => setData((d) => ({
    ...d, open: Math.max(0, (d.open || 0) - (p.needs_action ? 1 : 0)), done: (d.done || 0) + 1,
  }));

  const markDone = async (p) => {
    if (!window.confirm('Mark this as done?\n\nOnly after you have refunded it in Razorpay '
      + 'or booked the token by hand.')) return;
    setBooked((b) => ({ ...b, [p.payment_id]: { busy: true } }));
    try {
      await API.post('/payment/paid-no-token/done/', { order_id: p.order_id });
      setBooked((b) => ({ ...b, [p.payment_id]: { ok: true, msg: 'Marked done.' } }));
      countDone(p);
    } catch (e) {
      setBooked((b) => ({ ...b, [p.payment_id]: {
        ok: false, msg: e?.response?.data?.message || 'Could not mark it done. Try again.' } }));
    }
  };

  const book = async (p) => {
    const who = p.patient_name || 'this patient';
    const move = p.what === 'Reschedule';
    if (!window.confirm(`${move ? 'Move the token' : 'Book the token'} for ${who} to ${p.date}, ${p.slot}?\n\n`
      + 'If that slot is full or has passed, the patient is refunded instead.')) return;
    setBooked((b) => ({ ...b, [p.payment_id]: { busy: true } }));
    try {
      const { data: d } = await API.post('/payment/paid-no-token/book/', { order_id: p.order_id });
      setBooked((b) => ({ ...b, [p.payment_id]: d.success
        ? { ok: true, msg: move
          ? `Token ${d.booking?.token || ''} moved to ${p.date}, ${p.slot}.`
          : `Token ${d.token} booked. The patient gets it on WhatsApp.` }
        : { ok: false, msg: d.message || 'Could not book it.' } }));
      if (d.success) countDone(p);
    } catch (e) {
      setBooked((b) => ({ ...b, [p.payment_id]: {
        ok: false, msg: e?.response?.data?.message || 'Could not book it. Try again.' } }));
    }
  };

  useEffect(() => {
    API.get('/payment/refunds-owed/')
      .then(({ data: d }) => setOwed(d.refunds || []))
      .catch(() => {});
    API.get('/payment/paid-no-token/')
      .then(({ data: d }) => setData(d))
      .catch((e) => setError(e?.response?.data?.message || 'Could not check Razorpay.'));
  }, []);

  if (!data && !error && !owed.length) return null;

  return (
    <div className="pnt">
      <style>{`
        .pnt { background:#fff; border:1px solid var(--tw-line); border-radius:16px; padding:16px 18px; margin-bottom:20px; }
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
        .pnt-book:disabled, .pnt-mark:disabled { opacity:.6; cursor:default; }
        .pnt-acts { display:flex; gap:8px; flex-wrap:wrap; }
        .pnt-mark { margin-top:8px; background:#fff; color:#185FA5; border:1px solid #85B7EB; border-radius:10px; padding:10px 16px; font-size:13px; font-weight:700; cursor:pointer; min-height:40px; }
        .pnt-count { font-size:12px; font-weight:700; color:#334155; }
        .pnt-done { margin-top:8px; font-weight:700; }
        .pnt-done.ok { color:#3B6D11; }
        .pnt-done.no { color:#A32D2D; }
        .pnt-owed { margin-bottom:16px; padding-bottom:14px; border-bottom:1px solid #E2E8F0; }
        .pnt-note { display:flex; flex-direction:column; gap:6px; margin-top:8px; }
        .pnt-note input { border:1px solid #CBD5E1; border-radius:10px; padding:10px 12px; font-size:14px; min-height:40px; }
      `}</style>
      {owed.length > 0 && (
        <div className="pnt-owed">
          <div className="pnt-title">Refunds we owe</div>
          <div className="pnt-sub">These patients were told they would be refunded, but Razorpay refused. Refund each in the Razorpay dashboard, then press Mark refunded.</div>
          <div className="pnt-list">
            {owed.map((r) => (
              <div key={r.payment_id} className="pnt-row act">
                <div className="pnt-head">
                  <span>{r.patient_name || 'Unknown patient'}{' · '}
                    {r.patient_mobile ? <a href={`tel:${r.patient_mobile}`}>{r.patient_mobile}</a> : 'no number'}</span>
                  <span>₹{r.amount}</span>
                </div>
                <div>{r.why} · {when(r.created)}</div>
                {owing === r.payment_id ? (
                  <div className="pnt-note">
                    <label htmlFor={`note-${r.payment_id}`}>UTR or note (needed if you paid outside Razorpay)</label>
                    <input id={`note-${r.payment_id}`} value={note} maxLength={80}
                      onChange={(e) => setNote(e.target.value)} />
                    {owedErr && <div className="pnt-err">{owedErr}</div>}
                    <div className="pnt-acts">
                      <button type="button" className="pnt-book" disabled={saving}
                        onClick={() => saveRefunded(r)}>{saving ? 'Saving…' : 'Save'}</button>
                      <button type="button" className="pnt-mark" disabled={saving}
                        onClick={() => { setOwing(null); setNote(''); setOwedErr(''); }}>Cancel</button>
                    </div>
                  </div>
                ) : (
                  <button type="button" className="pnt-mark"
                    onClick={() => { setOwing(r.payment_id); setNote(''); setOwedErr(''); }}>
                    Mark refunded
                  </button>
                )}
                <div className="pnt-id">Razorpay payment {r.payment_id}</div>
              </div>
            ))}
          </div>
        </div>
      )}
      {(data || error) && <div className="pnt-top">
        <div>
          <div className="pnt-title">Paid, no token</div>
          <div className="pnt-sub">Razorpay took the money but no token was made · last {data?.days || 30} days</div>
        </div>
        {data && data.count === 0 && <span className="pnt-clear">✓ Nobody</span>}
        {data && typeof data.open === 'number' && (
          <span className="pnt-count">{data.open} open · {data.done || 0} done</span>
        )}
      </div>}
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
              {p.needs_action && !p.can_book && (
                <div>No date or slot was saved for this payment, so there is no Book token button. Return the money from the Razorpay dashboard, then press Mark done.</div>
              )}
              {booked[p.payment_id]?.msg
                ? <div className={`pnt-done ${booked[p.payment_id].ok ? 'ok' : 'no'}`}>{booked[p.payment_id].msg}</div>
                : (
                  <div className="pnt-acts">
                    {p.can_book && (
                      <button type="button" className="pnt-book" disabled={!!booked[p.payment_id]?.busy}
                        onClick={() => book(p)}>
                        {booked[p.payment_id]?.busy ? 'Working…'
                          : p.what === 'Reschedule' ? 'Move token' : 'Book token'}
                      </button>
                    )}
                    <button type="button" className="pnt-mark" disabled={!!booked[p.payment_id]?.busy}
                      onClick={() => markDone(p)}>
                      Mark done
                    </button>
                  </div>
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
