import { useState } from "react";
import API from "../services/api";

/**
 * Profile → "Self check-in at reception" (ROADMAP 59). One switch, saved on
 * tap, and the poster to print. Off by default; off is also the pause.
 * Doctors only (scans and tests are not in v1).
 */
export default function SelfCheckinCard({ hospital, onSaved, showToast }) {
  const [busy, setBusy] = useState(false);
  if (!hospital || !(hospital.segments || []).includes("CONSULT")) return null;
  const on = !!hospital.self_checkin_enabled;

  const toggle = async () => {
    setBusy(true);
    try {
      const { data } = await API.patch(`/hospitals/${hospital.id}/`, { self_checkin_enabled: !on });
      onSaved?.({ ...hospital, self_checkin_enabled: !!data?.self_checkin_enabled });
      showToast?.(data?.self_checkin_enabled ? "Self check-in is on." : "Self check-in is off.");
    } catch {
      showToast?.("Could not save. Try again.", "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card shadow-sm border-0 p-4 mb-4">
      <h6 className="fw-bold mb-1"><i className="bi bi-qr-code-scan me-2" />Self check-in at reception</h6>
      <p className="text-muted small mb-3">
        Patients scan a poster, pick a doctor and get today's token on their phone. It shows in your queue
        as "Self check-in". Your staff don't need to do anything.
      </p>
      <div className="form-check form-switch mb-3">
        <input className="form-check-input" type="checkbox" role="switch" id="hp-self-checkin"
               checked={on} disabled={busy} onChange={toggle} />
        <label className="form-check-label fw-semibold" htmlFor="hp-self-checkin">
          {on ? "On: patients can take a token" : "Off"}
        </label>
      </div>
      <a className={`btn btn-sm ${on ? "btn-primary" : "btn-outline-secondary"}`}
         href={`/poster/checkin/${hospital.id}`} target="_blank" rel="noopener noreferrer">
        <i className="bi bi-printer me-1" />Print the check-in poster
      </a>
    </div>
  );
}
