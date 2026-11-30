// src/componets/LegalPage.js: the Privacy page's design, shared by Terms and
// Refund (ROADMAP 89 slice 4). Privacy keeps its own table of contents and
// lists; Terms and Refund are a hero plus numbered sections, from data.

export const legalCSS = `
  .pp-root {
    font-family: 'DM Sans', sans-serif;
    background: #fff;
    min-height: 100vh;
    color: #0F172A;
  }

  /* ── Hero ── */
  .pp-hero {
    background: linear-gradient(160deg, #F4F9FF 0%, #EAF3FF 55%, #F8FBFF 100%);
    padding: 72px 0 52px;
    border-bottom: 1px solid var(--tw-line);
    position: relative;
    overflow: hidden;
  }
  .pp-hero-inner {
    position: relative;
    max-width: 780px;
    margin: 0 auto;
    padding: 0 24px;
  }
  .pp-hero-label {
    font-size: 11px; font-weight: 600; letter-spacing: 2.5px;
    text-transform: uppercase; color: #185FA5; margin-bottom: 12px;
    display: flex; align-items: center; gap: 8px;
  }
  .pp-hero-label::before {
    content: ''; width: 24px; height: 2px; background: #185FA5;
    border-radius: 2px;
  }
  .pp-hero-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: clamp(2rem, 4vw, 2.8rem);
    font-weight: 800; color: #0F172A;
    margin-bottom: 14px; line-height: 1.1;
  }
  .pp-hero-meta {
    display: flex; align-items: center; gap: 16px; flex-wrap: wrap;
  }
  .pp-hero-date {
    font-size: 13px; color: #64748B;
    display: flex; align-items: center; gap: 6px;
  }
  .pp-playstore-badge {
    display: inline-flex; align-items: center; gap: 7px;
    background: #EAF3DE; border: 1px solid #97C459;
    border-radius: 100px; padding: 4px 14px;
    font-size: 12px; font-weight: 600; color: #3B6D11;
  }

  /* ── TOC / Jump nav ── */
  .pp-toc {
    max-width: 780px; margin: 0 auto;
    padding: 28px 24px 0;
  }
  .pp-toc-inner {
    background: #F4F9FF; border: 1px solid var(--tw-line);
    border-radius: 16px; padding: 20px 24px;
  }
  .pp-toc-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 13px; font-weight: 700; color: #185FA5;
    margin-bottom: 12px; text-transform: uppercase;
    letter-spacing: 1px;
  }
  .pp-toc-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
    gap: 6px;
  }
  .pp-toc-link {
    display: flex; align-items: center; gap: 7px;
    font-size: 13px; color: #185FA5; text-decoration: none;
    padding: 5px 8px; border-radius: 7px; transition: all 0.15s;
  }
  .pp-toc-link:hover {
    background: #E6F1FB; color: #0C447C;
  }
  .pp-toc-num {
    width: 18px; height: 18px; border-radius: 5px;
    background: #185FA5; color: #fff;
    font-size: 10px; font-weight: 700;
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0;
  }

  /* ── Body ── */
  .pp-body {
    max-width: 780px;
    margin: 0 auto;
    padding: 40px 24px 96px;
  }

  /* ── Section ── */
  .pp-section {
    margin-bottom: 48px;
    scroll-margin-top: 80px;
  }
  .pp-section-header {
    display: flex; align-items: flex-start; gap: 14px;
    margin-bottom: 16px;
    padding-bottom: 14px;
    border-bottom: 2px solid #E6F1FB;
  }
  .pp-section-icon {
    width: 40px; height: 40px; border-radius: 11px;
    background: #E6F1FB; border: 1px solid var(--tw-line);
    display: flex; align-items: center; justify-content: center;
    font-size: 18px; flex-shrink: 0; margin-top: 2px;
  }
  .pp-section-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.15rem; font-weight: 800; color: #0F172A;
    margin-bottom: 2px;
  }
  .pp-section-num {
    font-size: 11px; font-weight: 600; letter-spacing: 1px;
    text-transform: uppercase; color: #185FA5;
  }
  .pp-section p {
    font-size: 15px; color: #475569; line-height: 1.85;
    margin-bottom: 12px;
  }
  .pp-section p:last-child { margin-bottom: 0; }

  /* ── Lists ── */
  .pp-list {
    list-style: none; padding: 0; margin: 12px 0;
    display: flex; flex-direction: column; gap: 8px;
  }
  .pp-list li {
    display: flex; align-items: flex-start; gap: 10px;
    font-size: 15px; color: #475569; line-height: 1.7;
  }
  .pp-list-dot {
    width: 6px; height: 6px; border-radius: 50%;
    background: #185FA5; flex-shrink: 0; margin-top: 10px;
  }

  /* ── Highlight box ── */
  .pp-highlight {
    background: #F0F9FF; border: 1px solid var(--tw-line);
    border-left: 4px solid #185FA5;
    border-radius: 0 12px 12px 0;
    padding: 14px 18px; margin: 16px 0;
    font-size: 14px; color: #1E3A5F; line-height: 1.7;
  }
  .pp-highlight strong { color: #185FA5; }

  /* ── Warning / critical box ── */
  .pp-warn {
    background: #EAF3DE; border: 1px solid #97C459;
    border-radius: 12px; padding: 14px 18px; margin: 16px 0;
    font-size: 14px; color: #3B6D11; line-height: 1.7;
    display: flex; align-items: flex-start; gap: 10px;
  }
  .pp-warn-icon { font-size: 18px; flex-shrink: 0; margin-top: 1px; }

  /* ── Third-party table ── */
  .pp-table-wrap {
    overflow-x: auto; margin: 16px 0;
    border-radius: 12px; border: 1px solid var(--tw-line);
  }
  .pp-table {
    width: 100%; border-collapse: collapse;
    font-size: 14px;
  }
  .pp-table th {
    padding: 11px 16px; text-align: left;
    background: #F4F9FF; color: #185FA5;
    font-size: 11px; font-weight: 700; letter-spacing: 1px;
    text-transform: uppercase; border-bottom: 1px solid var(--tw-line);
  }
  .pp-table td {
    padding: 11px 16px; color: #475569;
    border-bottom: 1px solid #E6F1FB; vertical-align: top;
    line-height: 1.6;
  }
  .pp-table tr:last-child td { border-bottom: none; }
  .pp-table tr:hover td { background: #F8FBFF; }
  .pp-table a { color: #185FA5; text-decoration: none; font-size: 12px; }
  .pp-table a:hover { text-decoration: underline; }

  /* ── Deletion steps ── */
  .pp-steps {
    display: flex; flex-direction: column; gap: 10px; margin: 16px 0;
  }
  .pp-step {
    display: flex; align-items: flex-start; gap: 14px;
    background: #F8FBFF; border: 1px solid #E6F1FB;
    border-radius: 12px; padding: 13px 16px;
  }
  .pp-step-num {
    width: 26px; height: 26px; border-radius: 8px;
    background: #185FA5; color: #fff;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 13px; font-weight: 800;
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0; margin-top: 1px;
  }
  .pp-step-text {
    font-size: 14px; color: #475569; line-height: 1.6;
  }
  .pp-step-text strong { color: #0F172A; }

  /* ── Contact box ── */
  .pp-contact {
    background: #E6F1FB; border: 1px solid var(--tw-line);
    border-radius: 18px; padding: 28px 28px;
    margin-top: 48px;
  }
  .pp-contact-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.1rem; font-weight: 800; color: #0F172A;
    margin-bottom: 6px;
  }
  .pp-contact p { font-size: 14px; color: #64748B; margin-bottom: 10px; }
  .pp-contact a { color: #185FA5; font-weight: 600; text-decoration: none; }
  .pp-contact a:hover { text-decoration: underline; }
  .pp-contact-grid {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 12px; margin-top: 16px;
  }
  .pp-contact-item {
    display: flex; align-items: center; gap: 10px;
    background: #fff; border: 1px solid var(--tw-line);
    border-radius: 11px; padding: 12px 14px;
  }
  .pp-contact-item-icon { font-size: 18px; }
  .pp-contact-item-label { font-size: 11px; color: #687789; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; }
  .pp-contact-item-val { font-size: 13px; color: #185FA5; font-weight: 600; }

  /* ── Divider ── */
  .pp-hr { height: 1px; background: #E6F1FB; margin: 0 0 48px; }

  @media (max-width: 600px) {
    .pp-hero { padding: 52px 0 36px; }
    .pp-toc-grid { grid-template-columns: 1fr; }
    .pp-toc-link { min-height: 40px; }
    .pp-section-title { font-size: 1rem; }
    .pp-contact { padding: 20px; }
  }
`;

export default function LegalPage({ title, sections, children }) {
  return (
    <div className="pp-root">
      <style>{legalCSS}</style>
      <div className="pp-hero">
        <div className="pp-hero-inner">
          <div className="pp-hero-label">Legal</div>
          <h1 className="pp-hero-title">{title}</h1>
          <div className="pp-hero-meta">
            <span className="pp-hero-date">
              <i className="bi bi-calendar-event me-1" aria-hidden="true" />Last updated: November 2026
            </span>
          </div>
        </div>
      </div>
      <div className="pp-body">
        {sections.map((sec, i) => (
          <div className="pp-section" key={sec.title}>
            <div className="pp-section-header">
              <div>
                <div className="pp-section-num">Section {i + 1}</div>
                <h2 className="pp-section-title">{sec.title}</h2>
              </div>
            </div>
            <p>{sec.body}</p>
          </div>
        ))}
        {children}
      </div>
    </div>
  );
}
