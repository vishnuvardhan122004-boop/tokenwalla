import { useState } from "react";
import { providerLabel } from "../services/providerLabel";
import { doctorPath } from "../services/doctorPath";
import { tenDigitMobile } from "../services/phone";

/**
 * The WhatsApp link a desk sends to a caller (ROADMAP 104). Opens WhatsApp on
 * the desk's own phone with the message filled in, so TokenWalla sends nothing
 * and it costs nothing. The caller then books online like anyone else.
 * Frontend only.
 */
export function bookingLinkUrl({ mobile, doctor, hospitalName, origin = "https://www.tokenwalla.com" }) {
  const text = `Book ${providerLabel(doctor.name)}${hospitalName ? ` at ${hospitalName}` : ""} on TokenWalla and skip the queue: ${origin}${doctorPath(doctor)}`;
  return `https://wa.me/91${mobile}?text=${encodeURIComponent(text)}`;
}

export default function SendBookingLink({ doctors, hospitalName }) {
  const bookable = (doctors || []).filter((d) => d.available !== false);
  const [open, setOpen] = useState(false);
  const [mobile, setMobile] = useState("");
  const [doctorId, setDoctorId] = useState("");

  if (bookable.length === 0) return null;
  if (!open) {
    return (
      <button type="button" className="btn btn-outline-success btn-sm mb-3 me-2" onClick={() => setOpen(true)}>
        <i className="bi bi-whatsapp me-1" />Send booking link
      </button>
    );
  }

  const doctor = bookable.find((d) => String(d.id) === String(doctorId));
  const ready = !!doctor && mobile.length === 10;
  const send = (e) => {
    e.preventDefault();
    if (!ready) return;
    window.open(bookingLinkUrl({ mobile, doctor, hospitalName }), "_blank", "noopener");
  };

  return (
    <form className="card border-0 shadow-sm mb-3 w-100" onSubmit={send}>
      <div className="card-body">
        <div className="d-flex justify-content-between align-items-start mb-1">
          <h6 className="fw-bold mb-0"><i className="bi bi-whatsapp me-2" />Send booking link</h6>
          <button type="button" className="btn-close" aria-label="Close" onClick={() => setOpen(false)} />
        </div>
        <p className="text-muted small mb-2">
          For someone on the phone. WhatsApp opens on this phone with the link ready to send.
        </p>
        <div className="row g-2">
          <div className="col-12 col-md-5">
            <label className="form-label small mb-1" htmlFor="sbl-mobile">Caller's mobile</label>
            {/* No maxLength: it clips a paste before tenDigitMobile sees it. */}
            <input id="sbl-mobile" type="tel" inputMode="numeric" className="form-control form-control-sm"
                   value={mobile} placeholder="10 digits" onChange={(e) => setMobile(tenDigitMobile(e.target.value))} />
          </div>
          <div className="col-12 col-md-5">
            <label className="form-label small mb-1" htmlFor="sbl-doctor">Doctor</label>
            <select id="sbl-doctor" className="form-select form-select-sm" value={doctorId} onChange={(e) => setDoctorId(e.target.value)}>
              <option value="">Select…</option>
              {bookable.map((d) => <option key={d.id} value={d.id}>{providerLabel(d.name)}</option>)}
            </select>
          </div>
          <div className="col-12 col-md-2 d-flex align-items-end">
            <button type="submit" className="btn btn-success btn-sm w-100" disabled={!ready}>Open WhatsApp</button>
          </div>
        </div>
      </div>
    </form>
  );
}
