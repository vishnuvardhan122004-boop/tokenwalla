/**
 * "About the …" panel — logo, hours, blurb, socials, services and photos for a
 * provider, whatever kind it is.
 *
 * Lifted out of DoctorsDetails so the scanning-centre and blood-centre pages
 * get the same panel instead of a second copy that drifts. Centres are Hospital
 * rows and their detail pages already fetch /hospitals/<id>/, so every field
 * here was being returned and thrown away.
 *
 * Renders nothing at all when the provider has filled none of it in — an empty
 * "About" heading reads as something failing to load.
 */
import React, { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';

// Is it open right now? true/false, or null when the hours are unknown.
// Handles overnight ranges (22:00 – 06:00).
function hmToMinutes(hm) {
  if (!hm || typeof hm !== 'string') return null;
  const m = /^(\d{1,2}):(\d{2})$/.exec(hm.trim());
  if (!m) return null;
  const h = Number(m[1]), min = Number(m[2]);
  if (h > 23 || min > 59) return null;
  return h * 60 + min;
}

export function isOpenNow(open, close, now = new Date()) {
  const o = hmToMinutes(open);
  const c = hmToMinutes(close);
  if (o == null || c == null) return null;
  const cur = now.getHours() * 60 + now.getMinutes();
  return o <= c ? (cur >= o && cur < c) : (cur >= o || cur < c);
}

// A placeholder URL is worse than no image — it renders a grey box that looks
// like a broken upload.
const validImg = (u) => u && String(u).startsWith('http') && !String(u).includes('placehold');

const socialBtn = {
  display: 'inline-flex', alignItems: 'center', gap: 6,
  background: '#EAF3FF', border: '1px solid #cfe2f3', color: '#185FA5',
  borderRadius: 10, padding: '8px 14px', fontSize: 13, fontWeight: 600, textDecoration: 'none',
};
const sectionLabel = {
  fontSize: 11, fontWeight: 700, color: '#94a3b8', letterSpacing: 1, marginBottom: 8, marginTop: 4,
};

export default function ProviderAboutPanel({ info, title, icon = 'bi-hospital' }) {
  const { t } = useTranslation();
  // Index of the photo the full-screen viewer is open on; -1 is closed.
  const [viewerAt, setViewerAt] = useState(-1);

  if (!info) return null;

  const hasAnything = info.description || info.open_time || info.instagram || info.youtube
    || info.facebook || info.services?.length > 0 || info.gallery?.length > 0;
  if (!hasAnything) return null;

  const openNow = isOpenNow(info.open_time, info.close_time);

  return (
    <div className="pap">
      <style>{`
        .pap {
          background: #fff; border: 1px solid var(--blue-100);
          border-radius: 16px; padding: 18px; margin-bottom: 16px;
        }
        .pap-title {
          font-family: var(--font-display);
          font-size: 14px; font-weight: 700; color: var(--gray-900);
          display: flex; align-items: center; gap: 8px;
        }
        .pap-title-icon {
          width: 28px; height: 28px; border-radius: 7px; background: var(--blue-50);
          display: flex; align-items: center; justify-content: center;
          font-size: 13px; flex-shrink: 0;
        }
        .pap-thumb {
          padding: 0; border: 1px solid #e0e0e0; border-radius: 12px; background: none;
          flex-shrink: 0; cursor: pointer; overflow: hidden; line-height: 0;
        }
        .pap-thumb img { width: 150px; height: 110px; object-fit: cover; display: block; }
        .pap-thumb:hover { border-color: var(--blue-400); }
        @media (max-width: 640px) {
          .pap { padding: 14px; border-radius: 12px; }
          .pap-title { font-size: 13px; }
        }
      `}</style>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12, gap: 10 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          {validImg(info.logo) && (
            <img src={info.logo} alt={t('providerAbout.logo')} style={{ width: 38, height: 38, borderRadius: 10, objectFit: 'cover', border: '1px solid #cfe2f3' }} />
          )}
          <div className="pap-title">
            <div className="pap-title-icon"><i className={`bi ${icon}`} /></div>
            {title || t('providerAbout.hospitalTitle')}
          </div>
        </div>
        {openNow != null && (
          <span style={{
            fontSize: 12, fontWeight: 700, borderRadius: 100, padding: '4px 12px', whiteSpace: 'nowrap',
            background: openNow ? '#EAF3DE' : '#FCEBEB',
            color: openNow ? '#3B6D11' : '#A32D2D',
            border: `1px solid ${openNow ? '#97C459' : '#F09595'}`,
          }}>
            {t(openNow ? 'providerAbout.openNow' : 'providerAbout.closed')}
          </span>
        )}
      </div>

      {info.open_time && info.close_time && (
        <div style={{ fontSize: 14, color: '#475569', marginBottom: 10 }}>
          <i className="bi bi-clock me-1" />{info.open_time} – {info.close_time}
        </div>
      )}

      {info.description && (
        <p style={{ fontSize: 14, color: '#334155', lineHeight: 1.55, margin: '0 0 12px' }}>{info.description}</p>
      )}

      {(info.instagram || info.youtube || info.facebook) && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 12 }}>
          {info.instagram && <a href={info.instagram} target="_blank" rel="noreferrer" className="dd-social-btn" style={socialBtn}><i className="bi bi-instagram me-1" />Instagram</a>}
          {info.youtube   && <a href={info.youtube}   target="_blank" rel="noreferrer" className="dd-social-btn" style={socialBtn}><i className="bi bi-youtube me-1" />YouTube</a>}
          {info.facebook  && <a href={info.facebook}  target="_blank" rel="noreferrer" className="dd-social-btn" style={socialBtn}><i className="bi bi-facebook me-1" />Facebook</a>}
        </div>
      )}

      {info.services?.length > 0 && (
        <>
          <div style={sectionLabel}>{t('providerAbout.services')}</div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 12 }}>
            {info.services.map(s => (
              <span key={s} style={{ background: '#EAF3FF', border: '1px solid #cfe2f3', color: '#185FA5', borderRadius: 100, padding: '5px 12px', fontSize: 12, fontWeight: 600 }}>{s}</span>
            ))}
          </div>
        </>
      )}

      {info.gallery?.length > 0 && (
        <>
          <div style={sectionLabel}>{t('providerAbout.photos')}</div>
          <div style={{ display: 'flex', gap: 10, overflowX: 'auto', paddingBottom: 4 }}>
            {info.gallery.map((p, i) => (
              // A button, not a bare <img onClick>: the viewer has to be
              // reachable by keyboard and announced as something activatable.
              <button
                key={p.id}
                type="button"
                className="pap-thumb"
                onClick={() => setViewerAt(i)}
                aria-label={t('providerAbout.openPhoto', { n: i + 1, total: info.gallery.length })}
              >
                <img src={p.url} alt={t('providerAbout.facility')} />
              </button>
            ))}
          </div>
        </>
      )}

      {viewerAt >= 0 && (
        <PhotoViewer
          photos={info.gallery}
          startAt={viewerAt}
          onClose={() => setViewerAt(-1)}
        />
      )}
    </div>
  );
}


