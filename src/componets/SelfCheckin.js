import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router';
import { useTranslation } from 'react-i18next';
import API from '../services/api';
import SEO from './SEO';
import useOtpCooldown from './useOtpCooldown';
import { providerLabel } from '../services/providerLabel';
import { tenDigitMobile } from '../services/phone';

/**
 * /checkin/:id — the page the reception poster's QR opens (ROADMAP 59).
 *
 * Pick today's doctor and a time, prove the mobile with an OTP (a signed-in
 * patient skips that), and get a free token for today. A new number is asked
 * for a name only when the server says it has no account. The token page
 * opens straight after; staff do nothing.
 */
// The phone's place, asked when the patient taps Get my token: the server only
// issues a token within 200 m of the hospital's map pin (ROADMAP 104).
const whereAmI = () => new Promise((resolve, reject) => {
  if (!navigator.geolocation) { reject(new Error('no location')); return; }
  navigator.geolocation.getCurrentPosition(
    (p) => resolve({ lat: p.coords.latitude, lng: p.coords.longitude }),
    reject,
    { enableHighAccuracy: true, timeout: 15000, maximumAge: 60000 },
  );
});

const signedInPatient = () => {
  try {
    const u = JSON.parse(localStorage.getItem('user') || 'null');
    return !!(u && u.role === 'patient' && localStorage.getItem('access'));
  } catch { return false; }
};

