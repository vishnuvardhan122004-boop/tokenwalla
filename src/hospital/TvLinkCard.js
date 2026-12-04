import { useState } from "react";
import API from "../services/api";

/**
 * Queue tab → "TV screen" (ROADMAP 104). The hospital's waiting-room TV opens
 * from a secret link, /tv/<key>, no login: copy it, open it, or make a new one
 * (which stops the old link at once). The key is only fetched when the card is
 * opened, so a hospital that never uses a TV never makes one.
 */
export default function TvLinkCard({ hospitalId, showToast }) {
  const [open, setOpen] = useState(false);
  const [key, setKey] = useState(null);
  const [busy, setBusy] = useState(false);

  const url = key ? `${window.location.origin}/tv/${key}` : "";

  const fail = () => showToast?.("Could not do that. Try again.", "error");

  const show = async () => {
    setOpen(true);
    setBusy(true);
    try {
      let { data } = await API.get(`/hospitals/${hospitalId}/tv-key/`);
      if (!data.tv_key) ({ data } = await API.post(`/hospitals/${hospitalId}/tv-key/`));
      setKey(data.tv_key);
    } catch { fail(); setOpen(false); } finally { setBusy(false); }
  };

  const renew = async () => {
    if (!window.confirm("Make a new TV link? The old link will stop working, so open the new one on your TV.")) return;
    setBusy(true);
    try {
      const { data } = await API.post(`/hospitals/${hospitalId}/tv-key/`);
      setKey(data.tv_key);
      showToast?.("New TV link made. The old one has stopped.");
    } catch { fail(); } finally { setBusy(false); }
  };

  const copy = async () => {
    try { await navigator.clipboard.writeText(url); showToast?.("TV link copied."); } catch { fail(); }
  };

  if (!open) {
    return (
      <button type="button" className="btn btn-outline-primary btn-sm mb-3 me-2" onClick={show}>
        <i className="bi bi-tv me-1" />TV screen
      </button>
    );
  }

  return (
    <div className="card border-0 shadow-sm mb-3 w-100">
      <div className="card-body">
        <div className="d-flex justify-content-between align-items-start mb-1">
          <h6 className="fw-bold mb-0"><i className="bi bi-tv me-2" />TV screen</h6>
          <button type="button" className="btn-close" aria-label="Close" onClick={() => setOpen(false)} />
        </div>
        <p className="text-muted small mb-2">
          Open this link on the waiting-room TV. It shows the numbers being called, never patient names.
          Keep the link private: anyone with it can see the numbers.
        </p>
        {key ? (
          <>
            <input className="form-control form-control-sm mb-2" readOnly value={url} aria-label="TV link"
                   onFocus={(e) => e.target.select()} />
            <div className="d-flex flex-wrap gap-2">
              <button type="button" className="btn btn-primary btn-sm" onClick={copy}><i className="bi bi-clipboard me-1" />Copy link</button>
              <a className="btn btn-outline-primary btn-sm" href={url} target="_blank" rel="noopener noreferrer"><i className="bi bi-box-arrow-up-right me-1" />Open TV screen</a>
              <button type="button" className="btn btn-outline-danger btn-sm" disabled={busy} onClick={renew}>New TV link</button>
            </div>
          </>
        ) : <div className="spinner-border spinner-border-sm" role="status" />}
      </div>
    </div>
  );
}
