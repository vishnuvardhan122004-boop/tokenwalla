import { useEffect, useRef, useState } from "react";
import API from "../services/api";

// Edit every ticked test at once. Nothing changes unless its box is ticked, and
// a price change is shown per test before it is saved. The client works out each
// test's final values (a +10% differs per test) and sends one row per test; the
// server re-validates every row like a normal save and saves all or none.
// The payment mode is not offered here on purpose: it decides whether we hold a
// centre's money, so it stays a one-test-at-a-time decision.

const PREVIEW_ROWS = 5;
const NAME_CHIPS = 6;

const noun = (n, unit) => (n === 1 ? unit.one : unit.many.toLowerCase());

// The server takes at most this many per request (importer.MAX_ROWS), so a
// bigger selection goes up in turns. Each batch is all-or-nothing on its own;
// the whole run is not. If a later batch fails, the error carries how many
// were already saved (`doneCount`) so the screen can say so.
export const BATCH = 300;
export async function postInBatches(url, key, items) {
  const total = {};
  for (let i = 0; i < items.length; i += BATCH) {
    try {
      const { data } = await API.post(url, { [key]: items.slice(i, i + BATCH) });
      Object.entries(data).forEach(([k, v]) => { total[k] = (total[k] || 0) + v; });
    } catch (err) {
      err.doneCount = i;
      throw err;
    }
  }
  return total;
}

export function bulkEditSummary({ updated }, unit) {
  return `Updated ${updated} ${noun(updated, unit)}.`;
}

export function bulkDeleteSummary({ deleted, hidden }, unit) {
  const parts = [];
  if (deleted > 0) parts.push(`Deleted ${deleted} ${noun(deleted, unit)}.`);
  if (hidden > 0) {
    parts.push(
      `${hidden} ${noun(hidden, unit)} ${hidden === 1 ? "has" : "have"} booking history, so ` +
      `${hidden === 1 ? "it was" : "they were"} set to Hidden instead of deleted. ` +
      `Patients can still see ${hidden === 1 ? "it" : "them"} but cannot book.`
    );
  }
  return parts.join(" ");
}

