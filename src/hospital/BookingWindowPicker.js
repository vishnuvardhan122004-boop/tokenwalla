import React from 'react';
import { MAX_DAYS_AHEAD } from '../services/bookingWindow';

// '' means no limit (the column stores NULL), which is not the same as any
// number, so it is its own first option rather than "0".
export default function BookingWindowPicker({
  id, value, onChange, label = 'Book ahead', labelClass = 'form-label fw-semibold',
}) {
  return (
    <>
      <label htmlFor={id} className={labelClass}>{label}</label>
      <select id={id} className="form-select" value={String(value ?? '')}
        onChange={e => onChange(e.target.value)}>
        <option value="">No limit (next {MAX_DAYS_AHEAD + 1} days)</option>
        {Array.from({ length: MAX_DAYS_AHEAD }, (_, i) => i + 1).map(n => (
          <option key={n} value={n}>
            {n === 1 ? 'Today and tomorrow only' : `Today and the next ${n} days`}
          </option>
        ))}
      </select>
    </>
  );
}
