import { useCallback, useEffect, useRef, useState } from 'react';
import API from '../services/api';
import { useVisiblePolling } from '../services/useVisiblePolling';

/**
 * The conversation on one booking — the SAME component on both sides.
 *
 * A patient reads it from their bookings page and a receptionist from the
 * hospital dashboard, and they are looking at the same transcript, so there is
 * one component with one `side` prop rather than two that will drift. The
 * server already says which side the caller is on (`side` in the thread
 * payload), and that is what decides the bubble alignment — not the prop,
 * because a cached `user` object can be stale while a JWT is not. The prop only
 * picks the wording.
 *
 * Polls every 8s while OPEN and visible, and not at all once closed: an
 * unopened thread costs nothing, which is what makes it safe to render one of
 * these per booking card.
 */

export const CHAT_POLL_MS = 8000;

// Must match BookingMessage.MAX_BODY_CHARS in the backend. The server is the
// one that enforces it; this only stops a patient typing 1200 characters and
// losing them to a 400.
export const MAX_BODY_CHARS = 1000;

const SIDE_COPY = {
  patient: {
    empty: 'No messages yet. Ask the hospital anything about this appointment — '
         + 'fasting, documents to bring, or how long the wait looks.',
    placeholder: 'Ask the hospital a question…',
    them: 'Hospital',
  },
  hospital: {
    empty: 'No messages yet. Anything you send here reaches the patient on their '
         + 'bookings page and as a notification.',
    placeholder: 'Reply to the patient…',
    them: 'Patient',
  },
};

function timeLabel(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  const today = new Date();
  const sameDay = d.toDateString() === today.toDateString();
  const time = d.toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' });
  return sameDay
    ? time
    : `${d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })}, ${time}`;
}

