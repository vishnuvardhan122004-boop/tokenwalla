import { useRef, useState } from 'react';
import API from '../services/api';
import verifyPayment from '../services/verifyPayment';
import loadRazorpay, { CHECKOUT_CONFIG } from '../services/razorpay';

/**
 * ROADMAP 104 slice 2: "See your place in the queue live — ₹11" for a ₹0 token
 * (self check-in, desk walk-in) while the paid live queue is on. The SERVER
 * decides whether to sell it: it sends `live_queue_price` on the row only when
 * this token can buy it today, so no price means no card. The amount Razorpay
 * charges is the server's too; nothing here names a price to pay.
 */
export default function LiveQueueUnlock({ booking, onUnlocked }) {
  const price = booking?.live_queue_price;
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const inFlight = useRef(false);

  if (!price) return null;
  const rupees = `₹${Number(price)}`;

  const pay = async () => {
    if (inFlight.current) return;
    inFlight.current = true; setBusy(true); setError('');
    const end = () => { inFlight.current = false; setBusy(false); };
    try {
      if (!(await loadRazorpay()) || !window.Razorpay) {
        setError('Could not load the payment page. Check your internet and try again.');
        return end();
      }
      const { data: order } = await API.post('/payment/live-queue/create-order/', { booking_id: booking.id });
      // The patient's own number, so Checkout opens on the UPI apps (ROADMAP 97).
      let me = {};
      try { me = JSON.parse(localStorage.getItem('user') || '{}') || {}; } catch { /* no prefill */ }
      const rzp = new window.Razorpay({
        key: order.key,
        amount: Math.round(Number(order.amount) * 100),   // the server's amount, not ours
        currency: order.currency || 'INR',
        order_id: order.order_id,
        name: 'TokenWalla',
        description: 'Live queue for today',
        prefill: { name: me.name || me.username || '', contact: me.mobile || '' },
        theme: { color: '#185FA5' },
        config: CHECKOUT_CONFIG,
        handler: async () => {
          try {
            const { data } = await verifyPayment({ order_id: order.order_id });
            if (data?.success) { if (onUnlocked) onUnlocked(); }
            else setError(data?.message || 'We could not switch it on. If money was taken it is returned.');
          } catch (err) {
            setError(err?.response?.data?.message
              || 'We could not confirm your payment. Please check My Bookings in a minute.');
          } finally { end(); }
        },
        modal: { ondismiss: end },
      });
      rzp.on('payment.failed', (resp) => {
        setError(resp?.error?.description || 'Payment was not completed.');
        end();
      });
      rzp.open();
    } catch (err) {
      setError(err?.response?.data?.message || 'Could not start the payment. Please try again.');
      end();
    }
  };

  return (
    <div className="lq-unlock" style={{
      background: 'var(--color-surface, #F4F8FD)', border: '1px solid var(--tw-line, #D9E4F2)',
      borderRadius: 'var(--radius-md, 12px)', padding: '14px 16px', margin: '0 0 14px',
      display: 'flex', flexDirection: 'column', gap: 8,
    }}>
      <div style={{ fontWeight: 600, fontSize: 15 }}>
        <i className="bi bi-broadcast me-1" />See your place in the queue live — {rupees}
      </div>
      <div style={{ fontSize: 13, color: 'var(--gray-500, #6B7280)' }}>
        Watch your turn on this phone while you wait outside, and get a WhatsApp message when you are next. For today&apos;s token only.
      </div>
      <button
        type="button" className="btn btn-primary" onClick={pay} disabled={busy}
        style={{ minHeight: 44, borderRadius: 10, fontWeight: 600 }}
      >
        {busy ? 'Please wait…' : `Pay ${rupees} to see it live`}
      </button>
      {error && <div role="alert" style={{ fontSize: 13, color: 'var(--color-error-text, #B42318)' }}>{error}</div>}
    </div>
  );
}
