// Most hospitals have not uploaded a photo; their card gets the doctor's
// initials rather than a tall empty box (home page and Find Doctors).
export const hasPhoto = (d) => !!d.image && !d.image.includes('placehold');
export const initials = (name) => String(name || '').replace(/^dr(\.\s*|\s+)/i, '').split(/\s+/)
  .filter(Boolean).slice(0, 2).map(w => w[0].toUpperCase()).join('');
