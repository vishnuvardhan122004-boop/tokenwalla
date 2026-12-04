import { useEffect, useState } from "react";
import API from "../services/api";

/**
 * Profile → "Self check-in at reception" (ROADMAP 59). The Railway switch
 * SELF_CHECKIN decides what shows:
 *   off      → nothing (the default);
 *   optional → this hospital's own switch, saved on tap (off is also the pause);
 *   on       → on for every hospital, no switch.
 * The stored login doesn't carry these fields, so the card reads them from the
 * server. Doctors only (scans and tests are not in v1).
 */
export default function SelfCheckinCard({ hospital, showToast }) {
  const [info, setInfo] = useState(null);   // { mode, enabled } once loaded
  const [busy, setBusy] = useState(false);
  const doctors = !!hospital && (hospital.segments || []).includes("CONSULT");

  useEffect(() => {
    if (!doctors) return undefined;
    let live = true;
    API.get(`/hospitals/${hospital.id}/`)
      .then(({ data }) => { if (live) setInfo({ mode: data?.self_checkin_mode || "off", enabled: !!data?.self_checkin_enabled, pinned: data?.latitude != null && data?.longitude != null }); })
      .catch(() => {});
    return () => { live = false; };
  }, [doctors, hospital?.id]);

  if (!doctors || !info || info.mode === "off") return null;
  const on = info.mode === "on" || info.enabled;
  // Self check-in needs the hospital's map pin: patients must be within 200 m of it.
  // Hprofile's own copy of the hospital is fresher than the one read on load.
  const pinned = hospital.latitude !== undefined ? hospital.latitude != null && hospital.longitude != null : info.pinned;

  const toggle = async () => {
    setBusy(true);
    try {
      const { data } = await API.patch(`/hospitals/${hospital.id}/`, { self_checkin_enabled: !info.enabled });
      setInfo((i) => ({ ...i, enabled: !!data?.self_checkin_enabled }));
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
      {on && !pinned && (
        <div className="alert alert-warning small py-2" role="alert">
          <i className="bi bi-geo-alt me-1" />Patients can't check in yet. Your hospital has no map pin, and check-in only works
          for patients standing within 200 metres of it. Tap "Pin exact location on map" in Hospital Details above, then Save.
        </div>
      )}
      {info.mode === "on" ? (
        <p className="fw-semibold small mb-3"><i className="bi bi-check-circle-fill text-success me-1" />On for your hospital</p>
      ) : (
        <div className="form-check form-switch mb-3">
          <input className="form-check-input" type="checkbox" role="switch" id="hp-self-checkin"
                 checked={info.enabled} disabled={busy} onChange={toggle} />
          <label className="form-check-label fw-semibold" htmlFor="hp-self-checkin">
            {info.enabled ? "On: patients can take a token" : "Off"}
          </label>
        </div>
      )}
      <a className={`btn btn-sm ${on ? "btn-primary" : "btn-outline-secondary"}`}
         href={`/poster/checkin/${hospital.id}`} target="_blank" rel="noopener noreferrer">
        <i className="bi bi-printer me-1" />Print the check-in poster
      </a>
    </div>
  );
}
