import { useCallback, useEffect, useState } from "react";
import API from "../services/api";
import { tenDigitMobile } from "../services/phone";

const EMPTY = { id: null, name: "", upi: "", phone: "", pin: "", start_time: "", end_time: "", active: true };
const hhmm = (t) => (t ? t.slice(0, 5) : "");
// The same rule the server applies: 10 digits, an Indian mobile starts 6-9.
export const phoneProblem = (p) =>
  !p ? "Enter the 10-digit mobile number."
  : p.length < 10 ? `${10 - p.length} more digit${p.length === 9 ? "" : "s"} needed.`
  : /^[6-9]/.test(p) ? "" : "A mobile number starts with 6, 7, 8 or 9.";

// Other front-desk people who earn the staff incentive (ROADMAP 69/71): a night
// shift, a part-timer. The payee above is the "main desk". At the desk, whoever
// scans or completes a booking picks their name (no PIN); the 4-digit PIN only
// opens "My earnings". Hours are for the hospital's reference.
const StaffManager = ({ hospitalId, onChanged }) => {
  const [rows, setRows] = useState([]);
  const [form, setForm] = useState(null);       // null = closed
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const [shownPin, setShownPin] = useState(null);  // { name, pin }: shown once, right after a save
  const [note, setNote] = useState("");
  const base = `/hospitals/${hospitalId}/staff/`;

  const load = useCallback(() => {
    if (!hospitalId) return;
    API.get(base).then(({ data }) => setRows(Array.isArray(data) ? data : [])).catch(() => {});
  }, [hospitalId, base]);
  useEffect(load, [load]);

  const edit = (r) => setForm({
    ...EMPTY, id: r.id, name: r.name, upi: r.upi, phone: r.phone,
    start_time: hhmm(r.start_time), end_time: hhmm(r.end_time), active: r.active,
  });

  const remove = async (r) => {
    if (!window.confirm(`Delete ${r.name}? They can no longer be picked at the desk. ` +
                        "Money they already earned is still paid to them.")) return;
    try {
      const { data } = await API.delete(`${base}${r.id}/`);
      setNote(data?.kept_for_payouts
        ? `${r.name} is deleted. What they earned stays on record and is still paid to them.`
        : `${r.name} is deleted.`);
      if (form?.id === r.id) setForm(null);
      load(); if (onChanged) onChanged();
    } catch (e) {
      setNote(e?.response?.data?.message || `Could not delete ${r.name}.`);
    }
  };

  const save = async () => {
    const bad = phoneProblem(form.phone);
    if (bad) { setErrors({ phone: bad }); return; }
    setSaving(true); setErrors({});
    const body = {
      name: form.name, upi: form.upi, phone: form.phone, active: form.active,
      start_time: form.start_time || null, end_time: form.end_time || null,
    };
    if (form.pin) body.pin = form.pin;
    try {
      if (form.id) await API.patch(`${base}${form.id}/`, body);
      else await API.post(base, body);
      // The server keeps only a hash, so this is the one time the PIN can be shown.
      setShownPin(form.pin ? { name: form.name, pin: form.pin } : null);
      setForm(null); load(); if (onChanged) onChanged();
    } catch (e) {
      const d = e?.response?.data || {};
      setErrors(Object.fromEntries(Object.entries(d).map(([k, v]) => [k, [].concat(v).join(" ")])));
    } finally {
      setSaving(false);
    }
  };

  const set = (k) => (e) => {
    const v = k === "phone" ? tenDigitMobile(e.target.value) : e.target.value;
    setForm((f) => ({ ...f, [k]: v }));
    if (k === "phone") setErrors((er) => ({ ...er, phone: v.length === 10 ? phoneProblem(v) : "" }));
  };
  const field = (id, label, key, props = {}) => (
    <div className="col-12 col-md-4">
      <label htmlFor={id} className="form-label fw-semibold small mb-1">{label}</label>
      <input id={id} className={`form-control ${errors[key] ? "is-invalid" : ""}`} value={form[key]}
             onChange={set(key)} {...props} />
      {errors[key] && <div className="invalid-feedback">{errors[key]}</div>}
    </div>
  );

  return (
    // Its own card: `hp-staff` was never defined, and admin Hospital Staff has no Payments styles.
    <div className="bg-white border rounded-4 p-3 mb-4" id="staff-manager" data-testid="staff-manager">
      <h6 className="fw-bold mb-1">👥 Staff</h6>
      <p className="text-muted small mb-2">
        Add a night shift or another person. When a patient's QR is scanned or a visit is completed,
        the desk picks who handled it, and the ₹7 goes to that person. "Main desk" is the payee above.
        Each person's 4-digit PIN opens their own "My earnings".
      </p>

      {shownPin && (
        <div className="alert alert-success py-2 small d-flex align-items-center gap-2" role="status">
          <span className="flex-grow-1">
            Saved. <strong>{shownPin.name}</strong>'s PIN is <strong className="fs-6">{shownPin.pin}</strong>.
            Tell them now: it is stored scrambled and can't be shown again. Forgotten? Use Reset PIN.
          </span>
          <button type="button" className="btn-close" aria-label="Hide PIN" onClick={() => setShownPin(null)} />
        </div>
      )}

      {note && <div className="alert alert-info py-2 small" role="status">{note}</div>}

      {rows.length > 0 && (
        <div className="table-responsive">
        <table className="table table-sm small mb-2">
          <thead><tr><th>Name</th><th>Mobile</th><th>UPI</th><th>Hours</th><th /></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td>{r.name}{r.active ? "" : " (inactive)"}</td>
                <td>{r.phone || <span className="text-danger">add a number</span>}</td>
                <td>{r.upi || <span className="text-danger">no UPI yet</span>}</td>
                <td>{r.start_time && r.end_time ? `${hhmm(r.start_time)}–${hhmm(r.end_time)}` : "—"}</td>
                <td className="text-end text-nowrap">
                  <button type="button" className="btn btn-outline-secondary btn-sm py-0" onClick={() => edit(r)}>Edit</button>{" "}
                  <button type="button" className="btn btn-outline-secondary btn-sm py-0" onClick={() => edit(r)}>Reset PIN</button>{" "}
                  <button type="button" className="btn btn-outline-danger btn-sm py-0" onClick={() => remove(r)}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        </div>
      )}

      {form ? (
        <div className="row g-2 align-items-start">
          {field("hstaff-name", "Name", "name", { maxLength: 100 })}
          {field("hstaff-upi", "UPI ID", "upi", { placeholder: "name@bank" })}
          {field("hstaff-phone", "WhatsApp number", "phone", { type: "tel", inputMode: "numeric", autoComplete: "tel-national",
                   placeholder: "98765 43210", required: true })}
          {field("hstaff-pin", form.id ? "New PIN (leave blank to keep)" : "4-digit PIN", "pin",
                 { type: "password", inputMode: "numeric", maxLength: 4, autoComplete: "off" })}
          {field("hstaff-start", "Shift starts", "start_time", { type: "time" })}
          {field("hstaff-end", "Shift ends", "end_time", { type: "time" })}
          {form.id && (
            <div className="col-12">
              <div className="form-check">
                <input id="hstaff-active" type="checkbox" className="form-check-input" checked={form.active}
                       onChange={(e) => setForm((f) => ({ ...f, active: e.target.checked }))} />
                <label htmlFor="hstaff-active" className="form-check-label small">
                  Active (an inactive person cannot be picked at the desk, but is still paid for bookings already handled)
                </label>
              </div>
            </div>
          )}
          {errors.message && <div className="text-danger small">{errors.message}</div>}
          <div className="col-12 d-flex gap-2">
            <button type="button" className="btn btn-primary" onClick={save}
                    disabled={saving || Boolean(phoneProblem(form.phone))}>
              {saving ? "Saving…" : form.id ? "Save changes" : "Add person"}
            </button>
            <button type="button" className="btn btn-outline-secondary" onClick={() => setForm(null)}>Cancel</button>
          </div>
        </div>
      ) : (
        <button type="button" className="btn btn-outline-primary btn-sm" onClick={() => setForm({ ...EMPTY })}>
          + Add a person
        </button>
      )}
    </div>
  );
};

export default StaffManager;
