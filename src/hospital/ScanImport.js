import { useRef, useState } from "react";
import API from "../services/api";

// Import a price list from a CSV: read it on the server (nothing saved), show
// every row, let the centre untick or fix rows, then add the ticked ones. Slots
// and days are not part of an import, and neither is the collection mode, so a
// new test starts as walk-in / service-fee-only and the centre sets the rest.

const HEADER = ["Name", "Type", "Price", "Duration (min)", "Before you come"];
// Two example rows in the centre's own kind, so a blood lab is never shown (and
// never imports by mistake) an MRI. A blood-only account says "test"; anything
// else says "scan", as in Hdashboard. ASCII only: the file is opened in Excel.
const BLOOD_EXAMPLES = [
  ["Complete Blood Count (CBC)", "Blood Test", "350", "15", "No fasting needed"],
  ["Lipid Profile", "Blood Test", "650", "15", "12 hours fasting. Water is fine."],
];
const SCAN_EXAMPLES = [
  ["MRI Brain", "MRI", "4500", "45", "Remove all metal objects"],
  ["X-Ray Chest", "X-Ray", "400", "10", "Remove jewellery and metal"],
];
const FIELD_LABEL = {
  name: "Name", modality: "Type", price: "Price",
  duration_minutes: "Minutes", prep_instructions: "Before you come",
};

