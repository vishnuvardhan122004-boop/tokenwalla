import { useEffect, useState } from "react";
import API from "../services/api";
import DeskPicker, { changeHandledBy } from "./DeskPicker";

/* ── Rewards waiting for a name (STAFF_NAMED_ONLY, ROADMAP 85b) ──────────────
   With the switch on there is no "main desk": a visit that earns the staff
   reward but has nobody named is held. This card lists them so the desk can
   say who handled each one; a held reward not named within the window (30
   days) is lost. Nothing shows while the switch is off or nothing is held.
─────────────────────────────────────────────────────────────────────────── */
export default function UnnamedRewards({ hospitalId, staff = [], namedOnly, refresh, onManage, onNamed }) {
  const [rows, setRows] = useState([]);
  const [days, setDays] = useState(30);
  const [naming, setNaming] = useState(null);   // the row whose picker is open
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  useEffect(() => {
    if (!namedOnly || !hospitalId) { setRows([]); return undefined; }
    let live = true;
    API.get(`/hospitals/${hospitalId}/staff/unnamed/`)
      .then(({ data }) => {
        if (!live) return;
        setRows(Array.isArray(data?.bookings) ? data.bookings : []);
        if (data?.window_days) setDays(data.window_days);
      })
      .catch(() => {});
    return () => { live = false; };
  }, [hospitalId, namedOnly, refresh]);

  if (!namedOnly || rows.length === 0) return null;

  const name = async (staffId) => {
    setBusy(true);
    const r = await changeHandledBy(naming.id, staffId);
    setBusy(false);
    if (r.ok) {
      setRows((all) => all.filter((x) => x.id !== naming.id));
      // Not the desk's "+₹7 · N today": this visit may be from another day.
      const who = staff.find((s) => s.id === staffId)?.name || "They";
      setMsg(`Saved. ${who} gets the reward for ${naming.patient_name}.`);
      if (onNamed) onNamed();
    } else {
      setMsg(r.msg);
    }
    setNaming(null);
  };

  return (
    <div className="card border-warning mb-3" data-testid="unnamed-rewards">
      <div className="card-body py-2 px-3">
        <div className="fw-bold">
          🎯 {rows.length} reward{rows.length === 1 ? "" : "s"} need{rows.length === 1 ? "s" : ""} a name
        </div>
        <div className="small text-muted mb-2">
          Pick who handled each patient so they get their reward. Not named within {days} days, it is lost.
        </div>
        {msg && <div className="small text-success mb-2" role="status">{msg}</div>}
        {staff.length === 0 ? (
          <button type="button" className="btn btn-warning btn-sm" onClick={onManage}>
            Add your staff to reward them
          </button>
        ) : (
          <ul className="list-unstyled mb-0">
            {rows.map((b) => (
              <li key={b.id} className="d-flex align-items-center gap-2 py-1 border-top">
                <span className="flex-grow-1 small" style={{ minWidth: 0 }}>
                  <b>{b.patient_name}</b> · {b.provider_name} · {b.date} {b.slot}
                </span>
                <button type="button" className="btn btn-outline-primary btn-sm" onClick={() => { setMsg(""); setNaming(b); }}>
                  Name
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
      {naming && (
        <DeskPicker hospitalId={hospitalId} staff={staff} namedOnly patient={naming.patient_name}
                    busy={busy} onPick={name} onCancel={() => setNaming(null)} />
      )}
    </div>
  );
}
