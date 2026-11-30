import { useCallback, useEffect, useState } from 'react';
import API from '../services/api';
import { SHOP_TYPES } from '../shop/ShopShell';
import { adminCSS } from './adminStyles';

const TABS = [['pending', 'Pending'], ['active', 'Active'], ['rejected', 'Rejected']];

export default function Shops() {
  const [tab, setTab] = useState('pending');
  const [data, setData] = useState({ counts: {}, results: [] });
  const [error, setError] = useState('');

  const load = useCallback(() => (
    API.get('/shops/list/', { params: { status: tab } }).then(({ data: d }) => setData(d)).catch(() => setError('Failed to load shops.'))
  ), [tab]);
  useEffect(() => { load(); }, [load]);

  const review = async (shop, action) => {
    if (action === 'reject' && !window.confirm(`Reject ${shop.shop_name}?`)) return;
    try { await API.post(`/shops/${shop.id}/review/`, { action }); load(); }
    catch { setError('Could not update this shop.'); }
  };

  return (
    <div>
      <style>{adminCSS}</style>
      <ul className="nav nav-pills mb-3" role="tablist">
        {TABS.map(([k, name]) => (
          <li className="nav-item" key={k}>
            <button type="button" role="tab" aria-selected={tab === k} className={`nav-link ${tab === k ? 'active' : ''}`} onClick={() => setTab(k)}>
              {name} ({data.counts[k] ?? 0})
            </button>
          </li>
        ))}
      </ul>
      {error && <div className="alert alert-danger py-2">{error}</div>}
      {data.results.length === 0 ? <p className="text-muted">No {tab} shops.</p> : (
        <div className="table-responsive adm-mcard">
          <table className="table table-sm align-middle bg-white adm-mtable">
            <thead><tr><th>Shop</th><th>Type</th><th>Owner</th><th>Mobile</th><th>City</th><th>Address</th><th>Registered</th><th>Bookings</th><th /></tr></thead>
            <tbody>
              {data.results.map(s => (
                <tr key={s.id}>
                  <td className="fw-semibold adm-main">{s.shop_name}</td>
                  <td data-label="Type">{SHOP_TYPES[s.shop_type] || SHOP_TYPES.stationery}</td>
                  <td data-label="Owner">{s.owner_name}</td><td data-label="Mobile">{s.mobile}</td><td data-label="City">{s.city}</td>
                  <td data-label="Address">{s.address}</td><td data-label="Registered">{String(s.created).slice(0, 10)}</td>
                  <td data-label="Bookings">{s.bookings}</td>
                  <td className="text-nowrap text-end adm-actions">
                    {s.status !== 'active' && <button type="button" className="btn btn-sm btn-success me-1" onClick={() => review(s, 'approve')}>Approve</button>}
                    {s.status !== 'rejected' && <button type="button" className="btn btn-sm btn-danger" onClick={() => review(s, 'reject')}>Reject</button>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
