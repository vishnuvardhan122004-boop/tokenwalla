import { useState } from "react";
import API from "../services/api";
import { providerLabel } from "../services/providerLabel";
import { tenDigitMobile } from "../services/phone";

const EMPTY = { name: "", mobile: "", age: "", number: "", consent: true };

/** Front desk: give today's token to a patient standing at the counter. */
export default function WalkInForm({ doctors, onAdded }) {
  const bookable = doctors.filter((d) => d.available !== false);
  const [open, setOpen]         = useState(false);
  const [doctorId, setDoctorId] = useState("");
  const [form, setForm]         = useState(EMPTY);
  const [busy, setBusy]         = useState(false);
  const [error, setError]       = useState("");
  const [issued, setIssued]     = useState(null);

  const doctor = bookable.find((d) => String(d.id) === String(doctorId));

  const submit = async () => {
    setError(""); setBusy(true);
    try {
      const { data } = await API.post("/bookings/walk-in/", {
        doctor_id: doctor.id, name: form.name, mobile: form.mobile,
        whatsapp_consent: form.consent,
        ...(form.age !== "" && { patient_age: Number(form.age) }),
        ...(form.number !== "" && { day_number: Number(form.number) }),
      });
      setIssued(data);
      setForm(EMPTY);
      onAdded();
    } catch (err) {
      setError(err?.response?.data?.message || "Could not add the walk-in. Please try again.");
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

  const ready = doctor && form.name.trim().length >= 2 && form.mobile.length === 10;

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
            Token <strong>{issued.day_number ?? issued.token}</strong> for {issued.patient_name || "the patient"}.
            <div className="mt-1">To follow the queue on their own phone, they sign in at tokenwalla.com with this mobile number (OTP).</div>
          </div>
        )}
        <div className="row g-2">
          <div className="col-md-6">
            <label className="form-label small mb-1" htmlFor="walkin-doctor">Doctor</label>
            <select id="walkin-doctor" className="form-select form-select-sm" value={doctorId}
                    onChange={(e) => setDoctorId(e.target.value)}>
              <option value="">Select…</option>
              {bookable.map((d) => <option key={d.id} value={d.id}>{providerLabel(d.name)}</option>)}
            </select>
          </div>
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
          <div className="col-6 col-md-3">
            <label className="form-label small mb-1" htmlFor="walkin-number">Token number (optional)</label>
            {/* No maxLength: it clips a paste. Sliced in onChange, like age. */}
            <input id="walkin-number" type="tel" inputMode="numeric" className="form-control form-control-sm"
                   value={form.number} aria-describedby="walkin-number-hint"
                   onChange={(e) => setForm((f) => ({ ...f, number: e.target.value.replace(/\D/g, "").slice(0, 3) }))} />
            <div id="walkin-number-hint" className="form-text">Leave blank for the next number.</div>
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
        <button type="submit" className="btn btn-success btn-sm mt-2" disabled={!ready || busy}>
          {busy ? "Adding…" : "Give token"}
        </button>
      </form>
    </div>
  );
}
