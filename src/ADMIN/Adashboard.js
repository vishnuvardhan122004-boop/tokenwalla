// ADMIN/Adashboard.js — with pending-hospital badge on sidebar nav
import React, { useEffect, useRef, useState } from 'react';
import { NavLink, Outlet, useNavigate, useLocation } from 'react-router';
import API from '../services/api';
import DailyOps from './DailyOps';
import PaidNoToken from './PaidNoToken';
import { collectedText } from './Reports';

/* ── Overview panel ─────────────────────────────────────────────────────────── */
const Overview = ({ pendingCount }) => {
  const [stats,   setStats]   = useState({ total: 0, completed: 0, waiting: 0, bookings: [] });
  // The server's totals over every account; the old page counted the 500 it loaded.
  const [people,  setPeople]  = useState({ total: 0, patient: '—', hospital: '—' });
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState('');

  useEffect(() => {
    Promise.all([
      API.get('/payment/reports/'),
      API.get('/auth/users/?page_size=1'),
    ])
      .then(([rReports, rUsers]) => {
        setStats(rReports.data);
        const { count, summary } = rUsers.data || {};
        const byRole = summary?.by_role;
        setPeople({
          total:    summary?.registered ?? count ?? 0,
          // An older server has no by_role: say nothing rather than count one row.
          patient:  byRole ? (byRole.patient  || 0) : '—',
          hospital: byRole ? (byRole.hospital || 0) : '—',
        });
      })
      .catch(() => setError('Failed to load dashboard data.'))
      .finally(() => setLoading(false));
  }, []);

  const STATUS_STYLES = {
    COMPLETED:   { bg: '#EAF3DE', text: '#3B6D11', border: '#97C459', label: 'Completed'   },
    CONFIRMED:   { bg: '#FAEEDA', text: '#854F0B', border: '#EF9F27', label: 'Confirmed'   },
    IN_PROGRESS: { bg: '#E6F1FB', text: '#185FA5', border: '#85B7EB', label: 'In Progress' },
    ON_HOLD:     { bg: '#FAEEDA', text: '#854F0B', border: '#EF9F27', label: 'On Hold'     },
    CANCELLED:   { bg: '#F1F5F9', text: '#64748B', border: '#E2E8F0', label: 'Cancelled'   },
    NO_SHOW:     { bg: '#F1F5F9', text: '#64748B', border: '#E2E8F0', label: 'No Show'     },
  };

  if (loading) return (
    <div style={{ display: 'flex', justifyContent: 'center', padding: '80px 0' }}>
      <div style={{ width: 36, height: 36, border: '3px solid #B5D4F4', borderTopColor: '#185FA5', borderRadius: '50%', animation: 'ovSpin 0.7s linear infinite' }} />
      <style>{`@keyframes ovSpin{to{transform:rotate(360deg)}}`}</style>
    </div>
  );

  if (error) return (
    <div style={{ background: '#FCEBEB', border: '1px solid #F09595', borderRadius: 12, padding: '14px 18px', color: '#A32D2D', fontSize: 14 }}>
      <i className="bi bi-exclamation-triangle me-1" />{error}
    </div>
  );

  const bookingsArr  = Array.isArray(stats.bookings) ? stats.bookings : [];
  const inProgress   = bookingsArr.filter(b => b.status === 'IN_PROGRESS').length;

  const statCards = [
    { icon: 'bi-people', label: 'Total Users',    val: people.total,         accent: '#185FA5' },
    { icon: 'bi-hospital', label: 'Total Bookings', val: stats.total || 0,     accent: '#0EA5E9' },
    { icon: 'bi-check-circle', label: 'Completed',      val: stats.completed || 0,  accent: '#3B6D11' },
    { icon: 'bi-hourglass-split', label: 'Waiting',        val: stats.waiting || 0,   accent: '#854F0B' },
    { icon: 'bi-arrow-repeat', label: 'In Progress',    val: inProgress,           accent: '#0EA5E9' },
    { icon: 'bi-clipboard-pulse', label: 'Patients',       val: people.patient,       accent: '#7C3AED' },
    { icon: 'bi-buildings', label: 'Hospitals',      val: people.hospital,       accent: '#0D9488' },
    { icon: 'bi-cash-coin', label: 'Paid online, after refunds', val: collectedText(stats.collected, 0), accent: '#185FA5' },
  ];

  return (
    <>
      <style>{`
        .ov-heading { margin-bottom: 22px; }
        .ov-heading h2 { font-family:'Plus Jakarta Sans',sans-serif; font-size:1.35rem; font-weight:800; color:#0F172A; margin-bottom:3px; }
        .ov-heading p  { font-size:13px; color:#687789; }
        .ov-alert { display:flex; align-items:flex-start; gap:12px; background:#FAEEDA; border:1px solid #EF9F27; border-radius:14px; padding:14px 18px; margin-bottom:20px; }
        .ov-alert-icon { font-size:1.2rem; flex-shrink:0; margin-top:1px; }
        .ov-alert-text { font-size:14px; font-weight:600; color:#854F0B; margin-bottom:2px; }
        .ov-alert-sub  { font-size:12px; color:#854F0B; opacity:0.75; }
        .ov-alert-link { display:inline-flex; align-items:center; gap:5px; margin-top:8px; background:rgba(255,255,255,0.7); border:1px solid #EF9F27; border-radius:7px; padding:5px 12px; font-size:12px; font-weight:700; color:#854F0B; text-decoration:none; cursor:pointer; }
        .ov-alert-link:hover { background:#fff; }
        .ov-grid { display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin-bottom:24px; }
        .ov-card { background:#fff; border:1px solid #B5D4F4; border-radius:16px; padding:20px 18px; position:relative; overflow:hidden; }
        .ov-card-bar { position:absolute; top:0; left:0; right:0; height:3px; }
        .ov-card-icon { font-size:1.5rem; margin-bottom:10px; display:block; }
        .ov-card-val { font-family:'Plus Jakarta Sans',sans-serif; font-size:1.75rem; font-weight:800; color:#0F172A; line-height:1; margin-bottom:3px; }
        .ov-card-label { font-size:13px; color:#64748B; }
        .ov-table-wrap { background:#fff; border:1px solid #B5D4F4; border-radius:16px; overflow:hidden; }
        .ov-table-head { padding:16px 20px; border-bottom:1px solid #E6F1FB; display:flex; align-items:center; justify-content:space-between; }
        .ov-table-title { font-family:'Plus Jakarta Sans',sans-serif; font-size:14px; font-weight:700; color:#0F172A; }
        .ov-table-sub   { font-size:12px; color:#687789; }
        table.ov-table  { width:100%; border-collapse:collapse; }
        table.ov-table th { padding:10px 18px; text-align:left; font-size:11px; font-weight:600; letter-spacing:1px; text-transform:uppercase; color:#687789; background:#F8FAFC; border-bottom:1px solid #E6F1FB; }
        table.ov-table td { padding:12px 18px; font-size:14px; border-bottom:1px solid #E6F1FB; color:#1E293B; vertical-align:middle; }
        table.ov-table tr:last-child td { border-bottom:none; }
        table.ov-table tr:hover td { background:#F4F9FF; }
        .ov-token  { font-family:'DM Mono',monospace; font-size:13px; color:#185FA5; font-weight:500; }
        .ov-badge  { display:inline-flex; align-items:center; padding:3px 10px; border-radius:100px; font-size:12px; font-weight:600; border:1px solid transparent; }
        .ov-empty  { text-align:center; padding:48px 20px; color:#687789; font-size:14px; }
        @media(max-width:900px){ .ov-grid{grid-template-columns:repeat(2,1fr);} }
        @media(max-width:500px){ .ov-grid{grid-template-columns:1fr 1fr;} }
        @media(max-width:767.98px){
          .ov-table-wrap { background:none; border:none; border-radius:0; overflow:visible; }
          .ov-table-head { padding:0 0 12px; border:none; }
          table.ov-table thead { display:none; }
          table.ov-table, table.ov-table tbody, table.ov-table tr, table.ov-table td { display:block; }
          table.ov-table tr { background:#fff; border:1px solid #B5D4F4; border-radius:14px; padding:12px 14px; margin-bottom:10px; }
          table.ov-table td { padding:5px 0; border:none; text-align:right; }
          table.ov-table tr:hover td { background:none; }
          table.ov-table td[data-label] { display:flex; justify-content:space-between; align-items:center; gap:12px; }
          table.ov-table td[data-label]::before { content:attr(data-label); font-size:11px; font-weight:600; letter-spacing:1px; text-transform:uppercase; color:#687789; text-align:left; }
          table.ov-table td.ov-main { text-align:left; padding-bottom:8px; }
        }
      `}</style>

      <div className="ov-heading">
        <h2>Platform Overview</h2>
        <p>Real-time stats across the TokenWalla platform</p>
      </div>

      {/* Today's check — first thing on the page, because it's the thing that
          gets looked at every day. Renders nothing until it has loaded, so it
          never delays the rest of the dashboard. */}
      <DailyOps />
      <PaidNoToken />

      {/* Pending hospitals alert on overview */}
      {pendingCount > 0 && (
        <div className="ov-alert">
          <div className="ov-alert-icon"><i className="bi bi-bell me-1" /></div>
          <div>
            <div className="ov-alert-text">
              {pendingCount} hospital{pendingCount > 1 ? 's' : ''} awaiting approval
            </div>
            <div className="ov-alert-sub">
              These hospitals have registered but cannot log in until you approve them.
            </div>
            <NavLink to="hospitals" className="ov-alert-link">
              Review now →
            </NavLink>
          </div>
        </div>
      )}

      <div className="ov-grid">
        {statCards.map(({ icon, label, val, accent }) => (
          <div className="ov-card" key={label}>
            <div className="ov-card-bar" style={{ background: accent }} />
            <span className="ov-card-icon"><i className={`bi ${icon}`} /></span>
            <div className="ov-card-val">{val}</div>
            <div className="ov-card-label">{label}</div>
          </div>
        ))}
      </div>

      <div className="ov-table-wrap">
        <div className="ov-table-head">
          <div>
            <div className="ov-table-title"><i className="bi bi-clock me-1" />Recent Bookings</div>
            <div className="ov-table-sub">
              Last {Math.min(bookingsArr.length, 10)}
            </div>
          </div>
        </div>
        {bookingsArr.length === 0 ? (
          <div className="ov-empty">No bookings yet.</div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table className="ov-table">
              <thead>
                <tr>
                  <th>Token</th><th>Patient</th><th>Doctor</th>
                  <th>Date</th><th>Slot</th><th>₹</th><th>Status</th>
                </tr>
              </thead>
              <tbody>
                {bookingsArr.slice(0, 10).map(b => {
                  const st = STATUS_STYLES[b.status] || STATUS_STYLES.CANCELLED;
                  return (
                    <tr key={b.id}>
                      <td className="ov-main"><span className="ov-token">{b.token}</span></td>
                      <td data-label="Patient" style={{ fontWeight: 500 }}>{b.patient_name || b.user_name || '—'}</td>
                      <td data-label="Doctor" style={{ color: '#64748B' }}>{b.doctor_name || '—'}</td>
                      <td data-label="Date" style={{ color: '#64748B' }}>{b.date || '—'}</td>
                      <td data-label="Slot" style={{ color: '#64748B' }}>{b.slot || '—'}</td>
                      <td data-label="₹" style={{ fontWeight: 600 }}>₹{b.amount || 0}</td>
                      <td data-label="Status">
                        <span className="ov-badge" style={{ background: st.bg, color: st.text, borderColor: st.border }}>
                          {st.label}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
};

/* ── Shell ───────────────────────────────────────────────────────────────────── */
const Adashboard = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [user,         setUser]         = useState(null);
  const [pendingCount, setPendingCount] = useState(0);
  const [shopsPending, setShopsPending] = useState(0);
  const [influencersPending, setInfluencersPending] = useState(0);
  const mnavRef = useRef(null);

  // Centre the current section's pill in the phone nav strip; opening e.g.
  // /Adashboard/payouts left it scrolled off to the right. scrollLeft, not
  // scrollIntoView, so the page itself never jumps. No-op on desktop (hidden).
  useEffect(() => {
    const nav = mnavRef.current, active = nav?.querySelector('.active');
    if (nav && active) nav.scrollLeft = active.offsetLeft - (nav.clientWidth - active.offsetWidth) / 2;
  }, [location.pathname]);

  useEffect(() => {
    const stored = localStorage.getItem('user');
    try {
      if (!stored) { navigate('/2004'); return; }
      const u = JSON.parse(stored);
      if (u.role !== 'admin') { navigate('/2004'); return; }
      setUser(u);
    } catch { navigate('/2004'); }
  }, [navigate]);

  // ── Fetch pending hospital count for the badge ──
  useEffect(() => {
    API.get('/hospitals/admin/all/')
      .then(({ data }) => {
        const list  = Array.isArray(data) ? data : data?.results || [];
        setPendingCount(list.filter(h => h.status === 'pending').length);
      })
      .catch(() => {});
  }, [location.pathname]); // refresh count when navigating between admin pages

  useEffect(() => {
    API.get('/shops/list/?status=pending')
      .then(({ data }) => setShopsPending(data?.counts?.pending || 0))
      .catch(() => {});
  }, [location.pathname]);

  useEffect(() => {
    API.get('/influencers/list/?status=pending')
      .then(({ data }) => setInfluencersPending(data?.counts?.pending || 0))
      .catch(() => {});
  }, [location.pathname]);

  const logout = () => {
    localStorage.removeItem('access');
    localStorage.removeItem('refresh');
    localStorage.removeItem('user');
    navigate('/');
    window.location.reload();
  };

  const initials = (name) =>
    name ? name.split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2) : 'AD';

  const isOverview = location.pathname === '/Adashboard' || location.pathname === '/Adashboard/';

  const PAGE_LABELS = {
    '/Adashboard/user-management': 'User Management',
    '/Adashboard/hospitals':       'Hospitals & Doctors',
    '/Adashboard/shops':           'Shops',
    '/Adashboard/influencers':     'Influencers',
    '/Adashboard/reports':         'Reports',
    '/Adashboard/payouts':         'Doctor Payouts',
    '/Adashboard/hospital-staff':  'Hospital Staff',
    '/Adashboard/support':         'Support',
    '/Adashboard/settings':        'Settings',
  };
  const pageLabel = PAGE_LABELS[location.pathname] || 'Overview';

  const NAV_ITEMS = [
    // `end`: otherwise /Adashboard matches every admin page and stays lit.
    { to: '/Adashboard',     icon: 'bi-speedometer2', label: 'Overview',     badge: null, end: true },
    { to: 'user-management', icon: 'bi-people', label: 'User Management',     badge: null         },
    { to: 'hospitals',       icon: 'bi-hospital', label: 'Hospitals / Doctors',  badge: pendingCount },
    { to: 'shops',           icon: 'bi-shop', label: 'Shops',                badge: shopsPending },
    { to: 'influencers',     icon: 'bi-megaphone', label: 'Influencers',          badge: influencersPending },
    { to: 'reports',         icon: 'bi-clipboard', label: 'Reports',              badge: null         },
    { to: 'payouts',         icon: 'bi-cash-stack', label: 'Doctor Payouts',       badge: null         },
    { to: 'hospital-staff',  icon: 'bi-person-badge', label: 'Hospital Staff',     badge: null         },
    { to: 'support',         icon: 'bi-headset', label: 'Support',              badge: null         },
    { to: 'settings',        icon: 'bi-gear', label: 'Settings',             badge: null         },
  ];

  // Rendered twice: in the sidebar, and in the phone strip that replaces it.
  const navLinks = NAV_ITEMS.map(item => (
    <NavLink
      key={item.to}
      to={item.to}
      end={item.end}
      className={({ isActive }) => `adb-nav-link${isActive ? ' active' : ''}`}
    >
      <span className="adb-nav-icon"><i className={`bi ${item.icon}`} /></span>
      {item.label}
      {item.badge > 0 && (
        <span className="adb-nav-badge">{item.badge}</span>
      )}
    </NavLink>
  ));

  return (
    <>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&family=DM+Sans:wght@300;400;500&family=DM+Mono:wght@400;500&display=swap');
        *, *::before, *::after { box-sizing: border-box; }
        .adb-shell { display:flex; min-height:100vh; font-family:'DM Sans',sans-serif; }
        .adb-aside { width:240px; flex-shrink:0; background:#042C53; display:flex; flex-direction:column; position:sticky; top:0; height:100vh; overflow-y:auto; }
        .adb-brand { display:flex; align-items:center; gap:10px; padding:20px 18px 18px; border-bottom:1px solid rgba(255,255,255,0.08); }
        .adb-brand-logo { width:36px; height:36px; border-radius:10px; overflow:hidden; flex-shrink:0; box-shadow:0 2px 8px rgba(0,0,0,0.3); }
        .adb-brand-logo img { width:100%; height:100%; object-fit:cover; display:block; }
        .adb-brand-name { font-family:'Plus Jakarta Sans',sans-serif; font-size:1rem; font-weight:800; color:#fff; line-height:1.2; margin:0; }
        .adb-brand-name .acc { color:#85B7EB; }
        .adb-brand-sub { font-size:10px; color:rgba(255,255,255,0.35); margin:0; }
        .adb-nav { flex:1; padding:12px 10px; }
        .adb-nav-label { font-size:10px; font-weight:700; letter-spacing:2px; text-transform:uppercase; color:rgba(255,255,255,0.25); padding:10px 10px 6px; display:block; }
        .adb-nav-link { display:flex; align-items:center; gap:10px; padding:10px 12px; border-radius:10px; margin-bottom:2px; font-size:14px; font-weight:500; color:rgba(255,255,255,0.55); text-decoration:none; transition:all 0.15s; position:relative; }
        .adb-nav-link:hover { background:rgba(255,255,255,0.06); color:rgba(255,255,255,0.9); text-decoration:none; }
        .adb-nav-link.active { background:#185FA5; color:#fff; font-weight:600; }
        .adb-nav-icon { width:30px; height:30px; border-radius:8px; background:rgba(255,255,255,0.07); display:flex; align-items:center; justify-content:center; font-size:14px; flex-shrink:0; }
        .adb-nav-link.active .adb-nav-icon { background:rgba(255,255,255,0.15); }

        /* ── Pending badge on nav item ── */
        .adb-nav-badge {
          margin-left: auto;
          background: #EF9F27; color: #fff;
          border-radius: 100px; padding: 1px 8px;
          font-size: 11px; font-weight: 800;
          animation: adbBadgePulse 2.5s ease-in-out infinite;
          flex-shrink: 0;
        }
        @keyframes adbBadgePulse { 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:0.75;transform:scale(0.95)} }

        .adb-footer { padding:12px 10px; border-top:1px solid rgba(255,255,255,0.08); }
        .adb-user-row { display:flex; align-items:center; gap:10px; padding:10px 12px; border-radius:10px; background:rgba(255,255,255,0.05); margin-bottom:8px; }
        .adb-avatar { width:30px; height:30px; border-radius:50%; background:#185FA5; color:#fff; display:flex; align-items:center; justify-content:center; font-family:'Plus Jakarta Sans',sans-serif; font-size:11px; font-weight:800; flex-shrink:0; }
        .adb-user-name { font-size:13px; font-weight:600; color:rgba(255,255,255,0.8); margin:0; }
        .adb-user-role { font-size:10px; color:rgba(255,255,255,0.3); margin:0; }
        .adb-logout { display:flex; align-items:center; gap:8px; width:100%; padding:9px 12px; border-radius:9px; background:rgba(163,45,45,0.15); border:1px solid rgba(240,149,149,0.2); color:#F09595; font-size:13px; font-weight:500; cursor:pointer; transition:all 0.15s; font-family:'DM Sans',sans-serif; }
        .adb-logout:hover { background:rgba(163,45,45,0.25); border-color:rgba(240,149,149,0.4); }
        /* min-width:0 — a flex child defaults to min-width:auto, so the widest
           table or grid inside set the page width and the whole admin panel
           scrolled sideways on a phone (296-573px past a 320px screen). */
        .adb-main { flex:1; min-width:0; display:flex; flex-direction:column; background:#F4F9FF; min-height:100vh; }
        .adb-topbar { background:#fff; border-bottom:1px solid #B5D4F4; padding:0 28px; height:60px; display:flex; align-items:center; justify-content:space-between; position:sticky; top:0; z-index:100; flex-shrink:0; }
        .adb-page-title { font-family:'Plus Jakarta Sans',sans-serif; font-size:1rem; font-weight:700; color:#0F172A; margin:0; display:flex; align-items:center; gap:10px; }
        .adb-topbar-pending { background: #FAEEDA; border: 1px solid #EF9F27; border-radius: 100px; padding: 3px 12px; font-size: 12px; font-weight: 700; color: #854F0B; }
        .adb-badge { display:flex; align-items:center; gap:6px; background:#E6F1FB; border:1px solid #B5D4F4; border-radius:100px; padding:4px 12px; font-size:12px; font-weight:600; color:#185FA5; }
        .adb-dot { width:6px; height:6px; border-radius:50%; background:#3B6D11; animation:adbPulse 2s infinite; }
        @keyframes adbPulse { 0%,100%{opacity:1} 50%{opacity:0.4} }
        .adb-content { flex:1; padding:28px; }
        .adb-mnav { display:none; }
        @media (max-width: 800px) {
          .adb-aside { display:none; } .adb-content { padding:16px; } .adb-topbar { padding:0 16px; }
          .adb-badge { display:none; }
          /* block, not flex: an anonymous flex item can't ellipsis, and the 60px
             topbar can't grow — the strip below is sticky at exactly top:60px. */
          .adb-page-title { display:block; min-width:0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
          .adb-topbar-pending { margin-left:8px; }
          /* The sidebar's own links, laid out as a scrollable strip */
          .adb-mnav { display:flex; gap:6px; overflow-x:auto; padding:8px 16px; background:#042C53; position:sticky; top:60px; z-index:99; scrollbar-width:none; }
          .adb-mnav::-webkit-scrollbar { display:none; }
          .adb-mnav .adb-nav-link { flex-shrink:0; margin:0; padding:6px 12px 6px 6px; white-space:nowrap; }
          .adb-mnav .adb-logout { width:auto; flex-shrink:0; white-space:nowrap; min-height:42px; }
        }
      `}</style>

      <div className="adb-shell">
        <aside className="adb-aside">
          <div className="adb-brand">
            <div className="adb-brand-logo"><img src="/logo.png" alt="TW" /></div>
            <div>
              <div className="adb-brand-name"><span className="acc">Token</span>walla</div>
              <div className="adb-brand-sub">Admin Panel</div>
            </div>
          </div>

          <nav className="adb-nav">
            <span className="adb-nav-label">Navigation</span>
            {navLinks}
          </nav>

          <div className="adb-footer">
            {user && (
              <div className="adb-user-row">
                <div className="adb-avatar">{initials(user.name || user.username)}</div>
                <div>
                  <div className="adb-user-name">{user.name || user.username || 'Admin'}</div>
                  <div className="adb-user-role">Administrator</div>
                </div>
              </div>
            )}
            <button className="adb-logout" onClick={logout}><i className="bi bi-box-arrow-right me-1" />Sign Out</button>
          </div>
        </aside>

        <main className="adb-main">
          <div className="adb-topbar">
            <div className="adb-page-title">
              Admin Dashboard — {pageLabel}
              {pageLabel === 'Hospitals & Doctors' && pendingCount > 0 && (
                <span className="adb-topbar-pending"><i className="bi bi-hourglass-split me-1" />{pendingCount} pending</span>
              )}
            </div>
            <div className="adb-badge"><span className="adb-dot" /> Admin</div>
          </div>
          <nav className="adb-mnav" ref={mnavRef}>
            {navLinks}
            <button className="adb-logout" onClick={logout}><i className="bi bi-box-arrow-right me-1" />Sign Out</button>
          </nav>
          <div className="adb-content">
            {isOverview ? <Overview pendingCount={pendingCount} /> : <Outlet />}
          </div>
        </main>
      </div>
    </>
  );
};

export default Adashboard;