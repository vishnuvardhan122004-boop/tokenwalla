// src/ADMIN/adminStyles.js: the admin pages' shared stylesheet (ROADMAP 89 slice 5).
// The po-* classes were defined only inside Payouts.js, so Hospital Staff and the
// incentive detail, which use them, rendered unstyled anywhere else. adm-mtable
// turns any admin table into one card per row on a phone, the pattern Payouts,
// Reports and Support already use: put adm-mcard on the wrapper, adm-mtable on the
// table, data-label on each cell and adm-main on the row's title cell.

export const adminCSS = `
  .po-header { margin-bottom: 24px; }
  .po-title { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.4rem; font-weight: 800; color: var(--gray-900); margin-bottom: 4px; }
  .po-sub { font-size: 14px; color: var(--gray-400); }
  .po-note { display: flex; gap: 10px; background: var(--blue-50); border: 1px solid var(--tw-line); border-radius: 12px; padding: 12px 16px; font-size: 13px; color: var(--blue-700); line-height: 1.6; margin-bottom: 20px; }
  .po-stats { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; margin-bottom: 24px; max-width: 520px; }
  .po-stat { background: #fff; border: 1px solid var(--tw-line); border-radius: 16px; padding: 20px 22px; position: relative; overflow: hidden; }
  .po-stat::before { content:''; position:absolute; top:0;left:0;right:0;height:3px; background: var(--blue-600); }
  .po-stat.due::before { background: var(--color-warning-text); }
  .po-stat-val { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.8rem; font-weight: 800; color: var(--gray-900); line-height: 1; margin-bottom: 4px; }
  .po-stat-label { font-size: 13px; color: var(--gray-500); }
  .po-card { background: #fff; border: 1px solid var(--tw-line); border-radius: 16px; overflow: hidden; }
  .po-table { width: 100%; border-collapse: collapse; }
  .po-table th { padding: 11px 18px; text-align: left; font-size: 11px; font-weight: 600; letter-spacing: 1px; text-transform: uppercase; color: var(--gray-400); background: var(--gray-50); border-bottom: 1px solid var(--blue-50); }
  .po-table td { padding: 12px 18px; font-size: 14px; border-bottom: 1px solid var(--blue-50); vertical-align: middle; color: var(--gray-800); }
  .po-table tr:last-child td { border-bottom: none; }
  .po-table tr:hover td { background: var(--blue-50); }
  .po-badge { display: inline-flex; align-items: center; padding: 3px 10px; border-radius: 100px; font-size: 12px; font-weight: 600; background: var(--blue-50); color: var(--blue-700); border: 1px solid var(--blue-200); }
  .po-badge.none { background: var(--color-warning-bg); color: var(--color-warning-text); border-color: var(--color-warning-border); }
  .po-acct { margin-top: 6px; font-size: 12px; line-height: 1.5; color: var(--gray-600); font-family: ui-monospace, monospace; cursor: pointer; }
  .po-acct:hover { color: var(--blue-700); }
  .po-amount { font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 800; color: var(--blue-600); }
  .po-btn { padding: 8px 14px; border-radius: 10px; border: none; background: var(--blue-600); color: #fff; font-family: 'DM Sans', sans-serif; font-size: 13px; font-weight: 600; cursor: pointer; transition: all 0.15s; white-space: nowrap; }
  .po-btn:hover:not(:disabled) { background: var(--blue-800); }
  .po-btn:disabled { opacity: 0.5; cursor: not-allowed; }
  .po-btn.ghost { background: #fff; color: var(--blue-700); border: 1px solid var(--blue-200); }
  .po-btn.ghost:hover:not(:disabled) { background: var(--blue-50); }
  .po-toolbar { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; padding: 12px 18px; border-bottom: 1px solid var(--blue-50); }
  .po-toolbar-note { font-size: 12px; color: var(--gray-400); }
  .po-empty { text-align: center; padding: 60px 20px; color: var(--gray-400); font-size: 14px; }
  @media (max-width: 700px) { .po-stats { grid-template-columns: 1fr; } }
  @media (max-width: 767.98px) {
    .po-card { background: none; border: none; border-radius: 0; overflow: visible; }
    .po-toolbar { background: #fff; border: 1px solid var(--tw-line); border-radius: 14px; padding: 12px 14px; margin-bottom: 10px; }
    .po-btn { min-height: 44px; }
    .po-table thead { display: none; }
    .po-table, .po-table tbody, .po-table tr, .po-table td { display: block; }
    .po-table tr { background: #fff; border: 1px solid var(--tw-line); border-radius: 14px; padding: 12px 14px; margin-bottom: 10px; }
    .po-table td { padding: 5px 0; border: none; text-align: right; }
    .po-table tr:hover td { background: none; }
    /* wrap + auto margin: Pay To / Pay Into hold several pieces, which pack
       right of the label, and the account block drops to its own line */
    .po-table td[data-label] { display: flex; flex-wrap: wrap; justify-content: flex-end; align-items: center; gap: 4px 12px; }
    .po-table td[data-label]::before { content: attr(data-label); margin-right: auto; font-size: 11px; font-weight: 600; letter-spacing: 1px; text-transform: uppercase; color: var(--gray-400); text-align: left; }
    .po-table td[data-label] .po-acct { flex-basis: 100%; margin-top: 2px; }
    .po-table td.po-main { text-align: left; font-size: 15px; padding-bottom: 8px; }
    .po-table td.po-action { padding-top: 10px; }
    .po-table td.po-action .po-btn { width: 100%; }
    .po-table td.po-empty { padding: 48px 0; text-align: center; }
  }
  @media (max-width: 767.98px) {
    .adm-mcard { background: none !important; border: none !important; border-radius: 0 !important; overflow: visible !important; }
    .adm-mtable thead { display: none; }
    .adm-mtable, .adm-mtable tbody, .adm-mtable tr, .adm-mtable td { display: block; width: 100%; }
    .adm-mtable tr { background: #fff; border: 1px solid var(--tw-line); border-radius: 14px; padding: 12px 14px; margin-bottom: 10px; }
    .adm-mtable td { padding: 5px 0 !important; border: none !important; text-align: right; background: none !important; }
    .adm-mtable td[data-label] { display: flex; flex-wrap: wrap; justify-content: flex-end; align-items: center; gap: 4px 12px; }
    .adm-mtable td[data-label]::before { content: attr(data-label); margin-right: auto; font-size: 11px; font-weight: 600; letter-spacing: 1px; text-transform: uppercase; color: var(--gray-400); text-align: left; }
    .adm-mtable td.adm-main { text-align: left; font-size: 15px; font-weight: 600; padding-bottom: 8px !important; }
    .adm-mtable td.adm-actions { display: flex; gap: 8px; justify-content: stretch; padding-top: 10px !important; }
    .adm-mtable td.adm-actions > * { flex: 1; min-height: 44px; }
  }
`;
