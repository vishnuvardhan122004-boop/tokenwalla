import { useEffect, useState, useCallback, useMemo, useRef } from 'react';
import { useParams, useNavigate } from 'react-router';
import { useTranslation } from 'react-i18next';
import API from '../services/api';
import { dayName, pageLocale } from '../i18n/locale';
import { isTestHospital } from '../services/testHospitals';
import ProviderAboutPanel, { PhotoViewer } from './ProviderAboutPanel';
import { providerLabel } from '../services/providerLabel';
import { doctorPath, doctorIdFromParam } from '../services/doctorPath';
import { stripLength } from '../services/bookingWindow';
import SEO from './SEO';

// Local YYYY-MM-DD — must NOT use toISOString() (that converts to UTC and
// for IST users at night shifts the date back a day, making every slot look
// "past" and therefore fully booked).
function toLocalYMD(d) {
  const y  = d.getFullYear();
  const m  = String(d.getMonth() + 1).padStart(2, '0');
  const dd = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${dd}`;
}

// Day and month names come from Intl in the page's language, so the strip
// reads "సోమ … అక్టో" in Telugu with no lookup table to keep in step.
function getNext7Days(locale, todayLabel, length = 7) {
  return Array.from({ length }, (_, i) => {
    const d = new Date();
    d.setDate(d.getDate() + i);
    return {
      label: i === 0 ? todayLabel : d.toLocaleDateString(locale, { weekday: 'short' }),
      num:   d.getDate(),
      month: d.toLocaleDateString(locale, { month: 'short' }),
      full:  toLocalYMD(d),
    };
  });
}

// NOT computed at module load. `const DAYS = getNext7Days()` ran once when the
// bundle was imported, so a tab left open across midnight kept labelling
// yesterday "Today" — and `full` still held yesterday's date, so booking that
// pill sent a date the server refuses as past. Recomputed per mount instead,
// which is when the strip is actually rendered (and again on a language
// switch, which only changes the labels).
function useNext7Days(locale, todayLabel, length) {
  return useMemo(() => getNext7Days(locale, todayLabel, length), [locale, todayLabel, length]);
}

const mapBtn = {
  display: 'inline-flex', alignItems: 'center', gap: 6, marginTop: 8,
  background: '#185FA5', color: '#fff', borderRadius: 10,
  padding: '9px 16px', fontSize: 13, fontWeight: 700, textDecoration: 'none',
};

// Build a Google Maps URL for a hospital. Prefers exact coordinates (from the
// location autocomplete); else an existing maps link; else a name/location
// search query so a landmark/address still opens the right place.
function mapUrl(location, name, lat, lng) {
  if (typeof lat === 'number' && typeof lng === 'number') {
    return `https://www.google.com/maps/search/?api=1&query=${lat},${lng}`;
  }
  const loc = String(location || '').trim();
  if (/^https?:\/\//i.test(loc)) return loc;
  const q = encodeURIComponent([name, loc].filter(Boolean).join(' '));
  return `https://www.google.com/maps/search/?api=1&query=${q}`;
}

