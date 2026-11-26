import { useState, useEffect } from 'react';

const Settings = () => {
  const [user,  setUser]  = useState(null);

  useEffect(() => {
    const stored = localStorage.getItem('user');
    if (stored) setUser(JSON.parse(stored));
  }, []);

  return (
    <>
      <style>{`
        .st-header { margin-bottom: 24px; }
        .st-title { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.4rem; font-weight: 800; color: var(--gray-900); margin-bottom: 4px; }
        .st-sub { font-size: 14px; color: var(--gray-400); }
        .st-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
        .st-card { background: #fff; border: 1px solid var(--blue-100); border-radius: 16px; padding: 24px; }
        .st-card-title { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 15px; font-weight: 700; color: var(--gray-900); margin-bottom: 20px; padding-bottom: 14px; border-bottom: 1px solid var(--blue-50); }
        .st-field { margin-bottom: 16px; }
        .st-field label { display: block; font-size: 12px; font-weight: 600; color: var(--gray-600); margin-bottom: 6px; }
        .st-field input { width: 100%; background: var(--gray-50); border: 1px solid var(--blue-100); border-radius: 11px; padding: 11px 14px; font-family: 'DM Sans', sans-serif; font-size: 14px; color: var(--gray-900); outline: none; transition: all 0.15s; }
        .st-field input:focus { border-color: var(--blue-400); background: #fff; box-shadow: 0 0 0 3px rgba(55,138,221,0.12); }
        .st-field input[readonly], .st-field input:disabled { background: var(--gray-100); color: var(--gray-400); cursor: not-allowed; }
        .st-sys-row { display: flex; justify-content: space-between; align-items: center; padding: 11px 0; border-bottom: 1px solid var(--blue-50); font-size: 14px; }
        .st-sys-row:last-child { border-bottom: none; }
        .st-sys-label { color: var(--gray-500); }
        .st-sys-val { font-weight: 600; color: var(--gray-900); }
        @media (max-width: 800px) { .st-grid { grid-template-columns: 1fr; } }
      `}</style>

      <div className="st-header">
        <div className="st-title"><i className="bi bi-gear me-1" />Settings</div>
        <div className="st-sub">Your admin account and what the platform runs on</div>
      </div>

      <div className="st-grid">
        {/* Profile */}
        <div className="st-card">
          <div className="st-card-title"><i className="bi bi-person-circle me-1" />Admin Profile</div>
          <div className="st-field">
            <label htmlFor="set-your-name">Full Name</label>
            <input id="set-your-name" type="text" value={user?.name || ''} readOnly />
          </div>
          <div className="st-field">
            <label htmlFor="set-mobile-number">Mobile Number</label>
            <input id="set-mobile-number" type="text" value={user?.mobile || ''} readOnly />
          </div>
          <div className="st-field">
            <label htmlFor="set-role">Role</label>
            <input id="set-role" type="text" value="Administrator" disabled />
          </div>
        </div>

        {/* System Info */}
        <div className="st-card">
          <div className="st-card-title"><i className="bi bi-display me-1" />System Information</div>
          {[
            { label: 'Platform',        value: 'TokenWalla'            },
            { label: 'Backend',         value: 'Django REST Framework' },
            { label: 'Payment Gateway', value: 'Razorpay'              },
            { label: 'Database',        value: 'PostgreSQL'            },
            { label: 'Media Storage',   value: 'Cloudinary'            },
          ].map(({ label, value }) => (
            <div className="st-sys-row" key={label}>
              <span className="st-sys-label">{label}</span>
              <span className="st-sys-val">{value}</span>
            </div>
          ))}
        </div>
      </div>
    </>
  );
};

export default Settings;