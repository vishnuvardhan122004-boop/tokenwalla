import { Link, useNavigate } from 'react-router';
import API from '../services/api';

// The page frame for every signed-in shop screen: brand, a log-out, a 960px column.
// `.no-print` hides the bar when the slip is printed.
export default function ShopShell({ children, wide }) {
  const navigate = useNavigate();
  const logout = async () => {
    try { await API.post('/auth/logout/', { refresh: localStorage.getItem('refresh') }); } catch { /* signing out anyway */ }
    ['access', 'refresh', 'user'].forEach(k => localStorage.removeItem(k));
    navigate('/login');
  };
  return (
    <div style={{ minHeight: '100vh', background: 'var(--gray-50, #F8FAFC)' }}>
      <div className="no-print d-flex align-items-center justify-content-between px-3 py-2 bg-white border-bottom">
        <Link to="/shop" className="d-flex align-items-center gap-2 text-decoration-none" style={{ fontWeight: 800, color: 'var(--tw-ink, #0F1B2A)' }}>
          <img src="/logo.png" alt="" width="28" height="28" style={{ borderRadius: 8 }} />
          <span><span style={{ color: 'var(--tw-blue-600, #185FA5)' }}>Token</span>walla</span>
        </Link>
        <button type="button" className="btn btn-sm btn-outline-secondary" onClick={logout}>Log out</button>
      </div>
      <div className="mx-auto px-3 py-3" style={{ maxWidth: wide ? 960 : 560 }}>{children}</div>
    </div>
  );
}

export const rupees = v => `₹${Number(v || 0).toFixed(2)}`;
// ROADMAP 72d: the shop's type is a label only; the deal is the same.
export const SHOP_TYPES = { stationery: 'Stationery / Xerox', medical: 'Medical store' };
