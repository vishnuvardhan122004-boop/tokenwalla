import { useEffect, useState } from "react";
import API from "../services/api";

// "Who is at the desk?" (ROADMAP 69). The hospital signs in once; each extra
// front-desk person picks their name and types their 4-digit PIN here, and the
// signed token the server hands back rides along with Complete so the staff
// incentive is credited to them. Nobody picked = the hospital's main payee.
// With no extra staff it shows only the "Add desk staff" link (when onManage is given).
const DeskStaffBar = ({ hospitalId, token, onToken, onManage }) => {
  const key = `tw_desk_${hospitalId}`;
  const [staff, setStaff] = useState([]);
  const [who, setWho] = useState(null);          // { id, name }
  const [open, setOpen] = useState(false);
  const [pickId, setPickId] = useState(null);
  const [pin, setPin] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!hospitalId) return;
    let live = true;
    API.get(`/hospitals/${hospitalId}/staff/`)
      .then(({ data }) => {
        if (!live || !Array.isArray(data)) return;
        const active = data.filter((s) => s.active);
        setStaff(active);
        try {
          const saved = JSON.parse(sessionStorage.getItem(key) || "null");
          if (saved && active.some((s) => s.id === saved.id)) {
            setWho({ id: saved.id, name: saved.name });
            onToken(saved.token);
          }
        } catch { /* storage unavailable: start as main desk */ }
      })
      .catch(() => {});
    return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [hospitalId]);

  // The parent drops the token when the server says it expired.
  useEffect(() => {
    if (token === null && who) {
      setWho(null);
      try { sessionStorage.removeItem(key); } catch { /* ignore */ }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const manage = onManage && (
    <button type="button" className="btn btn-link btn-sm p-0" onClick={onManage}>
      {staff.length ? "Manage staff" : "+ Add desk staff"}
    </button>
  );
  if (staff.length === 0) return manage ? <div className="mb-2 small" data-testid="desk-bar-empty">{manage}</div> : null;

  const close = () => { setOpen(false); setPickId(null); setPin(""); setErr(""); };

  const useMain = () => {
    setWho(null);
    onToken(null);
    try { sessionStorage.removeItem(key); } catch { /* ignore */ }
    close();
  };

  const submitPin = async () => {
    setBusy(true); setErr("");
    try {
      const { data } = await API.post(`/hospitals/${hospitalId}/staff/${pickId}/pin/`, { pin });
      const person = { id: pickId, name: data.name };
      setWho(person);
      onToken(data.token);
      try { sessionStorage.setItem(key, JSON.stringify({ ...person, token: data.token })); } catch { /* ignore */ }
      close();
    } catch (e) {
      setErr(e?.response?.data?.message || "Could not check the PIN.");
      setPin("");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="d-flex align-items-center gap-2 mb-2 small" data-testid="desk-bar">
      <span className="text-muted">At the desk:</span>
      <strong>{who ? who.name : "Main desk"}</strong>
      <button type="button" className="btn btn-outline-secondary btn-sm py-0" onClick={() => setOpen(true)}>
        Change
      </button>
      {manage}

      {open && (
        <div className="modal d-block" role="dialog" aria-label="Who is at the desk" style={{ background: "rgba(0,0,0,.4)" }}>
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content">
              <div className="modal-body">
                <h6 className="fw-bold">Who is at the desk?</h6>
                <p className="text-muted small">Bookings you complete are credited to this person.</p>
                {pickId === null ? (
                  <div className="d-grid gap-2">
                    <button type="button" className="btn btn-outline-primary" onClick={useMain}>Main desk</button>
                    {staff.map((s) => (
                      <button key={s.id} type="button" className="btn btn-outline-primary" onClick={() => setPickId(s.id)}>
                        {s.name}
                      </button>
                    ))}
                  </div>
                ) : (
                  <>
                    <label htmlFor="desk-pin" className="form-label small fw-semibold">
                      PIN for {staff.find((s) => s.id === pickId)?.name}
                    </label>
                    <input id="desk-pin" className={`form-control ${err ? "is-invalid" : ""}`} type="password"
                           inputMode="numeric" autoComplete="off" value={pin}
                           onChange={(e) => setPin(e.target.value.replace(/\D/g, "").slice(0, 4))}
                           onKeyDown={(e) => { if (e.key === "Enter" && pin.length === 4) submitPin(); }} />
                    {err && <div className="invalid-feedback d-block">{err}</div>}
                    <div className="d-flex gap-2 mt-3">
                      <button type="button" className="btn btn-primary" disabled={pin.length !== 4 || busy} onClick={submitPin}>
                        {busy ? "Checking…" : "Start"}
                      </button>
                      <button type="button" className="btn btn-outline-secondary" onClick={() => { setPickId(null); setPin(""); setErr(""); }}>
                        Back
                      </button>
                    </div>
                  </>
                )}
              </div>
              <div className="modal-footer py-1">
                <button type="button" className="btn btn-link btn-sm" onClick={close}>Cancel</button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default DeskStaffBar;