export default function SelfCheckin() {
  const { id } = useParams();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [info, setInfo] = useState(undefined);        // undefined = loading, null = not found
  const [doctorId, setDoctorId] = useState(null);
  const [slot, setSlot] = useState('');
  const [mobile, setMobile] = useState('');
  const [otp, setOtp] = useState('');
  const [otpToken, setOtpToken] = useState('');
  const [sent, setSent] = useState(false);
  const [needName, setNeedName] = useState(false);
  const [name, setName] = useState('');
  const [consent, setConsent] = useState(false);
  const [age, setAge] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [left, startCooldown] = useOtpCooldown();
  const me = signedInPatient();

  useEffect(() => {
    let live = true;
    API.get(`/bookings/self-checkin/${id}/`)
      .then(({ data }) => { if (live) setInfo(data); })
      .catch(() => { if (live) setInfo(null); });
    return () => { live = false; };
  }, [id]);

  const doctor = info?.doctors?.find(d => d.id === doctorId);

  const openToken = (b) => navigate('/booking-token', { state: {
    token: b.token, dayNumber: b.day_number, doctorName: providerLabel(b.doctor_name || doctor?.name || ''),
    hospital: b.hospital_name || info?.hospital?.name, date: b.date, slot: b.slot,
    userName: b.patient_name, queue_access: b.queue_access,
    offlineDoctorFee: Number(doctor?.fee) || 0, instructions: b.instructions || '',
  } });

  const fail = (err) => setError(err?.response?.data?.message || t('checkin.error'));

  const sendOtp = async () => {
    setError('');
    setBusy(true);
    try {
      const { data } = await API.post('/auth/otp/request/', { mobile });
      setSent(true);
      startCooldown(data?.retry_after);
    } catch (err) {
      startCooldown(err?.response?.data?.retry_after);
      fail(err);
    } finally { setBusy(false); }
  };

  const takeToken = async (proof) => {
    setError('');
    setBusy(true);
    try {
      let spot;
      try { spot = await whereAmI(); } catch { setError(t('checkin.atHospital')); return; }
      const body = { doctor_id: doctorId, slot, whatsapp_consent: consent, ...spot };
      if (age.trim() !== '') body.patient_age = Number(age);
      if (!me) Object.assign(body, { mobile, otp_token: proof, name });
      const { data } = await API.post('/bookings/self-checkin/', body);
      if (data.access) {
        localStorage.setItem('access', data.access);
        localStorage.setItem('refresh', data.refresh);
        localStorage.setItem('user', JSON.stringify(data.user));
      }
      openToken(data.booking);
    } catch (err) {
      const r = err?.response;
      if (r?.status === 409 && r.data?.code === 'already') openToken(r.data.booking);
      else if (r?.status === 400 && r.data?.code === 'name_required') { setNeedName(true); setError(''); }
      else fail(err);
    } finally { setBusy(false); }
  };

  const verifyAndTake = async () => {
    setError('');
    setBusy(true);
    let proof = otpToken;
    try {
      if (!proof) {
        const { data } = await API.post('/auth/otp/verify/', { mobile, otp });
        proof = data.otp_token;
        setOtpToken(proof);
      }
    } catch (err) { setBusy(false); fail(err); return; }
    await takeToken(proof);
  };

  if (info === undefined) return <div className="text-center py-5"><div className="spinner-border" role="status" /></div>;
  if (info === null) return <div className="container py-5 text-center"><SEO title={t('checkin.title')} noIndex /><p>{t('checkin.notFound')}</p></div>;

  return (
    <div className="container py-4" style={{ maxWidth: 520 }}>
      <SEO title={t('checkin.title')} noIndex />
      <h1 className="h3 fw-bold mb-1">{t('checkin.title')}</h1>
      <p className="text-muted mb-3">{info.hospital.name}{info.hospital.city ? `, ${info.hospital.city}` : ''}</p>

      {!info.enabled && <div className="alert alert-warning">{t('checkin.off')}</div>}
      {info.enabled && info.doctors.length === 0 && <div className="alert alert-warning">{t('checkin.noDoctors')}</div>}

      {info.enabled && info.doctors.length > 0 && (
        <>
          <h2 className="h6 fw-bold">{t('checkin.pickDoctor')}</h2>
          <div className="d-grid gap-2 mb-3">
            {info.doctors.map(d => (
              <button key={d.id} type="button" aria-pressed={d.id === doctorId}
                      className={`btn text-start ${d.id === doctorId ? 'btn-primary' : 'btn-outline-primary'}`}
                      onClick={() => { setDoctorId(d.id); setSlot(d.slots.length === 1 ? d.slots[0] : ''); }}>
                <span className="fw-bold">{providerLabel(d.name)}</span>
                {d.specialization && <span className="d-block small">{d.specialization}</span>}
              </button>
            ))}
          </div>

          {doctor && (
            <>
              <h2 className="h6 fw-bold">{t('checkin.pickTime')}</h2>
              {doctor.slots.length === 0
                ? <p className="text-danger">{t('checkin.full')}</p>
                : <div className="d-flex flex-wrap gap-2 mb-3">
                    {doctor.slots.map(s => (
                      <button key={s} type="button" aria-pressed={s === slot}
                              className={`btn btn-sm ${s === slot ? 'btn-primary' : 'btn-outline-secondary'}`}
                              onClick={() => setSlot(s)}>{s}</button>
                    ))}
                  </div>}
            </>
          )}

          {doctor && slot && (
            <div className="card card-body mb-3">
              <label className="form-label" htmlFor="ci-age">{t('checkin.age')}</label>
              <input id="ci-age" className="form-control mb-3" type="tel" inputMode="numeric" style={{ maxWidth: 120 }}
                     value={age} onChange={e => setAge(e.target.value.replace(/\D/g, '').slice(0, 3))} />
              <div className="form-check mb-3">
                <input className="form-check-input" type="checkbox" id="ci-wa" checked={consent}
                       onChange={e => setConsent(e.target.checked)} />
                <label className="form-check-label" htmlFor="ci-wa">{t('checkin.whatsapp')}</label>
              </div>

              {me ? (
                <button type="button" className="btn btn-success" disabled={busy} onClick={() => takeToken('')}>
                  {t('checkin.getToken')}
                </button>
              ) : (
                <>
                  <label className="form-label" htmlFor="ci-mobile">{t('checkin.mobile')}</label>
                  <div className="d-flex gap-2 mb-2">
                    <input id="ci-mobile" className="form-control" type="tel" inputMode="numeric"
                           value={mobile} onChange={e => { setMobile(tenDigitMobile(e.target.value)); setOtpToken(''); }} />
                    <button type="button" className="btn btn-outline-primary text-nowrap"
                            disabled={busy || mobile.length !== 10 || left > 0} onClick={sendOtp}>
                      {left > 0 ? t('checkin.resendIn', { s: left }) : t('checkin.getOtp')}
                    </button>
                  </div>
                  {sent && (
                    <>
                      <label className="form-label" htmlFor="ci-otp">{t('checkin.otp', { mobile })}</label>
                      <input id="ci-otp" className="form-control mb-2" inputMode="numeric" autoComplete="one-time-code"
                             value={otp} onChange={e => setOtp(e.target.value.replace(/\D/g, '').slice(0, 6))} />
                      {needName && (
                        <>
                          <label className="form-label" htmlFor="ci-name">{t('checkin.name')}</label>
                          <input id="ci-name" className="form-control mb-2" value={name}
                                 onChange={e => setName(e.target.value)} />
                        </>
                      )}
                      <button type="button" className="btn btn-success w-100"
                              disabled={busy || otp.length < 4 || (needName && name.trim().length < 2)}
                              onClick={verifyAndTake}>
                        {t('checkin.getToken')}
                      </button>
                    </>
                  )}
                </>
              )}
            </div>
          )}
        </>
      )}
      {error && <div className="alert alert-danger" role="alert">{error}</div>}
    </div>
  );
}
