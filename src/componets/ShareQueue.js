import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { BASE_URL } from './SEO';
import { providerLabel } from '../services/providerLabel';

const pad = (n) => String(n).padStart(2, '0');
const todayYmd = () => { const d = new Date(); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; };

/** The public link for a booking's live key, in the sender's language. */
export const liveLink = (key, lang) => `${BASE_URL}/q/${key}${lang && lang !== 'en' ? `?lang=${lang}` : ''}`;

/**
 * Share my queue (ROADMAP 84): WhatsApp + Copy link for a booking's `live_key`.
 * The server gives a key only for the payer's own active visit (for themselves
 * or for family), so no key means no buttons. Two messages: today ("follow my place") and a later date.
 */
export default function ShareQueue({ booking }) {
  const { t, i18n } = useTranslation();
  const [copied, setCopied] = useState(false);
  useEffect(() => {
    if (!copied) return undefined;
    const timer = setTimeout(() => setCopied(false), 2000);
    return () => clearTimeout(timer);
  }, [copied]);
  if (!booking?.live_key) return null;

  const link = liveLink(booking.live_key, i18n.language);
  const provider = providerLabel(booking.doctor_name || booking.provider_name, booking.provider_kind);
  // Booked for family: the sender isn't the patient, so name who the token is for.
  const name = booking.booked_for_name;
  const text = booking.date === todayYmd()
    ? t(name ? 'share.forToday' : 'share.today', { name, hospital: booking.hospital_name, provider, link })
    : t(name ? 'share.forLater' : 'share.later', { name, provider, date: booking.date, slot: booking.slot, link });

  const whatsapp = () => window.open(`https://wa.me/?text=${encodeURIComponent(text)}`, '_blank', 'noopener');
  const copy = async () => {
    try { await navigator.clipboard.writeText(link); } catch { /* ignore */ }
    setCopied(true);
  };

  return (
    <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
      <button type="button" className="btn btn-sm btn-success" onClick={whatsapp}>
        <i className="bi bi-whatsapp me-1" />{t('share.button')}
      </button>
      <button type="button" className="btn btn-sm btn-outline-secondary" onClick={copy}>
        <i className="bi bi-link-45deg me-1" />{t(copied ? 'share.copied' : 'share.copy')}
      </button>
    </div>
  );
}