export default function BookingChat({ bookingId, side = 'patient', onRead }) {
  const copy = SIDE_COPY[side] || SIDE_COPY.patient;

  const [messages, setMessages] = useState([]);
  const [mySide,   setMySide]   = useState(null);   // what the SERVER says we are
  const [canPost,  setCanPost]  = useState(true);
  const [closedReason, setClosedReason] = useState('');
  const [loading,  setLoading]  = useState(true);
  const [sending,  setSending]  = useState(false);
  const [draft,    setDraft]    = useState('');
  const [error,    setError]    = useState('');

  const scrollRef = useRef(null);
  // A thread can be closed (or a whole card unmounted) while its request is in
  // flight — the patient taps "Hide messages" on a slow connection. Writing
  // state after that is a React warning in tests and a leak in the browser, so
  // every await below checks this before touching state.
  const mountedRef = useRef(true);
  useEffect(() => () => { mountedRef.current = false; }, []);
  // `onRead` tells the parent to refresh its unread badge. Held in a ref so a
  // parent that passes a fresh arrow function on every render — which is all of
  // them — doesn't restart the poll on every render.
  const onReadRef = useRef(onRead);
  useEffect(() => { onReadRef.current = onRead; }, [onRead]);

  const load = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    try {
      const { data } = await API.get(`/bookings/${bookingId}/messages/`);
      if (!mountedRef.current) return;
      setMessages(data.messages || []);
      setMySide(data.side || null);
      setCanPost(Boolean(data.can_post));
      setClosedReason(data.closed_reason || '');
      setError('');
      // The GET marked the other side's messages read server-side, so the
      // badge the parent is showing is now stale by definition.
      onReadRef.current?.();
    } catch (err) {
      if (mountedRef.current && !silent) {
        setError(err?.response?.status === 404
          ? 'This conversation is not available.'
          : 'Could not load messages. Please try again.');
      }
    } finally {
      if (mountedRef.current) setLoading(false);
    }
  }, [bookingId]);

  useEffect(() => { load(); }, [load]);
  useVisiblePolling(() => load(true), CHAT_POLL_MS, Boolean(bookingId));

  // Pin to the newest message. Scrolls the thread box only — never the page,
  // which would yank a patient away from the card they tapped.
  useEffect(() => {
    const box = scrollRef.current;
    if (box) box.scrollTop = box.scrollHeight;
  }, [messages.length]);

  const send = async () => {
    const body = draft.trim();
    if (!body || sending) return;
    setSending(true);
    setError('');
    try {
      const { data } = await API.post(`/bookings/${bookingId}/messages/`, { body });
      if (!mountedRef.current) return;
      // Append the server's row rather than an optimistic copy: it carries the
      // id, the timestamp and the sender name the next poll will also return,
      // so the message cannot appear twice or jump as it settles.
      //
      // `auto_reply` rides along when this message opened the conversation, so
      // the acknowledgement lands under the patient's own words immediately
      // instead of up to one poll (8s) later — which is the whole point of it.
      const { auto_reply: autoReply, ...row } = data;
      setMessages(prev => (autoReply ? [...prev, row, autoReply] : [...prev, row]));
      setDraft('');
    } catch (err) {
      if (!mountedRef.current) return;
      const status = err?.response?.status;
      setError(
        status === 429
          ? 'Too many messages just now. Wait a minute and try again.'
          : err?.response?.data?.message || 'Could not send. Please try again.'
      );
      if (status === 403) setCanPost(false);
    } finally {
      if (mountedRef.current) setSending(false);
    }
  };

  const onKeyDown = (e) => {
    // Enter sends, Shift+Enter makes a new line — what every chat box does.
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };

  const remaining = MAX_BODY_CHARS - draft.length;

  return (
    <div className="bc-root">
      <style>{`
        .bc-root { border-top: 1px solid var(--blue-50, #EAF3FF); background: #F8FAFC; padding: 14px 18px; }
        .bc-thread { max-height: 260px; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; padding: 4px 2px 10px; }
        .bc-empty { font-size: 12.5px; color: var(--gray-500, #64748B); padding: 6px 2px 12px; }
        .bc-msg { max-width: 82%; padding: 8px 12px; border-radius: 12px; font-size: 13.5px; line-height: 1.45; white-space: pre-wrap; word-break: break-word; }
        .bc-msg.mine { align-self: flex-end; background: var(--blue-600, #185FA5); color: #fff; border-bottom-right-radius: 4px; }
        .bc-msg.theirs { align-self: flex-start; background: #fff; color: var(--gray-800, #1E293B); border: 1px solid var(--blue-100, #D6E7FA); border-bottom-left-radius: 4px; }
        .bc-meta { font-size: 10.5px; margin-top: 4px; opacity: .75; }
        /* The acknowledgement the server posts when a patient opens a thread.
           Deliberately NOT the hospital's bubble: dashed, muted and labelled,
           so nobody reads it as a receptionist having answered. */
        .bc-msg.auto { align-self: flex-start; background: #FFFDF5; color: var(--gray-700, #334155); border: 1px dashed #E3D9B8; border-bottom-left-radius: 4px; }
        /* block-level flex, NOT inline-flex: this whole CSS block is a JS
           template literal and the bubble is white-space: pre-wrap, so an
           inline tag butts straight into the first word —
           "AUTOMATIC REPLYThank you for your message". Found by looking at it.
           (And no backticks in here: they end the template literal.) */
        .bc-auto-tag { display: flex; align-items: center; gap: 4px; font-size: 10px; font-weight: 700; letter-spacing: .6px; text-transform: uppercase; color: #8A7A3F; margin-bottom: 5px; }
        .bc-form { display: flex; gap: 8px; align-items: flex-end; }
        .bc-input { flex: 1; min-height: 40px; max-height: 120px; resize: vertical; border: 1px solid var(--blue-100, #D6E7FA); border-radius: 10px; padding: 9px 12px; font-family: inherit; font-size: 13.5px; color: var(--gray-800, #1E293B); background: #fff; }
        .bc-input:focus { outline: none; border-color: var(--blue-300, #86B6E8); }
        .bc-send { flex-shrink: 0; border: none; background: var(--blue-600, #185FA5); color: #fff; font-size: 13px; font-weight: 700; padding: 10px 16px; border-radius: 10px; cursor: pointer; }
        .bc-send:disabled { opacity: .55; cursor: default; }
        .bc-note { font-size: 11.5px; color: var(--gray-500, #64748B); margin-top: 6px; }
        .bc-error { font-size: 12.5px; color: var(--color-error-text, #B42318); margin-top: 6px; }
        .bc-closed { font-size: 12.5px; color: var(--gray-500, #64748B); background: #fff; border: 1px dashed var(--blue-100, #D6E7FA); border-radius: 10px; padding: 10px 12px; }
      `}</style>

      <div className="bc-thread" ref={scrollRef} data-testid="chat-thread">
        {loading && <div className="bc-empty">Loading messages…</div>}
        {!loading && messages.length === 0 && (
          <div className="bc-empty">{copy.empty}</div>
        )}
        {messages.map(m => {
          // Compare against the SERVER's answer for who we are; fall back to the
          // prop only while the first request is still in flight.
          const mine = m.sender_role === (mySide || side.toUpperCase());
          // An automatic line belongs to neither side. It carries the hospital's
          // role so the patient sees it as coming from them, but it is never
          // "mine" and never wears the hospital's colour — a patient who reads
          // it as a human reply stops waiting for one.
          if (m.is_auto) {
            return (
              <div className="bc-msg auto" key={m.id}>
                <div className="bc-auto-tag">
                  <i className="bi bi-robot" aria-hidden="true" />Automatic reply
                </div>
                {m.body}
                <div className="bc-meta">{timeLabel(m.created)}</div>
              </div>
            );
          }
          return (
            <div className={`bc-msg ${mine ? 'mine' : 'theirs'}`} key={m.id}>
              {m.body}
              <div className="bc-meta">
                {mine ? 'You' : (m.sender_name || copy.them)} · {timeLabel(m.created)}
              </div>
            </div>
          );
        })}
      </div>

      {canPost ? (
        <>
          <div className="bc-form">
            <textarea
              className="bc-input"
              value={draft}
              maxLength={MAX_BODY_CHARS}
              placeholder={copy.placeholder}
              aria-label={copy.placeholder}
              onChange={e => setDraft(e.target.value)}
              onKeyDown={onKeyDown}
              disabled={sending}
            />
            <button
              type="button"
              className="bc-send"
              onClick={send}
              disabled={sending || !draft.trim()}
            >
              {sending ? 'Sending…' : 'Send'}
            </button>
          </div>
          <div className="bc-note">
            {remaining < 100
              ? `${remaining} characters left`
              : 'Not for emergencies — call the hospital if it is urgent.'}
          </div>
        </>
      ) : (
        <div className="bc-closed">
          {closedReason || 'This conversation is closed.'}
        </div>
      )}

      {error && <div className="bc-error">{error}</div>}
    </div>
  );
}
