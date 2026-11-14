import SEO from './SEO';

const Refund = () => {
  return (
    <div className="container py-5" style={{ maxWidth: 760, fontFamily: 'DM Sans, sans-serif' }}>
      <SEO
        title="Refund Policy"
        description="TokenWalla's cancellation and refund policy: when you can cancel a booking and how refunds are processed."
        url="/refund"
      />
      <h1 className="h2 fw-bold mb-1" style={{ fontFamily: 'Plus Jakarta Sans, sans-serif' }}>Refund Policy</h1>
      <p className="text-muted mb-4" style={{ fontSize: 13 }}>Last updated: November 2026</p>

      {[
        {
          title: 'Cancelling a booking',
          body: 'You can cancel a booking that is still waiting from "My Bookings". How much comes back depends on how long before your slot you cancel: 24 hours or more, 70%; 12 to 24 hours, 60%; 2 to 12 hours, 50%; less than 2 hours, no refund.',
        },
        {
          title: 'What the percentage applies to',
          body: 'It applies to what you paid online for the visit: the doctor\'s consultation fee (when it is collected online), any priority fee, and TokenWalla\'s platform fee. The payment-gateway fee and GST are never refunded, because the payment provider does not return them. If the consultation fee is paid at the clinic, nothing is charged or refunded online for it.',
        },
        {
          title: 'When the money arrives',
          body: 'Refunds go back to the original payment method, usually within 5 to 7 working days. You will see the refund amount in the cancellation message.',
        },
        {
          title: 'Not refundable',
          body: 'Bookings that are In Consultation or Completed, no-shows without a cancellation, and cancellations made less than 2 hours before the slot.',
        },
        {
          title: 'Moving a booking instead',
          body: 'You can move a booking to another day or slot from "My Bookings". If your doctor is unavailable on your day (for example on leave), you can move it to another day at no charge. Other moves may carry a small fee, shown before you confirm, and a booking can be moved a limited number of times.',
        },
        {
          title: 'Appointment Pass',
          body: 'Cancelling a visit you booked with a pass gives that visit back to your pass. Cancelling the booking that bought the pass refunds only the part you have not used.',
        },
        {
          title: 'Payment taken but no booking',
          body: 'If your payment goes through but we cannot confirm the booking (for example the last seat was taken at the same moment), the amount is refunded to you. If you do not see it within 7 working days, write to us.',
        },
        {
          title: 'Emergencies and special cases',
          body: 'If a documented medical emergency stopped you from attending, email support@tokenwalla.com with the details and we will review it. Each case is looked at individually.',
        },
        {
          title: 'Payment partner',
          body: 'TokenWalla uses Razorpay for payments. Razorpay and TokenWalla may hold settlements or restrict an account where there is a compliance issue or a chargeback.',
        },
        {
          title: 'Important notice',
          body: 'This service is for outpatient appointment booking only, not for medical emergencies. In an emergency, call 108.',
        },
      ].map(s => (
        <div key={s.title} className="mb-4">
          <h6 className="fw-bold" style={{ fontFamily: 'Plus Jakarta Sans, sans-serif', color: '#185FA5' }}>{s.title}</h6>
          <p className="text-muted">{s.body}</p>
        </div>
      ))}

      <div className="p-3 rounded" style={{ background: '#E6F1FB', border: '1px solid #B5D4F4', marginTop: 32 }}>
        <strong>Questions?</strong> Email us at{' '}
        <a href="mailto:support@tokenwalla.com" style={{ color: '#185FA5' }}>support@tokenwalla.com</a>
        {' '}· Address: Hindupur – Nimpalli Road, AP – 515201 · <a href="https://www.youtube.com/@tokenwalla-2026" target="_blank" rel="noopener noreferrer" style={{ color: '#185FA5' }}>Know more on YouTube</a>
      </div>
    </div>
  );
};
export default Refund;