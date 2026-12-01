import { useEffect, useState } from 'react';
import { useNavigate, useParams, useSearchParams, Link } from 'react-router';
import { Trans, useTranslation } from 'react-i18next';
import API from '../services/api';
import { useVisiblePolling } from '../services/useVisiblePolling';
import { dayName, pageLocale } from '../i18n/locale';
import SEO from './SEO';
import ProviderAboutPanel from './ProviderAboutPanel';
import { matchesTest, SEARCH_ABOVE } from '../services/matchTest';
import { stripLength } from '../services/bookingWindow';

/**
 * /scan-center/:id — a scanning centre and its menu of scans.
 *
 * The one structural difference from DoctorsDetails: a doctor IS the service
 * (one name, one fee, straight to slots), while a centre offers many services
 * at many prices. So there is a step in between — pick the scan, THEN the slot.
 *
 * The scan is selected in place and the slot grid expands underneath it rather
 * than navigating to a second page. Back still works, nothing has to be carried
 * across a navigation, and on a phone it is one scroll instead of a page load.
 */
// Enabled 2026-08-18 with item 8 slice 3: /api/payment/create-order/ branches
// on scanId, /verify/ binds the scan from the ORDER TAGS, and the capacity
// backstop refunds a slot that fills after capture.
//
// BOTH collection modes now check out online — a centre chooses per scan the
// way a doctor chooses per doctor. The phone fallback below survives only for
// a centre with checkout switched off entirely; it is no longer keyed to the
// collection mode.
const SCAN_CHECKOUT_ENABLED = true;

const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