export default function ScanBulkEdit({ scans, unit, schedule, onDone, onClose }) {
  const rootRef = useRef(null);
  const [on, setOn] = useState({ price: false, available: false, days: false, slots: false, prep: false });
  const [priceMode, setPriceMode] = useState("set");     // set | change
  const [priceSet, setPriceSet] = useState("");
  const [changeDir, setChangeDir] = useState("up");      // up | down
  const [changeUnit, setChangeUnit] = useState("percent"); // percent | amount
  const [changeBy, setChangeBy] = useState("");
  const [available, setAvailable] = useState(true);
  const [days, setDays] = useState([]);
  const [slots, setSlots] = useState([]);
  const [prep, setPrep] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  // The panel opens above a long list while the Edit button is in the bar at the
  // bottom: bring it into view. (jsdom has no scrollIntoView.)
  useEffect(() => {
    rootRef.current?.scrollIntoView?.({ block: "start", behavior: "smooth" });
  }, []);

  const tick = (key) => setOn((o) => ({ ...o, [key]: !o[key] }));
  const n = scans.length;

  // ── price ──────────────────────────────────────────────────────────────────
  const sign = changeDir === "down" ? -1 : 1;
  const amount = Number(changeBy);
  const newPrice = (sc) => (priceMode === "set"
    ? Number(priceSet)
    : Math.round(changeUnit === "percent" ? sc.price * (1 + (sign * amount) / 100) : sc.price + sign * amount));

  let priceReady = false;
  let priceProblem = "";
  if (priceMode === "set") {
    if (priceSet.trim() !== "") {
      priceReady = Number.isInteger(Number(priceSet)) && Number(priceSet) >= 0;
      if (!priceReady) priceProblem = "Enter a whole number of rupees, 0 or more.";
    }
  } else if (changeBy.trim() !== "") {
    priceReady = Number.isFinite(amount) && amount > 0;
    if (!priceReady) priceProblem = "Enter an amount above 0.";
  }
  const priceRows = priceReady ? scans.map((sc) => ({ sc, to: newPrice(sc) })) : [];
  const below = priceRows.find((r) => r.to < 0);
  if (below) {
    priceReady = false;
    priceProblem = `That would take "${below.sc.name}" below ₹0. Lower it by less.`;
  }

  // ── days and slots ─────────────────────────────────────────────────────────
  const rank = (s) => schedule.all.indexOf(s);
  const toggleSlot = (s) => setSlots((cur) =>
    (cur.includes(s) ? cur.filter((x) => x !== s) : [...cur, s]).sort((a, b) => rank(a) - rank(b)));
  const toggleDay = (d) => setDays((cur) =>
    schedule.days.filter((x) => (x === d ? !cur.includes(d) : cur.includes(x))));

  const anyTicked = Object.values(on).some(Boolean);
  const canSave = anyTicked && (!on.price || priceReady) && !saving;

  const submit = async (e) => {
    e.preventDefault();
    if (!canSave) return;
    setSaving(true);
    setError("");
    const rows = scans.map((sc) => ({
      id: sc.id,
      ...(on.price && { price: newPrice(sc) }),
      ...(on.available && { available }),
      ...(on.days && { days }),
      ...(on.slots && { slots }),
      ...(on.prep && { prep_instructions: prep.trim() }),
    }));
    try {
      onDone(await postInBatches("/scans/bulk-update/", "rows", rows));
    } catch (err) {
      const d = err?.response?.data;
      const lines = Array.isArray(d?.errors)
        ? d.errors.map((p) => `${p.name}: ${Object.values(p.errors || {}).flat().join(" ")}`)
        : [];
      const msg = [d?.message || "Could not save the changes.", ...lines].join(" ");
      if (err.doneCount) {
        // Part of it is saved, so a retry would apply a % change twice to those:
        // close the panel (the parent reloads the list) and say how far it got.
        onDone({ updated: err.doneCount },
          `${msg} Only the first ${err.doneCount} of ${rows.length} were updated.`);
        return;
      }
      setError(msg);
    } finally {
      setSaving(false);
    }
  };

  // A plain function, not a <Section/>: a component defined here would be a new
  // type every render and remount (and unfocus) the inputs inside it.
  const section = (key, title, body) => (
    <div className={`border rounded p-2 mb-2 ${on[key] ? "border-primary" : ""}`}>
      <div className="form-check">
        <input id={`bk-${key}`} type="checkbox" className="form-check-input"
          checked={on[key]} onChange={() => tick(key)} />
        <label htmlFor={`bk-${key}`} className="form-check-label fw-semibold">{title}</label>
      </div>
      {on[key] && <div className="mt-2 ps-4">{body}</div>}
    </div>
  );

  return (
    <form ref={rootRef} className="card p-3 mb-3 shadow-sm" style={{ scrollMarginTop: 72 }} onSubmit={submit}>
      <div className="d-flex justify-content-between align-items-start gap-2 mb-2">
        <div>
          <h6 className="fw-bold mb-0">Edit {n} {noun(n, unit)}</h6>
          <small className="text-muted">Tick what you want to change. Everything else stays as it is.</small>
        </div>
        <button type="button" className="btn-close" aria-label="Close" onClick={onClose} />
      </div>
      <div className="d-flex flex-wrap gap-1 mb-3">
        {scans.slice(0, NAME_CHIPS).map((sc) => (
          <span key={sc.id} className="badge text-bg-light border fw-normal">{sc.name}</span>
        ))}
        {n > NAME_CHIPS && <span className="badge text-bg-light border fw-normal">+{n - NAME_CHIPS} more</span>}
      </div>

      {section("price", "Price", (
        <>
          <div className="d-flex flex-wrap gap-3 mb-2">
            <div className="form-check">
              <input id="bk-price-set" type="radio" name="bk-price-mode" className="form-check-input"
                checked={priceMode === "set"} onChange={() => setPriceMode("set")} />
              <label htmlFor="bk-price-set" className="form-check-label">Set the same price</label>
            </div>
            <div className="form-check">
              <input id="bk-price-change" type="radio" name="bk-price-mode" className="form-check-input"
                checked={priceMode === "change"} onChange={() => setPriceMode("change")} />
              <label htmlFor="bk-price-change" className="form-check-label">Raise or lower</label>
            </div>
          </div>
          {priceMode === "set" ? (
            <div className="input-group" style={{ maxWidth: 200 }}>
              <span className="input-group-text">₹</span>
              <input type="number" min="0" step="1" inputMode="numeric" className="form-control"
                aria-label="New price" value={priceSet} onChange={(e) => setPriceSet(e.target.value)} />
            </div>
          ) : (
            <div className="d-flex flex-wrap gap-2 align-items-center">
              <select className="form-select w-auto" aria-label="Raise or lower"
                value={changeDir} onChange={(e) => setChangeDir(e.target.value)}>
                <option value="up">Raise by</option>
                <option value="down">Lower by</option>
              </select>
              <input type="number" min="0" step="any" inputMode="decimal" className="form-control"
                style={{ width: 110 }} aria-label="Amount" value={changeBy}
                onChange={(e) => setChangeBy(e.target.value)} />
              <select className="form-select w-auto" aria-label="Percent or rupees"
                value={changeUnit} onChange={(e) => setChangeUnit(e.target.value)}>
                <option value="percent">%</option>
                <option value="amount">₹</option>
              </select>
            </div>
          )}
          {priceProblem && <div className="text-danger small mt-1" role="alert">{priceProblem}</div>}
          {priceRows.length > 0 && !below && (
            <ul className="list-unstyled small mt-2 mb-0" aria-label="New prices">
              {priceRows.slice(0, PREVIEW_ROWS).map(({ sc, to }) => (
                <li key={sc.id} className="d-flex justify-content-between gap-3">
                  <span>{sc.name}</span>
                  <span className="text-nowrap">₹{sc.price} → <strong>₹{to}</strong></span>
                </li>
              ))}
              {priceRows.length > PREVIEW_ROWS && (
                <li className="text-muted">and {priceRows.length - PREVIEW_ROWS} more</li>
              )}
            </ul>
          )}
        </>
      ))}

      {section("available", "Listed or hidden", (
        <>
        <div className="btn-group" role="group" aria-label="Listed or hidden">
          <button type="button" aria-pressed={available}
            className={`btn btn-sm ${available ? "btn-success" : "btn-outline-secondary"}`}
            onClick={() => setAvailable(true)}>Listed</button>
          <button type="button" aria-pressed={!available}
            className={`btn btn-sm ${!available ? "btn-secondary" : "btn-outline-secondary"}`}
            onClick={() => setAvailable(false)}>Hidden</button>
        </div>
        <small className="text-muted d-block mt-1">
          A hidden {unit.one} stays visible to patients but cannot be booked.
        </small>
        </>
      ))}

      {section("days", "Days", (
        <>
          <small className="text-muted d-block mb-1">
            Replaces each {unit.one}&rsquo;s days ({days.length} of {schedule.days.length} selected)
          </small>
          <div className="tw-daypick">
            {schedule.days.map((d) => (
              <button key={d} type="button" aria-pressed={days.includes(d)}
                className={`btn btn-sm ${days.includes(d) ? "btn-primary" : "btn-outline-secondary"}`}
                onClick={() => toggleDay(d)}>{d}</button>
            ))}
          </div>
          <button type="button" className="btn btn-sm btn-outline-primary mt-2"
            onClick={() => setDays([...schedule.days])}>All days</button>
        </>
      ))}

      {section("slots", "Time slots", (
        <>
          <small className="text-muted d-block mb-2">
            Replaces each {unit.one}&rsquo;s times ({slots.length} of {schedule.all.length} selected)
          </small>
          <div className="d-flex flex-wrap gap-2 mb-3">
            {schedule.presets.map((p) => (
              <button key={p.label} type="button" className="btn btn-sm btn-outline-secondary"
                onClick={() => setSlots(p.slots)}>{p.label}</button>
            ))}
          </div>
          {slots.length === 0 && (
            <div className="alert alert-info py-2 px-3 small mb-3">
              <strong>Walk-in mode.</strong> With no slots selected, patients see these {noun(2, unit)} but
              there is no online token booking.
            </div>
          )}
          {schedule.sections.map((s) => (
            <div className="mb-3" key={s.label}>
              <small className="text-muted fw-semibold d-block mb-1">
                <i className={`bi ${s.icon} me-1`} />{s.label}
              </small>
              <div className="tw-slotgrid">
                {s.slots.map((slot) => (
                  <button key={slot} type="button" aria-pressed={slots.includes(slot)}
                    className={`btn btn-sm ${slots.includes(slot) ? "btn-primary" : "btn-outline-secondary"}`}
                    onClick={() => toggleSlot(slot)}>{slot}</button>
                ))}
              </div>
            </div>
          ))}
          <div className="d-flex gap-2">
            <button type="button" className="btn btn-sm btn-outline-primary"
              onClick={() => setSlots([...schedule.all])}>Select All</button>
            <button type="button" className="btn btn-sm btn-outline-danger"
              onClick={() => setSlots([])}>Clear All</button>
          </div>
        </>
      ))}

      {section("prep", "Before you come", (
        <>
          <textarea rows={2} className="form-control" aria-label="Before you come"
            placeholder={unit.egPrep} value={prep} onChange={(e) => setPrep(e.target.value)} />
          <small className="text-muted">Leave it empty to clear the note on every selected {unit.one}.</small>
        </>
      ))}

      {error && <div className="alert alert-danger py-2 px-3 small mt-2 mb-0" role="alert">{error}</div>}

      <div className="d-flex gap-2 mt-3">
        <button type="submit" className="btn btn-primary" disabled={!canSave}>
          {saving ? "Saving…" : `Update ${n} ${noun(n, unit)}`}
        </button>
        <button type="button" className="btn btn-outline-secondary" onClick={onClose}>Cancel</button>
      </div>
    </form>
  );
}