export default function DoctorDetails() {
  const { id: param } = useParams();
  const id       = doctorIdFromParam(param);
  const navigate = useNavigate();
  // useNavigate's identity changes with every URL change; the fetch below must not re-run when we tidy the URL.
  const navRef   = useRef(navigate);
  navRef.current = navigate;
  const { t, i18n } = useTranslation();
  const locale   = pageLocale(i18n);

  const [doctor,       setDoctor]       = useState(null);
  const [photoOpen,    setPhotoOpen]    = useState(false);
  const [hospitalInfo, setHospitalInfo] = useState(null);
  const [loading,      setLoading]      = useState(true);
  const [user,         setUser]         = useState(null);
  const [slotAvail,    setSlotAvail]    = useState({});   // { "09:00 AM": { booked, max, full } }
  const [availLoading, setAvailLoading] = useState(false);

  // Per mount, so a tab open across midnight relabels correctly.
  // Shorter than a week when this doctor limits how far ahead a patient may book.
  const DAYS = useNext7Days(locale, t('doctorDetails.today'), stripLength(doctor));

  const [selectedDate, setSelectedDate] = useState(DAYS[0].full);
  const [selectedSlot, setSelectedSlot] = useState('');
  // Single implicit plan now (the old ₹15 "Queue View" chooser was removed);
  // every booking gets queue access. The full fee (doctor fee + platform +
  // gateway + GST) is computed server-side at checkout from the doctor's fee.
  const [shared,       setShared]       = useState(false);   // "Copied!" feedback
  const [shareOpen,    setShareOpen]    = useState(false);   // share menu open

  useEffect(() => {
    const stored = localStorage.getItem('user');
    if (stored) { try { setUser(JSON.parse(stored)); } catch {} }
  }, []);

  useEffect(() => {
    setLoading(true);
    setHospitalInfo(null);
    API.get(`/doctors/${id}/`)
      .then(({ data }) => {
        // A test-hospital doctor reached via a direct/shared URL — hide it,
        // same as a missing doctor.
        if (isTestHospital(data?.hospital_name)) {
          navRef.current('/alldoctor');
          return;
        }
        setDoctor(data);
        // Count this as a view, once per browser session per doctor. Without
        // the guard a refresh or a back-and-forth inflates the count, and the
        // ranking would reward whoever reloads most rather than what patients
        // actually pick. Fire-and-forget: a failed count must never affect the
        // page, so no await, no error surface.
        try {
          const seen = `tw_viewed_${id}`;
          if (!sessionStorage.getItem(seen)) {
            sessionStorage.setItem(seen, '1');
            API.post(`/doctors/${id}/view/`).catch(() => {});
          }
        } catch { /* private mode: no sessionStorage, skip the count */ }
        // Fetch the hospital for announcement, about, hours, socials,
        // services & gallery — the doctor payload doesn't include them.
        if (data?.hospital) {
          API.get(`/hospitals/${data.hospital}/`)
            .then(({ data: h }) => setHospitalInfo(h))
            .catch(() => {});
        }
      })
      .catch(() => navRef.current('/alldoctor'))
      .finally(() => setLoading(false));
  }, [id]);

  // An old /doctor/31 or a changed name: show the current address, same page.
  useEffect(() => {
    if (doctor && `/doctor/${param}` !== doctorPath({ id, name: doctor.name })) navigate(doctorPath({ id, name: doctor.name }), { replace: true });
  }, [doctor, id, param, navigate]);

  // Fetch slot availability whenever doctor or date changes
  const fetchAvailability = useCallback(async (doctorId, date) => {
    setAvailLoading(true);
    try {
      const { data } = await API.get(`/doctors/${doctorId}/slot-availability/?date=${date}`);
      setSlotAvail(data);
    } catch {
      setSlotAvail({});
    } finally {
      setAvailLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!doctor) return;
    fetchAvailability(doctor.id, selectedDate);
  }, [doctor, selectedDate, fetchAvailability]);

  // Every slot of a leave day carries the flag, so any one of them will do.
  const leaveInfo = Object.values(slotAvail).find(i => i.on_leave);

  const handleDateChange = (date) => {
    setSelectedDate(date);
    setSelectedSlot('');   // clear selected slot when date changes
  };

  const handleSlotClick = (slot) => {
    const info = slotAvail[slot];
    if (info?.full) return;   // blocked — do nothing
    setSelectedSlot(slot);
  };

  const handleBook = () => {
    if (!user) { navigate('/login'); return; }
    if (!selectedSlot) { alert(t('doctorDetails.selectSlotAlert')); return; }
    // Double-check slot hasn't filled up since page load
    if (slotAvail[selectedSlot]?.full) {
      alert(t('doctorDetails.slotJustFilled'));
      setSelectedSlot('');
      return;
    }
    navigate('/payment', {
      state: {
        doctorId:     doctor.id,
        doctorName:   doctor.name,
        // Landline-only clinics exist — send whichever number they can be reached on.
        doctorMobile: doctor.mobile || doctor.landline,
        hospital:     doctor.hospital_name,
        hospitalMobile: doctor.hospital_mobile,
        date:         selectedDate,
        slot:         selectedSlot,
        // Consultation fee (₹) — the checkout adds platform + gateway + GST on
        // top of this and the SERVER recomputes the authoritative total.
        doctorFee:    doctor.fee,
        queue_access: true,
        // Priority seats still free in this slot — 0 hides the option. The
        // server re-checks before taking any money.
        priorityLeft: slotAvail[selectedSlot]?.priority_left || 0,
      }
    });
  };

  // Build the shareable message + public link for this doctor. Anyone who opens
  // the link lands on this same page and can book.
  const buildShare = () => {
    const url  = window.location.href;
    const text = [
      `👨‍⚕️ ${providerLabel(doctor.name)}`,
      doctor.specialization ? `🩺 ${doctor.specialization}` : null,
      doctor.hospital_name  ? `🏥 ${doctor.hospital_name}`  : null,
      doctor.city           ? `📍 ${doctor.city}`           : null,
      '',
      t('doctorDetails.shareText'),
    ].filter(Boolean).join('\n');
    return { url, text, full: `${text} ${url}` };
  };

  const shareWhatsApp = () => {
    const { full } = buildShare();
    window.open(`https://wa.me/?text=${encodeURIComponent(full)}`, '_blank', 'noopener');
    setShareOpen(false);
  };

  const shareFacebook = () => {
    const { url } = buildShare();
    window.open(`https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(url)}`, '_blank', 'noopener');
    setShareOpen(false);
  };

  const shareInstagram = async () => {
    // Instagram has no share-a-link URL — copy the link and open Instagram so
    // the user can paste it into a story or DM.
    const { full } = buildShare();
    try { await navigator.clipboard.writeText(full); } catch {}
    window.open('https://www.instagram.com/', '_blank', 'noopener');
    setShareOpen(false);
  };

  const copyLink = async () => {
    const { full } = buildShare();
    try { await navigator.clipboard.writeText(full); } catch {}
    setShared(true);
    setShareOpen(false);
    setTimeout(() => setShared(false), 2000);
  };

  const slots    = doctor?.slots || [];
  const am       = slots.filter(s => s.includes('AM'));
  const pm       = slots.filter(s => s.includes('PM'));
  const dateLabel = DAYS.find(d => d.full === selectedDate);

  // Walk-in: the hospital publishes no slot times, so there is nothing to book
  // online. We still list the doctor — patients get the hours, the days and a
  // number to call. Landline first: a clinic that has one usually wants calls
  // on it rather than on a personal mobile.
  const walkIn     = slots.length === 0;
  const callNumber = hospitalInfo?.landline || doctor?.landline
                  || hospitalInfo?.mobile   || doctor?.mobile || '';

  // Returns slot visual state: 'available' | 'partial' | 'full' | 'too-soon' | 'selected'
  // The backend's `full` flag covers two different reasons (genuinely at
  // capacity, or inside the booking cutoff) — check `too_soon` first so a
  // slot that simply hasn't happened yet doesn't read as "Full" to the
  // patient, matching the distinction the app already makes.
  const slotState = (slot) => {
    if (slot === selectedSlot) return 'selected';
    const info = slotAvail[slot];
    if (!info) return 'available';
    if (info.too_soon) return 'too-soon';
    if (info.full) return 'full';
    if (info.booked > 0) return 'partial';
    return 'available';
  };

  const slotLabel = (slot) => {
    const info = slotAvail[slot];
    if (!info || info.booked === 0) return slot;
    if (info.full) return slot;
    return `${slot}`;
  };

  const slotSubtext = (slot) => {
    const info = slotAvail[slot];
    if (!info || info.booked === 0) return null;
    if (info.too_soon) return t('doctorDetails.tooSoon');
    if (info.full) return t('doctorDetails.full');
    return t('doctorDetails.slotsLeft', { count: info.max - info.booked });
  };

  // The tooltip used to append "slots remaining" to the "3 left" label above,
  // reading "3 left slots remaining". It takes the count on its own now.
  const slotTitle = (slot, state) => {
    if (state === 'too-soon') return t('doctorDetails.tooSoonTitle');
    if (state === 'full') return t('doctorDetails.fullTitle');
    const info = slotAvail[slot];
    return info && info.booked > 0
      ? t('doctorDetails.slotsRemaining', { count: info.max - info.booked })
      : '';
  };

  /* ── Loading skeleton ── */
  if (loading) return (
    <>
      <style>{`
        .dd-skel-root { background: var(--color-surface); min-height: 100vh; }
        .dd-skel-banner { height: 220px; background: linear-gradient(90deg,var(--blue-50) 25%,var(--blue-100) 50%,var(--blue-50) 75%); background-size:200% 100%; animation:ddShimmer 1.4s infinite; }
        .dd-skel-body { max-width:1100px; margin:0 auto; padding:16px 12px; }
        .dd-skel-line { border-radius:10px; background:linear-gradient(90deg,var(--blue-50) 25%,var(--blue-100) 50%,var(--blue-50) 75%); background-size:200% 100%; animation:ddShimmer 1.4s infinite; margin-bottom:14px; }
        @keyframes ddShimmer{0%{background-position:200% 0}100%{background-position:-200% 0}}
      `}</style>
      <div className="dd-skel-root">
        <div className="dd-skel-banner" />
        <div className="dd-skel-body">
          <div className="dd-skel-line" style={{height:100,borderRadius:16,marginBottom:16}} />
          <div className="dd-skel-line" style={{height:80,borderRadius:12,marginBottom:12}} />
          <div className="dd-skel-line" style={{height:300,borderRadius:16}} />
        </div>
      </div>
    </>
  );

  if (!doctor) return null;

  return (
    <>
      <SEO
        title={[providerLabel(doctor.name), doctor.specialization, doctor.city].filter(Boolean).join(' — ')}
        description={`Book a token with ${providerLabel(doctor.name)}${doctor.specialization ? ` (${doctor.specialization})` : ''} at ${doctor.hospital_name}${doctor.city ? `, ${doctor.city}` : ''}. Pick a slot and track your live queue position.`}
        url={doctorPath({ id, name: doctor.name })}
      />
      <style>{`
        /* Fonts + box-sizing come from the global design system (index.css). */
        .dd-root, .dd-root *, .dd-root *::before, .dd-root *::after { margin: 0; padding: 0; }

        .dd-root {
          font-family: var(--font-body);
          background: var(--color-surface);
          min-height: 100vh;
          padding-bottom: 60px;
          position: relative;
        }

        /* ── BANNER ── */
        .dd-banner {
          position: relative;
          height: 240px;
          overflow: hidden;
          background: linear-gradient(160deg, var(--blue-50) 0%, var(--blue-100) 100%);
        }
        .dd-banner-img {
          width: 100%; height: 100%; object-fit: cover;
          filter: brightness(0.6);
        }
        .dd-banner-placeholder {
          width: 100%; height: 100%;
          display: flex; align-items: center; justify-content: center;
          font-size: 5rem; opacity: 0.25;
        }
        .dd-banner-overlay {
          position: absolute; inset: 0;
          background: linear-gradient(to bottom, transparent 30%, rgba(244,249,255,0.95) 100%);
        }
        .dd-banner-grid {
          position: absolute; inset: 0;
          background-image:
            linear-gradient(rgba(24,95,165,0.08) 1px, transparent 1px),
            linear-gradient(90deg, rgba(24,95,165,0.08) 1px, transparent 1px);
          background-size: 48px 48px;
        }
        .dd-back {
          position: absolute; top: 14px; left: 14px; z-index: 10;
          display: inline-flex; align-items: center; gap: 6px;
          background: rgba(255,255,255,0.92); backdrop-filter: blur(12px);
          border: 1px solid var(--blue-100); border-radius: 10px;
          padding: 8px 14px; font-size: 13px; color: var(--blue-600);
          cursor: pointer; transition: all 0.2s;
          font-family: var(--font-body);
          white-space: nowrap;
        }
        .dd-back:hover { background: #fff; border-color: var(--blue-400); }
        .dd-share {
          position: absolute; top: 14px; right: 14px; z-index: 10;
          display: inline-flex; align-items: center; gap: 6px;
          background: rgba(255,255,255,0.92); backdrop-filter: blur(12px);
          border: 1px solid var(--blue-100); border-radius: 10px;
          padding: 8px 14px; font-size: 13px; color: var(--blue-600);
          cursor: pointer; transition: all 0.2s;
          font-family: var(--font-body);
          white-space: nowrap; font-weight: 600;
        }
        .dd-share:hover { background: #fff; border-color: var(--blue-400); }
        .dd-share-wrap { position: absolute; top: 14px; right: 14px; z-index: 40; }
        .dd-share-wrap .dd-share { position: static; }
        .dd-share-backdrop { position: fixed; inset: 0; z-index: 25; }
        .dd-share-menu {
          position: absolute; top: calc(100% + 8px); right: 0; z-index: 30;
          background: #fff; border: 1px solid var(--blue-100); border-radius: 12px;
          box-shadow: 0 10px 30px rgba(24,95,165,0.18);
          padding: 6px; min-width: 190px;
          animation: ddFadeUp 0.16s ease;
        }
        .dd-share-item {
          display: flex; align-items: center; gap: 10px; width: 100%;
          background: none; border: none; cursor: pointer;
          padding: 9px 10px; border-radius: 9px;
          font-family: var(--font-body); font-size: 13.5px; font-weight: 600;
          color: var(--gray-800); text-align: left; transition: background 0.15s;
        }
        .dd-share-item:hover { background: var(--blue-50); }
        .dd-share-divider { height: 1px; background: var(--blue-50); margin: 6px 8px; }
        .dd-share-ico {
          width: 34px; height: 34px; border-radius: 9px;
          display: inline-flex; align-items: center; justify-content: center;
          font-size: 17px; flex-shrink: 0;
        }

        /* ── WRAPPER ── */
        .dd-wrap {
          max-width: 1100px;
          margin: 0 auto;
          padding: 0 16px;
        }

        /* ── PROFILE CARD ── */
        .dd-profile-card {
          background: #fff;
          border: 1px solid var(--blue-100);
          border-radius: 18px;
          padding: 18px;
          display: flex;
          align-items: flex-start;
          gap: 14px;
          box-shadow: 0 6px 24px rgba(24,95,165,0.09);
          margin-top: -52px;
          position: relative;
          z-index: 10;
          overflow: hidden;
        }
        .dd-profile-card::before {
          content: '';
          position: absolute; top: 0; left: 0; right: 0; height: 3px;
          background: linear-gradient(90deg, var(--blue-600), var(--blue-400), var(--blue-200));
        }
        .dd-doctor-avatar {
          width: 104px; height: 104px; border-radius: 16px;
          object-fit: cover; object-position: center 20%; border: 2px solid var(--blue-100); flex-shrink: 0;
        }
        .dd-doctor-avatar-placeholder {
          width: 104px; height: 104px; border-radius: 16px;
          background: var(--blue-50); border: 2px solid var(--blue-100);
          display: flex; align-items: center; justify-content: center;
          font-size: 2rem; flex-shrink: 0;
        }
        .dd-profile-info { flex: 1; min-width: 0; }
        .dd-spec-badge {
          font-size: 10px; font-weight: 600; letter-spacing: 1.8px;
          text-transform: uppercase; color: var(--blue-600);
          margin-bottom: 4px; display: block;
        }
        .dd-doctor-name {
          font-family: var(--font-display);
          font-size: 1.25rem; font-weight: 800; color: var(--gray-900);
          margin-bottom: 8px; line-height: 1.2;
        }
        .dd-profile-pills {
          display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 6px;
        }
        .dd-pill {
          display: inline-flex; align-items: center; gap: 4px;
          background: var(--blue-50); border: 1px solid var(--blue-100);
          border-radius: 100px; padding: 3px 10px;
          font-size: 11px; color: var(--blue-600); font-weight: 500;
          white-space: nowrap;
        }
        .dd-avail-pill {
          display: inline-flex; align-items: center; gap: 5px;
          border-radius: 100px; padding: 3px 10px;
          font-size: 11px; font-weight: 600; white-space: nowrap;
        }
        .dd-avail-pill.yes { background: var(--color-success-bg); border: 1px solid var(--color-success-border); color: var(--color-success-text); }
        .dd-avail-pill.no  { background: var(--color-error-bg); border: 1px solid var(--color-error-border); color: var(--color-error-text); }
        .dd-avail-dot {
          width: 6px; height: 6px; border-radius: 50%;
          background: currentColor; animation: ddPulse 2s infinite; flex-shrink: 0;
        }
        .dd-hospital-name { font-size: 12px; color: var(--gray-600); margin-top: 2px; }

        /* ── STATS ── */
        .dd-stats-row {
          display: grid;
          grid-template-columns: repeat(3, 1fr);
          gap: 10px;
          margin-top: 14px;
        }
        .dd-stat-box {
          background: #fff; border: 1px solid var(--blue-100);
          border-radius: 12px; padding: 14px 10px;
          text-align: center;
        }
        .dd-stat-val {
          font-family: var(--font-display);
          font-size: 1.3rem; font-weight: 800; color: var(--blue-600); margin-bottom: 2px;
        }
        .dd-stat-lbl { font-size: 11px; color: var(--gray-600); }

        /* ── MAIN LAYOUT ── */
        /* minmax(0, …), not a bare 1fr: 1fr can't shrink below its widest
           content, and the 7-day date strip is wider than a phone. The
           column grew to 388px in a 351px box, and with direction:rtl below
           960px the overflow spilled off the LEFT edge, cutting off the
           date picker, slots and booking summary. */
        .dd-layout {
          display: grid;
          grid-template-columns: minmax(0, 1fr) 340px;
          gap: 20px;
          align-items: start;
          margin-top: 18px;
        }

        /* ── BLOCKS ── */
        .dd-block {
          background: #fff; border: 1px solid var(--blue-100);
          border-radius: 16px; padding: 18px;
          margin-bottom: 14px;
        }
        .dd-block:last-child { margin-bottom: 0; }
        .dd-block-title {
          font-family: var(--font-display);
          font-size: 14px; font-weight: 700; color: var(--gray-900);
          margin-bottom: 14px;
          display: flex; align-items: center; gap: 8px;
        }
        .dd-block-title-icon {
          width: 28px; height: 28px; border-radius: 7px;
          background: var(--blue-50); display: flex; align-items: center;
          justify-content: center; font-size: 13px; flex-shrink: 0;
        }

        /* ── DATE CHIPS ── */
        .dd-date-row {
          display: flex; gap: 7px; overflow-x: auto;
          padding-bottom: 4px; scrollbar-width: none;
        }
        .dd-date-row::-webkit-scrollbar { display: none; }
        .dd-date-chip {
          flex-shrink: 0; display: flex; flex-direction: column;
          align-items: center; gap: 2px;
          padding: 9px 12px; border-radius: 11px;
          border: 1px solid var(--blue-100); background: var(--gray-50);
          cursor: pointer; transition: all 0.2s;
          min-width: 52px;
        }
        .dd-date-chip:hover { background: var(--blue-50); border-color: var(--blue-400); }
        .dd-date-chip.selected { background: var(--blue-50); border-color: var(--blue-600); }
        .dd-date-day {
          font-size: 9px; font-weight: 600; text-transform: uppercase;
          letter-spacing: 0.8px; color: var(--gray-400);
        }
        .dd-date-chip.selected .dd-date-day { color: var(--blue-600); }
        .dd-date-num {
          font-family: var(--font-display);
          font-size: 1.1rem; font-weight: 800; color: var(--gray-800); line-height: 1;
        }
        .dd-date-chip.selected .dd-date-num { color: var(--blue-600); }
        .dd-date-month { font-size: 8px; color: var(--gray-400); text-transform: uppercase; }

        /* ── SLOTS ── */
        .dd-slot-section { margin-bottom: 14px; }
        .dd-slot-section:last-child { margin-bottom: 0; }
        .dd-slot-period {
          font-size: 10px; font-weight: 600; letter-spacing: 1.2px;
          text-transform: uppercase; color: var(--gray-400); margin-bottom: 8px;
          display: flex; align-items: center; gap: 7px;
        }
        .dd-slot-period::after { content:''; flex:1; height:1px; background:var(--blue-50); }
        .dd-slots-grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(86px, 1fr));
          gap: 7px;
        }

        /* ── SLOT BUTTON: all states ── */
        .dd-slot {
          position: relative;
          padding: 8px 4px 6px;
          border-radius: 9px;
          border: 1px solid var(--blue-100);
          background: var(--gray-50);
          font-size: 12px;
          font-weight: 500;
          color: var(--gray-600);
          cursor: pointer;
          transition: all 0.18s;
          text-align: center;
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 2px;
          font-family: var(--font-body);
        }

        /* available — hover */
        .dd-slot.available:hover {
          background: var(--blue-50);
          border-color: var(--blue-400);
          color: var(--blue-600);
        }

        /* selected */
        .dd-slot.selected {
          background: var(--blue-50);
          border-color: var(--blue-600);
          color: var(--blue-600);
          font-weight: 600;
          box-shadow: 0 0 0 2px rgba(24,95,165,0.15);
        }

        /* partial — some spots left (warm amber tint) */
        .dd-slot.partial {
          background: #FFF8ED;
          border-color: #F0A030;
          color: var(--color-warning-text);
        }
        .dd-slot.partial:hover {
          background: #FFF0D6;
          border-color: #D4820A;
        }

        /* full — completely booked */
        .dd-slot.full {
          background: var(--gray-50);
          border-color: var(--gray-200);
          color: #B0BAC6;
          cursor: not-allowed;
          opacity: 0.7;
        }
        .dd-slot.full:hover {
          background: var(--gray-50);
          border-color: var(--gray-200);
          color: #B0BAC6;
          transform: none;
        }

        /* availability bar inside slot */
        .dd-slot-bar {
          width: 100%;
          height: 3px;
          border-radius: 2px;
          background: var(--gray-200);
          overflow: hidden;
          margin-top: 2px;
        }
        .dd-slot-bar-fill {
          height: 100%;
          border-radius: 2px;
          transition: width 0.3s;
        }
        .partial .dd-slot-bar-fill  { background: #F0A030; }
        .full    .dd-slot-bar-fill  { background: #E2384B; }
        .selected .dd-slot-bar-fill { background: var(--blue-600); }
        .available .dd-slot-bar-fill { background: #4CAF7D; }

        /* sub-label inside slot (e.g. "3 left", "Full") */
        .dd-slot-sub {
          font-size: 9px;
          font-weight: 600;
          letter-spacing: 0.3px;
          line-height: 1;
        }
        .partial  .dd-slot-sub { color: var(--color-warning-text); }
        .full     .dd-slot-sub { color: #B0BAC6; }
        .selected .dd-slot-sub { color: var(--blue-600); }

        /* "Full" / "Closed" tag, under the time so neither covers the other */
        .dd-slot-full-tag {
          order: 2;
          font-size: 8px;
          font-weight: 700;
          letter-spacing: 0.5px;
          text-transform: uppercase;
          color: #E2384B;
          background: var(--color-error-bg);
          border: 1px solid var(--color-error-border);
          border-radius: 3px;
          padding: 0px 3px;
          line-height: 14px;
        }

        /* loading shimmer overlay on slots area */
        .dd-slots-loading {
          opacity: 0.5;
          pointer-events: none;
        }

        /* ── LEGEND ── */
        .dd-legend {
          display: flex; gap: 14px; flex-wrap: wrap;
          margin-bottom: 14px; padding: 10px 14px;
          background: var(--gray-50); border: 1px solid var(--blue-50);
          border-radius: 10px;
        }
        .dd-legend-item {
          display: flex; align-items: center; gap: 5px;
          font-size: 11px; color: var(--gray-600);
        }
        .dd-legend-dot {
          width: 10px; height: 10px; border-radius: 3px; flex-shrink: 0;
        }

        .dd-no-slots { text-align: center; padding: 24px; color: var(--gray-400); font-size: 13px; }

        /* ── WALK-IN (doctor publishes no slots) ── */
        .dd-walkin { padding: 4px 0 2px; }
        .dd-walkin-lead {
          font-size: 14px; line-height: 1.5; color: #475569; margin-bottom: 14px;
        }
        .dd-walkin-row {
          display: flex; justify-content: space-between; align-items: center; gap: 12px;
          padding: 10px 0; border-bottom: 1px solid #EEF2F7; font-size: 14px;
        }
        .dd-walkin-key { color: #64748B; }
        .dd-walkin-val { font-weight: 600; color: #1E293B; text-align: right; }
        .dd-walkin-call {
          display: block; margin-top: 16px; padding: 13px 16px; border-radius: 12px;
          background: #185FA5; color: #fff; text-align: center;
          font-size: 15px; font-weight: 700; text-decoration: none;
        }
        .dd-walkin-call:hover { background: #12497f; color: #fff; }

        /* ── BOOKING CARD ── */
        .dd-booking-card {
          background: #fff; border: 1px solid var(--blue-100);
          border-radius: 18px; overflow: hidden;
          box-shadow: 0 6px 24px rgba(24,95,165,0.09);
          position: sticky; top: 80px;
        }
        .dd-booking-header {
          padding: 16px 18px 12px;
          border-bottom: 1px solid var(--blue-50);
          background: linear-gradient(160deg, var(--color-surface), #EAF3FF);
          position: relative; overflow: hidden;
        }
        .dd-booking-header::before {
          content:''; position:absolute; top:0; left:0; right:0; height:3px;
          background: linear-gradient(90deg, var(--blue-600), var(--blue-400), var(--blue-200));
        }
        .dd-booking-header-title {
          font-family: var(--font-display);
          font-size: 15px; font-weight: 800; color: var(--gray-900); margin-bottom: 2px;
        }
        .dd-booking-header-sub { font-size: 12px; color: var(--gray-600); }
        .dd-booking-body { padding: 14px 18px; }

        .dd-summary-row {
          display: flex; justify-content: space-between; align-items: center;
          padding: 8px 0; border-bottom: 1px solid var(--gray-100);
          font-size: 13px; gap: 8px;
        }
        .dd-summary-row:last-of-type { border-bottom: none; }
        .dd-summary-label { color: var(--gray-600); flex-shrink: 0; }
        .dd-summary-value { font-weight: 500; color: var(--gray-900); text-align: right; }
        .dd-summary-value.empty { color: var(--gray-400); font-style: italic; }

        .dd-plans { display: flex; flex-direction: column; gap: 8px; margin: 12px 0; }
        .dd-plan {
          display: flex; align-items: center; gap: 10px;
          padding: 11px 12px; border-radius: 11px;
          border: 1.5px solid var(--blue-100); cursor: pointer; transition: all 0.2s;
          position: relative; background: var(--gray-50);
        }
        .dd-plan:hover { border-color: var(--blue-400); background: var(--blue-50); }
        .dd-plan.selected { border-color: var(--blue-600); background: var(--blue-50); }
        .dd-plan-radio {
          width: 17px; height: 17px; border-radius: 50%;
          border: 2px solid var(--blue-100);
          display: flex; align-items: center; justify-content: center;
          flex-shrink: 0; transition: border-color 0.2s;
        }
        .dd-plan.selected .dd-plan-radio { border-color: var(--blue-600); }
        .dd-plan-radio-dot {
          width: 7px; height: 7px; border-radius: 50%;
          background: var(--blue-600); opacity: 0; transition: opacity 0.2s;
        }
        .dd-plan.selected .dd-plan-radio-dot { opacity: 1; }
        .dd-plan-info { flex: 1; min-width: 0; }
        .dd-plan-name { font-size: 12px; font-weight: 600; color: var(--gray-900); margin-bottom: 1px; }
        .dd-plan-desc { font-size: 11px; color: var(--gray-600); }
        .dd-plan-price {
          font-family: var(--font-display);
          font-size: 1rem; font-weight: 800; color: var(--blue-600); flex-shrink: 0;
        }
        .dd-plan-popular {
          position: absolute; top: -8px; right: 10px;
          background: var(--blue-600); color: #fff;
          font-size: 9px; font-weight: 700; letter-spacing: 0.8px; text-transform: uppercase;
          padding: 2px 8px; border-radius: 100px;
        }

        .dd-total-row {
          display: flex; justify-content: space-between; align-items: center;
          padding: 12px 0; border-top: 1px solid var(--blue-50); margin-bottom: 12px;
        }
        .dd-total-label { font-size: 13px; font-weight: 600; color: var(--gray-600); }
        .dd-total-amount {
          font-family: var(--font-display);
          font-size: 1.4rem; font-weight: 800; color: var(--blue-600);
        }

        .dd-book-btn {
          width: 100%; padding: 13px; border-radius: 11px; border: none;
          background: var(--blue-600); color: #fff;
          font-family: var(--font-body); font-size: 14px; font-weight: 600;
          cursor: pointer; transition: all 0.25s;
          box-shadow: 0 4px 14px rgba(24,95,165,0.22);
          display: flex; align-items: center; justify-content: center; gap: 7px;
        }
        .dd-book-btn:hover:not(:disabled) {
          background: var(--blue-800);
          box-shadow: 0 6px 20px rgba(24,95,165,0.3);
          transform: translateY(-1px);
        }
        .dd-book-btn:disabled { opacity: 0.45; cursor: not-allowed; transform: none; }
        .dd-book-btn.outline {
          background: transparent; color: var(--blue-600);
          border: 1.5px solid var(--blue-100); box-shadow: none;
        }
        .dd-book-btn.outline:hover {
          background: var(--blue-50); border-color: var(--blue-400); transform: none;
        }
        .dd-book-note {
          font-size: 11px; color: var(--gray-400); text-align: center;
          margin-top: 10px; line-height: 1.6;
        }

        /* ── ANIMATIONS ── */
        @keyframes ddFadeUp {
          from { opacity: 0; transform: translateY(12px); }
          to   { opacity: 1; transform: translateY(0); }
        }
        @keyframes ddPulse {
          0%, 100% { opacity: 1; }
          50%       { opacity: 0.4; }
        }

        /* ── TABLET (≤ 960px) ── */
        @media (max-width: 960px) {
          .dd-banner { height: 220px; }
          .dd-layout {
            grid-template-columns: minmax(0, 1fr);
            direction: rtl;
          }
          .dd-layout > * { direction: ltr; min-width: 0; }
          .dd-booking-card {
            position: static;
            margin-bottom: 14px;
          }
        }

        /* ── MOBILE (≤ 640px) ── */
        @media (max-width: 640px) {
          .dd-banner { height: 180px; }
          .dd-back { top: 10px; left: 10px; padding: 7px 12px; font-size: 12px; min-height: 44px; }
          .dd-share-wrap { top: 10px; right: 10px; }
          .dd-share { padding: 7px 12px; font-size: 12px; min-height: 44px; }

          .dd-wrap { padding: 0 12px; }

          .dd-profile-card {
            margin-top: -44px;
            border-radius: 14px;
            padding: 14px;
            gap: 12px;
          }
          .dd-doctor-avatar,
          .dd-doctor-avatar-placeholder {
            width: 88px; height: 88px; border-radius: 14px; font-size: 1.8rem;
          }
          .dd-doctor-name { font-size: 1.05rem; margin-bottom: 6px; }
          .dd-spec-badge  { font-size: 9px; margin-bottom: 3px; }
          .dd-pill        { font-size: 10px; padding: 3px 9px; }
          .dd-avail-pill  { font-size: 10px; padding: 3px 9px; }
          .dd-hospital-name { font-size: 11px; }

          .dd-stats-row { gap: 8px; margin-top: 10px; }
          .dd-stat-box  { padding: 11px 6px; border-radius: 10px; }
          .dd-stat-val  { font-size: 1.1rem; }
          .dd-stat-lbl  { font-size: 10px; }

          .dd-layout { gap: 0; margin-top: 12px; }

          .dd-block { padding: 14px; border-radius: 12px; margin-bottom: 10px; }
          .dd-block-title { font-size: 13px; margin-bottom: 10px; }
          .dd-block-title-icon { width: 24px; height: 24px; font-size: 11px; }

          .dd-date-row { gap: 6px; }
          .dd-date-chip { padding: 8px 9px; min-width: 46px; border-radius: 9px; }
          .dd-date-num  { font-size: 1rem; }
          .dd-date-day  { font-size: 8px; }
          .dd-date-month { font-size: 7px; }

          .dd-slots-grid { grid-template-columns: repeat(auto-fill, minmax(72px, 1fr)); gap: 6px; }
          .dd-slot { padding: 8px 3px 6px; font-size: 11px; }

          .dd-booking-card   { border-radius: 14px; }
          .dd-booking-header { padding: 13px 14px 11px; }
          .dd-booking-header-title { font-size: 14px; }
          .dd-booking-body   { padding: 12px 14px; }
          .dd-summary-row    { padding: 7px 0; font-size: 12px; }
          .dd-summary-label  { font-size: 12px; }
          .dd-summary-value  { font-size: 12px; }
          .dd-plan           { padding: 10px 11px; border-radius: 10px; }
          .dd-plan-name      { font-size: 12px; }
          .dd-plan-desc      { font-size: 10px; }
          .dd-plan-price     { font-size: 15px; }
          .dd-total-amount   { font-size: 1.25rem; }
          .dd-book-btn       { padding: 12px; font-size: 14px; }

          .dd-legend { gap: 10px; padding: 8px 10px; }
          .dd-legend-item { font-size: 10px; }

          .dd-root { padding-bottom: 96px; }
          .dd-mbar {
            position: fixed; left: 0; right: 0; bottom: 0; z-index: 50;
            display: flex; align-items: center; gap: 12px;
            padding: 10px 16px calc(10px + env(safe-area-inset-bottom));
            background: #fff; border-top: 1px solid var(--blue-100);
            box-shadow: 0 -6px 20px rgba(24,95,165,0.10);
          }
          .dd-mbar-fee { flex-shrink: 0; line-height: 1.15; }
          .dd-mbar-amt { font-family: var(--font-display); font-size: 1.2rem; font-weight: 800; color: var(--blue-700); }
          .dd-mbar-sub { font-size: 11px; color: var(--gray-600); }
          .dd-mbar .dd-book-btn { flex: 1; margin: 0; }
        }
        .dd-mbar { display: none; }
        @media (max-width: 640px) { .dd-mbar { display: flex; } }

        /* ── VERY SMALL (≤ 360px) ── */
        @media (max-width: 360px) {
          .dd-stats-row { grid-template-columns: repeat(3, 1fr); }
          .dd-stat-val  { font-size: 0.95rem; }
          .dd-stat-lbl  { font-size: 9px; }
          .dd-slots-grid { grid-template-columns: repeat(3, 1fr); }
          .dd-doctor-name { font-size: 0.95rem; }
        }
      `}</style>

      <div className="dd-root">

        {/* ── BANNER ── */}
        <div className="dd-banner">
          {doctor.hospital_image && !doctor.hospital_image.includes('placehold')
            ? <img className="dd-banner-img" src={doctor.hospital_image} alt={doctor.hospital_name} />
            : <div className="dd-banner-placeholder"><i className="bi bi-hospital me-1" /></div>
          }
          <div className="dd-banner-grid" />
          <div className="dd-banner-overlay" />
          <button className="dd-back" onClick={() => navigate(-1)}>{t('doctorDetails.back')}</button>
        </div>

        <div className="dd-share-wrap">
            <button className="dd-share" onClick={() => setShareOpen(o => !o)}>
              {t(shared ? 'doctorDetails.linkCopied' : 'doctorDetails.share')}
            </button>
            {shareOpen && (
              <>
                <div className="dd-share-backdrop" onClick={() => setShareOpen(false)} />
                <div className="dd-share-menu">
                  <button className="dd-share-item" onClick={shareWhatsApp}>
                    <span className="dd-share-ico" style={{ background: '#E7F9EE' }}>
                      <svg width="20" height="20" viewBox="0 0 24 24" fill="#25D366" aria-hidden="true">
                        <path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z" />
                      </svg>
                    </span> WhatsApp
                  </button>
                  <button className="dd-share-item" onClick={shareFacebook}>
                    <span className="dd-share-ico" style={{ background: '#E7F0FE' }}>
                      <svg width="20" height="20" viewBox="0 0 24 24" fill="#1877F2" aria-hidden="true">
                        <path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z" />
                      </svg>
                    </span> Facebook
                  </button>
                  <button className="dd-share-item" onClick={shareInstagram}>
                    <span className="dd-share-ico" style={{ background: '#FCE9F1' }}>
                      <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
                        <defs>
                          <linearGradient id="ddIgGrad" x1="0" y1="1" x2="1" y2="0">
                            <stop offset="0" stopColor="#FEDA75" />
                            <stop offset="0.25" stopColor="#FA7E1E" />
                            <stop offset="0.5" stopColor="#D62976" />
                            <stop offset="0.75" stopColor="#962FBF" />
                            <stop offset="1" stopColor="#4F5BD5" />
                          </linearGradient>
                        </defs>
                        <path fill="url(#ddIgGrad)" d="M12 0C8.74 0 8.333.015 7.053.072 5.775.132 4.905.333 4.14.63c-.789.306-1.459.717-2.126 1.384S.935 3.35.63 4.14C.333 4.905.131 5.775.072 7.053.012 8.333 0 8.74 0 12s.015 3.667.072 4.947c.06 1.277.261 2.148.558 2.913.306.788.717 1.459 1.384 2.126.667.666 1.336 1.079 2.126 1.384.766.296 1.636.499 2.913.558C8.333 23.988 8.74 24 12 24s3.667-.015 4.947-.072c1.277-.06 2.148-.262 2.913-.558.788-.306 1.459-.718 2.126-1.384.666-.667 1.079-1.335 1.384-2.126.296-.765.499-1.636.558-2.913.06-1.28.072-1.687.072-4.947s-.015-3.667-.072-4.947c-.06-1.277-.262-2.149-.558-2.913-.306-.789-.718-1.459-1.384-2.126C21.319 1.347 20.651.935 19.86.63c-.765-.297-1.636-.499-2.913-.558C15.667.012 15.26 0 12 0zm0 2.16c3.203 0 3.585.016 4.85.071 1.17.055 1.805.249 2.227.415.562.217.96.477 1.382.896.419.42.679.819.896 1.381.164.422.36 1.057.413 2.227.057 1.266.07 1.646.07 4.85s-.015 3.585-.074 4.85c-.061 1.17-.256 1.805-.421 2.227-.224.562-.479.96-.899 1.382-.419.419-.824.679-1.38.896-.42.164-1.065.36-2.235.413-1.274.057-1.649.07-4.859.07-3.211 0-3.586-.015-4.859-.074-1.171-.061-1.816-.256-2.236-.421-.569-.224-.96-.479-1.379-.899-.421-.419-.69-.824-.9-1.38-.165-.42-.359-1.065-.42-2.235-.045-1.26-.061-1.649-.061-4.844 0-3.196.016-3.586.061-4.861.061-1.17.255-1.814.42-2.234.21-.57.479-.96.9-1.381.419-.419.81-.689 1.379-.898.42-.166 1.051-.361 2.221-.421 1.275-.045 1.65-.06 4.859-.06l.045.03zm0 3.678c-3.405 0-6.162 2.76-6.162 6.162 0 3.405 2.76 6.162 6.162 6.162 3.405 0 6.162-2.76 6.162-6.162 0-3.405-2.76-6.162-6.162-6.162zM12 16c-2.21 0-4-1.79-4-4s1.79-4 4-4 4 1.79 4 4-1.79 4-4 4zm7.846-10.405c0 .795-.646 1.44-1.44 1.44-.795 0-1.44-.646-1.44-1.44 0-.794.646-1.439 1.44-1.439.793-.001 1.44.645 1.44 1.439z" />
                      </svg>
                    </span> Instagram
                  </button>
                  <div className="dd-share-divider" />
                  <button className="dd-share-item" onClick={copyLink}>
                    <span className="dd-share-ico" style={{ background: '#EAF3FF' }}>
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#185FA5" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                        <path d="M10 13a5 5 0 007.07 0l3-3a5 5 0 00-7.07-7.07l-1.72 1.71" />
                        <path d="M14 11a5 5 0 00-7.07 0l-3 3a5 5 0 007.07 7.07l1.71-1.71" />
                      </svg>
                    </span> {t('doctorDetails.copyLink')}
                  </button>
                </div>
              </>
            )}
        </div>

        <div className="dd-wrap">

          {/* ── PROFILE ── */}
          <div className="dd-profile-card">
            {doctor.image && !doctor.image.includes('placehold')
              ? <img className="dd-doctor-avatar" src={doctor.image} alt={providerLabel(doctor.name)}
                     role="button" tabIndex={0} style={{ cursor: 'zoom-in' }}
                     onClick={() => setPhotoOpen(true)}
                     onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setPhotoOpen(true); } }} />
              : <div className="dd-doctor-avatar-placeholder"><i className="bi bi-clipboard-pulse me-1" /></div>
            }
            {photoOpen && (
              <PhotoViewer photos={[{ id: 'doctor', url: doctor.image }]} startAt={0}
                           alt={providerLabel(doctor.name)} onClose={() => setPhotoOpen(false)} />
            )}
            <div className="dd-profile-info">
              <span className="dd-spec-badge">{doctor.specialization}</span>
              <h1 className="dd-doctor-name">{providerLabel(doctor.name)}</h1>
              <div className="dd-profile-pills">
                <span className="dd-pill"><i className="bi bi-geo-alt me-1" />{doctor.city}</span>
                <span className="dd-pill"><i className="bi bi-hourglass-split me-1" />{t('doctorDetails.yearsExp', { count: doctor.experience })}</span>
                <span className={`dd-avail-pill ${doctor.available ? 'yes' : 'no'}`}>
                  <span className="dd-avail-dot" />
                  {t(doctor.available ? 'doctorDetails.availableToday' : 'doctors.unavailable')}
                </span>
              </div>
              <div className="dd-hospital-name"><i className="bi bi-hospital me-1" />{doctor.hospital_name}</div>
              {/* Show the landmark/address text when it isn't a bare link… */}
              {doctor.hospital_location && !/^https?:\/\//i.test(doctor.hospital_location) && (
                <div className="dd-hospital-name"><i className="bi bi-geo-alt me-1" />{doctor.hospital_location}</div>
              )}
              {/* …and always give one clear button to open it on the map. */}
              {(doctor.hospital_location || doctor.hospital_address) && (
                <a
                  href={mapUrl(doctor.hospital_location || doctor.hospital_address, doctor.hospital_name, hospitalInfo?.latitude, hospitalInfo?.longitude)}
                  target="_blank" rel="noreferrer"
                  style={mapBtn}
                >
                  <i className="bi bi-geo-alt me-1" />{t('doctorDetails.viewOnMap')}
                </a>
              )}
            </div>
          </div>

          {/* ── STATS ── */}
          <div className="dd-stats-row">
            {[
              { val: `${doctor.experience}+`, lbl: t('doctorDetails.statYearsExp') },
              walkIn
                ? { val: t('doctorDetails.statWalkIn'), lbl: t('doctorDetails.statVisitType') }
                : { val: slots.length, lbl: t('doctorDetails.statDailySlots') },
              walkIn
                ? { val: (doctor.days || []).length || '—', lbl: t('doctorDetails.statDaysOpen') }
                : { val: doctor.max_per_slot || 10, lbl: t('doctorDetails.statPerSlot') },
            ].map(({ val, lbl }) => (
              <div key={lbl} className="dd-stat-box">
                <div className="dd-stat-val">{val}</div>
                <div className="dd-stat-lbl">{lbl}</div>
              </div>
            ))}
          </div>

          {/* ── HOSPITAL ANNOUNCEMENT ──
              `announcement_active` is computed server-side (expiry date), so an
              old notice stops showing without anyone remembering to delete it.
              Falls back to the raw text if the API predates the flag. */}
          {hospitalInfo?.announcement && hospitalInfo.announcement_active !== false && (
            <div style={{
              display: 'flex', gap: 10, alignItems: 'flex-start',
              background: '#FFF6E5', border: '1px solid #F0D080', color: '#8A6100',
              borderRadius: 12, padding: '12px 16px', margin: '0 0 16px', fontSize: 14, fontWeight: 500,
            }}>
              <span style={{ fontSize: 16 }}><i className="bi bi-megaphone me-1" /></span>
              <span>{hospitalInfo.announcement}</span>
            </div>
          )}

          {/* ── MAIN LAYOUT ── */}
          <div className="dd-layout">

            {/* LEFT — Date + Slots */}
            <div>
              {/* Date picker — pointless without slots to pick on that date. */}
              {!walkIn && (
              <div className="dd-block">
                <div className="dd-block-title">
                  <div className="dd-block-title-icon"><i className="bi bi-calendar-event me-1" /></div>
                  {t('doctorDetails.selectDate')}
                </div>
                <div className="dd-date-row">
                  {DAYS.map(day => (
                    <button
                      key={day.full}
                      className={`dd-date-chip ${selectedDate === day.full ? 'selected' : ''}`}
                      onClick={() => handleDateChange(day.full)}
                    >
                      <span className="dd-date-day">{day.label}</span>
                      <span className="dd-date-num">{day.num}</span>
                      <span className="dd-date-month">{day.month}</span>
                    </button>
                  ))}
                </div>
              </div>
              )}

              {/* Slots */}
              <div className="dd-block" id="dd-slots">
                <div className="dd-block-title">
                  <div className="dd-block-title-icon"><i className="bi bi-clock me-1" /></div>
                  {t(walkIn ? 'doctorDetails.visitingHours' : 'doctorDetails.selectTimeSlot')}
                  {availLoading && (
                    <span style={{ marginLeft: 8, fontSize: 11, color: '#687789', display: 'flex', alignItems: 'center', gap: 5 }}>
                      <span style={{ width: 12, height: 12, border: '2px solid #B5D4F4', borderTopColor: '#185FA5', borderRadius: '50%', display: 'inline-block', animation: 'ddSpin 0.7s linear infinite' }} />
                      {t('doctorDetails.checkingAvailability')}
                    </span>
                  )}
                  {selectedSlot && !availLoading && (
                    <span style={{ marginLeft:'auto', fontSize:12, color:'#185FA5', fontWeight:600 }}>
                      ✓ {selectedSlot}
                    </span>
                  )}
                </div>

                {/* Legend */}
                {slots.length > 0 && (
                  <div className="dd-legend">
                    <div className="dd-legend-item">
                      <div className="dd-legend-dot" style={{ background: '#E6F1FB', border: '1px solid #185FA5' }} />
                      {t('doctorDetails.legendAvailable')}
                    </div>
                    <div className="dd-legend-item">
                      <div className="dd-legend-dot" style={{ background: '#FFF8ED', border: '1px solid #F0A030' }} />
                      {t('doctorDetails.legendFillingUp')}
                    </div>
                    <div className="dd-legend-item">
                      <div className="dd-legend-dot" style={{ background: '#F8FAFC', border: '1px solid #E2E8F0', textDecoration: 'line-through' }} />
                      {t('doctorDetails.legendFullyBooked')}
                    </div>
                  </div>
                )}

                {walkIn ? (
                  <div className="dd-walkin">
                    <div className="dd-walkin-lead">
                      {t('doctorDetails.walkInLead')}
                    </div>
                    {(hospitalInfo?.open_time || hospitalInfo?.close_time) && (
                      <div className="dd-walkin-row">
                        <span className="dd-walkin-key"><i className="bi bi-clock me-1" />{t('doctorDetails.hospitalHours')}</span>
                        <span className="dd-walkin-val">
                          {hospitalInfo.open_time || '—'} – {hospitalInfo.close_time || '—'}
                        </span>
                      </div>
                    )}
                    {(doctor.days || []).length > 0 && (
                      <div className="dd-walkin-row">
                        <span className="dd-walkin-key"><i className="bi bi-calendar-event me-1" />{t('doctorDetails.availableDays')}</span>
                        <span className="dd-walkin-val">{doctor.days.map(d => dayName(d, locale)).join(', ')}</span>
                      </div>
                    )}
                    {callNumber ? (
                      <a className="dd-walkin-call" href={`tel:${callNumber}`}>
                        <i className="bi bi-telephone me-1" />{t('doctorDetails.call', { number: callNumber })}
                      </a>
                    ) : (
                      <div className="dd-no-slots">{t('doctorDetails.contactToVisit')}</div>
                    )}
                  </div>
                ) : leaveInfo ? (
                  <div className="dd-no-slots">
                    <i className="bi bi-calendar-x me-1" />{t('doctorDetails.onLeave')}{leaveInfo.leave_reason ? ` — ${leaveInfo.leave_reason}` : ''}
                  </div>
                ) : (
                  <div className={availLoading ? 'dd-slots-loading' : ''}>
                    {am.length > 0 && (
                      <div className="dd-slot-section">
                        <div className="dd-slot-period"><i className="bi bi-sunrise me-1" />{t('doctorDetails.morning')}</div>
                        <div className="dd-slots-grid">
                          {am.map(s => {
                            const state = slotState(s);
                            const sub   = slotSubtext(s);
                            const info  = slotAvail[s];
                            const pct   = info ? Math.min(100, (info.booked / info.max) * 100) : 0;
                            return (
                              <button
                                key={s}
                                className={`dd-slot ${state === 'too-soon' ? 'full' : state}`}
                                onClick={() => handleSlotClick(s)}
                                disabled={state === 'full' || state === 'too-soon'}
                                title={slotTitle(s, state)}
                              >
                                {state === 'too-soon' && <span className="dd-slot-full-tag">{t('doctorDetails.tooSoon')}</span>}
                                {state === 'full' && <span className="dd-slot-full-tag">{t('doctorDetails.full')}</span>}
                                <span>{slotLabel(s)}</span>
                                {sub && state !== 'full' && state !== 'too-soon' && (
                                  <span className="dd-slot-sub">{sub}</span>
                                )}
                                {(state === 'partial' || state === 'selected' || (state === 'available' && pct > 0)) && (
                                  <div className="dd-slot-bar">
                                    <div className="dd-slot-bar-fill" style={{ width: `${pct}%` }} />
                                  </div>
                                )}
                              </button>
                            );
                          })}
                        </div>
                      </div>
                    )}
                    {pm.length > 0 && (
                      <div className="dd-slot-section">
                        <div className="dd-slot-period"><i className="bi bi-sunset me-1" />{t('doctorDetails.afternoonEvening')}</div>
                        <div className="dd-slots-grid">
                          {pm.map(s => {
                            const state = slotState(s);
                            const sub   = slotSubtext(s);
                            const info  = slotAvail[s];
                            const pct   = info ? Math.min(100, (info.booked / info.max) * 100) : 0;
                            return (
                              <button
                                key={s}
                                className={`dd-slot ${state === 'too-soon' ? 'full' : state}`}
                                onClick={() => handleSlotClick(s)}
                                disabled={state === 'full' || state === 'too-soon'}
                                title={slotTitle(s, state)}
                              >
                                {state === 'too-soon' && <span className="dd-slot-full-tag">{t('doctorDetails.tooSoon')}</span>}
                                {state === 'full' && <span className="dd-slot-full-tag">{t('doctorDetails.full')}</span>}
                                <span>{slotLabel(s)}</span>
                                {sub && state !== 'full' && state !== 'too-soon' && (
                                  <span className="dd-slot-sub">{sub}</span>
                                )}
                                {(state === 'partial' || state === 'selected' || (state === 'available' && pct > 0)) && (
                                  <div className="dd-slot-bar">
                                    <div className="dd-slot-bar-fill" style={{ width: `${pct}%` }} />
                                  </div>
                                )}
                              </button>
                            );
                          })}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* RIGHT — Booking card */}
            <div>
              <div className="dd-booking-card">
                <div className="dd-booking-header">
                  <div className="dd-booking-header-title">
                    {t(walkIn ? 'doctorDetails.visitHospital' : 'doctorDetails.bookAppointment')}
                  </div>
                  <div className="dd-booking-header-sub">
                    {t(walkIn ? 'doctorDetails.walkInSub' : 'doctorDetails.bookSub')}
                  </div>
                </div>

                <div className="dd-booking-body">
                  <div className="dd-summary-row">
                    <span className="dd-summary-label">{t('doctorDetails.doctor')}</span>
                    <span className="dd-summary-value">{providerLabel(doctor.name)}</span>
                  </div>
                  {!walkIn && (
                    <>
                      <div className="dd-summary-row">
                        <span className="dd-summary-label">{t('doctorDetails.date')}</span>
                        <span className="dd-summary-value">
                          {dateLabel ? `${dateLabel.label}, ${dateLabel.num} ${dateLabel.month}` : '—'}
                        </span>
                      </div>
                      <div className="dd-summary-row">
                        <span className="dd-summary-label">{t('doctorDetails.slot')}</span>
                        <span className={`dd-summary-value ${!selectedSlot ? 'empty' : ''}`}>
                          {selectedSlot || t('doctorDetails.notSelected')}
                        </span>
                      </div>
                    </>
                  )}
                  {walkIn && (hospitalInfo?.open_time || hospitalInfo?.close_time) && (
                    <div className="dd-summary-row">
                      <span className="dd-summary-label">{t('doctorDetails.hours')}</span>
                      <span className="dd-summary-value">
                        {hospitalInfo.open_time || '—'} – {hospitalInfo.close_time || '—'}
                      </span>
                    </div>
                  )}

                  <div className="dd-total-row">
                    <span className="dd-total-label">{t('doctorDetails.consultationFee')}</span>
                    <span className="dd-total-amount">₹{doctor.fee}</span>
                  </div>

                  {/* No token to sell without a slot — the payment path needs one,
                      and pretending otherwise would take money for nothing. */}
                  {walkIn ? (
                    callNumber ? (
                      <a className="dd-walkin-call" style={{ marginTop: 0 }} href={`tel:${callNumber}`}>
                        <i className="bi bi-telephone me-1" />{t('doctorDetails.call', { number: callNumber })}
                      </a>
                    ) : (
                      <div className="dd-no-slots">{t('doctorDetails.contactToVisit')}</div>
                    )
                  ) : user ? (
                    <button
                      className="dd-book-btn"
                      onClick={handleBook}
                      disabled={!selectedSlot || !doctor.available || (selectedSlot && slotAvail[selectedSlot]?.full)}
                    >
                      {t(!doctor.available
                        ? 'doctorDetails.doctorUnavailable'
                        : !selectedSlot
                        ? 'doctorDetails.selectSlotFirst'
                        : slotAvail[selectedSlot]?.full
                        ? 'doctorDetails.slotIsFull'
                        : 'doctorDetails.payAndBook')}
                    </button>
                  ) : (
                    <button className="dd-book-btn outline" onClick={() => navigate('/login')}>
                      {t('doctorDetails.loginToBook')}
                    </button>
                  )}

                  <p className="dd-book-note">
                    {walkIn ? (
                      <>{t('doctorDetails.walkInPayNote')}<br />
                      {t('doctorDetails.walkInNoOnline')}</>
                    ) : (
                      <>{t('doctorDetails.feesAtCheckout')}<br />
                      {t('doctorDetails.securedBy')}<br />
                      {t('doctorDetails.refundNote')}</>
                    )}
                  </p>
                </div>
              </div>
            </div>

          </div>

          {/* ── ABOUT THE HOSPITAL ── after booking, so the patient picks a slot first */}
          <div style={{ marginTop: 16 }}><ProviderAboutPanel info={hospitalInfo} /></div>
        </div>

        {/* Phone: fee and the next step always in reach, not below every slot. */}
        {!walkIn && (
          <div className="dd-mbar">
            <div className="dd-mbar-fee">
              <div className="dd-mbar-amt">₹{doctor.fee}</div>
              <div className="dd-mbar-sub">{selectedSlot || t('doctorDetails.consultationFee')}</div>
            </div>
            {!user ? (
              <button className="dd-book-btn" onClick={() => navigate('/login')}>{t('doctorDetails.loginToBook')}</button>
            ) : !doctor.available ? (
              <button className="dd-book-btn" disabled>{t('doctorDetails.doctorUnavailable')}</button>
            ) : selectedSlot ? (
              <button className="dd-book-btn" onClick={handleBook}>{t('doctorDetails.payAndBook')}</button>
            ) : (
              <button className="dd-book-btn"
                      onClick={() => document.getElementById('dd-slots')?.scrollIntoView({ behavior: 'smooth', block: 'start' })}>
                {t('doctorDetails.selectTimeSlot')}
              </button>
            )}
          </div>
        )}

        <style>{`@keyframes ddSpin { to { transform: rotate(360deg); } }`}</style>
      </div>
    </>
  );
}