/**
 * Full-screen photo viewer: tap a thumbnail, swipe through, close.
 *
 * Deliberately has no carousel library and no touch handlers. `<dialog>`
 * .showModal() brings the backdrop, Escape-to-close, the focus trap and the top
 * layer; CSS scroll-snap brings swiping with the platform's own momentum and
 * rubber-banding, which is better than anything we'd hand-roll from touch
 * events. What is left is a close button, a counter and two arrows for desktop,
 * where there is nothing to swipe with.
 */
export function PhotoViewer({ photos, startAt, onClose, alt }) {
  const { t } = useTranslation();
  const dialogRef = useRef(null);
  const stripRef  = useRef(null);
  const [index, setIndex] = useState(startAt);

  useEffect(() => {
    const dialog = dialogRef.current;
    // Pre-2022 Safari has no showModal. Falling back to the `open` attribute
    // loses the backdrop and the focus trap, but the CSS below is fixed/inset-0
    // either way — so the viewer still covers the screen instead of a tap doing
    // nothing at all.
    if (dialog.showModal) dialog.showModal();
    else dialog.setAttribute('open', '');

    // scroll-snap is positioned by scrollLeft, so opening ON a given photo is a
    // scroll, not a prop. clientWidth is only correct once it is on screen.
    const strip = stripRef.current;
    strip.scrollLeft = startAt * strip.clientWidth;

    const onKey = (e) => {
      if (e.key === 'ArrowRight') slide(1);
      if (e.key === 'ArrowLeft')  slide(-1);
    };
    dialog.addEventListener('keydown', onKey);
    return () => dialog.removeEventListener('keydown', onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [startAt]);

  const slide = (step) => {
    const strip = stripRef.current;
    if (strip) strip.scrollBy({ left: step * strip.clientWidth, behavior: 'smooth' });
  };

  return (
    /* `close` fires for Escape and for dialog.close() alike, so unmounting is
       wired once here rather than at each thing that can dismiss it. */
    <dialog ref={dialogRef} className="plb" onClose={onClose}>
      <style>{`
        .plb { position: fixed; inset: 0; width: 100%; height: 100%; max-width: 100%; max-height: 100%;
               padding: 0; border: 0; background: transparent; overflow: hidden; }
        .plb::backdrop { background: rgba(2, 6, 23, 0.94); }
        /* No ::backdrop in the no-showModal fallback, so paint one on the dialog. */
        @supports not selector(dialog::backdrop) { .plb { background: rgba(2, 6, 23, 0.94); } }
        .plb-strip { display: flex; height: 100%; overflow-x: auto; overflow-y: hidden;
                     scroll-snap-type: x mandatory; overscroll-behavior: contain;
                     scrollbar-width: none; -webkit-overflow-scrolling: touch; }
        .plb-strip::-webkit-scrollbar { display: none; }
        .plb-slide { flex: 0 0 100%; scroll-snap-align: center; display: flex;
                     align-items: center; justify-content: center; padding: 64px 12px; }
        .plb-slide img { max-width: 100%; max-height: 100%; object-fit: contain; border-radius: 10px; }
        .plb-btn { position: absolute; background: rgba(15, 23, 42, 0.62); color: #fff;
                   border: 1px solid rgba(255, 255, 255, 0.22); border-radius: 999px;
                   display: flex; align-items: center; justify-content: center; cursor: pointer;
                   width: 42px; height: 42px; font-size: 18px; line-height: 1; }
        .plb-btn:hover { background: rgba(15, 23, 42, 0.85); }
        .plb-close { top: 14px; right: 14px; }
        .plb-prev  { left: 14px;  top: 50%; transform: translateY(-50%); }
        .plb-next  { right: 14px; top: 50%; transform: translateY(-50%); }
        .plb-count { position: absolute; top: 20px; left: 50%; transform: translateX(-50%);
                     color: #fff; font-size: 13px; font-weight: 600; letter-spacing: 0.5px;
                     background: rgba(15, 23, 42, 0.62); border-radius: 999px; padding: 5px 13px; }
        /* On a phone the swipe IS the control, and the arrows sit on the photo. */
        @media (max-width: 640px) { .plb-prev, .plb-next { display: none; } .plb-slide { padding: 56px 8px; } }
      `}</style>

      <div className="plb-strip" ref={stripRef}
           onScroll={e => setIndex(Math.round(e.currentTarget.scrollLeft / e.currentTarget.clientWidth))}>
        {photos.map(p => (
          // Tap the dark area to dismiss. The handler belongs on the slide, not
          // on the <dialog>: the strip covers the dialog edge to edge, so the
          // dialog itself is never what a tap lands on. `currentTarget` is what
          // keeps a tap on the photo from closing it.
          <div className="plb-slide" key={p.id}
               onClick={e => { if (e.target === e.currentTarget) onClose(); }}>
            <img src={p.url} alt={alt || t('providerAbout.facility')} />
          </div>
        ))}
      </div>

      {photos.length > 1 && (
        <>
          <div className="plb-count">{index + 1} / {photos.length}</div>
          <button type="button" className="plb-btn plb-prev" onClick={() => slide(-1)} aria-label={t('providerAbout.prevPhoto')}>
            <i className="bi bi-chevron-left" />
          </button>
          <button type="button" className="plb-btn plb-next" onClick={() => slide(1)} aria-label={t('providerAbout.nextPhoto')}>
            <i className="bi bi-chevron-right" />
          </button>
        </>
      )}

      <button type="button" className="plb-btn plb-close" onClick={onClose} aria-label={t('providerAbout.close')}>
        <i className="bi bi-x-lg" />
      </button>
    </dialog>
  );
}
