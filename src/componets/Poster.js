import { useEffect, useState } from 'react';
import { useParams } from 'react-router';
import { useTranslation } from 'react-i18next';
import { QRCodeSVG } from 'qrcode.react';
import API from '../services/api';
import SEO, { BASE_URL } from './SEO';
import { providerLabel } from '../services/providerLabel';
import { isTestHospital } from '../services/testHospitals';

/**
 * The page a clinic prints for its wall: /poster/doctor/:id, /poster/scan/:id, or
 * /poster/checkin/:id (ROADMAP 59: scan to take today's token at reception).
 *
 * The QR points at the production site, never window.location: a poster printed
 * from staging or localhost has to work on a wall. `src=poster` is only a label
 * for counting later (ROADMAP item 58); nothing reads it yet.
 */
export default function Poster({ kind }) {
  const { id } = useParams();
  const { t } = useTranslation();
  const isDoctor = kind === 'doctor';
  const isCheckin = kind === 'checkin';
  const [info, setInfo] = useState(undefined);   // undefined = loading, null = no poster
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    let live = true;
    API.get(isDoctor ? `/doctors/${id}/` : `/hospitals/${id}/`)
      .then(({ data }) => {
        const hidden = isTestHospital(isDoctor ? data?.hospital_name : data?.name);
        if (live) setInfo(hidden ? null : data);
      })
      .catch(() => { if (live) setInfo(null); });
    return () => { live = false; };
  }, [id, isDoctor]);

  useEffect(() => {
    if (!copied) return undefined;
    const timer = setTimeout(() => setCopied(false), 2000);
    return () => clearTimeout(timer);
  }, [copied]);

  if (info === undefined) {
    return <div className="text-center py-5"><div className="spinner-border" role="status" /></div>;
  }
  if (info === null) {
    return (
      <div className="text-center py-5">
        <SEO title={t('poster.notFound')} noIndex />
        <p>{t('poster.notFound')}</p>
      </div>
    );
  }

  const path  = isDoctor ? `/doctor/${id}` : isCheckin ? `/checkin/${id}` : `/scan-center/${id}`;
  const link  = `${BASE_URL}${path}`;
  const label = isDoctor ? providerLabel(info.name) : info.name;
  const detail = isDoctor ? [info.specialization, info.hospital_name].filter(Boolean).join(' · ') : '';

  const shareWhatsApp = () => {
    const text = [
      `${isDoctor ? '👨‍⚕️' : '🏥'} ${label}`,
      isDoctor && info.specialization ? `🩺 ${info.specialization}` : null,
      isDoctor && info.hospital_name  ? `🏥 ${info.hospital_name}`  : null,
      info.city ? `📍 ${info.city}` : null,
      '',
      isCheckin ? t('checkin.posterTagline') : t('poster.shareText'),
    ].filter(Boolean).join('\n');
    window.open(`https://wa.me/?text=${encodeURIComponent(`${text} ${link}`)}`, '_blank', 'noopener');
  };

  const copyLink = async () => {
    try { await navigator.clipboard.writeText(link); } catch {}
    setCopied(true);
  };

  return (
    <div className="container py-4">
      <SEO title={label} noIndex />
      <style>{`
        .poster-sheet {
          max-width: 560px; margin: 0 auto; padding: 32px 24px; text-align: center;
          border: 2px solid #0d3b7a; border-radius: 16px; background: #fff; color: #111;
        }
        .poster-brand { font-weight: 800; font-size: 22px; color: #0d3b7a; letter-spacing: .3px; }
        .poster-name { font-size: 34px; font-weight: 800; margin: 18px 0 6px; line-height: 1.15; }
        .poster-detail { font-size: 18px; color: #333; }
        .poster-city { font-size: 16px; color: #555; margin-top: 2px; }
        .poster-qr { width: min(72vw, 340px); margin: 22px auto 14px; }
        .poster-qr svg { width: 100%; height: auto; display: block; }
        .poster-tagline { font-size: 26px; font-weight: 800; color: #0d3b7a; margin: 0 0 6px; }
        .poster-url { font-size: 15px; color: #444; margin: 0; word-break: break-all; }
        @media print {
          @page { size: A4; margin: 12mm; }
          body * { visibility: hidden; }
          .poster-sheet, .poster-sheet * { visibility: visible; }
          .poster-sheet {
            position: absolute; left: 0; top: 0; width: 100%; max-width: none; border-width: 3px;
            -webkit-print-color-adjust: exact; print-color-adjust: exact;
          }
          .poster-qr { width: 120mm; }
          .poster-name { font-size: 44px; }
          .poster-tagline { font-size: 34px; }
          .poster-url { font-size: 18px; }
        }
      `}</style>

      <div className="d-flex justify-content-center gap-2 flex-wrap mb-4 d-print-none">
        <button type="button" className="btn btn-primary" onClick={() => window.print()}>
          <i className="bi bi-printer me-1" />{t('poster.print')}
        </button>
        <button type="button" className="btn btn-outline-secondary" onClick={copyLink}>
          <i className="bi bi-link-45deg me-1" />{t(copied ? 'poster.linkCopied' : 'poster.copyLink')}
        </button>
        <button type="button" className="btn btn-outline-success" onClick={shareWhatsApp}>
          <i className="bi bi-whatsapp me-1" />{t('poster.whatsapp')}
        </button>
      </div>

      {isCheckin && !info.self_checkin_enabled && (
        <div className="alert alert-warning text-center d-print-none" role="alert">{t('checkin.posterOff')}</div>
      )}

      <div className="poster-sheet">
        <div className="poster-brand">TokenWalla</div>
        <h1 className="poster-name">{label}</h1>
        {detail && <div className="poster-detail">{detail}</div>}
        {info.city && <div className="poster-city">{info.city}</div>}
        <div className="poster-qr"><QRCodeSVG value={`${link}?src=poster`} size={320} level="M" /></div>
        <p className="poster-tagline">{isCheckin ? t('checkin.posterTagline') : t('poster.tagline')}</p>
        <p className="poster-url">{t('poster.orVisit')} {`tokenwalla.com${path}`}</p>
      </div>
    </div>
  );
}
