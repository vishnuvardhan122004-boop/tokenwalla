import { useEffect, useState } from 'react';
import API from '../services/api';

export const localToday = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};

// Front desk / admin move a waiting patient to another day or slot. Free.
export default function StaffRescheduleModal({ booking, onClose, onDone }) {
  const [slots, setSlots] = useState([]);
  const [days, setDays]   = useState([]);
  const [date, setDate]   = useState('');
  const [slot, setSlot]   = useState('');
  const [busy, setBusy]   = useState(false);
  const [error, setError] = useState('');

  const providerUrl = booking.scan ? `/scans/${booking.scan}/` : `/doctors/${booking.doctor}/`;
  useEffect(() => {
    API.get(providerUrl)
      .then(({ data }) => { setSlots(data.slots || []); setDays(data.days || []); })
      .catch(() => setError('Could not load the time slots.'));
  }, [providerUrl]);


  const save = async () => {
    setBusy(true); setError('');
    try {
      await API.patch(`/bookings/staff-reschedule/${booking.id}/`, { date, slot });
      onDone(`Moved to ${date}, ${slot}.`);
    } catch (err) {
      setError(err?.response?.data?.message || 'Could not move this booking. Please try again.');
      setBusy(false);
    }
  };

  return (
    <div className="modal d-block" style={{ background: 'rgba(0,0,0,.45)' }} role="dialog"
         onClick={e => { if (e.target === e.currentTarget && !busy) onClose(); }}>
      <div className="modal-dialog modal-dialog-centered">
        <div className="modal-content p-3">
          <h6 className="mb-1">Reschedule {booking.patient_name || booking.token}</h6>
          <div className="small text-muted mb-3">{booking.provider_name || booking.doctor_name} · now {booking.date}, {booking.slot}. No charge to the patient.</div>
          <label htmlFor="sr-date" className="form-label small mb-1">New date</label>
          <input id="sr-date" type="date" className="form-control mb-2" min={localToday()} value={date}
                 onChange={e => { setDate(e.target.value); setError(''); }} disabled={busy} />
          {days.length > 0 && days.length < 7 && (
            <div className="small text-muted mb-2">Open: {days.join(', ')}</div>
          )}
          <label htmlFor="sr-slot" className="form-label small mb-1">New time slot</label>
          <select id="sr-slot" className="form-select mb-2" value={slot}
                  onChange={e => { setSlot(e.target.value); setError(''); }} disabled={busy}>
            <option value="">Choose a slot</option>
            {slots.map(s => <option key={s} value={s}>{s}</option>)}
          </select>
          {error && <div className="text-danger small mb-2">{error}</div>}
          <div className="d-flex gap-2 justify-content-end">
            <button className="btn btn-outline-secondary btn-sm" onClick={onClose} disabled={busy}>Cancel</button>
            <button className="btn btn-primary btn-sm" onClick={save} disabled={busy || !date || !slot}>
              {busy ? 'Moving…' : 'Reschedule'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
