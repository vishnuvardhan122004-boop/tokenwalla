import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import API from "../services/api";

// "Who handled this patient?" (ROADMAP 71). Opens after a QR scan is accepted
// and when Complete is pressed in the queue; the ₹7 staff incentive goes to the
// person picked. No PIN (Vishnu's call): the admin Payouts page shows every
// booking behind each person's amount and can move a wrong pick before paying.
// One tap on a name saves it (ROADMAP 71b). The last person picked on this
// device is highlighted "last time". null = main desk.

const lastKey = (hid) => `tw_lastpick_${hid}`;
export const lastPick = (hid) => {
  try { const v = localStorage.getItem(lastKey(hid)); return v ? Number(v) : null; } catch { return null; }
};
const saveLastPick = (hid, id) => {
  try { id ? localStorage.setItem(lastKey(hid), String(id)) : localStorage.removeItem(lastKey(hid)); } catch { /* ignore */ }
};

// The toast after a pick: "Lata +₹7 · ₹35 today" (amount 0: the flag is off).
export const staffTodayMessage = (t) => {
  if (!t) return "Saved.";
  return t.amount > 0 ? `${t.name} +₹${t.per_booking ?? t.amount / t.count} · ₹${t.amount} today` : `Saved: handled by ${t.name}`;
};

// The 10-second "Change" after a pick (ROADMAP 71c). Resolves to
// { ok, msg, tooLate }: a 409 means the nightly ledger has it, so only admin can move it.
export const changeHandledBy = async (bookingId, staffId) => {
  try {
    const { data } = await API.patch(`/bookings/handled-by/${bookingId}/`, { staff_id: staffId });
    return { ok: true, msg: staffTodayMessage(data?.staff_today), today: data?.staff_today || null };
  } catch (err) {
    const tooLate = err?.response?.status === 409;
    return { ok: false, tooLate,
      msg: tooLate ? "Too late to change it here. Ask admin to move it (Payouts)."
        : err?.response?.data?.message || "Could not change it. Try again." };
  }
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

// `namedOnly` (STAFF_NAMED_ONLY, ROADMAP 85b): no "main desk" row; only a
// named person can be picked, and a reward nobody is named for is held.
const DeskPicker = ({ hospitalId, staff, mainName, namedOnly = false, patient, initial, busy, onPick, onCancel }) => {
  const remembered = lastPick(hospitalId);
  const valid = (id) => (id === null ? !namedOnly : staff.some((s) => s.id === id));
  const start = initial !== undefined && valid(initial) ? initial
    : valid(remembered) ? remembered : namedOnly ? undefined : null;
  const pick = (id) => { saveLastPick(hospitalId, id); onPick(id); };
  const people = namedOnly ? staff : [{ id: null, name: mainName || "Main desk" }, ...staff];

  // A portal, so the dashboard's phone tap-size rules (.tw-dash) don't reach it:
  // the buttons carry the 44px minimum themselves.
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
            <div className="d-grid gap-2">
              {people.map((p) => (
                <button key={p.id ?? "main"} type="button" disabled={busy}
                        className={`btn text-start ${start === p.id ? "btn-primary" : "btn-outline-primary"}`} style={{ minHeight: 44 }}
                        onClick={() => pick(p.id)}>
                  {p.name}{p.id === null && mainName ? " (main desk)" : ""}{start === p.id ? " · last time" : ""}
                </button>
              ))}
            </div>
          </div>
          <div className="modal-footer py-2">
            <button type="button" className="btn btn-outline-secondary btn-sm" style={{ minHeight: 44, paddingInline: 14 }}
                    onClick={onCancel} disabled={busy}>Cancel</button>
          </div>
        </div>
      </div>
    </div>,
    document.body,
  );
};

export default DeskPicker;