export default function ScanCenterDetails() {
  const { id } = useParams();
  const navigate = useNavigate();
  // ?scan=ID comes from a test result on the browse page.
  const wantScan = useSearchParams()[0].get('scan');
  const { t, i18n } = useTranslation();
  const locale = pageLocale(i18n);

  const [centre,  setCentre]  = useState(null);
  const [scans,   setScans]   = useState([]);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState('');

  // This one page serves both centre kinds — the flow is identical (pick the
  // service, then the slot), only the noun differs. Derived from the fetched
  // centre, so a blood centre says "Tests" no matter which link got here.
  // Walk-in: the centre publishes no slot times for this service, so there is
  // nothing to book online. Same rule the doctor page uses (slots.length === 0)
  // — a doctor is one service, a centre is a menu, so it applies per service.
  const isWalkIn = (scan) => !(scan.slots?.length > 0);

  // Scan.image has existed on the model since centres shipped and was never
  // rendered anywhere. Decorative only — the name beside it carries the
  // meaning, so it is aria-hidden with an empty alt.
  const scanImg = (scan) => {
    const u = scan.image || scan.image_url;
    return u && String(u).startsWith('http') && !String(u).includes('placehold') ? u : null;
  };

  // Whole sentences per kind rather than a noun spliced into one sentence:
  // Hindi, Telugu and Kannada inflect around the noun, so splicing reads wrong.
  const kind = centre?.kind === 'BLOOD_CENTER' ? 'blood' : 'scan';
  const kt = (key, opts) => t(`centreDetails.${kind}.${key}`, opts);
  const icon = kind === 'blood' ? 'bi-droplet' : 'bi-activity';

  const [query, setQuery] = useState('');
  const shownScans = scans.filter(sc => matchesTest(sc, query));

  const [selectedScan, setSelectedScan] = useState(null);
  const [selectedDate, setSelectedDate] = useState('');
  const [selectedSlot, setSelectedSlot] = useState('');
  const [slotAvail,    setSlotAvail]    = useState({});
  const [availLoading, setAvailLoading] = useState(false);

  const user = JSON.parse(localStorage.getItem('user') || 'null');

  // ── Load the centre and its scans ─────────────────────────────────────────
  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    Promise.all([
      API.get(`/hospitals/${id}/`),
      API.get('/scans/', { params: { center: id } }),
    ])
      .then(([cRes, sRes]) => {
        if (cancelled) return;
        setCentre(cRes.data);
        setScans(Array.isArray(sRes.data) ? sRes.data : (sRes.data.results || []));
      })
      // A 404 is the server saying this centre is not public (pending,
      // rejected or [TEST], ROADMAP 33), not a network failure, so say so
      // instead of inviting a retry that cannot help.
      .catch((err) => {
        if (cancelled) return;
        setError(err?.response?.status === 404 ? 'notAvailable' : 'loadFailed');
      })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [id]);

  // Arriving from a test result: open that test (as a tap would) and bring it
  // into view, so the patient is not left to find it again in a long menu.
  useEffect(() => {
    const scan = wantScan && scans.find(s => String(s.id) === wantScan);
    if (!scan) return undefined;
    setSelectedScan(scan);
    setSelectedDate(iso(new Date()));
    API.post(`/scans/${scan.id}/view/`).catch(() => {});
    const timer = setTimeout(() => document.getElementById(`scan-${scan.id}`)?.scrollIntoView?.({ block: 'center' }), 0);
    return () => clearTimeout(timer);
  }, [scans, wantScan]);

  // Next 7 days, computed — never hard-coded, so the page cannot rot into the past.
  // Shorter when the open test limits how far ahead a patient may book.
  const dates = Array.from({ length: stripLength(selectedScan) }, (_, i) => {
    const d = new Date();
    d.setDate(d.getDate() + i);
    return {
      value: iso(d),
      label: d.toLocaleDateString(locale, { weekday: 'short' }),
      num:   d.getDate(),
      month: d.toLocaleDateString(locale, { month: 'short' }),
    };
  });

  // ── Availability for the selected scan + date ─────────────────────────────
  useEffect(() => {
    if (!selectedScan || !selectedDate) { setSlotAvail({}); return; }
    let cancelled = false;
    setAvailLoading(true);
    API.get(`/scans/${selectedScan.id}/slot-availability/`, { params: { date: selectedDate } })
      .then(({ data }) => { if (!cancelled) setSlotAvail(data || {}); })
      .catch(() => { if (!cancelled) setSlotAvail({}); })
      .finally(() => { if (!cancelled) setAvailLoading(false); });
    return () => { cancelled = true; };
  }, [selectedScan, selectedDate]);

  // A slot that closes while the page is open greys out within a minute,
  // and a pick that closed is dropped (ROADMAP 98).
  useVisiblePolling(() => {
    API.get(`/scans/${selectedScan.id}/slot-availability/`, { params: { date: selectedDate } })
      .then(({ data }) => setSlotAvail(data || {})).catch(() => {});
  }, 60000, !!(selectedScan && selectedDate));
  useEffect(() => {
    if (slotAvail[selectedSlot]?.full) setSelectedSlot('');
  }, [slotAvail, selectedSlot]);

  const pickScan = (scan) => {
    // Re-tapping the open scan closes it; picking a different one resets the
    // slot, because a slot chosen for an MRI means nothing for a blood draw.
    const same = selectedScan?.id === scan.id;
    setSelectedScan(same ? null : scan);
    setSelectedSlot('');
    setSelectedDate(same ? '' : dates[0].value);
    if (!same) API.post(`/scans/${scan.id}/view/`).catch(() => {});
  };

  const handleBook = () => {
    if (!user) { navigate('/login'); return; }
    if (!selectedScan || !selectedSlot) return;
    if (slotAvail[selectedSlot]?.full) {
      alert(t('centreDetails.slotJustFilled'));
      setSelectedSlot('');
      return;
    }
    navigate('/payment', {
      state: {
        scanId:   selectedScan.id,
        scanName: selectedScan.name,
        hospital: centre.name,
        date:     selectedDate,
        slot:     selectedSlot,
        // Server recomputes the authoritative total — this is for display only.
        scanFee:  selectedScan.price,
        queue_access: true,
      },
    });
  };

  const callNumber = centre?.landline || centre?.mobile;

  if (loading) return <div className="sc-state">{t('centreDetails.loading')}</div>;
  if (error || !centre) {
    return (
      <div className="sc-state">
        {t(`centreDetails.${error || 'notFound'}`)}
        <div><Link to="/alldoctor" className="sc-back-link">{t('centreDetails.backToBrowse')}</Link></div>
      </div>
    );
  }

  return (
    <>
      <SEO
        title={kt('seoTitle', { name: centre.name })}
        description={t('centreDetails.seoDescription', { name: centre.name, city: centre.city })}
        url={`/scan-center/${id}`}
      />
      <style>{css}</style>

      <div className="sc-page">
        <div className="tw-container">
          <button className="sc-back" onClick={() => navigate(-1)}>{t('centreDetails.back')}</button>

          {/* Banner. Mirrors the doctor page: a centre is chosen largely on
              whether it looks like somewhere you would walk into, and
              Hospital.image was already uploaded and never displayed. */}
          {centre.image && String(centre.image).startsWith('http')
            && !String(centre.image).includes('placehold') && (
            <div className="sc-banner">
              <img src={centre.image} alt={centre.name} />
              <span className="sc-banner-scrim" />
            </div>
          )}

          {/* ── Header ── */}
          <div className="sc-header">
            <div className="sc-header-main">
              <div className="sc-kind"><i className={`bi ${icon} me-1`} /> {kt('label')}</div>
              <h1 className="sc-name">{centre.name}</h1>
              <div className="sc-meta">
                {centre.city && <span><i className="bi bi-geo-alt me-1" />{centre.city}</span>}
                {(centre.open_time || centre.close_time) && (
                  <span><i className="bi bi-clock me-1" />{centre.open_time || '—'} – {centre.close_time || '—'}</span>
                )}
                <span><i className="bi bi-clipboard2-pulse me-1" />{t(`centres.${kind}.items`, { count: scans.length })}</span>
              </div>
              {centre.address && <div className="sc-address">{centre.address}</div>}
            </div>

            <div className="sc-header-actions">
              {callNumber && (
                <a className="sc-call" href={`tel:${callNumber}`}>
                  <i className="bi bi-telephone me-1" />{t('centreDetails.call', { number: callNumber })}
                </a>
              )}
              {centre.latitude != null && centre.longitude != null && (
                <a
                  className="sc-map"
                  target="_blank"
                  rel="noreferrer"
                  href={`https://www.google.com/maps/search/?api=1&query=${centre.latitude},${centre.longitude}`}
                >
                  <i className="bi bi-geo-alt me-1" />{t('centreDetails.viewOnMap')}
                </a>
              )}
            </div>
          </div>

          {centre.announcement_active && centre.announcement && (
            <div className="sc-announce"><i className="bi bi-megaphone me-1" />{centre.announcement}</div>
          )}

          {/* Photos, hours, blurb and socials — the same panel the doctor page
              shows, and the same data: a centre IS a Hospital row, and this
              page already fetches /hospitals/<id>/. It was all being returned
              and thrown away. */}
          <ProviderAboutPanel
            info={centre}
            title={kt('about')}
            icon={icon}
          />

          {/* ── The menu ── */}
          <h2 className="sc-section-title">{kt('menuTitle')}</h2>

          {scans.length === 0 && (
            <div className="sc-empty">
              {kt('notListed')}
              {callNumber && <>{' '}<Trans t={t} i18nKey="centreDetails.callToAsk" values={{ number: callNumber }}
                components={{ a: <a href={`tel:${callNumber}`}>{callNumber}</a> }} /></>}
            </div>
          )}

          {scans.length > SEARCH_ABOVE && (
            <input
              type="search" className="sc-search"
              placeholder={kt('searchPlaceholder')} aria-label={kt('searchPlaceholder')}
              value={query} onChange={e => setQuery(e.target.value)}
            />
          )}
          {scans.length > 0 && shownScans.length === 0 && (
            <div className="sc-empty">{kt('noMatch')}</div>
          )}

          <div className="sc-menu">
            {shownScans.map(scan => {
              const open = selectedScan?.id === scan.id;
              return (
                <div className={`sc-item ${open ? 'is-open' : ''}`} id={`scan-${scan.id}`} key={scan.id}>
                  <button className="sc-item-row" onClick={() => pickScan(scan)} aria-expanded={open}>
                    {scanImg(scan) && (
                      <img className="sc-item-img" src={scanImg(scan)} alt="" aria-hidden="true" />
                    )}
                    <span className="sc-item-main">
                      <span className="sc-item-name">{scan.name}</span>
                      <span className="sc-item-tags">
                        {scan.modality && <span className="sc-tag">{scan.modality}</span>}
                        {isWalkIn(scan) && <span className="sc-tag sc-tag-walkin">{t('centreDetails.walkIn')}</span>}
                        <span className="sc-dur">{t('centreDetails.minutes', { count: scan.duration_minutes })}</span>
                      </span>
                    </span>
                    <span className="sc-item-right">
                      <span className="sc-price">₹{scan.price}</span>
                      <span className="sc-select">
                        {t(`centreDetails.${open ? 'close' : isWalkIn(scan) ? 'details' : 'select'}`)}
                      </span>
                    </span>
                  </button>

                  {open && (
                    <div className="sc-expand">
                      {scan.description && <p className="sc-desc">{scan.description}</p>}

                      {/* Prep is the highest-value scan-only field there is: a
                          patient who arrives unfasted has burned the slot and
                          the machine time. Shown before the slots, not after. */}
                      {scan.prep_instructions && (
                        <div className="sc-prep">
                          <div className="sc-prep-title"><i className="bi bi-exclamation-triangle me-1" />{t('centreDetails.beforeYouCome')}</div>
                          <div className="sc-prep-body">{scan.prep_instructions}</div>
                        </div>
                      )}

                      {scan.days?.length > 0 && (
                        <div className="sc-days"><strong>{t('centreDetails.availableDays')}:</strong> {scan.days.map(d => dayName(d, locale)).join(', ')}</div>
                      )}

                      {scan.slots?.length > 0 ? (
                        <>
                          <div className="sc-sub">{t('centreDetails.pickDate')}</div>
                          <div className="sc-dates">
                            {dates.map(d => (
                              <button
                                key={d.value}
                                className={`sc-date ${selectedDate === d.value ? 'is-active' : ''}`}
                                onClick={() => { setSelectedDate(d.value); setSelectedSlot(''); }}
                              >
                                <span className="sc-date-lbl">{d.label}</span>
                                <span className="sc-date-num">{d.num}</span>
                                <span className="sc-date-mon">{d.month}</span>
                              </button>
                            ))}
                          </div>

                          <div className="sc-sub">{t('centreDetails.pickTime')}</div>
                          <div className={`sc-slots ${availLoading ? 'is-loading' : ''}`}>
                            {scan.slots.map(sl => {
                              const info = slotAvail[sl];
                              const full = info?.full;
                              const left = info ? info.max - info.booked : null;
                              return (
                                <button
                                  key={sl}
                                  className={`sc-slot ${selectedSlot === sl ? 'is-active' : ''} ${full ? 'is-full' : ''}`}
                                  disabled={full}
                                  title={full ? t('centreDetails.slotFull') : left != null ? t('centreDetails.slotsLeft', { count: left }) : ''}
                                  onClick={() => !full && setSelectedSlot(sl)}
                                >
                                  {sl}
                                </button>
                              );
                            })}
                          </div>

                          {/* No slot to sell means no token to sell. The CTA
                              stays disabled rather than taking money for a slot
                              that was never chosen. */}
                          {SCAN_CHECKOUT_ENABLED ? (
                            <>
                              <button
                                className="sc-book"
                                disabled={!selectedSlot || !scan.available}
                                onClick={handleBook}
                              >
                                {!scan.available
                                  ? t('centreDetails.unavailable')
                                  : !selectedSlot
                                    ? t('centreDetails.selectSlot')
                                    : user
                                      ? t('centreDetails.book', { name: scan.name })
                                      : t('centreDetails.loginToBook')}
                              </button>
                              <p className="sc-note">
                                {scan.fee_breakdown?.collection_mode === 'FULL'
                                  ? kt('fullNote')
                                  : kt('payAtCentre', { price: scan.price })}
                              </p>
                            </>
                          ) : callNumber ? (
                            <>
                              <a className="sc-book sc-book-call" href={`tel:${callNumber}`}>
                                <i className="bi bi-telephone me-1" />{t('centreDetails.callToBook', { number: callNumber })}
                              </a>
                              <p className="sc-note">
                                {selectedSlot
                                  ? t('centreDetails.askFor', { name: scan.name, slot: selectedSlot })
                                  : kt('bookedByPhone')}
                              </p>
                            </>
                          ) : (
                            <p className="sc-note">
                              {kt('contactToBook')}
                            </p>
                          )}
                        </>
                      ) : (
                        <div className="sc-walkin">
                          <div className="sc-walkin-lead">
                            {kt('walkInLead')}
                          </div>
                          {(centre.open_time || centre.close_time) && (
                            <div className="sc-walkin-row">
                              <span><i className="bi bi-clock me-1" />{t('centreDetails.centreHours')}</span>
                              <strong>{centre.open_time || '—'} – {centre.close_time || '—'}</strong>
                            </div>
                          )}
                          {scan.days?.length > 0 && (
                            <div className="sc-walkin-row">
                              <span><i className="bi bi-calendar-event me-1" />{t('centreDetails.availableDays')}</span>
                              <strong>{scan.days.map(d => dayName(d, locale)).join(', ')}</strong>
                            </div>
                          )}
                          {callNumber ? (
                            <a className="sc-walkin-call" href={`tel:${callNumber}`}>
                              <i className="bi bi-telephone me-1" />{t('centreDetails.call', { number: callNumber })}
                            </a>
                          ) : (
                            <div className="sc-walkin-lead">{t('centreDetails.contactToVisit')}</div>
                          )}
                          <p className="sc-walkin-note">{kt('walkInNote')}</p>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </>
  );
}

const css = `
.sc-page { padding: 24px 0 64px; background: var(--gray-50, #F8FAFC); min-height: 70vh; }
.sc-state { padding: 80px 24px; text-align: center; color: var(--gray-500, #64748B); }
.sc-back-link { display: inline-block; margin-top: 12px; color: var(--blue-600, #1565C0); }
.sc-back { background: none; border: none; cursor: pointer; color: var(--gray-500,#64748B); font-size: 14px; padding: 0 0 14px; }

.sc-header { display: flex; gap: 20px; flex-wrap: wrap; justify-content: space-between; align-items: flex-start;
  background: #fff; border: 1px solid var(--gray-200,#E2E8F0); border-radius: 16px; padding: 20px 22px; }
.sc-kind { display: inline-block; font-size: 11.5px; font-weight: 700; letter-spacing: .04em; text-transform: uppercase;
  color: var(--blue-700,#12497F); background: var(--blue-50,#E6F0FA); padding: 4px 10px; border-radius: 999px; }
.sc-name { font-size: 26px; font-weight: 800; color: var(--gray-900,#0F172A); margin: 10px 0 6px; }
.sc-meta { display: flex; gap: 16px; flex-wrap: wrap; font-size: 13.5px; color: var(--gray-500,#64748B); }
.sc-address { margin-top: 8px; font-size: 13px; color: var(--gray-400,#687789); }
.sc-header-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.sc-call, .sc-map { display: inline-flex; align-items: center; text-decoration: none; font-size: 13.5px; font-weight: 700;
  padding: 9px 16px; border-radius: 10px; }
.sc-call { background: var(--blue-600,#1565C0); color: #fff; }
.sc-map  { background: #fff; color: var(--blue-700,#12497F); border: 1px solid var(--blue-200,#A9CCEC); }

.sc-announce { margin-top: 14px; padding: 11px 14px; border-radius: 10px; font-size: 13.5px;
  background: #FFF7ED; border: 1px solid #FED7AA; color: #9A3412; }

.sc-section-title { font-size: 18px; font-weight: 800; color: var(--gray-900,#0F172A); margin: 28px 0 12px; }
.sc-empty { background: #fff; border: 1px dashed var(--gray-200,#E2E8F0); border-radius: 14px;
  padding: 28px; text-align: center; color: var(--gray-500,#64748B); font-size: 14px; }

.sc-search { width: 100%; margin-bottom: 12px; padding: 11px 14px; font-size: 14.5px; background: #fff;
  border: 1px solid var(--gray-200,#E2E8F0); border-radius: 12px; }
.sc-menu { display: flex; flex-direction: column; gap: 10px; }
.sc-item { background: #fff; border: 1px solid var(--gray-200,#E2E8F0); border-radius: 14px; overflow: hidden; }
.sc-item.is-open { border-color: var(--blue-400,#4C8FD6); box-shadow: 0 0 0 3px rgba(21,101,192,.08); }
.sc-item-row { width: 100%; display: flex; justify-content: space-between; align-items: center; gap: 16px;
  padding: 15px 18px; background: none; border: none; cursor: pointer; text-align: left; }
.sc-item-main { display: flex; flex-direction: column; gap: 5px; min-width: 0; flex: 1; }
.sc-item-name { font-size: 15px; font-weight: 700; color: var(--gray-900,#0F172A); }
.sc-item-tags { display: flex; gap: 8px; align-items: center; }
.sc-tag { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: .03em;
  background: var(--blue-50,#E6F0FA); color: var(--blue-700,#12497F); padding: 2px 8px; border-radius: 6px; }
.sc-dur { font-size: 12px; color: var(--gray-400,#687789); }
.sc-item-right { display: flex; flex-direction: column; align-items: flex-end; gap: 3px; flex-shrink: 0; }
.sc-price { font-size: 17px; font-weight: 800; color: var(--gray-900,#0F172A); }
.sc-select { font-size: 12px; font-weight: 700; color: var(--blue-600,#1565C0); }

.sc-expand { padding: 4px 18px 18px; border-top: 1px solid var(--gray-100,#F1F5F9); }
.sc-desc { font-size: 13.5px; color: var(--gray-500,#64748B); margin: 12px 0 0; }
.sc-prep { margin-top: 12px; padding: 11px 13px; border-radius: 10px;
  background: #FFFBEB; border: 1px solid #FDE68A; }
.sc-prep-title { font-size: 12.5px; font-weight: 800; color: #92400E; }
.sc-prep-body { font-size: 13px; color: #78350F; margin-top: 3px; white-space: pre-wrap; }
.sc-days { margin-top: 12px; font-size: 13px; color: var(--gray-500,#64748B); }
.sc-sub { margin: 16px 0 8px; font-size: 12.5px; font-weight: 700; text-transform: uppercase;
  letter-spacing: .04em; color: var(--gray-400,#687789); }

.sc-dates { display: flex; gap: 8px; overflow-x: auto; padding-bottom: 4px; }
.sc-date { flex: 0 0 auto; width: 62px; padding: 8px 0; border-radius: 10px; cursor: pointer;
  background: #fff; border: 1.5px solid var(--gray-200,#E2E8F0); display: flex; flex-direction: column; align-items: center; }
.sc-date.is-active { background: var(--blue-600,#1565C0); border-color: var(--blue-600,#1565C0); color: #fff; }
.sc-date-lbl { font-size: 11px; opacity: .8; }
.sc-date-num { font-size: 17px; font-weight: 800; }
.sc-date-mon { font-size: 10.5px; opacity: .8; }

.sc-slots { display: grid; grid-template-columns: repeat(auto-fill, minmax(96px, 1fr)); gap: 8px; }
.sc-slots.is-loading { opacity: .5; pointer-events: none; }
.sc-slot { padding: 9px 6px; border-radius: 9px; cursor: pointer; font-size: 13px; font-weight: 600;
  background: #fff; border: 1.5px solid var(--gray-200,#E2E8F0); color: var(--gray-800,#1E293B); }
.sc-slot.is-active { background: var(--blue-600,#1565C0); border-color: var(--blue-600,#1565C0); color: #fff; }
.sc-slot.is-full { opacity: .45; cursor: not-allowed; text-decoration: line-through; }

.sc-book { margin-top: 18px; width: 100%; padding: 13px; border: none; border-radius: 12px; cursor: pointer;
  font-size: 15px; font-weight: 800; color: #fff; background: var(--blue-600,#1565C0); }
.sc-book:disabled { background: var(--gray-200,#E2E8F0); color: var(--gray-400,#687789); cursor: not-allowed; }
.sc-book-call { display: block; text-align: center; text-decoration: none; }
.sc-note { margin: 8px 0 0; font-size: 12px; color: var(--gray-400,#687789); text-align: center; }
.sc-walkin { margin-top: 14px; font-size: 13.5px; color: var(--gray-500,#64748B); }
.sc-item-img { width: 46px; height: 46px; border-radius: 10px; object-fit: cover; flex: none;
  border: 1px solid var(--blue-100,var(--tw-line)); margin-right: 12px; }
@media (max-width: 640px) { .sc-item-img { width: 40px; height: 40px; margin-right: 10px; } }
.sc-banner { position: relative; height: 190px; border-radius: 16px; overflow: hidden;
  margin-bottom: 14px; background: var(--blue-50,#E6F1FB); }
.sc-banner img { width: 100%; height: 100%; object-fit: cover; display: block; }
.sc-banner-scrim { position: absolute; inset: 0; background: rgba(4,44,83,0.2); }
@media (max-width: 640px) { .sc-banner { height: 150px; border-radius: 12px; } }
.sc-tag-walkin { background: var(--warning-bg,#FAEEDA) !important; color: var(--warning-text,#854F0B) !important;
  border-color: var(--warning-border,#EF9F27) !important; }
.sc-walkin-lead { font-size: 13.5px; color: var(--gray-700,#334155); line-height: 1.55; margin-bottom: 10px; }
.sc-walkin-row { display: flex; justify-content: space-between; gap: 12px; font-size: 13px;
  padding: 7px 0; border-top: 1px solid var(--blue-50,#E6F1FB); color: var(--gray-500,#64748B); }
.sc-walkin-row strong { color: var(--gray-900,#0F172A); font-weight: 700; text-align: right; }
.sc-walkin-call { display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  margin-top: 12px; width: 100%; background: var(--blue-600,#185FA5); color: #fff; border-radius: 12px;
  padding: 11px 16px; font-size: 14px; font-weight: 700; text-decoration: none; }
.sc-walkin-note { font-size: 11.5px; color: var(--gray-400,#687789); margin: 10px 0 0; text-align: center; }

@media (max-width: 600px) {
  .sc-back { min-height: 44px; padding: 0 12px 0 0; margin-bottom: 4px; }
  .sc-header { padding: 16px; }
  .sc-name { font-size: 21px; }
  .sc-slots { grid-template-columns: repeat(3, 1fr); }
}
`;
