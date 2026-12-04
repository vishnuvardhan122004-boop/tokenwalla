import { useState } from "react";
import API from "../services/api";
import { providerLabel } from "../services/providerLabel";
import { tenDigitMobile } from "../services/phone";

const slotMinutes = (s) => {
  const m = /^(\d{1,2}):(\d{2}) ([AP]M)$/.exec(s || "");
  return m ? (Number(m[1]) % 12 + (m[3] === "PM" ? 12 : 0)) * 60 + Number(m[2]) : null;
};

// The slot a patient at the counter most likely belongs to: the latest one
// that has already started, else the day's first.
export function currentSlot(slots, now = new Date()) {
  const timed = (slots || []).filter((s) => slotMinutes(s) !== null)
    .sort((a, b) => slotMinutes(a) - slotMinutes(b));
  const nowMin = now.getHours() * 60 + now.getMinutes();
  const started = timed.filter((s) => slotMinutes(s) <= nowMin);
  return started[started.length - 1] || timed[0] || "";
}

const EMPTY = { name: "", mobile: "", age: "", consent: true };

/** Front desk: give today's token to a patient standing at the counter. */
export default function WalkInForm({ doctors, onAdded }) {
  const bookable = doctors.filter((d) => d.available !== false);
  const [open, setOpen]         = useState(false);
  const [doctorId, setDoctorId] = useState("");
  const [slot, setSlot]         = useState("");
  const [form, setForm]         = useState(EMPTY);
  const [busy, setBusy]         = useState(false);
  const [error, setError]       = useState("");
  const [full, setFull]         = useState("");     // the 409 message; offers "Add anyway"
  const [issued, setIssued]     = useState(null);

  const doctor = bookable.find((d) => String(d.id) === String(doctorId));

  const pickDoctor = (id) => {
    setDoctorId(id);
    const d = bookable.find((x) => String(x.id) === String(id));
    setSlot(currentSlot(d?.slots));
    setFull("");
  };

  const submit = async (override = false) => {
    setError(""); setFull(""); setBusy(true);
    try {
      const { data } = await API.post("/bookings/walk-in/", {
        doctor_id: doctor.id, slot, name: form.name, mobile: form.mobile,
        whatsapp_consent: form.consent, override_full: override,
        ...(form.age !== "" && { patient_age: Number(form.age) }),
      });
      setIssued(data);
      setForm(EMPTY);
      onAdded();
    } catch (err) {
      const res = err?.response?.data;
      if (err?.response?.status === 409 && res?.code === "slot_full") setFull(res.message);
      else setError(res?.message || "Could not add the walk-in. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  if (bookable.length === 0) return null;

  if (!open) {
    return (
      <button className="btn btn-success btn-sm mb-3" onClick={() => setOpen(true)}>
        <i className="bi bi-person-plus me-1" />Add walk-in
      </button>
    );
  }

  const ready = doctor && form.name.trim().length >= 2 && form.mobile.length === 10
    && (slot || !doctor.slots?.length);

  return (
    <div className="card border-0 shadow-sm mb-3">
      <div className="card-header bg-success text-white fw-bold d-flex justify-content-between align-items-center">
        <span><i className="bi bi-person-plus me-2" />Walk-in token (today)</span>
        <button className="btn-close btn-close-white" aria-label="Close"
                onClick={() => { setOpen(false); setIssued(null); }} />
      </div>
      <form className="card-body" onSubmit={(e) => { e.preventDefault(); submit(); }}>
        {issued && (
          <div className="alert alert-success py-2 small" role="status">
            Token <strong>{issued.day_number ?? issued.token}</strong> for {issued.patient_name || "the patient"}, {issued.slot}.
          </div>
        )}
        <div className="row g-2">
          <div className="col-md-4">
            <label className="form-label small mb-1" htmlFor="walkin-doctor">Doctor</label>
            <select id="walkin-doctor" className="form-select form-select-sm" value={doctorId}
                    onChange={(e) => pickDoctor(e.target.value)}>
              <option value="">Select…</option>
              {bookable.map((d) => <option key={d.id} value={d.id}>{providerLabel(d.name)}</option>)}
            </select>
          </div>
          {doctor?.slots?.length > 0 && (
            <div className="col-md-2">
              <label className="form-label small mb-1" htmlFor="walkin-slot">Slot</label>
              <select id="walkin-slot" className="form-select form-select-sm" value={slot}
                      onChange={(e) => { setSlot(e.target.value); setFull(""); }}>
                {doctor.slots.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
          )}
          <div className="col-md-3">
            <label className="form-label small mb-1" htmlFor="walkin-name">Patient name</label>
            <input id="walkin-name" className="form-control form-control-sm" value={form.name}
                   onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} />
          </div>
          <div className="col-md-3">
            <label className="form-label small mb-1" htmlFor="walkin-mobile">Mobile</label>
            {/* No maxLength: it clips a paste before tenDigitMobile sees it. */}
            <input id="walkin-mobile" type="tel" inputMode="numeric" className="form-control form-control-sm"
                   value={form.mobile} placeholder="10 digits"
                   onChange={(e) => setForm((f) => ({ ...f, mobile: tenDigitMobile(e.target.value) }))} />
          </div>
        </div>
        <div className="row g-2 mt-0">
          <div className="col-6 col-md-3">
            <label className="form-label small mb-1" htmlFor="walkin-age">Age (optional)</label>
            <input id="walkin-age" type="tel" inputMode="numeric" className="form-control form-control-sm"
                   value={form.age} onChange={(e) => setForm((f) => ({ ...f, age: e.target.value.replace(/\D/g, "").slice(0, 3) }))} />
          </div>
        </div>
        <div className="form-check mt-2">
          <input id="walkin-consent" type="checkbox" className="form-check-input" checked={form.consent}
                 onChange={(e) => setForm((f) => ({ ...f, consent: e.target.checked }))} />
          <label className="form-check-label small" htmlFor="walkin-consent">
            Patient agreed to get their token and queue updates on WhatsApp
          </label>
        </div>
        {error && <div className="alert alert-danger py-2 small mt-2 mb-0">{error}</div>}
        {full && (
          <div className="alert alert-warning py-2 small mt-2 mb-0 d-flex justify-content-between align-items-center">
            <span>{full}</span>
            <button type="button" className="btn btn-warning btn-sm" disabled={busy} onClick={() => submit(true)}>
              Add anyway
            </button>
          </div>
        )}
        <button type="submit" className="btn btn-success btn-sm mt-2" disabled={!ready || busy}>
          {busy ? "Adding…" : "Give token"}
        </button>
      </form>
    </div>
  );
}
