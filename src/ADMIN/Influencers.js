import { useCallback, useEffect, useState } from 'react';
import API from '../services/api';

const TABS = [['pending', 'Pending'], ['active', 'Active'], ['rejected', 'Rejected']];
const inr = (v) => Number(v || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const payTo = (x) => [x.upi_id && `UPI ${x.upi_id}`, x.bank_details].filter(Boolean).join(' · ') || '—';

export default function Influencers() {
  const [tab, setTab] = useState('pending');
  const [data, setData] = useState({ counts: {}, results: [] });
  const [payouts, setPayouts] = useState({ min_payout: '100.00', results: [] });
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const load = useCallback(() => {
    if (tab === 'payouts') {
      return API.get('/influencers/payouts/').then(({ data: d }) => setPayouts(d))
        .catch(() => setError('Failed to load payouts.'));
    }
    return API.get('/influencers/list/', { params: { status: tab } })
      .then(({ data: d }) => setData(d)).catch(() => setError('Failed to load influencers.'));
  }, [tab]);
  useEffect(() => { setError(''); setNotice(''); load(); }, [load]);

  const review = async (inf, action) => {
    if (action === 'reject' && !window.confirm(`Reject @${inf.instagram_id}?`)) return;
    try { await API.post(`/influencers/${inf.id}/review/`, { action }); load(); }
    catch { setError('Could not update this influencer.'); }
  };

  // The amount sent is the one on screen: the server refuses if it has changed.
  const markPaid = async (row) => {
    const utr = window.prompt(`Paid ₹${inr(row.owed)} to ${row.name} (@${row.instagram_id}).\nEnter the UTR / reference:`);
    if (!utr || !utr.trim()) return;
    if (!window.confirm(`Mark ₹${inr(row.owed)} as paid to ${row.name}?`)) return;
    setError(''); setNotice('');
    try {
      await API.post('/influencers/payouts/mark-paid/', { influencer_id: row.influencer_id, amount: row.owed, utr: utr.trim() });
      setNotice(`Marked ₹${inr(row.owed)} paid to ${row.name}.`);
      load();
    } catch (err) { setError(err?.response?.data?.message || 'Could not mark this paid.'); }
  };

  return (
    <div>
      <ul className="nav nav-pills mb-3" role="tablist">
        {TABS.map(([k, name]) => (
          <li className="nav-item" key={k}>
            <button type="button" role="tab" aria-selected={tab === k} className={`nav-link ${tab === k ? 'active' : ''}`} onClick={() => setTab(k)}>
              {name} ({data.counts[k] ?? 0})
            </button>
          </li>
        ))}
        <li className="nav-item">
          <button type="button" role="tab" aria-selected={tab === 'payouts'} className={`nav-link ${tab === 'payouts' ? 'active' : ''}`} onClick={() => setTab('payouts')}>
            Payouts
          </button>
        </li>
      </ul>
      {error && <div className="alert alert-danger py-2" role="alert">{error}</div>}
      {notice && <div className="alert alert-success py-2" role="status">{notice}</div>}

      {tab === 'payouts' ? (
        payouts.results.length === 0 ? <p className="text-muted">Nobody is owed anything.</p> : (
          <div>
            <p className="small text-muted">Pay by UPI or bank, then record it here. Paid once ₹{inr(payouts.min_payout)} is owed.</p>
            {payouts.results.map((r) => (
              <div className="card mb-2" key={r.influencer_id}>
                <div className="card-body py-2">
                  <div className="d-flex justify-content-between align-items-start gap-2">
                    <div>
                      <div className="fw-semibold">{r.name} <span className="text-muted fw-normal">· @{r.instagram_id}</span></div>
                      <div className="small text-muted">{r.mobile}</div>
                    </div>
                    <div className="fs-5 fw-bold text-nowrap">₹{inr(r.owed)}</div>
                  </div>
                  <div className="small mt-1" style={{ wordBreak: 'break-word' }}>Pay to: {payTo(r)}</div>
                  <div className="d-flex justify-content-between align-items-center mt-2">
                    <span className="small text-muted">{r.visits} completed visits</span>
                    {r.payable
                      ? <button type="button" className="btn btn-sm btn-success" onClick={() => markPaid(r)}>Mark paid</button>
                      : <span className="small text-muted">Below ₹{inr(payouts.min_payout)}</span>}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )
      ) : data.results.length === 0 ? <p className="text-muted">No {tab} influencers.</p> : (
        <div>
          {data.results.map((x) => (
            <div className="card mb-2" key={x.id}>
              <div className="card-body py-2">
                <div className="d-flex justify-content-between align-items-start gap-2">
                  <div>
                    <div className="fw-semibold">{x.name}</div>
                    <div className="small text-muted">{x.mobile} · joined {String(x.created).slice(0, 10)}</div>
                  </div>
                  <span className="badge bg-secondary">{x.code}</span>
                </div>
                {x.old_codes?.length > 0 && (
                  <div className="small text-muted">Changed from {x.old_codes.join(', ')} (still works)</div>
                )}
                <div className="mt-1"><a href={x.instagram_url} target="_blank" rel="noreferrer">@{x.instagram_id}</a></div>
                <div className="small mt-1" style={{ wordBreak: 'break-word' }}>Pay to: {payTo(x)}</div>
                <div className="d-flex flex-wrap gap-3 small mt-2">
                  <span>Bookings <b>{x.stats.bookings}</b></span>
                  <span>Done <b>{x.stats.completed}</b></span>
                  <span>Earned <b>₹{inr(x.stats.earned)}</b></span>
                  <span>Coming <b>₹{inr(x.stats.coming)}</b></span>
                  <span>Owed <b>₹{inr(x.stats.owed)}</b></span>
                </div>
                <div className="mt-2">
                  {x.status !== 'active' && <button type="button" className="btn btn-sm btn-success me-2" onClick={() => review(x, 'approve')}>Approve</button>}
                  {x.status !== 'rejected' && <button type="button" className="btn btn-sm btn-danger" onClick={() => review(x, 'reject')}>Reject</button>}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
