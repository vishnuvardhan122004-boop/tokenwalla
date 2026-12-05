// What a cancellation did, in plain words, from the server's answer to
// PATCH /bookings/cancel/<id>/: the refund the server actually made, and what
// happened to an Appointment Pass (the same two lines the push sends,
// notifications/push.py). One place, so My Bookings (the patient) and admin
// Reports (an admin cancelling for them) can't word it differently.
// `forAdmin` only changes whose pass it is, "your" to "the patient's".
export const cancelResultText = (data, forAdmin = false) => {
  const money = data?.refund?.refunded
    ? `₹${data.refund.amount} will be refunded in 5–7 days.`
    : data?.pass === 'credit_restored' ? '' : 'No refund was due on this booking.';
  const passLine = data?.pass === 'credit_restored'
    ? `The visit is back on ${forAdmin ? "the patient's" : 'your'} Appointment Pass.`
    : data?.pass === 'voided'
      ? `${forAdmin ? "The patient's" : 'Your'} Appointment Pass ended with it.` : '';
  return ['Appointment cancelled.', passLine, money].filter(Boolean).join(' ');
};
