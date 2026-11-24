import { useCallback, useEffect, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router';
import { useTranslation } from 'react-i18next';
import axios from 'axios';
import SEO from './SEO';
import { API_BASE_URL } from '../services/api';
import { useVisiblePolling } from '../services/useVisiblePolling';
import { providerLabel } from '../services/providerLabel';

/**
 * /q/:key — Share my queue's public page (ROADMAP 84). Family opens a link the
 * patient sent and sees their place in the queue, no login. Plain axios, no
 * auth interceptor. Polls every 15 s while visible; only a bad link says so,
 * a dropped connection or a 429 keeps the last answer on screen.
 */
export default function QueueLive() {
  const { key } = useParams();
  const [params] = useSearchParams();
  const { t, i18n } = useTranslation();
  const [data, setData] = useState(undefined);       // undefined = loading, null = bad link

  useEffect(() => {
    const lang = params.get('lang');
    if (lang && lang !== i18n.language) i18n.changeLanguage(lang);
  }, [params, i18n]);

  const load = useCallback(() => {
    axios.get(`${API_BASE_URL}/bookings/live/${encodeURIComponent(key)}/`)
      .then(({ data: d }) => setData(d))
      .catch((err) => { if (err?.response?.status === 404) setData(null); });
  }, [key]);
  useEffect(() => { load(); }, [load]);
  const live = !!data && ['waiting', 'with_doctor', 'on_hold'].includes(data.state);
  useVisiblePolling(load, 15000, live);

  let main = null;
  if (data === undefined) main = <div className="spinner-border" role="status" />;
  else if (data === null) main = <p>{t('live.invalid')}</p>;
  else {
    const provider = providerLabel(data.provider_name || '', data.provider_kind);
    const big = (txt, tone = '#0d3b7a') => <div style={{ fontSize: 28, fontWeight: 800, color: tone }}>{txt}</div>;
    main = (
      <>
        {data.state !== 'done' && (
          <p className="text-muted mb-3">{provider}{data.hospital_name ? ` · ${data.hospital_name}` : ''}</p>
        )}
        {data.state === 'waiting' && (data.queue_position
          ? big(data.queue_position === 1 ? t('live.next') : t('live.ahead', { count: data.queue_position - 1 }))
          : big(t('live.booked', { slot: data.slot })))}
        {data.state === 'with_doctor' && big(t('live.withDoctor'), '#3B6D11')}
        {data.state === 'on_hold' && big(t('live.onHold'), '#8a5a00')}
        {data.state === 'upcoming' && big(t('live.upcoming', { date: data.date, slot: data.slot }))}
        {data.state === 'done' && <p>{t('live.done')}</p>}
        {data.delay_minutes > 0 && (
          <div className="alert alert-warning mt-3 mb-0">
            {t('live.late', { provider, minutes: data.delay_minutes })}{data.delay_reason ? ` (${data.delay_reason})` : ''}
          </div>
        )}
        {live && <p className="small text-muted mt-3 mb-0">{t('live.updates')}</p>}
      </>
    );
  }

  return (
    <div className="container py-5 text-center" style={{ maxWidth: 520 }}>
      <SEO title={t('live.title')} noIndex />
      <div style={{ fontWeight: 800, color: '#0d3b7a', marginBottom: 16 }}>TokenWalla</div>
      <h1 className="h5 fw-bold mb-3">{t('live.title')}</h1>
      <div className="card card-body py-4">{main}</div>
      <div className="d-grid gap-2 mt-4">
        {data?.doctor_id && <Link className="btn btn-outline-primary" to={`/doctor/${data.doctor_id}`}>{t('live.seeDoctor')}</Link>}
        <Link className="btn btn-primary" to="/alldoctor">{t('live.bookOwn')}</Link>
      </div>
    </div>
  );
}