function downloadTemplate(examples) {
  const csv = "\uFEFF" + [HEADER, ...examples].map((r) => r.join(",")).join("\r\n") + "\r\n";
  const url = window.URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = "tokenwalla-tests-template.csv";
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

// The toast after a successful import. Lives here so the wording is tested
// next to the flow that produces the numbers.
export function importSummary({ created, skipped }, unit) {
  const noun = (n) => (n === 1 ? unit.one : unit.many.toLowerCase());
  let msg = `Added ${created} ${noun(created)}.`;
  if (skipped > 0) msg += ` ${skipped} already listed ${skipped === 1 ? "was" : "were"} skipped.`;
  if (created > 0) msg += " They have no time slots yet - open each to add slots so patients can book online.";
  return msg;
}

// A blank box is null, never 0: a missing price must not turn into a free test.
// Anything that is not a number goes up as typed so the server refuses it.
const toNum = (v) => {
  const s = String(v).trim();
  if (s === "") return null;
  const n = Number(s);
  return Number.isFinite(n) ? n : s;
};

const flatten = (errs) => Object.entries(errs || {}).map(([k, v]) => {
  const msg = [].concat(v).join(" ");
  return FIELD_LABEL[k] ? `${FIELD_LABEL[k]}: ${msg}` : msg;
});

export default function ScanImport({ centerId, unit, onDone, onClose }) {
  const [rows, setRows]       = useState(null);   // null until a file has been read
  const [reading, setReading] = useState(false);
  const [saving, setSaving]   = useState(false);
  const [error, setError]     = useState("");
  const [rowErrs, setRowErrs] = useState({});     // file line -> messages from the server
  const savingRef = useRef(false);                // state lags a fast double-click; this does not

  const many = unit.many.toLowerCase();
  const examples = unit.one === "test" ? BLOOD_EXAMPLES : SCAN_EXAMPLES;
  // While the next file is being read the old preview is about to be replaced:
  // it must not be editable, and Add must not post rows that are going away.
  const showPreview = rows && !reading;
  const ticked = (rows || []).filter((r) => r.status === "new" && r.checked);
  const count = (s) => (rows || []).filter((r) => r.status === s).length;

  const edit = (key, patch) => setRows((rs) => rs.map((r) => (r.key === key ? { ...r, ...patch } : r)));

  const pick = async (e) => {
    const file = e.target.files && e.target.files[0];
    // Reset so fixing the file and choosing it again still fires a change.
    e.target.value = "";
    if (!file) return;
    setError(""); setRowErrs({}); setReading(true);
    const fd = new FormData();
    fd.append("center", centerId);
    fd.append("file", file);
    try {
      const { data } = await API.post("/scans/import-preview/", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setRows((data.rows || []).map((r) => ({
        key: r.row,
        status: r.status,
        errors: r.errors || [],
        name: r.name || "",
        modality: r.modality || "",
        price: r.price == null ? "" : String(r.price),
        duration_minutes: r.duration_minutes == null ? "" : String(r.duration_minutes),
        prep_instructions: r.prep_instructions || "",
        checked: r.status === "new",
      })));
    } catch (err) {
      // Any earlier preview stays, so a bad second file loses nothing.
      setError(err?.response?.data?.message || "Could not read that file. Please try again.");
    } finally {
      setReading(false);
    }
  };

  const add = async () => {
    if (savingRef.current || ticked.length === 0) return;
    savingRef.current = true;
    setSaving(true); setError(""); setRowErrs({});
    try {
      const { data } = await API.post("/scans/import/", {
        center: centerId,
        rows: ticked.map((r) => ({
          name: r.name.trim(),
          modality: r.modality.trim(),
          price: toNum(r.price),
          duration_minutes: toNum(r.duration_minutes) ?? 15,
          prep_instructions: r.prep_instructions.trim(),
        })),
      });
      onDone({ created: data.created, skipped: (data.skipped || []).length });
    } catch (err) {
      const data = err?.response?.data;
      setError(data?.message || "Could not add them. Please try again.");
      // The server's index is into the rows we sent (the ticked ones), not the whole preview.
      if (Array.isArray(data?.errors)) {
        const byRow = {};
        data.errors.forEach((x) => { if (ticked[x.index]) byRow[ticked[x.index].key] = flatten(x.errors); });
        setRowErrs(byRow);
      }
    } finally {
      savingRef.current = false;
      setSaving(false);
    }
  };

  const cell = { minWidth: 90 };

  return (
    <div className="card p-3 mb-3 shadow-sm">
      <h6 className="fw-bold mb-2">Import {many} from a file</h6>
      <ol className="small ps-3 mb-2">
        <li>
          <button type="button" className="btn btn-link btn-sm p-0 align-baseline" onClick={() => downloadTemplate(examples)}>
            Download template
          </button>
          {" "}and fill it in Excel or Google Sheets. Delete the two example rows, then save it as CSV.
        </li>
        <li>Choose your CSV file. You will see every row before anything is added.</li>
      </ol>
      <input type="file" accept=".csv" className="form-control form-control-sm" aria-label="CSV file"
        disabled={reading || saving} onChange={pick} />
      <small className="text-muted">
        Imported {many} have no time slots yet (walk-in). You can add slots to each one afterwards.
      </small>

      {reading && <div className="small text-muted mt-2">Reading your file…</div>}
      {error && <div className="alert alert-danger py-2 small mt-2 mb-0" role="alert">{error}</div>}

      {showPreview && (
        <>
          <div className="small mt-3 mb-2">
            <strong>{count("new")}</strong> new, <strong>{count("exists")}</strong> already listed,{" "}
            <strong>{count("invalid")}</strong> with problems
          </div>
          {count("invalid") > 0 && (
            <div className="alert alert-warning py-2 small">
              Rows with problems are not added. Fix them in your file and upload it again.
            </div>
          )}
          <div className="table-responsive">
            <table className="table table-sm align-middle small mb-0">
              <thead>
                <tr>
                  <th aria-label="Add" />
                  <th>Row</th><th>Name</th><th>Type</th><th>Price (Rs)</th><th>Minutes</th>
                  <th>Before you come</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => {
                  const live = r.status === "new";
                  const errs = (live ? rowErrs[r.key] : r.errors) || [];
                  // Under the Name, not in a column of its own: on a phone the
                  // table scrolls sideways and a last column's reason is off-screen.
                  const status = (
                    <>
                      {r.status === "exists" && <div>Already listed - skipped</div>}
                      {live && errs.length === 0 && <div className="text-muted">{r.checked ? "Will be added" : "Left out"}</div>}
                      {errs.length > 0 && (
                        <ul className="text-danger mb-0 ps-3">
                          {errs.map((m) => <li key={m}>{m}</li>)}
                        </ul>
                      )}
                    </>
                  );
                  return (
                    <tr key={r.key} className={r.status === "exists" ? "table-light text-muted" : r.status === "invalid" ? "table-danger" : ""}>
                      <td>
                        {live && (
                          <input type="checkbox" className="form-check-input" aria-label={`Add row ${r.key}`}
                            checked={r.checked} onChange={(e) => edit(r.key, { checked: e.target.checked })} />
                        )}
                      </td>
                      <td>{r.key}</td>
                      {live ? (
                        <>
                          <td>
                            <input className="form-control form-control-sm" style={{ minWidth: 180 }}
                              aria-label={`Name for row ${r.key}`} value={r.name}
                              onChange={(e) => edit(r.key, { name: e.target.value })} />
                            {status}
                          </td>
                          <td><input className="form-control form-control-sm" style={cell}
                            aria-label={`Type for row ${r.key}`} value={r.modality}
                            onChange={(e) => edit(r.key, { modality: e.target.value })} /></td>
                          <td><input type="number" min="0" step="1" className="form-control form-control-sm" style={cell}
                            aria-label={`Price for row ${r.key}`} value={r.price}
                            onChange={(e) => edit(r.key, { price: e.target.value })} /></td>
                          <td><input type="number" min="1" step="1" className="form-control form-control-sm" style={{ minWidth: 70 }}
                            aria-label={`Minutes for row ${r.key}`} value={r.duration_minutes}
                            onChange={(e) => edit(r.key, { duration_minutes: e.target.value })} /></td>
                          <td><input className="form-control form-control-sm" style={{ minWidth: 180 }}
                            aria-label={`Before you come for row ${r.key}`} value={r.prep_instructions}
                            onChange={(e) => edit(r.key, { prep_instructions: e.target.value })} /></td>
                        </>
                      ) : (
                        <>
                          <td>{r.name}{status}</td><td>{r.modality}</td><td>{r.price}</td>
                          <td>{r.duration_minutes}</td><td>{r.prep_instructions}</td>
                        </>
                      )}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </>
      )}

      <div className="d-flex gap-2 mt-3">
        {showPreview && (
          <button type="button" className="btn btn-primary btn-sm" disabled={ticked.length === 0 || saving} onClick={add}>
            {saving ? "Adding…" : `Add ${ticked.length} ${ticked.length === 1 ? unit.one : many}`}
          </button>
        )}
        <button type="button" className="btn btn-light btn-sm" onClick={onClose}>Cancel</button>
      </div>
    </div>
  );
}
