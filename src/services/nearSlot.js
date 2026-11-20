// "You're next! Head to the clinic" is only useful close to the slot. Hours
// before it, a patient who is first in their slot would rush in too early.
// True when the slot starts within NEAR_SLOT_MINUTES (or has already started).
// A slot we can't read (e.g. a walk-in) or a missing slot keeps the old
// message: telling someone to go is safer than hiding it.
export const NEAR_SLOT_MINUTES = 30;

export function nearSlot(slot, date, now = new Date()) {
  const m = /^(\d{1,2}):(\d{2})\s*(AM|PM)$/i.exec(String(slot || '').trim());
  if (!m) return true;
  const day = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
  if (date && date !== day) return false;
  const start = new Date(now);
  start.setHours((parseInt(m[1], 10) % 12) + (/pm/i.test(m[3]) ? 12 : 0), parseInt(m[2], 10), 0, 0);
  return start - now <= NEAR_SLOT_MINUTES * 60 * 1000;
}
