import { useEffect, useState } from "react";
import API from "../services/api";

const inr = (v) => `₹${Number(v || 0).toFixed(2)}`;
const PERIODS = [["today", "Today"], ["week", "7 days"], ["month", "This month"], ["all", "All"]];

// "My earnings" sign-in (ROADMAP 69, reworded for 71). Who gets the ₹7 is now
// picked per booking in DeskPicker, with no PIN; the PIN here only opens a
// person's own earnings, so nobody sees a colleague's figures.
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
  const [earn, setEarn] = useState(null);        // null = closed, {} = loading, else the figures
  const [period, setPeriod] = useState("today"); // which chip the earnings popup shows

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

  // While My earnings is open, re-read it every 30 s: another desk may finish
  // a patient, and the note promises it shows at once. A failed re-read keeps
  // the last figures; closing stops it.
  const showing = Boolean(earn && earn.periods);
  useEffect(() => {
    if (!showing) return undefined;
    const id = setInterval(() => {
      API.post(`/hospitals/${hospitalId}/staff/me/`, { token })
        .then(({ data }) => setEarn((cur) => (cur ? data : cur)))
        .catch(() => {});
    }, 30000);
    return () => clearInterval(id);
  }, [showing, hospitalId, token]);

  const manage = onManage && (
    <button type="button" className="btn btn-link btn-sm p-0" onClick={onManage}>
      {staff.length ? "Manage staff" : "+ Add staff"}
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

  const openEarnings = async () => {
    setEarn({});
    try {
      const { data } = await API.post(`/hospitals/${hospitalId}/staff/me/`, { token });
      setEarn(data);
    } catch (e) {
      setEarn({ error: e?.response?.data?.message || "Could not load your earnings." });
    }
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
      <span className="text-muted">My earnings:</span>
      <strong>{who ? who.name : "not signed in"}</strong>
      <button type="button" className="btn btn-outline-secondary btn-sm py-0" onClick={() => setOpen(true)}>
        {who ? "Change" : "Sign in with PIN"}
      </button>
      {who && token && (
        <button type="button" className="btn btn-outline-success btn-sm py-0" onClick={openEarnings}>
          My earnings
        </button>
      )}
      {manage}

      {earn && (
        <div className="modal d-block" role="dialog" aria-label="My earnings" style={{ background: "rgba(0,0,0,.4)" }}>
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content">
              <div className="modal-body">
                <h6 className="fw-bold">{earn.name || who?.name}: my earnings</h6>
                {earn.error ? <div className="text-danger small">{earn.error}</div>
                : earn.month_amount === undefined ? <div className="text-muted small">Loading…</div>
                : (<>
                  {!earn.enabled && <p className="text-muted small">The staff incentive is switched off right now.</p>}
                  {earn.periods ? (<>
                    <div className="btn-group btn-group-sm mb-2" role="group" aria-label="Earnings period">
                      {PERIODS.map(([k, label]) => (
                        <button key={k} type="button" aria-pressed={period === k}
                                className={`btn ${period === k ? "btn-primary" : "btn-outline-primary"}`}
                                onClick={() => setPeriod(k)}>{label}</button>
                      ))}
                    </div>
                    <div className="row g-2 small mb-2" data-testid="my-earnings">
                      <div className="col-4" data-testid="my-earnings-period"><div className="text-muted">{PERIODS.find(([k]) => k === period)[1]}</div><strong>{inr(earn.periods[period].amount)}</strong><div>{earn.periods[period].count} booking{earn.periods[period].count === 1 ? "" : "s"}</div></div>
                      <div className="col-4"><div className="text-muted">Waiting to be paid</div><strong>{inr(earn.unpaid_amount)}</strong></div>
                      <div className="col-4"><div className="text-muted">Paid so far</div><strong>{inr(earn.paid_total)}</strong></div>
                    </div>
                    <p className="small text-muted mb-2" data-testid="my-earnings-note">Updates as soon as a patient is done. Paid goes up when TokenWalla sends the money.</p>
                  </>) : (<>
                  {earn.today_count !== undefined && (
                    <p className="small mb-2" data-testid="my-earnings-today">
                      <strong>Today: {earn.today_count} booking{earn.today_count === 1 ? "" : "s"}</strong>
                      {Number(earn.today_amount) > 0 && <> · {inr(earn.today_amount)}</>}
                      <span className="text-muted"> (live; This month and the totals below update overnight)</span>
                    </p>
                  )}
                  <div className="row g-2 small mb-2" data-testid="my-earnings">
                    <div className="col-4"><div className="text-muted">This month</div><strong>{inr(earn.month_amount)}</strong><div>{earn.month_count} booking{earn.month_count === 1 ? "" : "s"}</div></div>
                    <div className="col-4"><div className="text-muted">Waiting to be paid</div><strong>{inr(earn.unpaid_amount)}</strong></div>
                    <div className="col-4"><div className="text-muted">Paid so far</div><strong>{inr(earn.paid_total)}</strong></div>
                  </div>
                  </>)}
                  {!earn.upi_set && <p className="text-danger small mb-2">No UPI saved for you yet: ask the hospital to add it so we can pay you.</p>}
                  {earn.daily.length > 0 && (
                    <table className="table table-sm small mb-2">
                      <thead><tr><th>Day</th><th className="text-end">Bookings</th><th className="text-end">Earned</th></tr></thead>
                      <tbody>{earn.daily.map((d) => (
                        <tr key={d.date}><td>{d.date}</td><td className="text-end">{d.count}</td><td className="text-end">{inr(d.amount)}</td></tr>
                      ))}</tbody>
                    </table>
                  )}
                  {earn.payments.length > 0 && (
                    <div className="small text-muted">
                      Last paid {inr(earn.payments[0].amount)} on {String(earn.payments[0].paid_at).slice(0, 10)} (UTR {earn.payments[0].utr})
                    </div>
                  )}
                </>)}
              </div>
              <div className="modal-footer py-1">
                <button type="button" className="btn btn-link btn-sm" onClick={() => setEarn(null)}>Close</button>
              </div>
            </div>
          </div>
        </div>
      )}

      {open && (
        <div className="modal d-block" role="dialog" aria-label="Sign in to see your earnings" style={{ background: "rgba(0,0,0,.4)" }}>
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content">
              <div className="modal-body">
                <h6 className="fw-bold">Whose earnings?</h6>
                <p className="text-muted small">Pick your name and enter your PIN to see what you have earned.</p>
                {pickId === null ? (
                  <div className="d-grid gap-2">
                    {who && <button type="button" className="btn btn-outline-secondary" onClick={useMain}>Sign out</button>}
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
