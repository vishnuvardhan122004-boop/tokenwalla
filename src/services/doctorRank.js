// Doctor ranking shared by the doctors list and the home page. Mirrors
// rankDoctor() in the app's (patient)/doctors.tsx — change one, change the other.
//
// Availability outranks everything (100). Popularity is log-scaled and capped so
// the top spot can't feed itself: page taps count early (max 30), completed
// bookings count more as they grow (max 40). Experience and slots are capped, or
// a newly added doctor with a long slot list beat a doctor patients had opened.
export const popularityBoost = (views, bookings) =>
  Math.min(30, Math.round(12 * Math.log10(1 + (views || 0)))) +
  Math.min(40, Math.round(15 * Math.log10(1 + (bookings || 0))));

export const rankDoctor = (doc, city = '') => {
  let score = 0;
  if (doc.available) score += 100;
  if (city && (doc.city || '').toLowerCase() === city.toLowerCase()) score += 50;
  score += Math.min(doc.experience || 0, 10);
  score += Math.min(doc.slots?.length || 0, 5) * 2;
  score += popularityBoost(doc.view_count, doc.booking_count);
  return score;
};
