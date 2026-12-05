import { useState } from "react";
import API from "../services/api";
import { INSURANCE } from "../services/insurance";

/**
 * "Insurance you accept" (ROADMAP 109): tick boxes from the fixed list, one
 * "Other" box, one Save. Used on the hospital's Profile and in the admin's
 * hospital list. Saves through the same PATCH /hospitals/<id>/ as the rest of
 * the profile; the server's refusal words are shown as they come.
 * `bare` drops the Save button's own wrapper so the admin modal can lay it out.
 */
export default function InsuranceForm({ hospital, onSaved, onCancel }) {
  const [picked, setPicked] = useState(
    // A code this list no longer has (a private insurer saved before 2026-12-05) is not shown or sent: the server refuses unknown codes.
    Array.isArray(hospital.insurance_schemes) ? hospital.insurance_schemes.filter((c) => INSURANCE.some((i) => i.code === c)) : []);
  const [other,  setOther]  = useState(hospital.insurance_other || "");
  const [busy,   setBusy]   = useState(false);
  const [error,  setError]  = useState("");

  const toggle = (code) => {
    setPicked((p) => (p.includes(code) ? p.filter((c) => c !== code) : [...p, code]));
    setError("");
  };

  const save = async () => {
    setBusy(true);
    setError("");
    try {
      const { data } = await API.patch(`/hospitals/${hospital.id}/`, {
        insurance_schemes: picked,
        insurance_other: other.trim(),
      });
      onSaved?.(data);
    } catch (err) {
      setError(err?.response?.data?.message || "Could not save. Try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))", gap: "4px 16px" }}>
        {INSURANCE.map((i) => (
          <div className="form-check" key={i.code} style={{ minHeight: 32 }}>
            <input className="form-check-input" type="checkbox" id={`ins-${hospital.id}-${i.code}`}
                   checked={picked.includes(i.code)} onChange={() => toggle(i.code)} disabled={busy} />
            <label className="form-check-label" htmlFor={`ins-${hospital.id}-${i.code}`}>{i.label}</label>
          </div>
        ))}
      </div>
      <label className="form-label small fw-semibold mt-3 mb-1" htmlFor={`ins-other-${hospital.id}`}>Other insurance you accept (e.g. Star Health, HDFC Ergo)</label>
      <input id={`ins-other-${hospital.id}`} className="form-control" maxLength={200} value={other}
             placeholder="Private insurers or any other scheme" disabled={busy}
             onChange={(e) => { setOther(e.target.value); setError(""); }} />
      {error && <div className="small mt-2" role="alert" style={{ color: "#A32D2D" }}>{error}</div>}
      <div className="d-flex gap-2 mt-3">
        {onCancel && <button type="button" className="btn btn-outline-secondary flex-fill" onClick={onCancel} disabled={busy}>Cancel</button>}
        <button type="button" className="btn btn-primary flex-fill" onClick={save} disabled={busy}>
          {busy ? "Saving…" : "Save insurance"}
        </button>
      </div>
    </div>
  );
}
