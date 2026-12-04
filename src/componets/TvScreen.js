import { useCallback, useEffect, useState } from 'react';
import { useParams } from 'react-router';
import axios from 'axios';
import { QRCodeSVG } from 'qrcode.react';
import SEO, { BASE_URL } from './SEO';
import { API_BASE_URL } from '../services/api';
import { useVisiblePolling } from '../services/useVisiblePolling';
import { providerLabel } from '../services/providerLabel';

/**
 * /tv/:key — the hospital's waiting-room TV (ROADMAP 104). Opens from a secret
 * link with no login. A column per doctor: the number being seen now and the
 * next few, big enough to read across a room. Numbers only, never names. Polls
 * every 15 s; a dropped connection or a 429 keeps the last answer on screen,
 * only a dead link says so. The QR shows only while self check-in is open, and
 * points at the production site like the poster does.
 */
export default function TvScreen() {
  const { key } = useParams();
  const [data, setData] = useState(undefined);   // undefined = loading, null = dead link

  const load = useCallback(() => {
    axios.get(`${API_BASE_URL}/hospitals/tv/${encodeURIComponent(key)}/`)
      .then(({ data: d }) => setData(d))
      .catch((err) => { if (err?.response?.status === 404) setData(null); });
  }, [key]);
  useEffect(() => { load(); }, [load]);
  useVisiblePolling(load, 15000, data !== null);

  const shell = (children) => (
    <div className="tv-screen">
      <SEO title="Queue" noIndex />
      <style>{`
        .tv-screen { min-height: 100vh; background: #0b1f3a; color: #fff; padding: 2vmin 3vmin; }
        .tv-top { display: flex; justify-content: space-between; align-items: center; gap: 3vmin; margin-bottom: 2.5vmin; }
        .tv-hosp { font-size: clamp(22px, 4vmin, 48px); font-weight: 800; }
        .tv-hosp small { display: block; font-size: .5em; font-weight: 500; opacity: .75; }
        .tv-qr { display: flex; align-items: center; gap: 2vmin; background: #fff; color: #0b1f3a; border-radius: 16px; padding: 1.5vmin 2vmin; font-weight: 700; font-size: clamp(14px, 2.2vmin, 26px); }
        .tv-cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr)); gap: 2vmin; }
        .tv-col { background: #12315c; border-radius: 18px; padding: 2.5vmin; }
        .tv-doc { font-size: clamp(18px, 3vmin, 34px); font-weight: 700; }
        .tv-spec { font-size: clamp(12px, 1.8vmin, 20px); opacity: .7; margin-bottom: 1.5vmin; }
        .tv-label { font-size: clamp(12px, 1.8vmin, 20px); letter-spacing: 2px; text-transform: uppercase; opacity: .7; margin-top: 1.5vmin; }
        .tv-now { font-size: clamp(40px, 9vmin, 120px); font-weight: 800; line-height: 1.1; color: #7CFC9A; }
        .tv-none { font-size: clamp(22px, 4vmin, 48px); opacity: .5; }
        .tv-next { font-size: clamp(26px, 5vmin, 64px); font-weight: 700; line-height: 1.35; }
        .tv-next span { display: inline-block; margin-right: 1.2ch; }
        .tv-msg { text-align: center; margin-top: 20vh; font-size: clamp(22px, 4vmin, 48px); }
      `}</style>
      {children}
    </div>
  );

  if (data === undefined) return shell(<p className="tv-msg">Loading…</p>);
  if (data === null) return shell(<p className="tv-msg">This TV link is no longer active.</p>);

  const { hospital, doctors, checkin_path: checkinPath } = data;
  return shell(
    <>
      <div className="tv-top">
        <div className="tv-hosp">{hospital.name}{hospital.city && <small>{hospital.city}</small>}</div>
        {data.self_checkin_open && checkinPath && (
          <div className="tv-qr" data-testid="tv-qr">
            <QRCodeSVG value={`${BASE_URL}${checkinPath}`} size={110} marginSize={0} />
            <span>Scan to get<br />your token</span>
          </div>
        )}
      </div>
      {doctors.length === 0
        ? <p className="tv-msg">No doctor is seeing patients today.</p>
        : (
          <div className="tv-cols">
            {doctors.map((d) => (
              <div className="tv-col" key={d.name}>
                <div className="tv-doc">{providerLabel(d.name)}</div>
                <div className="tv-spec">{d.specialization || ' '}</div>
                <div className="tv-label">Now calling</div>
                {d.now_calling ? <div className="tv-now">{d.now_calling}</div> : <div className="tv-none">—</div>}
                <div className="tv-label">Next</div>
                {d.next.length ? <div className="tv-next">{d.next.map((n) => <span key={n}>{n}</span>)}</div> : <div className="tv-none">—</div>}
              </div>
            ))}
          </div>
        )}
    </>,
  );
}
