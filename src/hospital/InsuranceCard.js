import InsuranceForm from "./InsuranceForm";

/** Profile → "Insurance you accept" (ROADMAP 109). */
export default function InsuranceCard({ hospital, onSaved, showToast }) {
  // Insurance is for doctors' hospitals; a scan or blood centre has no consultation to cover.
  if (!hospital || !(hospital.segments || []).includes("CONSULT")) return null;
  return (
    <div className="card shadow-sm border-0 p-4 mb-4">
      <h6 className="fw-bold mb-1"><i className="bi bi-shield-check me-2" />Insurance you accept</h6>
      <p className="text-muted small mb-3">
        Patients see this on your doctors' pages and can search for it. Tick only what you really accept.
      </p>
      {/* key: start again from the saved values after the hospital record reloads */}
      <InsuranceForm
        key={`${hospital.id}-${(hospital.insurance_schemes || []).join()}-${hospital.insurance_other || ""}`}
        hospital={hospital}
        onSaved={(data) => { onSaved?.(data); showToast?.("Insurance saved."); }}
      />
    </div>
  );
}
