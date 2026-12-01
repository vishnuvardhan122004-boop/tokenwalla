import { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router';
import API from '../services/api';
import { useVisiblePolling } from '../services/useVisiblePolling';
import verifyPayment from '../services/verifyPayment';
import { tenDigitMobile } from '../services/phone';
import { stripLength } from '../services/bookingWindow';
import loadRazorpay, { CHECKOUT_CONFIG } from '../services/razorpay';
import ShopShell, { rupees } from './ShopShell';

const ymd = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const STEPS = ['Doctor', 'Customer', 'Pay'];
const WA_CHOICES = [['shop', 'Shop only'], ['customer', 'Customer'], ['both', 'Both']];
const WA_SUMMARY = { shop: 'Shop', customer: 'Customer', both: 'Shop and customer' };

export default function ShopBook() {
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [me, setMe] = useState(null);
  const [doctors, setDoctors] = useState([]);
  const [q, setQ] = useState('');
  const [city, setCity] = useState(null);       // null until the shop's city loads
  const [doctor, setDoctor] = useState(null);
  const [date, setDate] = useState('');
  const [avail, setAvail] = useState({});
  const [slot, setSlot] = useState('');
  const [name, setName] = useState('');
  const [mobile, setMobile] = useState('');
  const [consent, setConsent] = useState(false);
  const [waTo, setWaTo] = useState('shop');      // Shop only needs no consent from the customer
  const [order, setOrder] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const payInFlight = useRef(false);

  useEffect(() => {
    API.get('/shops/me/').then(({ data }) => { setMe(data); setCity(c => c ?? data.city); }).catch(() => setCity(''));
    API.get('/doctors/').then(({ data }) => setDoctors(Array.isArray(data) ? data : data?.results || [])).catch(() => setError('Could not load doctors.'));
  }, []);

  useEffect(() => {
    if (!doctor || !date) return;
    setSlot('');
    API.get(`/doctors/${doctor.id}/slot-availability/?date=${date}`).then(({ data }) => setAvail(data)).catch(() => setAvail({}));
  }, [doctor, date]);

  // A slot that closes while the page is open greys out within a minute,
  // and a pick that closed is dropped (ROADMAP 98).
  useVisiblePolling(() => {
    API.get(`/doctors/${doctor.id}/slot-availability/?date=${date}`).then(({ data }) => setAvail(data)).catch(() => {});
  }, 60000, !!(doctor && date));
  useEffect(() => {
    if (avail[slot]?.full || avail[slot]?.on_leave) setSlot('');
  }, [avail, slot]);

  const cities = useMemo(() => [...new Set(doctors.map(d => d.city).filter(Boolean))].sort(), [doctors]);
  const shown = doctors.filter(d => d.available && (d.slots || []).length > 0
    && (!city || (d.city || '').toLowerCase() === city.toLowerCase())
    && `${d.name} ${d.specialization} ${d.hospital_name}`.toLowerCase().includes(q.trim().toLowerCase()));

  // Only the days this doctor sees patients, inside their booking window.
  const days = useMemo(() => {
    if (!doctor) return [];
    return Array.from({ length: stripLength(doctor) }, (_, i) => {
      const d = new Date(); d.setDate(d.getDate() + i);
      return { full: ymd(d), dow: d.toLocaleDateString('en-US', { weekday: 'short' }), num: d.getDate(),
        month: d.toLocaleDateString('en-US', { month: 'short' }) };
    }).filter(d => !(doctor.days || []).length || doctor.days.includes(d.dow));
  }, [doctor]);

  // Land on the doctor's first bookable day.
  useEffect(() => { if (doctor) setDate(days[0]?.full || ''); }, [doctor, days]);

  // Re-tapping the chosen doctor must not blank availability (no refetch follows).
  const pickDoctor = d => { if (d.id === doctor?.id) return; setDoctor(d); setSlot(''); setAvail({}); };

  const toStep3 = async () => {
    setError('');
    if (name.trim().length < 2) { setError("Enter the customer's name."); return; }
    if (!/^[6-9]\d{9}$/.test(mobile)) { setError('Enter a valid 10-digit mobile number.'); return; }
    setBusy(true);
    try {
      const { data } = await API.post('/payment/create-order/', {
        doctorId: doctor.id, date, slot,
        patient_name: name.trim(), patient_mobile: mobile, whatsapp_to: waTo,
        whatsapp_consent: waTo !== 'shop' && consent,
      });
      setOrder(data); setStep(3);
    } catch (err) { setError(err?.response?.data?.message || 'Could not start the payment.'); } finally { setBusy(false); }
  };

  const pay = async () => {
    if (payInFlight.current) return;
    payInFlight.current = true; setBusy(true); setError('');
    const end = () => { payInFlight.current = false; setBusy(false); };
    if (!(await loadRazorpay())) { setError('Razorpay could not load. Check the internet.'); end(); return; }
    const verify = async () => {
      try {
        const { data } = await verifyPayment({
          order_id: order.order_id, booking: { doctorId: doctor.id, date, slot },
        });
        if (data.success) navigate(`/shop/slip/${data.booking.id}`);
        else { setError(data.message || 'Verification failed. Contact support.'); end(); }
      } catch (err) { setError(err?.response?.data?.message || 'Verification error. Contact support.'); end(); }
    };
    const rzp = new window.Razorpay({
      key: order.key, amount: Math.round(Number(order.amount) * 100), currency: order.currency || 'INR',
      order_id: order.order_id, name: 'TokenWalla', description: `Token — ${doctor.name}`,
      prefill: { name: me?.owner_name || '', contact: '' }, theme: { color: '#185FA5' },
      config: CHECKOUT_CONFIG, handler: verify, modal: { ondismiss: end },
    });
    rzp.on('payment.failed', r => { setError(r?.error?.description || 'Payment was not completed.'); end(); });
    rzp.open();
  };

  const b = order?.breakdown;
  const saving = Number(b?.shop_saving || 0);
  const full = (saving > 0 && order?.customer_breakdown) || b;

  return (
    <ShopShell>
      <ol className="list-unstyled d-flex gap-2 mb-3" aria-label="Steps">
        {STEPS.map((s, i) => (
          <li key={s} className={`flex-fill text-center small py-2 rounded ${step === i + 1 ? 'bg-primary text-white fw-bold' : 'bg-white border'}`}
            aria-current={step === i + 1 ? 'step' : undefined}>{i + 1} {s}</li>
        ))}
      </ol>
      {error && <div className="alert alert-danger py-2" role="alert">{error}</div>}

      {step === 1 && (
        <>
          <div className="d-flex gap-2 mb-2">
            <input className="form-control" type="search" placeholder="Search doctor, speciality or hospital" aria-label="Search doctors"
              value={q} onChange={e => setQ(e.target.value)} />
            <select className="form-select w-auto" aria-label="City" value={city ?? ''} onChange={e => setCity(e.target.value)}>
              <option value="">All cities</option>
              {cities.map(c => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          {!doctor && shown.length === 0 && <p className="text-muted">No doctors found.</p>}
          {(doctor ? [doctor] : shown).map(d => (
            <button type="button" key={d.id} onClick={() => pickDoctor(d)}
              className={`card shadow-sm mb-2 w-100 text-start ${doctor ? 'border-primary' : ''}`}>
              <div className="card-body py-2">
                <div className="fw-bold">{d.name}</div>
                <div className="small text-muted">{d.specialization} · {d.hospital_name}</div>
              </div>
            </button>
          ))}
          {doctor && (
            <>
              <button type="button" className="btn btn-link btn-sm p-0 mb-2" onClick={() => { setDoctor(null); setDate(''); }}>Change doctor</button>
              <div className="d-flex gap-2 overflow-auto pb-2 mb-2" role="group" aria-label="Date">
                {days.map(d => (
                  <button type="button" key={d.full} onClick={() => setDate(d.full)}
                    className={`btn btn-sm flex-shrink-0 ${date === d.full ? 'btn-primary' : 'btn-outline-primary'}`}>
                    {d.dow} {d.num} {d.month}
                  </button>
                ))}
              </div>
              <div className="d-flex flex-wrap gap-2 mb-3" role="group" aria-label="Slot">
                {doctor.slots.map(s => {
                  const a = avail[s] || {};
                  const full = !!a.full || !!a.on_leave;
                  // A passed slot is Closed, not Full (same words as the patient page).
                  const label = a.on_leave ? 'On leave' : (a.too_soon || a.too_far) ? 'Closed' : 'Full';
                  return (
                    <button type="button" key={s} disabled={full} onClick={() => setSlot(s)}
                      className={`btn btn-sm ${slot === s ? 'btn-primary' : 'btn-outline-secondary'}`}>
                      {s}{full ? ` · ${label}` : ''}
                    </button>
                  );
                })}
              </div>
              <button type="button" className="btn btn-primary w-100" disabled={!slot} onClick={() => setStep(2)}>Continue</button>
            </>
          )}
        </>
      )}

      {step === 2 && (
        <>
          <label htmlFor="sb-name" className="form-label mb-1">Customer name</label>
          <input id="sb-name" className="form-control mb-3" value={name} onChange={e => setName(e.target.value)} />
          <label htmlFor="sb-mobile" className="form-label mb-1">Customer mobile</label>
          <input id="sb-mobile" className="form-control mb-3" type="tel" inputMode="numeric" value={mobile}
            onChange={e => setMobile(tenDigitMobile(e.target.value))} />
          <fieldset className="mb-3">
            <legend className="form-label fs-6 mb-1">Send WhatsApp updates to</legend>
            {WA_CHOICES.map(([v, text]) => (
              <div className="form-check" key={v}>
                <input id={`sb-wa-${v}`} className="form-check-input" type="radio" name="wa_to" checked={waTo === v} onChange={() => setWaTo(v)} />
                <label htmlFor={`sb-wa-${v}`} className="form-check-label">
                  {text}{v === 'shop' && me ? ` (your number ••••${String(me.whatsapp_mobile || '').slice(-4)})` : ''}
                </label>
              </div>
            ))}
          </fieldset>
          {waTo !== 'shop' && (
            <div className="form-check mb-3">
              <input id="sb-consent" className="form-check-input" type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} />
              <label htmlFor="sb-consent" className="form-check-label">Customer agreed to get WhatsApp updates on this number</label>
              {!consent && <div className="small text-muted">Ask the customer first.</div>}
            </div>
          )}
          <div className="d-flex gap-2">
            <button type="button" className="btn btn-outline-secondary" onClick={() => setStep(1)}>Back</button>
            <button type="button" className="btn btn-primary flex-fill" disabled={busy || (waTo !== 'shop' && !consent)} onClick={toStep3}>Continue</button>
          </div>
        </>
      )}

      {step === 3 && b && (
        <>
          <div className="card shadow-sm mb-3"><div className="card-body">
            <div className="fw-bold">{doctor.name}</div>
            <div className="small text-muted mb-2">{doctor.hospital_name} · {date} · {slot}</div>
            <div className="small text-muted mb-2">For {name.trim()} · {mobile}</div>
            <table className="table table-sm mb-0"><tbody>
              {b.collection_mode === 'FULL'
                ? <tr><td>Consultation fee</td><td className="text-end">{rupees(Number(b.doctor_fee))}</td></tr>
                : <tr><td>Consultation fee</td><td className="text-end text-muted">{rupees(b.offline_doctor_fee)} — pay at clinic</td></tr>}
              {/* With the discount on: the normal bill first, then the shop's
                  discount, so the shop sees what to charge and what it pays. */}
              <tr><td>Platform fee</td><td className="text-end">{rupees(full.platform_fee)}</td></tr>
              <tr><td>Gateway fee</td><td className="text-end">{rupees(full.gateway_fee)}</td></tr>
              <tr><td>GST</td><td className="text-end">{rupees(full.gst_amount)}</td></tr>
              {saving > 0 && <>
                <tr className="fw-semibold"><td>Customer price</td><td className="text-end">{rupees(full.final_amount)}</td></tr>
                <tr className="text-success"><td>{`${me?.shop_type === 'medical' ? 'Medical store' : 'Stationery'} discount`}</td><td className="text-end">−{rupees(saving)}</td></tr>
              </>}
              <tr className="fw-bold"><td>{saving > 0 ? 'You pay' : 'Total'}</td><td className="text-end">{rupees(b.final_amount)}</td></tr>
            </tbody></table>
          </div></div>
          <div className="small text-muted mb-2">WhatsApp updates: {WA_SUMMARY[waTo]}</div>
          {saving > 0 && <div className="alert alert-success py-2">You save {rupees(saving)}<div className="small">Charge the customer {rupees(full.final_amount)}</div></div>}
          <div className="d-flex gap-2">
            <button type="button" className="btn btn-outline-secondary" onClick={() => setStep(2)} disabled={busy}>Back</button>
            <button type="button" className="btn btn-primary flex-fill" onClick={pay} disabled={busy}>Pay {rupees(order.amount)}</button>
          </div>
        </>
      )}
    </ShopShell>
  );
}
