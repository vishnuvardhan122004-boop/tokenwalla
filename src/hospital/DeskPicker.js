import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import API from "../services/api";

// "Who handled this patient?" (ROADMAP 71). Opens after a QR scan is accepted
// and when Complete is pressed in the queue; the ₹7 staff incentive goes to the
// person picked. No PIN (Vishnu's call): the admin Payouts page shows every
// booking behind each person's amount and can move a wrong pick before paying.
// The last person picked on this device is pre-selected. null = main desk.

const lastKey = (hid) => `tw_lastpick_${hid}`;
export const lastPick = (hid) => {
  try { const v = localStorage.getItem(lastKey(hid)); return v ? Number(v) : null; } catch { return null; }
};
const saveLastPick = (hid, id) => {
  try { id ? localStorage.setItem(lastKey(hid), String(id)) : localStorage.removeItem(lastKey(hid)); } catch { /* ignore */ }
};

// The hospital's active desk people; [] while loading or when there are none.
// `refresh` re-reads them when it changes (the dashboard passes its tab, so a
// person added on the Payments tab is pickable back on the queue).
export const useDeskStaff = (hospitalId, refresh) => {
  const [staff, setStaff] = useState([]);
  useEffect(() => {
    if (!hospitalId) return undefined;
    let live = true;
    API.get(`/hospitals/${hospitalId}/staff/`)
      .then(({ data }) => { if (live && Array.isArray(data)) setStaff(data.filter((s) => s.active)); })
      .catch(() => {});
    return () => { live = false; };
  }, [hospitalId, refresh]);
  return staff;
};

const DeskPicker = ({ hospitalId, staff, mainName, patient, initial, busy, onPick, onCancel }) => {
  const remembered = lastPick(hospitalId);
  const valid = (id) => id === null || staff.some((s) => s.id === id);
  const start = initial !== undefined && valid(initial) ? initial
    : valid(remembered) ? remembered : null;
  const [sel, setSel] = useState(start);

  const confirm = () => { saveLastPick(hospitalId, sel); onPick(sel); };
  const people = [{ id: null, name: mainName || "Main desk" }, ...staff];

  // A portal: inside the scanner's animated result card a position:fixed
  // modal is placed relative to the card, off screen, not over the page.
  return createPortal(
    <div className="modal d-block" role="dialog" aria-label="Who handled this patient"
         style={{ background: "rgba(0,0,0,.4)", zIndex: 2000 }}>
      <div className="modal-dialog modal-dialog-centered">
        <div className="modal-content">
          <div className="modal-body">
            <h6 className="fw-bold mb-1">Who handled {patient || "this patient"}?</h6>
            <p className="text-muted small mb-2">
              The staff incentive for this booking goes to this person. Online-paid bookings earn it;
              walk-ins and free pass visits don't.
            </p>
            <div className="d-grid gap-2" role="radiogroup">
              {people.map((p) => (
                <button key={p.id ?? "main"} type="button" role="radio" aria-checked={sel === p.id}
                        className={`btn text-start ${sel === p.id ? "btn-primary" : "btn-outline-primary"}`}
                        onClick={() => setSel(p.id)}>
                  {sel === p.id ? "✓ " : ""}{p.name}{p.id === null && mainName ? " (main desk)" : ""}
                </button>
              ))}
            </div>
          </div>
          <div className="modal-footer py-2">
            <button type="button" className="btn btn-outline-secondary btn-sm" onClick={onCancel} disabled={busy}>Cancel</button>
            <button type="button" className="btn btn-success btn-sm" onClick={confirm} disabled={busy}>
              {busy ? "Saving…" : "Confirm"}
            </button>
          </div>
        </div>
      </div>
    </div>,
    document.body,
  );
};

export default DeskPicker;
